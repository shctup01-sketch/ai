'use strict';
// How dark a region may be (rpg/index.html lzOf, tools/world/LIGHT.md): a floor of a dungeon says its own least brightness, everywhere else 0.34 holds
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
test('only a floor of a dungeon may be darker than the rest, by its own number, and a phone stops earlier', () => {
  const { ev } = page(), lum = (dun, min, pc) => +ev(`(() => { const was = UI.pc; UI.pc = ${pc}; const r = LUM(lzOf({ dun: ${dun}, light: { amb: [0.05, 0.05, 0.05], ${min == null ? '' : 'min: ' + min} } }).amb); UI.pc = was; return r; })()`).toFixed(3);
  assert.equal(lum(1, null, true), 0.34); assert.equal(lum(0, 0.12, true), 0.34, 'a field may not'); assert.equal(lum(1, 0.12, true), 0.12); assert.equal(lum(1, 0.01, true), 0.08); assert.equal(lum(1, 0.12, false), 0.18); assert.equal(lum(1, 0.25, false), 0.25); assert.equal(lum(1, '"x"', true), 0.34);
});
