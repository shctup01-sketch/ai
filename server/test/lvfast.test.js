'use strict';
// 레벨이 오를수록 빨라지는 시전: a mage's fireball and a druid's thorn lance come as much sooner as the caster is quicker, and every blow counts whole
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { Live } = require('../src/live'), E = require('../src/econ'), { Tickets } = require('../src/tickets'), { Wild } = require('../src/wild'), { ground, FIELD } = require('./ground');
const [N, K, TOP] = E.GD.LVSP, fast = lv => 1 + K * Math.min(TOP, Math.floor(lv / N)), src = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8');

test('the page and the server count the quickness by the same numbers; it shortens the cooldown of those two spells and of no other', () => {
  const m = /LVSP = \[([\d., ]+)\]/.exec(src); assert.deepEqual(m[1].split(',').map(Number), E.GD.LVSP);
  const f = /const skCd = (.*);\r?\n/.exec(src)[1], cd = (cls, dru, lv) => new Function('CID', 'DRU', 'S', 'lvFast', 'return ' + f)(cls, dru, { lv }, l => K * Math.min(TOP, Math.floor(l / N)));
  assert.equal(cd('mage', false, 9)('s1', 1.5), 1.5); assert.equal(cd('mage', false, 20)('s1', 1.5).toFixed(2), '1.36'); assert.equal(cd('archer', true, 70)('n_thorn', 2).toFixed(2), '1.48');
  for (const [c, d, id] of [['mage', false, 'm_frost'], ['mage', false, 's2'], ['archer', true, 's1'], ['archer', true, 'n_heal'], ['archer', false, 's1'], ['knight', false, 's1'], ['mage', false, 'n_thorn']]) assert.equal(cd(c, d, 70)(id, 7), 7, c + ' ' + id);
});
test('two minutes of nothing but that spell on one monster, as hard as a fair weapon with every buff can: no blow is cut, at any level; twice as often as that, some are', () => {
  for (const [ch, wpn, cd, job] of [['mage_m', 'st_oak', 1.5], ['archer_m', 'st_oak', 2, 'd']]) for (const lv of [1, 20, 70]) for (const more of [1, 2]) {
    const live = new Live({ cfg: {}, db: {}, tickets: new Tickets(), terrain: ground() }); clearInterval(live.tickT); clearInterval(live.cntT); live.send = () => {}; let t = 1e6;
    const W = new Wild(ground(), { now: () => t * 1000, salt: 's', ticket: () => {} }), p = { cid: 'c', id: 1, x: FIELD[0] * 100, z: FIELD[1] * 100, hits: { take: () => true }, realm: { wild: W } }; live.capSet(p, { cid: 'c', lv, ch, data: JSON.stringify({ lv, ch, job, bag: [], skl: {}, eq: { wpn: { id: wpn, en: 7 } }, st: {}, _sv: {} }) });
    const m = W.spawn({ x: FIELD[0] + 2, z: FIELD[1], type: 'young', ready: 0, mob: null, k: 'x' }, null), v = Math.floor(p.cap / 4 * 0.25 * cd * more), iv = cd / fast(lv); let got = 0, n = 0;
    for (const end = t + 120; t < end; t += iv) { m.hp = m.max = 1e9; m.dead = false; live.hits(p, { L: [[m.id, v]] }, t); got += 1e9 - m.hp; n++; }
    if (more === 1) { assert.equal(p.dmCut || 0, 0, ch + ' ' + lv); assert.equal(Math.round(got), n * v); } else assert.ok(p.dmCut > 0, 'the bound is still there: ' + ch + ' ' + lv); }
});
test('as hard as that on what is weak to the spell, or to the silver in hand, or to both: still no blow is cut', () => { const { ELEM, MT } = E, S = Object.keys(E.IT).find(id => E.IT[id].k === 'wpn' && E.IT[id].wt === 'staff' && E.IT[id].sil), was = [MT.young.elt, MT.young.sil]; assert.ok(S);
  try { for (const [ch, cd, job, el, weak] of [['mage_m', 1.5, undefined, 1, 4], ['archer_m', 2, 'd', 4, 3]]) for (const lv of [1, 20, 70]) for (const [elt, sil, wpn] of [[weak, 0, 'st_oak'], [0, 1, S], [weak, 1, S]]) { MT.young.elt = elt; MT.young.sil = sil;
    const live = new Live({ cfg: {}, db: {}, tickets: new Tickets(), terrain: ground() }); clearInterval(live.tickT); clearInterval(live.cntT); live.send = () => {}; let t = 1e6;
    const W = new Wild(ground(), { now: () => t * 1000, salt: 's', ticket: () => {} }), p = { cid: 'c', id: 1, x: FIELD[0] * 100, z: FIELD[1] * 100, hits: { take: () => true }, realm: { wild: W } }; live.capSet(p, { cid: 'c', lv, ch, data: JSON.stringify({ lv, ch, job, bag: [], skl: {}, eq: { wpn: { id: wpn, en: 7 } }, st: {}, _sv: {} }) });
    const m = W.spawn({ x: FIELD[0] + 2, z: FIELD[1], type: 'young', ready: 0, mob: null, k: 'x' }, null), k = ELEM.mul(MT.young, el, E.IT[wpn].sil), v = Math.floor(p.cap / 4 * 0.25 * cd * k), iv = cd / fast(lv); assert.ok(k >= 1.3);
    for (const end = t + 120; t < end; t += iv) { m.hp = m.max = 1e9; m.dead = false; live.hits(p, { L: [[m.id, v]] }, t); } assert.equal(p.dmCut || 0, 0, `${ch} ${lv} ${elt} ${sil}`); } } finally { [MT.young.elt, MT.young.sil] = was; }
  assert.equal(ELEM.most(null, 1, 1), 1); assert.equal(ELEM.most({ elt: 0, sil: 0 }, 1, 1), 1); assert.equal(ELEM.most({ elt: 2, sil: 0 }, 0, 1), 1); assert.equal(ELEM.most({ elt: 2, sil: 1 }, 1, 1), 1.6); });
