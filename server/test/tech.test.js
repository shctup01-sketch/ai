'use strict';
// The two things 만티푸스 does beside its plain blow (src/tech.js, the numbers: BTECH): what is shown is what counts, stepping aside is enough, nobody comes through a wall
const test = require('node:test'), assert = require('node:assert'), { Wild } = require('../src/wild'), { GD } = require('../src/econ'), { ground } = require('./ground');
const K = 'boss_mantipus', H = GD.TECH[K].hook, L = GD.TECH[K].slam, LATE = GD.TECH[K].late, { word } = require('../src/tech'), AT = [6528, 128], D = Math.hypot, PACE = 3.5;
const walled = q => { const T = Object.create(ground()), hit = (x, z) => q.some(b => x > b[0] && x < b[1] && z > b[2] && z < b[3]), w = T.wBlocked, s = T.solid; T.nav = null; T.wBlocked = function (x, z) { return hit(x, z) || w.call(this, x, z); }; T.solid = function (x, z) { return hit(x, z) || s.call(this, x, z); }; return T; };
function room(o = {}) { let now = Date.UTC(2026, 11, 30, 6), sd = o.seed || 7; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647, W = new Wild(o.walls ? walled(o.walls.map(b => [AT[0] + b[0], AT[0] + b[1], AT[1] + b[2], AT[1] + b[3]])) : ground(), { now: () => now, salt: 's', R }), s = { x: AT[0], z: AT[1], type: o.type || K, ready: 0, mob: null, k: 'boss:t', boss: 1 };
  W.fixed.push(s); W.scan = () => {}; const m = W.spawn(s, null); if (!o.few) m.raid = Object.assign({}, m.raid, { min: 1 }); const F = { W, m, ps: [], out: [], ev: [], t: () => now / 1000,
    add: (x, z, ch) => { const p = { cid: 'p' + F.ps.length, id: 100 + F.ps.length, ch: ch || 'archer_m', hm: 1000, def: { ac: -5, lv: 30, dr: 0 } }; F.put(p, x, z); F.ps.push(p); return p; }, put: (p, x, z) => { p.x = Math.round((AT[0] + x) * 100); p.z = Math.round((AT[1] + z) * 100); }, at: p => [p.x / 100 - m.x, p.z / 100 - m.z],
    step: () => { now += 100; const a = W.tick(0.1, F.ps); for (const h of a) F.out.push({ p: h[0], v: h[2], k: h[3], t: now / 1000 }); for (const [, e] of W.ev.splice(0)) F.ev.push(Object.assign({ at: now / 1000 }, e)); return a; },
    run: (sec, each) => { for (let i = 0; i < Math.round(sec * 10); i++) { if (each && each(i / 10) === false) return; F.step(); } }, until: (f, sec = 40) => { for (let i = 0; i < sec * 10; i++) { if (f()) return true; F.step(); } return false; }, last: f => F.ev.filter(f).pop(), slams: () => F.out.filter(h => h.k === 'slam') };
  F.hit = (p, v = 5) => W.hurt(p, m, v); F.fight = p => { F.hit(p); m.st = 'chase'; m.tgt = p; }; return F; }
// one stands before it (a knight), another off at the given place
const pair = (x, z, o) => { const F = room(o), k = F.add(0, 2.2, 'knight_m'), a = F.add(x, z); F.fight(k); F.hit(a); F.k = k; F.p = a; F.busy = () => { F.hit(k, 1); F.hit(a, 1); }; F.go = (f, sec) => F.until(() => { F.busy(); return f(); }, sec); return F; };
const tell = k => F => F.go(() => F.m.tc && F.m.tc.k === k && F.m.tc.s === 'tell');

