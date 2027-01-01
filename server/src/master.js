'use strict';
// The owner's own account: every character on it has all of its class's skills and, once, a full set of the best gear.
//   Known by a digest, not by name (this repository is public); MASTER_ACC_SHA in the environment replaces it ('' or '0' turns it off).
//   Only the server decides this: nothing a client sends can make an account a master one, and d.mst (the set was given) is taken from the stored copy.
const crypto = require('crypto');
const E = require('./econ');

const SHA = process.env.MASTER_ACC_SHA === undefined ? '3b8913a576ffb24a568710cab8fc66e18d2ef0eb24e8e32dd529a10283772f58' : process.env.MASTER_ACC_SHA;
const isMaster = acc => SHA.length === 64 && crypto.createHash('sha256').update('draen-master:' + String(acc)).digest('hex') === SHA;

const JEWEL = { cloak: 'ck_dk', neck: 'nk_shadow', ear: 'er_flame', belt: 'bl_chief', ring1: 'rg_orc', ring2: 'rg_orc' };
const SET = {
  knight: { wpn: 'sw_dk', shield: 'sd_fsilver', helm: 'hm_fallen', armor: 'ar_fallen', shirt: 'sh_oath_s', gloves: 'gl_fallen', boots: 'bt_fallen' },
  archer: { wpn: 'bw_obsid', helm: 'hm_shadow', armor: 'ar_shadow', shirt: 'sh_oath_d', gloves: 'gl_archer', boots: 'bt_shadow' },
  druid: { wpn: 'st_obsid', helm: 'hm_shadow', armor: 'ar_shadow', shirt: 'sh_oath_s', gloves: 'gl_fsilver', boots: 'bt_shadow' },
  mage: { wpn: 'st_dark', helm: 'hm_witch', armor: 'ar_witch', shirt: 'sh_oath_i', gloves: 'gl_witch', boots: 'bt_lava', ring1: 'rg_frost', ring2: 'rg_frost' },
};
const EN = { wpn: 9, other: 7 };

// returns true when it changed the character; what was worn before goes to the bag
function grant(d, ch) {
  const cls = E.clsOf(ch), job = E.jobOf(ch, d.job); let did = false; d.skl = d.skl && typeof d.skl === 'object' ? d.skl : {};
  for (const s of E.GD.SKD[cls] || []) if ((!s.job || s.job === job) && !d.skl[s.id] && !(E.GD.HOLD || []).includes(`bk_${cls}_${s.id}`) /* not open yet */) { d.skl[s.id] = 1; did = true; }
  if (!d.mst) {
    const G = Object.assign({}, JEWEL, SET[E.tagOf(ch) === 'druid' || job === 'd' ? 'druid' : cls]), old = d.eq && typeof d.eq === 'object' ? d.eq : {}; d.bag = Array.isArray(d.bag) ? d.bag : [];
    const fresh = !(d.lv > 1) && !(d.exp > 0) && !(d.kills > 0) && !d.bag.some(b => b && b.id !== 'pixie'), kit = fresh ? Object.values(E.GD.KIT[E.tagOf(ch) === 'druid' ? 'druid' : cls] || {}) : [];   /* only a character that has done nothing yet loses its plain starting kit (carried on top of the set it would be too heavy to fight in); one already played keeps all it wore */
    for (const s in old) if (old[s] && E.IT[old[s].id] && !(kit.includes(old[s].id) && !old[s].en)) d.bag.push(old[s]);
    d.eq = {}; for (const s in G) { const it = E.IT[G[s]]; if (it && E.canWear(it, cls, job)) d.eq[s] = { id: G[s], en: it.acc ? 0 : s === 'wpn' ? EN.wpn : EN.other }; }
    d.mst = 1; did = true;
  }
  if (did) { d._sv = d._sv || { gs: 0 }; d._sv.gs = (d._sv.gs || 0) + 1; d.gs = d._sv.gs; }   /* a save made before this is older than it: the stored gear and skills stand */
  return did;
}
module.exports = { isMaster, grant };
