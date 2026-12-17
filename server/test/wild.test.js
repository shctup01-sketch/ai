'use strict';
// Stage 3 combat: the realm's monsters run on the server. Terrain, spawns at the offline sites, shared HP,
// hits bounded by reach and size, monster attacks, and kill tickets that the kill op turns into EXP and drops.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const WebSocket = require('ws');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Live, VERSION } = require('../src/live');
const { Tickets } = require('../src/tickets');
const { Terrain } = require('../src/terrain');
const { Wild } = require('../src/wild');

let TER = null; const ter = () => TER || (TER = new Terrain());

test('terrain: the town is open ground, walls are blocked, paths go round', () => {
  const T = ter();
  assert.equal(T.blocked(-9.9, 3.96, 0.3), false, 'hero spawn is free');
  assert.ok(T.zoneAt(-95, 55), 'the young fields have a zone');
  let w = 0; for (let i = 0; i < 400; i++) if (T.blocked(-200 + i, 300, 0.3)) w++; assert.ok(w > 0 && w < 400, 'some ground is blocked');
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
  const join = (a, x, z) => new Promise((ok, no) => { const ws = new WebSocket(url), box = [];
    ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no);
    ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: a.tok, cid: a.cid, x, z, ap: { lk: 'knight_m', ly: [], lv: 30 } })));
    const c = { ws, box, send: o => ws.send(JSON.stringify(o)), wait: async (f, ms = 3000) => { const t = Date.now(); for (;;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; if (Date.now() - t > ms) return null; await new Promise(r => setTimeout(r, 20)); } } };
    c.wait(m => m.t === 'ok' || m.t === 'err').then(m => m && m.t === 'ok' ? ok(Object.assign(c, { id: m.id, wild: m.wild })) : no(new Error('join ' + JSON.stringify(m)))); });
  return { live, acct, join, op, stop: () => { live.close(); wss.close(); srv.close(); api.close(); db.close(); } };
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
    a.send({ t: 'mv', x: mx + 4000, z: mz, d: 0, a: 0 }); await new Promise(r => setTimeout(r, 150)); a.send({ t: 'h', L: [[id, 5]] }); await new Promise(r => setTimeout(r, 150));
    assert.equal(B.live.realms.get('draen').wild.mobs.get(id).by.size, 0, 'a hit from 40 m away does nothing');
    a.send({ t: 'mv', x: mx + 100, z: mz, d: 0, a: 0 }); await new Promise(r => setTimeout(r, 150));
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
    a.send({ t: 'df', ac: 10, ev: 0, dr: 0, mr: 0 }); a.send({ t: 'mv', x: Math.round(m.x * 100) + 120, z: Math.round(m.z * 100), d: 0, a: 1 });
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
    const W = B.live.realms.get('draen').wild, m = [...W.mobs.values()][0]; m.T = Object.assign({}, m.T, { at: [100, 300], dmg: [1, 2, 0] });
    const mx = Math.round(m.x * 100), mz = Math.round(m.z * 100);
    a.send({ t: 'mv', x: mx + 300, z: mz, d: 0, a: 0, f: 0, h: 100, hm: 100 }); a.send({ t: 'pt', L: [[0, mx + 100, mz]] }); await new Promise(r => setTimeout(r, 150));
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
    a.send({ t: 'mv', x: -9504, z: 5544, d: 0, a: 0 }); assert.equal(await a.wait(m => m.t === 'pos', 300), null, 'a teleport is not a walk');
    a.ws.close();
  } finally { B.stop(); }
});
