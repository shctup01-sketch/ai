'use strict';
// End-to-end over a real socket: login rules, persistence across relog, chat limits, health.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const WebSocket = require('ws');
const { LocalBus } = require('../src/bus');
const { JsonFileStore } = require('../src/store');
const { World } = require('../src/world');
const { Gateway } = require('../src/gateway');
const { MAP_DIR } = require('./helpers');

async function boot() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'draen-'));
  const cfg = Object.assign({}, require('../src/config'), { PORT: 0, HOST: '127.0.0.1', MAP_DIR, DATA_DIR: dir, MAX_PLAYERS: 3 });
  const bus = new LocalBus(), store = new JsonFileStore(dir), world = new World({ cfg, bus, store });
  world.start();
  const gw = new Gateway({ cfg, bus, store, world });
  await gw.listen();
  const port = gw.http.address().port;
  return { gw, world, store, port, async stop() { world.stop(); await gw.close(); await store.close(); } };
}

function client(port) {
  const ws = new WebSocket(`ws://127.0.0.1:${port}/ws`), msgs = [], waiters = [];
  ws.on('message', d => { const m = JSON.parse(d); msgs.push(m); for (const w of waiters.splice(0)) w(); });
  const next = async (pred, ms = 2000) => {
    const end = Date.now() + ms;
    for (;;) {
      const i = msgs.findIndex(pred); if (i >= 0) return msgs.splice(i, 1)[0];
      if (Date.now() > end) throw new Error('timeout waiting for message');
      await new Promise(r => { waiters.push(r); setTimeout(r, 50); });
    }
  };
  const open = new Promise(r => ws.on('open', r));
  return { ws, msgs, next, open, send: o => ws.send(JSON.stringify(o)), closed: new Promise(r => ws.on('close', r)) };
}

test('gateway: login validation, relog persistence, chat limits, health', async () => {
  const s = await boot();
  try {
    const a = client(s.port); await a.open;
    a.send({ t: 'mv', x: 0, z: 0 });
    assert.strictEqual((await a.next(m => m.t === 'err')).c, 'hello_first');
    a.send({ t: 'hello', name: '김기사', ch: 'knight_m', ver: 99 });
    assert.strictEqual((await a.next(m => m.t === 'err')).c, 'version');
    a.send({ t: 'hello', name: 'bad name!', ch: 'knight_m', ver: 1 });
    assert.strictEqual((await a.next(m => m.t === 'err')).c, 'bad_name');
    a.send({ t: 'hello', name: '김기사', ch: 'dragon', ver: 1 });
    assert.strictEqual((await a.next(m => m.t === 'err')).c, 'bad_char');
    a.send({ t: 'hello', name: '김기사', ch: 'knight_m', ver: 1 });
    const w = await a.next(m => m.t === 'welcome');
    assert.strictEqual(w.you.cls, 'knight');

    const b = client(s.port); await b.open;
    b.send({ t: 'hello', name: '김기사', ch: 'archer_f', ver: 1 });
    assert.strictEqual((await b.next(m => m.t === 'err')).c, 'name_taken');

    // ping
    a.send({ t: 'ping', c: 42 });
    assert.strictEqual((await a.next(m => m.t === 'pong')).c, 42);

    // chat: delivered locally, duplicate and flood rejected, length capped
    a.send({ t: 'chat', m: 'x'.repeat(500) });
    assert.strictEqual((await a.next(m => m.t === 'chat')).m.length, 80);
    a.send({ t: 'chat', m: 'x'.repeat(500) });
    assert.strictEqual((await a.next(m => m.t === 'err')).c, 'flood');
    for (let i = 0; i < 6; i++) a.send({ t: 'chat', m: 'hi' + i, g: 1 });
    assert.strictEqual((await a.next(m => m.t === 'err' && m.c === 'flood')).c, 'flood');

    // progress survives a relog
    const zone = [...s.world.zones.values()][0], p = zone.bySid.values().next().value;
    p.gold = 777; p.inv.pot = 3;
    a.ws.close(); await a.closed;
    await new Promise(r => setTimeout(r, 100));
    const c = client(s.port); await c.open;
    c.send({ t: 'hello', name: '김기사', ch: 'knight_m', ver: 1 });
    const w2 = await c.next(m => m.t === 'welcome');
    assert.strictEqual(w2.you.gold, 777); assert.strictEqual(w2.you.inv.pot, 3);

    // capacity: MAX_PLAYERS = 3 connections
    const d = client(s.port), e = client(s.port); await d.open; await e.open;
    assert.strictEqual((await e.next(m => m.t === 'err')).c, 'full');

    const h = await (await fetch(`http://127.0.0.1:${s.port}/health`)).json();
    assert.ok(h.ok && h.players === 1 && h.zones === 1 && typeof h.tickMs === 'number');
    for (const x of [b, c, d]) x.ws.close();
  } finally { await s.stop(); }
});

