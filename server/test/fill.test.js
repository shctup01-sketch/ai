'use strict';
// A hunter with few monsters left round them: places on the screen whose rest is over fill up from beside it (wild.js: FILL, enter).
const test = require('node:test'), assert = require('node:assert');
const { Wild, FILL } = require('../src/wild'), { Terrain } = require('../src/terrain'), RG = require('../src/regen');
const T = new Terrain();
function field(name, seed = 7) { let sd = seed; const R = () => (sd = sd * 16807 % 2147483647) / 2147483647; const c = { t: 1e6 }; const w = new Wild(T, { now: () => c.t * 1000, R, salt: 'f' + seed }); const Z = T.world.zones.find(z => RG.idOf(z) === name || z.n === name); assert.ok(Z, name);
  let at = null; for (let i = 0; i < 900000 && !at; i++) { const x = -900 + R() * 1800, z = -900 + R() * 1800; if (T.zoneAt(x, z) === Z && !T.blocked(x, z, 1) && [[25, 0], [-25, 0], [0, 25], [0, -25]].every(d => T.zoneAt(x + d[0], z + d[1]) === Z)) at = [x, z]; } assert.ok(at, 'a place on ' + name);
  const p = { id: 1, cid: 'a', acc: 'a', x: at[0] * 100, z: at[1] * 100, sx: 0, fillT: c.t + 3, def: { ac: -90, ev: 0, dr: 999, mr: 200, lv: 5 }, safe: false, dead: false, mvT: 0 }, came = [];
  const spawn = w.spawn; w.spawn = function (s, ch, fill, way) { const rdy = [s.ready, s.full || 0], on = way && !this.clear(s.x, s.z), m = spawn.apply(this, arguments); if (m && way) came.push({ m, s, rdy, on, hid: this.clear(m.x, m.z), t: c.t }); return m; };
  const run = (sec, each) => { for (let k = 0; k < sec * 10; k++) { c.t += 0.1; if (each) each(k); w.tick(0.1, [p]); } }; return { w, p, c, came, run, Z, at }; }
const round = f => f.w.near(f.p).filter(m => !m.dead && !m.T.ani && !m.T.boss && Math.hypot(m.x - f.at[0], m.z - f.at[1]) < FILL.R).length;
const clear = f => { for (const m of f.w.mobs.values()) if (!m.T.ani && !m.dead) f.w.hurt(f.p, m, m.hp, 0, 0); };

test('fill: round someone who hunts there are soon a few again; each comes from beside the screen, walks to its place and gets there', () => {
  const f = field('하르벤 들길'); f.run(5); clear(f); let low = 0, n = 0; f.run(240, k => { f.p.actT = f.c.t; f.w.mobs.forEach(m => { if (m.st === 'chase') m.tgt = null; }); if (k > 900 && k % 10 === 0) { n++; if (round(f) < 2) low++; } });
  assert.ok(f.came.length >= 3, 'came ' + f.came.length); assert.ok(low / n < 0.2, 'nearly empty ' + low + ' of ' + n);
  for (const c of f.came) { assert.ok(c.hid, 'nobody sees where it begins'); assert.ok(c.on, 'its place is on the screen'); assert.ok(c.t >= Math.max(...c.rdy) - 1e-6, 'its rest is over'); }
  const old = f.came.filter(c => f.c.t - c.t > 60); assert.ok(old.length, 'some long ago'); for (const c of old) assert.ok(c.m.st !== 'home' || c.m.dead, 'it is where it belongs');
});

test('fill: nobody comes to someone who only stands there, nor on a ground with 0, nor more than the number of the ground', () => {
  const a = field('하르벤 들길'); a.run(5); a.run(120); assert.equal(a.came.length, 0, 'not hunting');
  const b = field('하르벤 앞들'); b.run(5); clear(b); b.run(150, () => { b.p.actT = b.c.t; }); assert.equal(b.came.length, 0, 'none there');
  const c = field('하르벤 들길', 11); c.run(5); const seen = []; const e = c.w.enter; c.w.enter = function (p, now) { const n0 = c.came.length, had = this.near(p).filter(m => !m.dead && !m.T.ani && !m.T.boss && Math.min(Math.hypot(m.x - p.x / 100, m.z - p.z / 100), Math.hypot(m.home[0] - p.x / 100, m.home[1] - p.z / 100)) < FILL.R).length; e.call(this, p, now); if (c.came.length > n0) { seen.push(had); assert.equal(c.came.length, n0 + 1, 'one at a time'); } };
  clear(c); c.run(200, () => { c.p.actT = c.c.t; }); assert.ok(seen.length); assert.ok(seen.every(n => n < FILL.N), 'had ' + seen);
});

