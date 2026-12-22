'use strict';
// The control room's records: watched drops, boss kills, 루엔 in and out, trades, who is online, sessions.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Stats, cat, dayOf } = require('../src/stats');
const E = require('../src/econ');
const { seeded } = require('./helpers');

async function boot() {
  let now = Date.UTC(2026, 11, 21, 3); const db = new Db(':memory:'), stats = new Stats({ db, every: 0, now: () => now }), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.2.3.4', stats });
  api.ops.R = seeded(7); api.ops.now = () => now;
  const srv = http.createServer((req, res) => { if (!api.handle(req, res)) { res.writeHead(404); res.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`, call = async (m, p, body, tok) => { const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json() }; };
  const tok = (await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).j.tok, cid = (await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사', data: {} }, tok)).j.cid;
  const op = (name, a) => call('POST', '/api/op/' + cid, { op: name, a }, tok), all = t => db.d.prepare('SELECT * FROM ' + t).all();
  return { db, api, stats, op, all, cid, tick: ms => { now += ms; }, now: () => now, stop: () => { srv.close(); api.close(); stats.close(); db.close(); } };
}

test('which drops are watched', () => {
  assert.equal(cat('scrA', true), 'zel_boss'); assert.equal(cat('scrW', false), 'day_mob'); assert.equal(cat('bk_mage_m_shower', false), 'book_mob'); assert.equal(cat('hm_seal', false), 'mr'); assert.equal(cat('ar_mrplate', true), 'mr');
  assert.equal(cat('st_skull', true), 'lux_boss'); assert.equal(cat('st_skull', false), 'lux_mob'); assert.equal(cat('m_iron', false), null); assert.equal(cat('hp1', true), null); assert.equal(cat('sw_wind', false), null);
});

test('a boss kill leaves its confirmed scrolls and a boss row; shop buying and selling move the day\'s 루엔', async () => {
  const T = await boot();
  try {
    const d = JSON.parse(T.db.char(T.cid).data); d.lv = 60; d.gold = 5000; d._sv = d._sv || {}; T.db.saveChar('hero01', T.cid, d);
    const TK = new (require('../src/tickets').Tickets)(); T.api.ops.tickets = TK;   /* a boss is the server's own count: its kill comes with a ticket */
    let r = await T.op('kill', { k: [{ tk: TK.add(T.cid, { t: 'boss_goblin', e: 0, x: 0, z: 0, id: 1 }) }] }); T.api.ops.tickets = null; assert.ok(r.j.r.k[0].drops, JSON.stringify(r.j));
    const picks = r.j.r.k[0].drops.map(x => x.d); r = await T.op('pick', { d: picks }); const g1 = r.j.g.gold;
    r = await T.op('buy', { id: 'hp1', n: 4 }); r = await T.op('sell', { c: 'c_hp1', n: 1, sell: 1 });
    assert.equal(T.all('drops_log').length, 0); T.stats.flush();   // nothing is written before the flush
    const D = T.all('drops_log'); assert.deepEqual(D.map(x => x.cat).sort().filter(c => /zel|day/.test(c)), ['day_boss', 'zel_boss']); assert.ok(D.every(x => x.src === 'boss' && x.mob === 'boss_goblin' && x.cid === T.cid));
    const B = T.all('boss_log'); assert.equal(B.length, 1); assert.equal(B[0].ev, 'kill'); assert.equal(B[0].cid, T.cid); assert.ok(JSON.parse(B[0].drops).some(x => x[0] === 'scrA'));
    const R = Object.fromEntries(T.all('ruen_day').map(x => [x.kind, x.sum])), day = dayOf(T.now()); assert.ok(T.all('ruen_day').every(x => x.day === day && x.srv === 'draen'));
    assert.equal(R['pick+'], g1 - 5000); assert.equal(R['buy-'], 4 * E.IT.hp1.pr); assert.equal(R['sell+'], E.IT.hp1.sv); assert.ok(!('kill+' in R));
    // a second day adds new rows, the same day adds up
    r = await T.op('buy', { id: 'hp1', n: 1 }); T.stats.flush(); assert.equal(Object.fromEntries(T.all('ruen_day').map(x => [x.kind, x.sum]))['buy-'], 5 * E.IT.hp1.pr);
  } finally { T.stop(); }
});

test('sessions keep the address only as a salted hash; the five-minute count is by realm, level band and class', async () => {
  const T = await boot();
  try {
    T.stats.sessStart('c1', 'draen', '203.0.113.7'); T.stats.sessStart('c2', 'draen', '203.0.113.7'); T.stats.sessStart('c3', 'draen', '198.51.100.2'); T.tick(600e3); T.stats.sessEnd('c1');
    const S = T.all('sessions'); assert.equal(S.length, 3); assert.ok(S.every(x => !/203|198/.test(x.ip_hash) && x.ip_hash.length === 24)); assert.equal(S[0].ip_hash, S[1].ip_hash); assert.notEqual(S[0].ip_hash, S[2].ip_hash);
    assert.equal(S[0].end - S[0].start, 600e3); assert.equal(S[1].end, 0);
    const other = new Stats({ db: new Db(':memory:'), every: 0 }); assert.notEqual(other.ipHash('203.0.113.7'), T.stats.ipHash('203.0.113.7')); other.close();   // another server, another salt
    T.stats.snap([{ srv: 'draen', lv: 5, ch: 'knight_m' }, { srv: 'draen', lv: 35, ch: 'mage_f' }, { srv: 'draen', lv: 36, ch: 'mage_m' }, { srv: 'ashveil', lv: 60, ch: 'archer_f' }]); T.stats.flush();
    const O = Object.fromEntries(T.all('online_5m').map(x => [x.srv, x])); assert.equal(O.draen.n, 3); assert.deepEqual(JSON.parse(O.draen.lv), [1, 0, 0, 2, 0]); assert.deepEqual(JSON.parse(O.draen.cls), { knight: 1, mage: 2 }); assert.equal(O.ashveil.n, 1); assert.equal(O.draen.t % 300e3, 0);
    // old sessions go after 30 days
    T.tick(31 * 86400e3); T.stats.ruen('draen', 'x', 1); T.stats.flush(); assert.equal(T.all('sessions').length, 0);
  } finally { T.stop(); }
});
