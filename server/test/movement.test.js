'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { makeZone } = require('./helpers');

// find a direction from (x,z) with `len` metres of open ground
function openDir(col, x, z, len) {
  for (let a = 0; a < 8; a++) {
    const dx = Math.sin(a * Math.PI / 4), dz = Math.cos(a * Math.PI / 4);
    let ok = true; for (let s = 0.1; s <= len; s += 0.1) if (col.blocked(x + dx * s, z + dz * s, 0.3)) { ok = false; break; }
    if (ok) return [dx, dz];
  }
  throw new Error('no open direction');
}

test('walking at full speed (10 Hz moves) is accepted', () => {
  const { zone, clock, join } = makeZone();
  const { p, msgs } = join(1);
  const [dx, dz] = openDir(zone.col, p.x, p.z, 3);
  let x = p.x, z = p.z;
  for (let i = 0; i < 8; i++) {
    clock.t += 0.1; x += dx * 0.35; z += dz * 0.35;
    zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round(x * 100), z: Math.round(z * 100), d: 0, a: 1 } });
  }
  assert.strictEqual(msgs.filter(m => m.t === 'fix').length, 0);
  assert.ok(Math.abs(p.x - x) < 0.01 && Math.abs(p.z - z) < 0.01);
});

test('jittered delivery (two moves in one burst) still passes thanks to the budget', () => {
  const { zone, clock, join } = makeZone();
  const { p, msgs } = join(1);
  const [dx, dz] = openDir(zone.col, p.x, p.z, 3);
  let x = p.x, z = p.z;
  clock.t += 0.2;   // nothing for 200 ms, then two 100 ms moves at once
  for (let i = 0; i < 2; i++) { x += dx * 0.35; z += dz * 0.35; zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round(x * 100), z: Math.round(z * 100) } }); }
  assert.strictEqual(msgs.filter(m => m.t === 'fix').length, 0);
});

test('speed hack is corrected', () => {
  const { zone, clock, join } = makeZone();
  const { p, msgs } = join(1);
  const [dx, dz] = openDir(zone.col, p.x, p.z, 3);
  const x0 = p.x, z0 = p.z;
  clock.t += 0.1;
  zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round((x0 + dx * 2.5) * 100), z: Math.round((z0 + dz * 2.5) * 100) } });
  const fix = msgs.find(m => m.t === 'fix');
  assert.ok(fix, 'expected a fix');
  assert.strictEqual(fix.x, Math.round(x0 * 100)); assert.strictEqual(p.x, x0); assert.strictEqual(p.fixes, 1);
  // sustained 2x speed also fails once the banked budget is used up
  const r = makeZone(), q = r.join(1);
  let x = q.p.x, z = q.p.z, fixes = 0;
  for (let i = 0; i < 20; i++) { r.clock.t += 0.1; x += dx * 0.7; z += dz * 0.7; r.zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round(x * 100), z: Math.round(z * 100) } }); }
  fixes = q.msgs.filter(m => m.t === 'fix').length;
  assert.ok(fixes > 0);
});

test('moving into a wall or through one is corrected', () => {
  const { zone, clock, join } = makeZone();
  const { p, msgs } = join(1);
  // walk the 8 directions until hitting a blocked cell within 0.4 m
  let target = null;
  for (let r = 0.1; r < 30 && !target; r += 0.05) for (let a = 0; a < 8 && !target; a++) {
    const x = p.x + Math.sin(a * Math.PI / 4) * r, z = p.z + Math.cos(a * Math.PI / 4) * r;
    if (zone.col.cellBlocked(x, z)) target = [x, z];
  }
  assert.ok(target, 'no wall near spawn');
  // teleport next to it legally (test setup), then step into it
  p.x = target[0] - 0.3 * Math.sign(target[0] - p.x || 1); p.z = target[1];
  clock.t += 5;
  zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round(target[0] * 100), z: Math.round(target[1] * 100) } });
  assert.ok(msgs.some(m => m.t === 'fix'));
});

test('dead players cannot move; revive teleports to spawn with a fix', () => {
  const { zone, clock, join } = makeZone();
  const { p, msgs } = join(1);
  p.dead = true; const x = p.x;
  clock.t += 1;
  zone.handle({ op: 'msg', sid: 1, m: { t: 'mv', x: Math.round((x + 0.2) * 100), z: Math.round(p.z * 100) } });
  assert.strictEqual(p.x, x);
  zone.handle({ op: 'msg', sid: 1, m: { t: 'rv' } });
  assert.ok(!p.dead && p.hp === p.stats.maxHp && msgs.some(m => m.t === 'fix') && p.fixes === 0);
});
