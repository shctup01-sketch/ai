#!/usr/bin/env node
'use strict';
// Load test: N headless clients log in, walk (A* over the real collision grid) to the hunting
// grounds, fight wolves, drink potions, chat now and then, revive when killed. Afterwards it
// prints client-side traffic stats and the server's tick timings from /health.
//
//   node bots/bots.js [--n 30] [--dur 60] [--url ws://localhost:8080/ws] [--spawn] [--ramp 40]
//   --spawn   start the server as a child process (STORE=memory, MAX_PLAYERS=n+10) on --port (default 8090)
const path = require('path');
const { spawn } = require('child_process');
const WebSocket = require('ws');
const R = require('../shared/rules');
const PR = require('../shared/protocol');
const { loadMap } = require('../src/map');

const args = process.argv.slice(2), arg = (k, d) => { const i = args.indexOf('--' + k); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const N = +arg('n', 30), DUR = +arg('dur', 60), RAMP = +arg('ramp', 40), SPAWN = !!arg('spawn', false), PORT = +arg('port', 8090);
const URL = arg('url', SPAWN ? `ws://127.0.0.1:${PORT}/ws` : 'ws://127.0.0.1:8080/ws');
const HTTP = URL.replace(/^ws/, 'http').replace(/\/ws$/, '/health');
const MAP_DIR = process.env.MAP_DIR || path.resolve(__dirname, '../../rpg/town');

const map = loadMap(MAP_DIR), col = map.collision, S = map.spawn;
const huntSpots = [...S.young, ...S.grey, ...S.wolves];
const CHARS = Object.keys(R.chars);
const LINES = ['안녕하세요', '늑대 어디 있어요?', '같이 사냥해요', 'ㅋㅋ', '물약 남는 분?', '렙업!', 'hello', '잿빛 송곳니 봤어요?'];

// ---------- navigation: A* on a 0.5 m walkability grid (body clearance baked in) ----------
const NC = 0.5, NW = Math.ceil(col.W * col.c / NC), NH = Math.ceil(col.H * col.c / NC), walk = new Uint8Array(NW * NH);
for (let j = 0; j < NH; j++) for (let i = 0; i < NW; i++) walk[j * NW + i] = col.blocked(col.x0 + (i + 0.5) * NC, col.z0 + (j + 0.5) * NC, 0.32) ? 0 : 1;
const cellOf = (x, z) => Math.floor((z - col.z0) / NC) * NW + Math.floor((x - col.x0) / NC);
const gScore = new Float32Array(NW * NH), came = new Int32Array(NW * NH), seen = new Uint32Array(NW * NH);
let searchNo = 0;
function nearestWalkable(c) {
  if (walk[c]) return c;
  const ci = c % NW, cj = (c / NW) | 0;
  for (let r = 1; r < 12; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) { const i = ci + di, j = cj + dj; if (i >= 0 && j >= 0 && i < NW && j < NH && walk[j * NW + i]) return j * NW + i; }
  return -1;
}
function findPath(ax, az, bx, bz) {
  const s = nearestWalkable(cellOf(ax, az)), g = nearestWalkable(cellOf(bx, bz));
  if (s < 0 || g < 0) return null;
  const no = ++searchNo, gi = g % NW, gj = (g / NW) | 0, heap = [], h = c => { const di = Math.abs(c % NW - gi), dj = Math.abs(((c / NW) | 0) - gj); return Math.max(di, dj) + 0.414 * Math.min(di, dj); };
  const push = (c, f) => { heap.push([f, c]); let i = heap.length - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
  const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top[1]; };
  seen[s] = no; gScore[s] = 0; came[s] = -1; push(s, h(s));
  let steps = 0;
  while (heap.length && steps++ < 400000) {
    const c = pop(); if (c === g) break;
    const ci = c % NW, cj = (c / NW) | 0;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      if (!di && !dj) continue; const i = ci + di, j = cj + dj; if (i < 0 || j < 0 || i >= NW || j >= NH) continue;
      const n = j * NW + i; if (!walk[n] || (di && dj && (!walk[cj * NW + i] || !walk[j * NW + ci]))) continue;
      const ng = gScore[c] + (di && dj ? 1.414 : 1);
      if (seen[n] === no && gScore[n] <= ng) continue;
      seen[n] = no; gScore[n] = ng; came[n] = c; push(n, ng + h(n));
    }
  }
  if (seen[g] !== no) return null;
  const out = []; for (let c = g; c >= 0; c = came[c]) out.push([col.x0 + (c % NW + 0.5) * NC, col.z0 + (((c / NW) | 0) + 0.5) * NC]);
  out.reverse();
  return out.filter((_, i) => i % 3 === 0 || i === out.length - 1);   // thin waypoints
}

