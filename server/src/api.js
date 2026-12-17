'use strict';
// HTTP JSON API for accounts and character saves (/api/*). The game client logs in here, keeps the returned token,
// and sends it as "Authorization: Bearer <token>" on every later call (and in the WebSocket hello).
//
//   POST   /api/register   {id, pw}               -> {tok, acc, chars}
//   POST   /api/login      {id, pw}               -> {tok, acc, chars}
//   POST   /api/logout                            -> {ok}
//   GET    /api/me                                -> {acc, chars}
//   PUT    /api/me         {srv, last}            -> {ok}           last server / last character id, for the login screen
//   POST   /api/char       {srv, ch, nm, data}    -> {cid}
//   PUT    /api/char/:cid  {data}                 -> {ok, up}
//   DELETE /api/char/:cid                         -> {ok}
//   GET    /api/name?srv=&nm=                     -> {free}
// Errors: HTTP 4xx with {err: code}. Identity fields inside a save (owner, server, name, class) are always
// rewritten from the server's own row, so a tampered save cannot move a character to another account or rename it.
const { Bucket } = require('./ratelimit');

const ID_RE = /^[a-z0-9_]{4,16}$/;
const NAME_RE = /^[0-9A-Za-z가-힣]{2,12}$/, NAME_BAN = /운영자|관리자|^gm|admin|시스템/i;
const CHARS = ['knight_m', 'archer_m', 'archer_f', 'mage_m', 'mage_f', 'knight_f'];
const REALMS = ['draen', 'ashveil', 'bloodmoon'];
const MAX_CHARS = 6;
const MAX_BODY = 512 * 1024;   // one character save
const pwOk = pw => typeof pw === 'string' && pw.length >= 6 && pw.length <= 64 && /[A-Za-z]/.test(pw) && /[0-9]/.test(pw);

class Api {
  constructor({ cfg, db, ipOf }) {
    this.cfg = cfg; this.db = db; this.ipOf = ipOf;
    this.origins = cfg.ORIGINS ? new Set(cfg.ORIGINS.split(',').map(s => s.trim())) : null;
    this.authIp = new Map();   // ip -> bucket for register/login (brute force)
    this.callAcc = new Map();  // account -> bucket for everything else
    this.gcT = setInterval(() => { this.db.gc(); const now = Date.now() / 1000;
      for (const m of [this.authIp, this.callAcc]) for (const [k, b] of m) if (b.full && b.full(now)) m.delete(k); }, 10 * 60 * 1000);
    this.gcT.unref();
  }
  close() { clearInterval(this.gcT); }

