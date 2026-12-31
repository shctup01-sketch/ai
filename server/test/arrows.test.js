'use strict';
// 화살 (V416): a ranger shoots an arrow of the bag with every shot; what the shop and the smith give; and the recipes the owner sets (own/craft)
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), E = require('../src/econ'), { GD, IT, RCP } = E, { Ops } = require('../src/ops'), { Db } = require('../src/db'), { cleanup } = require('../src/legacy'), { ownAll } = require('../src/ownall'), { WHO } = require('../src/owncraft');
const ops = () => new Ops({ R: () => 0.5, now: () => 0 }), mk = o => Object.assign({ ch: 'archer_m', gold: 1e6, lv: 10, bag: [], eq: {} }, o), n = (d, id) => E.have(d, id);

test('the shop sells a sheaf of a hundred for one price, and never makes 루엔 of them', () => {
  assert.deepEqual(['arw', 'arw_s', 'arw_t'].map(i => [IT[i].ar, IT[i].aud || 0, IT[i].lot, IT[i].pr, IT[i].sv]), [[[1, 2], 0, 100, 20, 0], [[1, 2], 20, 100, 0, 0], [[1, 5], 0, 100, 0, 0]]);
  const d = mk(), O = ops(); let r = O.run('buy', d, { id: 'arw', n: 1, pr: 20 }); assert.deepEqual(r.r, { id: 'arw', n: 100, cost: 20 }); r = O.run('buy', d, { id: 'arw', n: 10, pr: 20 }); assert.equal(n(d, 'arw'), 1100); assert.equal(d.gold, 1e6 - 220);
  assert.equal(O.run('buy', d, { id: 'arw_s', n: 1, pr: 0 }).err, 'not_sold'); assert.equal(O.run('sell', d, { c: 'b0', id: 'arw', n: 100, sell: 1, sv: 0 }).r.gold, 0); });

test('the smith makes a thousand at a time, and a page that shows an older recipe is told so', () => {
  const O = ops(), i = RCP.findIndex(r => r.k === 'arw_s'), r = RCP[i], d = mk({ bag: [{ id: 'm_silver', n: 40 }, { id: 'm_wood', n: 30 }] }); assert.deepEqual([r[0], r[2], r.n, r[3]], ['smith', 'arw_s', 1000, 1000]);
  assert.deepEqual(O.run('craft', d, { k: 'arw_s', q: 1, s: E.rcSig(r) }).r, { id: 'arw_s', n: 1000, fee: 1000 }); assert.deepEqual(O.run('craft', d, { k: 'arw_s', q: 10, s: E.rcSig(r) }).r, { id: 'arw_s', n: 10000, fee: 10000 });
  assert.deepEqual([n(d, 'arw_s'), n(d, 'm_silver'), n(d, 'm_wood'), d.gold], [11000, 7, 8, 1e6 - 11000]); assert.equal(O.run('craft', d, { k: 'arw_s', q: 10, s: E.rcSig(r) }).err, 'mats');
  assert.equal(O.run('craft', d, { k: 'arw_s', q: 1, s: 'smith|arw_s|1|1' }).err, 'recipe'); assert.equal(O.run('craft', d, { k: 'nothing', s: '' }).err, 'recipe'); assert.equal(n(d, 'arw_s'), 11000);
  assert.equal(O.run('craft', d, { i }).r.n, 1000, 'a page from before asks by the place in the list'); });

test('a ranger begins with arrows, one from before gets as many once, and nobody else', () => {
  assert.equal(n(E.fresh({ nm: 'a' }, 'archer_f'), 'arw'), GD.ARW0); for (const c of ['knight_m', 'mage_f', 'druid_m']) assert.equal(n(E.fresh({ nm: 'a' }, c), 'arw'), 0, c);
  const db = new Db(':memory:'), d = db.d; d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  const put = (cid, ch, data) => d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, 'acc1', 'draen', ?, ?, ?, 1, ?, 1, 1)").run(cid, cid, cid, ch, JSON.stringify(data)), of = c => JSON.parse(db.char(c).data);
  put('r1', 'archer_f', mk({ ch: 'archer_f', eq: { wpn: { id: 'bw_app', en: 0 } }, _sv: { gs: 7 } })); put('r2', 'archer_m', E.fresh({ nm: 'b' }, 'archer_m')); put('d1', 'archer_m', mk({ job: 'd' })); put('d2', 'druid_f', mk({ ch: 'druid_f' })); put('k1', 'knight_m', mk({ ch: 'knight_m' }));
  assert.equal(cleanup(db).arrows, 1); assert.deepEqual(['r1', 'r2', 'd1', 'd2', 'k1'].map(c => n(of(c), 'arw')), [2000, 2000, 0, 0, 0]); assert.equal(of('r1')._sv.gs, 8, 'an older copy left open does not write over it'); assert.equal(cleanup(db).arrows, undefined); assert.equal(n(of('r1'), 'arw'), 2000); });

