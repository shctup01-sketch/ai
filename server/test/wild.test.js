'use strict';
// Stage 3 combat: the realm's monsters run on the server. Terrain, spawns at the offline sites, shared HP,
// hits bounded by reach and size, monster attacks, and kill tickets that the kill op turns into EXP and drops.
const test = require('node:test');
const E = require('../src/econ');
const assert = require('node:assert');
const http = require('http');
const WebSocket = require('ws');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Live, VERSION } = require('../src/live');
const { Tickets } = require('../src/tickets');
const { Terrain } = require('../src/terrain');
const { ground, START, FIELD } = require('./ground');   // the tests of the rules stand on a small ground of their own; only those about the real map read it
const { Wild } = require('../src/wild');

const ter = ground;

test('wild: the squares round many hunters far from each other are worked out once, and go a minute after the last of them left', () => {
  const T = ter(); let t = 1e12, made = 0; const w = new Wild(T, { now: () => t, R: () => 0.5, salt: 's' }), room = w.room; w.room = function (x, z) { made++; return room.call(this, x, z); };
  const ps = []; for (let i = 0; i < 15; i++) for (let j = 0; j < 15; j++) ps.push({ id: ps.length + 1, x: (300 + i * 150) * 100, z: (300 + j * 120) * 100, fillT: 0 });
  w.scan(ps); const n = w.cells.size, first = made; assert.ok(n > 4000, 'squares ' + n); assert.ok(first > 0);
  for (let k = 0; k < 40; k++) { t += 500; w.scan(ps); } assert.equal(made, first, 'none worked out again'); assert.equal(w.cells.size, n);
  w.mobs.clear(); for (const c of w.cells.values()) for (const s of c.s) s.mob = null; const one = [ps[0]]; for (let k = 0; k < 150; k++) { t += 500; w.scan(one); } assert.ok(w.cells.size < 100, 'left ' + w.cells.size);
});

test('terrain: every block kept says of each cell what its picture says; all fit in less than 45 MB; none is read twice', () => {
  const fs = require('fs'), path = require('path'), { readPng } = require('../src/png'), { REGION } = require('../src/region'), T = new Terrain(), W = path.join(__dirname, '../../rpg/world'), all = Object.keys(T.world.blocks); let n = 0; const rd = T.read; T.read = function (k) { n++; return rd.call(this, k); };
  while (T.warm()); assert.equal(n, all.length); assert.equal(T.blk.size, all.length); let sum = 0, wide = 0; for (const b of T.blk.values()) { sum += b.P.length; wide += b.w; } assert.ok(sum < 45 * 1048576, 'bytes ' + sum);
  const pick = all.filter((k, i) => i % 40 === 0).concat(all.find(k => { const [i, j] = k.split('_').map(Number); return T.block(i, j).w; }) || []);
  for (const k of pick) { const [bi, bj] = k.split('_').map(Number), p = readPng(fs.readFileSync(path.join(W, `d_${REGION.file(T.world, k)}.png`))), q = T.world.blocks[k][2], H = q && q.reg && T.world.reg[q.reg], zn = g => H ? REGION.zones(H, [g], q.mix)[0] : g; let bad = 0;
    for (let c = 0; c < 262144; c += 7) { const x = bi * 256 + (c % 512) / 2 + 0.25, z = bj * 256 + (c >> 9) / 2 + 0.25, r = p.px[c * p.ch], g = p.px[c * p.ch + 1]; if (T.red(x, z) !== r || T.wBlocked(x, z) !== !!(r & 1) || T.zoneAt(x, z) !== (T.world.zones[zn(g) - 1] || null)) bad++; } assert.equal(bad, 0, k); }
  assert.equal(n, all.length, 'none read again'); assert.equal(T.red(-9e5, 9e5), -1); assert.equal(T.wBlocked(NaN, 0), true); assert.equal(T.blk.size, all.length, 'nothing is kept for places outside the world');
});

test('terrain: the start is open ground, walls are blocked, paths go round', () => {
  const T = ter();
  assert.equal(T.blocked(...START, 0.3), false, 'the start is free'); assert.equal(T.zoneAt(...START).k, 1); assert.equal(T.zoneAt(...FIELD).k, 0);
  assert.equal(T.clearLine(15, 3.96, 27, 3.96), false, 'a wall between'); const w = T.findPath(15, 3.96, 27, 3.96); assert.ok(w && w.length > 1, 'round it'); assert.deepEqual(w.filter(q => T.blocked(q[0], q[1], 0.2)), []);
  const R = new Terrain(), at = R.start(); assert.equal(R.blocked(at[0], at[1], 0.3), false, 'and on the real map'); let n = 0; for (let i = 0; i < 400; i++) if (R.blocked(at[0] - 10 + (i % 20), at[1] - 10 + (i / 20 | 0), 0.3)) n++; assert.ok(n < 200, 'most of the ground round it is open');
});

test('tickets: one use, owner only', () => {
  const K = new Tickets(), tk = K.add('c1', { t: 'rat' });
  assert.equal(K.take('c2', tk), null); assert.equal(K.take('c1', tk).t, 'rat'); assert.equal(K.take('c1', tk), null);
});

test('wild: sites near a player fill in, a hit takes HP, the top damage dealer gets the kill', () => {
  let got = null; const W = new Wild(ter(), { ticket: (cid, k) => { got = [cid, k]; return 'x'; } });
  const p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {} }, q = { cid: 'b', x: -9504, z: 5544, def: {} };
  W.tick(0.1, [p, q]); const L = W.near(p); assert.ok(L.length > 0, 'monsters near the young fields');
  const m = L[0]; W.hurt(q, m, 1, 0, 0); W.hurt(p, m, m.hp, 0, 0); assert.equal(m.dead, 1); assert.equal(got[0], 'a'); assert.equal(got[1].t, m.type);
});

async function boot() {
  const db = new Db(':memory:'), tickets = new Tickets(), live = new Live({ cfg: {}, db, tickets, terrain: ter() }), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4', live });
  const wss = new WebSocket.Server({ noServer: true }), srv = http.createServer((req, res) => { if (!api.handle(req, res)) { res.writeHead(404); res.end(); } });
  srv.on('upgrade', (req, sock, head) => wss.handleUpgrade(req, sock, head, ws => live.conn(ws, '1.1.1.1')));
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const port = srv.address().port, url = `ws://127.0.0.1:${port}/live`;
  const acct = async (id, nm) => { const r = await db.register(id, 'abc123'); const c = db.createChar(id, 'draen', 'knight_m', nm, { lv: 30 }, 30); return { tok: r.tok, cid: c.cid }; };
  const op = async (a, o, arg) => { const r = await fetch(`http://127.0.0.1:${port}/api/op/${a.cid}`, { method: 'POST', headers: { 'content-type': 'application/json', authorization: 'Bearer ' + a.tok }, body: JSON.stringify({ op: o, a: arg }) }); return r.json(); };
  // fresh: 1 = a character the server has never seen (else: as if the server last saw them at x, z - a character starts where the server knows it to be)
  const join = (a, x, z, fresh) => new Promise((ok, no) => { if (!fresh && !live.lastPos.has(a.cid)) live.lastPos.set(a.cid, [x, z]); const ws = new WebSocket(url), box = [];
    ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no);
    ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: a.tok, cid: a.cid, x, z, ap: { lk: 'knight_m', ly: [], lv: 30 } })));
    const c = { ws, box, send: o => ws.send(JSON.stringify(o)), wait: async (f, ms = 3000) => { const t = Date.now(); for (;;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; if (Date.now() - t > ms) return null; await new Promise(r => setTimeout(r, 20)); } } };
    c.wait(m => m.t === 'ok' || m.t === 'err').then(m => m && m.t === 'ok' ? ok(Object.assign(c, { id: m.id, wild: m.wild })) : no(new Error('join ' + JSON.stringify(m)))); });
  // put a player somewhere on the server's side (a test standing in for walking there)
  const put = (c, x, z) => { for (const r of live.realms.values()) for (const q of r.ps.values()) if (q.id === c.id) { q.x = x; q.z = z; r.place(q); } };
  return { live, acct, join, op, put, stop: () => { live.close(); wss.close(); srv.close(); api.close(); db.close(); } };
}

test('live: two players see the same monster and HP; the killer gets a ticket that pays once', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('aaaa', '가나'), kb = await B.acct('bbbb', '다라');
    const a = await B.join(ka, -9504, 5544), b = await B.join(kb, -9404, 5544); assert.equal(a.wild, 1);
    const sa = await a.wait(m => m.t === 's' && m.ma), sb = await b.wait(m => m.t === 's' && m.ma); assert.ok(sa && sb, 'both are shown monsters');
    const row = sa.ma.find(r => sb.ma.some(q => q[0] === r[0])); assert.ok(row, 'the same monster for both');
    const [id, type, mx, mz] = row;
    // out of reach: nothing
    B.put(a, mx + 4000, mz); a.send({ t: 'mv', x: mx + 4000, z: mz, d: 0, a: 0 }); await new Promise(r => setTimeout(r, 150)); a.send({ t: 'h', L: [[id, 5]] }); await new Promise(r => setTimeout(r, 150));
    assert.equal(B.live.realms.get('draen').wild.mobs.get(id).by.size, 0, 'a hit from 40 m away does nothing');
    B.put(a, mx + 100, mz); a.send({ t: 'mv', x: mx + 100, z: mz, d: 0, a: 0 }); await new Promise(r => setTimeout(r, 150));
    a.send({ t: 'h', L: [[id, 3]] });
    const hu = await b.wait(m => m.t === 's' && m.mu && m.mu.some(r => r[0] === id && r[5] < row[6])); assert.ok(hu, 'b sees the HP a took');
    a.send({ t: 'h', L: [[id, 1e9]] });   // clamped to the hit size; keep hitting until it dies
    let k = null; for (let i = 0; i < 40 && !k; i++) { a.send({ t: 'h', L: [[id, 1e9]] }); k = await a.wait(m => m.t === 'kill' && m.id === id, 150); }
    assert.ok(k && k.tk, 'killer gets a ticket'); assert.equal(k.ty, type);
    assert.equal(await b.wait(m => m.t === 'kill', 200), null, 'the other player does not');
    const r1 = await B.op(ka, 'kill', { k: [{ tk: k.tk, t: 'boss' }] }); assert.ok(r1.r.k[0].exp > 0, JSON.stringify(r1));
    const r2 = await B.op(ka, 'kill', { k: [{ tk: k.tk }] }); assert.equal(r2.r.k[0].no, 'ticket', 'a ticket pays once');
    const r3 = await B.op(ka, 'kill', { k: [{ t: type, x: mx / 100, z: mz / 100 }] }); assert.equal(r3.r.k[0].no, 'ticket', 'no ticket, no kill');
    const r4 = await B.op(kb, 'kill', { k: [{ tk: k.tk }] }); assert.equal(r4.r.k[0].no, 'ticket');
    a.ws.close(); b.ws.close();
  } finally { B.stop(); }
});

