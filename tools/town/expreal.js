// Realistic re-render, step 1: export the town scene for Blender, cut into screen-space chunks, with the same job list exp.js makes.
//   node expreal.js <outdir> [tpx]
// <outdir>/jobs.json: meta (exp.js), ground quad, chunks [{id, rect, jobs:[...]}]; <outdir>/c<i>.glb: that chunk's meshes, engine frame
// (x right, y up, z toward the viewer), one node per mesh named "o<id>"; materials named "<painter>__<n>" with the painted bump map in the
// occlusion slot. realrender.py renders every job of a chunk into <outdir>/png/<name>.png; pack.py REAL=1 packs them as usual.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const T = __dirname, OUT = path.resolve(process.argv[2] || 'realout'), TPX = process.argv[3] || '2';
const EXPO = process.env.GLTFEXP || path.join(T, 'three/package/examples/js/exporters/GLTFExporter.js');
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=12000'] }); const p = await b.newPage();
  await p.route('http://map.local/**', r => r.fulfill({ path: path.join(T, new URL(r.request().url()).pathname) }));
  p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => { if (m.type() === 'error') console.log('C', m.text().slice(0, 300)); });
  // tag every THREE.Group with the vill2 function that built it (brazier, cart, well...): the realistic pass swaps some for sculpted models
  await p.addInitScript(() => { let T3; Object.defineProperty(window, 'THREE', { configurable: true, get: () => T3, set: v => { T3 = v; queueMicrotask(() => { const G0 = v.Group; if (!G0) return;
    class Group extends G0 { constructor() { super(); const st = (new Error().stack || '').split('\n').slice(2).map(l => (l.trim().split(' ')[1] || '').replace(/^.*\./, '')); this.userData.fn = st.find(f => f && f !== 'grp' && f !== 'new') || ''; } }
    try { v.Group = Group; } catch (e) {} }); } }); });
  let sink = null; await p.exposeFunction('wchunk', s => { fs.writeSync(sink, Buffer.from(s, 'base64')); });
  const q = fs.readFileSync(path.join(T, 'query.txt'), 'utf8').trim() + '&tpx=' + TPX; const t0 = Date.now();
  await p.goto('http://map.local/vill2.html?' + q); await p.waitForFunction(() => window.DONE, null, { timeout: 3600000 }); console.log('scene', (Date.now() - t0) / 1000 | 0, 's');
  await p.addScriptTag({ path: path.join(T, 'exp.js') }); await p.addScriptTag({ path: EXPO });
  const info = await p.evaluate(() => {
    const E = window.EXPCTX, { THREE, scene, BLD, gm, YAW } = E, J = window.EXPJ, M = J.meta, SP = Math.sin(M.PITCH), CP = Math.cos(M.PITCH);
    scene.updateMatrixWorld(true);
    const cY = Math.cos(YAW), sY = Math.sin(YAW), EX = (x, z) => [x * cY - z * sY, x * sY + z * cY];
    const wpx = (X, Z, y) => [(X - M.X0) * M.PPM, (M.TOP + Z * SP - y * CP) * M.PPM];
    const reg = [], idOf = new Map();   // id -> {m: mesh, open: bool}
    const add = (m, open) => { const k = open ? m.uuid + ':o' : m.uuid; if (!idOf.has(k)) { idOf.set(k, reg.length); reg.push({ m, open }); } return idOf.get(k); };
    // the open door: bake the leaves swung open, once per building
    const openOf = new Map();
    for (const j of J.jobs) if (j.open && !openOf.has(j.b.id)) { const B = BLD[+j.b.id.slice(1)]; const hs = []; for (const h of B.gD.children) { hs.push([h, h.rotation.y]); h.rotation.y += 1.35; } B.gD.updateMatrixWorld(true);
      const baked = j.meshes.map(m => { const g = m.geometry.clone(); g.applyMatrix4(m.matrixWorld); const o = new THREE.Mesh(g, m.material); o.updateMatrixWorld(true); return o; });
      for (const [h, r] of hs) h.rotation.y = r; B.gD.updateMatrixWorld(true); openOf.set(j.b.id, baked); }
    // a prop is the outermost tagged group that is still one object: never climb into a zone's or a district's whole group
    const nmC = new Map(), nMesh = g => { if (nmC.has(g)) return nmC.get(g); let n = 0; g.traverse(x => { if (x.isMesh) n++; }); nmC.set(g, n); return n; };
    const jobs = J.jobs.map(j => {
      const name = j.kind === 'tile' ? `t_${j.tx}_${j.ty}` : j.kind === 'b' ? `${j.b.id}_${j.layer}` : j.u.id;
      const ms = j.open ? openOf.get(j.b.id) : j.meshes;
      const o = { name, kind: j.kind === 'b' ? j.layer : j.kind === 'u' ? j.u.kind : 'tile', x: j.x, y: j.y, w: j.w, h: j.h, cam: ms.filter(m => m !== gm).map(m => add(m, !!j.open)), hold: (j.depth || []).map(m => add(m, false)) };
      if (j.kind === 'u') { const gs = new Set(); for (const m of ms) { let top = null; for (let a = m.parent; a && a !== scene; a = a.parent) { if (nMesh(a) > 400) break; if (a.isGroup && a.userData.fn) top = a; } if (top) gs.add(top); }
        const rot = new THREE.Matrix4().makeRotationY(-YAW), v3 = new THREE.Vector3(), q = new THREE.Quaternion(), sc3 = new THREE.Vector3();
        o.props = [...gs].map(g => { g.updateMatrixWorld(true); g.matrixWorld.decompose(v3, q, sc3); const e = new THREE.Euler().setFromQuaternion(q, 'YXZ'); const bb = new THREE.Box3().setFromObject(g); const c = bb.getCenter(new THREE.Vector3()), sz = bb.getSize(new THREE.Vector3());
          const lb = new THREE.Box3(); g.traverse(m => { if (m.isMesh) { m.geometry.computeBoundingBox(); const b2 = m.geometry.boundingBox.clone().applyMatrix4(new THREE.Matrix4().copy(g.matrixWorld).invert().multiply(m.matrixWorld)); lb.union(b2); } });
          const p0 = v3.clone().applyMatrix4(rot), c0 = c.clone().applyMatrix4(rot);
          return { fn: g.userData.fn, pos: p0.toArray().map(x => +x.toFixed(3)), ry: +(e.y - YAW).toFixed(4), scale: sc3.toArray().map(x => +x.toFixed(3)), size: sz.toArray().map(x => +x.toFixed(3)), center: c0.toArray().map(x => +x.toFixed(3)), local: [lb.min.toArray(), lb.max.toArray()].map(a => a.map(x => +x.toFixed(3))), ids: (() => { const r = []; g.traverse(m => { if (m.isMesh && idOf.has(m.uuid)) r.push(idOf.get(m.uuid)); }); return r; })() }; }); }
      if (j.kind === 'tile') o.ground = 1;
      if (j.kind === 'b') { const Bd = BLD[+j.b.id.slice(1)]; const sh = []; Bd.gS.traverse(m => { if (m.isMesh) sh.push(add(m, false)); }); o.shell = sh; }
      return o; });
    // every other visible mesh casts shadows / bounces light: register it too
    scene.traverse(o => { if (!o.isMesh || o === gm) return; for (let a = o; a; a = a.parent) if (!a.visible) return; const mt = Array.isArray(o.material) ? o.material[0] : o.material; if (!mt || mt.colorWrite === false || mt.visible === false) return; add(o, false); });
    const v = new THREE.Vector3(), rects = reg.map(({ m, open }) => { const g = m.geometry; g.computeBoundingBox(); const bb = g.boundingBox; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (const x of [bb.min.x, bb.max.x]) for (const y of [bb.min.y, bb.max.y]) for (const z of [bb.min.z, bb.max.z]) { v.set(x, y, z); if (!open) v.applyMatrix4(m.matrixWorld); const [X, Z] = EX(v.x, v.z), [px, py] = wpx(X, Z, v.y); x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py); }
      return [x0 | 0, y0 | 0, Math.ceil(x1), Math.ceil(y1)]; });
    window.__RDIAG = rects.map((r, i) => { const m = reg[i].m, mt = Array.isArray(m.material) ? m.material[0] : m.material, im = mt && mt.map && mt.map.image; return [r[2] - r[0], r[3] - r[1], (im && im._kind) || mt.name || mt.type, m.name || '', m.geometry.attributes.position.count, m.parent && m.parent.name || '']; });
    window.__REG = reg;
    // ground quad corners (engine frame, metres) and the ground canvas
    gm.updateMatrixWorld(true); const gp = gm.geometry.attributes.position, guv = gm.geometry.attributes.uv, gq = [];
    for (let i = 0; i < gp.count; i++) { v.fromBufferAttribute(gp, i).applyMatrix4(gm.matrixWorld); const [X, Z] = EX(v.x, v.z); gq.push([X, v.y, Z, guv.getX(i), guv.getY(i)]); }
    window.__GTEX = gm.material.map.image;
    return { meta: M, jobs, rects, ground: gq, n: reg.length, sun: E.sun.position.clone().sub(E.sun.target.position).normalize().toArray() };
  });
  // the ground canvas as it is (full resolution)
  const gpng = await p.evaluate(() => window.__GTEX.toDataURL('image/png')); fs.writeFileSync(path.join(OUT, 'ground.png'), Buffer.from(gpng.split(',')[1], 'base64'));
  { const d = await p.evaluate(() => window.__RDIAG); fs.writeFileSync(path.join(OUT, 'rdiag.json'), JSON.stringify(d)); const big = d.map((x, i) => [i, ...x]).filter(x => x[1] > 4000 || x[2] > 3000); console.log('big rects', big.length, JSON.stringify(big.slice(0, 15))); if (process.env.DIAG) process.exit(0); }
  console.log('meshes', info.n, 'jobs', info.jobs.length);
  // tile jobs list every flat ground mesh of the town: keep only those that touch the tile
  for (const j of info.jobs) if (j.kind === 'tile') j.cam = j.cam.filter(id => { const r = info.rects[id]; return r[2] >= j.x - 40 && r[0] <= j.x + j.w + 40 && r[3] >= j.y - 40 && r[1] <= j.y + j.h + 40; });
  // ---- chunks: jobs by centre; meshes = the jobs' own + anything that can throw a shadow in (sun from the left and above) ----
  const M = info.meta, CW = 2048, CH = 1536, ML = 700, MU = 400, MR = 160, MD = 160, MAXM = 8000, list = [];
  const mk = (bx, by, bw, bh, jobs) => { let x0 = bx, y0 = by, x1 = bx + bw, y1 = by + bh; for (const j of jobs) { x0 = Math.min(x0, j.x); y0 = Math.min(y0, j.y); x1 = Math.max(x1, j.x + j.w); y1 = Math.max(y1, j.y + j.h); }
    const ids = new Set(); for (const j of jobs) { j.cam.forEach(x => ids.add(x)); j.hold.forEach(x => ids.add(x)); (j.shell || []).forEach(x => ids.add(x)); }
    info.rects.forEach((r, id) => { if (r[2] - r[0] < 5000 && r[3] - r[1] < 4000 && r[2] >= x0 - ML && r[0] <= x1 + MR && r[3] >= y0 - MU && r[1] <= y1 + MD) ids.add(id); });
    if (ids.size > MAXM && jobs.length > 1 && bw > 200) { const hw = bw / 2, hh = bh / 2, q = [[], [], [], []]; for (const j of jobs) { const qx = (j.x + j.w / 2) >= bx + hw ? 1 : 0, qy = (j.y + j.h / 2) >= by + hh ? 1 : 0; q[qy * 2 + qx].push(j); }
      q.forEach((js, k) => { if (js.length) mk(bx + (k & 1) * hw, by + (k >> 1) * hh, hw, hh, js); }); return; }
    list.push({ cx: bx, cy: by, rect: [x0, y0, x1, y1], jobs, ids: [...ids].sort((a, b) => a - b) }); };
  const cells = new Map(); for (const j of info.jobs) { const cx = Math.floor((j.x + j.w / 2) / CW), cy = Math.floor((j.y + j.h / 2) / CH), k = cx + ',' + cy; if (!cells.has(k)) cells.set(k, { cx, cy, jobs: [] }); cells.get(k).jobs.push(j); }
  [...cells.values()].sort((a, b) => a.cy - b.cy || a.cx - b.cx).forEach(c => mk(c.cx * CW, c.cy * CH, CW, CH, c.jobs));
  list.forEach((c, i) => c.id = i);
  { const jf = path.join(OUT, 'jobs.json'); if (fs.existsSync(jf)) { const old = new Map(); for (const c of JSON.parse(fs.readFileSync(jf)).chunks) for (const j of c.jobs) old.set(j.name, [j.x, j.y, j.w, j.h].join()); let bad = 0; for (const j of info.jobs) if (old.get(j.name) !== [j.x, j.y, j.w, j.h].join()) bad++; console.log('vs previous jobs.json: mismatched rects', bad); if (process.env.MAXBAD && bad > +process.env.MAXBAD) { console.log('too many moved: unit ids shifted? stop before touching anything'); await b.close(); process.exit(3); } } }
  { const gi = await p.evaluate(() => window.EXPINFO()); fs.writeFileSync(path.join(OUT, 'meta.json'), JSON.stringify(gi.meta)); fs.writeFileSync(path.join(OUT, 'grid.png'), Buffer.from(gi.grid.split(',')[1], 'base64')); }
  fs.writeFileSync(path.join(OUT, 'jobs.json'), JSON.stringify({ meta: M, ground: info.ground, sun: info.sun, tpx: +TPX, chunks: list.map(({ id, cx, cy, rect, jobs, ids }) => ({ id, cx, cy, rect, jobs, n: ids.length })) }));
  console.log('chunks', list.length, list.map(c => c.ids.length).join(' '));
  // REDO_TAG=<userData key>: meshes under a group carrying that tag were remodelled; drop (once) the renders of the units that show them and of the
  // ground tiles they shade, so the next pass redoes just those
  for (const tag of (process.env.REDO_TAG || "").split(",").filter(Boolean)) { const pngd = path.join(OUT, 'png');
    const tids = new Set(await p.evaluate(tag => { const out = []; window.__REG.forEach((e, id) => { for (let o = e.m; o; o = o.parent) if (o.userData && o.userData[tag]) { out.push(id); break; } }); return out; }, tag));
    let nd = 0; const drop = n => { const mk = path.join(pngd, n + '.' + tag); if (fs.existsSync(mk)) return; try { fs.unlinkSync(path.join(pngd, n + '.png')); nd++; } catch (e) {} fs.writeFileSync(mk, ''); };
    for (const j of info.jobs) { if (j.kind !== 'tile') { if (j.cam.some(id => tids.has(id))) drop(j.name); continue; }
      for (const id of tids) { const r = info.rects[id]; if (r[2] >= j.x - 60 && r[0] <= j.x + j.w + 60 && r[3] >= j.y - 60 && r[1] <= j.y + j.h + 60) { drop(j.name); break; } } }
    console.log('redo tag', tag, 'meshes', tids.size, 'renders dropped', nd); }
  // units whose prop groups get a sculpted model (files in <out>/props, see realrender.py): drop their old renders once, so they are redone
  { const pd = path.join(OUT, 'props'), pngd = path.join(OUT, 'png'); if (fs.existsSync(pd)) { const fns = new Set(fs.readdirSync(pd).filter(f => f.endsWith('.glb')).map(f => f.slice(0, -4).replace(/_[a-z0-9]+$/, '')).concat(fs.readdirSync(pd).filter(f => f.endsWith('.glb')).map(f => f.slice(0, -4)))); let nd = 0; const cnt = {};
    for (const j of info.jobs) for (const pr of j.props || []) { cnt[pr.fn] = (cnt[pr.fn] || 0) + 1; if (fns.has(pr.fn) && pr.ids.length) { const mk = path.join(pngd, j.name + '.swap'); if (!fs.existsSync(mk)) { try { fs.unlinkSync(path.join(pngd, j.name + '.png')); nd++; } catch (e) {} fs.mkdirSync(pngd, { recursive: true }); fs.writeFileSync(mk, ''); } } }
    // the ground tiles under a swapped prop carry its shadow: redo them once too, so the shadow is the new model's
    const sw = new Set(); for (const j of info.jobs) for (const pr of j.props || []) if (fns.has(pr.fn) && /^(tent|well|stall|cart|haystack|noticeBoard|lampPost|anvil|woodpile)/.test(pr.fn)) for (const id of pr.ids) sw.add(id);   /* big props only: a barrel's shadow is the same blob either way */ let nt = 0;
    for (const j of info.jobs) { if (j.kind !== 'tile') continue; const mk = path.join(pngd, j.name + '.swapt'); if (fs.existsSync(mk)) continue;
      for (const id of sw) { const r = info.rects[id]; if (r && r[2] >= j.x - 200 && r[0] <= j.x + j.w + 200 && r[3] >= j.y - 200 && r[1] <= j.y + j.h + 200) { try { fs.unlinkSync(path.join(pngd, j.name + '.png')); nt++; } catch (e) {} fs.writeFileSync(mk, ''); break; } } }
    console.log('prop groups', JSON.stringify(cnt), 'redo', nd, 'tiles', nt); } }
  // ---- export each chunk ----
  const only = process.env.ONLY ? new Set(process.env.ONLY.split(',').map(Number)) : null;
  for (const c of list) { if (only && !only.has(c.id)) continue; const f = path.join(OUT, `c${c.id}.glb`); if ((fs.existsSync(f) || c.jobs.every(j => fs.existsSync(path.join(OUT, 'png', j.name + '.png')))) && !process.env.FORCE) continue;
    { const st = fs.statfsSync(OUT); if (st.bavail * st.bsize < 3.2e9) { console.log('disk low: stop exporting, render first'); break; } }
    sink = fs.openSync(f + '.part', 'w'); const t1 = Date.now();
    const r = await p.evaluate(async ids => {
      const { THREE, YAW } = window.EXPCTX, reg = window.__REG, rot = new THREE.Matrix4().makeRotationY(-YAW), root = new THREE.Scene(), mats = new Map(); let tris = 0;
      const kindOf = mt => { const im = mt.map && mt.map.image; return (im && im._kind) || (mt.name || '').replace(/[^A-Za-z0-9]/g, '') || (mt.map ? 'tex' : 'plain'); };
      const texOk = t => { if (!t || !t.image) return null; return t; };
      const matOf = mt => { if (mats.has(mt)) return mats.get(mt);
        const o = new THREE.MeshStandardMaterial({ color: mt.color, map: texOk(mt.map), roughness: mt.roughness == null ? 0.8 : mt.roughness, metalness: mt.metalness || 0, vertexColors: !!mt.vertexColors,
          emissive: mt.emissive || new THREE.Color(0), emissiveIntensity: mt.emissiveIntensity == null ? 1 : mt.emissiveIntensity, emissiveMap: texOk(mt.emissiveMap), alphaTest: mt.alphaTest || (mt.transparent && mt.map ? 0.5 : 0), side: mt.side, normalMap: texOk(mt.normalMap) });
        if (mt.bumpMap && mt.bumpMap.image) o.aoMap = mt.bumpMap;
        o.name = kindOf(mt) + '__' + mats.size; mats.set(mt, o); return o; };
      for (const id of ids) { const { m, open } = reg[id]; const g0 = m.geometry; if (!g0.attributes.position) continue; { const m0 = Array.isArray(m.material) ? m.material[0] : m.material; if (m0 && m0.visible === false) continue; }
        const g = new THREE.BufferGeometry(); for (const a of ['position', 'normal', 'uv', 'color']) if (g0.attributes[a]) g.setAttribute(a, g0.attributes[a].clone()); if (g0.index) g.setIndex(g0.index.clone());
        for (const gr of g0.groups) g.addGroup(gr.start, gr.count, gr.materialIndex);
        if (!open) g.applyMatrix4(m.matrixWorld); g.applyMatrix4(rot); if (!g.attributes.normal) g.computeVertexNormals();
        if (g.attributes.uv && !g.attributes.uv2) g.setAttribute('uv2', g.attributes.uv);
        const mm = Array.isArray(m.material) ? m.material.map(matOf) : matOf(m.material); const o = new THREE.Mesh(g, mm); o.name = 'o' + id; root.add(o);
        tris += (g.index ? g.index.count : g.attributes.position.count) / 3; }
      const buf = await new Promise(ok => new THREE.GLTFExporter().parse(root, ok, { binary: true, maxTextureSize: 4096 }));
      const u8 = new Uint8Array(buf); for (let i = 0; i < u8.length; i += 3 << 20) { let s = ''; const sl = u8.subarray(i, i + (3 << 20)); for (let j = 0; j < sl.length; j += 32768) s += String.fromCharCode.apply(null, sl.subarray(j, j + 32768)); await window.wchunk(btoa(s)); }
      root.traverse(o => { if (o.geometry) o.geometry.dispose(); }); return { tris, bytes: u8.length, mats: mats.size };
    }, c.ids);
    fs.closeSync(sink); fs.renameSync(f + '.part', f); console.log('chunk', c.id, 'jobs', c.jobs.length, 'meshes', c.ids.length, 'tris', r.tris | 0, 'MB', (r.bytes / 1e6).toFixed(0), 'mats', r.mats, ((Date.now() - t1) / 1000 | 0) + 's'); }
  await b.close(); console.log('done');
})();
