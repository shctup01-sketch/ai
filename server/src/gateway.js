'use strict';
// Gateway: owns the HTTP server and the WebSocket connections. It authenticates (test login:
// name + character id), enforces message size / rate / chat limits, and routes each session's
// messages to its zone over the bus. It holds no game state, so many gateways can sit behind a
// load balancer once zones run elsewhere (sticky sessions keep a socket on one gateway).
const http = require('http');
const { WebSocketServer } = require('ws');
const R = require('../shared/rules');
const PR = require('../shared/protocol');
const { encode, decode } = require('./codec');
const { Bucket } = require('./ratelimit');
const { newProfile } = require('./player');

const NAME_RE = new RegExp(R.name.re);
const CHAT_CTRL = /[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e]/g;   // control chars, zero-width and bidi overrides
const MAX_BUFFERED = 1 << 20;   // a socket that falls 1 MB behind is cut off
const DROP_LIMIT = 200;         // rate-limited messages before the connection is closed

class Gateway {
  constructor({ cfg, bus, store, world, api }) {
    this.cfg = cfg; this.bus = bus; this.store = store; this.world = world; this.api = api || null; this.live = null;
    this.sessions = new Map();    // sid -> session
    this.names = new Set();       // names online (lower-cased)
    this.perIp = new Map();
    this.nextSid = 1;
    this.stats = { conns: 0, msgsIn: 0, bytesIn: 0, msgsOut: 0, bytesOut: 0, dropped: 0, bad: 0 };
    this.origins = cfg.ORIGINS ? new Set(cfg.ORIGINS.split(',').map(s => s.trim())) : null;
    this.http = http.createServer((req, res) => this.onHttp(req, res));
    this.wss = new WebSocketServer({ noServer: true, maxPayload: cfg.MAX_MSG_BYTES, perMessageDeflate: false });
    this.http.on('upgrade', (req, sock, head) => this.onUpgrade(req, sock, head));
    bus.subscribe('chat.global', str => { for (const s of this.sessions.values()) if (s.zoneId) this.out(s, str); });
  }

  listen() { return new Promise(ok => this.http.listen(this.cfg.PORT, this.cfg.HOST, ok)); }

  onHttp(req, res) {
    if (this.api && this.api.handle(req, res)) return;
    if (this.admin && this.admin.handle(req, res)) return;   // the control room: answers only when ADMIN_ENABLE=1
    const url = (req.url || '/').split('?')[0];
    if (req.method === 'GET' && (url === '/' || url === '/health')) {
      const body = JSON.stringify(Object.assign({ ok: true, name: 'draen-server', pv: PR.version, rv: R.version, max: this.cfg.MAX_PLAYERS,
        uptime: Math.round(process.uptime()) }, this.world.health(), this.live ? this.live.health() : {}, { net: this.stats }));
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store', 'access-control-allow-origin': '*' });
      res.end(body);
      return;
    }
    res.writeHead(404, { 'content-type': 'text/plain' }); res.end('not found');
  }

  ipOf(req) {
    if (this.cfg.TRUST_PROXY && req.headers['x-forwarded-for']) return String(req.headers['x-forwarded-for']).split(',')[0].trim();
    return req.socket.remoteAddress || '?';
  }

  onUpgrade(req, sock, head) {
    const reject = code => { sock.write(`HTTP/1.1 ${code}\r\nConnection: close\r\n\r\n`); sock.destroy(); };
    const path = (req.url || '').split('?')[0];
    if (path !== '/ws' && !(path === '/live' && this.live)) return reject('404 Not Found');
    if (this.origins && !this.origins.has(req.headers.origin)) return reject('403 Forbidden');
    const ip = this.ipOf(req), loop = ip === '127.0.0.1' || ip === '::1' || ip === '::ffff:127.0.0.1';
    if (!loop && (this.perIp.get(ip) || 0) >= this.cfg.MAX_CONN_PER_IP) return reject('429 Too Many Requests');
    if (path === '/live') return this.wss.handleUpgrade(req, sock, head, ws => {
      this.perIp.set(ip, (this.perIp.get(ip) || 0) + 1);
      ws.on('close', () => { const n = (this.perIp.get(ip) || 1) - 1; if (n > 0) this.perIp.set(ip, n); else this.perIp.delete(ip); });
      this.live.conn(ws, ip); });
    this.wss.handleUpgrade(req, sock, head, ws => this.onConn(ws, ip));
  }

  onConn(ws, ip) {
    const now = Date.now() / 1000, c = this.cfg;
    const s = { sid: this.nextSid++, ws, ip, zoneId: null, name: null, key: null, unsub: null, alive: true, last: now, joining: false,
      bucket: new Bucket(c.MSG_RATE, c.MSG_BURST, now), chat: new Bucket(R.chat.perSec, R.chat.burst, now), lastChat: '', drops: 0 };
    this.sessions.set(s.sid, s); this.perIp.set(ip, (this.perIp.get(ip) || 0) + 1); this.stats.conns++;
    s.helloTimer = setTimeout(() => { if (!s.zoneId) ws.close(4001, 'hello timeout'); }, c.HELLO_TIMEOUT_S * 1000);
    ws.on('pong', () => { s.alive = true; });
    ws.on('message', (data, isBinary) => this.onMessage(s, data, isBinary));
    ws.on('close', () => this.onClose(s));
    ws.on('error', () => {});
    if (this.sessions.size > c.MAX_PLAYERS) { this.out(s, encode({ t: 'err', c: 'full' })); ws.close(4003, 'full'); }
  }

