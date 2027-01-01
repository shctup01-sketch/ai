'use strict';
// 마법 부여: a spell on a knight's sword (b.mg) is put there by the server for a spell book, and by nothing else; once there it goes wherever the sword goes, and only there.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http'), fs = require('fs'), path = require('path'), vm = require('vm');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const E = require('../src/econ'), PVP = require('../src/pvp');
const { seeded } = require('./helpers');

async function boot() {
  const db = new Db(':memory:'), api = new Api({ cfg: {}, db, ipOf: () => '1.2.3.4' }); api.ops.R = seeded(7);
  const srv = http.createServer((req, res) => { if (!api.handle(req, res)) { res.writeHead(404); res.end(); } }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, tok) => { const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, tok ? { authorization: 'Bearer ' + tok } : {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json().catch(() => null) }; };
  // a player; set() writes the stored save itself, as if it had come about so
  const hero = async (id, nm, ch) => { const tok = (await call('POST', '/api/register', { id, pw: 'abc123' })).j.tok, cid = (await call('POST', '/api/char', { srv: 'draen', ch: ch || 'knight_m', nm }, tok)).j.cid;
    const get = async () => { const d = JSON.parse((await call('GET', '/api/me', null, tok)).j.chars.find(c => c.cid === cid).data); d.gs = d._sv.gs; return d; };   // as a page that has taken the last answer over: its save is not an old one
    return { id, tok, cid, get, set: f => { const d = JSON.parse(db.char(cid).data); f(d); db.saveChar(id, cid, d); }, op: (op, a, data) => call('POST', '/api/op/' + cid, { op, a, data }, tok), put: data => call('PUT', '/api/char/' + cid, { data }, tok) }; };
  return { db, api, base, call, hero, stop: () => { api.close(); srv.close(); db.close(); } };
}
const SW = (en, mg) => Object.assign({ id: 'sw_dk', en }, mg ? { mg } : {}), BK = (s, n) => ({ id: 'bk_mage_' + s, n: n || 1 });
const marks = d => [...Object.values(d.eq), ...d.bag].filter(b => b.id === 'sw_dk').map(b => b.mg || '-').sort().join(' ');
const copy = o => JSON.parse(JSON.stringify(o));
const base = (bag, wpn) => ({ ch: 'knight_m', lv: 20, exp: 0, gold: 0, bag, eq: wpn ? { wpn } : {}, skl: {}, _sv: { gs: 0 } });
const guard = (prev, next) => { const fixed = E.guard(prev, next, 0); return { d: next, fixed }; };

