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
  const adm = new Admin({ db, ipOf: req => req.headers['x-test-ip'] || '9.9.9.9', env, now: clock || Date.now }); if (adm.boot) await adm.boot;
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
    r = await T.call('GET', '/admin/api/me', null, { cookie: ck(r) }); assert.deepEqual(r.j, { id: 'boss_one', role: 'owner', boot_left: 1 });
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
    T.adm.tries.clear(); for (let i = 0; i < 5; i++) assert.equal((await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' })).s, 401);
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

test('during the id-wide wait a wrong phone code is counted, the answer never says whether the code was right, and only a few tries are looked at', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now), next = () => totp(o.sec, Math.floor(now / 30000) + 1), try1 = (pw, code, ip) => T.call('POST', '/admin/api/login', { id: 'boss_one', pw, code }, { 'x-test-ip': ip });
    for (let i = 0; i < 5; i++) assert.equal((await try1('wrong-password-1', '123456', '10.0.0.' + i)).s, 401);
    const until = T.adm.q.fGet.get('boss_one', '*').until; assert.ok(until > now);
    // right code + wrong password, wrong code + right password, both wrong: one and the same answer
    const A = await try1('wrong-password-1', next(), '10.0.2.1'), B = await try1('long-password-1', '000000', '10.0.2.2'), C = await try1('wrong-password-1', '000000', '10.0.2.3');
    for (const r of [A, B, C]) { assert.equal(r.s, 429); assert.deepEqual(Object.keys(r.j).sort(), ['err', 'wait']); assert.equal(r.j.err, 'locked'); } assert.equal(A.j.wait, B.j.wait); assert.equal(B.j.wait, C.j.wait);
    for (const ip of ['10.0.2.1', '10.0.2.2', '10.0.2.3']) assert.equal(T.adm.q.fGet.get('boss_one', T.adm.addr(ip)).n, 1, 'counted against the address');
    assert.equal(T.adm.q.fGet.get('boss_one', '*').until, until, 'the wait itself is not lengthened');
    // the right code and the right password still get a new address in
    let r = await try1('long-password-1', next(), '10.0.2.4'); assert.equal(r.s, 200);
    // again, in a new wait: each address has its own few tries. A stranger who uses up theirs is no longer looked at - and takes nothing from the owner at another new address
    now += 60e3;
    for (let i = 0; i < 5; i++) assert.equal((await try1('wrong-password-1', '123456', '10.0.3.' + i)).s, 401);
    for (let i = 0; i < 5; i++) assert.equal((await try1('wrong-password-1', '123456', '10.0.4.1')).s, 429);
    const fails = T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'login.fail'").get().n;
    r = await try1('long-password-1', next(), '10.0.4.1'); assert.equal(r.s, 429); assert.equal(r.j.err, 'locked');
    assert.equal(T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'login.fail'").get().n, fails, 'that address is not looked at any more');
    for (let k = 0; k < 20; k++) await try1('wrong-password-1', '123456', '10.0.6.' + k);   /* many strangers, each spending their own tries */
    now += 1000; assert.ok(T.adm.q.fGet.get('boss_one', '*').until > now); r = await try1('long-password-1', next(), '10.0.5.1'); assert.equal(r.s, 200, 'the owner at a new address still gets in with the right password and code');
    // the owner at the known address is never held by any of this
    now += 60e3; r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }); assert.equal(r.s, 200);
  } finally { T.stop(); }
});

test('wrong guesses at the current password sent together are counted one by one', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now);
    const R = await Promise.all(Array.from({ length: 40 }, (_, i) => T.call('POST', '/admin/api/me/password', { pw: i === 39 ? 'long-password-1' : 'wrong-guess-' + i + 'xx', npw: 'stolen-password-9' }, { cookie: o.cookie })));
    assert.equal(R.filter(r => r.s === 200).length, 0, 'the right one, hidden among forty, does not get through'); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: o.cookie })).s, 401, 'every login of the id ended');
    assert.ok(T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'admin.password.fail'").get().n <= 5);
    now += 60e3; assert.equal((await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) })).s, 200, 'the password is unchanged');
  } finally { T.stop(); }
});