test('the names the control room gives the people of the towns are the game\'s own', { skip: !fs.existsSync(path.join(__dirname, '../../rpg/npcs/npcs.json')) }, () => { const J = JSON.parse(fs.readFileSync(path.join(__dirname, '../../rpg/npcs/npcs.json'), 'utf8')); for (const k in WHO) assert.equal(WHO[k], J[k].name, k); });

const P = page(), ev = P.ev;
test('the page: which arrow flies, when none does, and what it adds', () => { const A = page({ search: '?play=archer_m' }).ev; assert.equal(A('CID'), 'archer');
  const set = (wpn, bag, arw) => A(`(() => { S.bag = ${JSON.stringify(bag)}; S.eq = ${wpn ? `{ wpn: { id: '${wpn}', en: 0 } }` : '{}'}; S.arw = '${arw || ''}'; P.arN = ''; AUTOQ = 0; arSaid = -9; clock = 100; ST = stats(); })()`), three = [{ id: 'arw_t', n: 2 }, { id: 'arw_s', n: 5 }, { id: 'arw', n: 1 }];
  set('bw_app', []); assert.equal(A('arNone()'), '화살이 없습니다'); assert.equal(A('arReady()'), false); set('', three); assert.equal(A('arNone()'), '활을 들어야 쏠 수 있습니다'); set('bw_siren', []); assert.equal(A('arNone()'), ''); A('arSpend()'); assert.equal(A('P.arN'), '');
  set('bw_app', three, 'arw_t'); assert.equal(A('arReady()'), true); for (const [f, left] of [['arw_t', 1], ['arw_t', 0], ['arw', 0], ['arw_s', 4]]) { A('arSpend()'); assert.equal(A('P.arN'), f); assert.equal(A(`have('${f}')`), left); }
  /* what flies adds its own numbers, and the silver one a fifth against the undead */
  const dice = id => { A(`P.arN = '${id}'`); const o = new Set(); for (let i = 0; i < 400; i++) o.add(A('arHit({}, false)')); return [Math.min(...o), Math.max(...o)]; }; assert.deepEqual([dice('arw'), dice('arw_s'), dice('arw_t')], [[1, 2], [1, 2], [1, 5]]); assert.equal(A("P.arN = 'arw_t', arHit({}, true)"), 5);
  const mean = (id, sil) => { A(`P.arN = '${id}'`); let s = 0; const m = `{ type: '__t', kind: 'wolf', lv: 10 }`; A(`MT.__t = { ...MT.w01, sil: ${sil}, elt: 0, ac: 10 }`); for (let i = 0; i < 3000; i++) s += A(`(() => { const r = dmgRoll(${m}, ''); return r.crit ? r.v / 1.5 : r.v; })()`); return s / 3000; }, a = mean('arw_s', 1) / mean('arw', 1), b = mean('arw_s', 0) / mean('arw', 0);
  assert.ok(a > 1.12 && a < 1.28, 'undead ' + a); assert.ok(b > 0.95 && b < 1.05, 'others ' + b); });
test('the page gives a recipe the name, the number and the line the server gives it', () => {
  assert.deepEqual(JSON.parse(ev('JSON.stringify(RCP.map(r => [r.k, r.n, rcSig(r)]))')), RCP.map(r => [r.k, r.n, E.rcSig(r)])); });

// ---- the owner's recipes
const boot = () => ownAll({ db: new Db(':memory:'), now: () => 1, live: { ownSay: () => { } } }), val = (own, k) => own.cur('craft', k), rec = k => RCP.find(r => r.k === k), first = JSON.stringify(RCP.map(r => [r.k, r.n, r]));
const same = () => JSON.stringify(RCP.map(r => [r.k, r.n, r])) === first;

