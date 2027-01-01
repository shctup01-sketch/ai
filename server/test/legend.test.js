'use strict';
// 전설급: 한 주의 몫, 우두머리, 기록, 운영실. 꺼져 있으면 아무것도 달라지지 않는다.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Ops } = require('../src/ops');
const { Api } = require('../src/api');
const { Admin } = require('../src/admin');
const { Control } = require('../src/control');
const { Tickets } = require('../src/tickets');
const { Legend, OwnLegend, N0, week, start, land } = require('../src/legend');
const { ownAll } = require('../src/ownall');
const E = require('../src/econ');
const { seeded } = require('./helpers');
const { IT, MT } = E, WEEK = 7 * 86400e3, W0 = 2900, T0 = start(W0), ON = Object.assign({}, N0, { on: 1 }), IDS = N0.ids;
const FIELD = { n: '하르벤 들길' }, MOB = 'h_bandit', mk = lv => ({ ch: 'knight_m', lv: lv || 23, exp: 0, gold: 0, bag: [], _sv: {} });

// one server: the operations, its tickets, the legend upon a database. o.R: the legend's own luck; o.v: what is set
function game(o = {}) { let now = o.now || T0 + 3600e3; const clock = () => now, db = o.db || new Db(':memory:'), said = [], S = { v: o.v || Object.assign({}, ON) }, TK = new Tickets(clock), O = new Ops({ where: null, tickets: TK, R: o.OR || seeded(4), now: clock });
  const L = O.legend = new Legend({ db, now: clock, R: o.R || (() => 0), set: () => S.v, zoneAt: x => x < 0 ? { n: '바람결 초원' } : FIELD, say: (srv, id) => said.push([srv, id]) });
  const kill = (d, type, c, at, tk) => { const r = O.run('kill', d, { k: [{ tk: TK.add(c || 'p1', Object.assign({ t: type || MOB, e: 0, x: at === undefined ? 5 : at, z: 5, id: 1 }, tk)) }] }, { cid: c || 'p1', srv: 'draen' }); L.tell(1); return r.r.k[0]; };
  return { db, O, L, S, TK, said, kill, go: t => { now = t; }, now: clock }; }
// so many kills counted in a week, without doing them
const past = (g, w, n) => g.db.d.prepare('INSERT INTO legend_week (wk, srv, n) VALUES (?, ?, ?)').run(w, 'draen', n);

test('as shipped: off, one or two a week, one in seven, the four pieces, and each of them can be worn by somebody', () => {
  assert.deepEqual(N0, { on: 0, lo: 1, hi: 2, b: 7, ids: ['sw_seria', 'bw_orc', 'st_spirit', 'ar_oath'] }); const K = new OwnLegend(); assert.deepEqual(K.norm('#', N0), N0);
  /* turning it on says which of them can be bought or made as well; turning it off says nothing */
  { const w = K.check(null, [{ v: ON }]).warn; for (const id of IDS) assert.equal(w.some(t => t.startsWith(IT[id].n + ':')), IT[id].pr > 0 || E.RCP.some(r => r[2] === id && r[0] !== 'off'), id); assert.deepEqual(K.check(null, [{ v: N0 }]).warn, []); }
  for (const n of ['하르벤 들길', '풀숲 비탈', '하르벤 폐허 묘지', ...[1, 2, 3].map(i => `하르벤 지하 묘실 ${i}층`)]) assert.ok(land({ n }), n); for (const n of ['', '하르벤 마을', '바람결 초원', '풍차 들판', '하르벤 앞들']) assert.ok(!land({ n }), n); assert.ok(!land(null));
  /* the grounds of the world as it is: every one of these names is there */
  const Z = require('../src/region').world(require('path').join(__dirname, '../../rpg/world/world.json')).zones.map(z => z.n); for (const n of ['하르벤 들길', '풀숲 비탈', '하르벤 폐허 묘지']) assert.ok(Z.includes(n), n); assert.ok(Z.some(n => n.startsWith('하르벤 지하 묘실 ')));
});

