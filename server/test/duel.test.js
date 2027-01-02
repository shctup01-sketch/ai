'use strict';
// The duelling ground of a town (src/duel.js): who may strike whom there, that nothing is ever lost there, that a fall is the server's from
// beginning to end, and that everywhere else the rules are what they were.
const test = require('node:test'), assert = require('node:assert');
const { Live, SKNET } = require('../src/live'), { Tickets } = require('../src/tickets'), { Bucket } = require('../src/ratelimit'), { Ops } = require('../src/ops'), { ground } = require('./ground'), E = require('../src/econ');
const BOX = [[-50, -40], [-20, -40], [-20, -28], [-50, -28]], IN = [-40, -34], IN2 = [-30, -34], OUTSIDE = [-40, -26.5], FIELD = [-95.04, 55.44];
function world(o) {
  o = o || {}; const rows = {}, db = { char: cid => rows[cid] || null, saveChar: (acc, cid, d) => { rows[cid].data = JSON.stringify(d); rows[cid].n = (rows[cid].n || 0) + 1; return true; } }, T = ground(), t0 = T.world.towns[0];
  const world = Object.assign({}, T.world, { towns: [Object.assign({}, t0, o.no ? {} : { duel: o.box || BOX, scare: [[-40, -24], [-30, -24]] }), ...T.world.towns.slice(1)] }), ter = Object.assign(Object.create(Object.getPrototypeOf(T)), T, { world });
  const live = new Live({ cfg: o.cfg || {}, db, tickets: new Tickets(), terrain: ter }); clearInterval(live.tickT); clearInterval(live.cntT); live.R = () => 0.99; const R = live.realm('draen'), fell = []; live.onFall = (...a) => fell.push(a); let n = 0;
  const add = (nm, lv, at, o) => { o = o || {}; const id = ++n, cid = o.cid || 'c' + id, ch = o.ch || 'knight_m'; if (!rows[cid]) rows[cid] = { cid, acc: 'a' + cid, nm, ch, lv, srv: 'draen', data: JSON.stringify({ lv, exp: 1000, ch, bag: [{ id: 'sw_app', en: 2 }], skl: o.skl || {}, eq: { wpn: { id: 'sw_app', en: 0 } }, st: {}, _sv: { al: o.al || 0 } }) };
    const got = [], p = { id, sl: id, cid, acc: 'a' + cid, nm, ch, realm: R, x: Math.round(at[0] * 100), z: Math.round(at[1] * 100), d: 0, a: 0, ap: { pk: 0 }, av: 0, mv: 0, sn: new Int32Array(256), mn: new Int32Array(384), seen: new Map(), mseen: new Map(), vwx: 1e9, vwz: 1e9, last: 0, alive: true, drops: 0, dead: false,
      bucket: new Bucket(1e6, 1e6, 0), chat: new Bucket(1, 4, 0), shout: new Bucket(1, 2, 0), hits: new Bucket(1e6, 1e6, 0), def: { ac: 10, ev: 0, dr: 0 }, hpE: 500, hm: 500, hb: 0, hbT: Date.now() / 1000, got, ws: { readyState: 1, bufferedAmount: 0, send: s => got.push(JSON.parse(String(s))), close() {}, terminate() {} } };
    live.capSet(p, rows[cid]); R.ps.set(id, p); R.place(p); live.all.add(p); return p; };
  const hit = (a, b, v, t) => { live.pvpHit(a, { L: [[b.id, v || 40]] }, t || 100); return last(a, 'pn'); }, mv = (p, at, o) => live.onMsg(p, JSON.stringify(Object.assign({ t: 'mv', x: Math.round(at[0] * 100), z: Math.round(at[1] * 100), d: 0, a: 0, f: 0, h: 500, hm: 500 }, o)), false);
  return { live, R, add, hit, mv, rows, fell, data: p => JSON.parse(rows[p.cid].data), tick: t => live.duel.tick([...R.ps.values()], t) };
}
const last = (p, t) => p.got.filter(m => m.t === t).pop(), at = p => [p.x / 100, p.z / 100], now = () => Date.now() / 1000;
const kept = (W, p, was) => { assert.deepEqual(W.data(p), was, p.nm + ': the save is untouched'); assert.ok(!last(p, 'pl')); };

