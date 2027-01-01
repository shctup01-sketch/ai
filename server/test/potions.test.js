'use strict';
// 용기 · 신속 · 지혜 · 마나 물약: 물약마다 일반 몬스터 30종, 상 · 중 · 하 10종씩 (tools/drops/potions.py)
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const E = require('../src/econ'), { GD, MT, IT } = E, KEYS = ['pc', 'ps', 'pw', 'pm'], TIER = [...fs.readFileSync(path.join(__dirname, '../../tools/drops/potions.py'), 'utf8').match(/^TIER = \{(.+?)\}/m)[1].matchAll(/'[상중하]': ([\d.]+)/g)].map(m => +m[1]);   /* 확률은 potions.py의 그 한 줄에서 읽는다 */
const w = JSON.parse(fs.readFileSync(path.join(__dirname, 'lairs/world/world.json') /* every ground there has been, open or not: the rule is of the drop tables, not of what is open today */, 'utf8'));
const LIVE = new Set(); for (const z of w.zones) for (const k of z.m || []) LIVE.add(k); for (const m in GD.SPAWN_MIX) for (const k of GD.SPAWN_MIX[m]) LIVE.add(k);
for (const k in MT) { if (/^h_/.test(k)) LIVE.add(k); if (MT[k].ani) LIVE.delete(k); }   /* those of 하르벤 come on; an animal gives no potion */
const seeded = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

test('potions: each of the four is given by thirty kinds of monster, ten at each of the three chances', () => {
  assert.deepEqual(TIER, [0.03, 0.01, 0.003], '정환님께 말씀드린 값 (2026-12-28)');
  for (const id of KEYS) { const by = {}; for (const k of LIVE) for (const r of (GD.DROP[k] || [0, 1, []])[2]) if (r[0] === id) (by[MT[k].name] = by[MT[k].name] || new Set()).add(r[1]);
    const n = Object.keys(by); assert.equal(n.length, 30, `${IT[id].n}: ${n.length}`); for (const p of TIER) assert.equal(n.filter(x => by[x].has(p) && by[x].size === 1).length, 10, `${IT[id].n} ${p}`);
    for (let b = 0; b < 7; b++) assert.ok([...LIVE].some(k => MT[k].lv > b * 10 && MT[k].lv <= b * 10 + 10 && GD.DROP[k] && GD.DROP[k][2].some(r => r[0] === id && r[1] === TIER[0])), `${IT[id].n}: nobody gives it well at Lv${b * 10 + 1}~${b * 10 + 10}`); }
});
test('potions: a monster gives one of them at most, namesakes give the same, and no boss gives any', () => {
  const by = {}; for (const k in GD.DROP) { if (MT[k].ani) continue; const L = GD.DROP[k][2].filter(r => KEYS.includes(r[0])); assert.ok(L.length <= 1, k); const s = JSON.stringify(L), n = MT[k].name; assert.equal(by[n] === undefined ? s : by[n], s, n); by[n] = s; }
  for (const k in GD.BOSSDROP) assert.ok(!GD.BOSSDROP[k].some(r => KEYS.includes(r[0])), k); for (const k in MT) if (MT[k].boss && GD.DROP[k]) assert.ok(!GD.DROP[k][2].some(r => KEYS.includes(r[0])), k);
});
test("potions: the game page and the server read the same drop table", () => {
  const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), a = s.indexOf('const DROP = {'), z = s.indexOf('// 우두머리 전용 표', a), D = Function(s.slice(a, z) + '; return DROP;')();
  for (const k in D) assert.deepEqual(D[k][2].filter(r => KEYS.includes(r[0])), GD.DROP[k][2].filter(r => KEYS.includes(r[0])), k);
});
test('potions: the 마나 물약 drops, is counted, spent and guarded like the others, and no shop sells it', () => {
  const k = 'w13', d = E.fresh({ ch: 'mage_m' }, 'mage_m'), R = seeded(5); d.lv = 13; let n = 0; for (let i = 0; i < 40000; i++) for (const [id, q] of E.loot({ type: k, x: 0, z: 0 }, d, 1, R, null)[0]) if (id === 'pm') n += q;
  assert.ok(Math.abs(n / 40000 - TIER[0]) < 0.004, String(n)); assert.equal(E.have(d, 'pm'), 0); E.give(d, 'pm', 3); assert.equal(E.have(d, 'pm'), 3); assert.equal(d.bp.m, 3); assert.ok(E.take(d, 'pm', 1)); assert.equal(E.have(d, 'pm'), 2); assert.ok(!E.take(d, 'pm', 3));
  assert.equal(E.items(d).get('pm'), 2); assert.ok(!GD.SHOP_USE.includes('pm') && !GD.GSHOP.some(r => r[0] === 'pm')); assert.equal(IT.pm.sv, 0);
});
test("mana: each class's own tick is 2 · 3 · 5 · 6, twice that under the 마나 물약; gear and the 지혜의 물약 are added as they are", () => {
  const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), a = s.indexOf('const MPTICK = '), base = (CID, job, m) => Function('CID', 'S', s.slice(a, s.indexOf('\n', a)) + '; return mpBase();')(CID, { job, bf: { m } });
test('mana: the mage finds 8 a tick up to level 10, evenly more up to 10 at level 20, and never less at a higher level; from 32 as the levels give it; nothing for the other classes', () => {
  const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), line = q => { const i = s.indexOf(q); assert.ok(i > 0, q); return s.slice(i, s.indexOf('\n', i)); }, src = ['const MPTICK = ', 'const MGN0 = ', 'const mpLow = ', 'const MPUP = '].map(line).join('\n'), up = (CID, lv) => Function('CID', 'S', src + '; return mpUp();')(CID, { lv, bf: { m: 1 } }), all = lv => Math.round((5 + up('mage', lv)) * 100) / 100;
  for (const [l, v] of [[1, 8], [10, 8], [11, 8.2], [15, 9], [19, 9.8], [20, 10], [21, 10], [29, 10], [30, 10], [31, 10], [32, 11], [33, 13]]) assert.equal(all(l), v, 'level ' + l); for (const c of ['knight', 'archer']) for (const l of [1, 30, 45, 70]) assert.equal(up(c, l), 0);
  for (const [l, v] of [[32, 6], [40, 22], [45, 32], [50, 34], [55, 36], [60, 38], [65, 40], [70, 42], [90, 42]]) assert.equal(up('mage', l), v, 'level ' + l);
  for (let l = 2; l <= 90; l++) assert.ok(up('mage', l) >= up('mage', l - 1));
});
  for (const [cls, job, v] of [['knight', null, 2], ['archer', 'r', 3], ['mage', null, 5], ['archer', 'd', 6]]) { assert.equal(base(cls, job, 0), v); assert.equal(base(cls, job, 1), v * 2); }
  assert.ok(/let b = mpBase\(\) \+ mpUp\(\), e = ST\.mpr \|\| 0;/.test(s) && /m: \{ name: '마나 물약', dur: 300,/.test(s));
});
