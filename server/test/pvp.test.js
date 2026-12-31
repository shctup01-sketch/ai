'use strict';
// Player against player and 성향: who may strike whom (safe ground, the first levels, one guild), what a blow and a kill do to
// the names and the numbers, what a fallen 카오틱 loses, and that hunting mends it. The server decides all of it (src/pvp.js, live.js).
const test = require('node:test');
const assert = require('node:assert');
const PVP = require('../src/pvp');
const { Live } = require('../src/live');
const { Tickets } = require('../src/tickets');
const { ground } = require('./ground');
const { Bucket } = require('../src/ratelimit');
const { Ops } = require('../src/ops');

const ter = ground;
const FIELD = [-9504, 5544], TOWN = [-990, 396];
function world(cfg) {
  const rows = {}, db = { char: cid => rows[cid] || null, saveChar: (acc, cid, d) => { rows[cid].data = JSON.stringify(d); rows[cid].lv = d.lv; return true; } };
  const live = new Live({ cfg: cfg || {}, db, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT);
  const R = live.realm('draen'); let n = 0;
  const add = (nm, lv, o) => { o = o || {}; const cid = 'c' + (++n), d = Object.assign({ lv, exp: 1000, ch: 'knight_m', bag: [], eq: { wpn: { id: 'sw_app', en: 0 } }, _sv: { al: o.al || 0 } }, o.d || {});
    rows[cid] = { cid, acc: 'a' + n, nm, ch: 'knight_m', lv, data: JSON.stringify(d), srv: 'draen' };
    const got = [], p = { id: n, cid, acc: 'a' + n, nm, realm: R, x: (o.at || FIELD)[0] + n * 30, z: (o.at || FIELD)[1], ap: { pk: 0 }, av: 0, def: { ac: 10, ev: 0, dr: 0 }, hits: new Bucket(100, 100, 0), seen: new Map(), mseen: new Map(),
      ws: { readyState: 1, bufferedAmount: 0, send: s => got.push(JSON.parse(String(s))) }, hpE: 500, hm: 500, got };
    live.capSet(p, rows[cid]); R.ps.set(p.id, p); return p; };
  return { live, rows, add, data: p => JSON.parse(rows[p.cid].data) };
}
const last = (p, t) => p.got.filter(m => m.t === t).pop();

test('pvp rules: names, the price of a kill, hunting, the chance to drop', () => {
  const S = PVP.settings({});
  assert.equal(PVP.status(0, 0, 10), 0); assert.equal(PVP.status(0, 20, 10), 1); assert.equal(PVP.status(-1, 20, 10), 2);
  assert.equal(PVP.afterKill(500, 0, S), -3000, 'killing one who did nothing: below zero at once'); assert.equal(PVP.afterKill(-3000, 0, S), -6000); assert.equal(PVP.afterKill(500, 1, S), 500, 'a 카오틱 or 보라 costs nothing');
  assert.equal(PVP.afterKill(-32000, 0, S), -32767); assert.equal(PVP.afterHunt(-10, { lv: 20 }, S), 10); assert.equal(PVP.afterHunt(32760, { lv: 20 }, S), 32767);
  assert.equal(PVP.dropChance(-1, S), 1, 'a 카오틱 always drops'); assert.equal(PVP.dropChance(-32767, S), 1); assert.equal(PVP.dropChance(32767, S), 0, 'full 라우풀 never');
  assert.ok(Math.abs(PVP.dropChance(0, S) - 0.01) < 1e-9); assert.ok(Math.abs(PVP.dropChance(16384, S) - 0.005) < 1e-5); assert.ok(PVP.dropChance(30000, S) < PVP.dropChance(10000, S), 'the higher, the rarer');
  assert.equal(PVP.settings({ PVP: '0' }).on, false);
});

test('the colour of a name: its steps, purple before all, told to the others only when the step changes', () => {
  for (const [al, n] of [[-32767, -3], [-22000, -3], [-21999, -2], [-10000, -2], [-9999, -1], [-1, -1], [0, 0], [4999, 0], [5000, 1], [13999, 1], [14000, 2], [32766, 2], [32767, 3]]) { assert.equal(PVP.step(al, 0, 10), n, String(al)); assert.equal(PVP.step(al, 20, 10), 4, al + ' purple'); assert.equal(PVP.step(al, 10, 10), n, 'purple is over'); }
  const W = world(), a = W.add('가', 30, { al: 4990 }), v0 = a.av; assert.equal(a.ap.lw | 0, 0);
  W.live.alSet(a, 4999, 100); assert.equal(a.av, v0, 'the same step: nothing goes out to the others'); assert.equal(last(a, 'al').v, 4999, 'but one is told of the own number');
  W.live.alSet(a, 5000, 100); assert.equal(a.av, v0 + 1); assert.equal(a.ap.lw, 1); assert.equal(a.ap.pk, 0); assert.equal(last(a, 'al').lw, 1); W.live.alSet(a, 13999, 100); assert.equal(a.av, v0 + 1);
  W.live.alSet(a, 32767, 100); assert.equal(a.ap.lw, 3); W.live.alSet(a, 32767, 101); assert.equal(a.av, v0 + 2);
  // the look a player sends says nothing of it: the server's own step is put in
  a.bucket = new Bucket(9, 9, 0); W.live.onMsg(a, JSON.stringify({ t: 'ap', lk: 'knight_m', ly: [], lv: 30, lw: -3 }), false); assert.equal(a.ap.lv, 30); assert.equal(a.ap.lw, 3);
});

test('a purple name shows over every step, a 카오틱 one too, and gives its own colour back', () => {
  const W = world(), a = W.add('가', 30, { al: 20000 }), b = W.add('나', 30), c = W.add('다', 30, { al: -12000 }), d = W.add('라', 30); W.live.R = () => 0.99; assert.equal(a.ap.lw, 2); assert.equal(c.ap.lw, -2);
  W.live.pvpHit(a, { L: [[b.id, 10]] }, 100); assert.equal(a.ap.lw, 4); assert.equal(a.ap.pk, 1); assert.equal(b.ap.lw | 0, 0); W.live.alSet(a, a.al, 161); assert.equal(a.ap.lw, 2); assert.equal(a.ap.pk, 0);
  W.live.pvpHit(c, { L: [[d.id, 10]] }, 100); assert.equal(c.ap.lw, 4); assert.equal(c.ap.pk, 2, 'who may strike it is judged as before'); W.live.alSet(c, c.al, 161); assert.equal(c.ap.lw, -2); assert.equal(c.ap.pk, 2);
});

test('a blow outside town lands, takes the server\'s HP, and turns the one who struck first purple', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99;
  W.live.pvpHit(a, { L: [[b.id, 40]] }, 100);
  assert.equal(b.hpE, 460); assert.equal(last(b, 'ph').v, 40); assert.equal(last(a, 'pa').h, 460);
  assert.equal(a.pk, 1, 'the striker is purple'); assert.equal(a.ap.pk, 1); assert.equal(last(a, 'al').pk, 1); assert.equal(b.pk | 0, 0);
  W.live.pvpHit(b, { L: [[a.id, 40]] }, 101); assert.equal(b.pk | 0, 0, 'striking back at a purple name is no offence'); assert.equal(a.hpE, 460);
  W.live.alSet(a, a.al, 100 + 61); assert.equal(a.pk, 0, 'purple wears off');
});