test('off: the same luck gives the very same spoils as a server that has none of this, and nothing is settled, kept or told', () => {
  const run = has => { const g = game({ v: Object.assign({}, N0), OR: seeded(9), R: () => { throw new Error('no luck is asked for'); } }); if (!has) { g.O.legend = null; } const d = mk(), out = []; for (let i = 0; i < 400; i++) { g.go(T0 + i * 2000); out.push(g.kill(d, MOB, 'p1')); } return { out, d, g }; };
  const a = run(1), b = run(0); assert.deepEqual(a.out, b.out); assert.deepEqual(a.d, b.d); assert.deepEqual(a.g.said, []); assert.ok(a.out.every(x => !('lg' in x)));
  a.g.L.flush(); assert.deepEqual({ ...a.g.db.d.prepare('SELECT q, out, n FROM legend_week').get() }, { q: -1, out: 0, n: 400 }, 'the kills are counted for the week that follows'); assert.equal(a.g.db.d.prepare('SELECT COUNT(*) c FROM legend_log').get().c, 0);
});

test('a week of two: never a third, after a restart either, and the next week begins anew', () => {
  const g = game({ R: () => 0, v: Object.assign({}, ON, { lo: 2, hi: 2 }) }), d = mk();
  const got = []; for (let i = 0; i < 50; i++) { const r = g.kill(d); if (r.lg) got.push(r.lg); } assert.equal(got.length, 2); assert.equal(d.bag.length, 2); assert.deepEqual(d.bag.map(b => b.id), got);
  g.L.close(); const h = game({ db: g.db, v: Object.assign({}, ON, { lo: 5, hi: 5 }) }); for (let i = 0; i < 50; i++) assert.ok(!h.kill(d).lg, 'the number of the week was settled before, and both are out');
  const r = h.db.d.prepare('SELECT q, out FROM legend_week WHERE wk = ?').get(W0); assert.deepEqual({ ...r }, { q: 2, out: 2 });
  h.go(start(W0 + 1) + 1); const n = []; for (let i = 0; i < 20; i++) if (h.kill(d).lg) n.push(1); assert.equal(n.length, 5, 'monday: five this time');
});

test('two at the same moment: the last one of the week goes to one of them', () => {
  const g = game({ v: Object.assign({}, ON, { lo: 1, hi: 1 }) }), a = mk(), b = mk(); g.L.row(W0, 'draen'); const row = g.L.row.bind(g.L); g.L.row = (w, s) => Object.assign(row(w, s), { out: 0 });   /* both have looked, and both saw one left */
  assert.ok(g.kill(a, MOB, 'p1').lg); assert.ok(!g.kill(b, MOB, 'p2').lg); assert.equal(a.bag.length + b.bag.length, 1); assert.equal(g.db.d.prepare('SELECT out FROM legend_week').get().out, 1);
  /* an operation that is not kept leaves nothing: the piece is not gone, and nobody is told */
  const h = game({ v: Object.assign({}, ON, { lo: 1, hi: 1 }) }); assert.throws(() => h.db.tx(() => { const c = mk(); h.O.run('kill', c, { k: [{ tk: h.TK.add('p1', { t: MOB, e: 0, x: 5, z: 5, id: 1 }) }] }, { cid: 'p1', srv: 'draen' }); assert.equal(c.bag.length, 1); throw new Error('the save failed'); }));
  h.L.tell(0); h.L.tell(1); assert.deepEqual(h.said, []); assert.equal(h.db.d.prepare('SELECT COUNT(*) c FROM legend_log').get().c, 0); assert.ok(h.kill(mk()).lg);
});