test('the hook: shown for a second, then whoever is still in the line is before the boss, held half a second, and free', () => {
  const F = pair(10, 0); assert.ok(tell('hook')(F)); const e = F.last(q => q.k === 'hook'); assert.equal(e.s, 'tell'); assert.equal(e.l, H.t * 1000); assert.equal(e.w, H.w); assert.ok(Math.abs(e.a - Math.atan2(F.at(F.p)[0], F.at(F.p)[1])) < 0.01, 'it points at the one far off, not at the knight');
  const t0 = F.t(); assert.ok(F.go(() => F.m.tc.s === 'pull', 3)); assert.ok(Math.abs(F.t() - t0 - H.t - LATE) < 0.11); const [x, z] = F.at(F.p); assert.ok(Math.abs(D(x, z) - H.to) < 0.3, 'before the boss: ' + D(x, z)); assert.ok(Math.abs(F.p.pullT - F.t() - H.fly - H.free) < 0.01);
  const g = F.last(q => q.s === 'pull'); assert.deepEqual([g.q, g.x, g.z], [F.p.id, F.p.x, F.p.z]); assert.equal(g.f, 350); assert.equal(F.out.filter(h => h.p === F.p).length, 0, 'being dragged does not hurt');
});
test('stepping out of the line is enough, also with 0.2 s of delay; then the hook is stuck and the boss stands still, struck by nobody\'s leave', () => {
  const F = pair(10, 0); tell('hook')(F); F.run(0.4, () => { F.busy(); }); let i = 0; F.run(0.9, () => { F.busy(); F.put(F.p, 10, Math.min(1.8, ++i * PACE * 0.1)); }); assert.equal(F.m.tc.s, 'open'); assert.equal(F.p.pullT, undefined); const at = [F.m.x, F.m.z], t0 = F.last(q => q.s === 'open').at, n = F.out.length;
  F.W.hurt(F.k, F.m, 1, 1.5); assert.ok(F.m.stun > 0, 'it can be stunned'); F.go(() => !F.m.tc, 3); assert.ok(Math.abs(F.t() - t0 - H.miss) < 0.21, 'as long as it says'); assert.deepEqual([F.m.x, F.m.z], at); assert.equal(F.out.length, n, 'no blow while it is stuck');
});
test('the nearest in the line is caught, whoever it was meant for; nobody beside it is', () => {
  const F = pair(12, 0), near = F.add(7, 0.5), by = F.add(7, 2.2), pet = { pet: 1, i: 0, own: F.k, dead: false, def: {}, x: 0, z: 0 }; F.k.pets = [pet]; F.put(pet, 5, 0); tell('hook')(F); F.go(() => F.m.tc.s !== 'tell', 3); assert.equal(F.m.tc.q, near.id); assert.equal(by.pullT, undefined); assert.equal(F.p.pullT, undefined); assert.deepEqual([pet.x, pet.z], [(AT[0] + 5) * 100, AT[1] * 100]);
});
test('never through a wall, never one who only looks on, who stands close, too far, or on safe ground', () => {
  const none = (F, why) => { F.go(() => F.m.tc && F.m.tc.k === 'hook', 20); assert.ok(!F.m.tc || F.m.tc.k !== 'hook', why); };
  none(pair(10, 0, { walls: [[5, 6, -3, 3]] }), 'a wall between'); none(pair(3, 0), 'close'); none(pair(18, 0), 'far'); { const F = pair(10, 0); F.p.safe = 1; none(F, 'safe ground'); } { const F = room(), k = F.add(0, 2.2, 'knight_m'); F.add(10, 0); F.fight(k); F.until(() => { F.hit(k, 1); return F.m.tc && F.m.tc.k === 'hook'; }, 20); assert.ok(!F.ev.some(e => e.k === 'hook'), 'has not struck it'); }
  /* a wall that comes between while the line is shown (one who steps behind it) */ const F = pair(10, 0, { walls: [[8, 8.6, 0.9, 6]] }); tell('hook')(F); F.run(1.2, () => { F.busy(); F.put(F.p, 10, 1.6); }); assert.equal(F.p.pullT, undefined);
});
test('after the drag the axe falls 1.2 s after they are let go, and the slowest walks out of it, 0.2 s late', () => {
  const F = pair(10, 0); F.m.slT = 0; tell('hook')(F); F.m.slT = F.t(); F.go(() => F.m.tc && F.m.tc.k === 'slam', 4); const t0 = F.t(); assert.ok(t0 >= F.p.pullT - 0.01 && t0 - F.p.pullT < 0.11, 'only when they can move'); const [x, z] = F.at(F.p), a = F.m.tc; assert.ok((x * a.x + z * a.z) / D(x, z) > 0.99, 'aimed at them');
  F.run(0.2, F.busy); const p0 = F.at(F.p); let i = 0; /* straight back past its shoulder, in the nearest of the eight ways one walks */ const w = Math.round((Math.atan2(a.x, a.z) + Math.PI * 0.75) / (Math.PI / 4)) * Math.PI / 4; F.go(() => { i++; F.put(F.p, p0[0] + F.m.x - AT[0] + Math.sin(w) * PACE * 0.1 * i, p0[1] + F.m.z - AT[1] + Math.cos(w) * PACE * 0.1 * i); return F.m.tc.s === 'rest'; }, 3); assert.ok(Math.abs(F.t() - t0 - L.t - LATE) < 0.11); assert.ok(!F.slams().some(h => h.p === F.p)); });
