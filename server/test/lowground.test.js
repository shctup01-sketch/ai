'use strict';
// 낮은 땅: a monster lets alone those who stand on ground made for levels far below its own, until it is struck
const test = require('node:test'), assert = require('node:assert');
const { Wild } = require('../src/wild'), { Terrain } = require('../src/terrain'), { ground, FIELD } = require('./ground');
const rnd = sd => () => (sd = (sd * 16807) % 2147483647) / 2147483647, P = (cid, x, z, o) => Object.assign({ cid, id: cid.charCodeAt(0), x: x * 100, z: z * 100, fillT: 0, def: { ac: 10, lv: 1 }, mvT: 0 }, o);
// the hunting ground of the tests, west of x = LINE for levels 1 to 3 and east of it for 20 to 25
const LINE = FIELD[0], LOW = { n: 'low', k: 0, lv: 1, hi: 3 }, HIGH = { n: 'high', k: 0, lv: 20, hi: 25 };
const field = (o = {}) => { const T = Object.create(ground()); T.zoneAt = (x, z) => o.zone ? o.zone(x, z) : x < LINE ? LOW : HIGH; const K = { t: 1e9 }, W = new Wild(T, { now: () => K.t * 1000, R: rnd(o.sd || 7), salt: 's', side: o.side, ticket: () => {} }); W.scan = () => {};
  return { K, W, put: (type, x, z) => { const m = W.spawn({ x, z, type, ready: 0, mob: null, k: 'f1' }, null); m.hp = m.max = 1e6; return m; }, run: (s, ps, f) => { const out = []; for (let i = 0; i < s * 20; i++) { K.t += 0.05; out.push(...W.tick(0.05, ps)); if (f) f(K.t); } return out; } }; };
const [X, Z] = FIELD, walk = (p, K) => { p.mvT = K.t; };

test('nobody on low ground is set upon, standing or walking, wherever the monster is; one level nearer and it comes', () => {
  for (const type of ['w15', 'w23', 'w25']) for (const mx of [X + 2, X - 6]) for (const det of [0, 1]) { const G = field(), m = G.put(type, mx, Z), p = P('a', X - 3, Z, { det }); assert.deepEqual(G.run(30, [p], () => walk(p, G.K)), [], type); assert.notEqual(m.st, 'chase'); }
  for (const [hi, n] of [[9, 0], [10, 1]]) { const G = field({ zone: () => ({ k: 0, lv: 1, hi }) }); G.put('w15', X + 2, Z); assert.equal(G.run(30, [P('a', X - 1, Z)]).length > 0, !!n, 'hi ' + hi); }
  const G = field(); G.put('w23', X + 4, Z); assert.ok(G.run(20, [P('a', X + 1, Z)]).length > 0, 'on its own ground it does');
});

test('one that is after somebody lets go when they reach low ground, and goes home', () => {
  const G = field(), m = G.put('w23', X + 14, Z), p = P('a', X + 11, Z); G.run(1, [p]); assert.equal(m.st, 'chase'); let i = 0;
  const late = []; G.run(8, [p], () => { p.x = Math.max((X - 5) * 100, p.x - 30); walk(p, G.K); if (p.x < LINE * 100 && ++i === 2) assert.equal(m.st, 'home'); }); late.push(...G.run(20, [p])); assert.deepEqual(late, []); assert.ok(Math.hypot(m.x - X - 14, m.z - Z) < 5, 'home');
});

test('struck from low ground it comes and strikes back, as long as the fight goes on; so it does for a friend of who struck, and for a summon\'s master', () => {
  const G = field(), m = G.put('w23', X + 6, Z), p = P('a', X - 4, Z); G.W.hurt(p, m, 1); assert.equal(m.st, 'chase'); assert.ok(G.run(20, [p]).length > 3, 'it strikes'); assert.equal(m.tgt, p);
  const S = field({ side: c => c === 'z' ? c : 'p1' }), n = S.put('w23', X + 6, Z), a = P('a', X + 2, Z), b = P('b', X - 4, Z), z = P('z', X - 4, Z); S.W.hurt(a, n, 1); assert.equal(S.W.struckBy(n, b), true); assert.equal(S.W.struckBy(n, z), false); assert.equal(S.W.letGo(n, b, S.K.t), false); assert.equal(S.W.letGo(n, z, S.K.t), true);
  const V = field(), v = V.put('w23', X + 6, Z), o = P('o', X - 4, Z), pet = { pet: 1, own: o, i: 0, x: (X - 2) * 100, z: Z * 100 }; o.pets = [pet]; V.W.hurt(o, v, 1, 0, 0, pet); assert.equal(v.tgt, pet); V.run(3, [o]); assert.equal(v.st, 'chase'); pet.dead = 1; o.pets = []; assert.ok(V.run(20, [o]).some(r => r[0] === o), 'its master next');
});

