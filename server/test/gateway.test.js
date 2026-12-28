'use strict';
// The door: who may connect, over a real socket and with the whole server behind it (accounts, the live world, the control room).
const test = require('node:test'), assert = require('node:assert'), WebSocket = require('ws');
const { Gateway, proxyList } = require('../src/gateway'), { Db } = require('../src/db'), { Api } = require('../src/api'), { Admin } = require('../src/admin'), { Control } = require('../src/control'), { Stats } = require('../src/stats'), { Live, VERSION } = require('../src/live');
const { ground, START } = require('./ground');

async function boot(o) {
  const cfg = Object.assign({}, require('../src/config'), { PORT: 0, HOST: '127.0.0.1', NO_WHERE: 1, INVITE_ONLY: 0 }, o), db = new Db(':memory:'), gw = new Gateway({ cfg });
  gw.live = new Live({ cfg, db, tickets: null, terrain: ground() }); gw.admin = new Admin({ cfg, db, ipOf: r => gw.ipOf(r, true), env: { ADMIN_ENABLE: '1' } }); gw.api = new Api({ cfg, db, ipOf: r => gw.ipOf(r), live: gw.live });
  const stats = new Stats({ db, every: 0 }), ctl = new Control({ cfg, db, admin: gw.admin, stats, live: gw.live, env: {} }); gw.startHeartbeat(); await gw.listen(); const port = gw.http.address().port, base = `http://127.0.0.1:${port}`;
  const post = async (p, body, tok) => { const r = await fetch(base + p, { method: 'POST', headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: JSON.stringify(body) }); return { s: r.status, j: await r.json().catch(() => null) }; };
  const open = (p, h) => new Promise(ok => { const ws = new WebSocket(`ws://127.0.0.1:${port}${p}`, { headers: h || {} }), box = []; let end; const shut = new Promise(r => { end = r; }); ws.on('message', d => box.push(JSON.parse(d))); ws.on('close', c => end(c)); ws.on('error', () => {});
    ws.on('unexpected-response', (q, r) => { ok({ code: r.statusCode }); ws.terminate(); }); const next = async f => { for (let i = 0; i < 150; i++) { const k = box.findIndex(f); if (k >= 0) return box.splice(k, 1)[0]; await new Promise(r => setTimeout(r, 20)); } return null; };
    ws.on('open', () => ok({ code: 101, ws, next, shut, send: m => ws.send(JSON.stringify(m)) })); });
  return { gw, db, ctl, base, post, open, health: async h => (await fetch(base + '/health', { headers: h || {} })).json(), stop: async () => { await gw.close(); gw.api.close(); stats.close(); db.close(); } };
}

test('from a new account to the world and back: sign up, sign in, make a character, enter, be counted, leave, and find it again', async () => {
  const S = await boot(); try {
    const up = await S.post('/api/register', { id: 'door01', pw: 'abc12345', by: 1990, ok: 1 }); assert.equal(up.s, 200, JSON.stringify(up.j)); const no = await S.post('/api/login', { id: 'door01', pw: 'wrong123' }); assert.notEqual(no.s, 200);
    const inn = await S.post('/api/login', { id: 'door01', pw: 'abc12345' }); assert.equal(inn.s, 200); const tok = inn.j.tok, c = S.db.createChar('door01', 'draen', 'knight_m', '문지기', { lv: 1 }, 6);
    const hi = { t: 'hi', v: VERSION, tok, cid: c.cid, x: START[0] * 100, z: START[1] * 100, ap: { lk: 'knight_m', ly: [], lv: 1 } }; assert.equal((await S.health()).players, 0);
    let a = await S.open('/live'); assert.equal(a.code, 101); a.send(Object.assign({}, hi, { tok: 'nobody' })); assert.ok(!(await Promise.race([a.next(m => m.t === 'ok'), a.shut.then(() => null), new Promise(r => setTimeout(r, 400))])), 'no login, no way in'); a.ws.close();
    a = await S.open('/live'); a.send(hi); const ok = await a.next(m => m.t === 'ok'); assert.ok(ok); assert.equal(ok.nm, '문지기'); a.send({ t: 'ping', c: 5 }); assert.equal((await a.next(m => m.t === 'pong')).c, 5);
    const H = await S.health(); assert.equal(H.players, 1); assert.deepEqual(H.liveRealms, { draen: 1 }); assert.ok(!('players' in await S.health({ 'x-forwarded-for': '1.1.1.1' })), 'how many play is not told outside');
    const P = S.ctl.people(); assert.equal(P.online, 1); assert.ok(P.tick && P.tick.ms >= 0 && P.tick.overruns === 0, 'the control room sees how the beats go');
    a.ws.close(); await a.shut; for (let i = 0; i < 50 && S.gw.live.all.size; i++) await new Promise(r => setTimeout(r, 20)); assert.equal((await S.health()).players, 0); assert.equal(S.gw.perIp.size, 0);
    a = await S.open('/live'); a.send(hi); assert.ok(await a.next(m => m.t === 'ok'), 'in again'); assert.equal((await fetch(S.base + '/admin/')).status, 200);
    const shut = a.shut; await S.gw.close(); assert.equal(await shut, 1001, 'told that the server stops');
  } finally { await S.stop().catch(() => {}); }
});

