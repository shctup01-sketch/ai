'use strict';
// Five rules that did not do what the game says: the knight's taunt on monsters that are after somebody else, what may fall at a death,
// town gear at a death, who loses 성향 when a fight was begun by the winner, and what may go into a guild's warehouse.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const E = require('../src/econ');
const PVP = require('../src/pvp');
const { Live, SKNET } = require('../src/live');
const { Wild } = require('../src/wild');
const { Tickets } = require('../src/tickets');
const { Terrain } = require('../src/terrain');
const { Bucket } = require('../src/ratelimit');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { tradable } = require('../src/market');

let TER = null; const ter = () => TER || (TER = new Terrain());
// the lairs of the bosses as they were built (walls and floors round each, nothing else): the game's world may stand without them for a while, their rules are tried all the same
let LAIR = null; const lair = () => LAIR || (LAIR = new Terrain(require('path').join(__dirname, 'lairs'))); let LAND = null; const land = () => LAND || (LAND = new Terrain()), DEEP = new Set(land().world.bosses.filter(b => b[1] > 3e4).map(b => b[0])), lairOf = t => DEEP.has(t) ? land() : lair();   /* a boss of a dungeon stands in the real one */
const { IT, CSP, CNT } = E.GD;

// ---------------------------------------------------------------- 1. taunt
// a hunting ground with its own clock: a knight who learned the taunt, a teammate, and monsters round them
function field() {
  const K = { t: 1.8e9 }, W = new Wild(ter(), { now: () => K.t * 1000, R: () => 0.99, ticket: () => 'x' }), L = Object.create(Live.prototype); L.terrain = ter(); L.send = () => {};
  const who = (cid, cls, skl) => ({ cid, id: cid, x: -9504, z: 5544, fillT: K.t + 3, def: {}, realm: { wild: W }, hits: { take: () => true }, cap: 500, lvS: 40, clsS: cls, jobS: null, skl: new Set(skl), hpE: 1e6 });
  const k = who('knight', 'knight', ['k_taunt']), mate = who('mate', 'mage', []), ps = [k, mate]; W.tick(0.1, ps);
  const M = W.near(k).filter(q => !q.T.boss && !q.T.dragon && !q.raid && !q.dead); assert.ok(M.length >= 3, 'monsters around: ' + M.length); for (const m of M) { m.hp = m.max = 1e7; m.T = Object.assign({}, m.T, { pace: 0, aggro: 0, ag0: 0, ani: 0 }); }
  const at = (p, m, dx) => { p.x = Math.round((m.x + dx) * 100); p.z = Math.round(m.z * 100); };
  return { K, W, L, k, mate, ps, M, at, hit: (p, m, v, pet) => L.hits(p, { L: [[m.id, v, 0, 0, pet == null ? -1 : pet, 0]] }, K.t), run: s => { for (let i = 0; i < s * 10; i++) { K.t += 0.1; W.tick(0.1, ps); } } };
}

test('taunt: a monster that is after a teammate turns on the knight, and stays on the knight for six seconds whatever the others do', () => {
  const F = field(), m = F.M[0]; F.at(F.mate, m, 1); F.hit(F.mate, m, 50); assert.equal(m.tgt, F.mate);
  F.at(F.k, m, 4); F.hit(F.k, m, 50); assert.equal(m.tgt, F.mate, 'an ordinary blow does not take it over');
  F.L.cast(F.k, 'k_taunt', F.K.t); F.hit(F.k, m, 0); assert.equal(m.tgt, F.k, 'the taunt does');
  /* a druid's summon would draw a monster its owner's side has not struck for 3 s: not one that is taunted */
  const pet = { pet: 1, i: 0, own: F.mate, dead: false, def: {}, x: F.mate.x, z: F.mate.z }; F.mate.pets = [pet];
  for (let i = 0; i < 11; i++) { F.run(0.5); if (i < 2) F.hit(F.mate, m, 5); F.hit(F.mate, m, 5, 0); assert.equal(m.tgt, F.k, 'after ' + (i + 1) / 2 + ' s'); assert.equal(m.st, 'chase'); }
  F.run(1); F.hit(F.mate, m, 5, 0); assert.equal(m.tgt, pet, 'when the six seconds are over the ordinary rules hold again');
});

test('taunt: the skill\'s own text says what it does - once turned, a monster goes on after the knight past the six seconds, though a teammate strikes it', () => {
  const F = field(), m = F.M[0]; F.at(F.mate, m, 1); F.hit(F.mate, m, 50); F.at(F.k, m, 4); F.L.cast(F.k, 'k_taunt', F.K.t); for (let i = 0; i < 15; i++) { F.run(1); F.hit(F.mate, m, 5); assert.equal(m.tgt, F.k, `after ${i + 1} s`); }
  const d = /id: 'k_taunt'.*? d: '([^']+)'/.exec(require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'))[1]; assert.match(d, /계속 쫓아온다/); assert.doesNotMatch(d, /6초간/);
});

test('taunt: it reaches six metres round the knight, wakes the calm ones too, and leaves the rest alone', () => {
  const F = field(), [a, b, c] = F.M; b.x = a.x + 5; b.z = a.z; c.x = a.x - 9; c.z = a.z; F.W.mg = null;
  for (const m of [a, c]) { F.at(F.mate, m, 1); F.hit(F.mate, m, 50); } assert.notEqual(b.st, 'chase');
  F.at(F.k, a, 0.5); F.L.cast(F.k, 'k_taunt', F.K.t); for (const m of [a, b, c]) F.hit(F.k, m, 0);
  assert.equal(a.tgt, F.k); assert.equal(b.tgt, F.k); assert.equal(b.st, 'chase'); assert.equal(c.tgt, F.mate, 'nine metres away: not taunted');
});

test('taunt: nobody takes a monster over without the skill - class, learned, cooldown, MP and distance are the server\'s to judge', () => {
  const F = field(), m = F.M[0]; F.at(F.mate, m, 1); F.at(F.k, m, 3);
  const back = () => { m.st = 'idle'; m.tgt = null; m.tnU = 0; F.hit(F.mate, m, 5); assert.equal(m.tgt, F.mate); }, tries = why => { F.L.cast(F.k, 'k_taunt', F.K.t); for (let i = 0; i < 5; i++) F.hit(F.k, m, 0); assert.equal(m.tgt, F.mate, why); };
  back(); for (let i = 0; i < 20; i++) F.hit(F.k, m, 0); assert.equal(m.tgt, F.mate, 'blows of nothing, without a cast');
  F.k.skl = new Set(); tries('not learned'); F.k.skl = new Set(['k_taunt']); F.k.clsS = 'mage'; tries('not a knight'); F.k.clsS = 'knight';
  F.k.mpB = 0; F.k.mpT = F.K.t; tries('no MP'); F.k.mpB = null; F.at(F.k, m, 12); tries('too far'); F.at(F.k, m, 3); F.k.cdS = null;
  F.L.cast(F.k, 'k_taunt', F.K.t); assert.equal(m.tgt, F.k); back(); F.K.t += 5; tries('still cooling down'); F.K.t += 4; F.L.cast(F.k, 'k_taunt', F.K.t); assert.equal(m.tgt, F.k, 'after the cooldown');
});

