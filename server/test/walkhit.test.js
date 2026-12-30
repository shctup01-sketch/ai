'use strict';
// A monster struck from afar: it walks on as before (the server never stops it for a blow) and the page shows it walking, never gliding in its flinch. One that stands still flinches.
// The real walk of the server and the real page side by side: rows ten times a second, 80 ms late, sixty pictures a second
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), { ground, FIELD } = require('./ground'), { Wild } = require('../src/wild'), E = require('../src/econ');
const RPG = path.join(__dirname, '../../rpg/'), DT = 1 / 60, W0 = JSON.parse(fs.readFileSync(RPG + 'world/world.json', 'utf8')), KINDS = [...new Set(W0.zones.flatMap(z => z.m || []))].filter(k => E.GD.MT[k] && !E.GD.MT[k].ani);
let ev = null;
const start = () => { if (ev) return; const rf = fs.readFileSync; fs.readFileSync = (f, ...a) => { const r = rf(f, ...a); return typeof r === 'string' && /index\.html$/.test(String(f)) ? r.replace('const LIV = ONL ?', 'const LIV = true ?') : r; };   /* as if signed in: the monsters are the server's */
  try { ev = page().ev; } finally { fs.readFileSync = rf; } ev('SVM.on = 1; PPM = 26.83; MOB = ' + rf(RPG + 'mobs/mobs.json', 'utf8') + '; Object.assign(MT, ' + JSON.stringify(W0.mt) + '); for (const k in HARBT) if (MT[k]) Object.assign(MT[k], HARBT[k]); 0'); };
function run(type, d, gap, how) { start();
  let t = 1e6, s = 7; const R = () => (s = s * 16807 % 2147483647) / 2147483647, W = new Wild(ground(), { now: () => t * 1000, R, ticket: () => 'x' }), p = { cid: 'a', x: FIELD[0] * 100, z: FIELD[1] * 100, fillT: 0, def: {}, realm: { wild: W }, lvS: 60 };
  for (let i = 0; i < 30 && !W.mobs.size; i++) { t += 0.1; W.tick(0.1, [p]); } const L = [...W.mobs.values()], m = L[0]; for (const q of L) if (q !== m) { W.mobs.delete(q.id); q.site.mob = null; } W.scan = () => { };
  Object.assign(m, { T: E.GD.MT[type], type, hp: 1e6, max: 1e6, x: FIELD[0], z: FIELD[1], home: [...FIELD], st: 'idle', wait: 99 }); p.x = Math.round((m.x + d * 0.8) * 100); p.z = Math.round((m.z + d * 0.6) * 100);
  ev(`mobs.length = 0; SVM.ids.clear(); SVM.hq.clear(); P.x = ${p.x / 100}; P.z = ${p.z / 100}; P.dead = false; clock = ${t}; svmAdd(${JSON.stringify(W.row(m))}); window.Q = SVM.ids.get(${m.id}); 0`);
  const out = [], mv = {}, seen = new Set(), t0 = t + 0.5; let hitT = t0, tk = t, reach = null, lag = 0, n = 0;
  for (let i = 0; i < 60 * 25 && !(reach && t > reach + 1.5); i++) { t += DT; ev(`clock = ${t}; 0`);
    if (t >= tk) { tk += 0.1; W.tick(0.1, [p]); out.push([t + 0.08, [m.id, Math.round(m.x * 100), Math.round(m.z * 100), m.d, W.code(m), Math.ceil(m.hp), 0, 1, 0]]); } while (out.length && out[0][0] <= t) ev(`svmUpd(${JSON.stringify(out.shift()[1])}); 0`);
    if (t >= hitT && (gap || !n)) { hitT += gap; n++; W.hurt(p, m, 1); ev(how === 'skill' ? 'skHit(Q, { v: 1 }, { big: 1 }); 0' : '(() => { const r = Math.random; Math.random = () => 0.5; try { hurtMob(Q, 1); } finally { Math.random = r; } })(); 0'); }
    const c = ev('[Q.x, Q.z]'); ev(`svmTick(${DT}); 0`); const a = ev('[Q.x, Q.z, Q.anim]'), g = Math.hypot(a[0] - c[0], a[1] - c[1]); seen.add(a[2]); if (g > 1e-4) mv[a[2]] = (mv[a[2]] || 0) + g; lag = Math.max(lag, Math.hypot(a[0] - m.x, a[1] - m.z)); if (!reach && m.a === 2) reach = t; }
  return { walk: mv.walk || 0, glide: (mv.hit || 0) + (mv.idle || 0) + (mv.atk || 0), reach: reach && reach - t0, lag, seen, n }; }

test('a monster struck from afar walks all the way: no stretch of it is covered in the flinch, and blows, however quick, make it no later', () => {
  for (const k of KINDS) { const free = run(k, 10, 0, 'shot'); assert.ok(free.reach > 0 || E.GD.MT[k].rng, k + ' gets there'); if (!free.reach) continue;
    for (const [gap, how] of [[0.5, 'shot'], [0.2, 'skill']]) { const r = run(k, 10, gap, how); assert.ok(r.n > (free.reach / gap) * 0.8, 'it was struck all along'); assert.ok(r.walk > 0 && r.glide < 0.12, `${k} ${how}: ${r.glide.toFixed(2)} m without its legs, ${r.walk.toFixed(2)} m walked`);
      assert.ok(Math.abs(r.reach - free.reach) < 0.35, `${k} ${how}: there after ${r.reach.toFixed(1)} s, unhurt ${free.reach.toFixed(1)} s`); assert.ok(r.lag < 1.2, k + ' lag ' + r.lag); } }
});
test('one that stands before the hero flinches at a blow', () => { const r = run('w12', 1, 0.5, 'shot'); assert.ok(r.seen.has('hit'), [...r.seen].join()); assert.ok(r.seen.has('atk')); });
