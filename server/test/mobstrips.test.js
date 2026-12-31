'use strict';
// The pictures of the monsters: only the directions somebody faces are unpacked, never past a limit, and nobody on the screen loses the picture shown
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), RPG = path.join(__dirname, '../../rpg/'), M = JSON.parse(fs.readFileSync(RPG + 'mobs/mobs.json', 'utf8')), MB = 1048576;

test('cut sheets: eight lengths for every sheet of the kind, and they are the whole file', () => {
  for (const [k, J] of Object.entries(M)) { if (!J.cut) continue; const want = [...new Set(Object.values(J.ka).map(a => a.r))].flatMap(r => J.ab && J.ab.includes(r) ? [r + '', r + 'b'] : [r + '']);
    for (const f of want) { const L = J.cut[f]; assert.ok(L && L.length === 8 && L.every(n => n > 0), k + ' ' + f); assert.ok(J.trim[parseInt(f)], k + ' trim ' + f); const p = RPG + J.dir + f[0] + 's' + f.slice(1) + '.webp'; if (!fs.existsSync(RPG + J.dir)) continue;
      const b = fs.readFileSync(p); assert.equal(b.length, L.reduce((a, n) => a + n), p); let at = 0; for (const n of L) { assert.equal(b.toString('latin1', at, at + 4) + b.toString('latin1', at + 8, at + 12), 'RIFFWEBP', p); assert.equal(b.readUInt32LE(at + 4) + 8, n, p); at += n; }
      assert.ok(!fs.existsSync(RPG + J.dir + f + '.webp'), 'the old sheet is still there: ' + k + ' ' + f); } }
});

/* a page whose pictures come at once and weigh what they would; open: every bitmap not closed */
const text = fs.readFileSync, load = () => { fs.readFileSync = (f, ...a) => { const r = text(f, ...a); return typeof r === 'string' && /index\.html$/.test(String(f)) ? r.replace('const blobOf =', 'let blobOf =') : r; }; try { return page(); } finally { fs.readFileSync = text; } };
function game(pc) { const { X, ev } = load(), st = { open: new Set(), asked: [] };
  X.createImageBitmap = async (b, x, y, w, h, o) => { if (b.blob) o = x; const W = o ? o.resizeWidth : b.blob ? b.w : w, H = o ? o.resizeHeight : b.blob ? b.h : h; const q = { width: W, height: H, close() { this.width = this.height = 0; st.open.delete(q); } }; st.open.add(q); return q; };
  X.__blob = (p, J) => { st.asked.push(p); const r = parseInt(p.match(/(\d)s?(_\d)?b?\.webp$/)[1]), t = J.trim[r], n = Math.max(...Object.values(J.ka).filter(a => a.r === r).map(a => J.ab ? Math.ceil(a.n / 2) : a.n)), wide = i => t[i * 5 + 2] * n, whole = { blob: 1, w: Math.max(...[0, 1, 2, 3, 4, 5, 6, 7].map(wide)), h: (t[38] + t[39]) * (J.air ? 2 : 1) };
    const cut = J.cut && J.cut[r + (/b\.webp$/.test(p) ? 'b' : '')]; if (cut) whole.slice = (a, b) => { let i = 0, at = 0; while (at < a) at += cut[i++]; assert.equal(b - a, cut[i]); return { blob: 1, w: wide(i), h: t[i * 5 + 3] * (J.air ? 2 : 1) }; }; return Promise.resolve(whole); };
  ev('MOB = ' + JSON.stringify(M) + `; UI.pc = ${pc}; PPM = 26.83; VW = ${pc ? 1920 : 844}; VH = ${pc ? 1080 : 390}; blobOf = p => __blob(p, Object.values(MOB).find(J => J.dir && p.startsWith(J.dir))); clock = 100; P.x = P.z = 0; 0`); st.ev = ev; st.wait = async () => { for (let i = 0; i < 60; i++) await new Promise(setImmediate); }; return st; }
const KIND = Object.keys(M).filter(k => M[k].trim && M[k].ka && M[k].ka.walk && !M[k].split && !/^(pet|df)_/.test(k));

