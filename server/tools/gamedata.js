// Dumps the game's own rule tables from rpg/index.html into shared/gamedata.json, so the server judges kills, drops, shops and
// enchanting with exactly the numbers the client plays by. Run after changing those tables in index.html:
//   node tools/gamedata.js            (needs Playwright + Chromium, as the repo's other render tools)
const path = require('path'), fs = require('fs');
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
const RPG = path.join(__dirname, '../../rpg'), OUT = path.join(__dirname, '../shared/gamedata.json');
const HOOK = `window.__GD = () => { const it = {}; for (const id in IT) { const o = IT[id]; if (!o || !o.n) continue; it[id] = { n: o.n, k: o.k, st: o.st ? 1 : 0, acc: o.acc ? 1 : 0, pr: o.pr || 0, tw: o.tw || null, sv: sellP(o), w: o.w || 0, safe: o.safe || 0, cb: o.cb || null, sk: o.sk || null, use: o.use || null, dur: o.dur || 0, wt: o.wt || null, dj: o.dj ? 1 : 0, lv: o.lv || 0, cls: o.cls || null, job: o.job || null, gear: GEARK(id) ? 1 : 0 }; }
  const mt = {}; for (const k in MT) { const T = MT[k]; if (!T || !T.name) continue; mt[k] = { name: T.name, lv: T.lv, hp: T.hp, exp: T.exp || 0, boss: T.boss ? 1 : 0, tank: T.tank || 0, drop: T.drop || null, gc: goldC(T) }; }
  const skd = {}; for (const c in SKD) skd[c] = SKD[c].map(s => ({ id: s.id, lv: s.lv, job: s.job || null, bk: s.bk || null, src: s.src || null, gift: s.gift ? 1 : 0, n: s.n }));
  const skg = {}; for (const c in SKD) skg[c] = SKD[c].filter(s => s.gift).map(s => s.id);
  return JSON.stringify({ v: V, S0: JSON.parse(S0), KIT, RCP, SHOP_USE, GSHOP, BAGX, CSP: Object.fromEntries(Object.entries(CSP).map(([k, p]) => [k, { pr: p.pr, lim: p.lim || 0, wk: p.wk || 0, q: p.q || 0, got: p.got || null, box: p.box || null, cnt: p.cnt || 0, ttl: p.ttl || null, vend: /^vend_/.test(k) ? 1 : 0 }])), CBOX: typeof CBOX !== 'undefined' ? CBOX : {}, CDIA, CBL, SKG: skg, SPAWN_MIX: typeof SPAWN_MIX !== 'undefined' ? SPAWN_MIX : null, GPERK: [0,1,2,3,4,5,6,7,8,9,10].map(GPERK), IT: it, MT: mt, DROP, DPOOL, XDROP, TANK, CNT, SKD: skd, BOSS_AT, QD: QD.map(q => ({ t: q.t, goal: q.goal, ev: q.ev, rw: q.rw, rep: q.rep ? 1 : 0 })),
    GOLDR, GOLDMAX, NEED: Array.from({ length: 101 }, (_, i) => i ? need(i) : 0), PNEED: Array.from({ length: 101 }, (_, i) => i ? petNeed(i) : 0), eliteP: RULE.eliteP }); };
`;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }); const p = await (await b.newContext({ viewport: { width: 1280, height: 720 } })).newPage(); p.on('pageerror', e => console.log('PAGEERR', e.message)); p.on('requestfailed', r => console.log('FAIL', r.url()));
  await p.route('http://game.local/**', r => { const u = decodeURIComponent(new URL(r.request().url()).pathname); if (u === '/' || u === '/index.html') { const s = fs.readFileSync(path.join(RPG, 'index.html'), 'utf8'); if (!s.includes('window.__rpg = {')) throw new Error('hook point moved'); return r.fulfill({ body: s.replace('window.__rpg = {', HOOK + 'window.__rpg = {'), contentType: 'text/html' }); }
    const f = path.join(RPG, u); return fs.existsSync(f) ? r.fulfill({ path: f }) : r.fulfill({ status: 404, body: '' }); });
  await p.goto('http://game.local/?maxall=1&ui=pc'); await p.waitForSelector('#gTitle.vis'); await p.mouse.click(400, 190); await p.waitForSelector('#gLogin', { state: 'visible' });
  await p.click('[data-g="toreg"]'); await p.fill('#gRId', 'gdat' + (Date.now() % 1e5)); await p.fill('#gRPw', 'abc123'); await p.fill('#gRPw2', 'abc123'); await p.click('#gReg button[type=submit]');
  await p.waitForSelector('#gSel.vis, #gSrv.vis'); await p.waitForTimeout(1200); if (!(await p.$('#gSrv.vis'))) { await p.click('[data-g="tosrv"]'); await p.waitForSelector('#gSrv.vis'); }
  await p.click('.gsv[data-srv="draen"]'); await p.waitForSelector('#gSel.vis'); await p.waitForTimeout(1200); await p.click('.gslot[data-slot="3"]'); await p.waitForTimeout(400); await p.click('#gStart'); await p.waitForFunction(() => window.__GD, null, { timeout: 120000 });
  const j = JSON.parse(await p.evaluate(() => window.__GD())); await b.close();
  fs.writeFileSync(OUT, JSON.stringify(j)); console.log('gamedata', 'v' + j.v, Object.keys(j.IT).length, 'items', Object.keys(j.MT).length, 'monsters', (fs.statSync(OUT).size / 1024 | 0) + 'KB');
})();
