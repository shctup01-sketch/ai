// ===== the Warrior: base body from hero(), then armour authored in bind-pose world space and attached to the bones =====
function buildWarrior(hero) { const root = hero({ hair: 0, shirt: 0x3a3226, pants: 0x2a2620, shoe: 0x241a12, over: 0, cut: 'long', weapon: 0 }), B = root.userData.bones, ry = root.rotation.y; root.rotation.y = 0;
  root.traverse(n => { if (n.isSkinnedMesh) n.skeleton.pose(); }); root.updateMatrixWorld(true);
  const steel = new THREE.MeshStandardMaterial({ color: 0xa8aeb6, metalness: 0.25, roughness: 0.34 }), dsteel = new THREE.MeshStandardMaterial({ color: 0x6c7078, metalness: 0.25, roughness: 0.42 }), brass = new THREE.MeshStandardMaterial({ color: 0xb08a3c, metalness: 0.35, roughness: 0.4 }),
    leather = new THREE.MeshStandardMaterial({ color: 0x4a3222, roughness: 0.85 }), cloth = new THREE.MeshStandardMaterial({ color: 0x6a1e1a, roughness: 0.95, side: THREE.DoubleSide }), bone = new THREE.MeshStandardMaterial({ color: 0xd8ccaa, roughness: 0.8, side: THREE.DoubleSide }), mail = new THREE.MeshStandardMaterial({ color: 0x6a6e72, metalness: 0.4, roughness: 0.7 });
  const put = (bone, geo, m, x, y, z, rx, ry2, rz, sx, sy, sz) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.rotation.set(rx || 0, ry2 || 0, rz || 0); if (sx) o.scale.set(sx, sy, sz); o.castShadow = true; root.add(o); o.updateMatrixWorld(true); bone.attach(o); return o; };
  const sph = (r, ws, hs, p0, pl, t0, tl) => new THREE.SphereGeometry(r, ws || 20, hs || 14, p0 || 0, pl || Math.PI * 2, t0 || 0, tl || Math.PI), box = (w, h, d) => new THREE.BoxGeometry(w, h, d), cyl = (a, b, h, s, open) => new THREE.CylinderGeometry(a, b, h, s || 16, 1, !!open);
  // helmet: rounded bowl, brow band, nasal, cheek plates, and a mail curtain over the neck
  put(B.Head, sph(0.128, 24, 14, 0, Math.PI * 2, 0, Math.PI * 0.55), steel, 0, 1.69, 0.0, 0, 0, 0, 1, 1.08, 1.12); put(B.Head, cyl(0.132, 0.134, 0.035, 24, 1), brass, 0, 1.70, 0.0, 0, 0, 0, 1, 1, 1.12); put(B.Head, box(0.03, 0.11, 0.02), steel, 0, 1.65, 0.148);
  for (const s of [-1, 1]) put(B.Head, box(0.02, 0.1, 0.09), steel, s * 0.122, 1.635, 0.06, 0, s * 0.25, 0); put(B.Head, box(0.018, 0.05, 0.16), brass, 0, 1.83, 0.0); put(B.Head, cyl(0.125, 0.15, 0.14, 20, 1), mail, 0, 1.6, -0.01, 0, 0, 0, 1, 1, 1.05);
  // cuirass, gorget and the faulds
  put(B.spine_03, cyl(0.17, 0.2, 0.06, 24, 1), brass, 0, 1.48, -0.01, 0, 0, 0, 1, 1, 0.8); 
  put(B.neck_01, cyl(0.075, 0.11, 0.07, 20, 1), dsteel, 0, 1.51, -0.01, 0, 0, 0, 1, 1, 0.9);
  put(B.pelvis, cyl(0.175, 0.19, 0.06, 24, 1), leather, 0, 1.05, -0.01, 0, 0, 0, 1, 1, 0.78); put(B.pelvis, box(0.07, 0.06, 0.02), brass, 0, 1.05, 0.15);
  const body = []; root.traverse(n => { if (n.isSkinnedMesh && /Superhero/.test(n.material.name)) body.push(n); }), ax = Math.abs;
  const shell = (m, inR, off, it) => { for (const bm of body) { const g = garbJoin([garbPiece(bm, 0, inR, off, it)]), mm = m.clone(); mm.skinning = true; const k = new THREE.SkinnedMesh(g, mm); k.position.copy(bm.position); k.quaternion.copy(bm.quaternion); k.scale.copy(bm.scale); bm.parent.add(k); k.bind(bm.skeleton, bm.bindMatrix); k.castShadow = true; k.frustumCulled = false; } };
  shell(steel, (x, y) => y >= 1.04 && y <= 1.47 && ax(x) <= 0.2, (x, y) => 0.072 + 0.012 * Math.max(0, 1 - ax(x) / 0.1) * (y > 1.2 ? 1 : 0), 14);   // cuirass with a slight breast ridge
  shell(dsteel, (x, y) => y >= 0.86 && y < 1.04 && ax(x) <= 0.22, () => 0.078, 12);   // faulds
  shell(steel, (x, y) => y >= 0.13 && y <= 0.5, () => 0.05, 10);  // greaves
  shell(dsteel, (x, y) => y < 0.13, () => 0.04, 5);   // sabatons
  shell(steel, (x, y) => ax(x) >= 0.5 && ax(x) <= 0.68 && y > 1.3, () => 0.04, 8);   // vambraces
  shell(dsteel, x => ax(x) > 0.7, () => 0.025, 4);  // gauntlets
  shell(mail, (x, y) => ax(x) >= 0.17 && ax(x) < 0.5 && y > 1.3, () => 0.03, 8);   // mail sleeves
  shell(steel, (x, y) => y >= 0.5 && y < 0.86, () => 0.045, 10);   // cuisses
  // tabard: crimson with a pale sigil, front and back, hung from the belt
  const tab = (z, ry2) => { put(B.pelvis, box(0.2, 0.36, 0.008), cloth, 0, 0.84, z, 0, ry2, 0); put(B.pelvis, new THREE.CircleGeometry(0.045, 16), bone, 0, 0.9, z + Math.sign(z) * 0.006, 0, ry2, 0); };
  tab(0.2, 0); tab(-0.19, Math.PI);
  // short cape off the shoulders
  const cg = new THREE.PlaneGeometry(0.46, 0.5, 4, 6), P = cg.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i); P.setZ(i, -Math.pow(x / 0.23, 2) * 0.05 - (0.25 - y) * 0.12); } cg.computeVertexNormals(); put(B.spine_03, cg, cloth, 0, 1.22, -0.17);
  // pauldrons: three overlapping lames each side
  for (const s of [-1, 1]) { const ua = s < 0 ? B.upperarm_r : B.upperarm_l, cl = s < 0 ? B.clavicle_r : B.clavicle_l; for (let i = 0; i < 3; i++) put(i ? ua : cl, sph(0.105 - i * 0.012, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), i % 2 ? dsteel : steel, s * (0.2 + i * 0.05), 1.51 - i * 0.035, -0.04, 0, 0, -s * (0.35 + i * 0.25), 1, 0.55, 1.0); put(cl, cyl(0.004, 0.004, 0.22, 6), brass, s * 0.21, 1.535, -0.04, 0, 0, Math.PI / 2 - s * 0.35);
    // vambrace + couter + gauntlet
    const la = s < 0 ? B.lowerarm_r : B.lowerarm_l, hd = s < 0 ? B.hand_r : B.hand_l; put(la, sph(0.055, 14, 10), dsteel, s * 0.465, 1.455, -0.085); put(la, cyl(0.06, 0.06, 0.03, 14, 1), brass, s * 0.68, 1.455, -0.07, 0, 0, Math.PI / 2);
    // greaves, knee cops, sabatons
    const cf = s < 0 ? B.calf_r : B.calf_l, ft = s < 0 ? B.foot_r : B.foot_l; put(cf, sph(0.062, 14, 10), dsteel, s * 0.114, 0.54, 0.05, 0, 0, 0, 1, 1.1, 0.7); }
  // sword: arming sword along +Z out of the right fist; shield strapped across the outside of the left forearm
  const sw = new THREE.Group(), bl = new THREE.Mesh(box(0.055, 0.012, 0.8), steel); bl.position.z = 0.5; const tip = new THREE.Mesh(new THREE.ConeGeometry(0.039, 0.1, 4), steel); tip.rotation.x = Math.PI / 2; tip.scale.set(1, 1, 0.3); tip.position.z = 0.94; const fl = new THREE.Mesh(box(0.012, 0.014, 0.6), dsteel); fl.position.set(0, 0.007, 0.45);
  const gd = new THREE.Mesh(box(0.2, 0.03, 0.035), brass); gd.position.z = 0.09; const gp = new THREE.Mesh(cyl(0.017, 0.017, 0.14, 8), leather); gp.rotation.x = Math.PI / 2; const pm = new THREE.Mesh(sph(0.026, 10, 8), brass); pm.position.z = -0.08; sw.add(bl, tip, fl, gd, gp, pm); sw.traverse(o => o.castShadow = true); sw.position.set(0, 0.06, 0.03); B.hand_r.add(sw); sw.userData.tip = tip; sw.userData.base = gd;
  const shG = new THREE.Shape(); shG.moveTo(-0.2, 0.25); shG.lineTo(0.2, 0.25); shG.lineTo(0.2, 0.02); shG.quadraticCurveTo(0.18, -0.2, 0, -0.32); shG.quadraticCurveTo(-0.18, -0.2, -0.2, 0.02); shG.closePath(); const sg = new THREE.ExtrudeGeometry(shG, { depth: 0.03, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.01, bevelSegments: 1 });
  const shield = new THREE.Group(), face = new THREE.Mesh(sg, cloth), rim = new THREE.Mesh(new THREE.ExtrudeGeometry(shG, { depth: 0.012, bevelEnabled: true, bevelSize: 0.024, bevelThickness: 0.004, bevelSegments: 1 }), dsteel); rim.position.z = -0.004; const boss = new THREE.Mesh(sph(0.06, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), steel); boss.rotation.x = Math.PI / 2; boss.position.set(0, 0.02, 0.045); const sig = new THREE.Mesh(new THREE.RingGeometry(0.08, 0.11, 20), bone); sig.position.set(0, 0.02, 0.043);
  shield.add(rim, face, sig, boss); shield.traverse(o => o.castShadow = true); shield.rotation.set(-Math.PI / 2, 0, Math.PI / 2); shield.position.set(0.6, 1.52, -0.07); root.add(shield); shield.updateMatrixWorld(true); B.lowerarm_l.attach(shield);
  root.traverse(n => { if (n.isSkinnedMesh) n.skeleton.pose(); }); root.rotation.y = ry; root.userData.sword = sw; return root; }
