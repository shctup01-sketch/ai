'use strict';
// How dark a region may be (rpg/index.html lzOf, tools/world/LIGHT.md): a floor of a dungeon says its own least brightness, everywhere else 0.34 holds
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
test('only a floor of a dungeon may be darker than the rest, by its own number, and a phone stops earlier', () => {
  const { ev } = page(), lum = (dun, min, pc) => +ev(`(() => { const was = UI.pc; UI.pc = ${pc}; const r = LUM(lzOf({ dun: ${dun}, light: { amb: [0.05, 0.05, 0.05], ${min == null ? '' : 'min: ' + min} } }).amb); UI.pc = was; return r; })()`).toFixed(3);
  assert.equal(lum(1, null, true), 0.34); assert.equal(lum(0, 0.12, true), 0.34, 'a field may not'); assert.equal(lum(1, 0.12, true), 0.12); assert.equal(lum(1, 0.01, true), 0.08); assert.equal(lum(1, 0.12, false), 0.18); assert.equal(lum(1, 0.25, false), 0.25); assert.equal(lum(1, '"x"', true), 0.34);
});

// "hero": the wide light one carries on a floor of a dungeon. A field, a town and a dungeon that says nothing of it have none, by day and by night
test('the wide light round oneself belongs to the floors of a dungeon that name it, on a phone too', () => {
  const { ev } = page(), of = (dun, hero, pc) => JSON.parse(ev(`(() => { const was = UI.pc; UI.pc = ${pc}; const r = JSON.stringify(lzOf({ dun: ${dun}, light: { amb: [0.1, 0.1, 0.1]${hero ? ', hero: ' + hero : ''} } }).hero); UI.pc = was; return r; })()`));
  assert.deepEqual(of(1, '[12, 0.62, 92]', true), { r: 12, k: 0.62, b: 92 }); assert.deepEqual(of(1, '[12, 0.62, 92]', false), { r: 12, k: 0.62, b: 92 }); for (const pc of [true, false]) { assert.equal(of(0, '[12, 0.62, 92]', pc), null); assert.equal(of(1, null, pc), null); assert.equal(of(1, '"x"', pc), null); }
  let last = 2; for (let d = 0; d < 30; d += 0.5) { const v = +ev(`heroF(${d} / 12)`); assert.ok(v < last && last - v < 0.06 || d === 0, 'it sinks slowly, with no edge: ' + d); last = v; } assert.ok(+ev('heroF(6 / 12)') > 0.85 && +ev('heroF(24 / 12)') < 0.02 && +ev('heroF(27.5 / 12)') < 0.001);
});
