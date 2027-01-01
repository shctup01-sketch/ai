'use strict';
// 직접 지정: 장비 드랍과 상점 값. 처음 값은 게임 그대로이고, 바꾼 것만 남는다.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { SkillCfg } = require('../src/skillcfg');
const { Tune } = require('../src/tune');
const { ownAll } = require('../src/ownall');
const { Ops } = require('../src/ops');
const { Api } = require('../src/api');
const { Admin } = require('../src/admin');
const { Stats } = require('../src/stats');
const { Control } = require('../src/control');
const E = require('../src/econ');
const { seeded } = require('./helpers');
const { IT, MT, GD, OWN, GEARK } = E, snap = () => JSON.stringify([IT, E.SHOP_USE]), FIRST = snap();

function boot(db) { let now = Date.UTC(2026, 11, 23, 3); db = db || new Db(':memory:'); const A = [], said = [], audit = (...a) => A.push(a), o = { db, now: () => now, audit }, tune = new Tune(o), skc = new SkillCfg(o), live = { ownSay: x => said.push(x) }, own = ownAll({ ...o, tune, skc, live }); return { db, tune, skc, own, A, said, live, tick: ms => { now += ms; } }; }
const wkOf = t => ({ p: () => -1, got: null, mul: (r, b) => t.tune.mulFor(r, b), ev: (r, b) => t.tune.evFor(r, b), bk: null, auto: null });
const rate = (t, type, id, n, seed) => { const R = seeded(seed || 5), wk = wkOf(t), lv = MT[type].lv; let c = 0; for (let i = 0; i < n; i++) if (E.loot({ type, lv }, { lv, ch: 'knight_m' }, 1, R, wk)[0].some(x => x[0] === id)) c++; return c / n; };
const line = (t, type, id) => t.own.K.drop.view().mobs.find(m => m.k === type).L.find(l => l[0] === id);

test('nothing set: the tables of the game are the very same, and nothing but the prices of the books is sent', () => {
  const t = boot(); assert.equal(snap(), FIRST); assert.equal(OWN.size, 0); assert.deepEqual(t.own.list().rows, []);
  const P = t.own.pub(); assert.deepEqual(P.drop, {}); for (const id in P.shop) assert.match(id, /^bk_/);
  const V = t.own.K.shop.view().items; assert.ok(V.length > 200); for (const i of V) { assert.deepEqual([i.on, i.pr, i.sv], i.d); assert.ok(!(i.on && i.sv >= i.pr), i.n); }
  assert.ok(!V.some(i => /^(c_|pet_|cmp_)/.test(i.id)), 'nothing of the cash shop');
  const D = t.own.K.drop.view(); for (const m of D.mobs) for (const l of m.L) { assert.equal(l[3], 0); assert.ok(D.items[l[0]], l[0]); assert.deepEqual(l[6], l[7]); assert.ok(!(MT[m.k].ani && l[0] === '$')); }
  /* whatever the tables hold can be chosen, and every thing stands under a kind */
  for (const k in GD.DROP) for (const r of GD.DROP[k][2]) if (r && r[0]) assert.ok(D.items[r[0]], r[0]); for (const i in D.items) assert.match(D.items[i].c[0], /^(wpn|arm|acc|arr|book|mat|pot|scr|etc|pool)$/, i); assert.ok(D.mobs.some(m => m.ani));
});

test('a line of a monster: as often as set, that monster alone, kept after a restart, back to the first value', () => {
  const t = boot(), D = GD.DROP, base = k => (D[k] || D[MT[k].drop] || D.w01)[2], used = new Map(); let a, b;
  for (const m of t.own.K.drop.view().mobs) if (!m.boss && !GD.BOSSDROP[m.k]) { const L = base(m.k); if (used.has(L)) { a = used.get(L); b = m.k; break; } used.set(L, m.k); }
  const type = a || 'w20', id = Object.keys(IT).find(i => GEARK(i) && !base(type).some(r => r[0] === i)), key = type + '|' + id;
  assert.deepEqual(t.own.cur('drop', key), { one: 0 });
  assert.equal(t.own.set('drop', [{ key, v: { one: 20 } }], 'o', t.own.rev).ok, 1); assert.ok(Math.abs(rate(t, type, id, 40000) - 0.05) < 0.006);
  if (b) assert.equal(rate(t, b, id, 5000), 0, 'the monster that has the same table gives what it gave');
  assert.equal(t.said.length, 1); assert.deepEqual(t.said[0].drop, { [type]: { [id]: 1 } });
  assert.equal(t.A.length, 1); assert.equal(t.A[0][1], 'own.drop'); assert.match(t.A[0][5], /20마리에 하나 \(전에는 .+\)$/);
  assert.equal(t.own.set('drop', [{ key, v: { one: 30 } }], 'o', 1).err, 'stale');
  const t2 = boot(t.db); assert.deepEqual(t2.own.cur('drop', key), { one: 20 }); assert.deepEqual(line(t2, type, id), [id, 20, 0, 1, 0, 0, [1, 1], [1, 1]]);
  t2.own.set('drop', [{ key, v: { one: 1 } }], 'o'); assert.equal(rate(t2, type, id, 200), 1); assert.deepEqual(t2.own.pub().drop, { [type]: { [id]: 2 } });
  const was = base(type).find(r => r && GEARK(String(r[0])) && r[0][0] !== '@'); if (was) { t2.own.set('drop', [{ key: type + '|' + was[0], v: { one: 0 } }], 'o'); assert.equal(t2.own.pub().drop[type][was[0]], 0); assert.ok(!OWN.get(type).L.some(r => r[0] === was[0])); }
  const r = t2.own.resetAll(['drop'], 'o', t2.own.rev); assert.equal(r.ok, 1); assert.equal(OWN.size, 0); assert.equal(t2.own.list().rows.length, 0); assert.equal(boot(t.db).own.list().rows.length, 0);
});

