'use strict';
// 스킬 설정: 등급 · 기본 제공 · 상점 판매 · 가격. 등급이 책의 드랍 확률을 정한다.
const test = require('node:test');
const assert = require('node:assert');
const { Db } = require('../src/db');
const { SkillCfg, GRADES, gradeOf } = require('../src/skillcfg');
const { Ops } = require('../src/ops');
const E = require('../src/econ');
const { seeded } = require('./helpers');

function boot(db) { let now = 1e12; db = db || new Db(':memory:'); const A = [], skc = new SkillCfg({ db, now: () => now, audit: (...a) => A.push(a) }); return { db, skc, A, tick: () => { now += 1000; } }; }
const wkOf = skc => ({ p: () => -1, got: null, mul: null, bk: (id, boss) => skc.chance(id, boss), auto: (t, R) => skc.roll(t, R, 1) });
const FAR = { 'knight:s2': 'w23', 'archer:a_reaper': 'w30', 'mage:m_haste': 'w28', 'archer:n_wild': 'h_golem' };   /* 전설 기술서 (lbook.js) */
const count = (skc, type, id, n, seed) => { const R = seeded(seed || 7), wk = wkOf(skc); let c = 0; for (let i = 0; i < n; i++) { const [L] = E.loot({ type, lv: E.MT[type].lv }, { lv: E.MT[type].lv, ch: 'knight_m' }, 1, R, wk); if (L.some(x => x[0] === id)) c++; } return c; };

test('first values: what the game shipped with, nothing sent to the game, no automatic places', () => {
  const { skc } = boot(), V = skc.view();
  assert.strictEqual(V.grades.length, 5); assert.deepStrictEqual(V.grades.map(g => g.n), ['일반', '고급', '희귀', '영웅', '전설']);
  for (let i = 1; i < 5; i++) { assert.ok(GRADES[i].mob < GRADES[i - 1].mob / 2); assert.ok(GRADES[i].boss < GRADES[i - 1].boss); assert.ok(GRADES[i].week < GRADES[i - 1].week); }
  assert.deepStrictEqual(skc.pub(), {}); assert.strictEqual(Object.keys(skc.auto).length, 0);
  const by = k => V.skills.find(s => s.key === k);
  assert.deepStrictEqual([by('knight:s1').lock, by('knight:s1').base], [1, 1]);
  assert.deepStrictEqual([by('knight:k_taunt').shop, by('knight:k_taunt').price, by('knight:k_taunt').grade], [1, 100000, gradeOf(20)]);
  assert.deepStrictEqual([by('mage:s3').base, by('mage:s3').shop, by('mage:s3').grade], [0, 0, 2]);
  assert.ok(by('mage:s3').places.length && by('archer:a_rain').places.some(p => p.boss) && by('archer:a_rain').places.some(p => p.wk && p.one === 1400) && !by('archer:a_wind').places.some(p => p.wk));   /* a book of the field has a share of the week and its own chance, the others go by their grade */
  assert.strictEqual(by('knight:s3').places.length, 0);
  assert.strictEqual(skc.chance('bk_mage_s3', 0), 1 / 200000);   /* 희귀 = the table's old 1/200,000 */
  assert.strictEqual(skc.chance('bk_archer_a_rain', 1), 1 / 40);   /* 영웅 */ assert.strictEqual(skc.weekMul('bk_archer_a_wind'), GRADES[by('archer:a_wind').grade].week / 2); assert.strictEqual(skc.weekMul('bk_archer_a_rain'), 1);
  assert.strictEqual(skc.chance('hp1', 0), -1);
});

