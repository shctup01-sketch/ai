'use strict';
// The test run: undecided values stop nobody, the age check is for new accounts only, the head count, the last day, leaving, old records, the closed shop, the reset.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const { Db } = require('../src/db'), { Api } = require('../src/api'), { Admin, totp } = require('../src/admin'), { Stats } = require('../src/stats'), { Control } = require('../src/control'), { Tune } = require('../src/tune'), { Invite } = require('../src/invite'), { Trial } = require('../src/trial'), Master = require('../src/master'), { Live } = require('../src/live');
const DAY = 86400e3;
async function boot(o = {}) {
  let now = Date.UTC(2026, 11, 25, 3, 0); const clock = () => now, db = new Db(o.file || ':memory:'), stats = new Stats({ db, every: 0, now: clock });
  if (o.before) await o.before(db);
  const adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' }, now: clock }); await adm.boot;
  const cfg = { NO_WHERE: 1, MAX_PLAYERS: 40, CASH_TEST: '1' }, tune = new Tune({ db, now: clock }), api = new Api({ cfg, db, ipOf: () => '1.2.3.4', stats });
  const live = { limit: Live.prototype.limit, full: Live.prototype.full, max: 0, wentT: new Map(), byAcc: new Map(), lastPos: new Map(), out: [], kick(a, w) { if (!this.byAcc.delete(a)) return 0; this.out.push([a, w]); return 1; }, health() { return { live: this.byAcc.size }; } };
  api.invite = new Invite({ cfg, db, admin: adm, now: clock }); const T = api.trial = new Trial({ db, admin: adm, live, stats, now: clock, invite: api.invite, isMaster: o.isMaster }), ctl = new Control({ cfg, db, admin: adm, stats, tune, now: clock, env: {}, trial: T });
  const srv = http.createServer((q, r) => { if (api.handle(q, r) || adm.handle(q, r)) return; r.writeHead(404); r.end(); }); await new Promise(k => srv.listen(0, '127.0.0.1', k)); const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, b, h) => { api.authIp.clear(); const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: b ? JSON.stringify(b) : undefined }); return { s: r.status, j: await r.json().catch(() => null), h: r.headers }; };
  const own = {}, enter = async () => { adm.tries.clear(); const r = await call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(adm.q.get.get('boss_one').totp, Math.floor(now / 30000)) }); own.cookie = r.h.get('set-cookie').split(';')[0]; }; await enter();
  const reg = (id, x) => call('POST', '/api/register', Object.assign({ id, pw: 'abc123', by: 1990, ok: 1 }, x)), set = async b => { if ((await call('GET', '/admin/api/me', null, own)).s === 401) await enter(); return call('POST', '/admin/api/trial', b, own); }, bear = t => ({ authorization: 'Bearer ' + t });
  const mk = async (id, nm) => { const tok = (await reg(id)).j.tok, cid = (await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm, data: {} }, bear(tok))).j.cid; return { tok, cid, op: (op, a) => call('POST', '/api/op/' + cid, { op, a }, bear(tok)) }; };
  return { db, api, adm, stats, T, live, ctl, call, own, reg, set, mk, bear, tick: ms => { now += ms; }, now: clock, stop: () => { srv.close(); api.close(); stats.close(); db.close(); } };
}