test('no blow in a town or on safe ground, in either direction', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30, { at: TOWN }), c = W.add('다', 30, { at: TOWN });
  W.live.pvpHit(c, { L: [[b.id, 40]] }, 100); assert.equal(b.hpE, 500); assert.equal(last(c, 'pn').c, 'safe'); assert.equal(c.pk | 0, 0);
  a.x = b.x + 300; a.z = b.z; assert.equal(W.live.pvpNo(a, b, 100), 'safe', 'walking into town ends the fight');
});

test('the first levels neither strike nor are struck', () => {
  const W = world(), lo = W.add('새', 15), hi = W.add('고', 40);
  W.live.pvpHit(hi, { L: [[lo.id, 40]] }, 100); assert.equal(lo.hpE, 500); assert.equal(last(hi, 'pn').c, 'guard'); assert.equal(hi.pk | 0, 0, 'no purple for a blow that never landed');
  W.live.pvpHit(lo, { L: [[hi.id, 40]] }, 100); assert.equal(hi.hpE, 500); assert.equal(last(lo, 'pn').c, 'low');
  const W2 = world(), x = W2.add('가', 16), y = W2.add('나', 16); W2.live.R = () => 0.99; W2.live.pvpHit(x, { L: [[y.id, 10]] }, 100); assert.equal(y.hpE, 490, 'Lv16 is in');
});

