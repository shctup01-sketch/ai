'use strict';
// 빛나는 픽시요정: bought, let out and called back by the server, her life counted by the server's clock only while she is out and the character is connected
const test = require('node:test'), { mock } = test, assert = require('node:assert'), http = require('http'), WebSocket = require('ws');
const E = require('../src/econ'), PX = require('../src/pixie'), { Db } = require('../src/db'), { Api } = require('../src/api'), { Live, VERSION } = require('../src/live');
const LIFE = PX.LIFE();

/* the server's clock stands still in these tests: only pass() moves her time on */
async function boot() { mock.timers.enable({ apis: ['Date'], now: Date.UTC(2026, 11, 30, 3) });
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db }), api = new Api({ cfg: {}, db, ipOf: () => '1.1.1.1', live });
  const wss = new WebSocket.Server({ noServer: true }), srv = http.createServer((q, r) => { if (!api.handle(q, r)) { r.writeHead(404); r.end(); } }); srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, ws => live.conn(ws, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const at = `127.0.0.1:${srv.address().port}`, call = async (tok, m, p, b) => { const r = await fetch(`http://${at}/api${p}`, { method: m, headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: b ? JSON.stringify(b) : undefined }); return r.json(); };
  const user = async (id, nm) => { const r = await db.register(id, 'abc123'), c = await call(r.tok, 'POST', '/char', { srv: 'draen', ch: 'knight_m', nm }); return { tok: r.tok, cid: c.cid, d: JSON.parse(c.data) }; };
  const join = (a, x = 0, z = 0) => new Promise((ok, no) => { const ws = new WebSocket(`ws://${at}/live`), box = []; ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no); ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: a.tok, cid: a.cid, x, z, ap: { lk: 'knight_m', ly: [], lv: 1, px: 1 } })));
    const c = { ws, box, send: o => ws.send(JSON.stringify(o)), wait: async (f, ms = 1500) => { const t = performance.now(); for (;;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; if (performance.now() - t > ms) return null; await new Promise(r => setTimeout(r, 15)); } } }; c.wait(m => m.t === 'ok').then(m => m ? ok(Object.assign(c, { id: m.id })) : no(new Error('join'))); });
  const op = (a, name, x) => call(a.tok, 'POST', '/op/' + a.cid, { op: name, a: x }), row = a => JSON.parse(db.char(a.cid).data), P = a => live.pxP(a.cid), pass = (a, ms) => { P(a).px.t -= ms; };
  return { db, live, api, call, user, join, op, row, P, pass, stop: () => { live.close(); wss.close(); srv.close(); srv.closeAllConnections(); db.close(); mock.timers.reset(); } };
}
const n = (d, id) => E.have(d, id), is = (a, b, why) => assert.equal(a, b, why);

test('the rules: price, life, what may change hands', () => {
  assert.ok(E.IT.pixie.life > 0 && E.IT.pixie.pr > 0 && E.SHOP_USE.includes('pixie') && !E.SHOP_USE.includes('pixie1')); assert.equal(E.IT.pixie1.sv, 0); assert.equal(E.IT.pixie1.pr, 0);
  assert.equal(E.IT.pixie.pr, 1000); assert.ok(E.IT.pixie.sv <= 60, 'every new hero is given one: not worth selling');
});

test('a new character has one, not yet let out; without the shop\'s money nothing more', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'); assert.equal(n(a.d, 'pixie'), 1); assert.equal(n(a.d, 'pixie1'), 0); assert.ok(!a.d.pixie);
    for (const ch of ['archer_f', 'mage_m', 'druid_f']) assert.equal(E.have(E.fresh({}, ch), 'pixie'), 1, ch); } finally { B.stop(); } });

test('let out, called back: E and life are the server\'s; the last one keeps its place, a new one is begun only when there is none; lives never mix', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'); assert.equal((await B.op(a, 'pixie', { on: 1 })).err, 'net', 'only while in the world'); const c = await B.join(a);
    let r = await B.op(a, 'pixie', { on: 1 }); assert.deepEqual(r.r, { on: 1, l: LIFE }); assert.equal(n(r.g, 'pixie'), 0); assert.equal(n(r.g, 'pixie1'), 1); assert.equal(r.g.pixie.on, 1); assert.equal(B.P(a).ap.px, 1);
    { const d = B.row(a); d.gold = 3000; B.db.saveChar('aaaa', a.cid, d); } B.pass(a, 300e3); r = await B.op(a, 'buy', { id: 'pixie', n: 2 }); assert.equal(r.err, undefined); assert.equal(r.g.gold, 3000 - 2 * E.IT.pixie.pr); assert.equal(n(r.g, 'pixie'), 2); assert.equal(n(r.g, 'pixie1'), 1); is(r.g.pixie.l, LIFE - 300e3, 'a purchase counts what has shone');
    r = await B.op(a, 'pixie', { on: 0 }); is(r.r.l, LIFE - 300e3, 'back in the bag'); assert.equal(r.g.pixie.on, 0); assert.equal(B.P(a).px, null); assert.equal(B.P(a).ap.px, undefined);
    r = await B.op(a, 'pixie', { on: 1 }); assert.equal(n(r.g, 'pixie'), 2, 'the one begun goes first'); is(r.r.l, LIFE - 300e3, 'with the life it had');
    c.ws.close(); } finally { B.stop(); } });

