'use strict';
// The fire thrown by a kind that carries candles (rpg/index.html: mobShotOrg cf, GLWC.cfire, fireBall, FLK.boom): a light of its own colour, and down in the crypt no stain on the ground under any. Everyone else's fire as it was.
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');

test('only what a bearer of candles throws carries the mark, with and without a hand to leave from', () => {
  const P = page(); P.ev("PPM = 26.83; MT.t_a = { spr: 't_a' }; MT.t_b = { spr: 't_b' }; MOB.t_a = { wk: 1 }; MOB.t_b = {}; MOB.t_c = { wk: 1, shot: [[10, -20]] }; MT.t_c = { spr: 't_c' }");
  assert.ok(P.ev("mobShotOrg({ type: 't_a', x: 1, z: 1, dir: 0 }).cf")); assert.ok(!P.ev("mobShotOrg({ type: 't_b', x: 1, z: 1, dir: 0 }).cf")); assert.ok(P.ev("mobShotOrg({ type: 't_c', x: 1, z: 1, dir: 0 }).cf"));
});

test('its light and its burst have the colour of candles, and down in the crypt no fire leaves a stain on the ground', () => {
  const P = page(); assert.equal(P.ev("FLK.boom({ fb: 1, cf: 1, r: 0.7 }, 0)[0]"), 'cfire'); assert.equal(P.ev("FLK.boom({ fb: 1, r: 0.7 }, 0)[0]"), 'fire');
  P.ev("PPM = 26.83; window.__n = 0; window.__c = { drawImage: () => { __n++; }, transform() { } }"); const n = cf => P.ev(`(() => { __n = 0; fireBall(__c, { x: 1, z: 1, h: 1, age: 0.2, sp: 20, cf: ${cf} }, 10, 10, 1); return __n; })()`); const up = n(1); assert.equal(up, n(0)); P.ev('ZN = { dun: 1, light: {} }; 0'); assert.deepEqual([n(1), n(0)], P.ev('lowFx()') ? [up, up] : [up - 1, up - 1]);
});