test('op imbue: the book is used up and the sword carries the spell; without a book, with another book or another sword nothing happens', async () => {
  const T = await boot(); try { const A = await T.hero('hero01', '용사');
    A.set(d => { d.eq.wpn = SW(7); d.bag = [{ id: 'm_hide', n: 3 }, BK('m_chain'), SW(0), BK('m_meteor', 2), { id: 'st_dark', en: 0 }, BK('m_heal')]; });
    let r = await A.op('imbue', { w: 'eq', id: 'sw_dk', en: 7, mg: '', s: 'm_chain' }, await A.get()); assert.deepEqual(r.j.r, { w: 'eq', id: 'sw_dk', mg: 'm_chain' }); assert.equal(r.j.g.eq.wpn.mg, 'm_chain');
    let d = await A.get(); assert.equal(E.have(d, 'bk_mage_m_chain'), 0); assert.equal(marks(d), '- m_chain'); assert.equal(d.bag[1].id, 'sw_dk');
    // in the bag, one of a pile of books
    r = await A.op('imbue', { w: 'b1', id: 'sw_dk', en: 0, mg: '', s: 'm_meteor' }, d); assert.equal(r.j.r.w, 'b1'); d = await A.get(); assert.equal(d.bag[1].mg, 'm_meteor'); assert.equal(E.have(d, 'bk_mage_m_meteor'), 1);
    // a spell already there gives way, and the last book of the pile goes: the cell the answer names is where the sword now is
    d.bag = [d.bag[0], d.bag[2], d.bag[1], ...d.bag.slice(3)]; r = await A.op('imbue', { w: 'b2', id: 'sw_dk', en: 0, mg: 'm_meteor', s: 'm_meteor' }, d); assert.equal(r.j.r.w, 'b1'); d = await A.get(); assert.equal(marks(d), 'm_chain m_meteor');
    const j0 = JSON.stringify([d.bag, d.eq]);
    for (const [a, err] of [[{ w: 'eq', id: 'sw_dk', en: 7, mg: 'm_chain', s: 'm_pillar' }, 'mats'], [{ w: 'eq', id: 'sw_dk', en: 7, mg: 'm_chain', s: 'm_heal' }, 'bad_item'], [{ w: 'eq', id: 'sw_dk', en: 7, mg: 'm_chain', s: ['m_heal'] }, 'bad_item'],
      [{ w: 'eq', id: 'sw_dk', en: 7, mg: '', s: 'm_chain' }, 'bad_cell'], [{ w: 'eq', id: 'sw_dk', en: 0, mg: 'm_chain', s: 'm_chain' }, 'bad_cell'], [{ w: 'b0', id: 'm_hide', s: 'm_chain' }, 'bad_cell'], [{ w: 'b2', id: 'st_dark', en: 0, s: 'm_chain' }, 'bad_cell'], [{ w: 'b99', id: 'sw_dk', s: 'm_chain' }, 'bad_cell'], [{ w: 'helm', id: 'sw_dk', s: 'm_chain' }, 'bad_cell'], [{}, 'bad_cell']]) {
      r = await A.op('imbue', a, d); assert.equal(r.j.err, err, JSON.stringify(a)); d = await A.get(); assert.equal(JSON.stringify([d.bag, d.eq]), j0, JSON.stringify(a)); }
    // the same book in a save sent with the op and in the op itself is one book
    A.set(x => { x.bag = [BK('m_pillar'), SW(0), SW(0)]; }); d = await A.get(); await A.op('imbue', { w: 'b1', id: 'sw_dk', en: 0, mg: '', s: 'm_pillar' }, d); r = await A.op('imbue', { w: 'b2', id: 'sw_dk', en: 0, mg: '', s: 'm_pillar' }, d); assert.ok(r.j.err); assert.equal(marks(await A.get()), '- m_chain m_pillar');
  } finally { T.stop(); }
});

test('the judgement on a sword: it falls on the one struck alone, as hard as a mage\'s, with less than half the shake, and while one is falling no second picture', () => {
  const P = require('./page').page(); P.ev("window.__h = []; skHit = (m, r, o) => window.__h.push([m.id, r.v, o.sk, o.el, o.stun]); S.lv = 30; window.A = { id: 1, x: P.x + 1, z: P.z, hp: 1e5, max: 1e5, kind: 'wolf', type: 'w12', r: 0.4 }; window.B = Object.assign({}, A, { id: 2, x: P.x + 1.2 }); 0");
  const run = () => P.ev("SKQ.splice(0).sort((a, b) => a.t - b.t).forEach(q => q.fn()); 0"), fxs = () => P.ev("fx.filter(o => o.t === 'judge').length"); P.ev("shake = 0; HIT.stop = 0; spellProc(A, 'm_judge')"); assert.equal(fxs(), 1); assert.equal(P.ev('JDT.im !== undefined'), true); P.ev("spellProc(A, 'm_judge')"); assert.equal(fxs(), 1, 'one picture'); run();
  let h = JSON.parse(P.ev('JSON.stringify(window.__h.splice(0))')); assert.equal(h.length, 2, 'both count'); for (const [id, v, sk, el, st] of h) { assert.deepEqual([id, sk, el, st], [1, 'm_judge', 'air', 0.5]); assert.ok(v >= 6 + 10 + 15, String(v)); }
  const sh = P.ev('shake'), hs = P.ev('HIT.stop'); assert.ok(sh > 0 && sh < 6 && hs < 0.055, sh + ' ' + hs); P.ev("fx.filter(o => o.t === 'judge').forEach(o => { o.age = 1; }); spellProc(A, 'm_judge')"); assert.equal(fxs(), 2, 'the first has struck: the next is drawn'); P.ev('A.dead = true'); run(); assert.equal(P.ev('window.__h.length'), 0, 'one who fell meanwhile is not struck');
  P.ev("shake = 0; HIT.stop = 0; B.dead = false; fx.length = 0; judgeAt(B, 1)"); run(); assert.equal(P.ev('shake'), 12); assert.equal(P.ev('HIT.stop'), 0.11); assert.match(P.ev("enchHtml('seria')"), /하늘의 심판/);
  assert.equal(E.IMB.length, 4); const L = Object.create(require('../src/live').Live.prototype), c = L.capOf({ ch: 'knight_m', lv: 30, data: JSON.stringify({ eq: { wpn: { id: 'sw_dk', en: 0, mg: 'm_judge' } } }) }); assert.equal(c.mg, 'm_judge'); assert.ok(c.cap > 6 * 10 + 10 + 15, 'the whole of it is taken');
});

