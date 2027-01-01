'use strict';
// 1:1 교환 between two players on a realm. A player puts up a request on the realm's board (with a short note); another asks
// to trade with them, and once it is accepted both lay out goods and 루엔, press 확인 (lock) and then 교환. When both have
// pressed 교환 the swap happens in one go, checked again against both saves. Any change to an offer takes both locks off.
// Boards and sessions are short-lived and live in memory: a server restart ends them, which only cancels trades.
const E = require('./econ');
const { tradable } = require('./market');
const { IT } = E, { int } = E;
const POST_T = 30 * 6e4, SES_T = 10 * 6e4, MAXIT = 8, NOTE = 40;

// a piece of gear as it is (without the client's bookkeeping), to find it again in a bag
const gearKey = b => { const o = {}; for (const k of Object.keys(b).sort()) if (k !== 'u' && k !== 'tw' && k !== 'n' && k !== 'by') o[k] = b[k]; return JSON.stringify(o); };
// is all of it there at once? Pieces of gear are counted, each kind against as many as lie in the bag
const holds = (d, L) => { const n = new Map(); for (const o of L) if (!IT[o.b.id].st) { const k = gearKey(o.b); n.set(k, (n.get(k) || 0) + 1); }
  for (const b of Array.isArray(d.bag) ? d.bag : []) if (b && IT[b.id] && !IT[b.id].st) { const k = gearKey(b); if (n.has(k)) n.set(k, n.get(k) - 1); }
  return [...n.values()].every(v => v <= 0) && L.every(o => !IT[o.b.id].st || E.have(d, o.b.id) >= o.n); };

class Trade {
  constructor(db, { now, online } = {}) {
    this.db = db; this.now = now || Date.now; this.online = online || (() => true);
    this.posts = new Map(); this.ses = new Map(); this.by = new Map(); this.notes = new Map(); this.n = 0;
  }
  sweep() {
    const t = this.now();
    for (const [cid, p] of this.posts) if (t - p.t > POST_T || !this.online(cid)) this.posts.delete(cid);
    for (const s of this.ses.values()) if (t - s.t > SES_T || !this.online(s.a.cid) || !this.online(s.b.cid)) this.end(s, '교환이 취소되었습니다');
  }
  side(d, ctx) { return { cid: ctx.cid, nm: ctx.nm || '', ch: ctx.ch || '', c: ctx.tag || E.tagOf(ctx.ch, d.job), lv: int(d.lv), it: [], g: 0, lk: 0, ok: 0 }; }
  mine(cid) { const s = this.ses.get(this.by.get(cid)); if (!s) return null; return { s, me: s.a.cid === cid ? s.a : s.b, you: s.a.cid === cid ? s.b : s.a }; }
  end(s, why, by) { this.ses.delete(s.id); for (const x of [s.a, s.b]) { this.by.delete(x.cid); if (why && x.cid !== by) this.notes.set(x.cid, why); } }
  pub(x) { return { nm: x.nm, c: x.c || E.tagOf(x.ch), lv: x.lv, it: x.it.map(o => ({ b: o.b, n: o.n })), g: x.g, lk: x.lk, ok: x.ok }; }
  view(cid) {
    const m = this.mine(cid); if (!m) return null; const { s, me, you } = m;
    return { id: s.id, st: s.st, asker: s.a.cid === cid ? 1 : 0, me: this.pub(me), you: this.pub(you) };
  }
  res(cid, extra) { const o = Object.assign({ s: this.view(cid) }, extra || {}); const n = this.notes.get(cid); if (n) { o.note = n; this.notes.delete(cid); } return { r: o }; }

