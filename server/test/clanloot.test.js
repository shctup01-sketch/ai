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
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ground() }); live.bossSt = live.bossSt || new BossState(db); const api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4', live }), told = []; live.around = (srv, x, z, r, o) => { if (o.t === 'bw') told.push([srv, r, o]); };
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

test('the flag: the realm hears whose it is, whoever comes in hears it again, and it comes down when nobody won or the guild is no more', async () => {
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ground() }); live.bossSt = live.bossSt || new BossState(db); const api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4', live }), told = []; live.around = (srv, x, z, r, o) => { if (o.t === 'fl') told.push([srv, r, o]); };
  const gid = Number(api.guild.q.add.run('s', '검은늑대', '검은늑대', 'cr_swords', '', 'b', 1).lastInsertRowid), up = { t: 'fl', ty: TY, g: '검은늑대', c: 'cr_swords' }, down = { t: 'fl', ty: TY, g: '', c: '' }; assert.deepEqual(live.flagsOf('s'), []);
  live.onWon('s', TY, gid, 5); assert.deepEqual(told.splice(0), [['s', Infinity, up]]); assert.deepEqual(live.flagsOf('s'), [up]); assert.deepEqual(live.flagsOf('x'), []);
  db.d.prepare("UPDATE guilds SET cr = 'cr_sun' WHERE gid = ?").run(gid); assert.deepEqual(live.flagsOf('s'), [{ ...up, c: 'cr_sun' }], 'another crest: that one is told'); db.d.prepare("UPDATE guilds SET cr = 'cr_swords' WHERE gid = ?").run(gid);
  live.onWon('s', TY, 0, 9); assert.deepEqual(told.splice(0), [['s', Infinity, down]]); assert.deepEqual(live.flagsOf('s'), []);
  live.onWon('s', TY, gid, 12); told.length = 0; api.guild.q.join.run('b', gid, '군주', 'knight_m', 30, 2, 1); const r = api.guild.op_gleave({ bag: [] }, {}, { cid: 'b', srv: 's' }); assert.equal(r.r && r.r.gone, 1, JSON.stringify(r)); assert.deepEqual(told, [], 'not before it is written'); await new Promise(ok => setImmediate(ok)); assert.deepEqual(told.splice(0), [['s', Infinity, down]]); assert.deepEqual(live.flagsOf('s'), []); assert.deepEqual(live.bossSt.won('s', TY), { gid: 0, t: 12 });
  const g2 = Number(api.guild.q.add.run('s', '까마귀단', '까마귀단', 'cr_raven', '', 'c', 1).lastInsertRowid); api.guild.q.join.run('c', g2, '홀로', 'knight_m', 30, 4, 1); live.onWon('s', TY, g2, 20); told.length = 0; api.flagGone(); assert.deepEqual(told, [], 'it stands while the guild does');
  require('../src/chardel').guildOut(db, 'c'); api.cdel.gone('c'); assert.deepEqual(told.splice(0), [['s', Infinity, down]], 'its last character deleted'); assert.deepEqual(live.bossSt.won('s', TY), { gid: 0, t: 20 }); assert.equal(typeof live.guildsGone, 'function'); live.close(); api.close(); db.close();
});

