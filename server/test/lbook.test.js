'use strict';
// 전설 기술서: 네 책이 저마다 한 몬스터에게서만, 모두 합쳐 서버 전체에서 한 주에 한두 권. 사람이 몇 명이든 같다.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Ops } = require('../src/ops');
const { Api } = require('../src/api');
const { Admin } = require('../src/admin');
const { Control } = require('../src/control');
const { Tickets } = require('../src/tickets');
const { SkillCfg } = require('../src/skillcfg');
const { Legend, week, start, N0: LG0 } = require('../src/legend');
const { Lbook, OwnLbook, N0 } = require('../src/lbook');
const { ownAll } = require('../src/ownall');
const E = require('../src/econ');
const { seeded } = require('./helpers');
const { IT, MT } = E, WEEK = 7 * 86400e3, W0 = 2900, T0 = start(W0), BKS = N0.L.map(r => r[0]), MOBS = N0.L.map(r => r[1]), NAMES = ['체인 바인드', '스틸 애로우', '헤이스트', '야성의 축복'];
const ALL4 = Object.assign({}, N0, { lo: 4, hi: 4 }), mk = lv => ({ ch: 'knight_m', lv: lv || 25, exp: 0, gold: 0, bag: [], _sv: {} });

// one server: the operations, its tickets, and both records upon one database. o.R: the luck of the books; o.v: what is set
function game(o = {}) { let now = o.now || T0 + 3600e3; const clock = () => now, db = o.db || new Db(':memory:'), said = [], S = { v: o.v || N0 }, TK = new Tickets(clock), O = new Ops({ where: null, tickets: TK, R: o.OR || seeded(4), now: clock }), zoneAt = x => x < 0 ? { n: '바람결 초원' } : { n: '하르벤 들길' };
  const G = O.legend = new Legend({ db, now: clock, R: () => 0.5, set: () => LG0, zoneAt, say: (srv, id) => said.push([srv, id]) }), L = O.lbook = new Lbook({ db, legend: G, now: clock, R: o.R || (() => 0), set: () => S.v, zoneAt });
  const kill = (d, type, c, at, tk) => { const r = O.run('kill', d, { k: [{ tk: TK.add(c || 'p1', Object.assign({ t: type, e: 0, x: at === undefined ? 5 : at, z: 5, id: 1 }, tk)) }] }, { cid: c || 'p1', srv: 'draen' }); G.tell(1); return r.r.k[0]; };
  return { db, O, L, G, S, TK, said, kill, go: t => { now = t; }, now: clock }; }
const past = (g, w, mob, n) => g.db.d.prepare('INSERT OR REPLACE INTO lbook_kill (wk, srv, mob, n) VALUES (?, ?, ?, ?)').run(w, 'draen', mob, n);

test('as shipped: on, one or two a week, never easier than one in ten thousand, and these four from these monsters', () => {
  assert.deepEqual([N0.on, N0.lo, N0.hi, N0.t, N0.b], [1, 1, 2, 10000, 14]); assert.deepEqual(BKS.map(i => IT[i].n.replace(/^[^:]*: */, '')).map((n, i) => n.includes(NAMES[i])), [true, true, true, true], BKS.map(i => IT[i].n).join());
  assert.deepEqual(MOBS.map(k => MT[k].name), ['바위 트롤', '해골 궁수', '묘지 망령', '돌 정령']); assert.equal(MT.h_golem.lv, 25); const K = new OwnLbook(); assert.deepEqual(K.norm('#', N0), N0); assert.deepEqual(K.check(null, [{ v: N0 }]).warn, []);
  /* in the world as it is each of the four monsters lives on a ground that counts */
  const Z = require('../src/region').world(require('path').join(__dirname, '../../rpg/world/world.json')).zones, { land } = require('../src/legend'); for (const k of MOBS) assert.ok(Z.some(z => !z.lk && land({ n: z.n }) && (z.m || []).includes(k)), k);
  for (const bad of [{ on: true }, { lo: 3, hi: 2 }, { hi: 13 }, { t: 999 }, { t: 1.5 }, { b: -1 }, { L: [] }, { L: [['hp1', 'w23']] }, { L: [['bk_knight_s2', 'constructor']] }, { L: [['bk_knight_s2', 'boss_mantipus']] }, { L: [['bk_knight_s2', 'sheep']] }, { L: [['bk_knight_s2', 'w23'], ['bk_knight_s2', 'w30']] }, { L: [['bk_knight_s2']] }]) assert.equal(K.norm('#', Object.assign({}, N0, bad)), null, JSON.stringify(bad));
});

