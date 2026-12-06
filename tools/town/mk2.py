# builds vill2.html (next to this script) from vill.html + house2.js + town.js (+ zones.js: the 바람결 영지 fields round the town; npcs.js / npcs.json, the NPC set pieces)
# Full town rebuild (about 25 min with swiftshader), from any scratch folder:
#   python3 tools/town/mk2.py
#   node tools/town/exprun.js expout "$(cat tools/town/query.txt)"      # renders tiles, sprites, normals, meta.json, grid.png into ./expout
#   python3 tools/town/pack.py expout                                   # -> rpg/town/ (tiles, atlases, town.json incl. spawn.npc, grid.png, minimap)
#   node server/tools/grid2bin.js rpg/town/grid.png rpg/town/grid.bin   # server collision grid
import re, os
HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda f: os.path.join(HERE, f)
L=open(P('vill.html')).read().split('\n')
def find(prefix,start=0):
    for i in range(start,len(L)):
        if L[i].startswith(prefix): return i
    raise Exception(prefix)
h0=find('  // ---------- the houses ----------'); hs=find('  // ---- a house: ridge'); s0=find('  // ---------- small things ----------')
w0=find('  well(1.6, 2.7); lampPost'); n0=find('  // ---------- nature (kit models')
nd=find('  const nature = (name'); r0=find('  // ---------- weathering')
pr0=find('  const VMAT ='); pr1=find(" if (qn('nat', 0)) { const ms = (x, z) =>")
proc=L[pr0:pr1]
out=L[:hs]+open(P('house2.js')).read().split('\n')+L[s0:w0]+L[n0:nd+1]+proc+['/*TOWN*/']+L[r0:pr0]+L[pr1:]
s='\n'.join(out)
s=s.replace('/*TOWN*/',open(P('town.js')).read()).replace('/*ZONES*/',open(P('zones.js')).read())
import json
s=s.replace('/*VIGN*/','const NPCS = '+json.dumps(json.load(open(P('npcs.json'))))+';\n'+open(P('npcs.js')).read())
def R(a,b,cnt=1):
    global s
    assert a in s, a[:70]; s=s.replace(a,b,cnt)