// ===== hand-made overhead slash: wind up behind the right shoulder, cut down across the front, follow through low-left =====
// The base pose is Sword_Idle; on top of it the spine twists and the right arm is solved with two-bone IK so the hand rides an arc
// around the shoulder while the blade turns to the keyed direction. Positions/directions are in the character's own frame (+z = facing).
const SWING_KEYS = [   // t: 0..1 of the move; hand: target in body space; blade: direction; yaw/lean: upper-body twist and forward bend (rad); pole: where the elbow points
  { t: 0 },
  { t: 0.3, hand: [-0.2, 1.45, -0.25], blade: [0.2, 0.45, -0.85], yaw: -0.7, lean: -0.15, pole: [-1, 0.9, 0], ease: 's' },
  { t: 0.42, hand: [-0.06, 1.5, 0.3], blade: [0.12, 0.55, 0.8], yaw: -0.3, lean: 0.05, pole: [-0.9, 0.3, 0], ease: 'in' },
  { t: 0.5, hand: [0.0, 1.25, 0.6], blade: [0.1, -0.15, 1], yaw: 0.12, lean: 0.28, pole: [-0.6, -1, 0], ease: 'in' },
  { t: 0.64, hand: [0.3, 0.9, 0.3], blade: [0.8, -0.55, -0.25], yaw: 0.35, lean: 0.32, pole: [-0.3, -1, 0.2], ease: 'out' },
  // recovery: bring the blade back round in front (tip rising) before settling into the guard, so the wrist never flips the sword behind the body
  { t: 0.76, hand: [0.08, 1.0, 0.3], blade: [0.1, 0.25, 1], yaw: 0.18, lean: 0.16, pole: 'idle', ease: 's' },
  { t: 0.88, hand: [-0.16, 0.93, -0.12], blade: [-0.55, 0.38, 0.75], yaw: 0.06, lean: 0.06, pole: 'idle', ease: 's' },
  { t: 1, ease: 's' }];
