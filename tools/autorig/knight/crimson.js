// ===== Crimson knight: the user's Meshy body + five Meshy armour pieces, auto-rigged onto the hero skeleton =====
// body: warped to the hero's T-pose proportions, skin weights copied from the nearest hero-body vertices
// armour: each piece fitted over the body in the pose it was modelled in (arms down / angled), weights copied from the posed body
const CRIMSON_FILES = { body: 'f4176411', helm: '89c17013', chest: '82df0a9b', gloves: 'bfc28769', legs: '0ea263a5', boots: 'fa32c872' };
const CRIMSON_ORDER = ['legs', 'boots', 'chest', 'gloves', 'helm'];   // 2D layer order (bottom to top)
async function loadCrimson(GL) { const out = {}; await Promise.all(Object.entries(CRIMSON_FILES).map(([k, f]) => new Promise((ok, no) => GL.load('gear/' + f + '.glb', g => { let m = null; g.scene.traverse(n => { if (n.isMesh && !m) m = n; }); g.scene.updateMatrixWorld(true); const geo = m.geometry.clone(); geo.applyMatrix4(m.matrixWorld); out[k] = { geo, mat: m.material }; ok(); }, null, no)))); return out; }

const CR = { V: (x, y, z) => new THREE.Vector3(x, y, z) };
// world-space positions of a mesh's vertices in its current pose (CPU skinning when skinned)
function crPosed(mesh) { const P = mesh.geometry.attributes.position, out = new Float32Array(P.count * 3), v = new THREE.Vector3(); mesh.updateMatrixWorld(true);
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); if (mesh.isSkinnedMesh) { mesh.boneTransform(i, v); } v.applyMatrix4(mesh.matrixWorld); out[i * 3] = v.x; out[i * 3 + 1] = v.y; out[i * 3 + 2] = v.z; } return out; }
// k-nearest weight transfer through a uniform grid; srcW = [idx(Uint16 x4), w(Float x4)] per source vertex
function crTransfer(dstPos, srcPos, srcIdx, srcW, k, allow) { const cs = 0.06, G = new Map(), key = (x, y, z) => x + ',' + y + ',' + z, n = srcPos.length / 3;
  for (let i = 0; i < n; i++) { if (allow && !allow(i)) continue; const c = key(Math.floor(srcPos[i * 3] / cs), Math.floor(srcPos[i * 3 + 1] / cs), Math.floor(srcPos[i * 3 + 2] / cs)); let a = G.get(c); if (!a) G.set(c, a = []); a.push(i); }
  const m = dstPos.length / 3, SI = new Uint16Array(m * 4), SW = new Float32Array(m * 4), best = [];
  for (let j = 0; j < m; j++) { const x = dstPos[j * 3], y = dstPos[j * 3 + 1], z = dstPos[j * 3 + 2], cx = Math.floor(x / cs), cy = Math.floor(y / cs), cz = Math.floor(z / cs); best.length = 0;
    for (let r = 1; r <= 8 && best.length < k; r++) { best.length = 0; for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) for (let c = -r; c <= r; c++) { const L = G.get(key(cx + a, cy + b, cz + c)); if (!L) continue; for (const i of L) { const dx = srcPos[i * 3] - x, dy = srcPos[i * 3 + 1] - y, dz = srcPos[i * 3 + 2] - z; best.push([dx * dx + dy * dy + dz * dz, i]); } } }
    best.sort((p, q) => p[0] - q[0]); const acc = {}; const use = best.slice(0, k), d0 = Math.sqrt(use[0] ? use[0][0] : 1) + 0.01;
    for (const [d2, i] of use) { const wi = 1 / (Math.sqrt(d2) + d0 * 0.5); for (let q = 0; q < 4; q++) { const bw = srcW[i * 4 + q]; if (bw > 0) acc[srcIdx[i * 4 + q]] = (acc[srcIdx[i * 4 + q]] || 0) + bw * wi; } }
    const top = Object.entries(acc).sort((p, q) => q[1] - p[1]).slice(0, 4), s = top.reduce((t, e) => t + e[1], 0) || 1; top.forEach(([bi, w], q) => { SI[j * 4 + q] = +bi; SW[j * 4 + q] = w / s; }); }
  return [SI, SW]; }