test('live: a monster that sees a player attacks them', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('cccc', '마바'), a = await B.join(ka, -9504, 5544);
    const W = B.live.realms.get('draen').wild; await a.wait(m => m.t === 's' && m.ma);
    const m = [...W.mobs.values()][0]; m.T = Object.assign({}, m.T, { aggro: 6, at: [100, 300], dmg: [1, 2, 0] });
    a.send({ t: 'df', ac: 10, ev: 0, dr: 0, mr: 0 }); B.put(a, Math.round(m.x * 100) + 120, Math.round(m.z * 100)); a.send({ t: 'mv', x: Math.round(m.x * 100) + 120, z: Math.round(m.z * 100), d: 0, a: 1 });
    assert.ok(await a.wait(x => x.t === 's' && x.mu && x.mu.some(r => r[0] === m.id && r[7] === 1 && !r[6]), 8000), 'the client is told that it is after somebody'); assert.equal(W.row(m)[8] & 8, 8);
    const h = await a.wait(x => x.t === 'mh' && x.id === m.id, 8000); assert.ok(h, 'player is attacked'); assert.ok(h.v >= 0 && h.k === 'melee' || h.k === 'arrow' || h.k === 'fire');
    a.ws.close();
  } finally { B.stop(); }
});

test('wild: the dragon roars first, then claws, sweeps its tail or breathes fire on everyone in front', () => {
  const W = new Wild(ter(), {}), p = { cid: 'a', x: 0, z: 0, def: {} }, s = { x: -9.9, z: 3.96, type: 'draen', ready: 0, mob: null, k: 'd', boss: 1 };
  const m = W.spawn(s); p.x = Math.round((m.x + 3) * 100); p.z = Math.round(m.z * 100); m.st = 'chase'; m.tgt = p;
  const kinds = new Set(), avs = new Set(); let hits = 0;
  for (let i = 0; i < 3000; i++) { for (const [q, , v, k] of W.tick(0.1, [p])) { kinds.add(k); if (v > 0) hits++; } if (m.av) avs.add(m.av); p.x = Math.round((m.x + 3) * 100); p.z = Math.round(m.z * 100); }
  assert.ok(avs.has('skill') && avs.has('breath') && avs.has('claw') && avs.has('tail'), [...avs].join()); assert.ok(kinds.has('drag')); assert.ok(hits > 10);
});