// lower body track (own timing): weight rocks back on the wind-up, the front (left) foot steps in for the cut, the hips drop and
// turn into it, the back foot pivots, then a small recovery step brings the stance back. hip/fl/fr are body-space offsets (m).
const LEG_KEYS = [
  { t: 0, hip: [0, 0, 0], hy: 0, fl: [0, 0, 0], fr: [0, 0, 0], fry: 0 },
  { t: 0.28, hip: [0, -0.02, -0.08], hy: -0.3, fl: [0, 0.05, -0.06], fr: [0, 0, 0], fry: 0, ease: 's' },
  { t: 0.48, hip: [0.02, -0.08, 0.2], hy: 0.25, fl: [0.03, 0, 0.3], fr: [0, 0, 0], fry: 0.35, ease: 'in', lift: 0.08 },
  { t: 0.66, hip: [0.03, -0.1, 0.24], hy: 0.4, fl: [0.03, 0, 0.3], fr: [0, 0, 0], fry: 0.4, ease: 'out' },
  { t: 0.82, hip: [0.01, -0.04, 0.08], hy: 0.12, fl: [0.01, 0.05, 0.12], fr: [0, 0, 0], fry: 0.15, ease: 's' },
  { t: 1, hip: [0, 0, 0], hy: 0, fl: [0, 0, 0], fr: [0, 0, 0], fry: 0, ease: 's', lift: 0.03 }];