R("const GX0 = -24, GX1 = 24, GZ0 = -24, GZ1 = 24, TP = 64,","const TP = qn('tp', 64),")
# region must exist before the town code (tree scatter uses it): define near the top of the async body
R("  const G = new THREE.Group(); scene.add(G);","  const GX0 = qn('gx0', -66), GX1 = qn('gx1', 66), GZ0 = qn('gz0', -60), GZ1 = qn('gz1', 60);\n  const G = new THREE.Group(); scene.add(G);")
R("const C = cv(TW, TH), c = C.getContext('2d');","const C = cv(TW, TH), c = C.getContext('2d'), AF = TW * TH / (3072 * 3072), AREA = (GX1 - GX0) * (GZ1 - GZ0) / 816;")
# area-scaled scatter counts in the ground painter
g0=s.index("// ---------- ground:"); g1=s.index("const gtex = new THREE.CanvasTexture(C)")
seg=s[g0:g1]; seg=re.sub(r'i < (\d{4,})\b', r'i < \1 * AF', seg); s=s[:g0]+seg+s[g1:]
# roads/yards from the town data
R("  const ROAD = [[-26, -6.2], [-12, -3.6], [-4, 1.0], [3, 2.4], [12, 4.4], [26, 8.0]], LANE = [[1.8, 2.4], [1.2, -0.2], [-1.0, -1.0]], LANE2 = [[3.6, 2.6], [5.6, 1.6], [6.6, 0.0]];","  const ROAD = ROADS[0].p;")
i=s.index("  const RW = qn('rw', 1); line(ROAD, 3.0 * RW);"); j=s.index('\n',i)
s=s[:i]+"  const RW = qn('rw', 1); for (const r of ROADS) line(r.p, r.w * 0.75 * RW); for (const p of PLAZAS) { mc.beginPath(); mc.ellipse(tx(p.x), tz(p.z), p.rx * TP, p.rz * TP, 0, 0, 7); mc.fill(); }"+s[j:]
R("for (let sd = 1; sd <= 4; sd++) line(jit(dens(ROAD), sd), 3.0 * RW * (0.6 + HSH(sd, 3) * 0.5));","for (const [ri, r] of ROADS.entries()) for (let sd = 1; sd <= 4; sd++) line(jit(dens(r.p), sd + ri * 7), r.w * 0.75 * RW * (0.6 + HSH(sd, 3 + ri) * 0.5));")
R("for (let k = 0; k < 90; k++) { const x = rr(-20, 20), z = rr(-14, 14), r = rr(0.15, 0.9);","for (let k = 0; k < 90 * AREA; k++) { const x = rr(GX0, GX1), z = rr(GZ0, GZ1), r = rr(0.15, 0.9);")
R("rl(ROAD, 0, 0.9, 'rgba(200,195,180,.08)');","for (const r of ROADS) rl(r.p, 0, r.w * 0.3, 'rgba(200,195,180,.08)');")
# cobbles: plazas + main roads inside the wall
R("near = Math.max(near, 1 - Math.hypot(X - 1.6, Z - 2.7) / 3.2); near = near * 0.3 - 0.12;","for (const p of PLAZAS) if (p.cob) near = Math.max(near, 1.2 - Math.hypot((X - p.x) / p.rx, (Z - p.z) / p.rz)); if (Math.abs(X) < WALL.x && Math.abs(Z) < WALL.z && Math.min(Math.abs(X), Math.abs(Z)) < 3.4) near = Math.max(near, 0.85); near = near * 0.35 - 0.16;")
# fields: plowed rows painted after the dirt
R("    // trodden darker rim where grass meets earth","""    for (const f of FIELDS) { c.save(); c.translate(tx(f.x - f.w / 2), tz(f.z - f.d / 2)); for (let r = 0; r < f.d / 0.7; r++) { c.fillStyle = 'rgba(52,38,24,.75)'; c.fillRect(0, (r * 0.7 + 0.05) * TP, f.w * TP, 0.32 * TP); c.fillStyle = 'rgba(150,120,86,.35)'; c.fillRect(0, (r * 0.7 + 0.4) * TP, f.w * TP, 0.12 * TP); } c.restore(); }
    // trodden darker rim where grass meets earth""")
# nature scatter: region-wide, scaled counts; crops in the fields
R("let n = 0; for (let k = 0; k < 40000 && n < 420; k++) { const x = rr(-17, 17), z = rr(-12, 12),","let n = 0; for (let k = 0; k < 40000 * AREA * qn('tufts', 1) && n < 420 * AREA * qn('tufts', 1); k++) { const x = rr(GX0 + 1, GX1 - 1), z = rr(GZ0 + 1, GZ1 - 1),")
R("for (let c3 = 0; c3 < 45; c3++) { const cx = rr(-17, 17), cz = rr(-12, 12);","for (let c3 = 0; c3 < 45 * AREA * qn('tufts', 1); c3++) { const cx = rr(GX0 + 1, GX1 - 1), cz = rr(GZ0 + 1, GZ1 - 1);")
R("for (let k = 0; k < 16; k++) { const x = rr(-16, 16), z = rr(-11, 11);","for (let k = 0; k < 16 * AREA; k++) { const x = rr(GX0 + 1, GX1 - 1), z = rr(GZ0 + 1, GZ1 - 1);")
R("for (let k = 0; k < 90; k++) { const x = rr(-17, 17), z = rr(-12, 12); if (ms(x, z) < 0.6","for (let k = 0; k < 90 * AREA * qn('tufts', 1); k++) { const x = rr(GX0 + 1, GX1 - 1), z = rr(GZ0 + 1, GZ1 - 1); if (ms(x, z) < 0.6")
R("    // loose pebbles scattered on the path","    for (const f of FIELDS) for (let r = 0; r < f.d / 0.7; r++) for (let u = 0.3; u < f.w - 0.2; u += rr(0.35, 0.6)) tuft(f.x - f.w / 2 + u, f.z - f.d / 2 + r * 0.7 + 0.2, rr(0.25, 0.45), { spread: 0.5 });\n    // loose pebbles scattered on the path")
R("left: -22, right: 22, top: 22, bottom: -22","left: -qn('shx', 22), right: qn('shx', 22), top: qn('shx', 22), bottom: -qn('shx', 22)")
R("near: 1, far: 80","near: 1, far: 400")

