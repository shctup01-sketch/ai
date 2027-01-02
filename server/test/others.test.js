'use strict';
// How the others are seen to go about (index.html lvPut, livGo), and that writing a name never presses the keys of the game.
const test = require('node:test'), assert = require('node:assert/strict'), { page } = require('./page');

/* somebody walks for a while: their device tells of it every 116 ms, the server hands it on with its beat (108 ms, not the hundred it is meant to be), the line adds its own. What is drawn at 60 frames a second */
function walk({ late = () => 10, secs = 20, sp = 3.5, way = t => [sp * t, 0], clock0 = 73210, stop = 1e9, act = () => 1 } = {}) {
  const P = page(), { X, ev } = P; let T = 5000; X.performance = { now: () => T }; ev(`window.__e = { type: 'knight_m', live: 1, anim: 'idle', code: -1, dir: 0, spd: 0, t: 0, wa: { n: 16 } }; lvNew(__e, 0, 0)`);
  const Q = []; let last = 0; for (let t = 0; t < secs; t += 0.116) { const u = Math.min(t, stop), [x, z] = way(u), at = Math.ceil((t * 1000 + 15) / 108) * 108 + late(t); last = Math.max(last, at); Q.push([5000 + last, Math.round(clock0 + t * 1000) % 100000, Math.round(x * 100) / 100, Math.round(z * 100) / 100, 2, t >= stop ? 0 : act(t)]); }
  const R = []; for (let i = 0; i < secs * 60; i++) { T = 5000 + i * 1000 / 60; while (Q.length && Q[0][0] <= T) { const q = Q.shift(); ev(`lvPut(__e, ${q.slice(1).join()})`); } R.push(JSON.parse(ev(`(livGo(__e, 1 / 60), JSON.stringify([__e.x, __e.z, __e.anim, __e.D]))`))); }
  return { R, P, ev }; }
const steps = (R, a, b) => { const V = []; for (let i = a * 60 + 1; i < b * 60; i++) V.push(Math.hypot(R[i][0] - R[i - 1][0], R[i][1] - R[i - 1][1]) * 60); const m = V.reduce((s, v) => s + v, 0) / V.length; return { m, still: V.filter(v => v < m * 0.3).length / V.length, leap: V.filter(v => v > m * 2).length / V.length }; };

test('somebody who walks is seen to walk: no stop and no leap between two words about them, though the beats of the server are not a tenth of a second to the hair', () => {
  const { R } = walk(), s = steps(R, 3, 19); assert.ok(Math.abs(s.m - 3.5) < 0.1, 'pace ' + s.m); assert.ok(s.still < 0.01 && s.leap < 0.01, JSON.stringify(s)); assert.ok(R[1000][3] < 320, 'not far behind: ' + R[1000][3]); });

test('over a phone line that holds words up now and then it stays so', () => {
  let n = 7; const rnd = () => (n = n * 16807 % 2147483647) / 2147483647, { R } = walk({ late: () => 30 + rnd() * 60 + (rnd() < 0.03 ? 180 : 0), secs: 30 }), s = steps(R, 5, 29); assert.ok(s.still < 0.03 && s.leap < 0.02, JSON.stringify(s)); });

test('they stop where they stopped, and stand', () => { const { R } = walk({ stop: 8, secs: 12 }), e = R[R.length - 1]; assert.ok(Math.abs(e[0] - 28) < 0.02, 'x ' + e[0]); assert.equal(e[2], 'idle'); assert.ok(R.every(r => r[0] < 28.6), 'hardly past it'); });

test('the time of a device going round at 100,000 is not seen', () => { const { R } = walk({ clock0: 95000, secs: 12 }), s = steps(R, 3, 11); assert.ok(s.still < 0.01 && s.leap < 0.01, JSON.stringify(s)); });

test('a scroll or a blink is a leap, not a run across the land; who stood still a while sets off at a walk', () => {
  const { P, ev } = walk({ secs: 1, stop: 0 }); let T = 9e5; P.X.performance = { now: () => T }; ev(`lvPut(__e, null, 0, 0, 0, 0)`);
  const go = (ms, f) => { const L = []; for (let t = 0; t < ms; t += 16) { T += 16; L.push(JSON.parse(ev(`(livGo(__e, 0.016), JSON.stringify([__e.x, __e.anim]))`))); } return L; }; go(3000); ev(`lvPut(__e, null, 60, 0, 0, 0)`); const L = go(1000); assert.ok(L.every(r => r[0] === 0 || Math.abs(r[0] - 60) < 1e-6), 'nowhere in between'); assert.equal(L[L.length - 1][0], 60); });

test('a word with a time out of all reason does not hold them where they were', () => { for (const bad of [0, 50000, 99999]) { const { P, ev } = walk({ secs: 4 }); let T = 5000 + 4000; P.X.performance = { now: () => T }; ev(`lvPut(__e, ${bad}, 20, 5, 0, 0)`); for (let i = 0; i < 90; i++) { T += 16; ev('livGo(__e, 0.016)'); } const e = JSON.parse(ev('JSON.stringify([__e.x, __e.z])')); assert.ok(Math.hypot(e[0] - 20, e[1] - 5) < 0.05, bad + ' ' + e); } });

test('letters written into a field are no keys of the game', () => { const { ev } = page(); const f = (tag, type) => ev(`typing({ target: { tagName: '${tag}', type: '${type}' } })`); assert.equal(f('INPUT', 'text'), true); assert.equal(f('INPUT', 'number'), true); assert.equal(f('TEXTAREA', ''), true); assert.equal(f('INPUT', 'checkbox'), false); assert.equal(f('INPUT', 'range'), false); assert.equal(f('BUTTON', 'button'), false); assert.equal(f('CANVAS', ''), false);
  const s = page().file('index.html'); for (const m of s.match(/addEventListener\('keydown', e => \{[^\n]{0,200}/g)) assert.ok(/typing\(e\)|INPUT\|TEXTAREA|stopPropagation|KBW\.i < 0|Escape'\) \{ if \(e\.isTrusted/.test(m), 'a keydown that does not ask whether somebody writes: ' + m.slice(0, 140)); });
test('no two functions of the page have the same name: the later one would quietly take the place of the first', () => { const n = {}, s = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'); for (const m of s.matchAll(/^(?:async )?function (\w+)\(/gm)) n[m[1]] = (n[m[1]] || 0) + 1; assert.deepEqual(Object.keys(n).filter(k => n[k] > 1), []); });
