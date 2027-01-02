'use strict';
// 혈맹: real guilds shared by everyone on a realm. A guild has a level and EXP (members' hunting, attendance and donations
// feed it), a notice, a shared warehouse and a shop paid in each member's own contribution points. The client draws the same
// window it draws offline; the view it gets (view()) has the shape of its offline S.gd.
const E = require('./econ');
const { IT } = E, { int } = E;
const { tradable } = require('./market');
const GNEED = [0, 20000, 60000, 150000, 350000, 700000, 1300000, 2400000, 4000000, 7000000], GMAX = 10, GCOST = 50000, GLV = 20;   // as the client
const GPERK = lv => ({ xp: lv, wh: 20 + lv * 6, mem: 8 + lv * 4 });
const GCR = ['cr_wolf', 'cr_dragon', 'cr_rose', 'cr_swords', 'cr_raven', 'cr_sun', 'cr_skull', 'cr_tree'];
const REJOIN = 86400e3, DON_DAY = 1e6, NAME = /^[가-힣A-Za-z0-9]{2,10}$/;
const kday = now => Math.floor((now + 9 * 36e5) / 864e5);   // a Korean calendar day

class Guild {
  constructor(db, { now, online } = {}) {
    this.now = now || Date.now; this.online = online || (() => false); const d = db.d; this.db = db;
    d.exec(`CREATE TABLE IF NOT EXISTS guilds (gid INTEGER PRIMARY KEY AUTOINCREMENT, srv TEXT NOT NULL, n TEXT NOT NULL, n_l TEXT NOT NULL, cr TEXT NOT NULL,
        lv INTEGER NOT NULL DEFAULT 1, ex INTEGER NOT NULL DEFAULT 0, nt TEXT NOT NULL DEFAULT '', own TEXT NOT NULL, wh TEXT NOT NULL DEFAULT '[]', t0 INTEGER NOT NULL);
      CREATE UNIQUE INDEX IF NOT EXISTS guilds_name ON guilds(srv, n_l);
      CREATE TABLE IF NOT EXISTS gmem (cid TEXT PRIMARY KEY, gid INTEGER NOT NULL, nm TEXT NOT NULL, ch TEXT NOT NULL, lv INTEGER NOT NULL DEFAULT 1, rk INTEGER NOT NULL DEFAULT 0,
        pt INTEGER NOT NULL DEFAULT 0, ct INTEGER NOT NULL DEFAULT 0, day INTEGER NOT NULL DEFAULT 0, dd INTEGER NOT NULL DEFAULT 0, don INTEGER NOT NULL DEFAULT 0, t INTEGER NOT NULL);
      CREATE INDEX IF NOT EXISTS gmem_gid ON gmem(gid);
      CREATE TABLE IF NOT EXISTS gapp (cid TEXT PRIMARY KEY, gid INTEGER NOT NULL, nm TEXT NOT NULL, ch TEXT NOT NULL, lv INTEGER NOT NULL DEFAULT 1, t INTEGER NOT NULL);
      CREATE INDEX IF NOT EXISTS gapp_gid ON gapp(gid);`);   /* gapp: those who asked to join and wait for the lord's word */
    try { d.exec("ALTER TABLE gmem ADD COLUMN tg TEXT NOT NULL DEFAULT ''"); } catch (e) {}   /* the member's shown class (druid for an old archer that took the job) */
    const q = s => d.prepare(s);
    this.q = { g: q('SELECT * FROM guilds WHERE gid = ?'), list: q('SELECT g.*, (SELECT COUNT(*) FROM gmem m WHERE m.gid = g.gid) n_mem FROM guilds g WHERE srv = ? ORDER BY lv DESC, ex DESC LIMIT 50'),
      name: q('SELECT gid FROM guilds WHERE srv = ? AND n_l = ?'), add: q('INSERT INTO guilds (srv, n, n_l, cr, nt, own, t0) VALUES (?, ?, ?, ?, ?, ?, ?)'),
      upd: q('UPDATE guilds SET lv = ?, ex = ?, nt = ?, wh = ? WHERE gid = ?'), del: q('DELETE FROM guilds WHERE gid = ?'),
      me: q('SELECT * FROM gmem WHERE cid = ?'), mems: q('SELECT * FROM gmem WHERE gid = ?'), cnt: q('SELECT COUNT(*) n FROM gmem WHERE gid = ?'),
      join: q('INSERT INTO gmem (cid, gid, nm, ch, lv, rk, t) VALUES (?, ?, ?, ?, ?, ?, ?)'), mtag: q('UPDATE gmem SET tg = ? WHERE cid = ?'), mset: q('UPDATE gmem SET lv = ?, pt = ?, ct = ?, day = ?, dd = ?, don = ? WHERE cid = ?'),
      out: q('DELETE FROM gmem WHERE cid = ?'), outAll: q('DELETE FROM gmem WHERE gid = ?'),
      app: q('INSERT OR REPLACE INTO gapp (cid, gid, nm, ch, lv, t) VALUES (?, ?, ?, ?, ?, ?)'), apps: q('SELECT * FROM gapp WHERE gid = ? ORDER BY t LIMIT 30'), appOf: q('SELECT * FROM gapp WHERE cid = ?'), appBy: q('SELECT * FROM gapp WHERE gid = ? AND nm = ?'), appDel: q('DELETE FROM gapp WHERE cid = ?'), appDelG: q('DELETE FROM gapp WHERE gid = ?') };
  }
  mine(cid) { const m = this.q.me.get(cid); if (!m) return null; const g = this.q.g.get(m.gid); if (!g) { this.q.out.run(cid); return null; } g.wh = JSON.parse(g.wh); return { m, g }; }
  gidOf(cid) { const m = this.q.me.get(cid); return m ? m.gid : 0; }   /* asked for each one near at a skill on friends: the guild's row and warehouse are not read */
  level(cid) { const x = this.mine(cid); return x ? x.g.lv : 0; }
  saveG(g) { this.q.upd.run(g.lv, Math.floor(g.ex), g.nt, JSON.stringify(g.wh), g.gid); }
  saveM(m) { this.q.mset.run(m.lv, Math.floor(m.pt), Math.floor(m.ct), m.day, m.dd, m.don, m.cid); }
  lvUp(g) { let up = 0; while (g.lv < GMAX && g.ex >= GNEED[g.lv]) { g.ex -= GNEED[g.lv]; g.lv++; up++; } if (g.lv >= GMAX) g.ex = Math.min(g.ex, 0); return up; }
  // the guild as the client's S.gd: the other members as mem[], my own rank / points / attendance beside it
  view(cid, d) {
    const x = this.mine(cid); if (!x) return null; const { m, g } = x;
    if (d && (m.lv !== int(d.lv))) { m.lv = int(d.lv); this.saveM(m); }
    if (d) { const tg = E.tagOf(m.ch, d.job); if ((m.tg || '') !== tg) { m.tg = tg; this.q.mtag.run(tg, m.cid); } }   /* shown class: an old archer that took the druid job is a druid */
    const mem = this.q.mems.all(g.gid).filter(o => o.cid !== cid).map(o => ({ n: o.nm, c: o.tg || E.tagOf(o.ch), lv: o.lv, rk: o.rk, ct: o.ct, on: this.online(o.cid) ? 1 : 0 }));
    const sv = d && d._sv || {}, wh = g.wh.map(o => { const b = Object.assign({}, o); b.mine = o.by === cid ? 1 : 0; delete b.by; return b; });   /* whose deposit each piece is stays on the server; the client learns only which are its own */
    return { gid: g.gid, n: g.n, cr: g.cr, lv: g.lv, ex: g.ex, own: g.own === cid ? 1 : 0, rk: m.rk, mem, wh, app: g.own === cid ? this.q.apps.all(g.gid).map(o => ({ n: o.nm, c: E.tagOf(o.ch), lv: o.lv })) : [], pt: m.pt, day: Math.max(m.day, int(sv.gday)), don: m.dd === kday(this.now()) ? m.don : 0, dd: m.dd, nt: g.nt, sd: kday(this.now()), t0: g.t0, srv: 1 };
  }
  list(srv) { return this.q.list.all(srv).map(g => ({ gid: g.gid, n: g.n, cr: g.cr, lv: g.lv, mem: g.n_mem, max: GPERK(g.lv).mem, d: g.nt })); }
  res(cid, d, extra) { return { r: Object.assign({ gd: this.view(cid, d) }, extra || {}) }; }

