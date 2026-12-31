'use strict';
// The two screens stay on the graphics chip when their size changes
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const H = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8');

test('both screens ask for the graphics chip in so many words', () => { assert.strictEqual(page().ev('GPUC.willReadFrequently'), false);
  for (const c of ['gc', 'fc']) { const L = [...H.matchAll(new RegExp('\\b' + c + "\\.getContext\\('2d'([^)]*)\\)", 'g'))]; assert.ok(L.length, c); for (const m of L) assert.strictEqual(m[1], ', GPUC', c); } });

test('nothing reads the screens back', () => { assert.ok(!/\b(g|f2)\.getImageData\(/.test(H)); assert.ok(!/\b(gc|fc)\.(toDataURL|toBlob)\(/.test(H)); });

test('so do the pieces of ground, the small map and what they are painted by way of', () => { const at = s => { const i = H.indexOf(s); assert.ok(i > 0, s); return H.slice(i, i + 700); };
  for (const s of ['function* chunkGen(', 'function* mmGen(', 'function wTmp()', 'function drawMini()']) assert.match(at(s), /getContext\('2d', GPUC\)/, s); });

test('a floor is copied to the chip once, serves without its bitmap, and goes when nobody has painted with it for a while', () => { const { X, ev } = page(); X.DOMMatrix = function () {};
  ev(`WORLD = { floors: [{ im: 'x.webp', m: [1, 1], h: 1 }] }; globalThis.__b = { width: 8, height: 4, naturalWidth: 8, naturalHeight: 4 }; TILES['fx.webp'] = { rdy: 1, bw: 1, bm: __b }; globalThis.__n = 0; globalThis.__t = { createPattern: () => (__n++, { setTransform() {} }) }; clock = 100; 0`);
  assert.deepStrictEqual(JSON.parse(ev(`(() => { const F = WORLD.floors[0], a = flPat(__t, 0); TILES['fx.webp'].bm = null; const b = flPat(__t, 0); return JSON.stringify([a === b, __n, F.cv.width, F.cv.height, flImg(0) === F.cv]); })()`)), [true, 1, 8, 4, true]);
  ev('clock = 102; flOld()'); assert.strictEqual(ev('WORLD.floors[0].cv.width'), 8); ev('clock = 200; flOld()'); assert.deepStrictEqual(JSON.parse(ev('JSON.stringify([WORLD.floors[0].cv.width, WORLD.floors[0].p])')), [0, null]); });
