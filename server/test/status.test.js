'use strict';
// The status window beside the bag (invHtml in rpg/index.html): what it says and how it is laid out, read without a browser.
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const P = page(), { ev } = P, H = P.file('index.html');
test('status: a value is short; what follows from it stands on a line of its own, in parts that stay whole', () => {
  const h = ev('invHtml()'), rows = [...h.matchAll(/<div(?: class="(\w+)")?><span>([^<]+)<\/span><b[^>]*>([^<]*)<\/b>(?:<i>(.*?)<\/i>)?<\/div>/g)].map(m => [m[2], m[3], m[1], m[4]]);
  const mr = rows.find(r => r[0] === '마법 저항'); assert.ok(mr, 'no 마법 저항'); assert.match(mr[1], /^-?\d+$/); assert.equal(mr[2], 'two'); assert.match(mr[3], /^<u>마법 회피 \+\d+%<\/u>$/);
  for (const r of rows) { assert.ok(r[0].length <= 8, r[0]); assert.ok(r[1].length <= 22, r.join()); }
});
test('status: a label is one line and neither the list nor the bag goes sideways', () => { assert.match(H, /\.kv, \.grid \{ overflow-x: hidden; \}/); assert.match(H, /\.kv > div:not\(\.s6\):not\(\.nm\) > span \{ flex: none; white-space: nowrap;/); assert.match(H, /\.cell img\.ico \{ width: min\(42px, 100%\); height: min\(42px, 100%\);/); });
test('status: an empty slot has no words in it: its name is on the hover text, its thing is the picture pressed into the stone', () => {
  const keep = ev('S.eq'), G = require('fs'), T = require('path').join(__dirname, '../../'); P.X.__e = {}; ev('S.eq = __e'); const h = ev('invHtml()'), L = [...h.matchAll(/<button class="slot([^"]*)" style="left:([\d.]+)%;top:([\d.]+)%;--r:(-?\d+)" data-a="sel_eq_(\w+)" title="([^"]+)" aria-label="([^"]+)">([^<]*)<\/button>/g)]; P.X.__k = keep; ev('S.eq = __k');
  assert.equal(L.length, 13); const at = {}; for (const [, on, x, y, r, k, t, a, words] of L) { assert.equal(on + words, ''); assert.equal(t, a); assert.ok(+r >= 0, k); at[k] = [+x, +y, +r]; } assert.equal(new Set(L.map(m => m[4])).size, 13); assert.equal(new Set(L.map(m => m[2] + ',' + m[3])).size, 13);
  /* head, neck, body, belt, feet: one column, from above; the gloves beside the belt */
  const mid = ['helm', 'neck', 'armor', 'belt', 'boots']; mid.forEach((k, i) => { assert.equal(at[k][0], 50); if (i) assert.ok(at[k][1] > at[mid[i - 1]][1]); }); assert.equal(at.gloves[1], at.belt[1]); assert.equal(at.wpn[1], at.shield[1]); assert.ok(!/DOLL_SVG|doll\.webp|\.sil \{/.test(H));
  /* the strip of pictures is in the order the page counts in */
  const py = G.readFileSync(T + 'tools/ui/relief.py', 'utf8'), O = [...py.slice(py.indexOf('ORDER = ['), py.indexOf('T, S = ')).matchAll(/\('(\w+)', '(\w+)',/g)]; assert.equal(O.map(m => m[1]).join(), ev('RELIEF.join()')); assert.ok(H.includes(`100% / ${O.length - 1}) 0 / ${O.length}00% 100%`));
  const im = G.readFileSync(T + 'rpg/ui/relief.webp'); assert.ok(im.length < 40 * 1024, im.length); assert.equal(im.toString('latin1', 12, 16), 'VP8X'); assert.equal(im.readUIntLE(24, 3) + 1, (im.readUIntLE(27, 3) + 1) * O.length); for (const m of O) assert.ok(G.existsSync(T + 'rpg/icons/' + m[2] + '.webp'), m[2]); });
test('numbers: one face draws every number, Cinzel (its 1 is an I) only words that hold none', () => {
  const D = P.file('ui/dragon.css'), nf = H.match(/--nf: ([^;]+);/)[1]; assert.match(nf, /^"Noto Sans KR", "Malgun Gothic",/); assert.ok(!/Cinzel/.test(nf)); assert.ok(H.includes('family=Cinzel:wght@700&family=Nanum+Myeongjo:wght@700;800&family=Noto+Sans+KR:wght@500;700')); assert.ok(!/@font-face/.test(H + D));
  const rule = (css, re) => [...css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(m => re.test(m[2])).map(m => m[1].trim()), sheet = H.slice(H.indexOf('<style>', H.indexOf('id="gfont"')), H.indexOf('</style>', H.indexOf('id="gfont"')));
  assert.deepEqual(rule(sheet, /Cinzel/).sort(), ['#gTitle .gtap em', '.bar > span em:first-child', '.df em', '.dlg .stat6 span', '.gcb i', '.gct em', '.ghd .glv i', '.glh em', '.gslot .gsn', '.gst6 i', '.gstat'].sort()); assert.deepEqual(rule(D, /Cinzel/), ['html.dg .df em']);
  const N = rule(sheet, /var\(--nf\)/).concat(rule(D, /var\(--nf\)/)).join(' , '); for (const k of ['.num', '#bPg', '.dps b', '.cell i', '.slot i', '.cw header span', 'body.pc .act button::after', '#qgrid button::after', '.qpg b', '#todT', '.dgft b', '.dgr b', '.bs .cell i']) assert.ok(N.includes(k), k);
  assert.match(sheet, /\.num \{[^}]*tabular-nums/); assert.ok(!/\.font = [^;]*Cinzel/.test(H)); });
test('status: on the PC the window is as tall as its values, up to the bar below, and what follows from a value stays on its line', () => { const C = P.file('ui/dragon.css'); assert.match(C, /\.modal\.clear \.cs \{[^}]*min-height: 396px; max-height: max\(396px, min\(580px, calc\([^;]+\)\)\); height: auto;/); assert.match(C, /html\.dg body\.pc \.kv > \.two \{ display: flex; flex-wrap: wrap;/); });
