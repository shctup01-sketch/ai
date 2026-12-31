'use strict';
// On a slow line the ground of the place the hero stands in comes first: what the place left behind asked for is called off, and behind a cover each kind waits for the kinds before it
const test = require('node:test'), assert = require('node:assert');
const { page } = require('./page');
// a line that hands out nothing until it is told to
function line() { const p = page(), { X, ev } = p, open = new Map(), T = []; X.AbortController = AbortController; X.setTimeout = (f, ms) => { T.push([f, ms]); return T.length; }; X.clearTimeout = () => {};
  X.fetch = (u, o) => new Promise((ok, no) => { const k = u.split('?')[0]; open.set(k, n => { open.delete(k); ok({ ok: true, blob: async () => ({ size: n }) }); }); if (o && o.signal) { const cut = () => { open.delete(k); no(Object.assign(new Error('cut'), { name: 'AbortError' })); }; if (o.signal.aborted) cut(); else o.signal.addEventListener('abort', cut); } });
  ev("PAK = { p: {}, z: {}, d: {}, f: {} }; NQ.k = 0; NQ.g.length = 0; NQ.f.clear(); NQ.q.clear(); NQ.w.clear(); NQ.r.fill(0); NQ.hi = NQ.lo = NQ.t = NQ.bb = NQ.bt = NQ.t0 = NQ.gt = 0; COVER = 1; $('load').style.display = 'none'; 0");
  const rest = async () => { for (let i = 0; i < 12; i++) await null; await new Promise(r => setImmediate(r)); }, timers = async () => { for (const [f] of T.splice(0)) f(); await rest(); };
  const ask = (k, c = 'hi') => ev(`packGet(${JSON.stringify(k)}, '${c}', ${JSON.stringify(k)}).catch(() => {}); 0`); return { ...p, open, ask, rest, timers, names: () => [...open.keys()].sort() }; }

test('behind a cover: the ground, then what stands on it, then the monsters; effects only when the cover has risen', async () => { const L = line(); for (const k of ['world/f_green.webp', 'world/p5.webp', 'mobs/wolf/0s.webp', 'fx/grace.webp']) L.ask(k); await L.rest();
  assert.deepEqual(L.names(), ['world/f_green.webp']); L.open.get('world/f_green.webp')(9e4); await L.rest(); await L.timers(); assert.deepEqual(L.names(), ['world/p5.webp']); L.open.get('world/p5.webp')(9e4); await L.rest(); await L.timers(); assert.deepEqual(L.names(), ['mobs/wolf/0s.webp']);
  L.open.get('mobs/wolf/0s.webp')(100); await L.rest(); await L.timers(); assert.deepEqual(L.names(), []); L.ev('COVER = 0; nqGate(); 0'); await L.rest(); assert.deepEqual(L.names(), ['fx/grace.webp']); L.open.get('fx/grace.webp')(1); await L.rest(); assert.equal(L.ev('NQ.hi + NQ.g.length + NQ.q.size + NQ.f.size + NQ.r.reduce((a, b) => a + b)'), 0); });

test('without a cover, or on a quick line, nothing waits', async () => { const L = line(); L.ev('COVER = 0'); for (const k of ['world/f_a.webp', 'world/p5.webp', 'mobs/wolf/0s.webp', 'fx/grace.webp']) L.ask(k); await L.rest(); assert.equal(L.open.size, 4);
  const Q = line(); Q.ev('NQ.bb = 4e6; NQ.bt = 1000; 0'); for (const k of ['world/f_a.webp', 'mobs/wolf/0s.webp', 'fx/grace.webp']) Q.ask(k); await Q.rest(); assert.equal(Q.open.size, 3); });

test('asked for twice while on its way, a file comes once', async () => { const L = line(); let n = 0; const f = L.X.fetch; L.X.fetch = (u, o) => { n++; return f(u, o); }; L.ask('world/q_island_pave_00_1.webp'); L.ask('world/q_island_pave_00_1.webp'); await L.rest(); assert.equal(n, 1); });

test('a jump: what only the old place needs is called off, what the new one needs too stays, a song goes back into the line', async () => { const L = line(); L.ev('COVER = 0'); for (const k of ['world/f_green.webp', 'world/f_sand.webp', 'world/q_island_road_01.webp', 'mobs/wolf/0s.webp', 'chars/mage_m/b.pak']) L.ask(k); L.ask('snd/bgm/battle.mp3', 'lo'); await L.rest(); assert.equal(L.open.size, 6);
  L.ev("nqLeave(new Set(['world/f_green.webp'])); 0"); await L.rest(); assert.deepEqual(L.names(), ['chars/mage_m/b.pak', 'world/f_green.webp']); assert.equal(L.ev("NQ.w.has('snd/bgm/battle.mp3')"), true); assert.equal(L.ev('NQ.hi'), 2); assert.equal(L.ev('NQ.lo'), 0);
  L.ask('mobs/wolf/0s.webp'); await L.rest(); assert.ok(L.names().includes('mobs/wolf/0s.webp'), 'whoever needs it again asks again'); });

test('a block of ground whose files were called off is forgotten, so that it is asked for again', () => { const { ev } = page(); assert.deepEqual([...ev("(() => { WBLK.clear(); WBLK.set('3,-2', { st: 0 }); WBLK.set('4,-2', { st: 1 }); nqCut('world/b_3_-2.pak'); nqCut('world/b_4_-2.pak'); const r = [...WBLK.keys()]; WBLK.clear(); return r; })()")], ['4,-2']); });

test('ground counts as standing when its floors are laid; its plain colour alone does not', () => { const { ev } = page(); assert.deepEqual([...ev("(() => { cam.x = cam.y = 0; const i = Math.floor((cam.x + VW) * K / CS), j = Math.floor((cam.y + VH) * K / CS); CHUNKS.clear(); for (let a = 0; a <= i; a++) for (let b = 0; b <= j; b++) CHUNKS.set(a + ',' + b, { nb: false, gd: a > 0, ok: false }); const [n, gr] = viewNow(); CHUNKS.clear(); return [n > 0, gr === n - (j + 1)]; })()")], [true, true]); });