test('each book from its own monster alone, each once, into the bag at once, and all four never more than the number of the week', () => {
  const g = game({ v: ALL4 }), d = mk(); for (const [id, mob] of N0.L) { const r = g.kill(d, mob); assert.equal(r.lb, id); assert.ok(!('lg' in r)); assert.ok(d.bag.some(b => b.id === id && b.n === 1)); assert.ok(!r.drops.some(x => x.id === id), 'not on the ground'); for (let i = 0; i < 20; i++) assert.ok(!g.kill(d, mob).lb); }
  assert.deepEqual(g.said, BKS.map(i => ['draen', i])); for (const m of ['w20', 'w19', 'h_bandit']) assert.ok(!g.kill(mk(MT[m].lv), m).lb);
  /* monday: a new number and new books; those that did not come are not carried over */
  const h = game({ R: seeded(8) }); for (let w = W0; w < W0 + 300; w++) { const L = h.L.row(w, 'draen'), q = L.find(r => !r.bk).q, B = L.filter(r => r.bk).map(r => r.bk); assert.ok(q === 1 || q === 2); assert.equal(B.length, q); assert.equal(new Set(B).size, q); assert.ok(B.every(b => BKS.includes(b))); assert.deepEqual(h.L.row(w, 'draen'), L, 'settled once'); }
});

test('a book not chosen this week does not come, a restart changes nothing, and a book taken by two at the same moment is one book', () => {
  const g = game({ v: Object.assign({}, N0, { lo: 1, hi: 1 }) }), d = mk(), only = g.L.row(W0, 'draen').find(r => r.bk).bk, got = []; for (let i = 0; i < 30; i++) for (const m of MOBS) { const r = g.kill(d, m); if (r.lb) got.push(r.lb); } assert.deepEqual(got, [only]);
  g.L.close(); const h = game({ db: g.db, v: ALL4 }); for (const m of MOBS) assert.ok(!h.kill(d, m).lb, 'the week was settled before'); h.go(start(W0 + 1) + 1); assert.ok(h.kill(d, MOBS[0]).lb);
  const k = game({ v: ALL4 }); k.L.row(W0, 'draen'); const row = k.L.row.bind(k.L); k.L.row = (w, s) => row(w, s).map(r => Object.assign({}, r, { out: 0 })); const a = mk(), b = mk(); assert.ok(k.kill(a, 'w23', 'p1').lb); assert.ok(!k.kill(b, 'w23', 'p2').lb); assert.equal(a.bag.length + b.bag.length, 1);
  /* what is not kept leaves nothing */
  const n = game({ v: ALL4 }); assert.throws(() => n.db.tx(() => { const c = mk(); n.O.run('kill', c, { k: [{ tk: n.TK.add('p1', { t: 'w23', e: 0, x: 5, z: 5, id: 1 }) }] }, { cid: 'p1', srv: 'draen' }); assert.equal(c.bag.length, 1); throw new Error('the save failed'); })); n.G.tell(0); n.G.tell(1); assert.deepEqual(n.said, []); assert.ok(n.kill(mk(), 'w23').lb);
});

