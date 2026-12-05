import re
L=open('vill.html').read().split('\n')
def find(prefix,start=0):
    for i in range(start,len(L)):
        if L[i].startswith(prefix): return i
    raise Exception(prefix)
h0=find('  // ---------- the houses ----------'); hs=find('  // ---- a house: ridge'); s0=find('  // ---------- small things ----------')
w0=find('  well(1.6, 2.7); lampPost'); n0=find('  // ---------- nature (kit models')
nd=find('  const nature = (name'); r0=find('  // ---------- weathering')
pr0=find('  const VMAT ='); pr1=find(" if (qn('nat', 0)) { const ms = (x, z) =>")
proc=L[pr0:pr1]
out=L[:hs]+open('house2.js').read().split('\n')+L[s0:w0]+L[n0:nd+1]+proc+['/*TOWN*/']+L[r0:pr0]+L[pr1:]
s='\n'.join(out)
s=s.replace('/*TOWN*/',open('town.js').read())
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
open('vill2.html','w').write(s)
print('ok', len(s))
