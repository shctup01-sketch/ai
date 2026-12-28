// dump the game's drop data as it runs (offline rules): zones and their monsters, fixed spawns by zone, monster table, item names, DROPX / EARLY
const { chromium } = require('playwright'), fs = require('fs');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await b.newContext({ viewport: { width: 833, height: 388 }, hasTouch: true }); const p = await ctx.newPage(), errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.route('**/*', async r => { const u = new URL(r.request().url()); if (u.pathname !== '/' && u.pathname !== '/index.html') return r.continue();
    const res = await r.fetch(); let s = await res.text(); const a = 'window.__rpg = {'; if (!s.includes(a)) throw new Error('hook not found'); s = s.replace(a, a + ' wZone, DPOOL, expMul, RULE, ruleN,'); return r.fulfill({ response: res, body: s }); });
  await p.goto('http://localhost:8765/?play=' + 0 + '&ui=mobile&v=' + Date.now());
  await p.waitForFunction(() => window.__rpg && window.__rpg.world && window.__rpg.world(), null, { timeout: 30000 }); await p.waitForTimeout(2500);
  const d = await p.evaluate(() => { const R = window.__rpg, W = R.world(), fx = {};
    for (const f of R.SF.fixed) { const z = R.wZone(f.x, f.z), n = z ? z.n : '(구역 없음)'; (fx[n] || (fx[n] = {}))[f.type] = ((fx[n] || {})[f.type] || 0) + 1; }
    const IT = {}; for (const k in R.IT) { const t = R.IT[k]; IT[k] = { n: t.n, k: t.k, wt: t.wt, cls: t.cls, acc: t.acc, pr: t.pr, ws: t.ws, wl: t.wl, add: t.add, hit: t.hit, ac: t.ac, o: t.o }; }
    return { zones: W.zones.map(z => ({ n: z.n, k: z.k, lv: z.lv, m: z.m || null })), fixed: fx, MT: Object.fromEntries(Object.entries(R.MT).filter(([k]) => !/^f_/.test(k)).map(([k, T]) => [k, Object.assign({}, T, { name: R.ruleN(T) })])) /* the tables go by the monsters' old names (ruleN); f_*: a druid's shapes, not monsters */, IT, DROP: R.DROP, DPOOL: R.DPOOL, RULE: R.RULE, expMul: [-10, -5, -3, 0, 3, 5, 10].map(dl => [dl, R.expMul(20 + dl)]), heroLv: R.S.lv }; });
  fs.writeFileSync(process.argv[2], JSON.stringify(d)); console.log('zones', d.zones.length, 'MT', Object.keys(d.MT).length, 'fixed', JSON.stringify(d.fixed).slice(0, 900), 'expMul', JSON.stringify(d.expMul), 'ERRS', errs); await b.close();
})();
