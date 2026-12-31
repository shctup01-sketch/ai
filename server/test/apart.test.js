'use strict';
// A first town that stands apart from the map, on ground of its own ("at", "was", "spawn" and the ways marked "s" in world.json): places kept in the town that went, the monsters round it,
// what the map and the scrolls take for the nearest town, and the ways between. The page's own lines are cut out of index.html and asked the same.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Terrain } = require('../src/terrain'), { Wild } = require('../src/wild'), { Live } = require('../src/live'), { Tickets } = require('../src/tickets'), { Where } = require('../src/where'), { Ops } = require('../src/ops');
const { root, START, FIELD } = require('./ground');
const src = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n');
const line = from => { const i = src.indexOf('\n' + from); assert.ok(i >= 0, from); return src.slice(i + 1, src.indexOf('\n', i + 1)); };
const RECT = [-182, 179.2, -165.2, 173.6], C = Math.SQRT1_2;
const world = () => { const T = new Terrain(root()); T.world = JSON.parse(JSON.stringify(T.world)); Object.assign(T.world, { mapv: 1, was: { n: '첫 마을', rect: RECT }, spawn: { young: [FIELD], boss: [-73, 123] } }); return T; };
const page = W => new Function('WORLD', 'P', 'C45', `${line('const apart = ')}\n${line('const inWas = ')}\n${line('function surfacePos')}\n${src.slice(src.indexOf('\n    for (const p of WORLD.portals) { if (Math.abs(p.p[0] - x) > 600'), src.indexOf('\nfunction tpCost'))}\nreturn { apart, mapAt, inWas, tpHere };`);
const live = T => { const L = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: T }); clearInterval(L.tickT); clearInterval(L.cntT); return L; };

test('a place kept in the town that went means the first town, once; everywhere else, and once the new map is played, it stays', () => {
  const T = world(), F = page()(T.world, {}, C); for (const [x, z, was] of [[0, 0, true], [100, 100, true], [-100, 100, true], [200, 200, false], [500, -300, false], [9000, 8000, false]]) {
    assert.equal(T.inWas(x, z), was, [x, z].join()); assert.equal(F.inWas(x, z), was); assert.equal(T.keeps(0, x, z), !was); assert.equal(T.keeps(1, x, z), true); assert.equal(T.keeps(7, x, z), false); }
  const K = new Terrain(root()); assert.equal(K.keeps(0, 0, 0), true, 'a world with nothing gone'); K.world = { ...K.world, mapv: 2 }; assert.equal(K.keeps(1, 500, 500), false, 'another world altogether');
  const cond = /isFinite\(S\.pz\) && (\(\(S\.pm.*?\)) \/\* a place/.exec(src); assert.ok(cond); const f = new Function('S', 'WORLD', 'inWas', 'WB', 'inOld', 'return !!(' + cond[1].trim() + ')');
  for (const pm of [undefined, 1, 7]) for (const [px, pz] of [[0, 0], [500, 500]]) { assert.equal(f({ pm, px, pz }, T.world, F.inWas, 256, () => true), T.keeps(pm | 0, px, pz), [pm, px, pz].join()); assert.equal(f({ pm, px, pz }, { ...T.world, blocks: {} }, F.inWas, 256, () => false), false, 'no ground there now'); }
});

test('remembered places: one from before leads to the first town, one remembered since stays where it is', () => {
  const T = world(), L = live(T), O = new Ops({ R: () => 0.5, now: () => 0 }), J = [], ctx = { cid: 'c', pos: [10, 10], map: L.mapNo(), place: m => L.tmPlace(m), jump: (x, z) => { J.push([x, z]); return true; } };
  const d = { lv: 5, bag: [{ id: 'tp_mark', n: 9 }], eq: {}, skl: {}, _sv: {}, tpm: [{ n: '옛', x: 5, z: 5 }, { n: '들', x: 500, z: 500 }] }; O.run('tmset', d, { n: '새' }, ctx); assert.deepEqual(d.tpm[2], { n: '새', x: 10, z: 10, v: 1 });
  for (const i of [0, 1, 2]) assert.ok(!O.run('tmgo', d, { i }, ctx).err); assert.deepEqual(J, [T.start(), [500, 500], [10, 10]]); assert.equal(d.tpm.length, 3);
});

test('the monsters that lived round the town that went are still there, and a kill of theirs counts', () => {
  const T = world(), w = new Wild(T, { salt: 's' }), n = t => w.fixed.filter(f => f.k.startsWith(t)).length; assert.ok(n('t:young') >= 1); assert.equal(n('tboss'), 1);
  const f = path.join(root(), 'world', 'apart.json'); fs.writeFileSync(f, JSON.stringify(T.world)); const W = new Where(f, T); assert.equal(W.ok('young', 0, 0), true); assert.equal(W.ok('w70', 0, 0), false);
});

test('on the map a town that stands apart is where it belongs: the dot, the numbers, the nearest town', () => {
  const W = { towns: [{ n: '새', p: [60, 10139], at: [0, -5], t: 1 }, { n: '먼', p: [600, -300], t: 2 }], portals: [{ p: [70, 10290], r: 6, to: [590, -290], s: 1 }] }, P = { x: 80, z: 10149 }, F = page()(W, P, C);
  assert.deepEqual(F.mapAt(80, 10149), [20, 5]); assert.deepEqual(F.mapAt(500, 500), [500, 500]); assert.equal(F.tpHere().n, '새', 'inside it, whatever its ways lead to'); P.x = 100; P.z = 100; assert.equal(F.tpHere().n, '새', 'on the old fields'); P.x = 500; P.z = -200; assert.equal(F.tpHere().n, '먼');
});

const REAL = new Terrain(), RW = REAL.world;
test('the ways of the real world lead there and back, onto free ground, and never straight back', { skip: !RW.was && 'no town stands apart in this world' }, () => {
  const L = live(REAL), S = RW.portals.filter(p => p.s), T0 = RW.towns[0], away = p => Math.hypot(p[0] - T0.p[0], p[1] - T0.p[1]) < 300; assert.equal(S.length, 8);
  for (const p of S) { assert.equal(REAL.blocked(p.to[0], p.to[1], 0.5), false, p.to.join()); assert.equal(REAL.blocked(p.p[0], p.p[1], 0.35), false, p.p.join()); assert.notEqual(away(p.p), away(p.to)); assert.ok(L.jumpOk(p.p[0], p.p[1], p.to[0], p.to[1]));
    for (const q of RW.portals) assert.ok(Math.hypot(q.p[0] - p.to[0], q.p[1] - p.to[1]) > q.r + 3, 'arrives in another way: ' + p.to); assert.ok(away(p.to) ? p.n === T0.n : RW.zones.some(z => z.n === p.n && z.k === 0 && z.m && REAL.zoneAt(...p.to)), p.n); }
  assert.equal(L.inTown(...REAL.start()), true); assert.equal(L.inTown(...REAL.home()), true); assert.equal(L.inTown(...T0.at), false, 'the old place is a field now');
  for (const k in RW.spawn) for (const q of k === 'boss' ? [RW.spawn.boss] : RW.spawn[k]) assert.equal(REAL.blocked(q[0], q[1], 0.35), false, k + ' ' + q);
  const w = new Wild(REAL, { salt: 's' }); assert.ok(w.fixed.some(f => f.k === 'tboss'));
});
