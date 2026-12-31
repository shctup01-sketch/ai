'use strict';
// The 3D figures: only an owner puts them there, only someone logged in gets them, and the server stays small while many take them.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), fs = require('fs'), os = require('os'), path = require('path'), crypto = require('crypto');
const { Db } = require('../src/db'), { Api } = require('../src/api'), { Admin, totp } = require('../src/admin'), { Hero3d, MAGIC } = require('../src/hero3d');
const H = b => crypto.createHash('sha256').update(b).digest('hex'), pack = (L, edit) => { const files = L.map(([n, b]) => ({ n, s: b.length, h: H(b) })); if (edit) edit(files); const h = Buffer.from(JSON.stringify({ files })), z = Buffer.alloc(4); z.writeUInt32LE(h.length); return Buffer.concat([Buffer.from(MAGIC), z, h, ...L.map(x => x[1])]); };
const SET = [['grips.json', Buffer.from('{"a":1}')], ['knight_m.glb', crypto.randomBytes(300000)], ['w/ax-orc.glb', crypto.randomBytes(5000)]];
async function boot(o) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'h3t-')), db = new Db(':memory:'), h3 = new Hero3d(Object.assign({ dir }, o)), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.2.3.4' }); api.h3 = h3;
  const adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' } }); await adm.boot; adm.route('POST', 'hero3d', 'owner', (a, req) => h3.put(req, () => { const t = adm.auth(req); return !!t && t.role === 'owner'; }), 1);
  const srv = http.createServer((q, r) => { if (api.handle(q, r) || adm.handle(q, r)) return; r.writeHead(404); r.end(); }); await new Promise(k => srv.listen(0, '127.0.0.1', k)); const base = `http://127.0.0.1:${srv.address().port}`;
  const tok = (await (await fetch(base + '/api/register', { method: 'POST', body: JSON.stringify({ id: 'hero01', pw: 'abc123' }) })).json()).tok, get = (p, t, h) => fetch(base + '/api/h3/' + p, { headers: Object.assign({}, t ? { authorization: 'Bearer ' + t } : {}, h) });
  const login = async (id, pw) => { const r = await fetch(base + '/admin/api/login', { method: 'POST', headers: { 'x-requested-with': 'draen-admin' }, body: JSON.stringify({ id, pw, code: totp(adm.q.get.get(id).totp, Math.floor(Date.now() / 30000)) }) }); assert.equal(r.status, 200); return r.headers.get('set-cookie').split(';')[0]; };
  const again = f => f().catch(() => new Promise(r => setTimeout(r, 300)).then(f));   /* a busy machine drops a connection now and then */
  const up = (b, cookie, h) => again(() => fetch(base + '/admin/api/hero3d', { method: 'POST', headers: Object.assign({ 'x-requested-with': 'draen-admin' }, cookie ? { cookie } : {}, h), body: b }));
  return { dir, db, h3, api, adm, base, tok, get, login, up, stop: () => { srv.closeAllConnections(); srv.close(); api.close(); db.close(); fs.rmSync(dir, { recursive: true, force: true }); } };
}

test('only an owner puts the figures there, only who is logged in gets them', async () => { const T = await boot(); try {
  const me = async () => (await (await fetch(T.base + '/api/me', { headers: { authorization: 'Bearer ' + T.tok } })).json()).h3; assert.equal(await me(), '');
  assert.equal((await T.up(pack(SET))).status, 401); await T.adm.create('helper', 'long-password-2', 'operator', 'test'); assert.equal((await T.up(pack(SET), await T.login('helper', 'long-password-2'))).status, 403);
  const own = await T.login('boss_one', 'long-password-1'); assert.equal((await T.up(pack(SET), own, { 'x-requested-with': 'x' })).status, 403); assert.equal(T.h3.tag, '');
  const r = await T.up(pack(SET), own); assert.equal(r.status, 200); const tag = (await r.json()).tag; assert.equal(await me(), tag);
  for (const t of ['', 'x'.repeat(43)]) for (const [n] of SET) { const q = await T.get(`${tag}/${n}`, t); assert.equal(q.status, 401); assert.deepEqual(await q.json(), { err: 'auth' }); }
  for (const [n, b] of SET) { const q = await T.get(`${tag}/${n}`, T.tok); assert.equal(q.status, 200); assert.ok(Buffer.from(await q.arrayBuffer()).equals(b)); assert.match(q.headers.get('cache-control'), /private/); assert.equal((await T.get(`${tag}/${n}`, T.tok, { 'if-none-match': q.headers.get('etag') })).status, 304); }
  for (const p of [`${tag}/list.json`, `${tag}/..%2fcurrent`, `${tag}/w/../../current`, `000000000000/grips.json`, `${tag}/`, 'grips.json', `${tag}/%2e%2e/current`]) assert.equal((await T.get(p, T.tok)).status, 404, p);
  await fetch(T.base + '/api/logout', { method: 'POST', headers: { authorization: 'Bearer ' + T.tok } }); assert.equal((await T.get(`${tag}/grips.json`, T.tok)).status, 401);
} finally { T.stop(); } });

