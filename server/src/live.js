'use strict';
// Live world (WebSocket /live): who is where, what they look like, and chat — for every map and dungeon of a realm.
// The whole game world, dungeons included, is one coordinate space per realm (portals are teleports inside it), so each
// realm is one room and a spatial grid decides who sees whom. Positions come from the clients for now (stage 2);
// monsters, combat and rewards move to the server in stage 3.
//
// client -> server                                         server -> client
//   hi   {tok, cid, v, x, z, d, ap:{lk,ly,lv,ttl,gd}}        ok   {id, nm, n}          joined (n = players on this realm)
//   mv   {x, z, d, a}    position (cm), direction 0-7, anim   s    {a, u, r}            players coming into view / moving / leaving
//   ap   {lk, ly, lv, ttl, gd}  look / level / title / guild    a: [id, nm, ap, x, z, d, a]   u: [id, x, z, d, a]   r: [id]
//   chat {c, m, to}  c 0 nearby · 1 whole realm · 2 whisper    chat {c, n, m, to}
//   ping {c}                                                 cnt  {n}   pong {c}   err {c}   bye {c}
const { encode, decode } = require('./codec');
const { Bucket } = require('./ratelimit');

const VERSION = 1;
const CELL = 40;                 // m, grid cell
const VIEW_X = 56, VIEW_Z = 72;  // m, half extents of what a client draws (a little over the screen at the widest zoom)
const MAX_SEEN = 80;             // nearest players sent to one client
const SAY_R = 30;                // m, "nearby" chat reach
const CHAT_CTRL = /[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e]/g;
const CHAT_MAX = 80;
const LOOK_RE = /^[a-z0-9_]{1,24}$/, ITEM_RE = /^[A-Za-z0-9_]{1,40}$/;
const ANIMS = 64;            // anim code (3 bits) + attack count (3 bits)

const cleanAp = (a, ch) => {
  a = a && typeof a === 'object' ? a : {};
  const ly = Array.isArray(a.ly) ? a.ly.filter(s => typeof s === 'string' && ITEM_RE.test(s)).slice(0, 4) : [];
  return { lk: typeof a.lk === 'string' && LOOK_RE.test(a.lk) ? a.lk : ch, ly, lv: Math.max(1, Math.min(999, a.lv | 0)),
    ttl: typeof a.ttl === 'string' && ITEM_RE.test(a.ttl) ? a.ttl : '', gd: typeof a.gd === 'string' ? a.gd.replace(CHAT_CTRL, '').slice(0, 12) : '' };
};
const num = (v, lim) => Number.isFinite(v) && Math.abs(v) < lim ? Math.round(v) : null;

class Realm {
  constructor(id) { this.id = id; this.ps = new Map(); this.grid = new Map(); }
  key(x, z) { return Math.floor(x / CELL) + ',' + Math.floor(z / CELL); }
  place(p) { const k = this.key(p.x / 100, p.z / 100); if (k === p.cell) return; if (p.cell) this.unplace(p); p.cell = k; let s = this.grid.get(k); if (!s) this.grid.set(k, s = new Set()); s.add(p); }
  unplace(p) { const s = this.grid.get(p.cell); if (s) { s.delete(p); if (!s.size) this.grid.delete(p.cell); } p.cell = null; }
  near(p, hx, hz) {
    const x = p.x / 100, z = p.z / 100, out = [];
    const cx0 = Math.floor((x - hx) / CELL), cx1 = Math.floor((x + hx) / CELL), cz0 = Math.floor((z - hz) / CELL), cz1 = Math.floor((z + hz) / CELL);
    for (let cx = cx0; cx <= cx1; cx++) for (let cz = cz0; cz <= cz1; cz++) { const s = this.grid.get(cx + ',' + cz); if (!s) continue;
      for (const q of s) if (q !== p && Math.abs(q.x / 100 - x) <= hx && Math.abs(q.z / 100 - z) <= hz) out.push(q); }
    return out;
  }
}

