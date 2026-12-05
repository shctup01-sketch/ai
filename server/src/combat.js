'use strict';
// Combat math ported from rpg/index.html (dmgRoll, hurtMob's hit roll, mobAttack), with the
// random source injectable so tests can pin it. Pure functions: no zone state.
const R = require('../shared/rules');

// Player hitting a mob/scarecrow. p: {cls, stats, cryT, spell}; target: {size, lv, ac}; sk: '' | 's1' | 's2'
// Returns damage (0 = miss) and crit flag in `out` to avoid allocating.
function playerHit(p, target, sk, rnd, out) {
  const C = R.classes[p.cls], cry = p.cryT > 0 ? R.combat.s3 : null;
  if (!sk && rnd() > R.pcHitChance(p.stats.hit + (cry ? cry.hit : 0), target)) { out.v = 0; out.crit = false; return out; }
  const d = target.size === 'large' ? C.eq.wpn.large : C.eq.wpn.small, crit = rnd() < R.combat.crit;
  let v = (crit ? d[0] * d[1] : R.dice(d[0], d[1], rnd)) + d[2] + p.stats.dmg + (cry ? cry.dmg : 0) + (p.spell || 0);
  const b = sk === 's1' ? R.combat.s1.bonus : sk === 's2' ? R.combat.s2.bonus : null;
  if (b) v += R.dice(b[0], b[1], rnd) + b[2];
  out.v = crit ? Math.round(v * R.combat.critMult) : v; out.crit = crit;
  return out;
}

// Mob biting a player. m: {lv, hitB, dmg:[n,sides,flat]}; p: {lv, stats:{ac, dr}}. Returns 0 for a miss.
function mobHit(m, p, rnd) {
  if (rnd() > R.mobHitChance(m, p.lv, p.stats.ac)) return 0;
  let v = R.dice(m.dmg[0], m.dmg[1], rnd) + m.dmg[2];
  if (p.stats.ac < 0) v -= Math.floor(rnd() * (Math.floor(-p.stats.ac / 4) + 1));
  return Math.max(1, v - p.stats.dr);
}

// Gold for a kill: fixed base x (0.7..1.3) or [min, max) range like the client; elites x1.5.
function goldRoll(T, elite, rnd) {
  const g = Array.isArray(T.gold) ? T.gold[0] + Math.floor(rnd() * (T.gold[1] - T.gold[0])) : T.gold * (R.goldVar[0] + rnd() * (R.goldVar[1] - R.goldVar[0]));
  return Math.round(g * (elite ? R.elite.gold : 1));
}

module.exports = { playerHit, mobHit, goldRoll };
