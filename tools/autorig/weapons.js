// Weapon items for the sprite renderers (tools/autorig/render.js -> charsprite/hero2.html, tools/autorig/knight/kn.js -> knight/render.html).
// Every item is built in its type's canonical frame, so any item of a type mounts where the built-in one does:
//   sword : grip centre at the origin, blade along +Z, flat of the blade facing +-Y      (the knight's arming sword)
//   shield: centre at the origin, face out along +Z, point down (-Y)                      (the knight's kite shield)
//   bow   : grip at +X 0.11, limbs along Y (+-0.62), string on -X                         (hero2 bow())
//   staff : shaft along Y, head (gem) at +0.78                                            (hero2 staff())
// WPN.REG is tools/autorig/weapons.json + props.json (monster/NPC props, by id; injected by the runner). An uploaded item is a .glb already in that frame
// (tools/autorig/weapon.py writes it); a built-in one is the original procedural mesh, so the sheets stay identical.
// Layer passes (?wl=...): wl=none hides every weapon (bare-handed body sheet); wl=<item id> shows only that item and turns the
// character's body into a holdout (depth only, drawn first), so the parts of the weapon behind the body are already cut out.
(function () {
  const T = THREE, V = (x, y, z) => new T.Vector3(x, y, z), Q = new URLSearchParams(location.search);
  const W = window.WPN = { REG: window.WPN_REG || {}, cache: {}, wl: Q.get('wl') };
  const shadow = g => { g.traverse(o => { if (o.isMesh) o.castShadow = true; }); return g; };
  W.builtin = {
    sword() {   // = crimson.js crSword
      const steel = new T.MeshStandardMaterial({ color: 0xc8ccd4, metalness: 0.55, roughness: 0.25 }), gold = new T.MeshStandardMaterial({ color: 0xc89a3a, metalness: 0.7, roughness: 0.3 }), red = new T.MeshStandardMaterial({ color: 0x6a0e10, roughness: 0.6 });
      const sw = new T.Group(), bl = new T.Mesh(new T.BoxGeometry(0.06, 0.012, 0.86), steel); bl.position.z = 0.53; const tip = new T.Mesh(new T.ConeGeometry(0.03, 0.12, 4), steel); tip.rotation.x = Math.PI / 2; tip.scale.set(1, 1, 0.3); tip.position.z = 1.0; const fl = new T.Mesh(new T.BoxGeometry(0.016, 0.016, 0.7), red); fl.position.z = 0.48;
      const gd = new T.Mesh(new T.BoxGeometry(0.22, 0.03, 0.04), gold); gd.position.z = 0.09; const gp = new T.Mesh(new T.CylinderGeometry(0.017, 0.017, 0.14, 8), red); gp.rotation.x = Math.PI / 2; const pm = new T.Mesh(new T.SphereGeometry(0.028, 10, 8), gold); pm.position.z = -0.08;
      sw.add(bl, tip, fl, gd, gp, pm); return shadow(sw); },
    shield() {   // = crimson.js crShield
      const sh = new T.Shape(), w = 0.25, h = 0.62, outline = (S, s) => { S.moveTo(0, h * 0.5 * s); S.bezierCurveTo(w * 0.55 * s, h * 0.52 * s, w * s, h * 0.45 * s, w * s, h * 0.3 * s); S.bezierCurveTo(w * s, 0, w * 0.6 * s, -h * 0.3 * s, 0, -h * 0.5 * s); S.bezierCurveTo(-w * 0.6 * s, -h * 0.3 * s, -w * s, 0, -w * s, h * 0.3 * s); S.bezierCurveTo(-w * s, h * 0.45 * s, -w * 0.55 * s, h * 0.52 * s, 0, h * 0.5 * s); };
      outline(sh, 1); const geo = new T.ExtrudeGeometry(sh, { depth: 0.025, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.018, bevelSegments: 2, curveSegments: 16 }); geo.translate(0, 0, -0.0125);
      const P = geo.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i); P.setZ(i, P.getZ(i) - x * x * 0.9); } geo.computeVertexNormals();
      const rim = new T.MeshStandardMaterial({ color: 0x8a6a2a, metalness: 0.6, roughness: 0.4 }), face = new T.MeshStandardMaterial({ color: 0x3e0709, metalness: 0.25, roughness: 0.6 }), steel = new T.MeshStandardMaterial({ color: 0x3a3d44, metalness: 0.5, roughness: 0.35 });
      const g = new T.Group(); g.add(new T.Mesh(geo, steel)); const inner = new T.Shape(); outline(inner, 0.8);
      const ig = new T.ShapeGeometry(inner, 16), IP = ig.attributes.position; for (let i = 0; i < IP.count; i++) { const x = IP.getX(i); IP.setZ(i, 0.03 - x * x * 0.9); } ig.computeVertexNormals(); g.add(new T.Mesh(ig, face));
      const cv = new T.Mesh(new T.BoxGeometry(0.035, h * 0.62, 0.02), rim); cv.position.set(0, 0.0, 0.04); const ch = new T.Mesh(new T.BoxGeometry(w * 1.1, 0.035, 0.02), rim); ch.position.set(0, h * 0.14, 0.035); const bs = new T.Mesh(new T.SphereGeometry(0.04, 12, 8), rim); bs.scale.z = 0.6; bs.position.set(0, h * 0.14, 0.05); g.add(cv, ch, bs);
      return shadow(g); },
    glow() {   // a soft cyan light between the hands (NPC teleporter): unlit core + additive halo, no shadow
      const g = new T.Group(), c = new T.Mesh(new T.SphereGeometry(0.028, 16, 12), new T.MeshBasicMaterial({ color: 0x8ff0ff })), h = new T.Mesh(new T.SphereGeometry(0.06, 16, 12), new T.MeshBasicMaterial({ color: 0x1fb8e8, transparent: true, opacity: 0.3, blending: T.AdditiveBlending, depthWrite: false }));
      g.add(c, h); return g; },
    bow() { return bow(); },       // hero2.html's own
    staff() { return staff(); },
  };
  // load every item a pass may need (uploaded ones are .glb files); call once before building characters
  // only what this render needs: the layer item (?wl=) and the character's own mounted props (C.mounts[*].item)
  W.preload = async (GL, C) => { const ids = new Set([...(W.wl || '').split('+'), ...Object.values((C && C.mounts) || {}).map(m => m.item), ...(C && C.witem ? [C.witem] : [])]);
    for (const id of ids) { const it = W.REG[id]; if (it && it.model && !W.cache[id]) W.cache[id] = await new Promise((ok, no) => GL.load(it.model, g => ok(g.scene), undefined, no)); } };
  // uploaded items: no environment map in these scenes, so fully metallic PBR materials would render black -> cap metalness
  W.item = id => { const it = W.REG[id]; if (!it) throw new Error('unknown weapon item ' + id); if (!it.model) return W.builtin[it.builtin || it.type](); const g = W.cache[id].clone(true); g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.material = o.material.clone(); if (o.material.metalness != null) { o.material.metalness = Math.min(o.material.metalness, 0.45); o.material.metalnessMap = null; o.material.roughness = Math.max(o.material.roughness, 0.45); } } });
    if (it.rot) { const w = new T.Group(), pv = new T.Vector3(it.type === 'bow' ? 0.11 : 0, 0, 0); g.position.sub(pv); w.add(g); w.rotation.set(...it.rot.map(d => d * Math.PI / 180)); const o = new T.Group(); o.position.copy(pv); o.add(w); return o; }   // weapons.json rot: [x, y, z] degrees, a model that came out turned in its canonical frame (bw_obsid: front/back), turned about its grip (a bow's is +X 0.11) so the hand stays on it
    return g; };
  W.typeOf = id => { const t = (W.REG[id] || {}).type; return t === 'club' || t === 'axe' || t === 'spear' ? 'sword' : t; };   // a club is held and swung like the sword (same mount)
  // the pass: weapon groups of this character by type ({sword: g, shield: g, bow: g, staff: g}); swap uploaded items in, hide or isolate
  W.apply = (root, groups, extra) => {
    const wl = W.wl; if (!wl) return; const keep = new Set();
    for (const [type, g] of Object.entries(groups)) { if (!g) continue; const id = wl === 'none' ? null : wl.split('+').find(x => W.typeOf(x) === type), want = !!id;   // wl=a+b: several items in one pass (tools/autorig/layerorder.py: which one is in front)
      g.visible = want; if (!want) continue;
      if (W.REG[id].model) { for (const c of g.children) if (!c.userData.wpnItem) c.visible = false; if (!g.userData.wpnItem) { const it = W.item(id); it.userData.wpnItem = 1; g.add(it); g.userData.wpnItem = it; } }   // tip/base markers of the old mesh stay (hidden) for trails
      if (type === 'shield') push(g);
      g.traverse(o => keep.add(o)); }
    if (extra) extra(wl);
    if (wl === 'none') return;
    // the ground stays: it catches only this weapon's shadow (the body casts none in this pass), so the layer brings its own shadow
    root.traverse(o => { if (!o.isMesh || keep.has(o)) return; (Array.isArray(o.material) ? o.material : [o.material]).forEach(hold); o.renderOrder = -1; o.castShadow = false; });
  };
  // hero2.html: bow/staff characters carry hero2's own weapon group (U.w); auto-rigged knights get their items mounted on bones
  // from models.json "mounts" ({sword: {bone, m: column-major 4x4 item->bone}, shield: ...})
  W.hero2 = (root, U) => {
    if (Q.get('port')) return; const C = U.C, groups = {}; if (C.weapon) groups[C.weapon] = U.w;
    // models.json witem: a monster archer/caster holds its own uploaded item in hero2's bow/staff group (the procedural mesh hidden;
    // its tip/base markers stay for the string and the arrow), e.g. skel_archer -> bw_bone, orc_archer -> bw_orc
    if (C.witem && U.w && W.REG[C.witem] && W.REG[C.witem].model) { for (const c of U.w.children) c.visible = false; const it = W.item(C.witem); it.userData.wpnItem = 1; U.w.add(it); U.w.userData.wpnItem = it; }
    for (const [type, mt] of Object.entries(C.mounts || {})) { const bone = U.B[mt.bone]; if (!bone) continue; const g = new T.Group(); new T.Matrix4().fromArray(mt.m).decompose(g.position, g.quaternion, g.scale);
      // models.json mounts.<type>.carry: [x, y, z] degrees, an extra turn of the item about its own grip in the rows where it is only
      // carried (idle, walk, run, hit, death), e.g. an axe hanging head-down at the side instead of held up like a torch; .size: scale
      if (mt.carry && !/^(atk|skill)$/.test(Q.get('rows') || '')) g.quaternion.multiply(new T.Quaternion().setFromEuler(new T.Euler(...mt.carry.map(d => d * Math.PI / 180))));
      if (mt.size) g.scale.multiplyScalar(mt.size);
      if (type === 'shield') { const qn = (k, d) => Q.get(k) != null ? +Q.get(k) : d || 0; g.rotateZ(qn('sroll', mt.roll)); g.rotateX(qn('stilt', mt.tilt)); g.translateZ(-qn('sout', mt.out)); }   // + tilt (lower edge away from the body) and out (m off the forearm)
      //   // models.json mounts.shield.roll: turn about the face so the point hangs down in the guard
      g.add(mt.item ? W.item(mt.item) : W.builtin[type]()); bone.add(g); groups[type] = g; }   // item: an NPC's own prop (props.json / weapons.json id)
    if (Q.get('ns') && U.B.spine_03) { root.updateMatrixWorld(true); U._c0 = root.getWorldQuaternion(new T.Quaternion()).invert().multiply(U.B.spine_03.getWorldQuaternion(new T.Quaternion())); }   // rest chest, model space
    W.G = groups; W.apply(root, groups); };
  // ?fist=1 (high-resolution select-screen sheets, selsheet.py): every hand that holds an item closes round it. Works on rigs with only
  // index_01..03 + thumb_01..03 per hand (the auto-rigged models: the index chain carries all four fingers). The palm side is the side
  // the item's grip lies on (its group origin), the fingers hinge about (finger direction x palm side) toward it; the thumb wraps over.
  // the auto-rigged hands carry no finger weights (the whole hand mesh rides hand_l/_r), so for ?fist=1 the fingers are weighted here, once,
  // from the bind pose: past the knuckle line (index_01) along the finger -> index_01/02/03 by distance; near the thumb chain -> thumb_01/02/03
  W.fingerW = root => { if (W._fw) return; W._fw = 1; root.updateMatrixWorld(true);
    root.traverse(m => { if (!m.isSkinnedMesh) return; const sk = m.skeleton, nm = sk.bones.map(b => b.name), G = m.geometry, P = G.attributes.position, SI = G.attributes.skinIndex, SW = G.attributes.skinWeight;
      const bp = n => { const i = nm.indexOf(n); return i < 0 ? null : new T.Vector3().setFromMatrixPosition(sk.boneInverses[i].clone().invert()); };
      for (const sd of ['l', 'r']) { const iH = nm.indexOf('hand_' + sd), H = bp('hand_' + sd), I = ['index_01', 'index_02', 'index_03', 'index_04_leaf'].map(n => bp(n + '_' + sd)), Th = ['thumb_01', 'thumb_02', 'thumb_03', 'thumb_04_leaf'].map(n => bp(n + '_' + sd));
        if (iH < 0 || !H || I.some(v => !v) || Th.some(v => !v)) continue;
        const d = I[3].clone().sub(I[0]).normalize(), k = I[0].clone().sub(H).dot(d), L = I[3].clone().sub(I[0]).dot(d), ii = ['index_01', 'index_02', 'index_03'].map(n => nm.indexOf(n + '_' + sd)), ti = ['thumb_01', 'thumb_02', 'thumb_03'].map(n => nm.indexOf(n + '_' + sd));
        const tA = Th[0], tD = Th[3].clone().sub(Th[0]), tL = tD.length(); tD.normalize(); const v = new T.Vector3(); let nf = 0, nt = 0;
        for (let i = 0; i < P.count; i++) { let s = -1; for (let j = 0; j < 4; j++) if (SI.array[i * 4 + j] === iH) s = j; if (s < 0) continue; const wh = SW.array[i * 4 + s]; if (wh < 0.5) continue;
          v.fromBufferAttribute(P, i).applyMatrix4(m.bindMatrix); const t = v.clone().sub(H).dot(d), ts = v.clone().sub(tA).dot(tD) / tL, tp = tA.clone().addScaledVector(tD, Math.max(0, Math.min(1, ts)) * tL), dt = v.distanceTo(tp);
          let bone = -1, f = 0;
          if (ts > 0.05 && ts < 1.15 && dt < 0.42 * L && t < k + 0.35 * L) { bone = ti[ts < 0.4 ? 0 : ts < 0.72 ? 1 : 2]; f = Math.min(1, (ts - 0.05) / 0.2); nt++; }
          else if (t > k - 0.08 * L) { const u = (t - k) / L; bone = ii[u < 0.36 ? 0 : u < 0.68 ? 1 : 2]; f = Math.min(1, (u + 0.08) / 0.2); nf++; }
          if (bone < 0) continue; let e = -1; for (let j = 0; j < 4; j++) if (j !== s && SW.array[i * 4 + j] === 0) e = j;
          SI.array[i * 4 + s] = bone; SW.array[i * 4 + s] = wh * f; if (e >= 0 && f < 1) { SI.array[i * 4 + e] = iH; SW.array[i * 4 + e] = wh * (1 - f); } else if (f < 1) SW.array[i * 4 + s] = wh; }
        SI.needsUpdate = SW.needsUpdate = true; if (Q.get('fistlog')) console.log('fingers', m.name, sd, nf, nt); } }); };
  W.fist = (U, root) => { if (!Q.get('fist') && !(U.C && U.C.fist)) return;   // models.json "fist": 1 -> monster sheets close the hand too
  W.fingerW(root); const B = U.B, C = U.C, q = () => new T.Quaternion(), wp = o => o.getWorldPosition(new T.Vector3());
    const held = []; for (const [type, mt] of Object.entries(C.mounts || {})) if (W.G && W.G[type] && !(type === 'shield' && Q.get('ns'))) held.push([mt.bone === 'lowerarm_l' ? 'l' : mt.bone.slice(-1), W.G[type]]);
    if (C.weapon && U.w) held.push([(C.hand || 'hand_r').slice(-1), U.w]);
    const rotW = (b, qw) => { const pq = b.parent.getWorldQuaternion(q()), wq = b.getWorldQuaternion(q()); b.quaternion.copy(pq.invert().multiply(qw).multiply(wq)); b.updateMatrixWorld(true); };
    const K = +(Q.get('fistk') || (U.C && U.C.fistk) || 1);
    for (const [sd, g] of held) { const h = B['hand_' + sd], i1 = B['index_01_' + sd]; if (!h || !i1 || !B['index_02_' + sd]) continue; root.updateMatrixWorld(true);
      const H = wp(h), d = wp(i1).sub(H).normalize(); const gp = g === U.w && C.weapon === 'bow' ? g.localToWorld(new T.Vector3(0.11, 0, 0)) : wp(g);   // the grip, the same in the body pass (item hidden) and every item's layer pass
      let p = gp.clone().sub(H); p.addScaledVector(d, -p.dot(d)); if (p.length() < 1e-3) continue; p.normalize();
      const c = d.clone().cross(p).normalize();
      [1.05, 1.25, 0.95].forEach((a, k) => { const b = B[`index_0${k + 1}_${sd}`]; if (b) rotW(b, q().setFromAxisAngle(c, a * K)); });
      const t1 = B['thumb_01_' + sd], t2 = B['thumb_02_' + sd]; if (t1 && t2) { const td = wp(t2).sub(wp(t1)).normalize(), tc = td.clone().cross(p).normalize();
        [0.35, 0.55, 0.45].forEach((a, k) => { const b = B[`thumb_0${k + 1}_${sd}`]; if (b) rotW(b, q().setFromAxisAngle(tc, a * K)); }); } }
    // a free hand (nothing in it) rests half-closed: fingers gently curled toward the palm, thumb tucked a little (dead-straight fingers looked wooden)
    const rel = +(Q.get('relax') || (C.relax != null ? C.relax : 1));
    for (const sd of ['l', 'r']) { if (!(rel > 0) || held.some(([s_]) => s_ === sd)) continue; const h = B['hand_' + sd], i1 = B['index_01_' + sd], pk = B['pinky_01_' + sd]; if (!h || !i1 || !B['index_02_' + sd]) continue; root.updateMatrixWorld(true);
      const H = wp(h), d = wp(i1).sub(H).normalize(); let p;
      if (pk) { const a = wp(i1).sub(wp(pk)); p = sd === 'l' ? d.clone().cross(a) : a.clone().cross(d); }
      if (!p || p.length() < 1e-6) { p = wp(root).sub(H); p.y = 0; }   // no pinky bone: the palm faces the body
      p.addScaledVector(d, -p.dot(d)); if (p.length() < 1e-6) continue; p.normalize(); const c = d.clone().cross(p).normalize();
      [0.32, 0.55, 0.42].forEach((a, k) => { const b = B[`index_0${k + 1}_${sd}`]; if (b) rotW(b, q().setFromAxisAngle(c, a * rel)); });
      const t1 = B['thumb_01_' + sd], t2 = B['thumb_02_' + sd]; if (t1 && t2) { const td = wp(t2).sub(wp(t1)).normalize(), tc = td.clone().cross(p).normalize();
        [0.15, 0.3, 0.25].forEach((a, k) => { const b = B[`thumb_0${k + 1}_${sd}`]; if (b) rotW(b, q().setFromAxisAngle(tc, a * rel)); }); } } };
  // ?ns=1 (no shield in the off hand): the clips keep the left arm in the shield guard (forearm across the body), which without a shield
  // reads as an arm in a sling -> every frame the arm is let down at the side, carried by the chest, swinging against the right leg
  W.arm = (U, root, key) => { if (!U._c0) return; const B = U.B, q = () => new T.Quaternion(); if (!B.upperarm_l || !B.lowerarm_l || !B.hand_l || !B.thigh_r || !B.calf_r) return; root.updateMatrixWorld(true);
    const Rq = root.getWorldQuaternion(q()), Ri = Rq.clone().invert(), fr = B.spine_03.getWorldQuaternion(q()).multiply(U._c0.clone().invert());   // rest model-space vector -> world, as the chest carries it
    const th = B.calf_r.getWorldPosition(V(0, 0, 0)).sub(B.thigh_r.getWorldPosition(V(0, 0, 0))).normalize().applyQuaternion(Ri), sw = key === 'walk' ? Math.max(-0.4, Math.min(0.4, th.z * 0.75)) - 0.04 : key === 'idle' ? 0.02 : -0.1, hang = key !== 'death' && key !== 'hit';   // standing: gravity (root frame); falling: carried by the chest
    const aim = (b, c, d) => { const cur = c.getWorldPosition(V(0, 0, 0)).sub(b.getWorldPosition(V(0, 0, 0))).normalize(), dq = q().setFromUnitVectors(cur, d.normalize().applyQuaternion(hang ? Rq : fr));
      b.quaternion.copy(b.parent.getWorldQuaternion(q()).invert().multiply(dq).multiply(b.getWorldQuaternion(q()))); b.updateMatrixWorld(true); };
    aim(B.upperarm_l, B.lowerarm_l, V(+(Q.get('ax') || 0.16), -Math.cos(sw), Math.sin(sw))); aim(B.lowerarm_l, B.hand_l, V(+(Q.get('ax') || 0.16) * 0.5, -Math.cos(sw + (key === 'walk' ? 0.3 : 0.42)), Math.sin(sw + (key === 'walk' ? 0.3 : 0.42)))); };
  // ---- weapon attack motions (?mo=tw|th|st, ?mh= impact time 0..1): the attack row of weapons that are not swung like the arming sword.
  // The weapon leads: its grip point and direction are keyed in the character's own space (x left, y up, z forward; lengths in
  // shoulder heights / arm lengths so both knights share the keys), the arms are solved onto it (two-bone IK, the off hand on the haft
  // for tw/th), the trunk leans and turns with it and the hips sink and shift over planted feet (leg IK). Called on the standing base pose.
  //   tw: two-hand weapons (greatsword, great axe, maul) - lifted back over the right shoulder, chopped down in front, body folding over it
  //   th: spears - couched at the right hip, drawn back, thrust level with a lunge, both hands on the shaft
  //   st: daggers - guard, short draw to the ribs, straight stab at chest height (the shield arm keeps its guard)
  W.mo = Q.get('mo'); const MH = +(Q.get('mh') || 0.4);
  const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
  // phases: 0 guard -> 1 wound up -> 1.2 held -> 2 impact (accelerating) -> 2.2 held -> 3 guard
  const phase = u => { const a = MH * 0.6, b = MH * 0.74, c = MH + (1 - MH) * 0.16; return u < a ? sm(0, a, u) : u < b ? 1 + 0.2 * (u - a) / (b - a) : u < MH ? 1.2 + 0.8 * Math.pow((u - b) / (MH - b), 1.7) : u < c ? 2 + 0.2 * (u - MH) / (c - MH) : 2.2 + 0.8 * sm(c, 1, u); };
  const KEYS = {   // per phase key: g = grip [x (shoulder heights), y (shoulder heights), z (arm lengths)], a = weapon angle from up toward forward (deg), yaw = weapon turned left (deg), lean/tw = trunk (rad, tw + = right shoulder forward), pel = hips [forward, down], step = lead foot forward (shoulder heights)
    tw: [[0, { g: [-0.06, 0.76, 0.48], a: 34, yaw: 8, lean: 0.04, tw: -0.08, pel: [0, 0.01], step: 0 }], [1, { g: [-0.12, 1.34, -0.14], a: -88, yaw: 6, lean: -0.3, tw: -0.4, pel: [-0.07, 0.0], step: -0.04 }], [1.2, { g: [-0.12, 1.36, -0.17], a: -96, yaw: 6, lean: -0.33, tw: -0.43, pel: [-0.075, 0.0], step: -0.04 }],
         [1.62, { g: [-0.08, 1.3, 0.5], a: 14, yaw: 2, lean: 0.14, tw: 0.02, pel: [0.07, 0.04], step: 0.18 }], [2, { g: [-0.02, 0.5, 0.92], a: 140, yaw: 0, lean: 0.62, tw: 0.26, pel: [0.19, 0.15], step: 0.34 }], [2.2, { g: [-0.02, 0.42, 0.86], a: 152, yaw: 0, lean: 0.68, tw: 0.3, pel: [0.2, 0.16], step: 0.34 }], [3, { g: [-0.06, 0.76, 0.48], a: 34, yaw: 8, lean: 0.04, tw: -0.08, pel: [0, 0.01], step: 0 }]],
    th: [[0, { g: [-0.17, 0.7, 0.06], a: 78, yaw: 6, lean: 0.08, tw: -0.25, pel: [0, 0.02], step: 0 }], [1, { g: [-0.2, 0.72, -0.34], a: 84, yaw: 4, lean: 0.02, tw: -0.5, pel: [-0.06, 0.035], step: -0.03 }], [1.2, { g: [-0.2, 0.72, -0.37], a: 85, yaw: 4, lean: 0.0, tw: -0.52, pel: [-0.065, 0.035], step: -0.03 }],
         [2, { g: [-0.07, 0.76, 0.62], a: 93, yaw: 0, lean: 0.34, tw: 0.42, pel: [0.25, 0.1], step: 0.4 }], [2.2, { g: [-0.07, 0.76, 0.64], a: 93, yaw: 0, lean: 0.36, tw: 0.44, pel: [0.255, 0.102], step: 0.4 }], [3, { g: [-0.17, 0.7, 0.06], a: 78, yaw: 6, lean: 0.08, tw: -0.25, pel: [0, 0.02], step: 0 }]],
    st: [[0, { g: [-0.15, 0.78, 0.42], a: 62, yaw: 10, lean: 0.08, tw: -0.12, pel: [0, 0.02], step: 0 }], [1, { g: [-0.2, 0.8, -0.08], a: 74, yaw: 6, lean: 0.04, tw: -0.4, pel: [-0.04, 0.03], step: -0.02 }], [1.2, { g: [-0.2, 0.8, -0.1], a: 76, yaw: 6, lean: 0.03, tw: -0.42, pel: [-0.04, 0.03], step: -0.02 }],
         [2, { g: [-0.03, 0.88, 0.95], a: 92, yaw: 0, lean: 0.26, tw: 0.46, pel: [0.21, 0.08], step: 0.34 }], [2.2, { g: [-0.03, 0.88, 0.96], a: 93, yaw: 0, lean: 0.27, tw: 0.47, pel: [0.215, 0.082], step: 0.34 }], [3, { g: [-0.15, 0.78, 0.42], a: 62, yaw: 10, lean: 0.08, tw: -0.12, pel: [0, 0.02], step: 0 }]] };
  W.moK = !!KEYS[W.mo];
  const keyAt = (K, p) => { let i = 0; while (i < K.length - 2 && p > K[i + 1][0]) i++; const A = K[i], Bk = K[i + 1], k = sm(A[0], Bk[0], p), L = (x, y) => x + (y - x) * k, o = {};
    for (const n in A[1]) o[n] = Array.isArray(A[1][n]) ? A[1][n].map((x, j) => L(x, Bk[1][n][j])) : L(A[1][n], Bk[1][n]); return o; };
  W.mot = (B, root, u, grp) => { const K = KEYS[W.mo], g = grp || W.G && W.G.sword; if (!K || !g || !B.upperarm_r || !B.spine_01) return; const q = () => new T.Quaternion(), wp = b => b.getWorldPosition(V(0, 0, 0));
    root.updateMatrixWorld(true); const Rq = root.getWorldQuaternion(q()), R0 = wp(root), Rs = root.getWorldScale(V(1, 1, 1)).y, toW = v => v.clone().multiplyScalar(Rs).applyQuaternion(Rq).add(R0), dirW = v => v.clone().applyQuaternion(Rq).normalize();
    const rotW = (b, dq) => { b.quaternion.copy(b.parent.getWorldQuaternion(q()).invert().multiply(dq).multiply(b.getWorldQuaternion(q()))); b.updateMatrixWorld(true); };
    const aim = (b, c, d) => rotW(b, q().setFromUnitVectors(wp(c).sub(wp(b)).normalize(), d.clone().normalize()));
    const ik2 = (a, b, c, tgt, pole) => { const A = wp(a), l1 = wp(b).distanceTo(A), l2 = wp(c).distanceTo(wp(b)), d = tgt.clone().sub(A), dist = Math.min(d.length(), (l1 + l2) * 0.999), dn = d.clone().normalize(), ca = Math.max(-1, Math.min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)));
      const pl = pole.clone().addScaledVector(dn, -pole.dot(dn)).normalize(), E = A.clone().addScaledVector(dn, l1 * ca).addScaledVector(pl, l1 * Math.sqrt(Math.max(0, 1 - ca * ca))); aim(a, b, E.clone().sub(A)); aim(b, c, A.clone().addScaledVector(dn, dist).sub(wp(b))); };
    if (!root.userData._mo) { const sh = (wp(B.upperarm_r).y - R0.y) / Rs, L = (wp(B.lowerarm_r).distanceTo(wp(B.upperarm_r)) + wp(B.hand_r).distanceTo(wp(B.lowerarm_r))) / Rs, bb = new T.Box3(); g.updateMatrixWorld(true); const gi = g.matrixWorld.clone().invert();
      g.traverse(o => { if (o.isMesh && o.visible !== false && o.geometry) { o.geometry.computeBoundingBox(); bb.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld.clone().premultiply(gi))); } }); root.userData._mo = { sh, L, zmin: isFinite(bb.min.z) ? bb.min.z : -0.2, zmax: isFinite(bb.max.z) ? bb.max.z : 1 }; }
    const { sh, L, zmin, zmax } = root.userData._mo, k = keyAt(K, phase(u));
    // feet stay where the base pose has them
    const feet = ['l', 'r'].map(s => B['foot_' + s] && B['thigh_' + s] && B['calf_' + s] ? { s, p: wp(B['foot_' + s]), q: B['foot_' + s].getWorldQuaternion(q()) } : null);
    if (feet[0] && k.step) { const mx = K.reduce((m, e) => Math.max(m, e[1].step || 0), 0.01), r = Math.max(0, k.step) / mx; feet[0].p.add(V(0, 0.07 * sh * 4 * r * (1 - r), k.step * sh).multiplyScalar(Rs).applyQuaternion(Rq)); }   // the lead foot steps into the blow (lifted on the way)
    B.pelvis.position.add(V(0, -k.pel[1] * sh, k.pel[0] * sh).multiplyScalar(Rs).applyQuaternion(Rq).applyQuaternion(B.pelvis.parent.getWorldQuaternion(q()).invert()).divide(B.pelvis.parent.getWorldScale(V(1, 1, 1)))); B.pelvis.updateMatrixWorld(true);
    const ax = (v, a) => q().setFromAxisAngle(dirW(v), a), X = V(1, 0, 0), Y = V(0, 1, 0);
    rotW(B.pelvis, ax(Y, k.tw * 0.25).multiply(ax(X, k.lean * 0.15)));
    for (const [n, f] of [['spine_01', 0.3], ['spine_02', 0.3], ['spine_03', 0.25]]) if (B[n]) rotW(B[n], ax(Y, k.tw * f).multiply(ax(X, k.lean * f)));
    for (const n of ['neck_01', 'Head']) if (B[n]) rotW(B[n], ax(X, -k.lean * 0.36).multiply(ax(Y, -k.tw * 0.42)));   // the eyes stay on the target
    for (const f of feet) if (f) { ik2(B['thigh_' + f.s], B['calf_' + f.s], B['foot_' + f.s], f.p, dirW(V(f.s === 'l' ? 0.15 : -0.15, 0, 1))); const ft = B['foot_' + f.s]; ft.quaternion.copy(ft.parent.getWorldQuaternion(q()).invert().multiply(f.q)); ft.updateMatrixWorld(true); }
    // the weapon: grip point G, blade/head direction d, edge (weapon +X) in the swing plane
    const a = k.a * Math.PI / 180, yw = k.yaw * Math.PI / 180, d = dirW(V(Math.sin(yw) * Math.sin(a), Math.cos(a), Math.sin(a) * Math.cos(yw))), G = toW(V(k.g[0] * sh, k.g[1] * sh, k.g[2] * L));
    let xw = W.mo === 'tw' ? dirW(V(0, -Math.sin(a), Math.cos(a))) : dirW(V(1, 0, 0)); if (Q.get('mx')) xw.negate(); xw.addScaledVector(d, -xw.dot(d)).normalize(); const yv = d.clone().cross(xw);
    const Qw = q().setFromRotationMatrix(new T.Matrix4().makeBasis(xw, yv, d)), Hq = Qw.clone().multiply(g.quaternion.clone().invert()), hs = B.hand_r.getWorldScale(V(1, 1, 1));
    const wrist = G.clone().sub(g.position.clone().multiply(hs).applyQuaternion(Hq));
    ik2(B.upperarm_r, B.lowerarm_r, B.hand_r, wrist, dirW(W.mo === 'tw' ? V(-1, -0.35, -0.2) : V(-0.8, -0.5, -0.5))); B.hand_r.quaternion.copy(B.hand_r.parent.getWorldQuaternion(q()).invert().multiply(Hq)); B.hand_r.updateMatrixWorld(true);
    if (W.mo !== 'st' && B.upperarm_l) {   // the off hand on the haft: below the right hand for a chop (toward the butt), ahead of it on a spear; slides in if out of reach
      const Sl = wp(B.upperarm_l), la = (wp(B.lowerarm_l).distanceTo(Sl) + wp(B.hand_l).distanceTo(wp(B.lowerarm_l))), gw = wp(g); let off = W.mo === 'th' ? Math.min(0.42, zmax - 0.3) : Math.max(zmin + 0.05, -0.24), P = null;
      for (let i = 0; i < 12; i++) { P = gw.clone().addScaledVector(d, off * Rs); if (P.distanceTo(Sl) <= la * 0.97 || Math.abs(off) < 0.09) break; off *= 0.86; }
      const fa = wp(B.hand_l).sub(wp(B.lowerarm_l)).normalize(); ik2(B.upperarm_l, B.lowerarm_l, B.hand_l, P.clone().addScaledVector(fa, -0.05 * Rs), dirW(W.mo === 'tw' ? V(1, -0.4, -0.2) : V(0.7, -0.7, -0.2)));
      const hl = wp(B.hand_l), fa2 = hl.clone().sub(wp(B.lowerarm_l)).normalize(), tg = P.clone().sub(hl); if (tg.length() > 1e-4) ik2(B.upperarm_l, B.lowerarm_l, B.hand_l, hl.clone().add(tg).addScaledVector(fa2, -0.07 * Rs), dirW(W.mo === 'tw' ? V(1, -0.4, -0.2) : V(0.7, -0.7, -0.2))); }
    root.updateMatrixWorld(true); };
  W.orb = orb => { if (W.wl && W.wl !== 'none') { orb.material.colorWrite = false; orb.material.depthWrite = false; } };   // the spell orb is drawn with the body
  // shield layers: depth-test the shield as if it sat ?sp= m (default 0.3) further out along its face (-Z of the mount group, away from the body), colour where it
  // really is -> a thigh or knee that pokes a little through the shield plane while walking no longer cuts holes in it; the torso and arm
  // behind/in front of it by more than that still occlude as before
  const push = g => { const d = Q.get('sp') == null ? 0.3 : +Q.get('sp'); if (!d) return; const u = { value: new T.Vector3() }, q = new T.Quaternion();
    g.traverse(o => { if (!o.isMesh) return; o.material.onBeforeCompile = sh => { sh.uniforms.uPush = u;
        sh.vertexShader = 'uniform vec3 uPush;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{ vec4 pw = modelMatrix * vec4(transformed, 1.0); pw.xyz += uPush; vec4 pc = projectionMatrix * viewMatrix * pw; gl_Position.z = pc.z / pc.w * gl_Position.w; }'); };
      o.material.customProgramCacheKey = () => 'shpush';
      o.onBeforeRender = () => { g.getWorldQuaternion(q); u.value.set(0, 0, -d).applyQuaternion(q); }; }); };
  const hold = m => { m.colorWrite = false; m.depthWrite = true; m.transparent = false; return m; };   // in place: keeps skinning / custom vertex shaders exactly
})();
