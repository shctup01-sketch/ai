'use strict';
// The first picture of the game waits for what it shows and for nothing else: not for every floor its 256 m block names, not for what lies past the edges of the screen, not for the ground of a land that is no more.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), { ev } = require('./page').page();
const J = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../../rpg/world', f), 'utf8'));
// a block with the floors L, whose amounts are A (one number for the whole block, or a function of the metre), seen in a piece in the middle of it
const see = (L, A, had = []) => JSON.parse(ev(`(() => { const keep = [WORLD, X0, PPM, SP, TOP, K], L = ${JSON.stringify(L)}, A = [${A.map(String).join()}], had = ${JSON.stringify(had)}; try { [X0, PPM, SP, TOP, K] = [0, 40, 0.5, 0, 1]; for (const k in TILES) if (/^ft\\d/.test(k)) delete TILES[k];
    WORLD = { floors: L.map((f, i) => ({ im: 't' + i, m: [25, 25], ...f })) }; const X = new Uint8ClampedArray(257 * 257 * Math.ceil((L.length - 1) / 3) * 4); for (let n = 1; n < L.length; n++) for (let j = 0; j < 257; j++) for (let i = 0; i < 257; i++) X[(j * 257 + i) * 4 + flAt(n)] = typeof A[n - 1] === 'function' ? A[n - 1](i, j) : A[n - 1];
    for (const i of had) { TILES['ft' + i] = { rdy: 1, naturalWidth: 8, naturalHeight: 4 }; WORLD.floors[i].h = new Uint8Array(FHW * FHH); }
    const b = { fl: L.map((f, i) => i), X, bi: 0, bj: 0 }, ci = Math.floor(125 * PPM / CS), cj = Math.floor(100 * SP * PPM / CS), S = flSee(b, ci, cj, -1e9, -1e9, 1e9, 1e9, 0), ok = flHas(b, S); return JSON.stringify({ L: S.L, H: S.H, base: S.base, ok, asked: Object.keys(TILES).filter(k => /^ft\\d/.test(k)).map(k => +k.slice(2)).sort() }); } finally { [WORLD, X0, PPM, SP, TOP, K] = keep; for (const k in TILES) if (/^ft\\d/.test(k)) delete TILES[k]; } })()`));
test('a piece of ground asks for the floors that show in it, and for no other of its block', () => {
  const r = see([{}, {}, {}, {}, {}], [200, 0, 40, '(i, j) => i > 250 ? 255 : 0']); assert.deepEqual(r.L, [0, 1]); assert.deepEqual(r.asked, [0, 1]); assert.equal(r.ok, false);
  assert.equal(see([{}, {}, {}, {}, {}], [200, 0, 40, 0], [0, 1]).ok, true, 'it waits for a floor that it does not show'); });
test('what lies under a floor that covers all of the piece is not asked for', () => { const r = see([{}, {}, {}, {}], [200, 255, 90]); assert.equal(r.base, 2); assert.deepEqual(r.asked, [2, 3]); });
test('the heights that an edge goes by are waited for too: the black that cuts, the grass that sand stands between', () => {
  const c = see([{}, { cut: 1 }, {}], [0, 120], [0, 2]); assert.deepEqual(c.H, [1]); assert.equal(c.ok, false); assert.equal(see([{}, { cut: 1 }, {}], [0, 120], [0, 1, 2]).ok, true);
  const s = see([{}, {}, { e: 1 }], [0, 120], [0, 2]); assert.deepEqual(s.H, [1]); assert.equal(s.ok, false); });
test('water is seen through: however thin, its floor is there', () => { assert.deepEqual(see([{}, { v: 1 }], [2]).L, [0, 1]); assert.deepEqual(see([{}, {}], [2]).L, [0]); });
test('behind the loading picture, as behind the cover of a jump, what lies past the edges waits; a piece painted for another view does not count as whole', () => {
  const r = JSON.parse(ev(`(() => { const k = [NQ.k, NQ.bb, NQ.bt, NQ.t0, cam.x, cam.y]; try { NQ.bb = 0; NQ.bt = 0; NQ.t0 = 0; NQ.k = 0; const a = nqCalm(); NQ.k = 1; const b = nqCalm(); NQ.bb = 4e7; NQ.bt = 1000; const c = nqCalm(); cam.x = 500; cam.y = 300; const o = { vk: true, vx: 500, vy: 300 }, d = !!vkOk(o); cam.x = 560; return JSON.stringify([a, b, c, d, !!vkOk(o), !!vkOk({ vk: false, vx: 560, vy: 300 })]); } finally { [NQ.k, NQ.bb, NQ.bt, NQ.t0, cam.x, cam.y] = k; } })()`));
  assert.deepEqual(r, [false, true, false, true, false, false]); });
test('a block with floors of its own wears nothing of the old land, and one without names what it wears', () => { const B = { ...J('world.json').blocks, ...J('crypt5.json').blocks };
  for (const k in B) { const fl = B[k][2] && B[k][2].fl; if (fl) assert.ok(fl.length, k); else assert.ok(B[k][1].length, k); } });
