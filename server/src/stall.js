'use strict';
// 자판대: a player's stand on a lot of the 드라엔 시장, shared by everyone on the realm. The owner sets it up with a permit
// (설치권), lays out goods to sell (taken out of their save) and buy orders (the gold for them held on the stand); other
// players buy from it and sell into it while the owner hunts or is away. Sales and bought goods wait on the stand until the
// owner collects them. A closed stand (its time ran out) still holds everything but nobody can trade with it.
// The owner's view (view()) has the shape of the client's offline S.vd; a stand as others see it is pub().
const fs = require('fs'), path = require('path');
const E = require('./econ');
const { takeCell, tradable } = require('./market');
const { IT } = E, { int } = E;
const DAY = 864e5;
const VDT = { s: { sell: 6, buy: 2 }, m: { sell: 10, buy: 4 }, l: { sell: 16, buy: 8 } };   // as the client (index.html VDT)
const PERMIT = { c_vend: [7, 'm'], c_vend30: [30, 'm'], c_vend_s: [30, 's'], c_vend_m: [30, 'm'], c_vend_l: [30, 'l'] };   // id: [days, size]
const HIST = 30, NEAR = 15;

function market(file) {
  try { const w = JSON.parse(fs.readFileSync(file || path.join(__dirname, '../../rpg/world/world.json'), 'utf8')); return w.mkt && Array.isArray(w.mkt.lots) ? w.mkt : null; } catch (e) { return null; }
}

class Stall {
  constructor(db, { now, world } = {}) {
    this.now = now || Date.now; const d = db.d; this.mkt = market(world);
    d.exec(`CREATE TABLE IF NOT EXISTS stalls (cid TEXT PRIMARY KEY, srv TEXT NOT NULL, lot INTEGER NOT NULL, nm TEXT NOT NULL, ch TEXT NOT NULL, v TEXT NOT NULL);
      CREATE UNIQUE INDEX IF NOT EXISTS stalls_lot ON stalls(srv, lot);`);
    /* every change of a stand, whoever makes it (a trade, an account that leaves), moves a counter: look() knows by it that what it holds is still so. data_version answers for other programs that write to the file */
    d.exec(`CREATE TEMP TABLE IF NOT EXISTS stall_n (n INTEGER NOT NULL); INSERT INTO stall_n SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM stall_n);
      ${['INSERT', 'UPDATE', 'DELETE'].map(w => `CREATE TEMP TRIGGER IF NOT EXISTS stall_${w[0]} AFTER ${w} ON main.stalls BEGIN UPDATE stall_n SET n = n + 1; END;`).join(' ')}`);
    this.seen = new Map(); this.seq = 0; this.run = Math.floor(this.now()).toString(36);
    const q = s => d.prepare(s);
    this.q = { ver: q('SELECT n FROM stall_n'), dv: q('PRAGMA data_version'), all: q('SELECT * FROM stalls WHERE srv = ?'), me: q('SELECT * FROM stalls WHERE cid = ?'), at: q('SELECT * FROM stalls WHERE srv = ? AND lot = ?'),
      add: q('INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES (?, ?, ?, ?, ?, ?)'), set: q('UPDATE stalls SET v = ?, nm = ? WHERE cid = ?'), del: q('DELETE FROM stalls WHERE cid = ?') };
  }
  load(r) { if (!r) return null; const v = JSON.parse(r.v); v.cid = r.cid; v.own = r.nm; v.ch = r.ch; return v; }
  store(v) { const o = Object.assign({}, v); delete o.cid; delete o.own; delete o.ch; this.q.set.run(JSON.stringify(o), v.own, v.cid); }
  open(v) { return v.exp > this.now(); }
  lotOk(i) { return Number.isInteger(i) && i >= 0 && i < (this.mkt ? this.mkt.lots.length : 1000); }
  // are you standing in the market (or near a given lot)? Unknown position (not in the live world yet) is not judged
  near(pos, lot) {
    if (!pos || !this.mkt) return true; const M = this.mkt;
    if (lot != null) { const L = M.lots[lot]; return !!L && Math.hypot(L[0] - pos[0], L[1] - pos[1]) <= NEAR; }
    const w = M.w || 256; return pos[0] >= M.x0 - 8 && pos[0] <= M.x0 + w + 8 && pos[1] >= M.z0 - 8 && pos[1] <= M.z0 + w + 8;
  }
  hist(v, t, g) { const H = v.h || (v.h = []); H.unshift({ t, g, d: this.now() }); if (H.length > HIST) H.length = HIST; }
  view(cid) { const v = this.load(this.q.me.get(cid)); if (!v) return null; delete v.cid; delete v.own; delete v.ch; delete v.un; delete v.tg; return v; }
  // a stand as others see it: what is for sale, what is wanted (only as much as the gold held on it pays for)
  pub(v) {
    return { lot: v.lot, nm: v.own, ch: v.ch, c: v.tg || E.tagOf(v.ch), sn: v.nm, tier: v.tier, open: this.open(v) ? 1 : 0,
      sell: v.sell.map(l => ({ u: l.u, b: l.b, n: l.n, p: l.p })), buy: v.buy.map(o => ({ id: o.id, n: Math.min(o.n, Math.floor(o.esc / o.p)), p: o.p })).filter(o => o.n > 0) };
  }
  mine(ctx) { if (ctx.tag) { const v = this.load(this.q.me.get(ctx.cid)); if (v && v.tg !== ctx.tag) { v.tg = ctx.tag; this.store(v); } }   /* the owner's shown class (an old archer that took the druid job is a druid) */
    return { r: { vd: this.view(ctx.cid) } }; }
  fits(d, b) { return E.GD.CNT[b.id] || (IT[b.id].st && E.have(d, b.id) > 0) || E.bagUsed(d) < E.bagN(d); }
  toBag(d, b, n) { if (IT[b.id].st) E.give(d, b.id, n); else { const o = Object.assign({}, b); delete o.n; d.bag.push(o); } }

