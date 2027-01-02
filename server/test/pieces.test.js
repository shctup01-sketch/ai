'use strict';
// rpg/index.html on a phone with little memory (MEMT 1 and 2): what lies and stands on a piece of ground is cut out of its atlas page once, in ordinary memory, so that no whole page goes to the graphics chip (snapC, spImg cut 2).
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n'), cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); assert.ok(i > 0 && j > i, a); return s.slice(i, j); };
const world = MEMT => { const W = { chip: 0, mem: 0, page: { naturalWidth: 2048 } }, box = vm.createContext({ Map, Math, MEMT, WPQ: 5000, clock: 7, window: {}, pageImg: i => i === 9 ? null : W.page, snap: (w, h) => (W.chip++, { w, h }), snapC: (w, h) => (W.mem++, { w, h }) });
  vm.runInContext(cut('const TXM = new Map()', '/* the small map shows') + '\nObject.assign(globalThis, { spImg, TXM, budget: n => { txN = n; } });', box); return { W, box }; };

test('a thing on the ground is cut once, however often it is drawn, also when the frame has no cut left for what moves', () => { const { W, box } = world(1), a = [3, 10, 20, 60, 40], b = [3, 10, 20, 60, 40]; box.budget(0);
  const p = box.spImg(a, 2); assert.deepEqual([p.w, p.h, W.mem, W.chip], [60, 40, 1, 0]); assert.equal(box.spImg(a, 2), p); assert.equal(box.spImg(b, 2), p, 'the same picture elsewhere'); assert.equal(W.mem, 1); assert.equal(box.spImg([3, 0, 0, 9, 9], 1), W.page, 'no cut left: from the page'); });

test('a page that is not there yet gives nothing, a file of its own is not cut', () => { const { W, box } = world(1); assert.equal(box.spImg([9, 0, 0, 5, 5], 2), null); assert.equal(box.spImg([5001, 0, 0, 5, 5], 2), W.page); assert.equal(W.mem + W.chip, 0); });

test('only where there is little memory: all others paint the ground from the pages and cut on the chip as before', () => { const { W, box } = world(0); box.budget(1); box.spImg([3, 1, 1, 5, 5], 1); assert.deepEqual([W.chip, W.mem], [1, 0]);
  const g = cut('function* chunkGen(', 'function buildChunk('); assert.ok(g.includes('const CUT = MEMT ? 2 : 0')); assert.ok(!/drawSp\(it, \w+, 0,/.test(g)); assert.ok(cut('const FXK = new Map(), fxPut =', '\n').includes('if (MEMT) fxBand(c, im); else')); });

test('a big effect sheet goes over in bands, every line of it once', () => { const L = [], ctx = () => ({ clearRect() {}, drawImage() {}, getImageData: (x, y, w, h) => [w, h], putImageData(d, x, y) { L.push([y, ...d]); } }), c = { getContext: ctx };
  const box = vm.createContext({ Map, Math, MEMT: 1, document: { createElement: () => ({ getContext: ctx }) } }); vm.runInContext(cut('const FXK = new Map(), fxPut =', '\n') + '\n' + s.slice(s.indexOf('  /* in bands and as plain points'), s.indexOf('\n', s.indexOf('  fxBand = '))) + '\nglobalThis.put = fxPut;', box);
  let shut = 0; box.put(c, { width: 300, height: 600, close() { shut++; } }); assert.deepEqual(L, [[0, 300, 256], [256, 300, 256], [512, 300, 88]]); assert.equal(shut, 1); });