class Live {
  constructor({ cfg, db, ipOf }) {
    this.cfg = cfg; this.db = db; this.ipOf = ipOf;
    this.realms = new Map(); this.byAcc = new Map(); this.byName = new Map(); this.all = new Set(); this.nextId = 1; this.tk = 0;
    this.stats = { joins: 0, msgs: 0, chat: 0, out: 0 };
    this.tickT = setInterval(() => this.tick(), 100); this.tickT.unref && this.tickT.unref();
    this.cntT = setInterval(() => this.counts(), 10000); this.cntT.unref && this.cntT.unref();
  }
  // where a character stands now (metres), if it is connected: the API checks kills and pickups against it
  posOf(cid) { for (const p of this.all) if (p.id && p.cid === cid) return [p.x / 100, p.z / 100]; return null; }
  realm(id) { let r = this.realms.get(id); if (!r) this.realms.set(id, r = new Realm(id)); return r; }

  // a new socket (already upgraded): it has HELLO_TIMEOUT to say hi
  conn(ws, ip) {
    const now = Date.now() / 1000, c = this.cfg;
    const p = { ws, ip, id: 0, acc: null, cid: null, nm: '', realm: null, x: 0, z: 0, d: 0, a: 0, ap: null, mv: 0, av: 0, cell: null, seen: new Map(),
      last: now, alive: true, bucket: new Bucket(c.MSG_RATE || 30, c.MSG_BURST || 60, now), chat: new Bucket(1, 4, now), shout: new Bucket(0.2, 2, now), lastChat: '', drops: 0 };
    this.all.add(p);
    p.helloT = setTimeout(() => { if (!p.id) ws.close(4001, 'hello timeout'); }, (c.HELLO_TIMEOUT_S || 10) * 1000);
    ws.on('pong', () => { p.alive = true; });
    ws.on('message', (data, bin) => this.onMsg(p, data, bin));
    ws.on('close', () => this.leave(p));
    ws.on('error', () => {});
  }
  send(p, o) { const ws = p.ws; if (ws.readyState !== 1) return; if (ws.bufferedAmount > (1 << 20)) { ws.terminate(); return; } const s = encode(o); ws.send(s); this.stats.out += s.length; }
  err(p, c) { this.send(p, { t: 'err', c }); }

  onMsg(p, data, bin) {
    const now = Date.now() / 1000; p.last = now; this.stats.msgs++;
    if (!p.bucket.take(now)) { if (++p.drops > 200) p.ws.close(4008, 'rate'); return; }
    const m = bin ? null : decode(data); if (!m) return this.err(p, 'bad_msg');
    if (m.t === 'ping') return this.send(p, { t: 'pong', c: m.c });
    if (!p.id) { if (m.t === 'hi' && !p.joining) this.hello(p, m); else this.err(p, 'hello_first'); return; }
    if (m.t === 'mv') {
      const x = num(m.x, 1e8), z = num(m.z, 1e8); if (x == null || z == null) return;
      p.x = x; p.z = z; p.d = (m.d | 0) & 7; p.a = Math.max(0, Math.min(ANIMS - 1, m.a | 0)); p.mv++; p.realm.place(p); return;
    }
    if (m.t === 'ap') { p.ap = cleanAp(m, p.ap.lk); p.av++; return; }
    if (m.t === 'chat') return this.chat(p, m, now);
  }

  hello(p, m) {
    if (m.v !== VERSION) return this.err(p, 'version');
    const acc = this.db.auth(m.tok); if (!acc) return this.err(p, 'auth');
    const row = typeof m.cid === 'string' ? this.db.char(m.cid) : null; if (!row || row.acc !== acc) return this.err(p, 'no_char');
    // one character per account in the world: the older connection makes way
    const old = this.byAcc.get(acc); if (old) { this.send(old, { t: 'bye', c: 'dup' }); old.ws.close(4009, 'dup'); this.leave(old); }
    clearTimeout(p.helloT);
    p.id = this.nextId++; p.acc = acc; p.cid = row.cid; p.nm = row.nm; p.realm = this.realm(row.srv);
    p.x = num(m.x, 1e8) || 0; p.z = num(m.z, 1e8) || 0; p.d = (m.d | 0) & 7; p.ap = cleanAp(m.ap, row.ch);
    p.realm.ps.set(p.id, p); p.realm.place(p); this.byAcc.set(acc, p); this.byName.set(row.srv + ':' + row.nm.toLowerCase(), p); this.stats.joins++;
    this.send(p, { t: 'ok', id: p.id, nm: p.nm, n: p.realm.ps.size });
  }