test('how often: one over what is still expected of that monster, never easier than set, and one in forty thousand when nothing is known', () => {
  const g = game(), p = t => g.L.p('draen', 'w23', t); assert.equal(p(T0), 1 / 40000); past(g, W0 - 1, 'w23', 200000); past(g, W0 - 1, 'w30', 20); assert.ok(Math.abs(p(T0) - 1 / 200000) < 1e-12); assert.ok(Math.abs(p(T0 + WEEK / 2) - 1 / 100000) < 1e-12); assert.equal(p(T0 + WEEK - 1), 1 / 10000); assert.equal(g.L.p('draen', 'w30', T0), 1 / 10000, 'few kills do not make it common');
  g.S.v = Object.assign({}, N0, { t: 100000 }); assert.equal(p(T0 + WEEK / 2), 1 / 100000); assert.equal(g.L.p('draen', 'w30', T0), 1 / 100000);
  /* a week counted in part */
  const up = s => g.db.d.prepare("INSERT OR REPLACE INTO lbook_kill (wk, srv, mob, n) VALUES (?, '', '', ?)").run(W0 - 1, s); up(WEEK / 2000); assert.ok(Math.abs(p(T0) - 1 / 400000) < 1e-12); up(3600); assert.equal(p(T0), 1 / 100000);
  const src = Lbook.prototype.p.toString() + Lbook.prototype.field.toString() + Lbook.prototype.boss.toString(); assert.ok(!/cbm|mulFor|evFor|weekly/.test(src), 'no boost, event or rate');
});

test('3, 40, 300 and 3,000 people over many weeks: never more than the number of the week, about as many whoever hunts, and the four evenly', () => {
  const mean = {}, PER = 220; for (const people of [3, 40, 300, 3000]) { const g = game({ R: seeded(100 + people) }), R = seeded(people), N = people * PER, steps = 84, W = 1500, by = Object.fromEntries(BKS.map(b => [b, 0])); let all = 0;
    for (let w = W0; w < W0 + W; w++) { for (const m of MOBS) past(g, w - 1, m, N); const L = g.L.row(w, 'draen'), q = L.find(r => !r.bk).q; let out = 0; for (const { bk } of L.filter(r => r.bk)) { const mob = N0.L.find(r => r[0] === bk)[1]; for (let s = 0; s < steps; s++) if (R() < 1 - Math.pow(1 - g.L.p('draen', mob, start(w) + (s + 0.5) / steps * WEEK), N / steps)) { assert.equal(g.L.q.take.run(w, 'draen', bk).changes, 1); out++; by[bk]++; break; } }
      assert.ok(out <= q && q <= 2); all += out; }
    mean[people] = all / W; if (people >= 40) for (const b of BKS) assert.ok(Math.abs(by[b] / all - 0.25) < 0.045, people + ' ' + b + ' ' + by[b] / all); }
  assert.ok(mean[3] > 0.03 && mean[3] < 0.2, 'a few people: a book now and then, ' + mean[3]); assert.ok(mean[40] > 0.65 && mean[40] < 1, '40: ' + mean[40]); assert.ok(mean[300] > 1.2 && mean[300] < 1.6, '300: ' + mean[300]); assert.ok(mean[3000] > 1.35 && mean[3000] < 1.6, '3,000: ' + mean[3000]); assert.ok(mean[3000] / mean[300] < 1.2, 'ten times the people, not ten times the books');
});

test('who counts: no other ground, nothing more than ten levels below the hunter, no claim without the server\'s own ticket; kills are counted while it is off', () => {
  const g = game({ v: ALL4 }), lv = MT.w23.lv, n = () => { g.L.flush(); return (g.db.d.prepare("SELECT n FROM lbook_kill WHERE wk = ? AND mob = 'w23'").get(W0) || { n: 0 }).n; };
  assert.ok(!g.kill(mk(), 'w23', 'p1', -5).lb); assert.ok(!g.kill(mk(lv + 11), 'w23').lb); assert.equal(n(), 0); assert.ok(!g.kill(mk(), 'w23', 'p2', 5, { ps: 1, sh: 0.5, n: 2 }).lb); assert.ok(g.kill(mk(lv + 10), 'w23').lb); assert.equal(n(), 1);
  g.O.tickets = null; assert.ok(!g.O.run('kill', mk(), { k: [{ t: 'w30', x: 5, z: 5 }] }, { cid: 'p1', srv: 'draen' }).r.k[0].lb);
  const off = game({ v: Object.assign({}, N0, { on: 0 }), R: () => { throw new Error('no luck is asked for'); } }); for (let i = 0; i < 9; i++) assert.ok(!off.kill(mk(), 'w23').lb); off.L.flush(); assert.equal(off.db.d.prepare('SELECT n FROM lbook_kill').get().n, 9); assert.equal(off.db.d.prepare('SELECT COUNT(*) c FROM lbook_week').get().c, 0); assert.deepEqual(off.said, []);
});

