'use strict';
// 직접 지정: 무기 강화로 얻는 치명타. key = '#' 하나, 값 = { a: 7~9강에서 1강마다, b: 10강에서, c: 11강부터 1강마다 (%), m: 지팡이는 그 몇 % }.
//   셈(critEn)은 게임 화면의 같은 이름과 같다 (index.html). 여러 값은 쌓인다: 처음 값이면 7강 1, 8강 2, 9강 3, 10강 5, 11강 7. 게임 안에는 이 말이 나오지 않는다.
const RULE = '#', N0 = { a: 1, b: 2, c: 2, m: 50 }, N = Object.assign({}, N0), TOP = 100;
const F = { a: ['7강부터 9강까지 1강마다', 0, 10, 0.1], b: ['10강이 될 때', 0, 20, 0.1], c: ['11강부터 1강마다', 0, 20, 0.1], m: ['지팡이는 칼과 활의', 0, 100, 1] };
/* %, two places behind the point */
const critEn = (wt, en, n = N) => Math.round(Math.min(TOP, ((Math.max(6, Math.min(9, en)) - 6) * n.a + (en > 9 ? n.b + (en - 10) * n.c : 0)) * (wt === 'staff' ? n.m / 100 : 1)) * 100) / 100;

class OwnCrit {
  constructor() { this.name = '강화로 얻는 치명타'; }
  has(k) { return k === RULE; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f], [, a, b, s] = F[f]; if (typeof n !== 'number' || !(n >= a && n <= b)) return null; const q = Math.round(n / s); if (Math.abs(q * s - n) > 1e-6) return null; o[f] = Math.round(q * s * 10) / 10; } return o; }
  check(next, ch) { const warn = []; for (const c of ch) { const x = critEn('s1', 15, c.v); if (x > 30) warn.push(`15강 칼과 활의 치명타가 ${x}%가 돼요. 처음 값으로는 ${critEn('s1', 15, N0)}%예요.`); } return { err: [], warn }; }
  val(k, v) { return `칼과 활 7강 ${critEn('s1', 7, v)}%, 9강 ${critEn('s1', 9, v)}%, 10강 ${critEn('s1', 10, v)}%, 11강 ${critEn('s1', 11, v)}% · 지팡이는 그 ${v.m}%`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  first(k) { return this.val(k, N0); }
  apply(map) { Object.assign(N, N0, map.get(RULE)); this.set = map.has(RULE); }
  pub() { return this.set ? Object.assign({}, N) : undefined; }
  view() { return { rev: this.own.rev, key: RULE, F, n: this.own.cur('crit', RULE), n0: this.def() }; }
}
module.exports = { OwnCrit, critEn, N0, F };