test('live: a pet that strikes draws the monster, which then bites the pet; a client that heals past the server is put down', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('pppp', '소환'), a = await B.join(ka, -9504, 5544); const sa = await a.wait(m => m.t === 's' && m.ma);
    for (const q of B.live.realms.get('draen').ps.values()) { q.jobS = 'd'; q.skl = new Set(['n_wolf']); }   /* a druid who learned the wolf (summons are theirs alone) */
    const W = B.live.realms.get('draen').wild, m = [...W.mobs.values()][0]; m.T = Object.assign({}, m.T, { at: [100, 300], dmg: [1, 2, 0] });
    const mx = Math.round(m.x * 100), mz = Math.round(m.z * 100);
    B.put(a, mx + 300, mz); a.send({ t: 'mv', x: mx + 300, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); a.send({ t: 'pt', L: [[0, mx + 100, mz]] }); await new Promise(r => setTimeout(r, 150));
    a.send({ t: 'h', L: [[m.id, 1, 0, 0, 0, 0]] }); await new Promise(r => setTimeout(r, 150));
    assert.ok(m.tgt && m.tgt.pet, 'the pet drew it');
    const h = await a.wait(x => x.t === 'mh' && x.pt === 0, 6000); assert.ok(h, 'the monster went for the pet');
    // the monster hits the player hard; the client keeps saying it has full HP
    const p = [...B.live.realms.get('draen').ps.values()][0]; a.send({ t: 'pt', L: [] }); await new Promise(r => setTimeout(r, 100));
    for (let i = 0; i < 6; i++) { p.hpE -= 100; a.send({ t: 'mv', x: mx + 300 + i, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); await new Promise(r => setTimeout(r, 60)); }
    const d = await a.wait(x => x.t === 'hp' && x.v === 0, 2000); assert.ok(d, 'put down'); assert.ok(p.dead);
    a.send({ t: 'h', L: [[m.id, 5]] }); await new Promise(r => setTimeout(r, 100)); assert.equal(m.by.get(ka.cid), 1, 'no hits while down');
    a.send({ t: 'mv', x: mx + 400, z: mz, d: 0, a: 5, f: 1, h: 0, hm: 100 }); await new Promise(r => setTimeout(r, 60)); a.send({ t: 'mv', x: mx + 400, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); await new Promise(r => setTimeout(r, 100));
    assert.ok(!p.dead && !p.down, 'back up after the client showed it down');
    a.ws.close();
  } finally { B.stop(); }
});

test('live: a walk into a wall is refused and the player put back; a jump is let through', async () => {
  const B = await boot();
  try {
    const T = ter(); let wx = null; for (let d = 0.5; d < 60; d += 0.25) if (T.blocked(-9.9 + d, 3.96, 0.05)) { wx = -9.9 + d; break; } assert.ok(wx, 'a wall east of the spawn');
    const ka = await B.acct('wwww', '벽꾼'), a = await B.join(ka, Math.round((wx - 1) * 100), 396); await a.wait(m => m.t === 's', 800);
    a.send({ t: 'mv', x: Math.round((wx + 0.3) * 100), z: 396, d: 2, a: 1 }); const back = await a.wait(m => m.t === 'pos'); assert.ok(back); assert.equal(back.x, Math.round((wx - 1) * 100));
    a.send({ t: 'mv', x: -990, z: 396, d: 0, a: 0 }); assert.equal(await a.wait(m => m.t === 'pos', 300), null, 'a jump to the start (waking up, return scroll) passes');
    a.send({ t: 'mv', x: -9504, z: 5544, d: 0, a: 0 }); const j = await a.wait(m => m.t === 'pos', 600); assert.ok(j && j.j === 1, 'a jump nobody granted is refused'); assert.equal(j.x, -990);
    a.ws.close();
  } finally { B.stop(); }
});

test('live: teleports — portals, return points, a blink, a teleport scroll; the next login starts where the server last saw them', async () => {
  const B = await boot();
  try {
    const W = ter().world, q = W.portals[0], ka = await B.acct('tttt', '문지기'), a = await B.join(ka, -990, 396); await a.wait(m => m.t === 's', 500);
    const tp = async (x, z, ms = 400) => { a.send({ t: 'mv', x: Math.round(x * 100), z: Math.round(z * 100), d: 0, a: 0 }); return a.wait(m => m.t === 'pos', ms); };
    assert.ok(await tp(q.to[0], q.to[1], 4000) /* an answer there must be: a busy machine may take its time */, 'to a portal\'s far end without standing on it: refused');
    B.put(a, Math.round(q.p[0] * 100), Math.round(q.p[1] * 100)); assert.equal(await tp(q.to[0], q.to[1]), null, 'through the portal');
    const T = W.towns[3], at = T.a || T.p; assert.equal(await tp(at[0], at[1]), null, 'to a town (return scroll, teleporter)');
    // a blink is a mage's; a knight asking for one still may not cross a wall
    const T2 = ter(); let w = null; for (let d = 0.5; d < 60 && !w; d += 0.25) if (T2.blocked(at[0] + d, at[1], 0.05)) { let s0 = d - 0.25; while (s0 > 0 && T2.blocked(at[0] + s0, at[1], 0.3)) s0 -= 0.25; for (let e = d; e < d + 6; e += 0.25) if (!T2.blocked(at[0] + e, at[1], 0.3)) { w = [at[0] + s0, at[0] + e + 0.2]; break; } }
    if (w) { B.put(a, Math.round(w[0] * 100), Math.round(at[1] * 100)); a.send({ t: 'tp', k: 'blink' }); assert.ok(await tp(w[1], at[1], 4000) /* an answer there must be: a busy machine may take its time */, 'a knight cannot blink over a wall'); }
    // the teleport scroll: only with one in the stored bag
    B.put(a, Math.round(at[0] * 100), Math.round(at[1] * 100)); await new Promise(r => setTimeout(r, 600)); a.send({ t: 'tp', k: 'rand' });
    let fr = null; for (let k = 0; k < 200 && !fr; k++) { const g = Math.random() * 6.28, d = 22 + Math.random() * 15, x = at[0] + Math.cos(g) * d, z = at[1] + Math.sin(g) * d; if (!T2.blocked(x, z, 0.3)) fr = [x, z]; }
    assert.ok(await tp(fr[0], fr[1], 4000) /* an answer there must be: a busy machine may take its time */, 'no scroll in the bag: refused');
    const row = B.live.db.char(ka.cid), d = JSON.parse(row.data); d.bag = [{ id: 'tp_rand', n: 1 }]; B.live.db.d.prepare('UPDATE chars SET data = ? WHERE cid = ?').run(JSON.stringify(d), ka.cid);
    await new Promise(r => setTimeout(r, 600)); a.send({ t: 'tp', k: 'rand' }); assert.equal(await tp(fr[0], fr[1]), null, 'with a scroll');
    a.ws.close(); await new Promise(r => setTimeout(r, 100));
    const b = await B.join(ka, 500000, 500000); const back = await b.wait(m => m.t === 'pos', 500); assert.ok(back && back.j, 'a login far from the last place is put back'); assert.equal(back.x, Math.round(fr[0] * 100));
    b.ws.close();
  } finally { B.stop(); }
});

test('live: one who died on their own screen and lay there is hit and hits again after reviving, without reconnecting', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('rrrr', '부활'), a = await B.join(ka, -9504, 5544); await a.wait(m => m.t === 's' && m.ma);
    const W = B.live.realms.get('draen').wild, m = [...W.mobs.values()][0], mx = Math.round(m.x * 100), mz = Math.round(m.z * 100);
    B.put(a, mx + 300, mz); a.send({ t: 'mv', x: mx + 300, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); await new Promise(r => setTimeout(r, 100));
    const p = [...B.live.realms.get('draen').ps.values()][0];
    // dies by its own count, then says nothing more while it lies there (nothing changes on its screen)
    a.send({ t: 'mv', x: mx + 300, z: mz, d: 0, a: 5, f: 1, h: 0, hm: 100 }); await new Promise(r => setTimeout(r, 2000));
    assert.ok(p.dead, 'dead while it lies there');
    // the old fault, forced: put down by the server while already dead
    B.live.down(p);
    a.send({ t: 'mv', x: mx + 301, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); await new Promise(r => setTimeout(r, 100));
    assert.ok(!p.dead && !p.down, 'up again after reviving');
    a.send({ t: 'h', L: [[m.id, 5]] }); await new Promise(r => setTimeout(r, 150)); assert.equal(m.by.get(ka.cid), 5, 'its hits count again');
    a.ws.close();
  } finally { B.stop(); }
});

// ---- 우두머리 출몰: 하루 두 번(흑룡 드라엔은 한 번), 정해진 시부터 30분 안
const { bossAt, BOSS_HR } = require('../src/bosstime');
test('bosses appear twice a day (the dragon once), each within 30 minutes of its hour in Seoul', () => {
  const day0 = Date.UTC(2026, 11, 20, 15);   // Monday 00:00 in Seoul
  for (const type of Object.keys(BOSS_HR)) for (const salt of ['', 'x1']) for (let d = 0; d < 30; d++) {
    const t0 = day0 + d * 86400e3, got = []; let t = t0 - 1; for (;;) { t = bossAt(type, t, 1, salt); if (t >= t0 + 86400e3) break; got.push(t); }
    assert.equal(got.length, type === 'draen' ? 1 : 2, type + ' day ' + d);
    got.forEach((v, i) => { const off = v - (t0 + BOSS_HR[type][i] * 3600e3); assert.ok(off >= 0 && off < 1800e3, type + ' ' + off); assert.equal(bossAt(type, v, 0, salt), v); assert.equal(bossAt(type, v - 1, 1, salt), v); });
  }
  const mins = new Set(); for (let d = 0; d < 30; d++) mins.add(bossAt('boss_kobold', day0 + d * 86400e3, 1) % 3600e3); assert.ok(mins.size > 20, 'the minute changes from day to day');
});

test('wild: a boss that was killed stays away until its next hour, then comes back once', () => {
  let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(ter(), { now: () => now, salt: 's' }), p = { cid: 'a', x: 0, z: 0, def: {} };
  const s = W.fixed.find(f => f.type === 'boss_goblin'); assert.ok(s && s.boss); p.x = Math.round((s.x + 28) * 100); p.z = Math.round(s.z * 100);
  const alive = () => !!(s.mob && !s.mob.dead), run = sec => { for (let i = 0; i < sec; i++) { now += 1000; W.tick(1, [p]); } };
  run(5); assert.ok(alive(), 'there at the start');
  let n = 0; const end = now + 86400e3;
  while (now < end) { if (alive()) { n++; const at = now, was = bossAt('boss_goblin', at, 0, 's'); assert.ok(at - was < 120e3 || n === 1, 'came back at its hour'); s.mob.hp = 1; W.hurt(p, s.mob, 1e9); run(20); assert.ok(!alive()); assert.ok(Math.abs(s.ready * 1000 - bossAt('boss_goblin', at, 1, 's')) < 30e3); }
    now += 60e3; W.tick(1, [p]); }
  assert.equal(n, 3, 'the one waiting at the start, then two in the day');
});

test('kill op: a boss cannot be claimed - its kill comes only from the server\'s own fight, with a ticket', async () => {
  const { Ops } = require('../src/ops'); let now = Date.UTC(2026, 11, 21, 5); const O = new Ops({ where: null, now: () => now, R: () => 0.5 });
  const d = { ch: 'knight_m', lv: 30, exp: 0, bag: [], _sv: {} }, kill = t => O.run('kill', d, { k: [{ t, x: 0, z: 0 }] }, { cid: 'c', srv: 's', pos: null }).r.k[0];
  for (const t in E.GD.RAID) assert.equal(kill(t).no, 'boss', t); assert.equal(Object.keys(E.GD.RAID).length, 10); for (const t in E.MT) if (E.MT[t].boss) assert.ok(E.GD.RAID[t], t + ': every boss is a fight for many');
});

// ---- a boss is a fight for many
const raidSim = (type, n, dps, sec, o) => { let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(ter(), { now: () => now, salt: 's', R: seeded(3) }), s = W.fixed.find(f => f.type === type) || W.fixed[W.fixed.push({ x: FIELD[0], z: FIELD[1], type, ready: 0, mob: null, k: 'boss:' + type, boss: 1 }) - 1] /* one whose lair only the old town knows */, got = [], hitsOn = new Map(); W.ticket = (cid, k) => got.push([cid, k]);
  const ps = []; for (let i = 0; i < n; i++) ps.push({ cid: 'p' + i, x: Math.round((s.x + 1.5) * 100), z: Math.round((s.z + (i % 5) * 0.3) * 100), def: { ac: -5, lv: 70, dr: 0 }, hits: null });
  for (const p of ps) p.x += 2650; for (let i = 0; i < 5; i++) { now += 1000; W.tick(1, ps); } for (const p of ps) p.x -= 2650; const m = s.mob; assert.ok(m && m.raid, type); let t = 0, low = m.hp;
  for (; t < sec && !m.dead; t++) { for (const p of ps) W.hurt(p, m, typeof dps === 'function' ? dps(p, t) : dps); now += 1000; for (let k = 0; k < 10; k++) for (const h of W.tick(0.1, ps)) hitsOn.set(h[0].cid, (hitsOn.get(h[0].cid) || 0) + h[2]); low = Math.min(low, m.hp); if (o && o.each) o.each(m, t, W, ps); }
  return { m, t, dead: !!m.dead, low, got, hitsOn, W, ps }; };
function seeded(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

test('a boss alone: whatever one attacker claims - a full-geared hunter or a cheat - it heals faster than it is hurt, for every boss', () => {
  for (const type in E.GD.RAID) { const rd = E.GD.RAID[type];
    assert.ok(rd.rg > rd.c * 1.4 && rd.n >= 5 && (rd.hp >= 60 * rd.n * rd.c || E.GD.TECH[type]), type + ': the numbers');   /* one with skills of its own has its own HP too (tech.test.js) */
    let r = raidSim(type, 1, 1e9, 900); assert.ok(!r.dead, type + ' alone, any damage'); assert.ok(r.low > r.m.max * 0.97, type + ': never under 97% (' + (r.low / r.m.max).toFixed(3) + ')'); assert.equal(r.got.length, 0);
    r = raidSim(type, 2, 1e9, 900); assert.ok(!r.dead, type + ': nor two'); }
});

test('a boss is never brought down by fewer than ten, whatever they hit for', () => {
  for (const type in E.GD.RAID) { const rd = E.GD.RAID[type]; assert.ok(rd.n >= 10 && rd.min >= 10, type + ': meant for ten or more');
    const nine = raidSim(type, rd.min - 1, 1e9, 900); assert.ok(!nine.dead, type + ': ' + (rd.min - 1) + ' at the damage cap'); }
  const ten = raidSim('boss_goblin', 10, 1e9, 900); assert.ok(ten.dead, 'the goblin chief falls to ten');
});

test('a boss with the recommended number, at half of what one may deal (ordinary gear, no buffs): down in about five minutes; with too few it rages first', () => {
  for (const type in E.GD.RAID) { if (E.GD.TECH[type]) continue; const rd = E.GD.RAID[type]; const r = raidSim(type, rd.n, Math.round(rd.c * 0.5), 900);
    assert.ok(r.dead, type + ' with ' + rd.n); assert.ok(r.t > 200 && r.t < 420, type + ': ' + r.t + ' s');
    const few = raidSim(type, Math.ceil(rd.n * 0.6), Math.round(rd.c * 0.5), 900); assert.ok(!few.dead, type + ': six in ten of them cannot'); }
});

test('a boss in a fight: wrath when too few stand against it, rage after ten minutes, a sweep over everyone near, whole again when left alone', () => {
  const rd = E.GD.RAID.boss_kobold; let r = raidSim('boss_kobold', 1, 5, 20); assert.equal(r.m.lone, 1); assert.equal(r.m.dm, rd.dm * 2.5);
  r = raidSim('boss_kobold', rd.n, 5, 30); assert.equal(r.m.lone, 0); assert.equal(r.m.dm, rd.dm); assert.ok(r.hitsOn.size >= rd.n - 1, 'the sweep reaches all who stand near: ' + r.hitsOn.size);
  r = raidSim('boss_kobold', rd.n, 1, 640); assert.equal(r.m.enr, 1); assert.equal(r.m.dm, rd.dm * 3);
  r = raidSim('boss_kobold', rd.n, Math.round(rd.c * 0.5), 60); const hp = r.m.hp; assert.ok(hp < r.m.max * 0.9); let now2 = r.W.now(); r.W.now = () => now2; for (let i = 0; i < 40; i++) { now2 += 1000; r.W.tick(1, []); } assert.equal(r.m.hp, r.m.max); assert.equal(r.m.cbT, 0); assert.equal(r.m.by.size, 0);
});

test('a boss down: everyone who did a fair part gets a ticket (EXP); who barely touched it gets nothing; the spoils fall on the ground once, the one who hurt it most and their guild first, then anyone standing by', () => {
  const rd = E.GD.RAID.boss_goblin, r = raidSim('boss_goblin', rd.n + 1, (p, t) => p.cid === 'p0' ? (t === 0 ? 1 : 0) : p.cid === 'p1' ? rd.c : rd.c - 2, 600); assert.ok(r.dead);
  assert.equal(r.got.length, rd.n); assert.ok(!r.got.find(g => g[0] === 'p0'), 'one blow is no part'); assert.ok(r.got.every(g => g[1].rd && g[1].top === 'p1' && g[1].kid === r.got[0][1].kid));
  const { Ops } = require('../src/ops'); let now = 1e12; const TK = new Tickets(() => now), O = new Ops({ where: null, tickets: TK, R: () => 0.01, now: () => now }), sent = []; O.onGround = (srv, x, z, o) => sent.push(o);
  const mk = () => ({ ch: 'knight_m', lv: 8, exp: 0, gold: 0, bag: [], _sv: {} }), D = { p1: mk(), p2: mk(), p3: mk(), p4: mk() }, GID = { p1: 7, p3: 7 }, K = { t: 'boss_goblin', e: 0, x: 100, z: 100, id: 1, rd: 1, kid: '1:5', top: 'p1' };
  const ctx = (c, pos) => ({ cid: c, srv: 's', pos: pos === undefined ? [101, 100] : pos, gid: GID[c] || 0, gidOf: x => GID[x] || 0 }), kill = c => O.run('kill', D[c], { k: [{ tk: TK.add(c, K) }] }, ctx(c)).r.k[0], pick = (c, ids, pos) => O.run('pick', D[c], { d: ids }, ctx(c, pos)).r.got;
  const a = kill('p2'); assert.ok(a.exp > 0 && a.drops.length > 1, JSON.stringify(a)); assert.ok(a.drops.every(d => d.g === 1 && d.w === 30), 'not the top, not its guild: waits'); assert.equal(sent.length, 1); assert.equal(sent[0].t, 'gd'); assert.equal(sent[0].L.length, a.drops.length); assert.ok(!('top' in sent[0]));
  const b = kill('p1'); assert.deepEqual(b.drops.map(d => d.d), a.drops.map(d => d.d), 'rolled once: the same spoils for all'); assert.ok(b.drops.every(d => d.w === 0)); assert.ok(kill('p3').drops.every(d => d.w === 0), 'the guild of the top'); assert.equal(sent.length, 1);
  const ids = a.drops.map(d => d.d), gold = a.drops.find(d => d.id === 'gold'), item = a.drops.find(d => d.id !== 'gold');
  assert.equal(pick('p2', [ids[0]])[0].no, 'prio'); assert.equal(pick('p4', [ids[0]])[0].no, 'prio'); assert.equal(pick('p1', [ids[0]], [200, 100])[0].no, 'far', 'not from afar'); assert.equal(pick('p1', [ids[0]], null)[0].no, 'far', 'nor unseen by the server');
  assert.equal(O.run('pick', D.p1, { d: [ids[0]] }, Object.assign(ctx('p1'), { srv: 'other' })).r.got[0].no, 'gone', 'another realm');
  const g1 = pick('p3', [gold.d, gold.d]); assert.equal(g1[0].n, gold.n); assert.equal(g1[1].no, 'gone', 'not twice'); assert.equal(D.p3.gold, gold.n); assert.equal(pick('p1', [gold.d])[0].no, 'gone'); assert.deepEqual(sent[1], { t: 'gx', d: gold.d });
  now += 29e3; assert.equal(pick('p4', [item.d])[0].no, 'prio'); now += 2e3; const g2 = pick('p4', [item.d]); assert.equal(g2[0].id, item.id); assert.ok(D.p4.bag.find(x => x.id === item.id) || D.p4[item.id] >= 1 || E.have(D.p4, item.id) > 0); assert.equal(pick('p2', [item.d])[0].no, 'gone');
  const rest = ids.filter(i => i !== gold.d && i !== item.d); now += 300e3; if (rest.length) assert.equal(pick('p1', [rest[0]])[0].no, 'gone', 'gone after five minutes');
  // a ticket brought late (they live ten minutes) finds the spoils gone: no second set, and nothing told to those near
  now += 200e3; const n0 = sent.length, late = kill('p4'); assert.ok(late.exp > 0); assert.deepEqual(late.drops, []); assert.equal(sent.length, n0); assert.equal(O.ground.size, 0);
});

test('magic resistance dodges at most 40 points of a monster spell, and of a debuff (50% + 2% a level, never under 5%)', () => {
  const { mrEv, dbChance } = require('../src/wild');
  assert.equal(mrEv(0), 0); assert.ok(Math.abs(mrEv(56) - 0.336) < 1e-9); assert.equal(mrEv(100), 0.4); assert.equal(mrEv(500), 0.4);
  assert.equal(dbChance(30, 30, 0), 0.5); assert.ok(Math.abs(dbChance(35, 30, 0) - 0.6) < 1e-9); assert.ok(Math.abs(dbChance(30, 30, 50) - 0.2) < 1e-9);
  assert.ok(Math.abs(dbChance(30, 30, 200) - 0.1) < 1e-9); assert.equal(dbChance(10, 40, 100), 0.05);
  let s = 5; const R = () => (s = (s * 16807) % 2147483647) / 2147483647, W = new Wild(ter(), { R });
  const m = { lv: 30, dm: 1, T: { dmg: [2, 6, 10] } }, rate = mr => { let n = 0; for (let i = 0; i < 20000; i++) if (W.spell(m, { def: { lv: 30, mr } })) n++; return n / 20000; };
  const a = rate(0), b = rate(56), c = rate(100), d = rate(300);
  assert.ok(Math.abs(a - 0.9) < 0.012, 'MR 0: ' + a); assert.ok(Math.abs((a - b) - 0.336) < 0.02, 'MR 56: ' + b); assert.ok(Math.abs((a - c) - 0.4) < 0.02, 'MR 100: ' + c); assert.ok(Math.abs(c - d) < 0.02, 'no more past the cap: ' + d);
});

test('a debuff monster tries its spell once in 12 seconds; the others never do', () => {
  const E2 = require('../src/econ'); if (!E2.GD.MDB) return;
  let now = 0; const W = new Wild(ter(), { R: () => 0.01, now: () => now * 1000 }), p = { def: { lv: 10, mr: 0 } };
  const sh = { type: 'w10', lv: 10 }, plain = { type: 'w01', lv: 1 };
  assert.equal(W.debuff(sh, p, 0), 'poison'); assert.equal(W.debuff(sh, p, 5), null); assert.equal(W.debuff(sh, p, 11.9), null); assert.equal(W.debuff(sh, p, 12), 'poison');
  assert.equal(W.debuff(plain, p, 0), null);
  const W2 = new Wild(ter(), { R: () => 0.99 }); assert.equal(W2.debuff({ type: 'w28', lv: 28 }, p, 0), null);   // the roll fails
});

test('a boss killed before a restart stays away until its next appearance, and the appearance minutes do not move', () => {
  const { Db } = require('../src/db'), { BossState } = require('../src/bossstate'), { bossAt, BOSS_HR } = require('../src/bosstime');
  const os = require('os'), fs = require('fs'), path = require('path'), f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'bs-')), 'b.db');
  let db = new Db(f), B = new BossState(db); const salt = B.salt('draen'), type = Object.keys(BOSS_HR)[0], t0 = Date.UTC(2026, 0, 5, 3, 0, 0);
  assert.equal(B.get('draen', type), 0); B.set('draen', type, t0); db.d.close();
  db = new Db(f); B = new BossState(db); assert.equal(B.salt('draen'), salt); assert.equal(B.get('draen', type), t0); assert.equal(B.all('draen').get(type), t0);
  assert.ok(bossAt(type, t0, 1, salt) > t0); assert.equal(bossAt(type, t0, 1, salt), bossAt(type, t0, 1, B.salt('draen'))); db.d.close();
});