  leave(p) {
    if (!this.all.delete(p)) return; clearTimeout(p.helloT); if (!p.id) return;
    const r = p.realm; r.ps.delete(p.id); r.unplace(p);
    if (this.byAcc.get(p.acc) === p) this.byAcc.delete(p.acc);
    const k = r.id + ':' + p.nm.toLowerCase(); if (this.byName.get(k) === p) this.byName.delete(k);
    for (const q of r.ps.values()) if (q.seen.delete(p.id)) (q.gone || (q.gone = [])).push(p.id);
  }

  chat(p, m, now) {
    const text = typeof m.m === 'string' ? m.m.replace(CHAT_CTRL, '').trim().slice(0, CHAT_MAX) : '';
    if (!text) return this.err(p, 'bad_args');
    const c = m.c === 1 || m.c === 2 ? m.c : 0;
    if (text === p.lastChat && c !== 2) return this.err(p, 'flood');
    if (!p.chat.take(now) || (c === 1 && !p.shout.take(now))) return this.err(p, c === 1 ? 'shout' : 'flood');
    p.lastChat = text; this.stats.chat++;
    if (c === 2) {
      const to = typeof m.to === 'string' ? m.to.trim().toLowerCase() : '', q = this.byName.get(p.realm.id + ':' + to);
      if (!q) return this.err(p, 'no_target');
      const o = { t: 'chat', c: 2, n: p.nm, to: q.nm, m: text }; this.send(q, o); if (q !== p) this.send(p, o); return;
    }
    const o = { t: 'chat', c, n: p.nm, m: text };
    if (c === 1) { for (const q of p.realm.ps.values()) this.send(q, o); return; }
    this.send(p, o); for (const q of p.realm.near(p, SAY_R, SAY_R)) this.send(q, o);
  }

  // 10 Hz: each client gets who came into its view, who moved, who left
  tick() {
    this.tk++;
    for (const r of this.realms.values()) for (const p of r.ps.values()) {
      let vis = r.near(p, VIEW_X, VIEW_Z);
      if (vis.length > MAX_SEEN) { const x = p.x, z = p.z; vis.sort((a, b) => ((a.x - x) ** 2 + (a.z - z) ** 2) - ((b.x - x) ** 2 + (b.z - z) ** 2)); vis.length = MAX_SEEN; }
      const A = [], U = [], R = p.gone || []; p.gone = null; const now = new Set();
      for (const q of vis) { now.add(q.id); const s = p.seen.get(q.id);
        if (!s || s.av !== q.av) { A.push([q.id, q.nm, q.ap, q.x, q.z, q.d, q.a]); p.seen.set(q.id, { mv: q.mv, av: q.av }); }
        else if (s.mv !== q.mv) { U.push([q.id, q.x, q.z, q.d, q.a]); s.mv = q.mv; } }
      if (p.seen.size > now.size) for (const id of p.seen.keys()) if (!now.has(id)) { p.seen.delete(id); R.push(id); }
      if (A.length || U.length || R.length) { const o = { t: 's', tk: this.tk }; if (A.length) o.a = A; if (U.length) o.u = U; if (R.length) o.r = R; this.send(p, o); }
    }
  }
  counts() { for (const r of this.realms.values()) { const o = { t: 'cnt', n: r.ps.size }; for (const p of r.ps.values()) this.send(p, o); } }
  heartbeat(idleS) {
    const now = Date.now() / 1000;
    for (const p of this.all) { if (!p.alive || now - p.last > idleS) { p.ws.terminate(); continue; } p.alive = false; try { p.ws.ping(); } catch (e) {} }
  }
  health() { let n = 0; for (const r of this.realms.values()) n += r.ps.size; return { live: n, liveRealms: Object.fromEntries([...this.realms].map(([k, r]) => [k, r.ps.size])) }; }
  close() { clearInterval(this.tickT); clearInterval(this.cntT); for (const p of this.all) p.ws.close(1001, 'server shutdown'); }
}

module.exports = { Live, VERSION };
