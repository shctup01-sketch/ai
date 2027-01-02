'use strict';
// Player against player, and 성향 (alignment). All of it is judged here: who may strike whom, what the blow takes, whose name turns
// purple or red, and what a fall costs. The client only says "I struck that player for so much" (ph) and draws what comes back.
//
//   who may fight      both Lv MIN_LV or above (the first levels neither strike nor are struck), both outside every town and
//                      safe ground (by the server's own map), not in one guild, both standing, not in one party. One target named per blow: nothing
//                      splashes onto a player nobody named.
//   성향               a number from -32767 (카오틱) to +32767 (라우풀), 0 at birth, kept with the character on the server.
//                      Hunting monsters raises it; killing a player who did nothing lowers it at once below zero.
//                      Who did nothing is counted between each two players (Fights): the one whose blow began a fight goes on being the one who began it,
//                      though the other strikes back; the one struck first may fight back and win without blame.
//   the three names    0 평범 (성향 0 or above) · 1 보라 (struck a player who had done nothing: PURPLE_S seconds, anyone may strike
//                      back without blame) · 2 카오틱 (성향 below zero: red, anyone may strike without blame).
//   a fall             by anyone's hand or a monster's, one thing from the bag or the body may fall to the ground for whoever picks it up:
//                      never what cannot change hands (everything the cash shop sells among it), test gear or the counters.
//                      카오틱 (below zero) always; at full 라우풀 (+32767) never; in between by a small chance that shrinks as 성향 rises
//                      (DROP_LAW at 0, down to nothing at the top). Everyone loses part of the level's EXP: 5 %, a 카오틱 10 %, at -32767 15 %. The first levels
//                      (below MIN_LV) drop nothing.
//
//   healing            a druid's heals on one who is fighting a player (gave or took such a blow within the last healT = 8 seconds) are worth PVP_HEAL of
//                      themselves (1: not cut). It goes by the one healed, not the healer; what a druid heals on itself and its summons, its own screen cuts
//                      by the same number (pv {k, s}), so both counts of the HP agree.
//
// The numbers are settings (config.js PVP_*): they are read once at start.
const E = require('./econ');
const { tradable } = require('./market');
const { IT, NEED, CNT, CSP } = E.GD;
const AL_MAX = 32767, int = v => Math.max(0, Math.floor(+v || 0));
const clampAl = v => Math.max(-AL_MAX, Math.min(AL_MAX, Math.round(+v || 0)));

function settings(cfg) { cfg = cfg || {}; const n = (k, d) => { const v = +cfg[k]; return Number.isFinite(v) ? v : d; };
  return { on: String(cfg.PVP == null ? '1' : cfg.PVP) !== '0', minLv: Math.max(1, n('PVP_MIN_LV', 16)), purple: Math.max(5, n('PVP_PURPLE_S', 60)), pkPen: Math.max(1, n('PVP_PK_PEN', 3000)),
    dmg: Math.max(0, Math.min(2, n('PVP_DMG', 1))), ac: Math.max(0, Math.min(1, n('PVP_AC', 0.5))), acMax: Math.max(0, Math.min(80, n('PVP_AC_MAX', 50))), range: 18, heal: Math.max(0, Math.min(1, n('PVP_HEAL', 1))), healT: 8, dropLaw: Math.max(0, Math.min(1, n('PVP_DROP_LAW', 0.01))), dropChaos: Math.max(0, Math.min(1, n('PVP_DROP_CHAOS', 1))),
    expLoss: Math.max(0, Math.min(0.5, n('PVP_EXP_LOSS', 0.05))), expChaos: Math.max(0, Math.min(0.5, n('PVP_EXP_LOSS_CHAOS', 0.1))), expFull: Math.max(0, Math.min(0.5, n('PVP_EXP_LOSS_FULL', 0.15))), hunt: Math.max(0, n('PVP_HUNT_GAIN', 1)) }; }

// the name others see: 2 카오틱, 1 보라, 0 평범
const status = (al, purT, now) => al < 0 ? 2 : purT > now ? 1 : 0;
// the colour of a name: -3 to 3 by the 성향 (below zero 카오틱, 5000 and above 라우풀), 4 while it is purple, whatever the 성향. Only a look: who may be struck goes by status
const LAW = [[AL_MAX, 3], [14000, 2], [5000, 1], [0, 0], [-9999, -1], [-21999, -2]];
const step = (al, purT, now) => { if (purT > now) return 4; for (const [v, n] of LAW) if (al >= v) return n; return -3; };
// what a kill does to the killer's 성향: only a victim who was neither 카오틱 nor 보라 costs anything
const afterKill = (al, victimStatus, S) => victimStatus ? clampAl(al) : clampAl(Math.min(al, 0) - S.pkPen);
// hunting: a monster's level (a boss: ten times) toward 라우풀
const afterHunt = (al, T, S, part) => clampAl((+al || 0) + Math.max(1, Math.round((T.lv || 1) * (T.boss ? 10 : 1) * S.hunt * (part || 1))));   /* part: one's part of a kill shared by a party */
// the chance that one who falls drops something: 카오틱 dropChaos (always), full 라우풀 never, between them dropLaw at 0 shrinking in a straight line to 0 at the top
const dropChance = (al, S) => al < 0 ? S.dropChaos : al >= AL_MAX ? 0 : S.dropLaw * (1 - al / AL_MAX);
// armour between two people: a weapon's blow on one whose AC is below zero goes past once in a hundred for every two points of it, never more than half the time. Magic asks nothing of armour
const acMiss = (ac, S) => Math.min(S.acMax, Math.max(0, -(+ac || 0)) * S.ac);
// does the blow land, and for how much: the defender's dodge (EV, a percent), against a weapon (arm) the armour too, and the damage reduction as the server holds them
function blow(v, def, S, R, arm) { def = def || {}; if (R() * 100 < Math.min(60, def.ev || 0)) return 0; if (arm && def.ac < 0 && R() * 100 < acMiss(def.ac, S)) return 0; return Math.max(1, Math.round(v * S.dmg) - (def.dr || 0)); }

