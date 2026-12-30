'use strict';
// Where a kill may be claimed: the ground says which zone a spot belongs to. Every place a monster comes up at must count, however far
// from the middle of its zone, and nothing far from where the type lives may.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs'), os = require('os'), path = require('path');
const { Terrain } = require('../src/terrain'), { Wild } = require('../src/wild'), { Where, EDGE } = require('../src/where'), { Ops } = require('../src/ops'), { Tickets } = require('../src/tickets'), { GD } = require('../src/econ'), RG = require('../src/regen');

let TER = null; const ter = () => { if (!TER) { TER = new Terrain(); while (TER.warm()); } return TER; };
const { ground, root, FIELD, FLOOR } = require('./ground');
const NOBODY = { cid: 'a', srv: 's1', pos: null, cash: 0, glv: 0 };

test('every place of the world where a monster comes up counts, and no monster of the open land is without a place', () => {
  const T = ter(), W = new Where(undefined, T), w = new Wild(T, { salt: 's' }); let n = w.fixed.length; const no = [], live = new Set(w.fixed.map(s => GD.MT[s.type].name));
  for (const s of w.fixed) if (!W.ok(s.type, s.x, s.z)) no.push([s.type, s.x, s.z]);
  for (const k in T.world.blocks) { const [bi, bj] = k.split('_').map(Number);
    for (let i = 0; i < 16; i++) for (let j = 0; j < 16; j++) for (const s of w.cell(bi * 16 + i, bj * 16 + j).s) for (const t of s.Z ? RG.kindsOf(s.Z) : [s.type]) { n++; live.add(GD.MT[t].name); if (!W.ok(t, s.x, s.z)) no.push([t, s.x, s.z]); }   /* whoever may be drawn there */
    w.cells.clear(); }
  const open = !!T.world.bosses, want = open ? [...new Set(T.world.zones.flatMap(z => z.m || []).concat(T.world.bosses.map(b => b[0])))] : [...Object.keys(GD.DROP), ...Object.keys(GD.BOSSDROP)].filter(t => GD.MT[t]);   /* a world that names its bosses opens region by region: only what its grounds say must be there */
  assert.ok(n > (open ? 40 * T.world.zones.filter(z => z.k === 0 && (z.m || []).length).length : 10000), 'places looked at: ' + n); assert.deepEqual(no, []); for (const t of want) assert.ok(GD.MT[t], 'no such monster: ' + t);
  // a map that leaves one out takes it, and whatever only it drops, out of the game without a word (by name: some kinds of the old town share theirs with one of the open country)
  assert.deepEqual([...new Set(want.map(t => GD.MT[t].name))].filter(q => !live.has(q)), []);
});

test('a zone counts to its edge and a little over it, whatever its size; beyond that it does not', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'where-')), file = path.join(dir, 'world.json');
  try {
    const zones = [{ n: 'long', k: 0, m: ['w01'], c: [0, 0] }, { n: 'next', k: 0, m: ['w02'], c: [2100, 0] }, { n: 'no centre given', k: 0, m: ['w03'] }]; fs.writeFileSync(file, JSON.stringify({ zones }));
    const W = new Where(file, { zoneAt: (x, z) => z < 0 || z > 200 ? null : x >= 0 && x < 2000 ? zones[0] : x >= 2000 && x < 2200 ? zones[1] : x >= 4000 && x < 4100 ? zones[2] : null });
    assert.ok(W.ok('w01', 5, 5)); assert.ok(W.ok('w01', 1990, 100), 'two kilometres from the middle, still the zone');
    assert.ok(W.ok('w01', 2000 + EDGE - 2, 100), 'followed a little way over the border'); assert.ok(!W.ok('w01', 2000 + EDGE + 4, 100)); assert.ok(W.ok('w02', 2100, 100)); assert.ok(!W.ok('w02', 1900, 100));
    assert.ok(W.ok('w03', 4050, 50)); assert.ok(!W.ok('w04', 100, 100), 'lives nowhere here'); assert.ok(!W.ok('w01', NaN, 5));
    fs.writeFileSync(file, JSON.stringify({ zones, fauna: [['sheep', 100, 100]] })); const A = new Where(file, { zoneAt: () => zones[0] }); assert.ok(A.ok('sheep', 125, 100), 'an animal, round its own place'); assert.ok(!A.ok('sheep', 180, 100)); assert.ok(!A.ok('hare', 100, 100));
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

test('far from where it lives nothing counts: other grounds, other floors, a boss away from its lair', () => {
  const T = ground(), W = new Where(path.join(root(), 'world/world.json'), T), far = [900, 900];
  assert.ok(W.ok('h_thief', ...FIELD)); assert.ok(!W.ok('w31', ...FIELD)); assert.ok(W.ok('w31', ...far)); assert.ok(!W.ok('h_thief', ...far)); assert.ok(!W.ok('h_thief', 60000, 60000));
  assert.ok(W.ok('w10', ...FLOOR[1])); assert.ok(!W.ok('w10', ...FLOOR[0]), 'it lives a floor below');
  const all = new Set(T.world.zones.flatMap(q => q.m || []));
  for (const [t, x, y] of GD.BOSS_AT) { assert.ok(W.ok(t, x, y), t); assert.ok(W.ok(t, x + 100, y), t); if (!all.has(t)) assert.ok(!W.ok(t, x + 400, y), t + ' far from its lair'); }
});

test('a kill of a monster the server ran itself is paid wherever it fell; one without a ticket is not', () => {
  const tickets = new Tickets(), ops = new Ops({ where: { ok: () => false }, tickets, R: () => 0.5 }), d = { lv: 1, exp: 0, gold: 0, cls: 'knight', bag: [], eq: {}, skl: {}, _sv: {} };
  const tk = tickets.add('a', { t: 'w01', e: 0, x: 5000, z: 5000 }), r = ops.run('kill', d, { k: [{ tk }, { tk: 'none' }] }, NOBODY).r.k; assert.ok(r[0].exp > 0, JSON.stringify(r)); assert.equal(r[1].no, 'ticket');
});
