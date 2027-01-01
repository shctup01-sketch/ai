'use strict';
// Who may take a boss's spoils first: the guild whose members hurt it most together, or the one without a guild who did more than any guild; and that the realm is told which guild it was.
const test = require('node:test'), assert = require('node:assert');
const E = require('../src/econ'), { Wild } = require('../src/wild'), { Ops } = require('../src/ops'), { Tickets } = require('../src/tickets'), { Db } = require('../src/db'), { Live } = require('../src/live'), { Api } = require('../src/api'), { BossState } = require('../src/bossstate');
const { ground } = require('./ground'), { page } = require('./page'), TY = 'boss_goblin';

// a boss that has just been struck so (by: who → how much) falls; of: who → guild
const fall = (by, of, healed) => { const got = new Map(), W = new Wild(ground(), { now: () => 1e12, salt: 's', ticket: (c, k) => got.set(c, k), side: c => c, ...(of ? { clan: c => of[c] || 0 } : {}) });
  W.kill({ id: 7, type: TY, T: E.MT[TY], raid: E.GD.RAID[TY], x: 1, z: 2, mv: 0, by: new Map(Object.entries(by)), hl: healed ? new Map(Object.entries(healed).map(([c, v]) => [c, { v }])) : null }); return got; };
const first = g => { const k = [...g.values()][0]; return [k.g, k.top]; };

test('a guild\'s blows are one: the most together comes before the most alone', () => {
  assert.deepEqual(first(fall({ a: 500, b: 300, c: 300 }, { a: 1, b: 2, c: 2 })), [2, 'b'], 'two of 300 before one of 500'); assert.deepEqual(first(fall({ a: 500, b: 200, c: 290 }, { a: 1, b: 2, c: 2 })), [1, 'a']);
  assert.deepEqual(first(fall({ b: 250, a: 500, c: 350 }, { a: 1, b: 2, c: 2 })), [2, 'c'], 'in the guild, the one who did the most');
  assert.deepEqual(first(fall({ a: 500, b: 200, c: 290 }, { b: 2, c: 2 })), [0, 'a'], 'one without a guild who did more than any guild'); assert.deepEqual(first(fall({ a: 500, b: 250, c: 290 }, { b: 2, c: 2 })), [2, 'c']);
  assert.deepEqual(first(fall({ a: 400, d: 390, b: 410 }, { b: 2 })), [2, 'b'], 'two without a guild are not one'); assert.deepEqual(first(fall({ a: 300, b: 200 }, {})), [0, 'a']);
});

test('who gets the EXP is as it was, and healing counts for that alone', () => {
  const by = { a: 500, b: 300, c: 300, z: 1 }, was = fall(by), is = fall(by, { a: 1, b: 2, c: 2 }); assert.deepEqual([...is.keys()], [...was.keys()]); assert.ok(!is.has('z')); assert.ok(!('g' in [...was.values()][0])); assert.equal([...was.values()][0].top, 'a');
  const h = fall(by, { a: 1, b: 2, c: 2, h: 1 }, { h: 900 }); assert.ok(h.has('h')); assert.deepEqual(first(h), [2, 'b']);
});

test('the spoils: for 30 seconds the winning guild alone, also for a member who never struck; whoever joins another guild afterwards changes nothing', () => {
  let now = 1e12; const TK = new Tickets(() => now), O = new Ops({ where: null, tickets: TK, R: () => 0.001, now: () => now }); const K = fall({ a: 500, b: 300, c: 300 }, { a: 1, b: 2, c: 2 }), G = { a: 1, b: 2, c: 2, d: 2 };
  const d = () => ({ ch: 'knight_m', lv: 30, exp: 0, gold: 0, bag: [], _sv: {} }), ctx = c => ({ cid: c, gid: G[c] || 0, srv: 's', pos: [1, 2], gidOf: () => 1 /* who is in what guild by now is not asked */ });
  const L = O.run('kill', d(), { k: [{ tk: TK.add('a', K.get('a')) }] }, ctx('a')).r.k[0].drops; assert.ok(L.length > 0); assert.ok(L.every(o => o.w === 30), 'the one who struck most alone waits');
  assert.ok(O.run('kill', d(), { k: [{ tk: TK.add('b', K.get('b')) }] }, ctx('b')).r.k[0].drops.every(o => o.w === 0));
  const pick = c => O.run('pick', d(), { d: [L[0].d] }, ctx(c)).r.got[0]; assert.ok(pick('a').no); assert.ok(pick('e').no); now += 29000; assert.ok(pick('a').no); assert.ok(!pick('d').no, 'a member who did not strike');
  now += 1500; assert.ok(!O.run('pick', d(), { d: [L[1].d] }, ctx('e')).r.got[0].no, 'then anyone');
});