test('a set line follows neither the week nor the multiplier of its kind, but the event for everything', () => {
  const t = boot(); let type, id; for (const k in GD.DROP) if (MT[k] && !MT[k].ani) { const r = GD.DROP[k][2].find(r => r[5] === 'L'); if (r) { type = k; id = r[0]; break; } }
  const key = type + '|' + id, d = t.own.K.drop.def(key); assert.equal(line(t, type, id)[4], 1);
  assert.equal(t.own.set('drop', [{ key, v: d }], 'o').n, 1, 'the number of the table itself can be set: it stops following the week'); assert.equal(line(t, type, id)[3], 1); t.own.set('drop', [{ key, v: null }], 'o'); assert.equal(line(t, type, id)[3], 0);
  t.own.set('drop', [{ key, v: { one: 10 } }], 'o'); const wk = { ...wkOf(t), p: () => 1 }; let c = 0; const R = seeded(9); for (let i = 0; i < 20000; i++) if (E.loot({ type, lv: 1 }, { lv: 1, ch: 'knight_m' }, 1, R, wk)[0].some(x => x[0] === id)) c++; assert.ok(Math.abs(c / 20000 - 0.1) < 0.012);
  t.tune.schedule('lux_mob', 2, 'keep', 'o'); t.tick(3601e3); t.tune.tick(Date.UTC(2026, 11, 23, 5)); assert.equal(t.tune.mult('lux_mob'), 2); assert.ok(Math.abs(rate(t, type, id, 20000) - 0.1) < 0.012);
  t.tune.event(2, 24, 0, 'o'); t.tick(3601e3); t.tune.tick(Date.UTC(2026, 11, 23, 6)); assert.ok(Math.abs(rate(t, type, id, 20000) - 0.2) < 0.015); t.own.resetAll(['drop'], 'o');
});

test('materials, potions, scrolls and the 루엔 bag: as many at a time as set, from animals too, and what costs money is asked about', () => {
  const t = boot(), ani = Object.keys(MT).find(k => MT[k].ani), S = (k, v) => t.own.set('drop', [{ key: k, v }], 'o', undefined, 1), many = (type, id, n, lv) => { const R = seeded(3), wk = wkOf(t), C = {}; for (let i = 0; i < n; i++) for (const x of E.loot({ type, lv: MT[type].lv }, { lv: lv || MT[type].lv, ch: 'knight_m' }, 1, R, wk)[0]) if (x[0] === id) C[x[1]] = (C[x[1]] || 0) + 1; return C; };
  assert.equal(S(ani + '|hp1', { one: 1, n: [2, 4] }).ok, 1); const C = many(ani, 'hp1', 3000); assert.deepEqual(Object.keys(C), ['2', '3', '4']); for (const k in C) assert.ok(Math.abs(C[k] / 3000 - 1 / 3) < 0.05); assert.deepEqual(line(t, ani, 'hp1'), ['hp1', 1, 0, 1, 0, 0, [2, 4], [1, 1]]); assert.deepEqual(t.own.pub().drop[ani], { hp1: [2, 2, 4] });
  assert.match(t.A.at(-1)[5], /반드시, 한 번에 2~4개/); assert.deepEqual(boot(t.db).own.cur('drop', ani + '|hp1'), { one: 1, n: [2, 4] }); boot();
  const t2 = boot(); assert.equal(t2.own.set('drop', [{ key: 'w20|m_shard', v: { one: 2, n: [1, 1] } }], 'o').ok, 1); assert.deepEqual(t2.own.cur('drop', 'w20|m_shard'), { one: 2 }); t2.own.resetAll(['drop'], 'o');
  /* an 강화 주문서 the owner gives keeps the rule of the tables: none for one who stands ten levels above */
  assert.equal(S('w20|scrW', { one: 1 }).ok, 1); assert.equal(many('w20', 'scrW', 200)[1], 200); assert.deepEqual(many('w20', 'scrW', 200, MT.w20.lv + 10), {});
  /* the 루엔 bag of the owner, and one of the two scrolls */
  assert.equal(S('w20|$', { one: 1 }).ok, 1); const j = E.loot({ type: 'w20', lv: 20 }, { lv: 20, ch: 'knight_m' }, 1, seeded(4), wkOf(t))[1]; assert.ok(j >= 8 && j <= 12, j); assert.equal(S('w20|@s', { one: 1 }).ok, 1); assert.ok(many('w20', 'tp_home', 300)[1] > 100 && many('w20', 'tp_rand', 300)[1] > 100);
  assert.equal(t.own.plan('drop', [{ key: 'w20|c_exp', v: { one: 5000 } }]).warn.length, 1); assert.equal(t.own.plan('drop', [{ key: 'w20|m_shard', v: { one: 10 } }]).warn.length, 0); assert.equal(t.own.plan('drop', [{ key: 'w20|scrA', v: { one: 10 } }]).warn.length, 1); assert.equal(t.own.plan('drop', [{ key: 'w20|$', v: { one: 2 } }]).warn.length, 1);
  t.own.resetAll(['drop'], 'o'); assert.equal(OWN.size, 0); assert.equal(snap(), FIRST);
});

