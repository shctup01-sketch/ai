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
test('only the black of a dungeon cuts: every block of a dungeon has it right under its paving, and no block with grass or earth out of doors has it', () => {
  const J = f => JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '../../rpg/world', f), 'utf8')), R = J('crypt5.json'), W = J('world.json'), n = [0, 0]; assert.deepEqual(R.floors.filter(f => f.cut).map(f => f.im), ['f_c5_dark.webp']); assert.ok(!W.floors.some(f => f.cut));
  for (const k in R.blocks) { const L = R.blocks[k][2].fl.map(i => i < 0 ? W.floors[-1 - i] : R.floors[i]), deep = R.zones.some(z => z.light && z.at && z.at.some(a => Math.floor(a[0] / 256) + '_' + Math.floor(a[1] / 256) === k && z.n.includes('층'))), dark = L.findIndex(f => f.cut); n[+(dark === 0)]++; assert.ok(dark < 1, k); if (deep) assert.equal(dark, 0, k); if (dark < 0) assert.ok(L.some(f => /thin|grass|heather|bare/.test(f.im)), k); }
  assert.ok(n[0] >= 4 && n[1] >= 20, String(n)); });
test('the floor that lies right over a cut one ends in one clean line; one over that ends with it, and goes by its picture inside', () => {
  const run = cut => JSON.parse(ev(`(() => { const keep = [WORLD, FMC, X0, PPM, SP, TOP, K], CAP = [], ctx = new Proxy({}, { get: (o, k) => k in o ? o[k] : () => ({ setTransform() {} }), set: (o, k, v) => (o[k] = v, true) });
    try { [X0, PPM, SP, TOP, K] = [0, 40, 0.5, 0, 1]; const h = new Uint8Array(FHW * FHH).map((v, i) => i % 7 * 42), X = new Uint8ClampedArray(257 * 257 * 4); for (let j = 0; j < 257; j++) for (let i = 0; i < 257; i++) { const o = (j * 257 + i) * 4, a = Math.max(0, Math.min(255, Math.round((i - 116) * 25))); X[o] = a; X[o + 1] = Math.max(0, Math.min(255, Math.round((i - 116) * 20))); }
      WORLD = { floors: [0, 1, 2].map(i => ({ im: 'flt' + i, m: [25, 25], c: [9, 9, 9], h: i ? h : new Uint8Array(FHW * FHH), cut: i || !${cut} ? 0 : 1 })) }; for (const i of [0, 1, 2]) TILES['fflt' + i] = { rdy: 1, naturalWidth: 1024, naturalHeight: 512 };
      FMC = { getContext: () => ({ createImageData: (w, h) => ({ data: { buffer: new ArrayBuffer(w * h * 4) } }), putImageData: I => CAP.push(new Uint32Array(I.data.buffer).slice()) }) };
      const N = (CS + PAD * 2) / 4, at = (x, z) => [Math.floor((x - X0) * PPM * K / CS), Math.floor((z * SP + TOP) * PPM * K / CS)], [ci, cj] = at(125, 100), G = flGround(ctx, { fl: [0, 1, 2], X, bi: 0, bj: 0 }, ci, cj, -1e9, -1e9, 1e9, 1e9, 0); while (!G.next().done);
      return JSON.stringify(CAP.map((A, n) => { let back = 0, part = 0, out = 0; for (let j = 0; j < N; j++) for (let i = 1; i < N; i++) { const a = A[j * N + i - 1] >>> 24, b = A[j * N + i] >>> 24; if (b < a) back++; if (b && b < 255) part++; if (n && b > CAP[0][j * N + i] >>> 24) out++; } return [back, part, out]; })); } finally { [WORLD, FMC, X0, PPM, SP, TOP, K] = keep; for (const i of [0, 1, 2]) delete TILES['fflt' + i]; } })()`)), a = run(1), b = run(0);
  assert.equal(a.length, 2); assert.equal(a[0][0], 0); assert.ok(a[0][1] > 0); assert.equal(a[1][2], 0); assert.ok(a[1][0] > 20, String(a)); assert.equal(b.length, 2); assert.ok(b[0][0] > 50 && b[1][0] > 50, String(b)); });
