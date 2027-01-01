'use strict';
// The light of a spell of fire down in the crypt (rpg/index.html: glwOf, skCol, fireBall): laid on twice there, so paler each time, and no red stain of its own on the ground; out in the fields as it was.
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');

test('fire has a paler colour in the crypt alone, the other spells the same everywhere, and both pictures are kept side by side', () => {
  const P = page(); P.ev('ZN = { dun: 1, light: {} }'); assert.equal(P.ev('dunLit()'), true); assert.equal(P.ev("glwOf('fire')"), '#ffca9a'); for (const k of P.ev('Object.keys(GLWC)')) if (k !== 'fire') assert.equal(P.ev(`glwOf('${k}')`), P.ev(`GLWC.${k}`), k);
  P.ev("skCol('fire')"); P.ev('ZN = { light: {} }'); assert.equal(P.ev("glwOf('fire')"), '#ff7428'); P.ev("skCol('fire')"); assert.deepEqual([...P.ev('Object.keys(FLT)')].sort(), ['#ff7428', '#ffca9a']);
});

test('the stain under a ball of fire: out in the fields, and where the light of spells is left out', () => {
  const P = page(); P.ev("PPM = 26.83; window.__n = 0; window.__c = { drawImage: () => { __n++; }, transform() { } }");
  const n = zn => P.ev(`(() => { __n = 0; ZN = ${zn}; fireBall(__c, { x: 1, z: 1, h: 1, age: 0.2, sp: 20 }, 10, 10, 1); return __n; })()`), out = n('{ light: {} }'); assert.equal(n('{ dun: 1, light: {} }'), P.ev('lowFx()') ? out : out - 1, 'one picture less: the stain'); assert.equal(n('{ light: {} }'), out);
});
