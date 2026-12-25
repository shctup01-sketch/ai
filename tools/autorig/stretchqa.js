// Visible-stretch check for a rigged model, run before any sheet is rendered.
//   node tools/autorig/stretchqa.js tools/autorig/models/<id>.glb [--n 16] [--ratio 1.5] [--fail 0.6] [--png out.png] [--clip idle]
// Every clip is sampled at --n frames. Per frame, each triangle gets its worst edge ratio (posed / bind length). The model is then
// drawn from the 8 game directions (camera 30 deg down) with a triangle-id colour per face, so only what the camera can actually
// see counts: inner layers (the body under a coat) that tear invisibly are ignored. Reported per clip:
//   body% = largest share of the visible pixels, over frames and views, covered by stretched (past --ratio) or crushed (under 1/ratio)
//           triangles owned by rigid bones (limbs, spine, head, tail, legs); cloth% = the same for sway chains + pelvis (skirts, aprons)
//   worst = the worst edge ratio among triangles covering >= 12 visible pixels, and the bones that own the bad pixels
// A clip FAILs when body% > --fail (death: only stretch counts, a falling body may crush). Exit code 1 on any failure.
// --png: the worst frame of the worst clip from its worst view, stretched faces red, crushed blue.
const path = require('path'), fs = require('fs');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
const a = process.argv.slice(2), glb = path.resolve(a.find(x => x.endsWith('.glb')) || ''), opt = k => { const i = a.indexOf('--' + k); return i >= 0 ? a[i + 1] : null; };
const N = +(opt('n') || 16), RATIO = +(opt('ratio') || 1.5), FAIL = +(opt('fail') || 0.6), PNG = opt('png');
if (!fs.existsSync(glb)) { console.error('usage: stretchqa.js <model.glb> [--n 16] [--ratio 1.5] [--fail 0.6] [--png out.png]'); process.exit(2); }
const CS = path.join(__dirname, '../charsprite'), W = 256;
const page = `<!doctype html><meta charset=utf-8><body style="margin:0;background:#223">
<script src="/cs/three/build/three.min.js"></script><script src="/cs/three/examples/js/loaders/GLTFLoader.js"></script><script>
window.run = async (N, RATIO, W, PNG, ONLY) => {
  const G = await new Promise((ok, no) => new THREE.GLTFLoader().load('/model.glb', ok, undefined, no)), root = G.scene; root.updateMatrixWorld(true);
  const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); R.setSize(W, W); R.setPixelRatio(1); document.body.appendChild(R.domElement);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0); scene.add(root);
  const meshes = []; root.traverse(o => { if (o.isMesh) o.visible = false; if (o.isSkinnedMesh) meshes.push(o); });
  const v = new THREE.Vector3(), GW = ['getX', 'getY', 'getZ', 'getW'];
  // per skinned mesh: an id-coloured non-indexed twin on the same skeleton; bind edge lengths; triangle owner bone
  let T0 = 1; const M = meshes.map(m => { const g = m.geometry, P = g.attributes.position, I = g.index ? g.index.array : [...Array(P.count).keys()], nt = I.length / 3;
    const ng = g.index ? g.toNonIndexed() : g.clone(), col = new Float32Array(nt * 9);
    for (let t = 0; t < nt; t++) { const id = T0 + t; for (let k = 0; k < 3; k++) { col[9 * t + 3 * k] = (id & 255) / 255; col[9 * t + 3 * k + 1] = ((id >> 8) & 255) / 255; col[9 * t + 3 * k + 2] = ((id >> 16) & 255) / 255; } }
    for (const k of Object.keys(ng.attributes)) if (!/^(position|skinIndex|skinWeight)$/.test(k)) ng.deleteAttribute(k); ng.setAttribute('color', new THREE.BufferAttribute(col, 3));
    const tw = new THREE.SkinnedMesh(ng, new THREE.MeshBasicMaterial({ vertexColors: true, skinning: true, side: THREE.DoubleSide })); tw.frustumCulled = false;
    m.parent.add(tw); tw.position.copy(m.position); tw.quaternion.copy(m.quaternion); tw.scale.copy(m.scale); tw.bind(m.skeleton, m.bindMatrix);
    const sw = g.attributes.skinWeight, si = g.attributes.skinIndex, own = new Int16Array(nt);
    for (let t = 0; t < nt; t++) { const i = I[3 * t]; let b = 0, w = -1; for (let c = 0; c < 4; c++) { const ww = sw[GW[c]](i); if (ww > w) { w = ww; b = si[GW[c]](i); } } own[t] = b; }
    const pos = new Float32Array(P.count * 3), L0 = new Float32Array(nt * 3);
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); pos[3 * i] = v.x; pos[3 * i + 1] = v.y; pos[3 * i + 2] = v.z; }
    const len = (i, j) => Math.hypot(pos[3 * i] - pos[3 * j], pos[3 * i + 1] - pos[3 * j + 1], pos[3 * i + 2] - pos[3 * j + 2]);
    for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) L0[3 * t + k] = len(I[3 * t + k], I[3 * t + (k + 1) % 3]);
    const q = { m, tw, P, I, nt, base: T0, own, pos, L0, len, rat: new Float32Array(nt) }; T0 += nt; return q; });
  let H = 0; for (const q of M) for (let i = 1; i < q.pos.length; i += 3) H = Math.max(H, q.pos[i]);
  const minL = 0.004 * H, byId = id => { for (const q of M) if (id >= q.base && id < q.base + q.nt) return [q, id - q.base]; return null; };
  const ratios = () => { for (const q of M) { q.m.skeleton.update(); for (let i = 0; i < q.P.count; i++) { q.m.boneTransform(i, v); v.applyMatrix4(q.m.matrixWorld); q.pos[3 * i] = v.x; q.pos[3 * i + 1] = v.y; q.pos[3 * i + 2] = v.z; }
      for (let t = 0; t < q.nt; t++) { let hi = 1, lo = 1; for (let k = 0; k < 3; k++) { const L = q.L0[3 * t + k]; if (L < minL) continue; const r = q.len(q.I[3 * t + k], q.I[3 * t + (k + 1) % 3]) / L; if (r > hi) hi = r; if (r < lo) lo = r; } q.rat[t] = hi >= 1 / lo ? hi : lo; } } };
  const cam = new THREE.OrthographicCamera(-H * 0.75, H * 0.75, H * 0.75, -H * 0.75, -20, 20), buf = new Uint8Array(W * W * 4), gl = R.getContext();
  const view = d => { const a = d * Math.PI / 4, el = Math.PI / 6; cam.position.set(Math.sin(a) * Math.cos(el) * 5, H * 0.5 + Math.sin(el) * 5, Math.cos(a) * Math.cos(el) * 5); cam.lookAt(0, H * 0.5, 0); cam.updateMatrixWorld(); R.render(scene, cam); gl.readPixels(0, 0, W, W, gl.RGBA, gl.UNSIGNED_BYTE, buf); };
  // cloth (sway chains: skirts, sleeves, coat tails, hair) and the pelvis (skirt/apron skin) may stretch like cloth does: reported, not failed
  const RIGID = n => !/^sway_|pelvis|root/i.test(n);
  const mixer = new THREE.AnimationMixer(root), out = []; let worst = null;
  for (const C of G.animations) { if (ONLY && C.name !== ONLY) continue; mixer.stopAllAction(); mixer.clipAction(C).play(); const death = /death|die/i.test(C.name);
    const r = { clip: C.name, vis: 0, cloth: 0, worst: 1, frame: 0, view: 0, bones: {} };
    for (let f = 0; f < N; f++) { mixer.setTime(Math.min(C.duration - 1e-3, C.duration * f / N)); root.updateMatrixWorld(true); ratios();
      for (let d = 0; d < 8; d++) { view(d); const cnt = new Map(); let tot = 0, bad = 0, cloth = 0;
        for (let p = 0; p < W * W; p++) { const id = buf[4 * p] | buf[4 * p + 1] << 8 | buf[4 * p + 2] << 16; if (!id) continue; tot++; cnt.set(id, (cnt.get(id) || 0) + 1); }
        for (const [id, n] of cnt) { const h = byId(id); if (!h) continue; const k = h[0].rat[h[1]], st = k > RATIO, cr = !death && k < 1 / RATIO;
          if (st || cr) { const bn = h[0].m.skeleton.bones[h[0].own[h[1]]].name; if (RIGID(bn)) bad += n; else cloth += n; r.bones[bn] = (r.bones[bn] || 0) + n; }
          if (n >= 12 && (k > 1 || !death)) { const e = k >= 1 ? k : 1 / k; if (e > r.worst) r.worst = e; } }
        const s = tot ? 100 * bad / tot : 0, sc = tot ? 100 * cloth / tot : 0; if (sc > r.cloth) r.cloth = sc; if (s > r.vis) { r.vis = s; r.frame = f; r.view = d; }
        if (!worst || s > worst.s) worst = { s, C, f, d }; } }
    r.bones = Object.entries(r.bones).sort((x, y) => y[1] - x[1]).slice(0, 3).map(x => x[0]).join(','); out.push(r); }
  let png = null;
  if (PNG && worst) { mixer.stopAllAction(); mixer.clipAction(worst.C).play(); mixer.setTime(Math.min(worst.C.duration - 1e-3, worst.C.duration * worst.f / N)); root.updateMatrixWorld(true); ratios();
    for (const q of M) { const c = q.tw.geometry.attributes.color; for (let t = 0; t < q.nt; t++) { const k = q.rat[t], col = k > RATIO ? [1, 0.15, 0.1] : k < 1 / RATIO ? [0.2, 0.4, 1] : [0.62, 0.6, 0.55]; for (let j = 0; j < 3; j++) c.setXYZ(3 * t + j, col[0], col[1], col[2]); } c.needsUpdate = true; }
    R.setSize(512, 512); view(worst.d); png = R.domElement.toDataURL('image/png'); }
  return { H, tris: T0 - 1, out, png, worst: worst && { clip: worst.C.name, f: worst.f, d: worst.d } };
};</script>`;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
  await p.route('http://qa.local/**', r => { const u = decodeURIComponent(new URL(r.request().url()).pathname);
    if (u === '/') return r.fulfill({ body: page, contentType: 'text/html' }); if (u === '/model.glb') return r.fulfill({ path: glb });
    if (u.startsWith('/cs/')) return r.fulfill({ path: path.join(CS, u.slice(4)) }); return r.fulfill({ status: 404 }); });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://qa.local/'); const R = await p.evaluate(([n, ra, w, png, only]) => window.run(n, ra, w, png, only), [N, RATIO, W, !!PNG, opt('clip')]);
  if (PNG && R.png) fs.writeFileSync(PNG, Buffer.from(R.png.split(',')[1], 'base64'));
  let bad = 0; console.log(path.basename(glb), 'height', R.H.toFixed(2), 'm, tris', R.tris);
  for (const r of R.out) { const fail = r.vis > FAIL; if (fail) bad++;
    console.log((fail ? 'FAIL ' : 'ok   ') + r.clip.padEnd(10), 'body ' + r.vis.toFixed(2) + '%', 'cloth ' + r.cloth.toFixed(1) + '%', 'worst x' + r.worst.toFixed(2), 'f' + r.frame + ' v' + r.view, r.bones); }
  if (PNG) console.log('png:', R.worst && R.worst.clip, 'frame', R.worst && R.worst.f, 'view', R.worst && R.worst.d);
  if (errs.length) console.log('page errors:', errs.slice(0, 3));
  await b.close(); process.exit(bad || errs.length ? 1 : 0);
})();
