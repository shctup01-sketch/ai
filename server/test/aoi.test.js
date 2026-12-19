'use strict';
const test = require('node:test');
const assert = require('node:assert');
const R = require('../shared/rules');
const { Grid } = require('../src/aoi');
const { makeZone } = require('./helpers');

test('grid query returns exactly the entities within r, across moves and removals', () => {
  const g = new Grid(-100, -100, 100, 100, 14), ents = [];
  let s = 1; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 400; i++) { const e = { id: i, x: rnd() * 200 - 100, z: rnd() * 200 - 100 }; g.insert(e); ents.push(e); }
  for (let round = 0; round < 20; round++) {
    for (const e of ents) { e.x = Math.max(-100, Math.min(99, e.x + rnd() * 10 - 5)); e.z = Math.max(-100, Math.min(99, e.z + rnd() * 10 - 5)); g.move(e); }
    if (round === 10) for (let i = 0; i < 100; i++) g.remove(ents.pop());
    const qx = rnd() * 160 - 80, qz = rnd() * 160 - 80, r = 20, got = new Set();
    g.each(qx, qz, r, e => got.add(e.id));
    const want = new Set(ents.filter(e => Math.hypot(e.x - qx, e.z - qz) <= r).map(e => e.id));
    assert.deepStrictEqual([...got].sort(), [...want].sort());
  }
});

test('snapshots: enter within radius, leave beyond radius + hysteresis', () => {
  const { zone, join } = makeZone();
  const a = join(1), b = join(2);
  const step = () => { for (let i = 0; i < zone.snapEvery; i++) zone.tick(0.05); };
  const last = msgs => msgs.filter(m => m.t === 'snap').pop();
  step();
  assert.ok(last(a.msgs).a.some(row => row[0] === b.p.id), 'b visible to a at spawn');
  const teleport = (p, x, z) => { p.x = x; p.z = z; zone.grid.move(p); };
  // inside the hysteresis band: still known, no remove
  teleport(b.p, a.p.x + R.aoi.radius + R.aoi.hysteresis / 2, a.p.z);
  a.msgs.length = 0; step();
  assert.ok(!a.msgs.some(m => m.r && m.r.includes(b.p.id)));
  // beyond: removed
  teleport(b.p, a.p.x + R.aoi.radius + R.aoi.hysteresis + 1, a.p.z);
  a.msgs.length = 0; step();
  assert.ok(last(a.msgs).r.includes(b.p.id), 'b removed');
  // back in the band: not re-added until inside the radius
  teleport(b.p, a.p.x + R.aoi.radius + 1, a.p.z);
  a.msgs.length = 0; step();
  assert.ok(!a.msgs.some(m => m.a && m.a.some(row => row[0] === b.p.id)));
  teleport(b.p, a.p.x + R.aoi.radius - 1, a.p.z);
  a.msgs.length = 0; step();
  assert.ok(last(a.msgs).a.some(row => row[0] === b.p.id), 'b re-added');
  // leaving the zone removes it as well
  zone.handle({ op: 'leave', sid: 2 });
  a.msgs.length = 0; step();
  assert.ok(last(a.msgs).r.includes(b.p.id));
});

test('events are only delivered near the viewer; private events only to their owner', () => {
  const { zone, join } = makeZone();
  const a = join(1), b = join(2);
  b.p.x += 200; zone.grid.move(b.p);
  zone.event(a.p.x, a.p.z, null, ['h', 1, 2, 5, 0]);
  zone.event(0, 0, a.p, ['gold', 9]);
  for (let i = 0; i < zone.snapEvery; i++) zone.tick(0.05);
  const evA = a.msgs.filter(m => m.ev).flatMap(m => m.ev), evB = b.msgs.filter(m => m.ev).flatMap(m => m.ev);
  assert.ok(evA.some(e => e[0] === 'h') && evA.some(e => e[0] === 'gold'));
  assert.ok(!evB.some(e => e[0] === 'h' || e[0] === 'gold'));
});
