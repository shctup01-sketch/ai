'use strict';
// 물약: what the server lets the HP rise by, for those who drink as fast as the game allows under steady blows
const test = require('node:test'), assert = require('node:assert');
const { Live } = require('../src/live'), { Quaff } = require('../src/quaff'), E = require('../src/econ'), { Tickets } = require('../src/tickets'), { ground, FIELD } = require('./ground');
const rnd = sd => () => (sd = (sd * 16807) % 2147483647) / 2147483647;
const HP = { knight: l => 16 + 12 * (l - 1), ranger: l => Math.floor(15 + 7.5 * (l - 1)), mage: l => Math.floor(12 + 4.5 * (l - 1)), druid: l => Math.floor(15 + 8.5 * (l - 1)) };
// one who is struck down to 5 % of the HP every 0.4 s and drinks whenever a potion is ready. told: how often the server put the HP lower than the page has it
function drinker(o) { const R = rnd(o.sd || 3), row = { cid: 'c1', acc: 'a', nm: 'n', lv: o.lv, ch: 'knight_m', data: '' }, d = { lv: o.lv, ch: 'knight_m', bag: [{ id: 'hp3', n: o.n }], pot: 0, skl: {}, _sv: { gs: 0 } }, keep = () => { row.data = JSON.stringify(d); }; keep();
  const live = new Live({ cfg: {}, db: { auth: () => 'a', char: c => c === 'c1' ? row : null, saveChar: () => true }, tickets: new Tickets(), terrain: ground() }); clearInterval(live.tickT); clearInterval(live.cntT);
  const hm = HP[o.cls](o.lv); let t = 1000, hp = hm, bs = 0, told = 0, drunk = 0, healed = 0, cd = 0, hit = 0, sv = 0; live.qf.now = () => t; const p = { cid: 'c1', id: 1, lvS: o.lv, x: FIELD[0] * 100, z: FIELD[1] * 100, realm: { wild: null }, hits: {} }; live.send = (q, m) => { if (m.t === 'hp') told++; };
  live.vit(p, 0, hp, hm, t, 0); const Q = []; let last = 0; const later = f => { last = Math.max(last, t + (o.lat || 0.05) + R() * 0.05); Q.push([last, f]); };
  while (t < 1000 + (o.s || 60)) { t += 0.05; while (Q.length && Q[0][0] <= t) Q.shift()[1]();
    if (t >= hit) { hit = t + 0.4; const v = Math.floor(hp - hm * 0.05); if (v > 0) { hp -= v; bs += v; live.struck(p, v, t); p.hpE -= v; } }
    if (t >= cd && hp < hm && E.have(d, 'hp3') > 0) { cd = t + 1.5; const h = 180 + Math.floor(R() * 51), g = Math.min(h, hm - hp); hp += g; healed += g; drunk++; E.take(d, 'hp3', 1); if (o.say !== 0) later(() => { const u = live.qf.drink('c1', 3, t); if (u > 0) p.hb = Math.min(p.hm * 1.5, p.hb + u); }); }
    if (t >= sv) { sv = t + 4; const was = JSON.parse(row.data), now = JSON.parse(JSON.stringify(d)); const f = () => { live.qf.gone('c1', Quaff.count(was), Quaff.count(now)); row.data = JSON.stringify(now); live.qf.saved('c1', now); }; Q.push([t + R() * 0.6, f]); Q.sort((a, b) => a[0] - b[0]); }
    { const h = hp, b = bs; later(() => live.vit(p, 0, h, hm, t, b)); } }
  return { told, drunk, healed, p, live }; }

test('whoever drinks the best potion as often as it can be drunk, hit all the while, is never put lower: every class, Lv1 to 70, near and far', () => {
  for (const cls in HP) for (const lv of [1, 10, 15, 20, 25, 35, 50, 70]) for (const lat of [0.03, 0.4]) { const r = drinker({ cls, lv, lat, n: 400, sd: lv + 3 }); assert.equal(r.told, 0, `${cls} ${lv} ${lat}`); assert.ok(r.drunk > 30, String(r.drunk)); }
});
test('the word of a potion is what does it, and only as far as there were potions', () => { let n = 0; for (const cls in HP) n += drinker({ cls, lv: 25, n: 400, say: 0 }).told; assert.ok(n > 0, 'without it, some are');
  const d = { bag: [{ id: 'hp3', n: 2 }], pot: 3, bp: {} }; let t = 100; const q = new Quaff({ char: () => d, now: () => t }); assert.equal(q.drink('a', 3, t), 230); t += 2; assert.equal(q.drink('a', 3, t), 230); t += 2; assert.equal(q.drink('a', 3, t), 0, 'none left'); assert.equal(q.drink('a', 1, t), 60); t += 2; assert.equal(q.drink('a', 2, t), 0);
  for (const k of [0, 4, -1, NaN, 'x', null, undefined, {}, 1e9]) assert.equal(q.drink('a', k, t += 2), 0, String(k)); assert.equal(new Quaff().drink('a', 3, t), 0, 'nobody');
  const many = new Quaff({ char: () => ({ bag: [{ id: 'hp3', n: 500 }] }), now: () => t }); let got = 0; for (let i = 0; i < 100; i++) { t += 0.1; if (many.drink('b', 3, t)) got++; } assert.ok(got <= 3 + Math.ceil(10 / 1.425), 'no quicker than one can drink: ' + got); });