test('the bag full and the load too heavy: the book is had all the same, and it stays through the next save; a boss\'s book is picked up with a full bag too', () => {
  const g = game({ v: ALL4 }), d = mk(); for (let i = 0; i < E.bagN(d); i++) d.bag.push({ id: 'ar_plate' in IT ? 'ar_plate' : 'sw_app', en: 0 }); const r = g.kill(d, 'w23'); assert.ok(r.lb); assert.equal(d.bag.length, E.bagN(d) + 1); const next = JSON.parse(JSON.stringify(d)); E.guard(d, next, 0); assert.equal(next.bag.length, E.bagN(d) + 1);
  const K = { rd: 1, kid: '1:5', top: 'p1' }, a = g.kill(d, 'boss_mantipus', 'p1', 5, K), x = a.drops.find(o => BKS.includes(o.id)); assert.ok(x && x.g === 1); assert.ok(!('lb' in x) && !a.lb); const b = d.bag.length, said = g.said.length, p = g.O.run('pick', d, { d: [x.d] }, { cid: 'p1', srv: 'draen', pos: [5, 5] }).r.got[0]; g.G.tell(1); assert.deepEqual(p, { d: x.d, id: x.id, n: 1, lb: 1 }); assert.ok(d.bag.some(q => q.id === x.id)); assert.ok(d.bag.length >= b); assert.equal(g.said.length, said + 1);
  const h = game({ R: seeded(5) }), c = {}; let n = 0; for (let i = 0; i < 14000; i++) { const o = h.L.boss('draen', 'boss_mantipus', 1); if (o) { n++; c[o.id] = (c[o.id] || 0) + 1; } } assert.ok(Math.abs(n / 14000 - 1 / 14) < 0.008, String(n)); for (const i of BKS) assert.ok(Math.abs(c[i] / n - 0.25) < 0.06, i); assert.equal(h.L.boss('draen', 'boss_goblin', 1), null); h.S.v = Object.assign({}, N0, { b: 0 }); assert.equal(h.L.boss('draen', 'boss_mantipus', 1), null);
});