// plain 4-wide copy of a (possibly interleaved / normalised) attribute
function crFlat(A, T) { const o = new T(A.count * 4); for (let i = 0; i < A.count; i++) { o[i * 4] = A.getX(i); o[i * 4 + 1] = A.getY(i); o[i * 4 + 2] = A.getZ(i); o[i * 4 + 3] = A.getW(i); } return o; }
// rotate a bone by a world-space quaternion (keeps children attached)
function crRotW(bone, qw) { bone.updateMatrixWorld(true); const pq = new THREE.Quaternion(); bone.parent.getWorldQuaternion(pq); const local = pq.clone().invert().multiply(qw).multiply(pq); bone.quaternion.premultiply(local); bone.updateMatrixWorld(true); }
// landmarks of a T-posed body point cloud (y up, feet at 0)
function crMarks(P) { const n = P.length / 3; let top = -9, bot = 9; for (let i = 0; i < n; i++) { top = Math.max(top, P[i * 3 + 1]); bot = Math.min(bot, P[i * 3 + 1]); } const H = top - bot;
  let crotch = 9; for (let i = 0; i < n; i++) { const x = P[i * 3], y = P[i * 3 + 1] - bot; if (Math.abs(x) < 0.012 * H && y > 0.25 * H && y < 0.7 * H) crotch = Math.min(crotch, y); }
  const side = s => { let tip = 0; for (let i = 0; i < n; i++) tip = Math.max(tip, s * P[i * 3]); const pts = []; for (let f = 0.42; f <= 0.86; f += 0.04) { const x0 = tip * f, ys = []; for (let i = 0; i < n; i++) if (Math.abs(s * P[i * 3] - x0) < 0.01 * H) ys.push(P[i * 3 + 1] - bot); if (ys.length) pts.push([x0, (Math.min(...ys) + Math.max(...ys)) / 2]); }
    const mx = pts.reduce((a, p) => a + p[0], 0) / pts.length, my = pts.reduce((a, p) => a + p[1], 0) / pts.length; let sxy = 0, sxx = 0; for (const [x, y] of pts) { sxy += (x - mx) * (y - my); sxx += (x - mx) ** 2; } const k = sxy / sxx; return { tip, slope: k, y0: my - k * mx }; };
  return { top, bot, H, crotch, L: side(1), R: side(-1) }; }

