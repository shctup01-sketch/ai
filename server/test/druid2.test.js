'use strict';
// The druid's rework: gear, books and 루엔 of before carried over once and only once wherever they lie; and the druid's skills on other players, judged by the server.
const test = require('node:test');
const assert = require('node:assert');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Live, SKNET } = require('../src/live');
const { Tickets } = require('../src/tickets');
const { Terrain } = require('../src/terrain');
const { Bucket } = require('../src/ratelimit');
const { Wild } = require('../src/wild');
const E = require('../src/econ');
const D2 = require('../src/druid2');

test('the ten two-handers become staffs of the same standing, the enchant as it was; a second run changes nothing', () => {
  assert.equal(Object.keys(D2.TO).length, 10); for (const k in D2.TO) { assert.ok(!E.IT[k], k + ' is gone from the game'); assert.equal(E.IT[D2.TO[k]].wt, 'staff', k); }
  const d = { ch: 'druid_f', lv: 40, gold: 100, st: { str: 16, dex: 12, con: 16, int: 10, wis: 12, cha: 10 }, bag: Object.keys(D2.TO).map((id, i) => ({ id, en: i })).concat([{ id: 'hp1', n: 3 }]), eq: { wpn: { id: 'gs_obsid', en: 9 }, helm: { id: 'hm_cap', en: 1 } }, vd: { sell: [{ u: 1, b: { id: 'ax_orc', en: 4 }, n: 1, p: 5 }], buy: [{ id: 'gs_giant', n: 1, p: 9, esc: 9 }], got: [{ id: 'mc_fire', en: 2 }] }, ar: { n_wform: 1, n_heal: 1 } };
  const o = D2.conv(d, 'druid_f'); assert.equal(o.w, 13); assert.deepEqual(d.bag.slice(0, 10).map(b => [b.id, b.en]), Object.keys(D2.TO).map((k, i) => [D2.TO[k], i])); assert.deepEqual(d.eq.wpn, { id: 'st_obsid', en: 9 });
  assert.equal(d.vd.sell[0].b.id, 'st_orc'); assert.equal(d.vd.sell[0].b.en, 4); assert.equal(d.vd.buy[0].id, 'st_frost'); assert.equal(d.vd.got[0].id, 'st_flame'); assert.deepEqual(d.st, D2.STATS); assert.deepEqual(d.ar, { n_heal: 1 }); assert.equal(d.gold, 100);
  const s = JSON.stringify(d), o2 = D2.conv(d, 'druid_f'); assert.ok(!o2.any); assert.equal(JSON.stringify(d), s);
});

test('the heals of the mage: what the book cost comes back once, learned or unread; slots are cleared; other skills stay', () => {
  const d = { ch: 'mage_m', lv: 50, gold: 1000, st: { wis: 16 }, skl: { s1: 1, m_heal: 1, m_gheal: 1, m_mheal: 1, m_frost: 1 }, bag: [{ id: 'bk_mage_m_gheal', n: 2 }, { id: 'bk_mage_m_meteor', n: 1 }], qs: ['s1', 'm_gheal', null, 'm_heal'], ar: { m_mheal: 1, s1: 1 }, eq: { wpn: { id: 'st_oak', en: 3 } } };
  const o = D2.conv(d, 'mage_m'); assert.equal(o.g, 600000 * 3 + 1200000); assert.equal(d.gold, 1000 + o.g); assert.deepEqual(d.skl, { s1: 1, m_frost: 1 }); assert.deepEqual(d.bag, [{ id: 'bk_mage_m_meteor', n: 1 }]); assert.deepEqual(d.qs, ['s1', null, null, null]); assert.deepEqual(d.ar, { s1: 1 }); assert.deepEqual(d.st, { wis: 16 }, 'a mage keeps its numbers'); assert.deepEqual(d.mg2, { w: 0, g: o.g, st: 0, bow: 0 });
  const g = d.gold; D2.conv(d, 'mage_m'); assert.equal(d.gold, g); assert.ok(!E.GD.SKD.mage.some(s => /heal/.test(s.id))); assert.ok(!E.IT.bk_mage_m_gheal);
  const b = { ch: 'druid_m', lv: 20, bag: [{ id: 'st_oak', en: 2 }], eq: { wpn: { id: 'bw_orc', en: 5 } } }; assert.ok(D2.conv(b, 'druid_m').bow); assert.deepEqual(b.eq.wpn, { id: 'st_oak', en: 2 }); assert.deepEqual(b.bag, [{ id: 'bw_orc', en: 5 }]);
  const r = { ch: 'archer_f', job: 'r', bag: [], eq: { wpn: { id: 'bw_orc', en: 5 } }, st: { dex: 18 } }; assert.ok(!D2.conv(r, 'archer_f').any, 'a ranger is left alone');
});

