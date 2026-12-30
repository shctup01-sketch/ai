'use strict';
// However many hold one monster in turn (stun, by the feet, frozen stiff), it still gets at them: a spell of it ends, and for a while after it nothing holds it (src/wild.js held)
const test = require('node:test'), assert = require('node:assert');
const { ground, FIELD } = require('./ground'), { Wild } = require('../src/wild'), E = require('../src/econ');
const SK = { archer25: [['root', 3, 15], ['stun', 2.5, 16]], archer35: [['root', 3, 15], ['stun', 2.5, 16], ['chill', 10, 12]], mage50: [['stun', 2.5, 25], ['stun', 0.5, 8]], knight25: [['stun', 1.5, 12], ['root', 4, 12]], knight40: [['stun', 5, 10], ['stun', 1.5, 12], ['root', 4, 12]] };   /* what each can hold with: how long, and how often */
function setup(type, boss, d) { let t = 1e6, s = 5; const R = () => (s = s * 16807 % 2147483647) / 2147483647, W = new Wild(ground(), { now: () => t * 1000, R, ticket: () => 'x' }), p = { cid: 'a', x: FIELD[0] * 100, z: FIELD[1] * 100, fillT: 0, def: {}, realm: { wild: W }, lvS: 60 };
  for (let i = 0; i < 30 && !W.mobs.size; i++) { t += 0.1; W.tick(0.1, [p]); } const L = [...W.mobs.values()], m = L[0]; for (const q of L) if (q !== m) { W.mobs.delete(q.id); q.site.mob = null; } W.scan = () => { };
  Object.assign(m, { T: Object.assign({}, E.GD.MT[type], boss ? { boss: 1 } : {}), type, hp: 1e9, max: 1e9, x: FIELD[0], z: FIELD[1], home: [...FIELD], st: 'idle', wait: 99 }); p.x = Math.round((m.x + d * 0.8) * 100); p.z = Math.round((m.z + d * 0.6) * 100);
  return { W, p, m, now: () => t, step() { t += 0.1; W.tick(0.1, [p]); } }; }
// n of a kind, each holding it with whatever is ready the moment nothing holds it, while it is struck all the time
function gang(kind, type, n, boss, sec = 60) { const { W, p, m, now, step } = setup(type, boss, 10), H = Array.from({ length: n }, () => SK[kind].map(k => ({ k, at: 0 }))), t0 = now(); let reach = null, held = 0, atk = 0, was = 0, N = 0;
  while (now() - t0 < sec) { N++; const no = !(m.stun > 0 || m.root > 0); if (!no || m.chill > 0) held++;
    if (no) one: for (const h of H) for (const c of h) { const [w, v, cd] = c.k; if (now() < c.at || w === 'chill' && m.chill > 0) continue; W.hurt(p, m, 1, w === 'stun' ? v : 0, 0, null, w === 'root' ? v : 0, w === 'chill' ? v : 0); if (m.stun > 0 || m.root > 0 || w === 'chill' && m.chill > 0) { c.at = now() + cd; break one; } }
    W.hurt(p, m, 1); step(); if (m.a === 2 && !was) { atk++; reach = reach || now() - t0; } was = m.a === 2; }
  return { reach, held: held / N, atk }; }

test('one hunter alone holds a monster as long as before, up to the levels of the first land', () => { for (const [k, h] of [['archer25', 0.35], ['knight25', 0.44]]) { const r = gang(k, 'w12', 1); assert.ok(Math.abs(r.held - h) < 0.06, `${k}: held ${(r.held * 100).toFixed(0)}%`); } });
test('no number of hunters keeps a monster from ever getting at them', () => { for (const k in SK) for (const n of [2, 3, 5, 10, 20]) { const r = gang(k, 'w12', n); assert.ok(r.reach && r.reach < (/35/.test(k) ? 30 : 16), `${n} ${k}: there after ${r.reach && r.reach.toFixed(1)} s`); assert.ok(r.held < 0.72, `${n} ${k}: held ${(r.held * 100).toFixed(0)}% of the time`); assert.ok(r.atk >= 6, `${n} ${k}: ${r.atk} blows a minute`); } });
test('a boss is held a fifth of the time at the most', () => { const free = gang('knight40', 'w23', 0, 1); for (const k in SK) for (const n of [5, 10, 20]) { const r = gang(k, 'w23', n, 1); assert.ok(r.held < 0.25, `${n} ${k}: held ${(r.held * 100).toFixed(0)}%`); assert.ok(r.atk > free.atk * 0.6, `${n} ${k}: ${r.atk} blows a minute, unheld ${free.atk}`); assert.ok(r.reach < free.reach * 2.2, `${n} ${k}: there after ${r.reach}`); } });
test('a longer hold may follow on a short one at once, up to the length of one spell; then half as long free; what is too short to notice frees it in no time', () => { const { W, p, m, step } = setup('w12', 0, 10);
  W.hurt(p, m, 1, 1.5); assert.ok(Math.abs(m.stun - 1.5) < 1e-6); step(); W.hurt(p, m, 1, 5); assert.ok(m.stun > 4.9, 'a charge after a shove'); W.hurt(p, m, 1, 0, 0, null, 6); assert.ok(m.root > 5.8 && m.root <= 6, 'no longer than one spell: ' + m.root);
  for (let i = 0; i < 61; i++) step(); assert.ok(!(m.stun > 0) && !(m.root > 0)); W.hurt(p, m, 1, 5, 0, null, 3, 10); assert.ok(!(m.stun > 0) && !(m.root > 0) && !(m.chill > 0), 'free now'); W.hurt(p, m, 1, 0, 2); assert.ok(m.slow > 1.9, 'a slow is no hold');
  for (let i = 0; i < 31; i++) step(); W.hurt(p, m, 1, 2); assert.ok(m.stun > 1.9, 'and three seconds later it can be held again'); });
