'use strict';
// 주소를 읽지 못한 요청에 400으로 답하기: the server answers and goes on, and nobody who is playing notices.
const test = require('node:test');
const assert = require('node:assert');
const net = require('net');
const WebSocket = require('ws');
const { LocalBus } = require('../src/bus');
const { MemoryStore } = require('../src/store');
const { World } = require('../src/world');
const { Gateway } = require('../src/gateway');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Admin } = require('../src/admin');
const { Live, VERSION } = require('../src/live');
const { MAP_DIR } = require('./helpers');

async function boot() {
  const cfg = Object.assign({}, require('../src/config'), { PORT: 0, HOST: '127.0.0.1', MAP_DIR, MAX_CONN_PER_IP: 50 }), bus = new LocalBus(), store = new MemoryStore(), world = new World({ cfg, bus, store }), db = new Db(':memory:');
  world.start(); const gw = new Gateway({ cfg, bus, store, world }); gw.live = new Live({ cfg, db, tickets: null }); gw.api = new Api({ cfg, db, ipOf: r => gw.ipOf(r), live: gw.live }); gw.admin = new Admin({ cfg, db, ipOf: r => gw.ipOf(r, true), env: { ADMIN_ENABLE: '1' } });
  await gw.listen(); const port = gw.http.address().port;
  /* the bytes as they are: fetch would tidy the address first. Returns the status, 0 if the connection only closed */
  const raw = (s, cut) => new Promise(ok => { let b = ''; const c = net.connect(port, '127.0.0.1', () => { c.write(s); if (cut) c.resetAndDestroy(); }); c.on('data', d => { b += d; }); c.on('error', () => {}); c.on('close', () => ok(+(/^HTTP\/1\.1 (\d+)/.exec(b) || [0, 0])[1])); c.setTimeout(3000, () => c.destroy()); });
  const get = (p, m) => raw(`${m || 'GET'} ${p} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n`), up = (p, cut) => raw(`GET ${p} HTTP/1.1\r\nHost: x\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n\r\n`, cut);
  return { gw, db, port, get, up, health: () => get('/health'), stop: async () => { world.stop(); await gw.close(); gw.api.close(); db.close(); } };
}
const BAD = ['//', 'http://[', '//[', '//a:99999/'], ODD = ['/' + 'a'.repeat(12000), '/%zz%', '/api/%zz%?x=%', '/admin//[', '/admin/%zz'];

test('주소를 읽지 못한 요청에 400으로 답하기', async () => {
  const S = await boot(); try {
    for (const p of BAD) for (const m of ['GET', 'POST', 'OPTIONS']) { assert.equal(await S.get(p, m), 400, m + ' ' + p); assert.equal(await S.health(), 200); }
    for (const p of ODD) { const c = await S.get(p); assert.ok(c >= 400 && c < 500, p.slice(0, 20) + ' ' + c); assert.equal(await S.health(), 200); }
    assert.equal(await S.get('/' + 'a'.repeat(40000)), 431); assert.equal(await S.health(), 200);
  } finally { await S.stop(); }
});

test('연결을 바꾸는 요청의 주소도 마찬가지, 답하기 전에 끊겨도 마찬가지', async () => {
  const S = await boot(); try {
    for (const p of BAD.concat(ODD)) { const c = await S.up(p); assert.ok(c >= 400 && c < 500, p.slice(0, 20) + ' ' + c); assert.equal(await S.health(), 200); }
    await Promise.all(Array.from({ length: 20 }, () => S.up('/none', 1))); assert.equal(await S.health(), 200);
    S.gw.http.once('upgrade', (q, sock) => sock.emit('error', new Error('gone'))); await S.up('/none'); assert.equal(await S.health(), 200);
  } finally { await S.stop(); }
});

test('한 요청을 답하다 난 오류는 그 요청에서 끝난다', async () => {
  const S = await boot(), say = console.error; console.error = () => {}; try {
    const h = S.gw.api.handle; S.gw.api.handle = () => { throw new Error('x'); }; assert.equal(await S.health(), 500); S.gw.api.handle = h; assert.equal(await S.health(), 200);
    const r = S.gw.api.route; S.gw.api.route = async (q, res) => { res.writeHead(200); res.write('a'); throw new Error('late'); }; await S.get('/api/me'); S.gw.api.route = r; assert.equal(await S.health(), 200);
  } finally { console.error = say; await S.stop(); }
});

test('접속해 있는 사람은 그대로 있다', async () => {
  const S = await boot(); try {
    const r = await S.db.register('hero01', 'abc123'), c = S.db.createChar('hero01', 'draen', 'knight_m', '용사', { lv: 5 }, 6), ws = new WebSocket(`ws://127.0.0.1:${S.port}/live`), box = []; let shut = 0; ws.on('message', d => box.push(JSON.parse(d))); ws.on('close', () => { shut = 1; });
    const has = async f => { for (let i = 0; i < 150; i++) { const k = box.findIndex(f); if (k >= 0) return box.splice(k, 1)[0]; await new Promise(ok => setTimeout(ok, 20)); } return null; };
    await new Promise(ok => ws.on('open', ok)); ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: r.tok, cid: c.cid, x: 0, z: 0, ap: { lk: 'knight_m', ly: [], lv: 5 } })); assert.ok(await has(m => m.t === 'ok'));
    for (const p of BAD.concat(ODD)) { await S.get(p); await S.up(p); } ws.send(JSON.stringify({ t: 'ping', c: 7 })); assert.ok(await has(m => m.t === 'pong' && m.c === 7)); assert.equal(shut, 0); assert.equal(S.gw.live.all.size, 1); ws.close();
  } finally { await S.stop(); }
});
