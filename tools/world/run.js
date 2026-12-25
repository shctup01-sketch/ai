// node run.js outdir [filter]  — renders the prop catalogue (forge.js) inside forge.html and writes body/shadow PNGs + meta.json
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const Q = 'pxm=8&fw=2&fh=2&yaw=0.7854&ws=1.4&shake=1&cob=1&lush=1&fine=1&nat=1&rag=1&grd=1&rw=1&ki=2.0&hi=0.7&exp=1.0&forge=1';
(async () => { const [out, filt] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=6000'] }); const p = await b.newPage();
  const root = path.join(__dirname, '..'); await p.route('http://map.local/**', r => { const f = path.join(root, new URL(r.request().url()).pathname); return fs.existsSync(f) ? r.fulfill({ path: f }) : r.fulfill({ status: 404, body: '' }); });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('http://map.local/world/forge.html?' + Q); await p.waitForFunction(() => window.DONE, null, { timeout: 600000 }); const st = await p.evaluate(() => window.DONE); if (st !== true) { console.log('fail', st, errs); process.exit(1); }
  const src = fs.readdirSync(__dirname).filter(f => /^forge\d.*\.js$/.test(f)).sort().map(f => fs.readFileSync(path.join(__dirname, f), 'utf8')).join('\n');
  await p.evaluate(f => { window.FFILT = f || ''; }, filt || '');
  const fe = await p.evaluate(s => { try { window.FEV(s); return 'ok'; } catch (e) { return 'ERR ' + e.message + ' ' + (e.stack || '').slice(0, 600); } }, src); if (fe !== 'ok') { console.log(fe); process.exit(1); }
  await p.waitForFunction(() => !window.FWAIT || window.FWAIT(), null, { timeout: 600000 });   // models still loading (forge5)
  let names = await p.evaluate(() => window.FORGE.names); if (filt) { const re = new RegExp(filt); names = names.filter(n => re.test(n)); }
  const metaF = path.join(out, 'meta.json'), meta = fs.existsSync(metaF) ? JSON.parse(fs.readFileSync(metaF)) : {}; const t0 = Date.now();
  // FOOT=1: only the fine footprints are worked out and merged into meta.json (no pictures)
  if (process.env.FOOT) { let c = 0; for (const n of names) { const r = await p.evaluate(n => window.FORGE.foot(n), n); if (r.err) { console.log('ERR', n, r.err); continue; } if (!meta[n]) continue; if (r.fp && r.fp.length) { meta[n].fp = r.fp; c++; } else delete meta[n].fp; }
    const FT = {}; for (const [k, v] of Object.entries(meta)) if (v.fp) FT[k] = v.fp.map(q => q.map(([a, b]) => [+a.toFixed(1), +b.toFixed(1)])); fs.writeFileSync(path.join(__dirname, 'foot.json'), JSON.stringify(FT));
    fs.writeFileSync(metaF, JSON.stringify(meta)); console.log('foot done', c, '/', names.length, errs.slice(0, 5)); await b.close(); return; }
  for (const [k, n] of names.entries()) { const r = await p.evaluate(n => window.FORGE.run(n), n); if (r.err) { console.log('ERR', n, r.err); continue; }
    fs.writeFileSync(path.join(out, n + '.png'), Buffer.from(r.col.split(',')[1], 'base64')); if (r.sh) fs.writeFileSync(path.join(out, n + '_s.png'), Buffer.from(r.sh.split(',')[1], 'base64')); else try { fs.unlinkSync(path.join(out, n + '_s.png')); } catch (e) {}
    meta[n] = r.meta; if (k % 20 === 0) console.log(k, '/', names.length, n, ((Date.now() - t0) / 1000).toFixed(0) + 's'); }
  fs.writeFileSync(metaF, JSON.stringify(meta)); console.log('done', names.length, errs.slice(0, 5)); await b.close(); })();
