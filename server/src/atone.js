'use strict';
// 속죄의 두루마리: 속죄의 제단 앞에서 한 장을 태우면 성향이 오른다. 0을 넘지 않는다.
//   atlook         지금 태울 수 있나: { al, n, up, day, left, why, m }  (why: 못 태우는 까닭, 없으면 태울 수 있다)
//   atone          한 장을 태운다. 아래 차례로 보고, 모두 맞으면 한 장이 없어지고 성향이 저장된다. 화면이 보낸 값은 쓰지 않는다
//     altar 제단 앞인가 → at_none 지울 죄가 있나 → at_war 보라 이름이거나 사람과 싸운 지 얼마 안 됐나 → at_hand 사람을 쓰러뜨린 지 얼마 안 됐나 → at_day 오늘 몫이 남았나 → at_item 물건이 있나
// 운영실(kind 'aton')에서 값, 풀리는 양, 하루와 한 주 장수를 바꾼다. 처음 값은 index.html CSP와 아래 N0.
const E = require('./econ'), { GD, CSP } = E, KST = 9 * 3600e3, DAY = 86400e3, ID = 'c_aton', R = 4, FIGHT = 60;
const ALTAR = GD.ALTAR || { p: [0, 0], on: 0 }, SHOP = (CSP || {}).aton || { pr: 2000, wk: 3 }, N0 = { pr: SHOP.pr, up: 3000, day: 1, wk: SHOP.wk }, N = Object.assign({}, N0);
const F = { pr: ['파는 값 (캐시)', 1, 100000], up: ['한 장에 오르는 성향', 1, 32767], day: ['하루에 태울 수 있는 장수', 1, 20], wk: ['한 주에 살 수 있는 장수', 1, 50] };
const dayNo = t => Math.floor((t + KST) / DAY);

class Atone {
  // live: who stands where, whose name is purple, who fought a person when (live.js)
  constructor({ live, now, cfg } = {}) { this.live = live || null; this.now = now || Date.now; const n = (k, d) => { const v = +(cfg || {})[k]; return Number.isFinite(v) && v >= 0 ? v : d; }; this.wait = n('PVP_ATONE_WAIT', 600); }
  used(d) { const s = d._sv || {}; return s.atD === dayNo(this.now()) ? E.int(s.atN) : 0; }
  // why not (null: it may be burnt)
  why(d, ctx) { const s = d._sv || {}, t = this.now(), q = ctx.pos, al = Math.round(+s.al || 0); if (!ALTAR.on || !q || Math.hypot(q[0] - ALTAR.p[0], q[1] - ALTAR.p[1]) > R) return { err: 'altar' };
    if (al >= 0) return { err: 'at_none' }; const w = this.live && this.live.warOf ? this.live.warOf(ctx.cid) : { pu: 0, t: 1e9 }; if (w.pu || w.t < FIGHT) return { err: 'at_war' };
    const since = (t - (+s.pkT || 0)) / 1000; if (since < this.wait) return { err: 'at_hand', m: Math.max(1, Math.ceil((this.wait - since) / 60)) }; if (this.used(d) >= N.day) return { err: 'at_day' }; if (E.have(d, ID) < 1) return { err: 'at_item' }; return null; }
  op_atlook(d, a, ctx) { const w = this.why(d, ctx); return { r: Object.assign({ al: Math.round(+(d._sv || {}).al || 0), n: E.have(d, ID), up: N.up, day: N.day, left: Math.max(0, N.day - this.used(d)) }, w ? { why: w.err, m: w.m } : null) }; }
  op_atone(d, a, ctx) { const w = this.why(d, ctx); if (w) return w; const s = d._sv, was = Math.round(+s.al || 0), al = Math.min(0, was + N.up), n = this.used(d); E.take(d, ID, 1); s.al = al; s.atD = dayNo(this.now()); s.atN = n + 1; ctx.al = al; return { r: { al, was, n: E.have(d, ID) } }; }
}

const KEY = '#', num = n => n.toLocaleString('en-US');
class OwnAton {
  constructor() { this.name = '속죄의 두루마리'; }
  has(k) { return k === KEY; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f], [, a, b] = F[f]; if (!Number.isInteger(n) || n < a || n > b) return null; o[f] = n; } return o; }
  check(next, ch) { const warn = []; for (const c of ch) { const v = c.v; if (v.up * v.day > 2 * N0.up * N0.day) warn.push(`하루에 오를 수 있는 성향이 ${num(v.up * v.day)}이에요. 처음 값으로는 ${num(N0.up * N0.day)}이에요. 사람을 쓰러뜨리고 돈으로 씻기가 쉬워져요.`); if (v.wk < v.day) warn.push('한 주에 살 수 있는 장수가 하루에 태울 수 있는 장수보다 적어요.'); } return { err: [], warn }; }
  val(k, v) { return `${num(v.pr)} 캐시, 성향 +${num(v.up)}, 하루 ${v.day}장, 한 주 ${v.wk}장`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  apply(map) { Object.assign(N, N0, map.get(KEY)); this.set = map.has(KEY); if ((CSP || {}).aton) { CSP.aton.pr = N.pr; CSP.aton.wk = N.wk; } }
  pub() { return this.set ? Object.assign({}, N) : undefined; }
  view() { return { rev: this.own.rev, key: KEY, F, n: this.own.cur('aton', KEY), n0: this.def(), on: ALTAR.on ? 1 : 0 }; }
}
module.exports = { Atone, OwnAton, ALTAR, N0, ID };
