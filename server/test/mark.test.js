'use strict';
// The blessed teleport scroll, the dungeons' magic compasses, the beginners' 루엔 and the druid's summons.
const test = require('node:test');
const assert = require('node:assert');
const E = require('../src/econ');
const { Ops } = require('../src/ops');
const { seeded } = require('./helpers');
const GOB = [31 * 256 + 100, 8200], TOWER = [(31 + 8 * 4) * 256 + 100, 8200], FIELD = [300, 300];
const mk = o => Object.assign({ ch: 'knight_m', lv: 20, exp: 0, gold: 0, bag: [], eq: {}, skl: {}, _sv: {} }, o);

test('dunOf: eight dungeons, nothing above ground or in the market', () => {
  assert.equal(E.dunOf(...GOB)[0], 'gob'); assert.equal(E.dunOf(...TOWER)[0], 'tower'); assert.equal(E.dunOf(...FIELD), null); assert.equal(E.dunOf(12300, 12300), null);
  assert.equal(new Set(E.GD.DUNG.map(d => d[0])).size, 8);
  // the strip as it was built (kept in test/lairs: the game's world may stand without it for a while): every stair in it leads to a floor of a known dungeon, and the zones there carry the dungeon's name
  const W = require('./lairs/world/world.json'); let n = 0; for (const p of W.portals) for (const q of [p.p, p.to]) if (q[0] > 6000 && q[1] > 7000 && q[1] < 12000) { assert.ok(E.dunOf(q[0], q[1]), q.join()); n++; } assert.ok(n > 40);
});

test('remember, travel, forget: places come from the server, a scroll is used up, a dungeon needs its compass', () => {
  const O = new Ops({ R: () => 0.5, now: () => 0 }), d = mk({ bag: [{ id: 'tp_mark', n: 2 }] }), J = []; const at = (p, ok = true) => ({ cid: 'c', pos: p, jump: (x, z) => { if (ok) J.push([x, z]); return ok; } });
  assert.equal(O.run('tmset', d, { n: '<b>들판', x: 9, z: 9 }, at(FIELD)).err, undefined); assert.deepEqual(d.tpm, [{ n: 'b들판', x: 300, z: 300 }]);
  assert.equal(O.run('tmset', d, { n: 'g' }, at(GOB)).err, 'compass'); assert.equal(O.run('tmgo', d, { i: 0 }, at(GOB)).err, 'compass');
  d.bag.push({ id: 'cmp_gob', n: 1 }); assert.ok(!O.run('tmset', d, { n: 'g' }, at(GOB)).err); assert.ok(!O.run('tmgo', d, { i: 1 }, at(FIELD)).err); assert.deepEqual(J, [GOB]); assert.equal(E.have(d, 'tp_mark'), 1); assert.equal(E.have(d, 'cmp_gob'), 1);
  assert.equal(O.run('tmset', d, {}, at(TOWER)).err, 'compass');   // another dungeon's compass does not do
  assert.equal(O.run('tmgo', d, { i: 0 }, at(FIELD, false)).err, 'tm_bad'); assert.equal(E.have(d, 'tp_mark'), 1);   // no landing, no scroll spent
  assert.ok(!O.run('tmgo', d, { i: 0 }, at(GOB)).err); assert.equal(O.run('tmgo', d, { i: 0 }, at(FIELD)).err, 'no_mark');
  assert.ok(!O.run('tmdel', d, { i: 0 }).err); assert.equal(d.tpm.length, 1); assert.equal(O.run('tmdel', d, { i: 5 }).err, 'tm_bad'); assert.equal(O.run('tmgo', d, { i: 'x' }, at(FIELD)).err, 'tm_bad');
  for (let i = 0; i < 9; i++) assert.ok(!O.run('tmset', d, {}, at(FIELD)).err); assert.equal(O.run('tmset', d, {}, at(FIELD)).err, 'tm_full'); assert.equal(O.run('tmset', d, {}, at(null)).err, 'net');
});

test('places remembered on another map are forgotten when the character is read, once, and those of this map stay', () => {
  const { Api } = require('../src/api'), f = Api.prototype.marks, on = v => ({ live: { mapNo: () => v } }), d = mk({ tpm: [{ n: '옛', x: 1, z: 2 }, { n: '새', x: 3, z: 4, v: 1 }] });
  assert.equal(f.call(on(0), d), false); assert.equal(d.tpm.length, 2); assert.equal(f.call(on(1), d), true); assert.deepEqual(d.tpm, [{ n: '새', x: 3, z: 4, v: 1 }]); assert.equal(d.tpx, 1); delete d.tpx; assert.equal(f.call(on(1), d), false); assert.equal(d.tpx, undefined); assert.equal(f.call(on(1), mk({})), false);
});

