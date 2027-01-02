'use strict';
// Stage 3/4 economy: saves can only lose value, kills / picks / shop / enchant / craft / cash are judged by the server.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api, OPEN } = require('../src/api'); OPEN.add('ashveil');   // a second realm, as if opened, for the tests that need two
const E = require('../src/econ');
const { seeded } = require('./helpers');

async function boot(cfg) {
  const db = new Db(':memory:'), api = new Api({ cfg: Object.assign({ WORLD_JSON: require('path').join(require('./ground').root(), 'world/world.json') }, cfg), db, ipOf: () => '1.2.3.4' });   /* a small ground of the tests' own */
  api.ops.R = seeded(7);
  const srv = http.createServer((req, res) => { if (!api.handle(req, res)) { res.writeHead(404); res.end(); } });
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, tok) => { const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json().catch(() => null) }; };
  const tok = (await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).j.tok;
  const cid = (await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사', data: { lv: 99, gold: 1e9, bag: [{ id: 'scrW', n: 99 }] } }, tok)).j.cid;
  const get = async () => JSON.parse((await call('GET', '/api/me', null, tok)).j.chars.find(c => c.cid === cid).data);
  const op = (op, a, data) => call('POST', '/api/op/' + cid, { op, a, data }, tok);
  return { db, api, call, tok, cid, get, op, stop: () => { api.close(); srv.close(); db.close(); } };
}

test('a new character starts from the server state, not the one sent', async () => {
  const T = await boot();
  try { const d = await T.get(); assert.equal(d.lv, 1); assert.equal(d.gold, 300); assert.deepEqual(d.bag, [{ id: 'pixie', n: 1 }]); assert.equal(d.eq.wpn.id, 'sw_app'); assert.ok(d.skl.s1);
    assert.equal(E.have(d, 'hp1'), 100); assert.equal(E.have(d, 'ps'), 10); assert.deepEqual(d.bp, { c: 0, h: 0, w: 0, s: 10 });   /* what everyone begins with */
    for (const ch of ['mage_f', 'archer_m', 'druid_m']) { const o = E.fresh({ pot: 5000, bp: { s: 900 } }, ch); assert.equal(E.have(o, 'hp1'), 100, ch); assert.equal(E.have(o, 'ps'), 10, ch); assert.deepEqual(o.bag, ch === 'archer_m' ? [{ id: 'arw', n: E.GD.ARW0 }, { id: 'pixie', n: 1 }] : [{ id: 'pixie', n: 1 }], ch); } }
  finally { T.stop(); }
});

test('PUT: value can go down, never up', async () => {
  const T = await boot();
  try {
    const d = await T.get(); const cheat = Object.assign({}, d, { lv: 50, gold: 999999, pot: 9999, bag: [{ id: 'ar_sage', en: 9 }], skl: Object.assign({ s2: 1 }, d.skl), eq: Object.assign({}, d.eq, { ring1: { id: 'rg_ruby', en: 0 } }) });
    const r = await T.call('PUT', '/api/char/' + T.cid, { data: cheat }, T.tok); assert.equal(r.s, 200); assert.ok(r.j.fix && r.j.g);
    const s = await T.get(); assert.equal(s.lv, 1); assert.equal(s.gold, 300); assert.equal(s.pot, 100); assert.equal(s.bag.length, 0); assert.ok(!s.skl.s2); assert.ok(!s.eq.ring1);
    const down = Object.assign({}, s, { gold: 100, pot: 3 }); delete down.eq.helm;   // spending is fine
    const r2 = await T.call('PUT', '/api/char/' + T.cid, { data: down }, T.tok); assert.ok(!r2.j.fix);
    const s2 = await T.get(); assert.equal(s2.gold, 100); assert.equal(s2.pot, 3); assert.ok(!s2.eq.helm);
  } finally { T.stop(); }
});

test('kills are rolled on the server: EXP, levels, drops, pick-up; places and rates are checked', async () => {
  const T = await boot();
  try {
    let r = await T.op('kill', { k: [{ t: 'w01', x: 500, z: 500 }] }); assert.equal(r.s, 200);
    const k = r.j.r.k[0]; assert.ok(k.exp >= 1, JSON.stringify(k)); assert.equal(r.j.g.exp, k.exp); assert.equal(r.j.g.kills, 1);
    r = await T.op('kill', { k: [{ t: 'w70', x: 0, z: 0 }] }); assert.equal(r.j.r.k[0].no, 'place', 'a Lv70 monster does not live in the starting town');
    r = await T.op('kill', { k: [{ t: 'nope', x: 0, z: 0 }] }); assert.equal(r.j.r.k[0].no, 'type');
    // many kills: levels go up and base skills come with them; gold and items drop as server drop ids
    let drops = []; for (let i = 0; i < 6; i++) { r = await T.op('kill', { k: Array.from({ length: 10 }, () => ({ t: 'boar', x: 500, z: 500 })) }); for (const x of r.j.r.k) drops.push(...(x.drops || [])); }
    assert.ok(r.j.g.lv > 1, 'levelled: ' + r.j.g.lv); assert.ok(drops.length > 0);
    const g0 = r.j.g.gold, gd = drops.filter(x => x.id === 'gold'), it = drops.filter(x => x.id !== 'gold');
    r = await T.op('pick', { d: drops.map(x => x.d) }); assert.equal(r.j.g.gold, g0 + gd.reduce((a, x) => a + x.n, 0));
    r = await T.op('pick', { d: [drops[0].d] }); assert.equal(r.j.r.got[0].no, 'gone', 'a drop is picked once');
    if (it.length) assert.ok(r.j.g.bag.length + Object.keys(r.j.g.eq).length > 0);
    // the kill-rate bucket: a flood of kills stops paying
    let no = 0; for (let i = 0; i < 6; i++) { r = await T.op('kill', { k: Array.from({ length: 40 }, () => ({ t: 'w01', x: 500, z: 500 })) }); no += r.j.r.k.filter(x => x.no === 'rate').length; }
    assert.ok(no > 0, 'rate limited');
  } finally { T.stop(); }
});

test('the old quests are gone: an old screen that still asks for a reward gets nothing, however many kills', async () => {
  const T = await boot();
  try {
    const { GD } = E; assert.equal(GD.QD, undefined); for (const k of ['qi', 'qa', 'qn', 'qv', 'qGoal', 'qDone']) assert.ok(!(k in GD.S0), k);
    let d = await T.get(); for (const k of ['qi', 'qa', 'qn', 'qv', 'qGoal']) assert.equal(d[k], undefined, 'a new character has no ' + k);
    const g0 = d.gold, p0 = d.pot; Object.assign(d, { qi: 2, qa: 1, qn: 99, qv: 4 }); await T.call('PUT', '/api/char/' + T.cid, { data: d }, T.tok);
    let r = await T.op('train', { n: 20 }); assert.equal(r.j.err, 'bad_op');
    for (const qi of [0, 1, 2, 59]) { r = await T.op('quest', { qi }); assert.equal(r.j.err, 'bad_op'); assert.equal(r.j.g.gold, g0); assert.equal(r.j.g.pot, p0); assert.equal(r.j.g.exp, 0); }
    d = await T.get(); for (const k of ['qi', 'qa', 'qn', 'qv']) assert.equal(d[k], undefined, 'a save cannot bring one back either');
  } finally { T.stop(); }
});

test('a device left open: its old save does not take away a skill read from a book since', async () => {
  const T = await boot();
  try {
    const d = JSON.parse(T.db.char(T.cid).data), bk = Object.keys(E.IT).find(k => k.startsWith('bk_knight_') && !d.skl[k.slice(10)]), sk = bk.slice(10); d.bag = [{ id: bk, n: 1 }]; T.db.saveChar('hero01', T.cid, d);
    const old = await T.get(), now = await T.get(); now.bag = []; now.skl[sk] = 1; const put = data => T.call('PUT', '/api/char/' + T.cid, { data }, T.tok);
    await put(now); assert.ok((await T.get()).skl[sk]); const r = await put(old); const s = await T.get(); assert.ok(s.skl[sk]); assert.ok(!s.bag.some(b => b.id === bk)); assert.ok(r.j.g.skl[sk]);   /* and the old device hears of it */
    const cheat = await T.get(); cheat.skl[Object.keys(E.IT).filter(k => k.startsWith('bk_knight_')).map(k => k.slice(10)).find(k => !cheat.skl[k])] = 1; await put(cheat); assert.deepEqual(Object.keys((await T.get()).skl).sort(), Object.keys(s.skl).sort());
  } finally { T.stop(); }
});

test('one character, one page: a copy older than what was played since is not taken', async () => {
  const T = await boot(), A = 'aaaaaaaa', B = 'bbbbbbbb';
  try {
    const put = (data, m) => T.call('PUT', '/api/char/' + T.cid, Object.assign({ data }, m), T.tok), op = (o, a, data, m) => T.call('POST', '/api/op/' + T.cid, Object.assign({ op: o, a, data }, m), T.tok);
    const a = await T.get(); let r = await put(a, { sid: A, from: '' }); assert.equal(r.s, 200); const b = await T.get(); assert.equal(b._sv.sid, A);
    b.qs = ['x']; r = await put(b, { sid: B, from: A }); assert.equal(r.s, 200); assert.deepEqual((await T.get()).qs, ['x']);   /* the second device: its copy came from the first */
    a.qs = ['old']; r = await put(a, { sid: A, from: '' }); assert.equal(r.s, 409); assert.equal(r.j.err, 'else'); r = await op('sell', { c: 'c_hp1', n: 1, sell: 1 }, a, { sid: A, from: '' }); assert.equal(r.s, 409); assert.deepEqual((await T.get()).qs, ['x']); assert.equal((await T.get()).pot, b.pot);
    b.qs = ['y']; r = await put(b, { sid: B, from: A }); assert.equal(r.s, 200); r = await put(b, {}); assert.equal(r.s, 200); assert.equal((await T.get())._sv.sid, B);   /* a page from before the marks is let through and leaves the mark */
    r = await put(await T.get(), { sid: 'cccccccc', from: B }); assert.equal(r.s, 200); r = await put(b, { sid: B, from: A }); assert.equal(r.s, 409);
  } finally { T.stop(); }
});