// who began a fight between two players, kept by character (leaving the world and coming back changes nothing). strike: a strikes b (open: b is 카오틱 or 보라 just now) - returns whether a may do so without blame.
//  by struck first. The other may strike back until W seconds after by's last blow (t): only by's own blows hold that open, so following one who has long stopped, a tap a minute, is a new fight of one's own.
//  by itself is to blame, whatever the other does, unless b was open at the first blow (open): then it may go on until W seconds after b was last open or last struck back (s).
//  end: a fight is over when one of the two falls to the other, and then for good - who strikes after that begins anew. A fall the client tells of, or one to a monster or to somebody else, ends nothing: it could be a lie, or a friend's help, in the middle of a fight
class Fights { constructor(W) { this.W = W; this.M = new Map(); this.lim = 256; }
  strike(a, b, open, now) { const k = a < b ? a + '|' + b : b + '|' + a, f = this.M.get(k), W = this.W;
    if (f && f.by !== a) { if (now - f.t <= W) { f.s = now; return true; } }
    else if (f && f.open) { if (open) f.s = now; if (now - f.s <= W) { f.t = now; return true; } }
    else if (f && now - f.t <= W) { f.t = now; return open; }
    if (!f && this.M.size >= this.lim) { for (const [i, o] of this.M) if (now - Math.max(o.t, o.s) > W) this.M.delete(i); this.lim = Math.max(256, this.M.size * 2); }
    this.M.set(k, { a, b, by: a, open, t: now, s: now }); return open; }
  //  Only one thing more ends with a fall to a player: the leave others had to strike the fallen (q) because the name was purple (open) - whoever gets up again is to be left alone
  end(k, q) { this.M.delete(k < q ? k + '|' + q : q + '|' + k); for (const [i, f] of this.M) if (f.open && f.by !== q && (f.a === q || f.b === q)) this.M.delete(i); } }

// what may fall: gear and goods that can change hands. Never cash-shop things, test gear (the mark tw on the piece; an item's own tw is only the town that sells it), or the counters (potions on the belt, scrolls)
const CASH = new Set(Object.values(CSP || {}).flatMap(p => (p.got || []).map(g => g[0])));
const mayFall = b => !!b && !!IT[b.id] && tradable(b.id) && !CASH.has(b.id) && !b.tw && !CNT[b.id] && b.id !== 'bl_test';
// what someone throws away may lie on the ground for others under the same rule, and the counters too (potions on the belt, scrolls). What may not is gone
const mayLie = b => !!b && !!IT[b.id] && tradable(b.id) && !CASH.has(b.id) && !b.tw && b.id !== 'bl_test';
const expShare = (al, S) => al <= -AL_MAX ? S.expFull : al < 0 ? S.expChaos : S.expLoss;
// a fall, written into the saved character d. Returns { exp, drop: {id, n, e} | null }
function fall(d, S, R) { const sv = d._sv = d._sv || {}, al = +sv.al || 0, out = { exp: 0, drop: null }; if (int(d.lv) < S.minLv) return out;
  /* EXP: a share of what the level needs - 0 and above expLoss, 카오틱 expChaos, at the very bottom (-32767) expFull; never below the level's own start, so no level is lost */
  const lose = Math.min(+d.exp || 0, Math.floor((NEED[int(d.lv)] || 0) * expShare(al, S))); if (lose > 0) { d.exp = (+d.exp || 0) - lose; out.exp = lose; }
  if (R() < dropChance(al, S)) { const L = []; (Array.isArray(d.bag) ? d.bag : []).forEach((b, i) => { if (mayFall(b)) L.push(['bag', i]); }); for (const s in d.eq && typeof d.eq === 'object' ? d.eq : {}) if (mayFall(d.eq[s])) L.push(['eq', s]);
    if (L.length) { const [w, k] = L[Math.floor(R() * L.length) % L.length], b = w === 'bag' ? d.bag[k] : d.eq[k], st = IT[b.id].st, n = st ? Math.max(1, Math.min(int(b.n) || 1, 100)) : 1;
      if (w === 'eq') delete d.eq[k]; else if (st && (int(b.n) || 1) > n) b.n = int(b.n) - n; else d.bag.splice(k, 1);
      const e = st ? null : {}; if (e) for (const f of Object.keys(b)) if (f !== 'id' && f !== 'n' && f !== 'u' && f !== 'tw' && f !== 'by') e[f] = b[f];
      out.drop = { id: b.id, n, e }; } }
  if (out.exp || out.drop) sv.gs = (sv.gs || 0) + 1; return out; }

module.exports = { Fights, settings, status, step, afterKill, afterHunt, dropChance, expShare, acMiss, blow, fall, mayFall, mayLie, clampAl, AL_MAX };