test('wrong tries are all counted when they arrive together from many addresses; the owner at a known address is not locked out', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now); assert.equal(o.r.s, 200);   // 9.9.9.9 is now a known address of this id
    // 60 wrong tries at the same instant, each from another address
    const R = await Promise.all(Array.from({ length: 60 }, (_, i) => T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.0.' + i })));
    const bad = R.filter(r => r.s === 401).length, held = R.filter(r => r.s === 429).length; assert.equal(bad + held, 60); assert.ok(bad >= 1 && bad <= 5, 'at most five tries got as far as the password; the rest were refused: ' + bad);
    assert.equal(T.adm.q.fGet.get('boss_one', '*').n, 5); { const n = T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'login.fail'").get().n; assert.ok(n >= 5 && n <= 12, 'the five, and the few more that were looked at (and counted) during the wait - how many depends on how the 60 interleave: ' + n); }
    // a new address must wait, and each further wrong try after it makes the next wait longer
    let r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.1.1' }); assert.equal(r.s, 429); assert.equal(r.j.err, 'locked'); assert.ok(r.j.wait <= 10);
    now += 11e3; r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.1.2' }); assert.equal(r.s, 401);
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.1.3' }); assert.equal(r.s, 429); assert.ok(r.j.wait > 10 && r.j.wait <= 20);
    // the owner, at the address they always use, gets in all the same
    now += 30e3; r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }); assert.equal(r.s, 200);
    // the records hold the address only as a keyed hash, and the view-only role does not see even that
    const note = T.db.d.prepare("SELECT note FROM audit WHERE action = 'login.fail' LIMIT 1").get().note; assert.match(note, /^addr [0-9a-f]{16}$/);
    assert.ok(!note.includes(require('crypto').createHash('sha256').update('10.0.0.0').digest('hex').slice(0, 12)), 'not a plain hash of the address');
    await T.call('POST', '/admin/api/admins', { id: 'look_only', pw: 'long-password-3', role: 'viewer' }, { cookie: ck(r) }); const v = await signIn(T, 'look_only', 'long-password-3', () => now);
    const rows = (await T.call('GET', '/admin/api/audit', null, { cookie: v.cookie })).j.rows.filter(x => x.action === 'login.fail'); assert.ok(rows.length >= 5 && rows.every(x => x.note === ''));
    assert.ok((await T.call('GET', '/admin/api/audit', null, { cookie: ck(r) })).j.rows.some(x => x.action === 'login.fail' && /^addr /.test(x.note)));
  } finally { T.stop(); }
});

test('the same one-time code cannot open two logins at once; a missing code tells nothing about the password', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now); now += 60e3; const code = totp(o.sec, Math.floor(now / 30000));
    const R = await Promise.all(Array.from({ length: 6 }, () => T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code }))); assert.equal(R.filter(r => r.s === 200).length, 1);
    // no code: the same answer for a right password, a wrong one and an id that does not exist — and none of them counts as a wrong try
    T.adm.tries.clear(); T.db.d.exec('DELETE FROM admin_fail'); const n0 = T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'login.fail'").get().n;
    for (const b of [{ id: 'boss_one', pw: 'long-password-1' }, { id: 'boss_one', pw: 'wrong-password-1' }, { id: 'nobody_here', pw: 'wrong-password-1' }]) { const r = await T.call('POST', '/admin/api/login', b); assert.equal(r.s, 401); assert.deepEqual(r.j, { err: 'need_code' }); }
    assert.equal(T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE action = 'login.fail'").get().n, n0);
    for (const b of [{ id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { id: 'nobody_here', pw: 'wrong-password-1', code: '123456' }]) assert.deepEqual((await T.call('POST', '/admin/api/login', b)).j, { err: 'bad_login' });
  } finally { T.stop(); }
});

