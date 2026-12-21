'use strict';
// The control room's door: off by default, its own accounts and tokens, one-time codes, roles, lock-outs.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Admin, totp, b32enc, b32dec } = require('../src/admin');

async function boot(env, clock) {
  const db = new Db(':memory:'), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.2.3.4' });
  const adm = new Admin({ db, ipOf: () => '9.9.9.9', env, now: clock || Date.now }); if (adm.boot) await adm.boot;
  const srv = http.createServer((req, res) => { if (api.handle(req, res)) return; if (adm.handle(req, res)) return; res.writeHead(404); res.end('not found'); });
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, h) => { const r = await fetch(base + p, { method: m, redirect: 'manual', headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: body ? JSON.stringify(body) : undefined });
    let j = null; const t = await r.text(); try { j = JSON.parse(t); } catch (e) {} return { s: r.status, j, t, h: r.headers }; };
  return { db, api, adm, call, base, stop: () => { srv.close(); api.close(); db.close(); } };
}
const ck = r => (r.h.get('set-cookie') || '').split(';')[0];
const ENV = { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' };
async function signIn(T, id, pw, now) { let r = await T.call('POST', '/admin/api/login', { id, pw }); const sec = r.j.enroll ? r.j.enroll.secret : T.adm.q.get.get(id).totp;
  r = await T.call('POST', '/admin/api/login', { id, pw, code: totp(sec, Math.floor((now ? now() : Date.now()) / 30000)) }); return { r, cookie: ck(r), sec }; }

test('one-time codes follow RFC 6238 (the SHA-1 test vectors)', () => {
  const sec = b32enc(Buffer.from('12345678901234567890')); assert.equal(b32dec(sec).toString(), '12345678901234567890');
  assert.equal(totp(sec, Math.floor(59 / 30)), '287082'); assert.equal(totp(sec, Math.floor(1111111109 / 30)), '081804'); assert.equal(totp(sec, Math.floor(20000000000 / 30)), '353130');
});

test('the control room does not exist unless ADMIN_ENABLE=1, and an address list can close it', async () => {
  let T = await boot({ ADMIN_BOOTSTRAP: 'boss_one:long-password-1' });
  try { for (const p of ['/admin', '/admin/', '/admin/api/me']) assert.equal((await T.call('GET', p)).s, 404); assert.equal(T.adm.q.count.get().n, 0); } finally { T.stop(); }
  T = await boot(Object.assign({ ADMIN_IPS: '10.0.0.1' }, ENV));
  try { assert.equal((await T.call('GET', '/admin/api/me')).s, 404); } finally { T.stop(); }
});

test('login needs the password and a code; the first login enrolls the authenticator; a code works once', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    assert.equal((await T.call('GET', '/admin/api/me')).s, 401);
    let r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1' }); assert.equal(r.s, 401);
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' }); assert.equal(r.s, 200); assert.ok(r.j.enroll.secret.length >= 32); assert.ok(!r.h.get('set-cookie'));
    const sec = r.j.enroll.secret, code = totp(sec, Math.floor(now / 30000));
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: '000000' === code ? '111111' : '000000' }); assert.equal(r.s, 401);
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code }); assert.equal(r.s, 200); const c = r.h.get('set-cookie');
    assert.match(c, /HttpOnly/); assert.match(c, /Secure/); assert.match(c, /SameSite=Strict/); assert.match(c, /Path=\/admin/);
    r = await T.call('GET', '/admin/api/me', null, { cookie: ck(r) }); assert.deepEqual(r.j, { id: 'boss_one', role: 'owner' });
    assert.equal(r.h.get('access-control-allow-origin'), null); assert.match(r.h.get('x-robots-tag'), /noindex/); assert.equal(r.h.get('cache-control'), 'no-store');
    // the same code again: refused; without a code now: the secret is not shown again
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code }); assert.equal(r.s, 401);
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' }); assert.equal(r.s, 401); assert.equal(r.j.err, 'need_code'); assert.ok(!r.j.enroll);
    now += 60000; r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(sec, Math.floor(now / 30000)) }); assert.equal(r.s, 200);
  } finally { T.stop(); }
});

