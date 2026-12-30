'use strict';
// Who sees a monster come (wild.js inView), what the control room says of the smallest 루엔, of two places of one name and of gear, and the way back to 391 (tools/weekback.js)
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const { Db } = require('../src/db'), { SkillCfg } = require('../src/skillcfg'), { Tune } = require('../src/tune'), { Weekly } = require('../src/weekly'), { ownAll } = require('../src/ownall'), RG = require('../src/regen'), E = require('../src/econ'), { GD, MT } = E, { Wild, SF, halfOf } = require('../src/wild'), { B, means } = require('../src/ownmob'), { hour, worth } = require('../src/ownregen'), { page } = require('./page');
const WORLD = require('../../rpg/world/world.json'), NOW = Date.UTC(2026, 11, 30, 3), roller = a => () => (a = a * 16807 % 2147483647) / 2147483647;
function boot(db) { db = db || new Db(':memory:'); const o = { db, now: () => NOW, audit: () => {} }, tune = new Tune(o), skc = new SkillCfg(o), weekly = new Weekly({ db, now: () => NOW }), own = ownAll({ ...o, tune, skc, weekly, live: { terrain: { world: WORLD } } }); return { db, own, K: own.K }; }
const field = ps => { const W = Object.create(Wild.prototype); W.now = () => 1e6 * 1000; W.grid(ps); return W; }, at = (x, z, o) => Object.assign({ x: x * 100, z: z * 100 }, o);

test('nothing is born on anybody\'s screen: each one\'s own width, from 26 to 37 m to a side', () => {
  assert.deepEqual([halfOf(null), halfOf(0), halfOf(2340), halfOf(2780), halfOf(9999), halfOf(NaN), halfOf(-5)], [26, 26, 26, 27.8, 37, 26, 26]);
  for (const n of [1, 200]) { const far = Array.from({ length: n - 1 }, (_, i) => at(5000 + i * 40, 5000)), W = sx => field([at(0, 0, { sx }), ...far]); /* few and many: two ways of looking */
    for (const [sx, x, z, ok] of [[0, 25.9, 0, 0], [0, 26.1, 0, 1], [27.8, 27.7, 0, 0], [27.8, -27.9, 0, 1], [36.7, 36.6, 30, 0], [36.7, 36.8, 30, 1], [36.7, 30, 31.1, 1], [36.7, -30, -30.9, 0]]) assert.equal(W(sx).clear(x, z, false), !!ok, [n, sx, x, z].join()); }
});

test('one who has just arrived sees the land filled from 9 m on, and nobody else sees anything come', () => {
  const t = 1e6, a = at(0, 0), b = at(35, 0, { fillT: t + 2 }), W = field([a, b]); assert.equal(W.clear(45, 0, true), true, 'on the screen of the one who came'); assert.equal(W.clear(35, 8, true), false, 'right beside'); assert.equal(W.clear(20, 0, true), false, 'on the other one\'s'); assert.equal(W.clear(45, 0, false), false, 'walking: nobody\'s at all');
  const c = at(4, 0, { fillT: t + 1 }), V = field([at(0, 0, { fillT: t + 2 }), c]); assert.equal(V.clear(15, 0, true), true, 'two who came together'); assert.equal(field([at(0, 0, { fillT: t - 1 }), c]).clear(15, 0, true), false, 'its three seconds are over');
});

test('an animal is there before it comes onto a wide screen, and no farther out than before on others', () => {
  const W = field([]), s = (sx, x) => W.shown({ x: 0, z: 0, sx }, { x, z: 0, T: { ani: 1 } }, false); assert.deepEqual([s(0, 33.9), s(0, 34.1), s(27.8, 34.1), s(36.7, 37.6), s(36.7, 37.8)], [true, false, false, true, false]);
});

test('the page says how wide its screen is, and counts the same alone', () => {
  const { ev } = page(); ev('PPM = 26.83; P.x = 0; P.z = 0'); const f = w => { ev(`VW = ${w} * 707`); return [ev('sfHalf()'), ev('sfSeen(26.5, 0)'), ev('sfSeen(36, 0)'), ev('sfSeen(38, 0)')]; };
  const [n, m, w, x] = [16 / 9, 1920 / 945, 2560 / 945, 5].map(f); assert.ok(Math.abs(n[0] - 24.4) < 0.1 && Math.abs(m[0] - 27.8) < 0.1 && Math.abs(w[0] - 36.7) < 0.1, [n[0], m[0], w[0]].join()); assert.deepEqual([n.slice(1), m.slice(1), w.slice(1), x.slice(1)], [[false, false, false], [true, false, false], [true, true, false], [true, true, false]]); assert.equal(ev('SF.SXM'), SF.SXM); assert.equal(ev('SF.SX'), SF.SX);
});

