'use strict';
require('../src/api').OPEN.add('ashveil');   // a second realm, as if opened, for the tests that need two
// Live world over real WebSockets: who sees whom, moving, leaving, chat kinds, one character per account.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const WebSocket = require('ws');
const { Db } = require('../src/db');
const { Live, VERSION, SKNET } = require('../src/live');

async function boot(cfg) {
  const db = new Db(':memory:'), live = new Live({ cfg: cfg || {}, db });
  const wss = new WebSocket.Server({ noServer: true }), srv = http.createServer();
  srv.on('upgrade', (req, sock, head) => wss.handleUpgrade(req, sock, head, ws => live.conn(ws, '1.1.1.1')));
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const url = `ws://127.0.0.1:${srv.address().port}/live`;
  const acct = async (id, srvId, nm) => { const r = await db.register(id, 'abc123'); const c = db.createChar(id, srvId, 'knight_m', nm, { lv: 5 }, 6); return { tok: r.tok, cid: c.cid }; };
  const join = (a, x, z, more) => new Promise((ok, no) => { const ws = new WebSocket(url), box = [];
    ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no);
    ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: a.tok, cid: a.cid, x, z, ap: { lk: 'knight_m', ly: ['sword1'], lv: 5 }, ...more })));
    const c = { ws, box, send: o => ws.send(JSON.stringify(o)), wait: async (f, ms = 1500) => { const t = Date.now(); for (;;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; if (Date.now() - t > ms) return null; await new Promise(r => setTimeout(r, 20)); } } };
    c.wait(m => m.t === 'ok' || m.t === 'err' || m.t === 'bye').then(m => m && m.t === 'ok' ? ok(Object.assign(c, { id: m.id })) : no(new Error('join ' + JSON.stringify(m)))); });
  return { db, live, url, acct, join, stop: () => { live.close(); wss.close(); srv.close(); db.close(); } };
}

test('a phone that wakes does not push out the device being played; a page opened there does', async () => {
  const B = await boot(), P = 'phonephone', C = 'computerpc';
  try {
    const k = await B.acct('aaaa', 'draen', '가나'), p = await B.join(k, 0, 0, { sid: P, from: '' }); p.ws.close(); await new Promise(r => setTimeout(r, 60));
    const c = await B.join(k, 0, 0, { sid: C, from: P });
    await assert.rejects(B.join(k, 0, 0, { sid: P, from: '', re: 1 }), /"c":"else"/); await assert.rejects(B.join(k, 0, 0, { sid: 'oldtabcopy', from: P }), /"c":"else"/);
    assert.ok(!c.box.some(m => m.t === 'bye')); assert.equal(B.live.all.size, 1);
    const other = B.db.createChar('aaaa', 'draen', 'knight_m', '둘째', { lv: 5 }, 6); await assert.rejects(B.join({ tok: k.tok, cid: other.cid }, 0, 0, { sid: P, from: '', re: 1 }), /"c":"else"/); assert.equal(B.live.all.size, 1);   /* another character of the account */
    await B.join(k, 0, 0, { sid: 'phonenew1', from: C }); assert.equal((await c.wait(m => m.t === 'bye')).c, 'dup');
    c.ws.close(); const again = await B.join(k, 0, 0, { sid: 'phonenew1', from: C, re: 1 }); assert.ok(again.id);   /* the same page coming back is itself */
  } finally { B.stop(); }
});

