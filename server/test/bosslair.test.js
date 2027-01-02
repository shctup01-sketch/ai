'use strict';
// A boss keeps to its lair, and who stands where it cannot get at them cannot hurt it.
const test = require('node:test'), assert = require('node:assert');
const { ground, FIELD } = require('./ground'), { Wild } = require('../src/wild'), { GD } = require('../src/econ');
const BR = GD.BOSS_RULE, D = Math.hypot, ON = BR.on; BR.on = 1;   // the rule is tried here whether or not the game has it on now; last, how it is with the rule off
// the tests' ground with a few more things in the way: boxes x0, x1, z0, z1
const walled = L => { const T = Object.create(ground()), hit = (x, z) => L.some(b => x > b[0] && x < b[1] && z > b[2] && z < b[3]), w = T.wBlocked, s = T.solid; T.nav = null; T.wBlocked = function (x, z) { return hit(x, z) || w.call(this, x, z); }; T.solid = function (x, z) { return hit(x, z) || s.call(this, x, z); }; return T; };
function fight(type, at, boxes) { let now = Date.UTC(2026, 11, 21, 3), sd = 7; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647, b = GD.BOSS_AT.find(q => q[0] === type), s0 = at || [b[1], b[2]], W = new Wild(boxes ? walled(boxes(s0[0], s0[1])) : ground(), { now: () => now, salt: 's', R });
  let s = W.fixed.find(f => f.type === type); if (at || !s) W.fixed.push(s = { x: s0[0], z: s0[1], type, ready: 0, mob: null, k: 'boss:t', boss: 1 }); W.scan = () => {}; const m = W.spawn(s, null);
  const F = { W, m, s0, ps: [], got: new Map(), add: (dx, dz) => { const p = { cid: 'p' + F.ps.length, x: 0, z: 0, def: { ac: -5, lv: 70, dr: 0 } }; F.put(p, dx, dz); F.ps.push(p); return p; }, put: (p, dx, dz) => { p.x = Math.round((s0[0] + dx) * 100); p.z = Math.round((s0[1] + dz) * 100); }, off: () => D(m.x - s0[0], m.z - s0[1]),
    run: (sec, each) => { for (let i = 0; i < sec * 10; i++) { now += 100; if (each) each(i / 10, i); for (const h of W.tick(0.1, F.ps)) F.got.set(h[0].cid, (F.got.get(h[0].cid) || 0) + 1); } }, hit: (p, v, pet) => W.hurt(p, m, v, 0, 0, pet) }; return F; }

test('how far from its lair a boss goes: by the ground it stands on, each number from the game\'s table', () => {
  assert.equal(fight('boss_goblin').m.far, BR.cave); assert.equal(fight('boss_goblin', FIELD).m.far, BR.field); assert.ok(BR.cave < BR.field && BR.mend > 0);
  BR.of.boss_goblin = 31; try { assert.equal(fight('boss_goblin').m.far, 31); } finally { delete BR.of.boss_goblin; }
});

test('one who leads a boss off: it turns back at the limit, heeds nobody on the way, mends as it goes, and its place stays the same however often it is tried', () => {
  for (const at of [null, FIELD]) { const F = fight('boss_goblin', at), m = F.m, p = F.add(3, 0), far = m.far; let most = 0, back = 0;
    for (let k = 0; k < 4; k++) { F.put(p, 3, 0); F.hit(p, 50); F.run(1); m.hp = Math.round(m.max * 0.4); let was = 0, low = 0;
      F.run(80, (t, i) => { if (!m.ret && !was) { const o = F.off() + 5; F.put(p, Math.min(o, far + 14), 0); } else { if (!was) low = m.hp; was = 1; if (m.ret) F.put(p, F.off() + 2, 0); else F.put(p, far + 30, 0); }   /* runs ahead of it; then follows it home, striking */
        if (i % 5 === 0 && D(p.x / 100 - m.x, p.z / 100 - m.z) < 18) F.hit(p, 20); most = Math.max(most, F.off()); if (m.ret) { assert.equal(m.tgt, null); } });
      assert.ok(was, 'turned back'); back++; assert.ok(m.hp > low, 'mended'); assert.equal(m.hp, m.max, 'whole again'); assert.equal(m.by.size, 0); assert.ok(F.off() < 6, 'home: ' + F.off()); assert.deepEqual(m.home, F.s0); }
    assert.equal(back, 4); assert.ok(most > far && most < far + 1.5, 'no farther: ' + most); }
});

