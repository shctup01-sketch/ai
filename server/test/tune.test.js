'use strict';
// 드랍 배율 조정: 예약 → 정각 적용 → 되돌리기, 이번 주만 / 끌 때까지, 전체 드랍 이벤트, 재시작 뒤에도 유지.
const test = require('node:test');
const assert = require('node:assert');
const { Db } = require('../src/db');
const { Tune, keyOf, week } = require('../src/tune');
const { Weekly } = require('../src/weekly');
const E = require('../src/econ');
const { seeded } = require('./helpers');

const T0 = Date.UTC(2026, 11, 22, 1, 20);   // 화요일 10:20 (Asia/Seoul)
function boot(db) { let now = T0; db = db || new Db(':memory:'); const A = [], tune = new Tune({ db, now: () => now, audit: (...a) => A.push(a) }); return { db, tune, A, at: t => { now = t; }, now: () => now }; }
const rate = (tune, type, id, n) => { const R = seeded(11); let c = 0; const wk = { p: () => -1, got: null, mul: (r, boss) => tune.mulFor(r, boss) }; for (let i = 0; i < n; i++) { const [L] = E.loot({ type, lv: E.MT[type].lv }, { lv: E.MT[type].lv, ch: 'knight_m' }, 1, R, wk); if (L.some(x => x[0] === id)) c++; } return c / n; };

test('which line is which key', () => {
  assert.equal(keyOf(['scrA', 0.001, 1, 1, 0, 'Z'], false), 'zel_mob'); assert.equal(keyOf(['scrW', 0.001, 1, 1, 0, 'D'], false), 'day_mob'); assert.equal(keyOf(['scrA', 1, 1, 1], true), null);
  assert.equal(keyOf(['st_skull', 0.07, 0, 0, 1], true), 'lux_boss'); assert.equal(keyOf(['st_skull', 1e-5, 0, 0, 1, 'L'], false), 'lux_mob'); assert.equal(keyOf(['bk_mage_m_shower', 0.14, 0, 0, 1], true), 'book_boss');
  assert.equal(keyOf(['ar_mrplate', 0.00067, 0, 0, 1], false), 'mr'); assert.equal(keyOf(['m_iron', 0.05, 1, 1], false), null); assert.equal(keyOf(['hp1', 0.05], false), null);
});

test('a change waits for the next full hour, then about doubles the drop; undoing is at once; each step is in the audit', () => {
  const X = boot(); const base = rate(X.tune, 'boss_goblin', 'st_skull', 10000); assert.ok(Math.abs(base - 1 / 14) < 0.012, 'base ' + base);
  let r = X.tune.schedule('lux_boss', 2, 'week', 'boss_one'); assert.equal(r.start_at, Date.UTC(2026, 11, 22, 2)); assert.equal(X.tune.view().keys.lux_boss.scheduled.mult, 2);
  X.at(T0 + 39 * 60e3); X.tune.tick(); assert.equal(X.tune.mult('lux_boss'), 1); assert.equal(rate(X.tune, 'boss_goblin', 'st_skull', 10000), base);   // 정각 전: 변화 없음
  X.at(T0 + 40 * 60e3); X.tune.tick(); assert.equal(X.tune.mult('lux_boss'), 2); const hi = rate(X.tune, 'boss_goblin', 'st_skull', 10000); assert.ok(Math.abs(hi / base - 2) < 0.2, 'x2 ' + hi / base);
  assert.deepEqual(X.A.map(a => a[1]), ['drop.schedule', 'drop.apply']); assert.equal(X.A[0][0], 'boss_one');
  // the boss's confirmed scrolls are not touched, nor other keys
  assert.equal(rate(X.tune, 'boss_goblin', 'scrA', 300), 1); assert.equal(X.tune.mult('lux_mob'), 1);
  r = X.tune.revert('lux_boss', 'boss_one'); assert.equal(X.tune.mult('lux_boss'), 1); assert.equal(rate(X.tune, 'boss_goblin', 'st_skull', 10000), base); assert.equal(X.A.length, 3); assert.equal(X.A[2][1], 'drop.revert');
  // bad input
  for (const a of [['nope', 2, 'week'], ['lux_boss', 3, 'week'], ['lux_boss', 2, 'forever'], ['zel_boss', 2, 'week']]) assert.equal(X.tune.schedule(...a, 'boss_one').err, 'bad_input');
  // a scheduled change can be cancelled before it starts; a new one replaces the old
  X.tune.schedule('mr', 1.5, 'keep', 'boss_one'); X.tune.schedule('mr', 0.5, 'keep', 'boss_one'); assert.equal(X.tune.view().keys.mr.scheduled.mult, 0.5); X.tune.revert('mr', 'boss_one'); assert.equal(X.tune.view().keys.mr.scheduled, null);
  X.at(T0 + 3 * 3600e3); X.tune.tick(); assert.equal(X.tune.mult('mr'), 1);
});

