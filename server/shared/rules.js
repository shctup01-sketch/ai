/* Draen game rules: every gameplay tunable and shared formula, in one file.
 *
 * Loads in both places without a build step:
 *   Node (CommonJS):  const R = require('./shared/rules.js');
 *   Browser:          <script src="rules.js"></script>  ->  window.DRAEN_RULES
 * Keep it plain ES2017, no imports, no Node APIs. Bump `version` whenever a number changes so
 * the client can tell (welcome.rv) that it is running against different rules.
 *
 * Values are ported from rpg/index.html (CLS, EQ, stats, dice, pcHitChance, mobHitChance,
 * mobAttack, need) plus the design-doc numbers (mob table, elites, potions, shop).
 */
(function (root, make) {
  const R = make();
  if (typeof module === 'object' && module.exports) module.exports = R;
  root.DRAEN_RULES = R;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const R = { version: 4 };

  // ---------- movement ----------
  R.move = {
    speed: 3.5,        // m/s, client WSPD
    radius: 0.3,       // player body radius for collision (client P.r)
    tolerance: 1.15,   // accepted speed factor over the allowed speed (latency jitter)
    slack: 0.3,        // metres granted on top of the budget for every move message
    budgetCap: 1.0,    // seconds of movement that may be banked while standing still / lagging
  };
  R.regen = { hp: 5, mp: 5, hurtBlock: 4 };      // per second; HP regen pauses for hurtBlock s after a hit

  // ---------- characters ----------
  R.chars = { knight_m: 'knight', knight_f: 'knight', archer_m: 'archer', archer_f: 'archer', druid_m: 'archer', druid_f: 'archer', mage_m: 'mage', mage_f: 'mage' };
  R.start = { lv: 45, exp: 0, gold: 1000, inv: { pot: 25 }, en: { wpn: 7, helm: 5, armor: 5, shield: 5, cloak: 5, gloves: 5, boots: 5 } };

  // weapon dice: [count, sides, bonus] vs small / large targets; armour: ac (lower total is better), dr = damage reduction
  R.classes = {
    knight: { name: '기사', main: 'str', range: 0, shot: null,
      st: { str: 18, dex: 12, con: 18, int: 9, wis: 11, cha: 10 },
      hp: { base: 150, perLv: [[18, 15], [15, 13], [0, 11]] },   // [min con, hp per level]
      mp: { base: 230, perLv: 2 },
      eq: { wpn: { name: '한손검', small: [1, 12, 0], large: [1, 12, 3], hit: 2 }, helm: { name: '강철 투구', ac: 2 }, armor: { name: '기사의 판금 갑옷', ac: 7, dr: 2 }, shield: { name: '나무 원형 방패', ac: 2 }, cloak: { name: '여행자의 망토', ac: 1 }, gloves: { name: '강철 건틀릿', ac: 1 }, boots: { name: '강철 장화', ac: 2 } },
      sk: { s1: { name: '강타', mp: 30, cd: 5 }, s2: { name: '회전 베기', mp: 60, cd: 9 }, s3: { name: '전투의 함성', mp: 40, cd: 20 } } },
    archer: { name: '레인저', main: 'dex', range: 12, shot: 'arrow',
      st: { str: 11, dex: 18, con: 14, int: 10, wis: 11, cha: 10 },
      hp: { base: 150, perLv: [[0, 10]] },
      mp: { base: 200, perLv: 3 },
      eq: { wpn: { name: '사냥꾼의 활', small: [1, 10, 1], large: [1, 10, 1], hit: 5 }, helm: { name: '가죽 두건', ac: 1 }, armor: { name: '레인저 가죽 갑옷', ac: 5, dr: 1 }, cloak: { name: '숲의 망토', ac: 1 }, gloves: { name: '궁수 장갑', ac: 1 }, boots: { name: '가죽 장화', ac: 1 } },
      sk: { s1: { name: '조준 사격', mp: 20, cd: 4 }, s2: { name: '연사', mp: 40, cd: 8 }, s3: { name: '매의 눈', mp: 30, cd: 20 } } },
    mage: { name: '마법사', main: 'int', range: 7, shot: 'fire',
      st: { str: 8, dex: 10, con: 12, int: 18, wis: 16, cha: 10 },
      hp: { base: 120, perLv: [[0, 7]] },
      mp: { base: 250, perLv: 8 },
      eq: { wpn: { name: '수정 지팡이', small: [1, 8, 2], large: [1, 8, 2], hit: 3 }, helm: { name: '마법사 두건', ac: 1 }, armor: { name: '마법사 로브', ac: 3 }, cloak: { name: '마력의 망토', ac: 1 }, gloves: { name: '천 장갑', ac: 0 }, boots: { name: '천 신발', ac: 1 } },
      sk: { s1: { name: '화염구', mp: 2, cd: 3 }, s2: { name: '화염 폭풍', mp: 50, cd: 8 }, s3: { name: '마력 집중', mp: 30, cd: 20 } } },
  };

  // ---------- combat ----------
  R.combat = {
    crit: 0.05, critMult: 1.5,             // crit = max dice, then x1.5
    chanceMin: 0.05, chanceMax: 0.95,
    atkInterval: 1.3,                      // s between basic attacks at +0% attack speed (client P.cool)
    skillLock: 1.25,                       // s of swing lock after a skill (client P.cool)
    meleeHitDelay: 0.38,                   // s from swing start to the hit frame (scaled by attack speed)
    meleeReach: 2.6,                       // hit check distance + target radius (client: 2.6 + T.r)
    reachTolerance: 0.6,                   // extra metres accepted for latency
    shotSpeed: { arrow: 34, fire: 11 },    // m/s projectile travel
    s1: { bonus: [2, 12, 10] },            // + dice(2,12)+10, never misses
    s2: { bonus: [1, 10, 0], whirlR: 2.7, whirlHits: [0.2, 0.5], multiR: 4, multiExtra: 2, multiGap: 0.08, aoeR: 2.6 },
    s3: { dur: 10, hit: 5, dmg: 5 },       // war cry / hawk eye / focus: +5 hit, +5 damage
  };

  // ---------- monsters ----------
  // dmg: [dice count, sides, flat]; gold: number = base (x0.7..1.3) or [min,max) range; pot = drop chance of 하급 체력 물약
  R.mobs = {
    young:  { name: '어린 늑대',   mv: [2.9, 1.0], lv: 3,  hp: 37,   ac: 10, hitB: 1,  dmg: [1, 4, 2],  sc: 0.8, aggro: 0,   exp: 16,   gold: 7,            pot: 0.08, re: 7 },
    grey:   { name: '회색 늑대',   mv: [3.1, 0.9], lv: 12, hp: 61,   ac: 8,  hitB: 5,  dmg: [1, 6, 6],  sc: 1,   aggro: 3.0, exp: 79,   gold: 21,           pot: 0.15, re: 8 },
    hungry: { name: '굶주린 늑대', mv: [3.3, 0.85], lv: 35, hp: 197,  ac: 5,  hitB: 14, dmg: [2, 8, 15], sc: 1,   aggro: 3.2, exp: 530,  gold: 87,           pot: 0.3,  re: 9, elite: 1 },
    // zone rosters (client MT mirrors these; spr/tint/dsc are client-only). mv: [chase, wander] m/s per kind, home = 0.75 x chase
    rat:    { name: '들쥐',          mv: [2.5, 1.2], lv: 1,  hp: 24,  ac: 10, hitB: 0,  dmg: [1, 3, 1],  sc: 0.7, aggro: 0,   exp: 8,   gold: 4,  pot: 0.05, re: 6 },
    hare:   { name: '초원 토끼',     mv: [3.4, 1.4], lv: 2,  hp: 34,  ac: 10, hitB: 1,  dmg: [1, 3, 2],  sc: 0.6, aggro: 0,   exp: 12,  gold: 5,  pot: 0.06, re: 7 },
    snake:  { name: '풀숲 뱀',       mv: [1.7, 0.5], lv: 4,  hp: 32,  ac: 9,  hitB: 2,  dmg: [1, 4, 4],  sc: 0.7, aggro: 2.5, exp: 20,  gold: 8,  pot: 0.08, re: 7 },
    stray:  { name: '떠돌이 들개',   mv: [2.9, 1.0], lv: 5,  hp: 60,  ac: 8,  hitB: 3,  dmg: [1, 6, 3],  sc: 0.9, aggro: 3.0, exp: 40,  gold: 15, pot: 0.15, re: 9, elite: 1 },
    boar:   { name: '숲 멧돼지',     mv: [2.8, 0.7], lv: 11, hp: 87,  ac: 5,  hitB: 4,  dmg: [1, 6, 5],  sc: 1,   aggro: 2.5, exp: 70,  gold: 19, pot: 0.15, re: 8 },
    treant: { name: '나무 정령',     mv: [1.4, 0.35], lv: 13, hp: 110, ac: 4,  hitB: 5,  dmg: [2, 6, 5],  sc: 1.4, aggro: 2.5, exp: 110, gold: 26, pot: 0.2,  re: 10 },
    spider: { name: '숲 거미',       mv: [2.5, 0.8], lv: 14, hp: 54,  ac: 8,  hitB: 6,  dmg: [1, 6, 8],  sc: 0.9, aggro: 3.2, exp: 95,  gold: 24, pot: 0.15, re: 8 },
    wscout: { name: '늑대인간 정찰병', mv: [3.2, 1.0], lv: 15, hp: 118, ac: 5, hitB: 7, dmg: [2, 6, 7],  sc: 1.3, aggro: 3.5, exp: 180, gold: 45, pot: 0.3,  re: 12, elite: 1 },
    hdog:   { name: '굶주린 들개',   mv: [3.1, 1.0], lv: 31, hp: 144, ac: 6,  hitB: 12, dmg: [2, 6, 14], sc: 1,   aggro: 3.4, exp: 420, gold: 75, pot: 0.25, re: 9 },
    fboar:  { name: '들판 멧돼지',   mv: [2.9, 0.7], lv: 32, hp: 278, ac: 3,  hitB: 12, dmg: [2, 6, 12], sc: 1.1, aggro: 3.0, exp: 470, gold: 80, pot: 0.25, re: 9 },
    bear:   { name: '굶주린 곰',     mv: [2.6, 0.6], lv: 33, hp: 285, ac: 2,  hitB: 13, dmg: [2, 8, 14], sc: 1.4, aggro: 3.0, exp: 520, gold: 90, pot: 0.3,  re: 11 },
    raider: { name: '들판 약탈자',   mv: [2.7, 0.9], lv: 34, hp: 193, ac: 5,  hitB: 13, dmg: [2, 8, 13], sc: 1,   aggro: 3.4, exp: 500, gold: 95, pot: 0.3,  re: 9 },
    // 해안 모래밭 (Lv1~5, 비선공): the crab is armoured and slow, the gull frail and quick, the sea turtle a slow heavy shell
    crab:   { name: '모래 게',       mv: [1.7, 0.6], lv: 1,  hp: 30,  ac: 7,  hitB: 0,  dmg: [1, 3, 1],  sc: 0.7, aggro: 0,   exp: 9,   gold: 4,  pot: 0.05, re: 6 },
    gull:   { name: '갈매기',        mv: [3.6, 1.6], lv: 3,  hp: 22,  ac: 10, hitB: 2,  dmg: [1, 4, 2],  sc: 0.7, aggro: 0,   exp: 14,  gold: 6,  pot: 0.06, re: 7 },
    turtle: { name: '성난 바다거북', mv: [1.2, 0.35], lv: 5, hp: 88,  ac: 4,  hitB: 2,  dmg: [1, 6, 3],  sc: 1.3, aggro: 0,   exp: 44,  gold: 16, pot: 0.12, re: 10 },
    // 언덕 목초지 (Lv1~5, 비선공): sheep graze in flocks and bolt, the fox is quick and frail, the old ram a slow hard head
    sheep:  { name: '들양',          mv: [2.4, 0.7], lv: 1,  hp: 28,  ac: 10, hitB: 0,  dmg: [1, 3, 1],  sc: 0.9, aggro: 0,   exp: 8,   gold: 4,  pot: 0.05, re: 6 },
    fox:    { name: '들여우',        mv: [3.5, 1.2], lv: 3,  hp: 26,  ac: 9,  hitB: 2,  dmg: [1, 4, 2],  sc: 0.8, aggro: 0,   exp: 15,  gold: 6,  pot: 0.06, re: 7 },
    ram:    { name: '늙은 숫양',     mv: [2.6, 0.6], lv: 5,  hp: 82,  ac: 5,  hitB: 2,  dmg: [1, 6, 3],  sc: 1.1, aggro: 0,   exp: 42,  gold: 15, pot: 0.12, re: 10 },
    // 풍차 들판 (Lv5~10): the scarecrow golem is slow and tough, the crow quick and frail, the grain-thief goblin attacks first
    golem:  { name: '허수아비 골렘',   mv: [1.5, 0.45], lv: 5, hp: 84, ac: 4,  hitB: 2,  dmg: [1, 6, 3],  sc: 1.1, aggro: 0,   exp: 44,  gold: 16, pot: 0.12, re: 10 },
    crow:   { name: '들판 까마귀',     mv: [3.9, 1.7], lv: 8,  hp: 58,  ac: 8,  hitB: 3,  dmg: [1, 4, 6],  sc: 0.7, aggro: 0,   exp: 68,  gold: 15, pot: 0.1,  re: 8 },
    gob:    { name: '곡식 도둑 고블린', mv: [3.0, 1.0], lv: 10, hp: 82, ac: 8, hitB: 4,  dmg: [1, 6, 4],  sc: 0.9, aggro: 3.0, exp: 90,  gold: 22, pot: 0.15, re: 9 },
    boss:   { name: '잿빛 송곳니', mv: [3.4, 0.8], lv: 25, hp: 1200, ac: -6, hitB: 10, dmg: [3, 8, 8],  sc: 1.4, aggro: 4.2, exp: 1500, gold: [1500, 2600], pot: 1,    re: 60, boss: 1,
      drops: { scrA: 1, scrW: 1 } },   // 확정: 방어구 · 무기 강화 주문서 한 장씩. 잡으면 다음 출몰 시각(하루 두 번)까지 나오지 않는다 (re는 쓰지 않음)
  };
  // which kind stands on the n-th point of each map spawn list (client SPAWN_MIX is the same table)
  R.spawnMix = { mill: ['golem', 'golem', 'crow', 'golem', 'crow', 'golem', 'crow', 'crow', 'golem', 'crow', 'gob', 'gob', 'gob', 'gob', 'gob', 'gob'], hills: ['sheep', 'sheep', 'sheep', 'fox', 'ram', 'sheep', 'sheep', 'sheep', 'fox', 'sheep', 'sheep', 'ram', 'fox', 'sheep'], coast: ['crab', 'gull', 'crab', 'turtle', 'gull', 'crab', 'crab', 'gull', 'turtle', 'crab', 'gull', 'crab', 'turtle', 'gull'], young: ['young', 'rat', 'young', 'hare', 'young', 'snake', 'rat', 'young', 'stray'], grey: ['grey', 'boar', 'spider', 'grey', 'treant', 'boar', 'grey', 'wscout'], wolves: ['hungry', 'hdog', 'fboar', 'hungry', 'raider', 'bear', 'hungry', 'raider'] };
  R.goldVar = [0.7, 1.3];
  // random elites: only types without a fixed elite flag and not bosses
  R.elite = { chance: 0.05, hp: 1.4, dmg: 1.15, exp: 1.5, gold: 1.5, prefix: '정예 ' };
  R.mobAI = {
    radius: 0.38,                  // x sc
    giveUp: 24,                    // m between a monster and its target before it gives up the chase (there is no leash to its home)
    speedChase: 3.0, speedChaseBoss: 3.3, speedHome: 2.2, speedWander: 0.9,
    atkStart: 0.9,                 // + mob r + player r: starts a bite
    atkHit: 1.5,                   // + mob r + player r: bite lands if still in range at the hit frame
    atkWindup: 0.34, atkAnim: 0.68, atkCool: [1.7, 0.5],   // cool = 1.7 + rand*0.5
    hitStagger: 0.44,              // 'hit' animation: no movement
    wanderR: [1, 3], idleWait: [2, 4],
    homeArrive: 0.5,
    sleepR: 40,                    // mobs with no player this close skip AI entirely
  };
  R.scare = { name: '허수아비', lv: 1, hp: 400, ac: 10, r: 0.34, size: 'large' };

  // ---------- items ----------
  // cdGroup: potions in the same group share one cooldown
  R.items = {
    pot:     { name: '하급 체력 물약', kind: 'heal', heal: [45, 60], cdGroup: 'hp', cd: 1.5 },
    courage: { name: '용기의 물약',   kind: 'buff', cls: 'knight', dur: 600, atkSpd: 0.30, move: 0.30, dropOnly: 1 },
    hunter:  { name: '사냥꾼의 물약', kind: 'buff', cls: 'archer', dur: 600, atkSpd: 0.20, move: 0.20, dropOnly: 1 },
    wisdom:  { name: '지혜의 물약',   kind: 'buff', cls: 'mage',   dur: 600, mpRegen: 3, spell: 2, dropOnly: 1 },
    haste:   { name: '신속 물약',     kind: 'buff', cls: null,     dur: 300, atkSpd: 0.20, move: 0.20 },
    scrA:    { name: '방어구 강화 주문서', kind: 'misc' },
    scrW:    { name: '무기 강화 주문서',   kind: 'misc' },
  };
  R.buffPots = ['courage', 'hunter', 'wisdom'];
  R.shop = { range: 4, items: { pot: 30, haste: 200 }, maxQty: 100 };   // prices in 루엔; range = metres from the merchant
  R.currency = '루엔';

  // ---------- map regions (client ZONES): safe areas make mobs give up and never aggro ----------
  // Tested in "design" coordinates: T2(x,z) = rotate world by -yaw and divide by ws (from town.json)
  R.regions = [
    { n: '하르벤 마을', safe: 1, box: [-50.5, 50.5, -44.5, 44.5] },
    { n: '하르벤 훈련장', safe: 1, box: [-30, -6, 50.5, 66.5] },
    { n: '사냥꾼 야영지', safe: 1, box: [4, 24, 53, 69] },
  ];

  // ---------- networking / social ----------
  R.aoi = { radius: 24, hysteresis: 4 };                // see entities within radius; forget beyond radius + hysteresis
  R.chat = { maxLen: 80, localR: 30, burst: 4, perSec: 0.5 };
  R.name = { min: 1, max: 12, re: '^[0-9A-Za-z가-힣_]+$' };

  // ---------- formulas (shared by server and client) ----------
  // exp to next level: the game's own table (as rpg/index.html need() and gamedata NEED), about a year of ten-hour days of auto hunting to Lv50
  R.LV_CAP = 50;   // first release: levels stop here; exp past it is kept for when the cap is raised
  R.need1y = [0, 100, 300, 320, 600, 1800, 2000, 2400, 2900, 3000, 3400, 4500, 5800, 20900, 30000, 42700, 60100, 83900, 116200, 159900, 218500, 296700, 400400, 537200, 716600, 950800, 1254800, 1647500, 2152400, 2798300, 3620800, 4663200, 5978300, 7629900, 9694900, 12265300, 15450700, 19381300, 24210400, 30118100, 37314600, 46044100, 56588700, 69272700, 84466500, 102591300, 124123300, 149597600, 179611900, 214830100, 238072200, 263694300, 291930700, 323038200, 357298200, 395018900, 436537600, 482224100, 532482800, 587756700, 648530600, 715334900, 788750300, 869411900, 958014400, 1055317700, 1162153100, 1279429200, 1408139800, 1549371300, 1704311200, 1874257400, 2060628400, 2264974300, 2488988700, 2734521900, 3003595400, 3298416800, 3621397700, 3975171500, 4362613600, 4786864000, 5251350400, 5759814800, 6316342100, 6925390400, 7591825500, 8320956900, 9118578700, 9991012400, 10945154900, 11988530300, 13129345900, 14376553700, 15739917300, 17230084800, 18858667800, 20638327500, 22582869300, 24707344300, 27028161000];
  R.need = lv => R.need1y[lv] || R.need1y[R.need1y.length - 1];
  R.statBonus = v => Math.max(0, Math.floor((v - 8) / 3));
  R.chance = v => Math.max(R.combat.chanceMin, Math.min(R.combat.chanceMax, v));
  R.dice = (n, sd, rnd) => { rnd = rnd || Math.random; let t = 0; for (let i = 0; i < n; i++) t += 1 + Math.floor(rnd() * sd); return t; };

  // bare hands when the weapon is unequipped (the design doc leaves this open; 1d2, no hit bonus)
  R.fist = { name: '맨손', small: [1, 2, 0], large: [1, 2, 0], hit: 0 };
  // equipment actually worn: the class's gear minus the slots in p.off (unequipped)
  R.worn = (cls, off) => { const eq = R.classes[cls].eq, o = {}; for (const k in eq) if (!off || off.indexOf(k) < 0) o[k] = eq[k]; return o; };
  // derived stats for a profile {cls, lv, st, en, off}; ws/wl = weapon dice vs small/large
  R.stats = p => {
    const C = R.classes[p.cls], st = p.st, en = p.en, sb = R.statBonus(st[C.main]), eq = R.worn(p.cls, p.off), W = eq.wpn || R.fist;
    let ac = 10, dr = 0;
    for (const k in eq) if (eq[k].ac != null) { ac -= eq[k].ac + (en[k] || 0); dr += eq[k].dr || 0; }
    ac -= Math.floor(p.lv / (st.dex >= 15 ? 6 : st.dex >= 12 ? 7 : 8));
    let per = 0; for (const [minCon, v] of C.hp.perLv) if (st.con >= minCon) { per = v; break; }
    return { maxHp: C.hp.base + p.lv * per, maxMp: C.mp.base + p.lv * C.mp.perLv, hit: p.lv + sb + W.hit + (eq.wpn ? en.wpn || 0 : 0), dmg: sb + (eq.wpn ? en.wpn || 0 : 0), ac, dr, ws: W.small, wl: W.large };
  };
  R.pcHitChance = (hit, mob) => R.chance(0.55 + (hit - mob.lv) * 0.01 + mob.ac * 0.02);
  R.mobHitChance = (mob, plv, pac) => R.chance(0.55 + (mob.lv + (mob.hitB || 0) - plv) * 0.01 + pac * 0.008);
  // exp scaling by level difference (player lv - mob lv)
  R.expMult = (plv, mlv) => {
    const d = plv - mlv;
    if (d >= 5) return Math.max(0.1, 1 - 0.1 * (d - 4));
    if (d < 0) return Math.min(1.25, 1 + 0.05 * -d);
    return 1;
  };
  // buff totals: attack speed bonuses add (no cap); move takes the largest single bonus
  R.buffTotals = (bf, cls) => {
    let atkSpd = 0, move = 0, mpRegen = 0, spell = 0;
    for (const id in bf) {
      if (!(bf[id] > 0)) continue; const it = R.items[id]; if (!it || (it.cls && it.cls !== cls)) continue;
      atkSpd += it.atkSpd || 0; move = Math.max(move, it.move || 0); mpRegen += it.mpRegen || 0; spell += it.spell || 0;
    }
    return { atkSpd, move, mpRegen, spell };
  };
  R.inSafe = (x, z, yaw, ws) => {
    const c = Math.cos(yaw), s = Math.sin(yaw), X = (x * c + z * s) / ws, Z = (-x * s + z * c) / ws;
    for (const g of R.regions) if (g.safe && X > g.box[0] && X < g.box[1] && Z > g.box[2] && Z < g.box[3]) return true;
    return false;
  };

  return R;
});