test('루엔 of the first levels: the least that is shown is the least that is given, the shown mean is the real one, and a change of something else changes nothing', () => {
  const t = boot(), many = (k, seed, n) => { const R = roller(seed), o = []; for (let i = 0; i < n; i++) o.push(E.goldRoll({ type: k }, MT[k], 0, 1, R)[0]); return o; }, mean = L => L.reduce((a, b) => a + b, 0) / L.length, low = Object.keys(B).filter(k => MT[k].gc && !MT[k].boss && MT[k].lv <= 10); assert.ok(low.length > 20);
  try { for (const k of low) { const L = many(k, 9, 4000), G = L.filter(g => g > 0); assert.equal(B[k].g0, 20, k); assert.equal(Math.min(...G), 20, k); const T = means(k, B[k]); assert.ok(Math.abs(T.gh / T.kh / mean(many(k, 5, 60000)) - 1) < 0.02, k); }
    const k = 'w05', was = many(k, 3, 5000), set = v => assert.equal(t.own.set('mob', [{ key: k, v: Object.assign({}, B[k], v) }], 'o').ok, 1); set({ lv: 12 }); assert.ok(MT[k].gd); assert.deepEqual(many(k, 3, 5000), was, 'another level'); set({ g1: B[k].g1 + 1 }); assert.ok(Math.abs(mean(many(k, 3, 60000)) / mean(((MT[k] = Object.assign({}, MT[k], { gd: undefined })), many(k, 3, 60000))) - 1) < 0.01, 'one more at the top');
    set({ gp: 80 }); const M = means(k, t.own.cur('mob', k)); assert.ok(Math.abs(M.gp - 80 / B[k].gp * 100) <= 1, 'as much more as the chance'); assert.ok(Math.abs(M.gh / M.kh / mean(many(k, 5, 60000)) - 1) < 0.02);
    let last = 0; for (let g0 = 1; g0 <= 60; g0++) { set({ g0 }); const m = mean(many(k, 3, 20000).filter(g => g > 0)); assert.ok(m >= last - 0.01 && Math.min(...many(k, 3, 5000).filter(g => g > 0)) >= g0, 'g0 ' + g0); last = m; } } finally { t.own.resetAll(['mob'], 'o'); }
});

test('the page rolls the 루엔 as the server does, with the owner\'s numbers too', () => {
  const t = boot(), { ev } = page(); try { for (const v of [{ gp: 80 }, { g0: 7 }, { g0: 45, g1: 300 }]) { assert.equal(t.own.set('mob', [{ key: 'w05', v: Object.assign({}, B.w05, v) }], 'o').ok, 1); for (let i = 1; i < 300; i++) { const L = [i / 7 % 1, i / 300]; let a = 0; const T = MT.w05, x = E.goldRoll({ type: 'w05' }, T, 0, 1, () => L[a++ % 2]), y = ev(`(() => { const L = [${L}], was = Math.random; let a = 0; Math.random = () => L[a++ % 2]; try { return goldRoll({ type: 'w05' }, ${JSON.stringify(T)}, 0, 1); } finally { Math.random = was; } })()`); assert.deepEqual([...y], x); } } } finally { t.own.resetAll(['mob'], 'o'); }
});

test('a line kept from before: the least 루엔 and the time of an animal are read as they are written now', () => {
  const db = new Db(':memory:'), a = boot(db), put = (k, v, d) => db.d.prepare('INSERT INTO owner_val (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?)').run('mob', k, JSON.stringify(v), JSON.stringify(d), 'o', 1); assert.ok(a);
  put('w05', Object.assign({}, B.w05, { g0: 12, hp: 77 }), Object.assign({}, B.w05, { g0: 12 })); put('hare', Object.assign({}, B.hare, { re: 50, hp: 9 }), Object.assign({}, B.hare, { re: 105 })); const t = boot(db);
  try { assert.deepEqual(t.own.cur('mob', 'w05'), Object.assign({}, B.w05, { hp: 77 })); assert.equal(MT.w05.hp, 77); assert.equal(MT.w05.gd, undefined); assert.equal(MT.hare.hp, 9); assert.equal(MT.hare.re, GD.MT.hare.re); assert.equal('re' in B.hare, false); assert.equal(t.own.list().rows.filter(r => r.moved).length, 0); assert.equal(t.own.set('mob', [{ key: 'hare', v: Object.assign({}, B.hare, { hp: 5 }) }], 'o').ok, 1); } finally { t.own.resetAll(['mob'], 'o'); }
});

