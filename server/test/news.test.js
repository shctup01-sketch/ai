'use strict';
// A land opened lately is told of once on a device: never of a land the world does not have, never to whoever is too weak for it
const test = require('node:test'), assert = require('node:assert');
const { page } = require('./page');
function P(zones, lv, kept) { const p = page({ search: '?x=1' }), T = []; p.X.setTimeout = f => { T.push(f); return 1; }; if (kept) p.X.localStorage.setItem('draen-news', kept);
  p.ev(`WORLD = { zones: ${JSON.stringify(zones)} }; S.lv = ${lv}; LOG.length = 0; 0`); return { ...p, tell: () => { p.ev('newsTell(); 0'); for (const f of T.splice(0)) f(); return p.ev('LOG.length'); } }; }
const Z = [{ n: '하르벤 마을' }, { n: '하르벤 지하 묘실 5층' }];
test('told once, then not again', () => { const a = P(Z, 20), n = a.ev('NEWS.t.length'), id = a.ev('NEWS.id'); assert.ok(n > 0 && n < 4); assert.equal(a.tell(), n); assert.equal(a.tell(), n); assert.equal(a.X.localStorage.getItem('draen-news'), id); assert.equal(P(Z, 20, id).tell(), 0); assert.equal(P(Z, 20, 'crypt5').tell(), n, 'who read the news before this one hears the new'); });
test('not told while the land is closed, nor to a beginner, who hears of it when he has grown', () => { assert.equal(P(Z.slice(0, 1), 20).tell(), 0); const b = P(Z, 5); assert.equal(b.tell(), 0); assert.equal(b.X.localStorage.getItem('draen-news'), null); b.ev('S.lv = 15; 0'); assert.equal(b.tell(), b.ev('NEWS.t.length')); });
test('it speaks only of floors the dungeon has, each with the level of its own', () => { const s = page().ev("NEWS.t.join(' ')"), C = require('../shared/crypt5.json').zones, n = page().ev('NEWS.z'); assert.ok(C.some(z => z.n === n)); for (const m of s.matchAll(/(\d)층은 (\d+)레벨/g)) assert.equal(C.find(z => z.n === `하르벤 지하 묘실 ${m[1]}층`).lv, +m[2]); for (const m of s.matchAll(/(\d)층/g)) assert.ok(C.some(z => z.n === `하르벤 지하 묘실 ${m[1]}층`)); });
