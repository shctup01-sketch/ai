'use strict';
// Who left (or stood there when a release came) where a tower, a wagon or an arch has been put since comes back in the middle of it. The server keeps that place, as open ground lies
// within 3 m (Terrain.ground), so the page's first step has to set them free: offWall() finds open ground from every spot inside the big things, and from there one can walk away
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Terrain } = require('../src/terrain'), RPG = path.join(__dirname, '../../rpg'), W = path.join(RPG, 'world'), R = 0.3;
const src = fs.readFileSync(path.join(RPG, 'index.html'), 'utf8').replace(/\r/g, ''), body = /\n(function offWall\(\) \{[\s\S]*?\n(?: [^\n]*\n)*)/.exec(src)[1];
const T = new Terrain(), blocked = (x, z, r) => T.blocked(x, z, r), P = { x: 0, z: 0, r: R }, offWall = new Function('WORLD', 'P', 'inOld', 'wCell', 'blocked', body + 'return offWall;')({}, P, () => false, () => 0, blocked);
const inside = (x, z, F) => { let c = false; for (let i = 0, j = F.length - 1; i < F.length; j = i++) { const [ax, az] = F[i], [bx, bz] = F[j]; if (az > z !== bz > z && x < (bx - ax) * (z - az) / (bz - az) + ax) c = !c; } return c; };
const WAY = new Map(), away = (x, z) => { const k = x.toFixed(2) + ',' + z.toFixed(2); if (!WAY.has(k)) WAY.set(k, walk(x, z)); return WAY.get(k); };
const walk = (x0, z0) => { const s = 0.25, seen = new Set(['0,0']); let q = [[0, 0]]; while (q.length) { const n = []; for (const [a, b] of q) for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) { const k = (a + u) + ',' + (b + v); if (seen.has(k)) continue; seen.add(k);
  if (T.blocked(x0 + (a + u) * s, z0 + (b + v) * s, R)) continue; if (Math.hypot(a + u, b + v) * s > 12) return true; n.push([a + u, b + v]); } q = n; } return false; };
test('a hero whose place lies inside a big thing that was put there since steps out of it and can walk away', () => {
  const J = JSON.parse(fs.readFileSync(path.join(W, 'props.json'), 'utf8')).props, N = Object.keys(J); let things = 0, spots = 0, far = 0;
  for (const f of fs.readdirSync(W)) { const m = /^o_(-?\d+)_(-?\d+)\.bin$/.exec(f); if (!m || !T.world.blocks[m[1] + '_' + m[2]]) continue; const b = fs.readFileSync(path.join(W, f));
    for (let i = 0; i < b.length; i += 6) { const n = N[b.readInt16LE(i)]; if (!/^big_\d/.test(n)) continue; const X = m[1] * 256 + b.readInt16LE(i + 2) / 16, Z = m[2] * 256 + b.readInt16LE(i + 4) / 16; things++;
      for (let x = Math.floor(X) - 8.75; x < X + 9; x += 0.5) for (let z = Math.floor(Z) - 8.75; z < Z + 9; z += 0.5) { if (!J[n].foot.some(F => inside(x - X, z - Z, F)) || !T.blocked(x, z, R) || !T.ground(x, z)) continue; spots++;
        P.x = x; P.z = z; offWall(); const at = `${n} ${x},${z}`; assert.equal(T.blocked(P.x, P.z, R), false, at); assert.ok(away(P.x, P.z), at); far = Math.max(far, Math.hypot(P.x - x, P.z - z)); } } }
  assert.ok(things > 30, 'things ' + things); assert.ok(spots > 500, 'spots ' + spots); assert.ok(far > 2.05 && far < 6, 'farthest ' + far);
});
test('who stands on open ground is left where they are', () => { const [x, z] = T.start(); P.x = x; P.z = z; offWall(); assert.deepEqual([P.x, P.z], [x, z]); });