test('how often: what is left over what is still expected, never more than so much, and a first week of its own', () => {
  const g = game(), p = (q, out, t) => g.L.p('draen', { q, out }, t); assert.equal(p(2, 0, T0), 1 / 400000, 'no week before'); past(g, W0 - 1, 400000);
  assert.ok(Math.abs(p(2, 0, T0) - 2 / 400000) < 1e-12); assert.ok(Math.abs(p(2, 1, T0) - 1 / 400000) < 1e-12); assert.ok(Math.abs(p(1, 0, T0 + WEEK / 2) - 1 / 200000) < 1e-12); assert.equal(p(2, 0, T0 + WEEK - 1), 1 / 100000); assert.equal(p(2, 2, T0), 0);
  g.db.d.prepare('UPDATE legend_week SET n = 50').run(); assert.equal(p(2, 0, T0), 1 / 100000, 'a quiet week before does not make it common');
  /* many weeks of the same hunting: about as many as were meant, and never more than the number of the week */
  const h = game({ R: seeded(77) }); past(h, W0 - 1, 400000); let all = 0; const N = 400000, Q = h.L; let quotas = 0; for (let w = 0; w < 120; w++) { const R = h.L.R, q = 1 + Math.floor(R() * 2); let out = 0; quotas += q; for (let i = 0; i < N; i += 400) { const pr = Q.p('draen', { q, out }, T0 + i / N * WEEK); if (out < q && R() < 1 - Math.pow(1 - pr, 400)) out++; } assert.ok(out <= q); all += out; }
  assert.ok(all / 120 > 1.1 && all / 120 <= quotas / 120, 'a week gives ' + all / 120);
});

test('who counts: no animals, no other ground, nothing more than ten levels below the hunter, no claim without the server\'s own ticket', () => {
  const g = game(), T = MT[MOB], n = () => { g.L.flush(); return (g.db.d.prepare('SELECT n FROM legend_week WHERE wk = ?').get(W0) || { n: 0 }).n; };
  assert.ok(!g.kill(mk(), 'sheep').lg); assert.ok(!g.kill(mk(), MOB, 'p1', -5).lg); assert.ok(!g.kill(mk(T.lv + 11)).lg); assert.equal(n(), 0);
  assert.ok(g.kill(mk(T.lv + 10)).lg); assert.equal(n(), 1);
  const far = g.kill(mk(), MOB, 'p2', 5, { ps: 1, sh: 0.5, n: 2 }); assert.ok(!far.lg); assert.equal(n(), 1, 'a kill of a party is one kill');
  g.O.tickets = null; const r = g.O.run('kill', mk(), { k: [{ t: MOB, x: 5, z: 5 }] }, { cid: 'p1', srv: 'draen' }).r.k[0]; assert.ok(!r.lg); assert.equal(n(), 1);
});

test('straight into the bag, a full one too, and it stays there through the next save', () => {
  const g = game(), d = mk(); for (let i = 0; i < E.bagN(d); i++) d.bag.push({ id: 'sw_app', en: 0 }); const r = g.kill(d); assert.ok(r.lg); assert.equal(d.bag.length, E.bagN(d) + 1); assert.deepEqual(d.bag[d.bag.length - 1], { id: r.lg, en: 0 }); assert.ok(!r.drops.some(x => x.id === r.lg), 'not on the ground');
  const next = JSON.parse(JSON.stringify(d)); E.guard(d, next, 0); assert.equal(next.bag.length, E.bagN(d) + 1);
});

test('each of the four as often as the others, and no boost, event or rate touches it', () => {
  const g = game({ R: seeded(3) }), c = {}; for (let i = 0; i < 4000; i++) { const id = g.L.one(); c[id] = (c[id] || 0) + 1; } assert.deepEqual(Object.keys(c).sort(), IDS.slice().sort()); for (const k in c) assert.ok(Math.abs(c[k] / 4000 - 0.25) < 0.03, k);
  const src = Legend.prototype.p.toString() + Legend.prototype.field.toString() + Legend.prototype.boss.toString(); assert.ok(!/cbm|mulFor|evFor|weekly/.test(src));
});