test('an owner can end logins, reset the authenticator and remove an administrator; anyone can change their password and log out everywhere', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now), H = { cookie: o.cookie };
    await T.call('POST', '/admin/api/admins', { id: 'helper_1', pw: 'long-password-2', role: 'operator' }, H); now += 60e3;
    let h = await signIn(T, 'helper_1', 'long-password-2', () => now); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h.cookie })).s, 200);
    // not for an operator
    for (const p of ['admins/logout', 'admins/otp', 'admins/remove']) assert.equal((await T.call('POST', '/admin/api/' + p, { id: 'boss_one' }, { cookie: h.cookie })).s, 403);
    // end the helper's logins
    assert.equal((await T.call('POST', '/admin/api/admins/logout', { id: 'helper_1' }, H)).s, 200); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h.cookie })).s, 401);
    // reset the authenticator: the old code no longer works, the next login shows a new secret
    now += 60e3; h = await signIn(T, 'helper_1', 'long-password-2', () => now); const old = h.sec; assert.equal((await T.call('POST', '/admin/api/admins/otp', { id: 'helper_1' }, H)).s, 200);
    assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h.cookie })).s, 401); now += 60e3;
    let r = await T.call('POST', '/admin/api/login', { id: 'helper_1', pw: 'long-password-2' }); assert.ok(r.j.enroll && r.j.enroll.secret !== old);
    assert.equal((await T.call('POST', '/admin/api/login', { id: 'helper_1', pw: 'long-password-2', code: totp(old, Math.floor(now / 30000)) })).s, 401);
    h = await signIn(T, 'helper_1', 'long-password-2', () => now); assert.equal(h.r.s, 200);
    // the helper changes the password: the old one is refused, a second login of theirs ends
    now += 60e3; const h2 = await signIn(T, 'helper_1', 'long-password-2', () => now);
    assert.equal((await T.call('POST', '/admin/api/me/password', { pw: 'not-the-password', npw: 'long-password-9' }, { cookie: h.cookie })).s, 403);
    assert.equal((await T.call('POST', '/admin/api/me/password', { pw: 'long-password-2', npw: 'long-password-9' }, { cookie: h.cookie })).s, 200);
    assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h2.cookie })).s, 401); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h.cookie })).s, 200);
    now += 60e3; assert.equal((await T.call('POST', '/admin/api/login', { id: 'helper_1', pw: 'long-password-2', code: totp(h.sec, Math.floor(now / 30000)) })).s, 401);
    // log out everywhere
    assert.equal((await T.call('POST', '/admin/api/me/logout_all', {}, { cookie: h.cookie })).s, 200); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: h.cookie })).s, 401);
    // remove: not oneself; the removed one can no longer log in; all of it is in the records
    assert.equal((await T.call('POST', '/admin/api/admins/remove', { id: 'boss_one' }, H)).s, 400); assert.equal((await T.call('POST', '/admin/api/admins/remove', { id: 'helper_1' }, H)).s, 200);
    assert.equal((await T.call('GET', '/admin/api/admins', null, H)).j.rows.length, 1);
    const acts = T.db.d.prepare('SELECT action FROM audit').all().map(x => x.action); for (const k of ['admin.logout_all', 'totp.reset', 'admin.password', 'admin.delete']) assert.ok(acts.includes(k), k);
  } finally { T.stop(); }
});