test('nothing decided: old accounts come and go as before, new ones give a year of birth and tick the box', async () => {
  const X = await boot({ before: db => db.register('old01', 'abc123') }); try {
    const P = (await X.call('GET', '/api/trial')).j; assert.deepEqual([P.on, P.end, P.over, P.full, P.min, P.shop, P.free, P.tpf, P.tpl, P.busy], [1, '', 0, 0, 14, 1, 1, 300, 15, 0]);
    X.tick(900 * DAY); const l = await X.call('POST', '/api/login', { id: 'old01', pw: 'abc123' }); assert.equal(l.s, 200); assert.equal((await X.call('GET', '/api/me', null, X.bear(l.j.tok))).s, 200); X.tick(-900 * DAY);
    for (const [b, e] of [[{ by: undefined }, 'birth_need'], [{ by: 1800 }, 'birth_need'], [{ by: '아' }, 'birth_need'], [{ by: 2027 }, 'birth_need'], [{ ok: 0 }, 'agree_need'], [{ by: 2013 }, 'too_young']]) assert.equal((await X.reg('new01', b)).j.err, e, JSON.stringify(b));
    assert.equal(X.db.counts().accounts, 1); assert.equal((await X.reg('new01', { by: '2012' })).s, 200); assert.equal(X.db.account('new01').meta.by, 2012);
    assert.ok(!JSON.stringify((await X.call('POST', '/api/login', { id: 'new01', pw: 'abc123' })).j).includes('2012'));   // it stays on the server
    await X.set({ grade: '19' }); assert.equal((await X.reg('new02', { by: 2009 })).j.min, 19); await X.set({ grade: '', under14: '1' }); assert.equal((await X.reg('new02', { by: 2015 })).s, 200);
  } finally { X.stop(); } });

test('the head count: full is full, also for many at once, and leaving does not free a place', async () => {
  const X = await boot(); try { await X.set({ max: 3 }); const R = await Promise.all(['a001', 'a002', 'a003', 'a004', 'a005', 'a006'].map(i => X.reg(i))); assert.equal(R.filter(r => r.s === 200).length, 3); assert.ok(R.filter(r => r.s !== 200).every(r => r.s === 403 && r.j.err === 'test_full'));
    const id = ['a001', 'a002', 'a003', 'a004', 'a005', 'a006'][R.findIndex(r => r.s === 200)]; assert.equal((await X.call('POST', '/api/leave', { id, pw: 'abc123', ok: 1 })).s, 200); assert.equal((await X.reg('b001')).j.err, 'test_full'); assert.equal((await X.call('GET', '/api/trial')).j.full, 1);
    await X.set({ max: 20000 }); assert.equal((await X.reg('b001')).s, 200); } finally { X.stop(); } });

test('the last day: open until midnight in Seoul, then nobody; leaving still works; taking the date away opens it again', async () => {
  const X = await boot(); try { const A = await X.mk('hero01', '하나'); X.live.byAcc.set('hero01', {}); await X.set({ start: '2026-12-01', end: '2026-12-26' });
    X.tick(36 * 3600e3 - 60e3 - 1 * 60e3); X.T.tick(); assert.equal(X.T.over(), false); assert.equal((await X.call('GET', '/api/me', null, X.bear(A.tok))).s, 200); assert.equal(X.live.byAcc.size, 1);
    X.tick(3 * 60e3); X.T.tick(); assert.deepEqual(X.live.out, [['hero01', 'over']]); assert.equal(X.db.auth(A.tok), null);
    for (const [m, p, b, h] of [['POST', '/api/login', { id: 'hero01', pw: 'abc123' }], ['POST', '/api/register', { id: 'late01', pw: 'abc123', by: 1990, ok: 1 }], ['GET', '/api/me', null, X.bear(A.tok)]]) { const r = await X.call(m, p, b, h); assert.deepEqual([r.s, r.j.err], [403, 'test_over'], p); }
    await X.set({ end: '' }); assert.equal((await X.call('GET', '/api/me', null, X.bear(A.tok))).s, 200); await X.set({ end: '2026-12-26' });
    assert.equal((await X.call('POST', '/api/leave', { id: 'hero01', pw: 'abc123', ok: 1 })).s, 200); await X.set({ on: 0 }); assert.equal((await X.reg('late01')).s, 200);   // the official opening: the date no longer counts
  } finally { X.stop(); } });