test('a boss: one in so many, on the ground with its other spoils, and whoever takes it is the one who got it', () => {
  const g = game({ R: () => 0 }), ty = 'boss_mantipus', d = mk(35), K = { rd: 1, kid: '1:5', top: 'p1' }, a = g.kill(d, ty, 'p1', 5, K), x = a.drops.find(o => IDS.includes(o.id)); assert.ok(x && x.g === 1); assert.ok(!a.lg); assert.deepEqual(g.said, [], 'nobody has it yet');
  assert.ok(!('lg' in x)); const log = () => ({ ...g.db.d.prepare('SELECT src, mob, item, cid, got FROM legend_log').get() }); assert.deepEqual(log(), { src: 'boss', mob: ty, item: x.id, cid: '', got: 0 });
  const r = g.O.run('pick', d, { d: [x.d] }, { cid: 'p1', srv: 'draen', pos: [5, 5] }).r.got[0]; g.L.tell(1); assert.deepEqual(r, { d: x.d, id: x.id, n: 1, lg: 1 }); assert.deepEqual(log(), { src: 'boss', mob: ty, item: x.id, cid: 'p1', got: g.now() }); assert.deepEqual(g.said, [['draen', x.id]]); assert.ok(d.bag.some(b => b.id === x.id));
  g.L.flush(); assert.equal((g.db.d.prepare('SELECT out FROM legend_week').get() || { out: 0 }).out, 0, 'not of the share of the grounds');
  const h = game({ R: seeded(5) }); let n = 0; for (let i = 0; i < 7000; i++) if (h.L.boss('draen', ty, 1)) n++; assert.ok(Math.abs(n / 7000 - 1 / 7) < 0.015, String(n)); assert.equal(h.L.boss('draen', 'boss_goblin', 1), null); h.S.v = Object.assign({}, ON, { b: 0 }); assert.equal(h.L.boss('draen', ty, 1), null); h.S.v = N0; assert.equal(h.L.boss('draen', ty, 1), null);
});

test('a week counted in part stands for a whole one; less than a day of it says nothing', () => {
  const g = game(), p = () => g.L.p('draen', { q: 2, out: 0 }, T0); past(g, W0 - 1, 200000); const up = s => g.db.d.prepare('INSERT OR REPLACE INTO legend_week (wk, srv, n) VALUES (?, ?, ?)').run(W0 - 1, '', s);
  up(WEEK / 1000); assert.ok(Math.abs(p() - 2 / 200000) < 1e-12); up(WEEK / 2000); assert.ok(Math.abs(p() - 2 / 400000) < 1e-12); up(3600); assert.equal(p(), 1 / 400000);
  /* the time is kept while the server runs, and a pause of the machine is not taken for counting */
  const h = game(); h.L.at = h.now(); for (let i = 1; i <= 5; i++) { h.go(T0 + 3600e3 + i * 30e3); h.L.tick(); } h.go(T0 + 9 * 3600e3); h.L.tick(); h.L.close(); assert.equal(h.db.d.prepare("SELECT n FROM legend_week WHERE srv = ''").get().n, 210); assert.deepEqual(h.L.week(() => '').weeks.filter(r => !r.srv), []);
});

test('the level before the kill decides, also when the kill itself raises it', () => {
  const g = game(), T = MT[MOB], d = mk(T.lv + 10); d.exp = E.need ? E.need(d.lv) - 1 : 0; const real = E.gainExp; E.gainExp = (x, ...r) => { const o = real(x, ...r); x.lv = T.lv + 11; return o; }; try { assert.ok(g.kill(d).lg); } finally { E.gainExp = real; }
});

test('a boss: what it gave is not in the log everyone may look at, and a record that was not kept is written when the piece is taken', () => {
  const g = game({ R: () => 0 }), ty = 'boss_mantipus', d = mk(35), seen = []; g.O.run('kill', d, { k: [{ tk: g.TK.add('p1', { t: ty, e: 0, x: 5, z: 5, id: 1, rd: 1, kid: '1:6', top: 'p1' }) }] }, { cid: 'p1', srv: 'draen', st: { kill() {}, drop() {}, boss: (srv, t, ev, cid, gid, L) => seen.push(...L) } });
  assert.ok(seen.length && !seen.some(x => IDS.includes(x[0]))); const lg = [...g.O.ground].find(([, o]) => o.lg); assert.ok(lg); g.db.d.prepare('DELETE FROM legend_log').run(); g.L.q.log.run(1, 'draen', 'boss', ty, 'ar_oath', '', 0); g.db.d.prepare('UPDATE legend_log SET n = ?').run(lg[1].lg);
  g.O.run('pick', d, { d: [lg[0]] }, { cid: 'p1', srv: 'draen', pos: [5, 5] }); const L = g.db.d.prepare('SELECT item, cid, got FROM legend_log ORDER BY n').all().map(r => ({ ...r })); assert.deepEqual(L, [{ item: 'ar_oath', cid: '', got: 0 }, { item: lg[1].id, cid: 'p1', got: g.now() }]);
});

