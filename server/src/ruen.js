'use strict';
// 루엔 쓰는 곳: 도감에 바칠 때의 값과 함께 켜는 화톳불의 값. 운영실(kind 'ruen', key '#')에서 바꾼다.
const N0 = { of: 3000, step: 1000, day: 10000, goal: 100000 }, RUEN = Object.assign({}, N0), KEY = '#', num = n => n.toLocaleString('en-US');
const F = { of: ['도감에 물건 하나를 바칠 때 내는 루엔', 0, 1000000], step: ['화톳불에 한 번에 보태는 루엔', 100, 100000], day: ['한 사람이 하루에 보탤 수 있는 루엔', 100, 1000000], goal: ['화톳불이 켜지는 루엔 (서버 모두 합쳐)', 1000, 100000000] };
class OwnRuen {
  constructor() { this.name = '루엔 쓰는 곳'; }
  has(k) { return k === KEY; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f], [, a, b] = F[f]; if (!Number.isInteger(n) || n < a || n > b) return null; o[f] = n; } return o; }
  check(next, ch) { const err = [], warn = []; for (const { v } of ch) { if (v.day < v.step) err.push('하루에 보탤 수 있는 루엔이 한 번에 보태는 루엔보다 적어요. 아무도 보탤 수 없게 돼요.'); else { if (v.day % v.step) warn.push(`하루 몫이 한 번 값으로 나누어떨어지지 않아요. 실제로는 ${num(v.day - v.day % v.step)}루엔까지만 보탤 수 있어요.`); const n = Math.ceil(v.goal / (v.day - v.day % v.step)); if (n === 1) warn.push('한 사람이 혼자 켤 수 있어요.'); } } return { err, warn }; }
  val(k, v) { return `도감 ${num(v.of)}루엔, 화톳불 한 번 ${num(v.step)}, 하루 ${num(v.day)}, 목표 ${num(v.goal)}`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  apply(map) { Object.assign(RUEN, N0, map.get(KEY)); this.set = map.has(KEY); }
  pub() { return this.set ? Object.assign({}, RUEN) : undefined; }
  view() { return { rev: this.own.rev, key: KEY, F, n: this.own.cur('ruen', KEY), n0: this.def() }; }
}
module.exports = { RUEN, N0, OwnRuen };
