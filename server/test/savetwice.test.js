'use strict';
// What a page used up or spent is taken off once, whatever way its saves and its operations pass each other on the road. The real page (rpg/index.html) against the real server, over a line that is slow,
// changes the order of things and loses some of them. 65 루엔 spent used to be 130 when the save came late, and arrows went that no one had shot
const test = require('node:test'), assert = require('node:assert'), { Readable } = require('stream');
const { page } = require('./page'), { Db } = require('../src/db'), { Api } = require('../src/api'), { seeded } = require('./helpers'), E = require('../src/econ');

const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' }); api.bucket = () => true;
const ask = (m, url, body, tok) => new Promise(ok => { const q = Readable.from(body ? [Buffer.from(typeof body === 'string' ? body : JSON.stringify(body))] : []); q.method = m; q.url = url; q.headers = Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}); q.socket = {};
  let s = 0; const r = { headersSent: false, setHeader() { }, writeHead(c) { s = c; return r; }, write() { }, on() { }, once() { }, end(b) { ok({ s, j: b ? JSON.parse(String(b)) : null }); } }; if (!api.handle(q, r)) ok({ s: 404, j: null }); });
let H = null; const hero = async () => { if (H) return H; const tok = (await ask('POST', '/api/register', { id: 'saver1', pw: 'abc123' })).j.tok, c = (await ask('POST', '/api/char', { srv: 'draen', ch: 'archer_m', nm: '궁수' }, tok)).j; return H = { tok, cid: c.cid, data: c.data }; };
const P = page({ search: '?server=http://x' }), { X, ev } = P, W = { t: 0, q: [], n: 0 };
ev('wUpd = () => { }; baseLearn = () => { };');
const at = (ms, f) => { const e = { t: W.t + Math.max(0, ms || 0), n: ++W.n, f }; W.q.push(e); return e; };
X.setTimeout = (f, ms) => at(ms, f).n; X.clearTimeout = n => { W.q = W.q.filter(e => e.n !== n); }; X.performance = { now: () => W.t }; const calm = () => new Promise(r => setImmediate(() => setImmediate(r)));
/* the clock stands still until everything set off by the last event has come to rest: also what the server is doing (W.busy) */
const run = async until => { for (;;) { await calm(); while (W.busy) await calm(); W.q.sort((a, b) => a.t - b.t || a.n - b.n); if (!W.q.length || W.q[0].t > until) break; const e = W.q.shift(); W.t = Math.max(W.t, e.t); e.f(); } W.t = Math.max(W.t, until); };
const cnt = (d, id) => (d.bag || []).filter(b => b && b.id === id).reduce((s, b) => s + (b.n || 1), 0);

// line: { put(), op(): how long one takes to arrive; back(): the answer; lose: how often a request, and how often an answer, is lost }
async function start(line) {
  const h = await hero(), d = JSON.parse(h.data); Object.assign(d, { gold: 100000, pot: 500, bag: [{ id: 'arw', n: 2000 }, { id: 'bw_hunter', en: 1 }], eq: { wpn: { id: 'bw_app', en: 0 } }, lv: 30, _sv: { gs: 5 } }); db.saveChar('saver1', h.cid, d);
  W.t = 0; W.q = []; W.busy = 0; X.localStorage.setItem('draen-dirty@x', '{}'); X.__d = JSON.stringify(Object.assign({}, d, { cid: h.cid, ch: 'archer_m', gs: 5 })); X.__call = (m, p, body) => new Promise(ok => { const w = m === 'PUT' ? line.put() : line.op(), R = line.R || (() => 1), gone = R() < (line.lose || 0), mute = R() < (line.lose || 0);
    if (gone) return at(w + 400, () => ok({ s: 0, j: { err: 'net' } })); at(w, async () => { W.busy++; const r = await ask(m, '/api' + p, body, h.tok); W.busy--; at(line.back(), () => ok(mute ? { s: 0, j: { err: 'net' } } : r)); }); });
  ev(`(() => { WOK = 0; for (const k in S) delete S[k]; Object.assign(S, JSON.parse(__d)); Object.assign(SV, { q: Promise.resolve(), n: 0, kq: [], kr: [], kT: 0, b: [], lost: null }); Object.assign(SVQ, { q: 0, t: -1e9, j: '', c: '', la: 0 });
    Object.assign(ONL, { sid: 'pageaaaaaa', from: '', rq: 1, gone: 0, tm: 0, pf: 0, up: -1e9, upC: '', lostT: 0, call: __call, tok: () => 'x' }); })()`);
  return { ev, stored: () => JSON.parse(db.char(h.cid).data), S: () => JSON.parse(ev('JSON.stringify(S)')), shoot: () => ev(`(() => { const b = S.bag.find(b => b.id === 'arw'); if (!b) return; b.n--; save(); })()`), loose: () => ev(`take('arw', 1)`), /* an arrow as the bow sends it off: no save is asked for it */ drink: () => ev('S.pot--; save()'), buy: (id, n) => ev(`svOp('buy', { id: '${id}', n: ${n || 1}, pr: IT['${id}'].pr })`),
    swap: () => ev(`(() => { const i = S.bag.findIndex(b => IT[b.id].k === 'wpn'); if (i < 0) return; const w = S.eq.wpn; S.eq.wpn = S.bag[i]; S.bag[i] = w; save(); })()`), hide: () => ev('svGone()') }; }