test('everything stored, at start-up: bags, worn gear, characters waiting to be deleted, storehouse, stalls, orders; twice over the wire is once', () => {
  const db = new Db(':memory:'), d = db.d; let api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' });
  d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  const mk = (cid, ch, data) => d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, 'acc1', 'draen', ?, ?, ?, 30, ?, 1, 1)").run(cid, cid, cid, ch, JSON.stringify(Object.assign({ lv: 30, gold: 0, ch }, data)));
  mk('dru', 'druid_m', { skl: { n_heal: 1, n_wform: 1 }, bag: [{ id: 'gs_giant', en: 7 }, { id: 'bk_archer_n_bform', n: 1 }], eq: { wpn: { id: 'ax_orc', en: 6 } } }); mk('kni', 'knight_m', { bag: [{ id: 'gs_oath', en: 3 }], eq: { wpn: { id: 'sw_app', en: 0 } } }); mk('mag', 'mage_f', { skl: { m_gheal: 1 }, bag: [], eq: { wpn: { id: 'st_app', en: 0 } } }); mk('gone', 'archer_m', { job: 'd', bag: [{ id: 'mc_troll', en: 1 }], eq: {} });
  mk('none', 'knight_f', { bag: [{ id: 'sw_wind', en: 1 }], eq: {} }); try { d.prepare("UPDATE chars SET del_at = 5 WHERE cid = 'gone'").run(); } catch (e) {}
  d.prepare("INSERT INTO guilds (srv, n, n_l, cr, own, wh, t0) VALUES ('draen', '숲', '숲', 'a', 'dru', ?, 1)").run(JSON.stringify([{ id: 'sp_garg', en: 8, by: 'kni' }, { id: 'hp1', n: 3, by: 'dru' }, { id: 'bk_mage_m_mheal', n: 1, by: 'mag' }]));
  d.prepare("INSERT INTO stalls (cid, srv, lot, nm, ch, v) VALUES ('kni', 'draen', 1, 'kni', 'knight_m', ?)").run(JSON.stringify({ lot: 1, tier: 's', exp: 9e15, t: 1, nm: 's', sell: [{ u: 1, b: { id: 'gs_steel', en: 5 }, n: 1, p: 777 }, { u: 2, b: { id: 'bk_mage_m_gheal', n: 1 }, n: 1, p: 9 }], buy: [{ id: 'sp_lizard', n: 1, p: 50, esc: 50 }, { id: 'bk_mage_m_gheal', n: 1, p: 40, esc: 40 }], got: [{ id: 'ax_wood', en: 2 }], un: 3 }));
  const all = () => JSON.stringify([d.prepare('SELECT cid, data FROM chars ORDER BY cid').all(), d.prepare('SELECT wh FROM guilds').all(), d.prepare('SELECT v FROM stalls').all()]), ch = c => JSON.parse(db.char(c).data);
  api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' });   /* the server starts again, with the new game */
  let a = ch('dru'); assert.deepEqual(a.eq.wpn, { id: 'st_orc', en: 6 }); assert.deepEqual(a.bag, [{ id: 'st_frost', en: 7 }, { id: 'bk_archer_n_bform', n: 1 }], 'the shape books are summoning books now: same book'); assert.deepEqual(a.st, D2.STATS); assert.equal(a._sv.gs, 1); assert.ok(a.skl.n_wform);
  assert.deepEqual(ch('kni').bag, [{ id: 'st_silver', en: 3 }]); assert.deepEqual(ch('gone').bag, [{ id: 'st_crystal', en: 1 }], 'one waiting to be deleted too'); assert.equal(ch('mag').gold, 600000 + 1200000, 'learned, and the book in the storehouse'); assert.equal(ch('kni').gold, 600000 + 40, 'the book on the stall and the 루엔 held for one'); assert.equal(ch('none')._sv, undefined, 'untouched');
  assert.deepEqual(JSON.parse(d.prepare('SELECT wh FROM guilds').get().wh), [{ id: 'st_obsid', en: 8, by: 'kni' }, { id: 'hp1', n: 3, by: 'dru' }]);
  const v = JSON.parse(d.prepare('SELECT v FROM stalls').get().v); assert.deepEqual(v.sell, [{ u: 1, b: { id: 'st_silver', en: 5 }, n: 1, p: 777 }]); assert.deepEqual(v.buy.map(x => x.id), ['st_spirit']); assert.deepEqual(v.got, [{ id: 'st_oak', en: 2 }]);
  const s = all(); assert.deepEqual(D2.run(db), { chars: 0, gear: 0, refund: 0, guilds: 0, stalls: 0 }); api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); assert.equal(all(), s, 'started once more: nothing changes');
  // a phone open since before cannot write the old gear back; a save cannot bring an old weapon in
  { const old = { lv: 30, gold: 5, gs: 0, bag: [{ id: 'gs_giant', en: 7 }], eq: { wpn: { id: 'ax_orc', en: 6 } }, st: { str: 16 } }, m = api.merge(ch('dru'), old, db.char('dru'), 'acc1'); assert.deepEqual(m.d.eq.wpn, { id: 'st_orc', en: 6 }); assert.deepEqual(m.d.bag, a.bag); assert.deepEqual(m.d.st, D2.STATS); }
  // at login, for one that came by another way
  d.prepare("UPDATE chars SET data = ? WHERE cid = 'none'").run(JSON.stringify({ lv: 9, gold: 1, bag: [{ id: 'gs_obsid', en: 4 }], eq: {}, ch: 'knight_f' })); const g1 = JSON.parse(api.payload('acc1').chars.find(c => c.cid === 'none').data); assert.ok(g1.bag.some(b => b.id === 'st_obsid' && b.en === 4)); const g2 = JSON.parse(api.payload('acc1').chars.find(c => c.cid === 'none').data); assert.deepEqual(g2.bag, g1.bag); assert.equal(g2.gold, g1.gold);
  api.close(); db.close();
});

