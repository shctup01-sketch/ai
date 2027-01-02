'use strict';
// Who dies and closes the window (or whose line drops) gets up in the town, as with the button, and the fall is paid for once.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), http = require('http'), WebSocket = require('ws');
const { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { Terrain } = require('../src/terrain'), { Tickets } = require('../src/tickets'), { page } = require('./page');
const T = new Terrain(), HOME = T.start().map(v => Math.round(v * 100)), FAR = [4112947, 844439], nap = ms => new Promise(r => setTimeout(r, ms));   /* FAR: the fifth floor of the crypt */

async function boot(db) {
  const live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: new Terrain() }), wss = new WebSocket.Server({ noServer: true }), srv = http.createServer(); srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, ws => live.conn(ws, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const join = (a, at, re) => new Promise((ok, no) => { const ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}/live`), box = []; ws.on('message', d => box.push(JSON.parse(d))); ws.on('error', no);
    ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, hv: 1, tok: a.tok, cid: a.cid, x: at[0], z: at[1], re: re ? 1 : 0, ap: { lk: 'knight_m', ly: [], lv: 30 } })));
    const wait = async (f, ms = 1500) => { for (const t = Date.now(); Date.now() - t < ms;) { const i = box.findIndex(f); if (i >= 0) return box.splice(i, 1)[0]; await nap(15); } return null; }, me = () => [...live.all].find(p => p.id && p.cid === a.cid);
    const say = async (f, h, xz) => { const p = me(); ws.send(JSON.stringify({ t: 'mv', x: xz ? xz[0] : p.x, z: xz ? xz[1] : p.z, d: 0, a: 0, f, h, hm: 300 })); await nap(60); }, out = async () => { ws.close(); for (let i = 0; i < 100 && me(); i++) await nap(10); };
    wait(m => /^(ok|err|bye)$/.test(m.t)).then(m => m && m.t === 'ok' ? ok({ ws, wait, me, say, out }) : no(new Error(JSON.stringify(m)))); });
  return { live, join, stop: () => { live.close(); wss.close(); srv.close(); } };
}
const acct = async (db, id, nm) => { const r = await db.register(id, 'abc123'); return { tok: r.tok, cid: db.createChar(id, 'draen', 'knight_m', nm, { lv: 30, exp: 1e6 }, 30).cid }; };
const falls = B => { const L = [], was = B.live.alSave.bind(B.live); B.live.alSave = (p, f) => { L.push(p.cid); return was(p, f); }; return L; };
const near = (p, at) => Math.hypot(p.x - at[0], p.z - at[1]) < 5;

test('the window closed while lying dead: up in the town, whatever place the page names, and nothing is taken again', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'), L = falls(B); B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); assert.ok(near(a.me(), FAR)); await a.say(0, 300); await a.say(1, 0); assert.equal(a.me().dead, true); assert.equal(L.length, 1, 'the fall is paid for'); await a.out();
    for (let i = 0; i < 3; i++) { a = await B.join(A, FAR); assert.ok(near(a.me(), HOME), 'in the town: ' + [a.me().x, a.me().z]); const m = await a.wait(q => q.t === 'pos' && q.j === 1); assert.ok(m && m.up === 1 && m.x === HOME[0] && m.z === HOME[1]); if (i === 1) await a.say(0, 300); await a.out(); }
    assert.equal(L.length, 1);
    a = await B.join(A, HOME); assert.equal(await a.wait(q => q.t === 'pos', 200), null, 'a page that knows is left alone'); a.ws.close();
  } finally { B.stop(); db.close(); } });

test('the line drops while lying there: the same page is stood up; one that goes on lying pays nothing more', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'), L = falls(B); B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); await a.say(0, 300); await a.say(1, 0); await a.out(); assert.equal(B.live.lay.get(A.cid), 1);
    a = await B.join(A, FAR, 1); const m = await a.wait(q => q.t === 'pos' && q.j === 1); assert.equal(m.up, 1); await a.say(1, 0); assert.equal(L.length, 1, 'a page of before this version lies on, in the town'); await a.say(0, 300); assert.equal(a.me().dead, false);
    await nap(20); a.me().fellT = -1e9; await a.say(1, 0); assert.equal(L.length, 2, 'a new fall is a new fall'); a.ws.close();
  } finally { B.stop(); db.close(); } });

test('fallen by the count of the server while the phone slept: in the town, paid for once, and the page is told that it fell', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'), L = falls(B); B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); await a.say(0, 300); B.live.down(a.me()); assert.equal(L.length, 1); await a.out(); assert.equal(B.live.lay.get(A.cid), 2);
    a = await B.join(A, FAR, 1); const m = await a.wait(q => q.t === 'pos' && q.j === 1); assert.equal(m.up, 2); assert.ok(near(a.me(), HOME)); await a.say(0, 300); assert.equal(L.length, 1); await a.out(); assert.equal(B.live.lay.has(A.cid), false);
    a = await B.join(A, FAR); await a.say(0, 300); B.live.down(a.me()); await a.say(1, 0); await a.out(); assert.equal(B.live.lay.get(A.cid), 1, 'its screen had shown it');
  } finally { B.stop(); db.close(); } });

test('a restart of the server while lying dead: the same, from the kept table', async () => {
  const db = new Db(':memory:'); let B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'); B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); await a.say(0, 300); await a.say(1, 0); B.live.saveAll(); const r = db.d.prepare('SELECT x, z FROM char_pos WHERE cid = ?').get(A.cid); assert.deepEqual([r.x, r.z], HOME); B.stop();
    B = await boot(db); const L = falls(B); a = await B.join(A, FAR, 1); const m = await a.wait(q => q.t === 'pos' && q.j === 1); assert.ok(m && m.up === 1); await a.say(1, 0); assert.equal(L.length, 0); a.ws.close();
  } finally { B.stop(); db.close(); } });

test('who leaves alive is where they stood, and who was up again before leaving as well', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'); B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); await a.say(0, 300); await a.out(); a = await B.join(A, FAR); assert.ok(near(a.me(), FAR)); await a.say(1, 0); await a.say(0, 300, HOME); assert.ok(near(a.me(), HOME)); await a.out();
    a = await B.join(A, HOME); await a.say(0, 300); a.me().x = FAR[0]; a.me().z = FAR[1]; await a.out(); a = await B.join(A, FAR); assert.ok(near(a.me(), FAR), 'a later walk counts'); assert.equal(await a.wait(q => q.t === 'pos', 200), null); a.ws.close();
  } finally { B.stop(); db.close(); } });

test('the page: saved in the town while lying dead, and stood up when the server says so', () => {
  const rf = fs.readFileSync; let P; fs.readFileSync = (f, ...a) => { const r = rf(f, ...a); return typeof r === 'string' && /index\.html$/.test(String(f)) ? r.replace('const LIV = ONL ?', 'const LIV = true ?') : r; }; try { P = page({ search: '?play=knight_m' }); } finally { fs.readFileSync = rf; }
  const { ev, land } = P; land(); const s = JSON.parse(ev('JSON.stringify(startAt())'));
  ev('POSOK = 1; P.x = -141; P.z = -831; P.dead = false; save0(); 0'); assert.deepEqual(JSON.parse(ev('JSON.stringify([S.px, S.pz])')), [-141, -831]);
  ev('P.dead = true; P.hp = 0; P.anim = "death"; save0(); 0'); assert.deepEqual(JSON.parse(ev('JSON.stringify([S.px, S.pz])')), s); assert.equal(ev('S.zn'), ev('WORLD.towns[0].n'));
  ev('DU.dead = clock + 9; P.x = -20; P.z = -60; S.px = 1; save0(); DU.dead = 0; 0'); assert.equal(ev('S.px'), 1, 'not one who lies in a duel');
  ev('SVM.on = true; P.x = 41129; P.z = 8444; 0'); ev(`livMsg({ t: 'pos', x: ${HOME[0]}, z: ${HOME[1]}, j: 1, up: 1 }); 0`);
  const S0 = () => { assert.equal(ev('P.dead'), false); assert.equal(ev('P.hp === ST.maxHp && P.mp === ST.maxMp && P.anim === "idle"'), true); assert.ok(Math.hypot(ev('P.x') - HOME[0] / 100, ev('P.z') - HOME[1] / 100) < 0.1); }; S0();
  const pos = up => ev(`globalThis.__n = LOG.length; P.x = 41129; P.z = 8444; P.hp = 7; P.auto = true; livMsg({ t: 'pos', x: ${HOME[0]}, z: ${HOME[1]}, j: 1${up} }); 0`);
  pos(', up: 2'); S0(); assert.equal(ev('P.auto'), false, 'fallen while the line was down'); pos(', up: 1'); assert.equal(ev('P.hp === 7 && P.auto'), true, 'up again before the line was back: nothing more'); pos(''); assert.equal(ev('P.hp === 7 && P.auto'), true);
});

test('who comes in while the bonfire burns is told of it, also one who is stood up in the town; while it is cold nothing is said', async () => {
  const db = new Db(':memory:'), B = await boot(db); try { const A = await acct(db, 'aaaa', '가나'), seen = []; B.live.fireOf = srv => { seen.push(srv); return { t: 'bf', l: 3600e3 }; }; B.live.lastPos.set(A.cid, FAR);
    let a = await B.join(A, FAR); assert.deepEqual(await a.wait(q => q.t === 'bf'), { t: 'bf', l: 3600e3 }); assert.deepEqual(seen, ['draen']); await a.say(0, 300); await a.say(1, 0); await a.out();
    a = await B.join(A, FAR); assert.ok(await a.wait(q => q.t === 'bf')); assert.equal((await a.wait(q => q.t === 'pos' && q.j === 1)).up, 1); await a.out();
    B.live.fireOf = () => null; a = await B.join(A, HOME); assert.equal(await a.wait(q => q.t === 'bf', 200), null); a.ws.close();
  } finally { B.stop(); db.close(); } });
