'use strict';
// The walls of the dungeon that grow thin (props.json "fd", "fm"): in the page itself, walls laid as wBuild() lays them, and who stands behind them. Nothing is drawn: a picture counts as solid wherever it lies
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const { ev, file } = page(), R = JSON.parse(file('world/crypt5.json')), WALL = R.props[Object.keys(R.props).find(n => /_wall_/.test(n) && R.props[n].fd === 1 && (R.props[n].st || []).length > 4)], OX = 300, OZ = 300;
ev(`PPM = 26.83; SP = Math.sin(0.5); CP = Math.cos(0.5); X0 = TOP = 0; window.__t = { put(L, wall) { WP = [wall]; WORLD = { blocks: {}, zones: [], see: [] }; WBLK.clear(); FADE.clear(); FDM.on = 0; FDM.t = -9; FDM.S.clear(); clock = 100; const b = { bi: 1, bj: 1, key: '1,1', used: 0, o: new Int16Array(L.flatMap(([x, z]) => [0, Math.round((x - 256) * 16), Math.round((z - 256) * 16)])) };
  if (!wBuild(b, 1e9)) throw 0; b.st = 1; WBLK.set('1,1', b); mobs.length = others.length = 0; pgA = () => ({ w: 512, d: { length: 0, __proto__: new Proxy({}, { get: () => 255 }) } }); },
  run(s) { let L = []; for (let t = 0; t < s; t += 0.05) { clock += 0.05; camDt = 0.05; L = []; fdTick(L); } return JSON.stringify({ thin: [...FADE].map(o => +o.a.toFixed(2)), drawn: L.length, S: FDM.S.size }); } }`);
const lay = (L, w = WALL) => ev(`__t.put(${JSON.stringify(L)}, ${JSON.stringify(w)})`), run = s => JSON.parse(ev(`__t.run(${s})`)), hero = (x, z) => ev(`P.x = ${x}; P.z = ${z}; P.dead = false; 0`), who = (list, L) => ev(`${list}.length = 0; for (const [x, z, dead] of ${JSON.stringify(L)}) ${list}.push({ x, z, dead: !!dead, type: 'x' }); 0`);
// the middle of the wall's foot, and a place so many metres behind it
const st = WALL.st, mid = st[st.length >> 1], MX = (WALL.s[5] + (mid[0] + mid[1]) / 2) / WALL.ppm, MZ = mid[2], at = d => [OX + MX, OZ + MZ + d];

test('every wall that thins out for oneself thins out for the others too', () => { const L = Object.values(R.props).filter(p => p.fd); assert.ok(L.length > 60, String(L.length)); for (const p of L) assert.equal(p.fm, 1); assert.ok(Object.values(R.props).every(p => !p.fm || p.fd)); });

test('a monster behind the wall: it grows thin within half a second, stays so, and is whole again when it has gone', () => { for (const pc of [true, false]) { ev(`UI.pc = ${pc}; 0`); lay([[OX, OZ]]); hero(...at(6)); assert.deepEqual(run(1).thin, [], 'nobody there');
  who('mobs', [at(-2)]); let r = run(0.6); assert.deepEqual(r.thin, [0.35]); assert.equal(r.drawn, st.length); assert.deepEqual(run(3).thin, [0.35]); who('mobs', [at(3)]); r = run(1.2); assert.deepEqual(r.thin, [], 'before the wall it hides nobody'); } });

test('another player behind it, the same; oneself, as ever', () => { ev('UI.pc = true; 0'); lay([[OX, OZ]]); hero(...at(6)); who('others', [at(-2)]); assert.deepEqual(run(0.6).thin, [0.35]); who('others', []); assert.deepEqual(run(1.2).thin, []); hero(...at(-2)); assert.deepEqual(run(0.6).thin, [0.35]); });

test('not for the dead, nor for those far off, nor a wall without "fm"', () => { ev('UI.pc = true; 0'); lay([[OX, OZ]]); hero(...at(6)); who('mobs', [[...at(-2), 1]]); assert.deepEqual(run(1).thin, []); hero(...at(17)); who('mobs', [at(-2)]); assert.deepEqual(run(1).thin, [], '19 m'); hero(...at(15)); assert.deepEqual(run(1).thin, [0.35], '17 m');
  ev('UI.pc = false; 0'); lay([[OX, OZ]]); who('mobs', [at(-2)]); assert.deepEqual(run(1).thin, [], 'a phone: 13 m'); ev('UI.pc = true; 0'); const { fm, ...w } = WALL; lay([[OX, OZ]], w); hero(...at(6)); who('mobs', [at(-2)]); assert.deepEqual(run(1).thin, []); hero(...at(-2)); assert.deepEqual(run(1).thin, [0.35]); });

test('a crowd behind many walls: no more than eight of them at once, four on a phone', () => { const wide = WALL.s[3] / WALL.ppm, L = Array.from({ length: 14 }, (_, i) => [OX - 8 + i % 3 * (wide + 1), OZ - 8 + (i / 3 | 0) * 4]), M = L.map(([x, z]) => [x + MX, z + MZ - 1.5]);
  for (const [pc, most] of [[true, 8], [false, 4]]) { ev(`UI.pc = ${pc}; 0`); lay(L); hero(OX, OZ + 6); who('mobs', M); const r = run(1); assert.ok(r.S > 1 && r.S <= most, `${r.S}`); assert.ok(r.thin.length >= r.S); } });
