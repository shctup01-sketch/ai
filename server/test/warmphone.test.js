'use strict';
// The light of a fire in a dungeon on a phone (lzWarmMap): the plain dark, the colour and what is brighter than painted come to the same as the two layers of a PC, and where no fire reaches nothing changes
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const { ev } = page();
ev(`globalThis.__m = (F, E, cap) => { const n = E.length, f = Float32Array.from(F), a = new Uint8ClampedArray(n * 4).fill(255); for (let i = 0, o = 0; i < a.length; i += 4, o += 3) { const k = 255 / Math.max(1, f[o], f[o + 1], f[o + 2]); for (let c = 0; c < 3; c++) a[i + c] = f[o + c] * k; }
  const x = { createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }), putImageData() { } }; for (const k of ['wm', 'wd']) LZ[k] = { getContext: () => x }; const was = [...a], r = lzWarmMap(Float32Array.from(E), f, a, n, 1, cap); return JSON.stringify({ r, was, a: [...a], m: r && [...LZ.wmd.data], d: r && [...LZ.wdd.data] }); }; 0`);
const run = (F, E, cap = 1.5) => JSON.parse(ev(`__m(${JSON.stringify(F)}, ${JSON.stringify(E)}, ${cap})`));

test('in the light of a fire a phone shows what a PC shows', () => { const F = [[0.5, 0.35, 0.2], [0.95, 0.7, 0.45], [1.4, 0.9, 0.5], [2.6, 1.8, 1.1]], q = run(F.flat(), F.map(f => f[0] * 0.9)); assert.deepEqual(q.r, [0, 0, 4, 1]);
  F.forEach((f, i) => { const mx = Math.max(...f), up = mx > 1 ? 1.5 - 0.5 * Math.exp((1 - mx) / 0.5) : mx; for (let c = 0; c < 3; c++) { const paint = 0.4, lit = Math.min(1, paint * q.m[i * 4 + c] / 255 / (1 - q.d[i * 4 + c] / 255)) * q.a[i * 4 + c] / 255; assert.ok(Math.abs(lit - paint * f[c] / mx * up) < 0.012, `${i} ${c} ${lit}`); } assert.equal(q.a[i * 4], q.a[i * 4 + 2], 'the dark over it has no colour'); }); });

test('where no fire reaches it stays as it was, and with none at all there is nothing to lay', () => { const F = [0.2, 0.22, 0.3, 0.9, 0.6, 0.4, 0.2, 0.22, 0.3], q = run(F, [0, 0.8, 0]); assert.deepEqual(q.r, [0, 0, 3, 1]); for (const i of [0, 2]) { assert.deepEqual(q.a.slice(i * 4, i * 4 + 3), q.was.slice(i * 4, i * 4 + 3)); assert.deepEqual(q.m.slice(i * 4, i * 4 + 3), [255, 255, 255]); assert.deepEqual(q.d.slice(i * 4, i * 4 + 3), [0, 0, 0]); }
  const z = run(F, [0, 0, 0]); assert.equal(z.r, null); assert.deepEqual(z.a, z.was); });
