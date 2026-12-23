'use strict';
// A new password for a game account: only an owner, every login ends, nothing else of the account changes, and the password is written nowhere.
const crypto = require('crypto');
process.env.MASTER_ACC_SHA = crypto.createHash('sha256').update('draen-master:boss01').digest('hex');
const test = require('node:test'), assert = require('node:assert'), http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const WebSocket = require('ws');
const { Db } = require('../src/db'), { Api } = require('../src/api'), { Admin, totp } = require('../src/admin'), { Live } = require('../src/live'), { Control } = require('../src/control'), E = require('../src/econ');

async function boot(file) {
  let now = Date.now(); const db = new Db(file || ':memory:'), adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' }, now: () => now }); await adm.boot;
  const live = new Live({ cfg: {}, db, tickets: null, terrain: null }), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.2.3.4', live }); new Control({ cfg: {}, db, admin: adm, live });
  const srv = http.createServer((q, s) => { if (api.handle(q, s) || adm.handle(q, s)) return; s.writeHead(404); s.end(); }), wss = new WebSocket.Server({ server: srv }); wss.on('connection', ws => live.conn(ws, '1.2.3.4')); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const port = srv.address().port, call = async (m, p, body, h) => { api.authIp.clear(); adm.tries.clear(); const r = await fetch(`http://127.0.0.1:${port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, /^\/admin/.test(p) && m !== 'GET' ? { 'x-requested-with': 'draen-admin' } : {}, h || {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json().catch(() => ({})), h: r.headers }; };
  const adLogin = async (id, pw) => { now += 60e3; const r = await call('POST', '/admin/api/login', { id, pw, code: totp(adm.q.get.get(id).totp, Math.floor(now / 30000)) }); assert.equal(r.s, 200); return { cookie: r.h.get('set-cookie').split(';')[0] }; };
  const join = (tok, cid) => new Promise((ok, no) => { const ws = new WebSocket(`ws://127.0.0.1:${port}/live`), got = []; ws.closed = new Promise(c => ws.on('close', code => c(code))); ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', tok, cid, v: 1, x: 0, z: 0, d: 0, ap: {} }))); ws.on('message', m => { const j = JSON.parse(m); got.push(j); if (j.t === 'ok') ok({ ws, got }); if (j.t === 'err') no(new Error(j.c)); }); });
  return { base: `http://127.0.0.1:${port}`, db, adm, api, live, call, adLogin, join, stop: () => { live.close(); clearInterval(live.tickT); wss.close(); srv.closeAllConnections(); srv.close(); api.close(); db.close(); } };
}
const au = t => ({ authorization: 'Bearer ' + t });

test('an owner sets a new password: old logins end at once, characters stay, only the fact is recorded', async () => {
  const T = await boot(); try {
    await T.db.register('hero01', 'oldpass1'); const t1 = (await T.call('POST', '/api/login', { id: 'hero01', pw: 'oldpass1' })).j.tok, t2 = (await T.call('POST', '/api/login', { id: 'hero01', pw: 'oldpass1' })).j.tok;
    await T.db.register('other01', 'oldpass1'); const o = (await T.call('POST', '/api/login', { id: 'other01', pw: 'oldpass1' })).j.tok;
    const cid = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '시험기사', data: {} }, au(t1))).j.cid; T.db.setCash('hero01', 777); const before = JSON.stringify(T.db.char(cid)), W = await T.join(t2, cid); T.db.q.accFail.run(3, Date.now() + 60000, 'hero01');
    const own = await T.adLogin('boss_one', 'long-password-1'), P = (b, h) => T.call('POST', '/admin/api/accounts/password', b, h);
    assert.equal((await P({ id: 'hero01', pw: 'newpass77' })).s, 401);   // nobody logged in
    for (const [id, role] of [['oper_one', 'operator'], ['view_one', 'viewer']]) { await T.call('POST', '/admin/api/admins', { id, pw: 'long-password-2', role }, own); assert.equal((await P({ id: 'hero01', pw: 'newpass77' }, await T.adLogin(id, 'long-password-2'))).j.err, 'role'); }
    assert.equal((await P({ id: 'nobody9', pw: 'newpass77' }, own)).j.err, 'no_acc'); for (const pw of ['short', 'onlyletters', '12345678', 7, undefined, 'a1'.repeat(40)]) assert.equal((await P({ id: 'hero01', pw }, own)).s, 400);
    assert.equal((await T.call('GET', '/api/me', null, au(t1))).s, 200);   // nothing has happened yet
    const r = await P({ id: ' HERO01 ', pw: 'newpass77' }, own); assert.deepEqual([r.s, r.j.chars], [200, 1]);
    assert.equal(await W.ws.closed, 4010); assert.deepEqual(W.got.filter(m => m.t === 'bye'), [{ t: 'bye', c: 'auth' }]);
    for (const t of [t1, t2]) assert.equal((await T.call('GET', '/api/me', null, au(t))).s, 401); assert.equal((await T.call('GET', '/api/me', null, au(o))).s, 200);
    assert.equal(JSON.stringify(T.db.char(cid)), before); assert.equal(T.db.account('hero01').cash, 777);
    assert.equal((await T.call('POST', '/api/login', { id: 'hero01', pw: 'oldpass1' })).s, 401); const n = await T.call('POST', '/api/login', { id: 'hero01', pw: 'newpass77' }); assert.equal(n.s, 200); assert.equal(n.j.chars[0].cid, cid);
    const rows = T.db.d.prepare("SELECT * FROM audit WHERE action = 'account.password'").all(); assert.equal(rows.length, 1); assert.deepEqual([rows[0].admin, rows[0].target], ['boss_one', 'hero01']);
    for (const t of T.db.d.prepare("SELECT name FROM sqlite_master WHERE type = 'table'").all()) assert.ok(!/newpass77|oldpass1/.test(JSON.stringify(T.db.d.prepare(`SELECT * FROM "${t.name}"`).all())), t.name);
  } finally { T.stop(); } });

