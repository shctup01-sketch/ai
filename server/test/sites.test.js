'use strict';
// Where monsters live is worked out twice, by the server (wild.js cell) and by the page (index.html sfCell): both must come to the same places and kinds, also on a ground with "mo".
// The page's own lines are cut out of index.html and run here on the server's ground.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Wild } = require('../src/wild'), { ground } = require('./ground');
const src = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n');
const cut = (from, to) => { const i = src.indexOf('\n' + from), j = src.indexOf(to, i + 1); assert.ok(i >= 0 && j > i, from); return src.slice(i + 1, j); };
const page = T => new Function('T', 'MT', `const wcB = { R: null, G: null, key: '' }, WORLD = T.world, inOld = (x, z, m) => T.inOld(x, z, m), blocked = (x, z, r) => T.blocked(x, z, r);
  const wCell = (x, z) => { const c = T.cell(x, z); if (!c) return -1; wcB.R = [T.red(x, z)]; wcB.G = [T.world.zones.indexOf(T.zoneAt(x, z)) + 1]; return 0; };
  ${cut('const SF = {', '\n')}\n${cut('const sfH = ', '\n')}\n${cut('function sfRich', '\n')}\n${cut('function sfMild', '// a spawn site must')}\n${cut('function sfRoom', 'const sfSeen')}
  return sfCell;`)(T, require('../src/econ').GD.MT);
const all = (T, f) => { const L = []; for (const k in T.world.blocks) { const [i, j] = k.split('_').map(Number); for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) { const c = f(i * 16 + a, j * 16 + b); if (c) for (const s of c.s) L.push([s.k, s.type, s.x, s.z].join()); } } return L; };

test('sites: the page and the server put the same monsters in the same places, with and without "mo"', () => {
  const T = ground(), zs = T.world.zones, count = [];
  for (const mo of [undefined, 1.5]) { for (const z of zs) if (z.m && z.k === 0) { if (mo) z.mo = mo; else delete z.mo; }
    const W = new Wild(T, {}), a = all(T, (i, j) => W.cell(i, j)), b = all(T, page(T)); assert.ok(a.length > 50, 'sites ' + a.length); assert.deepStrictEqual(b, a); count.push(a.length); }
  for (const z of zs) delete z.mo; assert.ok(count[1] > count[0], count.join());
});

test('sites: a ground\'s flocks stand close together, the same on the page and the server, and there are as many of everything as without', () => {
  const T = ground(), zs = T.world.zones.filter(z => z.m && z.k === 0), kind = zs[0].m[0], of = () => { const W = new Wild(T, {}); return all(T, (i, j) => W.cell(i, j)); }, was = of();
  const near = L => { const S = L.map(q => q.split(',')).filter(q => q[2] === kind).map(q => [+q[3], +q[4]]); return S.reduce((n, a) => n + S.filter(b => b !== a && Math.hypot(a[0] - b[0], a[1] - b[1]) < 9).length, 0) / S.length; };
  for (const z of zs) z.fl = { m: [kind], l: 46, at: [] }; const a = of(), b = all(T, page(T)); for (const z of zs) delete z.fl;
  assert.deepStrictEqual(b, a); assert.deepStrictEqual(a.map(q => q.split(',').slice(0, 3).join()), was.map(q => q.split(',').slice(0, 3).join())); assert.ok(near(a) > 1.5 * near(was), near(was) + ' -> ' + near(a));
});

test('sites: those that attack first are not born by a gate, and one in a square at most; the page and the server agree, and there are as many of everything as without', () => {
  const T = ground(), zs = T.world.zones.filter(z => z.m && z.k === 0), of = () => { const W = new Wild(T, {}); return all(T, (i, j) => W.cell(i, j)); }, was = of(), P = was[was.length >> 1].split(',').slice(3).map(Number);
  const wild = zs[0].m[0]; for (const z of zs) if (z.m.includes(wild)) z.ag = { m: [wild], o: [...new Set(z.m)].filter(k => k !== wild) }; T.world.calm = [[P[0], P[1], 40]];
  const a = of(), b = all(T, page(T)); for (const z of zs) delete z.ag; delete T.world.calm; assert.deepStrictEqual(b, a); assert.equal(a.length, was.length);
  const W = a.map(q => q.split(',')).filter(q => q[2] === wild), n = {}; assert.ok(W.length > 5 && W.length < was.filter(q => q.split(',')[2] === wild).length, 'fewer: ' + W.length);
  for (const q of W) { assert.ok(Math.hypot(q[3] - P[0], q[4] - P[1]) >= 40, 'by the gate: ' + q); const k = q[0] + ',' + q[1].split(':')[0]; assert.ok(!n[k], 'two in ' + k); n[k] = 1; }
});

test('sites: the animals of the land live where world.json says, beside the ground\'s own monsters and not instead of them; the page and the server agree', () => {
  const T = ground(), of = () => { const W = new Wild(T, {}); return all(T, (i, j) => W.cell(i, j)); }, was = of(), kind = T.world.zones.find(z => z.m && z.k === 0).m[0], at = [...new Set(was.map(q => q.split(',').slice(3).join()))].slice(0, 30).map(s => s.split(',').map(Number));
  T.world.fauna = at.map(p => [kind, p[0] + 0.5, p[1]]); const a = of(), b = all(T, page(T)); delete T.world.fauna; assert.deepStrictEqual(b, a); assert.equal(a.length, was.length + 30);
  assert.deepStrictEqual(a.filter(q => !/^f\d+,/.test(q)), was); assert.equal(new Set(a.filter(q => /^f\d+,/.test(q))).size, 30);
});
