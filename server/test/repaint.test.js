'use strict';
// The ground of rpg/index.html (drawChunks): a piece that is there but was painted before all its pictures had come is painted anew a little at a time beside it, and put in its place when it is done.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), vm = require('vm');
const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), cut = (a, b) => { const i = s.indexOf(a), j = s.indexOf(b, i); assert.ok(i > 0 && j > i, a); return s.slice(i, j); };
const world = () => { const W = { t: 0, steps: 0, most: 0, drawn: [], ready: false, made: 0 };
  const canvas = () => ({ width: 0, height: 0, id: ++W.made, getContext: () => ({ setTransform() {}, drawImage() {} }) });
  const box = vm.createContext({ Math, Infinity, Object, W, performance: { now: () => W.t }, document: { createElement: canvas }, camDt: 0.03, clock: 1, UI: { pc: 0 }, COVER: false, NQ: { k: 0 }, vkOk: c => c.vk, INSIDE: -1, chunkIn: -1, chunkK: 1, K: 1, CS: 256, PAD: 8, VW: 500, VH: 250, cam: { x: 0, y: 0 }, ARR: 0, BMR: 0, AHEAD: 0, BMWAIT: 0, MAP: { blds: [] }, CHUNKS: new Map(), CWAIT: new Map(), GPUC: {}, WORLD: {},
    g: { setTransform() {}, drawImage(c) { W.drawn.push(c); if (!(c.width > 0)) W.gone = 1; } }, wBlksIn: () => W.ready, chunkArt: () => W.ready, nbrSet() {}, MEMT: 0 });
  vm.runInContext(`function* chunkGen(i, j, c) { const ok = W.ready, seq = ARR + BMR; c.nb = !ok; c.gd = ok; for (let n = 0; n < 20; n++) { W.t += 2; W.steps++; yield; } c.ok = ok; c.at = clock; c.seq = seq; c.whole = 1; }
${cut('function buildChunk(', '// a look-ahead chunk')}${cut('let CJOB = null', '// moving water and lava.')}${cut('let chunkF = 0', 'const TILES = {}')}
globalThis.frame = () => { W.drawn = []; const n = W.steps; drawChunks(0, 0); W.most = Math.max(W.most, W.steps - n); clock += 0.03; }; globalThis.job = () => RJOB; globalThis.all = chAll; globalThis.gkp = GKP;`, box); return { W, box }; };

test('a piece is painted anew a little at a time, and what is on the screen is never empty or half painted', () => {
  const { W, box } = world(); for (let i = 0; i < 400; i++) box.frame(); const n = [...box.CHUNKS.values()].filter(c => !c.ok).length; assert.ok(n >= 6); const seen = W.drawn.length; assert.ok(seen >= 2);
  W.ready = true; box.ARR++; W.most = 0; for (let i = 0; i < 900 && [...box.CHUNKS.values()].some(c => !c.ok); i++) { box.frame(); assert.equal(W.drawn.length, seen); assert.ok(!W.gone, 'a piece let go was drawn'); for (const c of box.CHUNKS.values()) assert.ok(c.whole); }
  assert.ok([...box.CHUNKS.values()].every(c => c.ok)); assert.ok(W.most <= 23, 'steps in one frame: ' + W.most); W.ready = false; for (const c of box.CHUNKS.values()) { c.ok = false; c.nb = false; } W.ready = true; box.ARR++; W.most = 0; for (let i = 0; i < 900 && [...box.CHUNKS.values()].some(c => !c.ok); i++) box.frame(); assert.ok([...box.CHUNKS.values()].every(c => c.ok)); assert.ok(W.most <= 4, 'steps in one frame: ' + W.most);
});

test('what is on the screen without its ground is painted before the ring round it', () => {
  const { W, box } = world(); for (let i = 0; i < 60; i++) box.frame(); W.ready = true; box.ARR++; box.frame(); box.frame(); const ok = [...box.CHUNKS].filter(([, c]) => c.ok).map(([k]) => k).sort(); assert.deepEqual(ok, ['0,0', '1,0']);
});

