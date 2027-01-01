'use strict';
// A wall grown thin that a low, whole wall runs through: it runs out towards the place where the one in front changes, instead of ending there in an upright line (rpg/index.html: fdCross, fdEnds).
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');

test('the place where the low wall comes to the front is found, and the thin wall is gone there', () => {
  const P = page(); P.ev(`PPM = 26.83; wQuery = C => { C.push(...__L); }; fdNext = () => [[1], [1]]; window.__o = (z, a) => ({ a, x0: 0, x1: 120, y0: 0, y1: 50, za: 0, zb: 0, its: z.map((v, i) => ({ x0: i * 30, x1: i * 30 + 32, z: v })) });
    window.__low = (z, n) => z.map((v, i) => ({ x0: i * 30 - 2, x1: i * 30 + 28, z: v, r: [i, i + 1], s: [1, n || 0, 0, 1, 1, 7, 7] })); fdNext = () => [[], []]`);
  const at = (wall, low) => P.ev(`(() => { window.__L = ${low}; return fdCross(__o(${JSON.stringify(wall)}, 0.35)); })()`), W = [10, 9, 8, 7];
  assert.deepEqual([...at(W, '__low([8.4, 8.6, 8.8, 9])')], [58], 'behind it up to there, before it from there on'); assert.deepEqual([...at(W, '__low([6, 5, 4, 3])')], [], 'behind all along'); assert.deepEqual([...at(W, '__low([12, 11, 10, 9])')], [], 'before it all along');
  assert.deepEqual([...at(W, '__low([8.4, 8.6]).concat(__low([8.8, 9], 5))')], [], 'two things are not one wall'); assert.deepEqual([...at(W, '__low([8.4, 8.6, 8.8, 9]).map(q => (q.fd = {}, q))')], [], 'one that thins itself is joined elsewhere'); assert.deepEqual([...at([10, 10, 30, 30], '__low([12, 12, 12, 12])')], [], 'far before and far behind: they do not meet');
  const A = P.ev(`(() => { window.__L = __low([8.4, 8.6, 8.8, 9]); const o = __o([10, 9, 8, 7], 0.35), f = o.a; fdEnds(o); return [58, 48, 30, 0].map(x => fdAt(o.ed.filter(e => e[0] === 58), o.a, x)).concat(f); })()`); assert.ok(A[0] < 0.001 && A[1] > A[0] && A[2] > A[1] && A[3] > A[2] && A[3] <= A[4], String(A));
  assert.ok(P.ev(`(() => { const o = __o([10, 9, 8, 7], 0.999); fdEnds(o); return fdAt(o.ed || [], o.a, 58); })()`) > 0.98, 'it comes as the wall thins, not at once');
});
