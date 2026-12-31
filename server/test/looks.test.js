'use strict';
// What a debuff looks like to the others: the bits a monster's row carries (wild.js LK) and those of a player the monsters have put something on (ap.af).
const test = require('node:test'), assert = require('node:assert');
const { ground } = require('./ground'), { Wild, LK } = require('../src/wild'), { Live } = require('../src/live'), { Tickets } = require('../src/tickets');
const ter = ground;
const setup = () => { let t = 1e12; const W = new Wild(ter(), { now: () => t, R: () => 0.5, salt: 's' }), p = { cid: 'a', id: 1, x: -9504, z: 5544, fillT: 0, def: {} }; W.tick(0.1, [p]); const m = W.near(p).find(q => !q.T.boss && !q.T.dragon); m.hp = m.max = 1e6;
  return { W, p, m, bits: () => W.row(m)[8] >> 4, run: s => { for (let i = 0; i < Math.round(s * 10); i++) { t += 100; m.hp = 1e6; W.tick(0.1, [p]); } } }; };

test('looks: stun, slow and root show as long as the server counts them, and changing is news', () => {
  const { W, p, m, bits, run } = setup(); assert.equal(bits(), 0); W.hurt(p, m, 1, 2, 1, null, 3); assert.equal(bits(), LK.stun | LK.slow | LK.root);
  run(1.2); assert.equal(bits(), LK.stun | LK.root); run(1); assert.equal(bits(), LK.root); const v = m.mv; run(1.2); assert.equal(bits(), 0); assert.ok(m.mv > v);
});
test('looks: what holds a rooted one and the ice of a frozen one last as long as the root and the stun; a later blow of another kind takes over', () => {
  const { W, p, m, bits, run } = setup(); W.hurt(p, m, 1, 1, 0, null, 2, 0, null, LK.ice | LK.trap, 0); assert.equal(bits(), LK.stun | LK.root | LK.ice | LK.trap); run(1.2); assert.equal(bits(), LK.root | LK.trap); W.hurt(p, m, 1, 0, 0, null, 3, 0, null, LK.vine, 0); assert.equal(bits(), LK.root | LK.vine);
  run(3.3); assert.equal(bits(), 0); W.hurt(p, m, 1, 1, 0); assert.equal(bits(), LK.stun); W.hurt(p, m, 1, 0, 0, null, 0, 0, null, LK.ice | LK.trap, 0); assert.equal(bits(), LK.stun, 'no ice or trap of its own accord');
});
test('looks: fire, poison and bleeding go out by themselves, six seconds at most, and nothing but a look can be asked for', () => {
  const { W, p, m, bits, run } = setup(); W.hurt(p, m, 1, 0, 0, null, 0, 0, null, LK.burn | LK.stun | LK.slow | LK.root | LK.curse | 4096, 3); assert.equal(bits(), LK.burn); assert.ok(!(m.stun > 0 || m.slow > 0 || m.root > 0)); run(2.5); assert.equal(bits(), LK.burn); run(1); assert.equal(bits(), 0);
  W.hurt(p, m, 1, 0, 0, null, 0, 0, null, LK.poison | LK.bleed, 999); run(5.5); assert.equal(bits(), LK.poison | LK.bleed); run(1); assert.equal(bits(), 0); W.hurt(p, m, 1, 0, 0, null, 0, 0, null, LK.burn, NaN); assert.equal(bits(), 0);
});
test('looks: a black hole is no chill; the dead wear nothing', () => {
  const { W, p, m, bits } = setup(); W.hurt(p, m, 1, 0, 0.25); assert.equal(bits(), 0); W.hurt(p, m, 1, 0, 1); assert.equal(bits(), LK.slow); W.hurt(p, m, 1e7, 0, 0, null, 0, 0, null, LK.burn, 3); assert.equal(m.dead, 1); assert.equal(bits(), 0);
});
test('looks: a player is seen with a debuff only while a monster really has one on them, and only what they feel of it', () => {
  const L = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: ter() }), p = { id: 1, ap: {}, av: 0, dead: false }; L.afSet(p, LK.poison, 100); assert.ok(!('af' in p.ap)); assert.equal(p.av, 0);
  p.afG = { [LK.poison]: 111, [LK.curse]: 108 }; L.afSet(p, LK.poison | LK.stun | LK.burn, 100); assert.equal(p.ap.af, LK.poison); assert.equal(p.av, 1); assert.equal(p.afT, 111); L.afSet(p, LK.poison, 101); assert.equal(p.av, 1, 'the same again is no news');
  L.afSet(p, LK.poison | LK.curse, 102); assert.equal(p.ap.af, LK.poison | LK.curse); L.afSet(p, LK.poison | LK.curse, 109); assert.equal(p.ap.af, LK.poison); L.afSet(p, 0, 110); assert.ok(!('af' in p.ap)); p.dead = true; L.afSet(p, LK.poison, 110); assert.ok(!('af' in p.ap));
});
test('looks: over the line, somebody else\'s fire on a monster and a debuff on a player reach those who stand by, and go again', async () => {
  const http = require('http'), WebSocket = require('ws'), { Db } = require('../src/db'), { VERSION } = require('../src/live'), db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ter() }), srv = http.createServer(), wss = new WebSocket.Server({ server: srv });
  wss.on('connection', ws => live.conn(ws, '1.1.1.1')); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const join = async (id, nm, x) => { const r = await db.register(id, 'abc123'), c = db.createChar(id, 'draen', 'knight_m', nm, { lv: 30 }, 30); live.lastPos.set(c.cid, [x, 5544]); const ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}`), box = []; ws.on('message', d => box.push(JSON.parse(d))); await new Promise(ok => ws.on('open', ok));
    const wait = async f => { for (let t = Date.now(); Date.now() - t < 60000;) { const i = box.findIndex(f); if (i >= 0) return box.splice(0, i + 1).pop(); await new Promise(ok => setTimeout(ok, 20)); } return null; }, say = o => ws.send(JSON.stringify(o)); say({ t: 'hi', v: VERSION, tok: r.tok, cid: c.cid, x, z: 5544, ap: { lk: 'knight_m', ly: [], lv: 30 } }); const ok = await wait(m => m.t === 'ok'); assert.ok(ok); return { ws, wait, say, id: ok.id, cid: c.cid }; };
  try { const a = await join('looka', '가나', -9504), b = await join('lookb', '다라', -9404), W = live.realms.get('draen').wild, s = await b.wait(m => m.t === 's' && m.ma && m.ma.length), pa = [...live.all].find(p => p.id === a.id);
    const mob = [...W.mobs.values()].filter(m => !m.dead).sort((p, q) => Math.hypot(p.x + 95, p.z - 55) - Math.hypot(q.x + 95, q.z - 55))[0]; assert.ok(s && mob); mob.hp = mob.max = 1e6; live.lastPos.set(a.cid, [mob.x * 100 | 0, mob.z * 100 | 0]); pa.x = mob.x * 100 | 0; pa.z = mob.z * 100 | 0; pa.realm.place(pa);
    a.say({ t: 'h', L: [[mob.id, 1, 0, 0, -1, 0, null, null, null, LK.burn, 3]] }); const on = await b.wait(m => m.t === 's' && m.mu && m.mu.some(r => r[0] === mob.id && r[8] === LK.burn)); assert.ok(on, 'burning'); assert.ok(!on.mu.find(r => r[0] === mob.id)[6], 'not frozen stiff'); assert.ok(await b.wait(m => m.t === 's' && m.mu && m.mu.some(r => r[0] === mob.id && !r[8])), 'out');
    pa.afG = { [LK.poison]: Date.now() / 1000 + 300 }; a.say({ t: 'af', b: LK.poison }); assert.ok(await b.wait(m => m.t === 's' && m.a && m.a.some(r => r[0] === a.id && r[2].af === LK.poison)), 'poisoned'); pa.afT = Date.now() / 1000; /* seen first, over after that: a second of it can pass unseen on a busy computer */ assert.ok(await b.wait(m => m.t === 's' && m.a && m.a.some(r => r[0] === a.id && !r[2].af)), 'over by the server\'s clock, though the client never said so');
    a.ws.close(); b.ws.close(); } finally { live.close(); wss.close(); srv.close(); db.close(); }
});