test('wild: the detection choice — a calm kind stays calm by default, notices one who chose "all", and a first attacker ignores one who chose "none" (bosses never do)', () => {
  const mk = () => new Wild(ter(), { ticket: () => 'x' }), at = (W, m, det) => ({ cid: 'a' + det, x: Math.round(m.x * 100) + 150, z: Math.round(m.z * 100), fillT: 0, def: {}, det, mvT: W.now() / 1000 });
  const run = (T, det) => { const W = mk(), p0 = { cid: 'z', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {} }; W.tick(0.1, [p0]); const m = W.near(p0)[0]; m.T = Object.assign({}, m.T, T); m.st = 'idle'; m.seeT = 0; const p = at(W, m, det); for (let i = 0; i < 5; i++) { m.seeT = 0; W.tick(0.1, [p]); } return m.st === 'chase' && m.tgt === p; };
  assert.equal(run({ aggro: 0, ag0: 3, boss: 0, calm: 0 }, 0), false); assert.equal(run({ aggro: 0, ag0: 3, boss: 0, calm: 0 }, 1), true); assert.equal(run({ aggro: 0, ag0: 0, boss: 0, calm: 0 }, 1), true); assert.equal(run({ aggro: 0, ag0: 0, boss: 0, calm: 1 }, 1), false, 'one of the first ground never does');
  assert.equal(run({ aggro: 3, ag0: 3, boss: 0 }, 0), true); assert.equal(run({ aggro: 3, ag0: 3, boss: 0 }, 2), false); assert.equal(run({ aggro: 3, ag0: 3, boss: 1 }, 2), true);
});

test('live: the detection choice is kept only for a character that bought the look change ticket', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('dddd', '사아'), a = await B.join(ka, -9504, 5544), p = [...B.live.byAcc.values()][0], wait = () => new Promise(r => setTimeout(r, 150));
    a.send({ t: 'det', v: 2 }); await wait(); assert.equal(p.det, 0);
    const row = B.live.db.char(p.cid), d = JSON.parse(row.data); d.cb = { look: 1 }; B.live.db.saveChar(row.acc, row.cid, d);
    a.send({ t: 'det', v: 2 }); await wait(); assert.equal(p.det, 2); a.send({ t: 'det', v: 1 }); await wait(); assert.equal(p.det, 1); a.send({ t: 'det', v: 7 }); await wait(); assert.equal(p.det, 0);
    a.ws.close();
  } finally { B.stop(); }
});

test('wild: a monster coming in at an in-between angle keeps its direction (a few turns, not one every tick)', () => {
  let worst = 0, n = 0;
  for (let k = 0; k < 12; k++) { const W = new Wild(ter(), { ticket: () => 'x' }), p0 = { cid: 'z', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {} }; W.tick(0.1, [p0]);
    const m = W.near(p0).find(m => !m.T.rng); if (!m) continue; const a = k / 12 * 6.283 + 0.13, p = { cid: 'a', x: Math.round((m.x + Math.sin(a) * 14) * 100), z: Math.round((m.z + Math.cos(a) * 14) * 100), fillT: 0, def: {}, mvT: 0 };
    for (const o of W.mobs.values()) if (o !== m) o.T = Object.assign({}, o.T, { aggro: 0, ag0: 0 });
    m.st = 'chase'; m.tgt = p; m.path = null; let ch = 0, last = m.d, d0 = Math.hypot(p.x / 100 - m.x, p.z / 100 - m.z), d = d0;
    for (let i = 0; i < 400 && m.st === 'chase'; i++) { W.tick(0.05, [p]); d = Math.hypot(p.x / 100 - m.x, p.z / 100 - m.z); if (d < 1.6 + m.r) break; if (m.d !== last) { ch++; last = m.d; } }
    assert.ok(d < d0 - 3, 'it still comes closer'); worst = Math.max(worst, ch); n++; }
  assert.ok(n > 6); assert.ok(worst <= 8, 'direction changes on the way in: ' + worst);
});

test('wild: on a newly opened realm a boss is not there at the start; it first comes at its hour and then stays through a restart until killed', () => {
  let now = Date.UTC(2026, 11, 21, 3); const open = now, mk = () => new Wild(ter(), { now: () => now, salt: 's', openT: open }), p = { cid: 'a', x: 0, z: 0, def: {} };
  let W = mk(); const site = W => W.fixed.find(f => f.type === 'boss_goblin'); let s = site(W); p.x = Math.round((s.x + 28) * 100); p.z = Math.round(s.z * 100);
  const alive = () => !!(s.mob && !s.mob.dead), run = sec => { for (let i = 0; i < sec; i++) { now += 1000; W.tick(1, [p]); } };
  run(10); assert.ok(!alive(), 'not there when the server opens');
  const first = bossAt('boss_goblin', open, 1, 's'); now = first - 60e3; run(5); assert.ok(!alive(), 'not a minute early'); now = first + 1000; run(5); assert.ok(alive(), 'there at its hour');
  now += 3 * 3600e3; W = mk(); s = site(W); run(5); assert.ok(alive(), 'still there after a restart, because nobody killed it');
});

test('boss state: a realm played before the opening time was kept counts as open long ago (its bosses stay); a new one opens now', () => {
  const { BossState } = require('../src/bossstate'); const { DatabaseSync } = require('node:sqlite'); const d = new DatabaseSync(':memory:');
  d.exec('CREATE TABLE chars (cid TEXT PRIMARY KEY, srv TEXT NOT NULL, created INTEGER NOT NULL)'); const now = Date.UTC(2026, 11, 22, 3);
  d.prepare('INSERT INTO chars VALUES (?, ?, ?)').run('a', 'draen', now - 30 * 86400e3); d.prepare('INSERT INTO chars VALUES (?, ?, ?)').run('b', 'newone', now - 5000);
  const B = new BossState({ d }); assert.equal(B.opened('draen', now), 1); assert.equal(B.opened('newone', now), now); assert.equal(B.opened('empty', now), now); assert.equal(B.opened('newone', now + 9e6), now, 'kept');
  // open long ago: an unkilled boss is there at once
  let t = now; const W = new Wild(ter(), { now: () => t, salt: 's', openT: 1 }), s = W.fixed.find(f => f.type === 'boss_goblin'), p = { cid: 'a', x: Math.round((s.x + 28) * 100), z: Math.round(s.z * 100), def: {} };
  for (let i = 0; i < 5; i++) { t += 1000; W.tick(1, [p]); } assert.ok(s.mob && !s.mob.dead);
});