test('players see each other, moves, leaves; far and other-realm players are hidden', async () => {
  const B = await boot();
  try {
    const a = await B.join(await B.acct('aaaa', 'draen', '가나'), 0, 0), b = await B.join(await B.acct('bbbb', 'draen', '다라'), 1000, 500);
    const c = await B.join(await B.acct('cccc', 'draen', '마바'), 50000, 0), d = await B.join(await B.acct('dddd', 'ashveil', '사아'), 0, 0);
    const sa = await a.wait(m => m.t === 's' && m.a); assert.ok(sa, 'a gets a snapshot');
    const ids = sa.a.map(r => r[0]); assert.ok(ids.includes(b.id)); assert.ok(!ids.includes(c.id), 'far player hidden'); assert.ok(!ids.includes(d.id), 'other realm hidden');
    const row = sa.a.find(r => r[0] === b.id); assert.equal(row[1], '다라'); assert.deepEqual(row[2].ly, ['sword1']);
    b.send({ t: 'mv', s: 4321, x: 1200, z: 600, d: 3, a: 1 });
    const u = await a.wait(m => m.t === 's' && m.u && m.u.some(r => r[0] === b.id)); assert.deepEqual(u.u.find(r => r[0] === b.id), [b.id, 1200, 600, 3, 1, 4321]);   // the last: the time on b's own device, handed on as it came
    b.send({ t: 'mv', x: 90000, z: 0, d: 0, a: 0 });   // walks out of view
    assert.ok(await a.wait(m => m.t === 's' && m.r && m.r.includes(b.id)), 'b leaves a view');
    c.send({ t: 'mv', x: 500, z: 0, d: 0, a: 0 }); assert.ok(await a.wait(m => m.t === 's' && m.a && m.a.some(r => r[0] === c.id)), 'c walks into view');
    c.ws.close(); assert.ok(await a.wait(m => m.t === 's' && m.r && m.r.includes(c.id)), 'c disconnect removes it');
    b.ws.close(); d.ws.close(); a.ws.close();
  } finally { B.stop(); }
});

test('the colour of a name: two see each other in the same one, and hear of it again only when it changes', async () => {
  const B = await boot();
  try {
    const A = await B.acct('aaaa', 'draen', '가나'), C = await B.acct('bbbb', 'draen', '다라'), mk = (k, al) => { const r = B.db.char(k.cid), d = JSON.parse(r.data); d._sv = Object.assign(d._sv || {}, { al }); B.db.saveChar(r.acc, r.cid, d); }; mk(A, 15000); mk(C, -30000);
    const a = await B.join(A, 0, 0), c = await B.join(C, 300, 0), see = (w, id) => w.wait(m => m.t === 's' && m.a && m.a.some(r => r[0] === id)).then(m => m && m.a.find(r => r[0] === id)[2]);
    assert.equal((await see(a, c.id)).lw, -3); assert.equal((await see(c, a.id)).lw, 2); assert.equal((await a.wait(m => m.t === 'al')).lw, 2); assert.equal((await c.wait(m => m.t === 'al')).lw, -3);
    const pa = [...B.live.all].find(p => p.id === a.id); B.live.alSet(pa, 15500); assert.ok(await a.wait(m => m.t === 'al' && m.v === 15500)); assert.equal(await c.wait(m => m.t === 's' && JSON.stringify(m).includes('"lw"'), 700), null, 'the number alone goes to nobody else');
    B.live.alSet(pa, 32767); assert.ok(await c.wait(m => m.t === 's' && JSON.stringify(m).includes('"lw":3')));
    a.ws.close(); c.ws.close();
  } finally { B.stop(); }
});

test('a client that says how far it shows hears of movement beyond that at a quarter of the pace, and always of where it ended', async () => {
  const B = await boot(); clearInterval(B.live.tickT);
  try {
    const a = await B.join(await B.acct('aaaa', 'draen', '가나'), 0, 0), n = await B.join(await B.acct('bbbb', 'draen', '다라'), 3900, 0), f = await B.join(await B.acct('cccc', 'draen', '마바'), 4800, 0);
    const P = [...B.live.all], pa = P.find(p => p.id === a.id), pn = P.find(p => p.id === n.id), pf = P.find(p => p.id === f.id), out = []; pa.ws.send = s => out.push(JSON.parse(s));
    const run = k => { const L = []; for (let i = 0; i < k; i++) { for (const [q, z] of [[pn, i + 1], [pf, i + 1]]) { q.z = z; q.mv++; } out.length = 0; B.live.tick(); const u = (out.find(m => m.t === 's') || {}).u || []; L.push([u.some(r => r[0] === n.id && r[2] === i + 1), (u.find(r => r[0] === f.id) || [])[2]]); } return L; };
    B.live.tick(); B.live.tick(); let L = run(12); assert.ok(L.every(r => r[0] && r[1] > 0), 'without vw everything comes at once');
    a.send({ t: 'vw', x: 4000, z: 5000 }); await new Promise(r => setTimeout(r, 60)); assert.equal(pa.vwx, 4000);
    L = run(12); assert.ok(L.every(r => r[0]), 'within: every tick'); assert.equal(L.filter(r => r[1] != null).length, 3, 'beyond: one in four'); assert.ok(L.every((r, i) => r[1] == null || r[1] === i + 1), 'and then the newest place');
    let last = 0; for (let i = 0; i < 4; i++) { out.length = 0; B.live.tick(); for (const m of out) for (const r of m.u || []) if (r[0] === f.id) last = r[2]; } assert.equal(last || L.filter(r => r[1] != null).pop()[1], 12, 'the last place arrives though it stands still again');
    pf.x = 3000; pf.mv++; out.length = 0; B.live.tick(); assert.ok(out.some(m => (m.u || []).some(r => r[0] === f.id && r[1] === 3000)), 'back within: at once');
    a.send({ t: 'vw', x: 'no', z: {} }); a.send({ t: 'vw' }); await new Promise(r => setTimeout(r, 40)); assert.equal(pa.vwx, 4000, 'nonsense is ignored');
  } finally { B.stop(); }
});

