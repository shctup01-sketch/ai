'use strict';
// rpg/index.html on a phone: of a sheet of pictures only the part that is used near the hero is unpacked (nbrSet, pgPart, rcOf).
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); assert.ok(i > 0 && j > i, a); return s.slice(i, j); };
const world = (pc = 0) => { const W = { made: [], open: 0, run: [], items: [] };
  const box = vm.createContext({ Math, Infinity, Object, Map, Set, W, UI: { pc }, clock: 1, MEMT: 0, P: { x: 38000 }, COVER: false, BMWAIT: 0, AHEAD: 0, BMR: 0, ARR: 0, PGT: [], PG: [], WPQ: 5000, WPH: null, NQ: { w: new Map() }, WBLK: new Map(), WORLD: null, MAP: { tiles: { list: [] } }, stamp: 0, cam: { x: 0, y: 0 }, VW: 500, VH: 250, CS: 256, PAD: 8, K: 1, seenAt: () => 1, hurry() {}, pgUrl: i => 'p' + i, staleBuild() {}, offV: () => false, nqCalm: () => false, anS: it => it.s, query: () => W.items,
    getImg: (src, bmp, pi = null) => ({ src, pi, bw: bmp, rdy: 0, blob: {}, naturalWidth: 2048, naturalHeight: 1000 }),
    createImageBitmap: (b, x = 0, y = 0, width = 2048, height = 1000) => ({ then(ok) { W.run.push(() => { W.open++; W.made.push([x, y, width, height]); ok({ width, height, close() { assert.ok(!this.shut, 'let go twice'); this.shut = 1; W.open--; } }); }); } }) });
  vm.runInContext(`${cut('function bmMake(im, then)', '\n')}
${cut('const bmOf =', '\n')}\n${cut('function pageImg(', '/* a phone unpacks of a sheet')}${cut('const NBR =', 'function rcOf(')}${cut('function rcOf(', '\n')}
globalThis.NBR = NBR; globalThis.near = NBR.m; globalThis.look = nbrSet; globalThis.sheet = pageImg;`, box);
  W.go = () => { const L = W.run; W.run = []; L.forEach(f => f()); }; return { W, box }; };
const S = (n, x, y, w, h) => [n, x, y, w, h], holds = (b, q) => q[1] >= b.ox && q[2] >= b.oy && q[1] + q[3] <= b.ox + b.width && q[2] + q[4] <= b.oy + b.height;

test('a phone unpacks only the part that is used near the hero, and says where it was cut', () => {
  const { W, box } = world(); box.near.set(1001, [100, 200, 400, 500]); const q = S(1001, 120, 210, 60, 60); assert.equal(box.sheet(1001, q), null); const im = box.PG[1001]; im.rdy = 1; box.BMWAIT = 1; assert.equal(box.sheet(1001, q), null, 'nothing to draw with yet'); W.go();
  const b = box.sheet(1001, q); assert.ok(holds(b, q)); assert.ok(holds(b, S(1001, 100, 200, 300, 300)), 'all that is used near by'); assert.ok(b.width * b.height < 2048 * 1000 / 15); assert.equal(W.made.length, 1); });

test('a picture outside that part widens it: one bitmap is left, and the two are not unpacked by turns', () => {
  const { W, box } = world(), a = S(1001, 0, 0, 50, 50), z = S(1001, 1990, 940, 58, 60); box.sheet(1001, a); box.PG[1001].rdy = 1; box.BMWAIT = 1; for (let i = 0; i < 9; i++) { box.sheet(1001, a); W.go(); box.sheet(1001, z); W.go(); } const b = box.sheet(1001, a); assert.equal(b, box.sheet(1001, z)); assert.ok(holds(b, a) && holds(b, z)); assert.ok(W.made.length <= 2, 'unpacked ' + W.made.length); assert.equal(W.open, 1); assert.ok(b.ox >= 0 && b.oy >= 0 && b.ox + b.width <= 2048 && b.oy + b.height <= 1000, 'inside the sheet'); });

test('a PC has whole sheets as before', () => { const { W, box } = world(1); box.sheet(1001, S(1001, 0, 0, 50, 50)); box.PG[1001].rdy = 1; box.BMWAIT = 1; box.sheet(1001, S(1001, 0, 0, 50, 50)); W.go(); const b = box.sheet(1001, S(1001, 0, 0, 50, 50)); assert.equal(b.width, 2048); assert.equal(b.ox, undefined); });

test('come to another piece of ground: what is unpacked and too small for it is unpacked anew before it is asked for, and what was used only behind is left out', () => {
  const { W, box } = world(); W.items = [{ s: S(1001, 0, 0, 100, 100) }]; box.look(); box.sheet(1001, S(1001, 0, 0, 100, 100)); box.PG[1001].rdy = 1; box.BMWAIT = 1; box.sheet(1001, S(1001, 0, 0, 100, 100)); W.go(); assert.equal(W.made.length, 1); box.look(); assert.equal(W.run.length, 0, 'the same place: nothing to do');
  W.items = [{ s: S(1001, 900, 600, 100, 100) }]; box.cam.x += 256; box.look(); assert.equal(W.run.length, 1); const old = box.PG[1001].bm; assert.equal(box.sheet(1001, S(1001, 0, 0, 100, 100)), old, 'the old part serves until the new one is there'); W.go(); const b = box.sheet(1001, S(1001, 900, 600, 100, 100)); assert.ok(b && b !== old && holds(b, S(1001, 900, 600, 100, 100))); assert.ok(b.width < 200 && b.height < 200, b.width + ' x ' + b.height); assert.equal(W.open, 1); });

test('asked only how solid it is (pgA): the sheet is not unpacked for that', () => { const { W, box } = world(); assert.equal(box.sheet(1001), null); const im = box.PG[1001]; im.rdy = 1; assert.equal(box.sheet(1001), im); assert.equal(W.run.length, 0); });

test('over the land the sheets are whole again some seconds after coming, and nothing is reckoned for them', () => {
  const { W, box } = world(), q = S(1001, 0, 0, 50, 50); box.P.x = 100; box.COVER = true; W.items = [{ s: q }]; box.look(); box.sheet(1001, q); box.PG[1001].rdy = 1; box.BMWAIT = 1; box.sheet(1001, q); W.go(); assert.ok(box.sheet(1001, q).width < 200);
  box.COVER = false; box.clock += 5; box.look(); assert.equal(box.near.size, 0); assert.ok(box.sheet(1001, q), 'the part still serves'); box.sheet(1001, S(1001, 900, 600, 50, 50)); W.go(); const b = box.sheet(1001, S(1001, 900, 600, 50, 50)); assert.equal(b.width * b.height, 2048 * 1000); assert.equal(W.open, 1); });
