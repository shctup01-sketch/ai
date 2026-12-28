// A small server for the bakes: the game's rpg folder, the living figures (only on this machine, never in the repository) under /h3/, and what a page has drawn is taken in at /save.
// The yard's program is handed out with its inner parts laid open (window.__y), nothing else changed.
const http = require('http'), fs = require('fs'), path = require('path'), RPG = path.join(__dirname, '../../rpg'), T = { html: 'text/html', js: 'text/javascript', json: 'application/json', webp: 'image/webp', png: 'image/png', glb: 'model/gltf-binary' };
const PAGE = `<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#000}#h{width:800px;height:360px}</style><div id="h"></div><script type="module">
let s = 7; Math.random = () => (s = (s * 16807) % 2147483647) / 2147483647; window.__seed = v => { s = v; };
import * as THREE from '/rpg/sel3d/lib/three.js'; window.THREE = THREE; import { mount } from '/rpg/sel3d/scene.js';
const q = new URLSearchParams(location.search); mount(document.getElementById('h'), { sel: 1, quality: q.get('q') || 'high', fixed: 1, models: '/h3/', figure: () => null }).then(a => { window.__a = a; });</script>`;
exports.serve = (port, h3, out) => new Promise(ok => { const s = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]);
  if (u === '/page') { r.writeHead(200, { 'content-type': 'text/html' }); return r.end(PAGE); }
  if (u === '/save') { const f = path.join(out, path.basename(new URL(q.url, 'http://x').searchParams.get('f'))), w = fs.createWriteStream(f); q.pipe(w); w.on('finish', () => { r.writeHead(200); r.end(); }); return; }
  const f = u.startsWith('/h3/') ? path.join(h3, u.slice(4)) : path.join(RPG, u.replace(/^\/rpg\//, '')); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); }
    if (/sel3d\/scene\.js$/.test(f)) { let t = b.toString(); const R = (a, c) => { if (!t.includes(a)) throw new Error('scene.js has changed: ' + a); t = t.replace(a, () => c); };
      R("new THREE.WebGLRenderer({ antialias: true,", "new THREE.WebGLRenderer({ alpha: true, preserveDrawingBuffer: true, antialias: true,");
      R('if (a.length < 3) continue;', 'continue;');   /* every stone and plant stays a thing of its own */
      R('api.chosen = null; api.mode = ', 'window.__y = { now, rig, S, fires, LIT, LUM, rune, key, moon, view, FOVOF: () => FOV, cue, uncue, statics, walls, banners, flames, smokes, embers, mists, clouds, gate, leaves2, beyond, puds, BR, TORCH, kit, WZ, coal, statue, bn, lm: null, OATH, DH, pts, TR }; api.chosen = null; api.mode = '); b = Buffer.from(t); }
    r.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'content-length': b.length }); r.end(b); }); }); s.listen(port, () => ok(s)); });
exports.open = async (port, q = '') => { const { chromium } = require('playwright'), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 800, height: 360 } }); p.setDefaultTimeout(0);
  p.on('pageerror', e => console.log('ERR', e.message, (e.stack || '').split('\n').slice(1, 3).join('|'))); p.on('console', m => { if (m.type() === 'log' || (m.type() === 'error' && !/GPU stall/.test(m.text()))) console.log(m.text().slice(0, 300)); }); await p.goto(`http://localhost:${port}/page?${q}`); await p.waitForFunction(() => window.__a, null, { timeout: 200000 }); return { b, p }; };
