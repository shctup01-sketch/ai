'use strict';
// 직접 지정: 마법사의 처음 두 마법과 8초마다 저절로 찾는 MP. key = '#' 하나, 값 = { fb, fd, fm, wb, wd, wm, ls, r1, r2 }.
//   파이어볼 2d6 + fb + 레벨/fd, MP fm · 프로스트 볼트 3d6 + wb + 레벨/wd, MP wm
//   레벨로 더해지는 몫은 ls레벨에서 멈춘다. 그 뒤로도 레벨의 8분의 1보다 낮아지지 않는다.
//   MP: 1~10레벨 r1, 11~19레벨은 둘 사이를 고르게, 20~29레벨 r2. 30레벨부터는 레벨로 늘어나는 몫을 따르되 r2보다 낮아지지 않는다.
// 셈은 게임 화면의 같은 이름과 같다 (index.html MGN, ownMage, mpUp).
const { GD } = require('./econ'), RULE = '#', N0 = { fb: 2, fd: 5, fm: 2, wb: 2, wd: 6, wm: 3, ls: 40, r1: 8, r2: 10 }, MAGE = Object.assign({}, N0);
const F = { fb: ['파이어볼 대미지에 더하는 수', 0, 50, 1], fd: ['파이어볼: 몇 레벨마다 대미지 +1', 1, 50, 1], fm: ['파이어볼 MP', 0, 100, 1], wb: ['프로스트 볼트 대미지에 더하는 수', 0, 50, 1], wd: ['프로스트 볼트: 몇 레벨마다 대미지 +1', 1, 50, 1], wm: ['프로스트 볼트 MP', 0, 100, 1], ls: ['두 마법이 레벨에 따라 세지는 것이 멈추는 레벨', 1, 100, 1], r1: ['1~10레벨이 8초마다 찾는 MP', 0, 50, 0.1], r2: ['20~29레벨이 8초마다 찾는 MP', 0, 50, 0.1] };
const lvShare = (lv, d, c) => Math.min(lv / d, Math.max(Math.min(lv, c) / d, lv / 8)), step = (v, d, lv) => lvShare(lv, v[d], v.ls);
const LV = 20, HI = 65, fire = (v, lv) => 7 + v.fb + step(v, 'fd', lv), frost = (v, lv) => 10.5 + v.wb + step(v, 'wd', lv), r1 = n => Math.round(n * 10) / 10, rng = (v, n, b, d, lv) => `${Math.round(n + v[b] + step(v, d, lv))}~${Math.round(n * 6 + v[b] + step(v, d, lv))}`;

class OwnMage {
  constructor() { this.name = '마법사 마법과 MP'; }
  has(k) { return k === RULE; }
  def() { return Object.assign({}, N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}; for (const f in F) { const n = v[f], [, a, b, s] = F[f]; if (typeof n !== 'number' || !(n >= a && n <= b)) return null; const q = Math.round(n / s); if (Math.abs(q * s - n) > 1e-6) return null; o[f] = Math.round(q * s * 10) / 10; } return o; }
  check(next, ch) { const warn = []; for (const { v } of ch) { for (const [n, f] of [['파이어볼', fire], ['프로스트 볼트', frost]]) { const l = [LV, HI].find(q => f(v, q) > 1.5 * f(N0, q)); if (l) warn.push(`${l}레벨 ${n}의 평균 대미지가 처음 값보다 훨씬 커요: 처음 ${r1(f(N0, l))}, 바꾸면 ${r1(f(v, l))} (주문력을 더하기 전).`); }
      for (const [n, d] of [['파이어볼', 'fd'], ['프로스트 볼트', 'wd']]) if (v[d] !== N0[d] && v[d] > 7) warn.push(`${n}: ${v[d]}레벨마다 1씩이면 멈추는 레벨 없이 끝까지 세져요. 멈추는 레벨은 7레벨마다 1씩 오르는 것까지만 들어요.`);
      if (v.ls > N0.ls && (fire(v, HI) > fire(N0, HI) || frost(v, HI) > frost(N0, HI))) warn.push(`두 마법이 ${v.ls}레벨까지 세져요. ${HI}레벨의 평균 대미지: 파이어볼 처음 ${r1(fire(N0, HI))}, 바꾸면 ${r1(fire(v, HI))} · 프로스트 볼트 처음 ${r1(frost(N0, HI))}, 바꾸면 ${r1(frost(v, HI))} (주문력을 더하기 전).`);
      if (v.r2 < v.r1) warn.push('20레벨이 찾는 MP가 10레벨보다 적어져요.'); if (Math.max(v.r1, v.r2) > 2 * N0.r2) warn.push(`8초마다 찾는 MP가 처음 값의 두 배를 넘어요: ${Math.max(v.r1, v.r2)}. 30레벨 뒤에도 20~29레벨의 수보다 낮아지지 않아요.`); } return { err: [], warn }; }
  val(k, v) { return `파이어볼 +${v.fb}, ${v.fd}레벨마다 +1, MP ${v.fm} (${LV}레벨 ${rng(v, 2, 'fb', 'fd', LV)}) · 프로스트 볼트 +${v.wb}, ${v.wd}레벨마다 +1, MP ${v.wm} (${LV}레벨 ${rng(v, 3, 'wb', 'wd', LV)}) · 두 마법은 ${v.ls}레벨까지 세짐 · 8초마다 찾는 MP 1~10레벨 ${v.r1}, 20~29레벨 ${v.r2}`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  first(k) { return this.val(k, N0); }
  apply(map) { Object.assign(MAGE, N0, map.get(RULE)); this.set = map.has(RULE); for (const s of (GD.SKD || {}).mage || []) if (s.id === 's1') s.mp = MAGE.fm; else if (s.id === 'm_frost') s.mp = MAGE.wm; }
  pub() { return this.set ? Object.assign({}, MAGE) : undefined; }
  view() { return { rev: this.own.rev, key: RULE, F, n: this.own.cur('mage', RULE), n0: this.def() }; }
}
module.exports = { OwnMage, MAGE, N0, F, step };