test('a save that comes after the purchase made meanwhile takes nothing off a second time', async () => {
  for (const slow of [1500, 4000, 9000]) { const G = await start({ put: () => slow, op: () => 40, back: () => 40 }), pr = E.IT.arw.pr;
    G.shoot(); await run(5000); G.shoot(); G.buy('arw'); await run(5600); G.shoot(); await run(60000); const s = G.stored(), p = G.S(); assert.equal(s.gold, 100000 - pr, slow + ' ms'); assert.equal(p.gold, s.gold); assert.equal(cnt(s, 'arw'), 2100 - 3); assert.equal(cnt(p, 'arw'), 2100 - 3); } });

test('nor does an operation that is overtaken by a save sent as the page is hidden', async () => {
  const G = await start({ put: () => 20, op: () => 1500, back: () => 40 }); for (let i = 0; i < 5; i++) G.shoot(); G.buy('arw'); await run(300); for (let i = 0; i < 5; i++) { G.shoot(); G.drink(); } G.hide(); await run(60000); const s = G.stored();
  assert.equal(cnt(s, 'arw'), 2090); assert.equal(s.pot, 495); assert.equal(s.gold, 100000 - E.IT.arw.pr); assert.equal(cnt(G.S(), 'arw'), 2090); });

test('an arrow alone asks for no save: a page hidden while a kill is on its way still sends what it holds now, not what it wrote before', async () => {
  for (const [put, op] of [[20, 1500], [1500, 40], [900, 900], [20, 20]]) { const G = await start({ put: () => put, op: () => op, back: () => 300 }); G.drink(); await run(1000);
    for (let i = 0; i < 12; i++) { G.loose(); G.loose(); G.buy('arw'); G.loose(); await run(W.t + 60); G.hide(); await run(W.t + 700); G.loose(); await run(W.t + 2200); }
    await run(W.t + 60000); const s = G.stored(), p = G.S(), n = (100000 - s.gold) / E.IT.arw.pr; assert.equal(n, 12, `${put} ${op}`); assert.deepEqual([cnt(s, 'arw'), cnt(p, 'arw'), s.pot], [2000 + 1200 - 48, 2000 + 1200 - 48, 499], `${put} ${op}`); } });

test('a page hidden with nothing new sends nothing, and one hidden after an arrow sends it once', async () => {
  const G = await start({ put: () => 40, op: () => 40, back: () => 40 }); let n = 0; X.__n = () => { n++; }; G.ev('ONL.call = (...a) => { __n(); return __call(...a); }'); G.drink(); await run(20000); n = 0;
  for (let i = 0; i < 5; i++) { G.hide(); await run(W.t + 9000); } assert.equal(n, 0); G.loose(); G.hide(); await run(W.t + 20000); assert.equal(n, 1); assert.equal(cnt(G.stored(), 'arw'), 1999); });

test('by chance, over a bad line: 루엔 to the coin, never an arrow or a potion less than was used, gear once', async () => {
  let more = 0, all = 0, bought = 0; for (let k = 1; k <= 250; k++) { const R = seeded(k), way = [40, 300, 1500, 5000][k % 4], G = await start({ R, lose: k % 3 ? 0 : 0.15, put: () => 10 + R() * way, op: () => 10 + R() * (k % 5 ? 400 : way), back: () => 10 + R() * 200 }); let shot = 0, drunk = 0;
    for (let i = 0; i < 60; i++) { const a = R(); if (a < 0.5) { (k % 2 ? G.loose : G.shoot)(); shot++; } else if (a < 0.62) { G.drink(); drunk++; } else if (a < 0.8) G.buy(R() < 0.5 ? 'arw' : 'arw'); else if (a < 0.9) G.swap(); else if (a < 0.94) G.hide(); await run(W.t + R() * R() * 3000); }
    for (let i = 0; i < 6; i++) { await run(W.t + 40000); G.ev('S.la2 = ' + i + '; save()'); } const s = G.stored(), p = G.S(), n = (100000 - s.gold) / E.IT.arw.pr, want = 2000 + 100 * n - shot; bought += n; all += shot + drunk;
    assert.ok(Number.isInteger(n) && n <= 60, `${k}: 루엔 ${s.gold}`); assert.ok(cnt(s, 'arw') >= want, `${k}: ${want - cnt(s, 'arw')} arrows lost`); assert.ok(s.pot >= 500 - drunk, `${k}: ${500 - drunk - s.pot} potions lost`); more += cnt(s, 'arw') - want + s.pot - 500 + drunk;
    assert.deepEqual([p.gold, p.pot, cnt(p, 'arw')], [s.gold, s.pot, cnt(s, 'arw')], k + ': the page and the server agree'); assert.deepEqual([s.eq.wpn.id, ...s.bag.map(b => b.id)].sort(), ['arw', 'bw_app', 'bw_hunter'], k + ': gear'); }
  assert.ok(bought > 1000); if (process.env.SAY) console.log({ more, all, bought }); assert.ok(more / all < 0.03, `given back ${more} of ${all}`); });
