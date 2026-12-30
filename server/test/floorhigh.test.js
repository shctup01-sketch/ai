'use strict';
// Where one floor of the wide ground gives way to another, the light and dark of its own picture decide, so grass ends in blades. That needs heights that differ: once they were all 0 and every edge was cut smooth.
const test = require('node:test'), assert = require('node:assert'), { ev } = require('./page').page();
const heights = seed => JSON.parse(ev(`(() => { let r = ${seed}; const rnd = () => (r = (r * 16807) % 2147483647) / 2147483647, W = FHW, H = FHH, px = new Uint8ClampedArray(W * H * 4);
  for (let k = 0; k < W * H; k++) { const v = 40 + 30 * rnd(); px[k * 4] = v; px[k * 4 + 1] = v * 1.1; px[k * 4 + 2] = v * 0.6; px[k * 4 + 3] = 255; }
  const G = eval('(' + flHigh.toString().replace("document.createElement('canvas')", '{ getContext: () => ({ drawImage() {}, getImageData: () => ({ data: px }) }) }') + ')'), F = {}, g = G(F, {}); while (!g.next().done); return JSON.stringify(Array.from(F.h)); })()`));
test('the heights of a floor are spread evenly from low to high', () => {
  const h = heights(7).sort((a, b) => a - b), at = p => h[Math.floor(p * (h.length - 1))]; assert.equal(h.length, 256 * 128);
  for (const p of [0.1, 0.25, 0.5, 0.75, 0.9]) assert.ok(Math.abs(at(p) - p * 255) < 12, p + ': ' + at(p)); });
test('half covered, a floor shows on its high points and not on its low ones; nothing shows at 0, all of it at 1', () => {
  ev('FLUT || flLut(), 0'); const c = (a, h) => ev(`FLUT[${a} * 256 + ${h}]`);
  assert.ok(c(110, 230) > 200 && c(110, 25) < 30, c(110, 230) + ' ' + c(110, 25)); for (const h of [0, 128, 255]) { assert.equal(c(0, h), 0); assert.equal(c(255, h), 255); } });