function buildCrimson(hero, GEAR, opt) { opt = opt || {}; const root = hero({ hair: 0, over: 0, weapon: 0, cut: 'short' }), B = root.userData.bones, ry = root.rotation.y; root.rotation.y = 0;
  root.traverse(n => { if (n.isSkinnedMesh) n.skeleton.pose(); }); root.updateMatrixWorld(true);
  let hb = null; root.traverse(n => { if (n.isSkinnedMesh && /Superhero/.test(n.material.name)) hb = hb || n; });
  root.traverse(n => { if (n.isMesh) n.visible = false; });
  const bones = hb.skeleton.bones, HP = crPosed(hb), HI = crFlat(hb.geometry.attributes.skinIndex, Uint16Array), HW = crFlat(hb.geometry.attributes.skinWeight, Float32Array), HM = crMarks(HP);
  // ---- body: normalise, then piecewise-map to the hero's proportions ----
  const bg = GEAR.body.geo.clone(); bg.computeBoundingBox(); const bb = bg.boundingBox, s0 = HM.H / (bb.max.y - bb.min.y); bg.translate(-(bb.max.x + bb.min.x) / 2, -bb.min.y, -(bb.max.z + bb.min.z) / 2); bg.scale(s0, s0, s0);
  const BP = bg.attributes.position, MP = new Float32Array(BP.array), MM = crMarks(MP);
  if (opt.apose) return buildApose(root, B, hb, bones, HP, HI, HW, HM, bg, GEAR, opt, ry);
  const ymap = y => { const a = [[0, 0], [MM.crotch, HM.crotch], [MM.L.y0 + MM.L.slope * MM.L.tip * 0.25, HM.L.y0 + HM.L.slope * HM.L.tip * 0.25], [MM.H, HM.H]]; for (let i = 0; i + 1 < a.length; i++) if (y <= a[i + 1][0] || i === a.length - 2) { const t = (y - a[i][0]) / (a[i + 1][0] - a[i][0]); return a[i][1] + t * (a[i + 1][1] - a[i][1]); } };
  // shoulder pivots of the hero (upper-arm joints) and matching points on the Meshy body
  const sh = { L: B.upperarm_l.getWorldPosition(CR.V()), R: B.upperarm_r.getWorldPosition(CR.V()) };
  for (let i = 0; i < BP.count; i++) { let x = MP[i * 3], y = MP[i * 3 + 1], z = MP[i * 3 + 2]; y = ymap(y);
    for (const [S, s] of [['L', 1], ['R', -1]]) { const mk = MM[S], hk = HM[S], px = Math.abs(sh[S].x), ax = s * x; const blend = Math.max(0, Math.min(1, (ax - px * 0.85) / (px * 0.5))); if (blend <= 0) continue;
      // along-arm: rescale length; across-arm: keep offset from the arm axis, re-lay onto the hero's axis
      const yAxisM = ymap(mk.y0 + mk.slope * ax), off = y - yAxisM, u = (ax - px) * ((hk.tip - px) / (mk.tip - px)), nx = px + u, ny = hk.y0 + hk.slope * nx + off;
      x = x + (s * nx - x) * blend; y = y + (ny - y) * blend; }
    MP[i * 3] = x; MP[i * 3 + 1] = y; MP[i * 3 + 2] = z; }
  // align depth: torso centre at chest height
  const zc = (P, y0, y1) => { let a = 9, b = -9; for (let i = 0; i < P.length / 3; i++) if (P[i * 3 + 1] > y0 && P[i * 3 + 1] < y1 && Math.abs(P[i * 3]) < 0.12) { a = Math.min(a, P[i * 3 + 2]); b = Math.max(b, P[i * 3 + 2]); } return (a + b) / 2; };
  const dz = zc(HP, HM.H * 0.7, HM.H * 0.75) - zc(MP, HM.H * 0.7, HM.H * 0.75); for (let i = 0; i < BP.count; i++) MP[i * 3 + 2] += dz;
  BP.array.set(MP); BP.needsUpdate = true; bg.computeVertexNormals(); bg.computeBoundingSphere();
  const [SI, SW] = crTransfer(MP, HP, HI, HW, 5); bg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4)); bg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4));
  const skinMat = m => { const c = m.clone(); c.skinning = true; if (c.metalness != null) { c.envMapIntensity = 1; } return c; };
  const bindAt = (geo, mat, name) => { const sk = new THREE.Skeleton(bones); const m = new THREE.SkinnedMesh(geo, skinMat(mat)); m.name = name; root.add(m); m.updateMatrixWorld(true); m.bind(sk, m.matrixWorld); m.castShadow = true; m.frustumCulled = false; return m; };
  let mx = 0; for (const v of SI) mx = Math.max(mx, v); window.__dbg = [mx, bones.length, HI.constructor.name, HI.reduce((a, b) => Math.max(a, b), 0), SW.slice(0, 8).join()]; const body = bindAt(bg, GEAR.body.mat, 'cr_body'); body.userData.layer = 'body';
  root.userData.crimson = { body, parts: {}, marks: { HM, MM } };
  // ---- armour ----
  const R = root.userData.crimson;
  const poseArms = (deg) => { hb.skeleton.pose(); root.updateMatrixWorld(true); const a = deg * Math.PI / 180; crRotW(B.upperarm_l, new THREE.Quaternion().setFromAxisAngle(CR.V(0, 0, 1), -a)); crRotW(B.upperarm_r, new THREE.Quaternion().setFromAxisAngle(CR.V(0, 0, 1), a)); root.updateMatrixWorld(true); };
  const FIT = Object.assign({
    helm: { bone: 'Head', s: 0.34, p: [0, 1.665, 0.0] },
    chest: { arms: 50, bones: /spine|clavicle|upperarm|lowerarm|neck|pelvis/, s: 0.8, p: [0, 1.28, 0], autoZ: [1.1, 1.45, 0.16] },
    gloves: { arms: 84, bones: /arm|hand|index|middle|ring|pinky|thumb/, side: ['lowerarm', 'middle_04_leaf'], off: [0, 0.05, 0], k: 1 },
    legs: { arms: 0, bones: /pelvis|thigh|calf|spine_01/, s: 0.62, p: [0, 0.83, 0.0], autoZ: [0.7, 1.0, 0.25] },
    boots: { arms: 0, bones: /calf|foot|ball|thigh/, side: ['calf', 'foot'], off: [0, 0.0, 0.05], offB: [0, -0.095, 0.085], anchor: 0, k: 1, wx: 1.15, wz: 1.15 } }, opt.fit || {});
  // split a geometry into its left (+x) and right (-x) halves (two separate shells in the source)
  const splitX = g => { const ix = g.index ? g.index.array : null, P = g.attributes.position, parts = [[], []]; const tri = ix ? ix.length / 3 : P.count / 3;
    for (let t = 0; t < tri; t++) { const a = ix ? ix[t * 3] : t * 3, b = ix ? ix[t * 3 + 1] : t * 3 + 1, c = ix ? ix[t * 3 + 2] : t * 3 + 2, cx = P.getX(a) + P.getX(b) + P.getX(c); parts[cx >= 0 ? 0 : 1].push(a, b, c); }
    return parts.map(L => { const o = g.clone(); o.setIndex(L); return o; }); };
  const centre = (g, sel) => { const P = g.attributes.position; let n = 0, x = 0, z = 0, y0 = 9, y1 = -9; for (let i = 0; i < P.count; i++) { const y = P.getY(i); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } for (let i = 0; i < P.count; i++) { const y = P.getY(i); if (!sel || sel((y - y0) / (y1 - y0))) { x += P.getX(i); z += P.getZ(i); n++; } } return [x / n, z / n, y0, y1]; };
  const usedIdx = g => { if (!g.index) return null; const u = new Set(g.index.array); return u; };
  const bodyBox = (P, y0, y1, xs) => { let za = 9, zb = -9, xa = 9, xb = -9; for (let i = 0; i < P.length / 3; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; if (y < y0 || y > y1 || (xs && !xs(x))) continue; za = Math.min(za, z); zb = Math.max(zb, z); xa = Math.min(xa, x); xb = Math.max(xb, x); } return { zc: (za + zb) / 2, xc: (xa + xb) / 2, d: zb - za, w: xb - xa }; };
  const W = b => b.getWorldPosition(CR.V());
  for (const k of CRIMSON_ORDER) { if (!GEAR[k]) continue; const F = FIT[k], g0 = GEAR[k].geo.clone(); g0.computeBoundingBox(); const b = g0.boundingBox; g0.translate(-(b.max.x + b.min.x) / 2, -(b.max.y + b.min.y) / 2, -(b.max.z + b.min.z) / 2); if (F.ry) g0.rotateY(F.ry);
    if (F.bone) { const g = g0; g.scale(F.s, F.s * (F.sy || 1), F.s * (F.sz || 1)); g.translate(...F.p); const m = new THREE.Mesh(g, GEAR[k].mat.clone()); m.castShadow = true; root.add(m); m.updateMatrixWorld(true); B[F.bone].attach(m); m.userData.layer = k; R.parts[k] = m; continue; }
    poseArms(F.arms); const BPp = crPosed(body); let g;
    if (F.side) { // two shells, each laid along its limb: top-centre -> joint A, bottom-centre -> joint B
      const halves = splitX(g0).map((h, si) => { const S = si === 0 ? 'l' : 'r', ja = W(B[F.side[0] + '_' + S]), jb = W(B[F.side[1] + '_' + S]); const P = h.attributes.position, U = usedIdx(h); let y0 = 9, y1 = -9; for (const i of U) { y0 = Math.min(y0, P.getY(i)); y1 = Math.max(y1, P.getY(i)); }
        let tx = 0, tz = 0, tn = 0, bx = 0, bz = 0, bn = 0; for (const i of U) { const t = (P.getY(i) - y0) / (y1 - y0); if (t > 0.9) { tx += P.getX(i); tz += P.getZ(i); tn++; } if (t < 0.12) { bx += P.getX(i); bz += P.getZ(i); bn++; } }
        const top = CR.V(tx / tn, y1, tz / tn), bot = CR.V(bx / bn, y0, bz / bn), axS = top.clone().sub(bot), ja2 = ja.clone().add(CR.V(...(F.off || [0, 0, 0]))), jb2 = jb.clone().add(CR.V(...(F.offB || [0, 0, 0]))), axT = ja2.clone().sub(jb2);
        const sc = axT.length() / axS.length() * (F.k || 1), q = new THREE.Quaternion().setFromUnitVectors(axS.clone().normalize(), axT.clone().normalize()); if (F.twist) q.multiply(new THREE.Quaternion().setFromAxisAngle(axS.clone().normalize(), (si ? -1 : 1) * F.twist));
        const M = new THREE.Matrix4().compose(CR.V(), q, CR.V(sc * (F.wx || 1), sc, sc * (F.wz || 1))); const c = bot.clone().lerp(top, F.anchor == null ? 0 : F.anchor), tgt = jb2.clone().lerp(ja2, F.anchor == null ? 0 : F.anchor); h.translate(-c.x, -c.y, -c.z); h.applyMatrix4(M); h.translate(tgt.x, tgt.y, tgt.z); return h; });
      g = halves[0]; const ia = Array.from(halves[0].index.array).concat(Array.from(halves[1].index.array)); // the two halves share one vertex buffer only if untouched; rebuild a merged non-indexed copy
      const A = halves[0].toNonIndexed(), Bh = halves[1].toNonIndexed(); g = new THREE.BufferGeometry(); for (const name of Object.keys(A.attributes)) { const a1 = A.attributes[name], a2 = Bh.attributes[name], arr = new a1.array.constructor(a1.array.length + a2.array.length); arr.set(a1.array); arr.set(a2.array, a1.array.length); g.setAttribute(name, new THREE.BufferAttribute(arr, a1.itemSize, a1.normalized)); } }
    else { g = g0; g.scale(F.s * (F.sx || 1), F.s * (F.sy || 1), F.s * (F.sz || 1)); g.translate(...F.p); if (F.autoZ) { g.computeBoundingBox(); const bb2 = g.boundingBox, bx = bodyBox(BPp, F.autoZ[0], F.autoZ[1], x => Math.abs(x) < F.autoZ[2]); g.translate(0, 0, bx.zc - (bb2.max.z + bb2.min.z) / 2 + (F.dz || 0)); } }
    const P = g.attributes.position.array, okB = F.bones ? new Set(bones.map((b, i) => F.bones.test(b.name) ? i : -1).filter(i => i >= 0)) : null, [ai, aw] = crTransfer(P, BPp, SI, SW, 8, okB ? (i => okB.has(SI[i * 4]) && SW[i * 4] > 0.3) : null);
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(ai, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(aw, 4)); const m = bindAt(g, GEAR[k].mat, 'cr_' + k); m.userData.layer = k; R.parts[k] = m; }
  hb.skeleton.pose(); root.updateMatrixWorld(true);
  // sword in the right fist (same as the old knight so the cut / spin code drives it unchanged)
  crSword(root, B);
  root.rotation.y = ry; return root; }