test('the save file is copied before anything is changed, and only when there is something to change', () => {
  const fs = require('fs'), path = require('path'), dir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'dr2-')), f = path.join(dir, 'draen.db'), db = new Db(f), d = db.d; let api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); assert.ok(!fs.existsSync(path.join(dir, 'backup')), 'an empty server needs none');
  d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run(); d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES ('a', 'acc1', 'draen', 'a', 'a', 'druid_m', 9, ?, 1, 1)").run(JSON.stringify({ lv: 9, ch: 'druid_m', bag: [], eq: { wpn: { id: 'ax_wood', en: 3 } } }));
  api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); const L = fs.readdirSync(path.join(dir, 'backup')); assert.equal(L.length, 1); assert.equal(JSON.parse(db.char('a').data).eq.wpn.id, 'st_oak'); const o = new Db(path.join(dir, 'backup', L[0])); assert.equal(JSON.parse(o.char('a').data).eq.wpn.id, 'ax_wood', 'as it was'); o.close();
  api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); assert.equal(fs.readdirSync(path.join(dir, 'backup')).length, 1, 'not again'); api.close(); db.close(); fs.rmSync(dir, { recursive: true, force: true });
});

test('goods on a trade table are still in the bag, so they are carried over with it', () => {
  const src = require('fs').readFileSync(require.resolve('../src/trade.js'), 'utf8'); assert.ok(!/CREATE TABLE/.test(src), 'a trade is kept in memory only'); assert.ok(/d\.bag\.splice/.test(src));
});

// ---- skills on friends
let TER = null; const ter = () => TER || (TER = new Terrain()); const FIELD = [-9504, 5544];
function world() {
  const rows = {}, db = { char: cid => rows[cid] || null, saveChar: () => true }, live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT); live.R = () => 0.5; live.gidOf = cid => rows[cid].gid || 0; let n = 0;
  const add = (ch, lv, o) => { o = o || {}; const R = live.realm('draen'), i = ++n, cid = 'c' + i, d = Object.assign({ lv, bag: [], skl: {}, eq: { wpn: { id: 'st_app', en: 0 } }, st: {}, _sv: {} }, o.d || {}); for (const k of o.skl || []) d.skl[k] = 1; rows[cid] = { cid, ch, lv, data: JSON.stringify(d), gid: o.gid };
    const got = [], p = { id: i, sl: i, sn: new Int32Array(256), mn: new Int32Array(384), seen: new Map(), mseen: new Map(), cid, nm: '이름' + i, ch, realm: R, x: FIELD[0] + (o.dx || 0), z: FIELD[1], ap: { pk: 0 }, av: 0, mv: 0, def: { ac: 10, ev: 0, dr: 0 }, hits: new Bucket(100, 100, 0), hpE: o.hp || 100, hm: 1000, hb: 0, hbT: 0, vwx: 1e9, vwz: 1e9, ws: { readyState: 1, bufferedAmount: 0, send: s => got.push(JSON.parse(String(s))), close() {} }, got }; live.capSet(p, rows[cid]); p.al = 0; R.ps.set(i, p); R.place(p); live.all.add(p); return p; };
  const say = (p, id, o, t) => live.sup.msg(p, Object.assign({ t: 'sp', k: SKNET.indexOf(id) }, o), t); const last = (p, t) => p.got.filter(m => m.t === t).pop();
  return { live, add, say, last, rows };
}
const ALL = E.GD.SKD.archer.filter(s => s.job === 'd').map(s => s.id);

test('a heal on another: the amount is the server\'s, only what was missing, told to both; cooldown and MP by the server\'s own count', () => {
  const W = world(), a = W.add('druid_m', 70, { skl: ALL, d: { eq: { wpn: { id: 'st_obsid', en: 9 } } } }), b = W.add('knight_m', 70, { dx: 500, hp: 400 }), sp = a.spS; assert.equal(sp, 17);
  W.say(a, 'n_heal', { to: b.id, v: 99999 }, 100); const v = Math.round((15 + 140) * (1 + sp * 0.03)); assert.equal(b.hpE, 400 + v); assert.deepEqual(W.last(b, 'fh'), { t: 'fh', k: SKNET.indexOf('n_heal'), v, nm: a.nm }); const f = W.last(a, 'fr'); assert.equal(f.v, v); assert.equal(f.id, b.id); assert.equal(f.h, 400 + v);
  W.say(a, 'n_heal', { to: b.id }, 101); assert.equal(W.last(a, 'fn').c, 'cd'); assert.equal(b.hpE, 400 + v); b.hpE = 990; W.say(a, 'n_heal', { to: b.id }, 103); assert.equal(b.hpE, 1000); assert.equal(W.last(b, 'fh').v, 10); W.say(a, 'n_heal', { to: b.id }, 106); assert.equal(W.last(a, 'fn').c, 'full');
  // the client's own report then rises to the same place without being taken for healing too fast
  b.hpE = 200; b.hb = 0; b.hbT = 110; W.say(a, 'n_heal', { to: b.id }, 110); const h = b.hpE; W.live.vit(b, 0, 200, 1000, 110.05); W.live.vit(b, 0, h, 1000, 110.2); assert.ok(b.hpE >= h - 1, b.hpE + ' of ' + h);
  let n = 0; for (let t = 200; t < 230; t += 0.6) { const c = a.got.length; W.say(a, 'n_ward', { to: b.id }, t); if (a.got[a.got.length - 1].t === 'fr' && a.got.length > c) n++; } assert.ok(n >= 3 && n <= 4, 'the pool holds about three and a half at 200 MP: ' + n);
});

