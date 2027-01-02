'use strict';
// How dark a region may be (rpg/index.html lzOf, tools/world/LIGHT.md): a floor of a dungeon says its own least brightness, everywhere else 0.34 holds
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
test('only a floor of a dungeon may be darker than the rest, by its own number, and a phone stops earlier', () => {
  const { ev } = page(), lum = (dun, min, pc) => +ev(`(() => { const was = UI.pc; UI.pc = ${pc}; const r = LUM(lzOf({ dun: ${dun}, light: { amb: [0.05, 0.05, 0.05], ${min == null ? '' : 'min: ' + min} } }).amb); UI.pc = was; return r; })()`).toFixed(3);
  assert.equal(lum(1, null, true), 0.34); assert.equal(lum(0, 0.12, true), 0.34, 'a field may not'); assert.equal(lum(1, 0.12, true), 0.12); assert.equal(lum(1, 0.01, true), 0.08); assert.equal(lum(1, 0.12, false), 0.15); assert.equal(lum(1, 0.25, false), 0.25); assert.equal(lum(1, '"x"', true), 0.34);
});

// "hero": the wide light one carries on a floor of a dungeon. A field, a town and a dungeon that says nothing of it have none, by day and by night
test('the wide light round oneself belongs to the floors of a dungeon that name it, on a phone too', () => {
  const { ev } = page(), of = (dun, hero, pc) => JSON.parse(ev(`(() => { const was = UI.pc; UI.pc = ${pc}; const r = JSON.stringify(lzOf({ dun: ${dun}, light: { amb: [0.1, 0.1, 0.1]${hero ? ', hero: ' + hero : ''} } }).hero); UI.pc = was; return r; })()`));
  assert.deepEqual(of(1, '[12, 0.62, 92]', true), { r: 12, k: 0.62, b: 92 }); assert.deepEqual(of(1, '[12, 0.62, 92]', false), { r: 12, k: 0.62, b: 92 }); for (const pc of [true, false]) { assert.equal(of(0, '[12, 0.62, 92]', pc), null); assert.equal(of(1, null, pc), null); assert.equal(of(1, '"x"', pc), null); }
  let last = 2; for (let d = 0; d < 30; d += 0.5) { const v = +ev(`heroF(${d} / 12)`); assert.ok(v < last && last - v < 0.06 || d === 0, 'it sinks slowly, with no edge: ' + d); last = v; } assert.ok(+ev('heroF(6 / 12)') > 0.85 && +ev('heroF(24 / 12)') < 0.02 && +ev('heroF(27.5 / 12)') < 0.001);
});

// "body": round oneself people and monsters are as bright as painted, whatever the ground is, and go over into the dark of the place farther off
test('near the hero a body is seen as bright as painted, far off as dark as its place, and nowhere else is anything changed', () => {
  const { ev } = page(), sum = (d, dark, k1 = 0) => +ev(`(() => { const D = g.drawImage, B = bodyLum1; let s = 1; g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.drawImage = () => { s += g.globalCompositeOperation === 'lighter' ? g.globalAlpha : 99; }; bodyLum1 = () => ${dark}; bodyUp([0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0], ${d}, 1, ${k1}); const o = [g.globalAlpha, g.globalCompositeOperation] + ''; g.drawImage = D; bodyLum1 = B; return o === '1,source-over' ? s : -1; })()`);
  const at = v => JSON.parse(ev(`JSON.stringify(lzOf({ light: { amb: [1, 1, 1], body: ${v} } }).body)`)); assert.deepEqual(at('[6, 10, 1, 0.17]'), { d0: 6, d1: 10, t: 1, g: 0.17 }); assert.equal(at('undefined'), null); assert.equal(at('[6, "x", 1, 0]'), null); assert.equal(at('[6, 10]'), null);
  ev('Object.assign(HLIT, { n: 0, d0: 6, d1: 10, t: 1 })'); assert.equal(sum(2, 0.5), 1); assert.ok(Math.abs(sum(2, 0.5, 0.4) - 1.4) < 1e-9); ev('HLIT.n = 1');
  for (const d of [0, 3, 6]) for (const dark of [0.4, 0.6, 0.9, 1]) assert.ok(Math.abs(sum(d, dark) * dark - 1) < 0.03, d + ' ' + dark); let last = 9; for (let d = 6; d <= 10; d += 0.25) { const v = sum(d, 0.5); assert.ok(v <= last && last - v < 0.12 || d === 6, 'no edge: ' + d); last = v; } assert.equal(sum(10, 0.3), 1); assert.equal(sum(40, 0.1), 1); assert.ok(sum(0, 0.01) <= 3.001); ev('HLIT.n = 0');
});
