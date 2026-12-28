'use strict';
// Accounts + character saves over real HTTP against an in-memory SQLite database.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api, OPEN } = require('../src/api'); OPEN.add('ashveil');   // a second realm, as if opened, for the tests that need two

async function boot() {
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' });
  const srv = http.createServer((req, res) => { if (!api.handle(req, res)) { res.writeHead(404); res.end(); } });
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, tok) => {
    const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined });
    return { s: r.status, j: await r.json().catch(() => null) };
  };
  return { call, stop: () => { api.close(); srv.close(); db.close(); } };
}

test('register, login, characters, saves, delete', async () => {
  const { call, stop } = await boot();
  try {
    assert.equal((await call('POST', '/api/register', { id: 'ab', pw: 'abc123' })).j.err, 'bad_id');
    assert.equal((await call('POST', '/api/register', { id: 'hero01', pw: 'abcdef' })).j.err, 'bad_pw');
    const r = await call('POST', '/api/register', { id: 'Hero01', pw: 'abc123' });
    assert.equal(r.s, 200); assert.ok(r.j.tok); assert.equal(r.j.acc.id, 'hero01'); assert.deepEqual(r.j.chars, []);
    assert.equal((await call('POST', '/api/register', { id: 'hero01', pw: 'zzz999' })).s, 409);
    assert.equal((await call('POST', '/api/login', { id: 'hero01', pw: 'wrong1' })).s, 401);
    const L = await call('POST', '/api/login', { id: 'hero01', pw: 'abc123' }); assert.equal(L.s, 200);
    const tok = L.j.tok;
    assert.equal((await call('GET', '/api/me')).s, 401);

    const c = await call('POST', '/api/char', { srv: 'draen', ch: 'mage_f', nm: '불꽃', data: { lv: 1, gold: 50 } }, tok);
    assert.equal(c.s, 200); const cid = c.j.cid;
    assert.equal((await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '불꽃', data: {} }, tok)).j.err, 'name_taken');
    assert.equal((await call('POST', '/api/char', { srv: 'ashveil', ch: 'knight_m', nm: '불꽃', data: {} }, tok)).s, 200, 'same name on another realm');
    assert.equal((await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '운영자1', data: {} }, tok)).j.err, 'bad_name');
    // a closed realm takes nothing new, however it is asked
    { const r = await call('POST', '/api/char', { srv: 'bloodmoon', ch: 'knight_m', nm: '닫힌곳', data: {} }, tok); assert.equal(r.s, 403); assert.equal(r.j.err, 'srv_closed');
      assert.equal((await call('GET', '/api/name?srv=bloodmoon&nm=' + encodeURIComponent('닫힌곳'), null, tok)).j.free, false);
      await call('PUT', '/api/me', { srv: 'bloodmoon' }, tok); assert.notEqual((await call('GET', '/api/me', null, tok)).j.acc.srv, 'bloodmoon'); }
    assert.equal((await call('GET', '/api/name?srv=draen&nm=' + encodeURIComponent('불꽃'))).s, 401);
    assert.equal((await call('GET', '/api/name?srv=draen&nm=' + encodeURIComponent('불꽃'), null, tok)).j.free, false);

    // save: identity fields are forced back to the server's row; level and 루엔 cannot go up through a save (econ.test.js)
    const sv = await call('PUT', '/api/char/' + cid, { data: { lv: 7, gold: 250, nm: '해킹', acc: 'other', ch: 'knight_m', zn: 'x' } }, tok);
    assert.equal(sv.s, 200);
    const me = await call('GET', '/api/me', null, tok), row = me.j.chars.find(x => x.cid === cid), d = JSON.parse(row.data);
    assert.equal(row.lv, 1); assert.equal(d.gold, 250); assert.equal(d.zn, 'x'); assert.equal(d.nm, '불꽃'); assert.equal(d.acc, 'hero01'); assert.equal(d.ch, 'mage_f');

    // another account cannot touch it
    const o = (await call('POST', '/api/register', { id: 'other1', pw: 'pass99' })).j.tok;
    assert.equal((await call('PUT', '/api/char/' + cid, { data: { lv: 1 } }, o)).s, 404);
    assert.equal((await call('DELETE', '/api/char/' + cid, null, o)).s, 404);

    await call('PUT', '/api/me', { srv: 'ashveil', last: cid }, tok);
    { const a = (await call('GET', '/api/me', null, tok)).j.acc; assert.equal(a.srv, 'ashveil'); assert.equal(a.last, cid); }

    assert.equal((await call('DELETE', '/api/char/' + cid, null, tok)).s, 200);
    { const L = (await call('GET', '/api/me', null, tok)).j.chars; assert.equal(L.length, 2); assert.ok(L.find(c => c.cid === cid).del > 0); }   /* it goes in a day (chardel.test.js) */
    assert.equal((await call('POST', '/api/logout', null, tok)).s, 200);
    assert.equal((await call('GET', '/api/me', null, tok)).s, 401);
  } finally { stop(); }
});

test('six characters per realm, wrong-password lockout', async () => {
  const { call, stop } = await boot();
  try {
    const tok = (await call('POST', '/api/register', { id: 'many01', pw: 'abc123' })).j.tok;
    for (let i = 0; i < 6; i++) assert.equal((await call('POST', '/api/char', { srv: 'draen', ch: 'archer_f', nm: '궁수' + i, data: {} }, tok)).s, 200);
    assert.equal((await call('POST', '/api/char', { srv: 'draen', ch: 'archer_f', nm: '궁수9', data: {} }, tok)).j.err, 'slots_full');
    for (let i = 0; i < 5; i++) await call('POST', '/api/login', { id: 'many01', pw: 'bad000' });
    const r = await call('POST', '/api/login', { id: 'many01', pw: 'abc123' });
    assert.equal(r.j.err, 'locked');
  } finally { stop(); }
});
