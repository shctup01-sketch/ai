'use strict';
// The two screens stay on the graphics chip when their size changes
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const H = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8');

test('both screens ask for the graphics chip in so many words', () => { assert.strictEqual(page().ev('GPUC.willReadFrequently'), false);
  for (const c of ['gc', 'fc']) { const L = [...H.matchAll(new RegExp('\\b' + c + "\\.getContext\\('2d'([^)]*)\\)", 'g'))]; assert.ok(L.length, c); for (const m of L) assert.strictEqual(m[1], ', GPUC', c); } });

test('nothing reads the screens back', () => { assert.ok(!/\b(g|f2)\.getImageData\(/.test(H)); assert.ok(!/\b(gc|fc)\.(toDataURL|toBlob)\(/.test(H)); });