  out(s, str) {
    const ws = s.ws;
    if (ws.readyState !== 1) return;
    if (ws.bufferedAmount > MAX_BUFFERED) { ws.terminate(); return; }
    ws.send(str); this.stats.msgsOut++; this.stats.bytesOut += str.length;
  }
  err(s, code) { this.out(s, encode({ t: 'err', c: code })); }

  onMessage(s, data, isBinary) {
    const now = Date.now() / 1000;
    s.last = now; this.stats.msgsIn++; this.stats.bytesIn += data.length;
    if (!s.bucket.take(now)) { this.stats.dropped++; if (++s.drops > DROP_LIMIT) s.ws.close(4008, 'rate'); return; }
    const m = isBinary ? null : decode(data);
    if (!m) { this.stats.bad++; return this.err(s, 'bad_msg'); }
    if (m.t === 'ping') return this.out(s, encode({ t: 'pong', c: m.c, st: Date.now() }));
    if (!s.zoneId) { if (m.t === 'hello' && !s.joining) this.hello(s, m); else this.err(s, 'hello_first'); return; }
    if (m.t === 'hello') return;
    if (m.t === 'chat') {
      const text = typeof m.m === 'string' ? m.m.replace(CHAT_CTRL, '').trim().slice(0, R.chat.maxLen) : '';
      if (!text) return this.err(s, 'bad_args');
      if (text === s.lastChat || !s.chat.take(now)) return this.err(s, 'flood');
      s.lastChat = text;
      return this.bus.publish('zone.' + s.zoneId, { op: 'msg', sid: s.sid, m: { t: 'chat', m: text, g: m.g ? 1 : 0 } });
    }
    this.bus.publish('zone.' + s.zoneId, { op: 'msg', sid: s.sid, m });
  }

  async hello(s, m) {
    const name = typeof m.name === 'string' ? m.name.trim() : '', ch = m.ch;
    if (m.ver !== PR.version) return this.err(s, 'version');
    if (name.length < R.name.min || name.length > R.name.max || !NAME_RE.test(name)) return this.err(s, 'bad_name');
    if (typeof ch !== 'string' || !Object.hasOwn(R.chars, ch) || (m.cls && m.cls !== R.chars[ch])) return this.err(s, 'bad_char');
    const lname = name.toLowerCase();
    if (this.names.has(lname)) return this.err(s, 'name_taken');
    this.names.add(lname); s.name = lname; s.joining = true;
    const key = `${name}:${ch}`;
    let prof;
    try { prof = await this.store.load(key); }
    catch (e) { console.error('[gw] load failed', key, e.message); this.err(s, 'store'); return this.release(s); }
    if (s.ws.readyState !== 1) return this.release(s);     // left while loading
    if (!prof) prof = newProfile(name, ch);
    const zoneId = this.world.assign(this.cfg.ZONE);
    if (!zoneId) { this.err(s, 'full'); return this.release(s); }
    clearTimeout(s.helloTimer);
    s.key = key; s.zoneId = zoneId; s.joining = false;
    s.unsub = this.bus.subscribe('sess.' + s.sid, str => this.out(s, str));
    this.bus.publish('zone.' + zoneId, { op: 'join', sid: s.sid, key, profile: prof });
  }
  release(s) { if (s.name) this.names.delete(s.name); s.name = null; s.joining = false; }

  onClose(s) {
    clearTimeout(s.helloTimer);
    if (s.zoneId) { this.bus.publish('zone.' + s.zoneId, { op: 'leave', sid: s.sid }); s.unsub(); }
    this.release(s);
    this.sessions.delete(s.sid);
    const n = (this.perIp.get(s.ip) || 1) - 1; if (n > 0) this.perIp.set(s.ip, n); else this.perIp.delete(s.ip);
  }

  // protocol-level ping for dead sockets + idle timeout
  startHeartbeat() {
    this.hb = setInterval(() => {
      const now = Date.now() / 1000;
      for (const s of this.sessions.values()) {
        if (!s.alive || now - s.last > this.cfg.IDLE_TIMEOUT_S) { s.ws.terminate(); continue; }
        s.alive = false; s.ws.ping();
      }
      if (this.live) this.live.heartbeat(this.cfg.IDLE_TIMEOUT_S);
    }, 15000);
  }

  close() {
    clearInterval(this.hb);
    for (const s of this.sessions.values()) s.ws.close(1001, 'server shutdown');
    if (this.live) this.live.close();
    return new Promise(ok => this.http.close(() => ok()));
  }
}

module.exports = { Gateway };