test('one who runs does not end the fight of the others: the boss turns to one of them', () => {
  const F = fight('boss_goblin'), m = F.m, L = []; for (let i = 0; i < 12; i++) L.push(F.add(16 + (i % 4), i * 0.4 - 2)); const r = F.add(2, 0); F.hit(r, 60); m.hp = Math.round(m.max * 0.6); let top = 0;
  F.run(40, (t, i) => { if (m.tgt === r) F.put(r, F.off() + 5, 0); for (const p of L) if (i % 10 === 0) F.hit(p, 40); top = Math.max(top, m.hp); assert.ok(!m.ret); });
  assert.ok(L.includes(m.tgt), 'after one of the others'); assert.ok(m.cbT > 0 && m.hp < m.max * 0.7); assert.ok(F.off() < m.far);
});

test('nobody else in the fight and the one it was after far away at once: it goes home, not off to live where it stood', () => {
  const F = fight('boss_goblin'), m = F.m, p = F.add(3, 0); F.hit(p, 50); F.run(6, () => F.put(p, F.off() + 4, 0)); const o = F.off(); assert.ok(o > 6); F.put(p, 45, 0); F.run(1); assert.ok(m.ret); F.run(20); assert.ok(F.off() < 6); assert.deepEqual(m.home, F.s0);
});

test('from a ledge with no way up, or from behind a wall all round, a blow does not count - nor does the boss strike there, nor stand and wait below', () => {
  const pen = (x, z) => [[x + 5, x + 12, z - 4, z - 3], [x + 5, x + 12, z + 3, z + 4], [x + 5, x + 6.5, z - 4, z + 4], [x + 11, x + 12, z - 4, z + 4]];
  const F = fight('boss_goblin', null, pen), m = F.m, up = F.add(9, 0), far = F.add(0, 5); const hp = m.hp; assert.equal(F.hit(up, 60), false); assert.equal(m.hp, hp); assert.equal(m.st, 'idle'); assert.ok(!m.cbT); F.ps.pop();
  F.run(30, (t, i) => { if (i % 10 === 0) F.hit(up, 60); }); assert.equal(m.hp, hp); assert.notEqual(m.tgt, up, 'does not go after them'); assert.ok(!F.got.get(up.cid));
  F.ps.push(far); assert.notEqual(F.hit(far, 60), false); F.run(20, (t, i) => { if (i % 10 === 0) F.hit(far, 60); }); assert.ok(F.got.get(far.cid) > 0, 'the one beside it is struck'); assert.ok(!F.got.get(up.cid), 'the sweep does not go through the wall');
  /* a druid up there sends summons down: the summons fight from where their owner cannot be got at */
  const pet = { pet: 1, own: up, i: 0, x: far.x, z: far.z, dead: 0 }; up.pets = [pet]; assert.equal(F.hit(up, 30, pet), false); far.pets = [Object.assign({}, pet, { own: far })]; assert.notEqual(F.hit(far, 30, far.pets[0]), false);
  /* one it is already after steps up there: it does not wait below */
  for (const q of [up, far]) q.pets = null; F.ps.length = 0; F.ps.push(far); F.hit(far, 40); F.run(1); assert.equal(m.tgt, far); far.x = up.x; far.z = up.z; F.run(5); assert.ok(m.tgt !== far); F.run(15); assert.ok(F.off() < 6);
});