test('who may be helped: near, in sight, standing; a 보라 or 카오틱 only by their own party or guild; a skill not learned, another class: nothing', () => {
  const W = world(), a = W.add('druid_m', 40, { skl: ALL, gid: 3 }), b = W.add('knight_m', 40, { dx: 300 }), t = (() => { let x = 100; return () => (x += 10); })(); const no = (p, id, o) => { p.got.length = 0; W.say(p, id, o, t()); const m = W.last(p, 'fn'); return m && m.c; };
  assert.equal(no(a, 'n_heal', { to: b.id }), undefined); b.x += 2000; assert.equal(no(a, 'n_heal', { to: b.id }), 'far'); b.x -= 2000; assert.equal(no(a, 'n_heal', { to: 999 }), 'gone'); b.dead = true; assert.equal(no(a, 'n_heal', { to: b.id }), 'down'); b.dead = false; b.down = 0;
  b.pk = 2; assert.equal(no(a, 'n_heal', { to: b.id }), 'red'); W.rows[b.cid].gid = 3; assert.equal(no(a, 'n_heal', { to: b.id }), undefined, 'one guild'); W.rows[b.cid].gid = 0; b.pk = 1; assert.equal(no(a, 'n_ward', { to: b.id }), 'red'); b.pk = 0;
  const c = W.add('druid_f', 40, { skl: ['n_heal'] }), m = W.add('mage_m', 40, { skl: ['m_frost'] }); assert.equal(no(c, 'n_ward', { to: b.id }), 'sk'); assert.equal(no(m, 'n_heal', { to: b.id }), 'sk'); a.dead = true; assert.equal(no(a, 'n_heal', { to: b.id }), 'down'); a.dead = false;
  for (const o of [{}, { to: {} }, { to: 'x' }, { pt: 0 }, { pt: 99 }, { to: -1 }]) assert.doesNotThrow(() => W.say(a, 'n_heal', o, t())); assert.doesNotThrow(() => { W.live.sup.msg(a, { k: 'x' }, t()); W.live.sup.msg(a, { k: 1e9 }, t()); });
});

test('blessings reach the one named; 리쥬브네이션 heals five times; 세계수의 가호 halves every blow for 30 seconds, monsters\' and players\', the caster\'s own too', () => {
  const W = world(), a = W.add('druid_m', 60, { skl: ALL }), b = W.add('knight_m', 60, { dx: 300, hp: 100 }), k = id => SKNET.indexOf(id);
  W.say(a, 'n_bark', { to: b.id }, 100); assert.deepEqual(W.last(b, 'fb'), { t: 'fb', k: k('n_bark'), s: 180, nm: a.nm }); W.say(a, 'n_wild', { to: b.id }, 101); assert.equal(W.last(b, 'fb').s, 120);
  W.say(a, 'n_regen', { to: b.id }, 102); let n = 0; for (let t = 102; t < 130; t += 0.1) { const c = b.got.length; W.live.sup.tick(a.realm, t); n += b.got.length - c; } assert.equal(n, 5); const v = Math.round((6 + 36) * (1 + a.spS * 0.03)); assert.equal(b.hpE, 100 + 5 * v);
  W.say(a, 'n_ward', { to: b.id }, 200); assert.equal(W.live.sup.cut(b, 101, 201), 51); assert.equal(W.live.sup.cut(b, 1, 201), 1); assert.equal(W.live.sup.cut(b, 0, 201), 0); assert.equal(W.live.sup.cut(b, 100, 230.1), 100); assert.equal(W.live.sup.cut(a, 100, 201), 100);
  W.say(a, 'n_ward', { to: 0 }, 260); assert.equal(W.live.sup.cut(a, 100, 261), 50); b.wdT = 300; b.dead = true; W.live.sup.tick(a.realm, 262); assert.equal(b.wdT, 0, 'gone with a fall'); b.dead = false;
  const c = W.add('knight_f', 60, { dx: 200 }); W.live.pvp = Object.assign({}, W.live.pvp, { on: 1 }); W.live.inTown = () => false; c.hpE = b.hpE = 900; const blow = t => { const h = b.hpE; c.hits = { take: () => true }; W.live.pvpHit(c, { L: [[b.id, 300]] }, t); return h - b.hpE; }; const x = blow(400); b.wdT = 1000; const y = blow(500); assert.ok(x > 0); assert.equal(y, Math.round(x / 2), x + ' ' + y);
});

test('치유폭풍: everyone of the party and the guild within 18 m, nobody else; 생명의 숲 stays where it was cast; 대지의 숨결 gives 60%', () => {
  const W = world(), a = W.add('druid_m', 70, { skl: ALL, gid: 5 }), g = W.add('mage_m', 50, { dx: 1700, gid: 5 }), far = W.add('mage_m', 50, { dx: 2500, gid: 5 }), s = W.add('knight_m', 50, { dx: 200 }), m = W.add('archer_f', 50, { dx: -900 }); let t = 100; W.live.party.msg(a, { k: 'inv', n: m.nm }, t);
  W.live.byName.set('draen:' + m.nm.toLowerCase(), m); W.live.party.msg(a, { k: 'inv', n: m.nm }, ++t); const q = W.last(m, 'pty'); W.live.party.msg(m, { k: 'yes', i: q.i }, ++t); assert.equal(W.live.party.kin(a, m), 'party');
  for (const p of [g, far, s, m]) p.hpE = 100; W.say(a, 'n_storm', {}, 200); const v = Math.round((15 + 3 + 140) * (1 + a.spS * 0.03)); assert.equal(g.hpE, 100 + v); assert.equal(m.hpE, 100 + v); assert.equal(far.hpE, 100); assert.equal(s.hpE, 100, 'a stranger beside them'); assert.equal(W.last(a, 'fr').n, 2); W.say(a, 'n_storm', {}, 205); assert.equal(W.last(a, 'fn').c, 'cd');
  for (const p of [g, s, m]) p.hpE = 100; m.x = a.x + 300; W.live.realm('draen').place(m); W.say(a, 'n_grove', {}, 300); a.x += 5000; let n = 0; for (let x = 300; x < 312; x += 0.1) { const c = m.got.length; W.live.sup.tick(a.realm, x); n += m.got.length - c; } assert.equal(n, 8); assert.equal(m.hpE, 100 + 8 * Math.round(39 * (1 + a.spS * 0.03))); assert.equal(s.hpE, 100); a.x -= 5000;
  W.say(a, 'n_breath', {}, 400); assert.equal(s.hpE, 100); assert.ok(m.hpE >= 700);
});