// ---------- stats ----------
const T = { bytes: 0, msgs: 0, types: {}, errs: {}, fixes: 0, disconnects: 0, connected: 0, welcomed: 0, kills: 0, deaths: 0, chats: 0, sent: 0, rtt: [] };

class Bot {
  constructor(i) {
    this.i = i; this.name = 'bot' + i; this.ch = CHARS[i % CHARS.length]; this.cls = R.chars[this.ch];
    this.state = { ents: new Map() }; this.id = 0; this.path = null; this.tgt = 0; this.nextAtk = 0; this.deadT = 0; this.alive = true;
    const ws = this.ws = new WebSocket(URL);
    ws.on('open', () => { T.connected++; this.send({ t: 'hello', name: this.name, ch: this.ch, cls: this.cls, ver: PR.version }); });
    ws.on('message', d => this.onMsg(d));
    ws.on('close', () => { if (this.alive) T.disconnects++; this.alive = false; clearInterval(this.timer); });
    ws.on('error', e => { T.errs['ws:' + (e.code || e.message)] = (T.errs['ws:' + (e.code || e.message)] || 0) + 1; });
  }
  send(o) { if (this.ws.readyState === 1) { this.ws.send(JSON.stringify(o)); T.sent++; } }
  onMsg(d) {
    T.bytes += d.length; T.msgs++;
    const m = JSON.parse(d); T.types[m.t] = (T.types[m.t] || 0) + 1;
    if (m.t === 'welcome') { T.welcomed++; this.id = m.id; this.me = m.you; this.x = m.you.x; this.z = m.you.z; this.timer = setInterval(() => this.step(), 100); }
    else if (m.t === 'snap') {
      PR.applySnap(this.state, m);
      if (m.me) Object.assign(this.me, m.me);
      for (const e of m.ev || []) { if (e[0] === 'kill') T.kills++; if (e[0] === 'k' && e[1] === this.id) { T.deaths++; this.deadT = Date.now(); } }
    } else if (m.t === 'fix') { T.fixes++; this.x = m.x / 100; this.z = m.z / 100; this.path = null; }
    else if (m.t === 'err') T.errs[m.c] = (T.errs[m.c] || 0) + 1;
    else if (m.t === 'pong') T.rtt.push(Date.now() - m.c);
  }
  // 10 Hz brain
  step() {
    const me = this.me, now = Date.now() / 1000;
    if (this.deadT) { if (Date.now() - this.deadT > 2000) { this.deadT = 0; this.send({ t: 'rv' }); } return; }
    if (Math.random() < 0.01) this.send({ t: 'ping', c: Date.now() });
    if (Math.random() < 1 / 300) { T.chats++; this.send({ t: 'chat', m: LINES[(Math.random() * LINES.length) | 0] + ' ' + ((Math.random() * 100) | 0), g: Math.random() < 0.2 ? 1 : 0 }); }
    if (me.hp < me.mhp * 0.4 && (me.inv.pot || 0) > 0 && Math.random() < 0.3) this.send({ t: 'use', item: 'pot' });
    // pick a live wolf nearby
    let tgt = this.state.ents.get(this.tgt);
    if (!tgt || tgt.f[PR.F.fl] & PR.FL.dead) {
      tgt = null; let bd = 14;
      for (const e of this.state.ents.values()) if (e.kind === PR.KIND.mob && !(e.f[PR.F.fl] & PR.FL.dead)) { const d = Math.hypot(e.f[0] / 100 - this.x, e.f[1] / 100 - this.z); if (d < bd) { bd = d; tgt = e; } }
      this.tgt = tgt ? tgt.id : 0; if (tgt) this.path = null;
    }
    const spd = me.spd * 0.95 * 0.1, C = R.classes[this.cls];
    let gx, gz;
    if (tgt) {
      const tx = tgt.f[0] / 100, tz = tgt.f[1] / 100, d = Math.hypot(tx - this.x, tz - this.z), reach = C.range ? C.range - 0.5 : 1.7;
      if (d <= reach) {
        if (now >= this.nextAtk) {
          const s1 = C.sk.s1;
          if (me.mp > s1.mp + 30 && Math.random() < 0.25) this.send({ t: 'sk', id: 's1', k: tgt.id });
          else this.send({ t: 'atk', id: tgt.id });
          this.nextAtk = now + me.aint + 0.05;
        }
        return;
      }
      if (!this.path) { gx = tx; gz = tz; }
    }
    if (!this.path || !this.path.length) {
      if (gx === undefined) { const h = huntSpots[(Math.random() * huntSpots.length) | 0]; gx = h[0] + (Math.random() - 0.5) * 8; gz = h[1] + (Math.random() - 0.5) * 8; }
      this.path = findPath(this.x, this.z, gx, gz);
      if (!this.path) return;
    }
    // follow the path
    let left = spd;
    while (left > 0 && this.path.length) {
      const [wx, wz] = this.path[0], dx = wx - this.x, dz = wz - this.z, d = Math.hypot(dx, dz);
      if (d <= left) { this.x = wx; this.z = wz; left -= d; this.path.shift(); }
      else { this.x += dx / d * left; this.z += dz / d * left; left = 0; }
      this.d = ((Math.round(Math.atan2(dx, dz) / (Math.PI / 4)) % 8) + 8) % 8;
    }
    this.send({ t: 'mv', x: Math.round(this.x * 100), z: Math.round(this.z * 100), d: this.d || 0, a: 1 });
  }
}

