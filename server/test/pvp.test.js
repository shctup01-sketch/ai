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

test('armour between two people: AC below zero turns a weapon aside, one in a hundred for two points and half at most; magic never', () => {
  const S = PVP.settings({}), share = (ac, arm) => { let n = 0, i = 0; for (; i < 1000; i++) if (!PVP.blow(50, { ac, ev: 0, dr: 0 }, S, () => (i + 0.5) / 1000, arm)) n++; return n / 10; };
  for (const [ac, miss] of [[10, 0], [0, 0], [-1, 0.5], [-33, 16.5], [-60, 30], [-100, 50], [-400, 50]]) { assert.equal(share(ac, true), miss, 'AC ' + ac); assert.equal(share(ac, false), 0, 'magic, AC ' + ac); }
  assert.equal(PVP.blow(50, { ac: -100, dr: 3 }, S, () => 0.9, true), 47, 'one that lands is whole, but for the damage reduction'); assert.equal(PVP.blow(50, { ac: -100 }, PVP.settings({ PVP_AC: '0' }), () => 0, true), 50, 'and it can be put out');
  assert.equal(PVP.blow(50, null, S, () => 0, true), 50); assert.equal(PVP.blow(50, { ac: NaN }, S, () => 0, true), 50);
});

test('armour between two people: who strikes with a weapon and who with magic is the server\'s own word', () => {
  const W = world(), b = W.add('나', 30), t = { n: 100 }; W.live.R = () => 0.2; b.def.ac = -60;   /* 30 in a hundred: 0.2 is a miss for a weapon */
  const hit = (p, ...L) => { b.hpE = 1e6; p.dmB = null; p.got.length = 0; W.live.pvpHit(p, { L: L.map(k => k === undefined ? [b.id, 20] : [b.id, 20, k]) }, t.n += 5); return p.got.filter(m => m.t === 'pa').map(m => m.v > 0 ? 1 : 0).join(''); };
  const a = W.add('가', 30), ar = W.add('다', 30), m = W.add('라', 30), d = W.add('마', 30); a.clsS = 'knight'; ar.clsS = 'archer'; m.clsS = 'mage'; d.clsS = 'archer'; d.jobS = 'd';
  assert.equal(hit(a, 'atk', 's1', undefined, 'm_meteor'), '0000', 'a knight, whatever name the blow bears'); assert.equal(hit(ar, 'atk', 's1', 'a_rain'), '000'); assert.equal(hit(m, 'atk', 's1', undefined), '111'); assert.equal(hit(d, 'atk', 'n_thorn'), '11');
  assert.equal(last(b, 'ph').v > 0, true); hit(a, 'atk'); assert.equal(last(b, 'ph').v, 0, 'the one struck is told it went past');
  const land = p => { W.live.R = () => 0.9; assert.equal(hit(p, 'atk'), '1'); W.live.R = () => 0.2; };   /* only a blow that landed can let the spell burst */
  a.mgS = 'm_meteor'; a.mgP = null; assert.equal(hit(a, 'm_meteor', 'm_meteor', 'm_meteor', 'm_meteor'), '1000', 'the spell on the sword is magic, but bursts no oftener than it can');
  a.mgP = null; let n = 0; for (let i = 0; i < 100; i++) { land(a); if (i % 5 === 4) n += +hit(a, 'm_meteor'); } assert.equal(n, 20, 'every honest burst');
  a.mgS = 'm_pillar'; a.mgP = null; n = 0; for (let i = 0; i < 100; i++) { land(a); if (i % 5 === 4) n += [...hit(a, 'm_pillar', 'm_pillar', 'm_pillar', 'm_pillar')].filter(c => c === '1').length; } assert.equal(n, 80);
});

test('armour between two people: a blow that goes past still begins the fight, drags nobody and lets no spell burst; the dodge is a roll of its own', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); a.clsS = 'knight'; b.def.ac = -60; W.live.R = () => 0.2; W.live.ticket = () => true; let drag = 0; W.live.chained = () => { drag++; };
  W.live.pvpHit(a, { L: [[b.id, 50, 'atk', 1]] }, 100); assert.equal(b.hpE, 500); assert.equal(drag, 0); assert.equal(a.pk, 1, 'purple'); assert.equal(last(b, 'ph').v, 0); assert.equal(last(a, 'pa').v, 0);
  W.live.pvpHit(a, { L: [[b.id, 50, 'atk', 2]] }, 101); assert.equal(last(a, 'pa').w, undefined); W.live.R = () => 0.5; W.live.pvpHit(a, { L: [[b.id, 50, 'atk', 1]] }, 102); assert.equal(drag, 1); assert.ok(b.hpE < 500); W.live.pvpHit(a, { L: [[b.id, 50, 'atk', 2]] }, 103); assert.equal(last(a, 'pa').w, 1);
  const S = PVP.settings({}), go = (...r) => PVP.blow(50, { ac: -60, ev: 20 }, S, () => r.shift(), true); assert.equal(go(0.1), 0); assert.equal(go(0.3, 0.2), 0); assert.equal(go(0.3, 0.4), 50);
});

