'use strict';
// A movement whose pictures go on in a second and a third line (mobs.json "fold"), and how long one that falls slowly is seen
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page'), { ev } = page(), J = v => JSON.parse(ev(`JSON.stringify(${v})`));
test('how many lines a strip has', () => { assert.deepEqual(J(`[mobFold({ fold: { 2: [10, 6] } }, 2, 0, 17), mobFold({ fold: { 2: [10, 6] } }, 22, 1, 17), mobFold({ fold: { 2: [10, 6] } }, 0, 0, 16), mobFold({}, 2, 0, 17)]`), [[10, 2], [6, 3], [16, 1], [17, 1]]); });
/* which part of the sheet is taken for picture f of a blow of 34 (17 on each sheet), 10 points wide and 20 high, six to a line */
const part = (f, mx = 0) => J(`(() => { const T = Object.keys(MT)[0], id = MT[T].spr, was = MOB[id], wm = MIM[id], o = SP, c = CP; SP = 0.5; CP = 0.8; MOB[id] = { dir: 'x/', cell: 100, ab: [2], trim: { 2: [0, 0, 10, 20, 0] }, fold: { 2: [6] }, cut: {}, ka: { idle: { r: 2, n: 34, ms: 50, loop: 1 } } };
  const im = { width: 60, height: 60, px: 1, ${mx ? `mx: ${mx}, my: ${mx},` : ''} close() {} }; MIM[id] = { sp: { 16: im, 176: im }, use: {}, job: {}, bl: {} }; const m = { type: T, anim: 'idle', dir: 0, t: 0, f: ${f}, x: P.x, z: P.z, hp: 1, max: 1 }; try { cam.x = sx(m.x) - 100; cam.y = sy(m.z) - 100; drawMob0(m, 1); return m.ld && m.ld.slice(1, 5); } finally { SP = o; CP = c; if (was) MOB[id] = was; else delete MOB[id]; if (wm) MIM[id] = wm; else delete MIM[id]; } })()`);
test('the picture comes from its own line', () => { assert.deepEqual([0, 10, 12, 24, 32].map(f => part(f).slice(0, 2)), [[0, 0], [50, 0], [0, 20], [0, 40], [40, 40]]); assert.deepEqual(part(12).slice(2), [10, 20]); });
test('kept smaller on a phone: the line too', () => { assert.deepEqual(part(12, 0.5), [0, 10, 5, 10]); });
test('one that falls slowly is not gone before it lies; the others as before', () => {
  const end = (n, ms) => J(`(() => { const T = Object.keys(MT)[0], id = MT[T].spr, was = MOB[id]; MOB[id] = { ka: { idle: {}, death: { r: 4, n: ${n}, ms: ${ms} } } }; try { return bodyEnd({ type: T }); } finally { if (was) MOB[id] = was; else delete MOB[id]; } })()`);
  assert.equal(end(20, 100), 4); assert.ok(Math.abs(end(31, 110) - 5.51) < 1e-9); assert.equal(end(60, 100), 6); });
