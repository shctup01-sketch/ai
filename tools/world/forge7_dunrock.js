// ===== rocks from Meshy (dungeons and fields) (meshy3d.py rk_*), replacing the procedural icosphere rocks under the SAME prop names =====
// (the blocks' o_ files already place them: realswap.py swaps the pictures and footprints in place).
// The models come out neutral grey; each theme recolours the texture by luminance into its own stone (cave limestone, basalt,
// obsidian, glacier ice, crystal colours), keeping all the carved detail. Each variant is a model + a turn + a height, so a field
// of them never repeats one stamp. Sizes: the old variant's height (t), so walls of crags and cliffs keep their mass.
const RKR = {   // theme: [dark, mid, light] (0-255), roughness, emissive glow of the light end (crystal glows are x-prefixed: 'red' is a rock)
  cave: [[16, 14, 12], [70, 62, 53], [146, 132, 112], 0.92],
  lava: [[12, 10, 9], [52, 42, 37], [118, 98, 86], 0.9],
  volc: [[18, 12, 11], [70, 50, 44], [140, 108, 92], 0.9],
  temp: [[24, 21, 17], [96, 88, 76], [180, 170, 152], 0.92],
  grey: [[22, 21, 20], [90, 87, 82], [178, 173, 164], 0.92],
  red: [[30, 17, 12], [112, 66, 48], [196, 150, 120], 0.92],
  sand: [[38, 30, 20], [146, 124, 92], [226, 208, 170], 0.95],
  snow: [[24, 26, 30], [98, 104, 112], [234, 238, 244], 0.85],
  moss: [[17, 19, 14], [72, 77, 62], [150, 152, 132], 0.95],
  swamp: [[17, 18, 13], [64, 64, 52], [132, 130, 110], 0.95],
  salt: [[58, 54, 50], [186, 180, 172], [250, 248, 244], 0.8],
  dark: [[14, 12, 14], [54, 47, 51], [116, 104, 106], 0.92],
  obsid: [[5, 5, 8], [30, 28, 38], [104, 98, 124], 0.38],
  ice: [[34, 58, 82], [120, 162, 196], [222, 238, 250], 0.32],
  xblue: [[6, 18, 52], [36, 92, 196], [186, 220, 255], 0.2, 0.55], xcyan: [[4, 34, 34], [30, 150, 146], [190, 255, 246], 0.2, 0.55],
  xviolet: [[20, 8, 44], [104, 56, 196], [226, 196, 255], 0.2, 0.55], xred: [[40, 6, 4], [176, 40, 24], [255, 186, 150], 0.2, 0.55],
  xwhite: [[48, 54, 64], [170, 182, 198], [246, 250, 255], 0.2, 0.25], xgreen: [[4, 30, 10], [36, 150, 64], [196, 255, 200], 0.2, 0.55],
};
const RKC = new Map();
function rkRecolor(tex, th) { const k = tex.uuid + th; if (RKC.has(k)) return RKC.get(k); const im = tex.image, w = im.width, h = im.height, q = document.createElement('canvas'); q.width = w; q.height = h;
  const x = q.getContext('2d'); x.drawImage(im, 0, 0); const id = x.getImageData(0, 0, w, h), d = id.data, [a, b, c] = RKR[th];
  // stretch the texture's own value range (2%..98%) over the ramp: a pale scan and a dark scan land on the same stone
  const hist = new Uint32Array(256); let tot = 0; for (let i = 0; i < d.length; i += 16) if (d[i + 3] > 8) { hist[(0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) | 0]++; tot++; }
  let acc = 0, L0 = 0, L1 = 255; for (let v = 0; v < 256; v++) { acc += hist[v]; if (acc < tot * 0.02) L0 = v; if (acc < tot * 0.98) L1 = v; } L1 = Math.max(L1, L0 + 20);
  for (let i = 0; i < d.length; i += 4) { let l = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2] - L0) / (L1 - L0); l = Math.min(1, Math.max(0, l));
    const lo = l < 0.5, t = lo ? l * 2 : (l - 0.5) * 2, p = lo ? a : b, r = lo ? b : c; d[i] = p[0] + (r[0] - p[0]) * t; d[i + 1] = p[1] + (r[1] - p[1]) * t; d[i + 2] = p[2] + (r[2] - p[2]) * t; }
  x.putImageData(id, 0, 0); const t2 = new THREE.CanvasTexture(q); t2.flipY = tex.flipY; t2.wrapS = tex.wrapS; t2.wrapT = tex.wrapT; t2.encoding = tex.encoding; t2.repeat.copy(tex.repeat); t2.offset.copy(tex.offset); t2.needsUpdate = true; RKC.set(k, t2); return t2; }
