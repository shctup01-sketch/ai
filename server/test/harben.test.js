'use strict';
// The first hunting grounds of 하르벤: the numbers of the monsters that live there.
const test = require('node:test'), assert = require('node:assert'), { MT, DROP, IT } = require('../shared/gamedata.json');
const LV = { h_thief: 1, h_straw: 2, h_kelp: 2, h_spider: 3, h_wreck: 3, h_barnacle: 4, h_lizard: 5, h_bandit: 21 };

test('the new monsters: their levels, none attacks first, each gives money and has a table of its own', () => {
  for (const k in LV) { const T = MT[k]; assert.equal(T.lv, LV[k], k); assert.equal(T.aggro, 0, k); assert.ok(T.gc >= 1, k); assert.equal(T.elite + T.boss, 0, k); assert.ok(DROP[k], k); for (const r of DROP[k][2]) assert.ok(r[0][0] === '@' || r[0] === '$' || IT[r[0]], k + ' ' + r[0]); }
  assert.equal(MT.h_bandit.gc, 3);
});

test('HP, experience and money', () => {
  for (const [k, hp, exp, gold] of [['h_thief', 17, 8, 4], ['h_straw', 24, 12, 5], ['h_kelp', 24, 12, 5], ['h_spider', 18, 15, 6], ['h_wreck', 26, 16, 7], ['h_barnacle', 22, 20, 8], ['h_lizard', 57, 42, 15], ['h_bandit', 88, 171, 36]]) assert.deepEqual([MT[k].hp, MT[k].exp, MT[k].gold], [hp, exp, gold], k);
});
