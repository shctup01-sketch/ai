'use strict';
// What the game dropped (blessed marks, 확인/해제 주문서) must not cost anyone their gear, and must not break a list.
const test = require('node:test');
const assert = require('node:assert');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const E = require('../src/econ');
const { cleanup } = require('../src/legacy');

test('gear that was blessed is the same piece once the mark is gone: the save guard keeps it', () => {
  const prev = { lv: 10, gold: 1000, bag: [{ id: 'sw_wind', en: 2, bl: 1 }, { id: 'hp1', n: 5 }], eq: { wpn: { id: 'sw_app', en: 1, bl: 1 } } };
  const next = JSON.parse(JSON.stringify(prev)); delete next.bag[0].bl; delete next.eq.wpn.bl;
  assert.equal(E.gkey(prev.bag[0]), E.gkey(next.bag[0])); assert.deepEqual(E.items(prev), E.items(next));
  E.guard(prev, next); assert.equal(next.bag.filter(b => b.id === 'sw_wind').length, 1); assert.equal(next.eq.wpn.id, 'sw_app');
  // a higher enchant is still a different piece
  const up = JSON.parse(JSON.stringify(prev)); up.bag[0].en = 7; E.guard(prev, up); assert.ok(!up.bag.some(b => b.id === 'sw_wind' && b.en === 7));
});

test('start-up clearing: old scrolls come back as 루엔 wherever they lay, marks go, unknown things leave the shared lists', () => {
  const db = new Db(':memory:'); let api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' });
  const d = db.d; d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  const mk = (cid, data) => d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, 'acc1', 'draen', ?, ?, 'knight_m', 1, ?, 1, 1)").run(cid, cid, cid, JSON.stringify(data));
  mk('c1', { lv: 5, gold: 1000, bag: [{ id: 'ident', n: 3 }, { id: 'uncurse', n: 1 }, { id: 'sw_wind', en: 2, bl: 1 }, { id: 'hp1', n: 4 }], eq: { wpn: { id: 'sw_app', en: 1, bl: 1, un: 1 } } });
  mk('c2', { lv: 5, gold: 50, bag: [], eq: {} });
  d.prepare("INSERT INTO guilds (srv, n, n_l, cr, own, wh, t0) VALUES ('draen', '달빛', '달빛', 'a', 'c1', ?, 1)").run(JSON.stringify([{ id: 'ident', n: 2, by: 'c2' }, { id: 'hp1', n: 3, by: 'c1' }, { id: 'sw_wind', en: 1, bl: 1, by: 'c1' }, { id: 'no_such_thing', n: 1, by: 'c1' }]));
  d.exec('CREATE TABLE IF NOT EXISTS market (u INTEGER PRIMARY KEY AUTOINCREMENT, srv TEXT NOT NULL, cid TEXT NOT NULL, s TEXT NOT NULL, b TEXT NOT NULL, n INTEGER NOT NULL, n0 INTEGER NOT NULL, p INTEGER NOT NULL, t INTEGER NOT NULL, st INTEGER NOT NULL DEFAULT 0, g INTEGER NOT NULL DEFAULT 0)');   /* as an older database has it */
  const add = d.prepare("INSERT INTO market (srv, cid, s, b, n, n0, p, t) VALUES ('draen', ?, 'x', ?, ?, ?, 100, 1)"); add.run('c2', JSON.stringify({ id: 'uncurse', n: 2 }), 2, 2); add.run('c2', JSON.stringify({ id: 'sw_wind', en: 0, bl: 1 }), 1, 1); add.run('c1', JSON.stringify({ id: 'hp1', n: 5 }), 5, 5);
  d.prepare("INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES ('c2', 'draen', 1, 'c2', 'knight_m', ?)").run(JSON.stringify({ lot: 1, tier: 's', exp: 9e15, t: 1, nm: 's', sell: [{ u: 1, b: { id: 'ident', n: 10 }, n: 10, p: 5 }, { u: 2, b: { id: 'hp1', n: 2 }, n: 2, p: 9 }], buy: [{ id: 'ident', n: 4, p: 10, esc: 40 }], got: [], g: 0, h: [], un: 2 }));
  api.close && 0; const out = cleanup(db), ch = cid => JSON.parse(db.char(cid).data);
  const a = ch('c1'), b = ch('c2');
  assert.equal(a.gold, 1000 + 3 * 28 + 80); assert.deepEqual(a.bag, [{ id: 'sw_wind', en: 2 }, { id: 'hp1', n: 4 }]); assert.equal(require('../src/econ').cGet(a, 'hp1'), 5);   /* the 5 that were on the market are back (potions are a counted stack) */ assert.deepEqual(a.eq.wpn, { id: 'sw_app', en: 1 });
  assert.equal(b.gold, 50 + 2 * 28 + 2 * 80 + 10 * 28 + 40);   // storehouse + market + stall goods + the held 루엔 of a buy order
  assert.deepEqual(JSON.parse(d.prepare('SELECT wh FROM guilds').get().wh), [{ id: 'hp1', n: 3, by: 'c1' }, { id: 'sw_wind', en: 1, by: 'c1' }]);
  assert.equal(d.prepare('SELECT COUNT(*) n FROM market').get().n, 0); assert.deepEqual(b.bag, [{ id: 'sw_wind', en: 0 }]);   /* the market is closed: listings went home */
  const v = JSON.parse(d.prepare('SELECT v FROM stalls').get().v); assert.deepEqual(v.sell.map(x => x.b.id), ['hp1']); assert.deepEqual(v.buy, []); assert.equal(v.un, 2);
  assert.ok(out.refund > 0 && out.removed === 5);
  assert.equal(a._sv.gs, 1); assert.equal(b._sv.gs, 1);   /* each touched character gets a newer save number */
  { const old = { lv: 5, gold: 1000, gs: 0, bag: [{ id: 'ident', n: 3 }], eq: {} }, m = api.merge(ch('c1'), old, db.char('c1'), 'acc1'); assert.equal(m.d.gold, a.gold, 'a phone open since before the restart cannot write its old 루엔 back'); assert.deepEqual(m.d.bag, a.bag); }
  const again = cleanup(db); assert.deepEqual(again, { chars: 0, refund: 0, removed: 0 }); assert.equal(ch('c1').gold, a.gold);
  api.close(); db.close();
});