test('inside, any two may strike each other: any level, one guild; no name turns purple', () => {
  const W = world(), a = W.add('가', 1, IN), b = W.add('나', 60, IN2), c = W.add('다', 5, [-35, -33]); W.live.gidOf = () => 7;
  assert.equal(W.hit(a, b), undefined); assert.equal(b.hpE, 460); assert.equal(last(b, 'ph').v, 40); W.hit(b, a); assert.equal(a.hpE, 460); W.hit(c, b); W.hit(b, c); assert.equal(b.hpE, 420); assert.equal(c.hpE, 460, 'three at once');
  for (const p of [a, b, c]) { assert.equal(p.pk | 0, 0); assert.equal(p.ap.lw | 0, 0); } assert.equal(W.live.fights.M.size, 0, 'nothing is remembered'); assert.equal(W.live.pur.size, 0);
});

test('one of a party is never struck', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), c = W.add('다', 30, [-35, -33]); W.live.byName.set('draen:나', b); W.live.party.msg(a, { k: 'inv', n: '나' }, 100); W.live.party.msg(b, { k: 'yes', i: last(b, 'pty').i }, 101);
  assert.equal(W.hit(a, b).c, 'party'); assert.equal(b.hpE, 500); W.hit(a, c); assert.equal(c.hpE, 460, 'side against side');
});

test('the line: from inside out, from outside in, and outside both, nothing lands', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, OUTSIDE), c = W.add('다', 30, [-38, -26.5]);
  assert.equal(W.hit(a, b).c, 'line'); assert.equal(W.hit(b, a).c, 'line'); assert.equal(W.hit(b, c, 40, 200).c, 'safe'); for (const p of [a, b, c]) { assert.equal(p.hpE, 500); assert.equal(p.pk | 0, 0); }
  // an arrow loosed while both were inside counts by where the two are when it lands; four named at once are judged one by one
  const d = W.add('라', 30, IN2); W.live.pvpHit(a, { L: [[b.id, 40], [d.id, 40], [c.id, 40]] }, 300); assert.equal(d.hpE, 460); assert.equal(b.hpE, 500); assert.equal(c.hpE, 500); W.mv(d, [-30, -27], { h: 460 }); W.hit(a, d, 40, 400); assert.equal(d.hpE, 460);
  // the client's word for where it is does not help: a spot it cannot have reached is refused
  const e = W.add('마', 30, FIELD); W.mv(e, IN); assert.deepEqual(at(e), FIELD); assert.notEqual(W.hit(a, e, 40, 500), undefined); assert.equal(e.hpE, 500);
});

test('a town with no duelling ground, and the other towns, are as safe as ever; the field is as it was', () => {
  const W = world({ no: 1 }), a = W.add('가', 30, IN), b = W.add('나', 30, IN2); assert.equal(W.hit(a, b).c, 'safe'); a.hpE = 0; W.live.down(a); assert.ok(W.data(a).exp < 1000, 'and a fall there costs what it did'); assert.ok(!last(a, 'du'));
  const V = world(), c = V.add('다', 30, [600, -300]), d = V.add('라', 30, [603, -300]); assert.equal(V.hit(c, d).c, 'safe');
  const e = V.add('마', 30, FIELD), f = V.add('바', 30, [-93, 55.44]), g = V.add('사', 15, [-94, 55.44]); V.hit(e, f, 40, 100); assert.equal(e.pk, 1, 'purple'); assert.equal(V.hit(e, g, 40, 200).c, 'guard');
  f.hpE = 10; V.hit(e, f, 40, 200); assert.equal(e.al, -3000); assert.equal(f.down, 1); assert.ok(V.data(f).exp < 1000); assert.ok(!last(f, 'du')); assert.equal(last(e, 'pk').f, 0);
});

test('with fighting turned off on the server the duelling ground stays open, and only that', () => {
  const W = world({ cfg: { PVP: '0' } }), a = W.add('가', 30, IN), b = W.add('나', 5, IN2), c = W.add('다', 30, OUTSIDE), e = W.add('라', 30, FIELD), f = W.add('마', 30, [-93, 55.44]), was = W.data(b);
  assert.equal(W.hit(a, b), undefined); assert.equal(b.hpE, 460); assert.equal(W.hit(a, c, 40, 200).c, 'off'); assert.equal(c.hpE, 500); assert.equal(W.hit(e, f, 40, 300).c, 'off'); assert.equal(f.hpE, 500); assert.equal(e.pk | 0, 0);
  b.hpE = 5; W.hit(a, b, 40, 400); assert.equal(last(b, 'du').k, 'down'); kept(W, b, was);
});

