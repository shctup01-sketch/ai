// node groundrun.js <out dir> [mat ...] — renders the ground detail tiles in groundforge.html (one page per material) and writes <mat>.png;
// then python3 groundpost.py <out dir> <rpg/world> turns them into the overlay tiles m_<mat>.webp the game lays over the ground colour.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const SIZE = { grass: [1024, 512], soil: [1024, 512], litter: [1024, 512], farm: [1024, 491] };   // farm: a square period, the furrows run diagonally across it
(async () => { const [out, ...mats] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=6000'] });
  for (const m of (mats.length ? mats : Object.keys(SIZE))) { const p = await b.newPage(), errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', e => { if (e.type() === 'error') errs.push(e.text()); });
    const t0 = Date.now(); await p.goto('file://' + path.join(__dirname, 'groundforge.html') + `?mat=${m}&w=${SIZE[m][0]}&h=${SIZE[m][1]}`); await p.waitForFunction(() => window.DONE, null, { timeout: 900000 });
    fs.writeFileSync(path.join(out, m + '.png'), Buffer.from((await p.evaluate(() => window.SHOT)).split(',')[1], 'base64')); console.log(m, ((Date.now() - t0) / 1000).toFixed(0) + 's', errs.slice(0, 3)); await p.close(); }
  await b.close(); })();