test('a hole in the ground on the screen goes before a repaint already begun', () => {
  const { W, box } = world(); W.ready = true; for (let i = 0; i < 400; i++) box.frame(); const [k, c] = [...box.CHUNKS].find(([k]) => k === '0,0'), o = box.CHUNKS.get('-1,-1'); o.ok = false; o.at = -9; box.ARR++; box.frame(); const J = box.job(); assert.equal(J.k, '-1,-1'); c.ok = false; c.nb = true; c.at = -9; box.frame(); const N = box.job();
  assert.ok(!N && !box.CHUNKS.get('0,0').nb || N.k === '0,0'); assert.equal(J.c.cv.width, 0); for (let i = 0; i < 200; i++) box.frame(); assert.ok(box.CHUNKS.get('-1,-1').ok && box.CHUNKS.get('0,0').ok);
});

test('a job begun is dropped with everything else, and its canvas is given back', () => {
  const { W, box } = world(); for (let i = 0; i < 60; i++) box.frame(); for (const c of box.CHUNKS.values()) c.nb = false; W.ready = true; box.ARR++; box.frame(); const c = box.job().c; assert.ok(c.cv.width > 0); box.all(); assert.equal(box.job(), null); assert.equal(c.cv.width, 0);
});

test('another picture quality: behind a whole picture of the ground the pieces take their time, behind one with holes they do not', () => {
  const run = hole => { const { W, box } = world(); W.ready = true; for (let i = 0; i < 400; i++) box.frame(); if (hole) hole(box); box.K = 1.25; let n = 0; do { box.frame(); n++; } while (n < 200 && ['0,0', '1,0', '2,0', '0,1', '1,1', '2,1'].some(k => !box.CHUNKS.has(k))); return [n, !!box.gkp.ok]; };
  const [whole, a] = run(), [gone, b] = run(x => x.CHUNKS.delete('1,0')), [bare, c] = run(x => { x.CHUNKS.get('0,0').gd = false; }); assert.ok(a && whole > 10, 'whole: ' + whole); assert.ok(!b && gone <= 4, 'a piece missing: ' + gone); assert.ok(!c && bare <= 4, 'a piece without its ground: ' + bare);
});

test('behind the loading picture nobody sees a frame: what its art has come for is painted whole at once, and what the screen shows whole already is left for later', () => {
  const { W, box } = world(); for (let i = 0; i < 60; i++) box.frame(); box.NQ.k = 1; const V = ['0,0', '1,0'].map(k => box.CHUNKS.get(k)); assert.ok(V.every(c => c && !c.ok)); V[1].vk = true; const at = V[1].at; W.ready = true; box.ARR++; for (let i = 0; i < 3; i++) box.frame();
  assert.ok(V[0].ok); assert.ok(!V[1].ok); assert.equal(V[1].at, at); box.NQ.k = 0; for (let i = 0; i < 300; i++) box.frame(); assert.ok(['0,0', '1,0'].every(k => box.CHUNKS.get(k).ok)); });

test('a repaint that comes out without its floors does not take the place of a piece that has them', () => {
  const { W, box } = world(); W.ready = true; for (let i = 0; i < 400; i++) box.frame(); const good = box.CHUNKS.get('0,0'); assert.ok(good.gd); W.ready = false; good.ok = false; good.at = -99;
  let c = null; for (let i = 0; i < 40 && !c; i++) { box.frame(); const J = box.job(); if (J && J.k === '0,0') c = J.c; } assert.ok(c, 'it was painted anew'); for (let i = 0; i < 60; i++) box.frame();
  assert.equal(box.CHUNKS.get('0,0'), good, 'the good one stays'); assert.equal(c.cv.width, 0, 'the other is given back'); W.ready = true; box.ARR++; for (let i = 0; i < 200; i++) box.frame(); assert.ok(box.CHUNKS.get('0,0').ok, 'and it is whole once everything is here'); });