test('one guild never fights itself; fighting can be turned off; too far is refused', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.gidOf = () => 7;
  W.live.pvpHit(a, { L: [[b.id, 40]] }, 100); assert.equal(b.hpE, 500); assert.equal(last(a, 'pn').c, 'guild');
  W.live.gidOf = c => c === a.cid ? 7 : 8; b.x = a.x + 2500; W.live.pvpHit(a, { L: [[b.id, 40]] }, 102); assert.equal(last(a, 'pn').c, 'far');
  const W0 = world({ PVP: '0' }), c = W0.add('가', 30), d = W0.add('나', 30); W0.live.pvpHit(c, { L: [[d.id, 40]] }, 100); assert.equal(d.hpE, 500); assert.equal(last(c, 'pn').c, 'off');
});

test('a blow is bounded by the striker\'s own cap and softened by the defender\'s reduction; a dodge takes nothing', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; b.hpE = 1e6; b.def.dr = 5;
  W.live.pvpHit(a, { L: [[b.id, 1e9]] }, 100); const took = 1e6 - b.hpE; assert.ok(took > 0 && took <= a.cap, 'never more than the one-hit bound: ' + took);
  b.def.ev = 30; W.live.R = () => 0.1; const h0 = b.hpE; W.live.pvpHit(a, { L: [[b.id, 50]] }, 130); assert.equal(b.hpE, h0, 'dodged'); assert.equal(last(a, 'pa').v, 0);
});

test('killing one who did nothing: the killer turns 카오틱 and it is saved; killing a 카오틱 costs nothing', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; b.hpE = 30;
  W.live.pvpHit(a, { L: [[b.id, 40]] }, 100);
  assert.equal(b.down, 1); assert.equal(a.al, -3000); assert.equal(a.pk, 2); assert.equal(a.ap.pk, 2); assert.equal(W.data(a)._sv.al, -3000); assert.equal(W.data(a)._sv.pk, 1);
  assert.ok(W.data(b).exp < 1000, 'the fallen, not 카오틱, lost the plain share of EXP'); assert.equal(W.data(b).eq.wpn.id, 'sw_app', 'and the roll (0.99) kept their things');
  const c = W.add('다', 30); a.hpE = 20; W.live.pvpHit(c, { L: [[a.id, 40]] }, 200);
  assert.equal(a.down, 1); assert.equal(c.al, 0); assert.equal(c.pk | 0, 0, 'striking a red name: no purple, no penalty');
});

test('one who struck first and wore the purple off is still fair game for the one they struck', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99;
  W.live.pvpHit(a, { L: [[b.id, 10]] }, 100); W.live.pvpHit(b, { L: [[a.id, 10]] }, 101); a.hpE = 5; W.live.pvpHit(b, { L: [[a.id, 10]] }, 150);
  assert.equal(a.down, 1); assert.equal(b.al, 0, 'self-defence'); assert.equal(b.pk | 0, 0);
});