test('only an owner-made change is kept: checked, written to the record, there after a restart, and back to the first values', () => {
  const { db, skc, A } = boot();
  for (const bad of [['nope:x', { grade: 0 }], ['knight:k_taunt', { grade: 9 }], ['knight:k_taunt', { grade: 1.5 }], ['knight:k_taunt', { grade: 1, shop: 1, price: 0 }], ['knight:k_taunt', { grade: 1, shop: 1, price: 2e9 }], ['knight:k_taunt', null]]) assert.strictEqual(skc.set(bad[0], bad[1], 'o').err, 'bad_input');
  assert.strictEqual(skc.set('knight:s1', { grade: 0, base: 0 }, 'o').err, 'locked'); assert.strictEqual(skc.set('archer:n_wolf', { grade: 0 }, 'o').err, 'locked');
  assert.strictEqual(A.length, 0);
  assert.deepStrictEqual(skc.set('knight:k_taunt', { grade: 3, base: 0, shop: 1, price: 777000 }, 'owner1'), { ok: 1 });
  assert.strictEqual(A.length, 1); assert.deepStrictEqual([A[0][0], A[0][1], A[0][2]], ['owner1', 'skill.set', 'knight:k_taunt']); assert.strictEqual(A[0][3].price, 100000); assert.strictEqual(A[0][4].price, 777000);
  assert.strictEqual(E.IT.bk_knight_k_taunt.pr, 777000); assert.strictEqual(E.IT.bk_knight_k_taunt.sv, 10000);
  assert.deepStrictEqual(skc.pub(), { 'knight:k_taunt': [3, 'shop', 777000] });
  assert.strictEqual(skc.set('knight:k_taunt', { grade: 3, base: 0, shop: 1, price: 777000 }, 'owner1').same, 1); assert.strictEqual(A.length, 1);
  const again = boot(db).skc; assert.deepStrictEqual(again.pub(), { 'knight:k_taunt': [3, 'shop', 777000] }); assert.strictEqual(again.view().skills.find(s => s.key === 'knight:k_taunt').changed.by, 'owner1');
  assert.deepStrictEqual(again.reset('knight:k_taunt', 'owner1'), { ok: 1 }); assert.deepStrictEqual(again.pub(), {}); assert.strictEqual(E.IT.bk_knight_k_taunt.pr, 100000);
  assert.deepStrictEqual(boot(db).skc.pub(), {});
});

test('base: learnt at the level for nothing, its book neither sold nor dropped; shop: sold at the set price', () => {
  const { skc } = boot(), ops = new Ops({ skc, R: seeded(3) });
  const d = () => ({ ch: 'knight_m', lv: 20, gold: 5e6, bag: [], eq: {}, skl: {} });
  let a = d(); assert.ok(!ops.op_buy(a, { id: 'bk_knight_k_taunt', n: 1 }).err); assert.strictEqual(a.gold, 5e6 - 100000);
  assert.strictEqual(ops.op_buy(d(), { id: 'bk_knight_k_charge', n: 1 }).err, 'not_sold');
  skc.set('knight:k_taunt', { grade: 0, base: 1 }, 'o');
  assert.strictEqual(ops.op_buy(d(), { id: 'bk_knight_k_taunt', n: 1 }).err, 'not_sold');
  a = d(); assert.ok(E.baseLearn ? E.baseLearn(a).includes('k_taunt') : true);
  skc.set('knight:k_charge', { grade: 2, shop: 1, price: 2500000 }, 'o');
  a = d(); assert.ok(!ops.op_buy(a, { id: 'bk_knight_k_charge', n: 1, pr: E.IT.bk_knight_k_charge.pr }).err); assert.strictEqual(a.gold, 2500000);
  /* mage s3 drops from 안개 세이렌 (w44): as a base skill its book is gone from the table */
  skc.set('mage:s3', { grade: 0 }, 'o'); assert.ok(count(skc, 'x_bone_captain', 'bk_mage_s3', 60000) > 0);
  skc.set('mage:s3', { grade: 0, base: 1 }, 'o'); assert.strictEqual(count(skc, 'x_bone_captain', 'bk_mage_s3', 60000), 0);
  for (const k of ['knight:k_taunt', 'knight:k_charge', 'mage:s3']) skc.reset(k, 'o'); assert.deepStrictEqual(skc.pub(), {});
});

test('the grade sets how often a book comes: lower grades far more often, at monsters and at bosses', () => {
  const { skc } = boot(), n = 400000, got = [];
  for (const g of [0, 1, 2]) { skc.set('mage:s3', { grade: g }, 'o'); got.push(count(skc, 'x_bone_captain', 'bk_mage_s3', n, 5 + g)); }
  assert.ok(got[0] > got[1] && got[1] > got[2], got.join(' ')); assert.ok(Math.abs(got[0] - n / 20000) < 14, got.join(' '));
  skc.set('mage:s3', { grade: 4 }, 'o'); assert.strictEqual(skc.chance('bk_mage_s3', 0), 1 / 2000000);
  const boss = 'boss_heart', b = []; assert.ok(E.GD.BOSSDROP[boss].some(r => r[0] === 'bk_archer_a_rain'));
  for (const g of [0, 4]) { skc.set('archer:a_rain', { grade: g }, 'o'); b.push(count(skc, boss, 'bk_archer_a_rain', 3000, 9)); }
  assert.ok(Math.abs(b[0] - 750) < 80 && Math.abs(b[1] - 25) < 16, b.join(' '));
  skc.set('archer:a_wind', { grade: 0 }, 'o'); assert.strictEqual(skc.weekMul('bk_archer_a_wind'), 2); skc.set('archer:a_wind', { grade: 4 }, 'o'); assert.strictEqual(skc.weekMul('bk_archer_a_wind'), 0.1);
  for (const k of ['mage:s3', 'archer:a_rain', 'archer:a_wind']) skc.reset(k, 'o');
});

