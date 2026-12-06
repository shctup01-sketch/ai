  // =====================================================================================
  // 바람결 영지 FIELDS round the town (town metres, the same frame as town.js; x → east, z → south).
  //   BIOME: ground painters (run on the ground canvas after the roads), noGrass / noTree masks for the scatter passes,
  //   BLOCK: polygons nobody walks into (the sea), UNBLOCK: walkable holes cut back out of them (the jetty deck).
  //   Every zone draws with its own random stream, so adding a zone does not reshuffle the town.
  // =====================================================================================
  const sstep = (a, b, v) => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
  const BIOME = { paint: [], noGrass: () => false, noTree: () => false }, BLOCK = [], UNBLOCK = [];
  const zoneRng = (sd, fn) => { const keep = seed; seed = sd; fn(); seed = keep; };

  // ---------- 해안 모래밭 (Lv1~5, 게·갈매기·바다거북, 비선공): the west coast past the west gate ----------
  //   bands inland from the waterline: deep sea | shallows | surf + foam | wet sand | dry beach with wind ripples | dunes with marram grass | meadow
  //   set pieces: a fishing landing at the end of the west road (jetty, net racks, hut, boats), the rocky point with tide pools and sea stacks (north),
  //   gull pilings (old pier stumps), a wreck in the cove (south), a turtle nesting beach, a ruined beacon on the dune ridge, driftwood, sand fences
  const SHORE = z => -106 + 3.5 * Math.sin(z * 0.045 + 1) + 2.2 * Math.sin(z * 0.11 + 0.4) - 7 * Math.exp(-(((z + 28) / 7) ** 2)) + 4 * Math.exp(-(((z - 34) / 11) ** 2));
  const cd = (x, z) => x - SHORE(z) + (fbm(x * 0.09 + 40, z * 0.09, 3) - 0.5) * 3;   // metres inland from the waterline (< 0: in the sea)
  const COASTX = -58;   // nothing of the coast reaches east of this
  BIOME.noGrass = (x, z) => x < COASTX && cd(x, z) < 15;
  BIOME.noTree = (x, z) => x < COASTX && cd(x, z) < 31;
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
      let fo = 0; { const t = 1 - Math.abs(d + 0.3) / 0.55, br = fbm(X * 0.9 + 2, Z * 0.45, 3); if (t > 0 && br > 0.36) fo = Math.max(fo, t * Math.min(1, (br - 0.36) * 4)); }
      if (d < -0.6 && d > -3.2) { const lc = Math.abs(vn(X * 2.4 + 7, Z * 2.4) - 0.5); if (lc < 0.05) fo = Math.max(fo, (1 - lc / 0.05) * 0.55 * sstep(-3.2, -1, d)); }
      for (const [w0, a0] of [[-4.6, 0.55], [-8.4, 0.35]]) { const ww = w0 + Math.sin(Z * 0.07 + w0) * 1.1, t = 1 - Math.abs(d - ww) / 0.3, br = fbm(X * 0.5 + w0, Z * 0.22, 3); if (t > 0 && br > 0.48) fo = Math.max(fo, t * a0 * Math.min(1, (br - 0.48) * 5)); }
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
    function driftLog(x, z, ry, L, dk) { const g = grp(x, z, ry), m = cyl(g, dk ? driftDk : drift, 0.16, 0.22, L, 0, 0.14, 0, { rz: Math.PI / 2, seg: 8 }); m.rotation.y = rr(-0.1, 0.1); if (rnd() < 0.7) cyl(g, dk ? driftDk : drift, 0.03, 0.06, rr(0.35, 0.7), L * rr(-0.2, 0.3), 0.2, 0.16, { rx: rr(-1.3, -1.0), rz: rr(-0.4, 0.4), seg: 6 });
      if (rnd() < 0.6) { const r = new THREE.Mesh(new THREE.SphereGeometry(0.26, 8, 6), dk ? driftDk : drift); r.scale.set(1, 0.7, 1.2); r.position.set(-L / 2, 0.16, 0); r.castShadow = true; g.add(r); } AO.push([x, z, L / 2 * Math.abs(Math.cos(ry)) + 0.4, L / 2 * Math.abs(Math.sin(ry)) + 0.4, 0.38]); }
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
    { const pz = -28, px = SX(pz); for (const [dx, dz, h] of [[7, -1, 1.6], [4.5, 0.6, 2.2], [2, -0.4, 2.6], [-0.5, 0.8, 2.2], [-3, -0.6, 1.7], [-5.5, 0.4, 1.3], [-8, -0.2, 0.9], [9.5, 1.8, 1.1], [5.5, -2.4, 1.0], [0.5, 2.8, 0.9]]) rock(px + dx, pz + dz, h);
      for (let i = 0; i < 26; i++) stone(px + rr(-9, 10), pz + rr(-5, 5), rr(0.12, 0.45)); for (const [dx, dz, r] of [[3, 4.2, 1.3], [-1.5, 4.8, 0.9], [6.5, -4.4, 1.1], [0, -4, 0.8]]) TIDEPOOLS.push([px + dx, pz + dz, r, r * 0.65]);
      for (const [x, z, h] of [[SX(-31) - 7, -31, 4.6], [SX(-26) - 10.5, -26, 3.4], [SX(-34) - 4, -34, 2.2], [SX(-21) - 6, -21, 1.6]]) { rock(x, z, h, rnd() * 6, 2); rock(x + h * 0.3, z + h * 0.2, h * 0.55, rnd() * 6, 0); stone(x - h * 0.3, z + h * 0.35, h * 0.12); }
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
    // ---- marram grass: pale, wind-combed clumps thickening up the dunes, thin on the beach ----
    const MAR = [[0.46, 0.46, 0.26], [0.52, 0.5, 0.3], [0.4, 0.42, 0.22], [0.56, 0.52, 0.34]];
    let mg = 0; for (let k = 0; k < 30000 && mg < 1300; k++) { const z = rr(GZ0 + 2, GZ1 - 2), x = rr(GX0 + 2, COASTX), d = cd(x, z); if (d < 7 || d > 30) continue; if (rnd() > sstep(8, 24, d) * 0.9 + 0.04) continue; const cr = fbm(x * 0.16 + 4, z * 0.16, 3); if (cr < 0.47 && rnd() > 0.06) continue;
      const cnt = cr > 0.55 ? 4 + (rnd() * 6 | 0) : 1 + (rnd() * 2 | 0); for (let j = 0; j < cnt; j++) tuft(x + rr(-0.5, 0.5), z + rr(-0.4, 0.4), rr(0.35, 0.75), { pal: MAR[(rnd() * 4) | 0], lean: 1.4, spread: rr(1, 2), n: 10 + (rnd() * 14 | 0) }); mg++; }
    for (let k = 0; k < 220; k++) { const z = rr(GZ0 + 2, GZ1 - 2), x = rr(GX0 + 2, COASTX), d = cd(x, z); if (d < 9 || d > 24) continue; tuft(x, z, rr(0.14, 0.24), { pal: [0.36, 0.42, 0.38], spread: 3.2, lean: 2.2, n: 30 }); if (rnd() < 0.4) tuft(x + 0.2, z + 0.1, 0.2, { pal: [0.36, 0.42, 0.38], spread: 2.5, lean: 2, n: 14, flower: 1 }); }
  });