# ---- wear: weathered fences, shader stains/streaks/moss ----
R("      for (const yy of [h * 0.4, h * 0.82]) box(G, T.beamLt, L + 0.1, 0.08, 0.05, (x0 + x1) / 2, yy + rr(-0.03, 0.03), (z0 + z1) / 2, { ry, rz: rr(-0.02, 0.02) }); } }",
  "      for (let k = 0; k < n; k++) for (const yy of [h * 0.4, h * 0.82]) { const r = rnd(); if (r < 0.07) continue; const t = (k + 0.5) / n, sag = r < 0.14 ? rr(0.12, 0.3) : 0, len = L / n + 0.12; box(G, r < 0.5 ? T.beamLt : T.beam, len, 0.08, 0.05, x0 + (x1 - x0) * t, yy + rr(-0.03, 0.03) - sag * 0.5, z0 + (z1 - z0) * t, { ry, rz: (sag ? (rnd() < 0.5 ? -1 : 1) * sag * 0.9 : rr(-0.025, 0.025)) }); } } }")
R("vWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');", "vWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vWN = normalize(mat3(modelMatrix) * objectNormal);').replace('varying vec3 vWP;', 'varying vec3 vWP; varying vec3 vWN;');")
R("'#include <common>\\nvarying vec3 vWP;\\nfloat h21", "'#include <common>\\nvarying vec3 vWP; varying vec3 vWN;\\nfloat h21")
R("diffuseColor.rgb *= mix(vec3(0.45, 0.39, 0.31), vec3(1.0), k); }'", "diffuseColor.rgb *= mix(vec3(0.45, 0.39, 0.31), vec3(1.0), k);' + (qn('wear', 1) ? ' vec3 P = vWP / ' + WS.toFixed(3) + '; vec3 N = normalize(vWN); float up = smoothstep(0.35, 0.8, N.y), vert = 1.0 - abs(N.y); float st = n21(P.xz * 0.8 + P.y * 1.1) * 0.6 + n21(P.xz * 3.1 - P.y * 2.3) * 0.4; diffuseColor.rgb *= 1.0 - 0.26 * smoothstep(0.42, 0.85, st); float sk = n21(vec2(dot(P.xz, vec2(9.0, 7.0)), P.y * 0.35 + floor(dot(P.xz, vec2(9.0, 7.0))) * 3.1)); diffuseColor.rgb *= 1.0 - 0.3 * vert * smoothstep(0.58, 0.95, sk) * (0.6 + 0.4 * smoothstep(0.5, 3.0, P.y)); float ms = smoothstep(0.5, 0.85, n21(P.xz * 1.3 + 7.0) * 0.6 + n21(P.xz * 6.0) * 0.4) * up * (0.55 + 0.45 * smoothstep(1.5, 4.0, P.y)) + vert * (1.0 - smoothstep(0.05, 0.55 + n * 0.4, y)) * 0.6 * n21(P.xz * 4.0 + P.y); float lum = dot(diffuseColor.rgb, vec3(0.33)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.32, 0.38, 0.15) * (lum * 1.6 + 0.05), clamp(ms, 0.0, 0.75)); float lt = smoothstep(0.7, 0.95, n21(P.xz * 2.2 + P.y * 3.0 + 13.0)) * up; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(lum * 1.25), lt * 0.35);' : '') + ' }'")

R("""  R.render(scene, cam);
  window.OUT = R.domElement.toDataURL('image/png');""", """  R.render(scene, cam);
  window.OUT = R.domElement.toDataURL('image/png');
  if (qn('xwall', 0) && qn('xmix', 0)) { const A = new Image(); A.src = window.OUT; await new Promise(r => A.onload = r); for (const B of BLD) if (B.bid === qn('xray', -1)) B.gS.traverse(m => { if (m.isMesh && m.userData.layer === 'shell') { m.material = m.material.clone(); m.material.colorWrite = false; m.material.depthWrite = false; } }); R.render(scene, cam); const X = new Image(); X.src = R.domElement.toDataURL('image/png'); await new Promise(r => X.onload = r); const cvm = document.createElement('canvas'); cvm.width = A.width; cvm.height = A.height; const cm = cvm.getContext('2d'); cm.drawImage(X, 0, 0); cm.globalAlpha = qn('xmix', 0.35); cm.drawImage(A, 0, 0); window.OUT = cvm.toDataURL('image/png'); }""")