test('taunt: over when the knight falls; two knights: the later one has it', () => {
  const F = field(), m = F.M[0]; F.at(F.mate, m, 1); F.hit(F.mate, m, 5); F.at(F.k, m, 3); F.L.cast(F.k, 'k_taunt', F.K.t); assert.equal(m.tgt, F.k);
  const k2 = Object.assign({}, F.k, { cid: 'k2', id: 'k2', cdS: null, mpB: null, ccS: null }); F.ps.push(k2); F.L.cast(k2, 'k_taunt', F.K.t); assert.equal(m.tgt, k2);
  k2.dead = true; F.run(0.2); assert.notEqual(m.tgt, k2); F.hit(F.mate, m, 5); assert.equal(m.tgt, F.mate, 'the next blow draws it, taunt or not');
});

test('taunt: its hold is the knight\'s alone: a monster that has turned on another is drawn by a summon again; a taunt at nothing is no hunting; on safe ground too it holds six seconds', () => {
  const F = field(), m = F.M[0], pet = { pet: 1, i: 0, own: F.mate, dead: false, def: {}, x: 0, z: 0 }; F.at(F.mate, m, 1); F.at(F.k, m, 3); pet.x = F.mate.x; pet.z = F.mate.z; F.mate.pets = [pet]; F.L.cast(F.k, 'k_taunt', F.K.t); F.hit(F.mate, m, 5, 0); assert.equal(m.tgt, F.k);
  F.k.dead = true; F.run(0.2); m.st = 'chase'; m.tgt = F.mate; F.hit(F.mate, m, 5, 0); assert.equal(m.tgt, pet);
  const G = field(); G.k.actT = 0; G.k.x += 1e6; G.L.cast(G.k, 'k_taunt', G.K.t); assert.equal(G.k.actT, 0);
  const H = field(), h = H.M[0]; H.at(H.k, h, 3); H.k.safe = true; H.L.cast(H.k, 'k_taunt', H.K.t); H.run(0.1); H.hit(H.k, h, 0); H.run(5.5); assert.equal(h.tgt, H.k); H.run(1); assert.equal(h.tgt, null, 'and then lets go of one who stands safe');
});

// ---- a boss too (decided 2026-12-28): whom it looks at is all that changes. n fighters round a real boss at its own place, and two knights; the clock goes by tenths
const BOSSES = Object.keys(E.GD.RAID), SITE = t => (E.GD.BOSS_AT || []).find(b => b[0] === t);
function den(type, n, seed) {
  let a = seed || 5; const R = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const K = { t: Date.UTC(2026, 11, 21, 3) / 1000 }, got = [], L = Object.create(Live.prototype), W = new Wild(lairOf(type), { now: () => Math.round(K.t * 1000), salt: 's', R }), at0 = q => W.fixed.find(f => f.type === q), s = at0(type) || W.fixed[W.fixed.push(Object.assign({}, at0('boss_crypt'), { type, k: 'boss:' + type })) - 1] /* one that has no lair yet stands in another's */; W.cell = () => ({ s: [] }); /* nobody else about */ W.ticket = (cid, k) => got.push([cid, k]);
  const who = cid => ({ cid, x: Math.round((s.x + 28) * 100), z: Math.round(s.z * 100), def: { ac: -5, lv: 70, dr: 0 }, realm: { wild: W }, hits: { take: () => true }, cap: 500, lvS: 70, clsS: 'knight', jobS: null, skl: new Set(['k_taunt']), hpE: 1e6 }), ps = Array.from({ length: n }, (_, i) => who('p' + i)), k = who('k1'), k2 = who('k2'); ps.push(k, k2); L.terrain = lairOf(type); L.send = () => {};
  for (let i = 0; i < 5; i++) { K.t += 1; W.tick(1, ps); } const m = s.mob; assert.ok(m && m.raid, type); const at = (p, dx, dz) => { p.x = Math.round((m.x + dx) * 100); p.z = Math.round((m.z + (dz || 0)) * 100); }; ps.forEach((p, i) => at(p, 1.2, (i % 5) * 0.2));
  const log = [], step = () => { K.t += 0.1; for (const h of W.tick(0.1, ps)) log.push({ t: K.t, to: h[0].cid, v: h[2], k: h[3] }); };
  /* as in the game: the cast (sk) and the blow of no damage that comes with it (mh). true: the skill really was cast */
  /* a knight in the fight strikes along (a blow of 1) once it has begun; idle: one who does nothing but taunt */
  const poke = p => { if (m.cbT) W.hurt(p, m, 1); }, cast = (p, idle) => { if (!idle) poke(p); const c = (p.cdS || {}).k_taunt; L.cast(p, 'k_taunt', K.t); if (p.cdS.k_taunt === c) return false; L.hits(p, { L: [[m.id, 0, 0, 0, -1, 0]] }, K.t); return true; };
  return { K, W, L, cast, poke, ps, k, k2, m, s, at, got, log, step, run: (sec, f) => { for (let i = 0; i < Math.round(sec * 10); i++) { if (f) f(i); step(); } }, calm: () => { for (let i = 0; i < 60 && m.a === 2; i++) step(); } };
}

test('taunt on a boss: every one of them turns from a teammate to the knight, holds six seconds against a summon, and then goes by its ordinary rule', () => {
  assert.equal(BOSSES.length, 10); for (const type of BOSSES) { const F = den(type, 3), m = F.m; F.W.hurt(F.ps[0], m, 5); F.calm(); m.tgt = F.ps[0]; m.st = 'chase'; const was = [m.max, m.raid.dm, m.raid.rg];
    F.cast(F.k); F.calm(); assert.equal(m.tgt, F.k, type); assert.equal(m.st, 'chase');
    const pet = { pet: 1, i: 0, own: F.ps[0], dead: false, def: {}, x: F.ps[0].x, z: F.ps[0].z }; F.ps[0].pets = [pet]; const end = m.tnU; while (F.K.t < end - 0.15) { F.W.hurt(F.ps[0], m, 1, 0, 0, pet); assert.equal(m.tgt, F.k, type + ' held'); F.step(); }
    F.run(0.5); assert.equal(m.tgt, F.k, type + ': it stays on whom it is after, as ever'); F.W.hurt(F.ps[0], m, 1, 0, 0, pet); assert.equal(m.tgt, pet, type + ': and a summon draws it again'); assert.deepEqual([m.max, m.raid.dm, m.raid.rg], was); }
});

test('taunt on a boss in the middle of an attack: that one ends as it was begun, and only then it turns', () => {
  const F = den('boss_goblin', 1), m = F.m, p = F.ps[0]; F.W.hurt(p, m, 5); m.tgt = p; m.st = 'chase'; for (let i = 0; i < 80 && !(m.a === 2 && !m.hitDone); i++) F.step(); assert.equal(m.a, 2); F.log.length = 0; m.swT = F.K.t + 99;
  F.at(F.k, -1.2); F.cast(F.k); assert.equal(m.tgt, p); while (m.a === 2) { assert.equal(m.tgt, p); F.step(); } assert.equal(m.tgt, F.k); assert.ok(F.log.length && F.log.every(h => h.to === p.cid), 'the blow was for the one it was aimed at'); F.log.length = 0; F.run(4); assert.ok(F.log.length && F.log.every(h => h.to === 'k1'), 'the next ones are for the knight');
  /* the dragon's breath: way, reach and length as they were */
  const D = den('draen', 2), d = D.m, q = D.ps[0]; D.W.hurt(q, d, 5); D.calm(); d.tgt = q; d.st = 'chase'; d.roared = 1; D.at(q, 7); D.at(D.k, 3); D.W.breath(d, D.K.t, 7); d.a = 2; d.aT = 0; d.hitDone = 0; const way = d.d, bg = d.bg; D.cast(D.k);
  let n = 0; while (d.a === 2) { assert.equal(d.av, 'breath'); assert.equal(d.d, way); assert.equal(d.bg, bg); assert.equal(d.tgt, q); D.step(); n++; } assert.ok(n >= 14 && n <= 17, 'its whole length: ' + n); assert.equal(d.tgt, D.k);
});

