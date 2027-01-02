'use strict';
// HTTP JSON API for accounts and character saves (/api/*). The game client logs in here, keeps the returned token,
// and sends it as "Authorization: Bearer <token>" on every later call (and in the WebSocket hello).
//
//   POST   /api/register   {id, pw, code, by, ok}         -> {tok, acc, chars}      (code: the invitation code while INVITE_ONLY is on)
//   POST   /api/login      {id, pw}               -> {tok, acc, chars}
//   POST   /api/leave      {id, pw, ok: 1}        -> {ok}           the account and everything of it is erased (trial.js)
//   GET    /api/trial                             -> the test run: label, dates, age, whether sign-up is open (no login needed)
//   POST   /api/logout                            -> {ok}
//   GET    /api/me                                -> {acc, chars}
//   PUT    /api/me         {srv, last}            -> {ok}           last server / last character id, for the login screen
//   POST   /api/char       {srv, ch, nm, data}    -> {cid, data}
//   PUT    /api/char/:cid  {data}                 -> {ok, up}
//   DELETE /api/char/:cid                         -> {ok, del}  it goes in a day (del: ms left); asked again, the day does not begin anew (chardel.js)
//   POST   /api/char/:cid/keep                    -> {ok}       it stays after all
//   GET    /api/name?srv=&nm=                     -> {free}
//   POST   /api/op/:cid    {op, a, data?, gs?}    -> {r | err, g, gs}  an action the server judges (kill, pick, buy, sell,
//                                                                    enchant, imbue, craft, bagx, cpay, cbuy; 거래소 mkls, mklist,
//                                                                    mkbuy, mkcan, mkcol; 혈맹 gls, gme, gmake, gjoin, gleave,
//                                                                    gday, gdon, gnt, gput, gget, gbuy); data = the client's save
//                                                                    so far (guarded first), g = the guarded fields afterwards
// Saves are guarded (econ.js): a PUT can lose value but never gain it. Whatever went up comes back as g (the stored values)
// together with gs, the save's op counter; a PUT older than the last op (gs behind) keeps the stored guarded fields.
// Errors: HTTP 4xx with {err: code}. Identity fields inside a save (owner, server, name, class) are always
// rewritten from the server's own row, so a tampered save cannot move a character to another account or rename it.
const { Bucket } = require('./ratelimit');
const { Atone } = require('./atone');
const E = require('./econ'), Master = require('./master'), { Ops } = require('./ops'), { Weekly } = require('./weekly'), { Where } = require('./where'), { Exchange } = require('./exchange'), { Guild } = require('./guild'), { Stall } = require('./stall'), { Trade } = require('./trade'), { CharDel } = require('./chardel');
const { Legend } = require('./legend'), { Lbook } = require('./lbook');
const READ_OPS = new Set(['atlook', 'ofsee', 'bfsee', 'bgsee', 'bgplay', 'dxls', 'gls', 'gme', 'vdls', 'trls', 'trpost', 'trunpost', 'trask', 'tracc', 'trno', 'trset', 'trlock']);   // ops that change nothing in the save
// the fields only the server may raise; sent back to the client after an op or a clamped save
const GUARDED = ['lv', 'exp', 'gold', 'gem', 'pot', 'scrW', 'scrA', 'bp', 'bag', 'eq', 'skl', 'bss', 'bx', 'cbl', 'cb', 'cbw', 'cdf', 'ttl', 'pets', 'kills', 'job', 'mor', 'tpm'];
const gpart = d => { const o = {}; for (const k of GUARDED) o[k] = d[k] === undefined ? null : d[k]; o.gs = (d._sv || {}).gs || 0; if (d.svn) o.svn = d.svn; return o; };   /* svn: which save of which page all of this came from: [the page's mark, the number it gave to that save] */
const svnOf = d => { const v = d && d.svn; return Array.isArray(v) && v.length === 2 && typeof v[0] === 'string' && v[0].length <= 24 && Number.isSafeInteger(v[1]) && v[1] > 0 ? v : null; };