test('very often is asked about, a boss may; wrong things are refused', () => {
  const t = boot(), id = Object.keys(IT).find(i => GEARK(i)), w = v => t.own.plan('drop', v);
  assert.equal(w([{ key: 'w20|' + id, v: { one: 99 } }]).warn.length, 1); assert.equal(w([{ key: 'w20|' + id, v: { one: 100 } }]).warn.length, 0); assert.equal(w([{ key: 'boss_goblin|' + id, v: { one: 2 } }]).warn.length, 0);
  const ani = Object.keys(MT).find(k => MT[k].ani); for (const [k, v] of [[ani + '|$', { one: 5 }], ['w20|pixie1', { one: 5 }], ['w20|cp_gob', { one: 5 }], ['w20|' + id, { one: 5, n: [1, 3] }], ['w20|m_iron', { one: 5, n: [3, 1] }], ['w20|m_iron', { one: 5, n: [0, 1] }], ['w20|m_iron', { one: 5, n: [1, 101] }], ['w20|m_iron', { one: 5, n: 3 }], ['w20|gold', { one: 5 }], ['w20|@e', { one: 5 }], ['nope|' + id, { one: 5 }], ['__proto__|' + id, { one: 5 }], ['w20|' + id, { one: 1.5 }], ['w20|' + id, { one: -1 }], ['w20|' + id, { one: '5' }]]) assert.equal(t.own.set('drop', [{ key: k, v }], 'o').err, 'bad_input', k); assert.equal(OWN.size, 0);
});

test('the shipped value changed since: the owner\'s stays, is pointed at, and can be kept or let go', () => {
  const t = boot(), id = Object.keys(IT).find(i => GEARK(i)), key = 'w20|' + id; t.own.set('drop', [{ key, v: { one: 500 } }], 'o'); t.db.d.prepare("UPDATE owner_val SET def = '{\"one\":77}'").run();
  const t2 = boot(t.db); assert.equal(t2.own.list().rows[0].moved, 1); assert.deepEqual(t2.own.cur('drop', key), { one: 500 }); assert.equal(t2.own.seen('drop', [key], 'o').n, 1); assert.equal(t2.own.list().rows[0].moved, 0); assert.equal(boot(t.db).own.list().rows[0].moved, 0); boot();
});

test('shop: never bought back for as much as it costs; made of bought things and sold at a gain is pointed at; the skill page and this one are one price', () => {
  const t = boot(), S = (id, v, k) => t.own.set('shop', [{ key: id, v }], 'o'), cur = id => t.own.cur('shop', id), wpn = E.SHOP_USE && Object.keys(IT).find(i => IT[i].k === 'wpn' && IT[i].pr > 0);
  assert.equal(S(wpn, { on: 1, pr: 500, sv: 500 }).err, 'refused'); assert.equal(S(wpn, { on: 1, pr: 0, sv: 0 }).err, 'bad_input'); assert.equal(S(wpn, { on: 1, pr: 500, sv: 25 }).ok, 1); assert.deepEqual([IT[wpn].pr, IT[wpn].sv], [500, 25]); assert.deepEqual(t.own.pub().shop[wpn], [1, 500, 25]);
  assert.equal(S(wpn, { on: 0, pr: 500, sv: 25 }).ok, 1); assert.equal(IT[wpn].pr, 0); assert.deepEqual(cur(wpn), { on: 0, pr: 500, sv: 25 }, 'its price is remembered');
  const r = E.RCP.find(r => r[0] !== 'off' && IT[r[2]].sv > r[3] && r.slice(4).every(([m]) => IT[m].k === 'mat' && t.own.K.shop.has(m))), mats = [...new Set(r.slice(4).map(m => m[0]))], L = mats.map(m => ({ key: m, v: { on: 1, pr: 1, sv: 0 } })), P = t.own.plan('shop', L); assert.equal(P.err.length, 0); assert.ok(P.warn.some(w => w.startsWith(IT[r[2]].n + ':')), P.warn[0]);
  t.own.set('shop', [{ key: 'm_hide', v: { on: 1, pr: 50, sv: 2 } }], 'o'); assert.ok(E.SHOP_USE.includes('m_hide')); t.own.set('shop', [{ key: 'm_hide', v: null }], 'o'); assert.ok(!E.SHOP_USE.includes('m_hide'));
  const bk = 'bk_knight_k_taunt'; S(bk, { on: 1, pr: 200000, sv: 7000 }); assert.deepEqual(t.skc.pub()['knight:k_taunt'].slice(1), ['shop', 200000]); assert.equal(IT[bk].sv, 7000);
  t.skc.set('knight:k_taunt', { grade: 0, base: 0, shop: 1, price: 6000 }, 'o'); assert.deepEqual(cur(bk), { on: 1, pr: 6000, sv: 5999 }); assert.equal(IT[bk].sv, 5999); assert.equal(t.said.at(-1).shop[bk][1], 6000);
  const t2 = boot(t.db); assert.deepEqual(t2.own.cur('shop', bk), { on: 1, pr: 6000, sv: 5999 }); assert.equal(IT[wpn].pr, 0);
  assert.equal(t2.own.resetAll(['shop', 'drop'], 'o', t2.own.rev).ok, 1); assert.equal(snap(), FIRST); assert.deepEqual(t2.own.list().rows, []);
});

