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
  W.preload = async (GL, C) => { const ids = new Set([W.wl, ...Object.values((C && C.mounts) || {}).map(m => m.item)]);
    for (const id of ids) { const it = W.REG[id]; if (it && it.model && !W.cache[id]) W.cache[id] = await new Promise((ok, no) => GL.load(it.model, g => ok(g.scene), undefined, no)); } };
  // uploaded items: no environment map in these scenes, so fully metallic PBR materials would render black -> cap metalness
  W.item = id => { const it = W.REG[id]; if (!it) throw new Error('unknown weapon item ' + id); if (!it.model) return W.builtin[it.builtin || it.type](); const g = W.cache[id].clone(true); g.traverse(o => { if (o.isMesh) { o.castShadow = true; o.material = o.material.clone(); if (o.material.metalness != null) { o.material.metalness = Math.min(o.material.metalness, 0.45); o.material.metalnessMap = null; o.material.roughness = Math.max(o.material.roughness, 0.45); } } }); return g; };
  W.typeOf = id => { const t = (W.REG[id] || {}).type; return t === 'club' || t === 'axe' || t === 'spear' ? 'sword' : t; };   // a club is held and swung like the sword (same mount)
  // the pass: weapon groups of this character by type ({sword: g, shield: g, bow: g, staff: g}); swap uploaded items in, hide or isolate
  W.apply = (root, groups, extra) => {
    const wl = W.wl; if (!wl) return; const keep = new Set();
    for (const [type, g] of Object.entries(groups)) { if (!g) continue; const want = wl !== 'none' && W.typeOf(wl) === type;
      g.visible = want; if (!want) continue;
      if (W.REG[wl].model) { for (const c of g.children) if (!c.userData.wpnItem) c.visible = false; if (!g.userData.wpnItem) { const it = W.item(wl); it.userData.wpnItem = 1; g.add(it); g.userData.wpnItem = it; } }   // tip/base markers of the old mesh stay (hidden) for trails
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
    for (const [type, mt] of Object.entries(C.mounts || {})) { const bone = U.B[mt.bone]; if (!bone) continue; const g = new T.Group(); new T.Matrix4().fromArray(mt.m).decompose(g.position, g.quaternion, g.scale);
      if (type === 'shield') { const qn = (k, d) => Q.get(k) != null ? +Q.get(k) : d || 0; g.rotateZ(qn('sroll', mt.roll)); g.rotateX(qn('stilt', mt.tilt)); g.translateZ(-qn('sout', mt.out)); }   // + tilt (lower edge away from the body) and out (m off the forearm)
      //   // models.json mounts.shield.roll: turn about the face so the point hangs down in the guard
      g.add(mt.item ? W.item(mt.item) : W.builtin[type]()); bone.add(g); groups[type] = g; }   // item: an NPC's own prop (props.json / weapons.json id)
    if (Q.get('ns') && U.B.spine_03) { root.updateMatrixWorld(true); U._c0 = root.getWorldQuaternion(new T.Quaternion()).invert().multiply(U.B.spine_03.getWorldQuaternion(new T.Quaternion())); }   // rest chest, model space
    W.apply(root, groups); };
  // ?ns=1 (no shield in the off hand): the clips keep the left arm in the shield guard (forearm across the body), which without a shield
  // reads as an arm in a sling -> every frame the arm is let down at the side, carried by the chest, swinging against the right leg
  W.arm = (U, root, key) => { if (!U._c0) return; const B = U.B, q = () => new T.Quaternion(); if (!B.upperarm_l || !B.lowerarm_l || !B.hand_l || !B.thigh_r || !B.calf_r) return; root.updateMatrixWorld(true);
    const Rq = root.getWorldQuaternion(q()), Ri = Rq.clone().invert(), fr = B.spine_03.getWorldQuaternion(q()).multiply(U._c0.clone().invert());   // rest model-space vector -> world, as the chest carries it
    const th = B.calf_r.getWorldPosition(V(0, 0, 0)).sub(B.thigh_r.getWorldPosition(V(0, 0, 0))).normalize().applyQuaternion(Ri), sw = key === 'walk' ? Math.max(-0.4, Math.min(0.4, th.z * 0.75)) - 0.04 : key === 'idle' ? 0.02 : -0.1, hang = key !== 'death' && key !== 'hit';   // standing: gravity (root frame); falling: carried by the chest
    const aim = (b, c, d) => { const cur = c.getWorldPosition(V(0, 0, 0)).sub(b.getWorldPosition(V(0, 0, 0))).normalize(), dq = q().setFromUnitVectors(cur, d.normalize().applyQuaternion(hang ? Rq : fr));
      b.quaternion.copy(b.parent.getWorldQuaternion(q()).invert().multiply(dq).multiply(b.getWorldQuaternion(q()))); b.updateMatrixWorld(true); };
    aim(B.upperarm_l, B.lowerarm_l, V(+(Q.get('ax') || 0.16), -Math.cos(sw), Math.sin(sw))); aim(B.lowerarm_l, B.hand_l, V(+(Q.get('ax') || 0.16) * 0.5, -Math.cos(sw + (key === 'walk' ? 0.3 : 0.42)), Math.sin(sw + (key === 'walk' ? 0.3 : 0.42)))); };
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