test('the books of the list: always 전설, never on a shelf, in no line of a monster, and not to be changed elsewhere; one taken off the list is as any other', () => {
  const db = new Db(':memory:'), skc = new SkillCfg({ db, audit() {} }), own = ownAll({ db, skc, audit() {} }), S = k => skc.view().skills.find(s => s.key === k), keys = ['knight:s2', 'archer:a_reaper', 'mage:m_haste', 'archer:n_wild'];
  for (let i = 0; i < 4; i++) { const s = S(keys[i]), id = BKS[i]; assert.deepEqual([s.grade, s.base, s.shop, s.far], [4, 0, 0, 1]); assert.equal(skc.chance(id, false), 0); assert.equal(skc.chance(id, true), 0); assert.equal(IT[id].pr, 0); assert.equal(skc.set(keys[i], { grade: 1, base: 0, shop: 1, price: 5000 }, 'o').err, 'lbook'); assert.match(own.plan('drop', [{ key: 'w10|' + id, v: { one: 50 } }]).err[0], /전설 기술서/); assert.match(own.plan('shop', [{ key: id, v: { on: 1, pr: 50000, sv: 100 } }]).err[0], /전설 기술서/); }
  for (const t in MT) for (const L of [E.GD.DROP[t] && E.GD.DROP[t][2], E.GD.BOSSDROP[t]]) for (const r of L || []) assert.ok(!r || !BKS.includes(r[0]), t); assert.ok(!Object.values(skc.auto).some(L => L.some(a => BKS.includes(a[0]))));
  assert.deepEqual(skc.pub(), {}, 'as the game was shipped');
  /* off the list, another put on it */
  const v = Object.assign({}, N0, { L: [['bk_knight_s2', 'w23'], ['bk_knight_k_taunt', 'w20']] }); assert.ok(IT.bk_knight_k_taunt.pr > 0); assert.equal(own.set('lbook', [{ key: '#', v }], 'o', own.rev, 1).ok, 1); assert.equal(IT.bk_knight_k_taunt.pr, 0); assert.deepEqual(skc.pub(), { 'knight:k_taunt': [4, 'drop', 0] }); assert.equal(own.pub().shop.bk_knight_k_taunt[0], 0); assert.equal(S('archer:a_reaper').far, 0); assert.ok(!skc.set('archer:a_reaper', { grade: 4, base: 0, shop: 1, price: 90000 }, 'o').err); assert.equal(IT.bk_archer_a_reaper.pr, 90000);
  /* put back: a price set meanwhile does not count */
  own.resetAll(['lbook'], 'o'); assert.equal(IT.bk_archer_a_reaper.pr, 0); assert.equal(S('archer:a_reaper').shop, 0); assert.ok(IT.bk_knight_k_taunt.pr > 0); assert.ok(!('archer:a_reaper' in skc.pub())); skc.reset('archer:a_reaper', 'o'); assert.deepEqual(skc.pub(), {}); own.resetAll(['shop', 'drop'], 'o');
});

test('over the line: everyone is told which book and nothing else, the game is told which monster, the numbers stay with the administrators', async () => {
  const db = new Db(':memory:'), adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_OTP: '0', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' } }); await adm.boot; const sent = [], live = { around: (srv, x, z, r, o) => sent.push([srv, r, o]), terrain: { zoneAt: () => ({ n: '하르벤 들길' }) }, tickets: new Tickets(), bossSt: null, posOf: () => [5, 5] };
  const skc = new SkillCfg({ db, audit() {} }), own = ownAll({ db, skc, audit: (...x) => adm.audit(...x), live }), api = new Api({ cfg: { NO_WHERE: 1, MAX_PLAYERS: 40 }, db, ipOf: () => '1.2.3.4', live, own, skc }); new Control({ cfg: api.cfg, db, admin: adm, live, env: {}, own, skc, legend: api.legend, lbook: api.lbook }); api.lbook.R = () => 0;
  const srv = http.createServer((q, s) => { if (api.handle(q, s) || adm.handle(q, s)) return; s.writeHead(404); s.end(); }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, body, h) => { const r = await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, t: await r.text(), h: r.headers }; }, js = r => JSON.parse(r.t);
  try {
    const A = { cookie: ((await call('POST', '/admin/api/login', { id: 'boss_one', pw: 'long-password-1' })).h.get('set-cookie') || '').split(';')[0] }, V = js(await call('GET', '/admin/api/own/lbook', null, A)); assert.equal(V.v.on, 1); assert.ok(V.books.length > 20 && V.mobs.length > 20); assert.equal((await call('POST', '/admin/api/own/set', { kind: 'lbook', list: [{ key: '#', v: Object.assign({}, N0, { lo: 4, hi: 4 }) }], rev: V.rev, sure: 1 }, A)).s, 200);
    const auth = { authorization: 'Bearer ' + js(await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).tok }, cid = js(await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사', data: {} }, auth)).cid, pub = js(await call('GET', '/api/me', null, auth)).own.lbook; assert.deepEqual(pub.L, N0.L); assert.ok(!('lo' in pub) && !('hi' in pub) && !('t' in pub));
    const r = js(await call('POST', '/api/op/' + cid, { op: 'kill', a: { k: [{ tk: live.tickets.add(cid, { t: 'w23', e: 0, x: 5, z: 5, id: 1 }) }] }, rq: 'rq-abcdef1' }, auth)), k = r.r.k[0]; assert.equal(k.lb, 'bk_knight_s2'); assert.ok(r.g.bag.some(b => b.id === k.lb)); assert.deepEqual(sent, [['draen', Infinity, { t: 'lg', id: k.lb }]]);
    const L = js(await call('GET', '/admin/api/lbook', null, A)), w = L.weeks.find(x => x.wk === L.wk); assert.equal(w.q, 4); assert.deepEqual(w.L.filter(x => x.out).map(x => x.n), [IT[k.lb].n]); const o = w.L.find(x => x.n === IT.bk_archer_a_reaper.n); assert.deepEqual([o.m, o.k, o.one], [MT.w30.name, 0, 40000]); assert.deepEqual([L.log.length, L.log[0].who, L.log[0].mob], [1, '용사', MT.w23.name]); assert.equal(js(await call('GET', '/admin/api/legend', null, A)).log.length, 0, 'the gear has a record of its own');
    await call('POST', '/admin/api/admins', { id: 'look_one', pw: 'long-password-2', role: 'viewer' }, A); const B = { cookie: ((await call('POST', '/admin/api/login', { id: 'look_one', pw: 'long-password-2' })).h.get('set-cookie') || '').split(';')[0] }; if (B.cookie) { assert.equal((await call('GET', '/admin/api/own/lbook', null, B)).s, 200); assert.equal((await call('GET', '/admin/api/lbook', null, B)).s, 403); } assert.equal((await call('GET', '/admin/api/lbook', null, auth)).s, 401);
    assert.match(db.d.prepare("SELECT note FROM audit WHERE action = 'own.lbook'").get().note, /전설 기술서: 켜짐 · 한 주 4권/);
  } finally { srv.close(); api.close(); db.close(); }
});