test('a game token opens nothing; roles limit changes; another site cannot post', async () => {
  const T = await boot(ENV);
  try {
    const g = await T.call('POST', '/api/register', { id: 'hero01', pw: 'abc123' }); assert.ok(g.j.tok);
    assert.equal((await T.call('GET', '/admin/api/me', null, { authorization: 'Bearer ' + g.j.tok })).s, 401);
    assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: 'draen_adm=' + g.j.tok })).s, 401);
    const o = await signIn(T, 'boss_one', 'long-password-1'); assert.equal(o.r.s, 200);
    let r = await T.call('POST', '/admin/api/admins', { id: 'look_only', pw: 'viewer-password-9', role: 'viewer' }, { cookie: o.cookie }); assert.equal(r.s, 200);
    r = await T.call('POST', '/admin/api/admins', { id: 'x', pw: 'short', role: 'god' }, { cookie: o.cookie }); assert.equal(r.s, 400);
    const v = await signIn(T, 'look_only', 'viewer-password-9'); assert.equal(v.r.j.role, 'viewer');
    r = await T.call('POST', '/admin/api/admins', { id: 'sneaky_one', pw: 'viewer-password-9', role: 'owner' }, { cookie: v.cookie }); assert.equal(r.s, 403); assert.equal(r.j.err, 'role');
    assert.equal((await T.call('GET', '/admin/api/admins', null, { cookie: v.cookie })).s, 403); assert.equal((await T.call('GET', '/admin/api/audit', null, { cookie: v.cookie })).s, 200);
    // cross-site: a foreign Origin, or no custom header (what a plain form can send)
    r = await T.call('POST', '/admin/api/admins', { id: 'evil_one', pw: 'viewer-password-9', role: 'owner' }, { cookie: o.cookie, origin: 'https://evil.example' }); assert.equal(r.s, 403);
    r = await T.call('POST', '/admin/api/admins', { id: 'evil_one', pw: 'viewer-password-9', role: 'owner' }, { cookie: o.cookie, 'x-requested-with': '' }); assert.equal(r.s, 403);
    assert.equal(T.adm.q.list.all().length, 2);
    r = await T.call('POST', '/admin/api/logout', {}, { cookie: v.cookie }); assert.equal(r.s, 200); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: v.cookie })).s, 401);
    const A = T.adm.q.auditList.all(50).map(x => x.action); for (const k of ['admin.create', 'login', 'logout']) assert.ok(A.includes(k), k);
  } finally { T.stop(); }
});

test('thirty idle minutes end a login; five wrong tries lock the id for a minute', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now); assert.equal(o.r.s, 200);
    now += 29 * 60e3; assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: o.cookie })).s, 200);
    now += 29 * 60e3; assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: o.cookie })).s, 200);   // used in between: still in
    now += 31 * 60e3; assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: o.cookie })).s, 401);
    T.adm.tries.clear(); for (let i = 0; i < 5; i++) assert.equal((await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1' })).s, 401);
    let r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }); assert.equal(r.s, 429); assert.equal(r.j.err, 'locked');
    now += 61e3; T.adm.tries.clear(); r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }); assert.equal(r.s, 200);
    // the bootstrap variable does nothing once an owner exists
    const A2 = new Admin({ db: T.db, env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'other_one:another-password-2' } }); assert.equal(A2.boot, null); assert.equal(T.adm.q.count.get().n, 1);
  } finally { T.stop(); }
});

test('pages come only from the admin folder', async () => {
  const T = await boot(ENV);
  try { for (const p of ['/admin/..%2fsrc%2fadmin.js', '/admin/../package.json', '/admin/nothing.html', '/admin/.env']) assert.equal((await T.call('GET', p)).s, 404, p); assert.equal((await T.call('GET', '/admin')).s, 302); } finally { T.stop(); }
});
