'use strict';
// 동물: they strike at nobody, run when struck, and leave a material now and then and nothing else.
const test = require('node:test'), assert = require('node:assert');
const E = require('../src/econ'), { GD, MT } = E, { Wild } = require('../src/wild'), { ground, FIELD, START } = require('./ground');
const KIND = { rat: 'm_bone', gull: 'm_bone', hare: 'm_hide', sheep: 'm_hide', fox: 'm_hide', snake: 'm_hide', wpig: 'm_hide', crab: 'm_shard', turtle: 'm_shard' };
const rnd = sd => () => (sd = (sd * 16807) % 2147483647) / 2147483647, P = (x, z, o) => Object.assign({ cid: 'a', id: 1, x: x * 100, z: z * 100, fillT: 0, def: {} }, o);
const field = (o = {}) => { const K = { t: 1e9 }, W = new Wild(o.T || ground(), { now: () => K.t * 1000, R: rnd(o.sd || 7), salt: 's', town: o.town, ticket: (c, k) => (K.k = k) }); W.scan = () => {}; return { K, W, put: (type, x, z) => W.spawn({ x, z, type, ready: 0, mob: null, k: 'f1' }, null), run: (s, ps, f) => { const out = []; for (let i = 0; i < s * 20; i++) { K.t += 0.05; out.push(...W.tick(0.05, ps)); if (f) f(); } return out; } }; };

test('the nine animals: marked, no EXP, no 루엔, one material line, and everything else in the game stays a monster', () => {
  assert.deepEqual(Object.keys(MT).filter(k => MT[k].ani).sort(), Object.keys(KIND).sort());
  for (const k in KIND) { const T = MT[k]; assert.deepEqual([T.exp, T.gold, T.gc, T.aggro, T.ag0, T.tank], [0, 0, 0, 0, 0, 0], k); assert.ok(T.hp <= 12, k); assert.deepEqual(GD.DROP[k][2], [[KIND[k], KIND[k] === 'm_shard' ? 0.04 : 0.15, 1, 1]], k); }
});

test('what they leave: the material alone, about as often as the table says, no money, even where compass parts fall and with every bonus', () => {
  const R = rnd(11), d = { ch: 'knight_m', lv: 30 };
  for (const k in KIND) { let n = 0; for (let i = 0; i < 6000; i++) { const m = i % 2 ? { type: k, x: 6100, z: 100 } : { type: k, x: 8000, z: 8000 }, [L, jack] = E.loot(m, d, 1, R, null); assert.equal(jack, 0); assert.deepEqual(E.goldRoll(m, MT[k], jack, 3, R), [0, 0]); for (const l of L) { assert.equal(l[0], KIND[k]); n += l[1]; } } const p = GD.DROP[k][2][0][1]; assert.ok(Math.abs(n / 6000 - p) < p * 0.25, k + ' ' + n / 6000); }
});

test('every monster strikes before its blow is over', () => { for (const k in MT) if (MT[k].at) assert.ok(MT[k].at[0] < MT[k].at[1], k + ' ' + MT[k].at); });

test('every thing the animals used to leave is still left by some monster', () => {
  const of = id => Object.keys(GD.DROP).filter(k => MT[k] && !MT[k].ani && GD.DROP[k][2].some(r => r[0] === id)); for (const id of ['hp1', 'ps', 'pm', 'pw', 'pc', 'm_hide', 'm_shard', 'sw_wind', 'gl_leather', 'ar_scale', 'st_oak', 'sd_big', 'hm_iron', 'ar_sap', 'bw_hunter', 'scrA']) assert.ok(of(id).length, id);
});

test('all of one kind are alike (정예 was taken out, 2027-01-01)', () => { const G = field({ sd: 3 }); for (const k of ['golem', 'w12', 'hare', 'sheep']) for (let i = 0; i < 200; i++) { const m = G.put(k, ...FIELD); assert.equal(m.max, m.T.hp, k); assert.equal(m.dm, 1); assert.equal(G.W.row(m)[8] & 1, 0); G.W.mobs.clear(); } });
test('nobody is attacked, not even one who asked to be noticed by all or who strikes; a taunt is not heeded', () => {
  for (const k in KIND) { const G = field({ sd: 3 }), m = G.put(k, ...FIELD), p = P(FIELD[0] + 1, FIELD[1], { det: 1 }); m.hp = m.max = 1e6;
    assert.deepEqual(G.run(6, [p]), [], k); assert.deepEqual(G.W.taunt(p, 8, 6), []); let i = 0; assert.deepEqual(G.run(20, [p], () => { if (i++ % 20 === 0) G.W.hurt(p, m, 1); assert.notEqual(m.st, 'chase'); p.x = m.x * 100 + 50; p.z = m.z * 100; }), [], k); }
});

test('struck, it runs from the one who struck it, then calms down; it strolls slower than it runs', () => {
  const G = field(), m = G.put('hare', ...FIELD), p = P(FIELD[0] - 1.5, FIELD[1]), T = m.T; m.hp = m.max = 100; let top = 0, x = m.x, z = m.z; const v = () => { top = Math.max(top, Math.hypot(m.x - x, m.z - z) / 0.05); x = m.x; z = m.z; };
  G.run(20, [p], v); assert.ok(top > 0 && top <= T.pace * 0.5 + 1e-6, 'stroll ' + top); top = 0; const d0 = Math.hypot(m.x - p.x / 100, m.z - p.z / 100); G.W.hurt(p, m, 1); assert.equal(m.st, 'flee'); G.run(3, [p], v);
  assert.ok(Math.hypot(m.x - p.x / 100, m.z - p.z / 100) > d0 + 4, 'away'); assert.ok(top > T.pace * 0.9 && top < 3.4, 'run ' + top); G.run(4, [p]); assert.notEqual(m.st, 'flee'); G.run(30, [p]); assert.ok(Math.hypot(m.x - FIELD[0], m.z - FIELD[1]) < 12, 'back near its place');
});

test('running it keeps to open ground, out of the town and within reach of its place, however long it is chased', () => {
  const T = ground(), town = (x, z) => T.zoneAt(x, z).k === 1; let near = 0;
  for (let sd = 1; sd < 13; sd++) { const G = field({ T, town, sd: sd * 97 }), at = [[-64, 0], [-135, 77], [FIELD[0], FIELD[1]]][sd % 3], m = G.put(Object.keys(KIND)[sd % 9], ...at), p = P(at[0] - 2, at[1]); m.hp = m.max = 1e6; let i = 0;
    G.run(40, [p], () => { if (i++ % 25 === 0) G.W.hurt(p, m, 1); p.x += (m.x * 100 - p.x) * 0.1; p.z += (m.z * 100 - p.z) * 0.1; assert.equal(T.blocked(m.x, m.z, 0.05), false); assert.equal(town(m.x, m.z), false, 'town'); assert.ok(Math.hypot(m.x - at[0], m.z - at[1]) < 21); if (Math.hypot(m.x + 60, 0) < 3) near++; }); }
  assert.ok(START);
});

test('it dies like any other and the one who struck it gets the kill', () => { const G = field(), m = G.put('sheep', ...FIELD), p = P(FIELD[0] + 1, FIELD[1]); G.W.hurt(p, m, 5); assert.ok(!m.dead); G.W.hurt(p, m, 5); assert.ok(m.dead); assert.equal(G.K.k.t, 'sheep'); assert.ok(!('e' in G.K.k)); });