test('the realm is told the guild by its name, it is kept until the boss next falls, and nobody is named when no guild won', () => {
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ground() }); live.bossSt = live.bossSt || new BossState(db); const api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4', live }), told = []; live.around = (srv, x, z, r, o) => told.push([srv, r, o]);
  const gid = Number(api.guild.q.add.run('s', '검은늑대', '검은늑대', 0, '', 'b', 1).lastInsertRowid); live.onWon('s', TY, gid, 5); assert.deepEqual(told, [['s', Infinity, { t: 'bw', ty: TY, g: '검은늑대' }]]); assert.deepEqual(live.bossSt.won('s', TY), { gid, t: 5 }); assert.deepEqual(new BossState(db).won('s', TY), { gid, t: 5 }); assert.equal(live.bossSt.won('x', TY), null);
  live.onWon('s', TY, 0, 9); assert.equal(told.length, 1); assert.deepEqual(live.bossSt.won('s', TY), { gid: 0, t: 9 }); live.close(); api.close(); db.close();
});

test('the living world: it is told as the boss falls, before anybody has asked for the spoils, and it knows by itself who is in which guild', () => {
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ground() }); live.bossSt = live.bossSt || new BossState(db); const api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4', live }), told = []; live.around = (srv, x, z, r, o) => { if (o.t === 'bw') told.push([srv, o.g]); };
  const gid = Number(api.guild.q.add.run('s', '검은늑대', '검은늑대', 0, '', 'b', 1).lastInsertRowid); live.gidOf = c => c === 'b' || c === 'c' ? gid : 0; const K = new Map(); live.onKill = (srv, cid, k) => { K.set(cid, k); return 't'; };
  const W = live.realm('s').wild, hit = by => W.kill({ id: 7, type: TY, T: E.MT[TY], raid: E.GD.RAID[TY], x: 1, z: 2, mv: 0, by: new Map(Object.entries(by)), hl: null }); hit({ a: 500, b: 300, c: 300 });
  assert.equal(K.get('a').g, gid); assert.deepEqual(told, [['s', '검은늑대']], 'once, however many struck'); assert.equal(live.bossSt.won('s', TY).gid, gid); hit({ a: 900, b: 300, c: 300 }); assert.equal(told.length, 1); assert.equal(live.bossSt.won('s', TY).gid, 0);
  live.bossSt.win = () => { throw new Error('full'); }; const e0 = console.error; console.error = () => { }; try { hit({ b: 1, c: 1 }); } finally { console.error = e0; } assert.equal(told.length, 2, 'the world goes on'); live.close(); api.close(); db.close();
});

test('on the screen: one line with both names, and nothing for a monster the page does not know', () => {
  const P = page(); P.ev(`LOG.length = 0; livMsg({ t: 'bw', ty: '${TY}', g: '검은늑대' })`); const L = P.ev('LOG.slice()'); assert.equal(L.length, 1); assert.ok(L[0].includes(E.MT[TY].name) && L[0].endsWith('이긴 혈맹은 「검은늑대」입니다.') && !L[0].includes('(가)'), L[0]);
  P.ev("livMsg({ t: 'bw', ty: 'no_such', g: 'x' })"); assert.equal(P.ev('LOG.length'), 1);
});
