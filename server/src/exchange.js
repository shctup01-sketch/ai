'use strict';
// 다이아 거래소: the one exchange left - players sell 다이아 (the account's cash) to each other for 루엔, at prices they set.
//   · 다이아 go in lots of 100; the price is 루엔 for one lot.
//   · the house takes 5% of the 다이아 traded, from the seller: an order for n holds n + 5% back, and what does not sell
//     comes back whole when the order is taken down.
//   · the buyer pays 루엔 and has the 다이아 at once; the seller's 루엔 wait on the order until collected.
//   · an account trades at most DXDAY 다이아 a day (sold and bought together), and not at all in its first DXAGE days.
const E = require('./econ'), { int } = E;
const DXLOT = 100, DXFEE = 0.05, DXMAX = 5, DXDAY = 20000, DXAGE = 7 * 864e5, DXDUR = 3 * 864e5, SHOWN = 100, PMAX = 2e9;
const fee = n => Math.round(n * DXFEE), dayOf = t => Math.floor((t + 9 * 3600e3) / 864e5);   // a day turns at midnight in Seoul

class Exchange {
  constructor(db, now) {
    this.now = now || Date.now; const d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS dx (u INTEGER PRIMARY KEY AUTOINCREMENT, srv TEXT NOT NULL, acc TEXT NOT NULL, cid TEXT NOT NULL, s TEXT NOT NULL,
      n INTEGER NOT NULL, n0 INTEGER NOT NULL, p INTEGER NOT NULL, t INTEGER NOT NULL, g INTEGER NOT NULL DEFAULT 0);
      CREATE INDEX IF NOT EXISTS dx_srv ON dx(srv, p); CREATE INDEX IF NOT EXISTS dx_acc ON dx(acc);
      CREATE TABLE IF NOT EXISTS dx_day (acc TEXT NOT NULL, day INTEGER NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (acc, day));`);
    const q = s => d.prepare(s);
    this.q = { open: q('SELECT * FROM dx WHERE srv = ? AND n > 0 AND t > ? AND acc != ? ORDER BY p, t LIMIT ' + SHOWN), mine: q('SELECT * FROM dx WHERE acc = ? AND srv = ? ORDER BY t'), get: q('SELECT * FROM dx WHERE u = ?'),
      add: q('INSERT INTO dx (srv, acc, cid, s, n, n0, p, t) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'), sold: q('UPDATE dx SET n = n - ?, g = g + ? WHERE u = ?'), del: q('DELETE FROM dx WHERE u = ?'),
      col: q('UPDATE dx SET g = 0 WHERE acc = ? AND srv = ?'), gone: q('DELETE FROM dx WHERE acc = ? AND srv = ? AND n = 0 AND g = 0'),
      day: q('SELECT n FROM dx_day WHERE acc = ? AND day = ?'), dayAdd: q('INSERT INTO dx_day (acc, day, n) VALUES (?, ?, ?) ON CONFLICT (acc, day) DO UPDATE SET n = n + excluded.n'), dayOld: q('DELETE FROM dx_day WHERE day < ?') };
  }
  row(r) { return { u: r.u, n: r.n, n0: r.n0, p: r.p, s: r.s, t: r.t, g: r.g, old: r.t + DXDUR <= this.now() ? 1 : 0 }; }
  used(acc) { const r = this.q.day.get(acc, dayOf(this.now())); return r ? r.n : 0; }
  // why this account may not trade now (null: it may)
  bar(ctx, n) { const wait = int(ctx.born) + DXAGE - this.now(); if (!ctx.acc) return { err: 'no_acc' }; if (wait > 0) return { err: 'dx_new', wait }; if (this.used(ctx.acc) + n > DXDAY) return { err: 'dx_day', left: Math.max(0, DXDAY - this.used(ctx.acc)) }; return null; }
  info(ctx) { return { L: this.q.open.all(ctx.srv, this.now() - DXDUR, ctx.acc || '').map(r => this.row(r)), mine: this.q.mine.all(ctx.acc || '', ctx.srv).map(r => this.row(r)), used: ctx.acc ? this.used(ctx.acc) : 0, cap: DXDAY, wait: Math.max(0, int(ctx.born) + DXAGE - this.now()), lot: DXLOT, fee: DXFEE, max: DXMAX }; }
  op_dxls(d, a, ctx) { return { r: this.info(ctx) }; }
  op_dxsell(d, a, ctx) {
    const n = int(a.n), p = int(a.p); if (!(n >= DXLOT && n % DXLOT === 0 && n <= DXDAY)) return { err: 'bad_n' }; if (!(p >= 1 && p <= PMAX)) return { err: 'bad_price' };
    const b = this.bar(ctx, n); if (b) return b; if (this.q.mine.all(ctx.acc, ctx.srv).length >= DXMAX) return { err: 'max' };
    const hold = n + fee(n); if (ctx.cash < hold) return { err: 'cash', need: hold };
    ctx.setCash(ctx.cash - hold); ctx.cash -= hold; this.q.dayAdd.run(ctx.acc, dayOf(this.now()), n); this.q.dayOld.run(dayOf(this.now()) - 40);
    const r = this.q.add.run(ctx.srv, ctx.acc, ctx.cid, ctx.nm, n, n, p, this.now()); return { r: { u: Number(r.lastInsertRowid), n, p, hold } };
  }
  op_dxbuy(d, a, ctx) {
    const l = this.q.get.get(int(a.u)), n = int(a.n); if (!l || l.srv !== ctx.srv || l.n <= 0 || l.t + DXDUR <= this.now()) return { err: 'gone' }; if (l.acc === ctx.acc) return { err: 'own' };
    if (!(n >= DXLOT && n % DXLOT === 0)) return { err: 'bad_n' }; if (n > l.n) return { err: 'gone' }; const b = this.bar(ctx, n); if (b) return b;
    const tot = n / DXLOT * l.p; if (!(tot <= Number.MAX_SAFE_INTEGER) || int(d.gold) < tot) return { err: 'gold' };
    d.gold = int(d.gold) - tot; ctx.setCash(ctx.cash + n); ctx.cash += n; this.q.sold.run(n, tot, l.u); this.q.dayAdd.run(ctx.acc, dayOf(this.now()), n);
    if (ctx.st && ctx.st.trade) ctx.st.trade(ctx.srv, '@dia', n, tot, 'dx', l.cid, ctx.cid);
    return { r: { u: l.u, n, tot, s: l.s } };
  }
  // take an order down: the 다이아 that did not sell come back with their share of the fee, and any 루엔 waiting on it are paid
  op_dxcan(d, a, ctx) {
    const l = this.q.get.get(int(a.u)); if (!l || l.acc !== ctx.acc || l.srv !== ctx.srv) return { err: 'gone' };
    const back = l.n + fee(l.n); if (back > 0) { ctx.setCash(ctx.cash + back); ctx.cash += back; } d.gold = int(d.gold) + l.g; this.q.del.run(l.u); return { r: { u: l.u, back, g: l.g } };
  }
  op_dxcol(d, a, ctx) { const g = this.q.mine.all(ctx.acc, ctx.srv).reduce((x, r) => x + r.g, 0); if (!g) return { err: 'none' }; d.gold = int(d.gold) + g; this.q.col.run(ctx.acc, ctx.srv); this.q.gone.run(ctx.acc, ctx.srv); return { r: { g } }; }
}
module.exports = { Exchange, DXLOT, DXFEE, DXMAX, DXDAY, DXAGE, DXDUR };