test('a healer\'s part in a boss: what really came back to those who struck it counts for the EXP, not for the spoils', () => {
  const got = [], W = new Wild(ter(), { ticket: (cid, k) => got.push([cid, k.top]) }), type = 'boss_goblin', s = W.fixed.find(f => f.type === type), o = { cid: 'o', x: Math.round((s.x + 28) * 100), z: Math.round(s.z * 100), def: {} }; for (let i = 0; i < 5; i++) W.tick(1, [o]); const m = s.mob; assert.ok(m && m.raid, type); const at = (cid, dx) => ({ cid, x: Math.round(m.x * 100) + dx, z: Math.round(m.z * 100), def: {}, hpE: 100, hm: 1000, realm: { wild: W } }), k = at('k', 100), h = at('h', 300), z = at('z', 200);
  W.healed(h, k, 500); assert.ok(!m.hl, 'no fight yet'); W.hurt(k, m, 100, 0, 0); W.healed(h, z, 500); assert.ok(!m.hl || !m.hl.size, 'one who has not struck it'); W.healed(h, k, 1e6); assert.equal(m.hl.get('h').v, m.raid.c * 4, 'no faster than one may strike');
  m.by.set('k', 1000); m.hp = 0; W.kill(m); assert.deepEqual(got.map(q => q[0]).sort(), ['h', 'k']); assert.ok(got.every(q => q[1] === 'k'), 'the spoils go by damage');
});

test('six summons out: each gets the EXP; a seventh name gets nothing', () => {
  const d = { ch: 'druid_m', lv: 65, exp: 0, bag: [], eq: {}, skl: { n_wolf: 1, n_eagle: 1, n_bear: 1, n_lion: 1, n_wform: 1, n_bform: 1 }, pets: Object.fromEntries(['wolf', 'eagle', 'bear', 'lion', 'wman', 'bman', 'x'].map(k => [k, { lv: 10, exp: 0 }])) }; E.gainExp(d, 100, ['wolf', 'eagle', 'bear', 'lion', 'wman', 'bman', 'x']); for (const k of ['wolf', 'eagle', 'bear', 'lion', 'wman', 'bman']) assert.equal(d.pets[k].exp, 100, k); assert.equal(d.pets.x.exp, 0);
  { const e = JSON.parse(JSON.stringify(d)); e.lv = 30; for (const k in e.pets) e.pets[k] = { lv: 10, exp: 0 }; E.gainExp(e, 100, ['wolf', 'eagle', 'bear', 'lion']); assert.equal(e.pets.bear.exp, 100); assert.equal(e.pets.lion.exp, 0, 'three at Lv30'); delete e.skl.n_wolf; E.gainExp(e, 100, ['wolf', 'lion']); assert.equal(e.pets.wolf.exp, 100, 'not without the skill'); assert.equal(e.pets.lion.exp, 100); }
  assert.equal(E.GD.PETCAP[4], 0); assert.equal(E.GD.PETCAP[5], 1); assert.equal(E.GD.PETCAP[70], 6);
});

test('a summon\'s level and EXP only from kills the server counted: a save may lower them, never raise them; a new one starts at Lv1', () => {
  const base = () => Object.assign(E.fresh({ ch: 'druid_m' }, 'druid_m'), { lv: 40, _sv: { gs: 0 }, pets: { wolf: { lv: 12, exp: 500, seen: 1 } } }), go = pets => { const a = base(), b = JSON.parse(JSON.stringify(a)); if (pets === null) delete b.pets; else b.pets = pets; E.guard(a, b, 0); return b.pets; };
  assert.deepEqual(go({ wolf: { lv: 40, exp: 0, seen: 1 } }).wolf, { lv: 12, exp: 500, seen: 1 }); assert.deepEqual(go({ wolf: { lv: 12, exp: 501 } }).wolf, { lv: 12, exp: 500 }); assert.deepEqual(go({ wolf: { lv: 12, exp: 400 } }).wolf, { lv: 12, exp: 400 }, 'what a fall costs');
  assert.deepEqual(go({ lion: { lv: 40, exp: 99, seen: 1 } }), { wolf: { lv: 12, exp: 500, seen: 1 }, lion: { lv: 1, exp: 0, seen: 1 } }); assert.deepEqual(go(null), base().pets, 'left out: kept'); for (const x of [{ wolf: null }, { wolf: { lv: 'x', exp: {} } }, { __proto__: { lv: 9 } }, { dragon: { lv: 40 } }, [], 'x']) { const p = go(x); assert.equal(p.wolf.lv <= 12, true); assert.ok(!p.dragon); }
});

