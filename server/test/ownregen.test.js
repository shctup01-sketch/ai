'use strict';
// 직접 지정: 사냥터마다 누가 얼마나 자주 나오나 (ownregen.js, regen.js)
const test = require('node:test'), assert = require('node:assert');
const { Db } = require('../src/db'), { SkillCfg } = require('../src/skillcfg'), { Tune } = require('../src/tune'), { Weekly } = require('../src/weekly'), { ownAll } = require('../src/ownall'), RG = require('../src/regen'), { GD } = require('../src/econ'), MT = GD.MT;
const WORLD = require('../../rpg/world/world.json'), NOW = Date.UTC(2026, 11, 30, 3);
function boot(db) { db = db || new Db(':memory:'); const A = [], said = [], audit = (...a) => A.push(a), o = { db, now: () => NOW, audit }, tune = new Tune(o), skc = new SkillCfg(o), weekly = new Weekly({ db, now: () => NOW }), own = ownAll({ ...o, tune, skc, weekly, live: { terrain: { world: WORLD }, ownSay: x => said.push(x) } }); return { db, A, said, own, weekly, K: own.K.regen }; }
const Z = n => WORLD.zones.find(z => z.n === n), P = n => RG.chances(RG.lists(Z(n)), RG.shares()), near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, a + ' for ' + b);

test('a monster put into another class: the next draws follow it, on that ground alone, kept after a restart, back to the first value; written down', () => {
  const t = boot(), key = '풀숲 비탈|w23'; near(P('풀숲 비탈').get('w23'), 0.1); assert.deepEqual(t.own.list().rows, []); assert.equal(t.own.set('regen', [{ key, v: { c: 0 } }], 'o', t.own.rev).ok, 1);
  near(P('풀숲 비탈').get('w23'), 7 / 9 / 3); near(P('풀숲 비탈').get('h_golem'), 2 / 9); near(P('하르벤 들길').get('w23'), 0.1); assert.equal(t.said.length, 1); assert.equal('regen' in JSON.parse(JSON.stringify(t.said[0])), false, 'nothing of it to the players');
  assert.equal(t.A.length, 1); assert.equal(t.A[0][1], 'own.regen'); assert.match(t.A[0][5], /풀숲 비탈 · .+: 상 \(가장 자주 나옴\) \(전에는 하/); assert.equal(t.own.set('regen', [{ key, v: { c: 1 } }], 'o', 1).err, 'stale');
  RG.SET.of.clear(); RG.SET.v++; const u = boot(t.db); near(P('풀숲 비탈').get('w23'), 7 / 9 / 3); const g = u.K.view().grounds.find(g => g.n === '풀숲 비탈').L.find(l => l[0] === 'w23'); assert.deepEqual(g, ['w23', 0, 2, 1]); assert.equal(u.own.list().rows.length, 1);
  assert.equal(u.own.set('regen', [{ key, v: { c: 2 } }], 'o').ok, 1); assert.equal(u.own.list().rows.length, 0, 'the first value again is nothing set'); near(P('풀숲 비탈').get('w23'), 0.1);
});

test('the three shares: a hundred together or refused, for every ground, and back', () => {
  const t = boot(), w = s => t.own.plan('regen', [{ key: 'share', v: { s } }]); assert.equal(w([70, 20, 20]).err.length, 1); assert.equal(t.own.set('regen', [{ key: 'share', v: { s: [70, 20, 20] } }], 'o').err, 'refused');
  for (const s of [[70, 20], [70.5, 19.5, 10], [-10, 100, 10], ['70', 20, 10], null, [101, 0, -1]]) assert.equal(w(s).bad, 1, String(s));
  assert.equal(t.own.set('regen', [{ key: 'share', v: { s: [50, 30, 20] } }], 'o').ok, 1); near(P('하르벤 앞들').get('h_thief'), 0.5); near(P('하르벤 앞들').get('h_spider'), 0.2); assert.match(t.own.list().rows[0].say, /상 50 · 중 30 · 하 20/); assert.equal(t.own.resetAll(['regen'], 'o', t.own.rev).ok, 1); near(P('하르벤 앞들').get('h_thief'), 0.7);
});

test('wrong keys are refused: animals, bosses, a monster of another ground, no such ground', () => {
  const t = boot(); for (const [key, v] of [['하르벤 앞들|sheep', { c: 0 }], ['하르벤 앞들|w24', { c: 0 }], ['없는 땅|w24', { c: 0 }], ['boss_goblin', { c: 0 }], ['__proto__|w23', { c: 0 }], ['풀숲 비탈|w23', { c: 3 }], ['풀숲 비탈|w23', { c: '0' }], ['풀숲 비탈|w23', 0]]) assert.equal(t.own.plan('regen', [{ key, v }]).bad, 1, key);
  for (const g of t.K.view().grounds) for (const [k] of g.L) assert.ok(!MT[k].ani && !MT[k].boss, k);
});

test('asked about once more: an hour that gives over 15 % more or less, and a monster that would never come', () => {
  const t = boot(), plan = L => t.own.plan('regen', L); assert.equal(plan([{ key: '풀숲 비탈|w23', v: { c: 2 } }, { key: '풀숲 비탈|h_golem', v: { c: 1 } }]).warn.length, 0);
  const L = plan([{ key: '풀숲 비탈|w24', v: { c: 2 } }, { key: '풀숲 비탈|w22', v: { c: 2 } }, { key: '풀숲 비탈|h_golem', v: { c: 0 } }]); assert.ok(L.warn.length >= 1, L.warn.join()); for (const w of L.warn) assert.match(w, /^풀숲 비탈: 1시간 사냥으로 얻는 (루엔|경험치 양)이 지금보다 \d+% (늘어요|줄어요)/);
  assert.ok(plan([{ key: 'share', v: { s: [80, 20, 0] } }]).warn.some(w => /하르벤 앞들: 새끼 풀숲 거미 - 이제 아예 나오지 않아요/.test(w)));
});

test('the good things of a monster: 명품, 스킬북, 강화 주문서 and the dearest gears, as often as they come now; the count of the week is as it was', () => {
  const t = boot(), of = k => t.K.view().mobs[k].d; const w = of('w23'); assert.deepEqual(w.map(d => d[2]), ['B', 'S', 'S', 'G', 'G', 'G', 'G', 'G', 'G']); assert.equal(w.find(d => d[2] === 'S')[3], 1); assert.deepEqual(w.filter(d => d[2] === 'G').map(d => d[1]).sort((a, b) => a - b), [500, 500, 800, 1000, 2000, 3000]); assert.deepEqual(of('w10').map(d => d[2]), ['L', 'S', 'G']);
  const s = of('w10')[0]; assert.equal(s[3], 1); const wk = Math.floor((NOW + 9 * 3600e3 - 4 * 86400e3) / (7 * 86400e3)); for (let i = 0; i < 500000; i += 100000) t.weekly.add(wk - 1, 'draen', 'k:' + MT.w10.gid, 100000); const m = of('w10')[0]; assert.notEqual(m[1], s[1], 'follows the week');
  const id = GD.DROP.w10[2].find(r => r[5] === 'L')[0]; t.own.set('drop', [{ key: 'w10|' + id, v: { one: 777 } }], 'o'); assert.deepEqual(of('w10')[0].slice(1), [777, 'L', 0], 'set by hand: that number, and it does not follow the week'); t.own.resetAll(['drop'], 'o');
});
