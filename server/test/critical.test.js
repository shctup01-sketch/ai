'use strict';
// The chance of a critical blow comes from the enchantment of the weapon in hand and from nothing else, and nothing in the game tells it
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), GD = require('../shared/gamedata.json'), HTML = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8');
const line = a => { const i = HTML.indexOf(a); assert.ok(i > 0, a); return HTML.slice(i, HTML.indexOf('\n', i)); };

const { page } = require('./page'), { Db } = require('../src/db'), { ownAll } = require('../src/ownall'), { OwnCrit, critEn, N0 } = require('../src/owncrit'), { ev } = page(), P = (wt, en) => ev(`critEn('${wt}', ${en})`), EN = Array.from({ length: 21 }, (_, i) => i);
const boot = db => { const A = [], own = ownAll({ db, audit: (...a) => A.push(a) }); return { own, A, set: v => own.set('crit', [{ key: '#', v }], 'boss') }; }, clear = () => new OwnCrit().apply(new Map()), toPage = own => ev(`ownSet(${JSON.stringify({ r: 'c', shop: {}, drop: {}, crit: own.pub().crit })}); 0`);

test('by the enchantment, step on step: +7 1, +8 2, +9 3, +10 5, then 2 more for each; a bow as a sword, a staff half of it, its halves kept; the page and the server count the same', () => { clear();
  for (const f of [critEn, P]) { for (const w of ['s1', 'bow']) assert.deepEqual([0, 6, 7, 8, 9, 10, 11, 12, 15].map(n => f(w, n)), [0, 0, 1, 2, 3, 5, 7, 9, 15], w); assert.deepEqual([6, 7, 8, 9, 10, 11].map(n => f('staff', n)), [0, 0.5, 1, 1.5, 2.5, 3.5]); } });

test('a half of one per cent is not lost on the way to the roll: what a hero with a staff +7 has, and what it gives', () => { const Q = page({ search: '?play=mage_m' }).ev, st = Object.keys(GD.IT).find(i => GD.IT[i].wt === 'staff' && GD.IT[i].lv <= 1);
  const C = en => Q(`S.lv = 30; S.eq.wpn = { id: '${st}', en: ${en} }; ST = stats(); ST.crit`); assert.equal(C(6), 0); assert.equal(C(7), 0.5); assert.equal(C(10), 2.5);
  const hit = r => Q(`S.eq.wpn.en = 7; ST = stats(); (() => { const R = Math.random; Math.random = () => ${r}; try { return mRoll(4, 6, 0).crit; } finally { Math.random = R; } })()`); assert.equal(hit(0.0049), true); assert.equal(hit(0.0051), false); });

test('the owner sets the four numbers: the page counts as the server at every step; kept over a restart, taken back; wrong ones refused', () => { const db = new Db(':memory:'); let t = boot(db); assert.equal(t.own.pub().crit, undefined, 'nothing set: nothing goes to the players'); toPage(t.own); assert.equal(P('s1', 7), 1);
  for (const v of [{ a: 0.5, b: 3, c: 1.5, m: 33 }, { a: 2, b: 0, c: 0.1, m: 100 }, { a: 0, b: 0, c: 0, m: 0 }, { a: 10, b: 20, c: 20, m: 50 }]) { assert.equal(t.set(v).ok, 1); toPage(t.own); for (const w of ['s1', 'bow', 'staff']) for (const n of EN) { assert.equal(P(w, n), critEn(w, n), `${w} ${n} ${JSON.stringify(v)}`); assert.ok(critEn(w, n) <= 100); } }
  t.set({ a: 0.3, b: 2, c: 2, m: 50 }); assert.equal(critEn('s1', 9), 0.9); assert.equal(critEn('staff', 7), 0.15); assert.match(t.A.at(-1)[5], /^강화로 얻는 치명타: 칼과 활 7강 0\.3%/); assert.equal(t.own.list().rows.length, 1); clear(); assert.equal(critEn('s1', 9), 3); t = boot(db); assert.equal(critEn('s1', 9), 0.9); toPage(t.own); assert.equal(P('s1', 9), 0.9);
  for (const v of [{ a: 1, b: 2, c: 2 }, { a: -1, b: 2, c: 2, m: 50 }, { a: 11, b: 2, c: 2, m: 50 }, { a: 0.55, b: 2, c: 2, m: 50 }, { a: '1', b: 2, c: 2, m: 50 }, { a: 1, b: 2, c: 2, m: 50.5 }, { a: 1, b: 2, c: 2, m: 101 }]) assert.equal(t.set(v).err, 'bad_input', JSON.stringify(v));
  assert.equal(t.own.set('crit', [{ key: '#', v: null }], 'boss').ok, 1); assert.deepEqual(t.own.cur('crit', '#'), N0); assert.equal(t.own.pub().crit, undefined); toPage(t.own); assert.equal(P('s1', 9), 3); assert.equal(t.own.list().rows.length, 0); });

test('no other source: not by birth, by an option, by a set or by a spell', () => {
  assert.match(HTML, /crit: wi \? critEn\(wi\.wt, wen\) : 0,/); assert.equal((HTML.match(/Math\.random\(\) \* 100 < ST\.crit;/g) || []).length, 2); assert.ok(!/ST\.crit \|\||crit: 5 \+/.test(HTML));
  for (const id in GD.GR) assert.ok(!('crit' in GD.GR[id].o), id); for (const s in GD.SETS) assert.ok(!('crit' in GD.SETS[s].o), s); for (const id in GD.IT) assert.ok(!(GD.IT[id].op && 'crit' in GD.IT[id].op), id); });

test('it is not told: in no text of a thing or a spell, not in the window of the hero, nor among the numbers of a thing', () => {
  for (const id in GD.GR) assert.ok(!/치명/.test(JSON.stringify(GD.GR[id])), id); assert.ok(!/치명 ?\+|row\('치명|받는 치명타/.test(HTML)); assert.ok(!/치명/.test(line("{ id: 's3', job: 'r'"))); assert.ok(!/치명/.test(fs.readFileSync(path.join(__dirname, '../src/ownitem.js'), 'utf8'))); });

test("the owner's numbers saved before, with such an option among them, are read without it", () => { const { OwnItem, B } = require('../src/ownitem'), O = new OwnItem(), d = Object.assign({ crit: 3 }, B.sw_frost), v = Object.assign({}, d, { dmg: 2, crit: 9 }); O.up('sw_frost', v, d); assert.ok(!('crit' in d)); const n = O.norm('sw_frost', v, 1); assert.equal(n.dmg, 2); assert.ok(!('crit' in n));
  const db = new (require('../src/db').Db)(':memory:'), { ownAll } = require('../src/ownall'); const o = ownAll({ db, audit() {} }); const r = o.set('item', [{ key: 'sw_frost', v: Object.assign({}, B.sw_frost, { dmg: 2 }) }], 'a', o.rev); assert.ok(!r.err, JSON.stringify(r));
  const put = (v, d) => db.d.prepare("UPDATE owner_val SET val = ?, def = ? WHERE kind = 'item'").run(JSON.stringify(v), JSON.stringify(d)); put(Object.assign({}, B.sw_frost, { crit: 9 }), Object.assign({}, B.sw_frost, { crit: 3 })); assert.equal(ownAll({ db, audit() {} }).list().rows.length, 0, 'where it was the only thing changed nothing is left');
  put(v, d); assert.equal(ownAll({ db, audit() {} }).list().rows.length, 1); db.close(); });