test('the spell put into a knight\'s two-hander comes back as its book when the weapon becomes a staff', () => {
  const d = { ch: 'knight_m', lv: 30, bag: [{ id: 'gs_oath', en: 2, mg: 'm_chain' }], eq: {} }; D2.conv(d, 'knight_m'); assert.deepEqual(d.bag[0], { id: 'st_silver', en: 2 }); assert.equal(E.have(d, 'bk_mage_m_chain'), 1); D2.conv(d, 'knight_m'); assert.equal(E.have(d, 'bk_mage_m_chain'), 1);
});

test('what walks with a druid is told to the others: only the kinds learned, each once, as many as the level lets out; nobody else can show any', () => {
  const { Live } = require('../src/live'), L = Object.create(Live.prototype), row = { ch: 'druid_m', lv: 30, data: JSON.stringify({ lv: 30, job: 'd', skl: { n_wolf: 1, n_eagle: 1, n_bear: 1, n_lion: 1 } }) }; let looks = 0; L.db = { char: () => { looks++; return row; } }; L.pvp = {}; L.alSet = () => { }; L.pxOf = () => { };
  L.stats = { msgs: 0 }; const p = { id: 1, cid: 'a', ap: { lk: 'druid_m' }, av: 0, bucket: { take: () => true }, ch: 'druid_m', bk: null }; L.capSet(p, row); const ap = su => { L.onMsg(p, JSON.stringify({ t: 'ap', lk: 'druid_m', ly: [], lv: 30, su })); return p.ap.su; };
  assert.equal(ap('b2l2w2'), 'b2l2w2'); assert.equal(ap('b2e2l2w2'), 'b2e2l2', 'three at Lv30'); assert.equal(ap('w2w2w2'), 'w2'); assert.equal(ap('g2m2'), undefined, 'not learned'); assert.equal(ap('<b>'), undefined); assert.equal(ap(5), undefined);
  p.lvS = 12; assert.equal(ap('w2'), 'w1', 'no more grown than the owner can have it'); p.lvS = 30; p.jobS = 'r'; row.ch = 'archer_m'; row.data = JSON.stringify({ lv: 30, skl: { n_wolf: 1 } }); assert.equal(ap('w2'), undefined, 'not a druid');
});

test('a learned skill stays learned (guard) - but not the three heals that are gone: an old save with them, from a device left open, brings none back and is paid nothing a second time', () => {
  const db = new Db(':memory:'), d = db.d; let api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); d.prepare("INSERT INTO accounts (id, salt, hash, created) VALUES ('acc1', 'x', 'y', 1)").run();
  const old = { lv: 50, gold: 1000, ch: 'mage_m', job: null, skl: { m_heal: 1, m_gheal: 1, m_mheal: 1, m_meteor: 1 }, bag: [{ id: 'bk_mage_m_gheal', n: 1 }], eq: { wpn: { id: 'st_oak', en: 1 } }, qs: ['m_gheal'], gs: 0 };
  d.prepare("INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES ('m', 'acc1', 'draen', 'm', 'm', 'mage_m', 50, ?, 1, 1)").run(JSON.stringify(old));
  api = new Api({ cfg: { NO_WHERE: 1 }, db, ipOf: () => '1.1.1.1' }); const ch = () => JSON.parse(db.char('m').data), paid = 1000 + 600000 * 2 + 1200000, ok = (x, why) => { for (const k in D2.HEAL) assert.ok(!(x.skl || {})[k], k + ' ' + why); assert.equal(x.skl.m_meteor, 1, why); assert.equal(x.gold, paid, why); assert.ok(!(x.bag || []).some(b => /heal/.test(b.id)), why); };
  ok(ch(), 'at start-up'); const put = x => d.prepare("UPDATE chars SET data = ? WHERE cid = 'm'").run(JSON.stringify(x));
  // the old page writes its save over and over: with the old number, and with the new one (one that has read the new save's number, and nothing else)
  for (const gs of [0, ch()._sv.gs, ch()._sv.gs + 5]) for (let i = 0; i < 3; i++) { const m = api.merge(ch(), Object.assign(JSON.parse(JSON.stringify(old)), { gs, gold: paid }), db.char('m'), 'acc1'); ok(m.d, 'written over, gs ' + gs); put(m.d); D2.run(db); ok(ch(), 'and the server started again'); }
  // the guard alone: heals still lying in the stored copy (one not carried over yet) are not made anew from it
  { const prev = Object.assign(E.fresh({ ch: 'mage_m' }, 'mage_m'), { lv: 50, gold: 5, _sv: { gs: 0 }, skl: { m_gheal: 1, m_meteor: 1 } }), next = JSON.parse(JSON.stringify(prev)); next.skl = {}; E.guard(prev, next, 0); assert.ok(!next.skl.m_gheal); assert.equal(next.skl.m_meteor, 1, 'kept'); assert.equal(D2.conv(next, 'mage_m').g, 0); }
  api.close(); db.close();
});

