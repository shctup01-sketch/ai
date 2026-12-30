'use strict';
// Chain bind: the place of the hand in every picture of both knights, the order of drawing, and how strongly the iron mirrors the sky.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '../../rpg/'), { ev } = require('./page').page(), J = s => JSON.parse(ev('JSON.stringify(' + s + ')'));
{ const v = JSON.parse(fs.readFileSync(R + 'world/world.json', 'utf8')).view; ev(`PPM = ${v.PPM}, SP = Math.sin(${v.PITCH}), CP = Math.cos(${v.PITCH}), 0`); }   // how the world is seen
const size = f => { const b = fs.readFileSync(f), t = b.toString('latin1', 12, 16); return t === 'VP8X' ? [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)] : t === 'VP8L' ? (v => [1 + (v & 16383), 1 + (v >>> 14 & 16383)])(b.readUInt32LE(21)) : [b.readUInt16LE(26) & 16383, b.readUInt16LE(28) & 16383]; };
const LOOK = JSON.parse(fs.readFileSync(R + 'chars/chars.json', 'utf8')), WHO = ['knight_m', 'knight_f'], HC = 192;
const ent = (who, r, f, dir, more = {}) => ({ type: who, x: 0, z: 0, dir, khr: r, khf: f, khs: Object.values(LOOK[who].ka).find(v => v.r === r).s || 1, khl: 0, ...more });
const grip = e => J(`(e => { const h = kchGrip(e); return h && { h, z: KGL.z } })(${JSON.stringify(e)})`);
test('the table holds six signs for every picture of every sheet of both knights', () => {
  const K = J('KHD'); assert.deepEqual(Object.keys(K), WHO);
  for (const w of WHO) { assert.equal(K[w].length, 7); K[w].forEach((s, r) => { const [W, H] = size(R + LOOK[w].dir + r + '.webp'); assert.equal(H, 8 * HC, w + r); assert.equal(s.length, W / HC * 6, w + ' ' + r); assert.match(s, /^[0-9a-z]+$/); }); } });
test('in all eight directions the hand is a place on the body, inside the picture, and turns with it', () => {
  const K = J('KHD'); let n = 0;
  for (const w of WHO) for (let r = 0; r < 7; r++) for (let f = 0; f < K[w][r].length / 6; f++) { const z = []; for (let d = 0; d < 8; d++) { const g = grip(ent(w, r, f, d)); assert.ok(g && g.h.every(Number.isFinite), `${w} ${r} ${f} ${d}`); const [x, h] = g.h; assert.ok(h >= 0.05 && h < 4.2 && Math.abs(x) < 2.4 && Math.abs(g.z) < 2.4, `${w} ${r} ${f} ${d} ${g.h}`); z.push(g.z); n++; }
    for (let d = 0; d < 4; d++) assert.ok(Math.abs(z[d] + z[d + 4]) < 1e-6); }   // turned half round, what was before the body is behind it
  assert.equal(n, WHO.reduce((a, w) => a + K[w].reduce((b, s) => b + s.length / 6, 0), 0) * 8); });
test('the throw: the hand goes up over the head and comes down again; no picture of the body up, no place', () => {
  for (const w of WHO) { const n = J('KHD')[w][2].length / 6, h = [...Array(n).keys()].map(f => grip(ent(w, 2, f, 2)).h[1]), top = h.indexOf(Math.max(...h)); assert.ok(h[top] > 2.3 && top > 0 && top < n - 2 && h[n - 1] < 1.9, w + ' ' + h.map(v => v.toFixed(1))); }
  assert.equal(grip(ent('knight_m', 2, 3, 0, { khr: null })), null); assert.equal(grip(ent('knight_m', 2, 99, 0)), null); assert.equal(grip({ type: 'archer_m', khr: 2, khf: 0, khs: 1, khl: 0, dir: 0, x: 0, z: 0 }), null);
  assert.equal(grip(ent('knight_m', 2, 3, 0, { mor: 'wolf' })), null);
  const a = J(`kchHand(${JSON.stringify(ent('knight_m', 2, 3, 2))}, 1, 0.5)`), b = grip(ent('knight_m', 2, 3, 2)).h; assert.deepEqual(a, b); });
test('a boss throws as before: his own hand, whatever is in the table', () => {
  const S = JSON.stringify(ent('knight_m', 2, 3, 2)); assert.deepEqual(J(`kchHand(${S}, 1, 0.5, [3, 1])`).map(v => +v.toFixed(4)), [0.7, 2.825, 0]); });
test('the gleam: nothing without the picture, never more than 0.65, none by day', () => {
  assert.equal(ev('KGL.ok = 0, kglAt(100, 100)'), 0); const at = v => ev(`(() => { const o = kglLum; kglLum = () => ${v}; KGL.ok = 1; const r = kglAt(0, 0); kglLum = o; return r; })()`);
  for (const v of [0, 0.1, 0.2, 0.35, 0.5]) assert.ok(at(v) > 0.4 && at(v) <= 0.65, v + ' ' + at(v)); assert.ok(at(0.35) > at(0.6) && at(0.6) > at(0.9)); assert.ok(at(1) < 0.02 && at(1.4) < 0.02);   // by day nothing is drawn twice: what shines then is in the picture itself
  assert.ok(at(0.02) <= at(0.3));   // in full darkness there is less to mirror
  assert.deepEqual(size(R + 'fx/kgleam.webp'), [512, 216]); });
