'use strict';
// The file of rules for a land that is open (region.js) and the land itself: asked for again when a request fails, and the game does not go on without them. And what the page works out of the land's creatures is what the server says
process.env.WORLD_OPEN = 'crypt5'; delete process.env.WORLD_SHUT;
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), { page } = require('./page'), { GD } = require('../src/econ'), { REGION } = require('../src/region');
const TOP = path.join(__dirname, '../../');

const H = fs.readFileSync(path.join(TOP, 'rpg/index.html'), 'utf8').replace(/\r\n/g, '\n'), cut = (a, b) => { const i = H.indexOf(a); assert.ok(i > 0, a); return H.slice(i, H.indexOf(b, i) + b.length); };
const start = (fails, land) => new Function('fails', 'land', `const asked = [], REGS = [], window = {}, PAKP = Promise.resolve(), AV = f => f, setTimeout = f => queueMicrotask(f), getJ = () => land ? Promise.resolve({ v: 1 }) : Promise.reject(new Error('no land'));
  const document = { createElement: () => ({ remove() {} }), head: { appendChild(e) { asked.push(e.src); queueMicrotask(() => { if (asked.length <= fails) e.onerror(); else { window.REGION = {}; e.onload(); } }); } } };
  ${cut('const loadScript = ', '\n')}${cut('async function regLoad(w)', ']); }')}
  return regLoad({ add: { crypt5: 1 } }).then(() => [asked.length, REGS.map(r => r[0]).join()], () => [asked.length, 'stopped']);`)(fails, land);
test('asked for again until it comes; if it never does, the start is given up', async () => {
  assert.deepEqual([...await start(0, 1)], [1, 'crypt5']); for (const n of [1, 2, 3]) assert.deepEqual([...await start(n, 1)], [n + 1, 'crypt5']); const r = await start(99, 1); assert.ok(r[0] > 5); assert.equal(r[1], 'stopped'); assert.equal((await start(0, 0))[1], 'stopped'); });
test('nothing swallows it on the way: only world.json itself may be missing', () => { const h = fs.readFileSync(path.join(TOP, 'rpg/index.html'), 'utf8'), l = h.split(/\r?\n/).find(q => q.includes("const wj = getJ('world/world.json')")); assert.ok(l); const at = l.indexOf('regLoad('); assert.ok(at > 0); assert.ok(!l.slice(at, l.indexOf(', old =')).includes('.catch(')); });
test('the page takes the same resistance for each creature of the land as the server', () => { const { ev } = page(), R = JSON.parse(fs.readFileSync(path.join(TOP, 'rpg/world/crypt5.json'), 'utf8'));
  const mt = JSON.parse(ev('JSON.stringify(MT)')); REGION.rules(R, mt, { z: {} }, {}, null); let n = 0; for (const k in R.mt) { const p = JSON.parse(ev(`(() => { MT[${JSON.stringify(k)}] = ${JSON.stringify(mt[k])}; return JSON.stringify(mobMag({ type: ${JSON.stringify(k)} }).mr); })()`)); assert.equal(p, GD.MT[k].mr, k); n++; } assert.ok(n >= 9); });
test('every script of the page is among those published without their notes', () => { const p = fs.readFileSync(path.join(TOP, 'tools/build/rpgpack.py'), 'utf8'), h = fs.readFileSync(path.join(TOP, 'rpg/index.html'), 'utf8'); for (const f of ['region.js', ...[...h.matchAll(/<script src="([\w/]+\.js)/g)].map(m => m[1]).filter(f => !/min|lib/.test(f))]) assert.ok(p.includes(`'${f}'`), f); });
