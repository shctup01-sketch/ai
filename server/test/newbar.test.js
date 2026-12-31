'use strict';
// The quick bar holds only spells the character has learned: a new one of any class, one made before, and one that reads a book
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const H = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), L = H.split(/\r?\n/), line = r => { const a = L.filter(l => r.test(l)); assert.equal(a.length, 1, String(r)); return a[0]; };
const first = line(/if \(!Array\.isArray\(S\.qs\)\) \{ S\.qs = /).match(/if \(!Array\.isArray\(S\.qs\)\) \{.*?; \}/)[0], clean = line(/^S\.qs = S\.qs\.map\(e => e && SKI\[e\] && !known\(e\)/);
const run = (S, DRU, SKI, no = DRU) => { S.ar = S.ar || {}; new Function('S', 'DRU', 'SKI', 'SKL', 'NOATK', 'known', first + '\n' + clean)(S, DRU, SKI, Object.keys(SKI).map(id => ({ id, pas: SKI[id].pas })), () => no, id => !!S.skl[id]); return S.qs; };
const SK3 = { s2: {}, s1: {}, s3: {}, k_will: { pas: 1 }, m_frost: {}, n_wolf: {}, n_thorn: {}, n_root: {}, n_heal: {}, n_bark: {} };

test('a new character has on the bar what it has learned and nothing else; a lasting skill needs no slot', () => { assert.deepEqual(run({ skl: { s1: 1 } }, false, SK3), ['s1']); assert.deepEqual(run({ skl: { s1: 1, s3: 1, m_frost: 1, k_will: 1 } }, false, SK3), ['s1', 's3', 'm_frost']);
  assert.deepEqual(run({ skl: { n_thorn: 1, n_root: 1, n_heal: 1, n_wolf: 1, n_bark: 1 } }, true, SK3), ['n_thorn', 'n_root', 'n_heal', 'n_wolf', 'n_bark']); });
test('one made before loses what it never learned; the rest keeps its place', () => assert.deepEqual(run({ skl: { s1: 1 }, qs: ['s2', 's1', null, 'i:tp_home', 's3'] }, false, SK3), [null, 's1', null, 'i:tp_home', null]));
test('nothing unlearned can be put there by hand, and a book puts its spell on the first free slot', () => { assert.match(line(/^const sOk = /), /!SKI\[e\]\.pas && known\(e\)/);
  assert.match(line(/take\(id, 1\); S\.skl\[it\.sk\] = 1;/), /if \(!sk\.pas && !S\.qs\.includes\(it\.sk\)\) \{ const f = S\.qs\.indexOf\(null\); if \(f >= 0\) S\.qs\[f\] = it\.sk; else nof = 1; \}/); });
test('a new mage or druid starts with the reuse mark on its first spell alone; a knight, a ranger and anyone made before with none', () => { const ar = (S, d, no) => { run(S, d, SK3, no); return Object.keys(S.ar); };
  assert.deepEqual(ar({ skl: { s1: 1, m_frost: 1 } }, false, true), ['s1']); assert.deepEqual(ar({ skl: { n_thorn: 1, n_root: 1 } }, true), ['n_thorn']); assert.deepEqual(ar({ skl: { s1: 1 } }, false, false), []); assert.deepEqual(ar({ skl: { s1: 1 }, qs: ['s1'] }, false, true), []); });