  // hunting feeds the guild: 5% of each kill's base EXP, and now and then a contribution point
  onKills(cid, types, R) { const x = this.mine(cid); if (!x || !types.length) return; const { m, g } = x;
    for (const t of types) { const T = typeof t === 'string' ? E.MT[t] : t; if (!T || T.ani) continue; g.ex += Math.max(1, Math.round((T.exp || 0) * 0.05)); if (R() < 0.25) { m.pt++; m.ct++; } }
    this.lvUp(g); this.saveG(g); this.saveM(m); }

  op_gls(d, a, ctx) { const ap = this.q.appOf.get(ctx.cid); return { r: { L: this.list(ctx.srv), gd: this.view(ctx.cid, d), ap: ap ? ap.gid : 0 } }; }
  op_gme(d, a, ctx) { return this.res(ctx.cid, d); }
  op_gmake(d, a, ctx) {
    if (this.mine(ctx.cid)) return { err: 'in_guild' }; if (int(d.lv) < GLV) return { err: 'lv' }; if (int(d.gold) < GCOST) return { err: 'gold' };
    const n = String(a.n || '').trim(), cr = GCR.includes(a.cr) ? a.cr : GCR[0]; if (!NAME.test(n) || /운영자|관리자|^gm|admin/i.test(n)) return { err: 'bad_name' };
    if (this.q.name.get(ctx.srv, n.toLowerCase())) return { err: 'name_taken' };
    d.gold = int(d.gold) - GCOST; const gid = Number(this.q.add.run(ctx.srv, n, n.toLowerCase(), cr, '아직 공지가 없습니다.', ctx.cid, this.now()).lastInsertRowid);
    this.q.join.run(ctx.cid, gid, ctx.nm, ctx.ch, int(d.lv), 4, this.now()); return this.res(ctx.cid, d);
  }
  // joining is asking: the lord says yes or no (op_gapp). One asks one guild at a time; a day must pass after leaving a guild before asking again
  op_gjoin(d, a, ctx) {
    if (this.mine(ctx.cid)) return { err: 'in_guild' }; const g = this.q.g.get(int(a.gid)); if (!g || g.srv !== ctx.srv) return { err: 'gone' };
    const w = int((d._sv || {}).gout) + REJOIN - this.now(); if (w > 0) return { err: 'g_wait', h: Math.ceil(w / 3600e3) };
    if (this.q.cnt.get(g.gid).n >= GPERK(g.lv).mem) return { err: 'guild_full' };
    this.q.app.run(ctx.cid, g.gid, ctx.nm, ctx.ch, int(d.lv), this.now()); return { r: { gd: null, ap: g.gid } };
  }
  // the lord's word on one who asked (by name): ok 1 takes them in, 0 turns them away
  op_gapp(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { g } = x; if (g.own !== ctx.cid) return { err: 'lord' };
    const o = this.q.appBy.get(g.gid, String(a.n || '')); if (!o) return { err: 'gone' }; this.q.appDel.run(o.cid); if (!int(a.ok)) return this.res(ctx.cid, d);
    if (this.q.me.get(o.cid)) return { err: 'gone' }; if (this.q.cnt.get(g.gid).n >= GPERK(g.lv).mem) return { err: 'guild_full' };
    this.q.join.run(o.cid, g.gid, o.nm, o.ch, o.lv, 0, this.now()); return this.res(ctx.cid, d); }
  // what cannot change hands (cash-shop goods, a compass ...) is not taken in (op_gput); what lies there from before that rule is for the one who put it in alone. A pile whose owner is no longer in the guild is the lord's to clear
  bound(g, o) { if (tradable(o.id) || !o.by) return false; const m = this.q.me.get(o.by); return !!m && m.gid === g.gid; }
  // back to its owner, who is not the one asking: into the stored save, which is then newer than the one their game holds
  giveBack(o) { const row = this.db.char(o.by); if (!row) return; const d = JSON.parse(row.data); this.toBag(d, o); d._sv = d._sv && typeof d._sv === 'object' ? d._sv : { gs: 0 }; d._sv.gs = (int(d._sv.gs) || 0) + 1; this.db.saveChar(row.acc, row.cid, d); }
  // leaving: my own deposits come back as far as the bag holds them (what cannot change hands: always); the lord leaving dissolves the guild and takes the rest
  op_gleave(d, a, ctx) {
    const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { g } = x, lord = g.own === ctx.cid, back = [];
    for (const o of g.wh.slice()) { if (this.bound(g, o) || (!lord && o.by !== ctx.cid)) continue; if (!this.fits(d, o)) continue; this.toBag(d, o); g.wh.splice(g.wh.indexOf(o), 1); back.push(o.id); }
    for (const o of g.wh.slice()) { if (!this.bound(g, o) || (!lord && o.by !== ctx.cid)) continue; if (o.by === ctx.cid) { this.toBag(d, o); back.push(o.id); } else this.giveBack(o); g.wh.splice(g.wh.indexOf(o), 1); }
    if (lord) { this.q.outAll.run(g.gid); this.q.appDelG.run(g.gid); this.q.del.run(g.gid); if (this.onGone) this.onGone(); } else { this.q.out.run(ctx.cid); this.saveG(g); }
    d._sv = d._sv && typeof d._sv === 'object' ? d._sv : {}; d._sv.gout = this.now();   /* a day before asking another guild */
    return { r: { gd: null, back, gone: lord ? 1 : 0 } };
  }
  op_gday(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { m, g } = x, day = kday(this.now()); d._sv = d._sv && typeof d._sv === 'object' ? d._sv : {}; if (m.day === day || int(d._sv.gday) === day) return { err: 'done' };   /* the day is kept with the character too: leaving and coming back is no second attendance */
    m.day = day; d._sv.gday = day; m.pt += 50; m.ct += 50; g.ex += 500; this.lvUp(g); this.saveG(g); this.saveM(m); return this.res(ctx.cid, d); }
  op_gdon(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { m, g } = x, v = int(a.v), day = kday(this.now());
    if (![1000, 10000, 100000].includes(v)) return { err: 'bad_amount' }; if (m.dd !== day) { m.dd = day; m.don = 0; } if (int(d.gold) < v) return { err: 'gold' }; if (m.don + v > DON_DAY) return { err: 'don_max' };
    d.gold = int(d.gold) - v; m.don += v; g.ex += v / 10; m.pt += v / 100; m.ct += v / 100; this.lvUp(g); this.saveG(g); this.saveM(m); return this.res(ctx.cid, d); }
  op_gnt(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; if (x.g.own !== ctx.cid) return { err: 'lord' }; const t = String(a.t || '').trim().slice(0, 60); if (t) { x.g.nt = t; this.saveG(x.g); } return this.res(ctx.cid, d); }
  fits(d, o) { return E.GD.CNT[o.id] || (IT[o.id].st && E.have(d, o.id) > 0) || E.bagUsed(d) < E.bagN(d); }
  toBag(d, o) { if (IT[o.id].st) E.give(d, o.id, int(o.n) || 1); else { const b = Object.assign({}, o); delete b.by; d.bag.push(b); } }
  // the warehouse: stackables go in whole (merged with one's own pile), gear one piece as it is; the lord takes out anything, a member only what they put in. What cannot change hands is not taken in
  op_gput(d, a, ctx) {
    const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { g } = x, W = g.wh, c = String(a.c || ''); let id, n, obj = null;
    if (c.startsWith('c_')) { id = c.slice(2); if (!E.GD.CNT[id]) return { err: 'bad_cell' }; if (!tradable(id)) return { err: 'no_trade' }; n = E.cGet(d, id); }
    else { const b = /^b\d+$/.test(c) && (d.bag || [])[+c.slice(1)]; if (!b || !IT[b.id] || (a.id && a.id !== b.id)) return { err: 'bad_cell' }; id = b.id; n = IT[id].st ? int(b.n) || 1 : 1; if (!IT[id].st) obj = b; }
    if (!tradable(id)) return { err: 'no_trade' }; if (!n) return { err: 'none' }; const slot = IT[id].st && W.find(o => o.id === id && o.by === ctx.cid);   /* a pile for each who put it there */ if (!slot && W.length >= GPERK(g.lv).wh) return { err: 'wh_full' };
    if (obj) { d.bag.splice(d.bag.indexOf(obj), 1); const o = Object.assign({}, obj); delete o.tw; o.by = ctx.cid; W.push(o); }
    else { if (E.GD.CNT[id]) E.cSet(d, id, 0); else E.take(d, id, n); if (slot) slot.n = (int(slot.n) || 1) + n; else W.push({ id, n, by: ctx.cid }); }
    this.saveG(g); return this.res(ctx.cid, d);
  }
  op_gget(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { g } = x, i = int(a.i), o = g.wh[i]; if (!o || (a.id && a.id !== o.id)) return { err: 'gone' }; if (o.by !== ctx.cid) { if (g.own !== ctx.cid) return { err: 'wh_own' }; if (this.bound(g, o)) return { err: 'wh_bind' }; }
    if (!this.fits(d, o)) return { err: 'full' }; this.toBag(d, o); g.wh.splice(i, 1); this.saveG(g); return this.res(ctx.cid, d); }
  op_gbuy(d, a, ctx) { const x = this.mine(ctx.cid); if (!x) return { err: 'no_guild' }; const { m, g } = x, s = E.GSHOP[int(a.i)]; if (!s) return { err: 'bad_item' };
    const [id, n, c, lv] = s; if (g.lv < lv) return { err: 'glv' }; if (m.pt < c) return { err: 'pt' }; if (!this.fits(d, { id })) return { err: 'full' };
    m.pt -= c; E.give(d, id, n); this.saveM(m); return this.res(ctx.cid, d, { id, n }); }
}
module.exports = { Guild, GPERK, GNEED, kday };