test('said before it is applied: a piece that monsters give as well; a boss that does not stand is named as such, and not told to the game', () => {
  const K = new OwnLegend({ world: () => ({ bosses: [] }) }), M = Object.keys(E.GD.DROP).find(t => MT[t] && E.GD.DROP[t][2].some(r => r && IT[r[0]] && K.norm('#', Object.assign({}, N0, { ids: [r[0]] })))), id = E.GD.DROP[M][2].find(r => r && IT[r[0]] && K.norm('#', Object.assign({}, N0, { ids: [r[0]] })))[0];
  assert.ok(K.from(id).includes(MT[M].name)); assert.ok(K.check(null, [{ v: Object.assign({}, ON, { ids: [id] }) }]).warn[0].includes('보통 드랍')); K.v = ON; assert.deepEqual(K.pub(), { ids: IDS, f: 1, b: [] }); K.v = Object.assign({}, ON, { lo: 0, hi: 0 }); assert.equal(K.pub().f, 0); K.v = N0; assert.equal(K.pub(), undefined);
  assert.equal(K.stands('boss_mantipus'), false); assert.equal(new OwnLegend().stands('boss_mantipus'), true);
});

test('over the line: everyone is told what, and nothing else; the numbers stay with the administrators', async () => {
  const db = new Db(':memory:'), adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_OTP: '0', ADMIN_BOOTSTRAP: 'boss_one:long-password-1' } }); await adm.boot; const sent = [], live = { around: (srv, x, z, r, o) => sent.push([srv, r, o]), terrain: { zoneAt: () => FIELD }, tickets: new Tickets(), bossSt: null, posOf: () => [5, 5] };
  const own = ownAll({ db, audit: (...x) => adm.audit(...x), live }), api = new Api({ cfg: { NO_WHERE: 1, MAX_PLAYERS: 40 }, db, ipOf: () => '1.2.3.4', live, own }); new Control({ cfg: api.cfg, db, admin: adm, live, env: {}, own, legend: api.legend }); api.legend.R = () => 0;
  const srv = http.createServer((q, s) => { if (api.handle(q, s) || adm.handle(q, s)) return; s.writeHead(404); s.end(); }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, body, h) => { const r = await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, t: await r.text(), h: r.headers }; }, js = r => JSON.parse(r.t);
  try {
    const inn = async (id, pw) => ({ cookie: ((await call('POST', '/admin/api/login', { id, pw })).h.get('set-cookie') || '').split(';')[0] }), A = await inn('boss_one', 'long-password-1');
    const auth = { authorization: 'Bearer ' + js(await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).tok }, cid = js(await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사', data: {} }, auth)).cid;
    const kill = async () => call('POST', '/api/op/' + cid, { op: 'kill', a: { k: [{ tk: live.tickets.add(cid, { t: MOB, e: 0, x: 5, z: 5, id: 1 }) }] }, rq: 'rq-' + Math.random().toString(36).slice(2, 9) }, auth);
    assert.ok(!js(await kill()).r.k[0].lg); assert.ok(!('legend' in js(await call('GET', '/api/me', null, auth)).own), 'off: the game hears nothing of it');
    const V = js(await call('GET', '/admin/api/own/legend', null, A)); assert.equal(V.v.on, 0); const set = (v, rev) => call('POST', '/admin/api/own/set', { kind: 'legend', list: [{ key: '#', v }], rev, sure: 1 }, A);
    for (const bad of [{ lo: 3, hi: 2 }, { hi: 21 }, { b: -1 }, { ids: [] }, { ids: ['hp1'] }, { ids: ['constructor'] }, { ids: ['sw_seria', 'sw_seria'] }, { on: true }]) assert.equal((await set(Object.assign({}, N0, bad), V.rev)).s, 400, JSON.stringify(bad));
    assert.equal((await set(Object.assign({}, N0, { on: 1, lo: 1, hi: 1 }), V.rev)).s, 200); const me = (await call('GET', '/api/me', null, auth)).t, pub = JSON.parse(me).own; assert.deepEqual(pub.legend, { ids: IDS, f: 1, b: ['boss_mantipus'] });
    const r = await kill(), k = js(r).r.k[0]; assert.ok(IDS.includes(k.lg)); assert.ok(js(r).g.bag.some(b => b.id === k.lg)); assert.deepEqual(Object.keys(k).sort(), ['drops', 'exp', 'lg', 'sh']);
    assert.deepEqual(sent, [['draen', Infinity, { t: 'lg', id: k.lg }]]); assert.ok(!js(await kill()).r.k[0].lg); assert.equal(sent.length, 1);
    const L = js(await call('GET', '/admin/api/legend', null, A)), w = L.weeks.find(x => x.wk === L.wk); assert.deepEqual([w.q, w.out, w.n], [1, 1, 3]); assert.equal(L.log.length, 1); assert.equal(L.log[0].who, '용사'); assert.equal(L.log[0].mob, MT[MOB].name); assert.equal(L.log[0].item, IT[k.lg].n);
    /* who may only look sees what is set, and neither the number of the week nor when they came; a player neither */
    await call('POST', '/admin/api/admins', { id: 'look_one', pw: 'long-password-2', role: 'viewer' }, A); const B = await inn('look_one', 'long-password-2'); if (B.cookie) { assert.equal((await call('GET', '/admin/api/own/legend', null, B)).s, 200); assert.equal((await call('GET', '/admin/api/legend', null, B)).s, 403); } assert.equal((await call('GET', '/admin/api/legend', null, auth)).s, 401);
    assert.match(db.d.prepare("SELECT note FROM audit WHERE action = 'own.legend'").get().note, /전설급: 켜짐/);
  } finally { srv.close(); api.close(); db.close(); }
});