test('taunt on a boss: gone at once when the knight falls; two knights take turns; one who falls or leaves before the attack is over never gets it', () => {
  const F = den('boss_kobold', 2), m = F.m, p = F.ps[0]; F.W.hurt(p, m, 5); F.calm(); m.tgt = p; m.st = 'chase';
  F.cast(F.k); F.calm(); assert.equal(m.tgt, F.k); F.run(4); for (let i = 0; i < 6; i++) { const x = i % 2 ? F.k : F.k2; assert.ok(F.cast(x)); F.calm(); assert.equal(m.tgt, x); F.run(4); assert.equal(m.tgt, x, 'turn ' + i); }
  F.k.dead = true; F.step(); assert.notEqual(m.tgt, F.k); F.W.hurt(p, m, 5); assert.equal(m.tgt, p, 'the next blow has it'); F.k.dead = false;
  for (const how of ['dead', 'gone']) { for (let i = 0; i < 80 && !(m.a === 2 && !m.hitDone); i++) F.step(); assert.equal(m.a, 2); const w = m.tgt; F.k.cdS = null; assert.ok(F.cast(F.k)); const i = F.ps.indexOf(F.k); if (how === 'dead') F.k.dead = true; else F.ps.splice(i, 1); F.calm(); assert.equal(m.tgt, w, how); if (how === 'dead') F.k.dead = false; }
});

test('taunt on a boss gives nobody an easier fight: not from safe ground, and onto it no farther than blows let it anyway; no farther from its place than one who simply walks away, whole again 30 s after the last blow at the latest', () => {
  const F = den('boss_goblin', 1), m = F.m, p = F.ps[0]; F.W.hurt(p, m, 5); F.calm(); m.tgt = p; m.st = 'chase'; F.k.safe = true; F.cast(F.k); F.calm(); assert.equal(m.tgt, p, 'not from safe ground'); F.k.safe = false; F.k.cdS = null; F.run(1); assert.ok(F.cast(F.k)); F.calm(); assert.equal(m.tgt, F.k);
  /* the knight steps onto safe ground: 4 s after anybody's last blow it lets go, as with one it is simply after; while the others strike it stays, as ever */
  const onto = (taunted, struck) => { const G = den('boss_goblin', 1), b = G.m, q = G.ps[0]; G.W.hurt(q, b, 5); G.calm(); b.tgt = taunted ? q : G.k; b.st = 'chase'; if (taunted) assert.ok(G.cast(G.k)); else G.W.hurt(G.k, b, 0); G.calm(); assert.equal(b.tgt, G.k); G.k.safe = true; let left = 0; G.run(9, i => { if (struck && i % 10 === 0) G.W.hurt(q, b, 5); if (!left && b.tgt !== G.k) left = i; }); return left; };
  const quiet = onto(1, 0); assert.ok(quiet > 0 && quiet <= 41, 'let go after ' + quiet); assert.equal(quiet, onto(0, 0)); assert.equal(onto(1, 1), 0); assert.equal(onto(0, 1), 0);
  /* two knights a few steps ahead of it, casting in turn every four seconds, against one it is simply after: the same way in the same time, give or take where it looks for its path anew */
  const pull = (taunts, near) => { const G = den('boss_goblin', 0), b = G.m, x0 = b.x, z0 = b.z; if (!near) b.far = 90; let most = 0; b.tgt = G.k; b.st = 'chase'; G.run(40, i => { for (const q of [G.k, G.k2]) G.at(q, -5); if (taunts && i % 40 === 0) G.cast(i % 80 ? G.k : G.k2); most = Math.max(most, Math.hypot(b.x - x0, b.z - z0)); }); return near ? [most, b.far] : most; };
  const plain = pull(0), held = pull(1); assert.ok(plain > 40 && held <= plain * 1.1, held.toFixed(1) + ' m against ' + plain.toFixed(1));
  /* and with its lair to keep to (wild.js keep) a taunt takes it no farther than that, and one on its way home does not turn */
  const BR = E.GD.BOSS_RULE, was = BR.on; BR.on = 1;   /* tried with the rule on, whether or not it is on in the game */
  try { for (const t of [0, 1]) { const [d, far] = pull(t, 1); assert.ok(d > far * 0.8 && d < far + 1.5, d.toFixed(1) + ' m of ' + far); }
  { const G = den('boss_goblin', 1), b = G.m; b.tgt = G.k; b.st = 'chase'; G.W.hurt(G.k, b, 50); for (let i = 0; i < 900 && !b.ret; i++) { G.at(G.k, -5); G.step(); } assert.ok(b.ret, 'turned back'); G.at(G.k, -2); G.k.cdS = null; G.k.mpB = null; G.cast(G.k); assert.equal(b.tgt, null); assert.equal(b.st, 'home'); } } finally { BR.on = was; }
  /* only taunted, never struck: no fight begins, and it cannot make one that had begun last longer than 30 s after the last blow */
  const H = den('boss_kobold', 1), h = H.m; H.W.hurt(H.ps[0], h, 9999); assert.ok(h.hp < h.max && h.cbT); H.run(33, i => { if (i % 40 === 0) H.cast(i % 80 ? H.k : H.k2, 1); }); assert.equal(h.hp, h.max); assert.equal(h.cbT, 0); H.run(9, i => { if (i % 80 === 0) H.cast(H.k, 1); }); assert.equal(h.cbT, 0);
});

test('taunt on a boss: the same fight with and without it - as long, as many hits from its sweep, the same EXP, the same one first at the spoils', () => {
  for (const type of ['boss_goblin', 'draen']) { const rd = E.GD.RAID[type], play = taunts => { const F = den(type, rd.n), t0 = F.K.t, sw = []; let last = 0; for (let i = 0; i < 6000 && !F.m.dead; i++) { if (i % 10 === 0) F.ps.forEach((p, j) => { if (j < rd.n) F.W.hurt(p, F.m, j === 3 ? rd.c : Math.round(rd.c * 0.7)); }); if (F.m.dead) break; if (i % 40 === 0) (taunts ? F.cast : F.poke)(i % 80 ? F.k : F.k2); F.step(); if (F.m.swT !== last) { last = F.m.swT; sw.push(+(last - t0).toFixed(1)); } }
      assert.ok(F.m.dead, type); return { t: Math.round((F.K.t - t0) * 10), sw, got: F.got.map(g => [g[0], g[1].top, g[1].rd, g[1].t]), lone: F.m.lone, enr: F.m.enr }; };
    const a = play(0), b = play(1); assert.deepEqual(b, a, type); assert.equal(a.got.length, rd.n); assert.ok(a.got.every(g => g[1] === 'p3')); assert.ok(!b.got.some(g => /^k/.test(g[0])), 'a taunt alone earns nothing'); }
});