for (const pc of [true, false]) test((pc ? 'computer' : 'phone') + ': one direction is asked for, one is kept, the rest is closed', async () => {
  for (const k of ['troll_stone', 'gull_coast', KIND.find(k => !M[k].cut)]) { const g = game(pc); assert.equal(g.ev(`mobStrip('${k}', 0, 3, 1)`), null); await g.wait(); const J = M[k], s = g.ev(`(b => b && [b.width, b.height, b.sid, !!b.sh])(mobStrip('${k}', 0, 3, 1))`), sc = pc ? 1 : 0.85; assert.ok(s, k);
    const n = Math.max(...Object.values(J.ka).filter(a => a.r === 0).map(a => J.ab ? Math.ceil(a.n / 2) : a.n)); assert.deepEqual([...s], [Math.round(J.trim[0][17] * n * sc), Math.round(J.trim[0][18] * sc), k + '|3', !!J.air]); assert.equal(g.open.size, J.air ? 2 : 1, k + ' closes what it does not keep');
    g.ev(`mimDrop('${k}')`); assert.equal(g.open.size, 0); assert.equal(g.ev('MJ.n'), 0); }
});

test('a place just reached: the standing pictures of those who live there are fetched, and one direction of the cut ones is unpacked, before the server has said who is near', async () => { const g = game(false), W = JSON.parse(fs.readFileSync(RPG + 'world/world.json', 'utf8')), Z = W.zones.find(z => z.k === 0 && (z.m || []).includes('w10'));
  g.ev('mobHere(' + JSON.stringify(Z) + '); 0'); await g.wait(); const ids = new Set(Z.m.concat(Z.ag ? Z.ag.m : [], Z.ag && Z.ag.o || []).map(k => g.ev(`(MT['${k}'] || {}).spr`)).filter(k => M[k])); assert.ok(ids.size > 1);
  for (const k of ids) { assert.ok(g.asked.some(p => p.startsWith(M[k].dir + '0')), k); if (M[k].cut) assert.ok(g.ev(`!!MIM['${k}'].sp[0]`), k); } assert.equal(g.asked.length, ids.size, 'nothing else'); });

for (const pc of [true, false]) test((pc ? 'computer' : 'phone') + ': the limit holds, and what is on the screen stays', async () => { const g = game(pc), max = (pc ? 75 : 30) * MB, on = []; let t = 100;
  for (let i = 0; i < 60; i++) { t += 0.4; const k = KIND[i % 20]; if (i % 6 === 0 && on.length < (pc ? 6 : 3)) on.push(k); g.ev(`clock = ${t}; for (const k of ${JSON.stringify(on)}) mobStrip(k, 0, 2, 1); for (let d = 0; d < 8; d++) for (const r of [0, 1]) mobStrip('${k}', r, d, 0); sweepMob(); 0`); await g.wait(); g.ev('sweepMob(); 0');
    if (i > 5) for (const k of on.slice(0, -1)) assert.ok(g.ev(`!!MIM['${k}'].sp[2]`), k + ' is still drawn'); assert.ok(g.ev('MJ.n') < max * 1.25, `${Math.round(g.ev('MJ.n') / MB)} MB`); }
  g.ev(`clock = ${t + 1}; mimSweep = 0; sweepMob(); 0`); assert.ok(g.ev('MJ.n') <= max, `${Math.round(g.ev('MJ.n') / MB)} MB in the end`); g.ev(`clock = ${t + 20}; mimSweep = 0; sweepMob(); 0`); assert.equal(g.open.size, 0, 'nothing is left when nobody is near'); assert.equal(g.ev('MJ.n'), 0);
});

test('the browser has given the canvases new, empty memory: painted strips are let go, unpacked ones stay on the screen, an empty one is unpacked again', async () => { const g = game(true); g.ev("dispatchEvent = () => true; Event = function () { }; g.isContextLost = () => false; mobStrip('troll_stone', 0, 3, 1); 0"); await g.wait();
  const paint = "MIM.troll_stone.tint = { a: { 3: { width: 4, height: 4, close() { this.width = 0; } } } }; globalThis.__t = MIM.troll_stone.tint.a[3]; ";
  g.ev(paint + '0'); const got = () => g.ev("!!(MIM.troll_stone && MIM.troll_stone.sp[3])"); assert.ok(got());
  const H = fs.readFileSync(RPG + 'index.html', 'utf8'), i = H.indexOf('function gpuAgain()'), F = H.slice(i, H.indexOf('function gpuSoon()')); assert.ok(F.includes('farGone(1)') && F.includes('mimAgain()'));
  g.ev('farGone(1); 0'); assert.ok(got(), 'kept'); g.ev('mimAgain(); 0'); assert.equal(g.ev('__t.width'), 0, 'the painted one is closed'); assert.equal(g.ev('MIM.troll_stone.tint'), null);
  assert.equal(got(), !g.ev('mobVoid({ width: 4, height: 4 })'), 'an empty one goes, a full one stays'); g.ev('farGone(); 0'); assert.equal(g.ev('Object.keys(MIM).length'), 0, 'leaving a place still lets everything go'); });
