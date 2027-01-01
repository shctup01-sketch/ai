'use strict';
// One model, one monster: what stands on the map under two names must not be drawn with one set of pictures, whatever its size or tint. The same monster may live in many places.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const RPG = path.join(__dirname, '../../rpg'), W = JSON.parse(fs.readFileSync(path.join(RPG, 'world/world.json'), 'utf8')), SHEETS = JSON.parse(fs.readFileSync(path.join(RPG, 'mobs/mobs.json'), 'utf8')), PAGE = fs.readFileSync(path.join(RPG, 'index.html'), 'utf8'), { MT } = require('../shared/gamedata.json');

// a monster's name and pictures: the world's own table goes before the page's
const own = {}; { const a = PAGE.indexOf('const MT = {'), b = PAGE.indexOf('const EASY_LV'); assert.ok(a > 0 && b > a, 'the table of monsters is where it was'); for (const m of PAGE.slice(a, b).matchAll(/(?:^|[\s{,])(\w+): \{ name: '([^']+)'[^\n]*?\bspr: '(\w+)'/g)) own[m[1]] = { name: m[2], spr: m[3] }; }
const of = k => (W.mt || {})[k] || own[k];
const placed = w => { const S = new Set((w.fauna || []).map(f => f[0])); for (const z of w.zones) { for (const k of z.m || []) S.add(k); for (const L of [z.fl, z.ag]) for (const q of [L && L.m, L && L.o]) for (const k of q || []) S.add(k); } for (const b of w.bosses || []) S.add(b[0]); return S; };
const twice = (S, at) => { const by = new Map(); for (const k of S) { const T = at(k); assert.ok(T && T.spr, k + ': no such monster'); if (!by.has(T.spr)) by.set(T.spr, new Set()); by.get(T.spr).add(T.name); } return [...by].filter(([, n]) => n.size > 1).map(([s, n]) => s + ': ' + [...n].join(', ')); };

test('no two monsters or animals on the map share a model', () => {
  const S = placed(W); assert.ok(S.size > 15, 'monsters on the map: ' + S.size); assert.deepEqual(twice(S, of), []);
  for (const k of S) { const s = of(k).spr; assert.ok(SHEETS[s], k + ' ' + s); for (const f of ['0', '1', '2', '3', '4', 'full', 'port']) if (!SHEETS[s].split || /[a-z]/.test(f)) assert.ok(fs.existsSync(path.join(RPG, SHEETS[s].dir, f + (SHEETS[s].cut && SHEETS[s].cut[f] ? 's' : '') + '.webp')), s + '/' + f); }
});

test('the animals that live beside the grounds are never what a ground is hunted for', () => {
  const ANIMAL = ['boar_forest', 'rat_field', 'hare_meadow', 'snake_grass', 'sheep_wild', 'gull_coast', 'crab_sand', 'turtle_sea', 'fox_field'], ani = Object.keys(own).filter(k => MT[k] && MT[k].ani); assert.ok(ani.length >= 9);
  const pic = new Set([...ANIMAL, ...ani.map(k => own[k].spr)]), hunted = w => w.zones.flatMap(z => (z.m || []).map(k => [z.n, k])).filter(([, k]) => pic.has(of(k).spr) || (MT[k] || {}).ani).map(q => q.join(': '));
  assert.deepEqual(hunted(W), []); assert.equal(hunted({ zones: [{ n: 'A', m: ['w11', 'w12'] }, { n: 'B', m: ['fboar', 'wpig'] }] }).length, 3);
  assert.deepEqual([MT.wpig.name, MT.wpig.ani, MT.wpig.gc, MT.wpig.gold], ['멧돼지', 1, 0, 0]); assert.deepEqual([MT.h_poacher.rng, MT.x_poacher.rng, MT.h_poacher.aggro], [1, 1, 0]); assert.deepEqual(MT.h_poacher.at, MT.x_poacher.at);
});

test('every monster on the map has its own voice, or borrows one by name', () => { const A = fs.readFileSync(path.join(RPG, 'audio.js'), 'utf8'), own = Object.fromEntries([...A.match(/MOVA = \{([^}]*)\}/)[1].matchAll(/(\w+): '(\w+)'/g)].map(m => [m[1], m[2]])), miss = [];
  for (const k of placed(W)) { const T = of(k); if (MT[k] && MT[k].ani) continue; for (const f of ['k1', 'k2', 'k3', 'h1', 'h2', 'h3', 'd1', 'd2', 'a1', 'a2']) if (!fs.existsSync(path.join(RPG, 'snd/mob', own[T.spr] || T.spr, f + '.mp3'))) miss.push(T.name + ' ' + T.spr + ' ' + f); } assert.deepEqual(miss, []); });
test('a tint or a size does not make it another monster; the same name in two places is one', () => {
  const T = { a: { name: 'A', spr: 's', dsc: 1 }, b: { name: 'B', spr: 's', dsc: 0.5, tint: [1] }, c: { name: 'A', spr: 's' }, d: { name: 'D', spr: 'd' } };
  assert.deepEqual(twice(['a', 'c', 'd'], k => T[k]), []); assert.equal(twice(['a', 'b'], k => T[k]).length, 1);
  assert.equal(twice([...placed(W), 'w25', 'w12'], of).length, 1); assert.equal(twice([...placed(W), 'golem'], of).length, 1); assert.equal(twice([...placed(W), 'wpig', 'fboar'], of).length, 1);
});
test('a monster walks at the pace of its own name on the server, as on the page', () => { const { ev } = require('./page').page(), P = JSON.parse(ev('JSON.stringify(Object.fromEntries(Object.keys(MT).filter(k => MT[k].name && !/^pet/.test(k)).map(k => [k, paceOf(MT[k])])))')); const bad = Object.keys(P).filter(k => MT[k] && MT[k].pace !== P[k]).map(k => `${k} ${MT[k].pace} ${P[k]}`); assert.deepEqual(bad, []); });