const RKM2 = new Map();
function rkPut(id, h, yaw, th, foot) { const o = mkPut(id, ['h', h / FWS], yaw, 0); const R = RKR[th];
  o.traverse(m => { if (!m.isMesh || !m.material) return; const src = m.material, k = src.uuid + th; let mt = RKM2.get(k);
    if (!mt) { mt = src.clone(); if (src.map && src.map.image) mt.map = rkRecolor(src.map, th); mt.color.setRGB(1, 1, 1); mt.roughness = R[3]; mt.metalness = 0;
      if (R[4]) { mt.emissive = new THREE.Color(R[1][0] / 255, R[1][1] / 255, R[1][2] / 255); mt.emissiveMap = mt.map; mt.emissiveIntensity = R[4]; }
      RKM2.set(k, mt); }
    m.material = mt; });
  return o; }
// old heights per variant (props.json t), so a swapped prop stands as tall as the one it replaces
const RKH = (() => { try { const r = new XMLHttpRequest(); r.open('GET', 'http://map.local/world/rkfit.json', false); r.send(); return r.status === 200 ? JSON.parse(r.responseText) : {}; } catch (e) { return {}; } })();
const rkh = (name, i, d) => (RKH[name + '_' + i] || d);
const RKSET = [   // base, themes, models, variants, default height, collision
  ['stone', ['cave', 'lava', 'ice', 'obsid', 'temp', 'grey', 'red', 'sand', 'snow', 'volc', 'moss', 'swamp', 'dark', 'salt'], ['rk_outcrop_a', 'rk_boulder_c', 'rk_stone_a'], 6, 0.4, i => ({ cls: 'stone', foot: 'vhull' })],
  ['boulder', ['cave', 'lava', 'ice', 'obsid', 'temp', 'grey', 'red', 'sand', 'snow', 'volc', 'moss', 'swamp', 'dark', 'salt'], ['rk_boulder_c', 'rk_outcrop_a', 'rk_outcrop_b'], 7, 1.5, () => ({ cls: 'rock', foot: 'vhull' })],
  ['outcrop', ['cave', 'lava', 'ice', 'obsid', 'temp', 'grey', 'red', 'sand', 'snow', 'volc', 'moss', 'swamp', 'dark', 'salt'], ['rk_outcrop_a', 'rk_outcrop_b'], 6, 2.8, () => ({ cls: 'rock', foot: 'vhull' })],
  ['crag', ['cave', 'volc', 'ice', 'obsid', 'temp', 'grey', 'red', 'sand', 'snow', 'lava', 'moss', 'swamp', 'dark', 'salt'], ['rk_crag_a', 'rk_crag_b'], 7, 7.2, () => ({ cls: 'crag', foot: 'vhull' })],
  ['cliff', ['cave', 'volc', 'ice', 'obsid', 'temp', 'grey', 'red', 'sand', 'snow', 'lava', 'moss', 'swamp', 'dark', 'salt'], ['rk_cliff_a'], 4, 11, () => ({ cls: 'crag', foot: 'vhull' })],
];
const RKYAW = [0, 140, -70, 210, 60, -150, 100];
const RKYF = [0, -32, 30, 14];   // cliffs: their back is a bare flat face, so they only ever turn a little
// (rk_boulder_a read as a ball and rk_boulder_b as a split nut at boulder size: unused)   // (rk_cliff_b came out as a curved masonry wall, not rock: unused)
// Few models, many rocks: every variant of every theme is its own rock. Seeded by the prop's name (so cave boulder 3 and grey
// boulder 3 differ): the model, a free turn, a slight lean, a different depth sunk into the ground (the ground cuts a new
// silhouette), a mild natural width/depth change (<= 12 %, never a visible stretch) and one or two smaller stones of another
// model resting at its foot. No mirroring (it turns faces inside out in the path tracer).
const RKSMALL = ['rk_stone_a', 'rk_boulder_c', 'rk_outcrop_a', 'rk_outcrop_b', 'rk_boulder_a'];
function rkVary(o, h, base) { const sink = base === 'cliff' ? rr(0, 0.08) : base === 'stone' ? rr(0, 0.15) : rr(0.04, 0.24), lean = base === 'cliff' || base === 'crag' ? 0.05 : 0.11;
  const inner = o.children[0]; inner.scale.x *= rr(0.9, 1.12); inner.scale.z *= rr(0.9, 1.12); inner.scale.y *= 1 / (1 - sink);   // the sunk part is made up so it stands as tall as fitted
  o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o), R = Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2;
  const ln = Math.min(lean, 0.06 * (b.max.y - b.min.y) / Math.max(R, 1e-3)), ax = rr(-ln, ln), az = rr(-ln, ln);   // long low rocks lean less: the lift stays small o.rotation.x = ax; o.rotation.z = az;
  // a lean lifts one edge: sink that much more so no edge ever floats over the ground
  o.position.y = -sink * (h / FWS) / (1 - sink) - (Math.abs(Math.sin(ax)) + Math.abs(Math.sin(az))) * R; return o; }
