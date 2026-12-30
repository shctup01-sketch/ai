'use strict';
// The draw of the hunting grounds (regen.js), and what wild.js makes of it: who is born, where, how near a player, and when it goes. The animals are apart from all that.
const test = require('node:test'), assert = require('node:assert');
const { Wild, SF } = require('../src/wild'), RG = require('../src/regen'), { GD } = require('../src/econ'), { ground, FIELD } = require('./ground'), MT = GD.MT;
const seeded = a => () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const REAL = require('../../rpg/world/world.json').zones.filter(z => (z.m || []).length);
const near = (a, b, e, s) => assert.ok(Math.abs(a - b) < e, `${s}: ${a} for ${b}`);
const freq = (L, sh, ok) => { const R = seeded(11), n = new Map(); for (let i = 0; i < 10000; i++) { const t = RG.draw(L, sh, R(), ok); n.set(t, (n.get(t) || 0) + 1 / 10000); } return n; };
// one ground of the test world with a list of its own for a while
const PLAIN = ground().world.zones.find(z => z.k === 0 && z.lv === 31);
const with_ = (m, f, o) => { const T = ground(), was = PLAIN.m; PLAIN.m = m; Object.assign(T.world, o || {}); try { return f(T); } finally { PLAIN.m = was; for (const k in o) delete T.world[k]; } };
const world = (T, seed) => { let now = Date.UTC(2026, 11, 30, 3); const W = new Wild(T, { now: () => now, R: seeded(seed || 5), ticket: () => 'x' }); return { W, go: (s, ps, dt) => { for (let t = 0; t < s; t += dt || 0.1) { now += (dt || 0.1) * 1000; W.tick(dt || 0.1, ps); } }, now: () => now / 1000 }; };
const man = (x, z, o) => Object.assign({ id: 1, cid: 'a', acc: 'a', x: x * 100, z: z * 100, def: {}, det: 2, fillT: 0 }, o);

test('regen: every ground of the map has its classes, and ten thousand draws come out at 70, 20 and 10, equal within a class', () => {
  assert.deepEqual(RG.RGN.sh, [70, 20, 10]); for (const z of REAL.filter(q => q.k === 0)) { const L = RG.lists(z), all = [...new Set(z.m)].filter(k => !MT[k].ani); assert.deepEqual(L.flat().sort(), all.sort(), z.n);
    /* a ground may be in two parts with fewer kinds in the one by the village (the beach): all three classes are on the ground, and no part has only one kind */
    const same = REAL.filter(q => q.k === 0 && q.n === z.n).map(q => RG.lists(q)); assert.ok([0, 1, 2].every(i => same.some(q => q[i].length)), z.n + ': a class is empty'); assert.ok(L.filter(q => q.length).length > 1, z.n + ': a part with one class'); const has = [0.7, 0.2, 0.1].reduce((a, p, i) => a + (L[i].length ? p : 0), 0);
    for (const k of all) assert.ok(RG.RGN.z[z.n].flat().includes(k), z.n + ' ' + k); const n = freq(L, RG.shares()); [0.7, 0.2, 0.1].forEach((p, i) => { for (const k of L[i]) near(n.get(k), p / has / L[i].length, 0.015, z.n + ' ' + k); }); }
});

test('regen: the share of an empty class goes to the others in proportion; a class with no share is never drawn; with no share at all everybody is drawn alike', () => {
  let n = freq([['a'], [], ['b']], [70, 20, 10]); near(n.get('a'), 0.875, 0.015, 'a'); near(n.get('b'), 0.125, 0.015, 'b'); n = freq([[], ['a', 'b'], []], [70, 20, 10]); near(n.get('a'), 0.5, 0.02, 'half'); assert.equal(RG.draw([[], [], []], [70, 20, 10], 0.5), null);
  n = freq([['a'], ['b'], []], [100, 0, 0]); assert.equal(n.get('a').toFixed(3), '1.000'); n = freq([[], ['b'], ['c']], [100, 0, 0]); near(n.get('b'), 0.5, 0.02, 'alike');
  n = freq([['a', 'x'], ['b'], ['c']], [70, 20, 10], k => k !== 'x' && k !== 'b'); near(n.get('a'), 0.875, 0.015, 'without some'); assert.equal(n.has('x') || n.has('b'), false); for (const r of [0, 0.999999999, 1]) assert.ok(RG.draw([['a'], ['b'], ['c']], [70, 20, 10], r));
});

