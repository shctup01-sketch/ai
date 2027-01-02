'use strict';
// A kind that carries burning candles (mobs.json "wk"): which three wicks belong to the picture that is up, what is drawn of them, and the light they cast
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page'), { ev } = page();
const N = { idle: 4, atk: 6, death: 6 }, W = { h: 8, k: [10, 10, 1000, 100, 100, 100], m: {} };
for (const a in N) W.m[a] = Array.from({ length: 8 }, (_, d) => Array.from({ length: N[a] }, (_, f) => [0, 1, 2].flatMap(i => [f * 10, d * 10, 0, 100, a === 'death' && f > 2 ? 0 : 100, i === 2 ? 0 : 100])).flat());
const J = { dir: 'x/', wk: 1, cell: 100, ab: [0, 1], ka: { idle: { r: 0, n: 4, ms: 100 }, atk: { r: 1, n: 6, ms: 100 }, death: { r: 2, n: 6, ms: 100 } } };
const at = (an, d, f, pc = 1) => JSON.parse(ev(`(() => { const u = UI.pc; UI.pc = ${pc}; try { return JSON.stringify(wickAt({ j: ${JSON.stringify(W)} }, ${JSON.stringify(J)}, '${an}', ${d}, ${f})); } finally { UI.pc = u; } })()`));
test('the wicks are those of the picture that is up', () => { assert.deepEqual(at('idle', 3, 2).slice(0, 2), [20, 30]); assert.equal(at('atk', 1, 5)[0], 50); assert.equal(at('atk', 1, 5).length, 18); assert.equal(at('idle', 0, 99)[0], 30, 'never past the last'); });
test('where only every other picture is there, they go with the one shown', () => { assert.equal(at('atk', 1, 5, 0)[0], 40); assert.equal(at('die', 1, 3)[0], 20); assert.equal(at('die', 1, 4)[0], 40); });
/* drawn with a canvas that only counts */
const draw = (an, f, n = 1) => JSON.parse(ev(`(() => { const d0 = g.drawImage, s0 = SP, c0 = CP; let n = 0; const im = { width: 448, height: 56 }, m = { type: Object.keys(MT)[0], id: 5, x: 0, z: 0, ld: [] }, id = MT[m.type].spr, was = MOB[id]; m.ld[10] = id; SP = 0.5; CP = 0.8; MOB[id] = ${JSON.stringify(J)}; WKD[id] = { w: 1, j: ${JSON.stringify(W)}, im, gl: {} }; WKL.length = 0;
  g.drawImage = q => { if (q === im) n++; }; try { for (let i = 0; i < ${n}; i++) wickDraw(m, [0, 50, 0, 50], 1, ['${an}', ${f}, 2]); return JSON.stringify([n, WKL.length, g.globalCompositeOperation, g.globalAlpha]); } finally { g.drawImage = d0; SP = s0; CP = c0; delete WKD[id]; WKL.length = 0; if (was) MOB[id] = was; else delete MOB[id]; } })()`));
test('a flame is drawn for each wick that is seen; one behind the body is not, and still gives light', () => { assert.deepEqual(draw('idle', 0), [4, 1, 'source-over', 1]); });
test('fallen and gone out: no flame, no light', () => { assert.deepEqual(draw('die', 4).slice(0, 2), [0, 0]); });
test('a crowd of them: no more lights than there is room for', () => { assert.ok(draw('idle', 0, 40)[1] <= 10); });
