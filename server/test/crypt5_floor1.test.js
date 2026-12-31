'use strict';
// The first two floors in pictures of their own (tools/world/dungeons/crypt5_f1.json, crypt5_f2.json): every room and every way of it on foot, its fires, the light that falls in from above, its ground
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
process.env.WORLD_OPEN = 'crypt5';
const RPG = path.join(__dirname, '../../rpg/world/'), J = f => JSON.parse(fs.readFileSync(f, 'utf8')), R = J(RPG + 'crypt5.json'), CK = J(path.join(__dirname, '../../tools/world/crypt/crypt5_check.json')), D = Math.hypot;
const { Terrain } = require('../src/terrain'), { Live } = require('../src/live'), T = new Terrain();
const put = Object.keys(R.blocks).flatMap(k => { const [i, j] = k.split('_').map(Number), f = RPG + `o_${(R.blocks[k][2] || {}).n || k}.bin`; if (!fs.existsSync(f)) return []; const b = fs.readFileSync(f), L = []; for (let q = 0; q + 6 <= b.length; q += 6) L.push([R.names[b.readInt16LE(q)], i * 256 + b.readInt16LE(q + 2) / 16, j * 256 + b.readInt16LE(q + 4) / 16]); return L; });
const P = q => R.props[q[0]];
/* the floor, its rooms, its ways at least, the lights that fall in from above, the squares of its ground */
for (const [f, ROOMS, DOORS, STILL, SQUARES] of [[1, 13, 34, 3, 108], [2, 10, 28, 0, 90]]) { const A = CK.areas[f], OWN = put.filter(q => q[0].startsWith(`c5_f${f}_`) && q[1] > 9000);

test(f + ': every room and every way: on foot from the stairs into each room, through each door and back, step by step', () => { const L = Object.create(Live.prototype); L.terrain = T; const p = {}, S = A.rooms.find(r => r[0] === 'S1').slice(1); let steps = 0; assert.equal(A.rooms.length, ROOMS); assert.ok(A.doors.length >= DOORS, String(A.doors.length));
  const at = ([x, z]) => { for (let r = 0; r < 14; r += 0.5) for (let a = 0; a < 16; a++) { const u = x + r * Math.cos(a * Math.PI / 8), v = z + r * Math.sin(a * Math.PI / 8); if (!T.blocked(u, v, 0.6)) return [u, v]; } assert.fail(`${x} ${z}`); };
  const walk = (a, b, n) => { const way = T.findPath(...a, ...b); assert.ok(way && D(way.at(-1)[0] - b[0], way.at(-1)[1] - b[1]) < 1.5, n); let [ax, az] = a; for (const [bx, bz] of way) { const sx = ax, sz = az, k = Math.max(1, Math.ceil(D(bx - sx, bz - sz) / 0.5)); for (let i = 1; i <= k; i++) { const qx = sx + (bx - sx) * i / k, qz = sz + (bz - sz) * i / k; assert.ok(L.moveOk(p, ax, az, qx, qz, 0), `${n} ${qx.toFixed(1)} ${qz.toFixed(1)}`); ax = qx; az = qz; steps++; } } };
  for (const [n, x, z, X, Z, wide] of A.doors) { assert.ok(wide >= 6.5, `${n} ${wide}`); const a = at([x, z]), b = at([X, Z]); walk(a, b, n); walk(b, a, n); }
  /* the ground that is joined to the stairs, in half metres: every room is on it */
  const F = new Set(), key = (i, j) => i * 100000 + j, q0 = at(S).map(v => Math.round(v * 2)), q = [q0]; F.add(key(...q0)); for (const [i, j] of q) for (const [u, v] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (!F.has(key(i + u, j + v)) && !T.blocked((i + u) / 2, (j + v) / 2, 0.45)) { F.add(key(i + u, j + v)); q.push([i + u, j + v]); }
  for (const r of A.rooms) { const [x, z] = at(r.slice(1)); assert.ok([Math.floor, Math.ceil].some(f => [Math.floor, Math.ceil].some(g => F.has(key(f(x * 2), g(z * 2))))), r[0]); } assert.ok(steps > 500, String(steps)); console.log(`  ${A.doors.length} doors, narrowest ${Math.min(...A.doors.map(d => d[5]))} m, ${steps} steps, ${F.size / 4} m2 joined to the stairs`); });

test(f + ': its fires: each flame has its light, no more than ten on a screen; the light from above has none and stands still', () => { const fl = OWN.filter(q => P(q).an), lt = OWN.filter(q => P(q).lt), still = lt.filter(q => P(q).lt[7]), burn = lt.filter(q => !P(q).lt[7]); assert.equal(still.length, STILL); assert.equal(fl.length, burn.length);
  for (const b of burn) assert.equal(fl.filter(f => D(f[1] - b[1], f[2] - b[2]) < 1.6).length, 1, b.join()); for (const s of still) assert.ok(!fl.some(f => D(f[1] - s[1], f[2] - s[2]) < 1.6));
  let most = 0; for (const [, x] of burn) for (const [, , z] of burn) most = Math.max(most, burn.filter(([, u, v]) => u >= x && u <= x + 47 && v >= z && v <= z + 55).length); assert.ok(most <= 10, String(most));
  for (const r of new Set(A.fires.map(f => f[0]))) { const all = A.fires.filter(f => f[0] === r), on = all.filter(f => f[3]).length; assert.ok(on <= 5 && on >= Math.min(3, all.length), `${r} ${on} of ${all.length}`); } console.log(`  ${burn.length} fires, most on a screen ${most}`); });

test(f + ': its ground: squares that are loaded one by one, each there, none larger than a phone takes', () => { const G = OWN.filter(q => P(q).im); assert.equal(G.length, SQUARES); for (const q of G) { const p = P(q); assert.ok(p.gl && fs.existsSync(RPG + p.im), p.im); assert.ok(p.s[3] <= 1300 && p.s[4] <= 660); } assert.equal(new Set(G.map(q => q[0])).size, SQUARES); }); }
