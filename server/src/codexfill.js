'use strict';
// The 「아이템」 leaf of the game's encyclopedia was shipped empty, for the owner to fill. While nothing is on it, it is filled once with all that can be had in the land that is open;
// a list the owner has made is never touched, and what the owner takes off afterwards stays off.
const MARK = 'codex-2027-01-02', KEY = 'items';
const FIRST = [
  'sw_app', 'sw_wind', 'sw_miner', 'sw_kobold', 'sw_bandit', 'sw_oath', 'bw_app', 'bw_hunter', 'bw_harpy', 'bw_bone', 'bw_silver', 'st_app', 'st_oak', 'st_skull', 'st_crystal', 'st_silver',
  'ar_robe', 'ar_sap', 'ar_web', 'ar_shroud', 'ar_tough', 'ar_swamp', 'ar_wolf', 'ar_fur', 'ar_ranger', 'ar_plate0', 'ar_scale', 'ar_chain', 'ar_steel', 'hm_cap', 'hm_iron', 'hm_bone', 'hm_seal', 'hm_dex', 'hm_steel', 'ck_travel', 'ck_star', 'ck_wolf', 'ck_ranger', 'ck_guard', 'sh_linen', 'sh_ranger', 'gl_leather', 'gl_smith', 'gl_archer', 'gl_steel', 'bt_leather', 'bt_dog', 'bt_iron', 'bt_steel', 'sd_wood', 'sd_big', 'sd_steel', 'gl_mr', 'bt_mr', 'sd_mr',
  'nk_tooth', 'nk_fang', 'rg_hunter', 'rg_guard', 'rg_mana', 'rg_claw', 'rg_archer', 'er_sap', 'er_bone', 'bl_leather', 'bl_troll', 'bl_chief',
  'bk_knight_k_taunt', 'bk_knight_k_def', 'bk_knight_k_wall', 'bk_knight_k_guard', 'bk_knight_s2', 'bk_archer_s3', 'bk_archer_a_sharp', 'bk_archer_a_guide', 'bk_archer_a_ice', 'bk_archer_a_roll', 'bk_archer_a_frost', 'bk_archer_a_rain', 'bk_archer_a_mark', 'bk_archer_a_reaper', 'bk_archer_n_wform', 'bk_archer_n_bform', 'bk_archer_n_eagle', 'bk_archer_n_regen', 'bk_archer_n_bear', 'bk_archer_n_wild', 'bk_mage_m_chain', 'bk_mage_m_blink', 'bk_mage_m_shower', 'bk_mage_m_tornado', 'bk_mage_s2', 'bk_mage_m_haste',
  'hp1', 'hp2', 'hp3', 'pc', 'ph', 'pw', 'ps', 'pm', 'arw', 'arw_s', 'arw_t', 'scrW', 'scrA', 'tp_home', 'tp_rand', 'pixie', 'tp_mark', 'bless', 'holy',
  'm_hide', 'm_moss', 'm_fang', 'm_sap', 'm_wood', 'm_thread', 'm_iron', 'm_tool', 'm_feather', 'm_fur', 'm_ash', 'm_silver', 'm_shard', 'm_mstone', 'i_iron', 'i_steel', 'i_silver', 't_hide', 't_fur'
];
function codexFill({ db, own, now } = {}) { const d = db.d; if (d.prepare('SELECT 1 FROM owner_mark WHERE k = ?').get(MARK)) return 0;
  let n = 0; if (!own.cur('codex', KEY).l.length) { const r = own.set('codex', [{ key: KEY, v: { l: FIRST.slice() } }], 'system'); /* never in the way of the start: it is tried again at the next one */ if (!r.ok) return 0; n = FIRST.length; }
  d.prepare('INSERT INTO owner_mark (k, at, n) VALUES (?, ?, ?)').run(MARK, (now || Date.now)(), n); return n; }
module.exports = { codexFill, FIRST };