test('review fixes: the last owner stays, an owner removed mid-request does nothing, a hammered id still opens to the right code, an unlinked id is not told apart', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now);
    await T.call('POST', '/admin/api/admins', { id: 'boss_two', pw: 'long-password-2', role: 'owner' }, { cookie: o.cookie }); now += 31e3; const p = await signIn(T, 'boss_two', 'long-password-2', () => now);
    /* boss_two's request is still on its way (the body arrives late) when boss_one removes boss_two: it must not go through */
    let send; const late = new Promise(ok => { const u = new URL(T.base + '/admin/api/admins/remove'), body = JSON.stringify({ id: 'boss_one' });
      const rq = http.request({ host: u.hostname, port: u.port, path: u.pathname, method: 'POST', headers: { 'content-type': 'application/json', 'x-requested-with': 'draen-admin', cookie: p.cookie, 'content-length': Buffer.byteLength(body) } }, rs => { rs.resume(); rs.on('end', () => ok(rs.statusCode)); });
      rq.flushHeaders(); send = () => rq.end(body); });
    await new Promise(r => setTimeout(r, 100)); assert.equal((await T.call('POST', '/admin/api/admins/remove', { id: 'boss_two' }, { cookie: o.cookie })).s, 200); send();   /* only now, however busy the computer is */
    assert.equal(await late, 401); assert.ok(T.adm.q.get.get('boss_one'), 'the last owner is still there');
    /* a lowered owner cannot remove the only one left either */
    T.db.d.prepare("INSERT INTO admins (id, role, salt, hash, totp, created) SELECT 'ghost_own', 'owner', salt, hash, totp, created FROM admins WHERE id = 'boss_one'").run();
    T.db.d.prepare("UPDATE admins SET role = 'viewer' WHERE id = 'boss_one'").run(); assert.equal((await T.call('POST', '/admin/api/admins/remove', { id: 'ghost_own' }, { cookie: o.cookie })).s, 403);
    T.db.d.prepare("UPDATE admins SET role = 'owner' WHERE id = 'boss_one'").run(); T.db.d.prepare("DELETE FROM admins WHERE id = 'ghost_own'").run();
    /* the id is hammered from elsewhere: a new address without the code waits, the owner at a new address with the right code gets in */
    for (let i = 0; i < 6; i++) await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.5.' + i });
    let r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: '000000' }, { 'x-test-ip': '10.9.9.9' }); assert.equal(r.s, 429);
    now += 31e3; for (let i = 0; i < 3; i++) await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'wrong-password-1', code: '123456' }, { 'x-test-ip': '10.0.6.' + i });
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }, { 'x-test-ip': '10.9.9.9' }); assert.equal(r.s, 200, 'the right phone code passes the wait');
    /* an id whose app is not linked yet answers a wrong password like any other id */
    await T.call('POST', '/admin/api/admins', { id: 'fresh_one', pw: 'long-password-4', role: 'viewer' }, { cookie: ck(r) });
    const a = await T.call('POST', '/admin/api/login', { id: 'fresh_one', pw: 'wrong-password-4' }, { 'x-test-ip': '10.7.0.1' }), b = await T.call('POST', '/admin/api/login', { id: 'nobody_here', pw: 'wrong-password-4' }, { 'x-test-ip': '10.7.0.2' });
    assert.equal(a.s, 401); assert.deepEqual(a.j, b.j);
    /* the list of known addresses is kept short, and old ones go */
    const ka = T.db.d.prepare('INSERT INTO admin_known (id, addr, t) VALUES (?, ?, ?)'); for (let i = 0; i < 40; i++) ka.run('boss_one', 'x' + i, now - i * 1000); ka.run('boss_one', 'old', now - 100 * 86400e3);
    now += 31e3; const q = await signIn(T, 'boss_one', 'long-password-1', () => now); assert.equal(q.r.s, 200); assert.ok(T.db.d.prepare("SELECT COUNT(*) n FROM admin_known WHERE id = 'boss_one'").get().n <= 20); assert.ok(!T.db.d.prepare("SELECT 1 x FROM admin_known WHERE addr = 'old'").get());
    /* five wrong tries at the current password on the change screen end every login of the id */
    for (let i = 0; i < 4; i++) assert.equal((await T.call('POST', '/admin/api/me/password', { pw: 'guess-number-' + i, npw: 'long-password-9' }, { cookie: q.cookie })).s, 403);
    assert.equal((await T.call('POST', '/admin/api/me/password', { pw: 'guess-number-5', npw: 'long-password-9' }, { cookie: q.cookie })).s, 401); assert.equal((await T.call('GET', '/admin/api/me', null, { cookie: q.cookie })).s, 401);
  } finally { T.stop(); }
});

test('an id that is not there cannot be told from one that is: it is counted and locked just the same; no code yet is counted too', async () => {
  let now = Date.UTC(2026, 11, 21, 3); const T = await boot(ENV, () => now);
  try {
    await signIn(T, 'boss_one', 'long-password-1', () => now); now += 60e3; T.db.d.exec('DELETE FROM admin_fail');
    const seq = async (id, body) => { const out = []; for (let i = 0; i < 7; i++) { const r = await T.call('POST', '/admin/api/login', Object.assign({ id }, body), { 'x-test-ip': id === 'boss_one' ? '10.9.0.1' : '10.9.0.2' }); out.push(r.s + ':' + r.j.err); T.adm.tries.clear(); } return out; };
    assert.deepEqual(await seq('boss_one', { pw: 'wrong-password-1', code: '123456' }), await seq('nobody_here', { pw: 'wrong-password-1', code: '123456' }));
    assert.ok(T.adm.q.fGet.get('nobody_here', T.adm.addr('10.9.0.2')).until > now, 'locked like a real id');
    T.db.d.exec('DELETE FROM admin_fail');
    const a = await seq('boss_one', { pw: 'wrong-password-1' }), b = await seq('nobody_here', { pw: 'wrong-password-1' }); assert.deepEqual(a, b); assert.ok(a.includes('429:locked'), a.join());
    assert.equal(T.db.d.prepare("SELECT COUNT(*) n FROM audit WHERE admin = 'nobody_here'").get().n, 0, 'nothing is written to the log for an id that is not there');
  } finally { T.stop(); }
});

test('an owner removed while the new admin is being made: nothing is made', async () => {
  const T = await boot(ENV);
  try {
    await T.adm.create('boss_two', 'long-password-2', 'owner', 'test');
    const p = T.adm.create('late_one', 'long-password-3', 'gm', 'boss_two', 1); T.adm.q.del.run('boss_two');   /* gone while the password is being hashed */
    assert.deepEqual(await p, { code: 401, err: 'login' }); assert.equal(T.adm.q.get.get('late_one'), undefined);
    assert.equal(await T.adm.create('fine_one', 'long-password-3', 'gm', 'boss_one', 1), undefined); assert.ok(T.adm.q.get.get('fine_one'));
  } finally { T.stop(); }
});

