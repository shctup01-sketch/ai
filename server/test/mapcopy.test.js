'use strict';
// The copy a server makes of its saves the first time it starts on a new map: once, whole, told to the control room. Without it the game does not open and the saves stay as they are (hold.js).
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), os = require('os'), path = require('path'), crypto = require('crypto'), net = require('net'), { spawn } = require('child_process'), { DatabaseSync } = require('node:sqlite');
const WebSocket = require('ws'), { Db } = require('../src/db'), Copy = require('../src/mapcopy'), { Control } = require('../src/control'), { Admin } = require('../src/admin');
const silent = f => { const a = console.log, b = console.error; console.log = console.error = () => {}; try { return f(); } finally { console.log = a; console.error = b; } };
const row = mapcopy => Control.prototype.settings.call({ cfg: {}, env: {}, admin: {}, mapcopy }).rows.find(r => r.k === 'MAPCOPY');
const DIR = () => fs.mkdtempSync(path.join(os.tmpdir(), 'mapcopy-')), sum = f => crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex'), PW = 'a long password 1', MAP = Copy.mapOf(), wait = ms => new Promise(f => setTimeout(f, ms));
// a save file with people in it, as a server of the map before leaves it
async function seed(file, n = 3) { const db = new Db(file); await db.register('someone1', 'abc12345'); for (let i = 0; i < n; i++) db.createChar('someone1', 'draen', 'knight_m', 'hero' + i, { lv: 5 + i, gold: 100 * i }, 6);
  db.d.exec('CREATE TABLE IF NOT EXISTS char_pos (cid TEXT PRIMARY KEY, x INTEGER, z INTEGER)'); for (const c of db.chars('someone1')) db.d.prepare('INSERT INTO char_pos VALUES (?, 11, 22)').run(c.cid);
  const env = { ADMIN_ENABLE: '1', ADMIN_OTP: '0' }, A = new Admin({ db, env }); await A.create('boss1', PW, 'owner', 'test'); await A.create('looker', PW, 'viewer', 'test'); db.close(); }
const clean = D => fs.rmSync(D, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });

test('one copy at the first start on a new map, as many characters in it, and none at the next start', async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); try { await seed(f); const was = sum(f);
    const r = silent(() => Copy.make(f, 1, 1000)); assert.equal(r.ok, 1, r.err); assert.equal(r.chars, 3); assert.equal(sum(f), was, 'the saves are only read');
    const L = fs.readdirSync(path.join(D, 'backup')); assert.deepEqual(L, [r.file]); assert.match(L[0], /^before-map1-/); const c = new DatabaseSync(path.join(D, 'backup', L[0]), { readOnly: true }); assert.equal(c.prepare('SELECT COUNT(*) n FROM chars').get().n, 3); c.close();
    const db = new Db(f); Copy.note(db, r); db.close(); const again = silent(() => Copy.make(f, 1, 9000)); assert.equal(again.t, 1000); assert.equal(again.n, undefined); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 1); assert.equal(row(again).bad, 0); assert.match(row(again).v, /복사함/);
    assert.equal(silent(() => Copy.make(f, 2, 9000)).ok, 1); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 2); assert.equal(Copy.make(f, 0), null); assert.equal(row(null), undefined);
  } finally { clean(D); }
});

test('what is still in the write-ahead file is in the copy too', async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); let db; try { await seed(f); db = new Db(f); db.createChar('someone1', 'draen', 'mage_f', 'late', { lv: 9 }, 6); assert.ok(fs.statSync(f + '-wal').size > 0); const r = silent(() => Copy.make(f, 1)); assert.equal(r.ok, 1, r.err); assert.equal(r.chars, 4); }
  finally { if (db) db.close(); clean(D); }
});

test('nothing to copy: no file, no database file at all, or nobody in it yet', () => {
  const D = DIR(), f = path.join(D, 'draen.db'); try { assert.equal(Copy.make(':memory:', 1), null); let r = Copy.make(f, 1); assert.equal(r.ok, 1); assert.ok(!fs.existsSync(f)); const db = new Db(f); r = Copy.make(f, 1); assert.equal(r.ok, 1); assert.ok(!fs.existsSync(path.join(D, 'backup'))); Copy.note(db, r); db.close();
    assert.equal(Copy.make(f, 1).n, undefined, 'it is known from then on'); assert.equal(row(r).bad, 0); assert.match(row(r).v, /복사할 것이 없었음/); } finally { clean(D); }
});