test('blows of a duel cut no healing, neither there nor afterwards; a fight in the field still does, but not inside', () => {
  const W = world({ cfg: { PVP_HEAL: '0.5' } }), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), S = W.live.sup; W.hit(a, b, 40, 100);
  assert.ok(!(a.pvT > 0) && !(b.pvT > 0)); assert.ok(!last(a, 'pv') && !last(b, 'pv'), 'and the client is told of nothing'); assert.equal(S.pvK(b, 101), 1); b.x = FIELD[0] * 100; b.z = FIELD[1] * 100; assert.equal(S.pvK(b, 101), 1);
  a.x = b.x + 200; a.z = b.z; W.hit(a, b, 40, 200); assert.equal(S.pvK(b, 201), 0.5); assert.equal(last(b, 'pv').k, 0.5); b.x = IN2[0] * 100; b.z = IN2[1] * 100; assert.equal(S.pvK(b, 202), 1, 'as ever inside'); b.hpE = 100; assert.equal(S.heal(b, 60, b, 202), 60);
});

test('a summon never strikes a player: the only blow on one is its owner\'s own, by name', () => {
  const W = world(), a = W.add('가', 30, IN, { ch: 'druid_m' }), b = W.add('나', 30, IN2); a.pets = [{ i: 0, x: a.x, z: a.z, own: a, pet: 1 }]; a.petH = [{ hp: 100 }];
  for (const m of [{ t: 'ph', L: [[b.id, 40, 0]], pt: 0 }, { t: 'mh', L: [[b.id, 40, 0]], pt: 0 }]) { const h = b.hpE; W.live.onMsg(a, JSON.stringify(m), false); assert.ok(b.hpE === h || m.t === 'ph'); } b.x = OUTSIDE[0] * 100; b.z = OUTSIDE[1] * 100; const h = b.hpE; W.live.onMsg(a, JSON.stringify({ t: 'ph', L: [[b.id, 40, 0]], pt: 0 }), false); assert.equal(b.hpE, h);
});

test('a fall costs nothing, whoever falls; the winner gains and loses nothing', () => {
  for (const al of [0, 32767, -20000]) { const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2, { al }), wa = W.data(a), wb = W.data(b); W.live.R = () => 0; b.def.ev = 0; b.hpE = 10; W.live.R = () => 0.99; W.hit(a, b);
    assert.equal(b.down, 1); assert.equal(W.fell.length, 0, 'nothing dropped'); kept(W, a, wa); kept(W, b, wb); assert.equal(a.al, 0); assert.equal(a.pk | 0, 0); assert.equal(b.pk, al < 0 ? 2 : 0, 'the name keeps its colour'); assert.equal(last(a, 'pk').f, 2); assert.deepEqual(last(b, 'du'), { t: 'du', k: 'down', s: 3 }); }
});

test('a purple or a red one inside: struck without blame as anywhere, and their time runs on as it was', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), c = W.add('다', 30, [-35, -33], { al: -500 }); W.live.pur.set(b.cid, 160); W.live.alSet(b, 0, 100); assert.equal(b.pk, 1);
  W.hit(b, a, 40, 110); W.hit(a, b, 40, 111); W.hit(a, c, 40, 112); assert.equal(W.live.pur.get(b.cid), 160, 'no longer, no shorter'); assert.equal(a.pk | 0, 0); a.hpE = 5; W.hit(c, a, 40, 113); assert.equal(c.al, -500); assert.equal(a.down, 1);
});

test('a duel is no excuse outside: who struck me inside is still blameless there', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2); W.hit(a, b, 40, 100); a.x = b.x = FIELD[0] * 100; a.z = b.z = FIELD[1] * 100; b.x += 200; W.hit(b, a, 40, 110); assert.equal(b.pk, 1, 'purple, as for any first blow'); a.hpE = 5; W.hit(b, a, 40, 200); assert.equal(b.al, -3000);
});

test('the fallen are the server\'s: three seconds down, then just outside with everything full', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, [-30, -30]); b.hpE = 10; const t = now(); W.hit(a, b, 40, t); assert.equal(b.dead, true); assert.equal(b.hpE, 0);
  // what its client says meanwhile counts for nothing: standing up on the spot, or walking off
  W.mv(b, [-30, -30], { f: 1, h: 0 }); W.mv(b, [-30, -30], { f: 0, h: 500 }); assert.equal(b.dead, true); W.mv(b, [-35, -30]); assert.deepEqual(at(b), [-30, -30]); assert.equal(W.hit(a, b, 40, t + 2).c, 'down'); assert.equal(W.hit(b, a, 40, t + 2).c, 'down'); assert.equal(a.hpE, 500);
  W.tick(t + 2.9); assert.equal(last(b, 'du').k, 'down'); W.tick(t + 3.1); const u = last(b, 'du'); assert.equal(u.k, 'up'); const p = [u.x / 100, u.z / 100]; assert.deepEqual(at(b), p); assert.equal(W.live.duel.at(...p), null, 'outside'); assert.ok(W.live.inTown(...p)); assert.ok(Math.hypot(p[0] + 30, p[1] + 30) < 6, 'close by: ' + p); assert.ok(!W.live.terrain.blocked(p[0], p[1], 0.3));
  // the old messages still on their way do not put it back; then it stands there
  W.mv(b, [-30, -30], { f: 1, h: 0 }); W.mv(b, [-30, -30], { f: 0 }); assert.equal(b.dead, true); assert.deepEqual(at(b), p); const n = b.got.length; W.tick(t + 4); assert.equal(b.got.length, n); W.tick(t + 5.2); assert.equal(last(b, 'du').k, 'up', 'said again until it is heard');
  W.mv(b, p, { f: 0, h: 500 }); assert.equal(b.dead, false); assert.equal(b.down, 0); assert.equal(b.hpE, 500); assert.ok(!b.du); W.mv(b, [p[0], p[1] + 0.5]); assert.deepEqual(at(b), [p[0], p[1] + 0.5]); assert.equal(W.hit(a, b, 40, t + 10).c, 'line');
  W.mv(b, [-30, -29]); W.hit(a, b, 40, t + 11); assert.equal(b.hpE, 460, 'and may go in again');
});