test('제작: what is changed counts at once here and on the page, and goes back to what it was', () => {
  const own = boot(); assert.ok(same()); assert.deepEqual(own.pub().craft, {}); const v = { ...val(own, 'arw_t'), who: 'merchant', fee: 700, n: 500, m: [['m_iron', 2], ['m_wood', 1]] };
  let r = own.set('craft', [{ key: 'arw_t', v }], 'o'); assert.equal(r.n, 1); assert.deepEqual([...rec('arw_t')], ['merchant', '', 'arw_t', 700, ['m_iron', 2], ['m_wood', 1]]); assert.equal(rec('arw_t').n, 500);
  own.set('craft', [{ key: 'x1', v: { on: 1, who: 'tailor', out: 'm_hstone', n: 2, fee: 90, m: [['m_mstone', 9]] } }, { key: 'x2', v: { on: 0, who: 'tailor', out: 'm_mstone', n: 1, fee: 90, m: [['m_shard', 9]] } }], 'o'); assert.equal(RCP[RCP.length - 1].k, 'x1');
  const d = mk({ bag: [{ id: 'm_mstone', n: 20 }] }), O = ops(); assert.deepEqual(O.run('craft', d, { k: 'x1', q: 2, s: E.rcSig(rec('x1')) }).r, { id: 'm_hstone', n: 4, fee: 180 }); assert.equal(n(d, 'm_mstone'), 2); assert.equal(O.run('craft', d, { k: 'x2', q: 1, s: '' }).err, 'recipe');
  /* the page lays the same over its own list */
  const pub = own.pub().craft; assert.deepEqual(Object.keys(pub).sort(), ['arw_t', 'x1']); const now = () => JSON.parse(ev('JSON.stringify(RCP.map(r => [r.k, r.n, rcSig(r)]))')); ev(`ownCraft(${JSON.stringify(pub)})`); assert.deepEqual(now(), RCP.map(r => [r.k, r.n, E.rcSig(r)]));
  assert.equal(ev("RCP.filter(r => r[0] === 'merchant').length"), 1);
  const V = own.K.craft.view(); assert.equal(V.free, 3); assert.deepEqual(V.list.filter(x => x.x).map(x => x.k), ['x1', 'x2']); assert.ok(V.items.arw && V.items.m_iron.mt && !V.items.dg_app);
  own.resetAll(['craft'], 'o'); assert.ok(same()); ev('ownCraft({})'); assert.deepEqual(now(), RCP.map(r => [r.k, r.n, E.rcSig(r)])); });

test('제작: what may not be, and what is pointed at', () => {
  const own = boot(), K = own.K.craft, v = val(own, 'arw_s'), bad = x => own.plan('craft', [{ key: 'arw_s', v: { ...v, ...x } }]).bad, plan = (key, x) => own.plan('craft', [{ key, v: { on: 1, who: 'smith', n: 1, fee: 0, ...x } }]);
  for (const x of [{ who: 'nobody' }, { who: 'toString' }, { n: 0 }, { n: 1.5 }, { fee: -1 }, { fee: '5' }, { m: [] }, { m: [['m_wood', 0]] }, { m: [['m_wood', 1], ['m_wood', 2]] }, { m: [['arw_s', 1]] }, { m: [['sw_app', 1]] }, { m: [['$', 1]] }, { m: [['@w1', 1]] }, { m: [['constructor', 1]] }, { out: 'arw' }, { m: Array.from({ length: 9 }, (_, i) => ['m_wood' + i, 1]) }]) assert.equal(bad(x), 1, JSON.stringify(x));
  for (const k of ['x0', 'x501', 'x', 'dg_frost', 'st_silver', 'nothing']) assert.equal(K.has(k), false, k); assert.ok(K.has('st_silver.2') && K.has('m_hstone') && K.has('x500'));
  assert.equal(plan('x1', { out: 'sw_app', n: 2, m: [['m_wood', 1]] }).bad, 1, 'gear comes one at a time'); assert.equal(plan('x1', { out: 'nothing', m: [['m_wood', 1]] }).bad, 1);
  assert.equal(plan('x1', { out: 'dg_app', m: [['m_wood', 1]] }).bad, 1, 'what is kept back is not made'); assert.match(plan('x1', { who: 'irene', out: 'arw', m: [['m_wood', 1]] }).err.join(), /마을에 없어요/);
  assert.deepEqual(val(own, 'm_hstone').on, 0); assert.deepEqual(own.plan('craft', [{ key: 'm_hstone', v: { ...val(own, 'm_hstone'), on: 1 } }]).err, []);
  /* a thing that comes back as more of itself */
  own.set('craft', [{ key: 'x1', v: { on: 1, who: 'smith', out: 'm_mstone', n: 6, fee: 0, m: [['m_hstone', 1]] } }], 'o'); assert.match(own.plan('craft', [{ key: 'm_hstone', v: { ...val(own, 'm_hstone'), on: 1 } }]).warn.join(), /늘어나요/);
  assert.doesNotMatch(own.plan('craft', [{ key: 'm_hstone', v: { ...val(own, 'm_hstone'), on: 1, m: [['m_mstone', 6]] } }]).warn.join(), /늘어나요/);
  /* bought, made and sold with a gain */
  own.set('shop', [{ key: 'm_wood', v: { on: 1, pr: 10, sv: 1 } }], 'o'); assert.match(plan('x2', { out: 'm_iron', n: 100, m: [['m_wood', 1]] }).warn.join(), /루엔이 남아요/); own.resetAll(['craft', 'shop'], 'o'); assert.ok(same());
  /* worth more at the shop than its materials, though they must be hunted for: said once, and not of what brings nothing */
  const gain = fee => plan('x1', { out: 'sw_miner', fee, m: [['m_silver', 1]] }).warn.join(), sv = k => own.cur('shop', k).sv; assert.match(gain(0), new RegExp(`되파는 쪽이 한 번에 ${sv('sw_miner') - sv('m_silver')} 루엔 더`)); assert.equal(gain(sv('sw_miner') - sv('m_silver')), '');
  assert.deepEqual(own.plan('craft', RCP.filter(r => K.has(r.k) && r[0] !== 'off').map(r => ({ key: r.k, v: { ...val(own, r.k), fee: Math.max(0, val(own, r.k).fee - 1) } }))).warn.filter(w => /되파는/.test(w)), [], 'nothing of the game as shipped'); });