  // the same list for one who stands in the market and asks every few seconds: nothing is saved and no save is sent for it, the text of the list is made once for everybody,
  // and one who has the newest already (v: the mark that came with it) is told only that
  look(srv, cid, v) {
    const t = this.now(), k = this.q.ver.get().n + '.' + this.q.dv.get().data_version; let c = this.seen.get(srv);
    if (!c || c.k !== k || t >= c.next) { const was = c ? c.by : new Map(), by = new Map(); let next = Infinity;
      for (const r of this.q.all.all(srv)) { let o = was.get(r.cid); if (!o || o.v !== r.v || o.nm !== r.nm || o.ch !== r.ch || (o.open && t >= o.exp)) { const x = this.load(r), p = this.pub(x); o = { v: r.v, nm: r.nm, ch: r.ch, exp: x.exp, open: p.open, s: JSON.stringify(p) }; }
        if (o.open) next = Math.min(next, o.exp); by.set(r.cid, o); }
      this.seen.set(srv, c = { k, next, by, v: this.run + '.' + (++this.seq) }); }
    if (v && v === c.v) return '{"r":{"same":1}}';
    let s = ''; for (const [id, o] of c.by) if (id !== cid) s += (s ? ',' : '') + o.s;
    return `{"r":{"L":[${s}],"vd":${JSON.stringify(this.view(cid))},"v":"${c.v}"}}`;
  }
  op_vdls(d, a, ctx) { return { r: { L: this.q.all.all(ctx.srv).filter(r => r.cid !== ctx.cid).map(r => this.pub(this.load(r))), vd: this.view(ctx.cid) } }; }
  // put up a stand (one per character) on a free lot, or with a stand already up, add the permit's days to it
  op_vdinst(d, a, ctx) {
    const id = String(a.id || ''), P = PERMIT[id]; if (!P) return { err: 'bad_item' }; if (E.have(d, id) < 1) return { err: 'none' };
    const v = this.load(this.q.me.get(ctx.cid));
    if (v) { E.take(d, id, 1); v.exp = Math.max(v.exp, this.now()) + P[0] * DAY; v.tier = P[1]; this.store(v); return this.mine(ctx); }
    const lot = int(a.lot); if (!this.lotOk(lot)) return { err: 'bad_lot' }; if (!this.near(ctx.pos, lot)) return { err: 'far' };
    if (this.q.at.get(ctx.srv, lot)) return { err: 'lot_taken' };
    E.take(d, id, 1);
    const nv = { lot, tier: P[1], exp: this.now() + P[0] * DAY, t: this.now(), nm: `${ctx.nm || '모험가'}의 상점`, sell: [], buy: [], got: [], g: 0, h: [], un: 0 };
    this.q.add.run(ctx.cid, ctx.srv, lot, ctx.nm || '', ctx.ch || '', JSON.stringify(nv)); return this.mine(ctx);
  }
  own(ctx) { return this.load(this.q.me.get(ctx.cid)); }
  op_vdreg(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; if (v.sell.length >= VDT[v.tier].sell) return { err: 'max' };
    const p = int(a.p); if (!(p >= 1 && p <= 2e9)) return { err: 'bad_price' };
    const t = takeCell(d, a); if (t.err) return t; const b = IT[t.b.id].st ? { id: t.b.id } : t.b;
    v.un = (v.un || 0) + 1; v.sell.push({ u: v.un, b, n: t.n, p }); this.store(v); return this.mine(ctx);
  }
  op_vdsx(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; const l = v.sell[int(a.i)]; if (!l || (a.u && l.u !== int(a.u))) return { err: 'gone' };
    if (!this.fits(d, l.b)) return { err: 'full' }; this.toBag(d, l.b, l.n); v.sell.splice(v.sell.indexOf(l), 1); this.store(v); return this.mine(ctx);
  }
  op_vdbreg(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; if (v.buy.length >= VDT[v.tier].buy) return { err: 'max' };
    const id = String(a.id || ''), n = int(a.n), p = int(a.p); if (!IT[id] || !IT[id].st || !tradable(id)) return { err: 'bad_item' };
    if (!(n >= 1 && n <= 9999) || !(p >= 1 && p <= 2e9)) return { err: 'bad_price' }; if (int(d.gold) < n * p) return { err: 'gold' };
    d.gold = int(d.gold) - n * p; v.buy.push({ id, n, p, esc: n * p }); this.store(v); return this.mine(ctx);
  }
  op_vdbx(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; const o = v.buy[int(a.i)]; if (!o || (a.id && o.id !== a.id)) return { err: 'gone' };
    d.gold = int(d.gold) + o.esc; v.buy.splice(v.buy.indexOf(o), 1); this.store(v); return this.mine(ctx);
  }
  op_vdcol(d, a, ctx) { const v = this.own(ctx); if (!v) return { err: 'no_stall' }; if (!v.g) return { err: 'none' }; const g = v.g; d.gold = int(d.gold) + g; v.g = 0; this.store(v); return { r: { vd: this.view(ctx.cid), g } }; }
  op_vdtake(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; let n = 0;
    for (let i = v.got.length - 1; i >= 0; i--) { const o = v.got[i]; if (!this.fits(d, o)) break; E.give(d, o.id, o.n); v.got.splice(i, 1); n++; }
    this.store(v); return { r: { vd: this.view(ctx.cid), n, left: v.got.length } };
  }
  op_vdnm(d, a, ctx) { const v = this.own(ctx); if (!v) return { err: 'no_stall' }; const t = String(a.t || '').replace(/[<>]/g, '').trim().slice(0, 14); if (!t) return { err: 'bad_name' }; v.nm = t; this.store(v); return this.mine(ctx); }
  // taking the stand down: goods back to the bag (all of them, or nothing happens), sales and held gold back to the purse
  op_vdrm(d, a, ctx) {
    const v = this.own(ctx); if (!v) return { err: 'no_stall' }; const back = v.sell.map(l => [l.b, l.n]).concat(v.got.map(o => [{ id: o.id }, o.n]));
    const ids = new Set(), slots = back.filter(([b]) => { if (E.GD.CNT[b.id]) return false; if (IT[b.id].st) { if (E.have(d, b.id) > 0 || ids.has(b.id)) return false; ids.add(b.id); } return true; }).length;
    if (E.bagUsed(d) + slots > E.bagN(d)) return { err: 'full' };
    for (const [b, n] of back) this.toBag(d, b, n);
    const g = (v.g || 0) + v.buy.reduce((x, o) => x + o.esc, 0); d.gold = int(d.gold) + g; this.q.del.run(ctx.cid); return { r: { vd: null, g, back: back.length } };
  }
  // someone else's stand: buy what it sells, sell it what it wants
  other(ctx, a) {
    const lot = int(a.lot), v = this.load(this.q.at.get(ctx.srv, lot)); if (!v) return { err: 'gone' }; if (v.cid === ctx.cid) return { err: 'own' };
    if (!this.open(v)) return { err: 'closed' }; if (!this.near(ctx.pos)) return { err: 'far' }; return { v };
  }
  op_vdbuy(d, a, ctx) {
    const { v, err } = this.other(ctx, a); if (err) return { err };
    const l = v.sell.find(x => x.u === int(a.u)); if (!l) return { err: 'gone' };
    const q = IT[l.b.id].st ? Math.max(1, Math.min(int(a.q) || 1, l.n)) : 1, tot = q * l.p; if (int(d.gold) < tot) return { err: 'gold' }; if (!this.fits(d, l.b)) return { err: 'full' };
    d.gold = int(d.gold) - tot; this.toBag(d, l.b, q); l.n -= q; if (l.n <= 0) v.sell.splice(v.sell.indexOf(l), 1);
    v.g = (v.g || 0) + tot; this.hist(v, `판매 ${IT[l.b.id].n}${q > 1 ? ' ×' + q : ''} → ${ctx.nm || '모험가'}`, tot); this.store(v); if (ctx.st) ctx.st.trade(ctx.srv, l.b.id, q, tot, 'stall', v.cid, ctx.cid);
    return { r: { q, tot, st: this.pub(v) } };
  }
  op_vdss(d, a, ctx) {
    const { v, err } = this.other(ctx, a); if (err) return { err };
    const o = v.buy.find(x => x.id === String(a.id || '')); if (!o) return { err: 'gone' };
    const max = Math.min(o.n, Math.floor(o.esc / o.p), a.n ? int(a.n) : Infinity), n = Math.min(max, E.have(d, o.id)); if (n < 1) return { err: 'none' };
    E.take(d, o.id, n); const g = n * o.p; d.gold = int(d.gold) + g; o.n -= n; o.esc -= g;
    if (o.n <= 0 || o.esc < o.p) { v.g = (v.g || 0) + o.esc; v.buy.splice(v.buy.indexOf(o), 1); }
    const it = v.got.find(x => x.id === o.id); if (it) it.n += n; else v.got.push({ id: o.id, n });
    this.hist(v, `매입 ${IT[o.id].n} ×${n} ← ${ctx.nm || '모험가'}`, -g); this.store(v); if (ctx.st) ctx.st.trade(ctx.srv, o.id, n, g, 'stall', ctx.cid, v.cid);
    return { r: { n, g, st: this.pub(v) } };
  }
}
module.exports = { Stall, VDT, PERMIT };
