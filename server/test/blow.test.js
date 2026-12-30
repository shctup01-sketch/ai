'use strict';
// How a blow looks and sounds, and that a crowd does not move as one
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const RPG = path.join(__dirname, '../../rpg/'), A = fs.readFileSync(RPG + 'audio.js', 'utf8'), H = fs.readFileSync(RPG + 'index.html', 'utf8');
test('the last step of the sound: untouched up to 0.85, never past 0.98', () => {
  const src = /for \(let i = 0; i < 8193; i\+\+\) \{[^}]*\}/.exec(A); assert.ok(src); const c = new Function('const cv0 = new Float32Array(8193); ' + src[0] + ' return cv0;')();
  for (let i = 0; i < 8193; i++) { const y = (i / 4096 - 1) * 2; if (Math.abs(y) <= 0.85) assert.ok(Math.abs(c[i] - y) < 1e-6); assert.ok(Math.abs(c[i]) <= 0.98 + 1e-6); if (i) assert.ok(c[i] >= c[i - 1]); }
});
test('a struck body is brightened, not painted over', () => { const m = /const HITF = \['([\w-]+)', '#([0-9a-f]{6})'\]/.exec(H); assert.ok(m); assert.strictEqual(m[1], 'soft-light'); { const v = parseInt(m[2].slice(0, 2), 16) / 255, lit = c => c + (2 * v - 1) * ((c <= 0.25 ? ((16 * c - 12) * c + 4) * c : Math.sqrt(c)) - c); for (const c of [0.1, 0.25, 0.5]) assert.ok(lit(c) > c * 1.12, 'seen on ' + c); assert.ok(lit(0.7) < 0.8 && lit(0.8) < 0.88 && lit(0.8) - lit(0.7) > 0.07, 'a light body keeps its drawing'); } assert.ok(!/fl \? \[\['source-atop', '#ffffff'/.test(H)); });
test('the ground 만티푸스 breaks: the pictures are there and as large as the page takes them to be', () => {
  const size = f => { const b = fs.readFileSync(RPG + 'fx/' + f), t = b.toString('latin1', 12, 16); return t === 'VP8X' ? [b.readUIntLE(24, 3) + 1, b.readUIntLE(27, 3) + 1] : [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff]; };
  assert.deepStrictEqual(size('mcrack.webp'), [994, 964]); assert.deepStrictEqual(size('mheat.webp'), [497, 482]); assert.ok(/drawImage\(im, 498 \* v \* q, 0, 496 \* q, 704 \* q/.test(H) && /\(706 \+ 130 \* v\) \* q, L \* q, 128 \* q/.test(H)); });
test('those that stop together breathe each at its own pace', () => {
  const { page } = require('./page'), rf = fs.readFileSync; let ev; fs.readFileSync = (f, ...a) => { const r = rf(f, ...a); return typeof r === 'string' && /index\.html$/.test(String(f)) ? r.replace('const LIV = ONL ?', 'const LIV = true ?') : r; }; try { ev = page().ev; } finally { fs.readFileSync = rf; }
  ev('SVM.on = 1; PPM = 26.83; MOB = ' + rf(RPG + 'mobs/mobs.json', 'utf8') + '; Object.assign(MT, ' + JSON.stringify(JSON.parse(rf(RPG + 'world/world.json', 'utf8')).mt) + '); mobs.length = 0; for (let i = 0; i < 12; i++) svmAdd([900 + i, "w12", 100 * i, 0, 0, 0, 50, 50, 0]); for (const m of mobs) { m.anim = "idle"; m.t = 0; } for (let i = 0; i < 600; i++) svmTick(1 / 60); 0');
  const t = ev('mobs.filter(m => m.sv).map(m => m.br)'); assert.strictEqual(t.length, 12); assert.ok(Math.min(...t) >= 0.88 && Math.max(...t) <= 1.12); assert.strictEqual(new Set(t).size, 12);
});
test('nor is the older scarecrow: no body has a copy of itself in white', () => { const m = /IMG\.npcW = (\w+)\(IMG\.npc\)/.exec(H); assert.ok(m); const i = H.indexOf(`const ${m[1]} = im =>`), f = H.slice(i, H.indexOf('return c; };', i)); assert.ok(i > 0 && /HITF\[0\]/.test(f) && /HITF\[1\]/.test(f) && /destination-in/.test(f)); assert.ok(!/source-atop/.test(f)); });