test('one led onto low ground turns on nobody else there: not when who led it falls, nor leaves, nor runs out of its sight; it goes back', () => {
  for (const how of ['dead', 'gone', 'far']) { const G = field({ sd: 5 }), m = G.put('w25', X + 8, Z), a = P('a', X + 4, Z), b = P('b', X - 12, Z + 1), hit = []; G.W.hurt(a, m, 1); G.run(6, [a, b], () => { if (a.x > (X - 12) * 100) a.x -= 40; }).forEach(r => r[0] === b && hit.push(r)); assert.ok(m.x < X - 5, 'it was led there');
    const ps = how === 'gone' ? [b] : [a, b]; if (how === 'dead') a.dead = true; if (how === 'far') a.x -= 6000; hit.push(...G.run(60, ps, () => walk(b, G.K)).filter(r => r[0] === b)); assert.deepEqual(hit, [], how); assert.ok(Math.hypot(m.x - X - 8, m.z - Z) < 6, how + ': back at its place ' + m.x); }
});

test('one that was only called, not struck, lets go when the call is over, also when the page has answered it; a blow that lands counts', () => {
  const G = field(), m = G.put('w23', X + 2, Z), p = P('a', X - 2, Z); G.W.taunt(p, 8, 6); G.W.hurt(p, m, 0); G.run(5, [p]); assert.equal(m.st, 'chase'); G.run(5, [p]); assert.notEqual(m.st, 'chase'); assert.deepEqual(G.run(30, [p]), []);
  const H = field(), n = H.put('w23', X + 2, Z), q = P('a', X - 2, Z); H.W.taunt(q, 8, 6); H.W.hurt(q, n, 0); H.W.hurt(q, n, 5); H.run(12, [q]); assert.equal(n.st, 'chase');
  const M = field(), o = M.put('w23', X + 2, Z); M.W.hurt(q, o, 0); assert.equal(M.W.struckBy(o, q), true, 'a blow that missed is a blow');
});

test('the taunt holds it as long as it lasts; a 우두머리 and the floors of a dungeon are as they were', () => {
  const G = field(), m = G.put('w23', X + 2, Z), p = P('a', X - 2, Z); assert.deepEqual(G.W.taunt(p, 8, 6), [m.id]); G.run(5, [p]); assert.equal(m.st, 'chase'); G.run(3, [p]); assert.notEqual(m.st, 'chase');
  const B = field(), b = B.put('boss_kobold', X + 3, Z); b.far = 0; assert.equal(B.W.low(b, X - 3, Z), false); const D = field({ zone: () => ({ k: 4, lv: 1, hi: 3 }) }), d = D.put('w23', X + 2, Z); assert.equal(D.W.low(d, X, Z), false); assert.ok(D.run(20, [P('a', X, Z)]).length > 0);
});

test('on the real map: a minute and a half at the edges of 하르벤 앞들, still and walking about, and nothing from the grounds beside it strikes', () => {
  const T = new Terrain();
  for (const [x, z] of [[-200.7, -491.2], [-328.7, -468.7], [-310.7, -464.7], [-378.7, -427.7], [-416.2, -363.7]]) for (const go of [0, 1]) { const zn = T.zoneAt(x, z); if (!zn || !(zn.hi > 0 && zn.hi <= 3)) continue; let t = 1e9, i = 0; const W = new Wild(T, { now: () => t * 1000, R: rnd(11 + go), salt: 's', ticket: () => {} }), p = P('a', x, z, { fillT: t + 3 }), out = [];
    for (; i < 1800; i++) { t += 0.05; if (go) { const a = i / 60, nx = x + Math.sin(a) * 4, nz = z + Math.cos(a) * 4; if (!T.blocked(nx, nz, 0.3) && T.zoneAt(nx, nz) === zn) { p.x = nx * 100; p.z = nz * 100; } p.mvT = t; } out.push(...W.tick(0.05, [p])); } assert.deepEqual(out.map(r => r[1].type), [], x + ' ' + z); }
});