test('chat: nearby, realm-wide, whisper; flood; duplicate login', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('eeee', 'draen', '하나'), a = await B.join(ka, 0, 0), b = await B.join(await B.acct('ffff', 'draen', '두울'), 500, 0), c = await B.join(await B.acct('gggg', 'draen', '세엣'), 90000, 0);
    a.send({ t: 'chat', c: 0, m: '안녕' });
    assert.equal((await b.wait(m => m.t === 'chat')).m, '안녕'); assert.equal(await c.wait(m => m.t === 'chat', 400), null, 'far player does not hear');
    a.send({ t: 'chat', c: 1, m: '모두 안녕' }); assert.equal((await c.wait(m => m.t === 'chat')).c, 1);
    a.send({ t: 'chat', c: 2, to: '세엣', m: '비밀' }); const w = await c.wait(m => m.t === 'chat'); assert.equal(w.c, 2); assert.equal(w.n, '하나'); assert.equal(await b.wait(m => m.t === 'chat' && m.c === 2, 300), null);
    const p = [...B.live.all].find(q => q.id === a.id); Object.assign(p.chat, { rate: 0, tokens: 4 }); Object.assign(p.shout, { rate: 0, tokens: 1 });   /* one shout left and talk to spare, and neither fills up again: what follows does not hang on how fast this machine is */
    a.send({ t: 'chat', c: 2, to: '없는이름', m: 'x' }); assert.equal((await a.wait(m => m.t === 'err')).c, 'no_target');
    a.send({ t: 'chat', c: 1, m: '또' }); a.send({ t: 'chat', c: 1, m: '또또' });   /* two at once: the third shout is over the limit however slowly this machine got here */
    assert.equal((await a.wait(m => m.t === 'err')).c, 'shout', 'realm-wide chat is slowed');
    const a2 = await B.join(ka, 0, 0); assert.equal((await a.wait(m => m.t === 'bye')).c, 'dup'); assert.ok(a2.id);
    assert.equal((await c.wait(m => m.t === 'chat')).m, '또', 'the shout before it was heard'); assert.equal(await c.wait(m => m.t === 'chat', 200), null, 'the refused one was not'); assert.equal(p.chat.tokens, 1, 'it was the limit on shouts that said no: there was still room to talk');
    for (const x of [a2, b, c]) x.ws.close();
  } finally { B.stop(); }
});

test('bad hello is refused', async () => {
  const B = await boot();
  try {
    const k = await B.acct('hhhh', 'draen', '네엣');
    await assert.rejects(B.join({ tok: 'x'.repeat(40), cid: k.cid }, 0, 0));
    const other = await B.acct('iiii', 'draen', '다섯'); await assert.rejects(B.join({ tok: k.tok, cid: other.cid }, 0, 0), /no_char/);
  } finally { B.stop(); }
});