test('taunt on a boss that is being fought: only a knight who has done it damage in the last twelve seconds; before the fight anybody; other monsters heed every knight', () => {
  for (const type of ['boss', 'boss_goblin', 'boss_tower', 'draen']) { const F = den(type, 2), m = F.m, p = F.ps[0], k = F.k, sent = []; F.L.send = (q, o) => { if (o.t === 'tn') sent.push([q.cid, o.L.includes(m.id)]); }; const again = () => { k.cdS = null; k.mpB = null; m.tgt = p; m.st = 'chase'; sent.length = 0; }, heard = () => { F.calm(); return m.tgt === k; };
    /* nobody has struck it yet */
    assert.equal(m.cbT, 0); again(); assert.ok(F.cast(k, 1)); assert.deepEqual(sent, [['k1', true]]); assert.ok(heard(), type + ': before the fight');
    /* the fight is on, the knight has no part in it: nor does the blow of no damage that comes with the taunt give him one */
    F.W.hurt(p, m, 50); for (let i = 0; i < 2; i++) { again(); assert.ok(F.cast(k, 1), 'cast and paid for'); assert.ok(k.cdS.k_taunt && k.mpB < 1520); assert.deepEqual(sent, [['k1', false]]); assert.ok(!heard(), type + ': an outsider'); }
    /* one blow, and for twelve seconds */
    F.W.hurt(k, m, 1); const t0 = F.K.t; again(); F.cast(k, 1); assert.ok(heard(), type + ': one who fights'); while (F.K.t < t0 + 11.85) { if (Math.round(F.K.t * 10) % 10 === 0) F.W.hurt(p, m, 50); F.step(); } F.calm(); if (F.K.t <= t0 + 12) { again(); F.cast(k, 1); assert.ok(heard(), type + ': still'); }
    while (F.K.t <= t0 + 12.1) F.step(); F.calm(); again(); F.cast(k, 1); assert.ok(!heard(), type + ': no more'); }
  /* a boss and a common monster side by side */
  const F = den('boss_goblin', 1), m = F.m, w = F.W.spawn({ x: m.x + 1, z: m.z, type: Object.keys(E.MT).find(t => !E.MT[t].boss && !E.MT[t].dragon && !E.GD.RAID[t]), ready: 0, mob: null, k: 'q' }), p = F.ps[0]; F.W.mg = null; F.W.hurt(p, m, 50); F.W.hurt(p, w, 0); m.tgt = p; m.st = 'chase'; let L = null; F.L.send = (q, o) => { if (o.t === 'tn') L = o.L; }; assert.equal(w.tgt, p); F.cast(F.k, 1); assert.equal(w.tgt, F.k); assert.ok(L.includes(w.id) && !L.includes(m.id)); F.calm(); assert.equal(m.tgt, p);
});

test('taunt on a boss: not through a wall, neither at the cast nor when its attack is over; nor where it cannot walk up; a knight close against a wall is heard, and other monsters turn as before', () => {
  const T = lair(), spot = { boss_kobold: [12244.1, 8259.3, 12242.6, 8266.0], boss_glacier: [27651.8, 8285.6, 27652.3, 8291.1], draen: [35868.8, 8245.5, 35861.3, 8242.5] };
  for (const type in spot) { const [bx, bz, kx, kz] = spot[type], play = taunts => { const F = den(type, 1, 7), m = F.m, p = F.ps[0]; m.x = bx; m.z = bz; m.home = [bx, bz]; F.k.x = kx * 100; F.k.z = kz * 100; F.k2.x = F.k2.x + 9e5; F.at(p, 1); F.W.hurt(p, m, 5); let n = 0, was = 0, c = 0;
      F.run(60, i => { if (i % 10 === 0) F.W.hurt(p, m, 20); if (i % 72 === 0) F.poke(F.k); if (taunts && F.cast(F.k, 1)) c++; if (m.a === 2 && was !== 2) n++; was = m.a; if (Math.hypot(p.x / 100 - m.x, p.z / 100 - m.z) > 1.2 + m.r) F.at(p, 1); assert.notEqual(m.tgt, F.k, type); }); return [n, c]; };
    const a = play(0), b = play(1); assert.ok(b[1] >= 8, 'cast ' + b[1]); assert.ok(a[0] > 15); assert.equal(b[0], a[0], type + ': as many attacks as with nobody taunting'); }
  /* behind a wall when the attack is over: it stays on whom it was after */
  const [bx, bz, kx, kz] = spot.boss_kobold, F = den('boss_kobold', 1), m = F.m, p = F.ps[0]; m.x = bx; m.z = bz; F.at(p, 1); F.at(F.k, -1); F.W.hurt(p, m, 5); m.tgt = p; m.st = 'chase'; for (let i = 0; i < 80 && !(m.a === 2 && !m.hitDone); i++) F.step(); assert.equal(m.a, 2); assert.ok(F.cast(F.k)); assert.equal(m.tnW, 1); F.k.x = kx * 100; F.k.z = kz * 100; F.calm(); assert.equal(m.tgt, p); assert.equal(m.tnW, 0);
  /* places it can see into but not walk up to (a gap or a corner too narrow for it): nobody could hold it there */
  for (const [type, bx, bz, kx, kz] of [['boss_glacier', 27653.2, 8285.4, 27652.5, 8290.8], ['boss_kobold', 12255, 8268.7, 12252.6, 8274.8], ['boss_kobold', 12245.8, 8243.3, 12249.2, 8241.9], ['draen', 35865.4, 8241.3, 35857.8, 8238.5]]) { const F = den(type, 1), m = F.m, p = F.ps[0]; m.x = bx; m.z = bz; F.at(p, 0.5); F.k.x = kx * 100; F.k.z = kz * 100; F.W.hurt(p, m, 5); m.tgt = p; m.st = 'chase'; assert.ok(T.sight(bx, bz, kx, kz)); assert.ok(F.cast(F.k)); F.calm(); assert.equal(m.tgt, p, type); }
  /* as close to a wall as the game lets one stand, the place rounded to the centimetre on its way: heard, and struck */
  const G = den('boss_kobold', 1), g = G.m, home = [g.x, g.z]; let n = 0; for (let i = 0; i < 60000 && n < 5; i++) { const a = i * 2.4, d = 4 + i % 400 / 40, x = home[0] + Math.sin(a) * d, z = home[1] + Math.cos(a) * d, X = x + Math.sin(a * 1.7) * 4, Z = z + Math.cos(a * 1.7) * 4, rx = Math.round(x * 100), rz = Math.round(z * 100); if (T.blocked(x, z, 0.3) || !T.blocked(rx / 100, rz / 100, 0.3) || T.blocked(X, Z, 0.5) || !T.clearLine(X, Z, x, z, 0.3)) continue;
    n++; Object.assign(g, { x: X, z: Z, home: [X, Z], tgt: G.ps[0], st: 'chase', a: 0, aT: 0, cool: 0, path: null }); G.W.mg = null; G.at(G.ps[0], 0.5); G.k.x = rx; G.k.z = rz; G.k.cdS = null; G.k.mpB = null; assert.ok(G.cast(G.k)); assert.equal(g.tgt, G.k); G.log.length = 0; g.swT = G.K.t + 99; G.run(6); assert.ok(G.log.some(h => h.to === 'k1')); } assert.ok(n >= 5, 'spots ' + n);
  /* an ordinary monster behind the same wall turns as it always did */
  const Q = field(), o = Q.M[0]; Q.W.T = Object.assign(Object.create(ter()), { sight: () => false, clearLine: () => false }); Q.at(Q.mate, o, 1); Q.hit(Q.mate, o, 5); Q.at(Q.k, o, 3); Q.L.cast(Q.k, 'k_taunt', Q.K.t); assert.equal(o.tgt, Q.k);
});