test('a screen from before a restart fits nothing; everything goes back at once however much was set, and what is no longer in the game goes with a word in the record', () => {
  const t = boot(), rev = t.own.rev, ids = Object.keys(IT).filter(i => GEARK(i) && t.own.K.drop.has('w20|' + i)), mobs = Object.keys(MT).filter(k => t.own.K.drop.has(k + '|' + ids[0])), L = []; for (const m of mobs) for (const i of ids) if (L.length < 3000) L.push({ key: m + '|' + i, v: { one: 7777 } });
  assert.equal(t.own.set('drop', L, 'o').err, 'bad_input', 'too long for one'); assert.equal(t.own.set('drop', L.slice(0, 1500), 'o').ok, 1); assert.equal(t.own.set('drop', L.slice(1500), 'o').ok, 1);
  const t2 = boot(t.db); assert.equal(t2.own.set('drop', [L[0]], 'o', rev).err, 'stale'); assert.equal(t2.own.set('drop', [L[0]], 'o', rev + 2).err, 'stale');
  t.db.d.prepare("INSERT INTO owner_val (kind, key, val, def, by, at) VALUES ('drop', 'old_mob|sw_wind', '{\"one\":9}', '{\"one\":0}', 'o', 1)").run(); const t3 = boot(t.db), r = t3.own.resetAll(['drop'], 'o', t3.own.rev); assert.equal(r.ok, 1); assert.equal(r.n, L.length + 1); assert.deepEqual(t3.own.list().rows, []); assert.equal(OWN.size, 0); assert.equal(snap(), FIRST);
  assert.match(t3.A.at(-1)[5], /게임에 없는 1줄/); assert.deepEqual(t3.A.at(-1)[3], [['old_mob|sw_wind', { one: 9 }]]); assert.equal(boot(t.db).own.list().rows.length, 0);
});

test('test gear cannot be handed out; a line that follows the week or a multiplier can be held at the number it has now', () => {
  const t = boot(), V = t.own.K.drop.view(); for (const id of ['bl_test', 'sw_thunder']) { assert.ok(IT[id], id); assert.ok(!V.items[id]); assert.equal(t.own.set('drop', [{ key: 'w20|' + id, v: { one: 5 } }], 'o').err, 'bad_input'); }
  let m, l; for (const x of V.mobs) if ((l = x.L.find(q => q[5] && q[1] > 1 && !q[3]))) { m = x; break; } const key = m.k + '|' + l[0]; assert.equal(t.own.set('drop', [{ key, v: { one: l[1] } }], 'o').n, 1); assert.deepEqual(line(t, m.k, l[0]).slice(1, 4), [l[1], l[2], 1]); t.own.resetAll(['drop'], 'o'); assert.equal(OWN.size, 0);
});

test('the prices of made things: a gain that grows is pointed at again; a book keeps the price it is bought back for, and goes back wholly', () => {
  const t = boot(), K = t.own.K.shop, r = E.RCP.find(r => r[0] !== 'off' && IT[r[2]].sv > r[3] * 0.7 + 5 * r.slice(4).reduce((a, m) => a + m[1], 0) && r.slice(4).every(([m]) => IT[m].k === 'mat' && K.has(m))), mats = [...new Set(r.slice(4).map(m => m[0]))], at = (pr, id) => ({ key: id, v: { on: 1, pr, sv: 0 } });
  assert.equal(t.own.set('shop', mats.map(m => at(3, m)), 'o').ok, 1); const say = pr => t.own.plan('shop', [at(pr, mats[0])]).warn.some(w => w.startsWith(IT[r[2]].n + ':')); assert.equal(say(4), false, 'less of a gain'); assert.equal(say(1), true, 'more of it');
  const bk = 'bk_knight_k_taunt', k = 'knight:k_taunt', v0 = t.own.cur('shop', bk), o = t.skc.of(k).def; t.own.set('shop', [{ key: bk, v: { on: 1, pr: 1000, sv: 200 } }], 'o'); t.skc.set(k, { grade: 0, base: 0, shop: 0, price: 0 }, 'o'); assert.equal(IT[bk].sv, 200, 'as the owner set it');
  assert.equal(t.own.set('shop', [{ key: bk, v: null }], 'o').ok, 1); assert.deepEqual(t.own.cur('shop', bk), v0); t.skc.set(k, { grade: o.grade, base: 1, shop: 0, price: 0 }, 'o'); assert.ok(t.own.list().rows.some(x => x.key === bk)); t.own.set('shop', [{ key: bk, v: null }], 'o'); assert.deepEqual(t.own.cur('shop', bk), v0); assert.equal(t.own.set('shop', [{ key: bk, v: null }], 'o').n, 0);
  t.own.resetAll(['shop', 'drop'], 'o'); assert.equal(snap(), FIRST); assert.deepEqual(t.own.list().rows, []);
});

