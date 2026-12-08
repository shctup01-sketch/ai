// the starting area's fixed spawns, grouped by field (same bands as bal1.js)
const { chromium } = require('playwright'), fs = require('fs');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await (await b.newContext({ viewport: { width: 833, height: 388 }, hasTouch: true })).newPage();
  await p.goto('http://localhost:8765/?ui=mobile&v=' + Date.now()); await p.waitForSelector('#pick .card'); await (await p.$$('#pick .card'))[0].click();
  await p.waitForFunction(() => window.__rpg && window.__rpg.world && window.__rpg.world(), null, { timeout: 30000 }); await p.waitForTimeout(2000);
  const d = await p.evaluate(() => {
    const R = window.__rpg, o = {};
    for (const f of R.SF.fixed) {
      const [x, z] = R.T2(f.x, f.z);
      const zn = z >= 114.5 && Math.abs(x) < 60 ? '남쪽 끝' : z >= 91 && Math.abs(x) < 60 ? '초원 안쪽' : z >= 69 && Math.abs(x) < 60 ? '마을 앞 초원' : x < -62 ? '서쪽 해안' : x > 60 ? '동쪽 언덕' : z < -46.5 ? '북쪽 풍차 들판' : '마을 외곽';
      if (!o[zn]) o[zn] = {};
      o[zn][f.type] = (o[zn][f.type] || 0) + 1;
    }
    return o;
  });
  fs.writeFileSync(process.argv[2], JSON.stringify(d)); console.log(JSON.stringify(d)); await b.close();
})();