// which meshes draw in a given layer pass: 'body' = body + sword (+ shadow); a part name = only that piece, the body as a depth mask pushed slightly inward
function crimsonLayer(root, layer) { const R = root.userData.crimson; if (!R.mask) { R.mask = new Map(); } const tr = root.userData.trail; if (tr) { tr.userData.layer = 'body'; }
  root.traverse(n => { if (!n.isMesh || !n.userData.layer && !(n.parent && n.parent.userData && n.parent.userData.layer)) return; const L = n.userData.layer || n.parent.userData.layer;
    if (layer === 'all') { n.visible = true; if (R.mask.has(n)) n.material = R.mask.get(n)[0]; return; }
    if (L === layer) { n.visible = true; if (R.mask.has(n)) n.material = R.mask.get(n)[0]; return; }
    if (L === 'body' && layer !== 'body') { if (!R.mask.has(n)) { const mm = new THREE.MeshNormalMaterial({ colorWrite: /maskdbg/.test(location.search), skinning: !!n.isSkinnedMesh }); mm.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <project_vertex>', 'transformed -= normalize(objectNormal) * 0.018;\n#include <project_vertex>'); }; R.mask.set(n, [n.material, mm]); } n.material = R.mask.get(n)[1]; n.visible = true; return; }
    n.visible = false; }); }

// ===== single-mesh A-posed character (the user's paladin): pose the hero's arms to match, copy weights there, bind in that pose =====
function crArmsDown(root, hb, B, deg) { hb.skeleton.pose(); root.updateMatrixWorld(true); const a = deg * Math.PI / 180; crRotW(B.upperarm_l, new THREE.Quaternion().setFromAxisAngle(CR.V(0, 0, 1), -a)); crRotW(B.upperarm_r, new THREE.Quaternion().setFromAxisAngle(CR.V(0, 0, 1), a)); root.updateMatrixWorld(true); }
function buildApose(root, B, hb, bones, HP, HI, HW, HM, bg, GEAR, opt, ry) {
  const BP = bg.attributes.position, MP = BP.array, n = BP.count;
  // fingertip (outermost vertex) of the model on each side
  const ext = s => { let bi = 0, bx = -9; for (let i = 0; i < n; i++) if (s * MP[i * 3] > bx) { bx = s * MP[i * 3]; bi = i; } return [MP[bi * 3], MP[bi * 3 + 1]]; };
  const tL = ext(1), tR = ext(-1); let best = null;
  for (let d = 0; d <= 85; d += 1) { crArmsDown(root, hb, B, d); const P = crPosed(hb); let hx = -9, hy = 0; for (let i = 0; i < P.length / 3; i++) if (P[i * 3] > hx) { hx = P[i * 3]; hy = P[i * 3 + 1]; } const e = Math.hypot(hx - tL[0], hy - tL[1]); if (!best || e < best[0]) best = [e, d, hx, hy]; }
  const deg = opt.armDeg != null ? opt.armDeg : best[1]; window.__apose = { best, tL, tR, deg };
  crArmsDown(root, hb, B, deg); const HPa = crPosed(hb);
  // depth: torso centre at chest height
  const zc = (P, y0, y1) => { let a = 9, b = -9; for (let i = 0; i < P.length / 3; i++) if (P[i * 3 + 1] > y0 && P[i * 3 + 1] < y1 && Math.abs(P[i * 3]) < 0.12) { a = Math.min(a, P[i * 3 + 2]); b = Math.max(b, P[i * 3 + 2]); } return (a + b) / 2; };
  const dz = zc(HPa, HM.H * 0.7, HM.H * 0.75) - zc(MP, HM.H * 0.7, HM.H * 0.75); for (let i = 0; i < n; i++) MP[i * 3 + 2] += dz;
  BP.needsUpdate = true; bg.computeBoundingSphere();
  // legs: the model stands feet-apart; shear each leg in so its ankle sits under the rig's foot (0 at the hip, full at the ankle; the centre tabard is left alone)
  if (opt.legIn !== 0) { const LI = opt.legIn == null ? 1 : opt.legIn; for (const s of [1, -1]) { const S = s > 0 ? 'l' : 'r', th = B['thigh_' + S].getWorldPosition(CR.V()), fo = B['foot_' + S].getWorldPosition(CR.V()); let ax = 0, an = 0; for (let i = 0; i < n; i++) { const y = MP[i * 3 + 1], x = MP[i * 3] * s; if (x > 0.05 && Math.abs(y - fo.y) < 0.06) { ax += x; an++; } }
    const d = (Math.abs(fo.x) - ax / an) * LI, yH = th.y, yA = fo.y; window.__legIn = (window.__legIn || []).concat([[S, (ax / an).toFixed(3), fo.x.toFixed(3), d.toFixed(3)]]);
    for (let i = 0; i < n; i++) { const x = MP[i * 3], y = MP[i * 3 + 1]; if (x * s <= 0 || y >= yH) continue; const t = Math.min(1, (yH - y) / (yH - yA)), c = Math.min(1, Math.max(0, (x * s - 0.02) / 0.1)), cc = c * c * (3 - 2 * c); MP[i * 3] += s * d * t * cc; } } bg.computeVertexNormals(); }
  let [SI, SW] = crTransfer(MP, HPa, HI, HW, opt.k || 6);
  if (opt.fix) opt.fix(MP, SI, SW, bones);
  bg.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(SI, 4)); bg.setAttribute('skinWeight', new THREE.Float32BufferAttribute(SW, 4));
  const mat = GEAR.body.mat.clone(); mat.skinning = true; if (opt.mat) opt.mat(mat);
  const sk = new THREE.Skeleton(bones), body = new THREE.SkinnedMesh(bg, mat); body.name = 'cr_body'; root.add(body); body.updateMatrixWorld(true); body.bind(sk, body.matrixWorld); body.castShadow = true; body.frustumCulled = false; body.userData.layer = 'body';
  root.userData.crimson = { body, parts: {}, marks: { HM } };
  // weapons are placed from the model's own hands while it is still in its modelled pose: the grip through the right fist, the shield strapped to the outside of the left forearm
  root.updateMatrixWorld(true); const idx = {}; bones.forEach((b, i) => idx[b.name] = i);
  const cent = re => { const c = CR.V(), m = CR.V(-9, -9, -9), q = CR.V(9, 9, 9); let k = 0; for (let i = 0; i < n; i++) { const b = bones[SI[i * 4]]; if (SW[i * 4] > 0.5 && re.test(b.name)) { c.x += MP[i * 3]; c.y += MP[i * 3 + 1]; c.z += MP[i * 3 + 2]; k++; } } return k ? c.multiplyScalar(1 / k) : null; };
  if (opt.weapon !== 0) { const sw = crSword(root, B), go = opt.grip || {}, P = n2 => B[n2].getWorldPosition(CR.V());
    // the mesh gauntlet has no finger weights, so the grip goes through the gauntlet itself: a slice of the hand part way from wrist to fingertips; axis across the palm (pinky -> index), blade out on the thumb side, edges in the wrist->fingers line (up/down when the hand hangs)
    const wr = P('hand_r'), tipB = P('middle_04_leaf_r'), u = tipB.clone().sub(wr), L = u.length(); u.normalize(); const ax = P('index_01_r').sub(P('pinky_01_r')); ax.addScaledVector(u, -ax.dot(u)).normalize(); const kn = ax.clone().cross(u).normalize();
    let he = 0; for (let i = 0; i < n; i++) { const vx = MP[i * 3] - wr.x, vy = MP[i * 3 + 1] - wr.y, vz = MP[i * 3 + 2] - wr.z, pr = vx * u.x + vy * u.y + vz * u.z; if (pr > 0.3 || vx * vx + vy * vy + vz * vz - pr * pr > 0.1 * 0.1) continue; he = Math.max(he, pr); } const L2 = Math.min(L, he);
    const bk = go.back == null ? 0.07 : go.back, c = CR.V(); let k = 0; for (let i = 0; i < n; i++) { const vx = MP[i * 3] - wr.x, vy = MP[i * 3 + 1] - wr.y, vz = MP[i * 3 + 2] - wr.z, pr = vx * u.x + vy * u.y + vz * u.z; if (Math.abs(pr - (he - bk)) > 0.015) continue; const r2 = vx * vx + vy * vy + vz * vz - pr * pr; if (r2 > 0.09 * 0.09) continue; c.x += MP[i * 3]; c.y += MP[i * 3 + 1]; c.z += MP[i * 3 + 2]; k++; }
    if (k) c.multiplyScalar(1 / k); else c.copy(wr).addScaledVector(u, he - bk); c.addScaledVector(ax, go.al || 0).addScaledVector(kn, go.kn || 0);
    const ed = u.clone().addScaledVector(ax, -u.dot(ax)).normalize(), M = new THREE.Matrix4().makeBasis(ed, ax.clone().cross(ed), ax); B.hand_r.remove(sw); root.add(sw); sw.position.copy(root.worldToLocal(c.clone())); sw.quaternion.setFromRotationMatrix(M).premultiply(root.getWorldQuaternion(new THREE.Quaternion()).invert()); if (go.tilt) sw.rotateY(go.tilt); sw.updateMatrixWorld(true); B.hand_r.attach(sw); window.__grip = [k, +L2.toFixed(3), c.toArray().map(v => v.toFixed(3)), ax.toArray().map(v => v.toFixed(2)), kn.toArray().map(v => v.toFixed(2))]; }
  if (opt.shield) { const fa = cent(/^lowerarm_l$/), hd = B.hand_l.getWorldPosition(CR.V()), el = B.lowerarm_l.getWorldPosition(CR.V()); if (fa) { const S = opt.shield, up = el.clone().sub(hd).normalize(), out = CR.V(fa.x, 0, 0).normalize(); out.addScaledVector(up, -out.dot(up)).normalize(); const x = up.clone().cross(out), M = new THREE.Matrix4().makeBasis(x, up, out);
      const g = crShield(root, B, {}); const pos = fa.clone().addScaledVector(out, S.out == null ? 0.12 : S.out).addScaledVector(up, S.up == null ? -0.12 : S.up); B.lowerarm_l.remove(g); root.add(g); g.position.copy(pos); g.quaternion.setFromRotationMatrix(M); g.rotateY(S.yaw == null ? 0 : S.yaw); if (S.tilt) g.rotateZ(S.tilt); g.updateMatrixWorld(true); B.lowerarm_l.attach(g); root.userData.shield = g; window.__fa = [fa.toArray().map(v => v.toFixed(3)), out.toArray().map(v => v.toFixed(2))]; } }
  root.userData.apose = bones.map(b => [b, b.quaternion.clone(), b.position.clone()]);
  hb.skeleton.pose(); root.updateMatrixWorld(true);
  root.rotation.y = ry; return root; }

function crSword(root, B) {
  const steel = new THREE.MeshStandardMaterial({ color: 0xc8ccd4, metalness: 0.55, roughness: 0.25 }), gold = new THREE.MeshStandardMaterial({ color: 0xc89a3a, metalness: 0.7, roughness: 0.3 }), red = new THREE.MeshStandardMaterial({ color: 0x6a0e10, roughness: 0.6 });
  const sw = new THREE.Group(), bl = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.012, 0.86), steel); bl.position.z = 0.53; const tip = new THREE.Mesh(new THREE.ConeGeometry(0.03, 0.12, 4), steel); tip.rotation.x = Math.PI / 2; tip.scale.set(1, 1, 0.3); tip.position.z = 1.0; const fl = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.016, 0.7), red); fl.position.z = 0.48;
  const gd = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.03, 0.04), gold); gd.position.z = 0.09; const gp = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.017, 0.14, 8), red); gp.rotation.x = Math.PI / 2; const pm = new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 8), gold); pm.position.z = -0.08;
  sw.add(bl, tip, fl, gd, gp, pm); sw.traverse(o => { o.castShadow = true; o.userData.layer = 'body'; }); sw.position.set(0, 0.06, 0.03); B.hand_r.add(sw); sw.userData.tip = tip; sw.userData.base = gd;
  root.userData.sword = sw; return sw; }
