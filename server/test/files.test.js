'use strict';
// Every picture the game's own lists name must be in the repository. A new land once took the market's floor (256 pictures) away with the old one, and nothing noticed: the page only showed a blur.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '../../rpg'), J = f => JSON.parse(fs.readFileSync(path.join(R, f), 'utf8')), SEEN = new Map(), dir = d => { if (!SEEN.has(d)) SEEN.set(d, new Set(fs.existsSync(path.join(R, d)) ? fs.readdirSync(path.join(R, d)) : [])); return SEEN.get(d); };
const gone = L => [...new Set(L)].filter(f => !dir(path.posix.dirname(f)).has(path.posix.basename(f)));   // by name, letter for letter: the server that hands them out tells A from a
const say = L => `${L.length} missing: ${L.slice(0, 8).join(', ')}`;
const named = (o, L = []) => { if (typeof o === 'string') { if (/^[\w.-]+\.(webp|png|bin)$/.test(o)) L.push('world/' + o); } else if (o && typeof o === 'object') for (const v of Object.values(o)) named(v, L); return L; };
const W = J('world/world.json'), P = J('world/props.json'), page = fs.readFileSync(path.join(R, 'index.html'), 'utf8');

test('files: every block of the land, its floors, waters and lights', () => {
  const L = named(W); for (const k of Object.keys(W.blocks)) L.push(`world/d_${k}.png`, `world/o_${k}.bin`); L.push('world/map.webp');
  assert.ok(L.length > 60, 'names ' + L.length); assert.deepStrictEqual(gone(L), [], say(gone(L)));
});
test('files: the pictures of everything that stands on it', () => {
  const L = named(P); for (let i = 0; i < P.pages; i++) L.push(`world/p${i}.webp`); assert.ok(L.length > 40, 'names ' + L.length); assert.deepStrictEqual(gone(L), [], say(gone(L)));
  const past = Object.entries(P.props).filter(([, p]) => ['s', 'sh'].some(k => p[k] && !('im' in p) && !(p[k][0] < P.pages))).map(q => q[0]); assert.deepStrictEqual(past, [], 'on a page that does not exist');
});
test('files: the floor of the market', () => { const G = W.mkt && W.mkt.gt; if (!G) return; const L = G.t.map(t => `world/k_${t[0]}_${t[1]}.webp`); assert.ok(L.length > 0); assert.deepStrictEqual(gone(L), [], say(gone(L))); });
test('files: the people of the villages and the sellers of the market', () => {
  const L = [], walk = o => { if (typeof o === 'string') { if (/^npcs\/[\w./-]+\.webp$/.test(o)) L.push(o); } else if (o && typeof o === 'object') Object.values(o).forEach(walk); }; walk(J('npcs/npcs.json')); walk(J('npcs/vend.json'));
  assert.ok(L.length > 20, 'names ' + L.length); assert.deepStrictEqual(gone(L), [], say(gone(L)));
});
test('files: every monster: its five sheets, its small face and its whole figure; and every monster that lives here has a body', () => {
  const M = J('mobs/mobs.json'), L = []; for (const [k, v] of Object.entries(M)) if (v && v.pg) { const q = J(v.dir + 'boss.json'), C = new Set(Object.values(q.motions).flatMap(o => Object.values(o.files).flat())); assert.ok(C.size > 50, k); for (const f of [...C, 'port.webp', 'full.webp']) L.push(v.dir + f); }   /* one whose pictures are read leaf by leaf */
  for (const [k, v] of Object.entries(M)) if (v && v.dir && !v.pg) for (const f of k === 'draen' ? ['port', 'full'] /* the dragon has sheets of its own */ : /^(pet|df)_/.test(k) ? ['0', '1', '2', '3', '4', 'port'] /* never on a card */ : ['0', '1', '2', '3', '4', 'port', 'full']) L.push(`${v.dir}${f}${v.cut && v.cut[f] ? 's' : ''}.webp`);   /* a sheet cut into its directions: <n>s.webp */
  assert.ok(L.length > 500, 'names ' + L.length); assert.deepStrictEqual(gone(L), [], say(gone(L)));
  const MT = require('../src/econ').GD.MT, live = new Set(W.zones.flatMap(z => z.m || [])); assert.deepStrictEqual([...live].filter(k => !MT[k] || !(M[k] || M[(W.mt[k] || {}).spr] || new RegExp(`\\b${k}: \\{[^\\n]*spr: '`).test(page))), []);
});
// The machine the server runs on gets server/ and the world's ground only (deploy/lightsail.sh, sparse-checkout). Code asked for from anywhere else is not there, and the server does not start.
test('the server asks for no code outside its own folder; the table it shares with the page is the same, byte for byte', () => { const S = path.join(__dirname, '..'), bad = [];
  for (const d of ['src', 'shared', 'admin']) for (const f of fs.readdirSync(path.join(S, d))) if (f.endsWith('.js')) for (const m of fs.readFileSync(path.join(S, d, f), 'utf8').matchAll(/require\(\s*['"](\.[^'"]+)['"]\s*\)/g)) if (path.relative(S, path.resolve(S, d, m[1])).startsWith('..')) bad.push(d + '/' + f + ' ' + m[1]);
  assert.deepEqual(bad, []); assert.ok(fs.readFileSync(path.join(R, 'element.js')).equals(fs.readFileSync(path.join(S, 'shared/element.js'))), 'copy rpg/element.js to server/shared/element.js');
  for (const f of ['region.js', ...Object.keys(W.add || {}).map(k => 'world/' + k + '.json')]) assert.ok(fs.readFileSync(path.join(R, f)).equals(fs.readFileSync(path.join(S, 'shared', path.basename(f)))), `copy rpg/${f} to server/shared`); });
