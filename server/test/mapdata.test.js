'use strict';
// What a region of world.json may say about its mist, as the page reads it: nothing said, nothing drawn; a sheet is always a picture, never one made up by the page.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs'), path = require('path'), vm = require('vm');
const page = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r\n/g, '\n');
const cut = name => { const i = page.indexOf(`\nfunction ${name}(`), j = page.indexOf('\nfunction ', i + 5), k = page.indexOf('\n// ', i + 5); assert.ok(i > 0, name); return page.slice(i, Math.min(j, k < 0 ? j : k)); };
const X = vm.createContext({}); vm.runInContext(cut('fgOf') + '\n' + cut('zMix') + '\nlet P = { x: 0, z: 0 }, camDt = 0.1; const at = (x, z) => { P.x = x; P.z = z; };', X);
const fgOf = o => JSON.parse(JSON.stringify(vm.runInContext('fgOf', X)(o)));

test('mist by region: none without data, and only sheets that name a picture; wild numbers are held in bounds', () => {
  for (const q of [null, {}, { fog: 1 }, { fog: 'x' }]) assert.equal(fgOf(q), null);
  const z = fgOf({ fog: { tone: [300, -5, 40, 9], mote: -1, lay: [null, { a: 1 }, { im: '../x.png' }, { im: 'a.webp', m: [1, 99999], v: [99, 'x'], a: 7 }, { im: 'b.png' }, { im: 'c.png' }, { im: 'd.png' }] } });
  assert.equal(z.tone, 'rgba(255,0,40,0.8)'); assert.equal(z.mote, 0); assert.deepEqual(z.lay.map(e => e.im), ['a.webp', 'b.png', 'c.png'], 'three at the most');
  assert.deepEqual(z.lay[0], { im: 'a.webp', w: 8, h: 1024, vx: 5, vz: 0, a: 1, col: [176, 190, 196] });
});

test('over a border one region\'s mist gives way to the next bit by bit, after a teleport at once, and leaves nothing behind', () => {
  const r = vm.runInContext(`(() => { const S = { on: 0, w: new Map(), px: NaN, pz: NaN }, A = { a: 1 }, B = { b: 1 }, o = []; o.push(zMix(S, null)); at(0, 0); for (let i = 0; i < 30; i++) zMix(S, A); o.push(S.w.get(A));
    for (let i = 0; i < 5; i++) zMix(S, B); o.push(S.w.get(A), S.w.get(B)); for (let i = 0; i < 30; i++) zMix(S, B); o.push(S.w.size); at(900, 0); zMix(S, A); o.push(S.w.get(A), S.w.size); for (let i = 0; i < 30; i++) zMix(S, null); o.push(S.on, S.w.size); return o; })()`, X);
  assert.equal(r[0], 0); assert.equal(r[1], 1); assert.ok(Math.abs(r[2] - 2 / 3) < 0.01 && Math.abs(r[2] + r[3] - 1) < 1e-9, r.join()); assert.deepEqual([...r].slice(4), [1, 1, 1, 0, 0]);
});