test('a boss that strikes from afar strikes one close against a wall too; every other boss and every ordinary monster looks as before', () => {
  const T = lair(), was = T => Object.assign(Object.create(T), { sight: (...a) => T.clearLine(...a) }), old = was(T);
  const play = (type, map, wall) => { let hits = 0, spots = 0; const F = den(type, 1, 11), m = F.m, p = F.ps[0]; F.W.T = map; F.k.x += 9e5; F.k2.x += 9e5; const s = [m.x, m.z];
    for (let i = 0; i < 3000 && spots < 10; i++) { const a = i * 2.4, d = 2 + i % 60 / 5, X = s[0] + Math.sin(a) * d, Z = s[1] + Math.cos(a) * d, x = Math.round((X + Math.sin(a * 1.7) * 4) * 100), z = Math.round((Z + Math.cos(a * 1.7) * 4) * 100); if (T.blocked(X, Z, 0.5) || T.blocked(x / 100, z / 100, 0.05) || T.blocked(x / 100, z / 100, 0.3) !== wall || !T.sight(X, Z, x / 100, z / 100)) continue;
      spots++; Object.assign(m, { x: X, z: Z, tgt: p, st: 'chase', a: 0, aT: 0, cool: 0, path: null, losT: 0, hp: m.max, av: null, home: [X, Z] }); p.x = x; p.z = z; F.log.length = 0; m.swT = F.K.t + 99; F.run(8); if (F.log.length) hits++; } assert.equal(spots, 10); return hits; };
  for (const type of ['boss_crypt', 'boss_tower']) { assert.equal(play(type, T, true), 10, type); assert.ok(play(type, old, true) < 10, 'the old look: ' + type); assert.equal(play(type, T, false), 10); }
  for (const type of ['boss_goblin', 'boss_glacier', 'draen']) assert.equal(play(type, T, true), play(type, old, true), type);
  /* everything that lives round a town and in the field, blow for blow the same with either look (no boss with a far reach among them) */
  const crowd = map => { let a = 9; const R = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, K = { t: 1.8e9 }, W = new Wild(map, { now: () => K.t * 1000, R, ticket: () => 'x', salt: 's' }), ps = Array.from({ length: 8 }, (_, i) => ({ cid: 'c' + i, x: -9504 + i * 900, z: 5544 + (i % 3) * 700, def: { ac: 5, lv: 20 }, det: 1, fillT: K.t + 3 })), out = [], put = W.spawn; W.spawn = function (...q) { const m = put.apply(this, q); m.T = Object.assign({}, m.T, { ani: 0 }); return m; };   /* whoever lives there today: all of them fight */
    W.tick(0.1, ps); [...W.mobs.values()].filter(m => m.T.aggro || m.T.rng).concat([...W.mobs.values()]).slice(0, 8).forEach((m, i) => { ps[i].x = Math.round(m.x * 100) + 300; ps[i].z = Math.round(m.z * 100); W.hurt(ps[i], m, 0); });
    for (let i = 0; i < 600; i++) { K.t += 0.1; for (const h of W.tick(0.1, ps)) out.push([i, h[0].cid, h[1].id, h[2], h[3]].join()); } return out; };
  const x = crowd(ter()), y = crowd(was(ter())); assert.ok(x.length > 50, 'blows ' + x.length); assert.deepEqual(x, y);
});

test('taunt: the message the game sends (sk) is all it takes', () => {
  const F = field(), m = F.M[0]; F.at(F.mate, m, 1); F.hit(F.mate, m, 5); F.at(F.k, m, 3); F.K.t = Date.now() / 1000; Object.assign(F.L, { stats: { msgs: 0 }, tk: 1 }); Object.assign(F.k, { bucket: new Bucket(30, 60, F.K.t), ws: { readyState: 1 } });
  const k = SKNET.indexOf('k_taunt'); assert.ok(k >= 0); F.L.onMsg(F.k, JSON.stringify({ t: 'sk', k, x: F.k.x, z: F.k.z }), false); assert.equal(m.tgt, F.k);
});

// ---------------------------------------------------------------- 2, 3. what may fall
const fallAll = d => { const got = new Set(); for (let i = 0; i < 400; i++) { const c = JSON.parse(JSON.stringify(d)); let n = 0; const o = PVP.fall(c, PVP.settings({}), () => n++ ? (i + 0.5) / 400 : 0); if (o.drop) got.add(o.drop.id); } return got; };

test('a fall: nothing the cash shop sells ever falls, nor anything else that cannot change hands', () => {
  const cash = new Set(); for (const p in CSP) for (const [id] of (CSP[p].got || []).concat(CSP[p].box ? E.CBOX[CSP[p].box] || [] : [])) if (IT[id]) cash.add(id); assert.ok(cash.has('pet_fox') && cash.has('c_vend_l'), [...cash].join());
  for (const id of ['c_vend', 'c_vend30', 'c_vend_s', 'c_vend_m', 'c_vend_l', 'pet_fox', 'pixie1', 'c_exp', 'c_luck', 'c_gold']) cash.add(id);   /* the ones sold before as well */
  for (const id of cash) assert.equal(PVP.mayFall({ id, n: 1 }), false, id + ' ' + IT[id].n); for (const id in IT) if (!tradable(id)) assert.equal(PVP.mayFall({ id, n: 1 }), false, id + ' ' + IT[id].n);
  const d = { lv: 30, exp: 0, _sv: { al: -5 }, eq: {}, bag: [...cash].map(id => ({ id, n: 1 })) }; assert.equal(fallAll(d).size, 0); d.bag.push({ id: 'sw_app', en: 0 }); assert.deepEqual([...fallAll(d)], ['sw_app'], 'what can fall is still found among them');
});

test('a fall: gear a town\'s shop sells falls like any other; the piece with the test mark on it does not', () => {
  const town = Object.keys(IT).filter(id => IT[id].tw); assert.ok(town.length >= 27, String(town.length)); for (const id of town) { assert.equal(PVP.mayFall({ id, en: 0 }), true, id + ' ' + IT[id].n); assert.equal(PVP.mayFall({ id, en: 0, tw: 1 }), false, id); }
  assert.equal(PVP.mayFall({ id: 'sw_app', en: 0 }), true); assert.equal(PVP.mayFall({ id: 'sw_app', en: 0, tw: 1 }), false); for (const id in CNT) assert.equal(PVP.mayFall({ id, n: 1 }), false, id);
  const d = { lv: 30, exp: 0, _sv: { al: -5 }, eq: { body: { id: 'ar_oath', en: 2 } }, bag: [{ id: 'sw_app', en: 0, tw: 1 }, { id: 'rg_mana', en: 0 }] }; assert.deepEqual([...fallAll(d)].sort(), ['ar_oath', 'rg_mana']);
});

