'use strict';
// The small map: a picture of it that lacks more than the one on show does not take its place, and underground it is painted from the small copies of the sheets, on a PC too
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');

test('a picture that lacks more never takes the place of one that lacks less', () => { const { ev } = page(); ev('WORLD = { portals: [] }; WBLK.clear(); OLDT = null; globalThis.__no = 0; globalThis.__n = 0; globalThis.__all = 9; drawSp = () => __n++ >= __no; 0');
  ev('wQuery = (out, a, b, c, d, z, g) => { if (g) for (let i = 0; i < __all; i++) out.push({ x0: 0, x1: 4000, y0: 0, y1: 400, gk: 0, z: i, q: 0 }); }; P.x = 40000; 0');
  const paint = (no, hard) => { ev(`__no = ${no}; __n = 0; MM.hard = ${hard ? 1 : 0}; for (const _ of mmGen(0.16, 100, 60)); 0`); return ev('[MM.ok, MM.ms]'); };
  const is = (a, b, m) => assert.deepEqual([...a], b, m);
  is(paint(3, 1), [false, 3], 'the first one is shown, whole or not'); is(paint(7), [false, 3], 'worse: the old one stays'); is(paint(2), [false, 2], 'better: shown'); is(paint(2), [false, 2]); is(paint(0), [true, 0], 'whole'); is(paint(5), [true, 0]); is(paint(5, 1), [false, 5], 'the hero has left the old one: whatever there is');
  ev('__all = 0; WBLK.set("x", { st: 0 }); 0'); is(paint(0, 1), [false, 0], 'after a jump: the land is not here'); ev('__all = 9; 0'); is(paint(6), [false, 6], 'some of it has come: shown at once'); is(paint(8), [false, 6]); is(paint(1), [false, 1]); });

test('underground the small copies are used on a PC and on a phone, above ground on a phone only', () => { const { X, ev } = page(); X.createImageBitmap = () => {}; ev('window.createImageBitmap = window.createImageBitmap || (() => {}); 0');
  const at = (pc, un) => { ev(`UI.pc = ${pc}; P.x = ${un}; globalThis.__s = -1; MM.job = (function* () { __s = SMALL; })(); mmRun(Infinity); 0`); return ev('[__s, SMALL]'); };
  for (const [pc, un, s] of [[true, 40000, 1], [true, 50, 0], [false, 40000, 1], [false, 50, 1]]) assert.deepEqual([...at(pc, un)], [s, 0], `${pc} ${un}`); });