test('a client that falls by its own count first is treated the same', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), was = W.data(b); W.hit(a, b, 40, now()); W.mv(b, IN2, { f: 1, h: 0 }); assert.equal(b.down, 1); assert.ok(b.du); kept(W, b, was); assert.ok(last(b, 'du'));
});

test('struck inside and fallen a step outside: still the duel. In the field, or by a monster\'s blow: not', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, [-30, -29]), was = W.data(b), t = now(); W.hit(a, b, 40, t); W.mv(b, [-30, -27.5]); W.mv(b, [-30, -27.5], { f: 1, h: 0 }); assert.ok(b.du); kept(W, b, was);
  const c = W.add('다', 30, IN2); W.hit(a, c, 40, t); c.x = FIELD[0] * 100; c.z = FIELD[1] * 100; W.live.down(c, t + 5); assert.ok(W.data(c).exp < 1000); assert.ok(!c.du);
  const d = W.add('라', 30, [-30, -29]); W.hit(a, d, 40, t); W.live.duel.other(d); W.mv(d, [-30, -27.5]); W.live.down(d, t + 1); assert.ok(W.data(d).exp < 1000, 'something else struck since');
  const e = W.add('마', 30, [-30, -29]); W.hit(a, e, 40, t); W.mv(e, [-30, -27.5]); W.live.down(e, t + 11); assert.ok(W.data(e).exp < 1000, 'long after');
});

test('the line drops while one lies there: nothing is lost then or on coming back', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, [-30, -30], { cid: 'cx' }), was = W.data(b), t = now(); b.hpE = 5; W.hit(a, b, 40, t); W.live.leave(b); const lp = W.live.lastPos.get('cx'); assert.equal(W.live.duel.at(lp[0] / 100, lp[1] / 100), null, 'kept outside'); assert.ok(!W.R.ps.has(b.id));
  for (const p of [[-30, -30], [lp[0] / 100, lp[1] / 100]]) { const c = W.add('나', 30, p, { cid: 'cx' }); c.hpE = null; W.mv(c, p, { f: 1, h: 0 }); assert.ok(c.du, 'it still lies there on its own screen: up again in three seconds'); kept(W, c, was); W.live.leave(c); }
  assert.equal(a.pk | 0, 0); W.live.leave(a); assert.ok(!W.R.ps.size);
});

test('felled by a blow still on its way to their screen: in a duel that is a fall of the duel, in the field a kill', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), t = now(), was = W.data(b), wa = W.data(a); W.hit(a, b, 40, t); W.mv(b, IN2, { h: 30, b: 0 });   /* its screen shows 30 left and has not heard of the 40 */
  assert.equal(b.down, 1); assert.equal(last(b, 'du').k, 'down'); assert.equal(last(a, 'pk').f, 2); kept(W, b, was); kept(W, a, wa); assert.equal(a.al, 0); assert.equal(a.pk | 0, 0);
  const V = world(), c = V.add('다', 30, FIELD), d = V.add('라', 30, [-93, 55.44]); V.hit(c, d, 40, now()); V.mv(d, [-93, 55.44], { h: 30, b: 0 }); assert.equal(d.down, 1); assert.ok(!last(d, 'du')); assert.equal(last(c, 'pk').f, 0); assert.equal(c.al, -3000); assert.ok(V.data(d).exp < 1000);
  /* up again, with all it was told of behind it: full, and struck as anybody */
  W.tick(now() + 3.1); const u = last(b, 'du'); assert.equal(u.k, 'up'); W.live.onMsg(b, JSON.stringify({ t: 'mv', x: u.x, z: u.z, d: 0, a: 0, f: 0, h: 500, hm: 500, b: 40 }), false); assert.equal(b.down, 0); assert.equal(b.hpE, 500);
});