test('a line kept from before whose 루엔 the owner had set stands as it was set: not dropped, and nothing paid beyond it', () => {
  const db = new Db(':memory:'), put = (k, v, d) => db.d.prepare('INSERT INTO owner_val (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?)').run('mob', k, JSON.stringify(v), JSON.stringify(d), 'o', 1); assert.ok(boot(db));
  put('w05', Object.assign({}, B.w05, { g0: 12, g1: 18, hp: 500 }), Object.assign({}, B.w05, { g0: 12 })); const t = boot(db);
  try { const c = t.own.cur('mob', 'w05'); assert.deepEqual([c.g0, c.g1, c.hp], [12, 18, 500]); assert.equal(MT.w05.hp, 500); assert.ok(MT.w05.gd, 'its own 루엔 counts'); let most = 0; const R = roller(9); for (let i = 0; i < 4000; i++) { const x = E.goldRoll({ type: 'w05' }, MT.w05, 0, 1, R); most = Math.max(most, x[0] || 0); } assert.ok(most > 0 && most <= 18, 'never more than was set: ' + most); } finally { t.own.resetAll(['mob'], 'o'); }
});

test('a gull in the air is taken hold of where it is seen, and what stands behind it is not the gull', () => {
  const { ev } = page(); ev(`MOB = ${fs.readFileSync(path.join(__dirname, '../../rpg/mobs/mobs.json'), 'utf8')}; PPM = 26.83; CP = 0.866; SP = 0.5; X0 = TOP = 0; P.x = P.z = cam.x = cam.y = 0; 0`);
  const at = (lft, up) => ev(`(() => { mobs.length = 0; const m = spawnMob('gull', [6, 6]); m.kind = 'wolf'; m.lft = ${lft}; mobs.push(m); return pick(sx(m.x) * SC, (sy(m.z) - ${lft} * HS * CP * PPM - ${up}) * SC) === m; })()`);
  assert.equal(at(2.6, 20), true, 'its body in the air'); assert.equal(at(2.6, 34), true); assert.equal(at(2.6, -40), false, 'the empty air below it'); assert.equal(at(0, 15), true, 'and on the ground as ever');
});

test('two places of one name: chances, the hour and the warning for each', () => {
  const t = boot(), Q = WORLD.zones.filter(z => z.n === '해안 모래밭'), V = t.K.regen.view(), G = V.grounds.filter(g => g.n === '해안 모래밭'); assert.equal(Q.length, 2); assert.deepEqual(G.map(g => g.id), ['해안 모래밭 (1)', '해안 모래밭 (2)']); assert.equal(new Set(V.grounds.map(g => g.id)).size, V.grounds.length);
  try { const P = t.K.regen.places().filter(p => p.n === '해안 모래밭'); P.forEach((p, i) => { assert.deepEqual([...t.K.regen.odds(p, k => t.own.cur('regen', k))], [...RG.real(RG.lists(Q[i]), RG.shares(), RG.MATE)]); assert.ok(hour(t.K.regen.odds(p, k => t.own.cur('regen', k))).g > 0); });
    const w = t.own.plan('regen', [{ key: 'share', v: { s: [0, 0, 100] } }]).warn.filter(x => /해안 모래밭.*아예/.test(x)); assert.equal(w.length, 1); assert.match(w[0], /\(2\)/);
    assert.equal(t.own.set('regen', [{ key: '해안 모래밭 (2)|h_barnacle', v: { c: 2 } }], 'o').ok, 1); assert.deepEqual(t.K.regen.view().grounds.filter(g => g.n === '해안 모래밭').map(g => g.L.find(l => l[0] === 'h_barnacle')[1]), [0, 2], 'each its own'); assert.deepEqual(Q.map(z => RG.lists(z)[2].includes('h_barnacle')), [false, true]); assert.ok(t.own.plan('regen', [{ key: '해안 모래밭|h_barnacle', v: { c: 2 } }]).bad); } finally { t.own.resetAll(['regen'], 'o'); }
});

test('gear: a longer reach is not for a bow or a staff, and what waits for another option says so', () => {
  const t = boot(), I = t.K.item.view().items, by = f => Object.keys(I).find(k => f(I[k])), bow = by(i => i.wt === 'bow'), st = by(i => i.wt === 'staff'), sw = by(i => i.wt === 's1'), ar = by(i => i.k === 'armor' && !i.v.mr), mr = by(i => i.k !== 'wpn' && i.v.mr > 0 && i.f.includes('mrE')), plan = (key, v) => t.own.plan('item', [{ key, v: Object.assign({}, I[key].d, v) }]);
  assert.deepEqual([I[bow].no, I[st].no, I[sw].no], [['reach'], ['reach'], undefined]); assert.equal(plan(bow, { reach: 2 }).bad, 1); assert.equal(plan(st, { reach: 2 }).bad, 1); assert.equal(plan(sw, { reach: 2 }).bad, undefined); assert.equal(t.K.item.norm(bow, Object.assign({}, I[bow].d, { reach: 2 }), 1).reach, undefined, 'kept from before');
  assert.match(plan(ar, { mrE: 9 }).warn.join(), /마법 저항 옵션이 없어서/); assert.doesNotMatch(plan(ar, { mrE: 9, mr: 3 }).warn.join(), /마법 저항 옵션이 없어서/); assert.doesNotMatch(plan(mr, { mrE: 9 }).warn.join(), /마법 저항 옵션이 없어서/);
});

