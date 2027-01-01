'use strict';
/* 속성: one small table for the page and the server (server/src/econ.js), so that both count alike.
   A monster has elt (0 무, 1 불, 2 물, 3 바람, 4 땅) and sil (1: weak to silver); a weapon has sil (1: of silver); a piece of gear has ef ew ea ee, 속성 방어 against 불 물 바람 땅.
   big (1: a big body): a weapon may strike the big harder or softer than the small (ws, wl).
   물 beats 불, 불 beats 땅, 땅 beats 바람, 바람 beats 물. What the element and the silver give is added together, never multiplied. */
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.ELEM = make(); })(typeof self !== 'undefined' ? self : this, () => {
  /* the four numbers, in per cent: magic of the winning element, magic of the losing one, silver on what is weak to it, one step of 속성 방어. 0: that part is off. The owner may change them (server/src/ownmob.js OwnElem) */
  const N0 = { up: 30, down: 30, sil: 30, def: 20 }, N = Object.assign({}, N0), TOP = 2;   /* TOP: no more than two steps count, however much is worn */
  const NAME = ['무', '불', '물', '바람', '땅'], KEY = { fire: 1, water: 2, air: 3, earth: 4 }, DEF = ['', 'ef', 'ew', 'ea', 'ee'], BEATS = [0, 4, 1, 2, 3];
  const no = e => typeof e === 'string' ? KEY[e] || 0 : e | 0;
  const rel = (a, d) => { a = no(a); d = no(d); return a && d ? BEATS[a] === d ? 1 : BEATS[d] === a ? -1 : 0 : 0; };   /* 1: a wins over d, -1: it loses */
  /* what a blow on a monster of kind T is multiplied by. el: the element of the magic (0: a weapon's blow), silver: struck with a silver weapon, or cast with one in the hand. No kind (a person, a summons, the scarecrow): 1 */
  const mul = (T, el, silver) => { if (!T) return 1; const r = rel(el, T.elt); return 1 + ((r > 0 ? N.up : r < 0 ? -N.down : 0) + (silver && T.sil ? N.sil : 0)) / 100; };
  /* the most a blow on a monster of kind T can be multiplied by: magic: from one whose spells have an element */
  const most = (T, magic, silver) => T ? 1 + ((magic && T.elt ? Math.max(0, N.up) : 0) + (silver && T.sil ? N.sil : 0)) / 100 : 1;
  /* what magic of an element is multiplied by for one who wears these steps ([0, 불, 물, 바람, 땅]) */
  const cut = (el, w) => { el = no(el); return el && w ? 1 - Math.min(TOP, Math.max(0, w[el] || 0)) * N.def / 100 : 1; };
  const low = w => Math.min(1, ...[1, 2, 3, 4].map(e => cut(e, w)));   /* the least of the four */
  const set = v => { for (const k in N0) N[k] = v && typeof v[k] === 'number' ? v[k] : N0[k]; };
  /* the skills that are magic, by their number: every spell of the mage (his staff's own blow, s1, is 불), the druid's three, and those written on a sword */
  const SPELL = { mage: { s1: 1, s2: 1, m_pillar: 1, m_meteor: 1, m_frost: 2, m_tornado: 2, m_blizzard: 2, m_prison: 2, m_chain: 3, m_judge: 3, m_gale: 3, m_tempest: 3 }, druid: { n_thorn: 4, n_root: 4, n_quake: 4 }, sword: { m_pillar: 1, m_meteor: 1, m_chain: 3, m_judge: 3 } };
  const spell = (who, id) => { const S = SPELL[who] || SPELL.sword; return Object.prototype.hasOwnProperty.call(S, id) ? S[id] : who === 'mage' ? 1 : 0; };
  /* a weapon of these is of silver, unless the owner says otherwise */
  const MAT = ['은', '서리은', '오리하르콘'], silver = mat => MAT.includes(mat) ? 1 : 0;
  /* the monsters. The kinds of a region that is laid over the land have elt and sil in its own file (world/<region>.json); what stands nowhere here is 무 */
  const ELT = {
    1: 'w10 x_hyena_red w20 x_plague_maw w39 w49 x_succubus w61 w62 x_hound_magma boss_heart w63 w64 w65 x_hound_three w67 draen',
    2: 'crab h_kelp h_lizard turtle w07 w28 x_bone_deck x_pirate_deck x_bone_captain x_shell_azure w42 w44 x_croc_swamp x_shell_claw w45 x_turtle_iron w52 '
      + 'boss_glacier w53 w55 boss_tower w68',
    3: 'gull h_spider w06 crow w16 x_ratman w21 x_stitched x_plague_alch w38 x_bone_mate x_pirate_captain w41 w48 w51 w58 w59 w69',
    4: 'h_straw h_barnacle golem x_shroom_red x_shroom_violet treant w13 x_spider_amber w17 w18 w19 x_beast_thorn x_lioness_rock boss_kobold w23 h_golem w26 '
      + 'w27 x_plague_mutant w29 w30 x_bull_iron bear w33 boss_mantipus x_minotaur boss_crypt x_golem_coral x_turtle_rock w47 w50 x_tomb_king w57 '
      + 'x_gorgon_queen x_bone_tyrant'
  }, SIL = 'w15 wscout w16 w18 w26 w27 w28 w29 w30 x_bone_sailor boss_crypt x_bone_deck x_bone_mate x_bone_captain w48 x_tomb_king w58 x_succubus w66 w67 '
      + 'x_bone_tyrant w70';
  /* big: a boss, whatever is painted 1.3 times or more, and these. A person, a summons, a hero in another shape: small */
  const BIG = ['h_golem', 'x_beetle_war'], bigOf = (k, T) => T.boss || T.dragon || T.sc >= 1.3 || BIG.includes(k) ? 1 : 0;
  const T0 = {}; for (const e in ELT) for (const k of ELT[e].split(' ')) (T0[k] = T0[k] || [0, 0])[0] = +e; for (const k of SIL.split(' ')) (T0[k] = T0[k] || [0, 0])[1] = 1;
  const lay = MT => { for (const k in MT) { const T = MT[k]; if (!T || !T.name) continue; const t = T0[k] || [0, 0]; if (T.elt == null) T.elt = t[0]; if (T.sil == null) T.sil = t[1]; if (T.big == null) T.big = bigOf(k, T); } };
  return { N, N0, TOP, NAME, KEY, DEF, BEATS, T0, SPELL, MAT, no, rel, mul, most, cut, low, set, spell, silver, lay };
});