test('on the page: the flag hangs only where its picture is there, six places for the one in the last room, and it is gone with the next word', () => {
  const P = page(), B = 'boss_mantipus', L = () => JSON.parse(P.ev("(() => { const L = []; flgList(L); return JSON.stringify(L.map(q => [q.x, q.z0, q.sh || 0])); })()")); P.ev("P.x = 60; P.z = -130; for (const k of ['wolf', 'raven', 'sh0', 'sh1']) FLG.im[k] = { im: { k }, ok: 1 }; clock = 1");
  assert.equal(P.ev(`FLG.at.${B}.length`), 6); P.ev(`livMsg({ t: 'fl', ty: '${B}', g: '검은늑대', c: 'cr_wolf' })`); P.ev('FLG.pic = []'); assert.deepEqual(L(), [], 'no picture yet: the places stay empty');
  P.ev("FLG.pic = ['cr_wolf']"); const two = L(); assert.equal(two.length, 4); assert.equal(two.filter(q => q[2]).length, 2); P.ev('P.x = 41207; P.z = 8100'); assert.equal(L().length, 8, 'four before the room');
  P.ev(`livMsg({ t: 'fl', ty: '${B}', g: '까마귀', c: 'cr_raven' })`); assert.deepEqual(L(), [], 'another crest, without a picture'); P.ev(`livMsg({ t: 'fl', ty: '${B}', g: '검은늑대', c: 'cr_wolf' })`); assert.equal(L().length, 8); P.ev(`livMsg({ t: 'fl', ty: '${B}', g: '', c: '' })`); assert.deepEqual(L(), []);
  P.ev(`livMsg({ t: 'fl', ty: '${B}', g: 'x', c: 'cr_none' })`); assert.deepEqual(L(), []); const fs = require('fs'), path = require('path'), fresh = page(); for (const c of fresh.ev('FLG.pic.slice()')) for (const f of [c.slice(3), 'sh0', 'sh1']) assert.ok(fs.existsSync(path.join(__dirname, '../../rpg/fx', `flag_${f}.webp`)), f);
});

test('on the page: the eight crests each have their picture of the size told, and the brazier of the village stands and burns only while a flag hangs, in nobody\'s way', () => {
  const P = page(), fs = require('fs'), path = require('path'), R = path.join(__dirname, '../../rpg/'), pic = P.ev('FLG.pic.slice()'); assert.deepEqual(pic, P.ev('GCR.slice()')); const [w, h, n] = P.ev('[FLG.w1, FLG.h1, FLG.n]');
  const size = f => { const b = fs.readFileSync(R + 'fx/' + f), i = b.indexOf('VP8X'); if (i > 0) return [1 + b.readUIntLE(i + 12, 3), 1 + b.readUIntLE(i + 15, 3)]; const l = b.indexOf('VP8L'), v = b.readUInt32LE(l + 9); return [1 + (v & 16383), 1 + (v >>> 14 & 16383)]; }; for (const c of pic) assert.deepEqual(size(`flag_${c.slice(3)}.webp`), [w * n, h * 2], c); for (const v of [0, 1]) assert.deepEqual(size(`flag_sh${v}.webp`), P.ev(`FLG.sh[${v}].slice(2)`).slice());
  const PR = JSON.parse(fs.readFileSync(R + 'world/props.json', 'utf8')).props, say = g => P.ev(`livMsg({ t: 'fl', ty: 'boss_mantipus', g: '${g}', c: '${g ? 'cr_wolf' : ''}' }); flgFire()`), now = () => JSON.parse(P.ev("(() => { const b = WBLK.get('0,-1'), n = A => A.flat().length; return JSON.stringify([n(b.bins), n(b.gb), b.lights.length, (b.ans || []).length, (b.gws || []).length, (b.fdl || []).length, b.q0 || 0]); })()"));
  const F = P.ev('FLG.fire.boss_mantipus.map(q => q[0])'); for (const f of F) assert.ok(PR[f], f); P.X.__P = PR; P.ev(`WPR = window.__P; WP = Object.values(WPR); WPJ = 0; for (const p of WP) if (p.an) p.anP = p.an.map(n => WPR[n]); { const b = { bi: 0, bj: -1, key: '0,-1', st: 1, used: 0, mask: {}, o: [WP.indexOf(WPR.harben_141), 160, 160] }; WBLK.set('0,-1', b); wBuild(b, 1e9); } 0`);
  const was = now(); assert.ok(was[2] >= 1); say(''); assert.deepEqual(now(), was); P.ev("CHUNKS.clear(); CHUNKS.set('x', { ok: 1, seq: 0, at: 0, x0: -1e9, x1: 1e9, y0: -1e9, y1: 1e9, cv: {} }); 0"); for (let k = 0; k < 3; k++) { say('검은늑대'); const on = now(); assert.ok(on[2] === was[2] + PR.harben_141.lts.length && on[3] === was[3] + 1 && on[4] === was[4] + 1, JSON.stringify([was, on])); say('검은늑대'); assert.deepEqual(now(), on, 'told twice: once there'); say(''); assert.deepEqual(now(), was); } });
