'use strict';
// The five second film between the title and the sign-in panel (index.html filmGet, filmPlay): it may never stand between a player and the game.
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('fs'), path = require('path'), { page } = require('./page.js');
const R = path.join(__dirname, '../../rpg/'), kb = f => fs.statSync(R + f).size / 1024;

test('film: a touch goes on at once when there is no film to wait for', () => { const { ev } = page();
  for (const st of [0, 4]) { ev(`window.__n = 0; FILM.st = ${st}; FILM.end = null; filmPlay(() => __n++)`); assert.equal(ev('__n'), 1, 'state ' + st); assert.equal(!!ev('FILM.end'), false); } });

test('film: one that is still on its way is waited for once and shortly, and another touch goes on at once', () => { const { ev, X } = page(); let tick = null, now = 0; X.setInterval = f => { tick = f; return 1; }; X.performance = { now: () => now };
  const start = () => { now = 0; ev('window.__n = 0; FILM.st = 1; FILM.wt = 0; FILM.end = null; filmPlay(() => __n++)'); assert.equal(ev('__n'), 0); assert.equal(ev('typeof FILM.end'), 'function'); };
  start(); now = 1400; tick(); assert.equal(ev('__n'), 0); now = 1600; tick(); assert.equal(ev('__n'), 1, 'not longer than a moment and a half'); assert.equal(!!ev('FILM.end'), false);
  start(); ev('filmPlay(() => { __n += 100; })'); assert.equal(ev('__n'), 1, 'the second touch');
  start(); ev('FILM.st = 2'); tick(); assert.equal(ev('FILM.st'), 3, 'it came: it plays'); assert.equal(ev('__n'), 0); ev('FILM.end()'); assert.equal(ev('__n'), 1); });

test('film: one that nobody waited for is not fetched any further', () => { const { ev } = page();
  ev('window.__n = 0; FILM.st = 1; FILM.im = null; FILM.ac = { abort() { __n++; } }; filmDrop()'); assert.equal(ev('__n'), 1); assert.equal(ev('FILM.st'), 4); ev('filmDrop()'); assert.equal(ev('__n'), 1); });

test('film: it plays first, a second touch ends it, and what the touch was for is done exactly once', () => { const { ev } = page();
  ev('window.__n = 0; FILM.st = 2; filmPlay(() => __n++)'); assert.equal(ev('__n'), 0); assert.equal(ev('typeof FILM.end'), 'function');
  ev('window.__e = FILM.end; filmPlay(() => { __n += 100; })'); assert.equal(ev('__n'), 1); ev('__e()'); assert.equal(ev('__n'), 1); assert.equal(ev('FILM.end'), null); });

test('film: the pictures and the film are there and light enough for a phone', () => {
  assert.ok(kb('loading.webp') < 420, 'loading.webp'); assert.ok(kb('login.webp') < 420, 'login.webp'); assert.ok(kb('logo.webp') < 160, 'logo.webp'); assert.ok(kb('film.mp4') < 5200, 'film.mp4'); assert.ok(kb('film_m.mp4') < 2000, 'film_m.mp4');
  for (const f of ['film.mp4', 'film_m.mp4']) { const b = fs.readFileSync(R + f); assert.ok(b.indexOf('moov') > 0 && b.indexOf('moov') < b.indexOf('mdat'), f + ' starts before it is all here'); } });

test('film: what is fetched ahead for the character select is what its yard asks for', () => { const { ev, file } = page(); const L = JSON.parse(ev('JSON.stringify(G3W)')), src = file('sel3d/scene.js'); assert.ok(L.length > 20 && new Set(L).size === L.length);
  for (const f of L) { assert.ok(fs.existsSync(R + 'sel3d/' + f), f); assert.ok(src.includes(path.basename(f).replace(/\.\w+$/, '')), f + ' is not used any more'); } });
