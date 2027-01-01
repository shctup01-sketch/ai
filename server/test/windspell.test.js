'use strict';
// The mage's two spells of the wind: what they cost, how often they strike, whom, and that page and server know them alike
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const ELEM = require('../shared/element'), GD = require('../shared/gamedata.json'), Q = page(), { ev } = Q, S = id => GD.SKD.mage.find(s => s.id === id);
test('level, cost, wait, grade and where the books are', () => { const f = id => { const s = S(id); return [s.lv, s.cd, s.gr, s.src, s.bk]; }; assert.deepEqual(f('m_gale'), [40, 7, 2, 'drop', 'bk_mage_m_gale']); assert.deepEqual(f('m_tempest'), [55, 25, 3, 'drop', 'bk_mage_m_tempest']);
  const from = b => Object.keys(GD.DROP).filter(k => JSON.stringify(GD.DROP[k]).includes(`"${b}"`)); assert.deepEqual([from('bk_mage_m_gale'), from('bk_mage_m_tempest')], [['w39'], ['w50']]); for (const k of ['w39', 'w50']) assert.equal(JSON.stringify(GD.DROP[k]).match(/bk_\w+/g).length, 1, k); assert.deepEqual([ELEM.spell('mage', 'm_gale'), ELEM.spell('mage', 'm_tempest')], [3, 3]); });
test('the wind slash: three strokes, each rolled by itself, none on one that has fallen', () => { const r = JSON.parse(ev(`(() => { const q0 = SKQ.length, h0 = skHit, n = []; try { skHit = (m, r, o) => { n.push(o.sk); if (n.length === 2) m.dead = true; }; galeAt({ x: 1, z: 0 }); const L = SKQ.splice(q0); const H = []; L.forEach(q => { q.fn(); SKQ.splice(q0).forEach(h => { H.push(+(q.t + h.t).toFixed(2)); h.fn(); }); }); return JSON.stringify([H, n]); } finally { skHit = h0; } })()`)); assert.deepEqual(r, [[0.3, 0.45], ['m_gale', 'm_gale']]); });
const storm = n => JSON.parse(ev(`(() => { const h0 = skHit, m0 = mobs.splice(0), on = {}, at = []; const M = Array.from({ length: ${n} }, (_, i) => ({ id: i, x: 0, z: 0, r: 0.4, hp: 1, kind: 'wolf' })); try { mobs.push(...M); skHit = m => { on[m.id] = (on[m.id] || 0) + 1; }; const o = tempest(0, 0); let k = 0; for (let t = 0; t < o.life; t += 0.05) { tempestTick(o, 0.05); } return JSON.stringify([o.n, Object.values(on)]); } finally { skHit = h0; mobs.splice(0); mobs.push(...m0); } })()`));
test('the tempest: ten times three strokes, at most four on one, shared evenly', () => { for (const n of [0, 1, 2, 3, 7, 10, 30]) { const [k, L] = storm(n), all = L.reduce((a, b) => a + b, 0); assert.equal(k, 10); assert.equal(all, Math.min(30, 4 * n), n + ''); if (n) assert.ok(Math.max(...L) <= 4 && Math.max(...L) - Math.min(...L) <= 1 && L.length === n, JSON.stringify(L)); } });

test('a stroke, its light and a blade are drawn without a fault, one\'s own and another\'s, on a PC and on a phone', () => {
  const { ev } = page();
  ev(`fxTint = () => ({}); WND.im = {}; WND.ok = 1; window.__c = document.createElement('canvas').getContext('2d'); 0`);
  for (const pc of [true, false]) for (const g of [0, 1]) for (const age of [0.02, 0.12, 0.3]) for (let sd = 0; sd < 12; sd++) {
    ev(`UI.pc = ${pc}; { const o = { t: 'tbolt', x: P.x, z: P.z, g: ${g}, sd: ${sd * 7}, age: ${age}, life: 0.42 }; tboltDraw(__c, o, 26.8); tboltLight(o, 26.8); const q = { t: 'gale', x: P.x, z: P.z, a: 1, i: ${sd % 3}, g: ${g}, sd: ${sd + 1}, age: ${age}, life: 0.55 }; galeDraw(__c, q, 26.8); } 0`);
  }
  assert.ok(ev('TBTOP.length') === 6);
});
test('m_tempest: what the wind carries goes round one way only, stays by the storm, and takes the colour of the ground', () => {
  const H = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'), cut = a => { const i = H.indexOf(a); assert.ok(i > 0, a); return H.slice(i, H.indexOf('\n', i)); };
  const fly = Function(cut('const bH = ') + '\n' + cut('const tpsFly = ') + '\nreturn tpsFly;')();
  for (let i = 0; i < 40; i++) for (let k = 0; k < 40; k++) { const o = { x: 5, z: -3, age: k * 0.13 }, a = fly(o, i, 300, 1.2, 8, 1.8, 10.8); o.age += 0.01; const b = fly(o, i, 300, 1.2, 8, 1.8, 10.8); if (b.h !== a.h) continue;
    assert.ok(b.an > a.an, 'backwards ' + i); assert.ok(Math.hypot(a.x - o.x, a.z - o.z) < 11.5); assert.ok(a.gu > 0 && a.gu <= 1.001); }
  assert.ok(/wndTint\(wndCol\(o\)\[0\]\)/.test(H)); assert.ok(/UI\.pc \? 34 : 17/.test(H) && /UI\.pc \? 20 : 10/.test(H));   /* a phone draws half */ });
test('the two names are written in one place only, and the book, the codex and the server take them from there', () => {
  const fs = require('fs'), path = require('path'), H = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), G = require('../shared/gamedata.json');
  for (const id of ['m_gale', 'm_tempest']) { const n = ev(`SKD.mage.find(s => s.id === '${id}').n`); assert.equal(H.split(n).length, 2, id); assert.equal(ev(`IT['bk_mage_${id}'].n`), '마법서: ' + n); assert.equal(G.IT['bk_mage_' + id].n, '마법서: ' + n); }
});
test('what flies with the wind: leaves over grass, grit over stone; less of it is seen by night; a few tinted grounds are kept and no more', () => {
  ev(`WND.ok = true; WND.im = {}; window.__c = document.createElement('canvas').getContext('2d'); 0`);
  assert.deepEqual(JSON.parse(ev(`JSON.stringify(['grass', 'leaves', 'stone', 'sand', 'snow'].map(gr => wndGrass({ gr })))`)), [true, true, false, false, false]);
  for (const pc of [true, false]) { ev(`UI.pc = ${pc}; WNT = null; for (const k in KDC) wndTint(KDC[k][0]); 0`); assert.ok(ev('WNT.length') <= 4); }
  for (const r of [1.3, 10]) for (let i = 1; i < 10; i++) ev(`wndSettle(__c, { x: P.x, z: P.z, r: ${r}, sd: 2.4, gr: 'grass' }, ${i / 10}, 26.8, n => n); 0`);
  ev('blocked = () => false; 0');
  for (const gr of ['grass', 'stone', 'water']) for (const wk of [1, 2]) for (const age of [0.01, 0.3, 3, 8]) ev(`wndMark({ wk: ${wk}, x: P.x, z: P.z, a: 1, r: 10, sd: 77, age: ${age}, life: 9, gr: '${gr}' }, 26.8); 0`);
});