test('an answer lost on the way: asked again with the same mark, nothing is done twice', async () => {
  const T = await boot();
  try {
    const op = (o, a, m) => T.get().then(data => T.call('POST', '/api/op/' + T.cid, Object.assign(o ? { op: o, a, data } : {}, m), T.tok)), d = await T.get(); d.gold = 0; T.db.saveChar('hero01', T.cid, Object.assign(await T.get(), { gold: 1000, pot: 5 }));
    const a = await op('buy', { id: 'hp1', n: 2 }, { rq: 'page-1' }); assert.equal(a.s, 200); assert.ok(!a.j.err); const b = await op('buy', { id: 'hp1', n: 2 }, { rq: 'page-1' }); assert.equal(b.j.again, 1); assert.deepEqual(b.j.r, a.j.r); assert.equal(b.j.g.pot, 7); assert.equal((await T.get()).pot, 7); assert.equal(b.j.g.gs, a.j.g.gs);
    assert.equal((await op(0, 0, { ask: 'page-1' })).j.again, 1); assert.equal((await op(0, 0, { ask: 'page-2' })).j.none, 1);
    assert.equal((await op('buy', { id: 'hp1', n: 2 }, { rq: 'page-2' })).j.err, 'net'); assert.equal((await T.get()).pot, 7);   /* it came late, after the page was told it never happened */
    await op('buy', { id: 'hp1', n: 2 }, { rq: 'page-3' }); await op('buy', { id: 'hp1', n: 2 }); assert.equal((await T.get()).pot, 11);
  } finally { T.stop(); }
});

test('a kill ticket nobody came for goes after ten minutes', () => {
  const { Tickets } = require('../src/tickets'); let t = 1000; const K = new Tickets(() => t), a = K.add('c1', { t: 'wolf', x: 1, z: 1 }), b = K.add('c1', { t: 'wolf' }); assert.equal(K.take('c1', b).t, 'wolf'); t += 6e5 + 1; assert.equal(K.take('c1', a), null); K.add('c1', { t: 'wolf' }); assert.equal(K.m.size, 1);
});

test('a trade counts what is offered: one piece cannot stand for two', async () => {
  const T = await boot();
  try {
    const t2 = (await T.call('POST', '/api/register', { id: 'hero02', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '상대', data: {} }, t2)).j.cid, op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    const d = JSON.parse(T.db.char(T.cid).data); d.bag = [{ id: 'sw_wind', en: 3 }, { id: 'hm_cap', en: 0 }, { id: 'hm_cap', en: 0 }]; T.db.saveChar('hero01', T.cid, d);
    await T.op('trpost', { m: '' }); await op2('trask', { cid: T.cid }); let r = await T.op('tracc', {}); assert.equal(r.j.r.s.st, 'open');
    r = await T.op('trset', { it: [{ c: 'b0', id: 'sw_wind' }, { c: 'b0', id: 'sw_wind' }], g: 0 }); assert.equal(r.j.err, 'none');
    r = await T.op('trset', { it: [{ c: 'b1', id: 'hm_cap' }, { c: 'b2', id: 'hm_cap' }], g: 0 }); assert.ok(!r.j.err, JSON.stringify(r.j));   /* two of a kind that are there are two */
    await T.op('trlock', { on: 1 }); await op2('trlock', { on: 1 }); await T.op('trok', {}); r = await op2('trok', {}); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.bag.filter(b => b.id === 'hm_cap').length, 2); assert.deepEqual((await T.get()).bag.map(b => b.id), ['sw_wind']);
  } finally { T.stop(); }
});

