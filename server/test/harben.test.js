'use strict';
// The first hunting grounds of 하르벤: the numbers of the monsters that live there.
const test = require('node:test'), assert = require('node:assert'), { MT, DROP, IT } = require('../shared/gamedata.json');
const LV = { h_thief: 1, h_straw: 2, h_kelp: 3, h_spider: 3, h_wreck: 3, h_barnacle: 4, h_lizard: 5, h_grunt: 5, h_toad: 8, h_poacher: 11, h_bandit: 21 };

test('the new monsters: their levels, none attacks first, each gives money and has a table of its own', () => {
  for (const k in LV) { const T = MT[k]; assert.equal(T.lv, LV[k], k); assert.equal(T.aggro, 0, k); assert.ok(T.gc >= 1, k); assert.equal(T.boss, 0, k); assert.ok(DROP[k], k); for (const r of DROP[k][2]) assert.ok(r[0][0] === '@' || r[0] === '$' || IT[r[0]], k + ' ' + r[0]); }
  assert.equal(MT.h_bandit.gc, 3);
});

test('HP, experience and money', () => {
  for (const [k, hp, exp, gold] of [['h_thief', 17, 8, 4], ['h_straw', 24, 12, 5], ['h_kelp', 26, 16, 7], ['h_spider', 18, 15, 6], ['h_wreck', 26, 16, 7], ['h_barnacle', 28, 20, 8], ['h_lizard', 57, 42, 15], ['h_grunt', 118, 88, 16], ['h_toad', 35, 47, 15], ['h_poacher', 53, 78, 22], ['h_bandit', 128, 171, 36]]) assert.deepEqual([MT[k].hp, MT[k].exp, MT[k].gold], [hp, exp, gold], k);
});

test('Lv17~25: how strong they are; EXP and 루엔 as the table has them', () => {
  for (const [k, lv, hp, dmg, exp, gold] of [['w17', 17, 80, [2, 6, 5], 128, 29], ['x_ratman', 17, 80, [2, 6, 5], 128, 29], ['w18', 18, 87, [2, 6, 6], 138, 31], ['x_beast_thorn', 19, 130, [2, 6, 6], 164, 35], ['w20', 20, 162, [2, 6, 13], 240, 51], ['h_bandit', 21, 128, [2, 6, 12], 171, 36],
    ['w21', 21, 103, [2, 6, 16], 171, 36], ['w22', 22, 140, [2, 6, 14], 183, 37], ['w23', 23, 470, [2, 6, 11], 215, 43], ['w24', 24, 150, [2, 6, 16], 207, 40], ['w25', 25, 216, [2, 6, 20], 328, 63], ['h_golem', 25, 216, [2, 6, 20], 328, 63]]) { const T = MT[k]; assert.deepEqual([T.lv, T.hp, T.dmg, T.exp, T.gold], [lv, hp, dmg, exp, gold], k); }
  for (const [k, hp, dmg] of [['w16', 58, [2, 6, 6]], ['w19', 270, [2, 6, 4]], ['w26', 107, [2, 6, 9]]]) assert.deepEqual([MT[k].hp, MT[k].dmg], [hp, dmg], k);   // these stay as they were
});

test('EXP to the next level: Lv10 to 12 ask more, the rest as before', () => { const { GD } = require('../src/econ'); assert.deepEqual(GD.NEED.slice(8, 15), [2900, 3000, 5000, 8000, 13000, 20900, 30000]); });

test('those that took the places of others: as strong, and worth as much, as those were; what they leave besides the material and the weekly piece is the same (the potion goes by the name: tools/drops/potions.py)', () => {
  const HUNT = ['st_silver', 'ar_ranger'], /* given since by the golem alone */ POT = ['pc', 'ps', 'pw', 'pm'], worth = k => DROP[k][2].reduce((a, r) => a + (r[0][0] === '@' || r[0] === '$' || r[5] || POT.includes(r[0]) || HUNT.includes(r[0]) ? 0 : r[1] * ((r[2] || 1) + (r[3] || 1)) / 2 * IT[r[0]].sv), 0);
  for (const [a, b] of [['h_grunt', 'golem'], ['h_toad', 'gspider'], ['h_golem', 'w25'], ['h_kelp', 'h_wreck'], ['h_poacher', 'w11']]) { const A = MT[a], B = MT[b]; assert.deepEqual([A.lv, A.hp, A.ac, A.hitB, A.dmg, A.gold, A.gc, A.aggro, A.re, A.mr], [B.lv, B.hp, B.ac, B.hitB, B.dmg, B.gold, B.gc, B.aggro, B.re, B.mr], a);
    assert.equal(A.exp * (A.tank || 1), B.exp * (B.tank || 1), a); assert.ok(Math.abs(worth(a) - worth(b)) < 1e-9, a + ' ' + worth(a) + ' ' + worth(b)); assert.deepEqual([DROP[a][0], DROP[a][1]], [DROP[b][0], DROP[b][1]]); const rest = k => DROP[k][2].filter(r => !/^m_/.test(r[0]) && !POT.includes(r[0]) && !HUNT.includes(r[0]) && !/^scr/.test(r[0]) && r[0] !== 'ck_wolf' && r[5] !== 'K'); assert.deepEqual(rest(a), rest(b), a); }
});

test('on the grounds of Lv1 to 5 nobody attacks first, whatever a player has chosen about being noticed; 산적 졸개, of the next ground, does', () => {
  const { Wild } = require('../src/wild'), { ground, FIELD } = require('./ground'); for (const k of ['h_thief', 'h_straw', 'h_spider', 'h_kelp', 'h_barnacle', 'h_lizard', 'h_grunt']) { const K = { t: 1e9 }; let sd = 5; const W = new Wild(ground(), { now: () => K.t * 1000, R: () => (sd = (sd * 16807) % 2147483647) / 2147483647, salt: 's', ticket: () => {} }); W.scan = () => {};
    const m = W.spawn({ x: FIELD[0], z: FIELD[1], type: k, ready: 0, mob: null, k: 'f1' }, null), p = { cid: 'a', id: 1, x: (FIELD[0] + 1.5) * 100, z: FIELD[1] * 100, fillT: 0, def: {}, det: 1 }; let chased = 0; for (let i = 0; i < 600; i++) { K.t += 0.05; W.tick(0.05, [p]); if (m.st === 'chase') chased = 1; } assert.equal(chased, k === 'h_grunt' ? 1 : 0, k); }
});

test('해초 괴물 and 따개비 괴물 stroll slower than they come after somebody', () => { for (const k of ['h_kelp', 'h_barnacle']) assert.ok(MT[k].cw > 0 && MT[k].cw < MT[k].pace && MT[k].pace < 2, k); });