test('no healing across the line; inside it helps as anywhere', () => {
  const skl = Object.fromEntries(E.GD.SKD.archer.filter(s => s.job === 'd').map(s => [s.id, 1])), W = world(), h = W.add('드', 70, OUTSIDE, { ch: 'druid_m', skl }), q = W.add('가', 30, [-40, -30]), k = id => SKNET.indexOf(id); q.hpE = 100; assert.equal(h.jobS, 'd'); W.live.gidOf = () => 7;
  W.live.sup.msg(h, { k: k('n_heal'), to: q.id }, 100); assert.equal(last(h, 'fn').c, 'line'); W.live.sup.msg(h, { k: k('n_storm') }, 110); W.live.sup.msg(h, { k: k('n_grove') }, 120); W.live.sup.tick(W.R, 122); assert.equal(q.hpE, 100); assert.ok(!last(q, 'fh'));
  q.rgS = { v: 20, n: 3, t: 130, by: h, k: 0 }; W.live.sup.tick(W.R, 130); assert.equal(q.hpE, 100, 'nor what was laid on them before they went in'); W.mv(h, [-40, -29]); W.live.sup.msg(h, { k: k('n_heal'), to: q.id }, 200); assert.ok(q.hpE > 100);
});

test('one takes from one other at most 18 % of full HP a second and a quarter at once; the rest is lost, and the field knows no such thing', () => {
  const W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2), c = W.add('다', 30, [-35, -33]), d = W.add('라', 30, [-36, -33]), V = 200; for (const p of [a, c, d]) p.cap = 1e6; const lost = () => 500 - b.hpE;
  W.live.pvpHit(a, { L: [[b.id, 90], [b.id, V], [b.id, V], [b.id, V]] }, 100); assert.equal(lost(), 125, 'a quarter at once'); assert.deepEqual(a.got.filter(m => m.t === 'pa').map(m => [m.v, m.o | 0]), [[90, 0], [35, 0], [0, 1], [0, 1]], 'what went in is what is shown'); assert.deepEqual(b.got.filter(m => m.t === 'ph').map(m => m.v), [90, 35]);
  W.hit(a, b, V, 100.5); assert.equal(lost(), 170); W.hit(a, b, V, 101); assert.equal(lost(), 215); W.hit(c, b, V, 101); assert.equal(lost(), 340, 'each has a share of their own'); W.hit(d, b, V, 101); assert.equal(lost(), 465); assert.equal(b.down | 0, 0); W.hit(a, b, V, 101.5); assert.equal(b.down, 1, 'three on one'); assert.equal(b.duB, null);
  /* alone, however fast: four seconds; a slow one is not held back, nor is a wait saved up beyond the quarter */
  const X = world(), e = X.add('마', 30, IN), f = X.add('바', 30, IN2); e.cap = 1e6; let t = 100; for (; !f.down && t < 120; t += 0.05) X.hit(e, f, V, t); assert.ok(t - 100 > 4.1 && t - 100 < 4.4, String(t - 100));
  const Y = world(), g = Y.add('사', 30, IN), h = Y.add('아', 30, IN2); g.cap = 1e6; for (let i = 0; i < 5; i++) Y.hit(g, h, 80, 100 + i); assert.equal(h.hpE, 100); h.hpE = 500; Y.hit(g, h, 400, 900); assert.equal(h.hpE, 375);
  /* a dodge is still a dodge; the grove's ward halves what may go in; leaving the ground and coming back brings no fresh share */
  const Z = world(), i = Z.add('자', 30, IN), j = Z.add('차', 30, IN2); i.cap = 1e6; j.wdT = 1e9; Z.hit(i, j, 400, 100); assert.equal(j.hpE, 437); const at0 = i.x; i.x = OUTSIDE[0] * 100; Z.hit(i, j, 400, 100.1); i.x = at0; Z.hit(i, j, 400, 100.1); assert.ok(j.hpE >= 432, String(j.hpE)); j.def.ev = 60; Z.live.R = () => 0; Z.hit(i, j, 400, 200); assert.ok(last(i, 'pa').v === 0 && !last(i, 'pa').o); assert.equal(last(j, 'ph').v, 0);
  const F = world(), k = F.add('카', 30, FIELD), l = F.add('타', 30, [-93, 55.44]); k.cap = 1e6; F.hit(k, l, 400, 100); assert.equal(l.hpE, 100, 'the field as it was');
});

