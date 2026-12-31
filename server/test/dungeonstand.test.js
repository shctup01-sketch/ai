'use strict';
// Those who come at somebody in a narrow place of the floors: none of them ever stands in a wall, a stone or a fire bowl, and hardly one stays where it is for nothing
const test = require('node:test'), assert = require('node:assert'); process.env.WORLD_OPEN = 'crypt5';
const { Terrain } = require('../src/terrain'), { Wild } = require('../src/wild'), D = Math.hypot;
const T = new Terrain(), UP = T.world.zones.filter(z => z.rise), rnd = s => () => (s = s * 16807 % 2147483647) / 2147483647;
const open = (x, z) => !T.blocked(x, z, 0.5) && T.zoneAt(x, z);

test('in doorways, passages and beside the fires those who come at one stand on open ground', () => { let n = 0, bad = 0, stand = 0, idle = 0, spots = 0;
  UP.forEach((Z, fi) => { const R = rnd(31 + fi), at = [];
    for (let k = 0; k < 40000 && at.length < 14; k++) { const a = Z.at[Math.floor(R() * Z.at.length)], x = a[0] + (R() - 0.5) * 40, z = a[1] + (R() - 0.5) * 40; if (open(x, z) !== Z) continue; const shut = d => T.blocked(x + d, z, 0) || T.blocked(x + d / 2, z, 0), sh = d => T.blocked(x, z + d, 0) || T.blocked(x, z + d / 2, 0); if ((shut(3) && shut(-3) || sh(3) && sh(-3)) && at.every(q => D(q[0] - x, q[1] - z) > 12)) at.push([x, z]); }
    for (let k = 0; k < 40000 && at.length < 24; k++) { const a = Z.at[Math.floor(R() * Z.at.length)], x = a[0] + (R() - 0.5) * 50, z = a[1] + (R() - 0.5) * 50; if (open(x, z) !== Z) continue; let c = 0; for (let i = 0; i < 12; i++) if (T.blocked(x + Math.cos(i * Math.PI / 6) * 1.4, z + Math.sin(i * Math.PI / 6) * 1.4, 0)) c++; if (c > 1 && c < 7 && at.every(q => D(q[0] - x, q[1] - z) > 8)) at.push([x, z]); }
    assert.ok(at.length > 15, `${Z.n} ${at.length}`); spots += at.length;
    for (const [i, a] of at.entries()) { let t = 1e6; const w = new Wild(T, { now: () => t * 1000, R: rnd(5 + i), salt: 's' }), p = { id: 1, cid: 'a', acc: 'a', x: a[0] * 100, z: a[1] * 100, sx: 0, fillT: t + 2, def: { ac: -90, dr: 999, mr: 200, lv: 5 }, safe: false, dead: false, mvT: 0 }, last = new Map();
      for (let k = 0; k < 450; k++) { t += 0.1; p.actT = t; w.tick(0.1, [p]); if (k >= 30 && k % 10 === 0) for (const m of w.mobs.values()) if (D(m.x - a[0], m.z - a[1]) < 22 && !m.dead && m.tgt !== p) { m.st = 'chase'; m.tgt = p; m.path = null; }
        if (k > 60 && k % 5 === 0) for (const m of w.mobs.values()) { if (m.dead || m.up > 0 || D(m.x - a[0], m.z - a[1]) > 25) continue; n++; if (T.blocked(m.x, m.z, 0.05)) { bad++; if (bad < 6) console.log('  in it', Z.n, m.k || m.t, m.x.toFixed(1), m.z.toFixed(1), m.st); }
          if (m.st === 'chase') { const d = D(m.x - a[0], m.z - a[1]), q = last.get(m); if (!q || D(q[0] - m.x, q[1] - m.z) > 0.4) last.set(m, [m.x, m.z, t]); else if (t - q[2] > 8 && d > 9) idle++; if (d < 9) stand++; } } } } });
  console.log(`  ${spots} places, ${n} looks, ${stand} of them at one's side, ${bad} in something, ${idle} standing still far off`); assert.ok(stand > 1000, String(stand)); assert.equal(bad, 0); });
