  // =====================================================================================
  // TOWN LAYOUT (town frame, metres before the global WS scale). Rendered with the 45° camera.
  //   x → east, z → south. Walls at |x| < 50, |z| < 44. Gates where the two main roads cross the walls.
  // =====================================================================================
  const WALL = { x: 50, z: 44 };
  const ROADS = [
    { p: [[0, -12], [0, -30], [0.6, -44], [2.5, -56], [1.0, -70]], w: 6.0, main: 1 }, { p: [[0, 12], [0, 30], [-0.6, 44], [-2.2, 56], [-0.5, 70]], w: 6.0, main: 1 },
    { p: [[12, 0], [30, 0], [50, 0.4], [60, 2.5], [76, 1.5], [82.5, 0.8]], w: 6.0, main: 1 }, { p: [[82, 0.9], [87.5, -1.2], [92.5, -5.2], [96.5, -8.2], [101, -9.2], [104.5, -11.2], [106.5, -13.5]], w: 1.7, foot: 1 }, { p: [[-12, 0], [-30, 0], [-50, -0.4], [-60, -2.4], [-76, -1.0], [-84, -0.2], [-90.5, 0.8]], w: 6.0, main: 1 },
    // 풍차 들판: farm tracks (two wheel ruts with grass between, zones.js) from the end of the north road to the mill farmstead, the old mill and the west fields
    { p: [[1.0, -70], [-1.0, -75.5], [-5.0, -80.5], [-9.0, -84.0]], w: 3.0, farm: 1 }, { p: [[-1.0, -75.5], [5.5, -82], [13, -88.5], [21, -94], [29.5, -97.5]], w: 2.4, farm: 1 },
    { p: [[-19.0, -86.2], [-28, -85.2], [-38, -82.2], [-48, -78.5]], w: 2.2, farm: 1 },
    { p: [[-46, -24], [-26, -24], [0, -24], [26, -24], [46, -24]], w: 3.6 }, { p: [[-46, 24], [-26, 24], [0, 24], [26, 24], [46, 24]], w: 3.6 },
    { p: [[-26, -40], [-26, -24], [-26, 0], [-26, 24], [-26, 40]], w: 3.6 }, { p: [[26, -40], [26, -24], [26, 0], [26, 24], [26, 40]], w: 3.6 },
    { p: [[-0.5, 70], [2.5, 82], [-1.5, 95], [3.0, 108], [0.5, 122]], w: 3.4 }, { p: [[-2.0, 58.5], [-7.5, 58.5]], w: 2.6 }, { p: [[-0.9, 62], [6, 62]], w: 2.6 },
        { p: [[0.6, 89], [-5, 92.5], [-12, 96.5], [-19, 99.5], [-25, 101]], w: 1.5, foot: 1 }, { p: [[1.2, 101], [8, 103.5], [15, 102.8], [22, 100.5]], w: 1.5, foot: 1 },
  ];
  const PLAZAS = [{ x: 0, z: 0, rx: 14.5, rz: 14.5, cob: 1 }, { x: 28, z: 13, rx: 10, rz: 7.5, cob: 1 }, { x: -15, z: -4.5, rx: 8, rz: 3.2, cob: 1 }, { x: 37, z: -3.5, rx: 6, rz: 3 }, { x: -38, z: 34, rx: 11, rz: 8, field: 1 }, { x: -18, z: 58.5, rx: 11.5, rz: 7.8 }, { x: 14, z: 62, rx: 8.5, rz: 6.5 }];
  const FIELDS = [{ x: -38, z: 34, w: 17, d: 11 }];
  const segDist = (px, pz, ax, az, bx, bz) => { const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(px - ax - dx * t, pz - az - dz * t); };
  const roadGap = (x, z) => { let g = 1e9; for (const r of ROADS) for (let i = 0; i + 1 < r.p.length; i++) g = Math.min(g, segDist(x, z, r.p[i][0], r.p[i][1], r.p[i + 1][0], r.p[i + 1][1]) - r.w / 2); return g; };
  const ext = (w, d, ry) => { const c = Math.abs(Math.cos(ry)), s = Math.abs(Math.sin(ry)); return [c * w / 2 + s * d / 2, s * w / 2 + c * d / 2]; };
  const rectFree = (x, z, ex, ez, pad) => { for (const [fx, fz, fw, fd, fry] of FP) { const [fex, fez] = ext(fw, fd, fry); if (Math.abs(x - fx) < ex + fex + pad && Math.abs(z - fz) < ez + fez + pad) return false; }
    for (let u = -1; u <= 1; u += 0.125) for (const [px, pz] of [[x + u * ex, z - ez], [x + u * ex, z + ez], [x - ex, z + u * ez], [x + ex, z + u * ez]]) if (roadGap(px, pz) < 0.7) return false;
    for (const p of PLAZAS) if (((x - p.x) / (p.rx + ex)) ** 2 + ((z - p.z) / (p.rz + ez)) ** 2 < 1) return false;
    return Math.abs(x) + ex < WALL.x - 1.5 && Math.abs(z) + ez < WALL.z - 1.5; };
  const FACE = { S: 0, N: Math.PI, E: Math.PI / 2, W: -Math.PI / 2 };
  const LOG = [];

  // ---------- extra materials: canvas cloth for stalls, darker roof, thatch ----------
  const cloth = (a, b, stripe) => MAT(tex(2, 2, 96, (c, bb, W, H, pm) => { const n = stripe ? 8 : 1; for (let i = 0; i < n; i++) { c.fillStyle = rgb(...(i % 2 ? b : a)); c.fillRect(i * W / n, 0, W / n + 1, H); } for (let k = 0; k < 2500; k++) { c.fillStyle = rnd() < 0.5 ? 'rgba(0,0,0,.06)' : 'rgba(255,255,255,.05)'; c.fillRect(rnd() * W, rnd() * H, 2, 2); } for (let y = 0; y < H; y += 3) for (let x = 0; x < W; x += 3) { const q = fbm(x / pm * 2, y / pm * 2, 3); if (q > 0.55) { c.fillStyle = `rgba(40,30,18,${(q - 0.55) * 0.8})`; c.fillRect(x, y, 3, 3); } } }), { bumpScale: 0.005, side: THREE.DoubleSide });
  T.clothA = cloth([128, 52, 40], [176, 160, 124], 1); T.clothB = cloth([70, 84, 60], [168, 154, 116], 1); T.clothC = cloth([150, 136, 104]); T.clothD = cloth([64, 70, 92], [160, 150, 120], 1);
  T.roofC = qn('shake', 0) ? MAT(shakes([96, 80, 66], { moss: 1, rh: 0.2 }), { bumpScale: 0.09 }) : T.roofB;
  T.coal = new THREE.MeshStandardMaterial({ color: 0x2a1408, emissive: 0xff6a20, emissiveIntensity: 1.1, roughness: 1 });
  T.floorPlank = MAT(planks([96, 74, 52], { bh: 0.18 })); T.glassIn = new THREE.MeshStandardMaterial({ color: 0x2a2418, emissive: 0x6a3a10, emissiveIntensity: 0.25, roughness: 0.5 });
  T.plankC = MAT(planks([112, 92, 70])); T.plaster2 = MAT(plaster([150, 138, 112]), { bumpScale: 0.01 }); T.plaster3 = MAT(plaster([126, 116, 100]), { bumpScale: 0.01 }); T.stone2 = MAT(stones([124, 114, 98]), { bumpScale: 0.06 });
  T.sack = cloth([112, 94, 66]); T.patchRoof = MAT(shakes([140, 112, 80], { rh: 0.2 }), { bumpScale: 0.09 });
  T.thatch = MAT(shakes([118, 100, 62], { rh: 0.12 }), { bumpScale: 0.09 });
  const SHUT = [T.plankV, MAT(planks([58, 76, 62], { vertical: 1, bh: 0.16 })), MAT(planks([104, 54, 42], { vertical: 1, bh: 0.16 })), MAT(planks([60, 70, 92], { vertical: 1, bh: 0.16 })), MAT(planks([120, 104, 78], { vertical: 1, bh: 0.16 }))];
  const MATV = { plaster: [T.plaster, T.plaster2, T.plaster3], plankA: [T.plankA, T.plankC], plankB: [T.plankB, T.plankC], stone: [T.stone, T.stone2] };
  T.water = new THREE.MeshStandardMaterial({ color: 0x0f1618, roughness: 0.15, metalness: 0.1 });

  // ---------- builders ----------
  const SHOPQ = ['shop_weapon', 'shop_armor', 'shop_potion', 'shop_general', 'shop_weapon2', 'shop_magic'];
  function addFP(x, z, w, d, ry) { FP.push([x, z, w, d, ry || 0]); }
  function mkHouse(x, z, face, w, d, style, o) { o = o || {}; if (!o.tag && SHOPQ.length && (Math.hypot(x, z) < 27 || Math.hypot(x - 28, z - 13) < 17)) o.tag = SHOPQ.shift(); const ry = FACE[face], door = { side: 'front', kind: 'door', u: (rnd() < 0.5 ? -1 : 1) * rr(0.15, 0.3) * w, lamp: rnd() < 0.5 };
    const wins = (y, skipU, lit) => { const out = []; const n = Math.max(1, Math.floor((w - 1) / 2.1)); for (let i = 0; i < n; i++) { const u = -w / 2 + (i + 0.5) * w / n; if (skipU != null && Math.abs(u - skipU) < 1.3) continue; out.push({ side: 'front', kind: 'win', u, y, w: rr(0.7, 0.9) }); } out.push({ side: 'right', kind: 'win', u: rr(-0.5, 0.5), y, w: 0.7 }); out.push({ side: 'left', kind: 'win', u: rr(-0.5, 0.5), y, w: 0.7 }); if (rnd() < 0.6) out.push({ side: 'back', kind: 'win', u: rr(-w / 4, w / 4), y }); return out; };
    const chim = rnd() < 0.75 ? [rr(-w / 3, w / 3), rr(-0.3, 0.3) * d] : null; let floors, roof = o.roof || ['roofA', 'roofB', 'roofC'][(rnd() * 3) | 0], gableMat = 'plankV';
    if (style === 'stonePlank') floors = [{ h: 2.3, mat: 'stone', open: [Object.assign(door, { y: 0.12 }), ...wins(1.2, door.u)] }, { h: 2.1, mat: rnd() < 0.5 ? 'plankA' : 'plaster', frame: 0, jetty: 0.3, open: wins(0.75) }];
    else if (style === 'frame') floors = [{ h: 2.45, mat: 'plaster', frame: 1, skip: ['front1'], open: [Object.assign(door, { y: 0.1 }), ...wins(1.1, door.u)] }];
    else if (style === 'frame2') floors = [{ h: 2.3, mat: 'stone', open: [Object.assign(door, { y: 0.12 }), ...wins(1.2, door.u)] }, { h: 2.2, mat: 'plaster', frame: 1, jetty: 0.25, open: wins(0.8) }];
    else floors = [{ h: 2.4, mat: rnd() < 0.5 ? 'plankA' : 'plankB', open: [Object.assign(door, { y: 0.1 }), ...wins(1.1, door.u)] }];
    if (o.floors) floors = o.floors; for (const F of floors) if (MATV[F.mat] && !o.floors) F.matObj = MATV[F.mat][(rnd() * MATV[F.mat].length) | 0];
    const plain = !!o.floors || /inn|temple|warehouse/.test(o.tag || ''), two = floors.length > 1, V = plain ? {} : { shutMat: SHUT[(rnd() * SHUT.length) | 0], flowerBox: rnd() < 0.5, balcony: two && rnd() < 0.25, porch: !two && rnd() < 0.3 ? door.u : 0, lean: rnd() < 0.3 ? (rnd() < 0.5 ? -1 : 1) : 0, tower: two && w > 7 && rnd() < 0.15 ? [-w / 2 + 0.3, -d / 2 + 0.3, 1.2, floors.reduce((a, F) => a + F.h, 0) + 1.6] : null };
    if (!plain && !two && rnd() < 0.3) roof = 'thatch'; if (V.lean && floors.length > 1 && rnd() < 0.4) { V.stair = V.lean; V.lean = 0; }
    const g = house(Object.assign({ x, z, ry, w, d, tag: o.tag || 'house', plinth: o.plinth || 0.12, pitch: o.pitch || (roof === 'thatch' ? rr(0.85, 0.95) : rr(0.62, 0.9)), roof, ov: 0.35, eave: rr(0.38, 0.55), chimney: o.chimney !== undefined ? o.chimney : chim, gableWin: rnd() < 0.6 ? [0, 0.45] : null, gableMat, floors }, V));
    LOG.push({ t: o.tag || 'house', x, z, w, d, ry, face });
    // yard clutter by the door
    const fx = Math.sin(ry), fz = Math.cos(ry), sx = Math.cos(ry), sz = -Math.sin(ry), du = door.u, dpos = (u, out) => [x + sx * u + fx * (d / 2 + out), z + sz * u + fz * (d / 2 + out)];
    if (!o.bare) { const k = rnd(); const side = du > 0 ? -1 : 1; const [bx, bz] = dpos(du + side * rr(1.4, 2.4), 0.55); if (k < 0.4) { barrel(bx, bz, rr(0.85, 1), rnd() * 6); if (rnd() < 0.5) barrel(bx + rr(-0.7, 0.7), bz + rr(-0.5, 0.5), 0.9, rnd() * 6); } else if (k < 0.7) { crate(bx, bz, rr(0.55, 0.75), rnd()); if (rnd() < 0.5) crate(bx + 0.1, bz, 0.5, rnd(), 0.7); } else if (k < 0.85) { const [hx, hz] = dpos(-du, 1.2); woodpile(hx, hz, ry); } }
    return g; }
  function woodpile(x, z, ry) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); for (let r = 0; r < 4; r++) for (let i = 0; i < 6 - r; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 1.0, 7), T.beamLt); m.rotation.x = Math.PI / 2; m.position.set(-0.45 + i * 0.18 + r * 0.09, 0.09 + r * 0.16, rr(-0.06, 0.06)); m.castShadow = m.receiveShadow = true; g.add(m); } AO.push([x, z, 0.9, 0.6, 0.45]); }
  function pyramid(par, mat, r, h, x, y, z, segs) { const geo = new THREE.ConeGeometry(r, h, segs || 4, 1); geo.rotateY(Math.PI / (segs || 4)); geo.computeVertexNormals(); mUV(geo); const m = new THREE.Mesh(geo, mat); m.position.set(x, y + h / 2, z); m.castShadow = m.receiveShadow = true; par.add(m); return m; }
  function bellTower(x, z, s, h) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); box(g, T.stoneDark, s + 0.3, 0.5, s + 0.3, 0, 0.25, 0); box(g, T.stone, s, h, s, 0, h / 2, 0); box(g, T.stoneDark, s + 0.25, 0.25, s + 0.25, 0, h * 0.62, 0);
    for (const [a, b] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) { box(g, T.glass, a ? 0.05 : 1.0, 1.6, b ? 0.05 : 1.0, a * (s / 2 + 0.01), h - 1.4, b * (s / 2 + 0.01)); box(g, T.glass, a ? 0.05 : 0.4, 0.9, b ? 0.05 : 0.4, a * (s / 2 + 0.01), h * 0.45, b * (s / 2 + 0.01)); }
    box(g, T.stoneDark, s + 0.5, 0.3, s + 0.5, 0, h + 0.15, 0); pyramid(g, T.roofB, s * 0.9, s * 1.5, 0, h + 0.3, 0); addFP(x, z, s + 0.3, s + 0.3); AO.push([x, z, s, s, 0.5]); LOG.push({ t: 'belltower', x, z }); }
  function openShed(x, z, face, w, d, H, o) { o = o || {}; const ry = FACE[face], g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g);
    for (const cx of [-1, 0, 1]) for (const cz of [-1, 1]) if (cx || o.mid) box(g, T.beam, 0.22, H, 0.22, cx * (w / 2 - 0.12), H / 2, cz * (d / 2 - 0.12));
    if (o.backWall) box(g, T[o.backWall], w, H, 0.25, 0, H / 2, -d / 2 + 0.12); if (o.sideWall) box(g, T[o.sideWall], 0.25, H, d, -w / 2 + 0.12, H / 2, 0);
    box(g, T.beam, w + 0.1, 0.16, d + 0.1, 0, H - 0.08, 0); roof(g, T[o.roof || 'roofA'], w, d, H, o.pitch || 0.6, 0.3, 0.4); addFP(x, z, ...(ry % Math.PI ? [d, w] : [w, d]).map(v => v + 0.1), 0); AO.push([x, z, w / 2 + 0.8, d / 2 + 0.8, 0.45]); return g; }
  function forge(x, z, face) { const g = openShed(x, z, face, 8, 6, 2.6, { backWall: 'stone', sideWall: 'stone', roof: 'roofC', mid: 1 });
    box(g, T.stone, 1.8, 0.95, 1.6, -2.4, 0.47, -1.6); box(g, T.coal, 1.2, 0.06, 1.0, -2.4, 0.98, -1.6, { cast: false }); box(g, T.stone, 1.0, 6.2, 1.0, -2.6, 3.1, -2.2); box(g, T.stoneDark, 1.2, 0.2, 1.2, -2.6, 6.2, -2.2);
    const pl = new THREE.PointLight(0xff7a30, 1.4, 6, 2); pl.position.set(-2.4, 1.5, -1.2); g.add(pl);
    box(g, T.iron, 0.6, 0.25, 0.3, 0.2, 0.75, 0.2); box(g, T.iron, 0.25, 0.5, 0.25, 0.2, 0.35, 0.2); box(g, T.beamLt, 0.6, 0.15, 0.5, 0.2, 0.08, 0.2);
    box(g, T.plankB, 1.4, 0.6, 0.7, 2.6, 0.3, -1.8); box(g, T.water, 1.2, 0.02, 0.5, 2.6, 0.56, -1.8, { cast: false });
    for (let i = 0; i < 5; i++) box(g, T.iron, 0.05, rr(0.8, 1.2), 0.05, 1.2 + i * 0.18, 1.6, -2.75, { rz: rr(-0.1, 0.1) }); box(g, T.beam, 1.3, 0.08, 0.08, 1.55, 2.1, -2.75);
    barrel(x + 3, z + 3.6, 0.9, 0); LOG.push({ t: 'forge', x, z }); }
  function stable(x, z, face) { const g = openShed(x, z, face, 10, 6, 2.6, { backWall: 'plankV', roof: 'roofA', mid: 1 }); for (let i = -1; i <= 1; i++) box(g, T.plankB, 0.08, 1.2, 4.4, i * 3.3 + 1.65, 0.6, -0.6); for (const [hx, hz] of [[-3.6, -1.6], [0.2, -1.8], [3.8, -1.5]]) box(g, T.hay, 1.0, 0.5, 0.6, hx, 0.25, hz); box(g, T.plankB, 2.4, 0.5, 0.6, 0, 0.25, 2.2); box(g, T.water, 2.2, 0.02, 0.4, 0, 0.48, 2.2, { cast: false }); LOG.push({ t: 'stable', x, z }); }
  function stall(x, z, ry, cl) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); const W = rr(2.6, 3.4), D = 1.8;
    for (const a of [-1, 1]) { box(g, T.beam, 0.1, 2.3, 0.1, a * W / 2, 1.15, -D / 2); box(g, T.beam, 0.1, 1.9, 0.1, a * W / 2, 0.95, D / 2); }
    const cv2 = new THREE.Group(); cv2.position.set(0, 2.1, 0); cv2.rotation.x = 0.22; g.add(cv2); box(cv2, cl, W + 0.4, 0.03, D + 0.7, 0, 0, 0.1); box(cv2, cl, W + 0.4, 0.3, 0.02, 0, -0.15, D / 2 + 0.44);
    box(g, T.plankB, W - 0.1, 0.08, D * 0.7, 0, 0.85, 0.15); box(g, T.plankB, W - 0.1, 0.8, 0.06, 0, 0.42, D / 2 - 0.05);
    const goods = [T.hay, T.clothC, T.plankB, T.iron, T.beamLt]; for (let i = 0; i < 6; i++) { const s = rr(0.15, 0.35); box(g, goods[(rnd() * goods.length) | 0], s, s * rr(0.5, 1), s * rr(0.7, 1.2), rr(-W / 2 + 0.3, W / 2 - 0.3), 0.89 + s * 0.35, rr(-0.2, 0.5)); }
    if (rnd() < 0.6) barrel(x + Math.cos(ry) * (W / 2 + 0.5), z - Math.sin(ry) * (W / 2 + 0.5), 0.85, 0); else crate(x + Math.cos(ry) * (W / 2 + 0.5), z - Math.sin(ry) * (W / 2 + 0.5), 0.6, rnd());
    addFP(x, z, ...ext(W, D, ry).map(v => v * 2)); LOG.push({ t: 'stall', x, z }); }
  function monument(x, z) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); box(g, T.stoneDark, 4.2, 0.3, 4.2, 0, 0.15, 0); box(g, T.stoneDark, 3.4, 0.3, 3.4, 0, 0.45, 0); box(g, T.stone, 2.2, 1.4, 2.2, 0, 1.3, 0); box(g, T.stoneDark, 2.5, 0.2, 2.5, 0, 2.05, 0);
    const ob = new THREE.CylinderGeometry(0.42, 0.72, 6.5, 4, 3); ob.rotateY(Math.PI / 4); mUV(ob); const m = new THREE.Mesh(ob, T.stone); m.position.y = 2.15 + 3.25; m.castShadow = m.receiveShadow = true; g.add(m); pyramid(g, T.stoneDark, 0.6, 0.9, 0, 8.4, 0);
    box(g, T.iron, 0.16, 1.2, 0.16, 0, 9.6, 0); box(g, T.iron, 0.8, 0.14, 0.14, 0, 9.85, 0); addFP(x, z, 4.2, 4.2); AO.push([x, z, 3, 3, 0.5]); LOG.push({ t: 'monument', x, z }); }
  function flowerBed(x, z, s) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); for (const [a, b, w, d] of [[0, -1, s, 0.3], [0, 1, s, 0.3], [-1, 0, 0.3, s], [1, 0, 0.3, s]]) box(g, T.stoneDark, w, 0.35, d, a * (s / 2 - 0.15), 0.17, b * (s / 2 - 0.15)); box(g, T.beam, s - 0.5, 0.3, s - 0.5, 0, 0.15, 0, { cast: false });
    for (let i = 0; i < s * s * 3; i++) tuft(x + rr(-s / 2 + 0.4, s / 2 - 0.4), z + rr(-s / 2 + 0.4, s / 2 - 0.4), rr(0.18, 0.4), { flower: rnd() < 0.7, spread: 1.4 }).position.y = 0.3; addFP(x, z, s, s); }
  function brazier(x, z) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); for (let i = 0; i < 3; i++) { const a = i * 2.094; box(g, T.iron, 0.06, 1.1, 0.06, Math.cos(a) * 0.25, 0.55, Math.sin(a) * 0.25, { rz: Math.cos(a) * 0.15, rx: -Math.sin(a) * 0.15 }); }
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.25, 0.3, 10, 1, true), T.iron); b.position.y = 1.15; b.material.side = THREE.DoubleSide; b.castShadow = true; g.add(b); const c2 = new THREE.Mesh(new THREE.CircleGeometry(0.38, 10), T.coal); c2.rotation.x = -Math.PI / 2; c2.position.y = 1.2; g.add(c2);
    const pl = new THREE.PointLight(0xff8a3a, 1.2, 6, 2); pl.position.y = 1.6; g.add(pl); AO.push([x, z, 0.5, 0.4, 0.4]); }
  function noticeBoard(x, z, ry) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); for (const a of [-1, 1]) box(g, T.beam, 0.14, 2.2, 0.14, a * 0.9, 1.1, 0); box(g, T.plankB, 1.9, 1.1, 0.08, 0, 1.45, 0); pyramid(g, T.roofA, 1.4, 0.4, 0, 2.15, 0);
    const pap = new THREE.MeshStandardMaterial({ color: 0xb8ac8c, roughness: 1 }); for (let i = 0; i < 5; i++) { const m = box(g, pap, rr(0.25, 0.4), rr(0.3, 0.45), 0.01, rr(-0.65, 0.65), rr(1.15, 1.75), 0.05, { rz: rr(-0.1, 0.1) }); m.material = pap; } AO.push([x, z, 1.2, 0.5, 0.4]); }
  function logWall(pts, gates) { // palisade of sharpened logs; gates = list of [x, z, halfWidth]
    const LOGM = T.beam; for (let i = 0; i + 1 < pts.length; i++) { const [x0, z0] = pts[i], [x1, z1] = pts[i + 1], L = Math.hypot(x1 - x0, z1 - z0), n = Math.round(L / 0.36);
      for (let k = 0; k < n; k++) { const t = (k + 0.5) / n, x = x0 + (x1 - x0) * t + rr(-0.03, 0.03), z = z0 + (z1 - z0) * t + rr(-0.03, 0.03); if (gates.some(([gx, gz, hw]) => Math.hypot(x - gx, z - gz) < hw)) continue; const h = rr(2.7, 3.2), r = rr(0.15, 0.19);
        const geo = new THREE.CylinderGeometry(r * 0.95, r, h, 7); mUV(geo); const m = new THREE.Mesh(geo, LOGM); m.position.set(x, h / 2, z); m.rotation.set(rr(-0.03, 0.03), rnd() * 6, rr(-0.03, 0.03)); m.castShadow = m.receiveShadow = true; G.add(m);
        const tip = new THREE.ConeGeometry(r * 0.95, 0.45, 7); mUV(tip); const q = new THREE.Mesh(tip, T.beamLt); q.position.set(x, h + 0.22, z); q.castShadow = true; G.add(q); }
      // inner walkway rail
      // (broken at the gates: a rail across a gateway reads as a bar across the road)
      const ry = -Math.atan2(z1 - z0, x1 - x0), cut = [0, 1]; for (const [gx, gz, hw] of gates) { const t = ((gx - x0) * (x1 - x0) + (gz - z0) * (z1 - z0)) / (L * L); if (t > 0 && t < 1 && Math.hypot(x0 + (x1 - x0) * t - gx, z0 + (z1 - z0) * t - gz) < 0.5) cut.push(t - hw / L, t + hw / L); }
      cut.sort((a, b) => a - b); const rg = new THREE.Group(); G.add(rg); /* one item, as the whole rail was: the exporter's clusters and unit ids stay put */ for (let q = 0; q + 1 < cut.length; q += 2) { const a = Math.max(0, cut[q]), b = Math.min(1, cut[q + 1]); if (b - a > 0.01) box(rg, T.beamLt, L * (b - a), 0.14, 0.12, x0 + (x1 - x0) * (a + b) / 2, 1.9, z0 + (z1 - z0) * (a + b) / 2, { ry }); } } }
  function watchTower(x, z, s, h) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); for (const a of [-1, 1]) for (const b of [-1, 1]) { box(g, T.beam, 0.3, h + 1.2, 0.3, a * s / 2, (h + 1.2) / 2, b * s / 2); { const dx = s - 0.3, y0 = 0.45, y1 = h - 0.2, Lb = Math.hypot(dx, y1 - y0); box(g, T.beam, 0.12, Lb, 0.12, 0, (y0 + y1) / 2, b * (s / 2 + 0.21 + (a > 0 ? 0 : 0.12)), { rz: a * Math.atan2(dx, y1 - y0) }); } }   /* X braces: each runs from one post's foot to the other post's top, on the face, touching both */
    box(g, T.plankB, s + 0.6, 0.15, s + 0.6, 0, h, 0); for (const [a, b] of [[0, 1], [0, -1], [1, 0], [-1, 0]]) box(g, T.plankV, a ? 0.08 : s + 0.6, 1.0, b ? 0.08 : s + 0.6, a * (s / 2 + 0.3), h + 0.55, b * (s / 2 + 0.3)); pyramid(g, T.roofA, s * 0.95, 1.6, 0, h + 1.2, 0);
    addFP(x, z, s + 0.3, s + 0.3); AO.push([x, z, s * 0.8, s * 0.8, 0.45]); }
  function gate(x, z, alongX) { // two towers either side of the road and a beam across
    const o = 4.4; if (alongX) { watchTower(x - o, z, 2.4, 4.2); watchTower(x + o, z, 2.4, 4.2); box(G, T.beam, 2 * o + 0.6, 0.35, 0.35, x, 4.9, z); } else { watchTower(x, z - o, 2.4, 4.2); watchTower(x, z + o, 2.4, 4.2); box(G, T.beam, 0.35, 0.35, 2 * o + 0.6, x, 4.9, z); } LOG.push({ t: 'gate', x, z }); }
  function windmill(x, z) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); const t = new THREE.CylinderGeometry(2.0, 2.7, 8.5, 12, 3); mUV(t); const m = new THREE.Mesh(t, T.plaster); m.position.y = 4.25; m.castShadow = m.receiveShadow = true; g.add(m); box(g, T.stoneDark, 6, 0.4, 6, 0, 0.2, 0);
    pyramid(g, T.roofA, 2.6, 2.8, 0, 8.4, 0, 12); const hub = new THREE.Group(); hub.position.set(0, 8.3, 2.5); hub.rotation.z = 0.35; g.add(hub); box(hub, T.beam, 0.4, 0.4, 0.6, 0, 0, 0);
    for (let i = 0; i < 4; i++) { const arm = new THREE.Group(); arm.rotation.z = i * Math.PI / 2; hub.add(arm); box(arm, T.beam, 0.16, 6.2, 0.12, 0, 3.2, 0.25); const sail = box(arm, T.clothC, 1.3, 5.0, 0.03, 0.75, 3.6, 0.3, { cast: true }); for (let k = 0; k < 5; k++) box(arm, T.beamLt, 1.4, 0.05, 0.05, 0.72, 1.3 + k * 1.1, 0.32); }
    const door = box(g, T.plankDoor, 1.1, 1.9, 0.1, 0, 0.95, 2.62); addFP(x, z, 5.4, 5.4); AO.push([x, z, 3.2, 3, 0.5]); LOG.push({ t: 'windmill', x, z }); }
  function lampPostAt(x, z) { lampPost(x, z); }

  // ---------- big pieces first ----------
  monument(0, 0); for (const [a, b] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) flowerBed(a * 7.6, b * 7.6, 3.2); for (const [x, z] of [[10.4, 4.2], [-10.4, -4.2], [4.2, -10.4], [-4.2, 10.4]]) brazier(x, z);
  noticeBoard(5.4, 10.8, 0.4);
  mkHouse(15.5, -8.6, 'S', 14, 8, 'stonePlank', { tag: 'inn', roof: 'roofA', chimney: [-4.5, -1], bare: 1 }); { const inn = LOG[LOG.length - 1]; } box(G, T.beam, 0.12, 2.6, 0.12, 8.0, 1.3, -3.9); box(G, T.beam, 1.0, 0.1, 0.1, 8.45, 2.5, -3.9); box(G, T.plankB, 0.8, 0.55, 0.06, 8.6, 2.1, -3.9);
  barrel(23.2, -3.8, 1, 0); barrel(22.4, -4.0, 0.95, 1); crate(10.0, -3.9, 0.7, 0.2);
  stable(37, -8.2, 'S'); fence([[31.5, -4.4], [31.5, -2.8], [42.5, -2.8], [42.5, -4.4]], 1.0); haystack(44.5, -10, 1.0); haystack(45.2, -6.8, 0.8);
  mkHouse(-15, -12, 'S', 16, 9, 'stone', { tag: 'temple', roof: 'roofB', pitch: 0.95, plinth: 0.3, chimney: null, bare: 1, floors: [{ h: 5.0, mat: 'stone', open: [{ side: 'front', kind: 'door', u: 0, y: 0.3, w: 1.8, h: 2.9 }, { side: 'front', kind: 'win', u: -4.6, y: 1.6, w: 0.9, h: 2.2, shut: false }, { side: 'front', kind: 'win', u: 4.6, y: 1.6, w: 0.9, h: 2.2, shut: false }, { side: 'right', kind: 'win', u: -1.5, y: 1.6, w: 0.9, h: 2.2, shut: false }, { side: 'right', kind: 'win', u: 1.5, y: 1.6, w: 0.9, h: 2.2, shut: false }, { side: 'left', kind: 'win', u: 0, y: 1.6, w: 0.9, h: 2.2, shut: false }] }] });
  bellTower(-20, -20.4, 3.4, 10.5); for (const x of [-20, -10]) flowerBed(x, -5.6, 2.2);
  forge(9.4, 12.2, 'W'); mkHouse(38, 32, 'N', 12, 8, 'plank', { tag: 'warehouse', roof: 'roofC', chimney: null, bare: 1, floors: [{ h: 3.2, mat: 'plankB', open: [{ side: 'front', kind: 'door', u: 0, y: 0.1, w: 2.4, h: 2.6 }, { side: 'front', kind: 'win', u: -4, y: 1.6 }, { side: 'front', kind: 'win', u: 4, y: 1.6 }] }] });
  for (let i = 0; i < 4; i++) crate(33.2 + i * 0.8, 27.0, 0.7, rnd() * 0.3); crate(33.6, 27.0, 0.6, 0.2, 0.7); barrel(43.4, 27.4, 1, 0); barrel(44.2, 27.6, 0.95, 0);
  mkHouse(-15, 9.6, 'N', 10, 7, 'frame2', { tag: 'chief', roof: 'roofB', bare: 0 });
  windmill(-41, 12); for (const f of FIELDS) { fence([[f.x - f.w / 2 - 0.6, f.z - f.d / 2 - 0.6], [f.x + f.w / 2 + 0.6, f.z - f.d / 2 - 0.6], [f.x + f.w / 2 + 0.6, f.z + f.d / 2 + 0.6], [f.x - f.w / 2 - 0.6, f.z + f.d / 2 + 0.6], [f.x - f.w / 2 - 0.6, f.z - f.d / 2 + 2.5]], 1.0); haystack(f.x + f.w / 2 + 2.2, f.z - 2, 1.1); haystack(f.x + f.w / 2 + 2.6, f.z + 1.2, 0.8); }
  { const cl = [T.clothA, T.clothB, T.clothC, T.clothD]; const m = PLAZAS[1]; for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2 + 0.3, x = m.x + Math.cos(a) * (m.rx - 1.2), z = m.z + Math.sin(a) * (m.rz - 1.0); if (Math.abs(x - 26) < 2.6) continue; stall(x, z, Math.atan2(m.x - x, m.z - z), cl[i % 4]); } well(m.x, m.z); }
  well(-6.5, -20.0); well(-32.5, 18.0);
  // gates and the wall
  gate(1.0, -WALL.z, true); gate(-1.0, WALL.z, true); gate(WALL.x, 0.6, false); gate(-WALL.x, -0.6, false); for (const [a, b] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) watchTower(a * WALL.x, b * WALL.z, 2.6, 4.4);
  logWall([[-WALL.x, -WALL.z], [WALL.x, -WALL.z], [WALL.x, WALL.z], [-WALL.x, WALL.z], [-WALL.x, -WALL.z]], [[1.0, -WALL.z, 5.6], [-1.0, WALL.z, 5.6], [WALL.x, 0.6, 5.6], [-WALL.x, -0.6, 5.6], ...[[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([a, b]) => [a * WALL.x, b * WALL.z, 1.6])]);
  // lamps along the main roads
  for (const r of ROADS.filter(r => r.main)) for (let i = 0; i + 1 < r.p.length; i++) { const [x0, z0] = r.p[i], [x1, z1] = r.p[i + 1], L = Math.hypot(x1 - x0, z1 - z0), nx = -(z1 - z0) / L, nz = (x1 - x0) / L; for (let s = 6; s < L; s += 13) { const x = x0 + (x1 - x0) * s / L + nx * (r.w / 2 + 0.7) * (s % 26 < 13 ? 1 : -1), z = z0 + (z1 - z0) * s / L + nz * (r.w / 2 + 0.7) * (s % 26 < 13 ? 1 : -1); if (Math.abs(x) < WALL.x - 2 && Math.abs(z) < WALL.z - 2 && rectFree(x, z, 0.3, 0.3, 0.2)) lampPostAt(x, z); } }

  // ---------- houses: walk each lane side and fill gaps ----------
  const STY = ['stonePlank', 'frame', 'frame2', 'plank', 'frame', 'plank'];
  const fillLane = (axis, at, from, to, side, faceTo) => { let u = from + rr(0, 2); while (u < to) { const w = rr(6, 9), d = rr(5, 6.5), dist = 1.8 + rr(1.3, 2.4) + d / 2, ry = FACE[faceTo]; const x = axis === 'z' ? u + w / 2 : at + side * dist, z = axis === 'z' ? at + side * dist : u + w / 2; const [ex, ez] = ext(w, d, ry);
      if (rectFree(x, z, ex, ez, 1.6)) { mkHouse(x, z, faceTo, w, d, STY[(rnd() * STY.length) | 0]); u += w + rr(1.0, 2.2); } else u += 1.2; } };
  for (const at of [-24, 24]) { fillLane('z', at, -48, 48, -1, 'S'); fillLane('z', at, -48, 48, 1, 'N'); }
  for (const at of [-26, 26]) { fillLane('x', at, -42, 42, -1, 'E'); fillLane('x', at, -42, 42, 1, 'W'); }
  for (const at of [0]) { fillLane('x', at, -42, 42, -1, 'E'); fillLane('x', at, -42, 42, 1, 'W'); fillLane('z', at, -48, 48, -1, 'S'); fillLane('z', at, -48, 48, 1, 'N'); }
  // second row of houses behind the first where there is still room (back lots facing the walls get gardens instead)
  for (let k = 0; k < qn('fill', 1400); k++) { const x = rr(-46, 46), z = rr(-40, 40), w = rr(4.8, 8.5), d = rr(4.6, 6.5), f = ['S', 'N', 'E', 'W'][(rnd() * 4) | 0], [ex, ez] = ext(w, d, FACE[f]); if (rectFree(x, z, ex, ez, 1.7) && roadGap(x, z) < 14) mkHouse(x, z, f, w, d, STY[(rnd() * STY.length) | 0]); }


  // ---------- outside the south gate: training yard (west of the road), hunters' camp (east), and the meadow hunting ground beyond ----------
  function weaponRack(x, z, ry) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); for (const a of [-1, 1]) box(g, T.beam, 0.12, 1.5, 0.12, a * 0.9, 0.75, 0); box(g, T.beamLt, 2.0, 0.1, 0.12, 0, 1.35, 0); box(g, T.beamLt, 2.0, 0.1, 0.3, 0, 0.12, 0.12);
    for (let i = 0; i < 5; i++) { const u = -0.7 + i * 0.35, sp = i % 2; box(g, sp ? T.beam : T.iron, sp ? 0.05 : 0.07, sp ? 1.9 : 1.25, sp ? 0.05 : 0.02, u, sp ? 0.95 : 0.7, 0.14, { rx: -0.18 }); if (!sp) box(g, T.iron, 0.22, 0.04, 0.05, u, 1.28, 0.08, { rx: -0.18 }); if (sp) box(g, T.iron, 0.07, 0.25, 0.03, u, 1.98, -0.03, { rx: -0.18 }); }
    AO.push([x, z, 1.2, 0.5, 0.4]); }
  function archeryTarget(x, z, ry) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); box(g, T.beam, 0.08, 1.6, 0.08, -0.5, 0.75, -0.25, { rz: 0.25 }); box(g, T.beam, 0.08, 1.6, 0.08, 0.5, 0.75, -0.25, { rz: -0.25 }); box(g, T.beam, 0.08, 1.5, 0.08, 0, 0.7, -0.75, { rx: 0.45 });
    const d = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.22, 20), T.hay); d.rotation.x = Math.PI / 2 - 0.12; d.position.set(0, 1.25, 0); d.castShadow = d.receiveShadow = true; g.add(d);
    for (const [r, col] of [[0.5, 0x8a2a1e], [0.36, 0xb8ac8c], [0.22, 0x8a2a1e], [0.09, 0xd8c878]]) { const m = new THREE.Mesh(new THREE.CircleGeometry(r, 20), new THREE.MeshStandardMaterial({ color: col, roughness: 0.95 })); m.position.set(0, 1.25 + 0.012 * (0.6 - r) * 10, 0.115); m.rotation.x = -0.12; g.add(m); }
    for (let i = 0; i < 3; i++) box(g, T.beamLt, 0.02, 0.02, 0.55, rr(-0.3, 0.3), 1.25 + rr(-0.3, 0.3), 0.3, { rx: rr(-0.2, 0.2), ry: rr(-0.2, 0.2) }); AO.push([x, z, 0.8, 0.6, 0.4]); }
  function bannerPole(x, z, cl, h) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); h = h || 4.2; box(g, T.beam, 0.14, h, 0.14, 0, h / 2, 0); box(g, T.beam, 1.1, 0.08, 0.08, 0.5, h - 0.15, 0); box(g, cl, 0.9, 1.6, 0.03, 0.55, h - 1.0, 0.02); box(g, T.iron, 0.18, 0.18, 0.18, 0, h + 0.05, 0); AO.push([x, z, 0.4, 0.4, 0.4]); }
  function tent(x, z, ry, cl, w, d) { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; G.add(g); w = w || 3.2; d = d || 3.8; const hh = 2.2, a = Math.atan2(hh, w / 2), L = Math.hypot(hh, w / 2);
    for (const sg of [-1, 1]) { const m = box(g, cl, L, 0.04, d, sg * w / 4, hh / 2, 0, { rz: sg * -a }); } box(g, T.beam, 0.1, 0.1, d + 0.4, 0, hh + 0.02, 0); for (const b of [-1, 1]) box(g, T.beam, 0.09, hh + 0.1, 0.09, 0, (hh + 0.1) / 2, b * (d / 2 + 0.1));
    box(g, T.clothC, w * 0.42, hh * 0.8, 0.03, -w * 0.18, hh * 0.38, d / 2 - 0.02, { rz: -0.35 }); for (const sg of [-1, 1]) box(g, T.beamLt, 0.04, 0.04, 1.0, sg * (w / 2 + 0.5), 0.15, d / 2 + 0.2, { rz: sg * 0.9 });
    addFP(x, z, ...ext(w + 0.4, d + 0.4, ry).map(v => v * 2)); AO.push([x, z, w / 2 + 0.4, d / 2 + 0.4, 0.45]); }
  function campfire(x, z) { const g = new THREE.Group(); g.position.set(x, 0, z); G.add(g); for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2; const st = new THREE.Mesh(new THREE.DodecahedronGeometry(rr(0.13, 0.18), 0), T.stoneDark); st.position.set(Math.cos(a) * 0.62, 0.08, Math.sin(a) * 0.62); st.rotation.set(rnd() * 3, rnd() * 3, 0); st.castShadow = st.receiveShadow = true; g.add(st); }
    for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 0.9, 7), T.beam); m.rotation.set(Math.PI / 2 - 0.5, i * Math.PI / 2 + 0.3, 0); m.position.set(Math.cos(i * Math.PI / 2 + 0.3) * 0.15, 0.25, Math.sin(i * Math.PI / 2 + 0.3) * 0.15); m.castShadow = true; g.add(m); }
    const c2 = new THREE.Mesh(new THREE.CircleGeometry(0.42, 12), T.coal); c2.rotation.x = -Math.PI / 2; c2.position.y = 0.03; g.add(c2); const pl = new THREE.PointLight(0xff8a3a, 1.4, 7, 2); pl.position.y = 0.8; g.add(pl);
    for (const [a, r] of [[0.4, 1.9], [2.4, 1.8], [4.3, 2.0]]) { const lg = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.19, 1.6, 9), T.beamLt); lg.rotation.set(0, -a, Math.PI / 2); lg.position.set(Math.cos(a) * r, 0.18, Math.sin(a) * r); lg.rotation.order = 'YXZ'; lg.rotation.y = -a + Math.PI / 2; lg.castShadow = lg.receiveShadow = true; g.add(lg); }
    AO.push([x, z, 1.4, 1.4, 0.35]); }
  function ruinWall(x0, z0, x1, z1, hmax) { const L = Math.hypot(x1 - x0, z1 - z0), n = Math.round(L / 0.9), ry = -Math.atan2(z1 - z0, x1 - x0); for (let k = 0; k < n; k++) { const t = (k + 0.5) / n, h = Math.max(0.35, hmax * (0.35 + 0.65 * Math.abs(Math.sin(t * 5.3 + x0))) * rr(0.6, 1)); box(G, rnd() < 0.5 ? T.stone : T.stone2, L / n + 0.04, h, 0.7, x0 + (x1 - x0) * t, h / 2, z0 + (z1 - z0) * t, { ry: ry + rr(-0.03, 0.03) }); if (rnd() < 0.3) stone(x0 + (x1 - x0) * t + rr(-1.2, 1.2), z0 + (z1 - z0) * t + rr(-1.2, 1.2), rr(0.2, 0.4)); }
    addFP((x0 + x1) / 2, (z0 + z1) / 2, Math.abs(x1 - x0) + 0.8, Math.abs(z1 - z0) + 0.8); AO.push([(x0 + x1) / 2, (z0 + z1) / 2, Math.abs(x1 - x0) / 2 + 0.6, Math.abs(z1 - z0) / 2 + 0.6, 0.4]); }
  function rock(x, z, h, ry, k) { nature(['Rock_Medium_1', 'Rock_Medium_2', 'Rock_Medium_3'][k == null ? (rnd() * 3) | 0 : k], x, z, h, ry == null ? rnd() * 6 : ry); addFP(x, z, h * 1.3, h * 1.3); AO.push([x, z, h * 0.8, h * 0.7, 0.4]); }
  function fallenLog(x, z, ry, L) { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.33, L, 10), T.beam); mUV(m.geometry); m.rotation.order = 'YXZ'; m.rotation.set(Math.PI / 2, ry, 0); m.position.set(x, 0.2, z); m.castShadow = m.receiveShadow = true; G.add(m);
    // contact shade and grass along the log's own axis, so it sits in the ground
    const ax = Math.sin(ry), az = Math.cos(ry), px = az, pz = -ax; for (let t = -L / 2; t <= L / 2 + 0.01; t += 0.35) { AO.push([x + ax * t, z + az * t, 0.5, 0.42, 0.5]); for (const sg of [-1, 1]) if (rnd() < 0.55) tuft(x + ax * t + px * sg * rr(0.26, 0.42), z + az * t + pz * sg * rr(0.26, 0.42), rr(0.12, 0.28)); } }
  { // training yard: fenced, gap on the road side; racks, archery butts, hay, a banner, benches, the instructor's shelter
    const X0 = -29, X1 = -7, Z0 = 51.5, Z1 = 65.5;
    fence([[X1, 56.2], [X1, Z0], [X0, Z0], [X0, Z1], [X1, Z1], [X1, 60.8]], 1.05);
    weaponRack(-22, 52.6, 0); weaponRack(-14.5, 52.6, 0);
    for (const zz of [55.5, 59, 62.5]) archeryTarget(-27.6, zz, Math.PI / 2);
    openShed(-11.2, 53.3, 'S', 4.6, 2.6, 2.4, { roof: 'roofA', backWall: 'plankV' }); box(G, T.plankB, 2.6, 0.08, 0.6, -11.2, 0.8, 53.0); box(G, T.plankB, 0.1, 0.8, 0.1, -12.3, 0.4, 53.0); box(G, T.plankB, 0.1, 0.8, 0.1, -10.1, 0.4, 53.0);
    for (const [hx, hz, hs] of [[-27.5, 64.2, 0.7], [-25.8, 64.6, 0.55], [-8.6, 64.4, 0.6]]) haystack(hx, hz, hs);
    for (const [bx, bz] of [[-20, 64.6], [-16.5, 64.6]]) { box(G, T.plankB, 2.2, 0.08, 0.45, bx, 0.48, bz); for (const a of [-1, 1]) box(G, T.beam, 0.1, 0.46, 0.4, bx + a * 0.95, 0.23, bz); }
    barrel(-8.2, 52.4, 0.9, 0); barrel(-8.9, 52.3, 0.85, 1); crate(-24.8, 52.5, 0.6, 0.3); bannerPole(-6.4, 55.6, T.clothA, 4.4); bannerPole(-6.4, 61.4, T.clothA, 4.4); LOG.push({ t: 'training', x: -18, z: 58.5 }); }
  { // hunters' camp: two tents round a fire, supplies, a notice board for the hunting ground
    tent(10.2, 58.6, 0.5, T.clothC, 3.0, 3.6); tent(18.2, 59.4, -0.6, T.clothB, 3.2, 3.8); campfire(14, 63.2);
    for (const [cx, cz] of [[19.5, 65.5], [20.3, 65.0]]) barrel(cx, cz, 0.9, rnd()); crate(8.6, 64.8, 0.65, 0.4); crate(9.3, 65.3, 0.5, 0.1, 0.65); woodpile(20.6, 62.2, 1.4);
    noticeBoard(6.2, 66.6, 0.3); bannerPole(5.4, 57.6, T.clothB, 3.8); lampPostAt(4.2, 66.0); LOG.push({ t: 'camp', x: 14, z: 62 }); }
  { // the meadow: rock outcrops, an old ruin, fallen logs; the wolf den at the far east end
    ruinWall(-38, 96, -26, 96, 2.0); ruinWall(-38, 96, -38, 106, 1.6); ruinWall(-31, 106, -38, 106, 1.2); rock(-32, 101, 1.4);
    for (const [rx, rz, rh] of [[34, 110, 3.2], [38, 108, 2.6], [36.5, 113.5, 2.4], [31, 113, 1.8], [40.5, 112, 1.6]]) rock(rx, rz, rh); for (let i = 0; i < 10; i++) stone(rr(29, 42), rr(104, 117), rr(0.15, 0.4));
    for (const [rx, rz, rh] of [[-18, 80, 1.3], [22, 84, 1.1], [-42, 84, 1.6], [12, 98, 1.0], [-12, 112, 1.5], [44, 88, 1.2], [-48, 116, 1.8]]) rock(rx, rz, rh);
    fallenLog(-22, 90, 0.6, 4.2); fallenLog(18, 104, -0.9, 3.6); fallenLog(40, 76, 0.2, 3.8); fallenLog(-6, 118, 1.2, 4.4); campfire(-28.5, 101.5); }