test('wild: the first hunting grounds have enough monsters, and a crowded ground fills up again faster (alone nothing changes)', () => {
  const W = new Wild(ter(), { ticket: () => 'x' }), R = new Terrain(), RW = new Wild(R, {}), n = t => RW.fixed.filter(s => s.type === t).length;
  if (R.old) assert.ok(n('young') >= 12 && n('boar') >= 12 && n('gspider') >= 20, [n('young'), n('boar'), n('gspider')].join());
  let T0 = 1e6; W.now = () => T0;
  const mk = (k, o) => Array.from({ length: k }, (_, i) => Object.assign({ cid: 'p' + i, acc: 'a' + i, ip: '1.1.' + (i >> 8) + '.' + (i & 255), x: -9504 + i * 50, z: 5544, fillT: 0, def: {}, actT: T0 / 1000 }, o ? o(i) : {}));
  const f = (k, o) => { const ps = mk(k, o); W.tick(0.05, ps); return W.crowd(-95.04, 55.44); };
  assert.equal(f(1), 1); assert.ok(Math.abs(f(2) - 1 / 1.6) < 1e-9); assert.ok(f(5) > f(10)); assert.equal(f(30), 0.2);
  assert.ok(5 * f(5) > 1 && 5 * f(5) ** -1 * 0 === 0);   /* five hunters: kills come 3.4 times as fast, less than five times - nobody earns more than alone */
  assert.ok(1 / f(5) < 5 && 1 / f(10) <= 5);
  // only who is at it counts: idle ones do not, nor a second character of one account, walking alone does not count; people behind one address (a PC room) each count
  assert.equal(f(10, i => ({ actT: i ? T0 / 1000 - 31 : T0 / 1000 })), 1, 'nine parked characters change nothing');
  assert.equal(f(10, () => ({ acc: 'same' })), 1); assert.ok(Math.abs(f(10, () => ({ ip: '9.9.9.9' })) - f(10)) < 1e-9);
  { T0 += 5000; const ps = mk(2, () => ({ actT: undefined })); W.tick(0.05, ps); assert.equal(W.crowd(-95.04, 55.44), 1); T0 += 5000; ps[1].x += 300; W.tick(0.05, ps); T0 += 5000; ps[0].x += 300; W.tick(0.05, ps); assert.equal(W.crowd(-95.04, 55.44), 1, 'walking does not count');
    const m = [...W.mobs.values()].find(q => !q.dead && !q.T.boss); for (const q of ps) W.hurt(q, m, 0); assert.ok(W.crowd(-95.04, 55.44) < 1, 'striking counts'); }
});

test('wild: a ground can say in its data that it holds more monsters (mo); on every ground all of them come back sooner in a crowd, but not the animals nor a boss', () => {
  const T = ter(), sites = mo => { const at = T.zoneAt.bind(T), W = new Wild(Object.assign(Object.create(T), { zoneAt: (x, z) => { const Z = at(x, z); return Z && Z.m ? { ...Z, mo } : Z; } }), {}); let n = 0;
    for (const k in T.world.blocks) { const [i, j] = k.split('_').map(Number); for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) n += W.cell(i * 16 + a, j * 16 + b).s.length; } return n; };
  const n = sites(undefined), more = sites(1.5) / n; assert.ok(n > 50); assert.equal(sites(1), n); assert.ok(more > 1.3 && more < 1.7, String(more));
  const W = new Wild(T, {}), Z = T.zoneAt(-95.04, 55.44); W.now = () => 1e6;
  W.tick(0.05, Array.from({ length: 10 }, (_, i) => ({ cid: 'p' + i, acc: 'a' + i, x: -9504 + i * 50, z: 5544, fillT: 0, def: {}, actT: 1e3 })));
  assert.equal(W.crowd(300, 300, { Z }), 1, 'alone it is no faster'); assert.ok(W.crowd(-95.04, 55.44, { Z }) < 0.3); assert.equal(W.crowd(-95.04, 55.44, { fa: 1 }), 1, 'not the animals'); assert.equal(W.crowd(-95.04, 55.44, { boss: 1 }), 1, 'nor a boss');
});

test('wild: a chain pull moves the monster to open ground near the puller; frozen stiff it walks and strikes at a fifth; bosses are not dragged', () => {
  const W = new Wild(ter(), { ticket: () => 'x' }), p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {} };
  W.tick(0.1, [p]); const m = W.near(p).find(q => !q.T.boss); assert.ok(m); p.x = Math.round((m.x + 8) * 100); p.z = Math.round(m.z * 100);
  const to = [m.x + 6.5, m.z]; W.hurt(p, m, 1, 0, 0, null, 3, 0, to); assert.deepEqual([m.x, m.z], to); assert.ok(m.root > 2.9);
  const x0 = m.x; W.hurt(p, m, 0, 0, 0, null, 0, 0, [m.x + 40, m.z]); assert.equal(m.x, x0, 'not farther than a chain reaches');
  W.hurt(p, m, 0, 0, 0, null, 0, 99); assert.equal(m.chill, 10); assert.equal(W.row(m)[8] & 4, 4);
  m.root = 0; m.stun = 0; p.x = Math.round((m.x + 9) * 100); const a = [m.x, m.z]; for (let i = 0; i < 10; i++) W.tick(0.1, [p]); const d1 = Math.hypot(m.x - a[0], m.z - a[1]);
  m.chill = 0; const b = [m.x, m.z]; for (let i = 0; i < 10; i++) W.tick(0.1, [p]); const d2 = Math.hypot(m.x - b[0], m.z - b[1]); assert.ok(d2 > 0.5 && d1 < d2 * 0.3, d1 + ' ' + d2);
  const s = W.fixed.find(f => f.boss && f.type === 'boss_goblin'); s.ready = 0; const q = { cid: 'b', x: Math.round((s.x + 6) * 100), z: Math.round(s.z * 100), fillT: 0, def: {} }; W.tick(0.1, [q]); if (s.mob) { const bx = s.mob.x; W.hurt(q, s.mob, 1, 0, 0, null, 3, 99, [s.x + 5, s.z]); assert.equal(s.mob.x, bx); assert.equal(s.mob.chill, 5); assert.ok(s.mob.root <= 1.5); }
});

test('live: a monster somebody froze looks frozen to everyone who sees it, and thaws for them too', async () => {
  const B = await boot(); try { const a = await B.join(await B.acct('frza', '가나'), -9504, 5544), b = await B.join(await B.acct('frzb', '다라'), -9404, 5544);
    const s = await b.wait(m => m.t === 's' && m.ma && m.ma.length), W = B.live.realms.get('draen').wild, mob = W.mobs.get(s.ma[0][0]); assert.ok(mob);
    const by = [...B.live.byAcc.values()][0]; W.hurt(by, mob, 0, 0, 0, null, 0, 1); for (const c of [a, b]) assert.ok(await c.wait(m => m.t === 's' && m.mu && m.mu.some(r => r[0] === mob.id && r[6] === 1), 20000), 'frozen');
    for (const c of [a, b]) assert.ok(await c.wait(m => m.t === 's' && m.mu && m.mu.some(r => r[0] === mob.id && !r[6]), 30000), 'thawed'); a.ws.close(); b.ws.close(); } finally { B.stop(); } });

test('live: only a cast leaves the right to pull or freeze - class, cooldown and MP by the server, the frost roll by MR, the chain within 10 m with nothing between and never into a town', () => {
  const W = new Wild(ter(), { ticket: () => 'x' }), sent = [], L = Object.create(Live.prototype); L.terrain = ter(); L.send = (p, o) => sent.push(o);
  const p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {}, realm: { wild: W }, hits: { take: () => true }, cap: 500, lvS: 40, clsS: 'knight', jobS: null, skl: new Set(['s2', 'a_ice', 'k_shove']) };
  W.tick(0.1, [p]); const pick = () => W.near(p).find(q => !q.T.boss && !q.dead && q.x < -80 /* the town begins at -60 */ && L.terrain.clearLine(q.x + 6, q.z, q.x, q.z, 0.3)), m = pick(); assert.ok(m); m.hp = m.max = 1e6; m.x = Math.round(m.x * 4) / 4; m.z = Math.round(m.z * 4) / 4;   /* pulls are told in centimetres; quarters add up exactly */
  const at = (dx) => { p.x = Math.round((m.x + dx) * 100); p.z = Math.round(m.z * 100); }, hit = (now, chill, pull) => L.hits(p, { L: [[m.id, 5, 0, 0, -1, 3, chill || 0].concat(pull ? [Math.round(pull[0] * 100), Math.round(pull[1] * 100)] : [])] }, now);
  at(6); const x0 = m.x; let now = 1000;
  // an ordinary hit that asks for a freeze and a pull: just a hit
  hit(now, 10, [m.x + 4, m.z]); assert.equal(m.x, x0); assert.ok(!(m.chill > 0)); assert.deepEqual(sent.pop(), { t: 'ice', m: m.id, ok: 0 }); assert.equal(m.hp, 1e6, 'a dodged frost arrow does nothing');
  // the knight casts the chain: one pull, then the ticket is spent; again only after the cooldown
  L.cast(p, 's2', now); hit(now + 0.3, 0, [m.x + 4, m.z]); assert.equal(m.x, x0 + 4); hit(now + 0.5, 0, [m.x + 1, m.z]); assert.equal(m.x, x0 + 4, 'one pull a cast');
  L.cast(p, 's2', now + 3); hit(now + 3.2, 0, [m.x + 1, m.z]); assert.equal(m.x, x0 + 4, 'still cooling down'); now += 20;
  // a knight has no frost arrow; from 14 m the chain does not reach
  L.cast(p, 'a_ice', now); hit(now + 0.1, 10); assert.ok(!(m.chill > 0)); at(14); L.cast(p, 's2', now); const x1 = m.x; hit(now + 0.2, 0, [m.x + 6, m.z]); assert.equal(m.x, x1, 'not from beyond the chain'); now += 20;
  // nothing between: the same throw with a wall in the way is refused
  at(6); const T0 = L.terrain, wall = Object.create(T0); wall.clearLine = () => false; L.terrain = wall; L.cast(p, 's2', now); hit(now + 0.2, 0, [m.x + 3, m.z]); assert.equal(m.x, x1, 'not through a wall'); L.terrain = T0; now += 20;
  L.inTown = () => true; L.cast(p, 's2', now); hit(now + 0.2, 0, [m.x + 3, m.z]); assert.equal(m.x, x1, 'not into a town'); delete L.inTown; now += 20;
  p.safe = true; L.cast(p, 's2', now); hit(now + 0.2, 0, [m.x + 3, m.z]); assert.equal(m.x, x1); p.safe = false; now += 20;
  // MP by the server's count: with the pool empty the cast leaves nothing
  { const q = { lvS: 1, clsS: 'knight', mpB: 0, mpT: 5000, skl: new Set(['s2']) }; L.cast(q, 's2', 5000.5); assert.ok(!(q.tkS && q.tkS.s2), 'no MP, no chain'); L.cast(q, 's2', 5010); assert.ok(q.tkS.s2 > 5010, 'filled up again'); }
  // the ranger's frost arrow: the roll is the server's - a monster with MR 0 at a lower level is frozen about 9 times in 10, never without the cast
  p.clsS = 'archer'; p.jobS = 'r'; m.T = Object.assign({}, m.T, { lv: 40, mr: 0 }); let ok = 0; const rnd = Math.random; let k = 0; Math.random = () => (k++ % 100) / 100;
  try { for (let i = 0; i < 100; i++) { m.chill = 0; L.cast(p, 'a_ice', now); hit(now + 0.2, 10); if (m.chill > 0) ok++; assert.equal(sent.pop().ok, m.chill > 0 ? 1 : 0); now += 20; } } finally { Math.random = rnd; }
  assert.equal(ok, 92); p.jobS = 'd'; m.chill = 0; L.cast(p, 'a_ice', now); hit(now + 0.2, 10); assert.ok(!(m.chill > 0), 'a druid has no frost arrow');
});