test('shop, sell, enchant, craft, bag', async () => {
  const T = await boot();
  try {
    let r = await T.op('buy', { id: 'ar_sage', n: 1 }); assert.equal(r.j.err, 'not_sold');
    r = await T.op('buy', { id: 'hp1', n: 5 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 105); assert.equal(r.j.g.gold, 300 - 5 * E.IT.hp1.pr);
    assert.deepEqual(['scrW', 'scrA'].map(k => [E.IT[k].pr, E.IT[k].sv, E.SHOP_USE.includes(k)]), [[100000, 2000, true], [50000, 800, true]]);   // enchant scrolls: what the shop asks and what it gives back
    r = await T.op('buy', { id: 'scrW', n: 1 }); assert.equal(r.j.err, 'gold'); { const d = await T.get(), g = d.gold; d.gold = 160000; T.db.saveChar('hero01', T.cid, d); r = await T.op('buy', { id: 'scrW', n: 1 }); assert.equal(r.j.g.gold, 60000); assert.equal(r.j.g.scrW, 1); r = await T.op('buy', { id: 'scrA', n: 1 }); assert.equal(r.j.g.gold, 10000); assert.equal(r.j.g.scrA, 1); r = await T.op('buy', { id: 'scrA', n: 1 }); assert.equal(r.j.err, 'gold'); const e = await T.get(); e.gold = g; T.db.saveChar('hero01', T.cid, e); }
    r = await T.op('buy', { id: 'hp3', n: 99 }); assert.equal(r.j.err, 'gold');
    r = await T.op('sell', { c: 'c_hp1', n: 2, sell: 1 }); assert.equal(r.j.g.pot, 103); assert.equal(r.j.r.gold, 2 * E.IT.hp1.sv);
    // enchant: give scrolls through the db (as if bought), then enchant the weapon up to its safe level
    const d = await T.get(); d.scrW = 3; d._sv.gs = d._sv.gs || 0; T.db.saveChar('hero01', T.cid, d);
    const safe = E.IT[d.eq.wpn.id].safe; r = await T.op('enchant', { slot: 'wpn' });
    if (safe > 0) { assert.equal(r.j.r.ok, 1); assert.equal(r.j.g.eq.wpn.en, 1); } assert.equal(r.j.g.scrW, 2);
    r = await T.op('enchant', { slot: 'ring1' }); assert.equal(r.j.err, 'bad_slot');
    r = await T.op('craft', { i: 0 }); assert.equal(r.j.err, 'mats');
    r = await T.op('craft', { i: 11 }); assert.equal(r.j.err, 'bad_recipe');   // 고급 마력석: the recipe is gone, its number stays
    { const d2 = await T.get(); d2.gold = 100000; d2.bag.push({ id: 'i_iron', n: 8 }, { id: 'm_tool', n: 4 }, { id: 'm_fang', n: 10 }); T.db.saveChar('hero01', T.cid, d2);
      const i = E.RCP.findIndex(x => x[2] === 'ar_chain'); assert.equal(i, 68); r = await T.op('craft', { i }); assert.equal(r.j.r.id, 'ar_chain'); assert.equal(r.j.r.fee, 16000);
      const d3 = await T.get(); assert.equal(d3.gold, 84000); assert.ok(d3.bag.some(b => b.id === 'ar_chain')); assert.ok(!d3.bag.some(b => b.id === 'i_iron' || b.id === 'm_tool' || b.id === 'm_fang')); }
    r = await T.op('bagx', {}); assert.equal(r.j.err, 'gold');
    r = await T.op('nope', {}); assert.equal(r.j.err, 'bad_op');
  } finally { T.stop(); }
});

test('cash: charge (test payments) and the cash shop; cash cannot be written by a save', async () => {
  const T = await boot();
  try {
    let r = await T.op('cbuy', { id: 'bag' }); assert.equal(r.j.err, 'cash');
    r = await T.op('cpay', { i: 1 }); assert.ok(!r.j.err); const c1 = r.j.g.gem; assert.ok(c1 > 5900);
    r = await T.op('cbuy', { id: 'bag' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.bx, 1); assert.equal(r.j.g.gem, c1 - E.CSP.bag.pr);
    r = await T.op('cbuy', { id: 't1' }); assert.equal(r.j.g.ttl, 't1'); r = await T.op('cbuy', { id: 't1' }); assert.equal(r.j.err, 'limit');
    const d = await T.get(); d.gem = 1e9; d.bx = 5; await T.call('PUT', '/api/char/' + T.cid, { data: d }, T.tok);
    const s = await T.get(); assert.equal(s.gem, c1 - E.CSP.bag.pr - E.CSP.t1.pr); assert.equal(s.bx, 1);
    const T2 = await boot({ CASH_TEST: '0' }); try { assert.equal((await T2.op('cpay', { i: 0 })).j.err, 'no_payments'); } finally { T2.stop(); }
  } finally { T.stop(); }
});

test('a save older than the last op keeps the stored guarded fields', async () => {
  const T = await boot();
  try {
    const old = await T.get();   // gs 0
    await T.op('buy', { id: 'hp1', n: 2 });
    old.gold = 0; old.pot = 0;   // e.g. spent before the op landed: the stale copy does not win
    const r = await T.call('PUT', '/api/char/' + T.cid, { data: old }, T.tok); assert.ok(r.j.g);
    const s = await T.get(); assert.equal(s.pot, 102); assert.equal(s.gold, 300 - 2 * E.IT.hp1.pr);
  } finally { T.stop(); }
});

test('reading a skill book in the save learns it; a buff scroll gives its time', () => {
  const prev = E.fresh({ ch: 'knight_m' }, 'knight_m'); prev.lv = 20; prev._sv = { gs: 0 };
  const s = E.GD.SKD.knight.find(x => x.bk && E.IT[x.bk] && x.src !== 'base' && !x.job); prev.bag = [{ id: s.bk, n: 1 }, { id: 'c_exp', n: 2 }];
  const next = JSON.parse(JSON.stringify(prev)); next.bag = []; next.skl[s.id] = 1; next.bss = { c_exp: 7200 };
  E.guard(prev, next, 0); assert.ok(next.skl[s.id]); assert.equal(next.bss.c_exp, 7200);
  const cheat = JSON.parse(JSON.stringify(prev)); cheat.skl[s.id] = 1; cheat.bss = { c_exp: 7200 };
  E.guard(prev, cheat, 0); assert.ok(!cheat.skl[s.id]); assert.ok(!cheat.bss.c_exp);
});

test('다이아 거래소: 다이아 for 루엔 between players - lots, the 5% fee, the daily cap, new accounts wait; the item market is closed', async () => {
  const T = await boot();
  try {
    const d = T.db.d, old = id => d.prepare('UPDATE accounts SET created = ?, cash = ? WHERE id = ?').run(Date.now() - 8 * 864e5, 5000, id);
    let r = await T.op('mkls', {}); assert.equal(r.j.err, 'bad_op'); r = await T.op('mklist', { c: 'c_hp1', n: 1, p: 9 }); assert.equal(r.j.err, 'bad_op');
    d.prepare('UPDATE accounts SET cash = 5000 WHERE id = ?').run('hero01');
    r = await T.op('dxsell', { n: 1000, p: 300 }); assert.equal(r.j.err, 'dx_new'); assert.ok(r.j.wait > 6 * 864e5);   // a new account waits 7 days
    old('hero01'); r = await T.op('dxsell', { n: 150, p: 300 }); assert.equal(r.j.err, 'bad_n'); r = await T.op('dxsell', { n: 100000, p: 300 }); assert.equal(r.j.err, 'bad_n');
    r = await T.op('dxsell', { n: 1000, p: 300 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gem, 5000 - 1050); const u = r.j.r.u;   // 1000 and the 5% fee are held
    r = await T.op('dxbuy', { u, n: 100 }); assert.equal(r.j.err, 'own');
    const t2 = (await T.call('POST', '/api/register', { id: 'buyer1', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'mage_m', nm: '손님', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2); d.prepare("UPDATE chars SET data = json_set(data, '$.gold', 5000) WHERE cid = ?").run(c2);
    r = await op2('dxls', {}); assert.equal(r.j.r.L.length, 1); assert.equal(r.j.r.L[0].n, 1000); assert.ok(r.j.r.wait > 0);
    r = await op2('dxbuy', { u, n: 300 }); assert.equal(r.j.err, 'dx_new'); old('buyer1'); d.prepare('UPDATE accounts SET cash = 0 WHERE id = ?').run('buyer1');
    r = await op2('dxbuy', { u, n: 250 }); assert.equal(r.j.err, 'bad_n'); r = await op2('dxbuy', { u, n: 5000 }); assert.equal(r.j.err, 'gone');
    r = await op2('dxbuy', { u, n: 300 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 5000 - 900); assert.equal(r.j.g.gem, 300);   // the buyer gets all 300
    r = await T.op('dxls', {}); assert.equal(r.j.r.mine[0].n, 700); assert.equal(r.j.r.mine[0].g, 900); assert.equal(r.j.r.used, 1000);
    const g0 = r.j.g.gold; r = await T.op('dxcol', {}); assert.equal(r.j.g.gold, g0 + 900);
    r = await T.op('dxcan', { u }); assert.equal(r.j.r.back, 735); assert.equal(r.j.g.gem, 5000 - 1050 + 735);   // 700 unsold and their fee come back: 300 sold cost the seller 315
    r = await op2('dxbuy', { u, n: 100 }); assert.equal(r.j.err, 'gone');
    // the daily cap counts what an account sells and buys
    d.prepare('UPDATE accounts SET cash = 99999 WHERE id = ?').run('hero01'); r = await T.op('dxsell', { n: 19000, p: 1 }); assert.ok(!r.j.err, JSON.stringify(r.j)); r = await T.op('dxsell', { n: 100, p: 1 }); assert.equal(r.j.err, 'dx_day');
    // other realms do not see it
    const c3 = (await T.call('POST', '/api/char', { srv: 'ashveil', ch: 'mage_m', nm: '손님', data: {} }, t2)).j.cid; r = await T.call('POST', '/api/op/' + c3, { op: 'dxls', a: {} }, t2); assert.equal(r.j.r.L.length, 0);
  } finally { T.stop(); }
});

test('혈맹: shared guild — create, join, attendance, donate, warehouse, shop, hunting EXP, leave', async () => {
  const T = await boot();
  try {
    let r = await T.op('gmake', { n: '새벽', cr: 'cr_sun' }); assert.equal(r.j.err, 'lv');
    const d = await T.get(); d._sv.gs = d._sv.gs || 0; d.lv = 25; d.gold = 300000; T.db.saveChar('hero01', T.cid, d);   // as if grown
    r = await T.op('gmake', { n: '새벽', cr: 'cr_sun' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.gd.own, 1); assert.equal(r.j.g.gold, 250000);
    const t2 = (await T.call('POST', '/api/register', { id: 'member1', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'archer_f', nm: '궁수', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    r = await op2('gls', {}); assert.equal(r.j.r.L.length, 1); assert.equal(r.j.r.L[0].n, '새벽');
    // joining is asking: nothing until the lord says yes; only the lord may say it; the lord sees who asked
    const gid = r.j.r.L[0].gid; r = await op2('gjoin', { gid }); assert.ok(!r.j.err); assert.equal(r.j.r.gd, null); assert.equal(r.j.r.ap, gid); assert.equal((await op2('gme', {})).j.r.gd, null); assert.equal((await op2('gget', { i: 0 })).j.err, 'no_guild');
    assert.equal((await op2('gapp', { n: '궁수', ok: 1 })).j.err, 'no_guild'); r = await T.op('gme', {}); assert.deepEqual(r.j.r.gd.app.map(o => o.n), ['궁수']);
    r = await T.op('gapp', { n: '궁수', ok: 0 }); assert.equal(r.j.r.gd.app.length, 0); assert.equal((await op2('gme', {})).j.r.gd, null); await op2('gjoin', { gid });
    r = await T.op('gapp', { n: '궁수', ok: 1 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.gd.mem.length, 1); assert.equal((await T.op('gapp', { n: '궁수', ok: 1 })).j.err, 'gone');
    r = await op2('gme', {}); assert.equal(r.j.r.gd.mem.length, 1); assert.equal(r.j.r.gd.mem[0].n, '용사'); assert.equal(r.j.r.gd.app.length, 0);
    r = await op2('gday', {}); assert.equal(r.j.r.gd.pt, 50); r = await op2('gday', {}); assert.equal(r.j.err, 'done');
    r = await T.op('gdon', { v: 100000 }); assert.equal(r.j.r.gd.pt, 1000); assert.equal(r.j.r.gd.lv, 1); assert.equal(r.j.r.gd.ex, 10500);
    // the bag cell pointed at goes in, not the first one, nor any when the item named is not there
    { const m = JSON.parse(T.db.char(c2).data); m.bag = [{ id: 'sw_orc', en: 0 }, { id: 'tp_home', n: 3 }, { id: 'sw_orc', en: 7 }]; T.db.saveChar('member1', c2, m);
      assert.equal((await op2('gput', { c: 'b1', id: 'sw_orc' })).j.err, 'bad_cell'); r = await op2('gput', { c: 'b2', id: 'sw_orc' }); assert.equal(r.j.r.gd.wh[0].en, 7); assert.deepEqual(r.j.g.bag, [{ id: 'sw_orc', en: 0 }, { id: 'tp_home', n: 3 }]);
      r = await op2('gget', { i: 0, id: 'sw_orc' }); assert.ok(!r.j.err, JSON.stringify(r.j)); }
    // warehouse: the member deposits 100 potions, the lord takes them
    r = await op2('gput', { c: 'c_hp1' }); assert.equal(r.j.g.pot, 0); assert.equal(r.j.r.gd.wh[0].n, 100);
    assert.equal(r.j.r.gd.wh[0].mine, 1); assert.ok(!('by' in r.j.r.gd.wh[0]));
    r = await T.op('gget', { i: 0, id: 'hp1' }); assert.equal(r.j.g.pot, 200); assert.equal(r.j.r.gd.wh.length, 0);
    // a member takes out only what they put in: the lord's pile stays, and a pile is kept for each who put it there
    r = await T.op('gput', { c: 'c_hp1' }); assert.equal(r.j.r.gd.wh[0].n, 200); r = await op2('gget', { i: 0, id: 'hp1' }); assert.equal(r.j.err, 'wh_own'); assert.equal((await T.op('gme', {})).j.r.gd.wh[0].n, 200);
    r = await T.op('gget', { i: 0, id: 'hp1' }); assert.equal(r.j.g.pot, 200);
    r = await T.op('gbuy', { i: 0 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.gd.pt, 1000 - 60);
    r = await T.op('gnt', { t: '모두 환영' }); assert.equal(r.j.r.gd.nt, '모두 환영'); r = await op2('gnt', { t: 'x' }); assert.equal(r.j.err, 'lord');
    // hunting: kills feed the guild
    const ex0 = (await op2('gme', {})).j.r.gd.ex; await op2('kill', { k: [{ t: 'w01', x: 500, z: 500 }, { t: 'w01', x: 500, z: 500 }] }); assert.ok((await op2('gme', {})).j.r.gd.ex > ex0);
    // the member leaves with their own deposits; the lord leaving dissolves it
    await op2('gput', { c: 'c_hp1' }).catch(() => {}); r = await op2('gleave', {}); assert.equal(r.j.r.gd, null);
    // leaving and coming back: a day's wait before asking again, and no second attendance that day
    r = await op2('gjoin', { gid }); assert.equal(r.j.err, 'g_wait'); const d2 = JSON.parse(T.db.char(c2).data); assert.ok(d2._sv.gout > 0 && d2._sv.gday > 0); d2._sv.gout = 1; T.db.saveChar('member1', c2, d2);
    r = await op2('gjoin', { gid }); assert.ok(!r.j.err, JSON.stringify(r.j)); await T.op('gapp', { n: '궁수', ok: 1 }); r = await op2('gday', {}); assert.equal(r.j.err, 'done'); assert.equal((await op2('gme', {})).j.r.gd.pt, 0);
    r = await T.op('gleave', {}); assert.equal(r.j.r.gone, 1); r = await op2('gls', {}); assert.equal(r.j.r.L.length, 0);
  } finally { T.stop(); }
});

test('stands for one in the market: the same list as the operation gives, "same" while nothing changed, and new after any change, whoever made it', async () => {
  const T = await boot();
  try {
    const { stall, db } = T.api, put = (cid, srv, lot, exp, n) => stall.q.add.run(cid, srv, lot, cid, 'mage_f', JSON.stringify({ lot, tier: 's', exp, t: 1, nm: '상점', sell: [{ u: 1, b: { id: 'hp1' }, n, p: 5 }], buy: [], got: [], g: 0, h: [], un: 1 }));
    let t = Date.now(); stall.now = () => t; put('s1', 'draen', 1, t + 9e6, 3); put('s2', 'draen', 2, t + 5000, 4); put('s3', 'ashveil', 2, t + 9e6, 4); put(T.cid, 'draen', 5, t + 9e6, 6);
    const ask = async v => { const r = await T.call('GET', '/api/stands/' + T.cid + (v ? '?v=' + v : ''), null, T.tok); assert.equal(r.s, 200); return r.j.r; };
    const agree = async o => { const e = (await T.op('vdls', {})).j.r; assert.deepEqual(o.L, e.L); assert.deepEqual(o.vd, e.vd); };
    let o = await ask(); assert.deepEqual(o.L.map(x => x.lot), [1, 2]); assert.equal(o.vd.lot, 5); await agree(o); assert.deepEqual(await ask(o.v), { same: 1 });
    const change = async f => { const v = o.v; await f(); o = await ask(v); assert.ok(!o.same, 'a change is seen'); await agree(o); assert.deepEqual(await ask(o.v), { same: 1 }); };
    await change(() => { const v = stall.load(stall.q.me.get('s1')); v.sell[0].n = 1; stall.store(v); }); assert.equal(o.L[0].sell[0].n, 1);
    await change(() => put('s4', 'draen', 7, t + 9e6, 2)); await change(() => db.d.exec("DELETE FROM stalls WHERE cid = 's4'")); await change(() => T.op('vdnm', { t: '새 이름' })); assert.equal(o.vd.nm, '새 이름');
    await change(() => { t += 6000; }); assert.deepEqual(o.L.map(x => x.open), [1, 0], 'one whose time ran out shows closed');
    assert.throws(() => db.tx(() => { db.d.exec("DELETE FROM stalls WHERE cid = 's1'"); throw new Error('no'); })); await agree(Object.assign(await ask()));
    assert.equal((await T.call('GET', '/api/stands/' + T.cid, null, 'x')).s, 401); assert.equal((await T.call('GET', '/api/stands/zzzzzzzz', null, T.tok)).s, 404);
  } finally { T.stop(); }
});

test('좌판: a real stand per realm — set up, lay out, buy from it, sell into it, collect, take down', async () => {
  const T = await boot();
  try {
    let r = await T.op('vdinst', { lot: 3, id: 'c_vend_s' }); assert.equal(r.j.err, 'none');
    const d = await T.get(); d.bag.push({ id: 'c_vend_s', n: 1 }, { id: 'c_vend', n: 1 }); d.gold = 10000; T.db.saveChar('hero01', T.cid, d);   // as if bought in the cash shop
    r = await T.op('vdinst', { lot: 3, id: 'c_vend_s' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.vd.lot, 3); assert.equal(r.j.r.vd.tier, 's');
    assert.ok(!r.j.g.bag.some(b => b.id === 'c_vend_s'));
    r = await T.op('vdreg', { c: 'c_hp1', n: 6, p: 30 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 94); assert.equal(r.j.r.vd.sell[0].n, 6);
    r = await T.op('vdbreg', { id: 'hp1', n: 5, p: 12 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 10000 - 60);
    // a second player on the realm sees it, buys 2, sells it 3 potions
    const t2 = (await T.call('POST', '/api/register', { id: 'shopper', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'mage_f', nm: '손님', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    r = await op2('vdls', {}); assert.equal(r.j.r.L.length, 1); const st = r.j.r.L[0]; assert.equal(st.lot, 3); assert.equal(st.nm, '용사'); assert.equal(st.open, 1); assert.equal(st.buy[0].n, 5); assert.equal(r.j.r.vd, null);
    r = await op2('vdinst', { lot: 3, id: 'c_vend' }); assert.equal(r.j.err, 'none');
    r = await op2('vdbuy', { lot: 3, u: st.sell[0].u, q: 2 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 300 - 60); assert.equal(r.j.g.pot, 102);
    r = await op2('vdss', { lot: 3, id: 'hp1', n: 3 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 99); assert.equal(r.j.g.gold, 240 + 36); assert.equal(r.j.r.st.buy[0].n, 2);
    r = await op2('vdbuy', { lot: 3, u: st.sell[0].u, q: 99 }); assert.equal(r.j.g.pot, 103); assert.equal(r.j.r.st.sell.length, 0);   // only 4 were left
    r = await T.op('vdbuy', { lot: 3, u: 1 }); assert.equal(r.j.err, 'own');
    // the owner: sales and bought goods wait on the stand
    r = await T.op('vdls', {}); const v = r.j.r.vd; assert.equal(v.g, 180); assert.equal(v.got[0].n, 3); assert.equal(v.h.length, 3); assert.equal(v.sell.length, 0);
    const g0 = r.j.g.gold; r = await T.op('vdcol', {}); assert.equal(r.j.g.gold, g0 + 180);
    r = await T.op('vdtake', {}); assert.equal(r.j.g.pot, 97); assert.equal(r.j.r.vd.got.length, 0);
    r = await T.op('vdnm', { t: '새벽<상회>' }); assert.equal(r.j.r.vd.nm, '새벽상회');
    r = await T.op('vdinst', { id: 'c_vend' }); assert.equal(r.j.r.vd.tier, 'm'); assert.ok(r.j.r.vd.exp > Date.now() + 36 * 864e5);   // a second permit extends it
    // a closed stand cannot be traded with
    const row = T.db.d.prepare('SELECT v FROM stalls WHERE cid = ?').get(T.cid), vv = JSON.parse(row.v); vv.exp = Date.now() - 1; T.db.d.prepare('UPDATE stalls SET v = ? WHERE cid = ?').run(JSON.stringify(vv), T.cid);
    r = await op2('vdss', { lot: 3, id: 'hp1' }); assert.equal(r.j.err, 'closed');
    // taking it down returns the held gold for the order left (2 × 12)
    const g1 = (await T.op('vdls', {})).j.g.gold; r = await T.op('vdrm', {}); assert.ok(!r.j.err); assert.equal(r.j.g.gold, g1 + 24); r = await op2('vdls', {}); assert.equal(r.j.r.L.length, 0);
    // lots: one stand per lot, inside the market's lots, near the lot when the position is known
    assert.equal(T.api.stall.near([0, 0], 3), false); const L = T.api.stall.mkt.lots[3]; assert.equal(T.api.stall.near([L[0] + 2, L[1] + 3], 3), true);
  } finally { T.stop(); }
});

test('1:1 교환: request board, ask/accept, offers, lock, both press 교환 → one swap; a changed offer unlocks', async () => {
  const T = await boot();
  try {
    const d = await T.get(); d.gold = 5000; d.bag.push({ id: 'sw_orc', en: 3 }); T.db.saveChar('hero01', T.cid, d);
    const t2 = (await T.call('POST', '/api/register', { id: 'trader', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'archer_f', nm: '궁수', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    let r = await op2('trpost', { m: '물약 삽니다<b>' }); assert.equal(r.j.r.mine.m, '물약 삽니다b');
    r = await T.op('trls', {}); assert.equal(r.j.r.L.length, 1); assert.equal(r.j.r.L[0].nm, '궁수'); const who = r.j.r.L[0].cid;
    r = await T.op('trask', { cid: who }); assert.equal(r.j.r.s.st, 'ask'); assert.equal(r.j.r.s.asker, 1);
    r = await op2('trls', {}); assert.equal(r.j.r.s.st, 'ask'); assert.equal(r.j.r.s.you.nm, '용사');
    r = await op2('tracc', {}); assert.equal(r.j.r.s.st, 'open');
    const i = (await T.get()).bag.findIndex(b => b.id === 'sw_orc');
    r = await T.op('trset', { it: [{ c: 'b' + i, id: 'sw_orc' }, { c: 'c_hp1', n: 4 }], g: 1000 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.s.me.it.length, 2);
    r = await T.op('trset', { it: [{ c: 'c_hp1', n: 101 }], g: 0 }); assert.equal(r.j.err, 'none');   // more than I have
    for (const v of [0, -5, '', null, 1.5, '3', undefined]) { r = await T.op('trset', { it: [{ c: 'c_hp1', n: v }], g: 0 }); assert.equal(r.j.err, 'num', 'how many: ' + v); r = await T.op('trset', { it: [], g: v === 0 ? -1 : v }); assert.equal(r.j.err, 'num', 'money: ' + v); }   /* numbers that are none */
    r = await op2('trset', { it: [{ c: 'c_hp1', n: 2 }], g: 0 }); assert.ok(!r.j.err); assert.equal(r.j.r.s.you.it[0].b.id, 'sw_orc'); assert.equal(r.j.r.s.you.g, 1000);
    r = await T.op('trok', {}); assert.equal(r.j.err, 'not_locked');
    await T.op('trlock', { on: 1 }); await op2('trlock', { on: 1 }); r = await T.op('trok', {}); assert.equal(r.j.r.s.me.ok, 1);
    r = await op2('trset', { it: [{ c: 'c_hp1', n: 3 }], g: 0 }); assert.equal(r.j.r.s.me.lk, 0); assert.equal(r.j.r.s.you.lk, 0); assert.equal(r.j.r.s.you.ok, 0);   // a change unlocks both
    await T.op('trlock', { on: 1 }); await op2('trlock', { on: 1 }); await T.op('trok', {});
    r = await op2('trok', {}); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.ok(r.j.r.done); assert.equal(r.j.r.s, null);
    assert.equal(r.j.g.gold, 300 + 1000); assert.equal(r.j.g.pot, 100 - 3 + 4); assert.ok(r.j.g.bag.some(b => b.id === 'sw_orc' && b.en === 3));
    const a = await T.get(); assert.equal(a.gold, 4000); assert.equal(a.pot, 100 - 4 + 3); assert.ok(!a.bag.some(b => b.id === 'sw_orc'));
    r = await T.op('trls', {}); assert.equal(r.j.r.note.done, 1); assert.equal(r.j.r.s, null);
    // the other side's next save, older than the swap, cannot undo it
    const old = Object.assign({}, a, { gold: 3000, gs: 0 }); r = await T.call('PUT', '/api/char/' + T.cid, { data: old }, T.tok); assert.equal((await T.get()).gold, 4000);
    // declining a request
    await op2('trpost', { m: '' }); r = await T.op('trask', { cid: who }); r = await op2('trno', {}); r = await T.op('trls', {}); assert.equal(r.j.r.note, '상대가 교환을 거절했습니다'); assert.equal(r.j.r.s, null);
  } finally { T.stop(); }
});

// ---- 드랍 개편: 우두머리 전용 표, 주간 몫, 루엔 레벨 배수
const { Weekly } = require('../src/weekly');
const HERO = lv => ({ ch: 'knight_m', lv });
const has = (LT, id) => LT.some(l => l[0] === id);

test('a boss gives its fixed reward every time and a luxury piece about once in 14', () => {
  const R = seeded(11), N = 100000; let lux = 0, book = 0;
  for (let i = 0; i < N; i++) { const [LT] = E.loot({ type: 'boss_kobold' }, HERO(25), 1, R);
    if (i < 100) { assert.equal(LT.find(l => l[0] === 'scrA')[1], 1); assert.equal(LT.find(l => l[0] === 'scrW')[1], 1); const ms = LT.find(l => l[0] === 'm_mstone'); assert.ok(ms && ms[1] >= 2 && ms[1] <= 3); }
    if (has(LT, 'gl_smith')) lux++; if (has(LT, 'bk_knight_k_berserk')) book++; }
  assert.ok(Math.abs(lux / N - 1 / 14) < 0.1 / 14, 'luxury ' + lux / N); assert.ok(Math.abs(book / N - 1 / 15) < 0.1 / 15, 'book (a rare grade book from a boss: about once in 15) ' + book / N);
  assert.ok(!E.GD.BOSSDROP.boss_kobold.some(r => r[0] === 'bk_mage_m_shower') && !E.GD.DROP.w70[2].some(r => r[0] === 'bk_archer_a_reaper'), 'a book sold in the shop is in no drop table');
});

test('big monsters no longer roll the extra gear and scroll lines; plain gear drops at the table chance', () => {
  const R = seeded(12), N = 200000; let scr = 0, helm = 0, scale = 0, other = 0;
  for (let i = 0; i < N; i++) { const [LT] = E.loot({ type: 'h_lizard' }, HERO(5), 1, R); for (const l of LT) { if (l[0] === 'scrA' || l[0] === 'scrW') scr++; else if (l[0] === 'hm_iron') helm++; else if (l[0] === 'ar_scale') scale++; else if (E.IT[l[0]].gear && l[0] !== 'bt_dog') other++; } }
  assert.equal(other, 0); assert.ok(Math.abs(scr / N - 1 / 3000) < 0.3 / 3000, 'scrolls ' + scr); assert.ok(Math.abs(helm / N - 1 / 300) < 0.15 / 300, 'helm ' + helm / N); assert.ok(Math.abs(scale / N - 1 / 300) < 0.15 / 300, 'scale ' + scale / N); assert.ok(!E.GD.DROP.h_spider[2].some(r => E.IT[r[0]] && E.IT[r[0]].gear), 'a beast wears nothing');
});

test('materials: 5% for the common-gear ones, 4% for the rest, one at a time', () => {
  const R = seeded(13), N = 10000; let iron = 0, ash = 0;
  for (let i = 0; i < N; i++) { const [LT] = E.loot({ type: 'w18' }, HERO(18), 1, R); for (const l of LT) { if (l[0] === 'm_iron') { iron++; assert.equal(l[1], 1); } if (l[0] === 'm_ash') { ash++; assert.equal(l[1], 1); } } }
  assert.ok(Math.abs(iron - 500) < 75, 'iron ' + iron); assert.ok(Math.abs(ash - 400) < 70, 'ash ' + ash);
});

test('weekly share: chance = target / last week kills, first week uses the table value', () => {
  let t = Date.UTC(2026, 11, 21, 3); const W = new Weekly({ now: () => t }), T = E.MT.w30, line = E.GD.DROP.w30[2].find(r => r[0] === 'bw_bone');
  assert.equal(line[5], 'L'); assert.equal(W.p('s', line, T, t), line[1]);                       // no history: the table's first-week value
  for (let i = 0; i < 300000; i++) W.count('s', T, 30, t);
  assert.equal(W.p('s', line, T, t), line[1]);                                                    // this week's kills do not count yet
  t += 7 * 86400e3; assert.ok(Math.abs(W.p('s', line, T, t) - 1 / 300000) < 1e-12);               // next week: 1 piece / 300,000 kills
  // the control room's multiplier moves the weekly target with it: x2 = 2 pieces a week, x0.5 = half a piece
  assert.ok(Math.abs(W.p('s', line, T, t, 2) - 2 / 300000) < 1e-12); assert.ok(Math.abs(W.p('s', line, T, t, 0.5) - 0.5 / 300000) < 1e-12);
  W.got('s', line, T, t); assert.ok(Math.abs(W.p('s', line, T, t) - 0.5 / 300000) < 1e-12);       // already out this week: half
  assert.ok(Math.abs(W.p('s', line, T, t, 2) - 2 / 300000) < 1e-12);                              // with x2 the target is 2: one out is not yet the target
  W.got('s', line, T, t); assert.ok(Math.abs(W.p('s', line, T, t, 2) - 1 / 300000) < 1e-12); assert.ok(Math.abs(W.p('s', line, T, t) - 0.5 / 300000) < 1e-12);
  assert.equal(W.p('other', line, T, t), line[1]);                                                // another server keeps its own count
  const bl = ['bk_mage_s3', 1 / 60000, 0, 0, 1, 'B'], T28 = E.MT.w34; t -= 7 * 86400e3; for (let i = 0; i < 300000; i++) W.count('s', T28, 34, t); t += 7 * 86400e3;
  assert.ok(Math.abs(W.p('s', bl, T28, t) - 2 / 300000) < 1e-12);                                 // books: 2 a week
});

test('enchant scrolls: each monster at its own rate; once last week comes to more than the share of a week all of them are thinned alike, and never does one come more often', () => {
  let t = Date.UTC(2026, 11, 20, 14, 59); const W = new Weekly({ now: () => t }), M = E.MT, { OWN } = E;                // Sunday 23:59 KST
  const w0 = W.week(t); assert.equal(W.week(t + 60e3), w0 + 1); assert.equal(W.week(t + 60e3 + 7 * 86400e3 - 1), w0 + 1);
  const l = (k, q) => E.GD.DROP[k][2].find(r => r[5] === (q || 'Z')), near = (a, b) => assert.ok(Math.abs(a / b - 1) < 1e-9, a + ' ' + b), kill = (k, n, lv) => W.add(W.week(t), 's', 'z:' + M[k].tid, n);
  for (let i = 0; i < 500; i++) { W.count('s', M.h_golem, 25, t); W.count('s', M.h_golem, 35, t); }                // 35: far below the hunter's level, not counted
  assert.equal(W.get(w0, 's', 'z:h_golem'), 500); t += 60e3; for (const k of ['h_golem', 'w24', 'h_lizard']) assert.equal(W.p('s', l(k), M[k], t), l(k)[1], k + ': a quiet week leaves it as it is written');
  kill('h_golem', 80000); kill('w24', 600000); t += 7 * 86400e3;                                                     // 200 + 60 by their rates: twice the 130 of a week
  for (const k of ['h_golem', 'w24', 'h_lizard', 'w50']) near(W.p('s', l(k), M[k], t), l(k)[1] / 2); near(W.p('s', l('w24', 'D'), M.w24, t), l('w24', 'D')[1]);   // 30 weapon scrolls are under their 60
  near(W.p('s', l('h_golem'), M.h_golem, t, 2), l('h_golem')[1]); assert.equal(W.p('other', l('h_golem'), M.h_golem, t), l('h_golem')[1]);   // the control room's multiplier moves the share with it
  for (let i = 0; i < 129; i++) W.got('s', l('h_golem'), M.h_golem, t); near(W.p('s', l('w24'), M.w24, t), l('w24')[1] / 2); W.got('s', l('w24'), M.w24, t); near(W.p('s', l('w24'), M.w24, t), l('w24')[1] / 4);   // the share of the week is out: half for the rest of it
  try { OWN.set('h_golem', { L: [], X: [], M: new Map([['scrA', 300]]) }); W.m.delete(W.week(t) + '|s|g:Z'); assert.equal(W.p('s', l('w24'), M.w24, t), l('w24')[1], 'a line the owner set stands outside the share'); } finally { OWN.delete('h_golem'); }
});

test('what fell this week by bands of levels is read as one', () => { const { Db } = require('../src/db'), db = new Db(':memory:'), t = Date.UTC(2027, 0, 1); new Weekly({ db, now: () => t }); const w = new Weekly({ now: () => t }).week(t), ins = db.d.prepare('INSERT INTO weekly (wk, srv, k, n) VALUES (?, ?, ?, ?)'); ins.run(w, 's', 'g:Z1', 3); ins.run(w, 's', 'g:Z2', 4); ins.run(w, 's', 'g:D2', 5); ins.run(w, 's', 'g:Zx', 1);
  for (let i = 0; i < 2; i++) { const W = new Weekly({ db, now: () => t }); assert.deepEqual([W.get(w, 's', 'g:Z'), W.get(w, 's', 'g:D'), W.get(w, 's', 'g:Z1')], [7, 5, 0]); } db.close(); });

test('which monsters of the open land give enchant scrolls, and how often: no beast does', () => {
  const D = E.GD.DROP, of = k => ['scrW', 'scrA'].map(i => { const L = D[k][2].filter(r => r[0] === i); assert.ok(L.length < 2); return L.length ? Math.round(1 / L[0][1]) : 0; }), few = [60000, 30000], some = [20000, 10000];
  const T = { h_lizard: [0, 3000], h_grunt: few, gob: few, w10: [0, 1000], h_poacher: few, w13: [0, 1500], x_ratman: few, w17: few, w18: few, w20: [1500, 0], h_bandit: some, w23: some, w24: some, w26: some, w27: some, w29: some, w30: some, w21: [1200, 0], h_golem: [0, 400], x_beetle_war: [0, 400], x_stitched: [1000, 0], w28: [0, 1000] };
  for (const k in T) assert.deepEqual(of(k), T[k], k); for (const k of ['h_thief', 'h_straw', 'h_spider', 'h_barnacle', 'h_kelp', 'h_toad', 'w12', 'w15', 'w16', 'x_beast_thorn', 'w22', 'x_spider_venom']) assert.deepEqual(of(k), [0, 0], k);
});

test('eight of them have a 루엔 of their own: never under the least, never over the most, as often as before', () => {
  for (const [k, p, a, b] of [['x_ratman', 0.75, 20, 184], ['w17', 0.75, 20, 184], ['w18', 0.75, 20, 184], ['w20', 0.9, 20, 289], ['w26', 0.75, 30, 399], ['w29', 0.75, 35, 456], ['w27', 0.75, 32, 418], ['w30', 0.75, 32, 418]]) { const R = seeded(21), N = 40000; let n = 0, lo = 1e9, hi = 0; for (let i = 0; i < N; i++) { const [g] = E.goldRoll({ type: k }, E.MT[k], 0, 1, R); if (!g) continue; n++; lo = Math.min(lo, g); hi = Math.max(hi, g); } assert.ok(Math.abs(n / N - p) < 0.01, k); assert.deepEqual([lo, hi], [a, b], k); }
});

test('a hero 10 levels above a monster never gets its enchant scroll; the weekly chance is used as given', () => {
  const R = seeded(14), wk = { p: () => 1, got() { this.n = (this.n || 0) + 1; } };
  for (let i = 0; i < 10000; i++) { const [LT] = E.loot({ type: 'golem' }, HERO(40), 1, R, wk); assert.ok(!has(LT, 'scrW')); }
  const [LT] = E.loot({ type: 'golem' }, HERO(14), 1, R, wk); assert.ok(has(LT, 'scrW')); assert.equal(wk.n, 1);
});

test('루엔 scales with the monster level band, cap included', () => {
  const avg = (type, n) => { const R = seeded(15), T = Object.assign({}, E.MT[type], { gd: 0 }) /* the band alone: some kinds have a purse of their own */; let s = 0, mx = 0; for (let i = 0; i < n; i++) { const [g, j] = E.goldRoll({ type }, T, 0, 1, R); s += g; mx = Math.max(mx, g + j); assert.ok(g === 0 || g >= 20); } return [s / n, mx]; };
  const one = (lo, hi) => Object.keys(E.MT).find(k => { const T = E.MT[k]; return T.gc === 2 && T.lv > lo && T.lv <= hi && !T.tank && !T.boss; }), k15 = one(10, 20), k25 = one(20, 30), k35 = one(30, 40);
  assert.ok(k15 && k25 && k35, [k15, k25, k35].join());
  const [a15] = avg(k15, 60000), [a25, m25] = avg(k25, 60000), [a35, m35] = avg(k35, 60000);
  assert.ok(Math.abs(a25 / a15 - 1.4) < 0.08, 'x1.4: ' + a25 / a15); assert.ok(Math.abs(a35 / a15 - 1.8) < 0.1, 'x1.8: ' + a35 / a15); assert.ok(m25 <= 560 && m35 <= 720);
  for (let i = 0; i < 2000; i++) { const [g] = E.goldRoll({ type: 'boss_goblin' }, E.MT.boss_goblin, 0, 1, seeded(i)); assert.ok(g >= 250 && g <= 400); }
});

test('루엔 comes from people-shaped monsters only: beasts, bugs, spirits, golems and the giant ones give none above the first grounds (Lv15), and a little in them', () => {
  const none = k => { const T = E.MT[k], R = seeded(16); assert.ok(T, k); for (let i = 0; i < 3000; i++) assert.equal(E.goldRoll({ type: k }, T, 0, 1, R)[0], 0, T.name); };
  const byName = n => Object.keys(E.MT).find(k => (E.MT[k].n0 || E.MT[k].name) === n && !E.MT[k].ani);
  const some = k => { const T = E.MT[k], R = seeded(17); let s = 0; for (let i = 0; i < 3000; i++) s += E.goldRoll({ type: k }, T, 0, 1, R)[0]; assert.ok(s > 0, T.name); };
  for (const n of ['들쥐', '어린 늑대', '멧돼지', '회색 늑대', '광산 박쥐', '붉은갓 버섯지기', '들판 까마귀', '나무 정령', '허수아비 골렘', '돌 정령', '갑충 전사', '바위 트롤', '프랑켄슈타인', '쇠가죽 황소', '엄니뿔 거수', '벼랑 하피', '묘지 망령', '잿빛 송곳니']) { const T = E.MT[byName(n)]; assert.ok(T, n); if (T.lv > 15 || T.boss) none(byName(n)); else { assert.equal(T.gc, 4, n); some(byName(n)); } }
  for (const k in E.MT) if (E.MT[k].tank && !/두꺼비족|거북 전사/.test(E.MT[k].name)) assert.equal(E.MT[k].gc, E.MT[k].lv > 15 ? 0 : 4, E.MT[k].name);   // the giant ones (두꺼비족 and 거북 전사 are people-shaped)
  for (const n of ['늪 고블린', '산적 졸개', '코볼트 광부', '해골 병사', '오크 보병', '좀비', '리자드맨']) some(byName(n));
});

test('enchanting past the safe level: the chance falls, a failure destroys the piece, each try costs one scroll', () => {
  const { Ops } = require('../src/ops');
  const id = Object.keys(E.IT).find(k => E.IT[k].k === 'wpn' && E.IT[k].safe === 6), safe = 6;
  let roll = 0; const O = new Ops({ R: () => roll, now: () => 0 });
  const d = { eq: { wpn: { id, en: 0 } }, bag: [], scrW: 20, scrA: 0 };
  roll = 0.999; for (let n = 0; n < safe; n++) { const r = O.op_enchant(d, { slot: 'wpn' }); assert.equal(r.r.ok, 1); }   // safe: always
  assert.equal(d.eq.wpn.en, safe); assert.equal(d.scrW, 20 - safe);
  roll = 0.54; let r = O.op_enchant(d, { slot: 'wpn' }); assert.equal(r.r.ok, 1); assert.equal(d.eq.wpn.en, safe + 1);   // 55% at the safe level
  roll = 0.44; r = O.op_enchant(d, { slot: 'wpn' }); assert.equal(r.r.ok, 0); assert.equal(d.eq.wpn, undefined);   // 43% one above: 0.44 fails, the weapon is gone
  assert.equal(d.scrW, 20 - safe - 2);
  r = O.op_enchant(d, { slot: 'wpn' }); assert.equal(r.err, 'bad_slot');
  const e = { eq: { armor: { id: Object.keys(E.IT).find(k => E.IT[k].k === 'armor'), en: 0 } }, bag: [], scrW: 5, scrA: 0 };
  assert.equal(O.op_enchant(e, { slot: 'armor' }).err, 'no_scroll');   // armour needs its own scroll
});

test('the book of forms: bought once, then the other body of the same class and monster shapes; nothing else changes, and none of it without the book', async () => {
  const T = await boot();
  try {
    assert.equal((await T.op('look', {})).j.err, 'no_book'); assert.equal((await T.op('mor', { k: 'w27' })).j.err, 'no_book');
    { const d = await T.get(); d.mor = 'w70'; await T.call('PUT', '/api/char/' + T.cid, { data: d }, T.tok); assert.ok(!(await T.get()).mor, 'a save cannot set a shape'); }
    await T.op('cpay', { i: 2 }); let r = await T.op('cbuy', { id: 'look' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal((await T.op('cbuy', { id: 'look' })).j.err, 'limit');
    const d0 = await T.get(), ch0 = T.db.char(T.cid).ch, [c, g] = ch0.split('_');
    r = await T.op('look', {}); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.ch, c + '_' + (g === 'm' ? 'f' : 'm')); assert.equal(T.db.char(T.cid).ch, r.j.r.ch);
    r = await T.op('look', {}); assert.equal(r.j.r.ch, ch0, 'and back again, as often as they like');
    r = await T.op('mor', { k: 'w27' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.mor, 'w27');
    assert.equal((await T.op('mor', { k: 'draen' })).j.err, 'bad_form'); assert.equal((await T.op('mor', { k: 'w70' })).j.err, 'low_level');
    const d1 = await T.get(); assert.equal(d1.mor, 'w27'); assert.equal(d1.lv, d0.lv); assert.deepEqual(d1.st, d0.st);
    r = await T.op('mor', { k: '' }); assert.equal(r.j.g.mor, ''); assert.ok(E.GD.MORF.w70 && !E.CSP.look.box && !E.CSP.look.got, 'a look only');
  } finally { T.stop(); }
});

test('the druid is its own character: path fixed by the character, the druid to staffs, the ranger to bows', async () => {
  const T = await boot();
  try {
    const mk = async (ch, nm) => { const cid = (await T.call('POST', '/api/char', { srv: 'draen', ch, nm, data: { job: ch[0] === 'd' ? 'r' : 'd' } }, T.tok)).j.cid; return { cid, get: async () => JSON.parse((await T.call('GET', '/api/me', null, T.tok)).j.chars.find(c => c.cid === cid).data) }; };
    const dr = await mk('druid_f', '숲지기'), ra = await mk('archer_m', '활잡이');
    let d = await dr.get(); assert.equal(d.job, 'd'); assert.equal(d.eq.wpn.id, 'st_app'); assert.deepEqual(d.st, { str: 10, dex: 12, con: 14, int: 12, wis: 18, cha: 10 }); assert.ok(d.skl.n_heal && d.skl.n_thorn && d.skl.n_root && d.skl.n_wolf); assert.ok(!d.skl.s1);
    let r = await ra.get(); assert.equal(r.job, 'r'); assert.equal(r.eq.wpn.id, 'bw_app'); assert.ok(r.skl.s1); assert.ok(!r.skl.n_heal);
    // a save cannot switch the path either way
    await T.call('PUT', '/api/char/' + dr.cid, { data: Object.assign(d, { job: 'r' }) }, T.tok); assert.equal((await dr.get()).job, 'd');
    await T.call('PUT', '/api/char/' + ra.cid, { data: Object.assign(r, { job: 'd' }) }, T.tok); assert.equal((await ra.get()).job, 'r');
    assert.equal(E.clsOf('druid_m'), 'archer'); assert.equal(E.tagOf('druid_m'), 'druid'); assert.equal(E.jobOf('archer_f', 'd'), 'd');   // an old elf who took the druid path stays a druid
    assert.ok(E.canWear(E.GD.IT.st_oak, 'archer', 'd')); assert.ok(!E.canWear(E.GD.IT.bw_app, 'archer', 'd')); assert.ok(!E.canWear(E.GD.IT.sw_app, 'archer', 'd')); assert.ok(!E.canWear(E.GD.IT.st_oak, 'archer', 'r')); assert.ok(E.canWear(E.GD.IT.st_oak, 'mage', null)); assert.ok(E.canWear(E.GD.IT.bw_app, 'archer', 'r'));
  } finally { T.stop(); }
});

test('a save with gear the class may not wear puts it back in the bag; an old archer that took the druid job is shown as a druid', () => {
  const two = Object.keys(E.IT).find(k => E.IT[k].wt === 'staff'), bow = Object.keys(E.IT).find(k => E.IT[k].wt === 'bow'), one = Object.keys(E.IT).find(k => E.IT[k].wt === 's1'), cnt = (d, id) => (d.bag || []).filter(b => b.id === id).length + Object.values(d.eq || {}).filter(e => e && e.id === id).length;
  const go = (ch, job, have, wear) => { const prev = E.fresh({ ch }, ch); prev._sv = { gs: 0 }; if (job) prev.job = job; prev.eq = {}; prev.bag = [{ id: have, en: 0 }]; const next = JSON.parse(JSON.stringify(prev)); next.bag = []; next.eq = { wpn: { id: wear, en: 0 } }; E.guard(prev, next, 0); return next; };
  let n = go('archer_m', null, two, two); assert.ok(!n.eq.wpn, 'a ranger with a staff'); assert.equal(cnt(n, two), 1, 'kept, in the bag');
  n = go('druid_m', null, one, one); assert.ok(!n.eq.wpn, 'a druid with a one-handed sword'); assert.equal(cnt(n, one), 1);
  n = go('knight_m', null, bow, bow); assert.ok(!n.eq.wpn); n = go('mage_f', null, two, two); assert.equal(n.eq.wpn.id, two);
  n = go('druid_m', null, two, two); assert.equal(n.eq.wpn.id, two); n = go('druid_f', null, bow, bow); assert.ok(!n.eq.wpn, 'a druid with a bow'); assert.equal(cnt(n, bow), 1); n = go('archer_f', null, bow, bow); assert.equal(n.eq.wpn.id, bow);
  n = go('archer_m', 'd', two, two); assert.equal(n.eq.wpn.id, two, 'an old archer on the druid path holds a staff'); n = go('knight_m', null, two, two); assert.ok(!n.eq.wpn, 'a knight with a staff'); assert.equal(cnt(n, two), 1);
  assert.equal(E.tagOf('archer_m', 'd'), 'druid'); assert.equal(E.tagOf('archer_m', 'r'), 'archer'); assert.equal(E.tagOf('archer_m'), 'archer'); assert.equal(E.tagOf('druid_f', 'd'), 'druid'); assert.equal(E.tagOf('knight_m', 'd'), 'knight'); assert.equal(E.clsOf('archer_m'), 'archer');
});

test('guild list, trade board and market stall show an old archer on the druid path as a druid', () => {
  const { Db } = require('../src/db'), { Trade } = require('../src/trade'), { Guild } = require('../src/guild'), { Stall } = require('../src/stall');
  const db = new Db(':memory:'), old = { lv: 30, job: 'd' }, ctxO = { cid: 'c_old', srv: 'draen', nm: '옛드루', ch: 'archer_m', tag: E.tagOf('archer_m', old.job) }, ctxR = { cid: 'c_rng', srv: 'draen', nm: '레인저', ch: 'archer_f', tag: E.tagOf('archer_f', 'r') };
  const tr = new Trade(db, {}); tr.op_trpost(old, { m: '팝니다' }, ctxO); tr.op_trpost({ lv: 20, job: 'r' }, { m: '삽니다' }, ctxR);
  const seen = tr.op_trls({ lv: 1 }, {}, { cid: 'c_x', srv: 'draen' }).r.L; assert.equal(seen.find(p => p.cid === 'c_old').c, 'druid'); assert.equal(seen.find(p => p.cid === 'c_rng').c, 'archer');
  assert.equal(tr.pub(tr.side(old, ctxO)).c, 'druid'); assert.equal(tr.pub(tr.side(old, { cid: 'c_old', ch: 'archer_m' })).c, 'druid', 'from the saved path when the caller gave no tag');
  const g = new Guild(db, {}), gid = Number(g.q.add.run('draen', '숲의맹', '숲의맹', 0, '', 'c_rng', 0).lastInsertRowid); g.q.join.run('c_old', gid, '옛드루', 'archer_m', 30, 0, 0); g.q.join.run('c_rng', gid, '레인저', 'archer_f', 20, 4, 0);
  const row = cid => g.q.mems.all(gid).find(o => o.cid === cid); assert.equal(row('c_old').tg, '');
  g.view('c_old', old); assert.equal(row('c_old').tg, 'druid'); g.view('c_rng', { lv: 20, job: 'r' }); assert.equal(row('c_rng').tg, 'archer'); assert.equal(g.view('c_rng', { lv: 20, job: 'r' }).mem.find(o => o.n === '옛드루').c, 'druid');
  const st = new Stall(db, {}); assert.equal(st.pub({ lot: 1, own: 'a', ch: 'archer_m', tg: 'druid', nm: 's', tier: 0, sell: [], buy: [] }).c, 'druid'); assert.equal(st.pub({ lot: 1, own: 'a', ch: 'archer_m', nm: 's', tier: 0, sell: [], buy: [] }).c, 'archer'); assert.equal(st.pub({ lot: 1, own: 'a', ch: 'druid_f', nm: 's', tier: 0, sell: [], buy: [] }).c, 'druid');
  db.close();
});

test('a book of the other path teaches nothing: a ranger reading a druid book (or the reverse) keeps the book and learns no skill', () => {
  const read = (ch, bk, id) => { const prev = E.fresh({ ch }, ch); prev._sv = { gs: 0 }; prev.bag = [{ id: bk, n: 1 }]; const next = JSON.parse(JSON.stringify(prev)); next.bag = []; next.skl = Object.assign({}, prev.skl, { [id]: 1 }); E.guard(prev, next, 0); return next; };
  assert.ok(!read('archer_m', 'bk_archer_n_lion', 'n_lion').skl.n_lion, 'a ranger with a druid book'); assert.ok(!read('druid_f', 'bk_archer_a_rain', 'a_rain').skl.a_rain, 'a druid with a ranger book');
  assert.ok(read('druid_f', 'bk_archer_n_lion', 'n_lion').skl.n_lion); assert.ok(read('archer_m', 'bk_archer_a_rain', 'a_rain').skl.a_rain); assert.ok(!read('knight_m', 'bk_archer_a_rain', 'a_rain').skl.a_rain);
});

test('a character from the time of the quests comes in as before: what it was paid stays, and how far it had come is kept as it was, whatever a save says', async () => {
  const T = await boot();
  try {
    const row = T.db.char(T.cid), old = Object.assign(JSON.parse(row.data), { lv: 14, exp: 777, gold: 54321, pot: 88, qi: 7, qa: 1, qn: 12, qv: 4, qGoal: 25, _sv: { gs: 3, qn: 12 } }); T.db.saveChar(row.acc, T.cid, old);
    const d = await T.get(); assert.deepEqual([d.lv, d.exp, d.gold, d.pot, d.qi, d.qa, d.qn, d.qGoal], [14, 777, 54321, 88, 7, 1, 12, 25]);
    let r = await T.op('kill', { k: [{ t: 'w06', x: 500, z: 500 }] }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.ok(!('qi' in r.j.g));
    r = await T.op('quest', { qi: 7 }); assert.equal(r.j.err, 'bad_op');
    const n = await T.get(); Object.assign(n, { qi: 0, qa: 0, qn: 0, qGoal: 1 }); delete n.qv; await T.call('PUT', '/api/char/' + T.cid, { data: n }, T.tok);
    const s = JSON.parse(T.db.char(T.cid).data); assert.deepEqual([s.qi, s.qa, s.qn, s.qv, s.qGoal, s._sv.qn], [7, 1, 12, 4, 25, 12]); assert.equal(s.gold, 54321);
  } finally { T.stop(); }
});

test('Lv41~70: enchant scrolls of ordinary monsters are on the weekly share; the four high bosses have tables of their own with scrolls for certain', () => {
  const D = E.GD.DROP, B = E.GD.BOSSDROP;
  for (const k in D) { const T = E.MT[k]; if (!T || T.lv <= 40) continue; assert.ok(!D[k][2].some(r => r[0] === '@e'), k);
    for (const r of D[k][2]) if (r[0] === 'scrA' || r[0] === 'scrW') { if (T.boss) assert.ok(r[1] >= 1, k); else assert.equal(r[5], r[0] === 'scrA' ? 'Z' : 'D', k); } }
  for (const k of ['boss_glacier', 'boss_heart', 'boss_jailer', 'boss_tower']) { assert.ok(B[k].some(r => r[0] === 'scrA' && r[1] === 1 && r[2] >= 2), k); assert.ok(B[k].some(r => r[0] === 'scrW' && r[1] === 1), k); assert.ok(B[k].some(r => /^bk_/.test(r[0])), k + ' books'); assert.ok(E.MT[k].gold > 0 && E.MT[k].gc > 0, k + ' ruen'); }
});

test('a knight holds one-handed swords only; what was in hand goes to the bag', () => {
  const T = E.GD.IT, two = Object.keys(T).filter(k => T[k].k === 'wpn' && T[k].wt !== 's1');
  assert.equal(Object.keys(T).filter(k => T[k].k === 'wpn' && E.canWear(T[k], 'knight', null)).length, 14);
  for (const k of two) assert.ok(!E.canWear(T[k], 'knight', null), k);
  for (const k of ['gs_steel', 'gs_oath', 'gs_giant', 'gs_obsid', 'ax_wood', 'ax_orc', 'sp_lizard', 'sp_garg', 'mc_fire', 'mc_troll']) assert.ok(!T[k], 'nobody could hold it any more: ' + k); assert.ok(!Object.values(T).some(o => /^(s2|ax2|mc1|mc2|sp2)$/.test(o.wt || '')));
  for (const k of Object.keys(T).filter(k => T[k].wt === 'dg')) for (const c of ['knight', 'archer', 'mage']) assert.ok(!E.canWear(T[k], c, null), k);
  const a = { ch: 'knight_m', eq: { wpn: { id: 'st_silver', en: 7 } }, bag: [{ id: 'sw_app', en: 3 }, { id: 'sw_dk', en: 1 }] };
  assert.ok(E.swordOnly(a)); assert.deepEqual(a.eq.wpn, { id: 'sw_dk', en: 1 }); assert.ok(a.bag.some(b => b.id === 'st_silver' && b.en === 7)); assert.equal(a.bag.length, 2); assert.ok(!E.swordOnly(a));
  const b = { ch: 'knight_f', eq: { wpn: { id: 'dg_app', en: 2 } }, bag: [] }; E.swordOnly(b); assert.deepEqual(b, { ch: 'knight_f', eq: { wpn: { id: 'sw_app', en: 0 } }, bag: [{ id: 'dg_app', en: 2 }] });
  const n = { ch: 'knight_f', eq: {}, bag: [] }; assert.ok(!E.swordOnly(n)); assert.ok(!n.eq.wpn);
});

test('over the wire: a knight who already held something else gets it back in the bag at login, once, and a save cannot put it on again', async () => {
  const { db, api, cid, stop } = await boot(), c = { cid };
  try {
    const d = JSON.parse(db.char(cid).data);
    d.eq.wpn = { id: 'st_silver', en: 5 }; db.saveChar('hero01', c.cid, d);
    let g = JSON.parse(api.payload('hero01').chars[0].data); assert.equal(g.eq.wpn.id, 'sw_app'); assert.equal(g.bag.filter(b => b.id === 'st_silver' && b.en === 5).length, 1);
    g = JSON.parse(api.payload('hero01').chars[0].data); assert.equal(g.bag.filter(b => b.id === 'st_silver').length, 1);
    const n = JSON.parse(JSON.stringify(g)), i = n.bag.findIndex(b => b.id === 'st_silver'), w = n.eq.wpn; n.eq.wpn = n.bag[i]; n.bag[i] = w;
    const r = api.merge(JSON.parse(db.char(c.cid).data), n, db.char(c.cid), 'hero01'); assert.ok(r.fixed); assert.equal(r.d.eq.wpn.id, 'sw_app'); assert.equal(r.d.bag.filter(b => b.id === 'st_silver').length, 1); assert.equal(r.d.bag.filter(b => b.id === 'sw_app').length, 0);
  } finally { stop(); }
});

test('the cell of the bag that was pointed at is the one sold (it used to be the first, whichever was asked for)', async () => {
  const T = await boot();
  try { const d = await T.get(); d.bag = [{ id: 'sw_orc', en: 7 }, { id: 'tp_home', n: 3 }, { id: 'tp_rand', n: 5 }]; T.db.saveChar('hero01', T.cid, d);
    const r = await T.op('sell', { c: 'b2', n: 2, sell: 1 }); assert.equal(r.j.r.id, 'tp_rand'); assert.deepEqual((await T.get()).bag, [{ id: 'sw_orc', en: 7 }, { id: 'tp_home', n: 3 }, { id: 'tp_rand', n: 3 }]);
    for (const a of [{ c: 'b9' }, { c: 'b' }, { c: '' }, { c: 'b0', id: 'tp_home' }]) assert.equal((await T.op('sell', Object.assign({ n: 1, sell: 1 }, a))).j.err, 'bad_cell'); assert.equal((await T.get()).bag.length, 3); }
  finally { T.stop(); }
});

test('a listing, and a stall, take the bag cell pointed at', () => {
  const { takeCell } = require('../src/market'), bag = () => ({ bag: [{ id: 'sw_orc', en: 0 }, { id: 'tp_home', n: 3 }, { id: 'sw_orc', en: 7 }] });
  let d = bag(); assert.equal(takeCell(d, { c: 'b2', id: 'sw_orc', n: 1 }).b.en, 7); assert.deepEqual(d.bag, [{ id: 'sw_orc', en: 0 }, { id: 'tp_home', n: 3 }]);
  d = bag(); assert.equal(takeCell(d, { c: 'b1', id: 'sw_orc', n: 1 }).err, 'bad_cell'); assert.equal(takeCell(d, { c: 'b9', n: 1 }).err, 'bad_cell'); assert.equal(d.bag.length, 3);
});