test('a save cannot write a spell on a sword, change one, or lose one', async () => {
  const T = await boot(); try { const A = await T.hero('hero01', '용사'); A.set(d => { d.eq.wpn = SW(7); d.bag = [SW(7, 'm_chain'), SW(0)]; });
    let d = await A.get(); d.eq.wpn.mg = 'm_meteor'; d.bag[1].mg = 'm_pillar'; let r = await A.put(d); assert.ok(r.j.fix && r.j.g); assert.equal(marks(await A.get()), '- - m_chain');
    d = await A.get(); d.bag[0].mg = 'm_meteor'; r = await A.put(d); assert.equal(r.j.g.bag[0].mg, 'm_chain', 'another spell: the one it had comes back');
    d = await A.get(); delete d.bag[0].mg; await A.put(d); assert.equal(marks(await A.get()), '- - m_chain', 'left out: it comes back');
    d = await A.get(); d.eq.wpn.mg = 'm_meteor'; r = await A.op('sell', { c: 'b1', id: 'sw_dk', n: 1 }, d); assert.ok(!r.j.err); assert.equal(marks(await A.get()), '- m_chain', 'nor in the save that comes with an op');
    // put on, taken off, moved about: nothing to correct
    A.set(x => { x.eq.wpn = SW(7); x.bag = [SW(7, 'm_chain')]; }); d = await A.get(); [d.eq.wpn, d.bag[0]] = [d.bag[0], d.eq.wpn]; r = await A.put(d); assert.ok(!r.j.fix); d = await A.get(); assert.equal(d.eq.wpn.mg, 'm_chain'); assert.ok(!d.bag[0].mg);
    d.bag.push(d.eq.wpn); delete d.eq.wpn; r = await A.put(d); assert.equal(marks(await A.get()), '- m_chain');
  } finally { T.stop(); }
});

test('the guard on swords of the same kind, some with a spell', () => {
  let r = guard(base([SW(0, 'm_chain'), SW(0), SW(0, 'm_meteor')], SW(0)), base([SW(0), SW(0, 'm_meteor'), SW(0)], SW(0, 'm_chain'))); assert.deepEqual(r.fixed, []); assert.equal(marks(r.d), '- - m_chain m_meteor'); assert.equal(r.d.eq.wpn.mg, 'm_chain');
  r = guard(base([SW(0, 'm_chain'), SW(0)]), base([SW(0, 'm_chain'), SW(0, 'm_chain')])); assert.equal(marks(r.d), '- m_chain', 'one spell stays one');
  r = guard(base([SW(0, 'm_chain'), SW(7)]), base([SW(0), SW(7, 'm_chain')])); assert.equal(marks(r.d), '- m_chain'); assert.equal(r.d.bag[0].mg, 'm_chain', 'it does not move to a sword of another enchant level');
  r = guard(base([SW(0, 'm_chain')]), base([SW(0), SW(0, 'm_chain')])); assert.equal(marks(r.d), 'm_chain', 'an added sword goes, not the one with the spell');
  r = guard(base([SW(0, 'm_chain'), SW(0)]), base([SW(0)])); assert.deepEqual(r.fixed, []); assert.equal(marks(r.d), '-', 'the sword with the spell was the one that went');
  r = guard(base([SW(0, 'm_chain'), SW(0, 'm_pillar'), SW(0)]), base([SW(0), SW(0)])); assert.equal(marks(r.d).split(' ').filter(m => m !== '-').length, 1, 'three swords, two spells, one sword gone: one spell at least is left');
  r = guard(base([SW(0, 'm_chain')]), base([])); assert.deepEqual(r.fixed, []); assert.equal(r.d.bag.length, 0);
  // what was never a spell on a sword is none: other words, other weapons
  r = guard(base([Object.assign(SW(0), { mg: '<b>' }), { id: 'st_dark', en: 0, mg: 'm_chain' }]), base([Object.assign(SW(0), { mg: '<b>' }), { id: 'st_dark', en: 0, mg: 'm_chain' }])); assert.ok(r.d.bag.every(b => b.mg === undefined));
  // an equipment left out of a save is what was worn, once
  for (const eq of [null, 5, undefined]) { const n = base([SW(7, 'm_chain')]); n.eq = eq; r = guard(base([], SW(7, 'm_chain')), n); assert.equal(marks(r.d), 'm_chain', 'worn and in the bag at once: ' + eq); }
});