test('화살의 능력치: the owner sets what they add, for those who have some too', () => {
  const own = boot(), v = own.cur('item', 'arw_t'); assert.deepEqual(v, { lo: 1, hi: 5, aud: 0 }); own.set('item', [{ key: 'arw_t', v: { lo: 3, hi: 9, aud: 50 } }], 'o'); assert.deepEqual([IT.arw_t.ar, IT.arw_t.aud], [[3, 9], 50]); assert.ok(E.ITX.v.dmg > 0);
  ev(`ownItems(${JSON.stringify(own.pub().item)})`); assert.deepEqual(JSON.parse(ev('JSON.stringify([IT.arw_t.ar, IT.arw_t.aud])')), [[3, 9], 50]); assert.ok(own.plan('item', [{ key: 'arw_t', v: { lo: 9, hi: 3, aud: 0 } }]).bad); assert.ok(own.plan('item', [{ key: 'arw_t', v: { lo: 1, hi: 5, aud: 0, crit: 5 } }]).bad);
  own.resetAll(['item'], 'o'); ev('ownItems({})'); assert.deepEqual([IT.arw_t.ar, IT.arw_t.aud || 0, E.ITX.v], [[1, 5], 0, null]); assert.deepEqual(JSON.parse(ev('JSON.stringify(IT.arw_t.ar)')), [1, 5]);
  /* a sheaf is never bought back for as much as it costs */
  assert.match(own.plan('shop', [{ key: 'arw', v: { on: 1, pr: 20, sv: 1 } }]).err.join(), /100개를 되팔면/); assert.deepEqual(own.plan('shop', [{ key: 'arw', v: { on: 1, pr: 200, sv: 1 } }]).err, []); });

test('a recipe handed to another person: the button and its way back open the workshop, not the exchange', () => {
  const h = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'), m = h.match(/else if \(\/(\^mk[^\n]*?)\/\.test\(k\)\) mkAct\(k\)/), r = new RegExp(m[1]);
  for (const k of ['mkat_', 'mkat_merchant', 'mkat_smith']) assert.equal(r.test(k), false, k); for (const k of ['mkgo', 'mkt_buy', 'mkq']) assert.equal(r.test(k), true, k); assert.ok(h.includes("else if (k.startsWith('mkat_')) openDlg("));
});

test('every kind of arrow can change hands, though the shop buys none of the made ones back', () => {
  const { tradable } = require('../src/market'); for (const id of ['arw', 'arw_s', 'arw_t']) assert.equal(tradable(id), true, id);
});
