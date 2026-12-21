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
  const add = d.prepare("INSERT INTO market (srv, cid, s, b, n, n0, p, t) VALUES ('draen', ?, 'x', ?, ?, ?, 100, 1)"); add.run('c2', JSON.stringify({ id: 'uncurse', n: 2 }), 2, 2); add.run('c2', JSON.stringify({ id: 'sw_wind', en: 0, bl: 1 }), 1, 1); add.run('c1', JSON.stringify({ id: 'hp1', n: 5 }), 5, 5);
  d.prepare("INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES ('c2', 'draen', 1, 'c2', 'knight_m', ?)").run(JSON.stringify({ lot: 1, tier: 's', exp: 9e15, t: 1, nm: 's', sell: [{ u: 1, b: { id: 'ident', n: 10 }, n: 10, p: 5 }, { u: 2, b: { id: 'hp1', n: 2 }, n: 2, p: 9 }], buy: [{ id: 'ident', n: 4, p: 10, esc: 40 }], got: [], g: 0, h: [], un: 2 }));
  api.close && 0; const out = cleanup(db), ch = cid => JSON.parse(db.char(cid).data);
  const a = ch('c1'), b = ch('c2');
  assert.equal(a.gold, 1000 + 3 * 28 + 80); assert.deepEqual(a.bag, [{ id: 'sw_wind', en: 2 }, { id: 'hp1', n: 4 }]); assert.deepEqual(a.eq.wpn, { id: 'sw_app', en: 1 });
  assert.equal(b.gold, 50 + 2 * 28 + 2 * 80 + 10 * 28 + 40);   // storehouse + market + stall goods + the held 루엔 of a buy order
  assert.deepEqual(JSON.parse(d.prepare('SELECT wh FROM guilds').get().wh), [{ id: 'hp1', n: 3, by: 'c1' }, { id: 'sw_wind', en: 1, by: 'c1' }]);
  assert.deepEqual(d.prepare('SELECT b FROM market ORDER BY u').all().map(r => JSON.parse(r.b)), [{ id: 'sw_wind', en: 0 }, { id: 'hp1', n: 5 }]);
  const v = JSON.parse(d.prepare('SELECT v FROM stalls').get().v); assert.deepEqual(v.sell.map(x => x.b.id), ['hp1']); assert.deepEqual(v.buy, []); assert.equal(v.un, 2);
  assert.ok(out.refund > 0 && out.removed === 5);
  const again = cleanup(db); assert.deepEqual(again, { chars: 0, refund: 0, removed: 0 }); assert.equal(ch('c1').gold, a.gold);
  api.close(); db.close();
});