test('a page from before the op (it used the book up and wrote the spell itself): no spell, and the book is not lost', () => {
  let r = guard(base([BK('m_chain'), SW(0)]), base([SW(0, 'm_chain')])); assert.equal(marks(r.d), '-'); assert.equal(E.have(r.d, 'bk_mage_m_chain'), 1);
  r = guard(base([BK('m_chain', 3), SW(0)]), base([BK('m_chain', 2), SW(0, 'm_chain')])); assert.equal(E.have(r.d, 'bk_mage_m_chain'), 3);
  r = guard(base([SW(0)]), base([SW(0, 'm_chain')])); assert.equal(E.have(r.d, 'bk_mage_m_chain'), 0, 'no book is made where none was');
  const m = o => Object.assign(o, { ch: 'mage_m', lv: 60 }); const n = m(base([SW(0, 'm_chain')])); n.skl = { m_chain: 1 }; r = guard(m(base([BK('m_chain'), SW(0)])), n); assert.ok(r.d.skl.m_chain); assert.equal(E.have(r.d, 'bk_mage_m_chain'), 0, 'a book read for the skill pays for that alone');
});

test('the cell a player names is the piece that goes: the shop, the stall, the storehouse and a trade take that one, not the first in the bag', async () => {
  const T = await boot(); try { const A = await T.hero('hero01', '용사'), B = await T.hero('hero02', '친구'), bag = () => [{ id: 'm_hide', n: 3 }, SW(0), SW(0, 'm_chain'), { id: 'sw_app', en: 0 }], left = async () => (await A.get()).bag.map(b => b.id + (b.mg ? '+' + b.mg : '')).join(' ');
    const again = async () => { A.set(d => { d.lv = 40; d.gold = 1e6; d.bag = bag(); }); return A.get(); }; let d = await again();
    let r = await A.op('sell', { c: 'b3', id: 'sw_app', n: 1, sell: 1 }, d); assert.equal(r.j.r.id, 'sw_app'); assert.equal(await left(), 'm_hide sw_dk sw_dk+m_chain'); r = await A.op('sell', { c: 'b1', n: 1, sell: 1 }); assert.equal(r.j.r.id, 'sw_dk'); assert.equal(await left(), 'm_hide sw_dk+m_chain');
    assert.equal((await A.op('sell', { c: 'b9', n: 1, sell: 1 })).j.err, 'bad_cell');
    d = await again(); await A.op('gmake', { n: '검의모임' }, d); await A.op('gput', { c: 'b1', id: 'sw_dk' }, await A.get()); assert.equal(await left(), 'm_hide sw_dk+m_chain sw_app');
    d = await again(); d.bag.push({ id: 'c_vend', n: 1 }); A.set(x => { x.bag = d.bag; }); await A.op('vdinst', { id: 'c_vend', lot: 0 }); await A.op('vdreg', { c: 'b1', id: 'sw_dk', n: 1, p: 9 }, await A.get()); assert.equal(await left(), 'm_hide sw_dk+m_chain sw_app');
    d = await again(); await A.op('trpost', { m: '' }); await B.op('trask', { cid: A.cid }); await A.op('tracc', {}); r = await A.op('trset', { it: [{ c: 'b1', id: 'sw_dk', n: 1 }], g: 0 }, d); assert.ok(r.j.r, r.j.err); assert.equal(r.j.r.s.me.it[0].b.mg, undefined);
  } finally { T.stop(); }
});