const ID_RE = /^[a-z0-9_]{4,16}$/;
const NAME_RE = /^[0-9A-Za-z가-힣]{2,12}$/, NAME_BAN = /운영자|관리자|^gm|admin|시스템/i;
const CHARS = ['knight_m', 'archer_m', 'archer_f', 'druid_m', 'druid_f', 'mage_m', 'mage_f', 'knight_f'];
const REALMS = ['draen', 'ashveil', 'bloodmoon'];
// Realms that take new characters. The others are closed: nothing new can be made or chosen there (asked directly or not), what already exists in them is kept as it is.
const OPEN = new Set((process.env.REALMS_OPEN || 'draen').split(',').map(r => r.trim()).filter(r => REALMS.includes(r)));
const MAX_CHARS = 6;
const Druid2 = require('./druid2');
const STATS = { knight: { str: 18, dex: 12, con: 18, int: 9, wis: 11, cha: 10 }, archer: { str: 11, dex: 18, con: 14, int: 10, wis: 11, cha: 10 }, druid: Object.assign({}, Druid2.STATS), mage: { str: 8, dex: 10, con: 12, int: 18, wis: 16, cha: 10 } };
const MAX_BODY = 512 * 1024;   // one character save
const { pwOk } = require('./db');

const { Offer, worn: Worn } = require('./offer'), { Bonfire } = require('./bonfire'), { Song } = require('./song'), { Quaff } = require('./quaff'), PX = require('./pixie'); GUARDED.push('pixie', 'of');   /* 빛나는 픽시요정: how much life she has left */
// The last few answers of each character by the mark of the request. A phone on a bad line may lose the answer to something the server did: it asks again with the same mark and gets that answer,
// so nothing is bought, enchanted or killed twice. { ask: mark } only asks whether it was done; if not, a late one with that mark does nothing any more
const RQ = /^[0-9a-z-]{4,40}$/;
class Done {
  constructor() { this.m = new Map(); }
  of(cid, rq) { const L = typeof rq === 'string' && this.m.get(cid), x = L && L.find(e => e[0] === rq); return x ? x[1] : null; }
  put(cid, rq, r) { if (typeof rq !== 'string' || !RQ.test(rq)) return; const L = this.m.get(cid) || []; this.m.delete(cid); L.push([rq, r]); if (L.length > 8) L.shift(); this.m.set(cid, L); if (this.m.size > 1000) this.m.delete(this.m.keys().next().value); }
}