test('no copy: too little room is said in so many words, a half-made one is taken away, a world that cannot be read counts too', async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); try { await seed(f); const was = sum(f), need = 2 * fs.statSync(f).size;
    let r = silent(() => Copy.make(f, 1, 1000, () => need - 1)); assert.equal(r.ok, 0); assert.match(r.err, /남은 공간/); assert.deepEqual(fs.readdirSync(path.join(D, 'backup')), []); assert.equal(row(r).bad, 1); assert.match(row(r).v, /못 함/);
    r = silent(() => Copy.make(f, -1)); assert.equal(r.ok, 0); assert.match(r.err, /지도 파일/); const w = path.join(D, 'world.json'); assert.equal(Copy.mapOf(w), 0); fs.writeFileSync(w, '{"mapv": 1'); assert.equal(Copy.mapOf(w), -1); fs.writeFileSync(w, '{"mapv": 7}'); assert.equal(Copy.mapOf(w), 7);
    fs.rmdirSync(path.join(D, 'backup')); fs.writeFileSync(path.join(D, 'backup'), 'in the way'); assert.equal(silent(() => Copy.make(f, 1)).ok, 0); assert.equal(sum(f), was); fs.rmSync(path.join(D, 'backup'));
    fs.mkdirSync(path.join(D, 'backup')); for (const x of ['before-map1-old.db.part', 'before-map1-old.db.part-journal', 'before-map1-old.db', 'mine.db']) fs.writeFileSync(path.join(D, 'backup', x), '');
    r = silent(() => Copy.make(f, 1, 1000, () => need)); assert.equal(r.ok, 1); assert.deepEqual(fs.readdirSync(path.join(D, 'backup')).sort(), [r.file, 'before-map1-old.db', 'mine.db'].sort(), 'only what was begun and never finished goes');
  } finally { clean(D); }
});

