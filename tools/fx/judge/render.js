// node tools/fx/judge/render.js OUT.png [yaw] [el]
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), ROOT = path.join(__dirname, '../../..');
(async () => { const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
  await p.route('http://r.local/**', r => { const u = decodeURIComponent(new URL(r.request().url()).pathname); r.fulfill({ path: u.startsWith('/tools/charsprite') ? path.join(ROOT, u) : path.join(__dirname, path.basename(u)) }); });
  await p.goto(`http://r.local/render.html?yaw=${process.argv[3] || 0.35}&el=${process.argv[4] || 0.42}`); await p.waitForFunction(() => window.DONE, null, { timeout: 300000 });
  const e = await p.evaluate(() => window.ERR); if (e) console.log('ERR', e); else fs.writeFileSync(process.argv[2], Buffer.from((await p.evaluate(() => window.PNG)).split(',')[1], 'base64')); await b.close(); })();