test('at the counter: another price than the one shown, and nothing is taken until it is asked again', () => {
  const t = boot(), O = new Ops({ now: () => 1e12 }), d = { gold: 1000, bag: [], lv: 5, ch: 'knight_m' }, p0 = IT.hp1.pr; t.own.set('shop', [{ key: 'hp1', v: { on: 1, pr: p0 + 10, sv: 1 } }], 'o');
  for (const a of [{ id: 'hp1', n: 2 }, { id: 'hp1', n: 2, pr: p0 }, { id: 'hp1', n: 2, pr: 'x' }]) assert.deepEqual(O.op_buy(d, a), { err: 'price', id: 'hp1', pr: p0 + 10, sv: 1 }); assert.equal(d.gold, 1000);
  assert.equal(O.op_buy(d, { id: 'hp1', n: 2, pr: p0 + 10 }).r.cost, 2 * (p0 + 10));
  const w = Object.keys(IT).find(i => IT[i].k === 'wpn' && IT[i].sv > 5), s0 = IT[w].sv; d.bag = [{ id: w }]; t.own.set('shop', [{ key: w, v: { ...t.own.cur('shop', w), sv: 3 } }], 'o'); const g = d.gold;
  assert.equal(O.op_sell(d, { c: 'b0', id: w, sell: 1, sv: s0 }).err, 'price'); assert.equal(d.bag.length, 1); assert.equal(O.op_sell(d, { c: 'b0', id: w, sell: 1, sv: 3 }).r.gold, 3); assert.equal(d.gold, g + 3); t.own.resetAll(['shop'], 'o'); assert.equal(snap(), FIRST);
});