// ---- brought to nothing by the server's count, while a skill of their own may have stopped the blow (live.js HOLD)
const SH = { ch: 'mage_m', skl: { m_mshield: 1 } }, zero = (W, a, b, t) => { b.hpE = 30; b.hm = 500; b.hb = 750; b.hbT = t; W.hit(a, b, 40, t); }, say = (W, p, h, t, o) => W.live.vit(p, h > 0 ? 0 : 1, h, 500, t, o && 'b' in o ? o.b : p.bs);
test('without such a skill one falls at once; with one, at their own word, or after a second and a half without any', () => {
  const W = world(), a = W.add('가', 30, FIELD), b = W.add('나', 30, [-93, 55.44]), T = 1000; zero(W, a, b, T); assert.equal(b.down, 1); assert.equal(last(a, 'pk').f, 0); assert.equal(last(a, 'pa').h, 0);
  const V = world(), c = V.add('다', 30, FIELD), d = V.add('라', 30, [-93, 55.44], SH), tick = t => { const D = Date.now; Date.now = () => t * 1000; try { V.live.tick(); } finally { Date.now = D; } };
  zero(V, c, d, T); assert.equal(d.down | 0, 0); assert.equal(last(c, 'pa').h, 1, 'the bar of the striker does not say it is over'); assert.ok(!last(c, 'pk')); assert.equal(V.data(d).exp, 1000); say(V, d, 0, T + 0.2); assert.equal(d.down, 1); assert.equal(d.sawDead, 1, 'seen dead already: it may rise again'); assert.equal(last(c, 'pk').f, 0); assert.equal(last(c, 'pa').h, 0); assert.equal(last(c, 'pa').o, 1); assert.equal(c.al, -3000); assert.ok(V.data(d).exp < 1000);
  const e = V.add('마', 30, [-94, 55.44], SH); zero(V, c, e, T + 10); tick(T + 11.4); assert.equal(e.down | 0, 0); tick(T + 11.6); assert.equal(e.down, 1, 'no word'); assert.equal(e.sawDead, 0); assert.ok(V.data(e).exp < 1000);
  /* a word from before the blow is none */
  const f = V.add('바', 30, [-94, 55], SH); zero(V, c, f, T + 20); say(V, f, 30, T + 20.1, { b: 0 }); say(V, f, 30, T + 20.9, { b: 0 }); assert.ok(f.hold && !f.down); say(V, f, 30, T + 21.6, { b: 0 }); assert.equal(f.down, 1);
  /* nor does leaving help */
  const g = V.add('사', 30, [-94, 55], SH); zero(V, c, g, T + 30); assert.ok(g.hold); V.live.leave(g); assert.ok(V.data(g).exp < 1000); assert.equal(last(c, 'pk').v, '사');
});

test('what a shield stopped is given back, for as long as the skill lasts, and then not before it can be cast again; never more than the healing bank', () => {
  const T = 1000, W = world(), a = W.add('가', 30, FIELD), b = W.add('나', 30, [-93, 55.44], SH), save = t => { zero(W, a, b, t); assert.ok(b.hold, 'held at ' + (t - T)); say(W, b, 30, t + 0.1); assert.equal(b.down | 0, 0); assert.equal(b.hpE, 30); assert.ok(!b.hold); };
  save(T); save(T + 5); save(T + 15); zero(W, a, b, T + 16); assert.equal(b.down, 1, 'its time is over');
  const c = W.add('다', 30, [-93, 55.44], SH); c.hd = { m_mshield: { t: T } }; zero(W, a, c, T + 26); assert.equal(c.down, 1, 'not yet'); const d = W.add('라', 30, [-93, 55.44], SH); d.hd = { m_mshield: { t: T } }; zero(W, a, d, T + 28); assert.ok(d.hold, 'it can be cast again');
  /* the cast it is told of begins the time; a second one is not believed before the skill can come again; one not learned not at all */
  const k = id => SKNET.indexOf(id), cast = (p, id) => W.live.onMsg(p, JSON.stringify({ t: 'sk', k: k(id), x: p.x, z: p.z }), false), e = W.add('마', 70, [-93, 55.44], { ch: 'knight_m', skl: { k_wall: 1 } }), n = now(); cast(e, 'k_will'); cast(e, 'k_wall'); assert.deepEqual(Object.keys(e.hd), ['k_wall']); assert.ok(Math.abs(e.hd.k_wall.t - n) < 2); e.hd.k_wall.t = n - 30; cast(e, 'k_wall'); assert.equal(e.hd.k_wall.t, n - 30); e.hd.k_wall.t = n - 55; cast(e, 'k_wall'); assert.ok(e.hd.k_wall.t > n - 2); e.hd.k_wall = { t: n - 10, g: 1 }; cast(e, 'k_wall'); assert.equal(e.hd.k_wall.t, n - 10, 'a guess long past stands'); e.hd.k_wall = { t: n - 1, g: 1 }; cast(e, 'k_wall'); assert.ok(e.hd.k_wall.t > n - 2 && !e.hd.k_wall.g, 'a guess gives way to the cast itself');
  /* the bank */
  const f = W.add('바', 30, [-93, 55.44], SH); zero(W, a, f, T + 50); f.hpE = -400; f.hb = 100; f.hbT = T + 50; say(W, f, 500, T + 50.1); assert.equal(f.down, 1, 'more than anyone could have healed');
  /* the bear-man: only while he is out */
  const g = W.add('사', 30, [-93, 55.44], { ch: 'druid_m', skl: { n_bform: 1 } }); assert.equal(W.live.holdMay(g, T), false); g.ap.su = 'w1m1'; assert.equal(W.live.holdMay(g, T), true); g.ap.su = 'w1'; assert.equal(W.live.holdMay(g, T), false);
});

