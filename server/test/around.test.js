'use strict';
// Several monsters after one person stand round them, not in one another (wild.js: RING, ring, aside), and strike as often as they did.
const test = require('node:test'), assert = require('node:assert');
const { Wild } = require('../src/wild'), { Terrain } = require('../src/terrain');
const T = new Terrain();
// open ground, nobody else's monsters: kinds as given come from one side to somebody who stands still
function fight(kinds, sec, old, seed = 7) { let sd = seed; const R = () => (sd = sd * 16807 % 2147483647) / 2147483647, c = { t: 1e6 }, w = new Wild(T, { now: () => c.t * 1000, R, salt: 'r' }); w.scan = () => { }; if (old) w.ring = (Q, L) => { for (const m of L) m.sa = null; };
  let at = null; for (let i = 0; i < 400000 && !at; i++) { const x = -900 + R() * 1800, z = -900 + R() * 1800; if (T.zoneAt(x, z) && !T.blocked(x, z, 9) && [0, 1, 2, 3, 4, 5, 6, 7].every(k => T.clearLine(x, z, x + Math.sin(k * .785) * 12, z + Math.cos(k * .785) * 12))) at = [x, z]; } assert.ok(at, 'open ground'); w.low = () => false;   /* whichever ground this is, they come */
  const p = { id: 1, cid: 'a', acc: 'a', x: at[0] * 100, z: at[1] * 100, sx: 0, def: { ac: 10, ev: 0, dr: 0, mr: 0, lv: 30 }, safe: false, dead: false, mvT: 0 }, L = [];
  kinds.forEach((type, i) => { const s = { type, x: at[0] + 8 + i * 0.4, z: at[1] + (i % 3) * 0.3, ready: 0, mob: null, jit: 1, k: 't' + i }, m = w.spawn(s); assert.ok(m, type); m.home = [m.x, m.z]; m.st = 'chase'; m.tgt = p; L.push(m); });
  let hits = 0; const run = (n, f) => { for (let k = 0; k < n * 10; k++) { c.t += 0.1; for (const m of L) { m.hp = m.max; m.prov = c.t + 5; } hits += w.tick(0.1, [p]).filter(h => h[0] === p).length; if (f) f(k); } }; run(12); hits = 0; let near = [], walk = 0, n = 0; run(sec, () => { n++; for (const m of L) if (m.a === 1) walk++; let d = 99; for (let i = 0; i < L.length; i++) for (let j = 0; j < i; j++) d = Math.min(d, Math.hypot(L[i].x - L[j].x, L[i].z - L[j].z)); near.push(d); });
  near.sort((a, b) => a - b); return { hits, near: near[near.length >> 1], low: near[near.length * 0.05 | 0], walk: walk / n / L.length, far: Math.max(...L.map(m => Math.hypot(m.x - at[0], m.z - at[1]))), L, p, c, w, at, run }; }
const five = ['boar', 'golem', 'grey', 'fboar', 'hungry'];

test('five after one person stand round them, each on its own spot, and strike as often as before', () => {
  const o = fight(five, 60, 1), n = fight(five, 60); console.log(`  five: nearest two ${o.near.toFixed(2)} -> ${n.near.toFixed(2)} m, blows in a minute ${o.hits} -> ${n.hits}, walking ${(n.walk * 100).toFixed(1)}%`);
  assert.ok(n.near > 0.8 && n.low > 0.6, 'apart ' + n.near + ' ' + n.low); assert.ok(n.hits > o.hits * 0.95 && n.hits < o.hits * 1.05, 'blows ' + o.hits + ' ' + n.hits); assert.ok(n.walk < 0.03, 'they stand still once they have their place: ' + n.walk); assert.ok(n.far < 2.6 && o.hits > 100, 'all five fight'); });

test('ten find room too, twenty press in and none of them stops striking', () => {
  const k = n => Array.from({ length: n }, (_, i) => five[i % five.length]), a = fight(k(10), 30), o = fight(k(20), 30, 1), b = fight(k(20), 30); console.log(`  ten: nearest two ${a.near.toFixed(2)} m; twenty: blows ${o.hits} -> ${b.hits}`);
  assert.ok(a.near > 0.4, 'ten ' + a.near); assert.ok(b.hits > o.hits * 0.93, 'blows of twenty ' + o.hits + ' ' + b.hits); });

test('one alone comes and strikes exactly as it did', () => { const o = fight(['boar'], 30, 1), n = fight(['boar'], 30); assert.equal(n.hits, o.hits); assert.deepEqual([n.L[0].x, n.L[0].z], [o.L[0].x, o.L[0].z]); });

test('when the person walks on they follow and stand round again', () => { const f = fight(five, 5); let g = 0; f.run(4, () => { f.p.x += 25; f.p.mvT = f.c.t; }); f.run(6); const x = f.p.x / 100, z = f.p.z / 100; for (const m of f.L) { const d = Math.hypot(m.x - x, m.z - z); assert.ok(d < 2.6, m.type + ' ' + d); }
  for (let i = 0; i < f.L.length; i++) for (let j = 0; j < i; j++) assert.ok(Math.hypot(f.L[i].x - f.L[j].x, f.L[i].z - f.L[j].z) > 0.6); });

test('it costs the server little', () => { const t = old => { const f = fight(Array.from({ length: 12 }, (_, i) => five[i % five.length]), 1, old), a = process.cpuUsage(); f.run(200); const c = process.cpuUsage(a); return (c.user + c.system) / 1e3 / 2000; }; t(); let o = 9, n = 9; for (let i = 0; i < 4; i++) { o = Math.min(o, t(1)); n = Math.min(n, t()); if (i && n - o < 0.12) break; }   /* the best of a few: other work on the PC is not its cost */ console.log(`  twelve after one: ${o.toFixed(4)} -> ${n.toFixed(4)} ms a tick`); assert.ok(n - o < 0.12); });