test('regen: an animal in a ground\'s list is never drawn, and the classes change nothing of the animals', () => {
  assert.deepEqual(RG.lists({ n: 'x', m: ['rat', 'w13', 'sheep', 'w13'] }), [['w13'], [], []]);
  const at = [[400, 300], [402, 301], [404, 299], [440, 330]].map(p => ['sheep', ...p]), kinds = () => with_(['w13', 'w12'], T => { const { W, go } = world(T); go(3, [man(420, 310, { fillT: 1e12 })]); return [...W.mobs.values()].filter(m => m.T.ani).map(m => [m.type, ...m.born].join()).sort(); }, { fauna: at });
  const a = kinds(); assert.equal(a.length, 4); RG.SET.of.set(PLAIN.n + '|w12', 2); RG.SET.v++; const b = kinds(); RG.SET.of.clear(); RG.SET.v++; assert.deepEqual(b, a);
});

test('regen: on the ground itself they are born within 8 m of a place, on the same land, in the shares of the classes', () => with_(['w13', 'w12', 'w17'], T => {
  RG.SET.of.set(PLAIN.n + '|w12', 1).set(PLAIN.n + '|w17', 2); RG.SET.v++; const { W } = world(T), n = {}, ps = [man(2000, 9000)]; W.grid(ps); W.pgFor = ps; W.pset = new Set(ps); const S = []; for (let i = 10; i < 40; i++) for (let j = 10; j < 40; j++) S.push(...W.cell(i, j).s.filter(s => s.Z === PLAIN));
  assert.ok(S.length > 100); let k = 0, far = 0; const calm = MT.w17.aggro || MT.w13.aggro; assert.ok(!calm); while (k < 10000) for (const s of S) { const [t, x, z] = W.born(s, 0); n[t] = (n[t] || 0) + 1; k++; far = Math.max(far, Math.hypot(x - s.x, z - s.z)); assert.equal(T.zoneAt(x, z), PLAIN); assert.equal(T.blocked(x, z, 0.5), false); }
  RG.SET.of.clear(); RG.SET.v++; near(n.w13 / k, 0.7, 0.02, 'w13'); near(n.w12 / k, 0.2, 0.02, 'w12'); near(n.w17 / k, 0.1, 0.02, 'w17'); assert.ok(far > 6 && far <= 8.001);
}));

test('regen: one that attacks first is never born by a gate, and one in a 16 m square at most; a calm one stands there instead', () => with_(['w12', 'w15', 'w13'], T => {
  const { W, go } = world(T), p = man(500, 300, { fillT: 1e12 }), seen = new Set(), sq = {}; let fierce = 0, inn = 0;
  for (let r = 0; r < 30; r++) { go(0.6, [p]); for (const m of W.mobs.values()) if (!seen.has(m.id)) { seen.add(m.id); if (m.T.aggro) { fierce++; if (Math.hypot(m.born[0] - 500, m.born[1] - 300) < 25) inn++; } }
    for (const k in sq) delete sq[k]; for (const m of W.mobs.values()) if (m.T.aggro) { const k = Math.floor(m.born[0] / 16) + ',' + Math.floor(m.born[1] / 16); assert.ok(!sq[k], 'two in ' + k); sq[k] = 1; }
    for (const m of [...W.mobs.values()]) { m.site.mob = null; m.site.ready = 0; W.mobs.delete(m.id); W.fsl.push(m.sl); } }
  assert.ok(seen.size > 500, 'born ' + seen.size); assert.ok(fierce > 100, 'fierce ' + fierce); assert.equal(inn, 0);
}, { calm: [[500, 300, 25]] }));