R("if (qn('norm', 0)) { gm.visible = false;", "if (qn('norm', 0)) { gm.visible = false; scene.traverse(o => { if (o.isMesh && o.material && o.material.colorWrite === false) o.visible = false; });")

R("""  R.render(scene, cam);
  window.OUT = R.domElement.toDataURL('image/png');""", """  window.EXPCTX = { THREE, scene, R, G, BLD, gm, WS, YAW, PITCH, sun }; if (qn('exp_only', 0)) { window.OUT = 'data:,'; window.DONE = true; return; }
  R.render(scene, cam);
  window.OUT = R.domElement.toDataURL('image/png');""")
R("sun.position.set(-14, 22, 12);","sun.position.set(-14 * 8 + qn('shcx', 0), 22 * 8, 12 * 8 + qn('shcz', 0)); sun.target.position.set(qn('shcx', 0), 0, qn('shcz', 0));")   # same light direction, shadow box centred on the region
R("gm.rotation.x = -Math.PI / 2; gm.receiveShadow = true; scene.add(gm);","gm.rotation.x = -Math.PI / 2; gm.position.set((GX0 + GX1) / 2, 0, (GZ0 + GZ1) / 2); gm.receiveShadow = true; scene.add(gm);")   # region need not be centred on the town

# ---- natural trails (trail=1): meandering centrelines, breathing width, frayed edges, trampled halo, cart ruts, worn shortcuts ----
R("  const RW = qn('rw', 1); for (const r of ROADS) line(r.p, r.w * 0.75 * RW);", """  const RW = qn('rw', 1), NATR = qn('trail', 0);
  const HCv = cv(mw, mh), hc = HCv.getContext('2d'); hc.fillStyle = '#000'; hc.fillRect(0, 0, mw, mh); hc.filter = `blur(${TP * 0.9 / M4}px)`; hc.scale(1 / M4, 1 / M4); hc.fillStyle = hc.strokeStyle = '#fff'; hc.lineCap = hc.lineJoin = 'round';
  let TRL = [];
  if (NATR) {
    const spl = P => { const o = []; for (let i = 0; i + 1 < P.length; i++) { const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)], n = Math.max(2, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 0.25)); for (let k = 0; k < n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t; o.push([0, 1].map(j => 0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3))); } } o.push(P[P.length - 1].slice()); return o; };
    TRL = ROADS.map((r, ri) => { const P = spl(r.p), S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const Lt = S[S.length - 1];
      const pts = P.map(([x, z], i) => { const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)], dx = b[0] - a[0], dz = b[1] - a[1], L = Math.hypot(dx, dz) || 1, nx = -dz / L, nz = dx / L, ins = Math.abs(x) < WALL.x - 1 && Math.abs(z) < WALL.z - 1;
        const amp = (ins ? 0.15 : r.foot ? 0.45 : 0.6) * Math.min(1, S[i] / 5, (Lt - S[i]) / 5), m = (fbm(S[i] * 0.07 + ri * 13.1, ri * 7.3, 3) - 0.5) * 2.4 * amp, wf = r.foot ? 0.7 + fbm(S[i] * 0.2 + ri * 5, 8.1, 3) * 0.7 : 0.8 + fbm(S[i] * 0.13 + ri * 5, 3.3, 3) * 0.5;
        return [x + nx * m, z + nz * m, wf, nx, nz, S[i], ins]; });
      return { r, pts, L: Lt }; });
    const TM = cv(mw, mh), tm = TM.getContext('2d'), TH2 = cv(mw, mh), th = TH2.getContext('2d'); for (const q of [tm, th]) { q.scale(1 / M4, 1 / M4); q.lineCap = q.lineJoin = 'round'; q.strokeStyle = q.fillStyle = '#fff'; } const mc0 = mc, hc0 = hc; { const mc = tm, hc = th;
    for (const T of TRL) { const w0 = T.r.w * 0.75 * RW;
      for (let i = 0; i + 1 < T.pts.length; i++) { const a = T.pts[i], b = T.pts[i + 1];
        mc.globalAlpha = T.r.foot ? 0.62 + fbm(a[5] * 0.15, 4.4, 2) * 0.35 : 1; mc.lineWidth = w0 * a[2] * TP; mc.beginPath(); mc.moveTo(tx(a[0]), tz(a[1])); mc.lineTo(tx(b[0]), tz(b[1])); mc.stroke();
        hc.lineWidth = (w0 * a[2] + (T.r.foot ? 1.5 : 2.8)) * TP; hc.beginPath(); hc.moveTo(tx(a[0]), tz(a[1])); hc.lineTo(tx(b[0]), tz(b[1])); hc.stroke(); }
      mc.globalAlpha = 1; if (!T.r.foot) { const [x, z] = T.r.p[0]; mc.beginPath(); mc.arc(tx(x), tz(z), w0 * 0.8 * TP, 0, 7); mc.fill(); }
      if (qn('ruts', 0) && !T.r.foot && T.r.w >= 3 && T.L > 12) { mc.strokeStyle = '#000'; for (let i = 0; i + 1 < T.pts.length; i++) { const a = T.pts[i], b = T.pts[i + 1]; if (a[6] || a[5] < 3 || a[5] > T.L - 3) continue; const v = fbm(a[5] * 0.3 + T.r.w * 3, 1.7, 3); if (v < 0.47) continue; mc.globalAlpha = Math.min(0.8, (v - 0.47) * 3); mc.lineWidth = (T.r.w > 5 ? 0.8 : 0.55) * TP; mc.beginPath(); mc.moveTo(tx(a[0]), tz(a[1])); mc.lineTo(tx(b[0]), tz(b[1])); mc.stroke(); } mc.strokeStyle = '#fff'; mc.globalAlpha = 1; } } }
    for (const [dst, src] of [[mc0, TM], [hc0, TH2]]) { dst.save(); dst.setTransform(1, 0, 0, 1, 0, 0); dst.drawImage(src, 0, 0); dst.restore(); }
  } else for (const r of ROADS) line(r.p, r.w * 0.75 * RW);
  for (const p of PLAZAS) { hc.beginPath(); hc.ellipse(tx(p.x), tz(p.z), (p.rx + 1.8) * TP, (p.rz + 1.8) * TP, 0, 0, 7); hc.fill(); }""")