test('the test mark cannot be put on by a save to keep one\'s things from falling, and what older saves hold goes', () => {
  const prev = { lv: 30, exp: 0, gold: 0, ch: 'knight_m', bag: [{ id: 'sw_app', en: 0 }, { id: 'sw_orc', en: 1, tw: 1 }, { id: 'tp_home', n: 3 }], eq: { wpn: { id: 'sw_dk', en: 0 } }, _sv: { gs: 0 } }, next = JSON.parse(JSON.stringify(prev)); for (const b of [...next.bag, next.eq.wpn]) b.tw = 1;
  E.guard(prev, next, 0); assert.ok(![...next.bag, next.eq.wpn].some(b => b.tw)); assert.deepEqual(next.bag.map(b => b.id), prev.bag.map(b => b.id), 'the things themselves stay');
  const same = JSON.parse(JSON.stringify(next)); assert.deepEqual(E.guard(next, same, 0), [], 'an honest save is left as it is');
});

// ---------------------------------------------------------------- 4. who began it
function duel() {
  const rows = {}, db = { char: cid => rows[cid] || null, saveChar: (acc, cid, d) => { rows[cid].data = JSON.stringify(d); return true; } };
  const live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT); live.R = () => 0.99; const R = live.realm('draen'); let n = 0;
  const add = (nm, al) => { const cid = 'c' + (++n); rows[cid] = { cid, acc: 'a' + n, nm, ch: 'knight_m', lv: 30, data: JSON.stringify({ lv: 30, exp: 1000, ch: 'knight_m', bag: [], eq: {}, _sv: { al: al || 0 } }), srv: 'draen' };
    const p = { id: n, cid, acc: 'a' + n, nm, realm: R, x: -9504 + n * 30, z: 5544, ap: { pk: 0 }, av: 0, def: { ac: 10, ev: 0, dr: 0 }, hits: new Bucket(100, 100, 0), seen: new Map(), mseen: new Map(), ws: { readyState: 1, bufferedAmount: 0, send() {} }, hpE: 500, hm: 500 };
    live.capSet(p, rows[cid]); R.ps.set(p.id, p); return p; };
  const up = p => { p.down = 0; p.dead = false; p.hpE = 500; p.fellT = -1e9; };
  return { live, add, up, hit: (a, b, t, v) => live.pvpHit(a, { L: [[b.id, v || 10]] }, t), kill: (a, b, t) => { b.hpE = 1; live.pvpHit(a, { L: [[b.id, 10]] }, t); assert.equal(b.down, 1, 'down'); } };
}

test('성향: the one who struck first pays for the kill though the other struck back; the one struck first never does', () => {
  let D = duel(), a = D.add('선공'), b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); D.hit(a, b, 102); D.kill(a, b, 103); assert.equal(a.al, -3000); assert.equal(b.al | 0, 0);
  D = duel(); a = D.add('선공'); b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); D.kill(b, a, 102); assert.equal(b.al | 0, 0); assert.equal(b.pk | 0, 0, 'nor a purple name');
  /* a long fight, longer than the purple name of one blow lasts */
  D = duel(); a = D.add('선공'); b = D.add('반격'); for (let t = 100; t < 400; t += 25) { D.hit(a, b, t); D.hit(b, a, t + 1); a.hpE = b.hpE = 500; } assert.equal(b.pk | 0, 0); assert.equal(a.pk, 1, 'the one who goes on striking stays purple'); D.kill(a, b, 401); assert.equal(a.al, -3000);
  D = duel(); a = D.add('선공'); b = D.add('반격'); for (let t = 100; t < 400; t += 25) { D.hit(a, b, t); D.hit(b, a, t + 1); a.hpE = b.hpE = 500; } D.kill(b, a, 401); assert.equal(b.al | 0, 0);
});

test('성향: striking a purple or a red name is no beginning, also when the colour wears off in the middle of the fight', () => {
  const D = duel(), bad = D.add('보라'), c = D.add('피해자'), a = D.add('응징'); D.hit(bad, c, 100); D.hit(a, bad, 130); D.hit(bad, a, 131); D.live.alSet(bad, 0, 170); assert.equal(bad.pk, 0, 'no longer purple'); D.hit(bad, a, 171); D.kill(a, bad, 172); assert.equal(a.al | 0, 0); assert.equal(a.pk | 0, 0);
  const D2 = duel(), red = D2.add('카오', -500), k = D2.add('가'); D2.hit(k, red, 100); D2.hit(red, k, 101); D2.kill(k, red, 102); assert.equal(k.al | 0, 0); D2.up(red); D2.hit(k, red, 200); D2.hit(red, k, 201); D2.kill(red, k, 202); assert.equal(red.al, -500, 'and a red name struck first may strike back');
});

test('성향: several at once - it is counted between each two of them', () => {
  const D = duel(), a = D.add('선공'), b = D.add('당함'), c = D.add('도움'), d = D.add('구경'), e = D.add('한패');
  D.hit(a, b, 100); D.hit(b, a, 101); D.hit(c, a, 102); D.hit(a, c, 103); D.hit(e, b, 104); D.hit(b, e, 105); D.hit(c, e, 106);
  assert.deepEqual([a.pk | 0, b.pk | 0, c.pk | 0, e.pk | 0], [1, 0, 0, 1]);
  D.kill(b, e, 107); assert.equal(b.al | 0, 0, 'the accomplice had struck first'); D.kill(a, c, 108); assert.equal(a.al | 0, 0, 'the helper struck a purple name first, and was struck back');
  D.kill(a, b, 109); assert.equal(a.al, -3000, 'but the one who had done nothing costs'); D.kill(d, a, 110); assert.equal(d.al | 0, 0); D.up(b); D.kill(b, d, 111); assert.equal(b.al, -3000, 'who was struck by one may not kill another');
});

test('성향: a fight ends with a fall or a minute of quiet; coming back for revenge is a new one; leaving the world does not wash it off', () => {
  let D = duel(), a = D.add('선공'), b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); D.live.alSet(a, 0, 162); D.hit(b, a, 170); assert.equal(b.pk, 1, 'after a minute of quiet the next blow begins a new fight'); D.kill(a, b, 171); assert.equal(a.al | 0, 0);
  D = duel(); a = D.add('선공'); b = D.add('반격'); D.hit(a, b, 100); D.kill(b, a, 101); D.up(a); D.live.pur.clear(); D.hit(a, b, 110); D.kill(a, b, 111); assert.equal(a.al, -3000);
  D = duel(); a = D.add('선공'); b = D.add('반격'); D.hit(a, b, 100); D.kill(a, b, 101); D.up(b); D.hit(b, a, 110); D.kill(a, b, 111); assert.equal(a.al, -3000, 'the avenger struck first this time: no second penalty');
  /* the one who began it says it fell and gets up again at once (only a changed client does): nothing is forgotten, the other is not made the beginner */
  D = duel(); a = D.add('선공'); b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); D.live.vit(a, 1, 0, 500, 101.5); D.live.vit(a, 0, 500, 500, 101.6); assert.ok(!a.dead); D.hit(b, a, 102); assert.equal(b.pk | 0, 0); D.kill(a, b, 103); assert.equal(a.al, -3000);
  D = duel(); a = D.add('유인'); b = D.add('카오', -500); D.hit(a, b, 100); D.hit(b, a, 101); D.live.vit(a, 1, 0, 500, 101.5); D.live.vit(a, 0, 500, 500, 101.6); D.hit(b, a, 102); D.kill(b, a, 103); assert.equal(b.al, -500);
  /* the same character on a new connection */
  D = duel(); a = D.add('선공'); b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); const b2 = Object.assign({}, b, { atkBy: undefined, id: 99 }), a2 = Object.assign({}, a, { atkBy: undefined, id: 98 }); for (const p of [a2, b2]) a.realm.ps.set(p.id, p); D.kill(a2, b2, 105); assert.equal(a2.al, -3000);
});