test('bows and spells from their ordinary range count: over open ground, beside the water, under a cliff, by a pillar, and from behind a wall that has a way round', () => {
  const things = (x, z) => [[x - 30, x + 30, z + 8, z + 14] /* water */, [x - 30, x + 30, z - 14, z - 9] /* a cliff */, [x + 6, x + 7, z - 3, z + 3] /* a wall one can walk round */, [x - 7, x - 6, z - 0.5, z + 0.5] /* a pillar */];
  for (const type of ['boss_goblin', 'boss_crypt']) { const F = fight(type, null, things), m = F.m; let n = 0;
    for (const [dx, dz, w] of [[12, 0, 'open'], [17, 2, 'far'], [-17, -2, 'far'], [5, 7.65, 'water'], [-14, 7.6, 'water'], [4, -8.65, 'cliff'], [15, -8.6, 'cliff'], [7.35, 0, 'behind the wall'], [9, 1, 'behind the wall'], [-7.35, 0, 'pillar']]) { const p = F.add(dx, dz); assert.ok(!F.W.T.blocked(p.x / 100, p.z / 100, 0.3), w + ' is a place to stand'); assert.notEqual(F.hit(p, 10), false, type + ' ' + w); n++; }
    for (const [dx, dz] of [[5, 16], [0, -16]]) assert.equal(F.hit(F.add(dx, dz), 10), false, 'over the water, up on the cliff'); assert.equal(m.rb.size, n); }
});

test('other monsters are as they were: struck from anywhere, led anywhere', () => {
  const W = new Wild(walled([[FIELD[0] + 3, FIELD[0] + 4, FIELD[1] - 30, FIELD[1] + 30]]), { now: () => 1e12, R: () => 0.5 }), s = { x: FIELD[0], z: FIELD[1], type: 'young', ready: 0, mob: null, k: 'x' }, m = W.spawn(s, null); assert.ok(W.canHit(m, { x: (FIELD[0] + 8) * 100, z: FIELD[1] * 100 })); assert.ok(!m.far && !s.ar);
});

test('one whose blow does not count is told so at the first, with the HP the boss really has, the words once in five seconds, and told when it counts again', () => {
  const { Live } = require('../src/live'), F = fight('boss_goblin', null, (x, z) => [[x + 5, x + 12, z - 4, z - 3], [x + 5, x + 12, z + 3, z + 4], [x + 5, x + 6.5, z - 4, z + 4], [x + 11, x + 12, z - 4, z + 4]]), sent = [], L = Object.create(Live.prototype); L.send = (p, o) => sent.push(o); L.terrain = F.W.T;
  const mk = (dx, dz) => Object.assign(F.add(dx, dz), { cap: 500, realm: { wild: F.W }, hits: { take: () => true }, clsS: 'archer', lvS: 60 }), up = mk(9, 0), by = mk(-9, 0), m = F.m, hp = m.hp, id = m.id;
  for (let t = 0; t < 7; t++) L.hits(up, { L: [[id, 60, 0, 0]] }, 1000 + t); assert.deepEqual(sent, [{ t: 'nb', id, h: hp }, { t: 'nb', id, h: hp }]); assert.equal(m.hp, hp); L.hits(by, { L: [[id, 60, 0, 0]] }, 1010); assert.ok(m.hp < hp); assert.equal(sent.length, 2);
  /* down where it counts, and up again within the five seconds: no words the second time */
  sent.length = 0; const x = up.x, z = up.z; up.x = by.x; up.z = by.z; for (let t = 0; t < 3; t++) L.hits(up, { L: [[id, 10, 0, 0]] }, 1007 + t / 10); up.x = x; up.z = z; const h = m.hp; for (let t = 0; t < 3; t++) L.hits(up, { L: [[id, 10, 0, 0]] }, 1008 + t / 10);
  assert.deepEqual(sent, [{ t: 'nb', id, ok: 1 }, { t: 'nb', id, h, q: 1 }]);
  /* a summon alone where it cannot be got at, its owner beside the boss: the words, and the owner's own blows are not called off */
  sent.length = 0; const pet = { pet: 1, own: by, i: 0, x, z, dead: 0 }; by.pets = [pet]; for (let t = 0; t < 3; t++) L.hits(by, { L: [[id, 10, 0, 0, 0]] }, 1020 + t / 10); assert.deepEqual(sent, [{ t: 'nb', id, h: m.hp, pt: 1 }]); L.hits(by, { L: [[id, 10, 0, 0]] }, 1021); assert.equal(sent.length, 1);
});