const OFF = Object.assign({ ADMIN_OTP: '0' }, ENV);
test('ADMIN_OTP=0: id and password are the whole login; wrong ones are counted, locked and written down as before', async () => {
  let now = Date.UTC(2026, 11, 27, 3); const T = await boot(OFF, () => now), log = (id, pw, ip, code) => { T.adm.tries.clear(); return T.call('POST', '/admin/api/login', { id, pw, code }, ip ? { 'x-test-ip': ip } : {}); };
  try {
    let r = await log('boss_one', 'wrong-password-1'); assert.equal(r.s, 401); assert.deepEqual(r.j, { err: 'bad_login' });
    r = await log('boss_one', 'long-password-1'); assert.equal(r.s, 200); assert.deepEqual(r.j, { ok: 1, id: 'boss_one', role: 'owner' }); for (const w of [/HttpOnly/, /Secure/, /SameSite=Strict/]) assert.match(r.h.get('set-cookie'), w);
    const c = { cookie: ck(r) }; assert.deepEqual((await T.call('GET', '/admin/api/me', null, c)).j, { id: 'boss_one', role: 'owner', boot_left: 1, otp_off: 1 });
    { const a = T.adm.q.get.get('boss_one'); assert.equal(a.totp_ok, 0, 'not marked as linked'); assert.equal(a.totp_step, 0); assert.equal(a.last_login, now); }
    assert.equal((await log('boss_one', 'long-password-1')).s, 200, 'again in the same half minute');
    // an owner makes a helper, who also needs no app; an idle login still ends after half an hour
    assert.equal((await T.call('POST', '/admin/api/admins', { id: 'helper_1', pw: 'long-password-2', role: 'viewer' }, c)).s, 200); assert.equal((await log('helper_1', 'long-password-2')).s, 200);
    now += 31 * 60e3; assert.equal((await T.call('GET', '/admin/api/me', null, c)).s, 401);
    // five wrong ones: the address is locked, the right password too, for a minute
    for (let i = 0; i < 5; i++) assert.equal((await log('boss_one', 'wrong-password-1')).s, 401);
    r = await log('boss_one', 'long-password-1'); assert.equal(r.s, 429); assert.equal(r.j.err, 'locked'); now += 61e3; assert.equal((await log('boss_one', 'long-password-1')).s, 200);
    const A = T.db.d.prepare('SELECT action, note FROM audit').all(); assert.equal(A.filter(x => x.action === 'login.fail').length, 6); assert.equal(A.filter(x => x.action === 'login').length, 4); assert.equal(A.filter(x => x.action === 'otp.off').length, 1); assert.match(A.find(x => x.action === 'login.fail').note, /^addr [0-9a-f]{16}$/);
  } finally { T.stop(); }
});

test('ADMIN_OTP=0: an id that is not there answers the same; during the id-wide wait the password alone does not get a new address in', async () => {
  let now = Date.UTC(2026, 11, 27, 3); const T = await boot(OFF, () => now), log = (id, pw, ip, code) => { T.adm.tries.clear(); return T.call('POST', '/admin/api/login', { id, pw, code }, { 'x-test-ip': ip }); };
  try {
    assert.equal((await log('boss_one', 'long-password-1', '9.9.9.9')).s, 200);   // a known address
    const seq = async (id, code) => { const out = []; for (let i = 0; i < 7; i++) { const r = await log(id, 'wrong-password-1', '10.9.0.1', code); out.push([r.s, r.j]); } return out; };
    for (const code of [undefined, '123456']) { T.db.d.exec('DELETE FROM admin_fail'); const a = await seq('boss_one', code), b = await seq('nobody_here', code); assert.deepEqual(a, b); assert.deepEqual(a[0], [401, { err: 'bad_login' }]); assert.equal(a[6][0], 429); }
    T.db.d.exec('DELETE FROM admin_fail'); for (const id of ['boss_one', 'nobody_here']) for (let i = 0; i < 5; i++) assert.equal((await log(id, 'wrong-password-1', '10.0.0.' + i)).s, 401);
    const until = T.adm.q.fGet.get('boss_one', '*').until; assert.ok(until > now);
    // right password, wrong password, a right phone code besides, no such id: all the plain wait, and it does not grow
    const R = []; for (const [id, pw, code] of [['boss_one', 'long-password-1'], ['boss_one', 'wrong-password-1'], ['boss_one', 'long-password-1', totp(T.adm.q.get.get('boss_one').totp, Math.floor(now / 30000))], ['nobody_here', 'wrong-password-1']]) R.push(await log(id, pw, '10.0.1.1', code));
    for (const r of R) { assert.equal(r.s, 429); assert.deepEqual(r.j, R[0].j); assert.ok(!r.h.get('set-cookie')); } assert.equal(T.adm.q.fGet.get('boss_one', '*').until, until);
    assert.equal((await log('boss_one', 'long-password-1', '9.9.9.9')).s, 200, 'the known address is not held');
    for (let i = 0; i < 5; i++) await log('boss_one', 'wrong-password-1', '10.0.2.' + i); now += 11e3; assert.equal((await log('boss_one', 'long-password-1', '10.0.1.1')).s, 200, 'after the wait a new address gets in');
  } finally { T.stop(); }
});