test('the page: which monster gives it is named without a number; its name has the colour, it is traded and sold only after being asked twice, and always picked up', () => {
  const P = require('./page').page(); P.ev('ownSet(' + JSON.stringify((() => { const db = new Db(':memory:'), skc = new SkillCfg({ db, audit() {} }); return ownAll({ db, skc, audit() {} }).pub(); })()) + ')');
  for (const [id, mob] of N0.L) { assert.equal(P.ev(`lgN('${id}')`), ' lgn', id); assert.equal(P.ev(`mkOk('${id}')`), true, id); assert.equal(P.ev(`IT['${id}'].pr`), 0); assert.ok(P.ev(`JSON.stringify(LBF.L)`).includes(mob)); }
  assert.equal(P.ev("SKD.archer.find(s => s.id === 'a_reaper').src"), 'drop'); assert.deepEqual(JSON.parse(P.ev("JSON.stringify(['knight:s2', 'archer:a_reaper', 'archer:s2'].map(k => { const [c, i] = k.split(':'), s = SKD[c].find(s => s.id === i); return [s.rl, s.lv]; }))")), [[20, 10], [30, 70], [40, 10]], 'the level on the card is words alone');
  assert.match(P.ev("SHOP.tab = 'bk'; shopHtml()"), /스킬북|기술서/); assert.ok(!/스틸 애로우/.test(P.ev("S.ch = 'archer_m'; S.job = 'r'; SHOP.tab = 'bk'; shopHtml()")), 'not on the shelf');
  assert.equal(P.ev("auWant({ id: 'bk_mage_m_haste', tx: P.x, tz: P.z })"), true); P.ev("window.__l = []; log = t => window.__l.push(t); livMsg({ t: 'lg', id: 'bk_mage_m_haste' }); 0"); const l = JSON.parse(P.ev('JSON.stringify(window.__l)')); assert.equal(l.length, 1); assert.match(l[0], /^누군가 .*헤이스트.* 얻었습니다\.$/);
  P.ev("S.bag = [{ id: 'bk_mage_m_haste', n: 1, u: 1 }]; window.__s = []; svOp = (k, a) => { window.__s.push(a); return new Promise(() => 0); }; SHOP.tab = 'sell'; shopHtml()"); const a = 'ss_b0_1'; assert.ok(P.ev('shopHtml()').includes(a)); P.ev(`svShop('${a}')`); assert.equal(P.ev('window.__s.length'), 0); assert.match(P.ev('shopHtml()'), /정말 판매/); P.ev(`svShop('${a}')`); P.ev(`svShop('${a}')`); assert.equal(P.ev('window.__s.length'), 0, 'pressed again at once: not sold'); P.ev(`SHOP.ct = 0; svShop('${a}')`); assert.equal(P.ev('window.__s.length'), 1);
});