function swingPose(root, k, idle) { const B = root.userData.bones, sw = root.userData.sword, Q = THREE.Quaternion, V3 = THREE.Vector3;
  const keys = SWING_KEYS.map(q => q.hand ? (q.pole === 'idle' ? Object.assign({}, q, { pole: idle.pole }) : q) : Object.assign({}, q, idle)); let i = 0; while (i < keys.length - 2 && k > keys[i + 1].t) i++;
  const A = keys[i], Bk = keys[i + 1]; let u = Math.min(1, Math.max(0, (k - A.t) / (Bk.t - A.t))); const e = Bk.ease; u = e === 'in' ? u * u : e === 'out' ? 1 - (1 - u) * (1 - u) : u * u * (3 - 2 * u);
  const L = (a, b) => a.map((x, j) => x + (b[j] - x) * u), toW = p => root.localToWorld(new V3(...p)), dirW = d => new V3(...d).normalize().transformDirection(root.matrixWorld);
  const setW = (bone, qW) => { const qp = new Q(); bone.parent.getWorldQuaternion(qp); bone.quaternion.copy(qp.invert().multiply(qW)); root.updateMatrixWorld(true); };
  const rotW = (bone, dq) => { const qW = new Q(); bone.getWorldQuaternion(qW); setW(bone, dq.multiply(qW)); };
  const aim = (bone, child, target) => { const p = bone.getWorldPosition(new V3()), cur = child.clone().sub(p).normalize(), want = target.clone().sub(p).normalize(); rotW(bone, new Q().setFromUnitVectors(cur, want)); };
  // ----- lower body -----
  let hipNow = [0, 0, 0];
  { let j = 0; while (j < LEG_KEYS.length - 2 && k > LEG_KEYS[j + 1].t) j++; const G = LEG_KEYS[j], N = LEG_KEYS[j + 1]; let w = Math.min(1, Math.max(0, (k - G.t) / (N.t - G.t))); const lin = w; w = N.ease === 'in' ? w * w : N.ease === 'out' ? 1 - (1 - w) * (1 - w) : w * w * (3 - 2 * w);
    const M3 = (a, b) => a.map((x, q) => x + (b[q] - x) * w), up0 = dirW([0, 1, 0]), Wp = p => root.localToWorld(new V3(...p));
    // remember the planted idle stance before the hips move
    const legs = [['thigh_l', 'calf_l', 'foot_l', M3(G.fl, N.fl), 0], ['thigh_r', 'calf_r', 'foot_r', M3(G.fr, N.fr), G.fry + (N.fry - G.fry) * w]].map(([t, c, f, off, fy]) => {
      const hp = B[t].getWorldPosition(new V3()), kp = B[c].getWorldPosition(new V3()), fp = B[f].getWorldPosition(new V3()), mid = hp.clone().add(fp).multiplyScalar(0.5), fq = new Q(); B[f].getWorldQuaternion(fq);
      const tgt = fp.clone().add(Wp(off).sub(Wp([0, 0, 0]))); if (t === 'thigh_l' && N.lift) tgt.add(up0.clone().multiplyScalar(N.lift * Math.sin(Math.PI * lin)));
      return { t, c, f, tgt, pole: kp.sub(mid).normalize(), fq, fy }; });
    // hips: shift + drop, then turn about the vertical
    hipNow = M3(G.hip, N.hip); const pv = B.pelvis, pw = pv.getWorldPosition(new V3()).add(Wp(hipNow).sub(Wp([0, 0, 0]))); pv.position.copy(pv.parent.worldToLocal(pw)); root.updateMatrixWorld(true);
    rotW(pv, new Q().setFromAxisAngle(up0, G.hy + (N.hy - G.hy) * w));
    // legs: two-bone IK back onto the foot targets, knees keep their idle bend direction, feet keep their idle orientation (+ pivot)
    for (const L2 of legs) { const Hh = B[L2.t].getWorldPosition(new V3()), K0 = B[L2.c].getWorldPosition(new V3()), F0 = B[L2.f].getWorldPosition(new V3()), l1 = K0.distanceTo(Hh), l2 = F0.distanceTo(K0), T = L2.tgt.clone(); let dd = T.distanceTo(Hh); if (dd > l1 + l2 - 0.003) { T.sub(Hh).setLength(l1 + l2 - 0.003).add(Hh); dd = l1 + l2 - 0.003; }
      const ax = T.clone().sub(Hh).normalize(), aa = (l1 * l1 - l2 * l2 + dd * dd) / (2 * dd), hh = Math.sqrt(Math.max(0, l1 * l1 - aa * aa)), pn = L2.pole.clone().sub(ax.clone().multiplyScalar(ax.dot(L2.pole))).normalize(), Kn = Hh.clone().add(ax.clone().multiplyScalar(aa)).add(pn.multiplyScalar(hh));
      aim(B[L2.t], B[L2.c].getWorldPosition(new V3()), Kn); aim(B[L2.c], B[L2.f].getWorldPosition(new V3()), T); setW(B[L2.f], new Q().setFromAxisAngle(up0, L2.fy).multiply(L2.fq)); } }
  // spine twist about the body's up axis
  const yaw = A.yaw + (Bk.yaw - A.yaw) * u, lean = A.lean + (Bk.lean - A.lean) * u, up = dirW([0, 1, 0]), side = dirW([1, 0, 0]); for (const [n, f] of [['spine_01', 0.45], ['spine_02', 0.35], ['spine_03', 0.2]]) { rotW(B[n], new Q().setFromAxisAngle(up, yaw * f)); rotW(B[n], new Q().setFromAxisAngle(side, lean * f)); }
  // hand target: interpolate direction (slerp) and distance around the shoulder so the path arcs instead of cutting through the head
  const S = B.upperarm_r.getWorldPosition(new V3()), hA = toW(A.hand.map((x, q) => x + hipNow[q])).sub(S), hB = toW(Bk.hand.map((x, q) => x + hipNow[q])).sub(S), dA = hA.clone().normalize(), dB = hB.clone().normalize();
  const dq = new Q().setFromUnitVectors(dA, dB), dir = dA.clone().applyQuaternion(new Q().slerp(dq, u)), H = S.clone().add(dir.multiplyScalar(hA.length() + (hB.length() - hA.length()) * u));
  // two-bone IK
  const E0 = B.lowerarm_r.getWorldPosition(new V3()), H0 = B.hand_r.getWorldPosition(new V3()), L1 = E0.distanceTo(S), L2 = H0.distanceTo(E0); let d = H.distanceTo(S); if (d > L1 + L2 - 0.002) { H.sub(S).setLength(L1 + L2 - 0.002).add(S); d = L1 + L2 - 0.002; }
  const ax = H.clone().sub(S).normalize(), a = (L1 * L1 - L2 * L2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, L1 * L1 - a * a)), P = dirW(L(A.pole, Bk.pole)), n = P.sub(ax.clone().multiplyScalar(ax.dot(P))).normalize(), E = S.clone().add(ax.clone().multiplyScalar(a)).add(n.multiplyScalar(h));
  aim(B.upperarm_r, B.lowerarm_r.getWorldPosition(new V3()), E); aim(B.lowerarm_r, B.hand_r.getWorldPosition(new V3()), H);
  // blade direction
  const bA = new V3(...A.blade).normalize(), bB = new V3(...Bk.blade).normalize(), bd = bA.clone().applyQuaternion(new Q().slerp(new Q().setFromUnitVectors(bA, bB), u)), want = bd.transformDirection(root.matrixWorld);
  const cur = sw.userData.tip.getWorldPosition(new V3()).sub(sw.userData.base.getWorldPosition(new V3())).normalize(); rotW(B.hand_r, new Q().setFromUnitVectors(cur, want));
  // edge leads: roll the sword about its own axis so the cutting edge (its width) faces the way the blade is travelling; fades out when the blade is nearly still
  if (keys.blade !== false) { const bAt = kk => { let i2 = 0; while (i2 < keys.length - 2 && kk > keys[i2 + 1].t) i2++; const A2 = keys[i2], B2 = keys[i2 + 1]; let u2 = Math.min(1, Math.max(0, (kk - A2.t) / (B2.t - A2.t))); const e2 = B2.ease; u2 = e2 === 'in' ? u2 * u2 : e2 === 'out' ? 1 - (1 - u2) * (1 - u2) : u2 * u2 * (3 - 2 * u2); const a2 = new V3(...A2.blade).normalize(), b2 = new V3(...B2.blade).normalize(); return a2.applyQuaternion(new Q().slerp(new Q().setFromUnitVectors(a2, b2), u2)); };
    const tr = bAt(Math.min(1, k + 0.02)).sub(bAt(Math.max(0, k - 0.02))), sp = tr.length(); tr.addScaledVector(bd, -tr.dot(bd)); const wgt = Math.min(1, Math.max(0, (sp - 0.04) / 0.12));
    if (wgt > 0 && tr.lengthSq() > 1e-6) { tr.normalize().transformDirection(root.matrixWorld); sw.updateMatrixWorld(true); const ex = new V3().setFromMatrixColumn(sw.matrixWorld, 0).normalize(), ax2 = want.clone(); ex.addScaledVector(ax2, -ex.dot(ax2)).normalize(); let ang = Math.atan2(ex.clone().cross(tr).dot(ax2), ex.dot(tr)); if (ang > Math.PI / 2) ang -= Math.PI; if (ang < -Math.PI / 2) ang += Math.PI; rotW(B.hand_r, new Q().setFromAxisAngle(ax2, ang * wgt)); } } }
