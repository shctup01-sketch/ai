'use strict';
const test = require('node:test');
const assert = require('node:assert');
const R = require('../shared/rules');
const { playerHit, mobHit, goldRoll } = require('../src/combat');
const { makeMob } = require('../src/mob');
const { Player, newProfile } = require('../src/player');
const { seeded, makeZone } = require('./helpers');

test('dice stays within n..n*sides and hits every value', () => {
  const rnd = seeded(7), seen = new Set();
  for (let i = 0; i < 20000; i++) { const v = R.dice(2, 6, rnd); assert.ok(v >= 2 && v <= 12); seen.add(v); }
  assert.strictEqual(seen.size, 11);
});

test('knight basic attack damage range (1d12 + enchant/str bonus, crit = max x1.5)', () => {
  const p = new Player(1, 1, newProfile('k', 'knight_m'));
  assert.strictEqual(p.stats.dmg, 10);   // str 18 -> +3, weapon +7
  const rnd = seeded(3), out = { v: 0, crit: false }, wolf = { size: 'small', lv: 3, ac: 10 };
  let min = 1e9, max = 0, crits = 0, n = 0;
  for (let i = 0; i < 20000; i++) {
    playerHit(p, wolf, '', rnd, out); if (!out.v) continue; n++;
    if (out.crit) { crits++; assert.strictEqual(out.v, Math.round((12 + 10) * 1.5)); }
    else { min = Math.min(min, out.v); max = Math.max(max, out.v); }
  }
  assert.strictEqual(min, 11); assert.strictEqual(max, 22);
  assert.ok(Math.abs(crits / n - 0.05) < 0.01, `crit rate ${crits / n}`);
});

test('s1 adds 2d12+10 and never misses', () => {
  const p = new Player(1, 1, newProfile('k', 'knight_m')), rnd = seeded(9), out = { v: 0, crit: false };
  const hard = { size: 'small', lv: 99, ac: -20 };   // basic attacks would hit at 5%
  for (let i = 0; i < 5000; i++) { playerHit(p, hard, 's1', rnd, out); assert.ok(out.v >= 11 + 12 && out.v <= Math.round((22 + 34) * 1.5)); }
});

test('mob bite: dice + flat - AC roll - dr, never below 1', () => {
  const p = new Player(1, 1, newProfile('k', 'knight_m')), rnd = seeded(5);   // ac -41 -> up to 10 absorbed, dr 2
  const m = { lv: 35, hitB: 14, dmg: [2, 8, 15] };
  let lo = 1e9, hi = 0;
  for (let i = 0; i < 20000; i++) { const v = mobHit(m, p, rnd); if (!v) continue; lo = Math.min(lo, v); hi = Math.max(hi, v); }
  assert.strictEqual(hi, 16 + 15 - 2); assert.strictEqual(lo, Math.max(1, 2 + 15 - 10 - 2));
});

test('random elite rate is about 5% and only on young/grey', () => {
  const { zone } = makeZone(11), rnd = seeded(42);
  let elites = 0; const N = 20000;
  for (let i = 0; i < N; i++) {
    const m = makeMob(i, i & 1 ? 'young' : 'grey', [-95.04, 55.44], zone.col, rnd);
    if (m.boost) { elites++; assert.ok(m.name.startsWith('정예 ')); assert.strictEqual(m.max, Math.round(R.mobs[m.type].hp * 1.4)); }
  }
  assert.ok(Math.abs(elites / N - 0.05) < 0.006, `elite rate ${elites / N}`);
  for (let i = 0; i < 500; i++) { const h = makeMob(i, 'hungry', [75.24, 31.68], zone.col, rnd); assert.ok(h.elite && !h.boost); assert.strictEqual(h.max, 197); }
  for (let i = 0; i < 200; i++) assert.ok(!makeMob(i, 'boss', [-73.26, 123.74], zone.col, rnd).elite);
});

test('gold variance 0.7..1.3, elites x1.5; exp level-difference multiplier', () => {
  const rnd = seeded(1);
  for (let i = 0; i < 5000; i++) {
    const g = goldRoll(R.mobs.grey, false, rnd); assert.ok(g >= Math.round(21 * 0.7) && g <= Math.round(21 * 1.3));
    const e = goldRoll(R.mobs.grey, true, rnd); assert.ok(e >= Math.round(21 * 0.7 * 1.5) && e <= Math.round(21 * 1.3 * 1.5));
  }
  assert.strictEqual(R.expMult(45, 45), 1); assert.strictEqual(R.expMult(45, 41), 1);
  assert.ok(Math.abs(R.expMult(45, 40) - 0.9) < 1e-9); assert.strictEqual(R.expMult(45, 3), 0.1);
  assert.ok(Math.abs(R.expMult(30, 35) - 1.25) < 1e-9); assert.strictEqual(R.expMult(10, 35), 1.25);
});

test('attack speed bonuses add without cap, move bonus takes the max', () => {
  const b = R.buffTotals({ courage: 100, haste: 100, hunter: 100 }, 'knight');
  assert.ok(Math.abs(b.atkSpd - 0.5) < 1e-9);    // hunter is archer-only: ignored for a knight
  assert.strictEqual(b.move, 0.30);
  const p = new Player(1, 1, Object.assign(newProfile('k', 'knight_m'), { bf: { courage: 600, haste: 300 } }));
  assert.ok(Math.abs(p.atkInterval - 1.3 / 1.5) < 1e-9);
  assert.ok(Math.abs(p.speed - 3.5 * 1.3) < 1e-9);
});

test('kill: drops and exp go to the top damage dealer, potion heals 45..60 with shared 1.5 s cooldown', () => {
  const { zone, join } = makeZone(2);
  const a = join(1).p, b = join(2).p;
  const m = [...zone.ents.values()].find(e => e.type === 'grey');
  m.dmgBy.set(a.id, 10); m.dmgBy.set(b.id, 40);
  const g0 = b.gold;
  zone.killMob(m, a);
  assert.ok(b.gold > g0 && a.gold === R.start.gold && b.kills === 1 && a.kills === 0);
  assert.strictEqual(b.exp, Math.round(79 * R.expMult(45, 12)));
  b.hp = 100; zone.onUse(b, { item: 'pot' });
  assert.ok(b.hp >= 145 && b.hp <= 160);
  const hp = b.hp; zone.onUse(b, { item: 'pot' }); assert.strictEqual(b.hp, hp);   // cooldown
  zone.now += 1.6; zone.onUse(b, { item: 'pot' }); assert.ok(b.hp > hp);
});

test('unequipping gear: bare hands use 1d2 with no weapon hit/enchant, armour stops counting', () => {
  const p = { cls: 'knight', lv: 45, st: R.classes.knight.st, en: { wpn: 7, armor: 5 }, off: [] };
  const on = R.stats(p), off = R.stats(Object.assign({}, p, { off: ['wpn', 'armor'] }));
  assert.deepEqual(off.ws, R.fist.small); assert.deepEqual(on.ws, R.classes.knight.eq.wpn.small);
  assert.equal(on.hit - off.hit, R.classes.knight.eq.wpn.hit + 7); assert.equal(on.dmg - off.dmg, 7);   // weapon enchant counts toward hit too
  assert.equal(off.ac - on.ac, R.classes.knight.eq.armor.ac + 5); assert.ok(off.dr < on.dr);
});