test('the one who found it is told by name, and only about the book', async () => {
  const P = require('./page').page(); P.ev("window.__l = []; window.__p = []; log = t => window.__l.push(t); lgPlate = id => window.__p.push(id); svOp = async () => ({ r: { k: [{ exp: 5, drops: [], lb: 'bk_knight_s2' }, { exp: 5, drops: [] }] } }); 0");
  await P.ev("SV.kq.length = 0; for (const i of [0, 1]) SV.kq.push({ m: { type: 'w23', x: P.x, z: P.z }, k: {} }); svKillGo()"); assert.deepEqual(JSON.parse(P.ev('JSON.stringify(window.__p)')), ['bk_knight_s2']); assert.equal(JSON.parse(P.ev('JSON.stringify(window.__l)')).filter(t => t.startsWith('[획득]') && t.includes(IT.bk_knight_s2.n)).length, 1);
});

test('the page follows the list the owner set: a book put on it has no place of its own, one taken off it is had as before, and turned off none of them falls', () => {
  const P = require('./page').page(), db = new Db(':memory:'), skc = new SkillCfg({ db, audit() {} }), own = ownAll({ db, skc, audit() {} }), tell = () => P.ev('ownSet(' + JSON.stringify(own.pub()) + ')'), auto = () => JSON.parse(P.ev("JSON.stringify(['knight:k_taunt', 'mage:m_haste', 'knight:s2'].map(k => { const [c, i] = k.split(':'); return SKD[c].find(s => s.id === i).auto ? 1 : 0; }))"));
  tell(); assert.deepEqual(auto(), [0, 0, 0]); const v = Object.assign({}, N0, { L: [['bk_knight_s2', 'w23'], ['bk_knight_k_taunt', 'w20']] }); assert.equal(own.set('lbook', [{ key: '#', v }], 'o', own.rev, 1).ok, 1); tell(); assert.deepEqual(auto(), [0, 1, 0]);
  assert.equal(own.set('lbook', [{ key: '#', v: Object.assign({}, v, { on: 0 }) }], 'o', own.rev, 1).ok, 1); tell(); assert.deepEqual(auto(), [0, 1, 0]); assert.equal(P.ev('LBF.L.length'), 0); own.resetAll(['lbook'], 'o'); tell(); assert.deepEqual(auto(), [0, 0, 0]);
});

test('how long the kills were counted is kept with them, minute by minute and over a restart', () => {
  const g = game(), run = L => { L.at = g.now(); }, n = L => L.q.n.get(W0, '', ''); run(g.L); let t = g.now(); for (let i = 0; i < 60; i++) { t += 5000; g.go(t); g.L.tick(); } g.L.close(); assert.equal(n(g.L).n, 300); const L2 = new Lbook({ db: g.db, legend: g.G, now: g.now, set: () => N0 }); run(L2); g.go(t + 3600e3 * 5); L2.tick(); assert.equal(n(L2).n, 390, 'a long stop is not counted'); assert.deepEqual(L2.week(() => '').weeks, [], 'no server of that name'); assert.ok(Math.abs(L2.part(W0) - 390 / 604800) < 1e-9);
});
