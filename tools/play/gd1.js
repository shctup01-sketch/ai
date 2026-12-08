// ground drops: kill monsters by hook, look at what lies on the ground, pick it up with the button / a tap
// node gd1.js <out prefix> <mobile|pc> [card]
const { chromium } = require('playwright');
(async () => {
  const mode = process.argv[3] || 'mobile', card = +(process.argv[4] || 0), vp = mode === 'pc' ? { width: 1916, height: 950 } : { width: 833, height: 388 };
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: vp, hasTouch: mode !== 'pc' }); const p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 200)); });
  await p.goto('http://localhost:8765/?ui=' + mode + '&v=' + Date.now()); await p.waitForSelector('#pick .card'); await (await p.$$('#pick .card'))[card].click();
  await p.waitForFunction(() => window.__rpg && window.__rpg.world && window.__rpg.world(), null, { timeout: 30000 }); await p.waitForTimeout(2500);
  const shot = n => p.screenshot({ path: process.argv[2] + '_' + n + '.png' });
  // a pile of every kind right next to the hero
  const r1 = await p.evaluate(() => { const R = window.__rpg, P = R.P; const L = [['hp1', 2], ['sw_wind', 1, { un: 1, bl: 0, en: 0 }], ['m_hide', 3], ['scrW', 1], ['nk_tooth', 1, { un: 1, bl: 0, en: 0 }], ['tp_home', 1], ['pc', 1]];
    L.forEach((l, i) => R.dropItem(l[0], l[1], l[2] || null, P.x + 1.2 + (i % 3) * 0.3, P.z + 0.6)); return { n: R.drops.length, bag: R.S.bag.length }; });
  await p.waitForTimeout(900); await shot('a');
  const on = await p.evaluate(() => document.getElementById('bLoot').classList.contains('on'));
  if (mode === 'pc') await p.keyboard.press('KeyZ'); else await p.tap('#bLoot');
  for (let i = 0; i < 4; i++) { await p.waitForTimeout(350); await shot('b' + i); }
  await p.waitForTimeout(5000);
  const r2 = await p.evaluate(() => { const R = window.__rpg; return { n: R.drops.length, bag: R.S.bag.map(b => b.id + (b.n > 1 ? 'x' + b.n : '')).join(','), anim: R.P.anim }; });
  await shot('c');
  // tap one item on the ground a few steps away
  const pt = await p.evaluate(() => { const R = window.__rpg, P = R.P; R.dropItem('ar_tough', 1, { un: 1, bl: 0, en: 0 }, P.x - 2.2, P.z + 1.2); R.dropItem('scrA', 1, null, P.x - 2.2, P.z + 1.2); return 1; }); await p.waitForTimeout(800);
  const q = await p.evaluate(() => { const R = window.__rpg, d = R.drops[0]; return [...R.toScr(d.tx, d.tz, 0.15), d.id]; });
  await p.screenshot({ path: process.argv[2] + '_z.png', clip: { x: Math.max(0, q[0] - 160), y: Math.max(0, q[1] - 110), width: 320, height: 200 } });
  if (mode === 'pc') await p.mouse.click(q[0], q[1]); else await p.touchscreen.tap(q[0], q[1]);
  for (let i = 0; i < 6; i++) { await p.waitForTimeout(260); await p.screenshot({ path: process.argv[2] + '_t' + i + '.png', clip: { x: Math.max(0, q[0] - 160), y: Math.max(0, q[1] - 110), width: 320, height: 200 } }); }
  await p.waitForTimeout(2500); const r3 = await p.evaluate(() => window.__rpg.S.bag.map(b => b.id).join(','));
  const r4 = await p.evaluate(() => ({ n: window.__rpg.drops.length, anim: window.__rpg.P.anim }));
  console.log(JSON.stringify({ r1, on, r2, r3, q, r4, errs })); await b.close();
})();
