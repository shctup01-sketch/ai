'use strict';
// rpg/index.html on a phone with little memory (MEMT 1 and 2): my own hero is kept packed, a strip for each direction, and only the strips he is likely to show next are unpacked (myStrips); the character window stands before a photograph of the yard.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); assert.ok(i > 0 && j > i, a); return s.slice(i, j); }, line = a => cut(a, '\n');
const KA = { idle: { r: 0 }, walk: { r: 1 }, atk: { r: 2 }, hit: { r: 3 }, die: { r: 4 }, skill: { r: 5 } };
const world = (MEMT = 1, pc = 0) => { const W = { run: [], comp: 0, open: 0 };
  const box = vm.createContext({ Math, Promise, Set, Array, W, UI: { pc }, MEMT, clock: 10, KA, P: { dir: 0 }, IMG: {}, AHEAD: 0, LK: 'k', compWorker: () => 1, heroComp() { W.comp++; }, setTimeout,
    createImageBitmap: b => new Promise(ok => W.run.push(() => { W.open++; ok({ width: 100, height: 10, close() { this.width = 0; W.open--; } }); })) });
  vm.runInContext(`const LSH = { px: 0, fl: 0, sc: 1 }; ${line('const livPk =')}\n${cut('function livPack(', 'const livOpen =')}${line('const livOpen =')}\n${cut('function livSee(', '/* in a safe place')}${cut('const myPk =', 'function myStrips(')}${line('function myStrips(')}\n${cut("  for (const a of ['idle', 'walk', 'atk'", '  for (let r = 0; r < 12; r++) { const im')}${line('  for (let r = 0; r < 12; r++) { const im')}
globalThis.pack = livPack; globalThis.see = livSee; globalThis.tick = myStrips; globalThis.pk = myPk; globalThis.now = myNow; globalThis.MYO = MYO; globalThis.LSS = LSS;`, box);
  for (let r = 0; r < 6; r++) box.IMG['h_' + r] = box.pack([0, 1, 2, 3, 4, 5, 6, 7].map(() => ({ size: 10 })), []);
  W.go = async () => { for (let i = 0; i < 3; i++) { const L = W.run; W.run = []; L.forEach(f => f()); await new Promise(r => setImmediate(r)); } }; W.up = r => box.IMG['h_' + r].sp.map((b, d) => b ? d : -1).filter(d => d >= 0); return { W, box }; };

test('only a phone with little memory keeps its own hero packed', () => { assert.equal(world(0).box.pk(), 0); assert.equal(world(1).box.pk(), 1); assert.equal(world(2).box.pk(), 1); assert.equal(world(1, 1).box.pk(), 0); });

test('standing about: how he stands and walks, every way (MEMT 1), or this way and the two beside it (MEMT 2); in a fight his blow, his spell and being struck as well', async () => {
  for (const [t, L] of [[2, [0, 1, 7]], [1, [0, 1, 2, 3, 4, 5, 6, 7]]]) { const { W, box } = world(t); box.tick(); await W.go(); assert.deepEqual([W.up(0), W.up(1), W.up(2), W.up(5)], [L, L, [], []]); }
  const { W, box } = world();
  box.P.auto = true; box.tick(); await W.go(); assert.deepEqual([W.up(2), W.up(3), W.up(5), W.up(4)], [[0, 1, 7], [0], [0], []]); });

test('what he has turned away from is let go after two seconds, what he looks at never', async () => {
  const { W, box } = world(2); box.tick(); await W.go(); box.P.dir = 4; for (let i = 0; i < 8; i++) { box.clock += 0.6; box.tick(); await W.go(); } assert.deepEqual([W.up(0), W.up(1)], [[3, 4, 5], [3, 4, 5]]); assert.equal(W.open, 6); });

test('there is always a picture: the last one until the new strip is unpacked, and without a last one the nearest way he stands', async () => {
  const { W, box } = world(2); box.tick(); await W.go(); const I = box.IMG, a = box.see(box.P, I.h_0, 0, 2, 1); assert.equal(a[3], I.h_0.sp[0]); const b = box.see(box.P, I.h_2, 3, 1, 1); assert.equal(b[3], I.h_0.sp[0], 'the last one'); assert.ok(b[3].width);
  box.P.lp = null; const c = box.see(box.P, I.h_2, 2, 1, 1); assert.ok(c && c[3].width && c[0] === I.h_0 && c[1] === 1); await W.go(); const d = box.see(box.P, I.h_2, 2, 1, 1); assert.equal(d[3], I.h_2.sp[2]); });

test('coming in, all eight ways of standing and walking are there at once', () => { const { box } = world(); assert.equal(box.now(0, KA)().length, 8); assert.equal(box.now(1, KA)().length, 8); assert.deepEqual([...box.now(2, KA)()], [0, 1, 7]); });