test('fill: many hunters cost the server little', () => {
  const f = field('하르벤 들길', 3), ps = []; for (let i = 0; i < 300; i++) ps.push({ ...f.p, id: i + 1, cid: 'c' + i, acc: 'a' + i, x: f.p.x + (i % 20) * 900, z: f.p.z + (i / 20 | 0) * 900 }); const go = on => { const L = []; for (let k = 0; k < 41; k++) { f.c.t += 0.5; for (const p of ps) p.actT = on ? f.c.t : -1e9; const t0 = process.hrtime.bigint(); f.w.scan(ps); L.push(Number(process.hrtime.bigint() - t0) / 1e6); } return L.sort((a, b) => a - b)[20]; };   /* the middle one: a busy computer stops a few of them for long */
  go(false); const off = go(false), on = go(true); assert.ok(on - off < 60, `a scan ${off.toFixed(1)} ms, with hunters ${on.toFixed(1)} ms`); console.log(`  300 people: a scan ${off.toFixed(2)} ms, all hunting ${on.toFixed(2)} ms`);
});

test('fill: one that walks past a hunter of another place stays there; one on its way to a place of theirs goes on', () => {
  for (const [far, stays] of [[1, true], [0, false]]) { const f = field('하르벤 들길', 5); f.p.det = 2; f.run(5, () => { f.p.actT = f.c.t; }); const m = [...f.w.mobs.values()].find(q => !q.T.ani && !q.T.boss && !q.dead); assert.ok(m);
    m.x = f.at[0] + 14; m.z = f.at[1]; m.st = 'home'; m.inn = 1; m.tgt = null; m.path = null; const h = far ? [f.at[0] + 14, f.at[1] + FILL.R + 12] : [f.at[0] + 14, f.at[1] + 12]; m.home = h.slice(); f.w.tick(0.1, [f.p]); assert.equal(Math.hypot(m.home[0] - h[0], m.home[1] - h[1]) > 1, stays, far ? 'stays' : 'goes on'); }
});

test('fill: one that went after somebody on its way in goes to its own place when it lets go, whoever stands where it was led', () => {
  const f = field('하르벤 들길', 5); f.p.det = 2; f.run(5, () => { f.p.actT = f.c.t; }); const m = [...f.w.mobs.values()].find(q => !q.T.ani && !q.T.boss && !q.dead); assert.ok(m);
  m.x = f.at[0] + 14; m.z = f.at[1]; const h = [f.at[0] + 14, f.at[1] + FILL.R + 12]; m.home = h.slice(); m.inn = 1; m.path = null; m.st = 'chase'; m.tgt = f.p; f.w.tick(0.1, [f.p]); assert.equal(m.st, 'chase');
  m.st = 'home'; m.tgt = null; m.path = null; for (let k = 0; k < 20; k++) { m.x = f.at[0] + 14; m.z = f.at[1]; f.c.t += 0.1; f.w.tick(0.1, [f.p]); assert.deepEqual(m.home, h); if (m.st !== 'home') { m.st = 'home'; m.tgt = null; } }
});

test('fill: where a ground has a time between two, hunters standing together wait it out', () => {
  const n = Object.keys(FILL.GAP)[0], f = field(n); assert.ok(FILL.GAP[n] > 0); f.run(5); clear(f); f.run(300, () => { f.p.actT = f.c.t; clear(f); f.p.actT = f.c.t; }); for (let i = 1; i < f.came.length; i++) assert.ok(f.came[i].t - f.came[i - 1].t >= FILL.GAP[n] - 1e-6, 'too soon');
  assert.ok(f.came.length, 'some came');
});
