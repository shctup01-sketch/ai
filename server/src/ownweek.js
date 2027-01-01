'use strict';
// 한 사람 몫: 지난 7일에 한 시간 넘게 사냥한 사람 하나 앞에 한 주에 풀리는 강화 주문서의 장수 (weekly.js PER). 사람 수를 곱한 것이 서버 전체의 한 주 몫이고,
// 지난주에 잡힌 수로 셈한 장수가 그보다 많으면 그만큼 덜 나온다
const { PER, LOW, shareOf } = require('./weekly'), KIND = { d: 'D', z: 'Z' }, N0 = { d: PER.D, z: PER.Z }, KEY = '#', F = { d: ['무기 강화 주문서', 0, 100, 0.01], z: ['방어구 강화 주문서', 0, 100, 0.01] }, num = n => n.toLocaleString('en-US');
class OwnWeek {
  constructor({ weekly, now } = {}) { this.name = '한 사람 몫'; this.weekly = weekly; this.now = now || Date.now; }
  heads() { return this.weekly ? this.weekly.heads('draen', this.now()) : 0; }
  has(k) { return k === KEY; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f]; if (typeof n !== 'number' || !(n >= F[f][1] && n <= F[f][2]) || Math.abs(n * 100 - Math.round(n * 100)) > 1e-6) return null; o[f] = Math.round(n * 100) / 100; } return o; }
  check(next, ch) { const warn = [], n = this.heads(); for (const c of ch) for (const f in F) if (c.v[f] > 3 * N0[f]) warn.push(`${F[f][0]}가 한 사람 앞에 한 주 ${c.v[f]}장까지 풀려요 (지금 ${num(n)}명이면 ${num(Math.max(LOW[KIND[f]], Math.round(n * c.v[f])))}장). 처음 값은 ${N0[f]}장이에요. 강화한 장비가 빨리 흔해져요.`); else if (!c.v[f]) warn.push(`${F[f][0]}가 일반 몬스터에게서 나오지 않게 돼요.`); return { err: [], warn }; }
  val(k, v) { return Object.keys(F).map(f => `${F[f][0]} ${v[f]}장`).join(', '); }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  apply(map) { const v = Object.assign({}, N0, map.get(KEY)); for (const f in KIND) PER[KIND[f]] = v[f]; }
  pub() { return undefined; }   /* the page is not told */
  view() { const n = this.heads(); return { rev: this.own.rev, key: KEY, F, n: this.own.cur('week', KEY), n0: this.def(), heads: n, low: { d: LOW.D, z: LOW.Z }, wk: { d: shareOf('D', n), z: shareOf('Z', n) } }; }
}
module.exports = { OwnWeek };
