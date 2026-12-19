'use strict';
// Stage 3/4 economy: saves can only lose value, kills / picks / quests / shop / enchant / craft / cash are judged by the server.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const E = require('../src/econ');
const { seeded } = require('./helpers');

async function boot(cfg) {
  const db = new Db(':memory:'), api = new Api({ cfg: cfg || {}, db, ipOf: () => '1.2.3.4' });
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
  try { const d = await T.get(); assert.equal(d.lv, 1); assert.equal(d.gold, 300); assert.equal(d.bag.length, 0); assert.equal(d.eq.wpn.id, 'sw_app'); assert.ok(d.skl.s1); }
  finally { T.stop(); }
});

test('PUT: value can go down, never up', async () => {
  const T = await boot();
  try {
    const d = await T.get(); const cheat = Object.assign({}, d, { lv: 50, gold: 999999, pot: 9999, bag: [{ id: 'ar_sage', en: 9 }], skl: Object.assign({ s2: 1 }, d.skl), eq: Object.assign({}, d.eq, { ring1: { id: 'rg_ruby', en: 0 } }) });
    const r = await T.call('PUT', '/api/char/' + T.cid, { data: cheat }, T.tok); assert.equal(r.s, 200); assert.ok(r.j.fix && r.j.g);
    const s = await T.get(); assert.equal(s.lv, 1); assert.equal(s.gold, 300); assert.equal(s.pot, 10); assert.equal(s.bag.length, 0); assert.ok(!s.skl.s2); assert.ok(!s.eq.ring1);
    const down = Object.assign({}, s, { gold: 100, pot: 3 }); delete down.eq.helm;   // spending is fine
    const r2 = await T.call('PUT', '/api/char/' + T.cid, { data: down }, T.tok); assert.ok(!r2.j.fix);
    const s2 = await T.get(); assert.equal(s2.gold, 100); assert.equal(s2.pot, 3); assert.ok(!s2.eq.helm);
  } finally { T.stop(); }
});

test('kills are rolled on the server: EXP, levels, drops, pick-up; places and rates are checked', async () => {
  const T = await boot();
  try {
    let r = await T.op('kill', { k: [{ t: 'w01', x: 0, z: 0 }] }); assert.equal(r.s, 200);
    const k = r.j.r.k[0]; assert.ok(k.exp >= 1, JSON.stringify(k)); assert.equal(r.j.g.exp, k.exp); assert.equal(r.j.g.kills, 1);
    r = await T.op('kill', { k: [{ t: 'w70', x: 0, z: 0 }] }); assert.equal(r.j.r.k[0].no, 'place', 'a Lv70 monster does not live in the starting town');
    r = await T.op('kill', { k: [{ t: 'nope', x: 0, z: 0 }] }); assert.equal(r.j.r.k[0].no, 'type');
    // many kills: levels go up and base skills come with them; gold and items drop as server drop ids
    let drops = []; for (let i = 0; i < 6; i++) { r = await T.op('kill', { k: Array.from({ length: 10 }, () => ({ t: 'boar', x: -6, z: 118 })) }); for (const x of r.j.r.k) drops.push(...(x.drops || [])); }
    assert.ok(r.j.g.lv > 1, 'levelled: ' + r.j.g.lv); assert.ok(drops.length > 0);
    const g0 = r.j.g.gold, gd = drops.filter(x => x.id === 'gold'), it = drops.filter(x => x.id !== 'gold');
    r = await T.op('pick', { d: drops.map(x => x.d) }); assert.equal(r.j.g.gold, g0 + gd.reduce((a, x) => a + x.n, 0));
    r = await T.op('pick', { d: [drops[0].d] }); assert.equal(r.j.r.got[0].no, 'gone', 'a drop is picked once');
    if (it.length) assert.ok(r.j.g.bag.length + Object.keys(r.j.g.eq).length > 0);
    // the kill-rate bucket: a flood of kills stops paying
    let no = 0; for (let i = 0; i < 6; i++) { r = await T.op('kill', { k: Array.from({ length: 40 }, () => ({ t: 'w01', x: 0, z: 0 })) }); no += r.j.r.k.filter(x => x.no === 'rate').length; }
    assert.ok(no > 0, 'rate limited');
  } finally { T.stop(); }
});