  op_trls(d, a, ctx) {
    this.sweep(); const mp = this.posts.get(ctx.cid); if (mp) mp.t = this.now();
    const L = [...this.posts.values()].filter(p => p.srv === ctx.srv && p.cid !== ctx.cid).map(p => ({ cid: p.cid, nm: p.nm, c: p.c || E.tagOf(p.ch), lv: p.lv, m: p.m, busy: this.by.has(p.cid) ? 1 : 0 }));
    return this.res(ctx.cid, { L, mine: mp ? { m: mp.m } : null });
  }
  op_trpost(d, a, ctx) { const m = String(a.m || '').replace(/[<>]/g, '').trim().slice(0, NOTE); this.posts.set(ctx.cid, { cid: ctx.cid, srv: ctx.srv, nm: ctx.nm || '', ch: ctx.ch || '', c: ctx.tag || E.tagOf(ctx.ch, d.job), lv: int(d.lv), m, t: this.now() }); return this.op_trls(d, a, ctx); }
  op_trunpost(d, a, ctx) { this.posts.delete(ctx.cid); return this.op_trls(d, a, ctx); }
  op_trask(d, a, ctx) {
    this.sweep(); const p = this.posts.get(String(a.cid || '')); if (!p || p.srv !== ctx.srv) return { err: 'gone' }; if (p.cid === ctx.cid) return { err: 'own' };
    if (this.by.has(ctx.cid)) return { err: 'busy_me' }; if (this.by.has(p.cid)) return { err: 'busy' };
    const id = 't' + (++this.n), s = { id, srv: ctx.srv, st: 'ask', t: this.now(), a: this.side(d, ctx), b: { cid: p.cid, nm: p.nm, ch: p.ch, c: p.c, lv: p.lv, it: [], g: 0, lk: 0, ok: 0 } };
    this.ses.set(id, s); this.by.set(ctx.cid, id); this.by.set(p.cid, id); return this.res(ctx.cid);
  }
  op_tracc(d, a, ctx) { const m = this.mine(ctx.cid); if (!m || m.s.st !== 'ask' || m.s.a.cid === ctx.cid) return { err: 'gone' }; m.s.st = 'open'; m.s.t = this.now(); m.me.lv = int(d.lv); return this.res(ctx.cid); }
  op_trno(d, a, ctx) { const m = this.mine(ctx.cid); if (m) this.end(m.s, m.s.st === 'ask' && m.s.a.cid !== ctx.cid ? '상대가 교환을 거절했습니다' : '상대가 교환을 취소했습니다', ctx.cid); return this.res(ctx.cid); }
  // my offer: cells of my bag (as the client names them) and 루엔, checked against my save now and again at the swap
  op_trset(d, a, ctx) {
    const m = this.mine(ctx.cid); if (!m || m.s.st !== 'open') return { err: 'gone' };
    const L = Array.isArray(a.it) ? a.it.slice(0, MAXIT) : [], it = [], g = a.g, whole = v => Number.isSafeInteger(v) && v >= 0, one = o => /^b\d+$/.test(String(o.c)) && (b => b && IT[b.id] && !IT[b.id].st)((d.bag || [])[+String(o.c).slice(1)]);
    if (!whole(g) || L.some(o => !o || !(one(o) && o.n === undefined) && (!whole(o.n) || o.n < 1))) { m.me.lk = m.me.ok = m.you.ok = 0; return { err: 'num' }; } if (g > int(d.gold)) return { err: 'gold' };   /* numbers that are none are not taken for others: the offer stays as it was, without its lock */
    for (const o of L) {
      const c = String(o && o.c || ''); let b, n;
      if (c.startsWith('c_')) { const id = c.slice(2); if (!E.GD.CNT[id]) return { err: 'bad_cell' }; b = { id }; n = int(o.n); }
      else { const x = /^b(\d+)$/.exec(c) && (d.bag || [])[int(+c.slice(1))]; if (!x || !IT[x.id] || (o.id && o.id !== x.id)) return { err: 'bad_cell' }; if (IT[x.id].st) { b = { id: x.id }; n = int(o.n); } else { b = Object.assign({}, x); delete b.u; delete b.tw; delete b.n; n = 1; } }
      if (!tradable(b.id)) return { err: 'no_trade' }; if (!(n >= 1)) return { err: 'none' };
      const same = it.find(y => IT[b.id].st ? y.b.id === b.id : false); if (same) same.n += n; else it.push({ b, n });
    }
    if (!holds(d, it)) return { err: 'none' };
    m.me.it = it; m.me.g = g; m.s.t = this.now(); for (const x of [m.me, m.you]) { x.lk = 0; x.ok = 0; } return this.res(ctx.cid);
  }
  op_trlock(d, a, ctx) { const m = this.mine(ctx.cid); if (!m || m.s.st !== 'open') return { err: 'gone' }; m.me.lk = a.on ? 1 : 0; if (!m.me.lk) { m.me.ok = 0; m.you.ok = 0; } m.s.t = this.now(); return this.res(ctx.cid); }
  // 교환: when both have locked and pressed it, the goods change hands
  op_trok(d, a, ctx) {
    const m = this.mine(ctx.cid); if (!m || m.s.st !== 'open') return { err: 'gone' }; if (!m.me.lk || !m.you.lk) return { err: 'not_locked' };
    m.me.ok = 1; m.s.t = this.now(); if (!m.you.ok) return this.res(ctx.cid);
    const row = this.db.char(m.you.cid); if (!row) { this.end(m.s, '교환이 취소되었습니다'); return { err: 'gone' }; }
    const yd = JSON.parse(row.data), why = this.swap(d, m.me, yd, m.you);
    if (why) { this.end(m.s, '교환할 물건이 바뀌어 교환이 취소되었습니다', ctx.cid); return { err: why }; }
    yd._sv = yd._sv || {}; yd._sv.gs = (yd._sv.gs || 0) + 1; this.db.saveChar(row.acc, row.cid, yd);
    const got = m.you.it.map(o => ({ b: o.b, n: o.n })), gave = m.me.it.map(o => ({ b: o.b, n: o.n }));
    if (ctx.st) { for (const o of gave) ctx.st.trade(ctx.srv, o.b.id, o.n || 1, 0, 'trade', ctx.cid, m.you.cid); for (const o of got) ctx.st.trade(ctx.srv, o.b.id, o.n || 1, 0, 'trade', m.you.cid, ctx.cid);
      if (m.me.g) ctx.st.trade(ctx.srv, 'gold', 1, m.me.g, 'trade', ctx.cid, m.you.cid); if (m.you.g) ctx.st.trade(ctx.srv, 'gold', 1, m.you.g, 'trade', m.you.cid, ctx.cid); }
    this.notes.set(m.you.cid, { done: 1, nm: m.me.nm, got: gave, g: m.me.g, gave: got, gg: m.you.g });
    this.end(m.s); return this.res(ctx.cid, { done: { nm: m.you.nm, got, g: m.you.g, gave, gg: m.me.g } });
  }
  // both sides checked first (goods, 루엔, room in the bag after what leaves), then moved; nothing moves if either fails
  swap(xd, X, yd, Y) {
    const has = (d, s) => int(d.gold) >= s.g && holds(d, s.it);
    if (!has(xd, X) || !has(yd, Y)) return 'changed';
    const room = (d, out, inn) => {
      let used = E.bagUsed(d); const ids = new Set();
      for (const o of out) if (!IT[o.b.id].st) used--; else if (!E.GD.CNT[o.b.id] && E.have(d, o.b.id) === o.n) used--;
      for (const o of inn) { if (E.GD.CNT[o.b.id]) continue; if (!IT[o.b.id].st) used++; else if ((E.have(d, o.b.id) - (out.find(x => x.b.id === o.b.id) || { n: 0 }).n) <= 0 && !ids.has(o.b.id)) { used++; ids.add(o.b.id); } }
      return used <= E.bagN(d);
    };
    if (!room(xd, X.it, Y.it)) return 'full'; if (!room(yd, Y.it, X.it)) return 'full_you';
    const out = (d, s) => { for (const o of s.it) { if (IT[o.b.id].st) E.take(d, o.b.id, o.n); else { const i = d.bag.findIndex(b => b && b.id === o.b.id && gearKey(b) === gearKey(o.b)); d.bag.splice(i, 1); } } d.gold = int(d.gold) - s.g; };
    const inn = (d, s) => { for (const o of s.it) { if (IT[o.b.id].st) E.give(d, o.b.id, o.n); else { if (!Array.isArray(d.bag)) d.bag = []; d.bag.push(Object.assign({}, o.b)); } } d.gold = int(d.gold) + s.g; };
    out(xd, X); out(yd, Y); inn(xd, Y); inn(yd, X); return null;
  }
}
module.exports = { Trade };
