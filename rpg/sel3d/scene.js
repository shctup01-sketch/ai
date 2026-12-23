// DRAEN character creation and character select: a real-time 3D stage (the yard before the north gate of Harben at moonrise).
// The heroes wait at their own places; the chosen one walks out to the oath stone and shows a motion of its class.
// Models: our own heroes (tools/autorig/models) and CC0 scans from Poly Haven (see docs/assets-sel3d.md). Engine: three.js.
import * as THREE from './lib/three.js';
import { GLTFLoader } from './lib/GLTFLoader.js';
import { MeshoptDecoder } from './lib/meshopt_decoder.module.js';

const BASE = new URL('.', import.meta.url).href;
const KM = { sword: [-0.02354, 0.66901, -0.74288, 0, -0.9997, -0.02061, 0.01312, 0, -0.00654, 0.74297, 0.66929, 0, -0.01273, 0.07694, 0.00468, 1], shield: [0.09766, -0.60659, -0.789, 0, 0.97489, -0.1011, 0.1984, 0, -0.20011, -0.78856, 0.58148, 0, 0.07603, 0.17752, -0.04917, 1] };
const BOW = { file: 'bw_hunter', bone: 'hand_l', up: 1, main: 1, p: [0.02, -0.07, 0.02], r: [0.1, -1.35, 0.12] }, STAFF = { file: 'st_oak', bone: 'hand_r', up: 1, main: 1, p: [-0.05, -0.02, 0.05], r: [0.1, 0, -0.09] };
// the heroes there are models for (class_sex): stature, the motions shown on the oath stone, what they carry
const MOBOW = { file: 'mo_bow', use: { idle: 'Elf_Idle', walk: 'Elf_Walk', atk: 'Elf_Atk' }, loose: 1.28 };
export const HEROES = {   /* main: the weapon in use, whose tip gives off light and sparks */
  knight_f: { h: 1.72, sig: ['atk'], grip: { r: 1.18, l: 0.95 }, gear: [{ file: 'sw_oath', bone: 'hand_r', m: KM.sword, main: 1 }, { file: 'shield_wood_round', bone: 'lowerarm_l', m: KM.shield }] },
  archer_m: { h: 1.8, sig: ['atk'], mo: MOBOW, grip: { l: 1.0 }, draw: 'r', gear: [BOW] }, archer_f: { h: 1.72, sig: ['atk'], mo: MOBOW, grip: { l: 1.0 }, draw: 'r', gear: [BOW] },
  mage_m: { h: 1.78, sig: ['skill'], narrow: 0.5, grip: { r: 0.92 }, cast: 'l', gear: [STAFF] }, mage_f: { h: 1.7, dim: 0.74, sig: ['skill'], narrow: 0.5, grip: { r: 0.92 }, cast: 'l', gear: [STAFF] } };
const QUAL = { high: { px: 2, sh: 2048, parts: 1, grass: 1 }, mid: { px: 1.5, sh: 1024, parts: 0.6, grass: 0.6 }, low: { px: 1, sh: 0, parts: 0.3, grass: 0.3 } };

