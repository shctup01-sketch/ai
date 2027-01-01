'use strict';
// 한 주 몫: 온 땅을 합쳐 한 주에 풀리는 강화 주문서의 장수 (weekly.js Q). 지난주에 잡힌 수로 셈한 장수가 이보다 많으면 그만큼 덜 나온다
const { Q } = require('./weekly'), N0 = { D: Q.D, Z: Q.Z }, KEY = '#', F = { D: ['무기 강화 주문서', 0, 100000], Z: ['방어구 강화 주문서', 0, 100000] }, num = n => n.toLocaleString('en-US');
class OwnWeek {
  constructor() { this.name = '한 주 몫'; }
  has(k) { return k === KEY; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f]; if (!Number.isInteger(n) || n < F[f][1] || n > F[f][2]) return null; o[f] = n; } return o; }
  check(next, ch) { const warn = []; for (const c of ch) for (const f in F) if (c.v[f] > 3 * N0[f]) warn.push(`${F[f][0]}가 한 주에 ${num(c.v[f])}장까지 풀려요. 처음 값은 ${num(N0[f])}장이에요. 강화한 장비가 빨리 흔해져요.`); else if (!c.v[f]) warn.push(`${F[f][0]}가 일반 몬스터에게서 나오지 않게 돼요.`); return { err: [], warn }; }
  val(k, v) { return Object.keys(F).map(f => `${F[f][0]} ${num(v[f])}장`).join(', '); }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  apply(map) { Object.assign(Q, N0, map.get(KEY)); }
  pub() { return undefined; }   /* the page is not told */
  view() { return { rev: this.own.rev, key: KEY, F, n: this.own.cur('week', KEY), n0: this.def() }; }
}
module.exports = { OwnWeek };