test('a login or a save already under way does not outlive the change; an owner removed meanwhile changes nothing', async () => {
  const T = await boot(); try {
    await T.db.register('hero01', 'oldpass1'); const inWay = T.db.login('hero01', 'oldpass1'), ch = T.db.setPassword('hero01', 'newpass77'); await Promise.all([inWay, ch]); const L = await inWay; assert.ok(L.err || T.db.auth(L.tok) === null);
    for (let i = 0; i < 6; i++) { const pw = i % 2 ? 'newpass77' : 'newpass88', old = i % 2 ? 'newpass88' : 'newpass77', q = T.db.setPassword('hero01', pw), g = await Promise.all([T.db.login('hero01', old), T.db.login('hero01', old), q]); for (const x of g.slice(0, 2)) assert.ok(x.err || T.db.auth(x.tok) === null); T.db.q.accLogin.run(1, 'hero01'); }
    // a save whose body is still arriving when the password changes
    const tok = T.db.issue('hero01'), cid = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '느린이', data: {} }, au(tok))).j.cid, d = JSON.parse(T.db.char(cid).data); d.qGoal = 12345; const s = JSON.stringify({ data: d });
    const st = await new Promise((ok, no) => { const q = http.request(T.base + '/api/char/' + cid, { method: 'PUT', headers: Object.assign({ 'content-type': 'application/json' }, au(tok)) }, r => { r.resume(); ok(r.statusCode); }); q.on('error', no); q.write(s.slice(0, 20)); setTimeout(async () => { await T.db.setPassword('hero01', 'lastpass9'); q.end(s.slice(20)); }, 80); }); assert.equal(st, 401); assert.ok(!T.db.char(cid).data.includes('12345'));
    const r = await T.db.setPassword('hero01', 'nochange1', () => assert.fail(), () => false); assert.equal(r.err, 'login'); assert.ok((await T.db.login('hero01', 'lastpass9')).ok);
  } finally { T.stop(); } });