test('a report that says nothing of the blow lifts no hold: one with no count, or one from before it; and a death is paid for once, whatever the line does', () => {
  const T = 1000, W = world(), a = W.add('가', 30, FIELD), b = W.add('나', 30, [-93, 55.44], SH); zero(W, a, b, T); say(W, b, 30, T + 0.1, { b: undefined }); assert.ok(b.hold); say(W, b, 0, T + 0.2, { b: undefined }); assert.equal(b.down, 1); assert.equal(last(a, 'pk').v, '나'); assert.equal(a.al, -3000);
  const c = W.add('다', 30, [-93, 55.44], SH); c.hpE = 100; c.hm = 500; c.hb = 750; c.hbT = T + 10; W.live.bitten(c, 30, 'arrow', T + 10); W.hit(a, c, 80, T + 10.1); assert.ok(c.hold); say(W, c, 100, T + 10.2, { b: 0 }); assert.ok(c.hold && c.hpE <= 0); say(W, c, 0, T + 10.4); assert.equal(last(a, 'pk').v, '다');
  const n = now(), d = W.add('라', 30, [-93, 55.44], SH); W.live.vit(d, 0, 500, 500, n - 1, 0); zero(W, a, d, n); assert.ok(d.hold); W.live.leave(d); const once = W.data(d).exp; assert.ok(once < 1000); let paid = 0; const sv = W.live.alSave; W.live.alSave = (...q) => { paid++; return sv.apply(W.live, q); };
  const e = Object.assign({}, d, { ws: d.ws, dead: false, down: 0, fellT: undefined, hold: null, hpE: null, up: 0, bs: 0, bl: null }); W.live.vit(e, 1, 0, 500, n + 8, 0); assert.equal(paid, 0, 'the same death'); W.live.vit(e, 0, 500, 500, n + 20, 0); W.live.vit(e, 1, 0, 500, n + 30, 0); assert.equal(paid, 1, 'another one');
});

test('who struck, how, and where it was stay as they were at the blow', () => {
  const T = 1000, W = world(), a = W.add('가', 30, IN), b = W.add('나', 30, IN2, SH), c = W.add('다', 30, [-35, -33]), was = W.data(b); b.hm = 500; b.hpE = 30; b.hb = 750; W.hit(a, b, 40, T); assert.ok(b.hold); W.hit(c, b, 40, T + 0.1); W.live.bitten(b, 5, 'melee', T + 0.2); assert.equal(last(c, 'pa').h, 1); b.x = OUTSIDE[0] * 100; b.z = OUTSIDE[1] * 100;
  say(W, b, 0, T + 0.3); assert.equal(last(a, 'pk').k, '가'); assert.equal(last(a, 'pk').f, 2, 'a duel'); assert.equal(last(b, 'du').k, 'down'); kept(W, b, was); assert.equal(W.data(a)._sv.pk | 0, 0); assert.equal(a.al, 0);
  /* saved from the first blow and felled by the next, still on its way: that one's */
  const V = world(), d = V.add('라', 30, FIELD), e = V.add('마', 30, [-94, 55]), f = V.add('바', 30, [-93, 55.44], SH); zero(V, d, f, T); const one = f.bs; V.hit(e, f, 40, T + 0.1); say(V, f, 30, T + 0.2, { b: one }); assert.ok(f.hold && f.hold.k === e); say(V, f, 0, T + 0.3); assert.equal(last(d, 'pk').k, '마');
});

test('a scarecrow gives nothing, whatever is claimed', () => { const ops = new Ops({ where: null }), d = { lv: 5, exp: 10, ch: 'knight_m', bag: [], eq: {}, gold: 3, _sv: {} }, r = ops.run('kill', d, { k: [{ s: 1 }, { s: 1 }] }, { cid: 'c', srv: 'draen' }); assert.equal(d.exp, 10); assert.equal(d.gold, 3); assert.equal(d.bag.length, 0); assert.equal(r.r.k.length, 2); });