test('the HP on the screen of one who keeps striking: what the server says less the last second\'s blows, also of a boss that heals in the fight; of another monster as it was', () => {
  const src = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r/g, ''), cut = n => { const i = src.indexOf('\nfunction ' + n + '('); return src.slice(i, src.indexOf('\n/*', i + 1) < 0 ? undefined : Math.min(...['\n/*', '\nfunction ', '\n//'].map(e => src.indexOf(e, i + 1)).filter(k => k > 0))); };
  const play = (heal, dps, sec) => { const E = new Function(`let clock = 0; const AF = {}, SVM = { ids: new Map(), hq: new Map() }, P = {}, MT = {}, svmDie = m => { m.dead = true; }; ${cut('fkBack')}\n${cut('svmUpd')}\n${cut('svmHit')}\nreturn { SVM, svmUpd, svmHit, at: t => { clock = t; } };`)(),
    max = 16800, m = { sv: 1, hp: max, lhp: max, sentT: -9, anim: 'walk' }, out = [], wire = []; E.SVM.ids.set(1, m); let hp = max, low = 0, fell = 0, sent = 0;
    for (let i = 0; i < sec * 20 && hp > 0; i++) { const t = i / 20; E.at(t); if (i % 10 === 0) { m.hp = Math.max(0, m.hp - dps / 2); if (m.hp <= 0 && hp > dps * 1.3) fell++; }
      if (i % 2 === 0) { E.svmHit(m); for (const q of E.SVM.hq.values()) { wire.push([t + 0.15, q[1]]); sent += q[1]; } E.SVM.hq.clear(); }
      while (wire.length && wire[0][0] <= t) hp = Math.max(0, hp - wire.shift()[1]); if (i % 20 === 0) hp = Math.min(max, hp + heal);
      if (i % 4 === 0) { out.push([t + 0.1, hp]); } while (out.length && out[0][0] <= t) { const h = out.shift()[1]; E.svmUpd([1, 0, 0, 0, h > 0 ? 1 : 3, h]); if (h > 0) low = Math.max(low, h - m.hp); } }
    return { low, fell, hp, sent }; };
  const boss = play(84, 280, 80); assert.equal(boss.fell, 0, 'never down before its time'); assert.ok(boss.low <= 280 * 1.3, 'never more than the last second\'s blows under: ' + boss.low);
  const all = play(16800, 280, 60); assert.ok(all.low <= 280 * 1.3 && all.fell === 0); const wolf = play(0, 280, 80); assert.equal(wolf.hp, 0); assert.ok(wolf.sent >= 16800 && wolf.low <= 280 * 0.6, 'the bar does not jump: ' + wolf.low);
});

test('the rule off: a boss follows as far as it is led, stays where it was left, and a blow counts from anywhere - nothing is worked out about its lair', () => {
  BR.on = 0; try {
    const pen = (x, z) => [[x + 5, x + 12, z - 4, z - 3], [x + 5, x + 12, z + 3, z + 4], [x + 5, x + 6.5, z - 4, z + 4], [x + 11, x + 12, z - 4, z + 4]];
    const L = fight('boss_goblin', null, pen), up = L.add(9, 0), h0 = L.m.hp; assert.equal(L.m.far, 0); assert.ok(L.W.canHit(L.m, up)); assert.notEqual(L.hit(up, 60), false); assert.ok(L.m.hp < h0); assert.equal(L.m.tgt, up); L.run(5); assert.ok(!L.m.site.ar, 'no lair worked out');
    const F = fight('boss_goblin', FIELD), m = F.m, p = F.add(3, 0); let most = 0; F.hit(p, 50); F.run(60, (t, i) => { const o = Math.min(F.off() + 5, BR.field + 14); F.put(p, o, 0); if (i % 10 === 0) F.hit(p, 40); most = Math.max(most, F.off()); assert.ok(!m.ret); assert.equal(m.tgt, p); });
    assert.ok(most > BR.field + 5, 'past the limit: ' + most); assert.ok(m.cbT > 0, 'still in the fight'); F.put(p, F.off() + 30, 0); F.run(1); assert.equal(m.st, 'idle'); assert.ok(D(m.home[0] - F.s0[0], m.home[1] - F.s0[1]) > BR.field, 'lives where it was left'); assert.ok(!m.site.ar);
    F.run(40); assert.equal(m.hp, m.max, 'left alone it is whole again'); assert.ok(!m.cbT);
  } finally { BR.on = 1; }
});

test('the page, the server\'s table: the same switch', () => {
  const h = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8').match(/const BOSS_RULE = \{ on: (\d)/); assert.equal(+h[1], ON);
});
