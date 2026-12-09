// Same as tools/charsprite/h2run.js, but adds the auto-rigged models from tools/autorig/models.json to hero2.html's
// character list (CH) while serving it (a registered id overrides hero2's own entry of the same name), so hero2.html itself never needs editing.
//   node tools/autorig/render.js "?ch=<id>&look=1&rows=idle,walk" out.png
// Paths in the query and the output path work like h2run.js (output is relative to the current directory).
// Model files are served from the repo root under /repo/..., e.g. model: '/repo/tools/autorig/models/wolf.glb'.
const path = require('path'), fs = require('fs');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
const CS = path.join(__dirname, '../charsprite'), REPO = path.join(__dirname, '../..'), REG = path.join(__dirname, 'models.json');
(async () => {
  const reg = fs.existsSync(REG) ? JSON.parse(fs.readFileSync(REG, 'utf8')) : {}; delete reg._readme;
  const wreg = JSON.parse(fs.readFileSync(path.join(__dirname, 'weapons.json'), 'utf8')); delete wreg._readme;
  const preg = JSON.parse(fs.readFileSync(path.join(__dirname, 'props.json'), 'utf8')); delete preg._readme;   // NPC/monster props (type = kind)
  for (const [id, p] of Object.entries(preg)) if (!wreg[id]) wreg[id] = Object.assign({ type: p.kind }, p);
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage();
  await p.route('http://map.local/**', r => { const u = decodeURIComponent(new URL(r.request().url()).pathname);
    if (u.startsWith('/repo/')) return r.fulfill({ path: path.join(REPO, u.slice(6)) });
    if (u === '/wpn/weapons.js') return r.fulfill({ path: path.join(__dirname, 'weapons.js') });
    if (u === '/hero2.html') { const sub = (s, a, b) => { if (!s.includes(a)) throw new Error('hero2.html changed: ' + a); return s.replace(a, b); }; let src = fs.readFileSync(path.join(CS, 'hero2.html'), 'utf8');
      src = sub(src, 'const BOWSEQ', 'Object.assign(CH, ' + JSON.stringify(reg) + ');\nconst BOWSEQ');   // after CH, so a registered id replaces a built-in one (e.g. archer_m)
      // weapon items + layer passes (?wl=none|<item>): tools/autorig/weapons.js
      src = sub(src, '<script src="three/examples/js/utils/SkeletonUtils.js"></script>', '<script src="three/examples/js/utils/SkeletonUtils.js"></script><script>window.WPN_REG = ' + JSON.stringify(wreg) + ';</script><script src="/wpn/weapons.js"></script>');
      src = sub(src, 'U.w.rotation.set(...g2.r); scene.add(root);', 'U.w.rotation.set(...g2.r); scene.add(root); await WPN.preload(GL, U.C); WPN.hero2(root, U);');
      // large monsters (?cs=N): render N px cells instead of 256 (same framing), so a big cell is packed from enough pixels
      { const m = process.argv[2].match(/[?&]cs=(\d+)/); if (m) src = sub(src, 'CELL = 256', 'CELL = ' + (+m[1])); }
      // monsters (?drel=1): a foot counts as planted near its own lowest point (min + 5 % of its lift), not below a fixed 6 cm:
      // small monsters (frog, goblin) never lift a foot 6 cm, so the whole cycle counted and the drift summed to zero;
      // 'lowest' is the 20th percentile, so a one-frame toe dip (ram) can't push the band below the planted height
      if (process.argv[2].includes('drel=1')) { src = sub(src, 'let sx = 0, sy = 0, n = 0;', 'const GT = [0, 1].map(s => { const h = fr.map(F => F[s][0]).sort((x, y) => x - y), lo = h[Math.floor(h.length * 0.2)]; return lo + 0.05 * (h[h.length - 1] - h[0]); }); let sx = 0, sy = 0, n = 0;');
        src = sub(src, 'if (A[s][0] < 0.06 && Bq[s][0] < 0.06)', 'if (A[s][0] <= GT[s] && Bq[s][0] <= GT[s])'); }
      // monster gallop (rows=run): measure the planted-foot drift over the run cycle instead of the walk
      if (/[?&]rows=run\b/.test(process.argv[2])) { src = sub(src, "if (rows.includes('walk')) {", "if (rows.includes('run')) {"); src = sub(src, "pose('walk', f / N)", "pose('run', f / N)"); }
      src = sub(src, 'if (U.C.draw) bowDraw(U, root, aim, u, o && o.seq, key);', 'WPN.arm(U, root, key); if (U.C.draw) bowDraw(U, root, aim, u, o && o.seq, key);');   // ?ns=1: no-shield left arm
      src = sub(src, 'orb.visible = false; scene.add(orb);', 'orb.visible = false; scene.add(orb); WPN.orb(orb);');
      // flying monster (models.json "fly"): no shadow cast along the sun from up in the air (it would land far from the foot point). Instead the body is drawn
      //   straight down every frame (its real outline: wings, tail and head, moving with the wingbeat) and laid on the ground under it as a soft shadow
      src = sub(src, 'await WPN.preload(GL, U.C); WPN.hero2(root, U);', 'await WPN.preload(GL, U.C); WPN.hero2(root, U); if (U.C.fly) { root.traverse(n => { if (n.isMesh) { n.castShadow = false; n.layers.enable(1); } }); '
        + 'const SS = 1.6, RT = new THREE.WebGLRenderTarget(320, 320), oc = new THREE.OrthographicCamera(-SS, SS, SS, -SS, 0.1, 12); oc.position.set(0, 6, 0); oc.up.set(0, 0, -1); oc.lookAt(0, 0, 0); oc.layers.set(1); '
        + 'const bm = new THREE.MeshBasicMaterial({ color: 0 }), sm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: RT.texture } }, '
        + 'vertexShader: "varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }", '
        + 'fragmentShader: "uniform sampler2D t; varying vec2 v; void main(){ float a = 0.0; for (int i = -3; i <= 3; i++) for (int j = -3; j <= 3; j++) a += texture2D(t, v + vec2(float(i), float(j)) * 0.0045).a; a /= 49.0; gl_FragColor = vec4(0.0, 0.0, 0.0, smoothstep(0.0, 0.85, a) * 0.34); }" }); '
        + 'const bl = new THREE.Mesh(new THREE.PlaneGeometry(2 * SS, 2 * SS), sm); bl.rotation.x = -Math.PI / 2; bl.position.y = 0.003; scene.add(bl); '
        + 'const r0 = R.render.bind(R); R.render = (sc, cm) => { const bg = scene.background, ca = R.getClearAlpha(), cc = R.getClearColor(new THREE.Color()); scene.background = null; scene.overrideMaterial = bm; R.setRenderTarget(RT); R.setClearColor(0, 0); R.clear(); r0(scene, oc); R.setRenderTarget(null); R.setClearColor(cc, ca); scene.overrideMaterial = null; scene.background = bg; r0(sc, cm); }; }');
      return r.fulfill({ body: src, contentType: 'text/html; charset=utf-8' }); }
    return r.fulfill({ path: path.join(CS, u) }); });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('http://map.local/hero2.html' + process.argv[2]); await p.waitForFunction(() => window.DONE, null, { timeout: 600000 });
  const r = await p.evaluate(() => [window.DONE, window.ERR, window.DRIFT, window.SHOT]); if (r[0] === -1) { console.log('ERR', r[1]); await b.close(); process.exit(1); }
  const data = await p.evaluate(() => window.SHEET.toDataURL('image/png')); fs.mkdirSync(path.dirname(path.resolve(process.argv[3])), { recursive: true }); fs.writeFileSync(process.argv[3], Buffer.from(data.split(',')[1], 'base64'));
  console.log(JSON.stringify(Object.assign({ drift: r[2], errs: errs.slice(0, 3) }, r[3] ? { shot: r[3] } : {}))); await b.close(); })();   // shot: drawing archers' arrow release point (hero2 shotAt)