test('a worker that failed: the sheets are made once more, whole', () => { const { W, box } = world(); box.IMG.h_2.bad = 1; box.tick(); assert.equal(W.comp, 1); assert.equal(box.MYO.bad, 1); box.clock += 1; box.tick(); assert.equal(W.comp, 1, 'once'); });

test('an iPhone does not tell its memory: those with 4 GB and less are known by the length of the screen', () => {
  const low = (w, h, ua = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)') => { const box = vm.createContext({ Math, navigator: { userAgent: ua }, screen: { width: w, height: h } }); vm.runInContext(`${line('const iosLow =')}\nglobalThis.o = iosLow();`, box); return box.o; };
  for (const [w, h] of [[375, 667], [414, 736], [375, 812], [414, 896], [390, 844], [844, 390]]) assert.equal(low(w, h), true, w + 'x' + h); for (const [w, h] of [[393, 852], [402, 874], [428, 926], [430, 932], [440, 956]]) assert.equal(low(w, h), false, w + 'x' + h);
  assert.equal(low(390, 844, 'Mozilla/5.0 (Linux; Android 14; SM-A155N)'), false); });

test('into the game from the character screen: the 3D yard is put away before the page is loaded anew, and a yard that cannot be put away holds nobody up', () => {
  assert.match(line("  g3Say(); GSTG.sel.go = performance.now()"), /g3Away\(\); location\.reload\(\)/);
  const go = api => { const box = vm.createContext({ G3: { st: 2, api } }); vm.runInContext(`${line('function g3Away(')}\ng3Away(); g3Away();`, box); return box.G3; };
  let n = 0; const g = go({ dispose() { n++; } }); assert.equal(n, 1); assert.deepEqual([g.api, g.st, g.off], [null, -1, 1]); assert.equal(go({ dispose() { throw new Error('x'); } }).api, null); assert.equal(go(null).api, null);
  assert.match(fs.readFileSync(path.join(__dirname, '../../rpg/sel3d/scene.js'), 'utf8'), /api\.dispose = .*R\.dispose\(\);.*R\.forceContextLoss\(\); R\.domElement\.width = R\.domElement\.height = 0/); });

test('the character window: a small phone never asks for the 3D yard, not even ahead of time; the others do', () => {
  const go = MEMT => { const W = { none: 0, got: 0 }, box = vm.createContext({ W, MEMT, G3: { st: 0 }, V: 1, URLSearchParams, location: { search: '' }, navigator: {}, Promise, g3None(e, off) { W.none++; box.G3.st = -1; box.G3.off = off; }, g3Can() { W.got++; return false; }, fetch: () => { W.got++; return new Promise(() => {}); } });
    vm.runInContext(`${line('const G3W =')}\n${line('function g3Warm(')}\n${cut('function g3Load(', '/* the yard')}\ng3Warm(); globalThis.ahead = W.got; W.got = 0; g3Load();`, box); return [box.ahead, W.got, W.none, box.G3.why || '', box.G3.off]; };
  assert.deepEqual(go(0), [3, 1, 1, '', undefined]); for (const m of [1, 2]) assert.deepEqual(go(m), [0, 0, 1, '작은 기기', 1]); });

test('the photographed yard lies so that its dais is under the figure, covers the whole window, and without its picture the painted hall is there', () => {
  const go = (W, H, l, w, t0, h0) => { const st = {}, gs = { id: 'gSel', insertBefore() {}, getBoundingClientRect: () => ({ left: 0, top: 0, width: W, height: H }) };
    const box = vm.createContext({ Math, gOk: i => i.ok, AV: a => a, Image: function () { this.ok = 1; }, document: { createElement: () => ({ style: st }) }, S: { el: { closest: () => gs, getBoundingClientRect: () => ({ left: l, top: t0, width: w, height: h0 }) } } }); vm.runInContext(`${cut('const YARD =', 'function gStageDraw(')}globalThis.y = gYard(S); globalThis.Y = YARD;`, box); box.css = st.cssText; return box; };
  for (const a of [[844, 390, 210, 420, 40, 260], [1024, 768, 260, 520, 60, 560], [667, 375, 180, 300, 40, 250], [1000, 390, 100, 420, 40, 260]]) { const b = go(...a), [x, y, w, h] = b.css.match(/-?[\d.]+(?=px)/g).map(Number);
    assert.ok(x <= 0.01 && y <= 0.01 && x + w >= a[0] - 0.01 && y + h >= a[1] - 0.01, a + ' ' + b.css); assert.ok(Math.abs(x + w / 2 - a[2] - a[3] / 2) < 0.01); assert.ok(Math.abs(y + h * 0.6725 - a[4] - b.y[0]) < 0.01); }
  const b = go(844, 390, 210, 420, 40, 260); b.Y.im.ok = 0; assert.equal(vm.runInContext('gYard(S)', b), 0); b.Y.bad = 1; assert.equal(vm.runInContext('gYard(S)', b), null); });
