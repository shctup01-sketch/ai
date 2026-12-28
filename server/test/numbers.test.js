'use strict';
// A save says its numbers in plain numbers. Whatever else stands there ("9", [9], -1, null, more than there is) gains nothing, costs an honest player nothing, and is never kept.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const E = require('../src/econ'), { cleanup } = require('../src/legacy'), { Live } = require('../src/live');

const copy = o => JSON.parse(JSON.stringify(o));
const ODD = ['9', '99999', [9], -1, -9.5, Infinity, NaN, {}, true, 'x', ' 9 ', '9e9'];
const save = () => ({ ch: 'knight_m', lv: 20, exp: 100, gold: 500, pot: 10, scrW: 2, scrA: 1, bp: { c: 1, h: 0, w: 0, s: 10 }, bx: 1, kills: 5, cbl: 7, bag: [{ id: 'sw_dk', en: 2 }, { id: 'm_hide', n: 3 }, { id: 'sw_dk', en: 0, mg: 'm_chain' }], eq: { wpn: { id: 'sw_app', en: 4 } }, skl: { s1: 1, k_shove: 1, s3: 1 }, bss: {}, pets: { wolf: { lv: 3, exp: 5 } }, _sv: { gs: 0 } });
const guard = (p, n) => { const fixed = E.guard(p, n, 0); return { d: n, fixed }; };
const settled = guard(save(), save()).d, plain = d => { const o = copy(d); delete o._sv; return o; };

test('an honest save goes through as it is', () => { const r = guard(save(), save()); assert.deepEqual(r.fixed, []); for (const k of ['lv', 'exp', 'gold', 'pot', 'scrW', 'scrA', 'bp', 'bx', 'kills', 'cbl', 'bag', 'eq', 'pets']) assert.deepEqual(r.d[k], save()[k], k); });

test('a value that is no number is put back to what the stored copy has: nothing gained, nothing lost', () => {
  const at = { lv: d => [d, 'lv'], exp: d => [d, 'exp'], gold: d => [d, 'gold'], pot: d => [d, 'pot'], scrW: d => [d, 'scrW'], scrA: d => [d, 'scrA'], bpc: d => [d.bp, 'c'], bps: d => [d.bp, 's'], bx: d => [d, 'bx'], kills: d => [d, 'kills'], cbl: d => [d, 'cbl'],
    'bag en': d => [d.bag[0], 'en'], 'bag en +0': d => [d.bag[2], 'en'], 'worn en': d => [d.eq.wpn, 'en'], 'pile n': d => [d.bag[1], 'n'], 'pet lv': d => [d.pets.wolf, 'lv'], 'pet exp': d => [d.pets.wolf, 'exp'] };
  for (const k in at) for (const v of ODD) { const n = save(), [o, f] = at[k](n); o[f] = v; const r = guard(save(), n); assert.deepEqual(plain(r.d), plain(settled), k + ' ' + String(v)); assert.ok(r.fixed.length, k + ' ' + String(v)); }
  for (const k of ['bag en', 'bag en +0', 'worn en', 'lv', 'exp', 'gold', 'pile n']) { const n = save(), [o, f] = at[k](n); o[f] = null; assert.deepEqual(plain(guard(save(), n).d), plain(settled), k + ' null'); }
  // several at once, and a bag that is none
  let n = save(); n.bag[0].en = '9'; n.bag[2].en = '9'; n.eq.wpn.en = '9'; assert.deepEqual(plain(guard(save(), n).d.bag.map(b => b.en || 0).sort()), plain([0, 0, 2]));
  for (const v of ['x', 5, null, { length: 3 }]) { n = save(); n.bag = v; assert.deepEqual(plain(guard(save(), n).d), plain(settled)); }
  // two swords with a made-up level where there was one: one is left
  n = save(); n.bag.push({ id: 'sw_app', en: '4' }); const r = guard(save(), n); assert.equal([...r.d.bag, r.d.eq.wpn].filter(b => b && b.id === 'sw_app').length, 1);
});

test('one piece of gear is one, whatever number stands on it: it cannot be sold again and again', async () => {
  for (const v of [99, 1e9, '99', 0, -5, 2.5]) { const n = save(); n.bag[0].n = v; n.eq.wpn.n = v; const r = guard(save(), n); assert.equal(r.d.bag[0].n, undefined); assert.equal(r.d.eq.wpn.n, undefined); }
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' }), srv = http.createServer((q, s) => { if (!api.handle(q, s)) { s.writeHead(404); s.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  try { const call = async (m, p, b, tok) => (await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: b ? JSON.stringify(b) : undefined })).json();
    const tok = (await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).tok, { cid } = await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사' }, tok), row = () => JSON.parse(db.char(cid).data);
    const d = row(); d.bag = [{ id: 'sw_dk', en: 0 }]; db.saveChar('hero01', cid, d); const t = copy(d); t.gs = d._sv.gs; t.bag[0].n = 1e9; t.bag[0].en = '9'; t.eq.wpn.en = '9'; t.pot = '9999'; const op = data => call('POST', '/api/op/' + cid, { op: 'sell', a: { c: 'b0', id: 'sw_dk', n: 1, sell: 1 }, data }, tok);
    let r = await op(t); assert.equal(r.r.n, 1); assert.equal(r.g.bag.length, 0); assert.equal(r.g.eq.wpn.en, 0); assert.equal(r.g.pot, 100); assert.equal((await op()).err, 'bad_cell'); assert.equal(row().gold, 300 + E.IT.sw_dk.sv);
  } finally { api.close(); srv.close(); db.close(); }
});