class Api {
  constructor({ cfg, db, ipOf, live, ops, stats, tune, skc, own }) { this.skc = skc || null; this.own = own || null;
    this.cfg = cfg; this.db = db; this.ipOf = ipOf; this.live = live || null; this.st = stats || null;
    this.done = new Done(); this.weekly = new Weekly({ db }); this.ops = ops || new Ops({ where: cfg.NO_WHERE ? null : new Where(cfg.WORLD_JSON, live && live.terrain), tickets: live && live.tickets, weekly: this.weekly, tune, skc });
    if (live && !this.ops.onGround) this.ops.onGround = (srv, x, z, o) => live.around(srv, x, z, 45, o);
    if (live && live.tell && !this.ops.onParty) this.ops.onParty = (cid, o) => live.tell(cid, o);   // a party member's part of the spoils (null: only asks whether they are here)
    if (live) { live.onWon = (srv, ty, gid, t) => { try { if (live.bossSt) live.bossSt.win(srv, ty, gid, t); } catch (e) { console.error('[bosswon]', e); } try { const g = gid ? this.guild.q.g.get(gid) : null; if (g) live.around(srv, 0, 0, Infinity, { t: 'bw', ty, g: g.n }); live.around(srv, 0, 0, Infinity, this.flag(ty, gid)); } catch (e) { console.error('[bosswon]', e); } }; /* which guild brought a boss down: a line for everyone in the realm */ }   // player against player: one guild never fights itself; what a 카오틱 drops lies on the ground for anyone   // a boss's spoils on the ground, and their going, are shown to everyone near
    if (live) live.fireOf = srv => this.fire.msg(srv);
    if (live) live.flagsOf = srv => live.bossSt ? live.bossSt.wins(srv).map(([ty, gid]) => this.flag(ty, gid)).filter(f => f.g) : [];   /* whose flags hang, told to whoever comes in */
    if (live) { live.gidOf = c => this.guild.gidOf(c); live.onFall = (srv, x, z, o) => this.ops.dropHere(srv, x, z, o); live.spoils = this.ops; }   // player against player: one guild never fights itself; what a 카오틱 drops lies on the ground for anyone   // a boss's spoils on the ground, and their going, are shown to everyone near
    if (live && live.bossSt && !this.ops.bossStore) this.ops.bossStore = live.bossSt;   // boss kill times outlive a restart
    this.ops.legend = this.legend = new Legend({ db, set: own && own.K.legend ? () => own.K.legend.v : null, zoneAt: live && live.terrain ? (x, z) => live.terrain.zoneAt(x, z) : null, say: live ? (srv, id) => live.around(srv, 0, 0, Infinity, { t: 'lg', id }) : null }).run();   /* 전설급: a line for everyone in the realm */
    this.ops.lbook = this.lbook = new Lbook({ db, legend: this.legend, set: own && own.K.lbook ? () => own.K.lbook.v : null, zoneAt: this.legend.zoneAt }).run();
    this.opAcc = new Map(); this.dx = new Exchange(db); this.guild = new Guild(db, { online: cid => !!(this.live && this.live.posOf && this.live.posOf(cid)) }); this.stall = new Stall(db); this.trade = new Trade(db, { online: cid => !(this.live && this.live.posOf) || !!this.live.posOf(cid) }); this.svc = [this.dx, this.guild, this.stall, this.trade, new Atone({ live: this.live, cfg }), new Offer({ world: () => live && live.terrain ? live.terrain.world : null, legend: () => own && own.K.legend ? own.K.legend.v.ids : [] }), this.fire = new Bonfire({ db, say: (srv, m) => { if (live && live.around) live.around(srv, 0, 0, Infinity, m); } }), new Song({ db })];   /* the item market is closed: things trade at stalls and hand to hand */
    /* a guild that is no more takes its flags down: looked at once what ended it is written (it left, or the last one of it went) */ const B = live && live.bossSt; this.flagGone = () => { if (B) for (const srv of B.realms()) for (const [ty, gid] of B.wins(srv)) if (!this.guild.q.g.get(gid)) { B.win(srv, ty, 0, B.won(srv, ty).t); live.around(srv, 0, 0, Infinity, this.flag(ty, 0)); } };
    this.guild.onGone = () => setImmediate(() => { try { this.flagGone(); } catch (e) { console.error('[flag]', e); } }); if (live) live.guildsGone = () => this.flagGone();
    { const L = Druid2.run(db); if (L.chars || L.guilds || L.stalls) console.log(`[druid2] ${L.gear} two-handers became staffs, ${L.chars} characters, ${L.guilds} storehouses, ${L.stalls} stalls touched, ${L.refund} 루엔 returned; the save file as it was: ${L.copy || 'not copied'}`); }   /* before the clearing below, which throws out what the game no longer knows */
    { const L = require('./legacy').cleanup(db); if (L.chars || L.removed) console.log(`[legacy] cleared: ${L.removed} listings/stored, ${L.chars} characters touched, ${L.refund} 루엔 returned`); }
    this.cdel = new CharDel({ db, live, gone: cid => { this.ops.forget(cid); this.flagGone(); } }); this.delT = setInterval(() => { try { this.cdel.sweep(); } catch (e) { console.error('[chardel]', e); } }, 60e3); this.delT.unref();
    this.origins = cfg.ORIGINS ? new Set(cfg.ORIGINS.split(',').map(s => s.trim())) : null;
    this.authIp = new Map();   // ip -> bucket for register/login (brute force)
    this.callAcc = new Map();  // account -> bucket for everything else
    this.gcT = setInterval(() => { try { this.db.gc(); } catch (e) { console.error('[gc]', e.message); } const now = Date.now() / 1000;
      for (const m of [this.authIp, this.callAcc, this.opAcc]) for (const [k, b] of m) if (b.full && b.full(now)) m.delete(k); }, 10 * 60 * 1000);
    this.gcT.unref();
  }
  // the flag of the guild that won over a boss: its name and the crest on it (g '': none hangs)
  flag(ty, gid) { const g = gid ? this.guild.q.g.get(gid) : null; return { t: 'fl', ty, g: g ? g.n : '', c: g ? g.cr : '' }; }
  close() { clearInterval(this.gcT); clearInterval(this.delT); this.weekly.flush(); this.lbook.close(); this.legend.close(); }