R("for (const [ri, r] of ROADS.entries()) for (let sd = 1; sd <= 4; sd++)", "if (!NATR) for (const [ri, r] of ROADS.entries()) for (let sd = 1; sd <= 4; sd++)")
R("const MD = mc.getImageData(0, 0, mw, mh).data, MSK", "const HD = hc.getImageData(0, 0, mw, mh).data, MD = mc.getImageData(0, 0, mw, mh).data, MSK")
R("n = FN ? (fbm(X * 0.45, Z * 0.45, 3) - 0.5) * 1.1", "n = NATR ? (a < 20 || a > 248 ? 0 : (fbm(X * 0.5 + 17, Z * 0.5, 3) - 0.5) * 0.85 + (vn(X * 2.3, Z * 2.3) - 0.5) * 0.5 + (vn(X * 6.5 + 3, Z * 6.5) - 0.5) * 0.34 + (vn(X * 15 + 7, Z * 15) - 0.5) * 0.16) : FN ? (fbm(X * 0.45, Z * 0.45, 3) - 0.5) * 1.1")
R("k = Math.max(0, Math.min(1, (a / 255 + n * 0.55 - 0.5) * (qn('nat', 0) ? 2.0 : FN ? 9 : 4)));", "k = Math.max(0, Math.min(1, NATR ? (a / 255 + n * 0.62 - 0.5) * 4.2 : (a / 255 + n * 0.55 - 0.5) * (qn('nat', 0) ? 2.0 : FN ? 9 : 4)));")
# trampled halo: drier, paler, flattened grass beside the paths (painted under the dirt)
R("c.drawImage(DC, 0, 0);", """if (NATR) { const tc = cv(mw, mh), t2 = tc.getContext('2d'), td = t2.createImageData(mw, mh); for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) { const o = (y * mw + x) * 4, h = HD[o] / 255; if (h < 0.02) continue; const X = wx(x * M4), Z = wz(y * M4), nz = fbm(X * 0.6 + 61, Z * 0.6, 3), t = h * (1 - MD[o] / 255 * 0.5) * Math.max(0, 0.35 + nz * 1.1); td.data[o] = 156; td.data[o + 1] = 138; td.data[o + 2] = 88; td.data[o + 3] = Math.min(255, t * 0.42 * 255); }
      t2.putImageData(td, 0, 0); c.save(); c.imageSmoothingEnabled = true; c.drawImage(tc, 0, 0, mw * M4, mh * M4); c.restore(); }
    c.drawImage(DC, 0, 0);""")