test('a great spell begun is shown to those about, and dragged off before it is let go the caster is told once that it is given back', async () => {
  const B = await boot();
  try {
    const K = SKNET.indexOf('m_tornado'), kb = await B.acct('bbbb', 'draen', '다라'); { const row = B.db.char(kb.cid), d = JSON.parse(row.data); d.ch = 'mage_m'; d.lv = 50; d.skl = { m_tornado: 1, s2: 1 }; B.db.saveChar(row.acc, row.cid, d); B.db.d.prepare('UPDATE chars SET ch = ? WHERE cid = ?').run('mage_m', row.cid); }
    const a = await B.join(await B.acct('aaaa', 'draen', '가나'), 0, 0), b = await B.join(kb, 1000, 500); await a.wait(m => m.t === 's' && m.a);
    b.send({ t: 'sk', s: 4321, k: K, x: 1400, z: 900, b: 1 }); assert.deepEqual((await a.wait(m => m.t === 's' && m.c, 8000)).c, [[b.id, K + 256, 1400, 900, 4321]], 'begun');
    const p = [...B.live.all].find(q => q.id === b.id); assert.equal(B.live.castBreak(p), true); assert.equal((await b.wait(m => m.t === 'cb', 8000)).k, K); assert.equal(B.live.castBreak(p), false); assert.equal(await b.wait(m => m.t === 'cb', 300), null);
    /* the word of a casting begun says which drag was seen last: not the newest one, and it is told back with nothing taken; the newest, and it is begun */ await new Promise(r => setTimeout(r, 1200)); while (await a.wait(m => m.t === 's' && m.c, 50)); p.drG = Date.now(); p.cgS = null; p.cdS = {}; const mp = p.mpB; b.send({ t: 'sk', s: 4400, k: K, x: 1400, z: 900, b: 1, g: 0 }); assert.equal((await b.wait(m => m.t === 'cb', 8000)).k, K); assert.equal(p.cgS, null); assert.deepEqual(p.cdS, {}); assert.equal(p.mpB, mp); assert.equal(await a.wait(m => m.t === 's' && m.c, 300), null, 'nobody is shown it');
    b.send({ t: 'sk', s: 4500, k: K, x: 1400, z: 900, b: 1, g: p.drG }); assert.deepEqual((await a.wait(m => m.t === 's' && m.c, 8000)).c.map(c => [c[1], c[4]]), [[K + 256, 4500]]); assert.ok(p.cgS); p.cgS = null;
    /* what the others are not shown (too many in a second, or a spot too far off) is begun all the same: whoever is dragged off right after it is told */
    for (const [x, full] of [[1400, 1], [90000, 0]]) { p.skB = full ? { take: () => false } : null; p.cgS = null; p.cdS = {}; p.mpB = mp; b.send({ t: 'sk', s: 1, k: K, x, z: 900, b: 1, g: p.drG }); for (let i = 0; i < 60 && !p.cgS; i++) await new Promise(r => setTimeout(r, 25)); assert.ok(p.cgS, 'begun, x ' + x); } p.cgS = null; p.skB = null;
    /* three of one beat all come over, in their order; of more the last three */ await new Promise(r => setTimeout(r, 1200)); while (await a.wait(m => m.t === 's' && m.c, 50)); const S = SKNET.indexOf('s2'), t0 = B.live.tick; B.live.tick = () => { }; for (let i = 0; i < 4; i++) b.send({ t: 'sk', s: 5000 + i, k: i % 2 ? K : S, x: 1400, z: 900 }); for (let i = 0; i < 300 && !(p.csT === B.live.tk + 1 && p.cs.some(c => c[3] === 5003)); i++) await new Promise(r => setTimeout(r, 20)); B.live.tick = t0; assert.deepEqual((await a.wait(m => m.t === 's' && m.c, 8000)).c.map(c => [c[1], c[4]]), [[K, 5001], [S, 5002], [K, 5003]]);
  } finally { B.stop(); }
});