test('regen: monsters are there within 42 x 54 m of somebody, whoever that is; they come back only off the widest screen, and those far from everybody go after three minutes', () => with_(['w13'], T => {
  const { W, go } = world(T), p = man(500, 300, { fillT: 1e12 }); go(1, [p]); const box = m => [Math.abs(m.born[0] - p.x / 100), Math.abs(m.born[1] - p.z / 100)], L = [...W.mobs.values()]; assert.ok(L.length > 15, 'there ' + L.length);
  for (const m of L) { const b = box(m); assert.ok(b[0] <= SF.X + SF.PLACE && b[1] <= SF.Z + SF.PLACE); assert.ok(Math.hypot(...b) >= 9); } assert.ok(L.some(m => box(m)[0] > 34) && L.some(m => box(m)[1] > 45)); assert.ok(L.some(m => box(m)[0] < 26 && box(m)[1] < 31), 'on arrival the screen fills too');
  p.fillT = 0; const old = new Set(W.mobs.keys()); for (const m of L) W.kill(m); go(60, [p]); const N = [...W.mobs.values()].filter(m => !old.has(m.id)); assert.ok(N.length > 5); for (const m of N) { const b = box(m); assert.ok(b[0] >= 26 || b[1] >= 31, 'before one\'s eyes ' + b); }
  const q = man(1200, 300, { fillT: 0 }), was = [...W.mobs.keys()]; go(170, [q], 0.25); assert.ok(was.every(i => W.mobs.has(i)), 'three minutes they stay'); go(20, [q], 0.25); assert.ok(was.every(i => !W.mobs.has(i)), 'then they go');
}));

test('regen: a killed animal is back after three to five minutes near its flock and out of sight, the others stay as they are; with nobody near it goes after 20 seconds and is there again as somebody comes', () => with_([], T => {
  const { W, go } = world(T), F = W.fauna(Math.floor(500 / 16) + ',' + Math.floor(300 / 16)), S = F.concat(...[[1, 0], [0, 1], [1, 1], [-1, 0], [0, -1], [-1, -1], [1, -1], [-1, 1]].map(d => W.fauna((Math.floor(500 / 16) + d[0]) + ',' + (Math.floor(300 / 16) + d[1])))); assert.equal(S.length, 5); assert.ok(S.every(s => s.F === S[0].F), 'one flock');
  const p = man(500, 335, { fillT: 1e12 }); go(1, [p]); assert.equal(W.mobs.size, 5); p.fillT = 0; const V = [...W.mobs.values()][0], s = V.site; W.kill(V); go(178, [p]); assert.equal(s.mob, null); go(140, [p]); const m = s.mob; assert.ok(m, 'back within five minutes'); const cx = S.reduce((a, q) => a + q.x, 0) / 5, cz = S.reduce((a, q) => a + q.z, 0) / 5;
  assert.ok(Math.hypot(m.born[0] - cx, m.born[1] - cz) <= 15.001); assert.ok(m.born[0] !== s.x || m.born[1] !== s.z); assert.ok(Math.abs(m.born[0] - 500) >= 26 || Math.abs(m.born[1] - 335) >= 31, 'not before one\'s eyes');
  const at = m.born.join(), q = man(1500, 300); go(18, [q]); assert.equal(W.mobs.size, 5); go(5, [q]); assert.equal(W.mobs.size, 0); go(1, [man(500, 340, { fillT: 1e12 })]); assert.equal(W.mobs.size, 5); assert.equal(s.mob.born.join(), at, 'where it lives now');
}, { fauna: [[500, 300], [502, 301], [504, 299], [506, 303], [503, 306]].map(p => ['sheep', ...p]) }));