test('a save and the word may come in either order: each potion counts once', () => {
  let t = 100, d = { bag: [{ id: 'hp3', n: 5 }] }; const q = new Quaff({ char: () => d, now: () => t }), save = n => { const was = d; d = { bag: n ? [{ id: 'hp3', n }] : [] }; q.gone('a', Quaff.count(was), Quaff.count(d)); q.saved('a', d); };
  assert.ok(q.drink('a', 3, t)); save(4); t += 2; assert.ok(q.drink('a', 3, t)); t += 2; save(2); assert.ok(q.drink('a', 3, t), 'the save came first'); t += 2; save(0); assert.ok(q.drink('a', 3, t)); t += 2; assert.ok(q.drink('a', 3, t)); t += 2; assert.equal(q.drink('a', 3, t), 0, 'five in all');
});
test('through the api: what counts is the bag that is kept, whatever a request came with; a long rest gives back one, not all', async () => {
  const http = require('http'), { Db } = require('../src/db'), { Api } = require('../src/api'), was = console.error; console.error = () => {};
  const run = async (n0, each) => { const db = new Db(':memory:'), live = new Live({ cfg: {}, db }), api = new Api({ cfg: {}, db, ipOf: () => '1.1.1.1', live }); clearInterval(live.tickT); clearInterval(live.cntT); const srv = http.createServer((q, r) => { if (!api.handle(q, r)) { r.writeHead(404); r.end(); } }); await new Promise(o => srv.listen(0, '127.0.0.1', o));
    const u = await db.register('aaaa', 'abc123'), call = async (m, p, b) => (await fetch(`http://127.0.0.1:${srv.address().port}/api${p}`, { method: m, headers: { authorization: 'Bearer ' + u.tok, 'content-type': 'application/json' }, body: JSON.stringify(b) })), c = await (await call('POST', '/char', { srv: 'draen', ch: 'mage_m', nm: '가나' })).json(), row = () => JSON.parse(db.char(c.cid).data);
    const d = row(); d.bag.push({ id: 'hp3', n: n0 }); d._sv = { gs: 5 }; d.gs = 5; db.saveChar('aaaa', c.cid, d); let t = Date.now() / 1000, ok = 0; live.qf.now = () => t; for (let i = 0; i < 12; i++) { t += 1.5; if (live.qf.drink(c.cid, 3, t) > 0) ok++; if (each) await each(call, c.cid, row, i); } const left = E.have(row(), 'hp3'); srv.close(); srv.closeAllConnections(); api.close(); db.close(); return [ok, left]; };
  try { assert.deepEqual(await run(1), [1, 1]); assert.deepEqual(await run(1, (call, cid, row) => call('PUT', '/char/' + cid, { data: Object.assign(row(), { gs: 0 }) })), [1, 1]);
    assert.deepEqual(await run(1, (call, cid, row) => { const d = row(); d.bag = d.bag.filter(b => b.id !== 'hp3'); return call('POST', '/op/' + cid, { op: { toString: 1, valueOf: 1 }, data: d }); }), [1, 1]);
    assert.deepEqual(await run(12, (call, cid, row) => { const d = row(); E.take(d, 'hp3', 1); return call('PUT', '/char/' + cid, { data: d }); }), [12, 0], 'every one drunk counts, and once'); } finally { console.error = was; }
  let t = 1000, n = 0; const q = new Quaff({ char: () => ({ bag: [{ id: 'hp3', n: 40 }] }), now: () => t }); for (let r = 0; r < 3; r++) { for (let i = 0; i < 45; i++) { t += 1.5; if (q.drink('a', 3, t)) n++; } t += 601; } assert.ok(n <= 43, String(n));
  for (const k of [1, 2]) { let d = { bag: [{ id: 'hp3', n: k }] }; const w = new Quaff({ char: () => d, now: () => t }), save = () => { const a = d; d = { bag: E.have(a, 'hp3') > 1 ? [{ id: 'hp3', n: E.have(a, 'hp3') - 1 }] : [] }; w.gone('a', Quaff.count(a), Quaff.count(d)); w.saved('a', d); }; for (let i = 0; i < k; i++) { save(); assert.equal(w.drink('a', 3, t += 2), 230); } assert.equal(w.drink('a', 3, t += 2), 0); }
});
