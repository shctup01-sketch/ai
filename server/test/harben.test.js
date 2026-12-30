'use strict';
// The first hunting grounds of 하르벤: the numbers of the monsters that live there.
const test = require('node:test'), assert = require('node:assert'), { MT, DROP, IT } = require('../shared/gamedata.json');
const LV = { h_thief: 1, h_straw: 2, h_kelp: 2, h_spider: 3, h_wreck: 3, h_barnacle: 4, h_lizard: 5, h_bandit: 21 };

test('the new monsters: their levels, none attacks first, each gives money and has a table of its own', () => {
  for (const k in LV) { const T = MT[k]; assert.equal(T.lv, LV[k], k); assert.equal(T.aggro, 0, k); assert.ok(T.gc >= 1, k); assert.equal(T.elite + T.boss, 0, k); assert.ok(DROP[k], k); for (const r of DROP[k][2]) assert.ok(r[0][0] === '@' || r[0] === '$' || IT[r[0]], k + ' ' + r[0]); }
  assert.equal(MT.h_bandit.gc, 3);
});

test('HP, experience and money', () => {
  for (const [k, hp, exp, gold] of [['h_thief', 17, 8, 4], ['h_straw', 24, 12, 5], ['h_kelp', 24, 12, 5], ['h_spider', 18, 15, 6], ['h_wreck', 26, 16, 7], ['h_barnacle', 22, 20, 8], ['h_lizard', 57, 42, 15], ['h_bandit', 128, 171, 36]]) assert.deepEqual([MT[k].hp, MT[k].exp, MT[k].gold], [hp, exp, gold], k);
});

test('Lv17~25: how strong they are; EXP and 루엔 as the table has them', () => {
  for (const [k, lv, hp, dmg, exp, gold] of [['w17', 17, 80, [2, 6, 5], 128, 29], ['x_ratman', 17, 80, [2, 6, 5], 128, 29], ['w18', 18, 87, [2, 6, 6], 138, 31], ['x_beast_thorn', 19, 130, [2, 6, 6], 164, 35], ['w20', 20, 162, [2, 6, 13], 240, 51], ['h_bandit', 21, 128, [2, 6, 12], 171, 36],
    ['w21', 21, 103, [2, 6, 16], 171, 36], ['w22', 22, 140, [2, 6, 14], 183, 37], ['w23', 23, 470, [2, 6, 11], 215, 43], ['w24', 24, 150, [2, 6, 16], 207, 40], ['w25', 25, 216, [2, 6, 20], 328, 63]]) { const T = MT[k]; assert.deepEqual([T.lv, T.hp, T.dmg, T.exp, T.gold], [lv, hp, dmg, exp, gold], k); }
  for (const [k, hp, dmg] of [['w16', 58, [2, 6, 6]], ['w19', 270, [2, 6, 4]], ['w26', 107, [2, 6, 9]]]) assert.deepEqual([MT[k].hp, MT[k].dmg], [hp, dmg], k);   // these stay as they were
});

test('EXP to the next level: Lv10 to 12 ask more, the rest as before', () => { const { GD } = require('../src/econ'); assert.deepEqual(GD.NEED.slice(8, 15), [2900, 3000, 5000, 8000, 13000, 20900, 30000]); });