function rkRock(base, models, name, i, h0, th) { const h = rkh(name, i, h0), id = models[(i + (rnd() * models.length | 0)) % models.length];
  const yaw = base === 'cliff' ? RKYF[i % 4] + rr(-8, 8) : rr(0, 360); const o = rkVary(rkPut(id, h, yaw, th), h, base);
  if (base === 'boulder' || base === 'outcrop' || base === 'crag') { G.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o).applyMatrix4(new THREE.Matrix4().copy(G.matrixWorld).invert()), rx = (b.max.x - b.min.x) / 2, rz = (b.max.z - b.min.z) / 2;
    const n = base === 'crag' ? 1 + (rnd() < 0.5 ? 1 : 0) : rnd() < 0.75 ? 1 + (rnd() < 0.35 ? 1 : 0) : 0;
    for (let q = 0; q < n; q++) { const sid = pick(RKSMALL.filter(m => m !== id)), sh = h * rr(0.18, 0.34), a = rnd() * 6.283, c = rkPut(sid, sh, rr(0, 360), th); rkVary(c, sh, 'stone');
      c.position.x = (b.min.x + b.max.x) / 2 + Math.cos(a) * rx * rr(0.55, 0.75); c.position.z = (b.min.z + b.max.z) / 2 + Math.sin(a) * rz * rr(0.55, 0.75); } }
  return o; }
for (const [base, ths, models, n, h0, ret] of RKSET) for (const th of ths) { const name = base + '_' + th; for (const id of models.concat(RKSMALL)) mkLoad(id, name);
  C(name, n, i => { rkRock(base, models, name, i, h0, th); return ret(i); }); }
{ const th = ['cave', 'cave', 'ice', 'volc', 'dark', 'cave']; for (const id of ['rk_stalag_a', 'rk_stalag_b']) mkLoad(id, 'stalagmite');
  C('stalagmite', 6, i => { rkPut(i % 2 ? 'rk_stalag_b' : 'rk_stalag_a', rkh('stalagmite', i, 2.8), RKYAW[i], th[i]); return { cls: 'rock', foot: 'vhull' }; }); }
// crystals and the ice spire wait for their models (rk_crystal_a/b refine and rk_icespire were not paid for yet)
if (window.RK_CRYSTAL) for (const k of ['blue', 'cyan', 'violet', 'red', 'white', 'green']) { const name = 'crystal_' + k; for (const id of ['rk_crystal_a', 'rk_crystal_b']) mkLoad(id, name);
  C(name, 4, i => { rkPut(i % 2 ? 'rk_crystal_b' : 'rk_crystal_a', rkh(name, i, 3.4), RKYAW[i] + 25, 'x' + k); return { cls: 'rock', rad: 1.12, glow: 1 }; }); }
if (window.RK_CRYSTAL) { mkLoad('rk_icespire', 'spire_ice'); C('spire_ice', 5, i => { rkPut('rk_icespire', rkh('spire_ice', i, 5), RKYAW[i], 'ice'); return { cls: 'rock', foot: 'hull' }; }); }
mkLoad('dg_cage', 'cage'); C('cage', 2, i => { mkPut('dg_cage', ['h', rkh('cage', i, 3.2) / FWS], i ? 35 : -20, 0); return { cls: 'stone', rad: 1.26 }; });