test('healing in a fight between players: PVP_HEAL alone says what it is worth, on the one healed and by the time of the last blow; at 1 nothing is cut and nothing is sent', () => {
  const PVP = require('../src/pvp'); assert.equal(PVP.settings({}).heal, 1, 'not cut unless it is set'); assert.equal(PVP.settings({ PVP_HEAL: '0.5' }).heal, 0.5); assert.equal(PVP.settings({ PVP_HEAL: 7 }).heal, 1);
  const run = heal => { const W = world(), a = W.add('druid_m', 60, { skl: ALL, gid: 4 }), b = W.add('knight_m', 60, { dx: 300, gid: 4 }), c = W.add('knight_f', 60, { dx: 200 }), z = W.add('mage_m', 60, { dx: 400, gid: 4 }); W.live.pvp = PVP.settings({ PVP_HEAL: heal }); W.live.inTown = () => false; const h = {};
    const give = (id, q, t, o) => { q.hpE = 100; W.say(a, id, o || { to: q.id }, t); return q.hpE - 100; };
    h.calm = give('n_heal', b, 100); c.hits = { take: () => true }; b.hpE = 900; W.live.pvpHit(c, { L: [[b.id, 50]] }, 110); h.pv = W.last(b, 'pv'); h.pvc = W.last(c, 'pv'); h.fight = give('n_heal', b, 111); h.said = W.last(b, 'fh').v; h.other = give('n_heal', z, 114); c.hpE = 100; h.striker = W.live.sup.heal(c, h.calm, a, 117);   /* purple by now: only a friend of theirs may */
    z.hpE = b.hpE = 100; W.say(a, 'n_storm', {}, 117.5); h.sb = b.hpE - 100; h.sz = z.hpE - 100; h.after = give('n_heal', b, 121);
    b.hpE = 100; W.say(a, 'n_regen', { to: b.id }, 130); b.hpE = 900; W.live.pvpHit(c, { L: [[b.id, 50]] }, 131); b.hpE = 100; for (let t = 131; t < 134; t += 0.1) W.live.sup.tick(a.realm, t); h.tick = b.hpE - 100; h.g = b.hpE; return h; };
  const one = run(1), half = run(0.5), near = (x, y, w) => assert.ok(Math.abs(x - y) <= 1, w + ': ' + x + ' ' + y);
  assert.equal(one.pv, undefined); assert.equal(one.fight, one.calm); assert.equal(one.sb, one.sz); assert.equal(one.after, one.calm);
  assert.deepEqual(half.pv, { t: 'pv', k: 0.5, s: 9 }); assert.deepEqual(half.pvc, { t: 'pv', k: 0.5, s: 9 }); assert.equal(half.calm, one.calm); near(half.fight, one.calm / 2, 'the one struck'); assert.equal(half.said, half.fight, 'told as it was'); near(half.striker, one.calm / 2, 'the one who struck'); assert.equal(half.other, one.calm, 'a friend who is not in it');
  near(half.sb, one.sb / 2, 'the storm'); assert.equal(half.sz, one.sz); assert.equal(half.after, one.calm, 'eight seconds on'); near(half.tick, one.tick / 2, 'a running heal begun before the blow');
});

// ---- the page's own part: what was done while the server was answering (svMine in rpg/index.html)
const PAGE = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8'), cut = (a, z) => { const i = PAGE.indexOf(a), j = PAGE.indexOf(z, i); assert.ok(i > 0 && j > i, a); return PAGE.slice(i, j); };
const mine = (S, g, sn) => Function('S', 'IT', 'g', 'sn', cut('function svMine(', '\n// kills are sent') + '; return svMine(g, sn);')(S, E.IT, g, sn), cp = o => JSON.parse(JSON.stringify(o));

test('while the server answers: a summon called for the first time stays, one that fell keeps its loss, a staff changed meanwhile stays in the hand, a book read stays read', () => {
  const S0 = () => ({ lv: 30, exp: 0, gold: 100, bag: [{ id: 'st_oak', en: 3 }, { id: 'st_obsid', en: 9 }, { id: 'bk_archer_n_storm', n: 1 }], eq: { wpn: { id: 'st_app', en: 0 } }, skl: { n_heal: 1, n_wolf: 1 }, pets: { wolf: { lv: 10, exp: 400, seen: 1 } }, bss: {} });
  { const S = S0(), sn = JSON.stringify(S), g = cp(S); g.pets.wolf.exp = 450; S.pets.eagle = { lv: 1, exp: 0, seen: 1 }; const o = mine(S, g, sn); assert.deepEqual(o.pets, { wolf: { lv: 10, exp: 450, seen: 1 }, eagle: { lv: 1, exp: 0, seen: 1 } }); assert.ok(!g.pets.eagle, 'the answer itself is left alone'); }
  { const S = S0(), sn = JSON.stringify(S), g = cp(S); delete g.pets; S.pets.bear = { lv: 1, exp: 0 }; assert.ok(mine(S, g, sn).pets.bear, 'an answer without any'); }
  { const S = S0(), sn = JSON.stringify(S), g = cp(S); g.pets.wolf.exp = 460; S.pets.wolf.exp = 340; assert.equal(mine(S, g, sn).pets.wolf.exp, 400, '60 lost by the fall, 60 gained'); S.pets.wolf.exp = 9999; assert.equal(mine(S, g, sn).pets.wolf.exp, 460, 'never more than the server gave'); g.pets.wolf = { lv: 11, exp: 5 }; S.pets.wolf.exp = 340; assert.deepEqual([mine(S, g, sn).pets.wolf.lv, mine(S, g, sn).pets.wolf.exp], [11, 0]); }
  { const S = S0(), sn = JSON.stringify(S), g = cp(S); g.bag.push({ id: 'st_frost', en: 0 }); g.gold = 150; const w = S.eq.wpn; S.eq.wpn = S.bag[1]; S.bag[1] = w; S.bag = S.bag.filter(b => b.id !== 'bk_archer_n_storm'); S.skl.n_storm = 1; const o = mine(S, g, sn);
    assert.deepEqual(o.eq.wpn, { id: 'st_obsid', en: 9 }); assert.deepEqual(o.bag.map(b => b.id).sort(), ['st_app', 'st_frost', 'st_oak']); assert.equal(o.skl.n_storm, 1); assert.equal(o.gold, 150); }
  // what the change-over did (refund, staffs, the druid's new numbers) goes up with the save and comes back the same: nothing of it is undone or done twice
  { const S = { lv: 40, gold: 1000, ch: 'mage_m', bag: [{ id: 'gs_obsid', en: 7 }, { id: 'bk_mage_m_gheal', n: 1 }], eq: { wpn: { id: 'st_oak', en: 2 } }, skl: { m_mheal: 1, m_frost: 1 } }; D2.conv(S, 'mage_m'); assert.ok(S.mg2); const sn = JSON.stringify(S), g = cp(S); delete S.mg2; S.gold -= 200; const o = mine(S, g, sn);
    assert.equal(o.gold, 1000 + 600000 + 1200000 - 200); assert.deepEqual(o.bag, [{ id: 'st_obsid', en: 7 }]); assert.deepEqual(o.skl, { m_frost: 1 }); assert.ok(!cut('const SVK = [', '];').includes("'mg2'") && !cut('const SVK = [', '];').includes("'st'"), 'neither is taken from an answer'); }
});

