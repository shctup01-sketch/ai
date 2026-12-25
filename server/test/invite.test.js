'use strict';
// Invitation codes: no account without one while the closed test is on; a code runs out, grows old, is switched off; who used it is on record.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Admin, totp } = require('../src/admin');
const { Invite } = require('../src/invite');

async function boot(cfg) {
  let now = Date.UTC(2026, 11, 23, 3, 10);
  const clock = () => now, db = new Db(':memory:');
  const adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' }, now: clock }); await adm.boot;
  const api = new Api({ cfg: Object.assign({ NO_WHERE: 1, MAX_PLAYERS: 40, INVITE_ONLY: 1 }, cfg), db, ipOf: () => '1.2.3.4' });
  api.invite = new Invite({ cfg: api.cfg, db, admin: adm, now: clock });
  const srv = http.createServer((req, res) => { if (api.handle(req, res)) return; if (adm.handle(req, res)) return; res.writeHead(404); res.end(); }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, h) => { api.authIp.clear(); const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json().catch(() => ({})), h: r.headers }; };
  const login = async (id, pw) => { adm.tries.clear(); const r = await call('POST', '/admin/api/login', { id, pw, code: totp(adm.q.get.get(id).totp, Math.floor(now / 30000)) }); assert.equal(r.s, 200, JSON.stringify(r.j)); return { cookie: (r.h.get('set-cookie') || '').split(';')[0] }; };
  const own = await login('boss_one', 'long-password-1');
  const mk = async b => (await call('POST', '/admin/api/invites', b, own)).j.codes;
  const reg = (id, code) => call('POST', '/api/register', { id, pw: 'abc123', code });
  return { api, adm, db, call, own, mk, reg, tick: ms => { now += ms; }, stop: () => { srv.close(); api.close(); db.close(); } };
}

test('no code, a wrong code: no account; a good code makes one and is then used up', async () => {
  const T = await boot();
  try {
    assert.deepEqual([(await T.reg('hero01')).s, (await T.reg('hero01')).j.err], [403, 'invite_need']);
    assert.equal((await T.reg('hero01', 'ABC-DEFG-HJK')).j.err, 'invite_bad');
    assert.equal(T.db.counts().accounts, 0);
    const [c] = await T.mk({}); assert.match(c, /^[A-Z2-9]{3}-[A-Z2-9]{4}-[A-Z2-9]{3}$/);
    const r = await T.reg('hero01', ' ' + c.toLowerCase() + ' '); assert.equal(r.s, 200); assert.ok(r.j.tok);   // typed in small letters with spaces: the same code
    assert.deepEqual([(await T.reg('hero02', c)).s, (await T.reg('hero02', c)).j.err], [403, 'invite_full']);
    assert.equal(T.db.counts().accounts, 1);
    assert.equal((await T.call('POST', '/api/login', { id: 'hero01', pw: 'abc123' })).s, 200);   // the account logs in without a code
    const P = (await T.call('GET', '/admin/api/invites', null, T.own)).j; assert.equal(P.on, 1); assert.equal(P.rows[0].used, 1); assert.equal(P.rows[0].users[0].acc, 'hero01');
  } finally { T.stop(); }
});

test('a code for three takes three; a name already taken does not cost a place', async () => {
  const T = await boot();
  try {
    const [c] = await T.mk({ max: 3 });
    assert.equal((await T.reg('hero01', c)).s, 200);
    assert.equal((await T.reg('hero01', c)).j.err, 'id_taken');
    assert.equal((await T.reg('hero02', c)).s, 200); assert.equal((await T.reg('hero03', c)).s, 200);
    assert.equal((await T.reg('hero04', c)).j.err, 'invite_full');
  } finally { T.stop(); }
});

test('two people at once on the last place: one account', async () => {
  const T = await boot();
  try {
    const [c] = await T.mk({});
    const rs = await Promise.all(['racer01', 'racer02', 'racer03'].map(id => T.reg(id, c)));
    assert.equal(rs.filter(r => r.s === 200).length, 1); assert.equal(T.db.counts().accounts, 1);
  } finally { T.stop(); }
});

test('a code grows old on its day', async () => {
  const T = await boot();
  try {
    const [c] = await T.mk({ days: 2, max: 5 });
    assert.equal((await T.reg('hero01', c)).s, 200);
    T.tick(2 * 86400e3 + 1000);
    assert.equal((await T.reg('hero02', c)).j.err, 'invite_old');
    assert.equal((await T.call('POST', '/api/login', { id: 'hero01', pw: 'abc123' })).s, 200);
  } finally { T.stop(); }
});

test('switched off: no new accounts; with "its accounts too" they cannot log in and their logins stop; switched on again they return', async () => {
  const T = await boot();
  try {
    const [c, d] = await T.mk({ max: 5, n: 2 });
    const tok = (await T.reg('hero01', c)).j.tok, tok2 = (await T.reg('other01', d)).j.tok, A = t => ({ authorization: 'Bearer ' + t });
    assert.equal((await T.call('POST', '/admin/api/invites/state', { code: c, on: 0 }, T.own)).s, 200);
    assert.equal((await T.reg('hero02', c)).j.err, 'invite_off');
    assert.equal((await T.call('GET', '/api/me', null, A(tok))).s, 200);   // only the code is off: the account plays on
    assert.equal((await T.call('POST', '/admin/api/invites/state', { code: c, on: 0, block: 1 }, T.own)).s, 200);
    assert.equal((await T.call('GET', '/api/me', null, A(tok))).s, 401);
    assert.deepEqual([(await T.call('POST', '/api/login', { id: 'hero01', pw: 'abc123' })).s, (await T.call('POST', '/api/login', { id: 'hero01', pw: 'abc123' })).j.err], [403, 'shut']);
    assert.equal((await T.call('GET', '/api/me', null, A(tok2))).s, 200);   // an account from another code is untouched
    assert.equal((await T.call('POST', '/admin/api/invites/state', { code: c, on: 1 }, T.own)).s, 200);
    assert.equal((await T.call('GET', '/api/me', null, A(tok))).s, 200);
    assert.equal((await T.reg('hero02', c)).s, 200);
    const au = (await T.call('GET', '/admin/api/audit', null, T.own)).j.rows.map(r => r.action); assert.ok(au.includes('invite.create') && au.includes('invite.off') && au.includes('invite.on'));
    assert.ok(!JSON.stringify((await T.call('GET', '/admin/api/audit', null, T.own)).j).includes(c));   // the record names a code by its first letters only
  } finally { T.stop(); }
});

test('only the owner hands out and switches codes; with INVITE_ONLY off anyone registers', async () => {
  const T = await boot({ INVITE_ONLY: 0 });
  try {
    assert.equal((await T.reg('free01')).s, 200);
    assert.equal((await T.call('GET', '/admin/api/invites', null, T.own)).j.on, 0);
    assert.equal((await T.call('POST', '/admin/api/invites', { max: 0 }, T.own)).s, 400);
    assert.equal((await T.call('GET', '/admin/api/invites')).s, 401);
    assert.equal((await T.call('POST', '/admin/api/invites', {})).s, 401);
  } finally { T.stop(); }
});