// read the idle stance in body space, so the move starts and ends exactly on Sword_Idle
function swingProbe(root, k) { const inv = new THREE.Matrix4().copy(root.matrixWorld).invert(), B = root.userData.bones, bp = n => { const v = B[n].getWorldPosition(new THREE.Vector3()).applyMatrix4(inv); return [+v.x.toFixed(2), +v.y.toFixed(2), +v.z.toFixed(2)]; }; (window.__pr = window.__pr || []).push([+k.toFixed(2), 'pel', bp('pelvis'), 'fl', bp('foot_l'), 'fr', bp('foot_r'), 'hd', bp('Head'), 'hand', bp('hand_r')]); }
function swingIdle(root) { const B = root.userData.bones, sw = root.userData.sword, V3 = THREE.Vector3, inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const h = B.hand_r.getWorldPosition(new V3()).applyMatrix4(inv), b = sw.userData.tip.getWorldPosition(new V3()).applyMatrix4(inv).sub(sw.userData.base.getWorldPosition(new V3()).applyMatrix4(inv)).normalize();
  const sh = B.upperarm_r.getWorldPosition(new V3()).applyMatrix4(inv), el = B.lowerarm_r.getWorldPosition(new V3()).applyMatrix4(inv), ax = h.clone().sub(sh).normalize(), pe = el.clone().sub(sh); pe.sub(ax.clone().multiplyScalar(pe.dot(ax))).normalize();
  return { hand: [h.x, h.y, h.z], blade: [b.x, b.y, b.z], yaw: 0, lean: 0, pole: [pe.x, pe.y, pe.z] }; }
