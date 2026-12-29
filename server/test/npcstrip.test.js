'use strict';
// The townspeople's strips: npcs.json has to fit the pictures it names, and whoever is drawn anew ("join") goes into the talk and out of it without a jump.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '../../rpg'), J = JSON.parse(fs.readFileSync(path.join(R, 'npcs/npcs.json'), 'utf8'));
function size(f) { const b = fs.readFileSync(f), k = b.toString('ascii', 12, 16); assert.equal(b.toString('ascii', 8, 12), 'WEBP');
  if (k === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)]; if (k === 'VP8L') { const v = b.readUInt32LE(21); return [1 + (v & 16383), 1 + (v >>> 14 & 16383)]; } return [b.readUInt16LE(26) & 16383, b.readUInt16LE(28) & 16383]; }
test('every strip holds the pictures npcs.json counts, in the rows and cells it says', () => {
  for (const k in J) { if (k[0] === '_') continue; for (const d of [J[k], J[k].pc]) { if (!d || !d.trim) continue; const [w, h] = size(path.join(R, d.s)), n = d.idle.n + d.talk.n, c = d.cols || n, cell = d.cell || 192;
    assert.deepEqual([w, h], [Math.min(c, n) * d.trim[2], Math.ceil(n / c) * d.trim[3]], d.s); assert.ok(d.trim[0] + d.trim[2] <= cell && d.trim[1] + d.trim[3] <= cell, d.s); } } });
test('on a phone the seven who do something take less than 40 MB together', () => {
  let s = 0; for (const k of ['merchant', 'smith', 'tailor', 'jeweler', 'teleporter', 'seria', 'mkguide']) { const [w, h] = size(path.join(R, J[k].s)); s += w * h * 4; } assert.ok(s < 40e6, String(s)); });
test('the talk begins and ends in the pose the idle begins with', () => {
  const src = fs.readFileSync(path.join(R, 'index.html'), 'utf8'), i = src.indexOf('function npcCol('), e = src.indexOf('function drawNpc(', i); assert.ok(i > 0 && e > i); const npcCol = new Function(src.slice(i, e) + '; return npcCol;')();
  const d = { idle: { n: 10, ms: 100 }, talk: { n: 5, ms: 100 }, join: 1 }, n = { t: 350, tk: 350 };
  assert.deepEqual(npcCol(n, d), [3, 10, 0]);   // from wherever the idle was the talk is laid over it
  n.t = 450; assert.deepEqual(npcCol(n, d), [3, 11, 0.5]); n.t = 600; assert.deepEqual(npcCol(n, d), [12, 0, 0]);
  n.t = 855; assert.deepEqual(npcCol(n, d), [0, 0, 0]); assert.equal(n.tk, null); n.t = 960; assert.equal(npcCol(n, d)[0], 1);   // and the idle goes on from its beginning
  const o = { idle: { n: 10, ms: 100 }, talk: { n: 5, ms: 100 } }, m = { t: 350, tk: 350 }; assert.equal(npcCol(m, o)[0], 10); m.t = 900; assert.equal(npcCol(m, o)[0], 9); });   // the others as before