test('live: stun, slow and root only with an allowance - a cast skill that is learned and off cooldown, or the weapon\'s own chance effect; never from a plain hit', () => {
  const W = new Wild(ter(), { ticket: () => 'x' }), L = Object.create(Live.prototype); L.terrain = ter(); L.send = () => {};
  const p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {}, realm: { wild: W }, hits: { take: () => true }, cap: 500, lvS: 40, clsS: 'archer', jobS: 'r', skl: new Set(['a_trap']) };
  W.tick(0.1, [p]); const M = W.near(p).filter(q => !q.T.boss && !q.dead), m = M[0], m2 = M.slice(1).sort((a, b) => Math.hypot(a.x - m.x, a.z - m.z) - Math.hypot(b.x - m.x, b.z - m.z))[0]; assert.ok(m && m2); for (const q of M) q.hp = q.max = 1e6; m2.x = m.x - 4; m2.z = m.z; /* within reach of both spells, wherever it was born */ p.x = Math.round(m.x * 100) + 300; p.z = Math.round(m.z * 100);
  const hit = (q, now, st, sl, ro, pet) => L.hits(p, { L: [[q.id, 5, st, sl, pet == null ? -1 : pet, ro]] }, now), clr = q => { q.stun = q.slow = q.root = 0; };
  let now = 5000;
  // the review's case: a ranger's plain shot that asks for stun 5 s, slow 8 s, root 6 s, once a second - the monster is never held
  for (let i = 0; i < 20; i++) { hit(m, now + i, 5, 8, 6); assert.deepEqual([m.stun, m.slow, m.root], [0, 0, 0]); } assert.ok(m.hp < 1e6, 'the damage still counts');
  // a skill that is not learned, or of another class, leaves nothing
  L.cast(p, 'a_frost', now); L.cast(p, 'k_charge', now); hit(m, now + 0.2, 5, 8, 6); assert.deepEqual([m.stun, m.slow, m.root], [0, 0, 0]);
  // the snare trap: one monster, 3 s at most, and only root; then it is spent until the next cast after the cooldown
  now += 100; L.cast(p, 'a_trap', now); hit(m, now + 30, 5, 8, 6); assert.deepEqual([m.stun, m.slow, m.root], [0, 0, 3]); hit(m2, now + 31, 0, 0, 3); assert.equal(m2.root, 0, 'one trap, one monster');
  clr(m); L.cast(p, 'a_trap', now + 5); hit(m, now + 40, 0, 0, 3); assert.equal(m.root, 0, 'no second trap inside the cooldown');
  now += 100; L.cast(p, 'a_trap', now); hit(m, now + 70, 0, 0, 3); assert.equal(m.root, 0, 'the trap is gone after a minute');
  // a druid may not use the ranger's trap; a mage's blizzard slows many, by 1 s at most, while it lasts
  p.jobS = 'd'; now += 100; L.cast(p, 'a_trap', now); hit(m, now + 1, 0, 0, 3); assert.equal(m.root, 0);
  p.clsS = 'mage'; p.jobS = null; p.skl = new Set(['m_blizzard', 'm_frost']); now += 100; L.cast(p, 'm_blizzard', now);
  for (const q of [m, m2]) { hit(q, now + 1, 2, 8, 2); assert.deepEqual([q.stun, q.slow, q.root], [0, 1, 0]); } clr(m); hit(m, now + 9, 0, 1, 0); assert.equal(m.slow, 0, 'not after the storm');
  // what the monster already has is not asked for again: it uses up nothing
  now += 100; clr(m); clr(m2); L.cast(p, 'm_frost', now); hit(m, now + 0.2, 0, 3, 0); assert.equal(m.slow, 3); hit(m, now + 0.4, 0, 2.8, 0); hit(m2, now + 0.6, 0, 3, 0); assert.equal(m2.slow, 3, 'the second use was not wasted on a repeat'); hit(m2, now + 0.8, 0, 8, 0); assert.equal(m2.slow, 3);
  // a weapon with a 2% stun: 1 s at most, and no oftener than three times its chance
  p.clsS = 'knight'; p.skl = new Set(); p.ccS = []; p.prS = { c: 0.02, stun: 1, cost: 1 }; p.prB = null; let n = 0; now += 100;
  for (let i = 0; i < 1000; i++) { clr(m); hit(m, now + i * 0.5, 5, 0, 0); if (m.stun > 0) { assert.equal(m.stun, 1); n++; } } assert.ok(n >= 55 && n <= 62, String(n));
  // the judgement written on a sword: half a second, on a boss too, and no oftener than three times its chance; no other spell on a sword stuns
  p.prS = null; p.mgS = 'm_judge'; p.mgB = null; now += 1000; for (const boss of [0, 1]) { const T0 = m.T; m.T = Object.assign({}, T0, boss ? { boss: 1 } : {}); n = 0; for (let i = 0; i < 1000; i++) { clr(m); hit(m, now + i * 0.5, 5, 8, 6); assert.deepEqual([m.slow, m.root], [0, 0]); if (m.stun > 0) { assert.ok(m.stun <= 0.5); n++; } } assert.ok(n >= 590 && n <= 603, String(n)); m.T = T0; now += 1000; }
  p.mgS = 'm_meteor'; p.mgB = 2; clr(m); hit(m, now, 5, 8, 6); assert.deepEqual([m.stun, m.slow, m.root], [0, 0, 0]); p.mgS = ''; clr(m); hit(m, now + 1, 5, 8, 6); assert.equal(m.stun, 0);
  // a pet's blow: only the bear's stun (1.5 s), only for a druid who learned it
  p.prS = null; p.pets = [{ pet: 1, i: 0, x: p.x, z: p.z, dead: false, def: {} }]; clr(m); hit(m, now + 900, 5, 8, 6, 0); assert.deepEqual([m.stun, m.slow, m.root], [0, 0, 0]);
  p.clsS = 'archer'; p.jobS = 'd'; p.skl = new Set(['n_bear']); hit(m, now + 901, 5, 8, 6, 0); assert.deepEqual([m.stun, m.slow, m.root], [1.5, 0, 0]);
});

test('live: no shapes any more; a druid\'s hit allowance is that of its staff; 주문력 and a weapon\'s chance effect are read from the saved gear', () => {
  const L = Object.create(Live.prototype), row = (ch, d, lv) => ({ ch, lv: lv || 40, data: JSON.stringify(d) }), st = 'st_oak', bow = Object.keys(E.IT).find(k => E.IT[k].wt === 'bow');
  let c = L.capOf(row('druid_m', { eq: { wpn: { id: st, en: 0 } }, skl: { n_wform: 1 } })); assert.equal(c.sp, 2, 'the staff alone'); assert.equal(c.fm, undefined);
  c = L.capOf(row('druid_m', { eq: { wpn: { id: 'st_obsid', en: 7 } } })); assert.equal(c.sp, 7 + 7 + 1, 'its INT 2 counts as WIS 2 for a druid'); assert.equal(L.capOf(row('mage_m', { eq: { wpn: { id: 'st_obsid', en: 7 } } })).sp, 0, 'kept for druids only');
  assert.equal(L.capOf(row('druid_m', { eq: { wpn: { id: st } }, st: { wis: 400 } })).sp, 2, 'a made-up WIS gives nothing');
  assert.deepEqual(L.capOf(row('mage_m', { eq: { wpn: { id: 'dg_gob' } } })).pc, L.capOf(row('mage_f', { eq: { wpn: { id: 'dg_gob' } } })).pc); assert.equal(L.capOf(row('knight_m', { eq: { wpn: { id: bow } } })).pc, null);
  const p = { ap: { mo: '' }, av: 0 }; L.capSet(p, row('druid_m', { eq: { wpn: { id: 'st_obsid', en: 7 } } })); assert.equal(p.spS, 15); assert.equal(p.jobS, 'd');
});

test('live: the damage one player deals in a second is bounded; summons only for a druid who learned them, with HP by the server', () => {
  const W = new Wild(ter(), { ticket: () => 'x' }), sent = [], L = Object.create(Live.prototype); L.terrain = ter(); L.send = (p, o) => sent.push(o);
  const p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {}, realm: { wild: W }, hits: { take: () => true }, cap: 400, lvS: 9, clsS: 'archer', jobS: 'r', skl: new Set(['n_wolf', 'n_bear']) };
  W.tick(0.1, [p]); const m = W.near(p).find(q => !q.T.boss && !q.dead); assert.ok(m); m.hp = m.max = 1e7; p.x = Math.round(m.x * 100) + 200; p.z = Math.round(m.z * 100);
  // on one monster: the saved-up 1.5 B (B = cap / 4 = 100) at once, then 0.3 B a second, however many hits are sent
  let t = 1000; const blast = q => L.hits(p, { L: Array.from({ length: 24 }, () => [q.id, 400, 0, 0, -1, 0]) }, t), lost = () => m.max - m.hp;
  blast(m); blast(m); assert.equal(lost(), 150); for (let i = 0; i < 100; i++) { t += 0.1; blast(m); } assert.ok(Math.abs(lost() - 450) <= 3, 'in ten seconds ' + lost());
  // a fair player (a tenth of B a second) loses nothing
  const h0 = m.hp; t += 60; for (let i = 0; i < 100; i++) { t += 1; L.hits(p, { L: [[m.id, 10, 0, 0, -1, 0]] }, t); } assert.equal(h0 - m.hp, 1000);
  // on many monsters at once: each takes its own 1.5 B until the saved-up 10 B of all damage is spent, then 1 B a second in all
  const M = W.near(p).filter(q => !q.T.boss && !q.dead && q !== m).slice(0, 11); assert.ok(M.length >= 8, 'monsters around: ' + M.length); for (const q of M) { q.x = m.x; q.z = m.z; q.hp = q.max = 1e7; } t += 60;
  const all = () => M.reduce((a, q) => a + q.max - q.hp, 0); for (const q of M) blast(q); assert.equal(all(), Math.min(1000, M.length * 150)); const a0 = all(); for (let i = 0; i < 100; i++) { t += 0.1; for (const q of M) blast(q); } assert.ok(Math.abs(all() - a0 - 1000) <= M.length + 2, 'ten more seconds ' + (all() - a0));
  // every ten levels a hero is 5 % quicker, up to Lv70, and both rates grow by as much
  for (const [lv, k] of [[10, 1.05], [19, 1.05], [20, 1.1], [69, 1.3], [70, 1.35], [90, 1.35]]) { p.lvS = lv; t += 60; blast(m); const h1 = m.hp; for (let i = 0; i < 100; i++) { t += 0.1; blast(m); } assert.ok(Math.abs(h1 - m.hp - 300 * k) <= 3, 'Lv' + lv + ' one: ' + (h1 - m.hp));
    t += 60; for (const q of M) blast(q); for (let i = 0; i < 100; i++) { t += 0.1; for (const q of M) blast(q); } const a1 = all(); for (let i = 0; i < 100; i++) { t += 0.1; for (const q of M) blast(q); } assert.ok(Math.abs(all() - a1 - 1000 * k) <= M.length + 3, 'Lv' + lv + ' all: ' + (all() - a1)); } p.lvS = 40;
  // summons: a ranger has none whatever the client lists; a druid as many as the summoning skills learned
  const list = n => L.petsOf(p, { L: Array.from({ length: n }, (_, i) => [i, p.x + 50, p.z]) }, t), alive = () => (p.pets || []).filter(q => q && !q.dead).length;
  list(6); assert.equal(alive(), 0); p.jobS = 'd'; list(6); assert.equal(alive(), 2); p.skl = new Set(['n_wolf']); list(6); assert.equal(alive(), 1);
  p.skl = new Set(['n_wolf', 'n_eagle', 'n_bear', 'n_lion', 'n_wform', 'n_bform']); for (const [lv, n] of [[4, 0], [5, 1], [19, 1], [20, 2], [30, 3], [45, 4], [55, 5], [64, 5], [65, 6], [70, 6]]) { p.lvS = lv; p.pets = []; p.petH = []; list(6); assert.equal(alive(), n, 'Lv' + lv); } p.lvS = 40; p.pets = []; p.petH = []; p.skl = new Set(['n_wolf']); list(1);
  // the server counts a summon's HP: it falls by the monsters' blows though the client keeps listing it, and stays away for a while
  const q = p.pets[0], cap = 70 + 26 * 40; L.petHurt(q, cap - 1, t); assert.equal(q.dead, false); L.petHurt(q, 5, t); assert.equal(q.dead, true); assert.deepEqual(sent.pop(), { t: 'pd', i: 0 });
  t += 1; list(1); assert.equal(alive(), 0); t += 5; list(1); assert.equal(alive(), 1); assert.ok(p.petH[0].hp === cap);
});

