// What stands on the ground of the town map, measured from the models themselves (no picture is rendered):
//   python3 tools/town/mk2.py ; node tools/town/rockfoot.js out.json
// out.json: { meta: {PPM, X0, TOP, ...}, units: [{ id, kind, name (kit model), x, y, w, h (picture rect in world px), top (m), foot: [[X, Z] ...] }] }
// foot = the outline of the part between the ground and 1.2 m up, in game metres. Used by rockfix.py for the collision grid.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => { const out = process.argv[2], b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=6000'] }), p = await b.newPage();
  await p.route('http://map.local/**', r => r.fulfill({ path: path.join(__dirname, new URL(r.request().url()).pathname) })); p.on('pageerror', e => console.log('ERR', e.message));
  // remember which kit model each nature group is
  const html = fs.readFileSync(path.join(__dirname, 'vill2.html'), 'utf8').replace("G.add(g); return g; };", "g.userData.kit = name; G.add(g); return g; };");
  await p.route('http://map.local/vill2.html*', r => r.fulfill({ body: html, contentType: 'text/html' }));
  const q = fs.readFileSync(path.join(__dirname, 'query.txt'), 'utf8').trim().replace('tp=40', 'tp=' + (process.env.TP || 6)); await p.goto('http://map.local/vill2.html?' + q); await p.waitForFunction(() => window.DONE, null, { timeout: 1500000 }); console.log('scene', await p.evaluate(() => window.DONE));
  // exp.js draws its shadow pass once; only its unit list is wanted here, with the meshes kept
  const js = fs.readFileSync(path.join(__dirname, 'exp.js'), 'utf8').replace('sun.shadow.mapSize.set(8192, 8192)', 'window.__UN = () => units; sun.shadow.mapSize.set(256, 256)'); await p.evaluate(js);
  const r = await p.evaluate(() => { const E = window.EXPCTX, { THREE, YAW, WS } = E, cY = Math.cos(YAW), sY = Math.sin(YAW), v = new THREE.Vector3(), U = window.__UN();
    const hull = P => { P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = []; for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); } for (const p of P.slice().reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); } return lo.slice(0, -1).concat(up.slice(0, -1)); };
    return { meta: Object.fromEntries(Object.entries(window.EXPJ.meta).filter(([k]) => !['units', 'blds', 'shore'].includes(k))), units: U.map(u => { let top = -1e9, name = ''; const pts = [], Y1 = 1.2;
      for (const m of u.meshes) { for (let o = m; o; o = o.parent) if (o.userData && o.userData.kit) { name = o.userData.kit; break; }
        const P = m.geometry.attributes.position, ix = m.geometry.index, n = ix ? ix.count : P.count, T = []; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); T.push([v.x * cY - v.z * sY, v.y, v.x * sY + v.z * cY]); top = Math.max(top, v.y); }
        // cut every edge at the ground and at 1.2 m, keep what lies between
        for (let i = 0; i + 2 < n; i += 3) { const t = [0, 1, 2].map(k => T[ix ? ix.getX(i + k) : i + k]); for (let k = 0; k < 3; k++) { const a = t[k], c = t[(k + 1) % 3]; if (a[1] >= 0 && a[1] <= Y1) pts.push([a[0], a[2]]); for (const y of [0, Y1]) if ((a[1] - y) * (c[1] - y) < 0) { const f = (y - a[1]) / (c[1] - a[1]); pts.push([a[0] + (c[0] - a[0]) * f, a[2] + (c[2] - a[2]) * f]); } } } }
      return { id: u.id, kind: u.kind, name, x: u.x, y: u.y, w: u.w, h: u.h, top: +top.toFixed(2), foot: pts.length > 2 ? hull(pts).map(q => q.map(z => +z.toFixed(2))) : [] }; }) }; });
  fs.writeFileSync(out, JSON.stringify(r)); console.log('units', r.units.length); await b.close(); })();