test('the ground may lie at any angle; its way out is open ground outside it, away from the scarecrows', () => {
  const s = Math.SQRT1_2, turn = (u, v) => [-25 + (u - v) * s, -20 + (u + v) * s];
  for (const box of [[turn(-15, -6), turn(15, -6), turn(15, 6), turn(-15, 6)], [turn(-15, 6), turn(15, 6), turn(15, -6), turn(-15, -6)]]) { const W = world({ box }), D = W.live.duel, A = D.L[0]; assert.equal(D.at(...turn(0, 0)), A); assert.equal(D.at(...turn(14.5, 5.5)), A); assert.equal(D.at(...turn(14.5, 6.5)), null); assert.equal(D.at(...turn(-15.5, 0)), null);
    const L = D.exits(A); assert.ok(L.length > 40, String(L.length)); for (const [x, z] of L) { assert.equal(D.at(x, z), null); assert.ok(W.live.inTown(x, z)); assert.ok(!W.live.terrain.blocked(x, z, 0.35)); for (const q of A.T.scare) assert.ok(Math.hypot(q[0] - x, q[1] - z) >= 1); } }
});

// what is wrong with a town's duelling ground as the map has it: every corner and all of its floor open and inside the town, a way out on every side, and the scarecrows 3 m clear of the line
const edge = (P, x, z) => Math.min(...P.map(([ax, az], i) => { const [bx, bz] = P[(i + 1) % P.length], u = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2))); return Math.hypot(ax + (bx - ax) * u - x, az + (bz - az) * u - z); }));
const faults = live => { const out = [], T = live.terrain; for (const A of live.duel.L) { let shut = 0, off = 0; for (let x = A.x0 + 0.25; x < A.x1; x += 0.5) for (let z = A.z0 + 0.25; z < A.z1; z += 0.5) if (live.duel.at(x, z) === A) { if (T.blocked(x, z, 0.05)) shut++; if (!live.inTown(x, z)) off++; }
  if (shut) out.push(A.T.n + ': blocked ground inside'); if (off) out.push(A.T.n + ': outside the town'); if (live.duel.exits(A).length < 40) out.push(A.T.n + ': hardly a way out'); for (const q of A.T.scare || []) if (live.duel.at(...q) || edge(A.P, ...q) < 3) out.push(A.T.n + ': a scarecrow too near the line'); } return out; };
test('the duelling grounds of the real map are laid as they should be, and one laid wrong is told', () => {
  assert.deepEqual(faults(world().live), []); const bad = (box, w) => assert.ok(faults(world({ box }).live).some(q => q.includes(w)), w); bad([[0, -20], [30, -20], [30, -8], [0, -8]], 'blocked'); bad([[-80, -40], [-50, -40], [-50, -28], [-80, -28]], 'outside'); bad([[-50, -38], [-20, -38], [-20, -26], [-50, -26]], 'scarecrow');
  const { Terrain } = require('../src/terrain'), live = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: new Terrain(undefined, 0) }); clearInterval(live.tickT); clearInterval(live.cntT); assert.deepEqual(faults(live), []); for (const t of live.terrain.world.towns) if (t.duel) assert.ok(live.duel.L.some(A => A.T === t), t.n); });

test('a knight\'s chain works there as outside: dragged, bound three seconds, never out of the ground, and no name turns purple', () => {
  const W = world(), a = W.add('가', 30, [-30, -34]), b = W.add('나', 30, [-38, -34]), t = now(); a.safe = true; /* what a page says of everybody who stands in a town, and the ground lies in one */ a.tkS = { s2: t + 4 }; W.live.pvpHit(a, { L: [[b.id, 30, 'atk', 1]] }, t); const o = last(b, 'bd'); assert.ok(o); assert.ok(Math.abs(at(b)[0] + 31.75) < 0.21, String(at(b)[0])); assert.equal(o.r, 3000); assert.equal(a.pk | 0, 0); assert.ok(W.live.duel.both(a, b));
  W.mv(b, [-33, -34]); assert.ok(Math.abs(at(b)[0] + 31.75) < 0.21, 'bound'); b.hpE = 5; W.hit(a, b, 40, t + 1); assert.equal(last(b, 'du').k, 'down'); W.tick(t + 4.2); assert.equal(last(b, 'du').k, 'up'); const u = last(b, 'du'); W.mv(b, [u.x / 100, u.z / 100]); assert.equal(b.dead, false, 'the bond does not outlast a fall');
});