test('a save cannot write places of its own', () => {
  const p = mk({ tpm: [{ n: 'a', x: 1, z: 2 }] }), n = mk({ tpm: [{ n: 'boss', x: 8000, z: 8000 }] }); E.guard(p, n, 0); assert.deepEqual(n.tpm, p.tpm); const n2 = mk({ tpm: [{ n: 'boss', x: 1, z: 1 }] }); E.guard(mk(), n2, 0); assert.equal(n2.tpm, undefined);
});

test('fifty parts and no fee make a compass, forty-nine do not; it cannot be traded or lost in a fight', () => {
  const O = new Ops({ R: () => 0.5, now: () => 0 }), i = E.RCP.findIndex(r => r[2] === 'cmp_lava'), d = mk({ bag: [{ id: 'cp_lava', n: 49 }] }); assert.ok(i > 0); assert.equal(O.run('craft', d, { i }).err, 'mats'); d.bag[0].n = 50;
  assert.ok(!O.run('craft', d, { i }).err); assert.equal(E.have(d, 'cmp_lava'), 1); assert.equal(E.have(d, 'cp_lava'), 0);
  const M = require('../src/market'), P = require('../src/pvp'); assert.equal(M.tradable('cmp_lava'), false); assert.equal(M.tradable('cp_lava'), true); assert.equal(P.mayFall({ id: 'cmp_lava' }), false);
});

test('drops: a part once in 500 kills in its own dungeon only, elites and boosts alike; the scroll from humanoids of level 15 up', () => {
  const R = seeded(3), d = mk(), N = 200000, big = Object.keys(E.MT).find(k => E.MT[k].gc === 1 && E.MT[k].lv >= 20 && !E.MT[k].boss && E.GD.DROP[k]), beast = Object.keys(E.MT).find(k => E.MT[k].gc === 4);
  const run = (type, pos, elite) => { const c = {}; for (let i = 0; i < N; i++) for (const [id, n] of E.loot({ type, elite, lv: 1, x: pos[0], z: pos[1] }, d, 2, R, null)[0]) c[id] = (c[id] || 0) + n; return c; };
  const a = run(big, GOB, true); assert.ok(Math.abs(a.cp_gob / N - 0.002) < 0.0004, String(a.cp_gob)); assert.equal(a.cp_kob, undefined); assert.ok(Math.abs(a.tp_mark / N - 0.003) < 0.0005, String(a.tp_mark));
  const b = run(beast, FIELD, false); assert.equal(b.tp_mark, undefined); assert.ok(!Object.keys(b).some(k => k.startsWith('cp_')));
});

test('beginners\' beasts give a little 루엔, higher beasts still none', () => {
  const R = seeded(5), avg = k => { let s = 0; for (let i = 0; i < 40000; i++) { const g = E.goldRoll({}, E.MT[k], 0, 1, R)[0]; assert.ok(g === 0 || g >= 20); s += g; } return s / 40000; };
  const L = Object.keys(E.MT).filter(k => E.MT[k].gc === 4); assert.ok(L.length > 5); for (const k of L) assert.ok(E.MT[k].lv <= 15 && !E.MT[k].boss && !/^pet/.test(k), k);
  assert.ok(avg(L[0]) > 10 && avg(L[0]) < 40); const hi = Object.keys(E.MT).find(k => E.MT[k].gc === 0 && E.MT[k].lv > 20 && !E.MT[k].boss); assert.equal(avg(hi), 0);
});

test('summons grow on the hero\'s own table, and the hero keeps all of the EXP', () => {
  assert.deepEqual(E.GD.PNEED.map((v, i) => v === E.GD.NEED[i] ? 0 : [i, v]).filter(Boolean), [[10, 3400], [11, 4500], [12, 5800]]); const d = mk({ ch: 'druid_f', lv: 20, skl: { n_wolf: 1, n_eagle: 1 }, pets: { wolf: { lv: 1, exp: 0 }, eagle: { lv: 20, exp: E.GD.PNEED[20] - 1 } } }), v = E.GD.NEED[1];
  const g = E.gainExp(d, v, ['wolf', 'eagle']); assert.equal(g.v, v); assert.equal(d.exp, v); assert.equal(d.pets.wolf.lv, 2); assert.equal(d.pets.eagle.lv, 20);
});
