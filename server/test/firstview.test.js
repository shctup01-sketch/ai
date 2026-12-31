'use strict';
// What the screen shows comes down first: the small map and the pieces of ground beside the view wait their turn while the loading picture is up
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), SRC = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8');

test('the small map asks behind the screen, and leaves the line as it was', () => { const { ev } = page();
  assert.deepEqual([...ev("(() => { const seen = []; AHEAD = 0; MM.job = { n: 0, next() { seen.push(AHEAD); return { done: ++this.n > 2 }; } }; mmRun(Infinity); return [...seen, AHEAD, MM.job === null]; })()")], [1, 1, 1, 0, true]);
  assert.equal(ev("(() => { MM.job = { next() { throw 1; } }; try { mmRun(3); } catch (e) {} MM.job = null; return AHEAD; })()"), 0, 'also when it breaks off'); });

test('a picture that waits its turn does not slip in behind the loading picture, however long that takes; the screen can still call it', async t => { const { X, ev } = page(), late = []; X.setTimeout = (f, ms) => { late.push([f, ms]); return late.length; }; X.clearTimeout = () => {}; X.fetch = u => { X.__got.push(u); return new Promise(() => {}); };
  ev("globalThis.__got = []; PAK = { p: {}, z: {}, d: {}, f: {} };  NQ.hi = 5; NQ.lo = 0; NQ.w.clear(); $('load').style.display = ''; packLater('world/p1.webp', 'one'); packLater('world/p2.webp', 'two'); 0");
  const tick = ms => { const L = late.splice(0).filter(q => q[1] === ms); for (const [f] of L) f(); return L.length; };
  assert.equal(tick(20000), 2); for (let i = 0; i < 40; i++) assert.equal(tick(1000), 2); assert.equal(ev('__got.length'), 0);
  ev("hurry('world/p2.webp')"); assert.equal(ev('__got.join()'), 'two'); ev("$('load').style.display = 'none'"); tick(1000); assert.equal(ev('__got.join()'), 'two,one'); assert.equal(ev('NQ.w.size'), 0); });

test('the ground beside the view waits as well', () => { assert.ok(SRC.includes('AHEAD = view ? 0 : 1; buildChunk(i, j, c); AHEAD = 0;')); });