test('"this week only" ends with Monday 00:00 (Seoul); "until turned off" stays; a restart keeps both', () => {
  const X = boot(); X.tune.schedule('zel_mob', 1.5, 'week', 'boss_one'); X.tune.schedule('day_mob', 0.5, 'keep', 'boss_one'); X.at(T0 + 3600e3); X.tune.tick();
  assert.equal(X.tune.mult('zel_mob'), 1.5); assert.equal(X.tune.mult('day_mob'), 0.5);
  const again = new Tune({ db: X.db, now: X.now }); assert.equal(again.mult('zel_mob'), 1.5); assert.equal(again.mult('day_mob'), 0.5);   // 재시작
  const mon = Date.UTC(2026, 11, 27, 15);   // 월요일 00:00 Asia/Seoul
  X.at(mon - 60e3); X.tune.tick(); assert.equal(X.tune.mult('zel_mob'), 1.5);
  X.at(mon + 1000); X.tune.tick(); assert.equal(X.tune.mult('zel_mob'), 1); assert.equal(X.tune.mult('day_mob'), 0.5); assert.ok(X.A.some(a => a[1] === 'drop.end' && a[2] === 'zel_mob'));
  const again2 = new Tune({ db: X.db, now: X.now }); assert.equal(again2.mult('zel_mob'), 1); assert.equal(again2.mult('day_mob'), 0.5);
});

test('the weekly automatic chance looks at kills only: an operator multiplier does not move it', () => {
  const mk = () => { let now = T0; const db = new Db(':memory:'), W = new Weekly({ db, now: () => now }); return { W, at: t => { now = t; } }; };
  const a = mk(), b = mk(), T = E.MT.w10, line = E.GD.DROP.w10[2].find(r => r[5] === 'L'); assert.ok(line);
  for (const m of [a, b]) for (let i = 0; i < 50000; i++) m.W.count('draen', T, 10, T0);
  // b's week ran with a x2 override: more pieces dropped (got), the same kills
  for (let i = 0; i < 3; i++) b.W.got('draen', line, T, T0);
  const next = T0 + 7 * 86400e3; assert.equal(a.W.p('draen', line, T, next), b.W.p('draen', line, T, next)); assert.ok(Math.abs(a.W.p('draen', line, T, next) - 1 / 50000) < 1e-9);
});

test('the all-drops event: 1.5x or 2x for at most 72 hours, rare things left out unless asked, off at once', () => {
  const X = boot(); assert.equal(X.tune.event(3, 48, true, 'boss_one').err, 'bad_input'); assert.equal(X.tune.event(2, 73, true, 'boss_one').err, 'bad_input');
  const r = X.tune.event(2, 48, undefined, 'boss_one'); assert.equal(r.end_at - r.start_at, 48 * 3600e3); assert.equal(X.tune.event(1.5, 10, true, 'boss_one').err, 'event_exists');
  const mat = ['m_iron', 0.05, 1, 1], lux = ['st_skull', 0.07, 0, 0, 1], gold = ['$', 0.05, 1, 1];
  assert.equal(X.tune.mulFor(mat, false), 1); X.at(r.start_at); X.tune.tick();
  assert.equal(X.tune.mulFor(mat, false), 2); assert.equal(X.tune.mulFor(lux, true), 1); assert.equal(X.tune.mulFor(['scrA', 0.001, 1, 1, 0, 'Z'], false), 1); assert.equal(X.tune.mulFor(gold, false), 1);
  X.at(r.end_at + 1); X.tune.tick(); assert.equal(X.tune.mulFor(mat, false), 1);
  // rare things included, and multiplied with the key's own setting
  X.tune.schedule('lux_boss', 1.5, 'keep', 'boss_one'); const r2 = X.tune.event(2, 1, false, 'boss_one'); X.at(r2.start_at); X.tune.tick(); assert.equal(X.tune.mulFor(lux, true), 3);
  X.tune.eventOff('boss_one'); assert.equal(X.tune.mulFor(lux, true), 1.5); assert.equal(X.tune.mulFor(mat, false), 1);
  assert.ok(['event.schedule', 'event.apply', 'event.end', 'event.off'].every(k => X.A.some(a => a[1] === k)));
});
