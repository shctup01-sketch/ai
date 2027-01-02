'use strict';
// The browser gives the page's canvases new, empty memory: what was painted at run time is made again
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), { page } = require('./page');
const H = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), i0 = H.indexOf('function gpuAgain()'), F = H.slice(i0, H.indexOf('function gpuSoon()', i0));
test('every kept picture that is painted at run time is on the list', () => {
  const names = new Set(), free = new Set(['TC', 'HITV', 'AFV', 'MM', 'CSW', 'GH', 'NHV', 'E', 'M', 'S', 'QHV', 'PGA', 'NHO', 'IMG', 'KLN']);   /* painted from nothing each time, or kept by the processor */
  for (const re of [/\b([A-Z][A-Z0-9]{1,5})(?:\.\w+|\[[^\]]*\])? = (?:[A-Z]\w*(?:\.\w+)? = )?(?:document\.createElement\('canvas'\)|snap\()/g, /\bconst ([A-Z][A-Z0-9]{1,5}) = document\.createElement\('canvas'\)/g, /return ([A-Z][A-Z0-9]{2,6}) = (?:cv|c|\{ cv)\b/g]) for (const m of H.matchAll(re)) names.add(m[1]);
  assert.ok(names.size > 15, [...names].join()); const miss = [...names].filter(n => !free.has(n) && !new RegExp('\\b' + n + '\\b').test(F)); assert.deepStrictEqual(miss, []); assert.ok(/document\.addEventListener\('contextrestored', gpuSoon, true\)/.test(H)); });
test('it runs in the world and before it, and leaves nothing of the old pictures', () => {
  const { X, ev } = page(); X.dispatchEvent = () => true; X.Event = function () { }; X.im = () => ({ width: 8, height: 8, close() { this.width = 0; } });
  ev('g.isContextLost = () => false'); ev('gpuAgain()'); assert.strictEqual(ev('GPR.n'), 1);
  ev(`TXM.set('a', { im: im(), u: 0 }); TXC.set('b', { im: im() }); CHUNKS.set('0,0', { cv: im() }); NSC.set('c', { im: im() }); MIST = im(); CLOUD = im(); BOOMT = {}; SNOWTX = im(); LEAFC.x = im(); DIC.y = { ok: 1, cv: im() }; KCH.a = im(); FL[7] = { k: [1], M: im(), F: im(), P: 1, t: 3, K: 1 }; 0`);
  ev('const t0 = TXM.get("a"); globalThis.__t = t0; 0'); ev('gpuAgain()');
  assert.deepStrictEqual(JSON.parse(ev('JSON.stringify([TXM.size, TXC.size, CHUNKS.size, NSC.size, MIST, CLOUD, BOOMT, SNOWTX, Object.keys(LEAFC).length, Object.keys(DIC).length, KCH.a, FL[7].M, FL[7].k.length])')), [0, 0, 0, 0, null, null, null, null, 0, 0, null, null, 0]); });
test('while the memory is still away it waits', () => { const { ev } = page(); ev('g.isContextLost = () => true'); ev('gpuAgain()'); assert.strictEqual(ev('GPR.n'), 0); });
test('everybody near is dressed again in their own look', () => {
  const { X, ev } = page(); X.dispatchEvent = () => true; X.Event = function () { }; ev('g.isContextLost = () => false'); ev(`others.length = 0; others.push({ live: 1, type: 'x_a', ly: [] }, { live: 1, type: 'x_b', ly: [] }); CHL = { x_a: { ka: KA, dir: '' } }; CHL.x_b = CHL.x_a; globalThis.__n = []; const c0 = compPlan; compPlan = t => (__n.push(t), { files: () => [], one: () => new Promise(() => {}) }); 0`);
  ev('gpuAgain()'); assert.deepStrictEqual(JSON.parse(ev(`JSON.stringify([__n.filter(t => t[0] === 'x'), others.map(o => o.skey)])`)), [['x_a', 'x_b'], ['L|x_a|', 'L|x_b|']]); });
test('the ground of a block is asked for again under the name its files have', () => {
  const { X, ev } = page(); X.dispatchEvent = () => true; X.Event = function () { }; ev('g.isContextLost = () => false');
  ev(`globalThis.__f = []; WORLD = { blocks: { '-1_-4': [1, 1, { n: 'c5_-1_-4', f: [1] }], '2_3': [1, 1, { f: [1] }] } }; flGet = (b, k) => { __f.push(k); return new Promise(() => {}); }; WBLK.clear(); WBLK.set('a', { bi: -1, bj: -4, st: 1, fl: [1] }); WBLK.set('b', { bi: 2, bj: 3, st: 1, fl: [1] }); 0`);
  ev('gpuAgain()'); assert.deepStrictEqual(JSON.parse(ev('JSON.stringify(__f)')), ['c5_-1_-4', '2_3']); });