test('regen: a player is told of monsters in the wide range and of animals only a little over the screen; the farther ones already shown stay a little longer', () => {
  const W = Object.create(Wild.prototype), p = { x: 0, z: 0 }, at = (x, z, ani, boss) => ({ x, z, T: { ani, boss } }); const sh = (m, had) => !!W.shown(p, m, had);
  assert.equal(sh(at(41, 0)), true); assert.equal(sh(at(43, 0)), false); assert.equal(sh(at(43, 0), 1), true); assert.equal(sh(at(0, 53)), true); assert.equal(sh(at(33, 0, 1)), true); assert.equal(sh(at(35, 0, 1)), false); assert.equal(sh(at(35, 0, 1), 1), true); assert.equal(sh(at(39, 0, 1), 1), false); assert.equal(sh(at(0, 40, 1)), false); assert.equal(sh(at(50, 0, 0, 1)), true);
});

test('regen: the chances told are those really seen, also where most of a class attack first; a kind with no share never comes', () => with_(['w12', 'w15', 'w13', 'w17'], T => {
  const seen = () => { const { W, go } = world(T), p = man(500, 300, { fillT: 1e12 }), ids = new Set(), n = {}; let k = 0; for (let r = 0; r < 60; r++) { go(0.6, [p]); for (const m of W.mobs.values()) if (!ids.has(m.id)) { ids.add(m.id); if (r > 5) { n[m.type] = (n[m.type] || 0) + 1; k++; } } [...W.mobs.values()].forEach((m, i) => { if ((i + r) % 5) return; m.site.mob = null; m.site.ready = 0; W.mobs.delete(m.id); W.fsl.push(m.sl); }); } for (const t in n) n[t] /= k; return n; }, set = (t, c) => RG.SET.of.set(PLAIN.n + '|' + t, c);
  try { set('w13', 2); set('w17', 2); RG.SET.v++; const P = RG.real(RG.lists(PLAIN), RG.shares(), RG.MATE * (PLAIN.mo || 1)); near([...P.values()].reduce((a, b) => a + b), 1, 1e-9, 'sum'); assert.ok(P.get('w12') < RG.chances(RG.lists(PLAIN), RG.shares()).get('w12') - 0.1); const n = seen(); for (const [k, p] of P) near(n[k] || 0, p, 0.08, k);
    RG.SET.sh = [100, 0, 0]; RG.SET.v++; const m = seen(); assert.ok(!m.w13 && !m.w17 && m.w12 > 0.3 && m.w15 > 0.3); } finally { RG.SET.of.clear(); RG.SET.sh = null; RG.SET.v++; }
}));

test('regen: a boss is never taken away, one that ran after somebody who is gone goes home and then goes; an animal of the land round a town comes back too', () => with_(['w13'], T => {
  const { W, go } = world(T), p = man(500, 300, { fillT: 1e12 }), far = man(3000, 300); go(1, [p]); const m = [...W.mobs.values()].find(m => !m.T.ani && !m.site.boss), b = W.spawn({ x: 520, z: 300, type: 'boss_goblin', boss: 1, ready: 0, mob: null }); m.st = 'chase'; m.tgt = p; go(200, [far], 0.4); assert.ok(W.mobs.has(b.id), 'boss'); assert.ok(!W.mobs.has(m.id), 'gone'); assert.equal(m.tgt, null);
  W.town = () => true; const S = W.fauna(Math.floor(500 / 16) + ',' + Math.floor(300 / 16)); assert.equal(S.length, 1); const q = man(500, 335, { fillT: 1e12 }); go(1, [q]); q.fillT = 0; W.kill(S[0].mob); go(320, [q], 0.2); assert.ok(S[0].mob, 'back');
  S[0].mob = null; S[0].at = [500, 334]; S[0].moved = 0; assert.equal(W.graze(S[0], 0), null, 'not before one\'s eyes');
}, { fauna: [['sheep', 500, 300]] }));
