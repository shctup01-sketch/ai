'use strict';
// What moves in place (a fire in its bowl) is drawn as it is at that moment, frame after frame; it is not painted into the ground with what stands still
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), { page } = require('./page');
const J = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../../rpg', f), 'utf8'));

test('a fire on the screen goes through all of its pictures, one beyond the screen is not drawn', () => { const { X, ev } = page(), A = Object.values(J('world/props.json').props).filter(p => p.an); assert.ok(A.length > 5); for (const p of A) assert.ok(p.an.length > 8);
  X.__n = A[0].an.length; ev('VW = 800; VH = 600; window.__now = 0; performance.now = () => __now; window.__f = { z: 4, s: [1000], an: Array.from({ length: __n }, (_, i) => [1000 + i]), ph: 0, ant: 80, glo: 0.8, x0: cam.x + 5, x1: cam.x + 9, y0: cam.y + 5, y1: cam.y + 9 }; WBLK.clear(); WBLK.set("0,0", { st: 1, ans: [__f, { ...__f, x0: cam.x - 90, x1: cam.x - 80 }] })');
  const seen = new Set(); for (let i = 0; i < A[0].an.length; i++) { const L = JSON.parse(ev(`__now = ${i * 80 + 1}; (() => { const L = []; anList(L); return JSON.stringify(L); })()`)); assert.equal(L.length, 1); assert.deepEqual([L[0].z, L[0].glo], [4, 0.8]); seen.add(L[0].s[0]); } assert.equal(seen.size, A[0].an.length); });

test('the ground is painted without it, and so is the picture kept of what stands before somebody', () => { const { ev } = page(), g = ev('chunkGen.toString()'), d = ev('draw.toString()'); assert.match(g, /for \(const it of Q\) \{ if \(it\.an\) \{[^}]*continue; \}/); assert.match(d, /!cc\.im && !O\.some\(o => o\.an\)/); assert.match(d, /anList\(L\)/); });