async function health() { try { return await (await fetch(HTTP)).json(); } catch (e) { return null; } }

async function main() {
  let child = null;
  if (SPAWN) {
    child = spawn(process.execPath, [path.join(__dirname, '../src/index.js')], { env: Object.assign({}, process.env, { PORT: String(PORT), STORE: 'memory', MAX_PLAYERS: String(N + 10), CHANNEL_CAP: String(Math.max(N + 10, 150)) }), stdio: ['ignore', 'inherit', 'inherit'] });
    for (let i = 0; i < 50 && !(await health()); i++) await new Promise(r => setTimeout(r, 100));
  }
  const h0 = await health();
  if (!h0) { console.error('server not reachable at ' + HTTP); process.exit(1); }
  console.log(`bots: ${N} -> ${URL} for ${DUR}s`);
  const bots = [];
  for (let i = 0; i < N; i++) { bots.push(new Bot(i)); await new Promise(r => setTimeout(r, RAMP)); }
  const t0 = Date.now(), b0 = T.bytes, m0 = T.msgs, h1 = await health();
  await new Promise(r => setTimeout(r, DUR * 1000));
  const secs = (Date.now() - t0) / 1000, h2 = await health();
  const live = bots.filter(b => b.alive).length;
  for (const b of bots) { b.alive = false; b.ws.close(); }
  const kbps = (T.bytes - b0) / secs / N / 1024, mps = (T.msgs - m0) / secs / N;
  const rtt = T.rtt.sort((a, b) => a - b), pct = q => rtt.length ? rtt[Math.min(rtt.length - 1, Math.floor(q * rtt.length))] : '-';
  const res = {
    bots: N, seconds: +secs.toFixed(1), welcomed: T.welcomed, liveAtEnd: live, disconnects: T.disconnects,
    serverPlayers: h2.players, zones: h2.zones,
    tickAvgMs: +((h2.tickTotalMs - h1.tickTotalMs) / Math.max(1, h2.ticks - h1.ticks)).toFixed(3), tickMaxMs: h2.tickMaxAll, tickOverruns: h2.overruns,
    perClientOutKBps: +kbps.toFixed(2), perClientMsgsPerSec: +mps.toFixed(2), serverOutKBpsTotal: +((h2.net.bytesOut - h1.net.bytesOut) / secs / 1024).toFixed(1),
    clientMsgsPerSecTotal: +((h2.net.msgsIn - h1.net.msgsIn) / secs).toFixed(1),
    msgTypes: T.types, fixes: T.fixes, errors: T.errs, kills: T.kills, deaths: T.deaths, chats: T.chats, rttMs: { p50: pct(0.5), p95: pct(0.95), n: rtt.length },
    serverRssMB: null,
  };
  if (child) { try { res.serverRssMB = +(require('fs').readFileSync(`/proc/${child.pid}/status`, 'utf8').match(/VmRSS:\s+(\d+)/)[1] / 1024).toFixed(1); } catch (e) { /* non-Linux */ } }
  console.log(JSON.stringify(res, null, 2));
  if (child) child.kill('SIGTERM');
  setTimeout(() => process.exit(0), 300);
}

main();
