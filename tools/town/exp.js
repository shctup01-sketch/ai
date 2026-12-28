// Export the town for the game: run in vill2.html after it has built the scene (window.EXPCTX is set there).
// Engine frame: X = screen right, Z = toward the viewer (metres of the scaled scene); world px: sx = (X - X0) * PPM, sy = (TOP + Z * SP - y * CP) * PPM.
(() => {
  const E = window.EXPCTX, { THREE, scene, G, BLD, gm, WS, YAW, PITCH, sun } = E;
  const PPM = 26.83, SP = Math.sin(PITCH), CP = Math.cos(PITCH), TQ = 39.6 / PPM, SS = 2, CELLM = 0.25, SW = 8; // texture px per world px, supersample, collision cell (m), strip width (world px)
  const cY = Math.cos(YAW), sY = Math.sin(YAW), EX = (x, z) => [x * cY - z * sY, x * sY + z * cY];
  const R = new THREE.WebGLRenderer({ antialias: false, alpha: true, preserveDrawingBuffer: true }); R.setPixelRatio(1); R.outputEncoding = THREE.sRGBEncoding; R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = E.R.toneMappingExposure; R.shadowMap.enabled = true; R.shadowMap.type = E.R.shadowMap.type; R.setClearColor(0x000000, 0);
  const dir = new THREE.Vector3(Math.sin(YAW) * CP, SP, Math.cos(YAW) * CP), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, -3000, 3000); cam.position.copy(dir).multiplyScalar(800); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(true);
  scene.updateMatrixWorld(true); scene.background = null;
  // ---- region (the ground plane) in engine coords ----
  const gb = new THREE.Box3().setFromObject(gm), corners = [[gb.min.x, gb.min.z], [gb.max.x, gb.min.z], [gb.max.x, gb.max.z], [gb.min.x, gb.max.z]].map(([x, z]) => EX(x, z));
  const Xmin = Math.min(...corners.map(c => c[0])), Xmax = Math.max(...corners.map(c => c[0])), Zmin = Math.min(...corners.map(c => c[1])), Zmax = Math.max(...corners.map(c => c[1]));
  const X0 = Xmin, TOP = -SP * Zmin, W = Math.ceil((Xmax - Xmin) * PPM), H = Math.ceil((SP * Zmax + TOP) * PPM);
  const wpx = (X, Z, y) => [(X - X0) * PPM, (TOP + Z * SP - y * CP) * PPM];
  function shoot(x0, y0, w, h, normal) { const pw = Math.round(w * TQ * SS), ph = Math.round(h * TQ * SS); R.setSize(pw, ph); cam.left = X0 + x0 / PPM; cam.right = X0 + (x0 + w) / PPM; cam.top = TOP - y0 / PPM; cam.bottom = TOP - (y0 + h) / PPM; cam.updateProjectionMatrix();
    R.render(scene, cam); const col = R.domElement.toDataURL('image/png'); let nrm = null;
    if (normal) { const tm = R.toneMapping, bg = scene.background; scene.overrideMaterial = NM; R.toneMapping = THREE.NoToneMapping; scene.background = null; R.render(scene, cam); nrm = R.domElement.toDataURL('image/png'); scene.overrideMaterial = null; R.toneMapping = tm; scene.background = bg; }
    return { col, nrm }; }
  const NM = new THREE.MeshNormalMaterial();
  // ---- items: every top-level thing, and the loose clutter that sits on a house group ----
  const bldGroups = new Map(BLD.map(B => [B.group, B])); const items = [];
  for (const c of G.children) { if (bldGroups.has(c)) { const B = bldGroups.get(c); for (const k of c.children) if (k !== B.gS && k !== B.gI && k !== B.gD) items.push(k); } else items.push(c); }
  const bbOf = o => new THREE.Box3().setFromObject(o);
  const info = items.map(o => { const b = bbOf(o); return { o, b, h: (b.max.y - Math.max(0, b.min.y)) / WS, top: b.max.y / WS, cx: (b.min.x + b.max.x) / 2, cz: (b.min.z + b.max.z) / 2, nat: (() => { let n = 0; o.traverse(m => { if (m.userData && m.userData.nat) n = 1; }); return n; })() }; }).filter(i => isFinite(i.b.min.x));
  const baked = info.filter(i => i.top < 0.6), loose = info.filter(i => i.top >= 0.6);
  // cluster loose items that touch (barrel + its hoops, a log + its tip, fence bays) up to ~3 m across
  const cl = []; { const hash = new Map(), key = (x, z) => Math.floor(x / (1.0 * WS)) + ',' + Math.floor(z / (1.0 * WS));
    for (const it of loose) { let best = null; const kx = Math.floor(it.cx / WS), kz = Math.floor(it.cz / WS);
      if (!it.nat) for (let a = -1; a <= 1 && !best; a++) for (let b = -1; b <= 1 && !best; b++) for (const C of hash.get((kx + a) + ',' + (kz + b)) || []) { if (C.nat) continue; const bb = C.b.clone().union(it.b); if ((bb.max.x - bb.min.x) / WS > 3.2 || (bb.max.z - bb.min.z) / WS > 3.2) continue; const near = C.list.some(j => Math.hypot(j.cx - it.cx, j.cz - it.cz) / WS < 0.75 || j.b.clone().expandByScalar(0.1 * WS).intersectsBox(it.b)); if (near) { best = C; break; } }
      if (best) { best.list.push(it); best.b.union(it.b); } else { const C = { list: [it], b: it.b.clone(), nat: it.nat }; cl.push(C); const k = kx + ',' + kz; if (!hash.has(k)) hash.set(k, []); hash.get(k).push(C); } } }
  // ---- per-unit helpers ----
  const meshesOf = objs => { const out = []; for (const o of objs) o.traverse(m => { if (m.isMesh) out.push(m); }); return out; };
  function footprint(meshes, maxY) { const pts = []; const v = new THREE.Vector3(); for (const m of meshes) { const b = new THREE.Box3().setFromObject(m); if (b.min.y / WS > maxY || (b.max.y - b.min.y) / WS < 0.3) continue; m.geometry.computeBoundingBox(); const g = m.geometry.boundingBox; for (const x of [g.min.x, g.max.x]) for (const z of [g.min.z, g.max.z]) { v.set(x, g.min.y, z).applyMatrix4(m.matrixWorld); pts.push(EX(v.x, v.z)); } }
    if (pts.length < 3) for (const m of meshes) { const b = new THREE.Box3().setFromObject(m); for (const x of [b.min.x, b.max.x]) for (const z of [b.min.z, b.max.z]) pts.push(EX(x, z)); } return hull(pts); }
  function hull(P) { P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = []; for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); } for (const p of P.slice().reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); } return lo.slice(0, -1).concat(up.slice(0, -1)); }
  const frontZ = (poly, X) => { let best = -1e9; const n = poly.length; for (let i = 0; i < n; i++) { const [ax, az] = poly[i], [bx, bz] = poly[(i + 1) % n]; if ((X - ax) * (X - bx) <= 0 && ax !== bx) best = Math.max(best, az + (bz - az) * (X - ax) / (bx - ax)); } if (best > -1e9) return best; const xs = poly.map(p => p[0]), xa = Math.min(...xs), xb = Math.max(...xs); return frontZ(poly, Math.max(xa + 1e-4, Math.min(xb - 1e-4, X))); };
  function screenRect(meshes) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const v = new THREE.Vector3(); for (const m of meshes) { const b = new THREE.Box3().setFromObject(m); for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const [X, Z] = EX(x, z), [px, py] = wpx(X, Z, y); x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py); } } x0 = Math.floor(x0 / SW) * SW - SW; x1 = Math.ceil(x1 / SW) * SW + SW; y0 = Math.floor(y0) - 3; y1 = Math.ceil(y1) + 3; return [x0, y0, x1 - x0, y1 - y0]; }
  const stripsFor = (poly, x0, w, eps) => { const out = []; for (let k = 0; k < w / SW; k++) out.push(+(frontZ(poly, X0 + (x0 + (k + 0.5) * SW) / PPM) + (eps || 0)).toFixed(3)); return out; };
  const allMeshes = []; scene.traverse(o => { if (o.isMesh) allMeshes.push(o); });
  const only = list => { const s = new Set(list); for (const m of allMeshes) m.visible = s.has(m); };
  const restore = () => { for (const m of allMeshes) m.visible = true; };
  // ---- jobs ----
  const J = window.EXPJ = { meta: null, jobs: [] };
  // shadows once, with everything in place; the interiors are lit as if roofless
  sun.shadow.mapSize.set(8192, 8192); if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; }
  for (const B of BLD) B.gI.traverse(m => { if (m.isMesh) m.receiveShadow = false; });
  restore(); shoot(0, 0, 64, 64, false); R.shadowMap.autoUpdate = false; R.shadowMap.needsUpdate = false;
  // ground tiles
  const TILE = 1024 / TQ; const bakedM = meshesOf(baked.map(i => i.o)).concat([gm]);
  for (let ty = 0; ty * TILE < H; ty++) for (let tx = 0; tx * TILE < W; tx++) J.jobs.push({ kind: 'tile', tx, ty, x: tx * TILE, y: ty * TILE, w: TILE, h: TILE, meshes: bakedM });
  // loose units
  const units = []; const DEPTH = new THREE.MeshBasicMaterial({ colorWrite: false });
  for (const C of cl) { const ms = meshesOf(C.list.map(i => i.o)); const tree = C.nat && (C.b.max.y - C.b.min.y) / WS > 2.4; const poly = tree ? (() => { const [X, Z] = EX((C.b.min.x + C.b.max.x) / 2, (C.b.min.z + C.b.max.z) / 2); return [[X - 0.3, Z - 0.3], [X + 0.3, Z - 0.3], [X + 0.3, Z + 0.3], [X - 0.3, Z + 0.3]]; })() : footprint(ms, 0.4);
    const [x, y, w, h] = screenRect(ms); units.push({ id: 'u' + units.length, kind: tree ? 'tree' : C.nat ? 'plant' : 'prop', x, y, w, h, meshes: ms, poly, strips: stripsFor(poly, x, w) }); }
  // buildings: walls, roof (walls as depth only), interior, closed and open door
  const blds = [];
  for (const B of BLD) { const shell = [], roof = []; B.gS.traverse(m => { if (m.isMesh) (m.userData.layer === 'roof' ? roof : shell).push(m); }); const inner = meshesOf([B.gI]), door = meshesOf([B.gD]);
    const poly = footprint(shell, 0.4), all = shell.concat(roof, inner, door), [x, y, w, h] = screenRect(all), st = stripsFor(poly, x, w);
    const c = Math.cos(B.ry), s = Math.sin(B.ry), rect = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { const lx = a * B.w / 2, lz = b * B.d / 2; return EX((B.x + lx * c + lz * s) * WS, (B.z - lx * s + lz * c) * WS); });
    const d = B.door ? (() => { const [X, Z] = EX(B.door.x * WS, B.door.z * WS), [NX, NZ] = EX(B.door.nx, B.door.nz); return { X: +X.toFixed(3), Z: +Z.toFixed(3), nx: +NX.toFixed(3), nz: +NZ.toFixed(3) }; })() : null;
    const dk = d ? +(d.Z + 0.02).toFixed(3) : 0, b = { id: 'b' + B.bid, tag: B.tag, inside: rect.map(p => p.map(v => +v.toFixed(3))), door: d, x, y, w, h, strips: st, back: +Math.min(...poly.map(p => p[1])).toFixed(3) };
    blds.push(b);
    J.jobs.push({ kind: 'b', b, layer: 'walls', meshes: shell, x, y, w, h });
    J.jobs.push({ kind: 'b', b, layer: 'roof', meshes: roof, depth: shell, x, y, w, h });
    J.jobs.push({ kind: 'b', b, layer: 'int', meshes: inner, x, y, w, h });
    if (door.length) { J.jobs.push({ kind: 'b', b, layer: 'doorC', meshes: door, depth: shell, x, y, w, h }); J.jobs.push({ kind: 'b', b, layer: 'doorO', meshes: door, open: 1, x, y, w, h }); } }
  for (const u of units) J.jobs.push({ kind: 'u', u, meshes: u.meshes, x: u.x, y: u.y, w: u.w, h: u.h });
  // ---- collision grid ----
  const GW = Math.ceil((Xmax - Xmin) / CELLM), GH = Math.ceil((Zmax - Zmin) / CELLM), gc = document.createElement('canvas'); gc.width = GW; gc.height = GH; const g2 = gc.getContext('2d'); g2.fillStyle = '#fff';
  const gpt = ([X, Z]) => [(X - Xmin) / CELLM, (Z - Zmin) / CELLM], fillPoly = P => { g2.beginPath(); P.forEach((p, i) => { const [a, b] = gpt(p); i ? g2.lineTo(a, b) : g2.moveTo(a, b); }); g2.closePath(); g2.fill(); };
  // outside the ground (with a margin) is solid
  { g2.fillRect(0, 0, GW, GH); g2.globalCompositeOperation = 'destination-out'; const m = 2.0 * WS; fillPoly([[gb.min.x + m, gb.min.z + m], [gb.max.x - m, gb.min.z + m], [gb.max.x - m, gb.max.z - m], [gb.min.x + m, gb.max.z - m]].map(([x, z]) => EX(x, z))); g2.globalCompositeOperation = 'source-over'; }
  const solid = (m, lo, hi, minH) => { const b = new THREE.Box3().setFromObject(m); const y0 = b.min.y / WS, hh = (b.max.y - b.min.y) / WS; return y0 >= lo && y0 < hi && hh > minH; };
  const meshPoly = m => { m.geometry.computeBoundingBox(); const g = m.geometry.boundingBox, v = new THREE.Vector3(), P = []; for (const x of [g.min.x, g.max.x]) for (const y of [g.min.y, g.max.y]) for (const z of [g.min.z, g.max.z]) { v.set(x, y, z).applyMatrix4(m.matrixWorld); P.push(EX(v.x, v.z)); } return hull(P); };
  // field zones: the sea is solid, the jetty deck cut back out (town metres -> engine)
  { const TL = window.TOWNLOG || {}, tw = P => P.map(([x, z]) => EX(x * WS, z * WS)); for (const P of TL.BLOCK || []) fillPoly(tw(P)); g2.globalCompositeOperation = 'destination-out'; for (const P of TL.UNBLOCK || []) fillPoly(tw(P)); g2.globalCompositeOperation = 'source-over'; }
  for (const u of units) { if (u.kind === 'tree') { fillPoly(u.poly); continue; } if (u.kind === 'plant') continue; for (const m of u.meshes) if (solid(m, -1, 0.6, 0.3)) fillPoly(meshPoly(m)); }
  for (const B of BLD) { B.gS.traverse(m => { if (m.isMesh && m.userData.layer !== 'roof' && solid(m, -1, 0.6, 0.3)) fillPoly(meshPoly(m)); }); B.gI.traverse(m => { if (m.isMesh && (solid(m, -1, 0.6, 0.25) || solid(m, 0.25, 1.2, 0.03))) fillPoly(meshPoly(m)); }); }
  const grid = gc.toDataURL('image/png');
  // live water and sails for the game (zones.js): the waterline in engine coords with its inland normal; each mill's hub in world px and its sail plane
  // as world px per metre along the plane's horizontal axis (u) and up (v), so the game turns the sails with one 2D affine (exact for this ortho view)
  const TLx = window.TOWNLOG || {}, shore = (TLx.SHORELINE || []).map(([x, z], i, A) => { const a = A[Math.max(0, i - 1)], b = A[Math.min(A.length - 1, i + 1)], tx = b[0] - a[0], tz = b[1] - a[1], l = Math.hypot(tx, tz) || 1, [X, Z] = EX(x * WS, z * WS), [nx, nz] = EX(tz / l, -tx / l); return [+X.toFixed(3), +Z.toFixed(3), +nx.toFixed(4), +nz.toFixed(4)]; });
  const mills = (TLx.MILLS || []).map(m => { const [X, Z] = EX(m.x * WS, m.z * WS), h = wpx(X, Z, m.y * WS), [ux, uz] = EX(-m.fz * WS, m.fx * WS), [fX, fZ] = EX(m.fx, m.fz);
    return { X: +X.toFixed(3), Z: +Z.toFixed(3), px: [+h[0].toFixed(2), +h[1].toFixed(2)], u: [+(ux * PPM).toFixed(3), +(uz * SP * PPM).toFixed(3)], v: [0, +(-WS * CP * PPM).toFixed(3)], f: [+fX.toFixed(3), +fZ.toFixed(3)], R: m.R, sp: m.sp }; });
  J.meta = { shore, mills, PPM, PITCH, X0: +X0.toFixed(4), TOP: +TOP.toFixed(4), W, H, TQ, SW, TILE, CELLM, Xmin: +Xmin.toFixed(4), Zmin: +Zmin.toFixed(4), GW, GH, YAW, WS, blds, units: units.map(({ meshes, ...r }) => r) };
  J.grid = grid; J.n = J.jobs.length;
  window.EXPRUN = i => { const j = J.jobs[i]; let vis = j.meshes.slice(); const swapped = []; if (j.depth) { for (const m of j.depth) { swapped.push([m, m.material]); m.material = DEPTH; } vis = vis.concat(j.depth); }
    const hinges = []; if (j.open) { const B = BLD[+j.b.id.slice(1)]; for (const h of B.gD.children) { hinges.push([h, h.rotation.y]); h.rotation.y += 1.35; } B.gD.updateMatrixWorld(true); }
    only(vis); const col = shoot(j.x, j.y, j.w, j.h, false).col; if (j.depth) for (const [m, mt] of swapped) { m.material = mt; m.visible = false; } const nrm = shoot(j.x, j.y, j.w, j.h, true).nrm;
    for (const [h, r] of hinges) h.rotation.y = r; restore();
    const name = j.kind === 'tile' ? `t_${j.tx}_${j.ty}` : j.kind === 'b' ? `${j.b.id}_${j.layer}` : j.u.id; return { name, col, nrm }; };
  window.EXPINFO = () => ({ meta: J.meta, grid: J.grid, n: J.n, baked: baked.length, loose: loose.length, clusters: cl.length });
})();