test('the share the character window shows is the one the server rolls', () => {
  const src = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'), f = /const acPk = ac => ([^;]+);/.exec(src)[1], S = PVP.settings({});
  for (const lv of [16, 20, 30, 45, 70]) for (let ac = -2; ac > -170; ac--) { const q = { cap: 1, lvS: lv, def: {} }; Live.prototype.defs.call({}, q, { ac }); assert.equal(new Function('ac', 'S', 'return ' + f)(ac, { lv }), Math.floor(PVP.acMiss(q.def.ac, S)), lv + ' ' + ac); }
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

// ---- the knight's chain on a person (live.js chained)
function chain(W, p, q, now) { p.tkS = { s2: now + 4 }; W.live.pvpHit(p, { L: [[q.id, 30, 'atk', 1]] }, now); return last(q, 'bd'); }
test('the chain drags a person to just before the knight and binds them three seconds; those who stand by are told', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30), c = W.add('다', 30); W.live.R = () => 0.99; a.x = FIELD[0]; a.z = b.z = FIELD[1]; b.x = a.x + 800; const x0 = b.x, d = () => Math.hypot(a.x - b.x, a.z - b.z) / 100;
  const o = chain(W, a, b, 100); assert.ok(o, 'dragged'); assert.deepEqual([o.k, o.q, o.x0, o.x, o.z], [a.id, b.id, x0, b.x, b.z]); assert.ok(Math.abs(d() - 1.75) < 0.21, String(d())); assert.equal(o.r, 3000); assert.ok(last(a, 'bd') && last(c, 'bd')); assert.ok(b.got.findIndex(m => m.t === 'bd') < b.got.findIndex(m => m.t === 'ph'), 'he hears of the chain before he hears of the blow: else a hunter reads his scroll and is pulled back out of the town');
  b.bucket = new Bucket(99, 99, 0); const real = Date.now, mv = (t, x) => { Date.now = () => t * 1000; try { W.live.onMsg(b, JSON.stringify({ t: 'mv', x, z: b.z, d: 0, a: 1, f: 0, h: 470, hm: 500 }), false); } finally { Date.now = real; } }, at = b.x;
  mv(100 + o.f / 1000 + 2.9, at + 100); assert.equal(b.x, at, 'bound'); mv(100 + o.f / 1000 + 3.1, at + 100); assert.equal(b.x, at + 100, 'and loose again');
});
test('a mage dragged off begins no spell; bound after that, the mage may', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; a.x = FIELD[0]; a.z = b.z = FIELD[1]; b.x = a.x + 800; const o = chain(W, a, b, 100), f = o.f / 1000; b.clsS = 'mage'; b.skl = new Set(['m_judge']);
  assert.equal(W.live.castBegin(b, 'm_judge', 100 + f - 0.05), false); assert.equal(W.live.castBegin(b, 'm_judge', 100 + f + 0.05), true); assert.ok(b.pullT > 102.9); assert.ok(o.g > 0); { const c = W.add('다', 30), e = W.add('라', 30); c.x = FIELD[0]; c.z = e.z = FIELD[1]; e.x = c.x + 800; const q = chain(W, c, e, 200), h = q.f / 1000; e.clsS = 'mage'; e.skl = new Set(['m_judge']); assert.equal(W.live.castBegin(e, 'm_judge', 200 + h + 0.1, o.g), false, 'the one before is not this one'); assert.equal(W.live.castBegin(e, 'm_judge', 200 + h + 0.1, q.g), true); }
});
test('no cast, a dodge, a fall, or too far: nobody is dragged', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; a.x = FIELD[0]; a.z = b.z = FIELD[1]; b.x = a.x + 800; const at = b.x;
  W.live.pvpHit(a, { L: [[b.id, 30, 'atk', 1]] }, 100); assert.ok(!last(b, 'bd'), 'no cast'); assert.equal(last(b, 'ph').v, 30);
  b.def.ev = 60; W.live.R = () => 0; assert.ok(!chain(W, a, b, 101), 'dodged'); assert.equal(a.tkS.s2, 0, 'and the cast is spent'); b.def.ev = 0; W.live.R = () => 0.99;
  b.x = a.x + 1300; assert.ok(!chain(W, a, b, 102), 'too far'); b.x = at; b.hpE = 5; assert.ok(!chain(W, a, b, 103), 'fallen'); assert.equal(b.x, at);
});
test('two knights hold one person no longer than they could a monster, and then it is free for a while', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; a.x = FIELD[0]; a.z = b.z = FIELD[1]; b.x = a.x + 400; let held = 0, end = 0;
  for (let t = 0; t < 9; t += 1.5) { b.hpE = 500; const o = chain(W, a, b, 100 + t); if (o.r > 0) { const s = (o.f + o.r) / 1000; held += Math.max(0, 100 + t + s - Math.max(end, 100 + t)); end = Math.max(end, 100 + t + s); } b.got.length = 0; }
  assert.ok(held > 3.2 && held <= 6.01, String(held)); assert.ok(b.pullT <= 109.8, 'the last of them only pulled');
});
test('the chain does not drag through what stands between, nor into a town', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; a.x = FIELD[0]; a.z = b.z = FIELD[1]; b.x = a.x + 800; const wall = b.x / 100 - 3; W.live.inTown = (x) => x < wall; const o = (W.live.pvpNo = () => null, chain(W, a, b, 100)); assert.ok(o.x / 100 >= wall && o.x / 100 < wall + 0.21, String(o.x / 100 - wall));
});
test('a blow of a sword with a spell on it says that it landed, and only then', () => {
  const W = world(), a = W.add('가', 30), b = W.add('나', 30); W.live.R = () => 0.99; W.live.pvpHit(a, { L: [[b.id, 40, 'atk', 2]] }, 100); assert.equal(last(a, 'pa').w, 1);
  W.live.pvpHit(a, { L: [[b.id, 40, 'atk']] }, 101); assert.ok(!('w' in last(a, 'pa'))); b.def.ev = 60; W.live.R = () => 0; W.live.pvpHit(a, { L: [[b.id, 40, 'atk', 2]] }, 102); assert.ok(!('w' in last(a, 'pa')), 'dodged');
});
