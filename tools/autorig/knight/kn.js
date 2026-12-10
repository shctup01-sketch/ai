// Renderer for the male knight (rpg/kn): tools/autorig/knight/render.html (the original knight scene: Quaternius body + paladin
// armour mesh + crimson.js sword/shield) served with the repo's three.js and the weapon item registry.
//   node tools/autorig/knight/kn.js "?world=1&raw=1&hd=1&pal=1&fr=12&dir=0&rows=p_idle[&wl=none|<item>]" out.png
// Rows used by the game sheets: p_idle (fr 12), p_walk (16), p_cut (16, rk=1.25), p_spin (12), p_hit + p_death (8).
const path = require('path'), fs = require('fs');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
const D = __dirname, AR = path.join(D, '..'), REPO = path.join(D, '../../..');
(async () => {
  const reg = JSON.parse(fs.readFileSync(path.join(AR, 'weapons.json'), 'utf8')); delete reg._readme;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await b.newPage();
  await p.route('http://map.local/**', r => { const u = decodeURIComponent(new URL(r.request().url()).pathname);
    if (u === '/wpnreg.js') return r.fulfill({ body: 'window.WPN_REG = ' + JSON.stringify(reg) + ';', contentType: 'text/javascript' });
    if (u === '/weapons.js') return r.fulfill({ path: path.join(AR, 'weapons.js') });
    if (u.startsWith('/repo/')) return r.fulfill({ path: path.join(REPO, u.slice(6)) });
    if (u.startsWith('/three/package/')) return r.fulfill({ path: path.join(REPO, 'tools/charsprite/three', u.slice(15)) });
    if (u.startsWith('/assets/')) return r.fulfill({ path: path.join(REPO, 'zombie/assets', u.slice(8)) });
    // ?cs=N: N px cells instead of 256 (same framing) - the high-resolution sheets of the character select screen (selsheet.py)
    if (u === '/render.html') { const m = (process.argv[2] || '').match(/[?&]cs=(\d+)/); if (m) { const s = fs.readFileSync(path.join(D, u), 'utf8'); if (!s.includes('const CELL = 256')) throw new Error('render.html changed: CELL'); return r.fulfill({ body: s.replace('const CELL = 256', 'const CELL = ' + (+m[1])), contentType: 'text/html' }); } }
    return r.fulfill({ path: path.join(D, u) }); });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('http://map.local/render.html' + (process.argv[2] || '')); await p.waitForFunction(() => window.DONE, null, { timeout: 600000 });
  const done = await p.evaluate(() => window.DONE); if (typeof done === 'string' && done.startsWith('ERR')) { console.log(done, errs); await b.close(); process.exit(1); }
  const data = await p.evaluate(() => window.SHEET.toDataURL('image/png')); fs.mkdirSync(path.dirname(path.resolve(process.argv[3])), { recursive: true });
  fs.writeFileSync(process.argv[3], Buffer.from(data.split(',')[1], 'base64')); if (errs.length) console.log('errors', errs.slice(0, 3)); await b.close(); })();