test('X-Forwarded-For is believed only from trusted proxies; /health tells the outside little', async () => {
  const { Gateway, proxyList } = require('../src/gateway');
  const ip = (cfg, peer, xf) => Gateway.prototype.ipOf.call({ cfg }, { socket: { remoteAddress: peer }, headers: xf ? { 'x-forwarded-for': xf } : {} });
  assert.strictEqual(ip({ TRUST_PROXY: false }, '8.8.8.8', '1.1.1.1'), '8.8.8.8');
  const L = { TRUST_PROXY: true, TRUSTED_PROXIES: 'loopback' };
  assert.strictEqual(ip(L, '8.8.8.8', '1.1.1.1'), '8.8.8.8');                         // a stranger's header is ignored
  assert.strictEqual(ip(L, '127.0.0.1', '1.1.1.1'), '1.1.1.1');                       // the proxy on this machine is believed
  assert.strictEqual(ip(L, '::ffff:127.0.0.1', '6.6.6.6, 1.1.1.1'), '1.1.1.1');       // what the client typed in front does not count
  const P = { TRUST_PROXY: true, TRUSTED_PROXIES: 'private, 203.0.113.0/24' };
  assert.strictEqual(ip(P, '10.2.3.4', '6.6.6.6, 1.1.1.1, 203.0.113.9, 192.168.0.7'), '1.1.1.1'); assert.strictEqual(ip(P, '11.2.3.4', '1.1.1.1'), '11.2.3.4');
  assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: '*' }, '8.8.8.8', '1.1.1.1, 2.2.2.2'), '2.2.2.2');   // "*": the caller's own first entry is not believed by the game either
  /* the control room asks strictly: with "*" a caller's own first entry is not believed, only what the nearest proxy wrote; "hops:N" counts from the end */
  const ipS = (cfg, peer, xf) => Gateway.prototype.ipOf.call({ cfg }, { socket: { remoteAddress: peer }, headers: { 'x-forwarded-for': xf } }, true);
  assert.strictEqual(ipS({ TRUST_PROXY: true, TRUSTED_PROXIES: '*' }, '8.8.8.8', '6.6.6.6, 2.2.2.2'), '2.2.2.2');
  assert.strictEqual(ipS({ TRUST_PROXY: true, TRUSTED_PROXIES: '*, hops:2' }, '8.8.8.8', '6.6.6.6, 1.1.1.1, 10.0.0.9'), '1.1.1.1'); assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: 'hops:2' }, '8.8.8.8', '1.1.1.1'), '8.8.8.8');   // shorter than the proxies in front: not believed at all
  /* "hops:N": the header counts only when the connection itself comes from a proxy we trust - a direct caller cannot write itself an address */
  assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: 'hops:1' }, '8.8.8.8', '1.1.1.1'), '8.8.8.8'); assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: 'hops:1' }, '127.0.0.1', '6.6.6.6, 1.1.1.1'), '1.1.1.1');
  assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: 'hops:2, 10.0.0.0/8' }, '8.8.8.8', '1.1.1.1, 2.2.2.2'), '8.8.8.8'); assert.strictEqual(ip({ TRUST_PROXY: true, TRUSTED_PROXIES: 'hops:2, 10.0.0.0/8' }, '10.1.1.1', '1.1.1.1, 2.2.2.2'), '1.1.1.1');
  assert.ok(proxyList('172.16.0.0/12').has('172.31.255.1') && !proxyList('172.16.0.0/12').has('172.32.0.1'));
  const s = await boot();
  try { const full = await (await fetch(`http://127.0.0.1:${s.port}/health`)).json(); assert.ok('tickMs' in full && 'uptime' in full);
    const out = await (await fetch(`http://127.0.0.1:${s.port}/health`, { headers: { 'x-forwarded-for': '1.1.1.1' } })).json();   // as it arrives through the proxy
    assert.deepStrictEqual(Object.keys(out).sort(), ['name', 'ok', 'players', 'pv', 'v']); assert.strictEqual(out.v, require('../shared/gamedata.json').v);
  } finally { await s.stop(); }
});