test('level cap 70: the one-year table to Lv50 and the long road after it, exp past the cap is kept, a character above it comes back at 70', () => {
  const R = require('../shared/rules');
  assert.equal(E.LV_CAP, 70); assert.equal(E.need(13), 20900); assert.equal(E.need(49), 214830100); assert.equal(R.need(30), E.need(30)); assert.equal(R.LV_CAP, 70);
  for (let lv = 49; lv < 70; lv++) assert.ok(E.need(lv + 1) > E.need(lv) * 1.05 && E.need(lv + 1) < E.need(lv) * 1.1, 'each level after 50 asks a little more: ' + lv);
  for (let lv = 1; lv <= 100; lv++) assert.equal(R.need(lv), E.need(lv), 'lv ' + lv);
  const d = { lv: 49, exp: 0, bag: [], eq: {} }; E.gainExp(d, E.need(49) + 5); assert.equal(d.lv, 50); assert.equal(d.exp, 5);
  d.lv = 69; d.exp = 0; E.gainExp(d, E.need(69) + 5); assert.equal(d.lv, 70); assert.equal(d.exp, 5);
  E.gainExp(d, E.need(70) * 3); assert.equal(d.lv, 70); assert.equal(d.exp, 5 + E.need(70) * 3);
  const db = new Db(':memory:'), api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' });
  db.d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  db.d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES ('c9', 'acc1', 'draen', 'c9', 'c9', 'knight_m', 90, ?, 1, 1)").run(JSON.stringify({ lv: 90, exp: 1234, gold: 5, bag: [], eq: {} }));
  cleanup(db); const r = db.char('c9'), D = JSON.parse(r.data); assert.equal(D.lv, 70); assert.equal(D.exp, 0); assert.equal(r.lv, 70); assert.equal(D.gold, 5);
  api.close(); db.close();
});

test('no boss quests: the quest line has none, and a saved character that was at the old boss quest or the repeatable one goes on from the first new quest', () => {
  const { GD } = require('../src/econ'); assert.equal(GD.QD.filter(q => q.den || (E.MT[q.ev] && E.MT[q.ev].boss)).length, 0); assert.equal(GD.QD[3].t, '포자 날리는 골짜기');
  const db = new Db(':memory:'); db.d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  const put = (cid, D) => db.d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, 'acc1', 'draen', ?, ?, 'knight_m', 20, ?, 1, 1)").run(cid, cid, cid, JSON.stringify(Object.assign({ lv: 20, exp: 0, gold: 5, bag: [], eq: {} }, D)));
  put('a', { qi: 3, qa: 1, qn: 7, _sv: { gs: 1, qn: 7 } }); put('b', { qi: 4, qa: 1, qn: 3, qGoal: 35 }); put('c', { qi: 2, qa: 1, qn: 5, _sv: { gs: 1, qn: 5 } }); put('d', { qi: 9, qa: 1, qn: 2, qv: 4 });
  cleanup(db); const get = c => JSON.parse(db.char(c).data);
  assert.deepEqual([get('a').qi, get('a').qa, get('a')._sv.qn], [3, 0, 0]); assert.deepEqual([get('b').qi, get('b').qa, get('b').gold], [3, 0, 5]); assert.deepEqual([get('c').qi, get('c').qa, get('c')._sv.qn], [2, 1, 5], 'an earlier quest goes on as it was');
  assert.deepEqual([get('d').qi, get('d').qa], [9, 1], 'one already on the new line is left alone'); cleanup(db); assert.equal(get('a').qi, 3); assert.equal(get('d').qi, 9);
  db.close();
});