/*ZONES*/
  // ---------- greenery ----------
  const treeOK = (x, z, r) => roadGap(x, z) > r && rectFree(x, z, 0.6, 0.6, r * 0.8) !== false;
  const inWall = (x, z) => Math.abs(x) < WALL.x + 1.5 && Math.abs(z) < WALL.z + 1.5;
  const treeFree = (x, z, r) => { if (BIOME.noTree(x, z) || roadGap(x, z) < r + 0.5) return false; for (const [fx, fz, fw, fd, fry] of FP) { const [ex, ez] = ext(fw, fd, fry); if (Math.abs(x - fx) < ex + r && Math.abs(z - fz) < ez + r) return false; } for (const p of PLAZAS) if (((x - p.x) / (p.rx + r)) ** 2 + ((z - p.z) / (p.rz + r)) ** 2 < 1) return false; return true; };
  let trees = 0; for (let k = 0; k < 9000 && trees < qn('trees', 260); k++) { const x = rr(GX0 + 2, GX1 - 2), z = rr(GZ0 + 2, GZ1 - 2), inside = inWall(x, z), wild = fbm(x * 0.05 + 3, z * 0.05, 3); if (inside ? rnd() > 0.05 : rnd() > (wild - 0.3) * 1.6) continue; if (Math.abs(Math.abs(x) - WALL.x) < 4 && Math.abs(z) < WALL.z + 4) continue; if (Math.abs(Math.abs(z) - WALL.z) < 4 && Math.abs(x) < WALL.x + 4) continue; if (z > WALL.z + 4 && Math.abs(x) < 46 && z < GZ1 - 6 && rnd() < 0.72) continue; if (z > WALL.z + 4 && z < 70 && Math.abs(x) < 34) continue;
    const kind = rnd(), h = rr(4.5, 8); if (!treeFree(x, z, 2)) continue; nature(kind < 0.45 ? 'CommonTree_3' : kind < 0.8 ? 'Pine_2' : kind < 0.95 ? 'Pine_1' : 'DeadTree_1', x, z, h, rnd() * 6).scale.multiplyScalar(1); AO.push([x, z, 1.6, 1.2, 0.35]); trees++; }
  for (let k = 0; k < 3000; k++) { const x = rr(GX0 + 2, GX1 - 2), z = rr(GZ0 + 2, GZ1 - 2); if (!treeFree(x, z, 0.8) || rnd() > 0.35) continue; nature(rnd() < 0.3 ? 'Bush_Common_Flowers' : rnd() < 0.5 ? 'Bush_Common' : rnd() < 0.5 ? 'Fern_1' : 'Plant_1', x, z, rr(0.4, 1.0), rnd() * 6); if (rnd() < 0.15) stone(x + rr(-1, 1), z + rr(-1, 1), rr(0.15, 0.4)); }
  /*VIGN*/
  console.warn('TOWN', JSON.stringify({ houses: LOG.filter(l => l.t === 'house').length, all: LOG.length, trees, fp: FP.length }));
  { const xb = qn('xray', -1), xa = qn('xall', 0), xo = qn('xop', 0.3); if (xb >= 0 || xa) for (const B of BLD) if (xa || B.bid === xb) B.gS.traverse(m => { if (!m.isMesh || (qn('xwall', 0) && m.userData.layer === 'shell')) return; m.material = m.material.clone(); m.material.colorWrite = false; m.material.depthWrite = false; }); const op = qn('dopen', 0); if (op) { for (const B of BLD) B.gD.children.forEach(h => h.rotation.y += 1.35); }
    if (xb >= 0) for (const B of BLD) if (B.bid === xb) B.gI.traverse(m => { if (m.isMesh) m.receiveShadow = false; }); }
  if (qn('dbg', 0)) { const B = BLD[0]; B.group.updateMatrixWorld(true); const out = []; for (const [n, gg] of [['I', B.gI], ['D', B.gD]]) gg.traverse(m => { if (!m.isMesh) return; const bb = new THREE.Box3().setFromObject(m), sz = bb.getSize(new THREE.Vector3()); if (sz.y > 1.5) out.push([n, m.material === T.plankDoor ? 'door' : m.material === T.beam ? 'beam' : m.material === T.stone ? 'stone' : '?', ...bb.min.toArray().map(v => +v.toFixed(1)), ...sz.toArray().map(v => +v.toFixed(1))]); }); console.warn('DBG', JSON.stringify(out)); }
  console.warn('BLD', JSON.stringify(BLD.map(B => [B.bid, B.tag, +B.x.toFixed(1), +B.z.toFixed(1)]).filter(b => b[1] !== 'house').concat([['n', BLD.length]])));
  window.TOWNLOG = { LOG, FP, ROADS, PLAZAS, FIELDS, WALL, BLOCK, UNBLOCK, SHORELINE, MILLS, BLD: BLD.map(({ group, gS, gI, gD, ...r }) => r) };