test('a shop book turned drop-only gets automatic places: the monsters and bosses of the grounds that fit its grade', () => {
  const { skc } = boot(); skc.set('knight:k_taunt', { grade: 0 }, 'o');   /* Lv20 */
  const P = skc.view().skills.find(s => s.key === 'knight:k_taunt').places; assert.ok(P.length > 3 && P.every(p => p.auto));
  for (const t in skc.auto) assert.ok(E.MT[t].boss ? E.MT[t].lv <= 10 : E.MT[t].lv >= 11 && E.MT[t].lv <= 24, t);   /* 일반 등급: the easy grounds */
  const t = Object.keys(skc.auto).find(k => !E.MT[k].boss), n = 300000, c = count(skc, t, 'bk_knight_k_taunt', n, 21);
  assert.ok(Math.abs(c - n / 20000) < 13, String(c));
  const out = Object.keys(E.MT).find(k => !E.MT[k].boss && E.MT[k].lv > 35 && E.GD.DROP[k]); assert.strictEqual(count(skc, out, 'bk_knight_k_taunt', 50000), 0);
  assert.strictEqual(skc.roll(t, () => 0.00004, 2), 'bk_knight_k_taunt'); assert.strictEqual(skc.roll(t, () => 0.00006, 1), null);   /* the control room's multiplier widens the roll */
  skc.reset('knight:k_taunt', 'o'); assert.strictEqual(Object.keys(skc.auto).length, 0);
});

test('the user\'s table is the first value: grades, shop prices, and every drop book at one monster and one boss', () => {
  const { skc } = boot(), V = skc.view(), by = k => V.skills.find(s => s.key === k), G = n => GRADES.findIndex(g => g.n === n);
  const want = { 'knight:s2': ['전설', 'drop'], 'knight:k_guard': ['영웅', 'drop'], 'knight:k_charge': ['전설', 'drop'], 'archer:s2': ['전설', 'drop'], 'archer:s3': ['영웅', 'drop'], 'archer:a_frost': ['영웅', 'drop'], 'archer:a_rain': ['영웅', 'drop'], 'archer:a_ice': ['영웅', 'drop'], 'archer:a_mark': ['일반', 'drop'],
    'archer:a_reaper': ['전설', 'drop'], 'archer:n_wild': ['전설', 'drop'], 'archer:n_wform': ['영웅', 'drop'], 'archer:n_bform': ['영웅', 'drop'], 'archer:n_eagle': [null, 'shop', 100000], 'archer:n_lion': ['전설', 'drop'], 'mage:m_chain': ['고급', 'drop'], 'mage:m_haste': ['전설', 'drop'], 'mage:m_shower': ['전설', 'shop', 10000000],
    'mage:m_tornado': [null, 'shop', 100000], 'mage:m_pillar': ['전설', 'drop'], 'mage:m_judge': ['전설', 'drop'], 'archer:n_storm': ['전설', 'drop'], 'archer:n_ward': ['전설', 'drop'], 'mage:m_meteor': ['전설', 'drop'] };
  for (const k in want) { const s = by(k), w = want[k]; assert.ok(s, k); if (w[0]) assert.strictEqual(s.grade, G(w[0]), k + ' grade'); assert.strictEqual(s.base ? 'base' : s.shop ? 'shop' : 'drop', w[1], k + ' source'); if (w[2]) assert.strictEqual(s.price, w[2], k + ' price'); }
  const perBoss = {}; for (const s of V.skills) { if (s.base || s.shop || s.lock) { assert.strictEqual(s.places.length, 0, s.key + ' is in no drop table'); continue; }
    if (s.key === 'archer:n_quake') { assert.deepStrictEqual(s.places, [], 'it waits for a place'); continue; }
    if (FAR[s.key]) { assert.deepStrictEqual(s.places.map(p => [p.n, p.boss, p.lb]), [[E.MT[FAR[s.key]].name, 0, 1]], s.key + ': from its one monster'); assert.strictEqual(s.far, 1); continue; }
    const lvOf = n => Math.min(...Object.values(E.MT).filter(T => T.name === n).map(T => T.lv)), b = s.places.filter(p => p.boss), m = s.places.filter(p => !p.boss);
    assert.ok(m.length >= 1, s.key + ' at a monster'); assert.strictEqual(b.length, 1, s.key + ' at one boss'); const bl = lvOf(b[0].n), ml = Math.max(...m.map(p => lvOf(p.n)));
    if (s.grade >= 4) { assert.ok(bl >= 63, s.key + ': a legend book at a high boss'); assert.ok(ml >= 62, s.key + ': a legend book at monsters of Lv62 and above'); } else if (s.grade === 3) assert.ok(bl >= 35, s.key + ': a hero book at 만티푸스 or above'); else assert.ok(bl <= 23, s.key + ': a lower book at a lower boss');
    perBoss[b[0].n] = (perBoss[b[0].n] || 0) + 1; }
  assert.strictEqual(Object.keys(perBoss).length, 9, 'spread over all nine bosses'); for (const n in perBoss) assert.ok(perBoss[n] >= 1 && perBoss[n] <= 5, n + ' ' + perBoss[n]);
});