// ---- the whole server, started as it is
const port = () => new Promise(ok => { const s = net.createServer().listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => ok(p)); }); });
async function start(D, env) { const P = await port(), k = spawn(process.execPath, [path.join(__dirname, '../src/index.js')], { env: Object.assign({}, process.env, { PORT: P, HOST: '127.0.0.1', DATA_DIR: D, ADMIN_ENABLE: '1', ADMIN_OTP: '0', INVITE_ONLY: '0' }, env), stdio: ['ignore', 'pipe', 'pipe'] }); let out = ''; k.stdout.on('data', d => { out += d; }); k.stderr.on('data', d => { out += d; });
  for (let i = 0; !out.includes('listening on'); i++) { if (i > 300 || k.exitCode !== null) throw new Error('not up: ' + out); await wait(100); }
  const B = 'http://127.0.0.1:' + P, T = { P, k, log: () => out, ck: '', health: async () => (await fetch(B + '/health')).json(), stop: () => new Promise(ok => { k.on('exit', ok); k.kill(); }),
    api: async (m, p, b, tok) => { const r = await fetch(B + '/api' + p, { method: m, headers: Object.assign({ 'content-type': 'application/json', origin: 'http://else.where' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: b && JSON.stringify(b) }); return { s: r.status, j: await r.json().catch(() => null), cors: r.headers.get('access-control-allow-origin') }; },
    adm: async (m, p, b) => { const r = await fetch(B + '/admin/api/' + p, { method: m, headers: { 'content-type': 'application/json', 'x-requested-with': 'draen-admin', cookie: T.ck }, body: b && JSON.stringify(b) }), c = r.headers.get('set-cookie'); if (c) T.ck = c.split(';')[0]; return { s: r.status, j: await r.json().catch(() => null) }; },
    ws: () => new Promise(ok => { const w = new WebSocket('ws://127.0.0.1:' + P + '/live'); w.on('open', () => { w.close(); ok('open'); }); w.on('error', e => ok(e.message)); }) }; return T; }

test('the server without its copy: up, shut to players, the saves the same to the byte; the button opens it without a restart, and whoever pressed it stays logged in', { skip: !(MAP > 0) }, async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); let T; try { await seed(f); const was = sum(f); fs.writeFileSync(path.join(D, 'backup'), 'in the way'); T = await start(D);
    assert.equal((await T.health()).maint, 1);
    for (const [m, p, b] of [['POST', '/login', { id: 'someone1', pw: 'abc12345' }], ['POST', '/register', { id: 'newone1', pw: 'abc12345', by: 1990, ok: 1 }], ['GET', '/me'], ['GET', '/trial'], ['PUT', '/char/x', { data: { lv: 99 } }], ['POST', '/op/x', { op: 'sell' }]]) { const r = await T.api(m, p, b, 'x'.repeat(40)); assert.equal(r.s, 503, p); assert.deepEqual(r.j, { err: 'maint' }); assert.equal(r.cors, '*'); }
    assert.match(await T.ws(), /503/);
    assert.equal((await T.adm('GET', 'hold')).s, 401); assert.equal((await T.adm('POST', 'login', { id: 'looker', pw: PW })).s, 200); assert.equal((await T.adm('GET', 'hold')).s, 200); assert.equal((await T.adm('POST', 'hold/retry', {})).s, 403, 'whoever only looks does not press');
    assert.equal((await T.adm('POST', 'login', { id: 'boss1', pw: 'not the password' })).s, 401); assert.equal((await T.adm('POST', 'login', { id: 'boss1', pw: PW })).s, 200); assert.equal((await T.adm('GET', 'me')).j.hold, 1);
    for (const p of ['admins', 'me/password', 'accounts/password', 'accounts/delete', 'skills/set']) assert.equal((await T.adm('POST', p, { id: 'someone1', pw: 'abc123456789', role: 'owner' })).s, 404, p);
    let r = await T.adm('POST', 'hold/retry', {}); assert.equal(r.s, 200); assert.equal(r.j.ok, 0); assert.ok(r.j.why); assert.equal(r.j.chars, 3); assert.ok(r.j.next > Date.now()); assert.equal(sum(f), was, 'not a byte of the saves'); { const d = new DatabaseSync(f, { readOnly: true }); assert.equal(d.prepare("SELECT 1 FROM sqlite_master WHERE name = 'map_copy'").get(), undefined); assert.equal(d.prepare('SELECT COUNT(*) n FROM admin_tokens').get().n, 0); d.close(); }

    fs.rmSync(path.join(D, 'backup')); r = await T.adm('POST', 'hold/retry', {}); assert.equal(r.s, 200); assert.equal(r.j.ok, 1); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 1); assert.equal((await T.health()).maint, undefined);
    const me = await T.adm('GET', 'me'); assert.equal(me.s, 200); assert.equal(me.j.hold, undefined); assert.equal((await T.adm('GET', 'hold')).s, 404); assert.match((await T.adm('GET', 'settings')).j.rows.find(x => x.k === 'MAPCOPY').v, /복사함/);
    const acts = (await T.adm('GET', 'audit')).j.rows.map(x => x.action); for (const k of ['copy.hold', 'copy.fail', 'login.fail', 'copy.open']) assert.ok(acts.includes(k), k); assert.equal(acts.filter(k => k === 'copy.open').length, 1); assert.equal(acts.filter(k => k === 'admin.create').length, 2);
    r = await T.api('POST', '/login', { id: 'someone1', pw: 'abc12345' }); assert.equal(r.s, 200); assert.equal(r.j.chars.length, 3); assert.equal(await T.ws(), 'open');
    const c = new DatabaseSync(path.join(D, 'backup', fs.readdirSync(path.join(D, 'backup'))[0]), { readOnly: true }); assert.equal(c.prepare('SELECT COUNT(*) n FROM char_pos WHERE x = 11').get().n, 3); assert.equal(c.prepare("SELECT 1 FROM pragma_table_info('char_pos') WHERE name = 'map'").get(), undefined, 'the copy is of the time before the new version touched anything'); c.close();
    await T.stop(); T = await start(D); assert.equal((await T.health()).maint, undefined); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 1); assert.equal((await T.api('POST', '/login', { id: 'someone1', pw: 'abc12345' })).s, 200);
  } finally { if (T) await T.stop(); clean(D); }
});

test('the server with a copy it can make, and an empty one: open at once, as ever', { skip: !(MAP > 0) }, async () => {
  for (const n of [3, 0]) { const D = DIR(); let T; try { if (n) await seed(path.join(D, 'draen.db')); T = await start(D); assert.equal((await T.health()).maint, undefined); assert.equal(await T.ws(), 'open'); assert.equal(fs.existsSync(path.join(D, 'backup')), !!n); assert.equal((await T.api('POST', '/register', { id: 'newone1', pw: 'abc12345', by: 1990, ok: 1 })).s, 200);
    if (!n) { await T.stop(); fs.writeFileSync(path.join(D, 'backup'), 'in the way'); T = await start(D); assert.equal((await T.health()).maint, undefined, 'one that began on this map needs no copy later'); } } finally { if (T) await T.stop(); clean(D); } }
});

test('a folder in which nothing can be written: the control room is there all the same', { skip: !(MAP > 0) }, async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); let T; try { await seed(f); const was = sum(f); fs.mkdirSync(f + '-shm'); T = await start(D); assert.equal((await T.health()).maint, 1); assert.equal((await T.adm('POST', 'login', { id: 'boss1', pw: PW })).s, 200); let r = await T.adm('POST', 'hold/retry', {}); assert.equal(r.j.ok, 0); assert.match(r.j.why, /저장 폴더|공간|디스크/); assert.equal(sum(f), was);
    fs.rmdirSync(f + '-shm'); r = await T.adm('POST', 'hold/retry', {}); assert.equal(r.j.ok, 1); assert.equal((await T.adm('GET', 'me')).s, 200); assert.equal((await T.api('POST', '/login', { id: 'someone1', pw: 'abc12345' })).s, 200);
  } finally { if (T) await T.stop(); clean(D); }
});