  cors(req, res) {
    const o = req.headers.origin;
    if (this.origins) { if (o && this.origins.has(o)) { res.setHeader('access-control-allow-origin', o); res.setHeader('vary', 'origin'); } }
    else res.setHeader('access-control-allow-origin', '*');
    res.setHeader('access-control-allow-headers', 'authorization, content-type');
    res.setHeader('access-control-allow-methods', 'GET, POST, PUT, DELETE, OPTIONS');
    res.setHeader('access-control-max-age', '600');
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

  payload(id) {
    const a = this.db.account(id);
    return { acc: { id: a.id, srv: a.meta.srv || null, last: a.meta.last || null, cash: a.cash },
      chars: this.db.chars(id).map(c => ({ cid: c.cid, srv: c.srv, nm: c.nm, ch: c.ch, lv: c.lv, up: c.up, data: c.data })) };
  }

  // returns true when it handled the request
  handle(req, res) {
    const url = new URL(req.url || '/', 'http://x'), p = url.pathname;
    if (!p.startsWith('/api/')) return false;
    this.cors(req, res);
    if (req.method === 'OPTIONS') { res.writeHead(204); res.end(); return true; }
    this.route(req, res, p, url).catch(e => {
      if (e && e.code >= 400 && e.code < 500) return this.send(res, e.code, { err: e.code === 413 ? 'too_big' : 'bad_json' });
      console.error('[api]', req.method, p, e); this.send(res, 500, { err: 'server' });
    });
    return true;
  }

  async route(req, res, p, url) {
    const m = req.method, ip = this.ipOf(req);
    if (m === 'POST' && (p === '/api/register' || p === '/api/login')) {
      if (!this.bucket(this.authIp, ip, 0.2, 10)) return this.send(res, 429, { err: 'slow_down' });
      const b = await this.body(req), id = typeof b.id === 'string' ? b.id.trim().toLowerCase() : '';
      if (!ID_RE.test(id)) return this.send(res, 400, { err: 'bad_id' });
      if (p === '/api/register') {
        if (id === 'tester' || NAME_BAN.test(id)) return this.send(res, 400, { err: 'id_banned' });
        if (!pwOk(b.pw)) return this.send(res, 400, { err: 'bad_pw' });
        const r = await this.db.register(id, b.pw);
        if (r.err) return this.send(res, 409, r);
        return this.send(res, 200, Object.assign({ tok: r.tok }, this.payload(id)));
      }
      if (typeof b.pw !== 'string' || b.pw.length > 64) return this.send(res, 400, { err: 'bad_login' });
      const r = await this.db.login(id, b.pw);
      if (r.err) return this.send(res, r.err === 'locked' ? 429 : 401, r);
      return this.send(res, 200, Object.assign({ tok: r.tok }, this.payload(id)));
    }

    const tok = String(req.headers.authorization || '').replace(/^Bearer\s+/i, ''), acc = this.db.auth(tok);
    if (!acc) return this.send(res, 401, { err: 'auth' });
    if (!this.bucket(this.callAcc, acc, 4, 40)) return this.send(res, 429, { err: 'slow_down' });

    if (p === '/api/logout' && m === 'POST') { this.db.logout(tok); return this.send(res, 200, { ok: 1 }); }
    if (p === '/api/me' && m === 'GET') return this.send(res, 200, this.payload(acc));
    if (p === '/api/me' && m === 'PUT') {
      const b = await this.body(req), meta = this.db.account(acc).meta;
      if (REALMS.includes(b.srv)) meta.srv = b.srv;
      if (b.last === null || (typeof b.last === 'string' && /^[0-9a-z]{6,40}$/.test(b.last))) meta.last = b.last;
      this.db.setMeta(acc, meta); return this.send(res, 200, { ok: 1 });
    }
    if (p === '/api/name' && m === 'GET') {
      const srv = url.searchParams.get('srv'), nm = url.searchParams.get('nm') || '';
      if (!REALMS.includes(srv) || !NAME_RE.test(nm)) return this.send(res, 400, { err: 'bad_name' });
      return this.send(res, 200, { free: !NAME_BAN.test(nm) && !this.db.nameTaken(srv, nm) });
    }
    if (p === '/api/char' && m === 'POST') {
      const b = await this.body(req), nm = typeof b.nm === 'string' ? b.nm.trim() : '';
      if (!REALMS.includes(b.srv)) return this.send(res, 400, { err: 'bad_srv' });
      if (!CHARS.includes(b.ch)) return this.send(res, 400, { err: 'bad_char' });
      if (!NAME_RE.test(nm) || NAME_BAN.test(nm)) return this.send(res, 400, { err: 'bad_name' });
      const data = b.data && typeof b.data === 'object' && !Array.isArray(b.data) ? b.data : {};
      Object.assign(data, { acc, srv: b.srv, nm, ch: b.ch });
      const r = this.db.createChar(acc, b.srv, b.ch, nm, data, MAX_CHARS);
      if (r.err) return this.send(res, 409, r);
      return this.send(res, 200, { cid: r.cid });
    }
    const cm = /^\/api\/char\/([0-9a-z]{6,40})$/.exec(p);
    if (cm) {
      const row = this.db.char(cm[1]);
      if (!row || row.acc !== acc) return this.send(res, 404, { err: 'no_char' });
      if (m === 'PUT') {
        const b = await this.body(req), data = b.data;
        if (!data || typeof data !== 'object' || Array.isArray(data)) return this.send(res, 400, { err: 'bad_data' });
        Object.assign(data, { acc, srv: row.srv, nm: row.nm, ch: row.ch }); delete data.cid;
        this.db.saveChar(acc, row.cid, data); return this.send(res, 200, { ok: 1, up: Date.now() });
      }
      if (m === 'DELETE') { this.db.deleteChar(acc, row.cid); return this.send(res, 200, { ok: 1 }); }
    }
    return this.send(res, 404, { err: 'not_found' });
  }
}

module.exports = { Api, CHARS, REALMS, MAX_CHARS };
