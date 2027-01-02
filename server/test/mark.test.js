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
  const W = require('./lairs/world/world.json'); let n = 0; for (const p of W.portals) for (const q of [p.p, p.to]) if (q[0] > 6000 && q[1] > 7000 && q[1] < 12000) { const f = Math.floor((Math.floor(q[0] / 256) - 31) / 4); if (f >= 5 && f <= 7) assert.equal(E.dunOf(q[0], q[1]), null, 'the old crypt is gone: its compass is the new one\'s'); else assert.ok(E.dunOf(q[0], q[1]), q.join()); n++; } assert.ok(n > 40);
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

test('the place pressed twice on the map: the nearest spot one can stand on, a scroll for it; into the crypt and about in it with its compass, into the boss room never', () => {
  const { Live } = require('../src/live'), { Terrain } = require('../src/terrain'), { Tickets } = require('../src/tickets'), T = new Terrain(), L = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: T }); clearInterval(L.tickT); clearInterval(L.cntT);
  const O = new Ops({ R: () => 0.5, now: () => 0 }), d = mk({ bag: [{ id: 'tp_mark', n: 9 }] }), J = [], go = (x, z, pos = FIELD, r = 3) => O.run('tmto', d, { x, z, r }, { cid: 'c', pos, spot: (a, b, c) => L.spotAt(a, b, c), jump: (a, b) => { J.push([a, b]); return true; } });
  const tp = T.world.zones.find(z => z.tp).tp, F1 = [37082, 8070], LAIR = [41211.56, 8084.56];
  let a = go(tp[0], tp[1]); assert.ok(!a.err, a.err); assert.deepEqual([a.r.x, a.r.z], tp); assert.deepEqual(J.pop(), tp); assert.equal(E.have(d, 'tp_mark'), 8);
  /* every spot it gives can be stood on and walked off, and is no farther than asked */
  let n = 0; for (let x = -1000; x < 600; x += 90) for (let z = -1100; z < 700; z += 90) { const p = L.spotAt(x, z, 20); if (p.err) { assert.equal(p.err, 'tm_bad'); continue; } n++; assert.ok(!T.blocked(p[0], p[1], 0.35), p.join()); assert.ok(Math.hypot(p[0] - x, p[1] - z) < 20.6); assert.ok(T.roomy(p[0], p[1])); } assert.ok(n > 60, String(n));
  for (const [x, z, err] of [[...F1, 'compass'], [9e9, 0, 'tm_bad'], ['x', 0, 'tm_bad'], [-3000, 3000, 'tm_bad'], [12600, 12600, 'tm_bad']]) assert.equal(go(x, z).err, err, [x, z].join()); assert.equal(go(tp[0], tp[1], F1).err, 'compass', 'nor out of it'); assert.equal(E.have(d, 'tp_mark'), 8, 'nothing is spent where nobody goes');
  d.bag.push({ id: 'cmp_crypt', n: 1 }); assert.ok(!go(...F1).err); assert.ok(!go(38082, 8105, F1).err); assert.ok(!go(tp[0], tp[1], F1).err); assert.equal(go(...LAIR, F1).err, 'tm_boss'); assert.equal(E.have(d, 'tp_mark'), 5); assert.equal(E.have(d, 'cmp_crypt'), 1);
  d.bag = [{ id: 'cmp_crypt', n: 1 }]; assert.equal(go(...F1).err, 'no_mark');
});

test('the crypt under 하르벤: its five floors, its own part and compass, made by the jeweller who lives in the village', () => {
  const W = new (require('../src/terrain').Terrain)().world, D = E.GD.DUNG.find(q => q[0] === 'crypt'); assert.equal(D[1], '하르벤 지하 묘실'); const Z = W.zones.filter(z => z.k === 4 && z.n.startsWith(D[1])); assert.equal(Z.length, 5); assert.equal(D[3] - D[2] + 1, 5);
  const F = new Set(); for (const p of W.portals) for (const q of [p.p, p.to]) if (q[0] > 6000 && q[1] < 9500) { assert.equal((E.dunOf(...q) || [])[0], 'crypt', q.join()); F.add(Math.floor((Math.floor(q[0] / 256) - 31) / 4)); } assert.deepEqual([...F].sort(), [28, 29, 30, 31, 32]);
  assert.ok(W.towns[0].npcs.some(n => n[0] === 'jeweler')); const r = E.RCP.find(q => q[2] === 'cmp_crypt'); assert.deepEqual([r[0], r[3], r[4]], ['jeweler', 0, ['cp_crypt', 50]]);
});

test('fifty parts and no fee make a compass, forty-nine do not; it cannot be traded or lost in a fight', () => {
  const O = new Ops({ R: () => 0.5, now: () => 0 }), i = E.RCP.findIndex(r => r[2] === 'cmp_lava'), d = mk({ bag: [{ id: 'cp_lava', n: 49 }] }); assert.ok(i > 0); assert.equal(O.run('craft', d, { i }).err, 'mats'); d.bag[0].n = 50;
  assert.ok(!O.run('craft', d, { i }).err); assert.equal(E.have(d, 'cmp_lava'), 1); assert.equal(E.have(d, 'cp_lava'), 0);
  const M = require('../src/market'), P = require('../src/pvp'); assert.equal(M.tradable('cmp_lava'), false); assert.equal(M.tradable('cp_lava'), true); assert.equal(P.mayFall({ id: 'cmp_lava' }), false);
});

test('drops: a part once in 1,000 kills in its own dungeon only, or as the control room says, boosts or not; the scroll from humanoids of level 15 up', () => {
  const R = seeded(3), d = mk(), N = 200000, big = Object.keys(E.MT).find(k => E.MT[k].gc === 1 && E.MT[k].lv >= 20 && !E.MT[k].boss && E.GD.DROP[k]), beast = Object.keys(E.MT).find(k => E.MT[k].gc === 4);
  const run = (type, pos) => { const c = {}; for (let i = 0; i < N; i++) for (const [id, n] of E.loot({ type, lv: 1, x: pos[0], z: pos[1] }, d, 2, R, null)[0]) c[id] = (c[id] || 0) + n; return c; };
  const a = run(big, GOB, true); assert.ok(Math.abs(a.cp_gob / N - 0.001) < 0.0003, String(a.cp_gob)); assert.equal(a.cp_kob, undefined); E.GD.CPART = 0; assert.equal(run(big, GOB).cp_gob, undefined); E.GD.CPART = 0.001; assert.ok(Math.abs(a.tp_mark / N - 0.003) < 0.0005, String(a.tp_mark));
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