test('live: a character starts where the server last saw it, kept over a restart; one never seen starts at the arrival place, not where its client says', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('aaaa', '가나'), at = c => { for (const r of B.live.realms.values()) for (const q of r.ps.values()) if (q.id === c.id) return [q.x, q.z]; };
    const a = await B.join(ka, 250000, 250000, 1), p0 = at(a); assert.ok(Math.hypot(p0[0] - 250000, p0[1] - 250000) > 3000, 'not at the far place it named'); assert.ok(B.live.jumpOk(1e9, 1e9, p0[0] / 100, p0[1] / 100), 'at an arrival place');
    assert.ok(await a.wait(m => m.t === 'pos' && m.j === 1), 'told where it is');
    B.put(a, -9504, 5544); a.ws.close(); await new Promise(r => setTimeout(r, 150)); B.live.lastPos.clear();   /* as after a restart: only the kept table knows */
    const b = await B.join(ka, 250000, 250000, 1); assert.deepEqual(at(b), [-9504, 5544]); b.ws.close(); await new Promise(r => setTimeout(r, 150)); B.live.lastPos.clear();
    // the world is another one now (world.json "mapv"): a place kept in the one before means nothing, the hero starts in the first town; from then on the new world's places count
    const W = B.live.terrain.world, was = W.mapv; W.mapv = 1; try {
      const s = B.live.terrain.start().map(v => Math.round(v * 100)), c = await B.join(ka, -9504, 5544, 1); assert.deepEqual(at(c), s); assert.ok(await c.wait(m => m.t === 'pos' && m.j === 1 && m.x === s[0])); B.put(c, -9400, 5544); c.ws.close(); await new Promise(r => setTimeout(r, 150)); B.live.lastPos.clear();
      const d = await B.join(ka, 250000, 250000, 1); assert.deepEqual(at(d), [-9400, 5544]); d.ws.close(); await new Promise(r => setTimeout(r, 150));
    } finally { W.mapv = was; }
  } finally { B.stop(); }
});

test('live: a character last seen in a land that has been closed since starts in the first town', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('aaaa', '가나'), T = B.live.terrain, s = T.start().map(v => Math.round(v * 100)), at = c => { for (const r of B.live.realms.values()) for (const q of r.ps.values()) if (q.id === c.id) return [q.x, q.z]; };
    assert.equal(T.ground(39344, 8300), false, 'no land there'); assert.equal(T.ground(-95.04, 55.44), true); assert.equal(T.ground(s[0] / 100, s[1] / 100), true);
    assert.deepEqual(B.live.tmPlace({ x: 39344, z: 8300, v: 1 }), T.start(), 'nor does a remembered place lead there'); assert.deepEqual(B.live.tmPlace({ x: -95.04, z: 55.44, v: 1 }), [-95.04, 55.44]);
    for (const restart of [1, 0]) {
      const a = await B.join(ka, 250000, 250000, 1); B.put(a, 3934400, 830000); a.ws.close(); await new Promise(r => setTimeout(r, 150)); if (restart) B.live.lastPos.clear();
      const b = await B.join(ka, 3934400, 830000, 1); assert.deepEqual(at(b), s); assert.ok(await b.wait(m => m.t === 'pos' && m.j === 1 && m.x === s[0] && m.z === s[1])); b.ws.close(); await new Promise(r => setTimeout(r, 150));
    }
  } finally { B.stop(); }
});

test('live: walking has a budget well above any pace of the game - a client hopping about is put back; fair running, buffs and granted jumps pass', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('aaaa', '가나'), a = await B.join(ka, -9504, 5544), me = [...B.live.realms.get('draen').ps.values()][0], T = B.live.terrain;
    // a straight open stretch to run along
    let dir = null; for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { let ok = 1; for (let i = 1; i <= 100 && ok; i++) if (T.blocked(-95.04 + dx * i, 55.44 + dz * i, 0.05)) ok = 0; if (ok) { dir = [dx, dz]; break; } } assert.ok(dir, 'open ground');
    const step = (m, t) => B.live.onMsg(me, JSON.stringify({ t: 'mv', x: me.x + Math.round(dir[0] * m * 100), z: me.z + Math.round(dir[1] * m * 100), d: 0, a: 1 }), false);
    const real = Date.now; let now = real(); Date.now = () => now;
    try { me.bucket = { take: () => true }; const x0 = [me.x, me.z], gone = () => Math.hypot(me.x - x0[0], me.z - x0[1]) / 100;
      // 8 m/s (every buff on) for five seconds: all of it passes
      for (let i = 0; i < 50; i++) { now += 100; step(0.8); } assert.ok(Math.abs(gone() - 40) < 0.5, 'ran ' + gone());
      // 15 m hops ten times a second: the saved-up budget, then no faster than MOVE_MAX
      me.x = x0[0]; me.z = x0[1]; me.mvB = null; for (let i = 0; i < 10; i++) { now += 100; step(15); } const g = gone(); assert.ok(g <= 3.5 * 3 * 7 + 1 && g >= 45, 'hopped ' + g); assert.ok(me.fastN > 0);
      assert.ok(await a.wait(m => m.t === 'pos' && m.j === 0), 'put back');
      // a grant covers ONE jump: asking for a blink every half second and hopping 15 m ten times a second gets nowhere faster
      const tp = k => B.live.onMsg(me, JSON.stringify({ t: 'tp', k }), false); me.clsS = 'mage'; me.skl = new Set(['m_blink']); me.lvS = 30; me.cdS = null; me.mpB = null;
      now += 60e3; me.x = x0[0]; me.z = x0[1]; me.mvB = null; me.grant = null; for (let i = 0; i < 20; i++) { now += 100; if (i % 5 === 0) tp('blink'); step(15); } assert.ok(gone() <= 3.5 * 3 * 8 + 1, 'blink-hopped ' + gone());
      // the blink itself: one 8 m jump outside the budget, then not again until its cooldown is over; a knight gets none
      now += 60e3; me.x = x0[0]; me.z = x0[1]; me.mvB = 0; me.mvBT = now / 1000; tp('blink'); assert.equal(me.grant.k, 'blink'); step(8); assert.ok(Math.abs(gone() - 8) < 0.1); assert.equal(me.grant, null);
      now += 2e3; tp('blink'); assert.equal(me.grant, null, 'cooldown'); now += 12e3; me.clsS = 'knight'; tp('blink'); assert.equal(me.grant, null, 'not a mage');
      // a teleport scroll: one grant for each scroll the saved bag holds, no more until the save shows them gone
      const row = B.live.db.char(ka.cid), d = JSON.parse(row.data); d.bag = [{ id: 'tp_rand', n: 2 }]; B.live.db.saveChar('aaaa', ka.cid, d);
      let n = 0; for (let i = 0; i < 6; i++) { now += 3e3; me.grant = null; tp('rand'); if (me.grant) n++; } assert.equal(n, 2);
      d.bag = [{ id: 'tp_rand', n: 1 }]; B.live.db.saveChar('aaaa', ka.cid, d); now += 3e3; me.grant = null; tp('rand'); assert.equal(me.grant, null, 'one used scroll shown gone, one still owed');
      d.bag = [{ id: 'tp_rand', n: 3 }]; B.live.db.saveChar('aaaa', ka.cid, d); now += 3e3; tp('rand'); assert.ok(me.grant, 'new scrolls');
    } finally { Date.now = real; }
  } finally { B.stop(); }
});

test('wild: a monster coming at an in-between angle walks straight at its target (no tacking left-right)', () => {
  const T = ter(), W = new Wild(T, { ticket: () => 'x' }), p = { cid: 'a', x: -9504, z: 5544, fillT: Date.now() / 1000 + 3, def: {} };
  W.tick(0.1, [p]); const m = W.near(p)[0]; assert.ok(m, 'a monster to walk');
  /* a clear 11 m run to the player at an angle between two of the 8 directions */
  let a0 = null; for (let k = 0; k < 16 && a0 == null; k++) { const a = (20 + k * 45) * Math.PI / 180, x = -95.04 + Math.sin(a) * 11, z = 55.44 + Math.cos(a) * 11; if (!T.blocked(x, z, 0.6) && T.clearLine(x, z, -95.04, 55.44)) a0 = a; }
  assert.ok(a0 != null, 'open ground for the run');
  const sx = -95.04 + Math.sin(a0) * 11, sz = 55.44 + Math.cos(a0) * 11; m.x = sx; m.z = sz; m.home = [sx, sz]; m.st = 'chase'; m.tgt = p; m.path = null; m.prov = 1e12; m.hp = m.max = 1e6;
  const ux = (-95.04 - sx) / 11, uz = (55.44 - sz) / 11; let dev = 0, len = 0, turns = 0, d0 = m.d, n = 0;
  for (let i = 0; i < 60; i++) { const ox = m.x, oz = m.z; W.tick(0.1, [p]); const st = Math.hypot(m.x - ox, m.z - oz); if (st < 1e-4) continue; len += st; n++; dev = Math.max(dev, Math.abs((m.x - sx) * uz - (m.z - sz) * ux)); if (n > 1 && m.d !== d0) turns++; d0 = m.d; }
  const straight = Math.hypot(m.x - sx, m.z - sz);
  assert.ok(len > 3, 'it walked'); assert.ok(dev < 0.15, 'off the straight line by ' + dev.toFixed(2) + ' m'); assert.ok(len < straight * 1.01, 'walked ' + len.toFixed(2) + ' m for ' + straight.toFixed(2)); assert.ok(turns <= 1, turns + ' turns');
});

