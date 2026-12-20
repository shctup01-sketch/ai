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
];
for (const [name, id, fit, fr, va, cls, ex] of LMP) { mkLoad(id);
  C(name, va.length, i => { mkPut(id, fit, va[i], (window.MKFR[id] ?? fr), ex && ex.tint); const o = Object.assign({ cls, foot: (ex && ex.rad) ? undefined : 'hull' }, ex || {}); delete o.tint; return o; }); }
// ===== fallen logs (Meshy lg_*), replacing the old procedural cylinders. Each is laid across the screen (fr turns its long side
// to screen-x; measured in the forge by MKLONG) and the variants only lean it a little, so none points at the camera.
const LGP = [
  ['zz_lg_log_a', 'lg_log_a', ['w', 4.6 / 1.4], [0, 22, -24, 180], [0.5, 0.42, 0.33]],   // came out bone-white: aged bark brown
  ['zz_lg_log_b', 'lg_log_b', ['w', 4.0 / 1.4], [0, -20, 26, 180], null],
  ['zz_lg_log_c', 'lg_log_c', ['w', 5.2 / 1.4], [0, 18, -22, 180], [0.66, 0.68, 0.74]],   // terracotta: weathered grey-brown
];
for (const [name, id, fit, va, tint] of LGP) { mkLoad(id);
  C(name, va.length, i => { const src = MKG[id]; const sz = new THREE.Box3().setFromObject(src).getSize(new THREE.Vector3());
    mkPut(id, fit, va[i], sz.z > sz.x ? Math.PI / 2 : 0, tint); return { cls: 'rock', foot: 'hull' }; }); }