test('a broken or foreign file changes nothing; a new set takes the place of the old one', async () => { const T = await boot(); try {
  const own = await T.login('boss_one', 'long-password-1'), good = pack(SET); assert.equal((await T.up(good, own)).status, 200); const tag = T.h3.tag;
  const evil = n => pack(SET, f => { f[2].n = n; }), cases = { cut: good.subarray(0, good.length - 10), more: Buffer.concat([good, Buffer.from('x')]), text: Buffer.from('hello, this is not it'), none: Buffer.from(''), up: evil('../../x.glb'), abs: evil('/etc/x.glb'), twice: evil('knight_m.glb'), page: evil('x.html'), sum: pack(SET, f => { f[1].h = H(Buffer.from('no')); }), grips: pack(SET.slice(1)) };
  for (const k in cases) { const r = await T.up(cases[k], own); assert.equal(r.status, 400, k); assert.equal(T.h3.tag, tag, k); assert.equal((await T.get(`${tag}/grips.json`, T.tok)).status, 200, k); }
  assert.deepEqual(fs.readdirSync(T.dir).sort(), [tag, 'current'].sort()); assert.equal((await T.up(good, own)).status, 200); assert.equal(T.h3.tag, tag);
  const two = [...SET.slice(0, 2), ['w/ax-orc.glb', crypto.randomBytes(6000)]]; assert.equal((await T.up(pack(two), own)).status, 200); assert.notEqual(T.h3.tag, tag); assert.deepEqual(fs.readdirSync(T.dir).sort(), [T.h3.tag, 'current'].sort());
  assert.equal((await T.get(`${tag}/grips.json`, T.tok)).status, 404); const again = new Hero3d({ dir: T.dir }); assert.equal(again.tag, T.h3.tag); assert.equal(again.files.size, 3); again.clear(); assert.equal(again.tag, ''); assert.deepEqual(fs.readdirSync(T.dir), []);
} finally { T.stop(); } });

test('only so many go out at once, and places come back', async () => { const T = await boot({ max: 2, perAcc: 2, rate: 1000, burst: 1000, stall: 300 }); try {
  const own = await T.login('boss_one', 'long-password-1'), big = [SET[0], ['big.glb', crypto.randomBytes(11e6)]]; assert.equal((await T.up(pack(big), own)).status, 200); const tag = T.h3.tag;
  const slow = () => new Promise(ok => { const q = http.get(`${T.base}/api/h3/${tag}/big.glb`, { headers: { authorization: 'Bearer ' + T.tok } }, r => { r.pause(); r.on('error', () => {}); ok(r); }); q.on('error', () => {}); }); const a = await slow(), b = await slow(); assert.equal(a.statusCode, 200); assert.equal(b.statusCode, 200);
  const c = await T.get(`${tag}/grips.json`, T.tok); assert.equal(c.status, 503); assert.ok(c.headers.get('retry-after')); await new Promise(k => setTimeout(k, 1200)); assert.equal(T.h3.live, 0); assert.equal((await T.get(`${tag}/grips.json`, T.tok)).status, 200);
} finally { T.stop(); } });

test('a version of the game names its set: that one is taken from anybody, nothing else is', async () => { const { sumOf } = require('../src/hero3d'), named = L => sumOf(L.map(([n, b]) => ({ n, s: b.length, h: H(b) }))), pin = named(SET), T = await boot({ pin, headT: 700 }); try {
  const bring = b => fetch(T.base + '/api/h3', { method: 'POST', body: b }).then(async r => [r.status, await r.json()], () => [0, {}]), want = async () => (await (await fetch(T.base + '/api/h3')).json()).want; T.api.authIp = { get: () => null, set() {} }; assert.equal(await want(), pin);
  const evil = pack([[SET[0][0], SET[0][1]], ['knight_m.glb', crypto.randomBytes(300000)], SET[2]]), lie = Buffer.from(pack(SET)); lie[lie.length - 6000] ^= 1;   // another set; the right list with a changed file behind it
  for (const b of [evil, lie, Buffer.from('hello'), pack(SET).subarray(0, 200000), Buffer.concat([pack(SET), Buffer.from('x')])]) { const r = await bring(b); assert.notEqual(r[0], 200); assert.equal(T.h3.tag, ''); assert.equal(T.h3.putting || 0, 0); }
  assert.deepEqual(fs.readdirSync(T.dir), []);
  // one who opens the door and sends nothing holds nobody up
  const net = require('net'), hold = []; for (let i = 0; i < 3; i++) { const s = net.connect(new URL(T.base).port, '127.0.0.1'); s.on('error', () => {}); s.write('POST /api/h3 HTTP/1.1\r\nhost: x\r\ncontent-length: 500000\r\n\r\nDRAENH3\n'); hold.push(s); } await new Promise(k => setTimeout(k, 150)); assert.equal(T.h3.heads, 3);
  assert.equal((await bring(pack(SET)))[0], 200); assert.equal(T.h3.tag, pin.slice(0, 12)); assert.equal(await want(), ''); assert.equal((await bring(pack(SET)))[0], 409); await new Promise(k => setTimeout(k, 900)); assert.equal(T.h3.heads, 0); hold.forEach(s => s.destroy());
  assert.equal((await T.get(`${T.h3.tag}/grips.json`, '')).status, 401); assert.equal((await T.get(`${T.h3.tag}/grips.json`, T.tok)).status, 200);
  // the owner takes them away: they do not come back by themselves; the owner puts them back, or a new version names others
  T.h3.clear(); assert.equal(await want(), ''); assert.equal((await bring(pack(SET)))[0], 409); assert.equal(new Hero3d({ dir: T.dir, pin: named(SET.slice(0, 2)) }).wants(), true);
  assert.equal((await T.up(pack(SET), await T.login('boss_one', 'long-password-1'))).status, 200); assert.equal(T.h3.tag, pin.slice(0, 12));
} finally { T.stop(); } });
