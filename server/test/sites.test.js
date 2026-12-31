'use strict';
// Where monsters live is worked out twice, by the server (wild.js cell) and by the page (index.html sfCell): both must come to the same places, also on a ground with "mo". Who stands there is drawn as one is born
// (regen.js, and rgDraw of the page): the same classes and the same sums on both sides. The page's own lines are cut out of index.html and run here on the server's ground.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Wild, SF } = require('../src/wild'), RG = require('../src/regen'), { GD } = require('../src/econ'), { rules } = require('../src/region'), { ground } = require('./ground');
const src = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n');
const cut = (from, to) => { const i = src.indexOf('\n' + from), j = src.indexOf(to, i + 1); assert.ok(i >= 0 && j > i, from); return src.slice(i + 1, j); };
const page = T => { const p = page0(T); rules({ MT: { ...GD.MT }, RGN: p.RGN, DROP: {}, BOSS_AT: null }); return p; };   /* rules: what region.js lays over the page's tables too when a land is open */
const page0 = T => new Function('T', 'MT', `const wcB = { R: null, G: null, key: '' }, WORLD = T.world, P = { x: 0, z: 0 }, mobs = [], RSE = { L: [], t: 0 }, VW = 0, PPM = 1, inOld = (x, z, m) => T.inOld(x, z, m), blocked = (x, z, r) => T.blocked(x, z, r);
  const wCell = (x, z) => { const c = T.cell(x, z); if (!c) return -1; wcB.R = [T.red(x, z)]; wcB.G = [T.world.zones.indexOf(T.zoneAt(x, z)) + 1]; return 0; };
  ${cut('const SF = {', '\n')}\n${cut('const sfH = ', '\n')}\n${cut('function sfRich', '\n')}\n${cut('const RGN = {', '// a spawn site must')}\n${cut('function sfRoom', '// an aggressive monster')}
  return { SF, RGN, FLOCK, P, mobs, cell: sfCell, lists: rgLists, draw: rgDraw, born: sfBorn, graze: sfGraze };`)(T, GD.MT);
const all = (T, f) => { const L = []; for (const k in T.world.blocks) { const [i, j] = k.split('_').map(Number); for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) { const c = f(i * 16 + a, j * 16 + b); if (c) for (const s of c.s) L.push([s.k, s.Z ? s.Z.n : s.type, s.x, s.z].join()); } } return L; };

test('sites: the page and the server come to the same places, with and without "mo"', () => {
  const T = ground(), zs = T.world.zones, count = [];
  for (const mo of [undefined, 1.5]) { for (const z of zs) if (z.m && z.k === 0) { if (mo) z.mo = mo; else delete z.mo; }
    const W = new Wild(T, {}), a = all(T, (i, j) => W.cell(i, j)), b = all(T, page(T).cell); assert.ok(a.length > 50, 'sites ' + a.length); assert.deepStrictEqual(b, a); count.push(a.length); }
  for (const z of zs) delete z.mo; assert.ok(count[1] > count[0], count.join());
});

test('sites: the page has the server\'s ranges, classes and draw', () => {
  const T = ground(), p = page(T); for (const k of ['C', 'X', 'Z', 'SX', 'SXM', 'SZ', 'FX', 'FZ', 'NEAR', 'PLACE', 'AWAY', 'AWAYA', 'COOL', 'CORPSE', 'MEAN']) assert.equal(p.SF[k], SF[k], k);
  assert.deepEqual(p.RGN, RG.RGN); const zs = require('../../rpg/world/world.json').zones.filter(z => (z.m || []).length).concat(T.world.zones.filter(z => z.m)); assert.ok(zs.length > 7);
  for (const z of zs) { const A = RG.lists(z), B = p.lists(z); assert.deepEqual(B, A, z.n); const calm = k => !GD.MT[k].aggro; for (let r = 0; r < 1; r += 0.0097) { assert.equal(p.draw(B, p.RGN.sh, r), RG.draw(A, RG.shares(), r)); assert.equal(p.draw(B, p.RGN.sh, r, calm), RG.draw(A, RG.shares(), r, calm)); } }
});

test('sites: the animals of the land live where world.json says, beside the ground\'s own monsters and not instead of them; the page and the server agree', () => {
  const T = ground(), of = () => { const W = new Wild(T, {}); return all(T, (i, j) => W.cell(i, j)); }, was = of(), at = [...new Set(was.map(q => q.split(',').slice(3).join()))].slice(0, 30).map(s => s.split(',').map(Number));
  T.world.fauna = at.map(p => ['rat', p[0] + 0.5, p[1]]); const a = of(), b = all(T, page(T).cell); delete T.world.fauna; assert.deepStrictEqual(b, a); assert.equal(a.length, was.length + 30);
  assert.deepStrictEqual(a.filter(q => !/^f\d+,/.test(q)), was); assert.equal(new Set(a.filter(q => /^f\d+,/.test(q))).size, 30);
});

test('sites: on the page one is born within 8 m of the place, on its own ground, none that attacks first by a gate, and never an animal', () => {
  const T = ground(), p = page(T), Z = T.world.zones.find(z => z.k === 0 && z.lv === 31), was = Z.m; Z.m = ['w12', 'w13', 'rat']; T.world.calm = []; let S = null; for (let i = 0; i < 40 && !S; i++) for (let j = 0; j < 40 && !S; j++) { const c = p.cell(i, j); if (c) S = c.s.find(s => s.Z === Z); }
  assert.ok(S); p.P.x = S.x + 35; p.P.z = S.z; const n = {}; let far = 0; for (let i = 0; i < 600; i++) { const [t, x, z] = p.born(S, 0); n[t] = (n[t] || 0) + 1; far = Math.max(far, Math.hypot(x - S.x, z - S.z)); assert.equal(T.zoneAt(x, z), Z); }
  assert.ok(far > 5 && far <= 8.001, String(far)); assert.deepEqual(Object.keys(n).sort(), ['w12', 'w13']); T.world.calm = [[S.x, S.z, 60]]; for (let i = 0; i < 100; i++) assert.equal(p.born(S, 0)[0], 'w13'); Z.m = was; delete T.world.calm;
});