test('a skill cast is shown to those who see the caster: which and where, nothing else; far, flooded and wild points are dropped', async () => {
  const B = await boot();
  try {
    const kb = await B.acct('bbbb', 'draen', '다라'); { const row = B.db.char(kb.cid), d = JSON.parse(row.data); d.skl = { [SKNET[7]]: 1, [SKNET[1]]: 1 }; B.db.saveChar(row.acc, row.cid, d); }
    const a = await B.join(await B.acct('aaaa', 'draen', '가나'), 0, 0), b = await B.join(kb, 1000, 500), c = await B.join(await B.acct('cccc', 'draen', '마바'), 50000, 0);
    await a.wait(m => m.t === 's' && m.a);
    b.send({ t: 'sk', k: 12, x: 1400, z: 900 }); assert.equal(await a.wait(m => m.t === 's' && m.c, 400), null, 'a skill the caster never learned is not shown to anyone');
    b.send({ t: 'sk', k: 7, x: 1400.4, z: 900 });
    const s = await a.wait(m => m.t === 's' && m.c); assert.deepEqual(s.c.map(r => r.slice(0, 4)), [[b.id, 7, 1400, 900]]); assert.ok(Number.isInteger(s.c[0][4]) && s.c[0][4] >= 0 && s.c[0][4] < 100000, 'and when');
    assert.equal(await c.wait(m => m.t === 's' && m.c, 400), null, 'out of view: not told');
    assert.equal(await b.wait(m => m.t === 's' && m.c, 300), null, 'the caster is not told of its own cast');
    b.send({ t: 'sk', k: 7, x: 90000, z: 0 }); b.send({ t: 'sk', k: 999, x: 1000, z: 500 }); b.send({ t: 'sk', k: 'x', x: 'y', z: 1 });
    assert.equal(await a.wait(m => m.t === 's' && m.c, 400), null, 'a point far from the caster or a bad kind is dropped');
    for (let i = 0; i < 40; i++) b.send({ t: 'sk', k: 1, x: 1000, z: 500 }); await new Promise(r => setTimeout(r, 500));
    const n = a.box.filter(m => m.t === 's' && m.c).length; assert.ok(n >= 1 && n <= 7, 'flood is held to the bucket: ' + n);
    a.ws.close(); b.ws.close(); c.ws.close();
  } finally { B.stop(); }
});

test('the shape others see is the one the server saved: not without the book, not above the level, whatever the client sends', async () => {
  const B = await boot();
  try {
    const ka = await B.acct('eeee', 'draen', '차카'), kb = await B.acct('ffff', 'draen', '타파');
    const set = (k, f) => { const row = B.db.char(k.cid), d = JSON.parse(row.data); f(d); B.db.saveChar(row.acc, row.cid, d); };
    set(kb, d => { d.mor = 'w70'; });   /* no book, and Lv5 */
    const ws = (k, x, z, mo) => new Promise((ok, no) => { const w = new WebSocket(B.url), box = []; w.on('open', () => w.send(JSON.stringify({ t: 'hi', v: VERSION, tok: k.tok, cid: k.cid, x, z, ap: { lk: 'knight_m', ly: [], lv: 5, mo } }))); w.on('message', d => { const m = JSON.parse(d); box.push(m); if (m.t === 'ok') ok({ w, box }); }); w.on('error', no); });
    const a = await ws(ka, 0, 0, ''), b = await ws(kb, 300, 0, 'w70'), pb = B.live.byAcc.get('ffff'), nap = () => new Promise(r => setTimeout(r, 200));
    assert.equal(pb.ap.mo, '', 'no book: no shape');
    set(kb, d => { d.cb = { look: 1 }; d.mor = 'w70'; }); b.w.send(JSON.stringify({ t: 'ap', lk: 'knight_m', ly: [], lv: 5, mo: 'w70' })); await nap(); assert.equal(pb.ap.mo, '', 'Lv5 cannot show a Lv45 shape');
    set(kb, d => { d.mor = 'w27'; }); b.w.send(JSON.stringify({ t: 'ap', lk: 'knight_m', ly: [], lv: 5, mo: 'w70' })); await nap(); assert.equal(pb.ap.mo, 'w27', 'the saved shape, not the one sent');
    b.w.send(JSON.stringify({ t: 'ap', lk: 'knight_m', ly: [], lv: 5, mo: 'draen' })); await nap(); assert.equal(pb.ap.mo, 'w27');
    a.w.close(); b.w.close();
  } finally { B.stop(); }
});

