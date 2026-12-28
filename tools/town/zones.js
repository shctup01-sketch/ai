  // =====================================================================================
  // 바람결 영지 FIELDS round the town (town metres, the same frame as town.js; x → east, z → south).
  //   BIOME: ground painters (run on the ground canvas after the roads), noGrass / noTree masks for the scatter passes,
  //   BLOCK: polygons nobody walks into (the sea), UNBLOCK: walkable holes cut back out of them (the jetty deck).
  //   Every zone draws with its own random stream, so adding a zone does not reshuffle the town.
  // =====================================================================================
  const sstep = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
  const BIOME = { paint: [], noGrass: () => false, noTree: () => false }, BLOCK = [], UNBLOCK = [];
  const zoneRng = (sd, fn) => { const keep = seed; seed = sd; fn(); seed = keep; };
  // natural rock: one of the kit rocks, squashed or stretched on each axis, turned and sunk part way into the ground so no two read alike
  const rockN = (x, z, h, o) => { o = o || {}; const g = nature(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3'][(rnd() * 3) | 0], x, z, h, rnd() * 6.283); const sx = rr(0.75, 1.35), sz = rr(0.75, 1.35), sy = o.flat ? rr(0.45, 0.7) : rr(0.8, 1.15); g.scale.x *= sx; g.scale.z *= sz; g.scale.y *= sy; g.rotation.x = rr(-0.12, 0.12); g.rotation.z = rr(-0.12, 0.12); g.position.y = -h * sy * rr(0.12, o.sink || 0.3);
    SOLID.push([x, z, h * 0.6 * Math.max(sx, sz)]); AO.push([x, z, h * 0.7 * sx, h * 0.6 * sz, 0.3]); return g; };
  const SOLID = [];   // things that stand on open ground without a worn-earth yard (rocks, walls): kept here so later scatters avoid them
  // poisson-disc scatter: up to n points in [x0,x1]x[z0,z1], none closer than r, each kept with probability p(x, z) (a density field, not a grid)
  const scatter = (n, x0, x1, z0, z1, r, p, tries) => { const out = []; for (let k = 0; k < (tries || n * 40) && out.length < n; k++) { const x = rr(x0, x1), z = rr(z0, z1); if (rnd() > p(x, z)) continue; if (out.some(q => (q[0] - x) ** 2 + (q[1] - z) ** 2 < r * r)) continue; out.push([x, z]); } return out; };

  // ---------- 해안 모래밭 (Lv1~5, 게·갈매기·바다거북, 비선공): the west coast past the west gate ----------
  //   bands inland from the waterline: deep sea | shallows | surf + foam | wet sand | dry beach with wind ripples | dunes with marram grass | meadow
  //   set pieces: a fishing landing at the end of the west road (jetty, net racks, hut, boats), the rocky point with tide pools and sea stacks (north),
  //   gull pilings (old pier stumps), a wreck in the cove (south), a turtle nesting beach, a ruined beacon on the dune ridge, driftwood, sand fences
  const SHORE = z => -106 + 3.5 * Math.sin(z * 0.045 + 1) + 2.2 * Math.sin(z * 0.11 + 0.4) - 7 * Math.exp(-(((z + 28) / 7) ** 2)) + 4 * Math.exp(-(((z - 34) / 11) ** 2));
  const cd = (x, z) => x - SHORE(z) + (fbm(x * 0.09 + 40, z * 0.09, 3) - 0.5) * 3;   // metres inland from the waterline (< 0: in the sea)
  const COASTX = -58;   // nothing of the coast reaches east of this
  // the mean waterline as painted (d = -0.3, where the lap of the waves sits), every 0.5 m: the game runs its animated surf along it
  const SHORELINE = []; for (let z = GZ0; z <= GZ1 + 1e-6; z += 0.5) { let a = SHORE(z) - 4, b = SHORE(z) + 4; for (let k = 0; k < 24; k++) { const m = (a + b) / 2; if (cd(m, z) + 0.3 < 0) a = m; else b = m; } SHORELINE.push([+((a + b) / 2).toFixed(3), +z.toFixed(2)]); }
  BIOME.noGrass = (x, z) => x < COASTX && cd(x, z) < 15;
  const coastNoTree = (x, z) => x < COASTX && cd(x, z) < 23 + 14 * fbm(x * 0.13 + 7, z * 0.13 + 2, 3);   // a ragged, feathered wood edge, never a ruled line
  BIOME.noTree = coastNoTree;
  { const P = []; for (let z = GZ0 - 2; z <= GZ1 + 2; z += 2) P.push([SHORE(z) - 2.2, z]); P.push([GX0 - 4, GZ1 + 2], [GX0 - 4, GZ0 - 2]); BLOCK.push(P); }
  const SANDC = [[176, 156, 116], [158, 136, 100]], WETC = [104, 90, 68];
  BIOME.paint.push((c, E) => { const { TP, TH, tx, wx, wz } = E, x1 = Math.min(E.TW, Math.ceil(tx(COASTX + 2))); if (x1 <= 0) return;
    const id = c.getImageData(0, 0, x1, TH), A = id.data, mix = (o, col, a) => { A[o] += (col[0] - A[o]) * a; A[o + 1] += (col[1] - A[o + 1]) * a; A[o + 2] += (col[2] - A[o + 2]) * a; };
    for (let y = 0; y < TH; y++) { const Z = wz(y), sh = SHORE(Z); for (let x = 0; x < x1; x++) { const X = wx(x), o = (y * x1 + x) * 4; if (X - sh > 36) continue;
      const n1 = fbm(X * 0.09 + 40, Z * 0.09, 3), d = X - sh + (n1 - 0.5) * 3; if (d > 33) continue;
      const gr = vn(X * 23 + Z * 3, Z * 29) - 0.5, gr2 = vn(X * 61, Z * 57 + X * 4) - 0.5, tone = fbm(X * 0.2 + 3, Z * 0.2 + 8, 3);
      // dry sand: two tones, fine grain, wind ripples (strongest on the open beach, gone on the wet sand and in the dune grass)
      const rip = Math.sin((X * 0.74 + Z * 0.67 + fbm(X * 0.15, Z * 0.15 + 2, 2) * 5) * 7.2), ripA = sstep(4, 7, d) * (1 - sstep(16, 24, d)) * (0.5 + fbm(X * 0.3 + 9, Z * 0.3, 2));
      const sk = 1 + gr * 0.1 + gr2 * 0.07 + rip * 0.05 * ripA; let col = SANDC[0].map((v, i) => (v + (SANDC[1][i] - v) * tone) * sk);
      // the dune toe: hollows behind the ridges hold a little damp, the crests are bleached
      const dn = fbm(X * 0.12 + 70, Z * 0.05, 3); { const dk = sstep(9, 17, d); col = col.map((v, i) => v * (1 + ((0.94 + (dn - 0.5) * 0.22) - 1) * dk) + [0, 4, -4][i] * sstep(18, 28, d)); }
      // wet sand below the high-water mark, with a sky sheen in the flat runnels
      const wet = sstep(5.2, 1.2, d + (vn(X * 0.8, Z * 0.35) - 0.5) * 1.2); if (wet > 0) { col = col.map((v, i) => v + (WETC[i] * (1 + gr * 0.08) - v) * wet); const sn = fbm(X * 0.5 + 5, Z * 1.6, 3); if (sn > 0.56) col = col.map((v, i) => v + ([156, 166, 168][i] - v) * Math.min(0.42, (sn - 0.56) * 2.2) * wet); }
      // sea: sandy bottom showing through the shallows, then blue-green deepening seaward, long swell bands parallel to the shore
      if (d < 0.4) { const dep = sstep(0.4, -14, d), sw = Math.sin(d * 1.55 + fbm(X * 0.07, Z * 0.07 + 5, 3) * 7 + Z * 0.02), cl = fbm(X * 0.05 + 11, Z * 0.05, 4);
        const wc = [78 - 50 * dep + (cl - 0.5) * 20, 140 - 66 * dep + (cl - 0.5) * 22, 136 - 46 * dep + (cl - 0.5) * 18].map(v => v * (1 + sw * 0.045 * (0.3 + dep)));
        col = col.map((v, i) => v + (wc[i] - v) * Math.min(1, sstep(0.4, -1.2, d) * 0.65 + dep * 0.6)); }
      // the lap of the last wave: a bright broken foam line on the waterline, lace just seaward of it, two rows of breaking crests further out
      //   (faint here: the moving surf, the swash running up the sand and the swell crests are drawn live by the game along SHORELINE)
      let fo = 0; { const t = 1 - Math.abs(d + 0.3) / 0.55, br = fbm(X * 0.9 + 2, Z * 0.45, 3); if (t > 0 && br > 0.36) fo = Math.max(fo, 0.3 * t * Math.min(1, (br - 0.36) * 4)); }
      if (d < -0.6 && d > -3.2) { const lc = Math.abs(vn(X * 2.4 + 7, Z * 2.4) - 0.5); if (lc < 0.05) fo = Math.max(fo, (1 - lc / 0.05) * 0.3 * sstep(-3.2, -1, d)); }
      if (fo > 0) col = col.map((v, i) => v + ([236, 240, 234][i] - v) * fo);
      // blend into the meadow: patchy, so tongues of grass reach into the dunes
      const cov = Math.min(1, sstep(31, 17, d + (fbm(X * 0.18 + 21, Z * 0.18, 3) - 0.5) * 9) * 1.05); mix(o, col, cov); } }
    c.putImageData(id, 0, 0);
    const P = (X, Z) => [tx(X), E.tz(Z)], R = rnd;
    // shells, crab holes, gull tracks on the wet sand; a dark wrack line of dried seaweed at the high-water mark
    for (let i = 0; i < 26000 * E.AF; i++) { const X = rr(GX0, COASTX), Z = rr(GZ0, GZ1), d = cd(X, Z); if (d < 0.6 || d > 14) continue; const [px, py] = P(X, Z), r = TP * rr(0.025, 0.06);
      if (R() < 0.6) { c.fillStyle = `rgba(${[[238, 226, 208], [226, 196, 182], [210, 206, 196], [240, 232, 214]][(R() * 4) | 0]},${rr(0.6, 0.95)})`; c.beginPath(); c.ellipse(px, py, r, r * 0.7, R() * 3, 0, 7); c.fill(); c.strokeStyle = 'rgba(90,76,58,0.45)'; c.lineWidth = 0.8; c.beginPath(); c.arc(px, py + r * 0.2, r * 0.8, 0.2, 2.9); c.stroke(); }
      else if (d < 5) { c.fillStyle = 'rgba(52,42,30,0.75)'; c.beginPath(); c.ellipse(px, py, r * 0.5, r * 0.4, 0, 0, 7); c.fill(); c.strokeStyle = 'rgba(176,160,128,0.6)'; c.lineWidth = 1; c.beginPath(); c.ellipse(px, py + 0.5, r * 0.9, r * 0.7, 0, 0, 7); c.stroke(); } }
    for (let i = 0; i < 5200 * E.AF; i++) { const Z = rr(GZ0, GZ1), X = SHORE(Z) + 5.4 + (vn(Z * 0.3, 3) - 0.5) * 2.6 + rr(-0.7, 0.7); if (X > COASTX || fbm(Z * 0.35 + 9, 4.2, 3) < 0.53) continue; const [px, py] = P(X, Z), L = TP * rr(0.15, 0.6), a = rr(-0.5, 0.5) + Math.PI / 2;
      c.strokeStyle = R() < 0.5 ? `rgba(48,52,28,${rr(0.5, 0.8)})` : `rgba(92,74,46,${rr(0.4, 0.7)})`; c.lineWidth = rr(1.2, 3); c.beginPath(); c.moveTo(px, py); c.quadraticCurveTo(px + rr(-6, 6), py + L * 0.5, px + Math.cos(a) * L * 0.3, py + L); c.stroke(); }
    for (let k = 0; k < 9; k++) { let Z = rr(GZ0 + 8, GZ1 - 8), X = SHORE(Z) + rr(1.5, 4); const a = rr(-0.6, 0.6) + (R() < 0.5 ? Math.PI / 2 : -Math.PI / 2); for (let s = 0; s < 22; s++) { X += Math.cos(a) * 0.16 + rr(-0.03, 0.03); Z += Math.sin(a) * 0.16; if (cd(X, Z) < 0.5) break; const [px, py] = P(X + (s % 2 ? 0.05 : -0.05), Z), u = TP * 0.05;
        c.strokeStyle = 'rgba(70,58,42,0.65)'; c.lineWidth = 1; for (const t of [-0.5, 0, 0.5]) { c.beginPath(); c.moveTo(px, py); c.lineTo(px + Math.cos(a + t) * u, py + Math.sin(a + t) * u); c.stroke(); } } }
    // tide pools among the rocks of the point: still dark water, a pale sandy rim, weed at the edge
    for (const [X, Z, rx, rz] of TIDEPOOLS) { const [px, py] = P(X, Z); const g = c.createRadialGradient(px, py, 0, px, py, rx * TP); g.addColorStop(0, 'rgba(30,62,70,0.95)'); g.addColorStop(0.7, 'rgba(52,96,98,0.9)'); g.addColorStop(0.9, 'rgba(150,140,110,0.8)'); g.addColorStop(1, 'rgba(150,140,110,0)'); c.save(); c.translate(px, py); c.scale(1, rz / rx); c.translate(-px, -py); c.fillStyle = g; c.beginPath(); c.arc(px, py, rx * TP, 0, 7); c.fill(); c.restore();
      for (let j = 0; j < 14; j++) { const a = R() * 6.28; c.fillStyle = `rgba(${R() < 0.5 ? '60,80,34' : '120,60,50'},0.7)`; c.beginPath(); c.ellipse(px + Math.cos(a) * rx * TP * 0.8, py + Math.sin(a) * rz * TP * 0.8, TP * 0.06, TP * 0.04, a, 0, 7); c.fill(); } c.fillStyle = 'rgba(200,220,220,0.35)'; c.beginPath(); c.ellipse(px - rx * TP * 0.3, py - rz * TP * 0.3, rx * TP * 0.25, rz * TP * 0.12, -0.3, 0, 7); c.fill(); }
    // turtle crawl tracks from the sea up to the nest mounds: two rows of flipper scoops with a drag line between
    for (const [X1, Z1] of NESTS) { const X0 = SHORE(Z1 + 1.5) - 0.5, Z0 = Z1 + 1.5, n = Math.ceil(Math.hypot(X1 - X0, Z1 - Z0) / 0.22), ux = (X1 - X0) / n, uz = (Z1 - Z0) / n, L = Math.hypot(ux, uz), qx = -uz / L * 0.32, qz = ux / L * 0.32;
      for (let s = 0; s < n - 3; s++) { const X = X0 + ux * s, Z = Z0 + uz * s; for (const sg of [-1, 1]) { const [px, py] = P(X + qx * sg, Z + qz * sg); c.fillStyle = 'rgba(96,80,56,0.4)'; c.beginPath(); c.ellipse(px, py, TP * 0.09, TP * 0.04, Math.atan2(uz, ux) + sg * 0.6, 0, 7); c.fill(); }
        const [px, py] = P(X, Z); c.fillStyle = 'rgba(110,94,66,0.25)'; c.fillRect(px - 1, py - 1, 2, 2); } }
  });
  const TIDEPOOLS = [], NESTS = [];
  zoneRng(4242, () => {
    const SX = z => SHORE(z), sandM = new THREE.MeshStandardMaterial({ color: 0x9e8664, roughness: 1 }), drift = MAT(beamTex([132, 124, 110])), driftDk = MAT(beamTex([104, 96, 84]));
    const rope = new THREE.MeshStandardMaterial({ color: 0x8a7650, roughness: 1 }), buoyR = new THREE.MeshStandardMaterial({ color: 0x9a3a26, roughness: 0.7 }), buoyW = new THREE.MeshStandardMaterial({ color: 0xc8bea6, roughness: 0.7 });
    const netM = new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture((() => { const C = cv(256, 256), q = C.getContext('2d'); q.strokeStyle = 'rgba(58,50,38,1)'; q.lineWidth = 7; for (let i = -256; i < 512; i += 32) { q.beginPath(); q.moveTo(i, 0); q.lineTo(i + 256, 256); q.stroke(); q.beginPath(); q.moveTo(i + 256, 0); q.lineTo(i, 256); q.stroke(); } return C; })()), transparent: true, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 1 });
    netM.map.wrapS = netM.map.wrapT = THREE.RepeatWrapping; netM.map.repeat.set(2.2, 1.2);
    const grp = (x, z, ry) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; G.add(g); return g; };
    const cyl = (g, m, r0, r1, h, x, y, z, o) => { o = o || {}; const geo = new THREE.CylinderGeometry(r0, r1, h, o.seg || 10); mUV(geo); const s = new THREE.Mesh(geo, m); s.position.set(x, y, z); if (o.rx) s.rotation.x = o.rx; if (o.rz) s.rotation.z = o.rz; if (o.ry) s.rotation.y = o.ry; s.castShadow = o.cast !== false; s.receiveShadow = true; g.add(s); return s; };
    const coil = (g, x, y, z, r) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, r * 0.22, 6, 16), rope); m.rotation.x = Math.PI / 2; m.position.set(x, y + r * 0.22, z); m.castShadow = true; g.add(m); const m2 = m.clone(); m2.scale.setScalar(0.72); m2.position.y += r * 0.3; g.add(m2); };
    // a clinker rowboat: flat bottom, flared strakes, a pointed stem, thwarts and oars; flip = upturned on two blocks
    function boat(x, z, ry, o) { o = o || {}; const g = grp(x, z, ry), L = o.L || 3.6, W = o.W || 1.3, H = 0.55, hull = new THREE.Group(); g.add(hull); const pl = o.flip ? driftDk : T.plankA;
      box(hull, pl, L - 0.7, 0.06, W * 0.55, -0.2, 0.06, 0); for (const sg of [-1, 1]) for (let k = 0; k < 3; k++) { const h0 = 0.12 + k * 0.15, wk = W * (0.32 + k * 0.08); box(hull, k === 2 ? T.beamLt : pl, L - 1.0 - k * 0.1, 0.16, 0.04, -0.3, h0, sg * wk, { rx: sg * 0.42 }); box(hull, pl, 1.2, 0.16, 0.04, L / 2 - 0.95, h0, sg * wk * 0.55, { ry: sg * 0.55, rx: sg * 0.35 }); }
      box(hull, T.beam, 0.08, H, 0.08, L / 2 - 0.42, H / 2 + 0.06, 0, { rz: -0.35 }); box(hull, pl, 0.05, H - 0.08, W * 0.78, -L / 2 + 0.16, H / 2 + 0.04, 0, { rz: 0.18 });
      if (!o.flip) { for (const u of [-0.7, 0.35]) box(hull, T.beamLt, 0.2, 0.05, W * 0.85, u, 0.4, 0); for (const sg of [-1, 1]) { box(hull, T.beamLt, 2.2, 0.04, 0.06, -0.2, 0.47, sg * 0.18, { ry: sg * 0.05 }); box(hull, T.beamLt, 0.4, 0.03, 0.12, 0.85, 0.47, sg * 0.24); } if (o.water) { const w = box(hull, T.water, L - 1.4, 0.02, W * 0.5, -0.25, 0.12, 0, { cast: false }); w.receiveShadow = true; } }
      if (o.flip) { hull.rotation.x = Math.PI; hull.position.y = 0.72; for (const u of [-0.9, 0.8]) box(g, driftDk, 0.3, 0.2, W * 0.9, u, 0.1, 0); }
      if (o.tilt) hull.rotation.z = o.tilt; AO.push([x, z, L / 2 + 0.2, W / 2 + 0.3, 0.45]); return g; }
    function driftLog(x, z, ry, L, dk) {   // a weathered trunk washed up: gnarled and bent, a broken splintered tip, a root flare with splayed root stubs
      // the shared random stream is drawn exactly as the old round-ended log drew it (everything placed later keeps its spot); the shape has its own stream
      rnd(); const br = rnd() < 0.7, bp = br ? [rr(0.35, 0.7), rr(-0.2, 0.3), rr(-1.3, -1.0), rr(-0.4, 0.4)] : null; rnd();
      let ls = (Math.abs(Math.round(x * 977 + z * 131)) % 2147483646) + 1; const lr = (a, b) => a + (b - a) * ((ls = (ls * 16807) % 2147483647) / 2147483647);
      const g = grp(x, z, ry), M = dk ? (driftLog.dk || (driftLog.dk = Object.assign(driftDk.clone(), { name: 'driftLogDk' }))) : (driftLog.lt || (driftLog.lt = Object.assign(drift.clone(), { name: 'driftLog' }))), geo = new THREE.CylinderGeometry(0.12, 0.2, L, 11, 10), p = geo.attributes.position, ph = lr(0, 6), bend = lr(-0.16, 0.16);
      for (let i = 0; i < p.count; i++) { let X = p.getX(i), Y = p.getY(i), Z = p.getZ(i); const t = Y / L + 0.5, an = Math.atan2(Z, X), n = 1 + 0.12 * Math.sin(an * 3 + ph + t * 9) + 0.06 * Math.sin(an * 5 - t * 17 + ph * 2);
        X *= n; Z *= n; if (Y > L / 2 - 1e-3) Y += lr(-0.14, 0.05) - (Math.hypot(X, Z) < 0.01 ? 0.06 : 0); else if (Y < -L / 2 + 1e-3) Y += lr(-0.03, 0.03);
        Z += bend * Math.sin(t * Math.PI) * L * 0.22; p.setXYZ(i, X, Y, Z); }
      if (!M.__tint) { M.__tint = 1; M.color.multiply(new THREE.Color(0.84, 0.78, 0.72)); }   // darker, browner weathered wood (the shared drift wood of posts and boats stays as it was)
      g.userData.drift = 1; geo.computeVertexNormals(); mUV(geo); const m = new THREE.Mesh(geo, M); m.rotation.z = Math.PI / 2; m.position.y = 0.14; m.castShadow = m.receiveShadow = true; g.add(m);
      // root stubs at the thick end (+x): short tapering roots splayed round the axis and swept back, the lower ones sunk in the sand
      const up = new THREE.Vector3(0, 1, 0), nR = 4 + ((lr(0, 3)) | 0), th0 = lr(0, 6);
      for (let k = 0; k < nR; k++) { const th = th0 + k * 6.283 / nR + lr(-0.3, 0.3), d = new THREE.Vector3(lr(0.25, 0.6), Math.cos(th), Math.sin(th)).normalize(), len = lr(0.22, 0.45);
        const geoR = new THREE.CylinderGeometry(0.015, lr(0.05, 0.075), len, 6); mUV(geoR); const r = new THREE.Mesh(geoR, M); r.quaternion.setFromUnitVectors(up, d);
        r.position.set(L / 2 - 0.06 + d.x * len / 2, 0.14 + d.y * len / 2, d.z * len / 2); r.castShadow = r.receiveShadow = true; g.add(r); }
      if (br) cyl(g, M, 0.02, 0.05, bp[0] * 0.7, L * bp[1], 0.2, 0.14, { rx: bp[2], rz: bp[3], seg: 6 });
      AO.push([x, z, L / 2 * Math.abs(Math.cos(ry)) + 0.4, L / 2 * Math.abs(Math.sin(ry)) + 0.4, 0.38]); }
    function post(x, z, h, r, m, lean) { const g = grp(x, z, rnd() * 6); cyl(g, m || driftDk, r * 0.9, r, h, 0, h / 2 - 0.25, 0, { rz: lean || 0, seg: 8 }); AO.push([x, z, r * 2.2, r * 2, 0.4]); return g; }
    function crabPot(g, x, y, z, ry) { const p = new THREE.Group(); p.position.set(x, y, z); p.rotation.y = ry; g.add(p); box(p, T.beamLt, 0.8, 0.05, 0.55, 0, 0.03, 0); for (const u of [-0.38, 0, 0.38]) { const a = new THREE.Mesh(new THREE.TorusGeometry(0.26, 0.018, 4, 10, Math.PI), T.beamLt); a.position.set(u, 0.05, 0); a.castShadow = true; p.add(a); } box(p, netM, 0.78, 0.5, 0.02, 0, 0.18, 0.26, { cast: false }); box(p, netM, 0.78, 0.5, 0.02, 0, 0.18, -0.26, { cast: false }); box(p, rope, 0.04, 0.04, 0.6, 0, 0.32, 0, { ry: 1.57 }); }
    function buoy(g, x, y, z, s) { const b = new THREE.Mesh(new THREE.SphereGeometry(0.14 * s, 10, 8), rnd() < 0.5 ? buoyR : buoyW); b.position.set(x, y + 0.13 * s, z); b.scale.y = 0.85; b.castShadow = true; g.add(b); }
    // ---- the fishing landing where the west road runs out ----
    const LZ = 1.5, LX = SX(LZ);
    { // jetty: two rows of piles, stringers, a plank deck (flat, baked into the ground, walkable), bollards and a lantern at the head
      const x0 = LX + 4.5, x1 = LX - 15, Wd = 2.4, dk = grp(0, 0, 0);
      for (let x = x0; x > x1; x -= 0.32) { const w = rr(0.26, 0.3), sag = rnd() < 0.08 ? -0.03 : 0; box(dk, rnd() < 0.15 ? driftDk : T.plankB, w, 0.06, Wd + rr(-0.06, 0.08), x, 0.36 + sag, LZ + rr(-0.03, 0.03), { ry: rr(-0.02, 0.02) }); }
      for (const sg of [-1, 1]) box(dk, T.beam, x0 - x1, 0.14, 0.16, (x0 + x1) / 2, 0.24, LZ + sg * (Wd / 2 - 0.15));
      UNBLOCK.push([[x0 + 0.5, LZ - Wd / 2], [x1 - 0.2, LZ - Wd / 2], [x1 - 0.2, LZ + Wd / 2], [x0 + 0.5, LZ + Wd / 2]]);
      for (let x = x0 - 1; x > x1; x -= 2.6) for (const sg of [-1, 1]) { const p = post(x, LZ + sg * (Wd / 2 + 0.05), x < LX ? 1.5 : 1.15, 0.13, T.beam); if (x < LX - 1 && rnd() < 0.6) { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.22, 8), new THREE.MeshStandardMaterial({ color: 0x3e4a2c, roughness: 1 })); w.position.y = 0.0; p.add(w); } }
      const head = grp(x1 + 0.4, LZ + Wd / 2 + 0.1, 0); box(head, T.beam, 0.14, 2.6, 0.14, 0, 1.3, 0); box(head, T.beam, 0.6, 0.08, 0.08, 0, 2.5, -0.25); lamp(head, 0, 2.42, -0.25, 0); coil(head, 0.5, 0.42, -0.55, 0.22);
      for (const [x, sg] of [[x1 + 3, 1], [LX - 6, -1]]) { const b = grp(x, LZ + sg * (Wd / 2 - 0.35), 0); cyl(b, T.iron, 0.1, 0.12, 0.42, 0, 0.6, 0); cyl(b, T.iron, 0.15, 0.15, 0.05, 0, 0.82, 0); }
      boat(x1 + 3.4, LZ - Wd / 2 - 1.1, 0.06, { water: 1, tilt: 0.04 }); const rp = grp(x1 + 3, LZ - Wd / 2 - 0.4, 0); box(rp, rope, 0.03, 0.03, 1.0, 0, 0.5, 0, { rx: 0.6 });
      boat(LX - 9, LZ + Wd / 2 + 2.6, -0.4, { L: 3.2, W: 1.2 }); const g2 = grp(LX - 9, LZ + Wd / 2 + 4.2, 0); buoy(g2, 0, 0, 0, 1.4); buoy(g2, 1.6, 0, 0.7, 1.2); }
    { // the fishers' hut on the dunes: an open shed with a weathered roof, nets hung to dry, crab pots, a gutting bench, barrels, a fish-drying rack
      const hx = SX(-7) + 17, hz = -7; openShed(hx, hz, 'W', 5.2, 3.6, 2.5, { roof: 'roofA', backWall: 'plankV', sideWall: 'plankV' });
      const bn = grp(hx - 3.4, hz + 2.4, 0.2); box(bn, T.plankB, 1.9, 0.08, 0.6, 0, 0.78, 0); for (const a of [-1, 1]) box(bn, T.beam, 0.1, 0.78, 0.5, a * 0.8, 0.39, 0); box(bn, T.iron, 0.25, 0.02, 0.05, -0.3, 0.83, 0.1); const tub = cyl(bn, T.plankV, 0.28, 0.24, 0.38, 0.65, 0.19, 0.65); barrel(hx - 2.6, hz - 2.3, 0.85, 0.4); barrel(hx - 1.9, hz - 2.6, 0.8, 1.2);
      const pots = grp(hx - 1.2, hz + 3.6, 0.3); crabPot(pots, 0, 0, 0, 0); crabPot(pots, 0.9, 0, 0.1, 0.2); crabPot(pots, 0.45, 0.56, 0.05, -0.15); coil(pots, -0.9, 0, 0.4, 0.3);
      const dry = grp(hx + 0.4, hz + 4.6, 0); for (const a of [-1, 1]) box(dry, T.beam, 0.1, 1.9, 0.1, a * 1.3, 0.95, 0); box(dry, T.beam, 2.8, 0.07, 0.07, 0, 1.82, 0); box(dry, rope, 2.6, 0.02, 0.02, 0, 1.5, 0);
      const fishM = new THREE.MeshStandardMaterial({ color: 0x8a8070, roughness: 0.6, metalness: 0.15 }); for (let i = 0; i < 9; i++) { const f = new THREE.Mesh(new THREE.SphereGeometry(0.06, 6, 5), fishM); f.scale.set(0.6, 3, 1); f.position.set(-1.1 + i * 0.27, 1.32 + rr(-0.03, 0.03), 0); f.castShadow = true; dry.add(f); }
      boat(hx + 4.5, hz - 2.5, 1.2, { flip: 1, L: 3.4 });
      for (const [nx, nz, ry] of [[SX(7) + 11, 7, 0.1], [SX(12) + 11.5, 12, -0.15]]) { const n = grp(nx, nz, ry); for (const a of [-1.6, 0, 1.6]) box(n, T.beam, 0.1, 2.1, 0.1, a, 1.05, 0, { rz: rr(-0.04, 0.04) }); box(n, T.beam, 3.5, 0.07, 0.07, 0, 2.0, 0);
        const net = new THREE.Mesh(new THREE.PlaneGeometry(3.3, 1.7, 8, 4), netM); const p = net.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin((p.getX(i) + 1.65) / 3.3 * Math.PI * 2) * 0.06 + (p.getY(i) < -0.6 ? (rnd() - 0.5) * 0.1 : 0)); net.geometry.computeVertexNormals(); net.position.set(0, 1.12, 0.03); n.add(net); const net2 = net.clone(); net2.position.set(0.3, 1.05, 0.12); net2.rotation.y = 0.05; net2.scale.set(0.8, 1.1, 1); n.add(net2);
        for (let i = 0; i < 4; i++) buoy(n, -1.4 + i * 0.95, 1.9, 0.08, 0.8); }
      const sg = grp(SX(0) + 21.5, 3.2, 0); box(sg, T.beam, 0.12, 1.8, 0.12, 0, 0.9, 0); box(sg, T.plankB, 1.1, 0.26, 0.05, -0.38, 1.55, 0.04, { rz: 0.04 }); box(sg, T.plankB, 0.9, 0.24, 0.05, 0.3, 1.2, 0.04, { rz: -0.05 }); for (const [u, yy, s] of [[-0.95, 1.55, -1], [0.78, 1.2, 1]]) box(sg, T.plankB, 0.22, 0.17, 0.05, u, yy, 0.04, { rz: s * 0.785 });
      LOG.push({ t: 'landing', x: hx, z: hz }); }
    // ---- the rocky point (north): a spine of rock out into the sea, tide pools in its lee, sea stacks offshore ----
    { const pz = -28, px = SX(pz); for (const [dx, dz, h] of [[7, -1, 1.6], [4.5, 0.6, 2.2], [2, -0.4, 2.6], [-0.5, 0.8, 2.2], [-3, -0.6, 1.7], [-5.5, 0.4, 1.3], [-8, -0.2, 0.9], [9.5, 1.8, 1.1], [5.5, -2.4, 1.0], [0.5, 2.8, 0.9], [11.5, -0.5, 0.7], [-10, 1.2, 0.6]]) rockN(px + dx + rr(-0.5, 0.5), pz + dz + rr(-0.5, 0.5), h * rr(0.85, 1.15), { sink: 0.35 });
      for (let i = 0; i < 26; i++) stone(px + rr(-9, 10), pz + rr(-5, 5), rr(0.12, 0.45)); for (const [dx, dz, r] of [[3, 4.2, 1.3], [-1.5, 4.8, 0.9], [6.5, -4.4, 1.1], [0, -4, 0.8]]) TIDEPOOLS.push([px + dx, pz + dz, r, r * 0.65]);
      for (const [x, z, h] of [[SX(-31) - 7, -31, 4.6], [SX(-26) - 10.5, -26, 3.4], [SX(-34) - 4, -34, 2.2], [SX(-21) - 6, -21, 1.6]]) { rockN(x, z, h, { sink: 0.2 }); rockN(x + h * 0.3, z + h * 0.2, h * 0.55); rockN(x - h * 0.35, z - h * 0.15, h * 0.35, { flat: 1 }); stone(x - h * 0.3, z + h * 0.35, h * 0.12); }
      // the old beacon on the dune ridge: a round stone stump on a stepped base, one side fallen in, an iron fire basket on its pole, blocks tumbled down the slope
      { const bx = SX(-41) + 24, bz = -41, bk = grp(bx, bz, 0.3); for (let i = 0; i < 10; i++) { const a = i / 10 * 6.283; box(bk, T.stoneDark, 1.5, 0.36, 0.7, Math.cos(a) * 2.3, 0.18, Math.sin(a) * 2.3, { ry: -a + Math.PI / 2 }); }
        for (let c = 0; c < 5; c++) for (let i = 0; i < 12; i++) { const a = (i + (c % 2) * 0.5) / 12 * 6.283, hgt = 5 - 3.6 * Math.exp(-(((a - 2.2 + 6.283) % 6.283 - 3.1) ** 2) / 0.5) - (i * 7 % 3) * 0.3; if (c + 0.5 > hgt) continue;
          box(bk, (i + c) % 3 ? T.stone : T.stoneDark, 0.92, 0.42, 0.5, Math.cos(a) * 1.55, 0.36 + c * 0.44 + 0.21, Math.sin(a) * 1.55, { ry: -a + Math.PI / 2 + rr(-0.05, 0.05) }); }
        const coal = new THREE.Mesh(new THREE.CircleGeometry(1.3, 14), T.coal); coal.rotation.x = -Math.PI / 2; coal.position.y = 0.4; bk.add(coal);
        cyl(bk, T.iron, 0.06, 0.07, 3.2, 0.2, 1.9, -0.2, { seg: 6 }); for (let i = 0; i < 8; i++) { const a = i / 8 * 6.283; box(bk, T.iron, 0.03, 0.55, 0.03, 0.2 + Math.cos(a) * 0.32, 3.55, -0.2 + Math.sin(a) * 0.32, { rx: Math.sin(a) * 0.3, rz: -Math.cos(a) * 0.3 }); }
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.03, 5, 14), T.iron); ring.rotation.x = Math.PI / 2; ring.position.set(0.2, 3.8, -0.2); bk.add(ring); const ash = new THREE.Mesh(new THREE.SphereGeometry(0.25, 8, 6), T.coal); ash.scale.y = 0.5; ash.position.set(0.2, 3.35, -0.2); bk.add(ash);
        for (let i = 0; i < 11; i++) { const a = rr(2.6, 3.9), r = rr(2.6, 5.2), x = bx + Math.cos(a + 0.3) * r, z = bz + Math.sin(a + 0.3) * r, g = grp(x, z, rnd() * 6); box(g, rnd() < 0.5 ? T.stone : T.stoneDark, 0.92, 0.42, 0.5, 0, 0.15, 0, { rx: rr(-0.35, 0.35), rz: rr(-0.3, 0.3) }); AO.push([x, z, 0.7, 0.5, 0.35]); }
        for (let i = 0; i < 9; i++) stone(bx + rr(-4, 4), bz + rr(-4, 4), rr(0.12, 0.3)); AO.push([bx, bz, 2.9, 2.6, 0.45]); LOG.push({ t: 'beacon', x: bx, z: bz }); } }
    // ---- gull pilings: the stumps of an older pier walking out into the water ----
    for (let i = 0; i < 9; i++) { const z = 19.5 + rr(-0.3, 0.3) + (i % 2) * 1.6, x = SX(z) + 2 - i * 1.9; post(x, z, rr(0.7, 1.9) * (i > 6 ? 0.6 : 1), 0.15, driftDk, rr(-0.12, 0.12)); }
    // ---- the wreck in the cove (south): a coaster's hull heeled on the sand, ribs bare on the sea side, mast down, cargo strewn up the beach ----
    { const wz = 35, wx = SX(wz) + 4.5, g = grp(wx, wz, Math.PI / 2 + 0.22), hull = new THREE.Group(); hull.rotation.x = 0.3; hull.position.y = -0.55; g.add(hull); const L = 12, B = 3.8;
      // local frame: x = length (bow +x, to the north), +z = the land side, rolled down into the sand; -z = the sea side, up in the air, planking torn off to the ribs
      const kk = u => 1 - Math.pow(Math.min(1, Math.abs(u) / (L / 2)), 2.2), half = u => B / 2 * (0.1 + 0.9 * kk(u)), top = u => 2.0 + 0.7 * (1 - kk(u)) * (u > 0 ? 1.3 : 0.7);
      const hullM = MAT(planks([96, 80, 62], { bh: 0.24 }), { side: THREE.DoubleSide }), NS = 30, NR = 12;
      for (const sg of [-1, 1]) { const pos = [], uv = [], idx = [];
        for (let i = 0; i <= NS; i++) { const u = -L / 2 + L * i / NS, am = (sg > 0 ? 1 : (0.38 + 0.3 * vn(i * 0.55 + 3, 7) + (i % 4 === 1 ? -0.12 : 0))) * Math.PI / 2; let arc = 0, py = 0, pz = 0;
          for (let j = 0; j <= NR; j++) { const a = am * j / NR, y = 0.15 + (1 - Math.cos(a)) * top(u), z = sg * Math.sin(a) * half(u); if (j) arc += Math.hypot(y - py, z - pz); py = y; pz = z; pos.push(u, y, z); uv.push((u + L / 2) / 4, arc / 4); } }
        for (let i = 0; i < NS; i++) for (let j = 0; j < NR; j++) { const a = i * (NR + 1) + j, b = a + NR + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
        const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx); geo.computeVertexNormals(); const m = new THREE.Mesh(geo, hullM); m.castShadow = m.receiveShadow = true; hull.add(m); }
      // keel, stem and sternpost, a rail along the land side's gunwale
      box(hull, T.beam, L + 0.4, 0.3, 0.34, 0, 0.1, 0); box(hull, T.beam, 0.3, 3.6, 0.32, L / 2 + 0.35, 1.7, 0, { rz: -0.32 }); box(hull, T.beam, 0.34, 3.0, 0.32, -L / 2 - 0.1, 1.5, 0, { rz: 0.1 });
      for (let i = 0; i < 12; i++) { const u0 = -L / 2 + 0.3 + i * (L - 0.6) / 12, u1 = u0 + (L - 0.6) / 12, y0 = 0.15 + top(u0), y1 = 0.15 + top(u1), z0 = half(u0), z1 = half(u1); box(hull, T.beam, Math.hypot(u1 - u0, z1 - z0, y1 - y0) + 0.05, 0.14, 0.16, (u0 + u1) / 2, (y0 + y1) / 2 + 0.05, (z0 + z1) / 2, { ry: -Math.atan2(z1 - z0, u1 - u0), rz: Math.atan2(y1 - y0, u1 - u0) }); }
      // ribs: inside the planking, bare and snapped off where the sea side is torn open
      for (let i = 0; i < 15; i++) { const u = -L / 2 + 0.8 + i * (L - 1.6) / 14, h0 = half(u) * 0.93, t0 = top(u) * 0.96;
        for (const sg of [-1, 1]) { const broken = sg < 0 ? (i % 3 === 0 ? 1 : rr(0.45, 0.9)) : 1; for (let s = 0; s < 5; s++) { if ((s + 1) / 5 > broken + 0.01) break; const a0 = s / 5 * Math.PI / 2, a1 = (s + 1) / 5 * Math.PI / 2, y0 = 0.2 + (1 - Math.cos(a0)) * t0, y1 = 0.2 + (1 - Math.cos(a1)) * t0, z0 = Math.sin(a0) * h0, z1 = Math.sin(a1) * h0, Ls = Math.hypot(y1 - y0, z1 - z0);
            box(hull, T.beam, 0.16, Ls + 0.05, 0.13, u, (y0 + y1) / 2, sg * (z0 + z1) / 2, { rx: -sg * Math.atan2(z1 - z0, y1 - y0) }); } } }
      // deck beams across the top, a few still carrying boards; one section collapsed into the hold
      for (let i = 0; i < 6; i++) { const u = -3.8 + i * 1.6, y = 0.12 + top(u) * 0.97, w = half(u) * 2 * (i === 2 || i === 4 ? 0.55 : 1); box(hull, T.beam, 0.18, 0.16, w, u, y, half(u) - w / 2, {}); if (i < 3) for (let k = 0; k < 4; k++) box(hull, k === 2 ? driftDk : T.plankB, 1.6, 0.05, 0.26, u + 0.8, y + 0.1, half(u) - 0.25 - k * 0.34, {}); }
      box(hull, T.plankB, 2.4, 0.05, 1.6, 2.6, 1.3, 0.2, { rz: -0.45, rx: 0.15 }); box(hull, T.beam, 0.18, 0.16, 2.2, 3.3, 1.1, 0.1, { rz: -0.5 });
      // sand drifted up against the buried side and round the ends
      for (let i = 0; i < 9; i++) { const u = -L / 2 - 0.5 + i * (L + 1) / 8, m = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), sandM); m.scale.set(rr(1.4, 2.0), rr(0.3, 0.5), rr(0.9, 1.3)); m.position.set(u, -0.05, half(u) * 0.9 + 0.7); m.receiveShadow = true; m.castShadow = true; g.add(m); }
      const mast = cyl(g, T.beam, 0.13, 0.17, 8.5, -1.5, 0.3, 5.0, { rx: Math.PI / 2 + 0.06, rz: 0.12, seg: 10 }); cyl(g, T.beam, 0.08, 0.09, 4.4, 0.9, 0.26, 7.6, { rz: Math.PI / 2 + 0.05, seg: 8 }); box(g, rope, 0.025, 0.025, 4.2, -0.8, 0.5, 2.6, { rx: 0.25, ry: 0.3 });
      const sail = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 3.0, 10, 6), T.clothC); const sp = sail.geometry.attributes.position; for (let i = 0; i < sp.count; i++) { const X = sp.getX(i), Y = sp.getY(i); sp.setZ(i, Math.max(0, Math.sin((X + 2.1) * 1.3) * 0.22 + (1.5 - Y) * 0.12 + Math.cos(Y * 2 + X) * 0.08)); } sail.geometry.computeVertexNormals(); sail.rotation.x = -Math.PI / 2; sail.position.set(0.2, 0.06, 6.9); sail.rotation.z = -0.25; sail.castShadow = sail.receiveShadow = true; g.add(sail);
      coil(g, 3.4, 0, 3.0, 0.32); for (let i = 0; i < 7; i++) box(g, rnd() < 0.5 ? driftDk : T.plankA, rr(1.2, 2.6), 0.05, 0.24, rr(-5, 6), 0.03, rr(3.2, 5.2) + (i % 2) * 2.4, { ry: rr(-1.2, 1.2) });
      AO.push([wx, wz, 4, 7, 0.5]); for (let i = 0; i < 18; i++) stone(wx + rr(-7, 7), wz + rr(-5, 5), rr(0.08, 0.26));
      crate(wx + 6.5, wz - 4.5, 0.62, 0.5); crate(wx + 9.2, wz - 1.2, 0.55, 1.2, 0); barrel(wx + 7.8, wz - 3.1, 0.85, 1.4); const lb = grp(wx + 10.5, wz + 2.5, 0.8); cyl(lb, T.plankV, 0.28, 0.3, 0.9, 0, 0.3, 0, { rz: Math.PI / 2, seg: 12 });
      const an = grp(wx - 1, wz + 5.2, 1.1); cyl(an, T.iron, 0.07, 0.07, 1.9, 0, 0.35, 0, { rz: 1.2 }); const arm = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.07, 6, 12, Math.PI), T.iron); arm.position.set(-0.75, 0.05, 0); arm.rotation.set(Math.PI / 2 - 0.1, 0, Math.PI / 2 + 1.2); arm.castShadow = true; an.add(arm); const ring = new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.035, 6, 12), T.iron); ring.position.set(0.95, 0.72, 0); ring.rotation.y = 0.4; an.add(ring);
      LOG.push({ t: 'wreck', x: wx, z: wz }); }
    // ---- turtle nesting beach: low mounds of turned sand above the tide line ----
    for (const [dz, dx] of [[0, 0], [2.4, 1.6], [-1.8, 2.8], [4.2, -0.6]]) { const z = 54 + dz, x = SX(z) + 10 + dx, m = new THREE.Mesh(new THREE.SphereGeometry(0.75, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), sandM); m.scale.set(1.1, 0.28, 0.9); m.position.set(x, -0.02, z); m.receiveShadow = m.castShadow = true; G.add(m); NESTS.push([x, z]); AO.push([x, z, 0.9, 0.8, 0.2]); }
    // ---- driftwood up the beach, sand fences across the dunes, rocks and pebbles ----
    for (let i = 0; i < 16; i++) { const z = rr(GZ0 + 6, GZ1 - 6); if (Math.abs(z - LZ) < 7 || Math.abs(z - 35) < 8) continue; const x = SX(z) + rr(3.2, 9); driftLog(x, z, rr(-0.9, 0.9) + Math.PI / 2, rr(1.6, 3.6), rnd() < 0.3); }
    for (const [za, zb] of [[-18, -9], [16, 27], [62, 74]]) { let pz = za; while (pz < zb) { const x = SX(pz) + 21 + Math.sin(pz * 0.4) * 0.6, g = grp(x, pz, 0); box(g, driftDk, 0.07, rr(0.6, 0.95), 0.07, 0, 0.32, 0, { rz: rr(-0.15, 0.15), rx: rr(-0.1, 0.1) }); if (pz + 0.6 < zb) box(g, rope, 0.012, 0.012, 0.6, 0, 0.55, 0.3); pz += 0.6; } }
    for (let i = 0; i < 26; i++) { const z = rr(GZ0 + 4, GZ1 - 4), x = SX(z) + rr(-1.5, 16); if (Math.abs(z + 28) < 9) continue; stone(x, z, rr(0.08, 0.32)); }
    // ---- the wood edge behind the dunes: wind-stunted pines leaning inland, gorse-like scrub in drifts, thinning toward the sand ----
    for (const [x, z] of scatter(46, GX0 + 4, COASTX + 4, GZ0 + 3, GZ1 - 3, 3.2, (x, z) => { const d = cd(x, z); return d < 21 || d > 36 ? 0 : sstep(21, 33, d) * (fbm(x * 0.09 + 30, z * 0.09, 3) > 0.48 ? 1 : 0.12); })) {
      const h = rr(1.8, 3.6) * (0.6 + 0.4 * sstep(21, 34, cd(x, z))), t = nature(rnd() < 0.7 ? 'Pine_1' : 'Pine_2', x, z, h, rnd() * 6); t.rotation.z = rr(0.08, 0.2); t.rotation.x = rr(-0.06, 0.06); AO.push([x, z, 0.9, 0.8, 0.35]); }
    for (const [x, z] of scatter(90, GX0 + 4, COASTX + 4, GZ0 + 3, GZ1 - 3, 1.4, (x, z) => { const d = cd(x, z); return d < 17 || d > 36 ? 0 : sstep(17, 28, d) * fbm(x * 0.11 + 12, z * 0.11, 3); }))
      nature(rnd() < 0.75 ? 'Bush_Common' : 'Bush_Common_Flowers', x, z, rr(0.5, 1.0), rnd() * 6);
    // ---- marram grass: pale, wind-combed clumps thickening up the dunes, thin on the beach ----
    const MAR = [[0.46, 0.46, 0.26], [0.52, 0.5, 0.3], [0.4, 0.42, 0.22], [0.56, 0.52, 0.34]];
    let mg = 0; for (let k = 0; k < 30000 && mg < 1300; k++) { const z = rr(GZ0 + 2, GZ1 - 2), x = rr(GX0 + 2, COASTX), d = cd(x, z); if (d < 7 || d > 30) continue; if (rnd() > sstep(8, 24, d) * 0.9 + 0.04) continue; const cr = fbm(x * 0.16 + 4, z * 0.16, 3); if (cr < 0.47 && rnd() > 0.06) continue;
      const cnt = cr > 0.55 ? 4 + (rnd() * 6 | 0) : 1 + (rnd() * 2 | 0); for (let j = 0; j < cnt; j++) tuft(x + rr(-0.5, 0.5), z + rr(-0.4, 0.4), rr(0.35, 0.75), { pal: MAR[(rnd() * 4) | 0], lean: 1.4, spread: rr(1, 2), n: 10 + (rnd() * 14 | 0) }); mg++; }
    for (let k = 0; k < 220; k++) { const z = rr(GZ0 + 2, GZ1 - 2), x = rr(GX0 + 2, COASTX), d = cd(x, z); if (d < 9 || d > 24) continue; tuft(x, z, rr(0.14, 0.24), { pal: [0.36, 0.42, 0.38], spread: 3.2, lean: 2.2, n: 30 }); if (rnd() < 0.4) tuft(x + 0.2, z + 0.1, 0.2, { pal: [0.36, 0.42, 0.38], spread: 2.5, lean: 2, n: 14, flower: 1 }); }
  });

  // ---------- 언덕 목초지 (Lv1~5, 들양·들여우·늙은 숫양, 비선공): rolling sheep hills east of the east gate ----------
  //   Everything here grows out of one height field (never rendered as geometry: the game is 2D, so the relief is painted as light and shade):
  //   sun-facing slopes lighter and drier, hollows darker and lush, crests short and flowery, steep banks worn to soil with sheep terracettes along the contours.
  //   A brook winds down the valley floor into a reedy pond; dry-stone walls bend round the hills, half fallen; a sheepfold and the shepherd's shelter sit
  //   on a shelf above the ford; granite tors crown the hilltops; lone oaks on the slopes, a copse round the pond, the wood thickening onto the far ridge.
  const PX0 = 56, BX = z => 101 + 6 * Math.sin(z * 0.045 + 0.6) + 3 * Math.sin(z * 0.12) + 1.2 * Math.sin(z * 0.31 + 2), BW = z => 0.42 + 0.5 * vn(z * 0.16, 11) * vn(z * 0.05 + 3, 2);
  const POND = { x: BX(42) + 1.5, z: 42, rx: 7.5, rz: 5.2 }, pondR = (x, z) => { const a = Math.atan2((z - POND.z) / POND.rz, (x - POND.x) / POND.rx); return Math.hypot((x - POND.x) / POND.rx, (z - POND.z) / POND.rz) / (1 + 0.16 * Math.sin(a * 3 + 1) + 0.09 * Math.sin(a * 5 + 2.5)); };
  const HILLS = [[118, -32, 4, 13], [121, 21, 3.5, 11], [78, -40, 2.2, 9], [84, 34, 1.8, 10]], FOLD = { x: 110, z: -19, r: 4.5 }, FORD = { x: BX(-8.7), z: -8.7 }, STEPS = { x: BX(18), z: 18 };
  const relief = x => sstep(PX0 - 2, PX0 + 16, x);
  const Hraw = (x, z) => { let h = 6.5 * fbm(x * 0.021 + 3, z * 0.021 + 1, 4) + 2.0 * fbm(x * 0.07 + 9, z * 0.07 + 5, 3) + 4 * sstep(88, 128, x) - 2.8 * Math.exp(-(((x - BX(z)) / 6.5) ** 2)) - 2.2 * Math.exp(-((pondR(x, z) / 1.6) ** 2));
    for (const [hx, hz, a, r] of HILLS) h += a * Math.exp(-((x - hx) ** 2 + (z - hz) ** 2) / (r * r)); h -= 0.9 * Math.exp(-((x - FOLD.x) ** 2 + (z - FOLD.z) ** 2) / 49); return h * relief(x); };
  // the field sampled on a 0.5 m grid (and a 6 m blur of it for hollow / crest), read back bilinearly
  const HG = { x0: PX0 - 6, z0: GZ0 - 2, s: 0.5 }; HG.nx = Math.ceil((GX1 + 2 - HG.x0) / HG.s) + 1; HG.nz = Math.ceil((GZ1 + 2 - HG.z0) / HG.s) + 1; HG.h = new Float32Array(HG.nx * HG.nz); HG.b = new Float32Array(HG.nx * HG.nz);
  for (let j = 0; j < HG.nz; j++) for (let i = 0; i < HG.nx; i++) HG.h[j * HG.nx + i] = Hraw(HG.x0 + i * HG.s, HG.z0 + j * HG.s);
  { const R2 = 12, tmp = new Float32Array(HG.h.length); for (let j = 0; j < HG.nz; j++) { let a = 0; for (let i = -R2; i <= R2; i++) a += HG.h[j * HG.nx + Math.max(0, Math.min(HG.nx - 1, i))]; for (let i = 0; i < HG.nx; i++) { tmp[j * HG.nx + i] = a / (2 * R2 + 1); a += HG.h[j * HG.nx + Math.min(HG.nx - 1, i + R2 + 1)] - HG.h[j * HG.nx + Math.max(0, i - R2)]; } }
    for (let i = 0; i < HG.nx; i++) { let a = 0; for (let j = -R2; j <= R2; j++) a += tmp[Math.max(0, Math.min(HG.nz - 1, j)) * HG.nx + i]; for (let j = 0; j < HG.nz; j++) { HG.b[j * HG.nx + i] = a / (2 * R2 + 1); a += tmp[Math.min(HG.nz - 1, j + R2 + 1) * HG.nx + i] - tmp[Math.max(0, j - R2) * HG.nx + i]; } } }
  const hs = (A, x, z) => { const fx = Math.max(0, Math.min(HG.nx - 1.001, (x - HG.x0) / HG.s)), fz = Math.max(0, Math.min(HG.nz - 1.001, (z - HG.z0) / HG.s)), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, o = j * HG.nx + i; return (A[o] * (1 - u) + A[o + 1] * u) * (1 - v) + (A[o + HG.nx] * (1 - u) + A[o + HG.nx + 1] * u) * v; };
  const H = (x, z) => hs(HG.h, x, z), CURV = (x, z) => hs(HG.h, x, z) - hs(HG.b, x, z), GRAD = (x, z) => [(H(x + 0.5, z) - H(x - 0.5, z)), (H(x, z + 0.5) - H(x, z - 0.5))];
  const LIT = (() => { const v = [-112, 176, 96], l = Math.hypot(...v); return v.map(a => a / l); })();
  const brookDist = (x, z) => Math.abs(x - BX(z)) * 0.93, inWater = (x, z, m) => x > PX0 && (brookDist(x, z) < BW(z) + (m || 0) || pondR(x, z) < 1 + (m || 0) / 6);
  const pastNoTree = (x, z) => x > PX0 + 2 + (fbm(x * 0.1 + 2, z * 0.1 + 6, 3) - 0.5) * 18;   // the pasture places its own trees; the town's wood gives out raggedly
  BIOME.noTree = (x, z) => coastNoTree(x, z) || pastNoTree(x, z);
  { const coastNoGrass = BIOME.noGrass; BIOME.noGrass = (x, z) => coastNoGrass(x, z) || inWater(x, z, 0.3) || Math.hypot(x - FOLD.x, z - FOLD.z) < FOLD.r - 0.4; }
  // the brook and pond are deep enough to stop you; the plank bridge on the path and the stepping stones cross them
  { const L = [], Rt = []; for (let z = GZ0 - 2; z <= GZ1 + 2; z += 1) { const hw = Math.max(0.7, BW(z) + 0.05); L.push([BX(z) - hw, z]); Rt.unshift([BX(z) + hw, z]); } BLOCK.push(L.concat(Rt));
    const P = []; for (let a = 0; a < 6.283; a += 0.2) { let r = 1; for (let k = 0; k < 30 && pondR(POND.x + Math.cos(a) * POND.rx * r, POND.z + Math.sin(a) * POND.rz * r) > 0.9; k++) r *= 0.97; P.push([POND.x + Math.cos(a) * POND.rx * r, POND.z + Math.sin(a) * POND.rz * r]); } BLOCK.push(P);
    UNBLOCK.push([[FORD.x - 2.2, FORD.z - 0.75], [FORD.x + 2.2, FORD.z - 0.75], [FORD.x + 2.2, FORD.z + 0.75], [FORD.x - 2.2, FORD.z + 0.75]], [[STEPS.x - 1.8, STEPS.z - 0.6], [STEPS.x + 1.8, STEPS.z - 0.6], [STEPS.x + 1.8, STEPS.z + 0.6], [STEPS.x - 1.8, STEPS.z + 0.6]]); }

  BIOME.paint.push((c, E) => { const { TP, TW, TH, tx, tz, wx, wz } = E, x0 = Math.max(0, Math.floor(tx(PX0 - 3))); if (x0 >= TW) return; const w = TW - x0;
    const id = c.getImageData(x0, 0, w, TH), A = id.data, DRY = [150, 146, 92], LUSH = [62, 88, 40], SOIL = [116, 96, 68], MUD = [86, 72, 52];
    for (let y = 0; y < TH; y++) { const Z = wz(y), bxz = BX(Z), bw = BW(Z); for (let x = 0; x < w; x++) { const X = wx(x + x0), o = (y * w + x) * 4, rel = relief(X); if (rel <= 0) continue;
      const h = H(X, Z), [gx, gz] = GRAD(X, Z), ex = 1.5, nx = -gx * ex, nz = -gz * ex, nl = Math.hypot(nx, 1, nz), sh = (nx * LIT[0] + LIT[1] + nz * LIT[2]) / nl / LIT[1], slope = Math.hypot(gx, gz), cv = CURV(X, Z);
      let r = A[o], g = A[o + 1], b = A[o + 2]; const m = 1 + (sh - 1) * 1.1 - Math.max(0, -cv - 0.4) * 0.08; r *= m; g *= m; b *= m;
      // dry crests and sunny banks, lush hollows: tinted, not replaced, so the turf texture underneath survives
      const dry = Math.min(1, sstep(0.05, 0.9, cv) * 0.75 + sstep(1.04, 1.18, sh) * 0.35) * rel, lush = sstep(-0.15, -1.0, cv) * rel, n1 = fbm(X * 0.3 + 4, Z * 0.3, 3);
      const t1 = dry * 0.3, t2 = lush * 0.32; r += (DRY[0] * m - r) * t1 + (LUSH[0] * m - r) * t2; g += (DRY[1] * m - g) * t1 + (LUSH[1] * m - g) * t2; b += (DRY[2] * m - b) * t1 + (LUSH[2] * m - b) * t2;
      // steep banks: turf broken to soil in pockets, and terracettes, the little steps sheep wear along the contour
      if (slope > 0.22) { const st = sstep(0.3, 0.62, slope) * (n1 > 0.47 ? 1 : 0.25) * 0.55 * rel; r += (SOIL[0] * m - r) * st; g += (SOIL[1] * m - g) * st; b += (SOIL[2] * m - b) * st;
        const tc = Math.sin(h * 10 + fbm(X * 0.2, Z * 0.2 + 3, 2) * 3), tw = sstep(0.22, 0.4, slope) * (1 - sstep(0.7, 0.9, slope)) * rel; if (tc > 0.8) { const k = 1 - 0.13 * tw; r *= k; g *= k; b *= k; } else if (tc > 0.55) { const k = 1 + 0.05 * tw; r *= k; g *= k; b *= k; } }
      // the brook: mud banks, clear brown-green water darkening to the middle of the channel, sky glints on the riffles
      const bd = Math.abs(X - bxz) * 0.93; if (bd < bw + 1.1) { if (bd > bw) { const k = (1 - (bd - bw) / 1.1) * 0.85; r += (MUD[0] - r) * k; g += (MUD[1] - g) * k; b += (MUD[2] - b) * k; }
        else { const dp = sstep(0, 0.8, 1 - bd / bw), ed = 1 - sstep(0, 0.22, 1 - bd / bw), gl = vn(X * 4, Z * 1.6 + X * 0.5) > 0.82 ? 0.22 * (1.2 - bw) : 0, wc = [76 - 42 * dp, 82 - 32 * dp, 62 - 16 * dp].map((v, i) => v + ([MUD[0], MUD[1], MUD[2]][i] - v) * ed * 0.6); r = wc[0] + (170 - wc[0]) * gl; g = wc[1] + (182 - wc[1]) * gl; b = wc[2] + (172 - wc[2]) * gl; } }
      // the pond: a muddy trodden rim, shallows over silt, still dark water, a sky sheen across the middle
      const pr = pondR(X, Z); if (pr < 1.14) { if (pr > 1) { const k = (1.14 - pr) / 0.14 * 0.85; r += (MUD[0] - r) * k; g += (MUD[1] - g) * k; b += (MUD[2] - b) * k; }
        else { const dp = sstep(1, 0.25, pr), sk = Math.max(0, fbm(X * 0.25 + 1, Z * 0.9, 3) - 0.55) * 1.4 * dp; r = 74 - 44 * dp + 110 * sk; g = 86 - 38 * dp + 108 * sk; b = 70 - 18 * dp + 104 * sk; } }
      A[o] = r; A[o + 1] = g; A[o + 2] = b; } }
    c.putImageData(id, x0, 0);
    const P = (X, Z) => [tx(X), tz(Z)];
    // wildflower drifts: buttercup and clover in the lush ground, thyme and harebell on the dry crests; dense in the heart of a drift, a few strays around it
    for (let i = 0; i < 90000 * E.AF; i++) { const X = rr(PX0 + 4, GX1 - 1), Z = rr(GZ0 + 1, GZ1 - 1), f = fbm(X * 0.09 + 50, Z * 0.09, 3); if (rnd() > sstep(0.5, 0.66, f) || inWater(X, Z, 0.8)) continue;
      const dry = CURV(X, Z) > 0.2, col = dry ? (rnd() < 0.6 ? [156, 112, 168] : [120, 132, 196]) : (rnd() < 0.55 ? [226, 200, 64] : [232, 232, 222]), [px, py] = P(X, Z), s = TP * rr(0.025, 0.05);
      c.fillStyle = `rgba(${col},${rr(0.7, 1)})`; c.beginPath(); c.arc(px, py, s, 0, 7); c.fill(); }
    // sheep tracks: thin worn lines that follow the contours across the slopes, then fade out
    for (let k = 0; k < 80 * E.AF; k++) { let X = rr(PX0 + 8, GX1 - 4), Z = rr(GZ0 + 4, GZ1 - 4); const [g0x, g0z] = GRAD(X, Z); if (Math.hypot(g0x, g0z) < 0.1 || inWater(X, Z, 1)) continue; let sg = rnd() < 0.5 ? 1 : -1, n = 60 + (rnd() * 120 | 0);
      c.lineCap = 'round'; for (let s = 0; s < n; s++) { const [gx, gz] = GRAD(X, Z), gl = Math.hypot(gx, gz) || 1, dx = -gz / gl * sg, dz = gx / gl * sg, X2 = X + dx * 0.3 + rr(-0.04, 0.04), Z2 = Z + dz * 0.3 + rr(-0.04, 0.04); if (inWater(X2, Z2, 0.6)) break;
        const a = 0.3 * Math.sin(Math.PI * s / n); c.strokeStyle = `rgba(118,100,70,${a})`; c.lineWidth = TP * 0.2; const [p1, q1] = P(X, Z), [p2, q2] = P(X2, Z2); c.beginPath(); c.moveTo(p1, q1); c.lineTo(p2, q2); c.stroke(); X = X2; Z = Z2; } }
    // the fold floor: trampled earth and dung, greener at the wall foot
    { const [px, py] = P(FOLD.x, FOLD.z), g = c.createRadialGradient(px, py, 0, px, py, FOLD.r * TP); g.addColorStop(0, 'rgba(96,80,54,0.85)'); g.addColorStop(0.75, 'rgba(104,92,60,0.6)'); g.addColorStop(1, 'rgba(90,100,50,0)'); c.fillStyle = g; c.beginPath(); c.arc(px, py, FOLD.r * TP, 0, 7); c.fill();
      for (let i = 0; i < 260; i++) { const a = rnd() * 6.283, rr2 = Math.sqrt(rnd()) * FOLD.r * 0.9, [qx, qy] = P(FOLD.x + Math.cos(a) * rr2, FOLD.z + Math.sin(a) * rr2); c.fillStyle = `rgba(${rnd() < 0.5 ? '58,46,30' : '140,124,90'},${rr(0.3, 0.6)})`; c.beginPath(); c.ellipse(qx, qy, TP * rr(0.04, 0.12), TP * rr(0.03, 0.08), rnd() * 3, 0, 7); c.fill(); } }
    // lily pads on the still water, a scum of duckweed in the lee
    for (let i = 0; i < 70; i++) { const a = rnd() * 6.283, rr2 = rr(0.45, 0.92), X = POND.x + Math.cos(a) * POND.rx * rr2, Z = POND.z + Math.sin(a) * POND.rz * rr2; if (pondR(X, Z) > 0.93) continue; const [px, py] = P(X, Z), s = TP * rr(0.12, 0.24);
      c.fillStyle = `rgba(${rnd() < 0.8 ? '62,96,46' : '84,110,52'},0.92)`; c.beginPath(); c.arc(px, py, s, 0.3, 6.1); c.lineTo(px, py); c.fill(); if (rnd() < 0.12) { c.fillStyle = 'rgba(236,226,232,0.95)'; c.beginPath(); c.arc(px + s * 0.2, py - s * 0.2, s * 0.35, 0, 7); c.fill(); } }
  });

  zoneRng(5151, () => {
    const mossM = MAT(stones([96, 104, 84]), { bumpScale: 0.06 }), dryM = [T.stone, T.stone, T.stoneDark, mossM], grp = (x, z, ry) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; G.add(g); return g; };
    const hidden = new THREE.MeshBasicMaterial({ visible: false });
    // ---- dry-stone walls: rough courses of field stone, coping stones on edge, whole lengths fallen to a low rubble line; gaps for the path and the brook ----
    function dryWall(ctrl, sd) { const pts = []; for (let i = 0; i + 1 < ctrl.length; i++) { const [ax, az] = ctrl[i], [bx, bz] = ctrl[i + 1], L = Math.hypot(bx - ax, bz - az), n = Math.ceil(L / 0.45); for (let k = 0; k < n; k++) { const t = k / n; pts.push([ax + (bx - ax) * t + (fbm((pts.length) * 0.05 + sd, 3.3, 2) - 0.5) * 1.4, az + (bz - az) * t + (fbm(7.1, pts.length * 0.05 + sd, 2) - 0.5) * 1.4]); } }
      let g = null, gs = null, gn = 0; for (let i = 0; i + 1 < pts.length; i++) { const [x, z] = pts[i], [x2, z2] = pts[i + 1], ry = -Math.atan2(z2 - z, x2 - x), cl = fbm(i * 0.04 + sd * 3, 1.7, 3);
        if (roadGap(x, z) < 1.4 || inWater(x, z, 2.2) || Math.hypot(x - FOLD.x, z - FOLD.z) < FOLD.r + 2) { g = null; continue; }
        if (!g || gn > 7) { g = grp(x, z, 0); gs = []; gn = 0; } gn++; const lx = x - g.position.x, lz = z - g.position.z, fallen = cl < 0.4, hgt = fallen ? 0.22 : 0.5 + 0.35 * sstep(0.42, 0.72, cl) + rr(-0.06, 0.06), nc = Math.max(1, Math.round(hgt / 0.24));
        for (let cI = 0; cI < nc; cI++) for (const off of [-0.16, 0.16]) { if (cI === nc - 1 && off > 0 && nc > 1) continue; if (rnd() < 0.06) continue; const w = rr(0.22, 0.58) * (1 - cI * 0.08), hh = rr(0.13, 0.3); box(g, dryM[(rnd() * 4) | 0], w, hh, rr(0.24, 0.34), lx + Math.cos(ry) * rr(-0.05, 0.05) + Math.sin(ry) * off * (nc > 1 ? 1 : 0.5), cI * 0.23 + hh / 2, lz - Math.sin(ry) * rr(-0.05, 0.05) + Math.cos(ry) * off * (nc > 1 ? 1 : 0.5), { ry: ry + rr(-0.2, 0.2), rx: rr(-0.08, 0.08), rz: rr(-0.08, 0.08) }); }
        if (!fallen) { box(g, dryM[(rnd() * 4) | 0], 0.12, rr(0.28, 0.4), rr(0.3, 0.4), lx, nc * 0.23 + 0.13, lz, { ry: ry + Math.PI / 2 + rr(-0.15, 0.15), rz: rr(-0.2, 0.2) }); box(g, hidden, 0.5, 0.9, 0.7, lx, 0.45, lz, { ry, cast: false }); }
        else if (rnd() < 0.5) { const s2 = rr(-1, 1) > 0 ? 1 : -1; box(g, dryM[(rnd() * 4) | 0], rr(0.3, 0.45), rr(0.16, 0.24), rr(0.24, 0.32), lx + Math.sin(ry) * s2 * rr(0.5, 1.1), 0.08, lz + Math.cos(ry) * s2 * rr(0.5, 1.1), { ry: rnd() * 3, rx: rr(-0.3, 0.3) }); }
        AO.push([x, z, 0.5, 0.5, fallen ? 0.2 : 0.32]); SOLID.push([x, z, 0.5]); if (rnd() < 0.7) for (const s3 of [-1, 1]) if (rnd() < 0.6) tuft(x + Math.sin(ry) * s3 * rr(0.3, 0.45), z + Math.cos(ry) * s3 * rr(0.3, 0.45), rr(0.2, 0.42), { spread: 1.3 });
        // hedgerow: hawthorn and bramble rooted along the downhill foot of the standing wall, in runs
        if (!fallen && fbm(i * 0.07 + sd, 9.1, 2) > 0.55 && rnd() < 0.35) { const [gx, gz] = GRAD(x, z), gl = Math.hypot(gx, gz) || 1; nature(rnd() < 0.8 ? 'Bush_Common' : 'Bush_Common_Flowers', x - gx / gl * 0.9, z - gz / gl * 0.9, rr(0.7, 1.3), rnd() * 6); } } }
    dryWall([[63, -49], [69, -44.5], [74, -39], [80, -36.5], [85.5, -31.5], [90, -29.5], [94, -24.5], [96.5, -21.5]], 1.3); dryWall([[65, 11], [70, 14], [75.5, 13.8], [80, 11.5], [85, 12.6], [90, 10], [95, 9.8], [98.5, 7.8]], 4.1); dryWall([[104.5, 32], [109, 28.5], [114, 28], [118.5, 30.5], [123, 30], [127, 34]], 8.7); dryWall([[69, 51], [73, 56.5], [78.5, 59], [83, 63.5], [88, 64.5], [92, 70]], 12.2);
    // ---- the sheepfold: a ring of dry stone with a gap toward the ford, a hay rack and a stone trough inside, a lone oak shading it ----
    { const g0 = Math.atan2(FORD.z - FOLD.z, FORD.x - FOLD.x); let g = null;
      for (let a = 0; a < 6.283; a += 0.12) { const da = Math.atan2(Math.sin(a - g0), Math.cos(a - g0)); if (Math.abs(da) < 0.26) continue; const x = FOLD.x + Math.cos(a) * FOLD.r, z = FOLD.z + Math.sin(a) * FOLD.r, ry = -a + Math.PI / 2; if (!g || Math.round(a / 0.12) % 8 === 0) g = grp(x, z, 0); const lx = x - g.position.x, lz = z - g.position.z, low = Math.abs(da) > 2.6 && Math.abs(da) < 2.9;
        for (let cI = 0; cI < (low ? 1 : 3); cI++) box(g, dryM[(rnd() * 4) | 0], rr(0.42, 0.6), rr(0.18, 0.25), rr(0.3, 0.38), lx, cI * 0.23 + 0.11, lz, { ry: ry + rr(-0.15, 0.15), rz: rr(-0.06, 0.06) });
        if (!low) { box(g, dryM[(rnd() * 4) | 0], 0.12, 0.34, 0.36, lx, 0.82, lz, { ry: ry + Math.PI / 2 + rr(-0.15, 0.15) }); box(g, hidden, 0.6, 0.9, 0.6, lx, 0.45, lz, { ry, cast: false }); } AO.push([x, z, 0.5, 0.5, 0.42]); }
      const rk = grp(FOLD.x + 1.2, FOLD.z + 1.0, 0.4); for (const a of [-0.8, 0.8]) box(rk, T.beam, 0.1, 1.2, 0.1, a, 0.6, 0); box(rk, T.beam, 1.8, 0.08, 0.08, 0, 1.15, 0); box(rk, T.beam, 1.8, 0.08, 0.08, 0, 0.55, 0); for (let i = 0; i < 7; i++) box(rk, T.beamLt, 0.04, 0.6, 0.04, -0.75 + i * 0.25, 0.85, 0, { rx: 0.25 }); haystack(FOLD.x + 1.2, FOLD.z + 1.6, 0.45);
      const tr = grp(FOLD.x - 1.6, FOLD.z + 1.6, -0.3); box(tr, T.stoneDark, 1.6, 0.45, 0.6, 0, 0.22, 0); const wtr = box(tr, T.water, 1.4, 0.02, 0.42, 0, 0.44, 0, { cast: false });
      nature('CommonTree_3', FOLD.x - 5.5, FOLD.z - 5.0, 8.2, 1.1); AO.push([FOLD.x - 5.5, FOLD.z - 5.0, 2.2, 1.8, 0.4]); LOG.push({ t: 'fold', x: FOLD.x, z: FOLD.z }); }
    // ---- the shepherd's shelter: stone-backed lean-to above the fold, a crook by the door, a bench, firewood ----
    { const sx = FOLD.x + 7, sz = FOLD.z + 6.5; openShed(sx, sz, 'W', 3.8, 2.8, 2.2, { roof: 'roofA', backWall: 'stone', sideWall: 'stone' }); const bn = grp(sx - 2.6, sz + 0.6, 1.57); box(bn, T.plankB, 1.4, 0.07, 0.38, 0, 0.45, 0); for (const a of [-0.55, 0.55]) box(bn, T.stoneDark, 0.3, 0.42, 0.34, a, 0.21, 0);
      const ck = grp(sx - 2.1, sz - 1.5, 0); box(ck, T.beamLt, 0.04, 1.6, 0.04, 0, 0.8, 0, { rz: 0.16 }); const hk = new THREE.Mesh(new THREE.TorusGeometry(0.12, 0.022, 5, 10, Math.PI * 1.2), T.beamLt); hk.position.set(0.13, 1.62, 0); hk.castShadow = true; ck.add(hk); woodpile(sx + 0.2, sz + 2.3, 0); barrel(sx - 1.9, sz - 0.9, 0.75, 0.6); LOG.push({ t: 'shelter', x: sx, z: sz }); }
    // ---- crossings: a plank footbridge where the path fords the brook, stepping stones further down ----
    { const g = grp(FORD.x, FORD.z, 0); for (let u = -1.9; u <= 1.9; u += 0.3) box(g, rnd() < 0.2 ? T.plankA : T.plankB, 0.27, 0.06, 1.25 + rr(-0.05, 0.05), u, 0.3 + 0.08 * Math.cos(u / 1.9 * 1.4), rr(-0.03, 0.03), { ry: rr(-0.03, 0.03) });
      for (const s2 of [-1, 1]) box(g, T.beam, 4.0, 0.12, 0.12, 0, 0.2, s2 * 0.55); for (const [u, s2] of [[-1.6, -1], [1.6, -1]]) { const p = grp(FORD.x + u, FORD.z + s2 * 0.75, 0); box(p, T.beam, 0.1, 0.95, 0.1, 0, 0.47, 0); box(p, T.beamLt, 0.06, 0.06, 0.7, 0, 0.88, 0.3); }
      for (let k = 0; k < 6; k++) { const x = STEPS.x - 1.5 + k * 0.6, z = STEPS.z + Math.sin(k * 1.3) * 0.15, m = stone(x, z, rr(0.24, 0.3)); m.scale.y *= 0.55; } }
    for (let k = 0; k < 70; k++) { const z = rr(GZ0 + 1, GZ1 - 1), x = BX(z) + rr(-0.8, 0.8) * BW(z); if (pondR(x, z) < 1.2 || Math.abs(z - FORD.z) < 1.5) continue; const m = stone(x, z, rr(0.07, 0.2)); m.position.y -= 0.03; }
    // ---- tors on the hilltops: weathered granite piles, the biggest sunk deep, a skirt of scree and bracken downhill ----
    for (const [hx, hz, a] of HILLS) { if (a < 3) continue; for (let k = 0; k < 6; k++) { const rr2 = k ? rr(1.5, 4.5) : 0, an = rnd() * 6.283; rockN(hx + Math.cos(an) * rr2, hz + Math.sin(an) * rr2, (k ? rr(1.3, 2.6) : 3.6) * (a / 4), { sink: 0.35, flat: k > 3 }); }
      for (let k = 0; k < 26; k++) { const [gx, gz] = GRAD(hx, hz), an = rnd() * 6.283, d = rr(4, 9); stone(hx + Math.cos(an) * d, hz + Math.sin(an) * d, rr(0.1, 0.32)); } for (let k = 0; k < 9; k++) { const an = rnd() * 6.283, d = rr(3.5, 7); nature('Fern_1', hx + Math.cos(an) * d, hz + Math.sin(an) * d, rr(0.5, 0.9), rnd() * 6); } LOG.push({ t: 'tor', x: hx, z: hz }); }
    for (const [x, z] of scatter(40, PX0 + 8, GX1 - 3, GZ0 + 3, GZ1 - 3, 3, (x, z) => inWater(x, z, 1.5) || roadGap(x, z) < 1.5 ? 0 : sstep(0.25, 0.55, Math.hypot(...GRAD(x, z))) * 0.8 + 0.05)) rockN(x, z, rr(0.4, 1.0), { flat: rnd() < 0.6, sink: 0.45 });
    // ---- trees: lone oaks on the open slopes; a copse of oak and alder round the pond with an understorey; alders along the brook; the wood closing in on the far ridge ----
    const busy = (x, z, m) => inWater(x, z, m) || SOLID.some(([sx2, sz2, r2]) => (x - sx2) ** 2 + (z - sz2) ** 2 < (r2 + m) ** 2) || HILLS.some(([hx, hz, a]) => a >= 3 && Math.hypot(x - hx, z - hz) < 9) || roadGap(x, z) < m + 1 || Math.hypot(x - FOLD.x, z - FOLD.z) < FOLD.r + m || FP.some(([fx, fz, fw, fd]) => Math.abs(x - fx) < fw / 2 + m && Math.abs(z - fz) < fd / 2 + m);
    const tree = (x, z, h, k) => { k = k || (rnd() < 0.85 ? 'CommonTree_3' : 'Pine_2'); const t = nature(k, x, z, h, rnd() * 6); if (k === 'CommonTree_3') { const w = rr(1.15, 1.5); t.scale.x *= w; t.scale.z *= w * rr(0.9, 1.1); } AO.push([x, z, h * 0.24, h * 0.2, 0.36]); };
    for (const [x, z] of scatter(9, PX0 + 12, 112, GZ0 + 6, GZ1 - 6, 16, (x, z) => busy(x, z, 3) ? 0 : 1 - Math.abs(CURV(x, z)) * 0.6)) { const n = rnd() < 0.5 ? 1 : rnd() < 0.6 ? 2 : 3; for (let i = 0; i < n; i++) { const a = rnd() * 6.283, d = i ? rr(3.5, 5.5) : 0; if (i && busy(x + Math.cos(a) * d, z + Math.sin(a) * d, 2)) continue; tree(x + Math.cos(a) * d, z + Math.sin(a) * d, rr(6, 9.5) * (i ? 0.8 : 1), 'CommonTree_3'); } }
    for (const [x, z] of scatter(6, POND.x - 4, POND.x + 14, POND.z - 2, POND.z + 12, 3.4, (x, z) => busy(x, z, 1.6) || pondR(x, z) < 1.35 ? 0 : sstep(12, 5, Math.hypot(x - POND.x - 7, z - POND.z - 6)))) tree(x, z, rr(5, 8.5));
    for (const [x, z] of scatter(24, POND.x - 12, POND.x + 14, POND.z - 10, POND.z + 12, 1.3, (x, z) => busy(x, z, 0.8) || pondR(x, z) < 1.2 ? 0 : sstep(14, 5, Math.hypot(x - POND.x - 4, z - POND.z - 2)))) nature(rnd() < 0.5 ? 'Bush_Common' : rnd() < 0.6 ? 'Fern_1' : 'Plant_1', x, z, rr(0.5, 1.1), rnd() * 6);
    for (let k = 0; k < 9; k++) { const z = rr(GZ0 + 6, GZ1 - 6), side = rnd() < 0.5 ? -1 : 1, x = BX(z) + side * (BW(z) + rr(1.4, 2.6)); if (busy(x, z, 1.2) || Math.abs(z - POND.z) < 9) continue; tree(x, z, rr(4.5, 7)); }
    for (const [x, z] of scatter(75, 110, GX1 - 1.5, GZ0 + 2, GZ1 - 2, 2.8, (x, z) => busy(x, z, 1.5) || Math.hypot(x - FOLD.x - 7, z - FOLD.z - 6) < 6 ? 0 : sstep(114, 127, x) * sstep(0.4, 0.62, fbm(x * 0.07 + 3, z * 0.07, 3) + (x - 114) * 0.012))) tree(x, z, rr(5, 9), rnd() < 0.55 ? 'Pine_2' : rnd() < 0.5 ? 'Pine_1' : 'CommonTree_3');
    for (const [x, z] of scatter(60, 106, GX1 - 1.5, GZ0 + 2, GZ1 - 2, 1.6, (x, z) => busy(x, z, 1) ? 0 : sstep(108, 117, x) * sstep(126, 116, x) * fbm(x * 0.1 + 8, z * 0.1, 3))) nature(rnd() < 0.7 ? 'Bush_Common' : 'Fern_1', x, z, rr(0.5, 1.1), rnd() * 6);
    // ---- the ground layer: reeds and rushes on the banks, tall grass in the hollows, short flowery turf on the crests ----
    const REED = [[0.36, 0.42, 0.18], [0.44, 0.44, 0.22], [0.5, 0.46, 0.26]];
    for (let k = 0; k < 900; k++) { const onPond = rnd() < 0.45; let x, z; if (onPond) { const a = rnd() * 6.283, r2 = rr(0.92, 1.08); x = POND.x + Math.cos(a) * POND.rx * r2 * 1.05; z = POND.z + Math.sin(a) * POND.rz * r2 * 1.05; if (fbm(a * 2, 3.1, 2) < 0.42) continue; }
      else { z = rr(GZ0 + 1, GZ1 - 1); x = BX(z) + (rnd() < 0.5 ? -1 : 1) * (BW(z) + rr(-0.1, 0.5)); if (fbm(z * 0.15, 8.4, 2) < 0.45) continue; }
      if (roadGap(x, z) < 1.2 || Math.hypot(x - FORD.x, z - FORD.z) < 2.6 || Math.hypot(x - STEPS.x, z - STEPS.z) < 2.2) continue; tuft(x, z, rr(0.7, 1.3), { pal: REED[(rnd() * 3) | 0], lean: 0.35, spread: 1.4, n: 12 + (rnd() * 12 | 0) }); }
    for (let k = 0; k < 2600; k++) { const x = rr(PX0 + 2, GX1 - 1), z = rr(GZ0 + 1, GZ1 - 1), cv = CURV(x, z); if (busy(x, z, 0.4)) continue; const f = fbm(x * 0.09 + 50, z * 0.09, 3);
      if (cv < -0.3 && rnd() < 0.5) tuft(x, z, rr(0.4, 0.75), { spread: 1.6, n: 16 + (rnd() * 10 | 0) }); else if (f > 0.58 && rnd() < 0.6) tuft(x, z, rr(0.15, 0.3), { flower: 1, spread: 1.2 }); else if (cv > 0.3 && rnd() < 0.3) tuft(x, z, rr(0.12, 0.22), { pal: [0.44, 0.44, 0.24], spread: 1.1 }); }
  });

  // ---------- 풍차 들판 (Lv5~10, 허수아비 골렘·들판 까마귀·곡식 도둑 고블린): farmland north of the north gate ----------
  //   One gentle height field again (painted as light and shade, the game is 2D). On it a patchwork of fields, each its own crop and its rows
  //   ploughed along the contour (so the pattern bends with the land, never a ruled grid): ripe wheat combed by the wind, pale barley, young green
  //   drills over soil, fresh furrows, stubble with stooks in rows, fallow gone to weeds. Grass margins full of poppies between them, hedgerows on
  //   some, field oaks, the wood closing round the edges. A working tower mill on the rise with the miller's farmstead in its lee (its sails turn
  //   in the game: MILLS); the old stone mill on the far rise, its cap blown off, now a den of grain-thief goblins with their loot and a fire.
  const MX0 = -56, MX1 = 52, MZ1 = -47;
  const MILL_A = { x: -21, z: -91 }, MILL_B = { x: 31, z: -105 }, YARD = { x: -12.5, z: -85.5, r: 7.5 }, CAMP = { x: 35.5, z: -99.5, r: 5.5 };
  const MILLS = [], WINDF = Math.PI / 4 + 0.55;   // the wind (and so both mills' sails) faces a little off the view direction: a 3/4 look at the sails
  const hh = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  const mrel = (x, z) => sstep(MZ1 + 3, MZ1 - 6, z) * sstep(MX0 - 3, MX0 + 6, x) * sstep(MX1 + 3, MX1 - 6, x);
  // where crops may grow: away from the wall, the coast and the pasture, the far north going back to wood; ragged edges
  const farmEdge = (x, z) => sstep(MZ1 - 1, MZ1 - 8, z + (fbm(x * 0.05 + 4, 2.2, 2) - 0.5) * 8) * sstep(MX0 + 2, MX0 + 13, x + (fbm(z * 0.05 + 8, 1.1, 2) - 0.5) * 12)
    * sstep(MX1 - 2, MX1 - 13, x + (fbm(z * 0.05 + 3, 7.7, 2) - 0.5) * 12) * sstep(GZ0 + 3, GZ0 + 14, z + (fbm(x * 0.05 + 9, 4.4, 2) - 0.5) * 10);
  const MHraw = (x, z) => (2.4 * fbm(x * 0.028 + 31, z * 0.028 + 7, 3) + 2.0 * fbm(x * 0.08 + 3, z * 0.08 + 13, 2) * 0.5 + 2.8 * Math.exp(-((x - MILL_A.x) ** 2 + (z - MILL_A.z) ** 2) / 210)
    + 2.2 * Math.exp(-((x - MILL_B.x) ** 2 + (z - MILL_B.z) ** 2) / 140)) * mrel(x, z);
  const MG = { x0: MX0 - 4, z0: GZ0 - 2, s: 0.5 }; MG.nx = Math.ceil((MX1 + 4 - MG.x0) / MG.s) + 1; MG.nz = Math.ceil((MZ1 + 4 - MG.z0) / MG.s) + 1; MG.h = new Float32Array(MG.nx * MG.nz); MG.b = new Float32Array(MG.nx * MG.nz);
  for (let j = 0; j < MG.nz; j++) for (let i = 0; i < MG.nx; i++) MG.h[j * MG.nx + i] = MHraw(MG.x0 + i * MG.s, MG.z0 + j * MG.s);
  { const R2 = 12, tmp = new Float32Array(MG.h.length); for (let j = 0; j < MG.nz; j++) { let a = 0; for (let i = -R2; i <= R2; i++) a += MG.h[j * MG.nx + Math.max(0, Math.min(MG.nx - 1, i))]; for (let i = 0; i < MG.nx; i++) { tmp[j * MG.nx + i] = a / (2 * R2 + 1); a += MG.h[j * MG.nx + Math.min(MG.nx - 1, i + R2 + 1)] - MG.h[j * MG.nx + Math.max(0, i - R2)]; } }
    for (let i = 0; i < MG.nx; i++) { let a = 0; for (let j = -R2; j <= R2; j++) a += tmp[Math.max(0, Math.min(MG.nz - 1, j)) * MG.nx + i]; for (let j = 0; j < MG.nz; j++) { MG.b[j * MG.nx + i] = a / (2 * R2 + 1); a += tmp[Math.min(MG.nz - 1, j + R2 + 1) * MG.nx + i] - tmp[Math.max(0, j - R2) * MG.nx + i]; } } }
  const mgs = (A, x, z) => { const fx = Math.max(0, Math.min(MG.nx - 1.001, (x - MG.x0) / MG.s)), fz = Math.max(0, Math.min(MG.nz - 1.001, (z - MG.z0) / MG.s)), i = fx | 0, j = fz | 0, u = fx - i, v = fz - j, o = j * MG.nx + i; return (A[o] * (1 - u) + A[o + 1] * u) * (1 - v) + (A[o + MG.nx] * (1 - u) + A[o + MG.nx + 1] * u) * v; };
  const MH = (x, z) => mgs(MG.h, x, z), MCURV = (x, z) => mgs(MG.h, x, z) - mgs(MG.b, x, z), MGRAD = (x, z) => [(MH(x + 0.5, z) - MH(x - 0.5, z)), (MH(x, z + 0.5) - MH(x, z - 0.5))];
  // distance to any road (a 0.5 m grid of roadGap) and to the farm tracks' centre lines (for the grass strip between the wheel ruts)
  const TRACKS = ROADS.filter(r => r.farm), segD = (x, z, ax, az, bx, bz) => { const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - ax - dx * t, z - az - dz * t); };
  const RGd = new Float32Array(MG.nx * MG.nz), TGd = new Float32Array(MG.nx * MG.nz);
  for (let j = 0; j < MG.nz; j++) for (let i = 0; i < MG.nx; i++) { const x = MG.x0 + i * MG.s, z = MG.z0 + j * MG.s; RGd[j * MG.nx + i] = roadGap(x, z); let t = 1e9; for (const r of TRACKS) for (let k = 0; k + 1 < r.p.length; k++) t = Math.min(t, segD(x, z, r.p[k][0], r.p[k][1], r.p[k + 1][0], r.p[k + 1][1])); TGd[j * MG.nx + i] = t; }
  const RG = (x, z) => mgs(RGd, x, z), TG = (x, z) => mgs(TGd, x, z);
  // ---- the fields: a jittered seed per ~13 m cell, a warped nearest-seed partition (gently curved hedge lines), each seed its crop and row heading ----
  const PC = 13, PX = MX0 - PC, PZ = GZ0 - PC, pnx = Math.ceil((MX1 - MX0) / PC) + 3, pnz = Math.ceil((MZ1 - GZ0) / PC) + 3, SEEDS = [];
  zoneRng(6161, () => { for (let j = 0; j < pnz; j++) for (let i = 0; i < pnx; i++) { const x = PX + (i + 0.5 + rr(-0.38, 0.38)) * PC, z = PZ + (j + 0.5 + rr(-0.38, 0.38)) * PC, f = farmEdge(x, z);
      const dB = Math.hypot(x - CAMP.x, z - CAMP.z), dA = Math.hypot(x - MILL_A.x, z - MILL_A.z); let type;
      if (f < 0.45 || Math.hypot(x - YARD.x, z - YARD.z) < YARD.r + 2 || dA < 6) type = 'meadow';
      else if (dB < 22) type = rnd() < 0.55 ? 'trampled' : 'fallow';
      else if (rnd() < 0.12) type = 'meadow'; else { const k = rnd(); type = k < 0.42 ? 'wheat' : k < 0.54 ? 'barley' : k < 0.67 ? 'green' : k < 0.79 ? 'plough' : k < 0.92 ? 'stubble' : 'fallow'; }
      const [gx, gz] = MGRAD(x, z), sl = Math.hypot(gx, gz), ang = (sl > 0.04 ? Math.atan2(gz, gx) + Math.PI / 2 : rr(0, Math.PI)) + rr(-0.18, 0.18);
      SEEDS.push({ x, z, type, ang, ca: Math.cos(ang), sa: Math.sin(ang), sp: { wheat: 0.42, barley: 0.36, green: 0.36, plough: 0.56, stubble: 0.5, trampled: 0.42 }[type] || 0.5, k: rnd() * 50, hedge: rnd() }); } });
  const parcel = (x, z) => { const qx = x + (fbm(x * 0.028 + 11, z * 0.028, 3) - 0.5) * 12, qz = z + (fbm(x * 0.028, z * 0.028 + 17, 3) - 0.5) * 12, ci = Math.floor((qx - PX) / PC), cj = Math.floor((qz - PZ) / PC);
    let a = null, b = null, da = 1e9, db = 1e9; for (let j = cj - 1; j <= cj + 1; j++) for (let i = ci - 1; i <= ci + 1; i++) { if (i < 0 || j < 0 || i >= pnx || j >= pnz) continue; const S = SEEDS[j * pnx + i], d = (S.x - qx) ** 2 + (S.z - qz) ** 2; if (d < da) { db = da; b = a; da = d; a = S; } else if (d < db) { db = d; b = S; } }
    if (!a) return null; const e = b ? (db - da) / (2 * Math.hypot(b.x - a.x, b.z - a.z)) : 9; return { s: a, o: b, e }; };
  const CROP = { wheat: 1, barley: 1, green: 1, plough: 1, stubble: 1, trampled: 1, fallow: 1 };
  const inCrop = (x, z, m) => { if (z > MZ1 + 1 || x < MX0 - 2 || x > MX1 + 2) return false; const P = parcel(x, z); return !!P && !!CROP[P.s.type] && P.e > (m || 0.6) && RG(x, z) > 0.8; };
  const farmNoTree = (x, z) => z < MZ1 + 3 && x > MX0 - 4 && x < MX1 + 4 && (farmEdge(x, z) > 0.2 + (fbm(x * 0.1 + 6, z * 0.1, 3) - 0.5) * 0.5 || Math.hypot(x - YARD.x, z - YARD.z) < YARD.r + 5 || Math.hypot(x - MILL_A.x, z - MILL_A.z) < 9 || Math.hypot(x - CAMP.x, z - CAMP.z) < CAMP.r + 6 || Math.hypot(x - MILL_B.x, z - MILL_B.z) < 9);
  { const nt = BIOME.noTree, ng = BIOME.noGrass; BIOME.noTree = (x, z) => nt(x, z) || farmNoTree(x, z); BIOME.noGrass = (x, z) => ng(x, z) || inCrop(x, z, 0.4) || Math.hypot(x - YARD.x, z - YARD.z) < YARD.r - 1 || Math.hypot(x - CAMP.x, z - CAMP.z) < CAMP.r - 1; }

  BIOME.paint.push((c, E) => { const { TP, TW, TH, tx, tz, wx, wz } = E, x0 = Math.max(0, Math.floor(tx(MX0 - 4))), x1 = Math.min(TW, Math.ceil(tx(MX1 + 4))), y1 = Math.min(TH, Math.ceil(tz(MZ1 + 4))); if (x1 <= x0 || y1 <= 0) return;
    const w = x1 - x0, id = c.getImageData(x0, 0, w, y1), A = id.data, TAU = Math.PI * 2, LT = (() => { const v = [-112, 176, 96], l = Math.hypot(...v); return v.map(a => a / l); })();
    const mixc = (col, t, k) => { col[0] += (t[0] - col[0]) * k; col[1] += (t[1] - col[1]) * k; col[2] += (t[2] - col[2]) * k; };
    for (let y = 0; y < y1; y++) { const Z = wz(y); for (let x = 0; x < w; x++) { const X = wx(x + x0), rel = mrel(X, Z); if (rel <= 0) continue; const o = (y * w + x) * 4;
      const [gx, gz] = MGRAD(X, Z), nx = -gx * 1.6, nz = -gz * 1.6, nl = Math.hypot(nx, 1, nz), sh = (nx * LT[0] + LT[1] + nz * LT[2]) / nl / LT[1], cv = MCURV(X, Z), m = 1 + (sh - 1) * 1.05 - Math.max(0, -cv - 0.3) * 0.06;
      const col = [A[o] * m, A[o + 1] * m, A[o + 2] * m]; const rg = RG(X, Z), P = parcel(X, Z);
      // the grass between fields: a lusher, ranker strip along every margin
      if (P && P.e < 1.4 && CROP[P.s.type] && rg > 0.5) mixc(col, [60, 86, 40], 0.22 * (1 - sstep(0.3, 1.4, P.e)) * rel);
      if (P && CROP[P.s.type]) { const S = P.s, ed = P.e + (vn(X * 1.7, Z * 1.7) - 0.5) * 0.4, k = sstep(0.22, 0.7, ed) * sstep(0.5, 1.4, rg) * rel;
        if (k > 0) { const acr = -X * S.sa + Z * S.ca, alg = X * S.ca + Z * S.sa, rw = Math.sin(acr / S.sp * TAU + (vn(alg * 0.15 + S.k, acr * 0.1) - 0.5) * 1.6), n1 = vn(X * 9 + Z * 2, Z * 9 - X * 2) - 0.5, n2 = fbm(X * 0.12 + S.k, Z * 0.12, 3), cc = [0, 0, 0];
          const set = (a, b, t) => { cc[0] = a[0] + (b[0] - a[0]) * t; cc[1] = a[1] + (b[1] - a[1]) * t; cc[2] = a[2] + (b[2] - a[2]) * t; }, mul = f => { cc[0] *= f; cc[1] *= f; cc[2] *= f; };
          const head = sstep(1.0, 2.4, P.e);   // the headland: the plough turned there, so the rows fade out at the field's edge
          // wind on standing grain: long streaks of lighter, flattened ears drifting with the breeze
          const wind = fbm((X * 0.7 + Z * 0.7) * 0.07 + S.k, (Z * 0.7 - X * 0.7) * 0.22, 3);
          if (S.type === 'wheat' || S.type === 'trampled') { set([182, 146, 64], [156, 120, 52], n2); mul(1 + 0.07 * rw * head + 0.11 * n1); const sn = sstep(0.55, 0.75, wind) * 0.5; mixc(cc, [218, 194, 126], sn * 0.4);
            if (vn(X * 13, Z * 13) > 0.8) mixc(cc, [222, 200, 140], 0.35);
            if (S.type === 'trampled') { const tr = fbm(X * 0.22 + 3, Z * 0.22 + S.k, 3); if (tr > 0.52) { mixc(cc, [204, 178, 108], sstep(0.52, 0.6, tr) * 0.6); cc[0] *= 1 + Math.sin(Math.atan2(Z - CAMP.z, X - CAMP.x) * 9 + tr * 20) * 0.04; } if (tr > 0.66) mixc(cc, [120, 98, 68], sstep(0.66, 0.74, tr) * 0.75); } }
          else if (S.type === 'barley') { set([150, 138, 82], [128, 120, 70], n2); mul(1 + 0.06 * rw * head + 0.09 * n1 + (vn(alg * 3, acr * 18) - 0.5) * 0.08); mixc(cc, [196, 186, 132], sstep(0.55, 0.75, wind) * 0.3); }
          else if (S.type === 'green') { set([70, 98, 42], [58, 86, 36], n2); const t = sstep(-0.4, 0.5, rw) * head + (1 - head); mixc(cc, [104, 88, 60], (1 - t) * (0.28 + 0.12 * n2)); mul(1 + n1 * 0.1); }
          else if (S.type === 'plough') { const t = rw * head * 0.7; set([110, 88, 60], t > 0 ? [132, 108, 78] : [86, 68, 48], Math.abs(t)); mul(1 + (n2 - 0.5) * 0.18 + n1 * 0.12); if (vn(X * 6, Z * 6) > 0.74) mixc(cc, [150, 126, 92], 0.4); if (head < 0.6) mixc(cc, [86, 104, 50], (0.6 - head) * 0.9); }
          else if (S.type === 'stubble') { set([146, 126, 76], [128, 110, 66], n2); if (rw > 0.82 && head > 0.5) mixc(cc, [118, 102, 66], 0.55); if (vn(X * 14, Z * 14) > 0.72) mixc(cc, [196, 178, 120], 0.45); if (Math.sin(acr / 2.6 * TAU) > 0.93) mixc(cc, [190, 170, 110], 0.4); mul(1 + n1 * 0.1); }
          else if (S.type === 'fallow') { cc[0] = col[0]; cc[1] = col[1]; cc[2] = col[2]; mixc(cc, [132, 138, 72], 0.3 + n2 * 0.2); if (vn(X * 11, Z * 11) > 0.76) mixc(cc, [176, 164, 112], 0.5); }
          mixc(col, [cc[0] * m, cc[1] * m, cc[2] * m], k * (S.type === 'fallow' ? 0.85 : 1)); } }
      // the grass strip between the wheel ruts of the farm tracks, the ruts themselves a little darker
      const td = TG(X, Z); if (td < 1.3) { if (td < 0.35) mixc(col, [72, 96, 44], 0.6 * (1 - td / 0.35) * rel); else if (td > 0.55 && td < 1.05) mixc(col, [76, 62, 44], 0.22 * Math.sin((td - 0.55) / 0.5 * Math.PI) * rel); }
      // the farmyard and the goblins' camp: trodden earth, straw, ash
      for (const [Y, dk] of [[YARD, 0], [CAMP, 1]]) { const d = Math.hypot(X - Y.x, Z - Y.z) + (fbm(X * 0.3 + dk * 7, Z * 0.3, 3) - 0.5) * 3; if (d < Y.r + 1) { const t = sstep(Y.r + 1, Y.r - 2.5, d); mixc(col, dk ? [96, 84, 62] : [118, 100, 72], t * 0.78); if (vn(X * 12, Z * 12) > 0.8) mixc(col, [196, 176, 116], t * 0.5); } }
      { const d = Math.hypot(X - CAMP.x + 0.6, Z - CAMP.z - 0.4); if (d < 1.4) mixc(col, [44, 40, 36], (1 - d / 1.4) * 0.85); }
      A[o] = col[0]; A[o + 1] = col[1]; A[o + 2] = col[2]; } }
    c.putImageData(id, x0, 0);
    const Pp = (X, Z) => [tx(X), tz(Z)];
    // poppies, cornflowers and mayweed: thick in the margins and the fallow, a few strays out in the grain
    for (let i = 0; i < 70000 * E.AF; i++) { const X = rr(MX0, MX1), Z = rr(GZ0 + 1, MZ1), P = parcel(X, Z); if (!P || !CROP[P.s.type] || RG(X, Z) < 0.8) continue;
      const pr = P.e < 1.1 ? 0.55 : P.s.type === 'fallow' ? 0.4 : P.s.type === 'wheat' || P.s.type === 'barley' ? 0.025 : 0.01; if (rnd() > pr * sstep(0.45, 0.62, fbm(X * 0.08 + 30, Z * 0.08, 3) + 0.12)) continue;
      const k = rnd(), col = k < 0.62 ? [198, 42, 30] : k < 0.82 ? [74, 98, 198] : [236, 232, 214], [px, py] = Pp(X, Z), s = TP * rr(0.03, 0.055); c.fillStyle = `rgba(${col},${rr(0.75, 1)})`; c.beginPath(); c.arc(px, py, s, 0, 7); c.fill();
      if (k < 0.62 && rnd() < 0.4) { c.fillStyle = 'rgba(30,24,20,0.8)'; c.beginPath(); c.arc(px, py, s * 0.3, 0, 7); c.fill(); } }
    // spilt grain trailing from the camp toward the ruin (the thieves' path), loose straw round the yard
    for (let i = 0; i < 900; i++) { const t = rnd(), X = CAMP.x + (MILL_B.x - CAMP.x) * t + rr(-0.6, 0.6), Z = CAMP.z + (MILL_B.z - CAMP.z) * t + rr(-0.6, 0.6), [px, py] = Pp(X, Z); c.fillStyle = `rgba(214,184,104,${rr(0.4, 0.9)})`; c.fillRect(px, py, TP * 0.03, TP * 0.03); }
    for (let i = 0; i < 700; i++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * YARD.r, [px, py] = Pp(YARD.x + Math.cos(a) * r, YARD.z + Math.sin(a) * r), L = TP * rr(0.1, 0.3), b = rnd() * 3.14; c.strokeStyle = `rgba(206,184,118,${rr(0.4, 0.8)})`; c.lineWidth = TP * 0.02; c.beginPath(); c.moveTo(px, py); c.lineTo(px + Math.cos(b) * L, py + Math.sin(b) * L * 0.6); c.stroke(); }
  });

  zoneRng(6262, () => {
    const grp = (x, z, ry) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry || 0; G.add(g); return g; }, mossM = MAT(stones([96, 104, 84]), { bumpScale: 0.06 });
    const mesh = (g, geo, mat, x, y, z, o) => { o = o || {}; const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); if (o.rx) m.rotation.x = o.rx; if (o.ry) m.rotation.y = o.ry; if (o.rz) m.rotation.z = o.rz; m.castShadow = o.cast !== false; m.receiveShadow = true; g.add(m); return m; };
    const beamTo = (g, mat, a, b, t) => { const d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), L = d.length(), m = new THREE.Mesh(new THREE.BoxGeometry(t, t, L), mat); m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), d.normalize()); m.castShadow = m.receiveShadow = true; g.add(m); return m; };
    const sack = (g, x, y, z, s) => { const m = mesh(g, new THREE.SphereGeometry(0.26 * (s || 1), 9, 7), T.sack, x, y + 0.24 * (s || 1), z, { ry: rnd() * 3 }); m.scale.set(rr(0.9, 1.15), rr(0.95, 1.3), rr(0.75, 0.9)); return m; };
    const STRAW = MAT(tex(1, 1, 128, (c2, b2, W, H) => { c2.fillStyle = '#b89a52'; c2.fillRect(0, 0, W, H); for (let k = 0; k < 900; k++) { const v = rr(-34, 30); c2.strokeStyle = `rgb(${184 + v},${154 + v},${82 + v * 0.7})`; c2.lineWidth = rr(0.6, 1.6); const x2 = rnd() * W, y2 = rnd() * H; c2.beginPath(); c2.moveTo(x2, y2); c2.lineTo(x2 + rr(-3, 3), y2 + rr(8, 22)); c2.stroke(); } }));
    const fx = Math.cos(WINDF), fz = Math.sin(WINDF);
    // ---- the working tower mill: whitewashed tapering octagon on a stone plinth, a reefing stage round its waist, thatched cap and tail pole; the sails are the game's ----
    { const { x, z } = MILL_A, g = grp(x, z, 0), oct = (rb, rt, h, mat, y) => mesh(g, new THREE.CylinderGeometry(rt, rb, h, 8, 1), mat, 0, y + h / 2, 0, { ry: Math.PI / 8 }), rAt = y => 2.45 - (y - 0.7) / 7.2 * 0.65;
      oct(2.85, 2.75, 0.7, T.stoneDark, 0); oct(2.45, 1.8, 7.2, T.plaster, 0.7); for (const y of [0.7, 4.3, 7.75]) oct(rAt(y) + 0.06, rAt(y + 0.2) + 0.06, 0.2, T.beam, y);
      const capY = 7.92; oct(1.98, 1.98, 0.42, T.beam, capY); mesh(g, new THREE.ConeGeometry(2.12, 1.9, 8), T.thatch, 0, capY + 0.42 + 0.95, 0, { ry: Math.PI / 8 }); mesh(g, new THREE.SphereGeometry(0.16, 8, 6), T.iron, 0, capY + 2.4, 0);
      // windshaft and hub, toward the wind
      const sh = new THREE.Group(); sh.position.set(fx * 1.35, capY + 0.32, fz * 1.35); sh.rotation.y = Math.atan2(fx, fz); g.add(sh); box(sh, T.beam, 0.42, 0.42, 1.3, 0, 0, 0); mesh(sh, new THREE.CylinderGeometry(0.34, 0.34, 0.32, 10), T.iron, 0, 0, 0.78, { rx: Math.PI / 2 });
      MILLS.push({ x: x + fx * 2.3, z: z + fz * 2.3, y: capY + 0.32, fx, fz, R: 5.3, sp: 0.62 });
      // the tail pole down to the ground behind the cap, two braces, the winch wheel at its foot
      const back = [-fx * 1.9, capY + 0.15, -fz * 1.9], foot = [-fx * 6.4, 0.55, -fz * 6.4]; beamTo(g, T.beam, back, foot, 0.2); for (const s of [-1, 1]) beamTo(g, T.beamLt, [-fx * 1.2 + fz * s * 1.2, capY + 0.2, -fz * 1.2 - fx * s * 1.2], [-fx * 4.2, 3.0, -fz * 4.2], 0.12);
      { const wl = new THREE.Group(); wl.position.set(foot[0] - fx * 0.2, 0.55, foot[2] - fz * 0.2); wl.rotation.y = Math.atan2(fx, fz) + Math.PI / 2; g.add(wl); mesh(wl, new THREE.TorusGeometry(0.5, 0.05, 5, 14), T.beamLt, 0, 0, 0); for (let k = 0; k < 4; k++) box(wl, T.beam, 0.05, 1.0, 0.05, 0, 0, 0, { rz: k * Math.PI / 4 }); }
      // the stage: plank deck on brackets, a rail round it
      const sy = 3.2, r0 = rAt(sy); for (let k = 0; k < 26; k++) { const a = k / 26 * Math.PI * 2, rm = (r0 + 3.25) / 2; box(g, k % 5 ? T.plankB : T.plankA, 0.74, 0.07, 3.25 - r0 + 0.05, Math.sin(a) * rm, sy, Math.cos(a) * rm, { ry: a }); }
      for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2 + 0.2, s0 = Math.sin(a), c0 = Math.cos(a); box(g, T.beam, 0.09, 1.0, 0.09, s0 * 3.15, sy + 0.5, c0 * 3.15); beamTo(g, T.beam, [s0 * (r0 + 0.02), sy - 0.75, c0 * (r0 + 0.02)], [s0 * 2.7, sy - 0.05, c0 * 2.7], 0.1);
        const a2 = (k + 1) / 8 * Math.PI * 2 + 0.2; beamTo(g, T.beamLt, [s0 * 3.15, sy + 0.95, c0 * 3.15], [Math.sin(a2) * 3.15, sy + 0.95, Math.cos(a2) * 3.15], 0.07); }
      // door toward the yard, windows up the tower, a stone step, sacks and a spare millstone against the wall
      const aD = Math.atan2(YARD.x - x, YARD.z - z), face = a => Math.round((a - Math.PI / 8) / (Math.PI / 4)) * (Math.PI / 4) + Math.PI / 8, ad = face(aD), ap = y => rAt(y) * Math.cos(Math.PI / 8);
      box(g, T.plankDoor, 0.95, 1.85, 0.1, Math.sin(ad) * (ap(1.6) + 0.03), 0.7 + 0.93, Math.cos(ad) * (ap(1.6) + 0.03), { ry: ad }); box(g, T.beam, 1.15, 0.14, 0.14, Math.sin(ad) * (ap(2.6) + 0.06), 2.62, Math.cos(ad) * (ap(2.6) + 0.06), { ry: ad });
      box(g, T.stoneDark, 1.3, 0.3, 0.7, Math.sin(ad) * 3.15, 0.15, Math.cos(ad) * 3.15, { ry: ad });
      for (const [a, y] of [[ad + Math.PI / 4, 2.4], [ad - Math.PI / 2, 5.4], [ad, 6.4]]) { const r = ap(y) + 0.03; box(g, T.glass, 0.5, 0.68, 0.06, Math.sin(a) * r, y, Math.cos(a) * r, { ry: a }); box(g, T.beam, 0.66, 0.1, 0.1, Math.sin(a) * (r + 0.03), y + 0.4, Math.cos(a) * (r + 0.03), { ry: a }); box(g, T.beam, 0.66, 0.08, 0.12, Math.sin(a) * (r + 0.05), y - 0.38, Math.cos(a) * (r + 0.05), { ry: a }); }
      const sd = ad + 0.7; for (let k = 0; k < 4; k++) sack(g, Math.sin(sd) * 3.2 + rr(-0.3, 0.3), k > 2 ? 0.42 : 0, Math.cos(sd) * 3.2 + rr(-0.3, 0.3));
      { const ms = new THREE.Group(), a = ad - 0.75; ms.position.set(Math.sin(a) * 3.05, 0, Math.cos(a) * 3.05); ms.rotation.y = a; g.add(ms); mesh(ms, new THREE.CylinderGeometry(0.62, 0.62, 0.24, 16), T.stone, 0, 0.6, 0.05, { rx: Math.PI / 2 - 0.22 }); mesh(ms, new THREE.CylinderGeometry(0.12, 0.12, 0.26, 8), T.stoneDark, 0, 0.6, 0.06, { rx: Math.PI / 2 - 0.22 }); }
      AO.push([x, z, 3.8, 3.4, 0.55]); SOLID.push([x, z, 3.4]); LOG.push({ t: 'mill', x, z }); }
    // ---- the old mill on the far rise: a stone tower broken off at different heights, its cap lying where the storm threw it, a sail frame rotting in the grass ----
    { const { x, z } = MILL_B, g = grp(x, z, 0), mats = [T.stone, T.stoneDark, mossM, T.stone2 || T.stone], tops = [4.6, 3.9, 2.6, 1.5, 2.2, 4.1, 5.0, 3.3];
      mesh(g, new THREE.CylinderGeometry(2.95, 3.0, 0.5, 8), T.stoneDark, 0, 0.25, 0, { ry: Math.PI / 8 });
      for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, r = 2.4 * Math.cos(Math.PI / 8), fw = 2 * 2.4 * Math.sin(Math.PI / 8) + 0.05; let y = 0.5;
        while (y < tops[k]) { const h = rr(0.32, 0.5), last = y + h >= tops[k]; const n = last ? 1 + (rnd() * 2 | 0) : 2 + (rnd() * 2 | 0); let u = -fw / 2;
          for (let q = 0; q < n && u < fw / 2; q++) { const bw = last ? fw * rr(0.25, 0.5) : (q === n - 1 ? fw / 2 - u : rr(0.4, 0.9)); if (last && rnd() < 0.3) { u += bw; continue; } box(g, mats[(rnd() * 4) | 0], bw - 0.02, h - 0.02, 0.42, Math.sin(a) * r + Math.cos(a) * (u + bw / 2), y + h / 2, Math.cos(a) * r - Math.sin(a) * (u + bw / 2), { ry: a }); u += bw; }
          y += h; } }
      // the inside: a heap of fallen stone and a charred beam end
      for (let k = 0; k < 14; k++) { const a = rnd() * 6.283, d = Math.sqrt(rnd()) * 1.6; stone(x + Math.cos(a) * d, z + Math.sin(a) * d, rr(0.15, 0.35)); } beamTo(g, T.beam, [-0.8, 0.5, -0.4], [1.2, 2.6, 0.9], 0.24);
      // one stock still jutting from the highest stretch of wall
      { const a = 6 * Math.PI / 4; beamTo(g, T.beam, [Math.sin(a) * 1.8, 4.4, Math.cos(a) * 1.8], [Math.sin(a) * 3.2 + 1.2, 6.8, Math.cos(a) * 3.2 + 0.6], 0.22); }
      // the fallen cap on its side downhill, and a broken sail lattice flat in the grass
      { const cg = grp(x + 5.2, z + 2.6, 0.6), cp = mesh(cg, new THREE.ConeGeometry(2.0, 1.8, 8, 1, true), T.thatch, 0, 1.0, 0, { rz: 1.75 }); cp.scale.set(1, 1, 0.92); mesh(cg, new THREE.CylinderGeometry(1.9, 1.9, 0.35, 8, 1, true), T.beam, -0.9, 1.0, 0, { rz: 1.75 }); }
      { const sg = grp(x - 4.6, z + 3.8, -0.4); box(sg, T.beam, 5.4, 0.16, 0.18, 0, 0.09, 0); for (const e of [-1, 1]) box(sg, T.beamLt, 4.2, 0.08, 0.08, 0.5, 0.06, e * 0.55, { ry: rr(-0.05, 0.05) }); for (let u = -1.4; u <= 2.4; u += 0.55) if (rnd() < 0.8) box(sg, T.beamLt, 0.07, 0.07, 1.15, u, 0.06, 0, { ry: rr(-0.1, 0.1) }); }
      for (let k = 0; k < 40; k++) { const a = rnd() * 6.283, d = rr(2.8, 6); stone(x + Math.cos(a) * d, z + Math.sin(a) * d, rr(0.1, 0.3)); } for (let k = 0; k < 4; k++) { const a = rnd() * 6.283; rockN(x + Math.cos(a) * rr(3.2, 4.5), z + Math.sin(a) * rr(3.2, 4.5), rr(0.4, 0.7), { flat: 1, sink: 0.4 }); }
      for (let k = 0; k < 7; k++) { const a = rnd() * 6.283, d = rr(2.9, 3.6); nature(rnd() < 0.6 ? 'Bush_Common' : 'Fern_1', x + Math.cos(a) * d, z + Math.sin(a) * d, rr(0.6, 1.2), rnd() * 6); }
      AO.push([x, z, 3.6, 3.2, 0.5]); SOLID.push([x, z, 3.6]); LOG.push({ t: 'mill_ruin', x, z }); }
    // ---- the goblins' camp in the ruin's lee: a fire with a spit, a crude lean-to, the stolen sacks heaped up, a ring of sharpened stakes facing the fields ----
    { const { x, z } = CAMP, fxp = x - 0.6, fzp = z + 0.4, g = grp(fxp, fzp, 0);
      for (let k = 0; k < 9; k++) { const a = k / 9 * 6.283; stone(fxp + Math.cos(a) * 0.62, fzp + Math.sin(a) * 0.5, rr(0.12, 0.18)); } for (let k = 0; k < 3; k++) mesh(g, new THREE.CylinderGeometry(0.06, 0.07, 0.9, 6), T.beam, 0, 0.12, 0, { rz: Math.PI / 2 - 0.15, ry: k * 2.1 });
      mesh(g, new THREE.SphereGeometry(0.1, 6, 5), T.coal, 0, 0.12, 0, { cast: false }); for (const e of [-1, 1]) { beamTo(g, T.beam, [e * 0.75, 0, -0.1], [e * 0.7, 0.95, 0], 0.06); beamTo(g, T.beam, [e * 0.7, 0.9, 0], [e * 0.85, 1.12, 0.05], 0.05); } beamTo(g, T.beamLt, [-0.95, 0.92, 0], [0.95, 0.92, 0], 0.04);
      mesh(g, new THREE.SphereGeometry(0.2, 9, 7, 0, 6.283, 0, 2.1), T.iron, 0.1, 0.62, 0, { rx: Math.PI });
      const lt = grp(x + 2.4, z - 2.0, 0.5); for (const e of [-1, 1]) box(lt, T.beam, 0.12, 1.7, 0.12, e * 1.2, 0.85, 0.7, { rz: e * 0.05 }); beamTo(lt, T.beam, [-1.35, 1.7, 0.7], [1.35, 1.7, 0.7], 0.1);
      for (let u = -1.25; u <= 1.25; u += 0.36) if (rnd() < 0.85) beamTo(lt, rnd() < 0.5 ? T.plankA : T.plankB, [u + rr(-0.05, 0.05), 1.72, 0.72], [u + rr(-0.1, 0.1), 0.05, -1.0], 0.12);
      box(lt, T.hay, 1.6, 0.16, 0.8, 0, 0.08, -0.3);
      for (let k = 0; k < 9; k++) { const a = rr(-1.2, 1.2) + 2.6, d = rr(0, 0.9); sack(G, x - 2.6 + Math.cos(a) * d, k > 5 ? 0.42 : 0, z - 1.2 + Math.sin(a) * d * 0.8, rr(0.9, 1.15)); } crate(x - 1.2, z - 2.8, 0.6, 0.4); crate(x - 1.0, z - 2.7, 0.45, 1.1, 0.6); barrel(x + 0.4, z - 3.1, 0.85, 0.3);
      for (let k = 0; k < 9; k++) { const a = -0.3 + k * 0.2 + Math.atan2(-1, -1), r = CAMP.r + 0.6, px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r, s = grp(px, pz, 0); const ox = Math.cos(a) * 0.55, oz = Math.sin(a) * 0.55;
        beamTo(s, T.beam, [-ox * 0.4, 0, -oz * 0.4], [ox, 1.35 + rr(-0.15, 0.15), oz], 0.12); mesh(s, new THREE.ConeGeometry(0.07, 0.2, 5), T.beamLt, ox * 1.08, 1.45, oz * 1.08, { rz: -Math.cos(a) * 0.6, rx: Math.sin(a) * 0.6 }); }
      AO.push([x, z, CAMP.r, CAMP.r * 0.8, 0.3]); LOG.push({ t: 'goblin_camp', x, z }); }
    // ---- the farmstead in the mill's lee: the miller's cottage, an open barn of sheaves, a well, a cart, haystacks, a paddock fence ----
    mkHouse(YARD.x + 3.6, YARD.z - 6.4, 'S', 6.2, 4.4, 'frame', { roof: 'thatch', chimney: [1.6, -0.6] });
    { const b = openShed(YARD.x - 5.6, YARD.z + 5.2, 'N', 6.4, 4.0, 2.7, { roof: 'thatch', backWall: 'plankV', sideWall: 'plankV' }); for (let k = 0; k < 10; k++) box(b, STRAW, rr(0.6, 1.0), rr(0.35, 0.55), rr(0.5, 0.8), rr(-2.4, 2.0), 0.25 + (k > 6 ? 0.5 : 0), rr(-1.4, 0.6), { ry: rr(-0.3, 0.3) }); }
    well(YARD.x + 1.2, YARD.z + 1.0);
    { const cg = grp(YARD.x - 2.4, YARD.z - 1.8, 0.9); box(cg, T.plankB, 1.8, 0.1, 1.1, 0, 0.62, 0); for (const e of [-1, 1]) { box(cg, T.plankA, 1.8, 0.3, 0.06, 0, 0.82, e * 0.52); mesh(cg, new THREE.CylinderGeometry(0.46, 0.46, 0.08, 12), T.beamLt, -0.1, 0.46, e * 0.66, { rx: Math.PI / 2 }); mesh(cg, new THREE.CylinderGeometry(0.1, 0.1, 0.14, 8), T.iron, -0.1, 0.46, e * 0.7, { rx: Math.PI / 2 }); }
      for (const e of [-1, 1]) beamTo(cg, T.beam, [0.85, 0.6, e * 0.38], [2.4, 0.08, e * 0.3], 0.07); for (let k = 0; k < 3; k++) sack(cg, rr(-0.6, 0.5), 0.68, rr(-0.3, 0.3)); }
    for (const [hx, hz, s] of [[YARD.x - 9.5, YARD.z + 7.5, 1.25], [YARD.x - 11.8, YARD.z + 4.8, 1.05], [YARD.x - 8.0, YARD.z + 10.2, 0.9]]) haystack(hx, hz, s);
    fence([[YARD.x + 6.5, YARD.z + 2.5], [YARD.x + 8.5, YARD.z - 3.0], [YARD.x + 8.0, YARD.z - 9.5]], 1.0); woodpile(YARD.x + 6.6, YARD.z - 7.6, 1.57);
    // ---- in the fields: scarecrows (rags on a cross, a straw hat, now and then a crow on the arm), stooks in rows on the stubble ----
    const scarecrow = (x, z, ry) => { const g = grp(x, z, ry), t = rr(-0.08, 0.08); box(g, T.beam, 0.1, 2.0, 0.1, 0, 1.0, 0, { rz: t }); box(g, T.beam, 1.5, 0.07, 0.07, 0, 1.45, 0, { rz: rr(-0.12, 0.12) });
      box(g, T.sack, 0.52, 0.72, 0.26, 0, 1.2, 0, { rz: t }); for (const e of [-1, 1]) box(g, T.sack, 0.42, 0.17, 0.2, e * 0.42, 1.44, 0, { rz: e * rr(0.05, 0.2) }); for (const e of [-1, 1]) mesh(g, new THREE.ConeGeometry(0.08, 0.22, 5), STRAW, e * 0.7, 1.44, 0, { rz: e * Math.PI / 2 });
      mesh(g, new THREE.SphereGeometry(0.17, 9, 7), T.sack, 0, 1.78, 0); mesh(g, new THREE.CylinderGeometry(0.32, 0.32, 0.03, 12), STRAW, 0, 1.93, 0, { rz: rr(-0.15, 0.15) }); mesh(g, new THREE.ConeGeometry(0.17, 0.2, 10), STRAW, 0, 2.03, 0);
      mesh(g, new THREE.ConeGeometry(0.2, 0.36, 6, 1, true), T.sack, 0, 0.75, 0, { rx: Math.PI });
      if (rnd() < 0.5) { const e = rnd() < 0.5 ? -1 : 1, cw = mesh(g, new THREE.SphereGeometry(0.09, 7, 5), T.iron, e * 0.55, 1.58, 0); cw.scale.set(1.5, 0.9, 0.8); mesh(g, new THREE.SphereGeometry(0.055, 6, 5), T.iron, e * 0.66, 1.66, 0); mesh(g, new THREE.ConeGeometry(0.02, 0.08, 4), STRAW, e * 0.73, 1.65, 0, { rz: -e * Math.PI / 2 }); }
      AO.push([x, z, 0.45, 0.4, 0.3]); };
    const stook = (x, z, ry) => { const g = grp(x, z, ry); for (let k = 0; k < 7; k++) { const a = k / 7 * 6.283, r = 0.13; mesh(g, new THREE.CylinderGeometry(0.05, 0.1, 0.85, 6), STRAW, Math.cos(a) * r, 0.42, Math.sin(a) * r, { rx: Math.sin(a) * 0.2, rz: -Math.cos(a) * 0.2 }); mesh(g, new THREE.ConeGeometry(0.09, 0.22, 6), STRAW, Math.cos(a) * r * 0.6, 0.92, Math.sin(a) * r * 0.6); } AO.push([x, z, 0.4, 0.35, 0.3]); };
    let nsc = 0, nst = 0; const near = (S, P, r) => Math.hypot(S.x - P.x, S.z - P.z) < r;
    for (const S of SEEDS) { if (!CROP[S.type] || S.x < MX0 + 6 || S.x > MX1 - 6 || S.z > MZ1 - 4 || S.z < GZ0 + 5) continue; const P = parcel(S.x, S.z); if (!P || P.s !== S || P.e < 3 || RG(S.x, S.z) < 3) continue;
      if ((S.type === 'wheat' || S.type === 'green' || S.type === 'barley') && nsc < 7 && !near(S, CAMP, 16) && rnd() < 0.6) { const px = S.x + rr(-2, 2), pz = S.z + rr(-2, 2); if (inCrop(px, pz, 2)) { scarecrow(px, pz, rr(-0.6, 0.6) + Math.PI / 4); SOLID.push([px, pz, 0.6]); nsc++; } }
      if (S.type === 'stubble' && nst < 5) { nst++; for (let r = -2; r <= 2; r++) for (let q = -3; q <= 3; q++) { const px = S.x + S.ca * q * 2.4 - S.sa * r * 3 + rr(-0.25, 0.25), pz = S.z + S.sa * q * 2.4 + S.ca * r * 3 + rr(-0.25, 0.25); if (inCrop(px, pz, 1.4) && parcel(px, pz).s === S && rnd() < 0.85) { stook(px, pz, rnd() * 6); SOLID.push([px, pz, 0.4]); } } } }
    // ---- hedgerows on some field edges (hawthorn, bramble, a hedge oak now and then), gaps where the tracks go through; lone oaks in the meadow corners ----
    for (let z = GZ0 + 3; z < MZ1 - 1; z += 1.1) for (let x = MX0 + 2; x < MX1 - 2; x += 1.1) { const X = x + rr(-0.4, 0.4), Z = z + rr(-0.4, 0.4), P = parcel(X, Z); if (!P || !P.o || P.e > 0.45 || RG(X, Z) < 1.6) continue;
      const pair = hh(Math.min(P.s.k, P.o.k), Math.max(P.s.k, P.o.k)); if (pair > 0.42 || (!CROP[P.s.type] && !CROP[P.o.type])) continue; if (Math.hypot(X - YARD.x, Z - YARD.z) < YARD.r + 2 || Math.hypot(X - CAMP.x, Z - CAMP.z) < CAMP.r + 2 || Math.hypot(X - MILL_A.x, Z - MILL_A.z) < 6) continue;
      if (fbm(X * 0.12 + pair * 40, Z * 0.12, 2) < 0.4) continue; if (rnd() < 0.035) { const t = nature('CommonTree_3', X, Z, rr(5.5, 8), rnd() * 6), w2 = rr(1.15, 1.45); t.scale.x *= w2; t.scale.z *= w2; AO.push([X, Z, 1.6, 1.3, 0.35]); } else nature(rnd() < 0.75 ? 'Bush_Common' : 'Bush_Common_Flowers', X, Z, rr(0.75, 1.35), rnd() * 6); }
    for (const S of SEEDS) { if (S.type !== 'meadow' || farmEdge(S.x, S.z) < 0.3 || S.z > MZ1 - 3 || Math.hypot(S.x - YARD.x, S.z - YARD.z) < YARD.r + 4 || Math.hypot(S.x - MILL_A.x, S.z - MILL_A.z) < 8 || RG(S.x, S.z) < 3 || rnd() < 0.4) continue; const t = nature('CommonTree_3', S.x, S.z, rr(6, 8.5), rnd() * 6), w2 = rr(1.2, 1.5); t.scale.x *= w2; t.scale.z *= w2; AO.push([S.x, S.z, 1.8, 1.5, 0.38]); }
    // ---- the ground layer: wheat and barley heads (low, baked into the ground), rank grass and cow parsley in the margins, weeds on the fallow ----
    for (let k = 0; k < 5200; k++) { const x = rr(MX0, MX1), z = rr(GZ0 + 1, MZ1), P = parcel(x, z); if (!P || RG(x, z) < 1) continue; const S = P.s;
      if ((S.type === 'wheat' || S.type === 'barley') && P.e > 0.8 && rnd() < 0.7) tuft(x, z, rr(0.32, 0.5), { pal: S.type === 'wheat' ? [0.62, 0.5, 0.22] : [0.6, 0.58, 0.34], spread: 1.5, n: 10 + (rnd() * 10 | 0), lean: 0.12 });
      else if (S.type === 'trampled' && P.e > 0.8 && rnd() < 0.35) tuft(x, z, rr(0.3, 0.45), { pal: [0.64, 0.52, 0.26], spread: 2.2, lean: 0.5 });
      else if (S.type === 'fallow' && rnd() < 0.5) tuft(x, z, rr(0.25, 0.5), { pal: rnd() < 0.5 ? [0.44, 0.44, 0.2] : [0.36, 0.38, 0.16], spread: 1.5 });
      else if (P.e < 0.9 && CROP[S.type] && rnd() < 0.55) tuft(x, z, rr(0.3, 0.55), { spread: 1.5, n: 14 + (rnd() * 10 | 0), flower: rnd() < 0.3 ? 1 : 0 }); }
  });