test('the spell goes with the sword: enchanting, the stall, the storehouse, a trade, a fall to the ground', async () => {
  const T = await boot(); try { const A = await T.hero('hero01', '용사'), B = await T.hero('hero02', '친구'); A.set(d => { d.lv = 40; d.gold = 1e6; d.scrW = 5; d.eq.wpn = SW(0, 'm_chain'); d.bag = [SW(0), SW(0, 'm_meteor'), { id: 'c_vend', n: 1 }]; }); B.set(d => { d.lv = 40; d.gold = 1e6; });
    const ok = r => { assert.equal(r.s, 200); assert.ok(!r.j.err, r.j.err); return r.j.r; }, all = async () => [marks(await A.get()), marks(await B.get())];
    ok(await A.op('enchant', { slot: 'wpn' })); let d = await A.get(); assert.equal(d.eq.wpn.en, 1); assert.equal(d.eq.wpn.mg, 'm_chain');
    // stall: out and back, then sold
    ok(await A.op('vdinst', { id: 'c_vend', lot: 0 }, d)); let v = ok(await A.op('vdreg', { c: 'b1', id: 'sw_dk', n: 1, p: 100 }, await A.get())); assert.equal(v.vd.sell[0].b.mg, 'm_meteor'); assert.deepEqual(await all(), ['- m_chain', '']);
    ok(await A.op('vdsx', { i: 0 }, await A.get())); assert.deepEqual(await all(), ['- m_chain m_meteor', '']);
    v = ok(await A.op('vdreg', { c: 'b1', id: 'sw_dk', n: 1, p: 100 }, await A.get())); ok(await B.op('vdbuy', { lot: 0, u: v.vd.sell[0].u, q: 1 }, await B.get())); assert.deepEqual(await all(), ['- m_chain', 'm_meteor']);
    // storehouse
    ok(await B.op('gmake', { n: '검의모임' }, await B.get())); d = await B.get(); v = ok(await B.op('gput', { c: 'b' + d.bag.findIndex(b => b.id === 'sw_dk'), id: 'sw_dk' }, d)); assert.equal(v.gd.wh[0].mg, 'm_meteor'); assert.deepEqual(await all(), ['- m_chain', '']);
    ok(await B.op('gget', { i: 0, id: 'sw_dk' }, await B.get())); assert.deepEqual(await all(), ['- m_chain', 'm_meteor']);
    // hand to hand: the plain sword for the one with the spell
    d = await B.get(); ok(await A.op('trpost', { m: '' })); ok(await B.op('trask', { cid: A.cid })); ok(await A.op('tracc', {})); const ia = (await A.get()).bag.findIndex(b => b.id === 'sw_dk'), ib = d.bag.findIndex(b => b.id === 'sw_dk');
    ok(await A.op('trset', { it: [{ c: 'b' + ia, id: 'sw_dk', n: 1 }], g: 0 }, await A.get())); ok(await B.op('trset', { it: [{ c: 'b' + ib, id: 'sw_dk', n: 1 }], g: 0 }, await B.get()));
    for (const H of [A, B]) ok(await H.op('trlock', { on: 1 })); for (const H of [A, B]) ok(await H.op('trok', {})); assert.deepEqual(await all(), ['m_chain m_meteor', '-']);
    // a 카오틱 falls: the sword lies on the ground with its spell, and whoever picks it up has it
    d = await A.get(); d.bag = d.bag.filter(b => b.id === 'sw_dk'); d.eq = {}; d._sv = Object.assign(d._sv || {}, { al: -100 }); const f = PVP.fall(d, PVP.settings({}), () => 0); assert.equal(f.drop.id, 'sw_dk'); assert.equal(f.drop.e.mg, 'm_meteor'); assert.equal(d.bag.length, 0);
    T.api.live = { posOf: () => [10, 10] }; const di = T.api.ops.dropHere('draen', 10, 10, f.drop); assert.equal(ok(await B.op('pick', { d: [di] })).got[0].id, 'sw_dk'); assert.equal((await all())[1], '- m_meteor'); assert.equal(ok(await B.op('pick', { d: [di] })).got[0].no, 'gone'); T.api.live = null;
  } finally { T.stop(); }
});