test('the axe: everyone in the cone when it falls loses most of all they have (a knight less), nobody beside or behind it', () => {
  const F = room(), k = F.add(0, 2.2, 'knight_f'), far = F.add(1, 7.5), side = F.add(3, 2), back = F.add(0, -2), out = F.add(0, 8.6), l = F.add(0.5, 3); k.def.dr = 7; F.fight(k); F.until(() => { F.hit(k, 1); return F.m.tc && F.m.tc.k === 'slam'; }); assert.equal(F.slams().length, 0); F.m.dm = F.m.raid.dm; F.put(l, 4, 0); F.until(() => F.m.tc.s === 'rest', 3);
  const v = new Map(F.slams().map(h => [h.p, h.v])); assert.equal(v.get(k), 1000 * L.kn - 7); assert.equal(v.get(far), 1000 * L.hit); for (const p of [side, back, out, l]) assert.ok(!v.has(p)); assert.equal(v.size, 2);
});
test('few against it, or ten minutes gone: harder, as its other blows', () => { const F = room({ few: 1 }), k = F.add(0, 2.2); F.fight(k); F.until(() => { F.hit(k, 1); return F.slams().length; }); assert.equal(F.m.lone, 1); assert.equal(F.slams()[0].v, Math.round(1000 * L.hit * 2.5)); });
test('the aim stays where it was shown: a taunt is heeded only after, a stun does not stop it', () => {
  const F = pair(0.5, 2.4); tell('slam')(F); const a = [F.m.tc.x, F.m.tc.z], t0 = F.t(), n = F.add(-6, 0, 'knight_m'); F.hit(n); F.W.hurt(F.k, F.m, 1, 1.5); assert.deepEqual(F.W.taunt(n, 8, 6), [F.m.id]); F.go(() => { assert.deepEqual(F.m.tc && [F.m.tc.x, F.m.tc.z], a); assert.notEqual(F.m.tgt, n); return F.m.tc.s === 'rest'; }, 3); assert.ok(Math.abs(F.t() - t0 - L.t - LATE) < 0.11); F.go(() => !F.m.tc, 3); assert.equal(F.m.tgt, n);
});
test('each has its own time to come back, there is a pause between them, and no blow without a sign strikes all round', () => {
  const F = pair(10, 0); let n = 0; F.run(90, () => { F.busy(); F.put(F.p, 10, (n++ / 40 | 0) % 2 ? 2 : -2); }); const hk = F.ev.filter(e => e.k === 'hook' && e.s === 'tell').map(e => e.at), sl = F.ev.filter(e => e.k === 'slam' && e.s === 'tell').map(e => e.at); assert.ok(hk.length >= 5 && sl.length >= 6, hk.length + ' ' + sl.length);
  for (const [q, c] of [[hk, H.cd], [sl, L.cd - L.early]]) for (let i = 1; i < q.length; i++) assert.ok(q[i] - q[i - 1] > c - 0.11, 'too soon: ' + (q[i] - q[i - 1])); assert.ok(F.out.every(h => h.k === 'melee' && h.p === F.k || h.k === 'slam' || h.k.startsWith('db:') || h.p === F.p && h.k === 'melee')); const by = F.out.filter(h => h.k === 'melee' && h.p === F.p); assert.equal(by.length, 0);
});
test('killed, left alone or gone home in the middle of it: the sign is taken back', () => {
  let F = pair(10, 0); tell('hook')(F); F.W.kill(F.m); F.step(); assert.equal(F.last(() => 1).s, 'x'); assert.equal(F.m.tc, null); assert.equal(F.W.code(F.m), 3);
  F = pair(10, 0); tell('hook')(F); F.W.whole(F.m); F.step(); assert.equal(F.last(() => 1).s, 'x'); assert.equal(F.m.tc, null); F.run(3); assert.ok(!F.ev.slice(-1)[0].k);
  F = pair(10, 0); tell('hook')(F); F.go(() => F.m.tc.s === 'pull', 3); F.p.dead = true; F.go(() => !F.m.tc, 3); assert.ok(!F.ev.slice(-2).some(e => e.k === 'slam'), 'nobody left to strike');
});
test('no other boss has any of it', () => { assert.deepEqual(Object.keys(GD.TECH), [K]); const F = room({ type: 'boss_crypt' }), k = F.add(0, 2.2, 'knight_m'), a = F.add(10, 0); F.fight(k); F.run(60, () => { F.hit(k, 1); F.hit(a, 1); assert.ok(!F.m.tc); }); assert.equal(F.ev.length, 0); });
// the live server: what is told to whom, and whose word counts for the place of one who is being dragged
test('live: those who see the boss are told, the dragged one stays where the server put it until it is over, one who comes in the middle sees the rest', () => {
  const { Live } = require('../src/live'), { Tickets } = require('../src/tickets'), { Bucket } = require('../src/ratelimit'), real = Date.now; let now = Date.UTC(2026, 11, 30, 6), n = 0; Date.now = () => now; const rows = {};
  try { const live = new Live({ cfg: {}, db: { char: c => rows[c] || null, saveChar: () => true }, tickets: new Tickets(), terrain: ground() }); clearInterval(live.tickT); clearInterval(live.cntT); const R = live.realm('draen'), W = R.wild, s = { x: AT[0], z: AT[1], type: K, ready: 0, mob: null, k: 'boss:t', boss: 1 };
    const add = (x, z, ch) => { const cid = 'c' + (++n); rows[cid] = { cid, acc: 'a' + n, nm: '시험' + n, ch, lv: 30, data: JSON.stringify({ lv: 30, exp: 1000, ch, bag: [], eq: {}, _sv: { al: 0 } }), srv: 'draen' };
      const p = { id: n, cid, acc: 'a' + n, nm: '시험' + n, realm: R, x: Math.round((AT[0] + x) * 100), z: Math.round((AT[1] + z) * 100), d: 0, a: 0, mv: 0, ap: { pk: 0, lk: ch }, av: 0, ch, def: { ac: -5, ev: 0, dr: 0, lv: 30 }, hits: new Bucket(100, 100, 0), bucket: new Bucket(1000, 1000, 0), seen: new Map(), mseen: new Map(), sn: new Int32Array(256), mn: new Int32Array(384), sl: 0, vwx: 1e9, vwz: 1e9, mvT: 0, fillT: 0, drops: 0, cell: null, hpE: 1000, hm: 1000, hb: 1500, hbT: now / 1000, dead: false, got: [] };
      p.ws = { readyState: 1, bufferedAmount: 0, send: q => p.got.push(JSON.parse(String(q))), close: () => {} }; live.capSet(p, rows[cid]); R.ps.set(p.id, p); live.all.add(p); R.place(p); return p; };
    const k = add(0, 2.2, 'knight_m'), a = add(10, 0, 'archer_m'); W.fixed.push(s); W.scan = () => {}; const m = W.spawn(s, null); m.raid = Object.assign({}, m.raid, { min: 1 }); W.hurt(k, m, 5); W.hurt(a, m, 5); m.st = 'chase'; m.tgt = k;
    const step = () => { now += 100; W.hurt(k, m, 1); W.hurt(a, m, 1); live.tick(); }, bt = (p, f) => p.got.find(q => q.t === 'bt' && f(q)), until = (f, c = 200) => { while (c-- > 0) { if (f()) return true; step(); } return false; };
    assert.ok(until(() => bt(a, q => q.k === 'hook' && q.s === 'tell'))); assert.ok(bt(k, q => q.s === 'tell'), 'both see it');
    const c = add(6, 6, 'mage_m'); assert.ok(until(() => bt(c, q => q.s === 'tell'), 3), 'the one who came late'); assert.ok(bt(c, q => q.l < H.t * 1000 && q.l > 0));
    const old = [a.x, a.z]; assert.ok(until(() => bt(a, q => q.s === 'pull'), 15)); const g = bt(a, q => q.s === 'pull'); assert.equal(g.q, a.id); assert.deepEqual([a.x, a.z], [g.x, g.z]); assert.ok(bt(k, q => q.s === 'pull' && q.q === a.id));
    const mv = (x, z) => live.onMsg(a, JSON.stringify({ t: 'mv', x, z, d: 0, a: 0 }), false); a.got.length = 0; mv(...old); assert.deepEqual([a.x, a.z], [g.x, g.z], 'a word sent before it knew'); assert.ok(!a.got.some(q => q.t === 'pos'), 'and it is not scolded for it');
    for (let i = 0; i < 9; i++) step(); mv(g.x + 40, g.z); assert.deepEqual([a.x, a.z], [g.x + 40, g.z], 'free again, from there'); assert.ok(!a.got.some(q => q.t === 'pos')); live.close();
  } finally { Date.now = real; }
});
test('outside the lines shown is outside: a hand\'s breadth beside it nobody is caught; one who comes while somebody is dragged is told from where to where', () => {
  for (const [x, z, s] of [[10, 0.75, 'pull'], [10, 0.85, 'open'], [10, -0.95, 'open'], [16.2, 0, 'open']]) { const F = pair(10, 0); tell('hook')(F); F.go(() => { F.put(F.p, x, z); return F.m.tc.s !== 'tell'; }, 3); assert.equal(F.m.tc.s, s, [x, z].join()); }
  const F = pair(10, 0); tell('hook')(F); F.go(() => F.m.tc.s === 'pull', 3); const w = word(F.m, F.t()), e = F.last(q => q.s === 'pull'); for (const k of ['x', 'z', 'x0', 'z0', 'f', 'q', 'n']) assert.equal(w[k], e[k], k); F.go(() => F.m.tc && F.m.tc.k === 'slam', 4); assert.equal(word(F.m, F.t()).f, undefined);
});