test('whoever is logging in while the game opens is in, once', { skip: !(MAP > 0) }, async () => {
  const D = DIR(), f = path.join(D, 'draen.db'); let T; try { await seed(f); fs.writeFileSync(path.join(D, 'backup'), 'in the way'); T = await start(D); await T.adm('POST', 'login', { id: 'boss1', pw: PW }); const ck = T.ck; fs.rmSync(path.join(D, 'backup'));
    const late = T.adm('POST', 'login', { id: 'looker', pw: PW }); await wait(5); T.ck = ck; const o = await T.adm('POST', 'hold/retry', {}); assert.equal(o.j.ok, 1); assert.equal((await late).s, 200); const me = await T.adm('GET', 'me'); assert.equal(me.s, 200); const A = (await T.adm('GET', 'audit')).j.rows.filter(x => x.action === 'login'); assert.deepEqual(A.map(x => x.admin).sort(), ['boss1', 'looker']);
  } finally { if (T) await T.stop(); clean(D); }
});

test('it tries again by itself, one try at a time', async () => {
  const D = DIR(), f = path.join(D, 'draen.db'), { Hold } = require('../src/hold'); try { await seed(f); let free = 0, opened = 0, bad = 1, map = 1; const gw = { ipOf: () => '1' }, no = silent(() => Copy.make(f, 1, 1, () => 0)); const cE = console.error, cL = console.log; console.error = console.log = () => {};
    try { const H = new Hold({ cfg: {}, gw, file: f, copy: no, map: () => map, free: () => free, every: 40, env: { ADMIN_ENABLE: '1', ADMIN_OTP: '0', ADMIN_BOOTSTRAP: 'intruder:0123456789ab' }, open: async (c, h) => { if (bad) { bad = 0; throw Object.assign(new Error('disk full'), { hold: 1 }); } opened++; const db = new Db(f); Copy.note(db, c); h.carry(db); db.close(); } });
      assert.equal(gw.admin.q.get.get('intruder'), undefined); assert.equal(gw.admin.q.count.get().n, 2); await wait(150); assert.equal(opened, 0); free = 1e12; map = 0; await H.again('boss1'); await wait(100); assert.equal(opened, 0, 'the world file gone meanwhile opens nothing'); assert.equal(H.done, 0); map = 1; for (let i = 0; i < 100 && !H.done; i++) await wait(50); assert.equal(H.done, 1); await Promise.all([H.again('boss1'), H.again('boss1')]); assert.equal(opened, 1);
      assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 1, 'a copy that could not be written down is kept, not made twice'); const d = new DatabaseSync(f, { readOnly: true }); assert.equal(d.prepare("SELECT admin FROM audit WHERE action = 'copy.open'").get().admin, 'system'); assert.equal(d.prepare('SELECT ok FROM map_copy WHERE map = 1').get().ok, 1); assert.equal(d.prepare('SELECT COUNT(*) n FROM admins').get().n, 2); d.close();
    } finally { console.error = cE; console.log = cL; } } finally { clean(D); }
});

// every table that a server makes is known to the tool of the official opening (tools/reset.js)
test('the reset for the opening knows every table of a server that has run, and the mark of the plan outlives it', async () => { const D = DIR(), run = (...a) => require('child_process').spawnSync(process.execPath, [path.join(__dirname, '../tools/reset.js'), ...a], { env: Object.assign({}, process.env, { DATA_DIR: D, DB_FILE: '' }), encoding: 'utf8' }); let T; try { T = await start(D); await T.stop(); T = null;
  let r = run(); assert.equal(r.status, 0, r.stdout + r.stderr); r = run('--accounts', 'keep', '--no-backup', '--yes', '초기화'); assert.equal(r.status, 0, r.stdout + r.stderr); const c = new DatabaseSync(path.join(D, 'draen.db'), { readOnly: true }); const k = c.prepare('SELECT k FROM owner_mark ORDER BY k').all().map(r => r.k), v = c.prepare("SELECT val FROM owner_val WHERE kind = 'codex'").get(); c.close(); assert.deepEqual(k, ['codex-2027-01-02', 'plan-2027-01-01']); assert.ok(v && JSON.parse(v.val).l.length > 100, 'the codex keeps its things'); } finally { if (T) await T.stop(); clean(D); } });