test('the control room: a viewer looks, the owner sets; a warning has to be answered', async () => {
  const db = new Db(':memory:'), stats = new Stats({ db, every: 0 }), adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_OTP: '0', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' } }); await adm.boot;
  const o = { db, audit: (...x) => adm.audit(...x) }, tune = new Tune(o), skc = new SkillCfg(o), own = ownAll({ ...o, tune, skc, stats }), api = new Api({ cfg: { NO_WHERE: 1, MAX_PLAYERS: 40 }, db, ipOf: () => '1.2.3.4', stats, tune, skc, own }); new Control({ cfg: api.cfg, db, admin: adm, stats, tune, skc, own, weekly: api.weekly, env: {} });
  const srv = http.createServer((q, s) => { if (!adm.handle(q, s)) { s.writeHead(404); s.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, b, h) => { const r = await fetch(`http://127.0.0.1:${srv.address().port}/admin/api/${p}`, { method: m, headers: { 'content-type': 'application/json', 'x-requested-with': 'draen-admin', ...h }, body: b ? JSON.stringify(b) : undefined }); return { s: r.status, j: await r.json(), h: r.headers }; }, login = async (id, pw) => ({ cookie: (await call('POST', 'login', { id, pw })).h.get('set-cookie').split(';')[0] });
  try { const me = await login('boss_one', 'long-password-1'); await call('POST', 'admins', { id: 'look_only', pw: 'viewer-password-9', role: 'viewer' }, me); const v = await login('look_only', 'viewer-password-9'), id = Object.keys(IT).find(i => GEARK(i)), list = [{ key: 'w20|' + id, v: { one: 50 } }];
    for (const p of ['own', 'own/drop', 'own/shop']) assert.equal((await call('GET', p, null, v)).s, 200, p);
    for (const p of ['own/set', 'own/plan', 'own/keep', 'own/reset']) assert.equal((await call('POST', p, { kind: 'drop', list }, v)).s, 403, p);
    const rev = (await call('GET', 'own', null, me)).j.rev; let r = await call('POST', 'own/set', { kind: 'drop', list, rev }, me); assert.equal(r.s, 409); assert.equal(r.j.err, 'warn');
    assert.equal((await call('POST', 'own/set', { kind: 'drop', list, sure: 1 }, me)).j.err, 'stale'); r = await call('POST', 'own/set', { kind: 'drop', list, rev, sure: 1 }, me); assert.equal(r.s, 200); assert.equal(OWN.get('w20').M.get(id), 50);
    for (const b of [{ kind: { toString: 1 }, list }, { kind: [1], list }, { kinds: [{ toString: 1 }] }]) for (const p of ['own/plan', 'own/set', 'own/keep', 'own/reset']) assert.equal((await call('POST', p, b, me)).s, 400, p);
    for (const kind of ['__proto__', 'nope', undefined]) assert.equal((await call('POST', 'own/set', { kind, list }, me)).s, 400);
    r = await call('POST', 'own/set', { kind: 'shop', list: [{ key: 'hp1', v: { on: 1, pr: 10, sv: 10 } }], rev: r.j.rev }, me); assert.equal(r.s, 400); assert.equal(r.j.err, 'refused'); assert.match(r.j.why[0], /작아야/);
    const L = (await call('GET', 'own', null, me)).j; assert.equal(L.rows.length, 1); assert.equal((await call('POST', 'own/reset', { kinds: ['drop', 'shop'], rev: L.rev }, me)).j.n, 1); assert.equal((await call('GET', 'own/drop', null, v)).j.mobs.length > 100, true);
    assert.ok((await call('GET', 'drops', null, me)).j.rows.length);
  } finally { srv.close(); api.close(); stats.close(); db.close(); }
});

test('how many of one kind are felled in an hour: by the HP it has in the game, also of the big ones', () => {
  const { perHour } = require('../src/owndrop'), { MT } = require('../src/econ'); for (const k of ['w23', 'w13', 'w24']) { const T = MT[k]; assert.equal(perHour(T), perHour({ hp: T.hp, lv: T.lv }), k); }
});

test('a kind of gear set by hand gives a piece on every hit, also where the place of a piece not given out yet is empty', () => {
  const t = boot(), D = E.GD.DPOOL, gap = Object.keys(D).filter(p => D[p].some(i => !IT[i])), type = 'w10'; assert.ok(gap.length > 5);
  for (const p of gap) { if (!t.own.K.drop.has(type + '|@' + p)) continue; assert.equal(t.own.set('drop', [{ key: type + '|@' + p, v: { one: 1 } }], 'o').ok, 1, p); const S = new Set(D[p]), R = seeded(5);
    for (let i = 0; i < 800; i++) assert.ok(E.loot({ type, lv: 10 }, { lv: 10, ch: i % 2 ? 'knight_m' : 'mage_f' }, 1, R, wkOf(t))[0].some(x => S.has(x[0])), p); t.own.resetAll(['drop'], 'o'); }
  assert.equal(snap(), FIRST);
});

test('a skill book: any monster may be given it, as rarely as set; the grade of its skill no longer counts for that line, kept after a restart, and a boss that stands nowhere takes it as well', () => {
  const t = boot(), bk = 'bk_mage_s3', key = 'w10|' + bk, set = (k, one) => t.own.set('drop', [{ key: k, v: one === null ? null : { one } }], 'o'), V = () => t.own.K.drop.view();
  const wk = b => ({ ...wkOf(b), bk: (id, boss) => b.skc.chance(id, boss), auto: (y, R, boss) => b.skc.roll(y, R, 1, MT[y]) }), hits = (b, type, id, n) => { const R = seeded(11), W = wk(b), lv = MT[type].lv; let c = 0; for (let i = 0; i < n; i++) if (E.loot({ type, lv }, { lv, ch: 'mage_m' }, 1, R, W)[0].some(x => x[0] === id)) c++; return c / n; };
  assert.equal(V().items[bk].bk, 1); assert.equal(line(t, 'w10', bk), undefined); assert.equal(hits(t, 'w10', bk, 20000), 0);
  assert.equal(set(key, 200).ok, 1); assert.ok(Math.abs(hits(t, 'w10', bk, 60000) - 1 / 200) < 0.0015); assert.equal(hits(t, 'w12', bk, 5000), 0); assert.deepEqual(t.own.pub().drop, { w10: { [bk]: 1 } });
  t.skc.set('mage:s3', { grade: 4, base: 0, shop: 0, price: 0 }, 'o'); assert.ok(Math.abs(hits(t, 'w10', bk, 60000) - 1 / 200) < 0.0015, 'the grade changes, the line stays'); assert.equal(line(t, 'x_bone_captain', bk)[1], 2000000, 'a line nobody set goes by the grade'); t.skc.reset('mage:s3', 'o');
  for (const n of [200000, 600000, 2000000, 10000000]) { assert.equal(set(key, n).ok, 1); assert.deepEqual(line(t, 'w10', bk).slice(1, 4), [n, 0, 1]); const r = OWN.get('w10').L.find(r => r[0] === bk); assert.equal(r[1], 1 / n);
    for (const [x, yes] of [[1 / n * 0.99, true], [1 / n * 1.01, false]]) assert.equal(E.loot({ type: 'w10', lv: 10 }, { lv: 10, ch: 'mage_m' }, 1, () => x, { p: () => -1, got: null, mul: null, ev: null, bk: (id, b) => t.skc.chance(id, b), auto: null })[0].some(q => q[0] === bk), yes, `1/${n}`); }
  const b2 = boot(t.db); assert.deepEqual(line(b2, 'w10', bk).slice(1, 4), [10000000, 0, 1]); assert.equal(b2.own.list().rows[0].moved, 0);
  const G = 'bk_knight_k_guard', at = 'boss_crypt|' + G; assert.deepEqual(line(b2, 'boss_crypt', G).slice(1, 4), [40, 40, 0]); assert.equal(b2.own.set('drop', [{ key: at, v: { one: 4 } }, { key: 'boss_crypt|' + bk, v: { one: 2 } }], 'o').ok, 1);
  assert.ok(Math.abs(hits(b2, 'boss_crypt', G, 20000) - 0.25) < 0.02); assert.ok(Math.abs(hits(b2, 'boss_crypt', bk, 20000) - 0.5) < 0.02); assert.equal(b2.own.set('drop', [{ key: at, v: { one: 0 } }], 'o').ok, 1); assert.equal(hits(b2, 'boss_crypt', G, 5000), 0);
  b2.own.resetAll(['drop'], 'o'); assert.equal(OWN.size, 0); assert.equal(snap(), FIRST);
});

test('a skill book of a given skill is not handed out; one with an automatic place gives way to the line that is set', () => {
  const t = boot(), g = Object.keys(IT).find(i => /^bk_/.test(i) && t.skc.chance(i, false) === 0), P = t.own.plan('drop', [{ key: 'w10|' + g, v: { one: 50 } }]); assert.match(P.err[0], /기본 제공/); assert.equal(t.own.set('drop', [{ key: 'w10|' + g, v: { one: 50 } }], 'o').err, 'refused'); assert.equal(t.own.K.drop.view().items[g].given, 1);
  const key = 'archer:a_roll', bk = 'bk_archer_a_roll'; t.skc.set(key, { grade: 0, base: 0, shop: 0, price: 0 }, 'o'); const type = Object.keys(t.skc.auto).find(k => t.skc.auto[k].some(a => a[0] === bk) && !MT[k].boss && t.own.K.drop.has(k + '|' + bk)); assert.ok(type); assert.deepEqual(line(t, type, bk).slice(1, 4), [20000, 20000, 0]);
  const wk = { p: () => -1, got: null, mul: null, ev: null, bk: (i, b) => t.skc.chance(i, b), auto: () => bk }, got = () => E.loot({ type, lv: 1 }, { lv: 1, ch: 'archer_m' }, 1, () => 0.999, wk)[0].some(x => x[0] === bk); assert.equal(got(), true); t.own.set('drop', [{ key: type + '|' + bk, v: { one: 0 } }], 'o'); assert.equal(got(), false); assert.equal(line(t, type, bk)[1], 0);
  t.own.resetAll(['drop'], 'o'); t.skc.reset(key, 'o'); assert.equal(snap(), FIRST);
});

test('a boss that stands in no world yet is named nowhere in the control room; once it stands there it is', () => {
  const t = boot(), W = JSON.parse(require('fs').readFileSync(require('path').join(__dirname, '../../rpg/world/world.json'), 'utf8')), N = MT.boss_mantipus.name, K = t.own.K, see = w => { K.drop.world = K.mob.world = K.mname.world = () => w; return [K.drop.view(), K.mob.view(), K.mname.view(), t.skc.list ? t.skc.list() : t.skc.view()].map(v => JSON.stringify(v).includes(N)); };
  assert.deepEqual(see(W), [false, false, false, false]); assert.deepEqual(see({ ...W, bosses: [['boss_mantipus', 0, 0]] }), [true, true, true, false]); assert.ok(K.drop.view().mobs.length > 100);
});

test('where a book comes from, on the page of the skills: as things are, with what was set by hand', () => {
  const t = boot(), P = k => t.skc.view().skills.find(s => s.key === k).places, set = (type, bk, one) => assert.equal(t.own.set('drop', [{ key: type + '|' + bk, v: one === null ? null : { one } }], 'o').ok, 1, type + ' ' + bk), names = k => P(k).map(p => p.n);
  // the same as the page of the drops, for every book: a monster is named when a line of it gives the book, whoever set it
  const same = () => { const V = t.own.K.drop.view(); for (const s of t.skc.view().skills) { const bk = (t.skc.of(s.key) || {}).bk; if (!bk) continue; if (s.far) { assert.ok(s.places.length === 1 && s.places[0].lb, s.key); assert.ok(!V.mobs.some(m => m.L.some(l => l[0] === bk && l[1] > 0)), s.key + ': no line of a monster gives it'); continue; } const want = s.base ? [] : V.mobs.filter(m => m.L.some(l => l[0] === bk && l[1] > 0)).map(m => m.n + m.boss); assert.deepEqual(s.places.map(p => p.n + p.boss).sort(), [...new Set(want)].sort(), s.key); } };
  const first = JSON.stringify(t.skc.view().skills.map(s => s.places)); same();
  // a line of a table: a number of one's own keeps the monster there, once; 0 takes it away; another monster is added
  const bk = 'bk_mage_s3', k = 'mage:s3'; const c0 = 'x_bone_captain', B0 = MT.boss_kobold.name; assert.deepEqual(names(k), [MT[c0].name, B0]); set(c0, bk, 300); assert.deepEqual(names(k), [MT[c0].name, B0]); same(); set(c0, bk, 0); assert.deepEqual(names(k), [B0]); set('w10', bk, 50); set('boss_crypt', bk, 2); same();
  assert.deepEqual(P(k).map(p => [p.n, p.boss, p.wk]), [[B0, 1, 0], [MT.w10.name, 0, 0], [MT.boss_crypt.name, 1, 0]]);
  // a line of the week set by hand is of the week no more
  const wk = t.skc.view().skills.find(s => s.places.some(p => p.wk)), wb = t.skc.of(wk.key).bk, wt = t.own.K.drop.view().mobs.find(m => m.L.some(l => l[0] === wb && l[4])); assert.equal(P(wk.key).find(p => p.n === wt.n).wk, 1); for (const m of t.own.K.drop.view().mobs) if (m.n === wt.n && m.L.some(l => l[0] === wb)) set(m.k, wb, 500); assert.equal(P(wk.key).find(p => p.n === wt.n).wk, 0); same();
  // a book of the shop drops nowhere until a line of it is set; the book of a given skill nowhere, whatever is set
  const sb = 'bk_knight_k_taunt', sk = 'knight:k_taunt'; assert.deepEqual(P(sk), []); set('w10', sb, 70); assert.deepEqual(P(sk).map(p => p.n), [MT.w10.name]); same(); t.skc.set(sk, { grade: 0, base: 1, shop: 0, price: 0 }, 'o'); assert.deepEqual(P(sk), []); same();
  // automatic places: one taken away, one added; two monsters of one name are one entry, there as long as one of them gives it
  t.skc.set(sk, { grade: 0, base: 0, shop: 0, price: 0 }, 'o'); same(); const au = Object.keys(t.skc.auto).filter(q => t.skc.auto[q].some(a => a[0] === sb)), tw = au.find(q => au.some(r => r !== q && MT[r].name === MT[q].name)), all = au.filter(q => MT[q].name === MT[tw].name), one = au.find(q => au.filter(r => MT[r].name === MT[q].name).length === 1);
  assert.ok(all.length > 1); assert.equal(names(sk).filter(n => n === MT[tw].name).length, 1); set(all[0], sb, 0); assert.ok(names(sk).includes(MT[tw].name)); for (const q of all.slice(1)) set(q, sb, 0); assert.ok(!names(sk).includes(MT[tw].name)); set(one, sb, 0); assert.ok(!names(sk).includes(MT[one].name)); set('w70', sb, 9); assert.ok(names(sk).includes(MT.w70.name)); same();
  // a boss with skills of its own is named only while it stands in the world
  const N = Object.keys(GD.TECH)[0]; set(N, bk, 3); t.live.terrain = { world: { zones: [], bosses: [] } }; assert.ok(!names(k).includes(MT[N].name)); same(); t.live.terrain.world.bosses = [[N, 0, 0]]; assert.ok(names(k).includes(MT[N].name)); same(); delete t.live.terrain;
  // all taken back: as at first
  for (const kind of ['drop']) for (const key of [...t.own.m[kind].keys()]) assert.equal(t.own.set(kind, [{ key, v: null }], 'o').ok, 1); t.skc.reset(sk, 'o'); assert.equal(JSON.stringify(t.skc.view().skills.map(s => s.places)), first);
});
test('백과사전: empty at first; what the owner puts on it goes to the game in that order, is kept after a restart, and a thing no longer in the game falls out', () => {
  const t = boot(), K = 'codex', set = (l, r) => t.own.set(K, [{ key: 'items', v: l && { l } }], 'o', r === undefined ? t.own.rev : r); assert.deepEqual(t.own.pub().codex, []); assert.deepEqual(t.own.list().rows, []);
  const V = t.own.K.codex.view(); assert.ok(Object.keys(V.items).length > 200); for (const i in V.items) { assert.notEqual(i[0], '@'); assert.ok(V.items[i].n && V.items[i].c[0] !== 'pool', i); } for (const i of ['$', 'gold', 'pixie1', 'bl_test', ...(GD.HOLD || [])]) assert.ok(!V.items[i], i);
  assert.equal(set(['bw_app', 'hp1', 'sw_app']).ok, 1); assert.deepEqual(t.said.pop().codex, ['bw_app', 'hp1', 'sw_app']); assert.equal(set(['hp1', 'bw_app', 'sw_app']).ok, 1); assert.deepEqual(t.own.pub().codex, ['hp1', 'bw_app', 'sw_app']); assert.equal(set(['hp1', 'bw_app', 'sw_app']).n, 0);
  for (const bad of [['hp1', 'hp1'], ['nothing'], ['@w1'], ['$'], [1], ['__proto__'], 'hp1', Array(2001).fill('hp1')]) assert.equal(set(bad).err, 'bad_input', String(bad).slice(0, 40)); assert.equal(set(['hp1'], 0).err, 'stale');
  const R = t.own.list().rows; assert.equal(R.length, 1); assert.match(R[0].say, /3가지/); assert.equal(R[0].moved, 0);
  /* the ones something was set of are marked for the page that picks them */ t.own.set('iname', [{ key: 'm_iron', v: { n: '쇳돌' } }], 'o', t.own.rev); t.own.set('drop', [{ key: 'w01|hp2', v: { one: 9 } }], 'o', t.own.rev); const v = t.own.K.codex.view().items; assert.equal(v.m_iron.set, 1); assert.equal(v.m_iron.n, '쇳돌'); assert.equal(v.hp2.set, 1); assert.equal(v.sw_app.set, undefined); t.own.resetAll(['iname', 'drop'], 'o');
  t.db.d.prepare('UPDATE owner_val SET val = ? WHERE kind = ?').run('{"l":["hp1","gone_thing","sw_app"]}', K); const u = boot(t.db); assert.deepEqual(u.own.pub().codex, ['hp1', 'sw_app']); assert.equal(u.own.resetAll([K], 'o').ok, 1); assert.deepEqual(u.own.pub().codex, []); assert.deepEqual(boot(t.db).own.pub().codex, []);
});
