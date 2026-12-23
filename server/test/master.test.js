'use strict';
// The owner's account gets every skill and one full set on each character; nobody else does.
const crypto = require('crypto');
process.env.MASTER_ACC_SHA = crypto.createHash('sha256').update('draen-master:boss01').digest('hex');
const test = require('node:test'), assert = require('node:assert'), http = require('http');
const { Db } = require('../src/db'), { Api } = require('../src/api'), E = require('../src/econ');

test('master account: skills and gear on every character, once, and only there', async () => {
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' }), srv = http.createServer((q, s) => { if (!api.handle(q, s)) { s.writeHead(404); s.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, body, tok) => (await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined })).json();
  try {
    // the owner's id cannot be signed up for, in any spelling; an account made before still logs in
    for (const id of ['boss01', ' BOSS01 ']) assert.equal((await call('POST', '/api/register', { id, pw: 'abc123' })).err, 'id_taken'); assert.ok(!db.account('boss01')); await db.register('boss01', 'abc123');
    const A = (await call('POST', '/api/login', { id: 'boss01', pw: 'abc123' })).tok, B = (await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).tok, all = async t => (await call('GET', '/api/me', null, t)).chars.map(c => Object.assign(JSON.parse(c.data), { cid: c.cid }));
    let n = 0; for (const ch of ['knight_m', 'archer_f', 'mage_m', 'druid_f']) { const r = await call('POST', '/api/char', { srv: 'draen', ch, nm: '주인' + ++n, data: {} }, A); assert.ok(r.cid, JSON.stringify(r)); }
    await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '손님', data: { mst: 0 } }, B);
    const L = await all(A); assert.equal(L.length, 4);
    for (const d of L) { const cls = E.clsOf(d.ch), job = E.jobOf(d.ch, d.job); for (const s of E.GD.SKD[cls]) if (!s.job || s.job === job) assert.ok(d.skl[s.id], d.ch + ' ' + s.id);
      for (const s of ['wpn', 'helm', 'armor', 'shirt', 'cloak', 'gloves', 'boots', 'neck', 'ring1', 'ring2', 'ear', 'belt']) { assert.ok(d.eq[s], d.ch + ' ' + s); assert.ok(E.canWear(E.IT[d.eq[s].id], cls, job)); } assert.equal(d.eq.wpn.en, 9);
      const st = d.st, w = Object.values(d.eq).reduce((a, e) => a + E.IT[e.id].w / 2, 0) + d.bag.reduce((a, b) => a + E.IT[b.id].w * (b.n || 1), 0) + 10; assert.ok(w < 0.5 * 45 * Math.floor(0.6 * st.str + 0.4 * st.con + 1), d.ch + ' too heavy: ' + w); }
    const k = L.find(d => d.ch === 'knight_m'); assert.equal(k.eq.shield.id, 'sd_fsilver');
    // an old save does not undo it; a later one may take gear off, and it is not given twice
    const old = JSON.parse(JSON.stringify(k)); old.eq = { wpn: { id: 'sw_app', en: 0 } }; old.skl = {}; old.gs = 0; await call('PUT', '/api/char/' + k.cid, { data: old }, A); let q = (await all(A)).find(d => d.cid === k.cid); assert.equal(q.eq.wpn.id, 'sw_dk'); assert.ok(q.skl.s2);
    delete q.eq.wpn; delete q.mst; await call('PUT', '/api/char/' + k.cid, { data: q }, A); q = (await all(A)).find(d => d.cid === k.cid); assert.ok(!q.eq.wpn); assert.equal(q.mst, 1);
    // anyone else: the starting state, whatever they claim
    let [g] = await all(B); assert.equal(g.eq.wpn.id, 'sw_app'); assert.ok(!g.mst); g.mst = 1; g.eq.wpn = { id: 'sw_dk', en: 9 }; await call('PUT', '/api/char/' + g.cid, { data: g }, B); [g] = await all(B); assert.ok(!g.mst); assert.ok(!g.eq.wpn || g.eq.wpn.id !== 'sw_dk');
  } finally { api.close(); srv.close(); db.close(); }
});
