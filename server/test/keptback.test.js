'use strict';
// Gear kept back (index.html HOLD), the daggers until there is a class that uses them and four of the highest grade until their own way is open: it comes from nowhere, on the page and on the server, and what somebody has of it stays theirs
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page'), { Db } = require('../src/db'), { SkillCfg } = require('../src/skillcfg'), { Tune } = require('../src/tune'), { ownAll } = require('../src/ownall'), { Ops } = require('../src/ops'), E = require('../src/econ'), { seeded } = require('./helpers');
const { GD, IT, MT } = E, H = GD.HOLD, TOP = ['sw_seria', 'bw_orc', 'st_spirit', 'ar_oath'], DG = H.filter(i => !TOP.includes(i)), P = page(), get = s => JSON.parse(P.ev(`JSON.stringify(${s})`));
const find = (o, p, out) => { if (typeof o === 'string') { if (H.includes(o)) out.push(p); } else if (o && typeof o === 'object') for (const k in o) { if (H.includes(k)) out.push(p + '.' + k); find(o[k], p + '.' + k, out); } return out; };
const own = db => { const o = { db: db || new Db(':memory:'), now: () => 1e12, audit: () => {} }, tune = new Tune(o), skc = new SkillCfg(o); return { db: o.db, own: ownAll({ ...o, tune, skc, live: { ownSay: () => {} } }) }; };

test('kept back: every dagger, no weapon a class of today uses, and the page and the server have one list and the same tables', () => {
  assert.deepEqual(get('[...HOLD]'), H); assert.deepEqual(Object.keys(IT).filter(i => IT[i].k === 'wpn' && IT[i].wt === 'dg').sort(), DG.slice().sort()); assert.deepEqual(H.filter(i => TOP.includes(i)), TOP);
  const can = i => [['knight'], ['archer'], ['archer', 'd'], ['mage']].some(([c, j]) => E.canWear(IT[i], c, j)); for (const i in IT) if (IT[i].k === 'wpn') assert.equal(can(i), !DG.includes(i), i);
  for (const k of ['DROP', 'BOSSDROP', 'DPOOL', 'XDROP', 'RCP']) assert.deepEqual(get(k), GD[k], k); for (const i of H) assert.equal(get(`IT.${i}.pr || 0`), 0, i); });
test('kept back: in no table that gives a thing', () => {
  const seen = []; for (const k in GD) if (!['IT', 'GR', 'HOLD', 'RCP'].includes(k)) find(GD[k], k, seen); assert.deepEqual(seen, []); for (const r of GD.RCP) if (H.includes(r[2])) assert.equal(r[0], 'off');
  for (const i of H) assert.equal(IT[i].pr, 0); for (const w of ['KIT', 'KIT_NET', 'CSP', 'SHOP_USE']) assert.deepEqual(find(get(`typeof ${w} === 'undefined' ? 0 : ${w}`), w, []), [], w); });
test('kept back: no monster gives one however often it falls, and an empty place in a pool gives nothing at all', () => {
  const R = seeded(7), wk = { p: () => -1, got: null, mul: () => 400, ev: () => 400, bk: null, auto: null }; let n = 0; for (const type in MT) if (MT[type].name) for (const ch of ['knight_m', 'mage_f']) for (let i = 0; i < 60; i++) for (const [id] of E.loot({ type, lv: MT[type].lv }, { lv: MT[type].lv, ch }, 1, R, wk)[0]) { n++; assert.ok(IT[id] && !H.includes(id), type + ' ' + id); }
  assert.ok(n > 20000, String(n)); assert.equal(Object.values(GD.DPOOL).flat().filter(i => !i).length, 34); });
test('kept back: neither bought nor made; what one has is sold for what it was', () => {
  const O = new Ops({ R: () => 0.5, now: () => 0 }), d = { ch: 'knight_m', lv: 40, gold: 1e7, bag: H.map(id => ({ id, en: 1 })), eq: {}, pot: 0 };
  for (const id of H) assert.equal(O.run('buy', d, { id, n: 1 }).err, 'not_sold', id); GD.RCP.forEach((r, i) => { if (H.includes(r[2])) assert.equal(O.run('craft', d, { i }).err, 'bad_recipe'); });
  assert.deepEqual(H.map(i => IT[i].sv), [12, 250, 2000, 500, 850, 4400, 6600, 850, 8000]); assert.equal(d.bag.length, 9); const r = O.op_sell(d, { c: 'b2', id: 'dg_steel', sell: 1, sv: 2000 }); assert.ok(!r.err, JSON.stringify(r)); assert.equal(d.gold, 1e7 + 2000); assert.ok(!d.bag.some(b => b && b.id === 'dg_steel')); });
test('kept back: the control room neither gives one to a monster nor puts one on sale, also not by a line from before', () => {
  let t = own(); const V = t.own.K.drop.view(); for (const i of H) { assert.ok(!V.items[i], i); assert.ok(!Object.values(V.pools).flat().includes(i)); assert.equal(t.own.set('drop', [{ key: 'gob|' + i, v: { one: 1 } }], 'me').err, 'bad_input'); const r = t.own.set('shop', [{ key: i, v: { on: 1, pr: 99999, sv: 1 } }], 'me'); assert.equal(r.err, 'refused'); assert.equal(IT[i].pr, 0); }
  const put = t.db.d.prepare('INSERT INTO owner_val (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?)'); put.run('drop', 'gob|dg_gob', '{"one":1}', '{"one":300}', 'me', 1); put.run('shop', 'dg_app', '{"on":1,"pr":700,"sv":20}', '{"on":1,"pr":600,"sv":12}', 'me', 1);
  t = own(t.db); assert.equal(IT.dg_app.pr, 0); assert.equal(IT.dg_app.sv, 20); assert.ok(!E.OWN.has('gob') || !E.OWN.get('gob').M.has('dg_gob')); const R = seeded(3); for (let i = 0; i < 3000; i++) assert.ok(!E.loot({ type: 'gob', lv: 5 }, { lv: 5, ch: 'knight_m' }, 1, R)[0].some(x => H.includes(x[0]))); own(); assert.equal(IT.dg_app.sv, 12); });
test('kept back: the page finds no way to one: the shop, the market of made-up sellers and the rolls', () => {
  for (const i of H) assert.equal(P.ev(`canGet('${i}')`), false, i); assert.ok(!get('mkPool()').some(i => H.includes(i) || !i)); assert.ok(!P.ev("SHOP.tab = 'wpn'; shopHtml()").includes('단검'));
  assert.equal(P.ev(`(() => { let n = 0; for (const t in MT) if (MT[t].name && !/^pet/.test(t)) for (let i = 0; i < 60; i++) for (const [id] of loot({ type: t, x: 0, z: 0 })[0] || []) if (HOLD.has(id) || !IT[id]) n++; return n; })()`), 0); });
