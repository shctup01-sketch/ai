'use strict';
// The teleporter's trips to the hunting grounds: where one lands, who may go, what it costs; and the free cash of the test run.
const test = require('node:test'), assert = require('node:assert');
const { Terrain } = require('../src/terrain'), { Live } = require('../src/live'), { Db } = require('../src/db'), { Ops } = require('../src/ops');
const T = new Terrain(undefined, 0), W = T.world, F = W.zones.filter(z => z.tp);

test('every hunting ground on the surface has one landing place: inside it, open all round, and to be walked to from the village', () => {
  const names = [...new Set(W.zones.filter(z => z.k === 0 && z.n && z.lv > 0 && !z.hide).map(z => z.n))]; assert.ok(F.length >= 7); assert.equal(new Set(F.map(z => z.n)).size, F.length, 'no ground twice'); for (const z of F) assert.ok(names.includes(z.n));
  const S = 2, k = (i, j) => i * 1e5 + j, seen = new Set(), a = W.towns[0].a, q = [[Math.round(a[0] / S), Math.round(a[1] / S)]]; seen.add(k(...q[0])); for (let h = 0; h < q.length; h++) { const [i, j] = q[h]; for (const [u, v] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) { if (seen.has(k(u, v)) || Math.abs(u) > 750 || Math.abs(v) > 750 || T.blocked(u * S, v * S, 0.4)) continue; seen.add(k(u, v)); q.push([u, v]); } }
  for (const z of F) { const [x, y] = z.tp; assert.equal(T.zoneAt(x, y).n, z.n); for (let r = 0; r <= 5; r++) for (let b = 0; b < 12; b++) assert.ok(!T.blocked(x + Math.cos(b * Math.PI / 6) * r, y + Math.sin(b * Math.PI / 6) * r, 0.3), z.n); assert.ok(seen.has(k(Math.round(x / S), Math.round(y / S))), z.n + ': no way back on foot'); assert.ok(z.lv > 0 && z.hi >= z.lv); } });

test('only beside a teleporter, only to a ground that is there, for the price that is set', () => {
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db }); live.terrain = T; const O = new Ops({}), tp = W.towns[0].npcs.find(n => n[0] === 'teleporter'), p = { id: 1, cid: 'c1', x: (tp[1] + 2) * 100, z: tp[2] * 100 }; live.all.add(p); try {
    const at = (tpf, J = []) => ({ pos: live.posOf('c1'), field: n => live.fieldAt('c1', n), jump: (x, z) => { J.push([x, z]); return live.jumpTo('c1', x, z); }, tpf, J }); let d = { gold: 500, bag: [] }, c = at(0), r = O.run('tpgo', d, { n: F[0].n }, c); assert.deepEqual([r.r.x, r.r.z], F[0].tp); assert.equal(d.gold, 500, 'free'); assert.deepEqual([p.go.x, p.go.z], F[0].tp);
    r = O.run('tpgo', d, { n: F[1].n }, at(300)); assert.equal(d.gold, 200); assert.equal(O.run('tpgo', d, { n: F[1].n }, at(300)).err, 'gold'); assert.equal(d.gold, 200);
    const lo = lv => { const q = { lv, gold: 500, bag: [] }; assert.ok(!O.run('tpgo', q, { n: F[0].n }, Object.assign(at(300), { tpl: 15 })).err); return q.gold; }; assert.deepEqual([1, 15, 16, 40].map(lo), [500, 500, 200, 200], 'nobody pays up to the level that is set');
    for (const n of ['없는 곳', '', undefined, W.towns[0].n]) assert.equal(O.run('tpgo', d, { n }, at(0)).err, 'tp_far'); p.x += 5000; assert.equal(O.run('tpgo', d, { n: F[0].n }, at(0)).err, 'tp_far', 'too far from the teleporter'); assert.equal(live.jumpOk(0, 0, F[0].tp[0], F[0].tp[1]), false, 'the place itself is no free way in');
  } finally { live.all.delete(p); live.close(); db.close(); } });
