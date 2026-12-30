'use strict';
// The page alone (no server): whoever arrives finds the ground lived in, however late the ground itself comes. An animal gives its material and no EXP, unless the owner says so
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const E = require('../src/econ'), { Ops } = require('../src/ops'), P = page(), { X, ev } = P, W = JSON.parse(P.file('world/world.json'));

test('page: the three seconds of an arrival begin when the ground is there', () => {
  X.__w = W; X.__p = JSON.parse(P.file('world/props.json')); ev('wInit(window.__w, window.__p); GRID = GRID || []'); const zi = W.zones.findIndex(z => z.k === 0 && !z.lk && (z.m || []).length > 1), at = [1000 * 256 + 128, 128];   /* a flat empty block of that ground, far from everything */
  X.__f = st => { const G = ev('new Uint8Array(262144)'), R = ev('new Uint8Array(262144)'); G.fill(zi + 1); X.__b = { bi: 1000, bj: 0, key: '1000,0', st, used: 0, mask: {}, R, G }; ev("WBLK.clear(); wcB = null; WBLK.set('1000,0', window.__b)"); };
  const run = (late, all) => { X.__f(0); ev(`mobs.length = 0; SF.cells.clear(); SF.rest.clear(); clock = 100; SF.scanT = 0; SF.walked = 0; SF.lx = null; P.x = ${at[0]}; P.z = ${at[1]}`); let n = 0; for (let t = 0; t < late + 3.5; t += 0.05) { if (t >= late) X.__b.st = all || 1; ev('clock += 0.05; sfTick()'); if (t < late) assert.equal(ev('mobs.length'), 0); } return ev('mobs.length'); };
  for (const late of [0, 1, 4, 20]) assert.ok(run(late) > 3, `${late} s late: ${ev('mobs.length')}`); assert.equal(run(1, 2), 0, 'no such ground');
  /* and then it is over: from there on only out of sight */ run(5); assert.ok(ev('clock > SF.fillT')); ev('mobs.length = 0; SF.cells.clear(); for (let i = 0; i < 100; i++) { clock += 0.05; sfTick(); }'); assert.equal(ev('mobs.length'), 0, 'nobody comes to one who stands still');
});

test('server: an animal gives no EXP to anybody and leaves its material; with EXP set by the owner it gives that', () => {
  const kill = (k, exp, lv) => { const T = E.MT[k], was = T.exp; if (exp != null) T.exp = exp; try { const O = new Ops({ R: () => 0.01, now: () => 1e12 }), d = E.fresh({}, 'knight_m'); d.lv = lv; d.exp = 0; const r = O.run('kill', d, { k: [{ t: k, x: 0, z: 0, lv: T.lv }] }, { cid: 'c', srv: 'draen' }).r.k[0]; assert.ok(!r.no, r.no); assert.equal(d.exp, r.exp); return r; } finally { T.exp = was; } };
  for (const k in E.MT) if (E.MT[k].ani) for (const lv of [1, 30]) { const r = kill(k, null, lv); assert.equal(r.exp, 0, k); assert.ok(r.drops.length === 1 && /^m_/.test(r.drops[0].id), k); }
  assert.ok(kill('hare', 40, 2).exp >= 20); assert.ok(kill('w12', null, 12).exp > 0);
});