test('while the server answers, 4,000 times by chance: every piece the server knows is there once, less what was sold or read here meanwhile; summons never above the answer', () => {
  let r = 7; const R = n => (r = (r * 1103515245 + 12345) % 2147483648) % n, ST = Object.keys(E.IT).filter(k => E.IT[k].wt === 'staff'), P = ['wolf', 'eagle', 'bear', 'lion', 'wman', 'bman'], all = d => d.bag.concat(Object.values(d.eq)).map(b => b.id + '+' + (b.en || 0)).sort();
  for (let i = 0; i < 4000; i++) { const S = { gold: R(1000), bag: Array.from({ length: R(6) }, () => ({ id: ST[R(ST.length)], en: R(3) })), eq: { wpn: { id: ST[R(ST.length)], en: R(3) } }, skl: {}, pets: Object.fromEntries(P.slice(0, R(4)).map(k => [k, { lv: 5, exp: R(500) }])) }, sn = JSON.stringify(S), g = cp(S), want = () => all(g), gone = [];
    for (let n = R(3); n--;) g.bag.push({ id: ST[R(ST.length)], en: R(3) }); for (const k in g.pets) if (R(2)) g.pets[k].exp += R(50);
    for (let n = R(4); n-- && S.bag.length;) { const j = R(S.bag.length); if (R(3)) { const w = S.eq.wpn; S.eq.wpn = S.bag[j]; S.bag[j] = w; } else gone.push(S.bag.splice(j, 1)[0]); } if (R(2)) { const k = P[R(6)]; if (!S.pets[k]) S.pets[k] = { lv: 1, exp: 0 }; else S.pets[k].exp = Math.floor(S.pets[k].exp * 0.9); }
    const w = want(); for (const b of gone) w.splice(w.indexOf(b.id + '+' + b.en), 1); const o = mine(S, g, sn); assert.deepEqual(all(o), w); assert.deepEqual(o.eq.wpn, S.eq.wpn); for (const k in S.pets) { assert.ok(o.pets[k], k); assert.ok(!g.pets[k] || o.pets[k].exp <= g.pets[k].exp); } }
});

test('루트 스파이크 is seen by the others as roots, not chains; a summon\'s bite shows its bleeding; a monster\'s debuff never lands on a summon', () => {
  const { LK } = require('../src/wild'); let t = 1e12; const got = [], W = new Wild(ter(), { now: () => t, R: () => 0.01, salt: 's' }), a = { cid: 'a', id: 1, x: FIELD[0], z: FIELD[1], fillT: 0, def: {}, hpE: 500, hm: 500 }; W.tick(0.1, [a]);
  const m = W.near(a).find(q => !q.T.boss && !q.T.dragon), bits = () => W.row(m)[8] >> 4, run = (s, f) => { for (let i = 0; i < Math.round(s * 10); i++) { t += 100; m.hp = 1e6; for (const o of W.tick(0.1, [a])) if (f) f(o); } }; m.hp = m.max = 1e6;
  W.hurt(a, m, 5, 0, 0, null, 2, 0, null, LK.vine, 0); assert.equal(bits(), LK.root | LK.vine); run(1.5); assert.equal(bits(), LK.root | LK.vine); run(0.8); assert.equal(bits(), 0);
  const pet = { pet: true, i: 0, own: a, x: Math.round(m.x * 100) + 60, z: Math.round(m.z * 100), dead: false, def: {} }; a.pets = [pet]; a.x = pet.x + 300; a.z = pet.z; W.hurt(a, m, 5, 0, 0, pet, 0, 0, null, LK.bleed, 3); assert.equal(bits(), LK.bleed);
  // whatever it can do, with every roll in its favour, on a summon it only bites
  const k = Object.keys(E.GD.MDB || {}).find(x => E.GD.MT[x]); assert.ok(k); m.type = k; m.T = Object.assign({}, E.GD.MT[k]); m.st = 'chase'; m.tgt = pet; m.pcT = 0; let n = 0; run(20, o => { if (o[1] !== m) return; m.pcT = 0; if (o[0] === pet) { n++; assert.ok(!/^db:/.test(o[3]), o[3]); } }); assert.ok(n > 2, 'it did bite: ' + n);
});
