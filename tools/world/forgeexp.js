// Realistic prop pass, step 1: export forge props as GLB for Blender (forgereal.py renders them path traced).
//   GLTFEXP=<GLTFExporter.js> node forgeexp.js <outdir> '<regex>'
// Each prop is built exactly as run.js builds it (same seed), baked into the "engine frame" the town pass uses
// (rotated by -yaw: screen x = x, z toward the viewer, y up, game metres) and written as <outdir>/<name>.glb with
// <name>.json = { frame: [x0, y0, x1, y1] } in metres of the sprite (same box run.js shoots, so the anchor is unchanged).
// Materials keep their maps; the painted bump map rides in the occlusion slot (realrender.py reads it there).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const Q = 'pxm=8&fw=2&fh=2&yaw=0.7854&ws=1.4&shake=1&cob=1&lush=1&fine=1&nat=1&rag=1&grd=1&rw=1&ki=2.0&hi=0.7&exp=1.0&forge=1';
const EXPO = process.env.GLTFEXP;
const ADD = `
const FTK = new Map(); for (const k in T) if (T[k] && T[k].isMaterial) FTK.set(T[k], k);
window.FORGE.exp = async function (name) { const E = CAT.get(name); if (!E) return { err: 'no such prop' };
  while (G.children.length) G.remove(G.children[0]); AO.length = 0; FP.length = 0; seed = hashS(name); FUNDO.length = 0; const o = E.fn(E.i) || {}; scene.updateMatrixWorld(true);
  const meshes = []; G.traverse(m => { if (m.isMesh && m.visible) meshes.push(m); }); if (!meshes.length) return { err: 'empty' };
  const v = new THREE.Vector3(); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const m of meshes) { if (m.userData.noBox) continue; m.geometry.computeBoundingBox(); const g = m.geometry.boundingBox;
    for (const x of [g.min.x, g.max.x]) for (const y of [g.min.y, g.max.y]) for (const z of [g.min.z, g.max.z]) { v.set(x, y, z).applyMatrix4(m.matrixWorld); const [X, Z] = FEX(v.x, v.z), py = Z * FSP - v.y * FCP; x0 = Math.min(x0, X); x1 = Math.max(x1, X); y0 = Math.min(y0, py); y1 = Math.max(y1, py); } }
  const pad = 3 / FPX; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
  const rot = new THREE.Matrix4().makeRotationY(-FYAW), root = new THREE.Scene(), mats = new Map(), texOk = t => (t && t.image) ? t : null;
  const matOf = mt => { if (mats.has(mt)) return mats.get(mt); if (mt.colorWrite === false || mt.visible === false) { mats.set(mt, null); return null; }
    const im = mt.map && mt.map.image, kind = FTK.get(mt) || (mt.map === rockTex.map ? (mt === LAVAM ? 'lava' : 'rock') : '') || (im && im._kind) || (mt.name || '').replace(/[^A-Za-z0-9]/g, '') || (mt.map ? 'tex' : 'plain');
    const q = new THREE.MeshStandardMaterial({ color: mt.color || new THREE.Color(1, 1, 1), map: texOk(mt.map), roughness: mt.roughness == null ? 0.8 : mt.roughness, metalness: mt.metalness || 0, vertexColors: !!mt.vertexColors,
      emissive: mt.emissive || new THREE.Color(0), emissiveIntensity: mt.emissiveIntensity == null ? 1 : mt.emissiveIntensity, emissiveMap: texOk(mt.emissiveMap), alphaTest: mt.alphaTest || (mt.transparent && mt.map ? 0.5 : 0), side: mt.side, normalMap: texOk(mt.normalMap), transparent: !!mt.transparent, opacity: mt.opacity == null ? 1 : mt.opacity });
    if (mt.bumpMap && mt.bumpMap.image) q.aoMap = mt.bumpMap;
    q.name = kind + '__' + mats.size; mats.set(mt, q); return q; };
  let k = 0;
  for (const m of meshes) { const g0 = m.geometry; if (!g0.attributes.position) continue; const mm = Array.isArray(m.material) ? m.material.map(matOf) : matOf(m.material); if (!mm || (Array.isArray(mm) && mm.every(x => !x))) continue;
    const g = new THREE.BufferGeometry(); for (const a of ['position', 'normal', 'uv', 'color']) if (g0.attributes[a]) g.setAttribute(a, g0.attributes[a].clone()); if (g0.index) g.setIndex(g0.index.clone());
    for (const gr of g0.groups) g.addGroup(gr.start, gr.count, gr.materialIndex);
    g.applyMatrix4(m.matrixWorld); g.applyMatrix4(rot); if (!g.attributes.normal) g.computeVertexNormals(); if (g.attributes.uv && !g.attributes.uv2) g.setAttribute('uv2', g.attributes.uv);
    const fix = Array.isArray(mm) ? mm.map(x => x || new THREE.MeshBasicMaterial({ visible: false })) : mm; const q = new THREE.Mesh(g, fix); q.name = 'm' + (k++) + (m.userData.glowM ? '_glow' : ''); root.add(q); }
  const buf = await new Promise(ok => new THREE.GLTFExporter().parse(root, ok, { binary: true, maxTextureSize: 2048 }));
  root.traverse(q => { if (q.geometry) q.geometry.dispose(); }); for (const u of FUNDO) u(); FUNDO.length = 0;
  const u8 = new Uint8Array(buf); let s = ''; for (let j = 0; j < u8.length; j += 32768) s += String.fromCharCode.apply(null, u8.subarray(j, j + 32768));
  return { glb: btoa(s), frame: [x0, y0, x1, y1], glow: o.glow || null };
};`;
(async () => { const [out, filt] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=6000'] }); const p = await b.newPage();
  const root = path.join(__dirname, '..'); await p.route('http://map.local/**', r => { const f = path.join(root, new URL(r.request().url()).pathname); return fs.existsSync(f) ? r.fulfill({ path: f }) : r.fulfill({ status: 404, body: '' }); });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('http://map.local/world/forge.html?' + Q); await p.waitForFunction(() => window.DONE, null, { timeout: 600000 }); const st = await p.evaluate(() => window.DONE); if (st !== true) { console.log('fail', st, errs); process.exit(1); }
  await p.addScriptTag({ path: EXPO });
  const src = fs.readdirSync(__dirname).filter(f => /^forge\d.*\.js$/.test(f)).sort().map(f => fs.readFileSync(path.join(__dirname, f), 'utf8')).join('\n') + ADD;
  await p.evaluate(f => { window.FFILT = f || ''; }, filt || '');
  const fe = await p.evaluate(s => { try { window.FEV(s); return 'ok'; } catch (e) { return 'ERR ' + e.message + ' ' + (e.stack || '').slice(0, 600); } }, src); if (fe !== 'ok') { console.log(fe); process.exit(1); }
  await p.waitForFunction(() => !window.FWAIT || window.FWAIT(), null, { timeout: 600000 });
  let names = await p.evaluate(() => window.FORGE.names); if (filt) { const re = new RegExp(filt); names = names.filter(n => re.test(n)); }
  for (const [k, n] of names.entries()) { if (fs.existsSync(path.join(out, n + '.glb')) && !process.env.FORCE) continue;
    const r = await p.evaluate(n => window.FORGE.exp(n), n); if (r.err) { console.log('ERR', n, r.err); continue; }
    fs.writeFileSync(path.join(out, n + '.glb'), Buffer.from(r.glb, 'base64')); fs.writeFileSync(path.join(out, n + '.json'), JSON.stringify({ frame: r.frame, glow: r.glow }));
    if (k % 10 === 0) console.log(k, '/', names.length, n); }
  console.log('done', names.length, errs.slice(0, 5)); await b.close(); })();