// kite shield on the left forearm (dark steel, crimson face, gold rim) — matches the paladin's palette
function crShield(root, B, o) { o = o || {}; const sh = new THREE.Shape(), w = 0.25, h = 0.62; sh.moveTo(0, h * 0.5); sh.bezierCurveTo(w * 0.55, h * 0.52, w, h * 0.45, w, h * 0.3); sh.bezierCurveTo(w, 0, w * 0.6, -h * 0.3, 0, -h * 0.5); sh.bezierCurveTo(-w * 0.6, -h * 0.3, -w, 0, -w, h * 0.3); sh.bezierCurveTo(-w, h * 0.45, -w * 0.55, h * 0.52, 0, h * 0.5);
  const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.025, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.018, bevelSegments: 2, curveSegments: 16 }); geo.translate(0, 0, -0.0125);
  // bow the face outward
  const P = geo.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i); P.setZ(i, P.getZ(i) - x * x * 0.9); } geo.computeVertexNormals();
  const rim = new THREE.MeshStandardMaterial({ color: 0x8a6a2a, metalness: 0.6, roughness: 0.4 }), face = new THREE.MeshStandardMaterial({ color: 0x3e0709, metalness: 0.25, roughness: 0.6 }), steel = new THREE.MeshStandardMaterial({ color: 0x3a3d44, metalness: 0.5, roughness: 0.35 });
  const g = new THREE.Group(), body = new THREE.Mesh(geo, steel); g.add(body);
  const inner = new THREE.Shape(); const s = 0.8; inner.moveTo(0, h * 0.5 * s); inner.bezierCurveTo(w * 0.55 * s, h * 0.52 * s, w * s, h * 0.45 * s, w * s, h * 0.3 * s); inner.bezierCurveTo(w * s, 0, w * 0.6 * s, -h * 0.3 * s, 0, -h * 0.5 * s); inner.bezierCurveTo(-w * 0.6 * s, -h * 0.3 * s, -w * s, 0, -w * s, h * 0.3 * s); inner.bezierCurveTo(-w * s, h * 0.45 * s, -w * 0.55 * s, h * 0.52 * s, 0, h * 0.5 * s);
  const ig = new THREE.ShapeGeometry(inner, 16); const IP = ig.attributes.position; for (let i = 0; i < IP.count; i++) { const x = IP.getX(i); IP.setZ(i, 0.03 - x * x * 0.9); } ig.computeVertexNormals(); g.add(new THREE.Mesh(ig, face));
  // gold cross + boss
  const cv = new THREE.Mesh(new THREE.BoxGeometry(0.035, h * 0.62, 0.02), rim); cv.position.set(0, 0.0, 0.04); const ch = new THREE.Mesh(new THREE.BoxGeometry(w * 1.1, 0.035, 0.02), rim); ch.position.set(0, h * 0.14, 0.035); const bs = new THREE.Mesh(new THREE.SphereGeometry(0.04, 12, 8), rim); bs.scale.z = 0.6; bs.position.set(0, h * 0.14, 0.05); g.add(cv, ch, bs);
  g.traverse(m => { m.castShadow = true; m.userData.layer = 'body'; }); g.userData.layer = 'body';
  const arm = B.lowerarm_l; root.updateMatrixWorld(true); arm.add(g); g.position.set(...(o.p || [0.13, 0.0, 0.07])); g.rotation.set(...(o.r || [0, 0, -0.7])); root.userData.shield = g; return g; }
