'use strict';
// Deleting a character takes a day by the server's clock; until then it can be kept, holds its place and its name, and nobody plays it.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const { Db } = require('../src/db'), { Api, MAX_CHARS } = require('../src/api'), { WAIT } = require('../src/chardel'), E = require('../src/econ');
const H = 3600e3;

async function boot(live) {
  let now = 1.8e12; const db = new Db(':memory:'), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.2.3.4', live }); api.cdel.now = () => now;
  const srv = http.createServer((q, r) => { if (!api.handle(q, r)) { r.writeHead(404); r.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, b, tok) => { api.authIp.clear(); api.callAcc.clear(); const r = await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: b ? JSON.stringify(b) : undefined }); return { s: r.status, j: await r.json().catch(() => null) }; };
  const user = async id => { const tok = (await call('POST', '/api/register', { id, pw: 'abc123' })).j.tok; return { tok, mk: async nm => { const r = await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm, data: {} }, tok); return r.j.cid || r.j.err; }, list: async () => (await call('GET', '/api/me', null, tok)).j.chars,
    del: cid => call('DELETE', '/api/char/' + cid, null, tok), keep: cid => call('POST', `/api/char/${cid}/keep`, {}, tok), op: (cid, op, a) => call('POST', '/api/op/' + cid, { op, a: a || {} }, tok) }; };
  return { db, api, call, user, tick: ms => { now += ms; }, now: () => now, stop: () => { api.close(); srv.close(); db.close(); } };
}

test('asked for, it waits a day; asking again does not begin the day anew; then it is gone, and its place and name are free', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), c = await A.mk('하나'), k = await A.mk('두리'); assert.equal(WAIT, 24 * H);
    assert.deepEqual((await A.list()).map(x => x.del), [0, 0]); let r = await A.del(c); assert.equal(r.s, 200); assert.equal(r.j.del, WAIT);
    T.tick(10 * H); r = await A.del(c); assert.equal(r.j.del, 14 * H, 'not from the start again'); assert.deepEqual((await A.list()).map(x => x.del), [14 * H, 0]);
    assert.equal((await T.call('GET', '/api/name?srv=draen&nm=' + encodeURIComponent('하나'), null, A.tok)).j.free, false); assert.equal(await A.mk('하나'), 'name_taken');
    T.tick(14 * H - 1); assert.equal((await A.list()).length, 2, 'to the last moment'); T.tick(1); assert.deepEqual((await A.list()).map(x => x.cid), [k]); assert.equal(T.db.char(c), null);
    assert.equal((await A.keep(c)).s, 404, 'too late'); assert.equal((await A.del(c)).s, 404); assert.equal((await T.call('GET', '/api/name?srv=draen&nm=' + encodeURIComponent('하나'), null, A.tok)).j.free, true); assert.equal((await A.mk('하나')).length > 6, true);
  } finally { T.stop(); } });

test('it can be kept after all until the hour comes, with everything it had; the place counts all the while', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), L = []; for (let i = 0; i < MAX_CHARS; i++) L.push(await A.mk('이름' + i)); const before = T.db.char(L[0]).data;
    await A.del(L[0]); assert.equal(await A.mk('새이름'), 'slots_full', 'a waiting character still holds its place'); T.tick(23.9 * H); assert.equal((await A.keep(L[0])).s, 200); T.tick(48 * H);
    assert.equal((await A.list()).length, MAX_CHARS); assert.equal((await A.list())[0].del, 0); assert.equal(T.db.char(L[0]).data, before);
    await A.del(L[0]); assert.equal((await A.list())[0].del, WAIT, 'asked for once more: a whole day again'); T.tick(WAIT); assert.equal((await A.mk('새이름')).length > 6, true, 'the hour has come: the place is free at once, without a look at the list first');
  } finally { T.stop(); } });

test('only its owner; while it waits nothing can be done with it, a last save still counts, and other characters play on', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), B = await T.user('hero02'), c = await A.mk('하나'), k = await A.mk('두리');
    assert.equal((await B.del(c)).s, 404); await A.del(c); assert.equal((await B.keep(c)).s, 404); assert.ok(T.db.char(c).del_at > 0); assert.equal((await T.call('GET', `/api/char/${c}/keep`, null, A.tok)).s, 404);
    const was = T.db.char(c).data; for (const [op, a] of [['sell', { c: 'c_hp1', n: 100, sell: 1 }], ['buy', { id: 'hp1', n: 1 }], ['kill', { k: [{ t: 'w01', x: 0, z: 0 }] }], ['gls', {}], ['trls', {}]]) assert.equal((await A.op(c, op, a)).j.err, 'del_wait', op); assert.equal(T.db.char(c).data, was);
    const d = JSON.parse(was); d.gold = 120; assert.equal((await T.call('PUT', '/api/char/' + c, { data: d }, A.tok)).s, 200); assert.equal(JSON.parse(T.db.char(c).data).gold, 120); assert.ok(T.db.char(c).del_at > 0, 'a save does not call it off');
    assert.ok(!(await A.op(k, 'buy', { id: 'hp1', n: 1 })).j.err); await A.keep(c); assert.ok(!(await A.op(c, 'buy', { id: 'hp1', n: 1 })).j.err);
  } finally { T.stop(); } });

