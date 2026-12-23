// DRAEN character creation: a real-time 3D stage (the yard before the north gate of Harben at moonrise).
// The heroes wait at their own places; the chosen one walks out to the oath stone and shows a motion of its class.
// Models: our own heroes (tools/autorig/models) and CC0 scans from Poly Haven (see docs/assets-sel3d.md). Engine: three.js.
import * as THREE from './lib/three.js';
import { GLTFLoader } from './lib/GLTFLoader.js';
import { MeshoptDecoder } from './lib/meshopt_decoder.module.js';

const BASE = new URL('.', import.meta.url).href;
const KM = { sword: [-0.02354, 0.66901, -0.74288, 0, -0.9997, -0.02061, 0.01312, 0, -0.00654, 0.74297, 0.66929, 0, -0.01273, 0.07694, 0.00468, 1], shield: [0.09766, -0.60659, -0.789, 0, 0.97489, -0.1011, 0.1984, 0, -0.20011, -0.78856, 0.58148, 0, 0.07603, 0.17752, -0.04917, 1] };
const BOW = { file: 'bw_hunter', bone: 'hand_l', up: 1, p: [0.02, -0.07, 0.02], r: [0.1, -1.35, 0.12] }, STAFF = { file: 'st_oak', bone: 'hand_r', up: 1, p: [-0.02, -0.02, 0.03], r: [0.06, 0, 0.05] };
// the heroes there are models for (class_sex): stature, the motions shown on the oath stone, what they carry
export const HEROES = {
  knight_f: { h: 1.72, sig: ['atk'], gear: [{ file: 'sw_oath', bone: 'hand_r', m: KM.sword }, { file: 'shield_wood_round', bone: 'lowerarm_l', m: KM.shield }] },
  archer_m: { h: 1.8, sig: ['atk'], gear: [BOW] }, archer_f: { h: 1.72, sig: ['atk'], gear: [BOW] },
  mage_m: { h: 1.78, sig: ['skill'], gear: [STAFF] }, mage_f: { h: 1.7, sig: ['skill'], gear: [STAFF] } };
const QUAL = { high: { px: 2, sh: 2048, parts: 1, grass: 1 }, mid: { px: 1.5, sh: 1024, parts: 0.6, grass: 0.6 }, low: { px: 1, sh: 0, parts: 0.3, grass: 0.3 } };

