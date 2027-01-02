'use strict';
// Gateway: owns the HTTP server and takes the WebSocket connections: /health, the API and the control room answer over HTTP, /live is handed to
// the live world (live.js), which signs people in and limits what they send. Here: who may connect at all (origin, connections per address).
const http = require('http');
const { WebSocketServer } = require('ws');
const LOOP = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1']);
const v4 = a => { const m = /^(?:::ffff:)?(\d+)\.(\d+)\.(\d+)\.(\d+)$/.exec(a); return m ? ((+m[1] << 24) | (+m[2] << 16) | (+m[3] << 8) | +m[4]) >>> 0 : null; };
// TRUSTED_PROXIES → { any, has(address) }
function proxyList(spec) { const exact = new Set(), nets = []; let any = false, hops = 0;
  for (const w of String(spec === undefined ? 'loopback' : spec).split(',').map(s => s.trim()).filter(Boolean)) {
    if (w === '*') any = true; else if (/^hops:\d+$/.test(w)) hops = Math.max(1, Math.min(8, +w.slice(5))); else if (w === 'loopback' || w === 'private') { for (const a of LOOP) exact.add(a); if (w === 'private') nets.push([v4('10.0.0.0'), 8], [v4('172.16.0.0'), 12], [v4('192.168.0.0'), 16]); }
    else if (w.includes('/')) { const [a, b] = w.split('/'), n = v4(a); if (n !== null && +b >= 0 && +b <= 32) nets.push([n, +b]); } else exact.add(w); }
  if (hops && !any && !exact.size && !nets.length) for (const a of LOOP) exact.add(a);   /* "hops:N" alone: the proxies are on this machine */
  return { any, hops, has: a => { if (exact.has(a)) return true; const n = v4(a); return n !== null && nets.some(([net, bits]) => bits === 0 || (n >>> (32 - bits)) === (net >>> (32 - bits))); } }; }

class Gateway {
  constructor({ cfg, api, live }) {
    this.cfg = cfg; this.api = api || null; this.live = live || null; this.perIp = new Map();   /* address -> open connections */
    this.origins = cfg.ORIGINS ? new Set(cfg.ORIGINS.split(',').map(s => s.trim())) : null;
    this.http = http.createServer((req, res) => this.onHttp(req, res));
    this.wss = new WebSocketServer({ noServer: true, maxPayload: cfg.MAX_MSG_BYTES, perMessageDeflate: false });
    this.http.on('upgrade', (req, sock, head) => this.onUpgrade(req, sock, head));
  }

  listen() { return new Promise(ok => this.http.listen(this.cfg.PORT, this.cfg.HOST, ok)); }

  // whatever goes wrong while one request is answered is that request's alone: it gets a 500 and the server goes on. Only this one call is guarded; errors anywhere else still show themselves
  onHttp(req, res) {
    try { this.answer(req, res); } catch (e) { console.error('[http]', req.method, e); if (res.headersSent) return res.destroy(); res.writeHead(500, { 'content-type': 'text/plain' }); res.end('error'); }
  }
  answer(req, res) {
    if (this.api && this.api.handle(req, res)) return;
    if (this.admin && this.admin.handle(req, res)) return;   // the control room: answers only when ADMIN_ENABLE=1
    const url = (req.url || '/').split('?')[0];
    if (req.method === 'GET' && (url === '/' || url === '/health')) {
      // the outside sees only "it is up" and the game's version (the title screen shows the same number); how many are playing, the timings and the traffic are for this machine itself (curl localhost:PORT/health) and the control room
      const L = this.live ? this.live.health() : { live: 0 }, peer = req.socket.remoteAddress || '', local = LOOP.has(peer) && !req.headers['x-forwarded-for'];
      const hold = this.hold ? { maint: 1 } : {}, body = JSON.stringify(local ? Object.assign({ ok: true, name: 'draen-server', v: require('./econ').GD.v, max: this.cfg.MAX_PLAYERS, uptime: Math.round(process.uptime()), players: L.live },
        L, this.live ? Object.assign(this.live.pace(), { net: this.live.stats }) : {}, hold) : Object.assign({ ok: true, name: 'draen-server', v: require('./econ').GD.v }, hold));
      res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store', 'access-control-allow-origin': '*' });
      res.end(body);
      return;
    }
    res.writeHead(404, { 'content-type': 'text/plain' }); res.end('not found');
  }

  // the client's address. X-Forwarded-For is believed only when the connection itself comes from a trusted proxy, and then the address
  // taken is the last one a trusted proxy wrote (reading from the right, skipping trusted hops) — what a client typed in front is ignored
  // strict (the control room): never an entry the caller could have written itself. With "*" that is the last entry only, the one the nearest proxy added
  // (several people may then share one address, which only makes the locks stricter). "hops:N" = exactly N proxies stand in front: the Nth entry from the end.
  ipOf(req, strict) {
    const peer = req.socket.remoteAddress || '?', xf = req.headers['x-forwarded-for'];
    if (!this.cfg.TRUST_PROXY || !xf) return peer; const T = this.trusted || (this.trusted = proxyList(this.cfg.TRUSTED_PROXIES));
    const hops = String(xf).split(',').map(s => s.trim()).filter(Boolean); if (!hops.length) return peer;
    if (T.hops) return (T.any || T.has(peer)) && hops.length >= T.hops ? hops[hops.length - T.hops] : peer;   /* a connection that did not come from a proxy we trust wrote the header itself: its own address counts */   /* fewer entries than proxies: it did not come through them all, and what is written is the sender's own word */
    if (T.any) return hops[hops.length - 1];   /* any proxy: only the last entry was surely written by one (the first is whatever the client typed) - for the game as for the control room */
    if (!T.has(peer)) return peer; for (let i = hops.length - 1; i >= 0; i--) if (!T.has(hops[i])) return hops[i]; return hops[0] || peer;
  }

  onUpgrade(req, sock, head) {
    sock.on('error', () => {});   /* one who goes away before the answer */
    const reject = code => { sock.write(`HTTP/1.1 ${code}\r\nConnection: close\r\n\r\n`); sock.destroy(); };
    const path = (req.url || '').split('?')[0];
    if (path === '/live' && this.hold) return reject('503 Service Unavailable');   /* hold.js: the game is not open yet */
    if (path !== '/live' || !this.live) return reject('404 Not Found');
    if (this.origins && !this.origins.has(req.headers.origin)) return reject('403 Forbidden');
    const ip = this.ipOf(req), loop = ip === '127.0.0.1' || ip === '::1' || ip === '::ffff:127.0.0.1';
    if (!loop && (this.perIp.get(ip) || 0) >= this.cfg.MAX_CONN_PER_IP) return reject('429 Too Many Requests');
    this.wss.handleUpgrade(req, sock, head, ws => {
      this.perIp.set(ip, (this.perIp.get(ip) || 0) + 1);
      ws.on('close', () => { const n = (this.perIp.get(ip) || 1) - 1; if (n > 0) this.perIp.set(ip, n); else this.perIp.delete(ip); });
      this.live.conn(ws, ip); });
  }

  // protocol-level ping for dead sockets + idle timeout
  startHeartbeat() {
    this.hb = setInterval(() => { try { if (this.live) this.live.heartbeat(this.cfg.IDLE_TIMEOUT_S); } catch (e) { console.error('[heartbeat]', e.message); } }, 15000);
  }

  close() {
    clearInterval(this.hb);
    if (this.live) this.live.close();
    return new Promise(ok => this.http.close(() => ok()));
  }
}

module.exports = { proxyList, Gateway };
