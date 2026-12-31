'use strict';
// A phone's address bar comes and goes: the zoom and the canvases stay, so nothing has to be painted again. Turned round, a new window
const test = require('node:test'), assert = require('node:assert');
const { page } = require('./page');
/* (the stand-in canvas has one height for its pixels and its style: the style is what is read here) */
function phone(w, h) { const p = page(), { X, ev } = p, set = (w, h, d) => { X.innerWidth = w; X.innerHeight = h; X.devicePixelRatio = d || 3; }; ev('Object.defineProperty(UI, "pc", { value: false, writable: true, configurable: true }); MAP = null; 0'); set(w, h); ev('resize(); 0');
  const to = (w, h, d) => { set(w, h, d); return ev('(() => { const b = rszBar(); if (b) resizeBar(); else resize(); return JSON.stringify({ b, SC, W: gc.width, H: gc.height, VW: VW * SC, VH: VH * SC, css: gc.style.height, D: DPR }); })()'); }; return { ...p, to: (...a) => JSON.parse(to(...a)), at: () => JSON.parse(ev('JSON.stringify({ SC, W: gc.width, H: gc.height })')) }; }
const near = (a, b) => assert.ok(Math.abs(a - b) < 0.01, a + ' ' + b);

test('the bar comes and goes: same zoom, same canvases, the whole window is still covered', () => { const P = phone(844, 390), a = P.at(), b = P.to(844, 334), c = P.to(844, 390); assert.deepEqual([b.b, b.SC, b.W, b.H], [true, a.SC, a.W, a.H]); near(b.VH, 334); near(b.VW, 844); assert.deepEqual([c.b, c.SC, c.W, c.H], [true, a.SC, a.W, a.H]); near(c.VH, 390); });

test('started with the bar there: the canvases grow once and stay', () => { const P = phone(844, 334), a = P.at(), b = P.to(844, 390); assert.equal(b.b, true); assert.equal(b.SC, a.SC); assert.equal(b.css, '390px'); assert.equal(a.H, '334px'); const c = P.to(844, 334), d = P.to(844, 390); assert.deepEqual([c.H, d.H], [b.H, b.H]); });

test('held upright it is the width of the game that changes', () => { const P = phone(844, 390), a = P.at(), b = P.to(760, 390); assert.deepEqual([b.b, b.SC, b.W], [true, a.SC, a.W]); near(b.VW, 760); });

test('both sides at once, a big step, another density or a computer: a new window', () => { for (const s of [[800, 360], [844, 200], [844, 334, 2]]) assert.equal(phone(844, 390).to(...s).b, false, s.join()); const P = phone(844, 390); P.X.innerHeight = 334; P.ev('UI.pc = true; 0'); assert.equal(P.ev('rszBar()'), false); });

test('a visit begun with the bar there: the zoom is the one without it from the start, and only what is seen is less', () => { const P = phone(844, 390), a = P.at(), lvh = n => { P.X.document.getElementById('lvh').offsetHeight = n; };
  lvh(390); P.ev('RSZ.w = 0; 0'); const b = P.to(844, 334); assert.deepEqual([b.b, b.SC, b.W, b.H], [false, a.SC, a.W, a.H]); near(b.VH, 334); const c = P.to(844, 390); assert.deepEqual([c.b, c.SC, c.W, c.H], [true, a.SC, a.W, a.H]);
  P.X.__SH = { turned: () => true }; lvh(844); P.ev('RSZ.w = 0; 0'); const d = P.to(760, 390); assert.deepEqual([d.b, d.SC, d.W, d.H], [false, a.SC, a.W, a.H], 'held upright: the bar takes from the width'); near(d.VW, 760);
  P.X.__SH = undefined; for (const n of [0, 300, 900]) { lvh(n); assert.deepEqual([...P.ev('(innerWidth = 844, innerHeight = 334, rszFull())')], [844, 334], 'nothing a bar makes: ' + n); } P.ev('UI.pc = true; 0'); lvh(390); assert.deepEqual([...P.ev('rszFull()')], [844, 334]); });

test('the small map keeps its measure while the bar comes and goes, and shows more after the window has truly grown', () => { const P = phone(844, 390), v = () => P.ev('miniVW()'), a = v(); P.to(760, 390); near(v(), a); P.to(844, 390); near(v(), a); P.to(844, 334); near(v(), a);
  const Q = phone(760, 390), b = Q.ev('miniVW()'), c = Q.to(844, 390); assert.equal(c.b, true); assert.ok(Q.ev('miniVW()') > b); near(Q.ev('miniVW() * SC'), 844); Q.to(760, 390); near(Q.ev('miniVW() * SC'), 844); Q.ev('UI.pc = true; VW = 500; 0'); assert.equal(Q.ev('miniVW()'), 500); });