export async function mount(host, opt = {}) {
  const Q = QUAL[opt.quality] || QUAL.high, W = () => host.clientWidth || innerWidth, H = () => host.clientHeight || innerHeight;
  const R = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  R.setPixelRatio(Math.min(devicePixelRatio || 1, Q.px)); R.setSize(W(), H()); R.outputColorSpace = THREE.SRGBColorSpace; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.05;
  if (Q.sh) { R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap; }
  host.appendChild(R.domElement); R.domElement.style.cssText = 'display:block;width:100%;height:100%';
  const sc = new THREE.Scene(); sc.fog = new THREE.FogExp2(0x1a2438, 0.022);
  const cam = new THREE.PerspectiveCamera(32, W() / H(), 0.2, 400);
  const TL = new THREE.TextureLoader(), GL = new GLTFLoader(); GL.setMeshoptDecoder(MeshoptDecoder);
  const tex = (n, rep, srgb) => { const t = TL.load(BASE + 't/' + n + '.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; if (rep) t.repeat.set(rep, rep); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const glb = n => GL.loadAsync(BASE + n + '.glb');
  const sh = o => { o.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } }); return o; };

  // ---- sky: the moonrise panorama on a far dome
  { const t = TL.load(BASE + 't/sky.webp'); t.colorSpace = THREE.SRGBColorSpace; const g = new THREE.SphereGeometry(300, 48, 20, 0, Math.PI * 2, 0, Math.PI * 0.5625);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide, fog: false, color: 0x9aa6c8 })); m.rotation.y = opt.skyRot != null ? opt.skyRot : 1.05; m.position.y = -18; sc.add(m); }

  // ---- lights: the cold moon from behind the wall, the warm fires of the yard
  sc.add(new THREE.HemisphereLight(0x6a86c4, 0x1d1712, 1.0));
  const moon = new THREE.DirectionalLight(0x9db9ff, 1.9); moon.position.set(-10, 15, -20); moon.target.position.set(0, 0, 1);
  if (Q.sh) { moon.castShadow = true; moon.shadow.mapSize.set(Q.sh, Q.sh); const c = moon.shadow.camera; c.left = -16; c.right = 16; c.top = 16; c.bottom = -12; c.near = 1; c.far = 60; moon.shadow.bias = -0.0005; moon.shadow.normalBias = 0.03; }
  sc.add(moon, moon.target);
  const key = new THREE.SpotLight(0xffd2a0, 0, 26, 0.42, 0.7, 1.2); key.position.set(-4.2, 6.2, 11.5); key.target.position.set(0, 1.0, 4.4); if (Q.sh) { key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -0.0006; } sc.add(key, key.target);
  const fill = new THREE.DirectionalLight(0xffc9a0, 0.55); fill.position.set(3, 4, 14); sc.add(fill);
  const fires = [];
  const fire = (x, y, z, pw) => { const l = new THREE.PointLight(0xff9a48, pw, 22, 1.6); l.position.set(x, y, z); sc.add(l); fires.push({ l, pw, ph: Math.random() * 9 }); return l; };

  // ---- ground: worn cobbles of the yard, forest soil beyond
  { const m = new THREE.MeshStandardMaterial({ map: tex('cob_d', 14, 1), normalMap: tex('cob_n', 14), roughnessMap: tex('cob_arm', 14), aoMap: tex('cob_arm', 14), metalness: 0, color: 0x9a948c, normalScale: new THREE.Vector2(1.4, 1.4) });
    const g = new THREE.Mesh(new THREE.PlaneGeometry(56, 44), m); g.rotation.x = -Math.PI / 2; g.position.set(0, 0, 4); g.receiveShadow = true; sc.add(g);
    const m2 = new THREE.MeshStandardMaterial({ map: tex('soil_d', 30, 1), normalMap: tex('soil_n', 30), roughnessMap: tex('soil_arm', 30), color: 0x77705f });
    const g2 = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), m2); g2.rotation.x = -Math.PI / 2; g2.position.y = -0.03; g2.receiveShadow = true; sc.add(g2); }

  // ---- the fort: pieces of one kit set as the north wall with its gate, a round tower and the wall stair
  const [fort, door, rk1, rk2, boulder, trunk, barrels, crate, statue, grass, fern, chest, bucket, stump, shrub, ladder, shield, lion, lantern] = await Promise.all(
    ['modular_fort_01', 'large_castle_door', 'rock_moss_set_01', 'rock_moss_set_02', 'boulder_01', 'dead_tree_trunk', 'wooden_barrels_01', 'wooden_crate_02', 'gothic_statue', 'grass_medium_01', 'fern_02', 'treasure_chest', 'wooden_bucket_01', 'tree_stump_01', 'shrub_02', 'wooden_ladder', 'kite_shield', 'lion_head', 'wooden_lantern_01'].map(n => glb('e/' + n).then(g => g.scene)));
  const kit = {}; for (const c of fort.children) kit[c.name.replace('modular_fort_01_', '')] = c;
  // a piece (or a whole model) centred on its footprint, standing on y = 0
  const unit = src => { const o = src.clone(true); o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); o.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(o), c = b.getCenter(new THREE.Vector3()); o.position.set(-c.x, -b.min.y, -c.z); const g = new THREE.Group(); g.add(o); g.userData.size = b.getSize(new THREE.Vector3()); return sh(g); };
  const put = (src, x, y, z, ry = 0, s = 1) => { const g = unit(src); g.position.set(x, y, z); g.rotation.y = ry; g.scale.setScalar(s); sc.add(g); return g; };
  const part = (model, i) => model.children[i % model.children.length];
  const WZ = -12, Rq = Math.PI / 2;
  put(kit.wall_thin_gate_01, 0, 0, WZ, Rq); put(kit.wall_thin_straight_01, -11.1, 0, WZ, Rq); put(kit.wall_thin_straight_02, 11.1, 0, WZ, Rq);
  put(kit.wall_thin_straight_01, -25.9, 0, WZ, Rq); put(kit.wall_thin_straight_02, 25.9, 0, WZ, Rq);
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
  const banners = []; for (const x of [-5.2, 5.2, -13.5, 13.5]) { const g = new THREE.PlaneGeometry(1.5, 4.4, 8, 22); g.translate(0, -2.2, 0); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: crest, side: THREE.DoubleSide, roughness: 0.92 })); m.position.set(x, 7.0, WZ + 1.42); m.castShadow = true; sc.add(m);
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
  // the braziers: iron bowls of fire on stone feet at both sides of the oath path, lanterns at the gate
  const BR = [[-3.4, 2.2], [3.4, 2.2], [-5.6, -3.0], [5.6, -3.0]];
  const iron = new THREE.MeshStandardMaterial({ color: 0x1c1917, metalness: 0.75, roughness: 0.55 }), coal = new THREE.MeshStandardMaterial({ color: 0x120b08, emissive: 0xff5a14, emissiveIntensity: 1.6, roughness: 1 });
  const brazier = (x, z) => { const g = new THREE.Group(); const pts = []; for (let i = 0; i <= 10; i++) { const a = i / 10; pts.push(new THREE.Vector2(0.06 + 0.36 * Math.sin(a * 1.45), 0.92 + 0.26 * a * a)); } pts.push(new THREE.Vector2(0.38, 1.2));
    const bowl = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), iron); bowl.material.side = THREE.DoubleSide; g.add(bowl); const c = new THREE.Mesh(new THREE.SphereGeometry(0.33, 14, 8, 0, 7, 0, 1.1), coal); c.scale.y = 0.35; c.position.y = 1.06; g.add(c);
    for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5, leg = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.03, 1.08, 6), iron); leg.position.set(Math.cos(a) * 0.2, 0.5, Math.sin(a) * 0.2); leg.rotation.z = -Math.cos(a) * 0.3; leg.rotation.x = Math.sin(a) * 0.3; g.add(leg); }
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.016, 6, 20), iron); ring.rotation.x = Math.PI / 2; ring.position.y = 0.42; g.add(ring); const rim = new THREE.Mesh(new THREE.TorusGeometry(0.385, 0.022, 6, 24), iron); rim.rotation.x = Math.PI / 2; rim.position.y = 1.19; g.add(rim);
    g.position.set(x, 0, z); sh(g); c.castShadow = false; sc.add(g); };
  for (const [x, z] of BR) { brazier(x, z); fire(x, 1.55, z, z > 0 ? 24 : 16); }
  put(lantern, -2.25, 0, WZ + 1.5, 0.3, 1.6); put(lantern, 2.25, 0, WZ + 1.5, -0.3, 1.6); fire(-2.25, 0.8, WZ + 1.7, 5); fire(2.25, 0.8, WZ + 1.7, 5);
  { const l = put(lion, 0, 5.15, WZ + 1.42, 0, 3.2); l.traverse(m => { if (m.isMesh) m.castShadow = false; }); }

  // ---- the oath stone: a low round dais in front, its ring of runes wakes when a hero steps on it
  const OATH = new THREE.Vector3(0, 0, 4.4);
  { const g = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.62, 0.14, 48), new THREE.MeshStandardMaterial({ map: tex('gcob_d', 2, 1), normalMap: tex('gcob_n', 2), roughnessMap: tex('gcob_arm', 2), color: 0x8d8a84 })); g.position.copy(OATH).setY(0.07); g.receiveShadow = g.castShadow = true; sc.add(g); }
  const rune = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const x = c.getContext('2d'); x.translate(256, 256); x.strokeStyle = '#fff'; x.lineWidth = 5; x.beginPath(); x.arc(0, 0, 236, 0, 7); x.stroke(); x.lineWidth = 2; x.beginPath(); x.arc(0, 0, 200, 0, 7); x.stroke();
    for (let i = 0; i < 24; i++) { x.save(); x.rotate(i * Math.PI / 12); x.translate(0, -218); x.lineWidth = 3; x.beginPath(); const k = i % 4; x.moveTo(-7, 9); x.lineTo(k ? 0 : -7, -9); x.lineTo(7, k === 2 ? -9 : 9); if (k === 3) { x.moveTo(-7, 0); x.lineTo(7, 0); } x.stroke(); x.restore(); }
    x.lineWidth = 2; x.beginPath(); x.arc(0, 0, 150, 0, 7); x.stroke(); for (let i = 0; i < 16; i++) { x.save(); x.rotate(i * Math.PI / 8); x.beginPath(); x.moveTo(0, -150); x.lineTo(0, i % 2 ? -168 : -198); x.stroke(); x.restore(); }
    x.fillStyle = '#fff'; for (let i = 0; i < 4; i++) { x.save(); x.rotate(i * Math.PI / 2); x.beginPath(); x.moveTo(0, -142); x.lineTo(15, -26); x.lineTo(0, -8); x.lineTo(-15, -26); x.closePath(); x.globalAlpha = 0.85; x.fill(); x.rotate(Math.PI / 4); x.beginPath(); x.moveTo(0, -84); x.lineTo(8, -22); x.lineTo(-8, -22); x.closePath(); x.globalAlpha = 0.5; x.fill(); x.restore(); }
    x.globalAlpha = 1; x.lineWidth = 3; x.beginPath(); x.arc(0, 0, 22, 0, 7); x.stroke();
    const t = new THREE.CanvasTexture(c); const m = new THREE.Mesh(new THREE.CircleGeometry(1.46, 48), new THREE.MeshBasicMaterial({ map: t, transparent: true, opacity: 0, color: 0xffc27a, blending: THREE.AdditiveBlending, depthWrite: false })); m.rotation.x = -Math.PI / 2; m.position.copy(OATH).setY(0.146); sc.add(m);
    const l = new THREE.PointLight(0xffb86a, 0, 7, 1.8); l.position.copy(OATH).setY(0.5); sc.add(l); return { m, l, a: 0, to: 0 }; })();

  // ---- flames (crossed sprites of a drawn fire, flickering) and embers
  const flameMat = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, side: THREE.DoubleSide, uniforms: { t: { value: 0 }, s: { value: Math.random() * 9 } },
    vertexShader: 'varying vec2 u; void main(){ u = uv; vec4 mv = modelViewMatrix * vec4(0.,0.,0.,1.); mv.xy += position.xy * vec2(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz)); gl_Position = projectionMatrix * mv; }',
    fragmentShader: `varying vec2 u; uniform float t, s; float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
      float fbm(vec2 p){ float a = .5, r = 0.; for (int i = 0; i < 4; i++){ r += a*n(p); p *= 2.03; a *= .5; } return r; }
      void main(){ vec2 p = u; float y = p.y; float w = fbm(vec2(p.x*3. + s, y*2.6 - t*2.3)); float x = (p.x - .5) * 2. + (w - .5) * .7 * y; float body = 1. - smoothstep(0., 1., abs(x) / (0.62 * (1. - y*0.82) + 0.03)); float f = body * (1. - y) * (0.55 + 1.1 * fbm(vec2(p.x*4. - s, y*3.4 - t*3.4)));
        f = smoothstep(0.12, 0.95, f * 1.7) * smoothstep(0., 0.07, y); vec3 c = mix(vec3(0.95, 0.22, 0.03), vec3(1., 0.62, 0.16), smoothstep(0.15, 0.6, f)); c = mix(c, vec3(1., 0.95, 0.72), smoothstep(0.62, 1., f)); gl_FragColor = vec4(c * f * 1.5, f); }` });
  const flames = []; for (const [x, z] of BR) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), flameMat()); m.geometry.translate(0, 0.5, 0); m.scale.set(0.95, 1.25, 1); m.position.set(x, 1.08, z); sc.add(m); flames.push(m); }
  const EM = Math.round(160 * Q.parts), ep = new Float32Array(EM * 3), ev = [];
  for (let i = 0; i < EM; i++) ev.push({ b: BR[i % BR.length], t: Math.random() * 4, sp: 0.5 + Math.random() * 0.8, dx: Math.random() * 6.3 });
  const embers = new THREE.Points(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(ep, 3)), new THREE.PointsMaterial({ color: 0xffa24a, size: 0.05, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false })); embers.frustumCulled = false; sc.add(embers);
  // low mist drifting over the yard
  const mistTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); const g = x.createRadialGradient(64, 64, 4, 64, 64, 62); g.addColorStop(0, 'rgba(190,205,235,.2)'); g.addColorStop(1, 'rgba(190,205,235,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const mists = []; for (let i = 0; i < Math.round(22 * Q.parts); i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: mistTex, transparent: true, depthWrite: false, opacity: 0.5 })); s.scale.set(9 + Math.random() * 7, 2.2 + Math.random() * 1.5, 1); s.position.set((Math.random() * 2 - 1) * 18, 0.5 + Math.random() * 0.7, -7 + Math.random() * 12); sc.add(s); mists.push({ s, v: 0.08 + Math.random() * 0.14 }); }

  // ---- camera: a slow breathing drift; closes in on the chosen hero
  const view = { p: new THREE.Vector3(0, 1.9, 13.6), t: new THREE.Vector3(0, 2.35, 0), p2: new THREE.Vector3(0, 1.9, 13.6), t2: new THREE.Vector3(0, 2.35, 0) };
  const api = { scene: sc, camera: cam, renderer: R, view, OATH, heroes: {}, time: 0 };
  let last = 0, raf = 0, dead = false;
  const step = dt => { api.time += dt; const t = api.time;
    for (const f of fires) f.l.intensity = f.pw * (0.82 + 0.12 * Math.sin(t * 9.1 + f.ph) + 0.08 * Math.sin(t * 23.7 + f.ph * 2));
    for (const f of flames) f.material.uniforms.t.value = t;
    for (const b of banners) { const a = b.m.geometry.attributes.position, o = b.base; for (let i = 0; i < a.count; i++) { const y = -o[i * 3 + 1] / 4.4; a.array[i * 3 + 2] = (Math.sin(t * 1.3 + b.ph + y * 5.0 + o[i * 3] * 1.4) * 0.09 + Math.sin(t * 2.1 + y * 9.0) * 0.03) * y; } a.needsUpdate = true; b.m.geometry.computeVertexNormals(); }
    for (let i = 0; i < EM; i++) { const e = ev[i]; e.t += dt * e.sp; if (e.t > 4) e.t = 0; ep[i * 3] = e.b[0] + Math.sin(e.dx + e.t * 1.7) * 0.25 * e.t; ep[i * 3 + 1] = 1.25 + e.t * 0.9; ep[i * 3 + 2] = e.b[1] + Math.cos(e.dx * 1.3 + e.t) * 0.2 * e.t; } embers.geometry.attributes.position.needsUpdate = true;
    for (const m of mists) { m.s.position.x += m.v * dt; if (m.s.position.x > 22) m.s.position.x = -22; }
    rune.a += (rune.to - rune.a) * Math.min(1, dt * 2.2); rune.m.material.opacity = rune.a * (0.55 + 0.12 * Math.sin(t * 2.2)); rune.l.intensity = rune.a * 5; key.intensity = rune.a * 260 + (api.chosen ? 60 : 0); rune.m.rotation.z = t * 0.05;
    const k = 1 - Math.exp(-dt * 1.6); view.p.lerp(view.p2, k); view.t.lerp(view.t2, k);
    cam.position.set(view.p.x + Math.sin(t * 0.21) * 0.18, view.p.y + Math.sin(t * 0.33) * 0.05, view.p.z); cam.lookAt(view.t);
    if (api.onStep) api.onStep(dt); };
  api.rune = rune; api.step = step; api.render = () => R.render(sc, cam);
  api.resize = () => { R.setSize(W(), H()); cam.aspect = W() / H(); cam.fov = cam.aspect > 1.9 ? 27 : 32; cam.updateProjectionMatrix(); }; api.resize(); addEventListener('resize', api.resize);
  let paused = false; api.pause = () => { paused = true; }; api.resume = () => { if (paused) { paused = false; last = 0; } };
  const loop = ms => { if (dead) return; raf = requestAnimationFrame(loop); if (paused) return; const dt = Math.min(0.05, (ms - last) / 1000 || 0.016); last = ms; step(dt); api.render(); };
  api.start = () => { raf = requestAnimationFrame(loop); }; api.dispose = () => { dead = true; cancelAnimationFrame(raf); removeEventListener('resize', api.resize); R.dispose(); R.domElement.remove(); };
  api.glb = glb; api.sh = sh;

  // ================= heroes =================
  // Each waits at its own place. Chosen: it turns, walks out to the oath stone (the walk runs at the speed its feet really cover, so nothing
  // slides), settles, shows a motion of its class and stands ready. Another choice sends it back the same way. Every change of motion is blended.
  const HOME = { knight: [-2.4, 1.0, 0.2], archer: [2.7, 0.4, -0.25], mage: [-5.0, -1.6, 0.4], druid: [5.4, -2.2, -0.45] };
  const UP = new THREE.Vector3(0, 1, 0), heroes = api.heroes, yawTo = (fx, fz, tx, tz) => Math.atan2(tx - fx, tz - fz), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const ease = (a, b, k) => a + wrap(b - a) * k;
  const addHero = api.addHero = async (cls, id, o = HEROES[id] || {}) => {
    const G = await glb('m/' + id), root = G.scene, g = new THREE.Group(); g.add(root); sh(root); root.traverse(m => { if (m.isSkinnedMesh) m.frustumCulled = false; if (m.isMesh && m.material) { m.material.envMapIntensity = 0.6; } });
    const mx = new THREE.AnimationMixer(root), act = {}; for (const c of G.animations) { act[c.name] = mx.clipAction(c); }
    // height: pose the idle, measure the skinned body, scale to the wanted stature
    act.idle.play(); mx.update(0.01); root.updateMatrixWorld(true); const bb = new THREE.Box3(); root.traverse(m => { if (m.isSkinnedMesh) { m.computeBoundingBox(); bb.union(m.boundingBox.clone().applyMatrix4(m.matrixWorld)); } });
    const k = (o.h || 1.74) / (bb.max.y - bb.min.y); root.scale.setScalar(k); root.position.y = -bb.min.y * k;
    // walking speed from the feet: how far a planted foot travels back in one cycle of the clip
    const foot = root.getObjectByName('foot_l') || root.getObjectByName('ball_l'), W = act.walk.getClip(); let speed = 1.3;
    if (foot) { act.idle.stop(); act.walk.play(); let mn = 1e9, mxz = -1e9; const v = new THREE.Vector3(); for (let i = 0; i < 24; i++) { mx.setTime(W.duration * i / 24); root.updateMatrixWorld(true); foot.getWorldPosition(v); mn = Math.min(mn, v.z); mxz = Math.max(mxz, v.z); } speed = 2 * (mxz - mn) / W.duration; act.walk.stop(); mx.setTime(0); act.idle.play(); }
    const hm = HOME[cls], H = { cls, id, g, root, mx, act, speed, cur: 'idle', state: 'home', yaw: hm[2], home: new THREE.Vector3(hm[0], 0, hm[1]), homeYaw: hm[2], v: 0, sig: o.sig || ['atk'], wait: 0, head: root.getObjectByName('Head'), neck: root.getObjectByName('neck_01'), look: 0 };
    // gear in the hands: a 4x4 from the rig's mount table, or a grip (position, rotation) in the hand bone's space
    for (const w of o.gear || []) { const b = root.getObjectByName(w.bone); if (!b) continue; const wg = (await glb('w/' + w.file)).scene; sh(wg); const h = new THREE.Group(); h.add(wg);
      // carried upright: the weapon keeps its own bearing in the hero's frame and only follows the fist; the fingers of that hand close on it
      if (w.up) { root.add(h); const sd = w.bone.slice(-1), fing = []; for (const f of ['index', 'middle', 'ring', 'pinky']) for (const n of ['01', '02', '03']) { const fb = root.getObjectByName(`${f}_${n}_${sd}`); if (fb) fing.push(fb); } const th = ['01', '02', '03'].map(n => root.getObjectByName(`thumb_${n}_${sd}`)).filter(Boolean);
        (H.up = H.up || []).push({ h, b, w, fing, th }); continue; }
      if (w.m) { h.matrixAutoUpdate = false; h.matrix.fromArray(w.m); } else { h.position.set(...w.p); h.rotation.set(...w.r); if (w.s) h.scale.setScalar(w.s); } b.add(h); (H.gear = H.gear || {})[w.file] = h; }
    act.idle.time = Math.random() * 2; g.position.copy(H.home); g.rotation.y = H.yaw; sc.add(g); heroes[id] = H; return H; };
  const fade = (H, name, d = 0.3, once) => { if (H.cur === name && !once) return; const a = H.act[name], b = H.act[H.cur]; if (!a) return; a.reset(); a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity); a.clampWhenFinished = !!once; a.setEffectiveTimeScale(1).setEffectiveWeight(1); a.play(); if (b && b !== a) b.crossFadeTo(a, d, false); H.cur = name; };
  api.chosen = null;
  const WIDE = () => { view.p2.set(0, 1.9, 13.6); view.t2.set(0, 2.35, 0); };
  api.choose = H => { if (typeof H === 'string') H = heroes[H]; if (api.chosen === H) return; const old = api.chosen; if (old) { old.state = 'back'; old.sigQ = null; } api.chosen = H || null; rune.to = 0;
    if (H) { H.state = 'out'; view.p2.set(0.5, 1.5, 9.6); view.t2.set(0, 1.12, OATH.z); } else WIDE(); };
  // show the hero of a class and sex: true when there is a model for it (it then walks out); the other sex at that place steps back and leaves
  const loading = {};
  api.has = (cls, sex) => !!HEROES[cls + '_' + sex];
  api.show = async (cls, sex) => { const id = cls + '_' + sex; api.want = id; if (!HEROES[id]) { api.choose(null); return false; }
    const H = heroes[id] || await (loading[id] = loading[id] || addHero(cls, id).then(h => { h.g.visible = false; return h; })); if (api.want !== id) return true;
    for (const k in heroes) { const o = heroes[k]; if (o !== H && o.cls === cls && o.g.visible) { if (o.state === 'home') o.g.visible = false; else o.leave = true; } }
    H.leave = false; H.g.visible = true; api.choose(H); return true; };
  const camYaw = H => yawTo(H.g.position.x, H.g.position.z, cam.position.x, cam.position.z);
  const walkTo = (H, dst, dt) => { const p = H.g.position, dx = dst.x - p.x, dz = dst.z - p.z, d = Math.hypot(dx, dz), want = yawTo(p.x, p.z, dst.x, dst.z);
    const turned = Math.abs(wrap(want - H.yaw)) < 0.5; H.yaw = ease(H.yaw, want, Math.min(1, dt * 5.5));
    const vmax = H.speed * Math.min(1, d / 0.55 + 0.25), tv = turned ? vmax : 0; H.v += (tv - H.v) * Math.min(1, dt * 4.5);
    if (H.v > 0.08) { fade(H, 'walk', 0.28); H.act.walk.setEffectiveTimeScale(Math.max(0.35, H.v / H.speed)); }
    const st = Math.min(d, H.v * dt); if (d > 1e-4) { p.x += dx / d * st; p.z += dz / d * st; } return d < 0.04; };
  const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _e = new THREE.Euler();
  const carry = H => { for (const u of H.up || []) { const w = u.w, c = w.curl == null ? 1.0 : w.curl, ax = w.cax || [0, 0, 1];
      for (const f of u.fing) f.quaternion.multiply(_q.setFromAxisAngle(_v.set(...ax), c)); for (const f of u.th) f.quaternion.multiply(_q.setFromAxisAngle(_v.set(...(w.tax || ax)), c * 0.45));
      H.root.updateMatrixWorld(true); u.b.getWorldPosition(_v); H.root.worldToLocal(_v); const k = 1 / H.root.scale.x; u.h.position.set(_v.x + w.p[0] * k, _v.y + w.p[1] * k, _v.z + w.p[2] * k); u.h.rotation.set(...w.r); } };
  api.onStep = dt => { for (const k in heroes) { const H = heroes[k]; if (!H.g.visible) continue; H.mx.update(dt); carry(H);
      if (H.state === 'out') { if (walkTo(H, OATH, dt)) { H.state = 'settle'; H.v = 0; H.wait = 0.55; fade(H, 'idle', 0.35); rune.to = 1; } }
      else if (H.state === 'settle') { H.yaw = ease(H.yaw, camYaw(H), Math.min(1, dt * 4)); H.wait -= dt; if (H.wait <= 0 && Math.abs(wrap(camYaw(H) - H.yaw)) < 0.12) { H.state = 'show'; H.sigQ = H.sig.slice(); H.wait = 0; } }
      else if (H.state === 'show') { H.yaw = ease(H.yaw, camYaw(H), Math.min(1, dt * 3)); const a = H.act[H.cur];
        if (H.cur === 'idle' || (a && a.loop === THREE.LoopOnce && a.time >= a.getClip().duration - 0.32)) { if (H.sigQ && H.sigQ.length) fade(H, H.sigQ.shift(), 0.28, true); else if (H.cur !== 'idle') { fade(H, 'idle', 0.4); H.state = 'ready'; } else H.state = 'ready'; } }
      else if (H.state === 'ready') { H.yaw = ease(H.yaw, camYaw(H), Math.min(1, dt * 2)); }
      else if (H.state === 'back') { if (H.cur !== 'walk' && H.cur !== 'idle') fade(H, 'idle', 0.25); if (walkTo(H, H.home, dt)) { H.state = 'turn'; H.v = 0; fade(H, 'idle', 0.35); } }
      else if (H.state === 'turn') { H.yaw = ease(H.yaw, H.homeYaw, Math.min(1, dt * 4)); if (Math.abs(wrap(H.homeYaw - H.yaw)) < 0.03) { H.state = 'home'; if (H.leave) { H.leave = false; H.g.visible = false; } } }
      H.g.rotation.y = H.yaw; } };
  if (opt.residents !== false) await Promise.all((opt.residents || ['knight_f', 'archer_m', 'mage_f']).map(id => addHero(id.split('_')[0], id)));
  return api;
}