test('quests pay once, only for kills the server counted', async () => {
  const T = await boot();
  try {
    const d = await T.get(); d.qa = 1; d.qn = 0; await T.call('PUT', '/api/char/' + T.cid, { data: d }, T.tok);
    let r = await T.op('quest', { qi: 0 }); assert.equal(r.j.err, 'not_done');
    const q = E.QD[0]; assert.ok(q);
    // quest 0's event: count what it needs
    if (q.ev === 'scare') await T.op('train', { n: q.goal }); else for (let i = 0; i < q.goal; i++) await T.op('kill', { k: [{ t: q.ev, x: 0, z: 0 }] });
    r = await T.op('quest', { qi: 0 }); assert.ok(!r.j.err, JSON.stringify(r.j) + JSON.stringify(q)); assert.equal(r.j.g.qi, 1);
    r = await T.op('quest', { qi: 0 }); assert.ok(r.j.err);
  } finally { T.stop(); }
});

test('shop, sell, enchant, craft, bag', async () => {
  const T = await boot();
  try {
    let r = await T.op('buy', { id: 'ar_sage', n: 1 }); assert.equal(r.j.err, 'not_sold');
    r = await T.op('buy', { id: 'hp1', n: 5 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 15); assert.equal(r.j.g.gold, 300 - 5 * E.IT.hp1.pr);
    r = await T.op('buy', { id: 'scrW', n: 1 }); assert.equal(r.j.err, 'gold');
    r = await T.op('sell', { c: 'c_hp1', n: 2, sell: 1 }); assert.equal(r.j.g.pot, 13); assert.equal(r.j.r.gold, 2 * E.IT.hp1.sv);
    // enchant: give scrolls through the db (as if bought), then enchant the weapon up to its safe level
    const d = await T.get(); d.scrW = 3; d._sv.gs = d._sv.gs || 0; T.db.saveChar('hero01', T.cid, d);
    const safe = E.IT[d.eq.wpn.id].safe; r = await T.op('enchant', { slot: 'wpn' });
    if (safe > 0) { assert.equal(r.j.r.ok, 1); assert.equal(r.j.g.eq.wpn.en, 1); } assert.equal(r.j.g.scrW, 2);
    r = await T.op('enchant', { slot: 'ring1' }); assert.equal(r.j.err, 'bad_slot');
    r = await T.op('craft', { i: 0 }); assert.equal(r.j.err, 'mats');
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
    const s = await T.get(); assert.equal(s.pot, 12); assert.equal(s.gold, 300 - 2 * E.IT.hp1.pr);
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

test('거래소: shared per realm — list, buy, collect, cancel', async () => {
  const T = await boot();
  try {
    let r = await T.op('buy', { id: 'hp1', n: 5 }); assert.equal(r.j.g.pot, 15);
    r = await T.op('mklist', { c: 'c_hp1', n: 4, p: 20 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 11); const u = r.j.r.u;
    r = await T.op('mkbuy', { u, q: 1 }); assert.equal(r.j.err, 'own');
    // a second account on the same realm buys 3 of them
    const t2 = (await T.call('POST', '/api/register', { id: 'buyer1', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'mage_m', nm: '손님', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    r = await op2('mkls', {}); assert.equal(r.j.r.L.length, 1); assert.equal(r.j.r.L[0].n, 4);
    r = await op2('mkbuy', { u, q: 3 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 300 - 60); assert.equal(r.j.g.pot, 13);
    r = await T.op('mkls', {}); assert.equal(r.j.r.mine[0].n, 1); assert.equal(r.j.r.mine[0].g, 57);
    const g0 = r.j.g.gold; r = await T.op('mkcol', {}); assert.equal(r.j.g.gold, g0 + 57);
    r = await T.op('mkcan', { u }); assert.equal(r.j.g.pot, 12); r = await op2('mkbuy', { u, q: 1 }); assert.equal(r.j.err, 'gone');
    // other realms do not see it
    const c3 = (await T.call('POST', '/api/char', { srv: 'ashveil', ch: 'mage_m', nm: '손님', data: {} }, t2)).j.cid;
    await T.op('mklist', { c: 'c_hp1', n: 1, p: 9 }); r = await T.call('POST', '/api/op/' + c3, { op: 'mkls', a: {} }, t2); assert.equal(r.j.r.L.length, 0);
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
    r = await op2('gjoin', { gid: r.j.r.L[0].gid }); assert.ok(!r.j.err); assert.equal(r.j.r.gd.mem.length, 1); assert.equal(r.j.r.gd.mem[0].n, '용사');
    r = await op2('gday', {}); assert.equal(r.j.r.gd.pt, 50); r = await op2('gday', {}); assert.equal(r.j.err, 'done');
    r = await T.op('gdon', { v: 100000 }); assert.equal(r.j.r.gd.pt, 1000); assert.equal(r.j.r.gd.lv, 1); assert.equal(r.j.r.gd.ex, 10500);
    // warehouse: the member deposits 10 potions, the lord takes them
    r = await op2('gput', { c: 'c_hp1' }); assert.equal(r.j.g.pot, 0); assert.equal(r.j.r.gd.wh[0].n, 10);
    r = await T.op('gget', { i: 0, id: 'hp1' }); assert.equal(r.j.g.pot, 20); assert.equal(r.j.r.gd.wh.length, 0);
    r = await T.op('gbuy', { i: 0 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.gd.pt, 1000 - 60);
    r = await T.op('gnt', { t: '모두 환영' }); assert.equal(r.j.r.gd.nt, '모두 환영'); r = await op2('gnt', { t: 'x' }); assert.equal(r.j.err, 'lord');
    // hunting: kills feed the guild
    const ex0 = (await op2('gme', {})).j.r.gd.ex; await op2('kill', { k: [{ t: 'w01', x: 0, z: 0 }, { t: 'w01', x: 0, z: 0 }] }); assert.ok((await op2('gme', {})).j.r.gd.ex > ex0);
    // the member leaves with their own deposits; the lord leaving dissolves it
    await op2('gput', { c: 'c_hp1' }).catch(() => {}); r = await op2('gleave', {}); assert.equal(r.j.r.gd, null);
    r = await T.op('gleave', {}); assert.equal(r.j.r.gone, 1); r = await op2('gls', {}); assert.equal(r.j.r.L.length, 0);
  } finally { T.stop(); }
});

test('자판대: a real stand per realm — set up, lay out, buy from it, sell into it, collect, take down', async () => {
  const T = await boot();
  try {
    let r = await T.op('vdinst', { lot: 3, id: 'c_vend_s' }); assert.equal(r.j.err, 'none');
    const d = await T.get(); d.bag.push({ id: 'c_vend_s', n: 1 }, { id: 'c_vend', n: 1 }); d.gold = 10000; T.db.saveChar('hero01', T.cid, d);   // as if bought in the cash shop
    r = await T.op('vdinst', { lot: 3, id: 'c_vend_s' }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.r.vd.lot, 3); assert.equal(r.j.r.vd.tier, 's');
    assert.ok(!r.j.g.bag.some(b => b.id === 'c_vend_s'));
    r = await T.op('vdreg', { c: 'c_hp1', n: 6, p: 30 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 4); assert.equal(r.j.r.vd.sell[0].n, 6);
    r = await T.op('vdbreg', { id: 'hp1', n: 5, p: 12 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 10000 - 60);
    // a second player on the realm sees it, buys 2, sells it 3 potions
    const t2 = (await T.call('POST', '/api/register', { id: 'shopper', pw: 'abc123' })).j.tok, c2 = (await T.call('POST', '/api/char', { srv: 'draen', ch: 'mage_f', nm: '손님', data: {} }, t2)).j.cid;
    const op2 = (op, a) => T.call('POST', '/api/op/' + c2, { op, a }, t2);
    r = await op2('vdls', {}); assert.equal(r.j.r.L.length, 1); const st = r.j.r.L[0]; assert.equal(st.lot, 3); assert.equal(st.nm, '용사'); assert.equal(st.open, 1); assert.equal(st.buy[0].n, 5); assert.equal(r.j.r.vd, null);
    r = await op2('vdinst', { lot: 3, id: 'c_vend' }); assert.equal(r.j.err, 'none');
    r = await op2('vdbuy', { lot: 3, u: st.sell[0].u, q: 2 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.gold, 300 - 60); assert.equal(r.j.g.pot, 12);
    r = await op2('vdss', { lot: 3, id: 'hp1', n: 3 }); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.equal(r.j.g.pot, 9); assert.equal(r.j.g.gold, 240 + 36); assert.equal(r.j.r.st.buy[0].n, 2);
    r = await op2('vdbuy', { lot: 3, u: st.sell[0].u, q: 99 }); assert.equal(r.j.g.pot, 13); assert.equal(r.j.r.st.sell.length, 0);   // only 4 were left
    r = await T.op('vdbuy', { lot: 3, u: 1 }); assert.equal(r.j.err, 'own');
    // the owner: sales and bought goods wait on the stand
    r = await T.op('vdls', {}); const v = r.j.r.vd; assert.equal(v.g, 180); assert.equal(v.got[0].n, 3); assert.equal(v.h.length, 3); assert.equal(v.sell.length, 0);
    const g0 = r.j.g.gold; r = await T.op('vdcol', {}); assert.equal(r.j.g.gold, g0 + 180);
    r = await T.op('vdtake', {}); assert.equal(r.j.g.pot, 7); assert.equal(r.j.r.vd.got.length, 0);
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
    r = await T.op('trset', { it: [{ c: 'c_hp1', n: 99 }] }); assert.equal(r.j.err, 'none');   // more than I have
    r = await op2('trset', { it: [{ c: 'c_hp1', n: 2 }], g: 0 }); assert.ok(!r.j.err); assert.equal(r.j.r.s.you.it[0].b.id, 'sw_orc'); assert.equal(r.j.r.s.you.g, 1000);
    r = await T.op('trok', {}); assert.equal(r.j.err, 'not_locked');
    await T.op('trlock', { on: 1 }); await op2('trlock', { on: 1 }); r = await T.op('trok', {}); assert.equal(r.j.r.s.me.ok, 1);
    r = await op2('trset', { it: [{ c: 'c_hp1', n: 3 }], g: 0 }); assert.equal(r.j.r.s.me.lk, 0); assert.equal(r.j.r.s.you.lk, 0); assert.equal(r.j.r.s.you.ok, 0);   // a change unlocks both
    await T.op('trlock', { on: 1 }); await op2('trlock', { on: 1 }); await T.op('trok', {});
    r = await op2('trok', {}); assert.ok(!r.j.err, JSON.stringify(r.j)); assert.ok(r.j.r.done); assert.equal(r.j.r.s, null);
    assert.equal(r.j.g.gold, 300 + 1000); assert.equal(r.j.g.pot, 10 - 3 + 4); assert.ok(r.j.g.bag.some(b => b.id === 'sw_orc' && b.en === 3));
    const a = await T.get(); assert.equal(a.gold, 4000); assert.equal(a.pot, 10 - 4 + 3); assert.ok(!a.bag.some(b => b.id === 'sw_orc'));
    r = await T.op('trls', {}); assert.equal(r.j.r.note.done, 1); assert.equal(r.j.r.s, null);
    // the other side's next save, older than the swap, cannot undo it
    const old = Object.assign({}, a, { gold: 3000, gs: 0 }); r = await T.call('PUT', '/api/char/' + T.cid, { data: old }, T.tok); assert.equal((await T.get()).gold, 4000);
    // declining a request
    await op2('trpost', { m: '' }); r = await T.op('trask', { cid: who }); r = await op2('trno', {}); r = await T.op('trls', {}); assert.equal(r.j.r.note, '상대가 교환을 거절했어요'); assert.equal(r.j.r.s, null);
  } finally { T.stop(); }
});
