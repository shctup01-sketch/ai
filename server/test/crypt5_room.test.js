'use strict';
// The first burial room of the first floor, in the pictures of its floor (tools/world/dungeons/crypt5_f1.json, laid by tools/world/dungeon.py): its four doors, its ground, its bowls of fire, and that nothing stands there twice
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
process.env.WORLD_OPEN = 'crypt5';
const RPG = path.join(__dirname, '../../rpg/world/'), TOOL = path.join(__dirname, '../../tools/world/'), J = f => JSON.parse(fs.readFileSync(f, 'utf8')), R = J(RPG + 'crypt5.json'), CK = J(TOOL + 'crypt/crypt5_check.json'), C = J(TOOL + 'dungeons/crypt5_f1_r2.json');
const { Terrain } = require('../src/terrain'), { Live } = require('../src/live'), T = new Terrain(), D = Math.hypot, A = CK.areas[1], [, CX, CZ] = A.rooms.find(q => q[0] === 'R2'), DOORS = A.doors.filter(q => /^R2와 /.test(q[0]));
const inside = (P, x, z) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const [a, b] = P[i], [e, f] = P[j]; if ((b > z) !== (f > z) && x < (e - a) * (z - b) / (f - b) + a) c = !c; } return c; }, ROOM = C['바닥 둘레'].map(([x, z]) => [CX + x * 0.93, CZ + z * 0.93]);
const names = J(RPG + 'crypt5.json').names, put = Object.keys(R.blocks).flatMap(k => { const [i, j] = k.split('_').map(Number), f = RPG + `o_${(R.blocks[k][2] || {}).n || k}.bin`; if (!fs.existsSync(f)) return []; const b = fs.readFileSync(f), L = []; for (let q = 0; q + 6 <= b.length; q += 6) L.push([names[b.readInt16LE(q)], i * 256 + b.readInt16LE(q + 2) / 16, j * 256 + b.readInt16LE(q + 4) / 16]); return L; });
const OWN = put.filter(q => /^c5_f1_/.test(q[0]) && !R.props[q[0]].im && inside(ROOM, q[1], q[2]));

test('its four doors: one walks out of each and comes back, step by step, and each is as wide as it is drawn', () => { const L = Object.create(Live.prototype); L.terrain = T; const p = {}; assert.equal(DOORS.length, 4); let steps = 0;
  for (const [n, x, z, X, Z, wide] of DOORS) { const u = D(X - CX, Z - CZ) > D(x - CX, z - CZ) ? [X, Z] : [x, z]; assert.ok(wide >= 6, `${n} ${wide}`);
    for (const [a, b] of [[[CX, CZ], u], [u, [CX, CZ]]]) { const way = T.findPath(...a, ...b); assert.ok(way && D(way.at(-1)[0] - b[0], way.at(-1)[1] - b[1]) < 1, n); let [ax, az] = a; for (const [bx, bz] of way) for (let d = D(bx - ax, bz - az), k = Math.ceil(d / 0.5), i = 1, sx = ax, sz = az; i <= k; i++) { const qx = sx + (bx - sx) * i / k, qz = sz + (bz - sz) * i / k; assert.ok(L.moveOk(p, ax, az, qx, qz, 0), `${n}: held at ${ax} ${az}`); [ax, az] = [qx, qz]; steps++; } } }
  assert.ok(steps > 200, String(steps)); });

test('no ground in it from which one cannot get out', () => { const S = 0.125, key = (i, j) => i * 1000 + j, open = new Set(); for (let i = -260; i <= 260; i++) for (let j = -260; j <= 260; j++) { const x = CX + i * S, z = CZ + j * S; if (inside(ROOM, x, z) && !T.blocked(x, z, 0.45)) open.add(key(i, j)); }
  const seen = new Set([key(0, 0)]), q = [key(0, 0)]; assert.ok(open.has(key(0, 0))); for (const k of q) for (const d of [1, -1, 1000, -1000]) if (open.has(k + d) && !seen.has(k + d)) { seen.add(k + d); q.push(k + d); } const lost = [...open].filter(k => !seen.has(k)); assert.equal(lost.length, 0, lost.slice(0, 5).join(' ')); assert.ok(open.size * S * S > 1200, `${open.size * S * S} m2`); });

test('six bowls, five of them burn, each with the light and the flame of its own; the sixth is cold', () => { const B = OWN.filter(q => R.props[q[0]].t > 1.5 && /_brazier_\d+$/.test(q[0])), F = OWN.filter(q => R.props[q[0]].an), lit = B.filter(q => R.props[q[0]].lt); assert.equal(B.length, 6); assert.equal(lit.length, 5); assert.equal(F.length, 5);
  for (const b of lit) assert.equal(F.filter(f => D(f[1] - b[1], f[2] - b[2]) < 1.5).length, 1, b[0]); for (const b of B) if (!lit.includes(b)) { assert.equal(F.filter(f => D(f[1] - b[1], f[2] - b[2]) < 1.5).length, 0); assert.ok(T.blocked(b[1], b[2], 0.2)); } assert.ok(new Set(lit.map(q => R.props[q[0]].lt[5])).size === 5); });

test('nothing stands there twice: every thing in the room is of its own pictures, each laid once', () => { const other = put.filter(q => !/^c5_f1_/.test(q[0]) && inside(ROOM, q[1], q[2])); assert.deepEqual(other.map(q => q[0]), []); assert.equal(new Set(OWN.map(q => q.join())).size, OWN.length);
  const add = put.filter(q => (R.props[q[0]] || {}).add); assert.equal(add.length, 3); for (const q of add) { assert.equal(R.props[q[0]].flat, 1); assert.ok(D(q[1] - CX, q[2] - CZ) < 40, q.join(' ')); } });