test('back to 391: the kills of the week stand under the names again, once, and going forward reads them as before', () => {
  const D = fs.mkdtempSync(path.join(os.tmpdir(), 'draen-back-')), file = path.join(D, 'draen.db'), run = (...a) => spawnSync(process.execPath, [path.join(__dirname, '../tools/weekback.js'), ...a], { encoding: 'utf8', env: Object.assign({}, process.env, { DATA_DIR: D, DB_FILE: '' }) }), rows = () => { const q = new Db(file), L = q.d.prepare('SELECT k, n FROM weekly ORDER BY k').all().map(r => [r.k, r.n]); q.d.close(); return L; };
  try { let db = new Db(file), w = new Weekly({ db, now: () => NOW }); const line = GD.DROP.w10[2].find(r => r[5] === 'L'); for (let i = 0; i < 40; i++) { w.count('draen', MT.w10, 10, NOW); w.count('draen', MT.w23, 20, NOW); } w.got('draen', line, MT.w10, NOW); w.flush(NOW); const next = NOW + 7 * 864e5, p = w.p('draen', line, MT.w10, next); 
    let r = run('--yes'); assert.equal(r.status, 1); assert.match(r.stdout, /켜져 있어요/); db.d.close(); const was = rows(); r = run(); assert.equal(r.status, 0); assert.deepEqual(rows(), was, 'only looked');
    r = run('--yes', '--backup', path.join(D, 'b.db')); assert.equal(r.status, 0, r.stdout + r.stderr); assert.ok(fs.existsSync(path.join(D, 'b.db'))); const is = new Map(rows()); assert.equal(is.get('k:' + MT.w10.name), 40); assert.equal(is.get('z:' + MT.w23.name), 40); assert.equal(is.get('g:' + line[0]), 1); assert.equal(is.size, was.length); assert.match(run('--yes').stdout, /바꿀 것이 없어요/);
    db = new Db(file); w = new Weekly({ db, now: () => next }); assert.equal(w.p('draen', line, MT.w10, next), p); db.d.close(); assert.equal(run('--nein').status, 1); } finally { fs.rmSync(D, { recursive: true, force: true }); }
});

test('two places of one name go by their monsters, not by their order on the map, and a line kept under the name alone counts for both', () => {
  const Q = WORLD.zones.filter(z => z.n === '해안 모래밭').map(z => ({ ...z })), id = L => { RG.name(L); return L.map(z => RG.idOf(z)); }; assert.deepEqual(id(Q), ['해안 모래밭 (1)', '해안 모래밭 (2)']); assert.deepEqual(id([Q[1], Q[0]]), ['해안 모래밭 (2)', '해안 모래밭 (1)']); assert.deepEqual(id([{ ...Q[0] }, { ...Q[0] }]), ['해안 모래밭', '해안 모래밭']);
  const db = new Db(':memory:'); let t = boot(db); const put = (k, c) => db.d.prepare('INSERT INTO owner_val (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?)').run('regen', k, JSON.stringify({ c }), JSON.stringify({ c: 0 }), 'o', 1); put('해안 모래밭|h_barnacle', 1); put('해안 모래밭 (1)|h_barnacle', 2); put('해안 모래밭|h_lizard', 0);
  const rows = () => db.d.prepare("SELECT key, val FROM owner_val WHERE kind = 'regen' ORDER BY key").all().map(r => r.key + JSON.parse(r.val).c), now = ['해안 모래밭 (1)|h_barnacle2', '해안 모래밭 (2)|h_barnacle1', '해안 모래밭 (2)|h_lizard0'];
  try { t = boot(db); assert.deepEqual(rows(), now); assert.deepEqual([t.own.cur('regen', '해안 모래밭 (1)|h_barnacle').c, t.own.cur('regen', '해안 모래밭 (2)|h_barnacle').c, t.own.cur('regen', '해안 모래밭 (2)|h_lizard').c], [2, 1, 0]); t = boot(db); assert.deepEqual(rows(), now); t.own.set('regen', [{ key: '해안 모래밭 (2)|h_barnacle', v: null }], 'o'); t = boot(db); assert.equal(t.own.cur('regen', '해안 모래밭 (2)|h_barnacle').c, 0, 'what was taken back does not return'); } finally { t.own.resetAll(['regen'], 'o'); }
});