  cors(req, res) {
    const o = req.headers.origin;
    if (this.origins) { if (o && this.origins.has(o)) { res.setHeader('access-control-allow-origin', o); res.setHeader('vary', 'origin'); } }
    else res.setHeader('access-control-allow-origin', '*');
    res.setHeader('access-control-allow-headers', 'authorization, content-type');
    res.setHeader('access-control-allow-methods', 'GET, POST, PUT, DELETE, OPTIONS');
    res.setHeader('access-control-max-age', '7200');
    if (req.headers['access-control-request-private-network']) res.setHeader('access-control-allow-private-network', 'true');   // a page on a public host calling a server on this machine / LAN (local testing)
  }
  send(res, code, obj) { const b = JSON.stringify(obj); res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); res.end(b); }

  body(req) {
    return new Promise((ok, no) => {
      let n = 0; const parts = [];
      req.on('data', c => { n += c.length; if (n > MAX_BODY) { no(Object.assign(new Error('too big'), { code: 413 })); req.destroy(); } else parts.push(c); });
      req.on('end', () => { if (!n) return ok({}); try { const v = JSON.parse(Buffer.concat(parts).toString('utf8')); ok(v && typeof v === 'object' && !Array.isArray(v) ? v : {}); } catch (e) { no(Object.assign(new Error('bad json'), { code: 400 })); } });
      req.on('error', no);
    });
  }
  bucket(map, key, rate, burst) { let b = map.get(key); if (!b) map.set(key, b = new Bucket(rate, burst, Date.now() / 1000)); return b.take(Date.now() / 1000); }

  // the given (base) skills of a character, learned the moment it is read: one who passed a skill's level before the skill became a given one has it at the next login
  // places remembered on another map (world.json "mapv") are forgotten: their numbers mean something else now. tpx: the page says so once
  marks(d) { const v = this.live && this.live.mapNo ? this.live.mapNo() : 0; if (!(v > 0) || !Array.isArray(d.tpm)) return false; const L = d.tpm.filter(m => m && (m.v | 0) === v); if (L.length === d.tpm.length) return false; d.tpm = L; d.tpx = 1; return true; }
  given(acc, c) { try { const d = JSON.parse(c.data); if (!d || typeof d !== 'object') return c.data; d.ch = d.ch || c.ch; if (!(d.lv >= 1)) d.lv = c.lv; const d2 = Druid2.conv(d, d.ch, Druid2.prices(this.db.d)).any | this.marks(d), got = E.baseLearn(d).length, mst = Master.isMaster(acc) && Master.grant(d, d.ch), sw = E.clsOf(d.ch) === 'knight' && E.swordOnly(d); if (!got && !mst && !sw && !d2) return c.data; if (d2) { d._sv = d._sv || { gs: 0 }; d._sv.gs = (d._sv.gs || 0) + 1; d.gs = d._sv.gs; } this.db.saveChar(acc, c.cid, d); return JSON.stringify(d); } catch (e) { return c.data; } }
  payload(id) { this.cdel.sweep();
    const a = this.db.account(id);
    return { acc: { id: a.id, srv: a.meta.srv || null, last: a.meta.last || null, cash: a.cash },
      chars: this.db.chars(id).map(c => ({ cid: c.cid, srv: c.srv, nm: c.nm, ch: c.ch, lv: c.lv, up: c.up, del: this.cdel.left(c.del), data: this.given(id, c) })), skc: this.skc ? this.skc.pub() : {}, own: this.own ? this.own.pub() : null, h3: this.h3 ? this.h3.tag : '', zl: require('./config').ZONE_LOCK_LV > 0 ? require('./config').ZONE_LOCK_LV : 0 };
  }

  // returns true when it handled the request
  handle(req, res) {
    let url; try { url = new URL(req.url || '/', 'http://x'); } catch (e) { this.send(res, 400, { err: 'bad_url' }); return true; }   /* an address nobody can read */
    const p = url.pathname;
    if (!p.startsWith('/api/')) return false;
    this.cors(req, res);
    if (req.method === 'OPTIONS') { res.writeHead(204); res.end(); return true; }
    this.route(req, res, p, url).catch(e => {
      if (res.headersSent) { console.error('[api]', req.method, p, e); return res.destroy(); }   /* the answer had begun: there is no second one */
      if (e && e.code >= 400 && e.code < 500) return this.send(res, e.code, { err: e.code === 413 ? 'too_big' : e.code === 401 ? 'auth' : 'bad_json' });
      console.error('[api]', req.method, p, e); this.send(res, 500, { err: 'server' });
    });
    return true;
  }

  async route(req, res, p, url) {
    const m = req.method, ip = this.ipOf(req), T = this.trial || null;
    if (T && m === 'GET' && p === '/api/trial') return this.send(res, 200, T.pub(req.headers.authorization ? this.db.auth(String(req.headers.authorization).replace(/^Bearer\s+/i, '')) : null));   /* who is logged in may be let into a full world (live.js full) */
    if (m === 'POST' && (p === '/api/register' || p === '/api/login' || (T && p === '/api/leave'))) {
      if (!this.bucket(this.authIp, ip, 0.2, 10)) return this.send(res, 429, { err: 'slow_down' });
      const b = await this.body(req), id = typeof b.id === 'string' ? b.id.trim().toLowerCase() : '';
      if (!ID_RE.test(id)) return this.send(res, 400, { err: 'bad_id' });
      if (p === '/api/leave') {
        if (typeof b.pw !== 'string' || b.pw.length > 64) return this.send(res, 400, { err: 'bad_login' }); if (b.ok !== 1) return this.send(res, 400, { err: 'agree_need' });
        const r = await this.db.login(id, b.pw, 1); if (r.err) return this.send(res, r.err === 'locked' ? 429 : 401, r);
        const g = T.leave(id); if (g.err) return this.send(res, 409, g); T.audit('player', 'account.leave', '', '', '', `이용자가 스스로 탈퇴함 · 캐릭터 ${g.chars}명`); return this.send(res, 200, { ok: 1 });
      }
      if (T && T.over()) return this.send(res, 403, { err: 'test_over' });
      if (p === '/api/register') {
        if (id === 'tester' || NAME_BAN.test(id)) return this.send(res, 400, { err: 'id_banned' });
        if (!pwOk(b.pw)) return this.send(res, 400, { err: 'bad_pw' });
        if (Master.isMaster(id)) return this.send(res, 409, { err: 'id_taken' });   /* the owner's id is never given out: only the account that already exists is the master one */
        if (T) { const no = T.ageWhy(b.by, b.ok) || T.joinWhy(); if (no) return this.send(res, no.err === 'birth_need' || no.err === 'agree_need' ? 400 : 403, no); }   /* only for new accounts: those that exist are never asked */
        // a closed test: a new account needs an invitation code (invite.js); the place on the code is taken first and given back if the account is not made
        const inv = this.invite && this.invite.only ? this.invite : null; let took = null;
        if (inv) { if (this.db.q.accGet.get(id)) return this.send(res, 409, { err: 'id_taken' }); took = inv.take(b.code); if (took.err) return this.send(res, 403, took); }
        let r; try { r = await this.db.register(id, b.pw, T ? { by: Math.floor(+b.by), agt: Date.now() } : null, T ? () => T.joinWhy() : null); } catch (e) { if (took) inv.back(took.code); throw e; }
        if (r.err) { if (took) inv.back(took.code); return this.send(res, r.err === 'id_taken' ? 409 : 403, r); }
        if (took) inv.used(took.code, id);
        return this.send(res, 200, Object.assign({ tok: r.tok }, this.payload(id)));
      }
      if (typeof b.pw !== 'string' || b.pw.length > 64) return this.send(res, 400, { err: 'bad_login' });
      const r = await this.db.login(id, b.pw);
      if (r.err) return this.send(res, r.err === 'locked' ? 429 : r.err === 'shut' ? 403 : 401, r);
      return this.send(res, 200, Object.assign({ tok: r.tok }, this.payload(id)));
    }

    /* the figures that belong with this version of the game: whoever brings exactly those (hero3d.js). GET: does it still want them, are they in use (the owner may have put them away)? */
    if (p === '/api/h3' && (m === 'GET' || m === 'POST') && this.h3) {
      if (!this.bucket(this.authIp, ip, 0.2, 10)) return this.send(res, 429, { err: 'slow_down' });
      if (m === 'GET') return this.send(res, 200, { want: this.h3.wants() ? this.h3.pin : '', on: this.h3.pin && this.h3.tag === this.h3.pin.slice(0, 12) ? 1 : 0 });
      try { const i = await this.h3.bring(req); if (this.h3.put1) this.h3.put1(i); return this.send(res, 200, { ok: 1 }); } catch (e) { if (res.destroyed || !e.code || typeof e.code !== 'number') { if (!res.destroyed) this.send(res, 400, { err: 'bad_file' }); return; } res.setHeader('connection', 'close'); this.send(res, e.code, { err: e.message }); req.resume(); setTimeout(() => req.destroy(), 500).unref(); return; }
    }

    const tok = String(req.headers.authorization || '').replace(/^Bearer\s+/i, ''), acc = this.db.auth(tok);
    if (T && T.over() && p !== '/api/logout') return this.send(res, 403, { err: 'test_over' });
    if (!acc) return this.send(res, 401, { err: 'auth' });
    /* a body takes a moment to arrive: a login that ended meanwhile (the password was changed) writes nothing more */
    const bodyOf = async () => { const b = await this.body(req); if (this.db.auth(tok) !== acc) throw Object.assign(new Error('auth'), { code: 401 }); return b; };
    /* the living figures of the character screens: to who is logged in, and to nobody else (hero3d.js; it counts these calls itself) */
    if (p.startsWith('/api/h3/') && m === 'GET') return this.h3 ? this.h3.serve(req, res, acc, p.slice(8), (c, o) => this.send(res, c, o)) : this.send(res, 404, { err: 'not_found' });
    if (!this.bucket(this.callAcc, acc, 4, 40)) return this.send(res, 429, { err: 'slow_down' });

    /* the stands of the market, for one standing in it (stall.js look) */
    const vm = m === 'GET' && /^\/api\/stands\/([0-9a-z]{6,40})$/.exec(p);
    if (vm) { const row = this.db.who(vm[1]); if (!row || row.acc !== acc) return this.send(res, 404, { err: 'no_char' });
      res.writeHead(200, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); return res.end(this.stall.look(row.srv, vm[1], url.searchParams.get('v'))); }
    if (p === '/api/logout' && m === 'POST') { this.db.logout(tok); return this.send(res, 200, { ok: 1 }); }
    if (p === '/api/me' && m === 'GET') return this.send(res, 200, this.payload(acc));
    if (p === '/api/me' && m === 'PUT') {
      const b = await bodyOf(), meta = this.db.account(acc).meta;
      if (OPEN.has(b.srv)) meta.srv = b.srv;
      if (b.last === null || (typeof b.last === 'string' && /^[0-9a-z]{6,40}$/.test(b.last))) meta.last = b.last;
      this.db.setMeta(acc, meta); return this.send(res, 200, { ok: 1 });
    }
    if (p === '/api/name' && m === 'GET') {
      const srv = url.searchParams.get('srv'), nm = url.searchParams.get('nm') || '';
      if (!REALMS.includes(srv) || !NAME_RE.test(nm)) return this.send(res, 400, { err: 'bad_name' }); this.cdel.sweep();
      return this.send(res, 200, { free: OPEN.has(srv) && !NAME_BAN.test(nm) && !this.db.nameTaken(srv, nm) });
    }
    if (p === '/api/char' && m === 'POST') {
      const b = await bodyOf(), nm = typeof b.nm === 'string' ? b.nm.trim() : '';
      if (!REALMS.includes(b.srv)) return this.send(res, 400, { err: 'bad_srv' });
      if (!OPEN.has(b.srv)) return this.send(res, 403, { err: 'srv_closed' });
      if (!CHARS.includes(b.ch)) return this.send(res, 400, { err: 'bad_char' });
      if (!NAME_RE.test(nm) || NAME_BAN.test(nm)) return this.send(res, 400, { err: 'bad_name' });
      const raw = b.data && typeof b.data === 'object' && !Array.isArray(b.data) ? b.data : {};
      const data = E.fresh(Object.assign({}, raw, { acc, srv: b.srv, nm, ch: b.ch, st: null }), b.ch); data.st = Object.assign({}, STATS[b.ch.split('_')[0]]); data.gem = this.db.account(acc).cash;
      this.cdel.sweep(); const r = this.db.createChar(acc, b.srv, b.ch, nm, data, MAX_CHARS);
      if (r.err) return this.send(res, 409, r);
      return this.send(res, 200, { cid: r.cid, data: this.given(acc, this.db.char(r.cid)) });   /* as a login would give it: its given skills, and the owner's set, are there from the first moment */
    }
    const cm = /^\/api\/char\/([0-9a-z]{6,40})(\/keep)?$/.exec(p);
    if (cm) {
      this.cdel.sweep(); const row = this.db.char(cm[1]);
      if (!row || row.acc !== acc) return this.send(res, 404, { err: 'no_char' });
      if (cm[2]) return m === 'POST' ? this.send(res, 200, this.cdel.keep(acc, row)) : this.send(res, 404, { err: 'not_found' });
      if (m === 'PUT') {
        const b = await bodyOf(), data = b.data;
        if (!data || typeof data !== 'object' || Array.isArray(data)) return this.send(res, 400, { err: 'bad_data' });
        const out = this.db.tx(() => { const cur = this.db.char(row.cid), prev = JSON.parse(cur.data); if (!E.holds(prev, b)) return null; const px = this.pxPast(row.cid, prev), d = this.merge(prev, data, row, acc); if (px) d.fixed = (d.fixed || []).concat('px'); this.db.saveChar(acc, row.cid, d.d); return d; }); if (!out) return this.send(res, 409, { err: 'else' }); this.pxNow(row.cid, out.d, out.pots);
        return this.send(res, 200, Object.assign({ ok: 1, up: Date.now() }, out.fixed || out.stale ? { g: gpart(out.d), fix: out.fixed } : { gs: (out.d._sv || {}).gs || 0 }));
      }
      if (m === 'DELETE') return this.send(res, 200, this.cdel.ask(acc, row));
    }
    const om = /^\/api\/op\/([0-9a-z]{6,40})$/.exec(p);
    if (om && m === 'POST') {
      if (!this.bucket(this.opAcc, acc, 20, 120)) return this.send(res, 429, { err: 'slow_down' });
      const b = await bodyOf(), row = this.db.char(om[1]); if (!row || row.acc !== acc) return this.send(res, 404, { err: 'no_char' });
      if (row.del_at > 0) return this.send(res, 200, { err: 'del_wait' });   /* it waits to be deleted: nothing is hunted, bought or handed over with it */
      this.legend.tell(0); const out = this.db.tx(() => {
        const a0 = this.db.account(acc), prev = JSON.parse(row.data); if (!E.holds(prev, b)) return null;
        const was = this.done.of(row.cid, b.rq || b.ask); if (was || b.ask) { if (!was) this.done.put(row.cid, b.ask, { err: 'net' }); return { r: was ? Object.assign({ again: 1 }, was) : { none: 1 }, d: Object.assign(prev, { gem: a0.cash }) }; }   /* asked before, its answer lost on the way: the same answer, and nothing is done again */
        this.pxPast(row.cid, prev);
        const { d, pots } = b.data && typeof b.data === 'object' && !Array.isArray(b.data) ? this.merge(prev, b.data, row, acc, a0.cash) : { d: Object.assign(prev, { gem: a0.cash, _sv: prev._sv || {} }) };
        let cash = a0.cash; const meta = a0.meta, lp = this.live && this.live.posOf ? this.live.posOf(row.cid) : null;
        const gm = this.guild.mine(row.cid), ctx = { cid: row.cid, acc, born: a0.created, srv: row.srv, pos: lp, down: !!(this.live && this.live.downOf && this.live.downOf(row.cid)), map: this.live && this.live.mapNo ? this.live.mapNo() : 0, place: this.live && this.live.tmPlace ? m => this.live.tmPlace(m) : null, spot: this.live && this.live.spotAt ? (x, z, r) => this.live.spotAt(x, z, r) : null, jump: this.live && this.live.jumpTo ? (x, z) => this.live.jumpTo(row.cid, x, z) : null, cash, meta, cashTest: this.cfg.CASH_TEST !== '0' || !!(T && T.free()), tpk: T ? T.c.tpk : 0, field: this.live && this.live.fieldAt ? n => this.live.fieldAt(row.cid, n) : null, glv: gm ? gm.g.lv : 0, gid: gm ? gm.g.gid : 0, gidOf: c => { const x = this.guild.mine(c); return x ? x.g.gid : 0; }, nm: row.nm, ch: row.ch, tag: E.tagOf(row.ch, d.job), setCash: v => { cash = v; }, setLook: ch => { if (!CHARS.includes(ch) || !this.db.setLook(acc, row.cid, ch)) return false; row.ch = ch; return true; }, st: this.st }; const g0 = E.int(d.gold);
        const on = String(b.op || ''), a = b.a && typeof b.a === 'object' && !Array.isArray(b.a) ? b.a : {}, sv = /^[a-z]+$/.test(on) && this.svc.find(x => typeof x['op_' + on] === 'function');
        const r = T && (on === 'cbuy' || on === 'cpay') && !T.shopOpen() ? { err: 'shop_shut' } : sv ? sv['op_' + on](d, a, ctx) : this.ops.run(on, d, a, ctx);
        if (this.st && !r.err && !/^tr/.test(on)) this.st.ruen(row.srv, on, E.int(d.gold) - g0);   /* 루엔이 생기고 사라진 곳: 1:1 교환은 두 사람 사이를 오갈 뿐이라 세지 않는다 */
        if (on === 'kill' && r.r) this.guild.onKills(row.cid, (a.k || []).filter((k, i) => k && k.t && r.r.k[i] && !r.r.k[i].no && !r.r.k[i].ps).map(k => ctx.kT && ctx.kT.get(k) || k.t), this.ops.R);
        if (!r.err && !READ_OPS.has(on)) { d._sv.gs = (d._sv.gs || 0) + 1; if (cash !== a0.cash) this.db.setCash(acc, cash); if (meta.cdf) this.db.setMeta(acc, meta); d.gem = cash; }
        if (d.pixie && E.have(d, 'pixie1') < 1) delete d.pixie; this.db.saveChar(acc, row.cid, d); return { r, d, pots, al: ctx.al };
      }); this.legend.tell(1); this.fire.tell(); if (!out) return this.send(res, 409, { err: 'else' }); if (out.al !== undefined && this.live && this.live.alNow) this.live.alNow(row.cid, out.al);   /* the colour of the name, once it is saved */ if (b.rq && !out.r.again && !READ_OPS.has(b.op)) this.done.put(row.cid, b.rq, out.r); this.pxNow(row.cid, out.d, out.pots);
      return this.send(res, 200, Object.assign({}, out.r, { g: gpart(out.d) }));
    }
    return this.send(res, 404, { err: 'not_found' });
  }

  // 빛나는 픽시요정: the light that has shone since it was last counted comes off the stored life before anything else happens to the save (true: it ran out);
  // afterwards the live world hears how things stand now
  pxPast(cid, d) { const ms = this.live && this.live.pxTake ? this.live.pxTake(cid) : 0; return ms > 0 && PX.spend(d, ms); }
  // pots: the health potions before and after what the page saved (merge), told only once it is kept
  pxNow(cid, d, pots) { if (this.live && this.live.pxSet) this.live.pxSet(cid, d); if (this.live && this.live.frSet) this.live.frSet(cid, Worn(d)); if (this.live && this.live.qf) { if (pots) this.live.qf.gone(cid, pots[0], pots[1]); this.live.qf.saved(cid, d); } if (this.live && this.live.vt) this.live.vt.saved(cid, d); }   /* and what its HP goes by (vital.js) */

  // a save from the client over the stored one: identity from the row, guarded fields clamped (or, if it is older than the
  // last op, taken from the stored copy outright)
  merge(prev, data, row, acc, cash) {
    if (Master.isMaster(acc)) Master.grant(prev, row.ch); if (E.clsOf(row.ch) === 'knight') E.swordOnly(prev); if (E.jobOf(row.ch, prev.job) === 'd') data.st = Object.assign({}, Druid2.STATS);   /* one that was already in the game when this became the owner's account: the stored copy is now newer, so the answer carries the skills and gear */
    Object.assign(data, { acc, srv: row.srv, nm: row.nm, ch: row.ch }); delete data.cid;
    if (prev.mst) data.mst = prev.mst; else delete data.mst;
    prev._sv = prev._sv || { gs: 0 }; const sn0 = svnOf(prev), sn1 = svnOf(data), stale = (+data.gs || 0) < (prev._sv.gs || 0) || !!sn0 && !!sn1 && sn0[0] === sn1[0] && sn1[1] < sn0[1];   /* also a save that a newer one of the same page has overtaken on the way: laid together the two would be neither */
    if (stale) for (const k of GUARDED) data[k] = prev[k]; const svn = stale ? sn0 : sn1; if (svn) data.svn = svn; else delete data.svn; const was = Quaff.count(prev);
    const sw = E.clsOf(row.ch) === 'knight' && E.swordOnly(data), fixed = E.guard(prev, data, cash === undefined ? this.db.account(acc).cash : cash); if (sw) fixed.push('eq:wpn');   /* the answer then carries the gear as it now is */
    data.gs = prev._sv.gs || 0;
    return { d: data, fixed: fixed.length ? fixed : null, stale, pots: [was, Quaff.count(data)] };
  }
}

module.exports = { Api, CHARS, REALMS, OPEN, MAX_CHARS };