test('ADMIN_OTP=0: a password changed or an administrator removed while the login is being looked at opens nothing', async () => {
  let now = Date.UTC(2026, 11, 27, 3); const T = await boot(OFF, () => now);
  try {
    for (const change of ["UPDATE admins SET hash = 'ff' WHERE id = 'boss_one'", "DELETE FROM admins WHERE id = 'boss_one'"]) {
      const get = T.adm.q.get, a = get.get('boss_one'); T.adm.tries.clear(); T.adm.q.get = { get: id => { const r = get.get(id); setImmediate(() => T.db.d.exec(change)); return r; } };
      const r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' }); T.adm.q.get = get; assert.equal(r.s, 401); assert.equal(T.db.d.prepare('SELECT COUNT(*) n FROM admin_tokens').get().n, 0);
      if (get.get('boss_one')) T.db.d.prepare('UPDATE admins SET hash = ? WHERE id = ?').run(a.hash, 'boss_one');
    }
  } finally { T.stop(); }
});

test('the phone code off and on again: logins made without a code end, the never linked are shown the key, the linked use the app they had; only "0" switches it off', async () => {
  let now = Date.UTC(2026, 11, 27, 3); const T = await boot(ENV, () => now), start = env => { const n = new Admin({ db: T.db, ipOf: () => '9.9.9.9', env, now: () => now }); T.adm.otp = n.otp; T.adm.tries.clear(); return n; };
  const count = a => T.db.d.prepare('SELECT COUNT(*) n FROM audit WHERE action = ?').get(a).n;
  try {
    const o = await signIn(T, 'boss_one', 'long-password-1', () => now); assert.equal(o.r.s, 200); await T.call('POST', '/admin/api/admins', { id: 'helper_1', pw: 'long-password-2', role: 'viewer' }, { cookie: o.cookie });
    assert.equal(count('otp.off') + count('otp.on'), 0, 'nothing is written while nothing changes');
    start(OFF); start(OFF); assert.equal(count('otp.off'), 1, 'once, not at every start');
    let r = await T.call('POST', '/admin/api/login', { id: 'helper_1', pw: 'long-password-2' }); assert.equal(r.s, 200); const h = ck(r); r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' }); assert.equal(r.s, 200); const b = ck(r);
    assert.equal(T.adm.q.get.get('boss_one').totp_ok, 1); assert.equal(T.adm.q.get.get('helper_1').totp_ok, 0);
    now += 60e3; start(ENV); assert.equal(count('otp.on'), 1); for (const cookie of [h, b]) assert.equal((await T.call('GET', '/admin/api/me', null, { cookie })).s, 401);
    r = await T.call('POST', '/admin/api/login', { id: 'helper_1', pw: 'long-password-2' }); assert.equal(r.s, 200); assert.ok(r.j.enroll.secret); assert.ok(!r.h.get('set-cookie'));
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' }); assert.equal(r.s, 401); assert.equal(r.j.err, 'need_code');
    r = await T.call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1', code: totp(o.sec, Math.floor(now / 30000)) }); assert.equal(r.s, 200, 'the app linked before still works');
    for (const v of ['', '1', 'off', 'false', '00', ' 0']) assert.equal(new Admin({ db: T.db, env: { ADMIN_ENABLE: '1', ADMIN_OTP: v } }).otp, true, JSON.stringify(v));
  } finally { T.stop(); }
});
