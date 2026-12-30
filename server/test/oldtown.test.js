'use strict';
// The old hand-built town is there only while world.json names it ("old"). A world without it is blocks all over: nothing under town/ is read, and the first town is a town like the others.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Terrain } = require('../src/terrain'), { Wild } = require('../src/wild'), { Live } = require('../src/live'), { Tickets } = require('../src/tickets'), { Where } = require('../src/where'), { GD } = require('../src/econ'), RG = require('../src/regen');
const { ground, root, START, FIELD } = require('./ground');
const RPG = path.join(__dirname, '../../rpg'), WORLD = JSON.parse(fs.readFileSync(path.join(RPG, 'world/world.json'), 'utf8'));

test('without the old town the server walks, finds ways, fills the hunting grounds and knows the safe ground from the blocks alone', () => {
  assert.equal(fs.existsSync(path.join(root(), 'town')), false); const T = ground();
  assert.equal(T.old, false); assert.equal(T.inOld(0, 0, 0), false); assert.equal(T.blocked(...START, 0.3), false); assert.equal(T.blocked(21, 0, 0.3), true); assert.equal(T.blocked(-9000, 0, 0.3), true, 'off the world');
  assert.equal(T.clearLine(10, 0, 30, 0), false); const way = T.findPath(10, 20, 30, 20); assert.ok(way && way.length > 1, 'round the wall'); let at = [10, 20]; for (const q of way) { assert.ok(T.clearLine(at[0], at[1], q[0], q[1], 0.2)); at = q; }
  const live = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: T }); clearInterval(live.tickT); clearInterval(live.cntT); assert.equal(live.inTown(...START), true); assert.equal(live.inTown(...FIELD), false); assert.equal(live.inTown(300, -300), true, 'a castle');
  const w = new Wild(T, { salt: 's' }), W = new Where(path.join(root(), 'world/world.json'), T); assert.deepEqual(w.fixed.map(f => f.type).sort(), GD.BOSS_AT.map(b => b[0]).sort()); let n = 0;
  for (let i = -12; i < 0; i++) for (let j = 0; j < 12; j++) for (const s of w.cell(i, j).s) { n++; assert.deepEqual(RG.kindsOf(s.Z), ['young', 'h_thief', 'h_straw']); for (const t of s.Z.m) assert.ok(W.ok(t, s.x, s.z)); assert.equal(live.inTown(s.x, s.z), false); } assert.ok(n > 30, 'places ' + n);
});

test('how the world is drawn stands in world.json, and while the old town is there it is what that town was painted for', () => {
  const v = WORLD.view; for (const k of ['PPM', 'PITCH', 'X0', 'TOP']) assert.ok(Number.isFinite(v[k]), k); assert.ok(v.PPM > 0);
  if (WORLD.old) { const t = JSON.parse(fs.readFileSync(path.join(RPG, 'town/town.json'), 'utf8')); for (const k in v) assert.equal(v[k], t[k], k); }
  assert.ok(new Terrain().world.towns.length);
});

test('a new hero, one who fell and one who leaves the market stand on free, safe ground of the first town, and page and server read the same place', () => {
  const T = new Terrain(), page = fs.readFileSync(path.join(RPG, 'index.html'), 'utf8'), m = /\nconst startAt = (.*);\n/.exec(page.replace(/\r/g, '')); assert.ok(m, 'startAt');
  const at = w => new Function('WORLD', 'MAP', `return (${m[1]})()`)(w, { spawn: { hero: [9, 9] } }), T0 = WORLD.towns[0];
  assert.deepEqual(at(WORLD), T.start()); assert.deepEqual(at({ towns: [{ p: [1, 2], a: [3, 4] }] }), [3, 4]); assert.deepEqual(at({ towns: [{ p: [1, 2] }] }), [1, 2]); assert.deepEqual(ground().start(), START); assert.deepEqual(ground().home(), [-0.7, -4.9]);
  const live = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: T }); clearInterval(live.tickT); clearInterval(live.cntT); const M = WORLD.mkt, out = WORLD.portals.find(q => q.p[0] >= M.x0 && q.p[1] >= M.z0); assert.equal(out.n, T0.n);
  for (const p of [T.start(), T.home(), out.to]) { assert.equal(T.blocked(p[0], p[1], 0.35), false, p.join()); assert.equal(live.inTown(p[0], p[1]), true, p.join()); assert.ok(live.jumpOk(1e9, 1e9, p[0], p[1]), p.join()); }
});