export async function mount(host, opt = {}) {
  const Q = QUAL[opt.quality] || QUAL.high, W = () => host.clientWidth || innerWidth, H = () => host.clientHeight || innerHeight;
  const R = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  R.setPixelRatio(Math.min(devicePixelRatio || 1, Q.px)); R.setSize(W(), H()); R.outputColorSpace = THREE.SRGBColorSpace; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 0.95;
  if (Q.sh) { R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; }
  host.appendChild(R.domElement); R.domElement.style.cssText = 'display:block;width:100%;height:100%';
  const sc = new THREE.Scene(); sc.fog = new THREE.FogExp2(0x121a2c, 0.017);
  const cam = new THREE.PerspectiveCamera(32, W() / H(), 0.2, 400);
  const TL = new THREE.TextureLoader(), GL = new GLTFLoader(); GL.setMeshoptDecoder(MeshoptDecoder);
  const tex = (n, rep, srgb) => { const t = TL.load(BASE + 't/' + n + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; if (rep) t.repeat.set(rep, rep); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const glb = n => GL.loadAsync(BASE + n + '.glb');
  const sh = o => { o.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } }); return o; };

  // ---- sky: the moonrise panorama on a far dome
  { const t = TL.load(BASE + 't/sky.webp'); t.colorSpace = THREE.SRGBColorSpace; const g = new THREE.SphereGeometry(300, 48, 20, 0, Math.PI * 2, 0, Math.PI * 0.5625);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, color: 0x76829f })); m.rotation.y = opt.skyRot != null ? opt.skyRot : 1.05; m.position.y = -18; sc.add(m); }

  // what shiny things mirror: a dim night sky above, the glow of the fires low around
  { const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 24, 12), c = [], P = g.attributes.position; for (let i = 0; i < P.count; i++) { const y = P.getY(i) / 10, a = Math.atan2(P.getX(i), P.getZ(i)); const warm = Math.max(0, 1 - Math.abs(y + 0.02) * 5) * (0.55 + 0.45 * Math.sin(a * 3.0));
      const k = y > 0 ? 0.05 + 0.12 * y : 0.015; c.push(k * 0.62 + warm * 0.34, k * 0.78 + warm * 0.17, k * 1.25 + warm * 0.05); } g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
    es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide }))); const pm = new THREE.PMREMGenerator(R); sc.environment = pm.fromScene(es, 0.03).texture; pm.dispose(); }
  // the far world over the wall: the moon, lit clouds, a mountain ridge and a far keep on its crag
  const cv = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(20261223);
  const far = (az, el, r) => new THREE.Vector3(Math.sin(az) * r * Math.cos(el), Math.sin(el) * r + 1, 10 - Math.cos(az) * r * Math.cos(el)), DEG = Math.PI / 180;
  const clouds = [];
  { const mt = cv(512, 512, (x, w) => { const g = x.createRadialGradient(256, 256, 60, 256, 256, 256); g.addColorStop(0, 'rgba(190,205,255,.55)'); g.addColorStop(0.3, 'rgba(120,150,230,.2)'); g.addColorStop(1, 'rgba(90,120,220,0)'); x.fillStyle = g; x.fillRect(0, 0, w, w);
      x.save(); x.beginPath(); x.arc(256, 256, 78, 0, 7); x.clip(); const d = x.createRadialGradient(236, 236, 8, 256, 256, 84); d.addColorStop(0, '#fffdf2'); d.addColorStop(0.75, '#e6e7ee'); d.addColorStop(1, '#b9c3dc'); x.fillStyle = d; x.fillRect(170, 170, 172, 172);
      for (let i = 0; i < 26; i++) { const a = rnd() * 6.3, r = rnd() * 66, q = 5 + rnd() * 19; const e = x.createRadialGradient(256 + Math.cos(a) * r, 256 + Math.sin(a) * r, 0, 256 + Math.cos(a) * r, 256 + Math.sin(a) * r, q); e.addColorStop(0, `rgba(120,128,150,${0.1 + rnd() * 0.2})`); e.addColorStop(1, 'rgba(120,128,150,0)'); x.fillStyle = e; x.fillRect(170, 170, 172, 172); } x.restore(); });
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: mt, transparent: true, depthWrite: false, fog: false })); m.position.copy(far(-16 * DEG, 17.2 * DEG, 250)); m.scale.setScalar(40); m.renderOrder = -3; sc.add(m);
    const ct = cv(512, 256, (x, w, h) => { for (let i = 0; i < 90; i++) { const px = 60 + rnd() * 392, py = 96 + (rnd() - 0.5) * 70 * (1 - Math.abs(px - 256) / 300), r = 26 + rnd() * 54; const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, `rgba(196,208,240,${0.05 + rnd() * 0.07})`); g.addColorStop(1, 'rgba(196,208,240,0)'); x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); }
      for (let i = 0; i < 40; i++) { const px = 80 + rnd() * 352, py = 140 + rnd() * 30, r = 30 + rnd() * 50; const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, 'rgba(14,20,38,.12)'); g.addColorStop(1, 'rgba(14,20,38,0)'); x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); } });
    for (const [az, el, w, o] of [[-20, 18.6, 120, 0.95], [-9, 16.2, 90, 0.8], [3, 19.5, 130, 0.7], [-31, 15.4, 110, 0.7], [14, 16.4, 100, 0.6], [-14, 23, 150, 0.5], [26, 21, 140, 0.5]]) { const c = new THREE.Sprite(new THREE.SpriteMaterial({ map: ct, transparent: true, depthWrite: false, fog: false, opacity: o })); c.position.copy(far(az * DEG, el * DEG, 240)); c.scale.set(w, w * 0.42, 1); c.renderOrder = -2; sc.add(c); clouds.push({ c, az, el, v: 0.05 + rnd() * 0.08 }); }
    // the ridge: a jagged line of peaks, paler in the haze at its foot
    const N = 220, P = [], C = [], ph = [rnd() * 6, rnd() * 6, rnd() * 6, rnd() * 6]; for (let i = 0; i <= N; i++) { const a = -1.5 + 3 * i / N, hh = 47 + 9 * Math.sin(a * 3.1 + ph[0]) + 5 * Math.sin(a * 7.7 + ph[1]) + 2.6 * Math.sin(a * 19 + ph[2]) + 1.3 * Math.abs(Math.sin(a * 53 + ph[3])); const x = Math.sin(a) * 235, z = 10 - Math.cos(a) * 235; P.push(x, hh, z, x, -5, z); C.push(0.075, 0.105, 0.19, 0.17, 0.225, 0.36); }
    const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); rg.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); const ix = []; for (let i = 0; i < N; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); rg.setIndex(ix);
    const ridge = new THREE.Mesh(rg, new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide })); ridge.renderOrder = -1; sc.add(ridge);
    const kt = cv(512, 512, (x) => { x.fillStyle = '#1b2946'; x.beginPath(); x.moveTo(0, 512); x.lineTo(40, 430); x.lineTo(96, 400); x.lineTo(130, 330); x.lineTo(180, 318); x.lineTo(214, 290); x.lineTo(300, 292); x.lineTo(350, 330); x.lineTo(400, 350); x.lineTo(452, 420); x.lineTo(512, 512); x.closePath(); x.fill();
      const tw = (px, w, top, cap) => { x.fillRect(px - w / 2, top, w, 300 - top + 20); x.beginPath(); x.moveTo(px - w / 2 - 4, top); x.lineTo(px, top - cap); x.lineTo(px + w / 2 + 4, top); x.closePath(); x.fill(); }; x.fillRect(196, 236, 120, 70); for (let i = 0; i < 9; i++) x.fillRect(196 + i * 14, 229, 8, 8);
      tw(206, 26, 176, 46); tw(256, 38, 120, 70); tw(304, 24, 192, 40); tw(170, 18, 250, 28); tw(338, 18, 262, 26); x.fillStyle = '#ffc878'; for (const [a, b] of [[252, 150], [262, 186], [204, 206], [304, 222], [236, 262], [284, 258], [258, 226]]) x.fillRect(a, b, 3, 5); });
    const keep = new THREE.Mesh(new THREE.PlaneGeometry(64, 64), new THREE.MeshBasicMaterial({ map: kt, transparent: true, fog: false, depthWrite: false })); keep.position.copy(far(-1.5 * DEG, 11.2 * DEG, 228)); keep.lookAt(0, keep.position.y, 10); keep.renderOrder = -1; sc.add(keep); }

  // ---- lights: the cold moon from behind the wall, the warm fires of the yard
  sc.add(new THREE.HemisphereLight(0x6f8cd0, 0x1a1512, 0.62));
  const moon = new THREE.DirectionalLight(0x9db9ff, 1.9); moon.position.set(-10, 15, -20); moon.target.position.set(0, 0, 1);
  if (Q.sh) { moon.castShadow = true; moon.shadow.mapSize.set(Q.sh, Q.sh); const c = moon.shadow.camera; c.left = -18; c.right = 18; c.top = 22; c.bottom = -16; c.near = 1; c.far = 80; moon.shadow.bias = -0.0005; moon.shadow.normalBias = 0.03; }
  sc.add(moon, moon.target);
  const key = new THREE.SpotLight(0xfff0e0, 0, 26, 0.42, 0.7, 1.2); key.position.set(-3.6, 5.6, 11.5); key.target.position.set(0, 1.0, 4.4); if (Q.sh) { key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -0.0006; } sc.add(key, key.target);
  const fill = new THREE.DirectionalLight(0xe4e9ff, 0.5); fill.position.set(3, 4, 14); sc.add(fill);
  const fires = [];
  const fire = (x, y, z, pw) => { const l = new THREE.PointLight(0xffa862, pw, 20, 1.7); l.position.set(x, y, z); sc.add(l); fires.push({ l, pw, ph: Math.random() * 9 }); return l; };

  // ---- ground: worn cobbles of the yard, forest soil beyond
  { const m = new THREE.MeshStandardMaterial({ map: tex('cob_d', 14, 1), normalMap: tex('cob_n', 14), roughnessMap: tex('cob_arm', 14), aoMap: tex('cob_arm', 14), metalness: 0, color: 0x9a948c, normalScale: new THREE.Vector2(1.4, 1.4) });
    const g = new THREE.Mesh(new THREE.PlaneGeometry(56, 44), m); g.rotation.x = -Math.PI / 2; g.position.set(0, 0, 4); g.receiveShadow = true; sc.add(g);
    const m2 = new THREE.MeshStandardMaterial({ map: tex('soil_d', 30, 1), normalMap: tex('soil_n', 30), roughnessMap: tex('soil_arm', 30), color: 0x77705f });
    const g2 = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), m2); g2.rotation.x = -Math.PI / 2; g2.position.y = -0.03; g2.receiveShadow = true; sc.add(g2); }

  // ---- the fort: pieces of one kit set as the north wall with its gate, a round tower and the wall stair
  const [fort, door, rk1, rk2, boulder, trunk, barrels, crate, statue, grass, fern, chest, bucket, stump, shrub, ladder, shield, lion, lantern, weed, nettle, creeper, roots, twigs] = await Promise.all(
    ['modular_fort_01', 'large_castle_door', 'rock_moss_set_01', 'rock_moss_set_02', 'boulder_01', 'dead_tree_trunk', 'wooden_barrels_01', 'wooden_crate_02', 'gothic_statue', 'grass_medium_01', 'fern_02', 'treasure_chest', 'wooden_bucket_01', 'tree_stump_01', 'shrub_02', 'wooden_ladder', 'kite_shield', 'lion_head', 'wooden_lantern_01', 'weed_plant_02', 'nettle_plant', 'periwinkle_plant', 'root_cluster_01', 'dry_branches_medium_01'].map(n => glb('e/' + n).then(g => g.scene)));
  const kit = {}; for (const c of fort.children) kit[c.name.replace('modular_fort_01_', '')] = c;
  // a piece (or a whole model) centred on its footprint, standing on y = 0
  const unit = src => { const o = src.clone(true); o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o), c = b.getCenter(new THREE.Vector3()); o.position.set(-c.x, -b.min.y, -c.z); const g = new THREE.Group(); g.add(o); g.userData.size = b.getSize(new THREE.Vector3()); return sh(g); };
  const statics = [], put = (src, x, y, z, ry = 0, s = 1) => { const g = unit(src); statics.push(g); g.position.set(x, y, z); g.rotation.y = ry; g.scale.setScalar(s); sc.add(g); return g; };
  const part = (model, i) => { const n = model.children.length; return model.children[((i | 0) % n + n) % n]; };
  const DH0 = 0.172, WZ = -20, Rq = Math.PI / 2;
  const walls = [put(kit.wall_thin_gate_01, 0, 0, WZ, Rq), put(kit.wall_thin_straight_01, -11.1, 0, WZ, Rq), put(kit.wall_thin_straight_02, 11.1, 0, WZ, Rq), put(kit.wall_thin_straight_01, -25.9, 0, WZ, Rq), put(kit.wall_thin_straight_02, 25.9, 0, WZ, Rq)];
  sc.updateMatrixWorld(true); const rc = new THREE.Raycaster(), face = (x, y) => { rc.set(new THREE.Vector3(x, y, WZ + 9), new THREE.Vector3(0, 0, -1)); const h = rc.intersectObjects(walls, true)[0]; return h ? h.point.z : WZ + 1.3; };
  // the wall's own life: rain streaks under the battlements, moss at its foot, cracks, arrow slits with a light behind, creepers
  { const dec = (t, x, y, w, h, o = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), o.lit ? new THREE.MeshStandardMaterial({ map: t, transparent: true, depthWrite: false, roughness: 1, opacity: o.a || 1 }) : new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, opacity: o.a || 1, color: o.c || 0xffffff })); m.position.set(x, y, face(x, y) + (o.z || 0.035)); m.renderOrder = 1; if (o.flip) m.scale.x = -1; sc.add(m); return m; };
    const stain = cv(256, 512, (x) => { for (let i = 0; i < 16; i++) { const px = 16 + rnd() * 224, w = 5 + rnd() * 26, L = 180 + rnd() * 330; const g = x.createLinearGradient(0, 0, 0, L); g.addColorStop(0, `rgba(8,7,6,${0.35 + rnd() * 0.35})`); g.addColorStop(1, 'rgba(8,7,6,0)'); x.fillStyle = g; x.beginPath(); x.moveTo(px - w / 2, 0); x.lineTo(px + w / 2, 0); x.lineTo(px + w * 0.18 + (rnd() - 0.5) * 8, L); x.lineTo(px - w * 0.18, L); x.closePath(); x.fill(); } });
    const moss = cv(256, 256, (x) => { for (let i = 0; i < 900; i++) { const py = 256 - Math.pow(rnd(), 1.9) * 250, px = rnd() * 256, r = 3 + rnd() * 11 * (py / 256); const g = x.createRadialGradient(px, py, 0, px, py, r); const c = `${52 + rnd() * 40 | 0},${78 + rnd() * 40 | 0},${30 + rnd() * 22 | 0}`; g.addColorStop(0, `rgba(${c},${0.2 + 0.45 * py / 256})`); g.addColorStop(1, `rgba(${c},0)`); x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); }
      const e = x.createLinearGradient(0, 0, 256, 0); e.addColorStop(0, 'rgba(0,0,0,1)'); e.addColorStop(0.16, 'rgba(0,0,0,0)'); e.addColorStop(0.84, 'rgba(0,0,0,0)'); e.addColorStop(1, 'rgba(0,0,0,1)'); x.globalCompositeOperation = 'destination-out'; x.fillStyle = e; x.fillRect(0, 0, 256, 256); });
    const crack = cv(128, 512, (x) => { const walk = (px, py, L, w) => { x.lineWidth = w; x.beginPath(); x.moveTo(px, py); for (let i = 0; i < L; i++) { px += (rnd() - 0.5) * 22; py += 8 + rnd() * 16; x.lineTo(px, py); if (rnd() < 0.12 && w > 1.2) { x.stroke(); walk(px, py, L * 0.4 | 0, w * 0.55); x.lineWidth = w; x.beginPath(); x.moveTo(px, py); } } x.stroke(); }; x.strokeStyle = 'rgba(5,4,4,.85)'; x.lineJoin = 'round'; walk(64, 4, 34, 3.2); });
    const slit = cv(64, 256, (x) => { x.fillStyle = '#17130f'; x.fillRect(4, 4, 56, 248); x.fillStyle = '#2b2620'; x.fillRect(4, 4, 56, 10); x.fillRect(4, 242, 56, 10); const g = x.createLinearGradient(0, 30, 0, 230); g.addColorStop(0, '#050404'); g.addColorStop(0.55, '#3a1d08'); g.addColorStop(1, '#d98a30'); x.fillStyle = g; x.fillRect(23, 24, 18, 208); x.fillStyle = '#050404'; x.fillRect(23, 24, 5, 208); });
    for (let i = 0; i < 18; i++) { const x = (rnd() * 2 - 1) * 19, h = 3.2 + rnd() * 3; if (Math.abs(x) < 3) continue; dec(stain, x, 7.25 - h / 2, 2 + rnd() * 2.4, h, { a: 0.5 + rnd() * 0.3, flip: rnd() < 0.5 }); }
    for (let i = 0; i < 20; i++) { const x = (rnd() * 2 - 1) * 19, h = 1.5 + rnd() * 1.6; if (Math.abs(x) < 2.5) continue; dec(moss, x, h / 2 - 0.02, 3 + rnd() * 3, h, { lit: 1, a: 0.9, flip: rnd() < 0.5 }); }
    for (const [x, y, k] of [[-4.6, 5.2, 1], [8.9, 4.4, 1.2], [-11.8, 3.6, 0.9], [4.3, 6.3, 0.7], [-16.4, 5, 1.1], [15.7, 3.4, 1], [-8.6, 1.9, 0.7], [12.2, 6.2, 0.8]]) dec(crack, x, y, 0.9 * k, 3.4 * k, { a: 0.75, flip: rnd() < 0.5 });
    for (const x of [-10.6, 10.6, -18.2, 18.2]) dec(slit, x, 5.1, 0.42, 1.5, { z: 0.05 }); }
  put(kit.tower_round, -19.5, 0, WZ - 5.5, 0.4); put(kit.wall_stairs_straight_01, 14.2, 0, WZ + 3.0, -Rq);
  { const d = put(door, 0, 0, WZ + 0.1, 0, 1.0); const z = d.userData.size; d.scale.set(3.5 / z.x, 5.0 / z.y, 1.6); }
  { const m = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 7), new THREE.MeshBasicMaterial({ color: 0x050403 })); m.position.set(0, 3.5, WZ - 0.9); sc.add(m); }   /* the dark of the gate passage behind the doors */
  // the banners of Draen on the wall: dark red cloth with the gold crest, swaying a little
  const crest = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 640; const x = c.getContext('2d'); const g = x.createLinearGradient(0, 0, 256, 0); g.addColorStop(0, '#3a0b0d'); g.addColorStop(0.5, '#6d1417'); g.addColorStop(1, '#3a0b0d'); x.fillStyle = g; x.fillRect(0, 0, 256, 640);
    for (let i = 0; i < 2600; i++) { x.fillStyle = `rgba(${i % 2 ? 0 : 255},${i % 2 ? 0 : 200},${i % 2 ? 0 : 160},${0.02 + Math.random() * 0.04})`; x.fillRect(Math.random() * 256, Math.random() * 640, 1 + Math.random() * 2, 6 + Math.random() * 18); }
    x.strokeStyle = '#c9a45a'; x.lineWidth = 7; x.strokeRect(14, 14, 228, 612); x.lineWidth = 2; x.strokeRect(26, 26, 204, 588);
    x.translate(128, 290); x.fillStyle = '#d2ad62'; x.beginPath(); x.moveTo(0, -120); x.lineTo(16, -20); x.lineTo(74, -44); x.lineTo(30, 6); x.lineTo(58, 78); x.lineTo(0, 34); x.lineTo(-58, 78); x.lineTo(-30, 6); x.lineTo(-74, -44); x.lineTo(-16, -20); x.closePath(); x.fill();
    x.beginPath(); x.moveTo(0, 60); x.lineTo(9, 170); x.lineTo(0, 196); x.lineTo(-9, 170); x.closePath(); x.fill(); x.fillStyle = '#6d1417'; x.beginPath(); x.arc(0, -8, 15, 0, 7); x.fill();
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; })();
  const banners = []; for (const x of [-6.8, 6.8, -14.5, 14.5]) { const g = new THREE.PlaneGeometry(1.5, 4.4, 8, 22); g.translate(0, -2.2, 0); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: crest, side: THREE.DoubleSide, roughness: 0.92 })); m.position.set(x, 7.0, WZ + 1.42); m.castShadow = true; sc.add(m);
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 1.8, 8), new THREE.MeshStandardMaterial({ color: 0x2a2420, metalness: 0.6, roughness: 0.5 })); bar.rotation.z = Math.PI / 2; bar.position.set(x, 7.02, WZ + 1.44); sc.add(bar); banners.push({ m, base: g.attributes.position.array.slice(), ph: x }); }

  // ---- props, set in layers from the gate to the camera
  put(statue, -3.3, 0, WZ + 2.5, 0.35, 1.5); put(statue, 3.3, 0, WZ + 2.5, -0.35, 1.5);
  put(barrels, -8.4, 0, WZ + 2.2, 0.6, 1.15); put(crate, -9.7, 0, WZ + 3.4, 0.9, 1.3); put(crate, -7.2, 0, WZ + 3.6, 0.2, 1.1); put(bucket, -6.6, 0, WZ + 4.4, 1.1, 1.2);
  put(chest, 8.2, 0, WZ + 2.4, -0.5, 1.2); { const l = put(ladder, 9.6, 0, WZ + 1.25, 0.1, 1.9); l.rotation.x = -0.22; } { const s = put(shield, 6.9, 0, WZ + 1.35, 0.25, 0.75); s.rotation.x = -0.3; }
  put(boulder, -12.5, 0, 0.5, 1.2, 1.3); put(boulder, 13.4, 0, 3.2, 4.0, 1.0); put(stump, -10.8, 0, 4.6, 0.4, 1.0); put(trunk, 11.6, 0, 6.6, 0.5, 1.5);
  for (let i = 0; i < 6; i++) { put(part(rk1, i), [-13.6, -11.2, 12.2, 14.6, -14.5, 10.4][i], 0, [3.2, -2.4, 0.4, -2.2, 6.5, 5.2][i], i * 1.7, 1.2); put(part(rk2, i + 2), [-9.4, 9.6, -15.4, 15.6, -7.8, 7.4][i], 0, [-5.4, -5.6, -0.8, 6.2, 7.6, 8.2][i], i * 2.3, 1.1); }
  for (let i = 0; i < 5; i++) put(part(shrub, i), [-13.0, 12.9, -15.2, 15.0, -10.2][i], 0, [-5.9, -6.1, 4.4, 1.2, 8.4][i], i * 1.3, 1.3);
  // grass and ferns along the wall foot, around stones and in the cracks of the yard's edge
  { const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(7), N = Math.round(150 * Q.grass);
    for (let i = 0; i < N; i++) { const side = rnd() < 0.5 ? -1 : 1, edge = rnd() < 0.45; const x = edge ? (rnd() * 2 - 1) * 16 : side * (6.5 + rnd() * 10), z = edge ? WZ + 1.7 + rnd() * 0.9 : -6 + rnd() * 15; if (Math.abs(x) < 2.6 && edge) continue;
      put(rnd() < 0.22 ? part(fern, i) : part(grass, i), x, 0, z, rnd() * 6.3, (rnd() < 0.22 ? 0.9 : 2.2) * (0.7 + rnd() * 0.7)); } }
  // the yard's floor is not bare: grime and damp, puddles that hold the firelight, moss and weeds in the joints, leaves blown to the edges
  { const clear = (x, z) => Math.hypot(x - 0, z - 4.4) > 2.5;
    const blob = cv(256, 256, (x) => { for (let i = 0; i < 60; i++) { const a = rnd() * 6.3, r0 = rnd() * 70, px = 128 + Math.cos(a) * r0, py = 128 + Math.sin(a) * r0, r = 18 + rnd() * 44; const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, 'rgba(255,255,255,.16)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); } });
    const flat = (m, x, z, w, d, y, ry) => { const q = new THREE.Mesh(new THREE.PlaneGeometry(w, d), m); q.rotation.set(-Math.PI / 2, 0, ry); q.position.set(x, y, z); q.receiveShadow = true; sc.add(q); return q; };
    for (let i = 0; i < 26; i++) { const x = (rnd() * 2 - 1) * 11, z = WZ + 2 + rnd() * 30; flat(new THREE.MeshBasicMaterial({ map: blob, transparent: true, depthWrite: false, color: i % 3 ? 0x0a0806 : 0x1a2414, opacity: 0.35 + rnd() * 0.3 }), x, z, 3 + rnd() * 5, 3 + rnd() * 5, 0.008 + i * 0.0002, rnd() * 6); }
    const pud = cv(256, 256, (x) => { x.fillStyle = '#000'; x.fillRect(0, 0, 256, 256); x.filter = 'blur(5px)'; x.fillStyle = '#fff'; for (let i = 0; i < 9; i++) { const a = rnd() * 6.3, r0 = rnd() * 52; x.beginPath(); x.ellipse(128 + Math.cos(a) * r0, 128 + Math.sin(a) * r0, 26 + rnd() * 34, 18 + rnd() * 26, rnd() * 3, 0, 7); x.fill(); } }); pud.colorSpace = THREE.NoColorSpace;
    for (const [x, z, w] of [[1.1, 0.4, 1.5], [-2.3, -2.9, 2.0], [3.0, -5.0, 1.6], [-0.4, -9.2, 2.6], [1.9, 7.6, 1.3], [-3.6, 4.0, 1.4], [5.6, 0.6, 1.8], [-6.2, -6.4, 2.2], [0.6, -14.0, 2.4]]) flat(new THREE.MeshStandardMaterial({ color: 0x030507, roughness: 0.03, metalness: 0, alphaMap: pud, transparent: true, opacity: 0.86, depthWrite: false, envMapIntensity: 2.4 }), x, z, w, w * (0.6 + rnd() * 0.3), 0.016, rnd() * 6).renderOrder = 2;
    const N = Math.round(90 * Q.grass); for (let i = 0; i < N; i++) { const x = (rnd() * 2 - 1) * 8.5, z = WZ + 2.5 + rnd() * 29, k = rnd(); if (!clear(x, z)) continue; if (k < 0.6) put(part(weed, i), x, 0, z, rnd() * 6.3, 1.1 + rnd() * 0.9); else if (k < 0.88) put(part(weed, i + 2), x, 0, z, rnd() * 6.3, 1 + rnd() * 0.7); else put(part(nettle, i), x, 0, z, rnd() * 6.3, 1.5 + rnd() * 1.2); }
    // fallen leaves
    const leafT = cv(64, 32, (x) => { x.fillStyle = '#fff'; x.beginPath(); x.moveTo(2, 16); x.quadraticCurveTo(22, -4, 62, 16); x.quadraticCurveTo(22, 36, 2, 16); x.fill(); x.strokeStyle = 'rgba(60,40,20,.7)'; x.lineWidth = 1.2; x.beginPath(); x.moveTo(2, 16); x.lineTo(60, 16); for (let i = 1; i < 6; i++) { x.moveTo(8 + i * 8, 16); x.lineTo(14 + i * 8, 16 - 7 + i * 0.6); x.moveTo(8 + i * 8, 16); x.lineTo(14 + i * 8, 16 + 7 - i * 0.6); } x.stroke(); });
    const LN = Math.round(520 * Q.grass), lm = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.13, 0.065), new THREE.MeshStandardMaterial({ map: leafT, alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.9 }), LN), M = new THREE.Matrix4(), E = new THREE.Euler(), Qn = new THREE.Quaternion(), V1 = new THREE.Vector3(), col = new THREE.Color();
    const heaps = [[-4.4, -2.6], [2.7, -3.6], [-3.3, WZ + 2.6], [3.3, WZ + 2.6], [-1.9, 5.6], [2.0, 3.2], [-6, -2], [6.4, -3], [0, WZ + 1.9]];
    for (let i = 0; i < LN; i++) { let x, z; if (rnd() < 0.55) { const hp = heaps[i % heaps.length], a = rnd() * 6.3, r = 0.3 + Math.pow(rnd(), 1.6) * 1.9; x = hp[0] + Math.cos(a) * r; z = hp[1] + Math.sin(a) * r; } else { x = (rnd() * 2 - 1) * 9; z = WZ + 1.8 + rnd() * 30; }
      if (Math.hypot(x, z - 4.4) < 2.3) { x += x < 0 ? -2.4 : 2.4; } const on = false; E.set(-Math.PI / 2 + (rnd() - 0.5) * 0.5, (rnd() - 0.5) * 0.4, rnd() * 6.3); Qn.setFromEuler(E); const sc1 = 0.7 + rnd() * 0.9; M.compose(V1.set(x, (on ? DH0 : Math.hypot(x, z - 4.4) < 2.2 ? 0.09 : 0) + 0.012 + rnd() * 0.012, z), Qn, new THREE.Vector3(sc1, sc1, sc1)); lm.setMatrixAt(i, M);
      const hsl = rnd(); col.setHSL(0.05 + hsl * 0.08, 0.45 + rnd() * 0.3, 0.1 + rnd() * 0.16); lm.setColorAt(i, col); } lm.receiveShadow = true; sc.add(lm);
    // the near edge, for depth: old roots, stones, dead twigs and ferns right before the eye
    { const r = put(roots, -5.2, 0, 8.6, 0.9, 0.62); r.position.y = -0.12; } put(part(rk1, 1), 3.9, 0, 8.7, 2.2, 1.0); put(part(rk2, 3), 4.9, 0, 7.5, 0.6, 0.8); put(part(rk1, 4), -3.1, 0, 9.3, 1.4, 0.6); put(part(twigs, 0), 2.6, 0, 7.4, 0.5, 1.5); put(part(twigs, 1), -2.7, 0, 7.0, 2.4, 1.3); put(part(twigs, 2), 6.3, 0, 2.6, 1.1, 1.6);
    for (const [x, z, k] of [[3.4, 8.1, 1], [4.5, 8.4, 0], [-3.7, 8.5, 1], [-4.6, 7.3, 0], [5.6, 7.0, 0], [-2.7, 9.6, 0], [2.9, 9.4, 1], [-6.2, 7.9, 1]]) put(k ? part(fern, x * 7 | 0) : part(grass, x * 5 | 0), x, 0, z, x * 3, k ? 1.0 : 2.2);
    // creepers: rooted at the wall's foot and hanging from the battlements
    for (const [x, k] of [[-12.2, 5.5], [-8.9, 4.2], [-2.75, 4.6], [2.8, 4.0], [8.4, 5.2], [12.6, 4.4], [-16.8, 5], [16.2, 5.4]]) { const c = put(part(creeper, x * 3 | 0), x, 0, face(x, 0.5) + 0.22, x, k); c.scale.y = k * 1.5; }
    for (const [x, k] of [[-9.6, 4.5], [-3.6, 3.6], [7.9, 4.2], [12.9, 5], [-15.2, 4.6]]) { const c = put(part(creeper, x * 5 | 0), x, 7.35, face(x, 6.8) + 0.2, x, k); c.rotation.x = Math.PI; c.scale.y = k * 1.6; } }

  // the braziers: iron bowls of fire on stone feet at both sides of the oath path, lanterns at the gate
  const TORCH = [-4.9, 4.9].map(x => [x, 3.55, face(x, 3.4) + 0.42]);
  const BR = [[-4.4, -2.6], [2.7, -3.6], [-6.6, -9.0], [5.8, -9.5]];
  const iron = new THREE.MeshStandardMaterial({ color: 0x1c1917, metalness: 0.75, roughness: 0.55 }), coal = new THREE.MeshStandardMaterial({ color: 0x120b08, emissive: 0xff5a14, emissiveIntensity: 1.6, roughness: 1 });
  const brazier = (x, z) => { const g = new THREE.Group(); const pts = []; for (let i = 0; i <= 10; i++) { const a = i / 10; pts.push(new THREE.Vector2(0.06 + 0.36 * Math.sin(a * 1.45), 0.92 + 0.26 * a * a)); } pts.push(new THREE.Vector2(0.38, 1.2));
    const bowl = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), iron); bowl.material.side = THREE.DoubleSide; g.add(bowl); const c = new THREE.Mesh(new THREE.SphereGeometry(0.33, 14, 8, 0, 7, 0, 1.1), coal); c.scale.y = 0.35; c.position.y = 1.06; g.add(c);
    for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5, leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.03, 1.08, 6), iron); leg.position.set(Math.cos(a) * 0.2, 0.5, Math.sin(a) * 0.2); leg.rotation.z = -Math.cos(a) * 0.3; leg.rotation.x = Math.sin(a) * 0.3; g.add(leg); }
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.016, 6, 20), iron); ring.rotation.x = Math.PI / 2; ring.position.y = 0.42; g.add(ring); const rim = new THREE.Mesh(new THREE.TorusGeometry(0.385, 0.022, 6, 24), iron); rim.rotation.x = Math.PI / 2; rim.position.y = 1.19; g.add(rim);
    g.position.set(x, 0, z); sh(g); c.castShadow = false; sc.add(g); };
  for (const [x, y, z] of TORCH) { const g = new THREE.Group(), arm = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.026, 0.62, 6), iron); arm.rotation.x = 0.95; arm.position.set(0, -0.2, -0.2); g.add(arm); const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.045, 0.2, 10, 1, true), iron); cup.position.y = -0.06; g.add(cup);
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.012, 6, 14), iron); rim.rotation.x = Math.PI / 2; rim.position.y = 0.04; g.add(rim); const pl = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.3, 0.03), iron); pl.position.set(0, -0.36, -0.42); g.add(pl); const cl = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 6), coal); cl.scale.y = 0.5; cl.position.y = 0.02; g.add(cl); g.position.set(x, y, z); sh(g); cl.castShadow = false; sc.add(g); fire(x, y + 0.3, z + 0.25, 7); }
  for (const [x, z] of BR) { brazier(x, z); fire(x, 1.55, z, z > -5 ? 15 : 11); }
  put(lantern, -2.25, 0, WZ + 1.5, 0.3, 1.6); put(lantern, 2.25, 0, WZ + 1.5, -0.3, 1.6); fire(-2.25, 0.8, WZ + 1.7, 5); fire(2.25, 0.8, WZ + 1.7, 5);
  { const l = put(lion, 0, 5.15, WZ + 1.42, 0, 3.2); l.traverse(m => { if (m.isMesh) m.castShadow = false; }); }

  // ---- the oath stone: a low round dais in front, its ring of runes wakes when a hero steps on it
  const OATH = new THREE.Vector3(0, 0, 4.4);
  const DH = 0.16;
  { const st = new THREE.MeshStandardMaterial({ map: tex('gcob_d', 2, 1), normalMap: tex('gcob_n', 2), roughnessMap: tex('gcob_arm', 2), color: 0x77767a, normalScale: new THREE.Vector2(1.5, 1.5) }), st2 = new THREE.MeshStandardMaterial({ map: tex('gcob_d', 1, 1), normalMap: tex('gcob_n', 1), roughnessMap: tex('gcob_arm', 1), color: 0x595860, normalScale: new THREE.Vector2(1.6, 1.6) });
    const lathe = (P, m) => { const q = new THREE.Mesh(new THREE.LatheGeometry(P.map(a => new THREE.Vector2(a[0], a[1])), 72), m); q.position.copy(OATH); q.receiveShadow = q.castShadow = true; sc.add(q); return q.geometry; };
    const flat = g => { const P = g.attributes.position, U = g.attributes.uv; for (let i = 0; i < P.count; i++) U.setXY(i, P.getX(i) * 0.42 + 0.5, P.getZ(i) * 0.42 + 0.5); }, side = (g, R0) => { const P = g.attributes.position, U = g.attributes.uv; for (let i = 0; i < P.count; i++) U.setXY(i, U.getX(i) * Math.round(R0 * 6.283 * 0.42), P.getY(i) * 0.42 + (R0 - Math.hypot(P.getX(i), P.getZ(i))) * 0.42); };
    flat(lathe([[2.17, 0.08], [1.4, 0.08]], st2)); side(lathe([[2.24, 0], [2.24, 0.045], [2.225, 0.066], [2.17, 0.08]], st2), 2.24); flat(lathe([[1.38, DH], [0, DH]], st)); side(lathe([[1.5, 0], [1.5, DH - 0.07], [1.47, DH - 0.025], [1.44, DH - 0.008], [1.38, DH]], st), 1.5);   /* the stone's grain lies flat across it */
 }
  const rune = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'); x.translate(256, 256); x.strokeStyle = '#fff'; x.lineWidth = 5; x.beginPath(); x.arc(0, 0, 236, 0, 7); x.stroke(); x.lineWidth = 2; x.beginPath(); x.arc(0, 0, 200, 0, 7); x.stroke();
    for (let i = 0; i < 24; i++) { x.save(); x.rotate(i * Math.PI / 12); x.translate(0, -218); x.lineWidth = 3; x.beginPath(); const k = i % 4; x.moveTo(-7, 9); x.lineTo(k ? 0 : -7, -9); x.lineTo(7, k === 2 ? -9 : 9); if (k === 3) { x.moveTo(-7, 0); x.lineTo(7, 0); } x.stroke(); x.restore(); }
    x.lineWidth = 2; x.beginPath(); x.arc(0, 0, 150, 0, 7); x.stroke(); for (let i = 0; i < 16; i++) { x.save(); x.rotate(i * Math.PI / 8); x.beginPath(); x.moveTo(0, -150); x.lineTo(0, i % 2 ? -168 : -198); x.stroke(); x.restore(); }
    x.fillStyle = '#fff'; for (let i = 0; i < 4; i++) { x.save(); x.rotate(i * Math.PI / 2); x.beginPath(); x.moveTo(0, -142); x.lineTo(15, -26); x.lineTo(0, -8); x.lineTo(-15, -26); x.closePath(); x.globalAlpha = 0.85; x.fill(); x.rotate(Math.PI / 4); x.beginPath(); x.moveTo(0, -84); x.lineTo(8, -22); x.lineTo(-8, -22); x.closePath(); x.globalAlpha = 0.5; x.fill(); x.restore(); }
    x.globalAlpha = 1; x.lineWidth = 3; x.beginPath(); x.arc(0, 0, 22, 0, 7); x.stroke();
    const t = new THREE.CanvasTexture(c); const lay = (o, y) => { const q = new THREE.Mesh(new THREE.CircleGeometry(1.36, 48), new THREE.MeshBasicMaterial(Object.assign({ map: t, transparent: true, depthWrite: false }, o))); q.rotation.x = -Math.PI / 2; q.position.copy(OATH).setY(DH + y); q.renderOrder = 2 + y * 1000; sc.add(q); return q; };
    lay({ color: 0x070605, opacity: 0.62 }, 0.003); lay({ color: 0x8fa8e0, opacity: 0.16, blending: THREE.AdditiveBlending }, 0.004); const m = lay({ color: 0xffc27a, opacity: 0, blending: THREE.AdditiveBlending }, 0.006);
    const l = new THREE.PointLight(0xffb86a, 0, 7, 1.8); l.position.copy(OATH).setY(0.6); sc.add(l); return { m, l, a: 0, to: 0 }; })();

  // ---- flames (crossed sprites of a drawn fire, flickering) and embers
  const flameMat = g => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, s: { value: Math.random() * 40 }, g: { value: g } },
    vertexShader: 'varying vec2 u; void main(){ u = uv; vec4 mv = modelViewMatrix * vec4(0.,0.,0.,1.); mv.xy += position.xy * vec2(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz)); gl_Position = projectionMatrix * mv; }',
    fragmentShader: `varying vec2 u; uniform float t, s, g; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      float fbm(vec2 p){ float a = .5, r = 0.; for (int i = 0; i < 4; i++){ r += a*n(p); p *= 2.03; a *= .5; } return r; }
      void main(){ float y = u.y, x = (u.x - .5) * 2.; x += (fbm(vec2(s + t*.8, y*1.4 - t*1.7)) - .5) * 1.25 * y;      /* the whole tongue leans and whips */
        float wd = mix(.8, .1, pow(y, .6)), d = abs(x) / wd; float n1 = fbm(vec2(x*2.3 + s*3., y*2.8 - t*3.4)), n2 = fbm(vec2(x*5.6 - s, y*6.2 - t*5.6));
        float f = (1. - d*d) * (1.12 - y) + (n1 - .53) * 1.3 * (.22 + y) + (n2 - .5) * .5 * y; f *= smoothstep(0., .06, y);        /* ragged licks that tear off near the tip */
        float a = smoothstep(.2, .6, f); vec3 c = mix(vec3(.7, .09, .01), vec3(1., .45, .07), smoothstep(.2, .55, f)); c = mix(c, vec3(1., .82, .42), smoothstep(.55, .95, f)); c = mix(c, vec3(1., .97, .86), smoothstep(.95, 1.35, f));
        gl_FragColor = vec4(c * a * g, a); }` });
  // each fire is several tongues of its own rhythm, set a little apart; smoke rises from it
  const flames = [], FIRES = BR.map(([x, z]) => ({ x, y: 1.06, z, k: 1 })).concat(TORCH.map(([x, y, z]) => ({ x, y, z, k: 0.34 })));
  for (const F of FIRES) for (const [w, hh, dx, dz, g] of [[1.3, 0.95, 0, 0, 0.75], [0.78, 1.75, 0.04, 0.03, 0.95], [0.5, 1.3, -0.17, -0.04, 0.8], [0.46, 1.08, 0.19, 0.05, 0.8], [0.42, 1.5, -0.05, 0.02, 0.6]]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), flameMat(g)); m.geometry.translate(0, 0.5, 0); m.scale.set(w * F.k, hh * F.k, 1); m.position.set(F.x + dx * F.k, F.y, F.z + dz * F.k); m.renderOrder = 4; sc.add(m); flames.push(m); }
  const smokeTex = cv(128, 128, (x) => { for (let i = 0; i < 26; i++) { const px = 34 + rnd() * 60, py = 34 + rnd() * 60, r = 16 + rnd() * 26; const g = x.createRadialGradient(px, py, 0, px, py, r); g.addColorStop(0, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); } });
  const smokes = []; for (const F of FIRES) for (let i = 0; i < Math.max(2, Math.round((F.k > 0.5 ? 7 : 3) * Q.parts)); i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, transparent: true, depthWrite: false, opacity: 0, rotation: rnd() * 6 })); sp.renderOrder = 3; sc.add(sp); smokes.push({ sp, F, t: rnd() * 5, L: 4.5 + rnd() * 2, dx: rnd() * 6, w: rnd() - 0.5 }); }
  const EM = Math.round(160 * Q.parts), ep = new Float32Array(EM * 3), ev = [];
  for (let i = 0; i < EM; i++) ev.push({ b: BR[i % BR.length], t: Math.random() * 4, sp: 0.5 + Math.random() * 0.8, dx: Math.random() * 6.3 });
  const embers = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(ep, 3)), new THREE.PointsMaterial({ color: 0xffb060, size: 0.035, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })); embers.frustumCulled = false; sc.add(embers);
  // low mist drifting over the yard
  const mistTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); const g = x.createRadialGradient(64, 64, 4, 64, 64, 62); g.addColorStop(0, 'rgba(190,205,235,.2)'); g.addColorStop(1, 'rgba(190,205,235,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const mists = []; for (let i = 0; i < Math.round(22 * Q.parts); i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: mistTex, transparent: true, depthWrite: false, opacity: 0.3 })); s.scale.set(9 + Math.random() * 7, 2.2 + Math.random() * 1.5, 1); s.position.set((Math.random() * 2 - 1) * 18, 0.5 + Math.random() * 0.7, -7 + Math.random() * 12); sc.add(s); mists.push({ s, v: 0.08 + Math.random() * 0.14 }); }

  // ---- camera: a slow breathing drift; closes in on the chosen hero
  const view = { p: new THREE.Vector3(0, 1.6, 14.8), t: new THREE.Vector3(0, 2.7, 0), p2: new THREE.Vector3(0, 1.6, 14.8), t2: new THREE.Vector3(0, 2.7, 0) };
  const api = { scene: sc, camera: cam, renderer: R, view, OATH, heroes: {}, time: 0 };
  let last = 0, raf = 0, dead = false;
  const step = dt => { api.time += dt; const t = api.time;
    for (const f of fires) f.l.intensity = f.pw * (0.82 + 0.12 * Math.sin(t * 9.1 + f.ph) + 0.08 * Math.sin(t * 23.7 + f.ph * 2));
    for (const f of flames) f.material.uniforms.t.value = t;
    for (const q of smokes) { q.t += dt; if (q.t > q.L) q.t = 0; const u = q.t / q.L, k = q.F.k, y = q.F.y + (0.9 + u * 4.6) * k; q.sp.position.set(q.F.x + (Math.sin(q.dx + u * 2.6) * 0.3 + u * u * 1.5) * k, y, q.F.z + Math.cos(q.dx * 1.7 + u * 2) * 0.25 * k); const sz = (0.6 + u * 2.4) * k; q.sp.scale.set(sz, sz, 1);
      q.sp.material.opacity = Math.sin(Math.min(1, u * 4) * 1.57) * (1 - u) * 0.34; q.sp.material.color.setRGB(0.2 + 0.75 * (1 - u) * (1 - u), 0.17 + 0.3 * (1 - u) * (1 - u), 0.16 + 0.06 * (1 - u)); q.sp.material.rotation += q.w * dt * 0.4; }
    for (const b of banners) { const a = b.m.geometry.attributes.position, o = b.base; for (let i = 0; i < a.count; i++) { const y = -o[i * 3 + 1] / 4.4; a.array[i * 3 + 2] = (Math.sin(t * 1.3 + b.ph + y * 5.0 + o[i * 3] * 1.4) * 0.09 + Math.sin(t * 2.1 + y * 9.0) * 0.03) * y; } a.needsUpdate = true; b.m.geometry.computeVertexNormals(); }
    for (let i = 0; i < EM; i++) { const e = ev[i]; e.t += dt * e.sp; if (e.t > 4) e.t = 0; ep[i * 3] = e.b[0] + Math.sin(e.dx + e.t * 1.7) * 0.25 * e.t; ep[i * 3 + 1] = 1.25 + e.t * (0.7 + e.sp * 0.6); ep[i * 3 + 2] = e.b[1] + Math.cos(e.dx * 1.3 + e.t) * 0.2 * e.t; } embers.geometry.attributes.position.needsUpdate = true;
    for (const c of clouds) { c.az += c.v * dt; if (c.az > 40) c.az = -40; c.c.position.copy(far(c.az * DEG, c.el * DEG, 240)); }
    for (const m of mists) { m.s.position.x += m.v * dt; if (m.s.position.x > 22) m.s.position.x = -22; }
    rune.a += (rune.to - rune.a) * Math.min(1, dt * 2.2); rune.m.material.opacity = Math.min(1.6, rune.a) * (0.8 + 0.15 * Math.sin(t * 2.2)); rune.l.intensity = rune.a * (api.mode === 'sel' ? 2.4 : 5); key.intensity = (Math.min(1.3, rune.a) * 150 + (api.chosen ? 50 : 0)) * (api.mode === 'sel' ? 0.42 : 1); 
    const k = 1 - Math.exp(-dt * 1.6); view.p.lerp(view.p2, k); view.t.lerp(view.t2, k);
    cam.position.set(view.p.x + Math.sin(t * 0.21) * 0.18, view.p.y + Math.sin(t * 0.33) * 0.05, view.p.z); cam.lookAt(view.t);
    if (api.onStep) api.onStep(dt); };
  api.rune = rune; api.step = step; api.render = () => R.render(sc, cam);
  api.resize = () => { R.setSize(W(), H()); cam.aspect = W() / H(); cam.fov = cam.aspect > 1.9 ? 32 : 36; cam.updateProjectionMatrix(); if (api.frame && api.chosen) api.frame(SEL.fill, SEL.y); }; api.resize(); addEventListener('resize', api.resize);
  let paused = false; api.pause = () => { paused = true; }; api.resume = () => { if (paused) { paused = false; last = 0; } };
  // a slow device: the picture gets a little coarser, step by step, until the motion is even (never the other way round, so it does not pump)
  let pN = 0, pS = 0; const pace = raw => { if (!(raw > 0 && raw < 400)) return; pN++; pS += raw; if (pN < 45) return; const a = pS / pN; pN = pS = 0; const pr = R.getPixelRatio(); if (a > 34 && pr > 0.7) { R.setPixelRatio(Math.max(0.7, pr * 0.82)); R.setSize(W(), H()); } };
  const loop = ms => { if (dead) return; raf = requestAnimationFrame(loop); if (paused) return; const raw = ms - last, dt = Math.min(0.05, raw / 1000 || 0.016); last = ms; if (!opt.fixed) pace(raw); step(dt); api.render(); if (api.onFrame) api.onFrame(); };
  api.start = () => { raf = requestAnimationFrame(loop); }; api.dispose = () => { dead = true; cancelAnimationFrame(raf); removeEventListener('resize', api.resize); R.dispose(); R.domElement.remove(); };
  api.glb = glb; api.sh = sh;

  if (Q.grass < 1) for (const g of statics) g.traverse(m => { if (m.isMesh && /weed|grass_|fern|nettle|periwinkle|branches/.test(m.material.name)) m.castShadow = false; });   /* on phones the small plants throw no shadow */
  // what stands still is drawn in one go per kind of thing (a tuft of grass is one shape set down many times), and its place is worked out once
  { sc.updateMatrixWorld(true); const by = new Map(), gone = [], fix = new Set(statics); for (const g of statics) g.traverse(m => { if (!m.isMesh || m.isSkinnedMesh || Array.isArray(m.material)) return; const k = m.geometry.uuid + m.material.uuid + (m.castShadow ? 1 : 0); let a = by.get(k); if (!a) by.set(k, a = []); a.push(m); });
    for (const a of by.values()) { if (a.length < 3) continue; const q = new THREE.InstancedMesh(a[0].geometry, a[0].material, a.length); a.forEach((m, i) => { q.setMatrixAt(i, m.matrixWorld); gone.push(m); }); q.castShadow = a[0].castShadow; q.receiveShadow = a[0].receiveShadow; q.renderOrder = a[0].renderOrder; q.computeBoundingSphere(); q.matrixAutoUpdate = false; sc.add(q); }
    for (const m of gone) m.removeFromParent(); for (const g of fix) { let n = 0; g.traverse(m => { if (m.isMesh) n++; }); if (!n) sc.remove(g); else g.traverse(m => { m.matrixAutoUpdate = false; m.matrixWorldAutoUpdate = false; }); } }

  // ================= heroes =================
  // Each waits at its own place. Chosen: it turns, walks out to the oath stone (the walk runs at the speed its feet really cover, so nothing
  // slides), settles, shows a motion of its class and stands ready. Another choice sends it back the same way. Every change of motion is blended.
  const HOME = { knight: [-2.2, 0.6, 0.3], archer: [0.65, 0.8, 0.0], mage: [-3.6, 0.4, 0.42], druid: [1.9, -1.8, -0.2] };   /* each stands where the eye finds it past the chosen one, clear of the others' way to the stone */
  const UP = new THREE.Vector3(0, 1, 0), heroes = api.heroes, yawTo = (fx, fz, tx, tz) => Math.atan2(tx - fx, tz - fz), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const ease = (a, b, k) => a + wrap(b - a) * k;
  // the bodies come with one normal per face: round them, keeping only the real edges (armour plates, hems) sharp
  const soft = (geo, deg = 62) => { const P = geo.attributes.position, N = geo.attributes.normal; if (!P || !N) return; const cs = Math.cos(deg * DEG), at = {}, n = P.count, nx = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { nx[i * 3] = N.getX(i); nx[i * 3 + 1] = N.getY(i); nx[i * 3 + 2] = N.getZ(i); const k = Math.round(P.getX(i) * 4000) + '_' + Math.round(P.getY(i) * 4000) + '_' + Math.round(P.getZ(i) * 4000); (at[k] = at[k] || []).push(i); }
    for (const k in at) { const L = at[k]; if (L.length < 2) continue; for (const i of L) { let x = 0, y = 0, z = 0; const ax = nx[i * 3], ay = nx[i * 3 + 1], az = nx[i * 3 + 2], al = Math.hypot(ax, ay, az) || 1;
        for (const j of L) { const bx = nx[j * 3], by = nx[j * 3 + 1], bz = nx[j * 3 + 2], bl = Math.hypot(bx, by, bz) || 1; if ((ax * bx + ay * by + az * bz) / (al * bl) >= cs) { x += bx / bl; y += by / bl; z += bz / bl; } } const l = Math.hypot(x, y, z) || 1; N.setXYZ(i, x / l, y / l, z / l); } }
    N.needsUpdate = true; };
  // each file is read once; every hero is a copy of it with bones of its own (the geometry and the pictures are shared)
  const tpl = {}, model = n => tpl[n] || (tpl[n] = glb(n).then(G => { G.scene.traverse(m => { if (m.isSkinnedMesh) { m.frustumCulled = false; soft(m.geometry); } if (m.isMesh && m.material) m.material.envMapIntensity = 0.6; }); return sh(G.scene), G; }, e => { delete tpl[n]; throw e; }));
  const copy = src => { const o = src.clone(true), at = new Map(), pair = (a, b) => { at.set(a, b); a.children.forEach((c, i) => pair(c, b.children[i])); }; pair(src, o);
    for (const [a, b] of at) if (a.isSkinnedMesh) { b.skeleton = a.skeleton.clone(); b.skeleton.bones = a.skeleton.bones.map(q => at.get(q)); b.bind(b.skeleton, a.bindMatrix.clone()); b.frustumCulled = false; } return o; };
  const addHero = api.addHero = async (cls, id, o = HEROES[id] || {}, key = id) => {
    const G = await model('m/' + id); if (o.dim && !G.dim) { G.dim = 1; G.scene.traverse(m => { if (m.isMesh) m.material.color.multiplyScalar(o.dim); }); }   /* white cloth keeps its folds in the light of the stone */
    const root = copy(G.scene), g = new THREE.Group(); g.add(root);
    const mx = new THREE.AnimationMixer(root), act = {}; for (const c of G.animations) { act[c.name] = mx.clipAction(c); }
    // motion capture for this class (clips on the same skeleton names): they take the place of the stock idle / walk / show
    if (o.mo) { const M = await model('m/' + o.mo.file); for (const c0 of M.animations) { const c = c0.clone(); c.tracks = c.tracks.filter(t => { const [bn, pr] = t.name.split('.'); return root.getObjectByName(bn) && (pr === 'quaternion' || (pr === 'position' && bn === 'pelvis')); }); act[c.name] = mx.clipAction(c); } for (const k in o.mo.use) if (act[o.mo.use[k]]) act[k] = act[o.mo.use[k]]; }
    // height: pose the idle, measure the skinned body, scale to the wanted stature
    act.idle.play(); mx.update(0.01); root.updateMatrixWorld(true); const bb = new THREE.Box3(); root.traverse(m => { if (m.isSkinnedMesh) { m.computeBoundingBox(); bb.union(m.boundingBox.clone().applyMatrix4(m.matrixWorld)); } });
    const k = (o.h || 1.74) / (bb.max.y - bb.min.y); root.scale.setScalar(k); root.position.y = -bb.min.y * k;
    // walking speed from the feet: how far a planted foot travels back in one cycle of the clip
    const foot = root.getObjectByName('foot_l') || root.getObjectByName('ball_l'), W = act.walk.getClip(); let speed = 1.3;
    if (foot) { act.idle.stop(); act.walk.play(); let mn = 1e9, mxz = -1e9; const v = new THREE.Vector3(); for (let i = 0; i < 24; i++) { mx.setTime(W.duration * i / 24); root.updateMatrixWorld(true); foot.getWorldPosition(v); mn = Math.min(mn, v.z); mxz = Math.max(mxz, v.z); } speed = 2 * (mxz - mn) / W.duration; act.walk.stop(); mx.setTime(0); act.idle.play(); }
    const hm = HOME[cls], H = { key, cls, id, g, root, mx, act, speed, cur: 'idle', state: 'home', yaw: hm[2], home: new THREE.Vector3(hm[0], 0, hm[1]), homeYaw: hm[2], v: 0, sig: o.sig || ['atk'], draw: o.draw, cast: o.cast, wait: 0, head: root.getObjectByName('Head'), neck: root.getObjectByName('neck_01'), look: 0 };
    // gear in the hands: a 4x4 from the rig's mount table, or a grip (position, rotation) in the hand bone's space
    for (const w of o.gear || []) { const b = root.getObjectByName(w.bone); if (!b) continue; const wg = copy((await model('w/' + w.file)).scene); if (w.turn) wg.rotation.y = w.turn; if (w.main) { const wb = new THREE.Box3().setFromObject(wg); H.wf = w.file; H.wt = w.up ? wb.max.y - 0.06 : wb.max.z; } const h = new THREE.Group(); h.add(wg);
      // carried upright: the weapon keeps its own bearing in the hero's frame and only follows the fist; the fingers of that hand close on it
      if (w.up) { root.add(h); const sd = w.bone.slice(-1), fing = []; for (const f of ['index', 'middle', 'ring', 'pinky']) for (const n of ['01', '02', '03']) { const fb = root.getObjectByName(`${f}_${n}_${sd}`); if (fb) fing.push(fb); } const th = ['01', '02', '03'].map(n => root.getObjectByName(`thumb_${n}_${sd}`)).filter(Boolean);
        (H.up = H.up || []).push({ h, b, w, fing, th }); continue; }
      if (w.m) { h.matrixAutoUpdate = false; h.matrix.fromArray(w.m); } else { h.position.set(...w.p); h.rotation.set(...w.r); if (w.s) h.scale.setScalar(w.s); } b.add(h); (H.gear = H.gear || {})[w.file] = h; }
    const B = n => root.getObjectByName(n); H.legs = ['l', 'r'].map(sd => ({ sd, th: B('thigh_' + sd), ca: B('calf_' + sd), ft: B('foot_' + sd), h: 0, pin: new THREE.Vector3(), pw: 0 })).filter(L => L.th && L.ca && L.ft); H.pelvis = B('pelvis'); H.spine = B('spine_02'); H.chest = B('spine_03');
    H.sway = []; root.traverse(b => { if (b.isBone && /^sway_/.test(b.name)) H.sway.push({ b, p: new THREE.Vector3(), L: new THREE.Vector3(), V: new THREE.Vector3(), first: 1, k: /hair/.test(b.name) ? 1.3 : /sleeve/.test(b.name) ? 1.1 : 0.8 }); });
    H.fing = {}; for (const sd of ['l', 'r']) H.fing[sd] = ['thumb', 'index', 'middle', 'ring', 'pinky'].map(f => ['01', '02', '03'].map(n => B(`${f}_${n}_${sd}`)).filter(Boolean)); H.grip = o.grip || {}; H.narrow = o.narrow || 0; H.loose = o.mo && o.mo.loose; H.ph = Math.random() * 9;
    act.idle.time = Math.random() * 2; g.position.copy(H.home); g.rotation.y = H.yaw; if (o.hide) g.visible = false; sc.add(g); heroes[key] = H; return H; };
  const fade = (H, name, d = 0.3, once) => { if (H.cur === name && !once) return; const a = H.act[name], b = H.act[H.cur]; if (!a) return; a.reset(); a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity); a.clampWhenFinished = !!once; a.setEffectiveTimeScale(1).setEffectiveWeight(1); a.play(); if (b && b !== a) b.crossFadeTo(a, d, false); H.cur = name; };
  api.chosen = null;
  api.mode = 'make';
  // select: the chosen one between the two panels; how near the eye stands follows from how much of the height a grown man should fill
  const SEL = { fill: 0.56, y: 0.5 }; const selView = (z = 1) => { const hf = Math.tan(cam.fov * DEG / 2), d = 1.8 / (SEL.fill * 2 * hf) * z; view.p2.set(0, 1.12, OATH.z + d); view.t2.set(0, DH + 0.9 + (SEL.y - 0.5) * 2 * hf * d, OATH.z); };
  api.frame = (fill, y) => { SEL.fill = fill; SEL.y = y; if (api.mode === 'sel') selView(); };
  const WIDE = () => { if (api.mode === 'sel') return selView(1.35); view.p2.set(0, 1.6, 14.8); view.t2.set(0, 2.7, 0); };
  api.choose = H => { if (typeof H === 'string') H = heroes[H]; if (api.chosen === H) return; const old = api.chosen; if (old) { old.state = 'back'; old.sigQ = null; } api.chosen = H || null; rune.to = 0;
    if (H) { H.wait0 = old && old.g.visible && api.mode === 'sel' ? 0.55 : 0; H.spin = 0; H.state = 'out'; if (api.mode === 'sel') selView(); else { view.p2.set(0.85, 1.05, 9.5); view.t2.set(0, 1.3, OATH.z); } } else WIDE(); };
  // show the hero of a class and sex: true when there is a model for it (it then walks out); the other sex at that place steps back and leaves
  const loading = {};
  api.has = (cls, sex) => !!HEROES[cls + '_' + sex];
  api.show = async (cls, sex) => { await toMake(); const id = cls + '_' + sex; api.want = id; if (!HEROES[id]) { api.choose(null); return false; }
    if (!heroes[id] && api.chosen && api.chosen.id !== id) api.choose(null);   /* while the wanted one loads, nobody else stands in for it */
    const H = heroes[id] || await (loading[id] = loading[id] || addHero(cls, id).then(h => { h.g.visible = false; return h; })); if (api.want !== id) return true;
    for (const k in heroes) { const o = heroes[k]; if (o !== H && !o.ros && o.cls === cls && o.g.visible) { if (o.state === 'home') o.g.visible = false; else o.leave = true; } }
    H.leave = false; H.g.visible = true; api.choose(H); return true; };
  // ---- character select: the player's own characters keep each other company in the yard, everyone with the arms they really carry
  const SEATS = [[-1.45, -0.5], [1.45, -0.4], [-2.2, 1.0], [2.2, 1.1], [-1.15, -2.6], [1.2, -2.5]];
  const gearOf = c => { const H = HEROES[c.id]; if (!H || !c.gear) return H; const g = []; for (const b of H.gear) { const f = c.gear[b.main ? 'main' : 'off']; if (f === null) continue; g.push(f && f !== b.file ? Object.assign({}, b, { file: f, turn: f === 'bw_obsid' ? Math.PI : 0 }) : b); } return Object.assign({}, H, { gear: g, hide: 1 }); };
  // where there is no model yet: the drawn figure of the game on an upright sheet of air, in the light of the yard. It fades from place to place
  const paper = (c, key) => { const P = c.paper, cw = document.createElement('canvas'); cw.width = P.w; cw.height = P.h; const x = cw.getContext('2d'), t = new THREE.CanvasTexture(cw); t.colorSpace = THREE.SRGBColorSpace; const k = (c.sex === 'f' ? 1.7 : 1.8) / P.hh, gm = new THREE.PlaneGeometry(P.w * k, P.h * k); gm.translate((P.w / 2 - P.ax) * k, (P.ay - P.h / 2) * k, 0);
    const m = new THREE.Mesh(gm, new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false, fog: false })); m.renderOrder = 5; const g = new THREE.Group(), s = new THREE.Mesh(new THREE.CircleGeometry(0.62, 24), new THREE.MeshBasicMaterial({ map: glowT, color: 0x000000, transparent: true, depthWrite: false, opacity: 0.8 })); s.rotation.x = -Math.PI / 2; s.scale.set(1.2, 0.8, 1); s.position.y = 0.012; s.renderOrder = 4; g.add(m, s); g.visible = false; sc.add(g);
    return heroes[key] = { key, cls: c.cls, id: c.id, paper: P, g, m, s, x, t, a: 0, on: 0, f: -1, dir: 1, dd: 0, state: 'home', yaw: 0, home: new THREE.Vector3(), homeYaw: 0, v: 0, root: { scale: { x: 1 } } }; };
  const paperStep = (H, dt) => { const P = H.paper, there = H === api.chosen, want = there ? 1 : 0; if (H.wait0 > 0) { H.wait0 -= dt; } else if (H.on !== want) { H.a -= dt * 3.4; if (H.a <= 0) { H.a = 0; H.on = want; H.g.position.copy(want ? OATH : H.home); H.g.position.y = want ? DH : 0; H.state = want ? 'ready' : 'home'; H.dd = 0; if (want) rune.to = 1; } } else H.a = Math.min(1, H.a + dt * 2.6);
    H.g.rotation.y = yawTo(H.g.position.x, H.g.position.z, cam.position.x, cam.position.z); { const D = Math.hypot(cam.position.x - H.g.position.x, cam.position.z - H.g.position.z), q = Math.min(0.2, 0.75 / D); H.m.position.set(0, (cam.position.y - H.g.position.y) * q, D * q); H.m.scale.setScalar(1 - q); }   /* drawn a step nearer and as much smaller: the same place for the eye, and the toes stay clear of the stone */
    const l = H.on ? 0.96 : 0.5; H.m.material.color.setRGB(l, l * (H.on ? 0.97 : 0.94), l * (H.on ? 0.94 : 0.98)); H.m.material.opacity = H.a; H.s.material.opacity = H.a * 0.8;
    const f = Math.floor(api.time * 1000 / (P.ms || 90)) % P.n, d = ((1 + H.dd) % 8 + 8) % 8; if (f === H.f && d === H.dir && H.ok) return; const ok = P.draw(H.x, d, f); if (ok) { H.f = f; H.dir = d; H.ok = 1; H.t.needsUpdate = true; } };
  let rosQ = 0; const drop = H => { sc.remove(H.g); if (H.paper) { H.t.dispose(); H.m.material.dispose(); H.m.geometry.dispose(); } else { H.mx.stopAllAction(); H.g.traverse(m => { if (m.isSkinnedMesh) m.skeleton.dispose(); }); } delete heroes[H.key]; };
  // list: [{ key, id, cls, sex, gear: { main, off }, paper }], pick: the key of the one on the stone. It is there at once the first time
  api.roster = async (list, pick) => { const q = ++rosQ, first = api.mode !== 'sel' || !api.chosen; const ks = list.map(c => 'r:' + c.key), hs = await Promise.all(list.map((c, i) => heroes[ks[i]] || (HEROES[c.id] ? addHero(c.cls, c.id, gearOf(c), ks[i]).catch(() => addHero(c.cls, c.id, Object.assign({ hide: 1 }, HEROES[c.id]), ks[i])) : c.paper ? paper(c, ks[i]) : null)));
    if (q !== rosQ) { return false; }
    api.mode = 'sel'; for (const k in heroes) { const H = heroes[k]; if (H.ros || k.slice(0, 2) === 'r:') { if (ks.indexOf(k) < 0) { if (api.chosen === H) api.chosen = null; drop(H); } } else { H.g.visible = false; H.state = 'home'; H.leave = false; H.g.position.copy(H.home); H.yaw = H.homeYaw; } } if (api.chosen && !api.chosen.ros) api.chosen = null;
    hs.forEach((H, i) => { if (!H) return; const p = SEATS[i % SEATS.length]; H.ros = 1; H.home.set(p[0], 0, p[1]); H.homeYaw = -p[0] * 0.13; if (!H.g.visible) { H.g.visible = true; H.yaw = H.homeYaw; H.g.position.copy(H.home); H.state = 'home'; for (const L of H.legs || []) L.set = 0; } });
    const P = heroes['r:' + pick]; if (first) { selView(1.3); view.p.copy(view.p2); view.t.copy(view.t2); rune.a = 0; } if (P && first) stand(P); else api.choose(P || null); return true; };
  const stand = H => { api.chosen = H; H.wait0 = 0; H.spin = 0; H.v = 0; H.g.position.set(OATH.x, 0, OATH.z); if (H.paper) { H.on = 1; H.a = 0; H.g.position.y = DH; H.state = 'ready'; } else { for (const L of H.legs) { L.set = 0; L.h = DH; } H.ph2 = DH; H.yaw = camYaw(H); H.state = 'settle'; H.wait = 1.1; } rune.to = 1; selView(); };
  api.pickKey = k => { const H = heroes['r:' + k]; if (api.mode === 'sel' && H) api.choose(H); return !!H; };
  const toMake = async () => { if (api.mode === 'sel') { rosQ++; api.mode = 'make'; api.chosen = null; rune.to = rune.a = 0; for (const k in heroes) if (heroes[k].ros) heroes[k].g.visible = false; WIDE(); view.p.copy(view.p2); view.t.copy(view.t2); }
    if (!api.res) api.res = Promise.all((opt.residents || ['knight_f', 'archer_m', 'mage_f']).map(id => heroes[id] || addHero(id.split('_')[0], id))); await api.res; if (api.mode === 'make') for (const k in heroes) if (!heroes[k].ros && !heroes[k].leave && !Object.values(heroes).some(o => o !== heroes[k] && !o.ros && o.cls === heroes[k].cls && o.g.visible)) heroes[k].g.visible = true; };
  // turning the one on the stone by hand (radians; the drawn figures turn by eighths)
  api.turn = a => { const H = api.chosen; if (!H || H.state !== 'ready' && H.state !== 'show') return; if (H.paper) { H.ddf = (H.ddf || 0) + a / (Math.PI / 4); const n = Math.trunc(H.ddf); H.ddf -= n; H.dd += n; } else H.spin += a; };
  // off into the world: the runes flare, the class motion once more, the eye goes in
  api.depart = () => { const H = api.chosen; rune.to = 2.6; if (H) { selView(0.72); if (H.act && (H.state === 'ready' || H.state === 'settle')) { H.state = 'show'; H.sigQ = H.sig.slice(); H.fx = { t: -0.1 }; } } };
  // on the screen (0..1): head and feet of everybody, for the name tags and for picking with the finger
  const _s = new THREE.Vector3(), spot = (x, y, z) => { _s.set(x, y, z).project(cam); return [(_s.x + 1) / 2, (1 - _s.y) / 2]; };
  api.spots = () => { const r = []; if (api.mode === 'sel') for (const k in heroes) { const H = heroes[k]; if (!H.ros || !H.g.visible) continue; const p = H.g.position, h = (HEROES[H.id] || { h: 1.78 }).h, a = spot(p.x, p.y + h + 0.1, p.z), b = spot(p.x, p.y, p.z); r.push({ key: k.slice(2), x: a[0], y: a[1], fy: b[1], w: (b[1] - a[1]) * 0.26 / cam.aspect * 1.0, z: p.z, on: H === api.chosen, a: H.paper ? H.a : 1 }); } return r; };
  const camYaw = H => yawTo(H.g.position.x, H.g.position.z, cam.position.x, cam.position.z);
  // walking: the body goes where it faces and steers toward the goal, so a turn is a curve of real steps; speed and the clip keep one rhythm
  const walkTo = (H, dst, dt, endYaw) => { const p = H.g.position, dx = dst.x - p.x, dz = dst.z - p.z, d = Math.hypot(dx, dz); let want = yawTo(p.x, p.z, dst.x, dst.z); if (endYaw != null && d < 1.1) want = H.yaw + wrap(want - H.yaw) * (d / 1.1) + wrap(endYaw - H.yaw) * (1 - d / 1.1);
    const err = wrap(want - H.yaw), rate = 3.0 * dt; H.yaw += Math.max(-rate, Math.min(rate, err * Math.min(1, dt * 7) / Math.max(dt, 1e-3) * dt));
    const vmax = H.speed * 1.18 * Math.min(1, d / 0.6 + 0.22) * Math.max(0.3, Math.cos(Math.min(1.5, Math.abs(err)))); H.v += (vmax - H.v) * Math.min(1, dt * 4);
    fade(H, 'walk', 0.3); H.act.walk.setEffectiveTimeScale(Math.max(0.5, H.v / H.speed));
    const near = Math.max(0, 1 - d / 0.7), fx = Math.sin(H.yaw) * (1 - near) + (d > 1e-4 ? dx / d : 0) * near, fz = Math.cos(H.yaw) * (1 - near) + (d > 1e-4 ? dz / d : 0) * near, fl = Math.hypot(fx, fz) || 1, st = Math.min(d, H.v * dt); p.x += fx / fl * st; p.z += fz / fl * st;
    if (H.ros) for (const k in heroes) { const o = heroes[k]; if (o === H || !o.ros || !o.g.visible || o.paper) continue; const ex = p.x - o.g.position.x, ez = p.z - o.g.position.z, e = Math.hypot(ex, ez); if (e > 0.95 || d < 0.3) continue; const cx = Math.cos(H.yaw), cz = -Math.sin(H.yaw), sd = ex * cx + ez * cz >= 0 ? 1 : -1, q = (0.95 - e) * dt * 2.2; p.x += cx * sd * q; p.z += cz * sd * q; }   /* two who meet on the way step aside */
    return d < 0.05; };
  // a turn on the spot is stepped, never slid: the walk marks time while the body comes round
  const turnTo = (H, yaw, dt) => { const err = wrap(yaw - H.yaw); if (Math.abs(err) < 0.04) { H.yaw = yaw; if (H.cur !== 'idle') fade(H, 'idle', 0.35); return true; } const big = Math.abs(err) > 0.3 || (H.cur === 'walk' && Math.abs(err) > 0.08);
    if (big) { fade(H, 'walk', 0.25); H.act.walk.setEffectiveTimeScale(0.75); } else if (H.cur !== 'idle') fade(H, 'idle', 0.35); const rate = (big ? 2.7 : 0.9) * dt; H.yaw += Math.max(-rate, Math.min(rate, err)); return false; };
  const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _e = new THREE.Euler();
  const carry = H => { for (const u of H.up || []) { const w = u.w, c = w.curl == null ? 1.0 : w.curl, ax = w.cax || [0, 0, 1];
      H.root.updateMatrixWorld(true); u.b.getWorldPosition(_v); H.root.worldToLocal(_v); const k = 1 / H.root.scale.x; u.h.position.set(_v.x + w.p[0] * k, _v.y + w.p[1] * k, _v.z + w.p[2] * k); u.h.rotation.set(...w.r); } };
  // the head follows what matters: the chosen one meets the eye of whoever is choosing, those who wait watch the one on the stone
  const _q2 = new THREE.Quaternion(), _q3 = new THREE.Quaternion(), _hp = new THREE.Vector3(), _ax = new THREE.Vector3();
  const look = (H, dt) => { if (!H.head) return; const c = api.chosen; let on = 0, ty = 0, tp = 0; H.head.getWorldPosition(_hp);
    const at = (x, y, z) => { const dy = wrap(Math.atan2(x - _hp.x, z - _hp.z) - H.yaw); if (Math.abs(dy) > 1.75) return; on = 1; ty = Math.max(-1.05, Math.min(1.05, dy)); tp = Math.max(-0.3, Math.min(0.4, Math.atan2(y - _hp.y, Math.hypot(x - _hp.x, z - _hp.z)))); };
    if (H === c && (H.state === 'ready' || H.state === 'settle')) at(cam.position.x, cam.position.y, cam.position.z); else if (H.state === 'home' && c && c !== H && c.state !== 'home') at(c.g.position.x, c.g.position.y + 1.5, c.g.position.z);
    else if (H.state === 'home') { ty = Math.sin(api.time * 0.23 + H.home.x) * 0.22; tp = Math.sin(api.time * 0.17 + H.home.z) * 0.05; }
    const k = Math.min(1, dt * 2.6); H.ly = (H.ly || 0) + (ty - (H.ly || 0)) * k; H.lp = (H.lp || 0) + (tp - (H.lp || 0)) * k; if (Math.abs(H.ly) < 1e-3 && Math.abs(H.lp) < 1e-3) return;
    for (const [b, w] of [[H.neck, 0.4], [H.head, 0.6]]) { if (!b) continue; b.parent.updateWorldMatrix(true, false); b.parent.getWorldQuaternion(_q2); _q3.copy(_q2).multiply(b.quaternion);
      _q.setFromAxisAngle(UP, H.ly * w).multiply(_qp.setFromAxisAngle(_ax.set(Math.cos(H.yaw), 0, -Math.sin(H.yaw)), -H.lp * w)); b.quaternion.copy(_q2.invert()).multiply(_q.multiply(_q3)); } };
  const _qp = new THREE.Quaternion();
  // ---- what each class shows on the stone: light, sparks and wind of its own
  const glowT = cv(64, 64, (x) => { const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.25, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); });
  const PN = 360, pp = new Float32Array(PN * 3), pc = new Float32Array(PN * 3), PT = []; for (let i = 0; i < PN; i++) PT.push({ l: 0 });
  const pts = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(pp, 3)).setAttribute('color', new THREE.BufferAttribute(pc, 3)), new THREE.PointsMaterial({ map: glowT, size: 0.09, vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); pts.frustumCulled = false; pts.renderOrder = 6; sc.add(pts);
  let pi = 0; const spark = (x, y, z, vx, vy, vz, life, r, g, b, grav, drag) => { const q = PT[pi = (pi + 1) % PN]; q.x = x; q.y = y; q.z = z; q.vx = vx; q.vy = vy; q.vz = vz; q.l = q.L = life; q.r = r; q.g = g; q.b = b; q.gr = grav; q.dr = drag || 0; };
  const orb = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowT, color: 0xb59cff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 })); orb.renderOrder = 6; sc.add(orb); const orbL = new THREE.PointLight(0xa58cff, 0, 9, 1.8); sc.add(orbL); let orbA = 0;
  const streak = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: glowT, color: 0xd8ffd0, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0, side: THREE.DoubleSide })); streak.renderOrder = 6; sc.add(streak); const arrow = { t: -1, p: new THREE.Vector3(), v: new THREE.Vector3() };
  const ring = new THREE.Mesh(new THREE.RingGeometry(0.86, 1, 64), new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0, side: THREE.DoubleSide })); ring.rotation.x = -Math.PI / 2; ring.position.copy(OATH).setY(DH + 0.02); ring.renderOrder = 6; sc.add(ring); let ringT = -1;
  const tip = (H, file, x, y, z) => { const u = (H.up || []).find(q => q.w.file === file), g = u ? u.h : H.gear && H.gear[file]; if (!g) return null; g.updateWorldMatrix(true, false); return _hp.set(x, y, z).applyMatrix4(g.matrixWorld).clone(); };
  const fx = (H, dt) => { const c = api.chosen, F = H.fx; if (!F) return; F.t += dt; const t = F.t, once = (k, at) => { if (t >= at && !F[k]) { F[k] = 1; return true; } return false; }, R = Math.random;
    if (H.cls === 'mage') { const p = tip(H, H.wf, 0, H.wt, 0); if (p) { const a = H === c ? (t < 2.2 ? 0.25 + 1.2 * Math.pow(Math.sin(Math.min(1, t / 2.2) * Math.PI), 2) : 0.42 + 0.1 * Math.sin(t * 2.4)) : 0; orbA += (a - orbA) * Math.min(1, dt * 4); orb.position.copy(p); orb.scale.setScalar(0.5 + orbA * 0.9); orb.material.opacity = Math.min(1, orbA); orbL.position.copy(p); orbL.intensity = orbA * 14;
        if (H === c && R() < dt * (t < 2.2 ? 70 : 9)) { const a2 = R() * 6.3, r = t < 2.2 ? 0.9 : 0.25; spark(t < 2.2 ? H.g.position.x + Math.cos(a2) * r : p.x, t < 2.2 ? H.g.position.y + 0.1 + R() * 0.3 : p.y, t < 2.2 ? H.g.position.z + Math.sin(a2) * r : p.z, -Math.sin(a2) * 0.5, 0.7 + R() * 0.9, Math.cos(a2) * 0.5, 1.6 + R(), 0.62, 0.48, 1, -0.1, 0.4); } } }
    else if (H.cls === 'knight') { if (once('hit', 0.62)) { ringT = 0; const p = tip(H, H.wf, 0, 0, H.wt * 0.86) || H.g.position.clone().setY(1); for (let i = 0; i < 70; i++) { const a2 = R() * 6.3, v = 1 + R() * 3; spark(p.x, p.y, p.z, Math.cos(a2) * v, 0.6 + R() * 3, Math.sin(a2) * v, 0.5 + R() * 0.7, 1, 0.72, 0.3, 7, 1.2); } }
      if (H === c && t > 1.7 && R() < dt * 5) { const p = tip(H, H.wf, 0, 0, 0.15 + R() * (H.wt - 0.2)); if (p) spark(p.x, p.y, p.z, 0, 0.12, 0, 0.5, 0.9, 0.9, 1, 0, 0); } }
    else if (H.cls === 'archer') { if (once('loose', H.loose || 0.82)) { const p = tip(H, H.wf, 0, 0, 0) || H.g.position.clone().setY(1.4); arrow.t = 0; arrow.p.copy(p); arrow.v.set(Math.sin(H.yaw + 2.5) * 18, 15, Math.cos(H.yaw + 2.5) * 18); for (let i = 0; i < 46; i++) { const a2 = R() * 6.3, r = 0.3 + R() * 0.9; spark(H.g.position.x + Math.cos(a2) * r, H.g.position.y + 0.05, H.g.position.z + Math.sin(a2) * r, -Math.sin(a2) * 1.6, 0.5 + R() * 1.6, Math.cos(a2) * 1.6, 1 + R(), 0.5, 0.95, 0.45, -0.3, 0.9); } } } };
  const fxStep = dt => { for (let i = 0; i < PN; i++) { const q = PT[i]; if (q.l <= 0) { pc[i * 3] = pc[i * 3 + 1] = pc[i * 3 + 2] = 0; continue; } q.l -= dt; const d = Math.max(0, 1 - q.dr * dt); q.vx *= d; q.vz *= d; q.vy = q.vy * d - q.gr * dt; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (q.y < 0.02) { q.y = 0.02; q.vy *= -0.3; }
      const a = Math.max(0, Math.min(1, q.l / q.L * 2)); pp[i * 3] = q.x; pp[i * 3 + 1] = q.y; pp[i * 3 + 2] = q.z; pc[i * 3] = q.r * a; pc[i * 3 + 1] = q.g * a; pc[i * 3 + 2] = q.b * a; } pts.geometry.attributes.position.needsUpdate = pts.geometry.attributes.color.needsUpdate = true;
    if (ringT >= 0) { ringT += dt; const u = ringT / 0.9; ring.scale.setScalar(0.3 + u * 2.3); ring.material.opacity = Math.max(0, 1 - u) * 0.8; if (u >= 1) { ringT = -1; ring.material.opacity = 0; } }
    if (arrow.t >= 0) { arrow.t += dt; arrow.p.addScaledVector(arrow.v, dt); arrow.v.y -= 3 * dt; streak.position.copy(arrow.p); streak.lookAt(cam.position); _ax.copy(arrow.v).normalize().applyQuaternion(_q.copy(streak.quaternion).invert()); streak.rotateZ(Math.atan2(_ax.y, _ax.x)); streak.scale.set(2.6, 0.09, 1); streak.material.opacity = Math.max(0, 1 - arrow.t / 2.2); if (arrow.t > 2.2) { arrow.t = -1; streak.material.opacity = 0; } }
    if (!api.chosen || api.chosen.cls !== 'mage') { orbA += (0 - orbA) * Math.min(1, dt * 4); orb.material.opacity = Math.min(1, orbA); orbL.intensity = orbA * 14; } };
  // ---- the body's own life, laid over the clips
  const _pq = new THREE.Quaternion(), _wq = new THREE.Quaternion(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _t = new THREE.Vector3(), _n = new THREE.Vector3(), _d1 = new THREE.Vector3(), _d2 = new THREE.Vector3(), _fq = new THREE.Quaternion();
  const rotW = (b, q) => { b.parent.updateWorldMatrix(true, false); b.parent.getWorldQuaternion(_pq); _wq.copy(_pq).multiply(b.quaternion); b.quaternion.copy(_pq.invert()).multiply(_fq.copy(q).multiply(_wq)); };   /* turn a bone by a rotation given in the world */
  const groundAt = (x, z) => { const d = Math.hypot(x - OATH.x, z - OATH.z); return d < 1.5 ? DH : d < 2.24 ? 0.08 : 0; };
  // breath and a slow shift of weight
  const micro = (H, dt) => { const t = api.time + H.ph, idle = H.cur === 'idle' ? 1 : 0.35; if (H.spine) rotW(H.spine, _q.setFromAxisAngle(_ax.set(Math.cos(H.yaw), 0, -Math.sin(H.yaw)), Math.sin(t * 1.55) * 0.011 * idle)); if (H.chest) rotW(H.chest, _q.setFromAxisAngle(_ax.set(Math.sin(H.yaw), 0, Math.cos(H.yaw)), Math.sin(t * 0.37) * 0.014 * idle));
    if (H.pelvis && idle === 1) { const sx = Math.sin(t * 0.37) * 0.012, k = 1 / H.root.scale.x; H.pelvis.position.x += Math.cos(H.yaw - H.g.rotation.y) * sx * k; } };
  // the hands: a grip that fits what is held, an easy curl when empty, the string fingers of a draw, the open hand of a casting
  const hands = (H, dt) => { const t = api.time + H.ph, a = H.act[H.cur], ct = a ? a.time : 0; for (const sd of ['l', 'r']) { const F = H.fing[sd]; if (!F) continue; let g = H.grip[sd];
      for (let i = 0; i < F.length; i++) { let c; if (g != null) c = i === 0 ? g * 0.42 : g * (1 + (i - 2.5) * 0.05); else { c = i === 0 ? 0.1 : 0.16 + i * 0.07 + Math.sin(t * 0.6 + i * 1.3 + (sd === 'l' ? 2 : 0)) * 0.035;
          if (H.draw === sd && H.cur === 'atk') { const u = Math.min(1, ct / 0.35) * (ct < 0.86 ? 1 : Math.max(0, 1 - (ct - 0.86) / 0.1)); c = i >= 1 && i <= 3 ? c + (1.05 - c) * u : i === 4 ? c + (1.3 - c) * u : c + (0.55 - c) * u; }
          if (H.cast === sd && H.cur === 'skill') { const u = Math.sin(Math.min(1, Math.max(0, (ct - 0.35) / 1.2)) * Math.PI); c = c + (-0.2 - c) * u; } }
        H.fc = H.fc || {}; const key = sd + i, cur = H.fc[key] == null ? c : H.fc[key] + (c - H.fc[key]) * Math.min(1, dt * 10); H.fc[key] = cur; const J = F[i]; for (let j = 0; j < J.length; j++) J[j].quaternion.multiply(_q.setFromAxisAngle(_ax.set(0, 0, 1), cur * (i === 0 ? [0.5, 1, 0.8][j] : [0.85, 1.12, 0.8][j]))); } } };
  // the feet: each finds the height of the ground under it; standing, they stay where they were set down
  const feet = (H, dt) => { const iw = H.act.idle ? H.act.idle.getEffectiveWeight() : 0; const still = H.cur === 'idle' && H.v < 0.02 && !(H.trn && H.state === 'ready') && (H.state === 'home' || H.state === 'ready' || H.state === 'show' || H.state === 'settle'); H.g.updateMatrixWorld(true); let low = 1e9;
    for (const L of H.legs) { L.ft.getWorldPosition(_c); const gh = groundAt(_c.x, _c.z); L.h += (gh - L.h) * Math.min(1, dt * 11); low = Math.min(low, L.h); }
    if (H.pelvis) { H.ph2 = (H.ph2 == null ? low : H.ph2 + (low - H.ph2) * Math.min(1, dt * 9)); H.pelvis.parent.updateWorldMatrix(true, false); H.pelvis.getWorldPosition(_t); _t.y += H.ph2; H.pelvis.parent.worldToLocal(_t); H.pelvis.position.copy(_t); H.g.updateMatrixWorld(true); }
    for (const L of H.legs) { L.th.getWorldPosition(_a); L.ca.getWorldPosition(_b); L.ft.getWorldPosition(_c); L.ft.getWorldQuaternion(_fq2); _t.copy(_c); _t.y += L.h - H.ph2; if (H.narrow && iw > 0.01) { const lx = Math.cos(H.yaw), lz = -Math.sin(H.yaw), d = (_t.x - H.g.position.x) * lx + (_t.z - H.g.position.z) * lz, k = d * (1 - H.narrow) * iw; _t.x -= lx * k; _t.z -= lz * k; }
      L.pw += ((still ? 1 : 0) - L.pw) * Math.min(1, dt * (still ? 3 : 9)); if (!still) L.set = 0; if (!L.set) { L.pin.copy(_t); L.set = still ? 1 : 0; L.pw = 0; } else { _t.x += (L.pin.x - _t.x) * L.pw; _t.z += (L.pin.z - _t.z) * L.pw; }
      const l1 = _a.distanceTo(_b), l2 = _b.distanceTo(_c), dd = Math.min(l1 + l2 - 1e-3, Math.max(Math.abs(l1 - l2) + 1e-3, _a.distanceTo(_t)));
      _d1.subVectors(_b, _a); _d2.subVectors(_c, _b); _n.crossVectors(_d1, _d2); if (_n.lengthSq() < 1e-8) _n.set(Math.cos(H.yaw), 0, -Math.sin(H.yaw)); _n.normalize();
      const k0 = Math.acos(Math.max(-1, Math.min(1, _d1.clone().normalize().dot(_d2.clone().normalize())))), k1 = Math.PI - Math.acos(Math.max(-1, Math.min(1, (l1 * l1 + l2 * l2 - dd * dd) / (2 * l1 * l2))));
      if (Math.abs(k1 - k0) > 1e-4) { rotW(L.ca, _q.setFromAxisAngle(_n, k1 - k0)); L.ca.updateWorldMatrix(true, true); }
      L.ft.getWorldPosition(_c); _d1.subVectors(_c, _a).normalize(); _d2.subVectors(_t, _a).normalize(); rotW(L.th, _q.setFromUnitVectors(_d1, _d2)); L.th.updateWorldMatrix(true, true);
      L.ft.parent.getWorldQuaternion(_pq); L.ft.quaternion.copy(_pq.invert()).multiply(_fq2); } };
  const _fq2 = new THREE.Quaternion();
  // hair, sleeves and skirts lag behind the body and swing back; a breath of wind keeps them alive when it stands
  const sway = (H, dt) => { if (!H.sway.length) return; H.g.updateMatrixWorld(true); const t = api.time;
    for (const S of H.sway) { S.b.getWorldPosition(_a); if (S.first) { S.p.copy(_a); S.first = 0; } _b.subVectors(_a, S.p).divideScalar(Math.max(dt, 1e-3)); S.p.copy(_a); if (_b.lengthSq() > 9) _b.setLength(3);      /* speeds first, from the clip's own pose, so one bone's swing never feeds the next */
      _t.copy(_b).multiplyScalar(-0.11 * S.k); _t.x += Math.sin(t * 1.1 + _a.z * 2 + _a.y) * 0.022 * S.k; _t.z += Math.sin(t * 0.8 + _a.x * 2) * 0.016 * S.k; const h = Math.min(dt, 0.034);
      S.V.x += ((_t.x - S.L.x) * 70 - S.V.x * 7.5) * h; S.V.y += ((_t.y - S.L.y) * 70 - S.V.y * 7.5) * h; S.V.z += ((_t.z - S.L.z) * 70 - S.V.z * 7.5) * h; S.L.addScaledVector(S.V, h); if (S.L.lengthSq() > 0.3) S.L.setLength(0.55); }
    for (const S of H.sway) { _n.set(0, -1, 0).cross(S.L); const an = Math.min(0.5, _n.length()); if (an > 1e-4) rotW(S.b, _q.setFromAxisAngle(_n.normalize(), an)); } };
  api.onStep = dt => { fxStep(dt); for (const k in heroes) { const H = heroes[k]; if (!H.g.visible) continue; if (H.paper) { paperStep(H, dt); continue; } H.mx.update(dt); H.g.updateMatrixWorld(true); micro(H, dt); hands(H, dt); carry(H);
      if (H.state === 'out' && H.wait0 > 0) H.wait0 -= dt; else if (H.state === 'out') { if (walkTo(H, OATH, dt, camYaw(H))) { H.state = 'settle'; H.v = 0; H.wait = 0.5; fade(H, 'idle', 0.4); rune.to = 1; } }
      else if (H.state === 'settle') { const ok = turnTo(H, camYaw(H), dt); H.wait -= dt; if (ok && H.wait <= 0) { H.state = 'show'; H.sigQ = H.sig.slice(); H.wait = 0; H.fx = { t: -0.28 }; } }
      else if (H.state === 'show') { const a = H.act[H.cur];
        if (H.cur === 'idle' || (a && a.loop === THREE.LoopOnce && a.time >= a.getClip().duration - 0.32)) { if (H.sigQ && H.sigQ.length) fade(H, H.sigQ.shift(), 0.28, true); else if (H.cur !== 'idle') { fade(H, 'idle', 0.4); H.state = 'ready'; } else H.state = 'ready'; } }
      else if (H.state === 'ready') { if (H.ros) { const e = camYaw(H) + (H.spin || 0) - H.yaw; H.yaw += e * Math.min(1, dt * 9); H.trn = Math.abs(e) > 0.012; } }
      else if (H.state === 'back') { if (H.cur !== 'walk' && H.cur !== 'idle') fade(H, 'idle', 0.25); if (walkTo(H, H.home, dt)) { H.state = 'turn'; H.v = 0; } }
      else if (H.state === 'turn') { if (turnTo(H, H.homeYaw, dt)) { H.state = 'home'; if (H.leave) { H.leave = false; H.g.visible = false; } } }
      H.g.rotation.y = H.yaw; feet(H, dt); sway(H, dt); if (H.state === 'show' || H.state === 'ready' || (H.cls === 'mage' && H.fx)) fx(H, dt); if (H.state === 'home') H.fx = null; look(H, dt); } };
  if (opt.residents !== false) await toMake();
  return api;
}