test('a fallen 카오틱 loses EXP and may drop one thing on the ground; cash goods never fall', () => {
  const W = world(), drops = []; W.live.onFall = (srv, x, z, o) => drops.push(o); W.live.R = () => 0;
  const a = W.add('악', 30, { al: -20000, d: { exp: 5000, bag: [{ id: 'sw_app', en: 3 }] , eq: {} } }), k = W.add('가', 30); a.hpE = 10;
  W.live.pvpHit(k, { L: [[a.id, 40]] }, 100); const d = W.data(a);
  assert.ok(d.exp < 5000, 'EXP lost'); assert.equal(d.bag.length, 0, 'the sword is gone from the bag'); assert.equal(drops.length, 1); assert.equal(drops[0].id, 'sw_app'); assert.equal(drops[0].e.en, 3, 'as it was, +3');
  assert.ok(d._sv.gs >= 1, 'the save counter moved: the client\'s next save cannot bring it back'); assert.equal(last(a, 'pl').id, 'sw_app');
  /* by a monster's hand too, and only once per fall */
  const W2 = world(), dr2 = []; W2.live.onFall = (s, x, z, o) => dr2.push(o); W2.live.R = () => 0; const b = W2.add('악', 30, { al: -100, d: { bag: [{ id: 'hp2', n: 3 }], eq: {} } });
  W2.live.down(b); W2.live.down(b); assert.equal(dr2.length, 1);
  /* 성향 0: a small chance, no EXP lost; full 라우풀: never; the first levels: never */
  const W3 = world(), dr3 = []; W3.live.onFall = (s, x, z, o) => dr3.push(o); const n0 = W3.add('평', 30, { al: 0, d: { exp: 5000 } }), top = W3.add('만', 30, { al: 32767 }), low = W3.add('새', 15, { al: -500 });
  W3.live.R = () => 0.005; W3.live.down(n0); assert.equal(dr3.length, 1, 'rolled under 1 %'); assert.ok(W3.data(n0).exp < 5000, 'and the plain 5 % of EXP');
  W3.live.R = () => 0; W3.live.down(top); W3.live.down(low); assert.equal(dr3.length, 1, 'neither the full 라우풀 nor the Lv15 dropped'); assert.equal(W3.data(low).exp, 1000);
  { const S = PVP.settings({}); assert.equal(PVP.expShare(0, S), 0.05); assert.equal(PVP.expShare(32767, S), 0.05); assert.equal(PVP.expShare(-1, S), 0.1); assert.equal(PVP.expShare(-32766, S), 0.1); assert.equal(PVP.expShare(-32767, S), 0.15);
    const f = (al, exp) => { const d = { lv: 30, exp, bag: [], eq: {}, _sv: { al } }; return PVP.fall(d, S, () => 0.999).exp; }, a5 = f(100, 1e12), a10 = f(-100, 1e12), a15 = f(-32767, 1e12);
    assert.ok(a5 > 0 && a10 === a5 * 2 || Math.abs(a10 - a5 * 2) <= 1, '10 % is twice 5 %'); assert.ok(Math.abs(a15 - a5 * 3) <= 2, '15 % is three times'); assert.equal(f(-100, 7), 7, 'never below the start of the level'); }
  const W4 = world(), dr4 = []; W4.live.onFall = (s, x, z, o) => dr4.push(o); W4.live.R = () => 0.02; W4.live.down(W4.add('평', 30, { al: 0 })); assert.equal(dr4.length, 0, 'most falls at 0 keep everything'); assert.equal(PVP.mayFall({ id: 'hp1' }), false, 'belt potions are counters, not bag goods');
});

test('the dropped thing lies on the ground for anyone, at once', () => {
  const sent = [], ops = new Ops({ where: null, now: () => 1e6 }); ops.onGround = (srv, x, z, o) => sent.push(o);
  const di = ops.dropHere('draen', 10, 20, { id: 'sw_app', n: 1, e: { en: 2 } }); assert.equal(sent[0].t, 'gd'); assert.equal(sent[0].L[0].d, di);
  assert.equal(ops.first(ops.ground.get(di), { cid: 'anyone', gid: 0 }, 1e6), 0, 'no waiting');
});

test('hunting mends 성향', () => {
  const ops = new Ops({ where: null }), d = { lv: 30, exp: 0, ch: 'knight_m', bag: [], eq: {}, _sv: { al: -50 } };
  assert.equal(PVP.afterHunt(d._sv.al, { lv: 30 }, ops.pvp), -20); assert.equal(PVP.afterHunt(0, { lv: 60, boss: 1 }, ops.pvp), 600);
});
