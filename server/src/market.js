'use strict';
// 거래소: one shared market per realm. A listing holds the item itself (taken out of the seller's save when it goes up), its
// price per piece and what has sold; the buyer pays the price, the seller's share (less the 5% fee) waits on the listing
// until they collect it. Listings run for a day; an expired one gives its item back when the seller takes it down.
const E = require('./econ');
const { IT } = E, { int } = E;
const MKFEE = 0.05, MKMAX = 10, MKDUR = 864e5, SHOWN = 200;   // as the client (index.html MKFEE, MKMAX, MKDUR)

// take what a bag cell holds out of the save, for a listing or a stall: a.c is the client's cell key ('c_<id>' for the counted
// stacks, 'b<i>' for a bag slot, a.id the item it should be), a.n how many. Only what has a value can be traded
const worth = id => IT[id].sv > 0 || IT[id].pr > 0 || IT[id].k === 'mat' || !!IT[id].ar, T0 = new Set(Object.keys(IT).filter(worth));   /* the owner may set a shop price to nothing: it can still change hands */
const tradable = id => !!IT[id] && (T0.has(id) || worth(id));
function takeCell(d, a) {
  const c = String(a.c || ''); let b, n;
  if (c.startsWith('c_')) { const id = c.slice(2); if (!E.GD.CNT[id]) return { err: 'bad_cell' }; if (!tradable(id)) return { err: 'no_trade' }; n = Math.min(int(a.n) || 1, E.cGet(d, id)); if (n < 1) return { err: 'none' }; E.cSet(d, id, E.cGet(d, id) - n); b = { id, n }; }
  else { const i = int(+c.slice(1)), o = (d.bag || [])[i]; if (!/^b\d+$/.test(c) || !o || !IT[o.id] || (a.id && a.id !== o.id)) return { err: 'bad_cell' }; if (!tradable(o.id)) return { err: 'no_trade' }; const it = IT[o.id];
    if (it.st) { n = Math.max(1, Math.min(int(a.n) || 1, int(o.n) || 1)); if (int(o.n) > n) o.n = int(o.n) - n; else d.bag.splice(i, 1); b = { id: o.id, n }; }
    else { n = 1; d.bag.splice(i, 1); b = Object.assign({}, o); delete b.u; delete b.tw; } }
  return { b, n };
}

class Market {
  constructor(db, now) {
    this.now = now || Date.now; const d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS market (u INTEGER PRIMARY KEY AUTOINCREMENT, srv TEXT NOT NULL, cid TEXT NOT NULL, s TEXT NOT NULL,
      b TEXT NOT NULL, n INTEGER NOT NULL, n0 INTEGER NOT NULL, p INTEGER NOT NULL, t INTEGER NOT NULL, st INTEGER NOT NULL DEFAULT 0, g INTEGER NOT NULL DEFAULT 0);
      CREATE INDEX IF NOT EXISTS market_srv ON market(srv, st, t); CREATE INDEX IF NOT EXISTS market_cid ON market(cid);`);
    const q = s => d.prepare(s);
    this.q = { open: q('SELECT * FROM market WHERE srv = ? AND st = 0 AND t > ? AND cid != ? ORDER BY t DESC LIMIT ' + SHOWN), mine: q('SELECT * FROM market WHERE cid = ? ORDER BY t'),
      get: q('SELECT * FROM market WHERE u = ?'), add: q('INSERT INTO market (srv, cid, s, b, n, n0, p, t) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'),
      sold: q('UPDATE market SET n = ?, st = ?, g = g + ?, b = ? WHERE u = ?'), del: q('DELETE FROM market WHERE u = ?'), col: q('UPDATE market SET g = 0 WHERE cid = ?'), gone: q('DELETE FROM market WHERE cid = ? AND st = 1 AND g = 0'),
      exp: q('UPDATE market SET st = 2 WHERE st = 0 AND t <= ?') };
  }
  row(r) { return { u: r.u, b: JSON.parse(r.b), n: r.n, n0: r.n0, p: r.p, s: r.s, t: r.t, st: r.st, g: r.g }; }
  list(srv, cid) { this.q.exp.run(this.now() - MKDUR); return { L: this.q.open.all(srv, this.now() - MKDUR, cid).map(r => this.row(r)), mine: this.q.mine.all(cid).map(r => this.row(r)) }; }
  // ops (d = the character's save, already guarded; ctx = { cid, srv, nm })
  op_mkls(d, a, ctx) { return { r: this.list(ctx.srv, ctx.cid) }; }
  op_mklist(d, a, ctx) {
    const p = int(a.p); if (!(p >= 1 && p <= 2e9)) return { err: 'bad_price' };
    if (this.q.mine.all(ctx.cid).length >= MKMAX) return { err: 'max' };
    const t = takeCell(d, a); if (t.err) return t; const { b, n } = t;
    const r = this.q.add.run(ctx.srv, ctx.cid, ctx.nm, JSON.stringify(b), n, n, p, this.now()); return { r: { u: Number(r.lastInsertRowid), b, n, p } };
  }
  op_mkbuy(d, a, ctx) {
    const l = this.q.get.get(int(a.u)); if (!l || l.srv !== ctx.srv || l.st !== 0 || l.t + MKDUR <= this.now()) return { err: 'gone' }; if (l.cid === ctx.cid) return { err: 'own' };
    const b = JSON.parse(l.b), it = IT[b.id], q = it.st ? Math.max(1, Math.min(int(a.q) || 1, l.n)) : 1, tot = l.p * q; if (int(d.gold) < tot) return { err: 'gold' };
    if (!(E.GD.CNT[b.id] || (it.st && E.have(d, b.id) > 0)) && E.bagUsed(d) >= E.bagN(d)) return { err: 'full' };
    d.gold = int(d.gold) - tot; if (it.st) E.give(d, b.id, q); else { const o = Object.assign({}, b); delete o.n; d.bag.push(o); }
    const left = l.n - q; if (it.st) b.n = left; this.q.sold.run(left, left <= 0 ? 1 : 0, Math.floor(q * l.p * (1 - MKFEE)), JSON.stringify(b), l.u);
    if (ctx.st) { ctx.st.trade(ctx.srv, b.id, q, tot, 'market', l.cid, ctx.cid); ctx.st.ruen(ctx.srv, 'mkfee', -(tot - Math.floor(q * l.p * (1 - MKFEE)))); }
    return { r: { u: l.u, q, tot, s: l.s } };
  }
  op_mkcan(d, a, ctx) {
    const l = this.q.get.get(int(a.u)); if (!l || l.cid !== ctx.cid) return { err: 'gone' }; if (l.st === 1) return { err: 'sold' };
    const b = JSON.parse(l.b); if (!(E.GD.CNT[b.id] || (IT[b.id].st && E.have(d, b.id) > 0)) && E.bagUsed(d) >= E.bagN(d)) return { err: 'full' };
    if (IT[b.id].st) E.give(d, b.id, l.n); else { const o = Object.assign({}, b); delete o.n; d.bag.push(o); }
    d.gold = int(d.gold) + l.g; this.q.del.run(l.u); return { r: { u: l.u, g: l.g, b, n: l.n, st: l.st } };
  }
  op_mkcol(d, a, ctx) { const g = this.q.mine.all(ctx.cid).reduce((x, r) => x + r.g, 0); if (!g) return { err: 'none' }; d.gold = int(d.gold) + g; this.q.col.run(ctx.cid); this.q.gone.run(ctx.cid); return { r: { g } }; }
}
module.exports = { Market, MKFEE, MKMAX, MKDUR, takeCell, tradable };