// the page's own code (enchanting window, svOp, svApply), cut out of rpg/index.html and run against this server
const HTML = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), cut = (a, b) => { const i = HTML.indexOf(a), j = HTML.indexOf(b, i); assert.ok(i > 0 && j > i, a); return HTML.slice(i, j); };
function page(S, call) {
  const msg = [], el = { classList: { contains: () => true } }, X = { S, msg, IT: E.IT, SKD: E.GD.SKD, ONL: call && { call }, P: { x: 0, z: 0 }, SUM: [], performance, stats: () => ({}), wUpd() {}, save: () => { X.saves++; }, saves: 0, ST: {}, PKB: null, SND: { ui() {} }, addFx() {}, toast: t => msg.push(t), log() {}, $: () => el, openDlg() {}, dlgKind: 'seria' };
  vm.createContext(X); vm.runInContext(cut('const ENCH = {', 'const stats = ()') + cut('function SKI_ALL(', '\n') + cut("const ENC = { w: ''", 'function enchHtml(') + cut('function enchGo()', 'const mRoll') + cut('const SVK = [', '// the stands of the market') + cut('function svApply(g)', '// kills are sent') + '\nthis.ENC = ENC; this.ENCH = ENCH; this.enchOk = enchOk; this.SV = SV;', X); X.go = () => vm.runInContext('enchGo()', X); return X; }

test('the page: the same swords and spells as the server, and online the button asks the server once; offline as before', async () => {
  const p = page({ eq: {}, bag: [] }); assert.deepEqual(Object.keys(p.ENCH), E.IMB); assert.ok(Object.values(p.ENCH).every(v => v === 0.2)); for (const id in E.IT) assert.equal(!!p.enchOk(E.IT[id]), E.imbOk(E.IT[id]), id);
  const T = await boot(); try { const A = await T.hero('hero01', '용사'); A.set(d => { d.eq.wpn = SW(3); d.bag = [BK('m_chain'), BK('m_meteor'), SW(0)]; });
    const n = []; const pg = page(Object.assign(await A.get(), { cid: A.cid }), async (m, u, body) => { n.push(u); const r = await T.call(m, '/api' + u, JSON.parse(body), A.tok); return { s: r.s, j: r.j }; });
    pg.ENC.w = 'b2'; pg.ENC.b = 'b0'; pg.go(); pg.go(); assert.ok(!pg.S.bag[2].mg, 'nothing before the answer'); await pg.SV.q; await new Promise(r => setTimeout(r, 0));
    assert.equal(n.length, 1, 'a second press while it is on its way asks nothing'); assert.equal(pg.S.bag[1].mg, 'm_chain'); assert.equal(pg.S.bag.length, 2); assert.equal(pg.ENC.w, 'b1'); assert.equal(pg.ENC.b, ''); assert.match(pg.msg[0], /새겼습니다/);
    pg.ENC.w = 'eq'; pg.ENC.b = 'b0'; pg.go(); await pg.SV.q; await new Promise(r => setTimeout(r, 0)); assert.equal(marks(await A.get()), 'm_chain m_meteor'); assert.deepEqual((await A.get()).bag, copy(pg.S.bag));
    const r = await T.call('PUT', '/api/char/' + A.cid, { data: copy(pg.S) }, A.tok); assert.ok(!r.j.fix, 'the page then saves what the server has');
    const again = (await T.call('POST', '/api/login', { id: 'hero01', pw: 'abc123' })).j; assert.equal(marks(JSON.parse(again.chars[0].data)), 'm_chain m_meteor', 'there at the next login');
  } finally { T.stop(); }
  const off = page({ eq: { wpn: SW(0) }, bag: [BK('m_chain', 2), SW(0)] }, null); off.ENC.w = 'b1'; off.ENC.b = 'b0'; off.go(); assert.equal(off.S.bag[1].mg, 'm_chain'); assert.equal(off.S.bag[0].n, 1); assert.equal(off.saves, 1); off.ENC.w = 'b1'; off.ENC.b = 'b0'; off.go(); assert.equal(off.S.bag.length, 1); assert.equal(off.ENC.w, 'b0');
});