test('a full world: MAX_PLAYERS holds here too, the smaller of it and the operator\'s limit; who is in, who dropped out a moment ago and the owner come in all the same', async () => {
  const B = await boot({ MAX_PLAYERS: 2 }), no = (a, more) => assert.rejects(B.join(a, 0, 0, more), /"c":"full"/), out = async c => { const n = B.live.byAcc.size; c.ws.close(); for (let i = 0; i < 100 && B.live.byAcc.size >= n; i++) await new Promise(r => setTimeout(r, 20)); };
  try {
    const A = []; for (let i = 0; i < 5; i++) A.push(await B.acct('full0' + i, 'draen', '가나다라마'[i] + '손님')); B.live.isMaster = acc => acc === 'full04';
    const a = await B.join(A[0], 0, 0), b = await B.join(A[1], 0, 0); await no(A[2]); assert.equal(B.live.byAcc.size, 2);
    const a2 = await B.join(A[0], 0, 0); assert.ok(await a.wait(m => m.t === 'bye')); assert.equal(B.live.byAcc.size, 2, 'the same account anew takes its own place');
    await out(b); const c = await B.join(A[2], 0, 0); await no(A[3]); const b2 = await B.join(A[1], 0, 0, { re: 1 }); assert.equal(B.live.byAcc.size, 3, 'the one whose line broke is back, though somebody took the place'); await no(A[3]);
    const own = await B.join(A[4], 0, 0); assert.equal(B.live.byAcc.size, 4); await out(own); await out(b2); await out(c); assert.equal(B.live.byAcc.size, 1);
    for (const k of B.live.wentT.keys()) B.live.wentT.set(k, Date.now() - 181e3); const d = await B.join(A[3], 0, 0); await no(A[1]); await no(A[2]); await out(d); assert.deepEqual([...B.live.wentT.keys()], ['full03'], 'those long gone are forgotten');
    B.live.wentT.clear(); B.live.cap = () => 1; assert.equal(B.live.limit(), 1); await no(A[3]); B.live.cap = () => 5; assert.equal(B.live.limit(), 2); B.live.cap = () => ''; assert.equal(B.live.limit(), 2); B.live.max = 0; assert.equal(B.live.limit(), 0); await B.join(A[3], 0, 0); await B.join(A[2], 0, 0); assert.equal(B.live.byAcc.size, 3); assert.ok(a2);
  } finally { B.stop(); }
});

test('words faster than the server takes them are dropped; a phone that says a second of them at once now and then stays, a flood is sent away', async () => {
  const shut = [], L = Object.assign(Object.create(Live.prototype), { stats: { msgs: 0 }, cnt: { msgs: 0 } }), now = Date.now() / 1000; let t = now; const p = { id: 0, bucket: { take: () => false }, drops: 0, dropT: 0, last: 0, ws: { close: c => shut.push(c) } }; const real = Date.now; Date.now = () => t * 1000;
  try { for (let k = 0; k < 30; k++) { for (let i = 0; i < 60; i++) L.onMsg(p, '{}', false); t += 40; } assert.deepEqual(shut, [], 'thirty times sixty, each well after the last'); for (let i = 0; i < 260; i++) L.onMsg(p, '{}', false); assert.equal(shut[0], 4008); } finally { Date.now = real; }
});

test('a word that cannot be worked through is answered as one that cannot be read, and everybody plays on', async () => {
  const B = await boot(), ce = console.error, said = []; console.error = (...a) => said.push(a);
  try { const a = await B.join(await B.acct('aaaa', 'draen', '가나'), 0, 0), b = await B.join(await B.acct('bbbb', 'draen', '다라'), 1000, 500), om = B.live.onMsg; await a.wait(m => m.t === 's' && m.a);
    B.live.onMsg = function (p, d, x) { if (String(d).includes('"zz"')) throw new Error('zz'); return om.call(this, p, d, x); }; for (let i = 0; i < 3; i++) { a.send({ t: 'zz' }); assert.equal((await a.wait(m => m.t === 'err', 8000)).c, 'bad_msg'); }
    a.send({ t: 'ping', c: 5 }); assert.equal((await a.wait(m => m.t === 'pong', 8000)).c, 5); b.send({ t: 'ping', c: 6 }); assert.equal((await b.wait(m => m.t === 'pong', 8000)).c, 6); assert.equal(said.length, 1); assert.equal(B.live.stats.odd, 3);
  } finally { console.error = ce; B.stop(); }
});
