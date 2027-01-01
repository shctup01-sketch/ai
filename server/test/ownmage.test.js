'use strict';
// The mage's first two spells and the MP found by itself: one set of numbers for the game, its words, the codex, the server and the control room
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), { Db } = require('../src/db'), { ownAll } = require('../src/ownall'), { OwnMage, MAGE, N0, F } = require('../src/ownmage'), E = require('../src/econ'), GD = require('../shared/gamedata.json');
const boot = db => { const A = [], own = ownAll({ db, audit: (...a) => A.push(a) }); return { own, A, set: v => own.set('mage', [{ key: '#', v }], 'boss') }; }, clear = () => new OwnMage().apply(new Map()), mp = id => E.GD.SKD.mage.find(s => s.id === id).mp;
const give = (Q, own) => Q(`ownSet(${JSON.stringify({ r: 'c', shop: {}, drop: {}, mage: own.pub().mage })}); 0`);
/* what a spell comes to on the page with every die at its lowest (0) or its highest */
const roll = (Q, id, r) => Q(`(() => { const R = Math.random; Math.random = () => ${r}; ST.crit = 0; ST.fire = 0; try { const v = ${id === 's1' ? "mRoll(2, 6, MGN.fb + S.lv / MGN.fd, 'fire', 1)" : "mRoll(3, 6, MGN.wb + S.lv / MGN.wd, 'water', 1)"}; return v.v; } finally { Math.random = R; } })()`);
const line = (s, q) => { const i = s.indexOf(q); assert.ok(i > 0, q); return s.slice(i, s.indexOf('\n', i)); }, HTML = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8');

test('the first values are the same on the page, on the server and in the shared table, and both spells are cast by them', () => { clear(); const { ev } = page({ search: '?play=mage_m' });
  assert.deepEqual(JSON.parse(ev('JSON.stringify(MGN0)')), N0); assert.deepEqual(JSON.parse(ev('JSON.stringify(MGN)')), N0);
  for (const [id, m] of [['s1', N0.fm], ['m_frost', N0.wm]]) { assert.equal(ev(`SKI.${id}.mp`), m); assert.equal(ev(`SK.${id}.mp`), m); assert.equal(GD.SKD.mage.find(s => s.id === id).mp, m); }
  assert.ok(HTML.includes("{ const r = mRoll(3, 6, MGN.wb + S.lv / MGN.wd, 'water'); skHit(T, r, { slow: 3")); assert.ok(HTML.includes("skHit(T, mRoll(2, 6, MGN.fb + S.lv / MGN.fd, 'fire'), { magic: 1, el: 'fire', sk: 's1'"));
  ev('S.lv = 20; 0'); assert.deepEqual([roll(ev, 's1', 0), roll(ev, 's1', 0.999)], [8, 18]); assert.deepEqual([roll(ev, 'm_frost', 0), roll(ev, 'm_frost', 0.999)], [8, 23]); });

test('what the text of a spell and of its book say is what the spell does, at the first values and at set ones', () => { const { ev } = page({ search: '?play=mage_m' }), { own, set } = boot(new Db(':memory:'));
  const same = () => { for (const lv of [1, 10, 20, 47]) { ev(`S.lv = ${lv}; 0`); for (const id of ['s1', 'm_frost']) assert.ok(ev(`skTx(SKI.${id}.d, S.lv)`).includes(`${roll(ev, id, 0)}~${roll(ev, id, 0.999)}`), `${id} ${lv}: ${ev(`skTx(SKI.${id}.d, S.lv)`)}`); assert.ok(ev('skTx(IT.bk_mage_m_frost.d, S.lv)').includes(`${roll(ev, 'm_frost', 0)}~${roll(ev, 'm_frost', 0.999)}`)); } };
  same(); const was = ev('JSON.stringify([SKI.s1.d, SKI.m_frost.d, IT.bk_mage_m_frost.d])');
  for (const v of [{ ...N0, fb: 0, fd: 1, fm: 4, wb: 9, wd: 3, wm: 12 }, { ...N0, fb: 50, wd: 50, wb: 0 }]) { assert.equal(set(v).ok, 1); give(ev, own); same(); assert.deepEqual([ev('SKI.s1.mp'), ev('SK.s1.mp'), ev('skMp(SKI.s1)'), ev('SKI.m_frost.mp'), ev('SK.m_frost.mp')], [v.fm, v.fm, v.fm, v.wm, v.wm]); assert.equal(mp('m_frost'), v.wm); assert.equal(mp('s1'), v.fm); }
  assert.equal(set(null).ok, 1); give(ev, own); same(); assert.equal(ev('JSON.stringify([SKI.s1.d, SKI.m_frost.d, IT.bk_mage_m_frost.d])'), was); assert.equal(ev('SK.m_frost.mp'), N0.wm); assert.equal(mp('m_frost'), N0.wm); });

test("another class: its own first spell keeps its MP, and the codex shows the mage's as set", () => { const { ev } = page({ search: '?play=knight_m' }), { own, set } = boot(new Db(':memory:')), q = () => JSON.parse(ev('JSON.stringify([SKI.s1.mp, SK.s1.mp, CC.sk.s1.mp, SKI.s1.d, mpUp()])')), was = q();
  set({ ...N0, fm: 9, r1: 20, r2: 20 }); give(ev, own); assert.deepEqual(q(), was); assert.equal(ev("SKD.mage.find(s => s.id === 's1').mp"), 9); clear(); });

