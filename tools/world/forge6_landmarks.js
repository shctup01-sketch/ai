// ===== hunting-ground landmarks: Meshy text-to-3D models (tools/world/meshy3d.py lm_*), placed sparsely by tools/world/landmarks.py =====
// Same rules as forge5: each model stood on the ground, centred, scaled to its real size; variants are extra turns so a repeated
// landmark does not read as a stamp. Fits are in forge metres (the forge draws 1.4x: a 3.2 m stone is 3.2 / 1.4).
const LMP = [   // name, model, fit, front yaw (rad), variants (deg), cls, extra
  ['zz_lm_menhir', 'lm_menhir', ['h', 3.2 / 1.4], 0, [0, 70, -55], 'rock'],
  ['zz_lm_shrine', 'lm_shrine', ['h', 3.2 / 1.4], 0, [0, -35, 35], 'stone'],
  ['zz_lm_wagon', 'lm_wagon', ['w', 4.0 / 1.4], 0, [-60, 30, 120], 'rock'],
  ['zz_lm_wreck', 'lm_wreck', ['w', 6.0 / 1.4], 0, [-50, 40], 'bld'],
  ['zz_lm_bigstump', 'lm_bigstump', ['w', 3.6 / 1.4], 0, [0, 130], 'rock'],
  ['zz_lm_woodcamp', 'lm_woodcamp', ['w', 3.0 / 1.4], 0, [0, -70], 'rock'],
  ['zz_lm_idol', 'lm_idol', ['h', 3.5 / 1.4], 0, [0, -30, 30], 'rock'],
  ['zz_lm_cairn', 'lm_cairn', ['h', 2.3 / 1.4], 0, [0, 90], 'stone'],
  // region 2 (Lv16-40)
  ['zz_lm_minecart', 'lm_minecart', ['w', 2.6 / 1.4], 0, [-40, 35], 'rock'],
  ['zz_lm_ruinwall', 'lm_ruinwall', ['w', 4.4 / 1.4], 0, [0, -45, -20], 'rock'],   // its back is a bare plaster face: keep the open side to the camera
  ['zz_lm_charred', 'lm_charred', ['h', 4.6 / 1.4], 0, [0, 80, -70], 'rock', { tint: [0.3, 0.27, 0.26] }],   // came out plain brown: burnt black
  ['zz_lm_beastskull', 'lm_beastskull', ['w', 3.8 / 1.4], 0, [-30, 30], 'rock', { tint: [1.0, 1.42, 1.75] }],   // came out terracotta: bleached bone
  ['zz_lm_mourner', 'lm_mourner', ['h', 3.5 / 1.4], 0, [0, -30, 30], 'stone'],
  ['zz_lm_gibbet', 'lm_gibbet', ['h', 4.2 / 1.4], 0, [-30, 30], 'stone'],
  ['zz_lm_orctotem', 'lm_orctotem', ['h', 4.2 / 1.4], 0, [0, -40, 40], 'stone'],
  ['zz_lm_ballista', 'lm_ballista', ['w', 3.8 / 1.4], 0, [-40, 40], 'rock'],
  ['zz_lm_giantsword', 'lm_giantsword', ['h', 4.8 / 1.4], 0, [0, -35, 35], 'stone'],
  ['zz_lm_sunkstatue', 'lm_sunkstatue', ['w', 3.8 / 1.4], 0, [0, -40, 40], 'rock'],
  ['zz_lm_signpost', 'lm_signpost', ['h', 3.0 / 1.4], 0, [0, -40, 40], 'stone'],
  ['zz_lm_watchfire', 'lm_watchfire', ['h', 2.5 / 1.4], 0, [0, 60], 'stone'],
  // region 3+ (Lv41-66)
  ['zz_lm_lizardtotem', 'lm_lizardtotem', ['h', 3.8 / 1.4], 0, [0, -40, 40], 'stone'],
  ['zz_lm_searock', 'lm_searock', ['w', 4.2 / 1.4], 0, [0, -35, 35], 'rock'],
  ['zz_lm_anchor', 'lm_anchor', ['h', 3.5 / 1.4], 0, [0, -45], 'stone'],
  ['zz_lm_obelisk', 'lm_obelisk', ['h', 4.6 / 1.4], 0, [0, -30, 30], 'stone'],
  ['zz_lm_sandribs', 'lm_sandribs', ['w', 6.2 / 1.4], 0, [-25, 25], 'rock'],
  ['zz_lm_saltpillar', 'lm_saltpillar', ['h', 3.0 / 1.4], 0, [0, 70, -60], 'rock'],
  ['zz_lm_crystal', 'lm_crystal', ['h', 3.6 / 1.4], 0, [0, 60, -60], 'rock'],
  ['zz_lm_frozenknight', 'lm_frozenknight', ['h', 3.1 / 1.4], 0, [0, -30, 30], 'stone'],
  ['zz_lm_iceshrine', 'lm_iceshrine', ['h', 2.9 / 1.4], 0, [0, -40, 40], 'stone'],
  ['zz_lm_witchaltar', 'lm_witchaltar', ['w', 2.8 / 1.4], 0, [0, -40, 40], 'rock'],
  ['zz_lm_thornarch', 'lm_thornarch', ['h', 4.0 / 1.4], 0, [0, -35, 35], 'rock'],
  ['zz_lm_burnthouse', 'lm_burnthouse', ['w', 5.0 / 1.4], 0, [0, -40, 30], 'rock'],
  ['zz_lm_lavaspire', 'lm_lavaspire', ['h', 4.6 / 1.4], 0, [0, 80, -70], 'rock'],
  ['zz_lm_dragonskull', 'lm_dragonskull', ['w', 6.2 / 1.4], 0, [-30, 30], 'rock'],
  ['zz_lm_warbanner', 'lm_warbanner', ['h', 4.6 / 1.4], 0, [0, -35, 35], 'stone'],
  ['zz_lm_mistlantern', 'lm_mistlantern', ['h', 2.9 / 1.4], 0, [0, -40, 40], 'stone'],
  // dungeon floors (Meshy dg_*)
  ['zz_lm_goblinfire', 'dg_goblinfire', ['w', 3.5 / 1.4], 0, [0, 60], 'rock'],
  ['zz_lm_oreheap', 'dg_oreheap', ['w', 3.2 / 1.4], 0, [0, -50, 50], 'rock'],
  ['zz_lm_sarcophagus', 'dg_sarcophagus', ['w', 3.3 / 1.4], 0, [-20, 20, 160], 'rock'],
  ['zz_lm_arcane', 'dg_arcane', ['h', 2.9 / 1.4], 0, [0, -40, 40], 'stone'],
  ['zz_lm_dragonegg', 'dg_dragonegg', ['w', 3.3 / 1.4], 0, [0, 70, -70], 'rock'],
  ['zz_lm_cage', 'dg_cage', ['h', 2.9 / 1.4], 0, [0, -35, 35], 'stone'],
  ['zz_lm_bonepile', 'dg_bonepile', ['w', 3.8 / 1.4], 0, [0, 70, -70], 'rock'],
  ['zz_lm_darkaltar', 'dg_darkaltar', ['w', 3.3 / 1.4], 0, [0, -35, 35], 'rock'],
];
for (const [name, id, fit, fr, va, cls, ex] of LMP) { mkLoad(id, name);
  C(name, va.length, i => { mkPut(id, fit, va[i], (window.MKFR[id] ?? fr), ex && ex.tint); const o = Object.assign({ cls, foot: (ex && ex.rad) ? undefined : 'hull' }, ex || {}); delete o.tint; return o; }); }
// ===== fallen logs (Meshy lg_*), replacing the old procedural cylinders. Each is laid across the screen (fr turns its long side
// to screen-x; measured in the forge by MKLONG) and the variants only lean it a little, so none points at the camera.
const LGP = [
  ['zz_lg_log_a', 'lg_log_a', ['w', 4.6 / 1.4], [0, 22, -24, 180], [0.5, 0.42, 0.33]],   // came out bone-white: aged bark brown
  ['zz_lg_log_b', 'lg_log_b', ['w', 4.0 / 1.4], [0, -20, 26, 180], null],
  ['zz_lg_log_c', 'lg_log_c', ['w', 5.2 / 1.4], [0, 18, -22, 180], [0.66, 0.68, 0.74]],   // terracotta: weathered grey-brown
];
for (const [name, id, fit, va, tint] of LGP) { mkLoad(id, name);
  C(name, va.length, i => { const src = MKG[id]; const sz = new THREE.Box3().setFromObject(src).getSize(new THREE.Vector3());
    mkPut(id, fit, va[i], sz.z > sz.x ? Math.PI / 2 : 0, tint); return { cls: 'rock', foot: 'hull' }; }); }