test('성향: having been struck once is no leave to hunt the other down: only the beginner\'s own blows hold the right to strike back open, and a fall at the other\'s hand settles it', () => {
  /* five kills fifty seconds apart: the first is the answer, each one after it costs */
  let D = duel(), a = D.add('먼저'), b = D.add('쫓는이'); D.hit(a, b, 100); const al = []; for (let i = 1; i <= 5; i++) { D.live.pur.delete(b.cid); D.kill(b, a, 100 + 50 * i); al.push(b.al | 0); D.up(a); } assert.deepEqual(al, [0, -3000, -6000, -9000, -12000].map(x => x | 0));
  /* a tap of nothing every 59 seconds for twenty minutes keeps nothing open */
  D = duel(); a = D.add('먼저'); b = D.add('쫓는이'); D.hit(a, b, 100); D.live.pvpHit(b, { L: [[a.id, 0]] }, 159); assert.equal(b.pk | 0, 0); for (let t = 218; t < 1300; t += 59) { D.live.pvpHit(b, { L: [[a.id, 0]] }, t); assert.equal(b.pk, 1, 'purple at ' + t); } D.kill(b, a, 1300); assert.equal(b.al, -3000);
  /* and that one may be struck back without blame */
  D = duel(); a = D.add('먼저'); b = D.add('쫓는이'); D.hit(a, b, 100); D.hit(b, a, 159); D.hit(b, a, 218); D.kill(a, b, 219); assert.equal(a.al | 0, 0);
  /* killed, back on their feet and doing nothing, then struck again: who answers now does not pay */
  D = duel(); a = D.add('먼저'); b = D.add('쫓는이'); D.hit(a, b, 100); D.kill(b, a, 105); D.up(a); D.live.pur.delete(a.cid); D.live.alSet(a, 0, 106); D.hit(b, a, 120); assert.equal(b.pk, 1); D.hit(a, b, 121); D.kill(a, b, 122); assert.equal(a.al | 0, 0);
  /* a fight that goes on for an hour is one fight as long as the beginner goes on with it */
  D = duel(); a = D.add('먼저'); b = D.add('반격'); for (let t = 100; t < 3700; t += 55) { D.hit(a, b, t); D.hit(b, a, t + 54); a.hpE = b.hpE = 500; } assert.equal(b.pk | 0, 0); D.kill(b, a, 3731); assert.equal(b.al | 0, 0);
});

test('성향: a third one who strikes down either of the two settles nothing between them', () => {
  /* a friend strikes the beginner down, who gets up, is struck and kills: still the beginner */
  let D = duel(), a = D.add('먼저'), b = D.add('반격'), c = D.add('한패'); D.hit(a, b, 100); D.hit(b, a, 101); D.hit(a, b, 102); D.kill(c, a, 103); assert.equal(c.al | 0, 0); D.up(a); D.hit(b, a, 103.5); assert.equal(b.pk | 0, 0); D.kill(a, b, 104); assert.equal(a.al, -3000);
  /* nor does it make the one who only answers pay */
  D = duel(); a = D.add('먼저'); b = D.add('보라'); c = D.add('한패'); const d = D.add('피해자'); D.hit(b, d, 100); D.hit(a, b, 101); D.hit(b, a, 102); D.kill(c, a, 103); D.up(a); D.hit(b, a, 103.5); D.kill(b, a, 104); assert.equal(b.al | 0, 0);
  /* the friend strikes the other one down, who comes back and answers */
  D = duel(); a = D.add('먼저'); b = D.add('반격'); c = D.add('한패'); D.hit(a, b, 100); D.kill(c, b, 101); assert.equal(c.al, -3000); D.up(b); D.hit(b, a, 110); D.kill(a, b, 111); assert.equal(a.al, -3000);
  /* the leave to strike a purple name ends when that one has fallen, to whomever: up again and no longer purple, killing them costs */
  for (const how of ['c', 'b']) for (const t of [170, 200, 218]) { D = duel(); const x = D.add('보라였던'); b = D.add('반격'); c = D.add('다른이'); const y = D.add('피해자'); D.hit(x, y, 100); D.hit(b, x, 159.5); D.kill(how === 'c' ? c : b, x, 159.8); assert.equal((how === 'c' ? c : b).al | 0, 0); D.up(x); D.live.alSet(x, 0, 161); assert.equal(x.pk, 0); D.kill(b, x, t); assert.equal(b.al, -3000, how + ' ' + t); }
  /* but if that one strikes again, answering is free */
  D = duel(); const x = D.add('보라였던'); b = D.add('반격'); c = D.add('다른이'); const y = D.add('피해자'); D.hit(x, y, 100); D.hit(b, x, 159.5); D.kill(c, x, 159.8); D.up(x); D.live.alSet(x, 0, 161); D.hit(x, b, 165); assert.equal(x.pk, 1); D.hit(b, x, 166); assert.equal(b.pk | 0, 0); D.kill(b, x, 230 - 6); assert.equal(b.al | 0, 0);
});

test('성향: a fall the game only tells of, HP told as nothing, or a fall to a monster in between ends no fight', () => {
  for (const lie of [(L, p, t) => { L.vit(p, 1, 0, 500, t); L.vit(p, 0, 500, 500, t + 0.1); }, (L, p, t) => { L.vit(p, 0, 0, 500, t); assert.equal(p.down, 1); L.vit(p, 1, 0, 500, t + 0.1); L.vit(p, 0, 500, 500, t + 0.2); }])
    for (const who of [0, 1]) { const D = duel(), a = D.add('먼저'), b = D.add('반격'); D.hit(a, b, 100); D.hit(b, a, 101); lie(D.live, who ? b : a, 102); assert.ok(!a.dead && !b.dead); D.hit(b, a, 103); assert.equal(b.pk | 0, 0, 'still the answer'); D.kill(a, b, 104); assert.equal(a.al, -3000, 'still the beginner'); }
});

test('성향: a fight begun with a purple name - free while the colour lasts, or the other strikes back, and a minute after; then killing one who does nothing costs', () => {
  const start = () => { const D = duel(), bad = D.add('보라'), c = D.add('피해자'), a = D.add('응징'); D.hit(bad, c, 100); D.hit(a, bad, 110); return { D, bad, a }; };
  let { D, bad, a } = start(); for (let t = 130; t <= 150; t += 10) D.hit(a, bad, t); D.live.alSet(bad, 0, 161); assert.equal(bad.pk, 0); D.hit(a, bad, 180); assert.equal(a.pk | 0, 0); D.hit(a, bad, 209); D.hit(a, bad, 215); assert.equal(a.pk, 1, 'its own blows did not hold it open'); D.kill(a, bad, 216); assert.equal(a.al, -3000);
  ({ D, bad, a } = start()); D.live.alSet(bad, 0, 161); D.hit(bad, a, 165); D.hit(a, bad, 220); D.hit(bad, a, 222); D.kill(a, bad, 280); assert.equal(a.al | 0, 0, 'it struck back');
  /* nor may the one who was purple follow the other for ever for that one blow */
  ({ D, bad, a } = start()); D.hit(bad, a, 165); D.live.alSet(bad, 0, 166); D.hit(bad, a, 171); assert.equal(bad.pk, 1); D.kill(bad, a, 172); assert.equal(bad.al, -3000);
});