test('what is already stored: a piece with no level said stays as it is, an odd one becomes what the server counted it as, and no piece goes', () => {
  // no en at all (+0): the same before and after, with or without it in the save that comes
  const old = () => { const d = save(); d.bag = [{ id: 'sw_dk' }, { id: 'm_hide' }, { id: 'sw_dk', en: 3 }]; delete d.eq.wpn.en; return d; };
  let r = guard(old(), old()); assert.equal(r.d.bag.length, 3); assert.equal(r.d.bag[2].en, 3); assert.ok(!r.d.bag[0].en); assert.ok(r.d.eq.wpn); assert.ok(!r.fixed.some(f => /^item/.test(f)));
  { const n = old(); n.bag[0].en = 0; n.bag[1].n = 1; r = guard(old(), n); assert.deepEqual(r.fixed, []); assert.equal(r.d.bag.length, 3); }
  // text and the like in the stored copy too
  for (const v of ['3', [3], null, -2, 'x']) { const p = save(); p.bag[0].en = v; p.eq.wpn.en = v; r = guard(p, copy(p)); assert.deepEqual(r.d.bag.map(b => b.id), ['sw_dk', 'm_hide', 'sw_dk'], String(v)); assert.equal(r.d.bag[0].en, 0); assert.equal(r.d.eq.wpn.en, 0); assert.equal(marks(r.d), 1); }
  function marks(d) { return d.bag.filter(b => b.mg === 'm_chain').length; }
  // the clean-up at the start: the same in saves, storehouses and stalls; a proper save is not touched
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1' }); try {
    db.d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
    const mk = (nm, f) => { const d = E.fresh({ srv: 'draen', nm }, 'knight_m'); f(d); return db.createChar('acc1', 'draen', 'knight_m', nm, d, 9).cid; }, get = c => JSON.parse(db.char(c).data);
    const a = mk('갑갑', d => { d.bag = [{ id: 'sw_dk', en: '9' }, { id: 'm_hide', n: '50' }, { id: 'sw_app', en: 2, n: 1 }]; d.pot = '9'; d.gold = 77; }), b = mk('을을', d => { d.bag = [{ id: 'sw_dk' }, { id: 'sw_app', en: 2, n: 1 }, { id: 'm_hide', n: 4 }]; }), was = db.char(b).data;
    db.d.prepare('INSERT INTO guilds (srv, n, n_l, cr, nt, own, t0, wh) VALUES (?, ?, ?, ?, ?, ?, ?, ?)').run('draen', '검', '검', 'x', '', a, 0, JSON.stringify([{ id: 'sw_dk', en: '9', mg: 'm_chain', by: a }]));
    db.d.prepare('INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES (?, ?, ?, ?, ?, ?)').run(a, 'draen', 1, 'x', 'knight_m', JSON.stringify({ lot: 1, sell: [{ u: 1, b: { id: 'sw_dk', en: '9' }, n: 1, p: 5 }], buy: [], got: [] }));
    const out = cleanup(db); assert.equal(out.chars, 1); assert.equal(db.char(b).data, was); const d = get(a); assert.deepEqual(d.bag, [{ id: 'sw_dk', en: 0 }, { id: 'm_hide', n: 1 }, { id: 'sw_app', en: 2, n: 1 }]); assert.equal(d.pot, 0); assert.equal(d.gold, 77);
    assert.deepEqual(JSON.parse(db.d.prepare('SELECT wh FROM guilds').get().wh), [{ id: 'sw_dk', en: 0, mg: 'm_chain', by: a }]); assert.equal(JSON.parse(db.d.prepare('SELECT v FROM stalls').get().v).sell[0].b.en, 0); assert.equal(cleanup(db).chars, 0, 'a second time changes nothing');
  } finally { api.close(); db.close(); }
});

test('the most a hit may take counts only a plain enchant level', () => {
  const cap = en => Live.prototype.capOf.call({}, { ch: 'knight_m', lv: 20, data: JSON.stringify({ eq: { wpn: { id: 'sw_dk', en } }, skl: {} }) }).cap; assert.ok(cap(9) > cap(0)); for (const v of ['9', [9], -1, null]) assert.equal(cap(v), cap(0), String(v)); });