R("if (m < 0.04 || rnd() > Math.pow(1 - m, 1.2)) continue; const L = rr(2, 6), lt = rnd() < 0.4,", "const hh = NATR ? HD[((y / M4 | 0) * mw + (x / M4 | 0)) * 4] / 255 : 0; if (m < 0.04 || rnd() > Math.pow(1 - m, 1.2)) continue; const L = rr(2, 6) * (1 - hh * 0.35), lt = rnd() < 0.4 + hh * 0.2,")
# crown, cart ruts and damp patches following the meandering lines
R("for (const r of ROADS) rl(r.p, 0, r.w * 0.3, 'rgba(200,195,180,.08)');", """if (NATR) { for (const T of TRL) rl(T.pts.map(p => [p[0], p[1]]), 0, T.r.w * 0.3, 'rgba(205,196,176,.10)');
      d.filter = 'none'; for (const T of TRL) { if (T.r.foot || T.L < 12) continue; if (qn('ruts', 0)) for (let i = 0; i + 1 < T.pts.length; i++) { const a = T.pts[i], b = T.pts[i + 1]; if ((a[6] && T.r.w > 5) || a[5] < 4 || a[5] > T.L - 4) continue; for (const sg of [-1, 1]) { const o = (T.r.w > 5 ? 0.8 : 0.58) * sg, v = fbm(a[5] * 0.18 + sg * 9, 2.2, 2); for (const [wm, am] of [[1.8, 0.35], [1, 0.75]]) { d.strokeStyle = `rgba(46,36,24,${((0.1 + v * 0.28) * am).toFixed(3)})`; d.lineWidth = (0.2 + v * 0.12) * wm * TP; d.beginPath(); d.moveTo(tx(a[0] + a[3] * o), tz(a[1] + a[4] * o)); d.lineTo(tx(b[0] + a[3] * o), tz(b[1] + a[4] * o)); d.stroke(); } } }
        for (let s0 = 2; s0 < T.L - 2; s0 += rr(2.5, 6)) { if (rnd() > 0.45) continue; const a = T.pts[Math.min(T.pts.length - 1, Math.round(s0 / T.L * (T.pts.length - 1)))], off = rr(-0.4, 0.4) * T.r.w * 0.5, X = tx(a[0] + a[3] * off), Y = tz(a[1] + a[4] * off), rx = rr(0.3, 1.0) * TP, g = d.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, 'rgba(38,30,20,.34)'); g.addColorStop(0.7, 'rgba(38,30,20,.14)'); g.addColorStop(1, 'rgba(38,30,20,0)'); d.save(); d.translate(X, Y); d.rotate(Math.atan2(a[4], a[3]) + Math.PI / 2); d.scale(rx * rr(1.2, 2.2), rx); d.fillStyle = g; d.beginPath(); d.arc(0, 0, 1, 0, 7); d.fill(); d.restore(); } }
      d.filter = 'none'; } else for (const r of ROADS) rl(r.p, 0, r.w * 0.3, 'rgba(200,195,180,.08)');""")
R("const X = wx(x), Z = wz(y); let near = 0; if (qn('nat', 0)) {", "const X = wx(x), Z = wz(y); if (qn('trail', 0) && (Math.abs(X) > WALL.x + 1.5 || Math.abs(Z) > WALL.z + 1.5)) continue; let near = 0; if (qn('nat', 0)) {")
open(P('vill2.html'),'w').write(s)
print('ok', len(s))