test('the page: the pieces the server names, in their own colour while it is on; a line for everyone, a plate for the one who got it', () => {
  const P = require('./page').page(); P.ev("S.bag = [{ id: 'sw_seria', en: 0 }, { id: 'sw_app', en: 0 }]; window.__l = []; log = t => window.__l.push(t); 0");
  assert.equal(P.ev("lgC('sw_seria') + lgN('sw_seria')"), ''); assert.ok(!/ lgd/.test(P.ev('invHtml()')));
  P.ev("lgSet({ ids: ['sw_seria', 'no_such'], f: 1, b: [] })"); assert.equal(P.ev("lgC('sw_seria') + lgN('sw_seria')"), ' lgd lgn'); assert.equal(P.ev("lgC('sw_app')"), ''); assert.equal(P.ev("invHtml().split(' lgd').length"), 2); assert.match(P.ev("mkRow({ id: 'sw_seria', en: 0 })"), /lgn/);
  P.ev("livMsg({ t: 'lg', id: 'sw_seria' }); livMsg({ t: 'lg', id: 'constructor1' })"); assert.deepEqual(JSON.parse(P.ev('JSON.stringify(window.__l)')), ['누군가 세리아 근위검을(를) 얻었습니다.']); assert.equal(P.ev("jo('세리아 근위검을(를)')"), '세리아 근위검을');
  /* in the shop it is asked once more, and its name keeps its colour past the safe level too */
  assert.match(P.ev("SHOP.tab = 'sell'; shopHtml()"), /class="lgn">[^<]*세리아 근위검/); P.ev("window.__s = []; svOp = (k, a) => { window.__s.push(a); return new Promise(() => 0); }; S.bag.forEach((b, i) => { b.u = i + 1; }); svShop('ss_b0_1')"); assert.equal(P.ev('window.__s.length'), 0); assert.match(P.ev('shopHtml()'), /정말 판매/);
  P.ev("SHOP.ct = 0; svShop('ss_b0_1')"); assert.equal(P.ev('window.__s.length'), 1); P.ev("SV.sl = 0; svShop('ss_b1_1')"); assert.equal(P.ev('window.__s.length'), 2, 'any other piece at once'); assert.ok(!/정말 판매/.test(P.ev('shopHtml()')));
  P.ev('lgSet(undefined)'); assert.equal(P.ev("lgC('sw_seria')"), '');
});
