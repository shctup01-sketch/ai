'use strict';
// A new version going up: everyone in the world is told with the seconds left, nobody in means no wait, and each one is back where they stood.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), WebSocket = require('ws');
const { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { farewell, inTime, MAX } = require('../src/farewell');

async function boot(db) {
  const live = new Live({ cfg: {}, db }), wss = new WebSocket.Server({ noServer: true }), srv = http.createServer(); srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, ws => live.conn(ws, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const join = (a, x, z) => new Promise((ok, no) => { const ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}/live`), box = []; ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no); ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: a.tok, cid: a.cid, x, z, ap: { lk: 'knight_m', ly: ['sword1'], lv: 5 } })));
    const wait = async (f, ms = 1500) => { for (const t = Date.now(); Date.now() - t < ms;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; await new Promise(r => setTimeout(r, 15)); } return null; }; wait(m => /^(ok|err|bye)$/.test(m.t)).then(m => m && m.t === 'ok' ? ok({ ws, box, wait, id: m.id, m }) : no(new Error(JSON.stringify(m)))); });
  return { live, join, stop: () => { live.close(); wss.close(); srv.close(); } };
}
const acct = async (db, id, nm) => { const r = await db.register(id, 'abc123'); return { tok: r.tok, cid: db.createChar(id, 'draen', 'knight_m', nm, { lv: 5 }, 6).cid }; };

test('everyone is told, whoever comes in meanwhile too, and the places outlive the restart', async () => {
  const db = new Db(':memory:'); let B = await boot(db); try {
    const A = await acct(db, 'aaaa', '가나'), C = await acct(db, 'bbbb', '다라'), a = await B.join(A, 4321, -765); const t0 = Date.now(), job = farewell(B.live, 1.6);
    const d = await a.wait(m => m.t === 'dn'); assert.ok(d && d.s >= 1 && d.s <= 2, JSON.stringify(d)); const c = await B.join(C, 100, 200); assert.ok(await c.wait(m => m.t === 'dn'), 'one who comes in late hears it as well');
    await job; assert.ok(Date.now() - t0 >= 1500, 'the time that was given is kept'); const p = db.d.prepare('SELECT * FROM char_pos WHERE cid = ?').get(A.cid); assert.ok(p, 'the place is written down'); B.stop();
    B = await boot(db); assert.ok([...B.live.lastPos.keys()].includes(A.cid) || db.d.prepare('SELECT COUNT(*) n FROM char_pos WHERE cid = ?').get(A.cid).n === 1); const b = await B.join(A, 4321, -765); assert.ok(b.id); const q = B.live.posOf(A.cid); assert.ok(Math.hypot(q[0] - 43.21, q[1] + 7.65) < 0.5, 'and it is where one is again: ' + q);
  } finally { B.stop(); db.close(); } });

test('nobody in the world: no wait; all of them gone: it ends early; never longer than systemd allows', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { let t = Date.now(); assert.equal(await farewell(B.live, 60), 0); assert.ok(Date.now() - t < 200); assert.equal(await farewell(null, 60), 0);
    const a = await B.join(await acct(db, 'aaaa', '가나'), 0, 0); t = Date.now(); const job = farewell(B.live, 30); setTimeout(() => a.ws.close(), 150); await job; assert.ok(Date.now() - t < 3000, 'the last one left'); assert.ok(MAX + 8 + 1 < 90);
    assert.equal(await inTime(new Promise(() => {}), 60), false); assert.equal(await inTime(Promise.resolve(), 60), true); assert.equal(await inTime(Promise.reject(new Error('x')), 60), true);
  } finally { B.stop(); db.close(); } });
