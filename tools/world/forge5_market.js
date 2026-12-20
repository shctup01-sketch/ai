// ===== 드라엔 시장: props from Meshy text-to-3D models (tools/world/meshy3d.py) =====
// The raw GLBs are millions of triangles; meshy/s/<id>.glb are the welded, simplified copies (tools/world/meshslim.sh) the forge loads.
// Each model is stood on the ground, centred, scaled to its real size and turned so its front faces the given way
// (a = 0: straight at the camera, down the screen; ±90: to the side). run.js waits on window.FWAIT before shooting.
const MKG = {}; let MKW = 0;
// run.js sets window.FFILT to its name filter: a model only loads when one of its props will be drawn (dozens of Meshy models do not fit in memory together)
const mkWant = name => !window.FFILT || new RegExp(window.FFILT).test(name);
function mkLoad(id, name) { if (name && !mkWant(name)) return; if (id in MKG) return; MKG[id] = undefined; MKW++; load('meshy/s/' + id + '.glb').then(g => { MKG[id] = g.scene; MKW--; }, e => { MKG[id] = null; MKW--; console.error('mk glb ' + id + ' ' + e); }); }
window.FWAIT = () => MKW === 0;
// id: model, fit: ['w' | 'h', metres], fr: yaw that turns the model's own front (+z) at the camera, a: the extra turn of this variant (degrees)
function mkPut(id, fit, a, fr, tint) { const src = MKG[id]; if (!src) throw new Error('model missing ' + id);
  const m = src.clone(true), box = new THREE.Box3().setFromObject(m), sz = box.getSize(new THREE.Vector3());
  const k = fit[0] === 'h' ? fit[1] / sz.y : fit[1] / Math.max(sz.x, sz.z), c = box.getCenter(new THREE.Vector3());
  const inner = new THREE.Group(); m.position.set(-c.x, -box.min.y, -c.z); inner.add(m); inner.scale.setScalar(k); inner.rotation.y = (fr || 0);
  const outer = new THREE.Group(); outer.rotation.y = FYAW + (a || 0) * Math.PI / 180; outer.add(inner); G.add(outer);
  m.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; const mt = o.material; if (mt) { mt.roughness = Math.max(mt.roughness ?? 1, 0.82); mt.metalness = Math.min(mt.metalness ?? 0, 0.15); if (tint) { const c0 = mt.color.clone(); mt.color.setRGB(c0.r * tint[0], c0.g * tint[1], c0.b * tint[2]); FUNDO.push(() => mt.color.copy(c0)); } } } });
  return outer; }
const MKP = [   // name, model, fit, front yaw (rad), variants (deg), cls, extra
  ['zz_mk_stall_a', 'mk_stall_a', ['w', 3.4], 0, [0, -60, 60], 'bld'],
  ['zz_mk_stall_b', 'mk_stall_b', ['w', 3.4], 0, [0, -60, 60], 'bld'],
  ['zz_mk_stall_c', 'mk_stall_c', ['w', 3.4], 0, [0, -60, 60], 'bld'],
  ['zz_mk_vend', 'mk_vend', ['w', 2.15], 0, [0], 'bld', { glow: 1 }],
  ['zz_mk_vend_s', 'mk_vend_s', ['w', 1.5], 0, [0], 'bld', { glow: 1 }],
  ['zz_mk_vend_l', 'mk_vend_l', ['w', 2.9], 0, [0], 'bld', { glow: 1 }],
  ['zz_mk_fountain', 'mk_fountain', ['w', 7.6], 0, [0], 'bld'],
  ['zz_mk_lamp', 'mk_lamp', ['h', 3.1], 0, [0], 'stone', { rad: 0.3, glow: 1 }],
  ['zz_mk_crates', 'mk_crates', ['w', 2.1], 0, [0, 70], 'bld'],
  ['zz_mk_tent', 'mk_tent', ['w', 5.4], 0, [0, -60, 60], 'bld'],
  ['zz_mk_gate', 'mk_gate', ['w', 7.6], 0, [0], 'gate'],
  ['zz_mk_cart', 'mk_cart', ['w', 4.2], 0, [-60, 60], 'bld'],
  ['zz_mk_board', 'mk_board', ['h', 2.4], 0, [0], 'bld'],
  ['zz_mk_wall', 'mk_wall', ['w', 8 / 1.4], 0, [0], 'wall', { tint: [1.75, 1.62, 1.45] }],
  ['zz_mk_bench', 'mk_bench', ['w', 2.2 / 1.4], 0, [0, 180, 90, -90], 'stone'],
  ['zz_mk_planter', 'mk_planter', ['w', 1.7 / 1.4], 0, [0], 'stone'],
  ['zz_mk_banner', 'mk_banner', ['h', 6.2 / 1.4], 0, [0], 'stone', { rad: 0.45 }],
];
window.MKFR = window.MKFR || {};   // per-model front correction found by looking at the test shots
for (const [name, id, fit, fr, va, cls, ex] of MKP) { mkLoad(id, name);
  C(name, va.length, i => { mkPut(id, fit, va[i], (window.MKFR[id] ?? fr), ex && ex.tint); const o = Object.assign({ cls, foot: (ex && ex.rad) ? undefined : 'hull' }, ex || {}); delete o.tint; return o; }); }
// the 자판대 item's icon (not packed into the world: tools/world/mkicon step in mkmarket's notes)
C('zz_ic_vend', 1, () => { mkPut('mk_vend', ['w', 1.9], -32, 0); return { cls: 'bld', shadow: false }; });
C('zz_ic_vend_s', 1, () => { mkPut('mk_vend_s', ['w', 1.9], -32, 0); return { cls: 'bld', shadow: false }; });
C('zz_ic_vend_l', 1, () => { mkPut('mk_vend_l', ['w', 1.9], -32, 0); return { cls: 'bld', shadow: false }; });