test('the server command: asks for the password, never takes it from the command line, and ends the logins', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'setpw-')), file = path.join(dir, 'draen.db'), T = await boot(file); try {
    await T.db.register('hero01', 'oldpass1'); const tok = T.db.issue('hero01'), cid = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'mage_f', nm: '서버시험', data: {} }, au(tok))).j.cid, W = await T.join(tok, cid), before = JSON.stringify(T.db.char(cid));
    const run = (args, input) => spawnSync(process.execPath, [path.join(__dirname, '../tools/setpw.js'), ...args], { input, encoding: 'utf8', env: Object.assign({}, process.env, { DATA_DIR: dir, DB_FILE: '' }) });
    assert.equal(run(['hero01', 'newpass77'], '').status, 1); assert.equal(run(['nobody9'], 'newpass77\nnewpass77\n').status, 1); assert.equal(run(['hero01'], 'newpass77\nnewpass78\n').status, 1); assert.equal(run(['hero01'], 'short\nshort\n').status, 1); assert.equal(T.db.auth(tok), 'hero01');
    const r = run(['hero01'], 'newpass77\nnewpass77\n'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /서버시험/); assert.ok(!/newpass77/.test(r.stdout + r.stderr));
    assert.equal(T.db.auth(tok), null); T.live.heartbeat(60); assert.equal(await W.ws.closed, 4010);   // the running server puts the player out at its next look round
    assert.equal(JSON.stringify(T.db.char(cid)), before); assert.ok((await T.db.login('hero01', 'newpass77')).ok); assert.equal(T.db.d.prepare("SELECT admin FROM audit WHERE action = 'account.password'").get().admin, 'server');
  } finally { T.stop(); fs.rmSync(dir, { recursive: true, force: true }); } });

test('the owner account: a character already played gets skills and gear at login after the change, and keeps what it wore', async () => {
  const T = await boot(); try {
    await T.db.register('boss01', 'oldpass1'); const mk = (ch, nm, f) => { const d = E.fresh({ nm, ch, acc: 'boss01', srv: 'draen' }, ch); f(d); return T.db.createChar('boss01', 'draen', ch, nm, d, 6).cid; };
    const a = mk('knight_m', '키우던기사', d => { d.lv = 23; d.gold = 4321; d.eq.helm = { id: 'hm_fallen', en: 3 }; d.bag = [{ id: 'sw_dk', en: 2 }]; }), worn = JSON.parse(T.db.char(a).data).eq;
    const b = mk('archer_f', '키우던궁수', d => { d.lv = 5; });
    await T.db.setPassword('boss01', 'newpass77'); const all = async () => Object.fromEntries((await T.call('POST', '/api/login', { id: 'boss01', pw: 'newpass77' })).j.chars.map(c => [c.cid, JSON.parse(c.data)])); let C = await all();
    for (const c of [a, b]) { const d = C[c], cls = E.clsOf(d.ch), job = E.jobOf(d.ch, d.job); for (const s of E.GD.SKD[cls]) if (!s.job || s.job === job) assert.ok(d.skl[s.id]); assert.equal(d.eq.wpn.en, 9); }
    const d = C[a]; for (const s in worn) assert.ok(d.bag.some(x => x.id === worn[s].id && (x.en || 0) === (worn[s].en || 0)), s + ' is gone'); assert.ok(d.bag.some(x => x.id === 'sw_dk' && x.en === 2)); assert.deepEqual([d.lv, d.gold, d.nm], [23, 4321, '키우던기사']); assert.ok(C[b].bag.length >= 1);
    const n = d.bag.length; C = await all(); assert.equal(C[a].bag.length, n);   // once
  } finally { T.stop(); } });