test('a name that is no skill is refused, whatever it is - never a server error', () => {
  const { skc } = boot();
  for (const k of ['__proto__', 'constructor', 'toString', 'hasOwnProperty', 'knight:__proto__', '', null, undefined, 5, {}, ['knight:s2']]) { let r; assert.doesNotThrow(() => { r = skc.set(k, { grade: 1 }, 'o'); }, String(k)); assert.ok(r && r.err, 'refused: ' + String(k)); assert.doesNotThrow(() => { r = skc.reset(k, 'o'); }); assert.ok(r && r.err); }
  assert.deepStrictEqual(skc.pub(), {}); assert.strictEqual(skc.chance('__proto__', 0), -1); assert.strictEqual(skc.weekMul('constructor'), 1);
});

test('skills have no level: the given skills are had from the first day, and one made a given skill is had at the next login or save', () => {
  const fresh = E.fresh ? null : null; const d = { ch: 'knight_m', lv: 1, job: null, skl: { s1: 1 } }, s2 = E.GD.SKD.knight.find(s => s.id === 's2'), old = s2.src;
  assert.strictEqual(old, 'drop'); const got = E.baseLearn(d); assert.ok(!d.skl.s2, 'a drop skill is not given');
  for (const s of E.GD.SKD.knight) assert.strictEqual(!!d.skl[s.id], s.src === 'base', s.id + ' at level 1'); assert.ok(got.includes('s3') && got.includes('k_shove'));
  try { s2.src = 'base'; assert.ok(E.baseLearn(d).includes('s2')); assert.strictEqual(d.skl.s2, 1);
    const prev = { ch: 'knight_m', lv: 1, exp: 0, job: null, skl: { s1: 1 }, bag: [], eq: {}, _sv: {} }, next = JSON.parse(JSON.stringify(prev)); E.guard(prev, next, 0); assert.strictEqual(next.skl.s2, 1, 'the save gives it too'); }
  finally { s2.src = old; }
  // a book is read at any level: a level 1 knight who used up a book keeps the skill
  const prev = { ch: 'knight_m', lv: 1, exp: 0, job: null, skl: { s1: 1 }, bag: [{ id: 'bk_knight_k_will', n: 1 }], eq: {}, _sv: {} }, next = JSON.parse(JSON.stringify(prev)); next.bag = []; next.skl.k_will = 1;
  const fixed = E.guard(prev, next, 0); assert.strictEqual(next.skl.k_will, 1, 'no level is asked: ' + fixed.join(','));
});

test('a drop-only book with no place of its own drops by its grade: the higher the grade, the harder the ground', () => {
  const { skc } = boot(); assert.ok(!skc.set('knight:k_taunt', { grade: 0, base: 0, shop: 0, price: 0 }, 'o').err);
  let lo = Object.keys(skc.auto).filter(t => skc.auto[t].some(a => a[0] === 'bk_knight_k_taunt')); assert.ok(lo.length); for (const t of lo) assert.ok(E.MT[t].lv <= 24, t);
  assert.ok(!skc.set('knight:k_taunt', { grade: 4, base: 0, shop: 0, price: 0 }, 'o').err);
  const hi = Object.keys(skc.auto).filter(t => skc.auto[t].some(a => a[0] === 'bk_knight_k_taunt')); assert.ok(hi.length); for (const t of hi) assert.ok(E.MT[t].boss ? E.MT[t].lv >= 66 : E.MT[t].lv >= 62, t + ' is of the hardest grounds');
  skc.reset('knight:k_taunt', 'o');
});
