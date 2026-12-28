'use strict';
const test = require('node:test');
const assert = require('node:assert');
const PR = require('../shared/protocol');
const { encode, decode } = require('../src/codec');
const { makeZone } = require('./helpers');

test('decode rejects malformed input', () => {
  for (const bad of ['', 'x', '[]', '1', 'null', '{"t":1}', '{"a":"b"}']) assert.strictEqual(decode(bad), null, bad);
  assert.deepStrictEqual(decode(Buffer.from('{"t":"mv","x":1}')), { t: 'mv', x: 1 });
  const m = { t: 'snap', tk: 3, a: [[1, 2, 'grey', '회색 늑대', 1, 2, 3, 4, 5, 6, 7, 8]], u: [[1, 3, 10, 20]], r: [4] };
  assert.deepStrictEqual(decode(encode(m)), m);
});

test('delta snapshots round-trip: client state equals server state after every snapshot', () => {
  const { zone, join, clock } = makeZone(5);
  const a = join(1);
  // stand among the young wolves so mobs move, bite, die and respawn in view
  a.p.x = -95; a.p.z = 58; a.p.safe = false; zone.grid.move(a.p);
  const state = { ents: new Map() };
  let snaps = 0, updates = 0;
  for (let t = 0; t < 1200; t++) {          // 60 s
    clock.t += 0.05;
    if (t % 13 === 0) { const T = zone.nearestTarget(a.p.x, a.p.z, 4); if (T) zone.onAttack(a.p, { id: T.id }); }
    if (a.p.dead) zone.onRevive(a.p), a.p.x = -95, a.p.z = 58, zone.grid.move(a.p);
    a.p.hp = Math.max(a.p.hp, 1);
    zone.tick(0.05);
    for (const m of a.msgs.splice(0)) {
      if (m.t !== 'snap') continue;
      const wire = decode(encode(m)); snaps++; updates += (wire.u || []).length;
      PR.applySnap(state, wire);
    }
    if (t % zone.snapEvery !== zone.snapEvery - 1) continue;
    // compare with what the server believes this viewer knows
    assert.strictEqual(state.ents.size, a.p.known.size);
    for (const e of a.p.known.keys()) {
      const c = state.ents.get(e.id);
      assert.ok(c, `missing ${e.id}`);
      assert.deepStrictEqual(c.f, Array.from(e.net), `entity ${e.id} at tick ${t}`);
      assert.strictEqual(c.kind, e.kind); assert.strictEqual(c.type, e.type);
    }
  }
  assert.ok(snaps > 100 && updates > 100, `snaps ${snaps} updates ${updates}`);
});
