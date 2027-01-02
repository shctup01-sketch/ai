'use strict';
// Walking: in every direction the ground goes by as fast as the standing foot goes back in the picture, so nobody slides. (For a year the frames kept the pace of a slower walk.)
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const RPG = path.join(__dirname, '../../rpg'), src = fs.readFileSync(path.join(RPG, 'index.html'), 'utf8').replace(/\r/g, ''), CH = JSON.parse(fs.readFileSync(path.join(RPG, 'chars/chars.json'), 'utf8'));
const V = JSON.parse(fs.readFileSync(path.join(RPG, 'world/world.json'), 'utf8')).view, one = (re, n) => { const m = re.exec(src); assert.ok(m, n); return m[1]; };
const WSPD = +one(/\nconst WSPD = ([\d.]+);/, 'WSPD'), CELL = +one(/\nconst CELL = (\d+)/, 'CELL'), HERO = +one(/\nconst SZ = \{ hero: ([\d.]+)/, 'SZ'), HS = +one(/, HS = ([\d.]+) \* SZ\.hero;/, 'HS') * HERO, SP = Math.sin(V.PITCH), body = one(/\n(function walkMs\(mx, mz[^)]*\) \{[^\n]*\})/, 'walkMs');
const dirOf = (x, z) => (Math.round(Math.atan2(x, z) / (Math.PI / 4)) + 8) % 8;
test('the standing foot and the ground keep step in all eight directions, for every character', () => { let n = 0;
  for (const id in CH) { const c = CH[id]; if (!c.walk) continue; const ms = new Function('WALK_D', 'dirOf', 'CELL', 'HS', 'PPM', 'SP', 'WSPD', 'KA', body + 'return walkMs;')(c.walk, dirOf, CELL, HS, V.PPM, SP, WSPD, c.ka);
    for (let d = 0; d < 8; d++) { const x = Math.sin(d * Math.PI / 4), z = Math.cos(d * Math.PI / 4), T = ms(x, z) * c.ka.walk.n / 1000, ground = Math.hypot(V.PPM * x, V.PPM * SP * z) * WSPD * T, foot = Math.hypot(...c.walk[d]) * CELL * HS / 256, q = ground / foot; n++;
      assert.ok(q > 0.92 && q < 0.98, `${id} ${d}: ${q.toFixed(3)}`); assert.ok(T > 0.5 && T < 1.1, `${id} ${d}: a cycle of ${T.toFixed(2)} s`); } }
  assert.equal(n, 64); });