test('leaving: only with the right password; nothing that names them stays; others keep theirs; the owner cannot leave', async () => {
  const X = await boot({ isMaster: i => i === 'boss01' }); try { const A = await X.mk('hero01', '하나'), B = await X.mk('hero02', '두리'), C = await X.mk('boss01', '주인'); const d = X.db.d, G = X.api.guild;
    const gid = Number(G.q.add.run('draen', '첫혈맹', '첫혈맹', 'cr_wolf', '', A.cid, 1).lastInsertRowid); G.q.join.run(A.cid, gid, '하나', 'knight_m', 1, 4, 1); G.q.join.run(B.cid, gid, '두리', 'knight_m', 1, 0, 2); d.prepare('UPDATE guilds SET wh = ? WHERE gid = ?').run(JSON.stringify([{ id: 'x', by: A.cid }, { id: 'y', by: B.cid }]), gid);
    d.prepare('INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES (?, ?, ?, ?, ?, ?)').run(B.cid, 'draen', 1, '두리', 'knight_m', JSON.stringify({ h: [{ t: '판매 검 → 하나', g: 1 }, { t: '매입 검 ×1 ← 두하나', g: 1 }] })); d.prepare('INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES (?, ?, ?, ?, ?, ?)').run(A.cid, 'draen', 2, '하나', 'knight_m', '{}');
    X.stats.drop('draen', A.cid, 'scrA', 1, 1, 'boss'); X.stats.boss('draen', 'boss', 'kill', A.cid, 0, null); X.stats.trade('draen', 'gold', 1, 5, 'trade', A.cid, B.cid); X.stats.sessStart(A.cid, 'draen', '5.5.5.5'); const wk = X.T.weekly = X.api.weekly, MT1 = { lv: 5 }; for (const i of ['hero01', 'hero02']) wk.hunt('draen', i, MT1, 5, X.now()); wk.flush(X.now() + 599e3); /* still waiting in memory when the account goes */ wk.hunt('draen', 'hero01', MT1, 5, X.now() + 600e3); assert.equal(d.prepare('SELECT COUNT(*) n FROM hunt_day').get().n, 2); X.ctl.raise(X.now(), 'big_trade', A.cid + '>' + B.cid, '하나 → 두리', 1);
    assert.deepEqual([(await X.call('POST', '/api/leave', { id: 'hero01', pw: 'wrong1', ok: 1 })).s, (await X.call('POST', '/api/leave', { id: 'hero01', pw: 'abc123' })).s, (await X.call('POST', '/api/leave', { id: 'boss01', pw: 'abc123', ok: 1 })).j.err], [401, 400, 'master']); assert.ok(X.db.account('hero01') && X.db.account('boss01'));
    X.live.byAcc.set('hero01', {}); assert.equal((await X.call('POST', '/api/leave', { id: 'hero01', pw: 'abc123', ok: 1 })).s, 200); assert.deepEqual(X.live.out, [['hero01', 'left']]); wk.flush(X.now() + 600e3); assert.equal(d.prepare('SELECT COUNT(*) n FROM hunt_day').get().n, 1); assert.equal((await X.call('GET', '/api/me', null, X.bear(A.tok))).s, 401);
    for (const { name } of d.prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").all()) { const s = JSON.stringify(d.prepare(`SELECT * FROM "${name}"`).all()); for (const w of [A.cid, 'hero01', '"하나"', '→ 하나', '하나 →']) assert.ok(!s.includes(w), name + ' still holds ' + w); }
    assert.equal(d.prepare('SELECT COUNT(*) n FROM drops_log').get().n, 1); assert.ok(d.prepare('SELECT v FROM stalls').get().v.includes('두하나')); const g = d.prepare('SELECT * FROM guilds').get(); assert.equal(g.own, B.cid); assert.deepEqual(JSON.parse(g.wh), [{ id: 'y', by: B.cid }]); assert.equal((await B.op('gme', {})).s, 200);
    assert.equal((await X.reg('hero01')).s, 200);   // the id is free again
    const L = (await X.call('GET', '/admin/api/accounts/look?id=hero02', null, X.own)).j; assert.equal(L.chars[0].nm, '두리'); assert.equal((await X.call('POST', '/admin/api/accounts/delete', { id: 'hero02' })).s, 401); assert.equal((await X.call('POST', '/admin/api/accounts/delete', { id: 'hero02' }, X.own)).s, 200); assert.equal(X.db.account('hero02'), null); assert.equal(d.prepare('SELECT COUNT(*) n FROM guilds').get().n, 0);
    assert.ok(!JSON.stringify((await X.call('GET', '/admin/api/audit', null, X.own)).j).includes('hero02')); assert.ok(C.cid);
  } finally { X.stop(); } });

test('old records: kept while undecided, gone after the set days; the shop is shut until it is opened; how many at once', async () => {
  const X = await boot(); try { const A = await X.mk('hero01', '하나'), n = t => X.db.d.prepare(`SELECT COUNT(*) n FROM ${t}`).get().n; X.stats.drop('draen', A.cid, 'scrA', 1, 0, 'w1'); X.stats.boss('draen', 'boss', 'kill', A.cid, 0, null); X.stats.trade('draen', 'x', 1, 5, 'stall', A.cid, A.cid); X.ctl.raise(X.now(), 'macro', A.cid, 'x', 1); X.stats.flush();
    X.tick(400 * DAY); X.T.tick(); assert.deepEqual(['drops_log', 'boss_log', 'trades_log', 'alerts'].map(n), [1, 1, 1, 1]); assert.equal((await X.set({ keep: 5 })).s, 400);
    X.stats.drop('draen', A.cid, 'scrA', 1, 0, 'w1'); await X.set({ keep: 365 }); assert.deepEqual(['drops_log', 'boss_log', 'trades_log', 'alerts'].map(n), [1, 0, 0, 0]);
    X.api.cfg.CASH_TEST = '0'; assert.ok((await A.op('cpay', { i: 0 })).j.r.add > 0, 'the test run: free, whatever the server file says'); await X.set({ on: 0 }); assert.equal((await A.op('cpay', { i: 0 })).j.err, 'no_payments', 'the opening ends it by itself'); await X.set({ on: 1, free: 0, tpf: 200 }); assert.equal((await X.call('GET', '/api/trial')).j.tpf, 200); X.api.cfg.CASH_TEST = '1';
    for (const o of ['cbuy', 'cpay']) assert.equal((await A.op(o, { i: 0, id: 'bag' })).j.err, 'shop_shut'); await X.set({ shop: 1 }); assert.ok((await A.op('cpay', { i: 0 })).j.r.add > 0);
    assert.equal(X.live.full('q'), false); await X.set({ cap: 2 }); X.live.byAcc.set('a', {}).set('b', {}); assert.deepEqual([X.live.full('q'), X.live.full('a')], [true, false]); assert.equal((await X.call('GET', '/api/trial')).j.busy, 1); assert.equal((await X.call('GET', '/api/trial')).j.top, 1); await X.set({ cap: '' }); assert.equal(X.live.full('q'), false); assert.equal((await X.call('GET', '/api/trial')).j.top, 0);
    const T0 = async () => { const T = (await X.call('GET', '/admin/api/trial', null, X.own)).j; return [T.lim, T.srv]; }; X.live.max = 2; assert.equal(X.live.full('q'), true, 'nothing set by the operator: the server\'s own limit holds'); assert.equal((await X.call('GET', '/api/trial')).j.busy, 1); assert.deepEqual(await T0(), [2, 2]);
    const mine = async () => (await X.call('GET', '/api/trial', null, X.bear(A.tok))).j.busy; assert.equal(await mine(), 1); X.live.wentT.set('hero01', Date.now()); assert.equal(await mine(), 0, 'one who has just dropped out is not turned away before the door'); X.live.wentT.clear(); X.live.isMaster = a => a === 'hero01'; assert.equal(await mine(), 0, 'nor is the owner'); assert.equal((await X.call('GET', '/api/trial', null, X.bear(A.tok))).j.top, 1, 'the world is full all the same'); X.live.isMaster = () => false; assert.equal(await mine(), 1);
    await X.set({ cap: 5 }); assert.equal(X.live.full('q'), true, 'the smaller of the two'); assert.deepEqual(await T0(), [2, 2]); X.live.max = 9; assert.equal(X.live.full('q'), false); assert.deepEqual(await T0(), [5, 9]);
    assert.equal((await X.set({ start: '2028-02-30' })).s, 400); assert.equal((await X.set({ start: '2028-02-10', end: '2028-02-01' })).j.err, 'bad_dates'); assert.equal((await X.call('POST', '/admin/api/trial', { max: 1 })).s, 401);
    const t2 = new Trial({ db: X.db, now: X.now }); assert.equal(t2.c.keep, 365);   // the values outlive a restart
  } finally { X.stop(); } });

test('the reset: only shows at first, refuses while the server runs, then erases play and keeps the control room', async () => {
  const D = fs.mkdtempSync(path.join(os.tmpdir(), 'draen-reset-')), file = path.join(D, 'draen.db'), run = (...a) => spawnSync(process.execPath, [path.join(__dirname, '../tools/reset.js'), ...a], { env: Object.assign({}, process.env, { DATA_DIR: D, DB_FILE: '', PORT: '1', MASTER_ACC_SHA: require('crypto').createHash('sha256').update('draen-master:boss01').digest('hex') }), encoding: 'utf8' });
  const X = await boot({ file, isMaster: i => i === 'boss01' }); try { await X.db.register('boss01', 'abc123'); const A = await X.mk('hero01', '하나'); X.db.setCash('hero01', 500); X.stats.drop('draen', A.cid, 'scrA', 1, 0, 'w1'); X.stats.flush(); await X.set({ keep: 365 });
    const r = run('--accounts', 'keep', '--no-backup', '--yes', '초기화'); assert.equal(r.status, 1, r.stdout); assert.match(r.stdout, /서버가 켜져/); assert.equal(X.db.counts().chars, 1); } finally { X.stop(); }
  const peek = () => { const db = new Db(file), o = [db.counts().accounts, db.counts().chars, (db.account('hero01') || {}).cash, db.d.prepare('SELECT COUNT(*) n FROM drops_log').get().n, db.d.prepare('SELECT COUNT(*) n FROM admins').get().n]; db.close(); return o; };
  let r = run(); assert.equal(r.status, 0, r.stdout + r.stderr); assert.match(r.stdout, /아무것도 지우지 않았어요/); assert.deepEqual(peek(), [2, 1, 500, 1, 1]);
  assert.equal(run('--accounts', 'keep', '--yes', '초기화').status, 1); assert.equal(run('--accounts', 'keep', '--no-backup', '--yes', 'x').status, 1); assert.deepEqual(peek(), [2, 1, 500, 1, 1]);
  const bk = path.join(D, 'copy.db'); r = run('--accounts', 'keep', '--backup', bk, '--yes', '초기화'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.deepEqual(peek(), [2, 0, 0, 0, 1]); assert.ok(fs.statSync(bk).size > 0);
  r = run('--accounts', 'delete', '--no-backup', '--yes', '초기화'); assert.equal(r.status, 0, r.stdout + r.stderr); assert.deepEqual(peek(), [1, 0, undefined, 0, 1]);   // the owner's own account stays: its id is never given out again
  { const db = new Db(file); assert.ok(db.account('boss01')); assert.equal((await db.login('boss01', 'abc123')).ok, 1); assert.equal(new Trial({ db }).c.keep, 365); db.close(); } fs.rmSync(D, { recursive: true, force: true }); });

test('the list of servers says 가득 참 when the world holds as many as it takes, and 원활 otherwise', () => {
  const { ev } = require('./page').page(); assert.equal(ev('crowdOf({ top: 1, busy: 0 })'), '가득 참'); for (const v of ['null', '{}', '{ top: 0 }', '{ busy: 1, full: 1 }']) assert.equal(ev(`crowdOf(${v})`), '원활', v);
});
