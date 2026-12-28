'use strict';
// Where monsters live is worked out twice, by the server (wild.js cell) and by the page (index.html sfCell): both must come to the same places and kinds, also on a ground with "mo".
// The page's own lines are cut out of index.html and run here on the server's ground.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Wild } = require('../src/wild'), { ground } = require('./ground');
const src = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n');
const cut = (from, to) => { const i = src.indexOf('\n' + from), j = src.indexOf(to, i + 1); assert.ok(i >= 0 && j > i, from); return src.slice(i + 1, j); };
const page = T => new Function('T', `const wcB = { R: null, G: null, key: '' }, WORLD = T.world, inOld = (x, z, m) => T.inOld(x, z, m), blocked = (x, z, r) => T.blocked(x, z, r);
  const wCell = (x, z) => { const c = T.cell(x, z); if (!c) return -1; wcB.R = [T.red(x, z)]; wcB.G = [T.world.zones.indexOf(T.zoneAt(x, z)) + 1]; return 0; };
  ${cut('const SF = {', '\n')}\n${cut('const sfH = ', '\n')}\n${cut('function sfRich', '\n')}\n${cut('function sfCell', '// a spawn site must')}\n${cut('function sfRoom', 'const sfSeen')}
  return sfCell;`)(T);
const all = (T, f) => { const L = []; for (const k in T.world.blocks) { const [i, j] = k.split('_').map(Number); for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) { const c = f(i * 16 + a, j * 16 + b); if (c) for (const s of c.s) L.push([s.k, s.type, s.x, s.z].join()); } } return L; };

test('sites: the page and the server put the same monsters in the same places, with and without "mo"', () => {
  const T = ground(), zs = T.world.zones, count = [];
  for (const mo of [undefined, 1.5]) { for (const z of zs) if (z.m && z.k === 0) { if (mo) z.mo = mo; else delete z.mo; }
    const W = new Wild(T, {}), a = all(T, (i, j) => W.cell(i, j)), b = all(T, page(T)); assert.ok(a.length > 50, 'sites ' + a.length); assert.deepStrictEqual(b, a); count.push(a.length); }
  for (const z of zs) delete z.mo; assert.ok(count[1] > count[0], count.join());
});