test('one door only; a strange page and too many from one address stay outside; one who says nothing is let go', async () => {
  const S = await boot({ ORIGINS: 'https://game.example', MAX_CONN_PER_IP: 2, TRUST_PROXY: true, TRUSTED_PROXIES: 'loopback', HELLO_TIMEOUT_S: 0.3 }), at = ip => ({ origin: 'https://game.example', 'x-forwarded-for': ip }); try {
    for (const p of ['/ws', '/', '/live/x', '/none']) assert.equal((await S.open(p, at('5.5.5.5'))).code, 404, p);
    assert.equal((await S.open('/live', { origin: 'https://other.example' })).code, 403); assert.equal((await S.open('/live')).code, 403);
    const a = await S.open('/live', at('5.5.5.5')), b = await S.open('/live', at('5.5.5.5')); assert.deepEqual([a.code, b.code], [101, 101]); assert.equal((await S.open('/live', at('5.5.5.5'))).code, 429); const c = await S.open('/live', at('6.6.6.6')); assert.equal(c.code, 101);
    assert.deepEqual(await Promise.all([a.shut, b.shut, c.shut]), [4001, 4001, 4001]); assert.equal((await S.open('/live', at('5.5.5.5'))).code, 101, 'and may come back');
  } finally { await S.stop(); }
});

test('a beat that takes long and a server that falls behind are both told', () => {
  const L = Object.create(Live.prototype); L.pc = { ms: 0, max: 0, maxAll: 0, n: 0, total: 0, over: 0, at: 0 }; let slow = 0; L.tick = () => { const t = performance.now(); while (performance.now() - t < slow); };
  L.beat(); L.beat(); let p = L.pace(); assert.equal(p.ticks, 2); assert.equal(p.overruns, 0); slow = 60; L.beat(); p = L.pace(); assert.ok(p.tickMax >= 60); assert.equal(L.pace().tickMax, 0, 'since asked last'); assert.ok(p.tickMaxAll >= 60);
  slow = 0; L.pc.at = performance.now() - 200; L.beat(); assert.equal(L.pace().overruns, 0); L.pc.at = performance.now() - 500; L.beat(); assert.equal(L.pace().overruns, 1);
});

test('X-Forwarded-For is believed only from trusted proxies; /health tells the outside little', async () => {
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
  const S = await boot();
  try { const full = await S.health(); for (const k of ['tickMs', 'tickMax', 'overruns', 'uptime', 'players', 'live', 'net']) assert.ok(k in full, k);
    for (const p of ['/', '/health', '/health?x=1']) { const out = await (await fetch(S.base + p, { headers: { 'x-forwarded-for': '1.1.1.1' } })).json();   // as it arrives through the proxy
      assert.deepStrictEqual(Object.keys(out).sort(), ['name', 'ok', 'v'], p); assert.strictEqual(out.v, require('../shared/gamedata.json').v); }
  } finally { await S.stop(); }
});