test('the one in the world is led out, the door stays shut to it, and another character of the account is not disturbed', async () => {
  const out = [], live = { byAcc: new Map(), lastPos: new Map(), kick(a, w) { this.byAcc.delete(a); out.push([a, w]); return 1; } }, T = await boot(live); try { const A = await T.user('hero01'), c = await A.mk('하나'), k = await A.mk('두리');
    live.byAcc.set('hero01', { cid: k }); await A.del(c); assert.deepEqual(out, []); await A.keep(c); live.byAcc.set('hero01', { cid: c }); live.lastPos.set(c, [1, 2]); await A.del(c); assert.deepEqual(out, [['hero01', 'del']]);
    const { Live, VERSION } = require('../src/live'), said = [], P = { ws: { close() {} } }, L = Object.assign(Object.create(Live.prototype), { db: T.db, byAcc: new Map(), send: (p, m) => said.push(m) });
    L.hello(P, { v: VERSION, tok: A.tok, cid: c }); assert.ok(JSON.stringify(said).includes('del_wait'), JSON.stringify(said)); assert.equal(P.id, undefined);
    T.tick(WAIT); T.api.cdel.sweep(); assert.ok(!live.lastPos.has(c));
  } finally { T.stop(); } });

test('a guild goes on: the lord\'s place passes on when the lord is gone (not before), a stand and a request go too; the last one takes the guild along', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), B = await T.user('hero02'), C = await T.user('hero03'), a = await A.mk('군주'), b = await B.mk('기사단'), x = await C.mk('지원자');
    for (const c of [a, b, x]) { const r = T.db.char(c), d = JSON.parse(r.data); d.lv = 30; d.gold = 1e6; T.db.saveChar(r.acc, c, d); } let r = await A.op(a, 'gmake', { n: '달빛', cr: 'cr_wolf' }); const gid = r.j.r.gd.gid; await B.op(b, 'gjoin', { gid }); await A.op(a, 'gapp', { n: '기사단', ok: 1 }); await C.op(x, 'gjoin', { gid });
    await A.op(a, 'gput', { c: 'c_hp1' }); await B.op(b, 'gput', { c: 'c_hp1' }); T.db.d.prepare("INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES (?, 'draen', 1, '군주', 'knight_m', '{}')").run(a);
    const G = () => T.db.d.prepare('SELECT own, wh FROM guilds WHERE gid = ?').get(gid), n = (t, c) => T.db.d.prepare(`SELECT COUNT(*) n FROM ${t} WHERE cid = ?`).get(c).n;
    await A.del(a); T.tick(23 * H); T.api.cdel.sweep(); assert.equal(G().own, a); assert.equal(n('gmem', a), 1); assert.equal(n('stalls', a), 1); T.tick(H); T.api.cdel.sweep();
    assert.equal(G().own, b, 'the next in rank leads'); assert.deepEqual(JSON.parse(G().wh).map(o => o.by), [b]); assert.equal(n('gmem', a), 0); assert.equal(n('stalls', a), 0); assert.equal((await B.op(b, 'gapp', { n: '없음', ok: 1 })).j.err, 'gone', 'and has the lord\'s word');
    await C.del(x); T.tick(WAIT); T.api.cdel.sweep(); assert.equal(n('gapp', x), 0); await B.del(b); T.tick(WAIT); T.api.cdel.sweep(); assert.equal(G(), undefined);
  } finally { T.stop(); } });

test('leaving the game does not wait; a database from before gets the new column and nobody in it waits; the time outlives a restart', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), c = await A.mk('하나'); await A.del(c); const { Trial } = require('../src/trial'), { Admin } = require('../src/admin'), adm = new Admin({ db: T.db, ipOf: () => '9.9.9.9', env: {} }), tr = new Trial({ db: T.db, admin: adm });
    assert.equal(tr.leave('hero01').ok, 1); assert.equal(T.db.counts().chars, 0); } finally { T.stop(); }
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'draen-del-')), 'a.db'); { const d = new DatabaseSync(f); d.exec(`CREATE TABLE accounts (id TEXT PRIMARY KEY, salt TEXT NOT NULL, hash TEXT NOT NULL, meta TEXT NOT NULL DEFAULT '{}', cash INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL, last_login INTEGER, fails INTEGER NOT NULL DEFAULT 0, lock_until INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE chars (cid TEXT PRIMARY KEY, acc TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, srv TEXT NOT NULL, nm TEXT NOT NULL, nm_l TEXT NOT NULL, ch TEXT NOT NULL, lv INTEGER NOT NULL DEFAULT 1, data TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL);
    INSERT INTO accounts (id, salt, hash, created) VALUES ('old01', 'x', 'y', 1); INSERT INTO chars VALUES ('oldchar1', 'old01', 'draen', '옛사람', '옛사람', 'knight_m', 5, '{"lv":5}', 1, 1);`); d.close(); }
  let db = new Db(f); assert.equal(db.char('oldchar1').del_at, 0); assert.equal(db.dueDel(9e15).length, 0); db.setDel('old01', 'oldchar1', 5000); db.close(); db = new Db(f); assert.equal(db.chars('old01')[0].del, 5000); assert.equal(db.dueDel(4999).length, 0); assert.equal(db.dueDel(5000).length, 1); db.close();
});

test('a day between making and making again: the starting potions cannot be gathered by deleting', async () => {
  const T = await boot(); try { const A = await T.user('hero01'), L = []; for (let i = 0; i < MAX_CHARS; i++) L.push(await A.mk('이름' + i)); let got = 0;
    for (const c of L) { const r = await A.op(c, 'sell', { c: 'c_hp1', n: 100, sell: 1 }); got += r.j.r.gold; await A.del(c); } assert.equal(got, MAX_CHARS * 100 * E.IT.hp1.sv); for (let h = 0; h < 23; h++) { T.tick(H); assert.equal(await A.mk('또' + h), 'slots_full'); } T.tick(H); assert.equal((await A.mk('또다시')).length > 6, true);
  } finally { T.stop(); } });