test('the MP found by itself goes by the set numbers, and from 30 never under the one of 20 to 29', () => { const { ev } = page({ search: '?play=mage_m' }), { own, set } = boot(new Db(':memory:')), at = lv => Math.round(ev(`S.lv = ${lv}; S.bf.m = 0; mpBase() + mpUp()`) * 100) / 100;
  assert.deepEqual([1, 10, 15, 20, 29, 30, 31, 32, 45, 65, 70].map(at), [8, 8, 9, 10, 10, 10, 10, 11, 37, 45, 47]); assert.equal(ev('S.lv = 20; S.bf.m = 9; mpBase() + mpUp()'), 15, 'the 마나 물약 adds the 5 it always did');
  set({ ...N0, r1: 4, r2: 16.5 }); give(ev, own); assert.deepEqual([1, 10, 16, 20, 29, 30, 34, 35, 70].map(at), [4, 4, 11.5, 16.5, 16.5, 16.5, 16.5, 17, 47]); clear(); });

test('kept over a restart, taken back, told in plain words; wrong numbers refused, large ones asked about', () => { const db = new Db(':memory:'); let t = boot(db); assert.equal(t.own.pub().mage, undefined, 'nothing set: nothing goes to the players');
  const v = { ...N0, fd: 4, r2: 11.5 }; assert.equal(t.set(v).ok, 1); assert.match(t.A.at(-1)[5], /^마법사 마법과 MP: 파이어볼 \+2, 4레벨마다 \+1, MP 2 \(20레벨 9~19\).*20~29레벨 11\.5/); assert.equal(t.own.list().rows.length, 1); clear(); assert.equal(MAGE.fd, 5); t = boot(db); assert.equal(MAGE.fd, 4); assert.deepEqual(t.own.pub().mage, v); assert.equal(t.own.K.mage.view().n.fd, 4);
  for (const x of [{ fb: 2 }, { ...N0, fd: 0 }, { ...N0, wd: 2.5 }, { ...N0, wm: -1 }, { ...N0, r1: 8.25 }, { ...N0, r2: 51 }, { ...N0, fm: '2' }, { ...N0, fm: NaN }]) assert.equal(t.set(x).err, 'bad_input', JSON.stringify(x));
  const w = x => t.own.K.mage.check(null, [{ v: { ...N0, ...x } }]).warn.length; assert.equal(w({}), 0); assert.equal(w({ fd: 1 }), 1); assert.equal(w({ wb: 30 }), 1); assert.equal(w({ r1: 11 }), 1); assert.equal(w({ r2: 40 }), 1);
  const K = t.own.K.mage, S0 = new Set([K.val('#', N0)]); for (const f in F) S0.add(K.val('#', { ...N0, [f]: N0[f] + F[f][3] })); assert.equal(S0.size, 9, 'each number is named in what is written down');
  assert.equal(t.set(null).ok, 1); assert.equal(t.own.list().rows.length, 0); assert.deepEqual({ ...MAGE }, N0); });

test('an open page of spells shows the new numbers; an MP of nothing is nothing in the codex too', () => { const { ev } = page({ search: '?play=mage_m' });
  const src = line(HTML, '  if (/^(skills|codex)$/.test(dlgKind)').split('/*')[0].trim().slice(0, -1), go = (kind, on, at) => { const o = []; Function('dlgKind', '$', 'document', 'openDlg', src)(kind, () => ({ classList: { contains: () => on } }), { activeElement: { nodeName: at } }, k => o.push(k)); return o; };
  assert.deepEqual([go('skills', true, 'BODY'), go('codex', true, 'BUTTON'), go('codex', true, 'INPUT'), go('skills', false, 'BODY'), go('bag', true, 'BODY')], [['skills'], ['codex'], [], [], []]); ev('ownMage({ fm: 0 }); 0');
  assert.equal(ev('SKI.s1.mp'), 0); assert.ok(fs.readFileSync(path.join(__dirname, '../../rpg/codex.js'), 'utf8').includes("(s.mp != null ? s.mp : s.mp0)")); ev('ownMage(); 0'); assert.equal(ev('SKI.s1.mp'), N0.fm); });

test('the server takes the MP of the bolt as it is set when it is cast', () => { const src = fs.readFileSync(path.join(__dirname, '../src/live.js'), 'utf8'); assert.ok(src.includes("Object.defineProperty(C, 'mp', { get: () => k.mp || 0 })")); });
test('the control room has a field for each number', () => { const A = f => fs.readFileSync(path.join(__dirname, '../admin/' + f), 'utf8'); for (const id of ['omg', 'omgn', 'omggo', 'omg0']) assert.ok(A('index.html').includes(`id="${id}"`), id); assert.ok(A('own.js').includes("mage: ['omg',")); assert.ok(A('app.js').includes("'own.mage':")); assert.deepEqual(Object.keys(F), Object.keys(N0)); });