test('switching on and off over and over saves nothing: the life lost is exactly the time she was out', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'), c = await B.join(a); let r; for (let i = 0; i < 15; i++) { r = await B.op(a, 'pixie', { on: 1 }); assert.ok(!r.err, r.err); B.pass(a, 7003); r = await B.op(a, 'pixie', { on: 0 }); }
    is(r.r.l, LIFE - 15 * 7003, '15 times 7.003 s'); c.ws.close(); } finally { B.stop(); } });

test('no save from the client gives life, lights her or brings a second one', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'), c = await B.join(a); await B.op(a, 'pixie', { on: 1 }); B.pass(a, LIFE / 2); await B.op(a, 'pixie', { on: 0 }); const d = B.row(a), l = d.pixie.l; is(l, LIFE / 2, 'half');
    const mad = JSON.parse(JSON.stringify(d)); mad.pixie = { on: 1, l: 9e9 }; mad.bag.push({ id: 'pixie', n: 50 }); for (const b of mad.bag) if (b.id === 'pixie1') b.n = 9; mad.gs = 1e6; await B.call(a.tok, 'PUT', '/char/' + a.cid, { data: mad });
    const s = B.row(a); assert.deepEqual(s.pixie, { on: 0, l }); assert.equal(n(s, 'pixie'), 0); assert.equal(n(s, 'pixie1'), 1); assert.equal(B.P(a).px, null);
    c.send({ t: 'ap', lk: 'knight_m', ly: [], lv: 1, px: 1 }); await new Promise(r => setTimeout(r, 60)); assert.equal(B.P(a).ap.px, undefined, 'the look shows her only when the server says so');
    s.bag = s.bag.filter(b => b.id !== 'pixie1'); await B.call(a.tok, 'PUT', '/char/' + a.cid, { data: s }); assert.equal(B.row(a).pixie, undefined, 'thrown away: gone with her life'); c.ws.close(); } finally { B.stop(); } });

test('her life ends: item and light go at once, and an old save cannot bring them back', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'), c = await B.join(a); await B.op(a, 'pixie', { on: 1 }); const old = B.row(a); B.pass(a, LIFE); const m = await c.wait(m => m.t === 'px', 2500); assert.deepEqual(m, { t: 'px', on: 0, l: 0 });
    let d = B.row(a); assert.equal(n(d, 'pixie1'), 0); assert.equal(d.pixie, undefined); assert.equal(B.P(a).ap.px, undefined); await B.call(a.tok, 'PUT', '/char/' + a.cid, { data: old }); d = B.row(a); assert.equal(n(d, 'pixie1'), 0); assert.equal(d.pixie, undefined); assert.equal((await B.op(a, 'pixie', { on: 1 })).err, 'none'); c.ws.close(); } finally { B.stop(); } });

test('away: the life stands still, and she is out again on coming back; a server that stops loses at most a minute', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'); let c = await B.join(a); await B.op(a, 'pixie', { on: 1 }); B.pass(a, 200e3); c.ws.close(); for (let i = 0; i < 60 && B.P(a); i++) await new Promise(r => setTimeout(r, 15)); const l = B.row(a).pixie.l; is(l, LIFE - 200e3, 'counted on leaving');
    await new Promise(r => setTimeout(r, 300)); await B.call(a.tok, 'PUT', '/char/' + a.cid, { data: B.row(a) }); assert.equal(B.row(a).pixie.l, l, 'nothing passes while away'); c = await B.join(a); const m = await c.wait(m => m.t === 'px'); assert.equal(m.on, 1); assert.equal(m.l, l);
    B.pass(a, 61e3); await new Promise(r => setTimeout(r, 250)); is(B.row(a).pixie.l, l - 61e3, 'written down once a minute by itself'); c.ws.close(); } finally { B.stop(); } });

test('the others see her come and go; what has been begun cannot be sold, traded or lost in a fall', async () => {
  const B = await boot(); try { const a = await B.user('aaaa', '가나'), b = await B.user('bbbb', '다라'), ca = await B.join(a, 0, 0), cb = await B.join(b, 500, 0), ap = v => cb.wait(m => m.t === 's' && (m.a || []).some(r => r[0] === ca.id && !!r[2].px === v));
    assert.ok(await ap(false), 'the word of a client (px: 1 at the door) shows nothing'); await B.op(a, 'pixie', { on: 1 }); assert.ok(await ap(true)); await B.op(a, 'pixie', { on: 0 }); assert.ok(await ap(false));
    const i = B.row(a).bag.findIndex(x => x.id === 'pixie1'), g = B.row(a).gold, r = await B.op(a, 'sell', { c: 'b' + i, n: 1, sell: 1 }); assert.equal(r.g.gold, g, 'worth nothing'); assert.equal(r.g.pixie, null, 'and her life goes with her');
    const PVP = require('../src/pvp'), S = PVP.settings({}), d = E.fresh({}, 'knight_m'); d.lv = 60; d.eq = {}; d.bag = [{ id: 'pixie1', n: 1 }]; d.pixie = { on: 1, l: 5000 }; d._sv.al = -30000; assert.equal(PVP.fall(d, S, () => 0).drop, null); assert.equal(n(d, 'pixie1'), 1); ca.ws.close(); cb.ws.close(); } finally { B.stop(); } });