// ---------------------------------------------------------------- 5. the guild's warehouse
async function boot() {
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' }), srv = http.createServer((q, s) => { if (!api.handle(q, s)) { s.writeHead(404); s.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const call = async (m, p, body, tok) => (await fetch(`http://127.0.0.1:${srv.address().port}${p}`, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined })).json();
  const user = async (id, nm) => { const tok = (await call('POST', '/api/register', { id, pw: 'abc123' })).tok, cid = (await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm, data: {} }, tok)).cid, get = () => JSON.parse(db.char(cid).data);
    const set = o => { const d = Object.assign(get(), { lv: 30, gold: 1e6 }, o); db.saveChar(id, cid, d); }; set({}); return { cid, get, set, op: (op, a) => call('POST', '/api/op/' + cid, { op, a }, tok), save: data => call('PUT', '/api/char/' + cid, { data }, tok) }; };
  const A = await user('hero01', '군주'), B = await user('hero02', '혈맹원'), gid = (await A.op('gmake', { n: '새벽', cr: 'cr_sun' })).r.gd.gid; await B.op('gjoin', { gid }); await A.op('gapp', { n: '혈맹원', ok: 1 });
  const wh = v => { if (v) db.d.prepare('UPDATE guilds SET wh = ? WHERE gid = ?').run(JSON.stringify(v), gid); const r = db.d.prepare('SELECT wh FROM guilds WHERE gid = ?').get(gid); return r && JSON.parse(r.wh); };
  return { db, A, B, wh, stop: () => { api.close(); srv.close(); db.close(); } };
}

test('guild warehouse: what cannot change hands is not taken in, whatever it is, and stays in the bag; the rest goes in as before', async () => {
  const T = await boot(); try { const no = Object.keys(IT).filter(id => !tradable(id)); assert.ok(no.includes('pet_fox') && no.includes('c_vend_l') && no.includes('pc'));
    for (const id of no) { T.B.set({ bag: CNT[id] ? [] : [{ id, n: 2 }] }); if (CNT[id]) { const d = T.B.get(); E.cSet(d, id, 2); T.B.set(d); } const r = await T.B.op('gput', { c: CNT[id] ? 'c_' + id : 'b0', id }); assert.equal(r.err, 'no_trade', id + ' ' + IT[id].n); assert.equal(E.have(T.B.get(), id), 2, id); } assert.deepEqual(T.wh(), []);
    for (const c of ['c_constructor', 'c___proto__', 'c_toString', 'c_', 'b-1', 'b', 'b999']) for (const [op, a] of [['gput', { c }], ['sell', { c, n: 1, sell: 1 }]]) { const r = await T.B.op(op, a); assert.ok(r.err && r.err !== 'server', op + ' ' + c + ' ' + JSON.stringify(r)); }
    T.B.set({ bag: [{ id: 'sw_oath', en: 3 }] }); assert.ok(!(await T.B.op('gput', { c: 'b0', id: 'sw_oath' })).err); assert.equal(T.wh()[0].en, 3); assert.ok(!(await T.A.op('gget', { i: 0, id: 'sw_oath' })).err);
  } finally { T.stop(); }
});

test('guild warehouse: such a thing that lies there from before goes back to the one who put it in, and to nobody else', async () => {
  const T = await boot(); try { const by = T.B.cid; T.wh([{ id: 'pet_fox', n: 1, by }, { id: 'c_vend_l', n: 2, by }, { id: 'sw_orc', en: 1, by }]); T.B.set({ bag: [] }); T.A.set({ bag: [] });
    assert.equal((await T.A.op('gget', { i: 0, id: 'pet_fox' })).err, 'wh_bind', 'not even the lord'); assert.equal(T.wh().length, 3); assert.ok(!(await T.B.op('gget', { i: 0, id: 'pet_fox' })).err); assert.equal(E.have(T.B.get(), 'pet_fox'), 1); assert.ok(!(await T.A.op('gget', { i: 1, id: 'sw_orc' })).err, 'an ordinary piece the lord may still take');
    /* one who left before with a full bag: their things are the lord's to clear away, as they were */
    T.wh([{ id: 'c_vend_s', n: 1, by: 'gone' }]); assert.ok(!(await T.A.op('gget', { i: 0, id: 'c_vend_s' })).err);
  } finally { T.stop(); }
});

test('guild warehouse: leaving with a full bag, or the lord dissolving the guild, loses and hands over no such thing', async () => {
  const full = Array.from({ length: 40 }, () => ({ id: 'sw_app', en: 0 })); let T = await boot(); try { T.wh([{ id: 'sw_orc', en: 1, by: T.B.cid }, { id: 'c_vend_l', n: 2, by: T.B.cid }]); T.B.set({ bag: full }); assert.ok(!(await T.B.op('gleave', {})).err); assert.equal(E.have(T.B.get(), 'c_vend_l'), 2); assert.deepEqual(T.wh().map(o => o.id), ['sw_orc']); } finally { T.stop(); }
  /* one free cell: the ordinary piece, which needs it, comes first; the other comes back in any case */
  /* a piece that does not fit is no reason to keep back the pile after it that does */
  T = await boot(); try { T.wh([{ id: 'sw_oath', en: 7, by: T.B.cid }, { id: 'scrW', n: 5, by: T.B.cid }]); T.B.set({ bag: full }); const n = E.have(T.B.get(), 'scrW'); assert.ok(!(await T.B.op('gleave', {})).err); assert.equal(E.have(T.B.get(), 'scrW'), n + 5); assert.deepEqual(T.wh().map(o => o.id), ['sw_oath']); } finally { T.stop(); }
  for (const lord of [0, 1]) { T = await boot(); try { const X = lord ? T.A : T.B; T.wh([{ id: 'c_vend_s', n: 1, by: X.cid }, { id: 'sw_oath', en: 7, by: X.cid }]); X.set({ bag: full.slice(1) }); assert.ok(!(await X.op('gleave', {})).err); assert.equal(E.have(X.get(), 'c_vend_s'), 1); assert.ok(X.get().bag.some(b => b.id === 'sw_oath' && b.en === 7), 'the +7 sword'); } finally { T.stop(); } }
  T = await boot(); try { T.wh([{ id: 'pet_fox', n: 1, by: T.B.cid }, { id: 'sw_orc', en: 1, by: T.B.cid }, { id: 'c_vend_m', n: 1, by: T.A.cid }]); T.A.set({ bag: [] }); T.B.set({ bag: full }); const old = T.B.get(), gs = (old._sv || {}).gs || 0; old.gs = gs;
    assert.ok(!(await T.A.op('gleave', {})).err); assert.deepEqual(T.A.get().bag.map(b => b.id).sort(), ['c_vend_m', 'sw_orc']); assert.equal(E.have(T.B.get(), 'pet_fox'), 1); assert.ok(T.B.get()._sv.gs > gs); await T.B.save(old); assert.equal(E.have(T.B.get(), 'pet_fox'), 1, 'a save the member\'s game was about to send does not take it away again'); } finally { T.stop(); }
});