// ---- nothing mends in the middle of a fight
test('wild: a hurt monster keeps its wounds while the fight is on, whoever it was after, and mends once left alone', () => {
  let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(ter(), { now: () => now }), p = { cid: 'a', x: -9504, z: 5544, def: {} }, q = { cid: 'b', x: -9504, z: 5544, def: {} }, run = s => { for (let i = 0; i < s * 10; i++) { now += 100; W.tick(0.1, [p, q]); } };
  p.fillT = q.fillT = now / 1000 + 3; W.tick(0.1, [p, q]); const m = W.near(p).find(x => !x.raid); m.max = 1000; m.hp = 1000;
  W.hurt(p, m, 400); assert.equal(m.hp, 600); p.dead = q.dead = true;   /* the one it was on falls: it turns for home */
  run(8); assert.equal(m.hp, 600, 'no mending within ten seconds of a blow'); W.hurt(q, m, 1); run(9); assert.equal(m.hp, 599, 'a second hunter\'s blow starts the ten seconds over');
  run(20); assert.ok(m.hp > 599 || m.st === 'idle' || m.st === 'wander', 'left alone it may mend');
});
test('wild: a struck monster comes for whoever struck it, from however far, and leaves one who never touched it', () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = ter(); T.blocked = () => false; T.clearLine = () => true; const W = new Wild(T, { now: () => now, R: () => 0.5 }), p = { cid: 'a', x: -9504, z: 5544, def: {} }, q = { cid: 'b', x: -9504, z: 5544, def: {} }, run = s => { for (let i = 0; i < s * 10; i++) { now += 100; W.tick(0.1, [p, q]); } }, off = (m, o) => Math.hypot(o.x / 100 - m.x, o.z / 100 - m.z);
  p.fillT = q.fillT = now / 1000 + 3; W.tick(0.1, [p, q]); const m = W.near(p).find(x => !x.raid && !x.T.ani && !x.T.rng); m.max = m.hp = 5000; q.x = Math.round(m.x * 100) + 300; q.z = Math.round(m.z * 100); m.st = 'chase'; m.tgt = q; p.x = Math.round(m.x * 100) - 3600; p.z = Math.round(m.z * 100);
  W.hurt(p, m, 10); assert.equal(m.tgt, p, 'it turns on the one who struck it'); const d0 = off(m, p); assert.ok(d0 > 30); run(6); assert.equal(m.st, 'chase'); assert.ok(off(m, p) < d0 - 6, 'it has come nearer: ' + off(m, p)); const hp = m.hp; W.hurt(q, m, 5); assert.equal(m.tgt, p, 'and stays on the first'); run(14); assert.ok(off(m, p) < 4, 'it is there: ' + off(m, p)); assert.equal(m.hp, hp - 5, 'nothing came back');
  p.x -= 3200; run(3); assert.equal(m.st, 'chase', 'a moment ago it was struck or struck back'); W.hurt(p, m, 1); run(1); assert.equal(m.st, 'chase'); p.x -= 6500; run(1); assert.notEqual(m.st, 'chase', 'over 60 m it gives up');
});
test('wild: a boss does not become whole when the one it is after falls and the others fight on; left alone, it does', () => {
  let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(ter(), { now: () => now, salt: 's', R: seeded(3) }), s = W.fixed.find(f => f.type === 'boss_goblin'), ps = Array.from({ length: 12 }, (_, i) => ({ cid: 'c' + i, x: Math.round(s.x * 100) + 2650, z: Math.round(s.z * 100), def: {} }));
  for (let i = 0; i < 5; i++) { now += 1000; W.tick(1, ps); } for (const p of ps) p.x -= 2650; const m = s.mob; assert.ok(m && m.raid);
  for (let i = 0; i < 40; i++) { now += 500; for (const p of ps) W.hurt(p, m, 1e9); W.tick(0.05, ps); } const was = m.hp; assert.ok(was < m.max * 0.98, 'hurt: ' + was + ' / ' + m.max);
  m.st = 'home'; m.tgt = null; now += 100; W.tick(0.05, []); assert.ok(m.hp < was + m.max * 0.01, 'the fight goes on: ' + was + ' -> ' + m.hp); assert.ok(m.by.size >= 12, 'and who did what is not forgotten');
  for (let i = 0; i < 40; i++) { now += 1000; W.tick(1, []); } assert.equal(m.hp, m.max, 'left alone it is whole again');
});

// ---- a stroll never ends up walking on the spot against a rock, a fence or the edge of the map
test('wild: a strolling monster held up by something stops or turns; its legs move only while its body does', () => {
  const T = ter(); let walk = 0, still = 0;
  for (const [x, z] of [[99, 142], [-95, 55], [1528, 8], [-200, 584]]) { let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(T, { now: () => now, R: seeded(7) }), p = { cid: 'a', x: x * 100, z: z * 100, def: {}, safe: true, det: 2 };
    for (let i = 0; i < 900; i++) { now += 100; const was = new Map(); for (const m of W.mobs.values()) was.set(m, [m.x, m.z]); W.tick(0.1, [p]);
      if (i > 50) for (const [m, o] of was) if (!m.dead && !m.gone && m.a === 1 && !m.off) { walk++;   /* those off every screen go in longer steps */ if (Math.hypot(m.x - o[0], m.z - o[1]) < m.T.pace * 0.03) still++; } } }
  assert.ok(walk > 1000, 'they do stroll: ' + walk); assert.ok(still < walk * 0.005, 'walking on the spot: ' + still + ' of ' + walk + ' ticks');
});

// ---- one boss, a hundred at it: what each may still deal is kept per player (mob.pb) and not lost when the list grows
const onBossOf = () => { const s = raidSim('boss_goblin', 1, 0, 1), L = Object.create(Live.prototype); L.terrain = ter(); L.send = () => { }; s.m.by.clear(); const got = new Map(); s.W.hurt = (p, m, v) => got.set(p.cid, (got.get(p.cid) || 0) + v);
  const who = (i, cap) => ({ cid: 'c' + i, x: Math.round(s.m.x * 100), z: Math.round(s.m.z * 100), realm: { wild: s.W }, hits: { take: () => true }, cap: cap || 400 }), hit = (p, t, v, n) => L.hits(p, { L: Array.from({ length: n || 1 }, () => [s.m.id, v == null ? 400 : v, 0, 0, -1, 0]) }, t); return { m: s.m, got, who, hit }; };

test('live: a hundred on one boss - nobody\'s savings are full again because others came, and the list does not grow without end', () => {
  const { m, got, who, hit } = onBossOf(), P = Array.from({ length: 100 }, (_, i) => who(i)); let t = 1000;
  for (const p of P) hit(p, t); for (const p of P) assert.equal(got.get(p.cid), 150, p.cid + ' at once'); assert.equal(m.pb.size, 100);
  for (const p of P) hit(p, t); for (const p of P) assert.equal(got.get(p.cid), 150, p.cid + ': nothing left');   // the 66th newcomer used to give the first ones all of it again
  for (let i = 0; i < 100; i++) { t += 0.1; for (const p of P) hit(p, t); } for (const p of P) assert.ok(Math.abs(got.get(p.cid) - 450) <= 3, p.cid + ' in ten seconds ' + got.get(p.cid));
  // a stream of passers-by, one blow each, fifty a second: those of the last seconds are kept, the others go; the ones still fighting lose nothing
  let most = 0; const g0 = got.get('c0'); for (let i = 0; i < 5000; i++) { t += 0.02; hit(who(1000 + i), t); hit(P[0], t); most = Math.max(most, m.pb.size); } assert.ok(most <= 2 * 352 + 1, 'kept at most ' + most); assert.ok(Math.abs(got.get('c0') - g0 - 3000) <= 3, 'a hundred seconds ' + (got.get('c0') - g0));
});

test('live: letting full savings go never changes a blow - the same damage as with a list that forgets nothing, for 1 to 300 on one boss, with pauses and changes of gear', () => {
  const plain = () => { const O = new Map(), D = new Map(); return (cid, cap, v, t) => { const R = cap * 0.25, B = cap / 4; let d = D.get(cid); if (!d) D.set(cid, d = [R * 10, t]); d[0] = Math.min(R * 10, d[0] + (t - d[1]) * R); d[1] = t; let o = O.get(cid); if (!o) O.set(cid, o = [B * 1.5, t]); o[0] = Math.min(B * 1.5, o[0] + (t - o[1]) * B * 0.3); o[1] = t; const room = Math.min(d[0], o[0]); if (v > room) v = Math.max(0, Math.floor(room)); d[0] -= v; o[0] -= v; return v; }; };
  for (const n of [1, 10, 64, 65, 66, 100, 300]) { const { got, who, hit } = onBossOf(), P = Array.from({ length: n }, (_, i) => who(i, 200 + i)), ref = plain(), sum = new Map(), r = seeded(n); let t = 5000;
    for (let k = 0; k < 6000; k++) { t += r() < 0.002 ? 7 : 0.01; const p = P[r() * n | 0], v = Math.floor(r() * 200); if (r() < 0.01) p.cap = 200 + Math.floor(r() * 300); hit(p, t, v); sum.set(p.cid, (sum.get(p.cid) || 0) + ref(p.cid, p.cap, Math.min(v, p.cap), t)); }
    for (const [c, v] of sum) assert.equal(got.get(c), v, n + ' at it, ' + c); }
});

test('live: a monster that fell and came back starts with nothing written down about anyone', () => {
  let now = Date.UTC(2026, 11, 21, 3); const W = new Wild(ter(), { now: () => now, salt: 's', R: seeded(3), ticket: () => 'x' }), L = Object.create(Live.prototype); L.terrain = ter(); L.send = () => { };
  const p = { cid: 'a', x: -9504, z: 5544, fillT: now / 1000 + 3, def: {}, realm: { wild: W }, hits: { take: () => true }, cap: 400, lvS: 40, clsS: 'knight' }; W.tick(0.1, [p]); const m = W.near(p).find(q => !q.T.boss && !q.dead), s = m.site; m.hp = m.max = 1e7; p.x = Math.round(m.x * 100) + 200; p.z = Math.round(m.z * 100);
  let t = now / 1000; const blast = q => L.hits(p, { L: Array.from({ length: 24 }, () => [q.id, 400, 0, 0, -1, 0]) }, t); blast(m); assert.equal(m.max - m.hp, 150); m.hp = 1; t += 1; blast(m); assert.ok(m.dead);
  p.x = Math.round((s.x + 28) * 100); p.z = Math.round(s.z * 100);   /* it comes back out of sight only */ for (let i = 0; i < 4000 && (!s.mob || s.mob === m); i++) { now += 1000; W.tick(1, [p]); } const n = s.mob; assert.ok(n && n !== m, 'it came back'); assert.ok(!n.pb); n.hp = n.max = 1e7; n.dead = 0; p.x = Math.round(n.x * 100); p.z = Math.round(n.z * 100); t += 4; blast(n); assert.equal(n.max - n.hp, 150);
});
