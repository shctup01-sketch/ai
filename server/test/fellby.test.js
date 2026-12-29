'use strict';
// Who felled whom, over a slow line. The server counts HP; the one who is struck tells its own count ten times a second, and both travel for a while. A report that left
// before a blow arrived must not give the HP back (then the last blow fells on the screen only, and nobody is named), and a fall that was a monster's must name no player.
// The clock is the test's own: nothing here waits.
const test = require('node:test'), assert = require('node:assert');
const { Live } = require('../src/live'), { Tickets } = require('../src/tickets'), { Terrain } = require('../src/terrain'), { Bucket } = require('../src/ratelimit');
let TER = null; const ter = () => TER || (TER = new Terrain());
const seeded = a => () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// one victim with 200 HP on a line that takes lag seconds each way, strikers, perhaps a monster and potions; ends when the victim lies on its own screen or after 30 s.
//   old: a page from before the count of blows was told (it sends none)
function bout(o) {
  const rnd = seeded(o.seed || 1), rows = {}, db = { char: c => rows[c] || null, saveChar: (acc, cid, d) => { rows[cid].data = JSON.stringify(d); return true; } };
  const live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT); live.R = () => 0.99; const R = live.realm('draen'), Q = []; let n = 0, t = 100;
  const add = nm => { const cid = 'c' + (++n); rows[cid] = { cid, acc: 'a' + n, nm, ch: 'knight_m', lv: 30, data: JSON.stringify({ lv: 30, exp: 1000, ch: 'knight_m', bag: [], eq: {}, _sv: { al: 0 } }), srv: 'draen' };
    const p = { id: n, cid, acc: 'a' + n, nm, realm: R, x: -9504 + n * 30, z: 5544, ap: { pk: 0 }, av: 0, def: { ac: 10, ev: 0, dr: 0 }, hits: new Bucket(100, 100, 0), seen: new Map(), mseen: new Map(), hpE: 200, hm: 200, hb: 300, hbT: 100, dead: false };
    p.ws = { readyState: 1, bufferedAmount: 0, send: s => { if (p === v) Q.push([t + o.lag, 'c', JSON.parse(String(s))]); else p.got.push(JSON.parse(String(s))); } }; p.got = []; live.capSet(p, rows[cid]); R.ps.set(p.id, p); return p; };
  let v = null; v = add('맞는이'); const A = Array.from({ length: o.n || 1 }, (_, i) => add('치는이' + i)), mob = { id: 7 };
  const S = { hp: 200, dead: 0, b: 0, by: '', kills: 0, killer: '', left: 0 }, K = A.map(() => 0); let blow = 100.5 + rnd() * o.gap, i = 0, bite = o.bite ? 100.5 + rnd() * o.bite[0] : 1e9, rep = 100 + rnd() * 0.1, sip = o.sip ? 100.5 + rnd() * o.sip[0] : 1e9;
  const kill0 = live.pvpKill.bind(live); live.pvpKill = (k, q, now, fair) => { S.kills++; S.killer = k.nm; return kill0(k, q, now, fair); };
  if (o.shield) v.skl = new Set(['m_mshield']); let sh = -1;   /* up once, when little is left */
  const take = (w, by) => { S.b += w; if (S.dead) return; if (o.shield && sh < 0 && S.hp <= 70) sh = o.shield; if (sh > 0) { const c = Math.min(sh, w); sh -= c; w -= c; } S.hp -= w; if (S.hp <= 0) { S.hp = 0; S.dead = 1; S.by = by; } };
  for (; t < 130; t += 0.01) {
    for (let j = 0; j < Q.length; j++) { const e = Q[j]; if (e[0] > t) continue; Q.splice(j--, 1); const m = e[2];
      if (e[1] === 's') { live.vit(v, m.f, m.h, 200, t, o.old ? undefined : m.b); continue; }
      if (m.t === 'ph') take(m.v, 'player'); else if (m.t === 'mh') take(m.v, 'mob'); else if (m.t === 'hp') { if (S.dead) continue; if (m.v > 0) S.hp = Math.min(S.hp, m.v); else { S.left = S.hp; S.hp = 0; S.dead = 1; S.by = 'server'; } } }
    if (S.dead && !S.end) S.end = t; if (S.end && t > S.end + 1) break;
    if (t >= blow && !(o.stop && S.hp <= o.stop)) { blow += o.gap; live.pvpHit(A[i++ % A.length], { L: [[v.id, o.dmg || 45]] }, t); }
    if (t >= bite) { bite += o.bite[0] * (0.7 + rnd() * 0.6); if (!v.dead) { const w = o.bite[1]; live.send(v, { t: 'mh', id: mob.id, v: w, k: 'melee' }); if (live.bitten) live.bitten(v, w, 'melee', t); else if (v.hpE != null && !v.down) v.hpE -= w; } }
    if (t >= sip && !S.dead) { sip += o.sip[0]; S.hp = Math.min(200, S.hp + o.sip[1]); }
    if (t >= rep) { rep += 0.1; Q.push([t + o.lag, 's', { f: S.dead, h: Math.max(0, Math.ceil(S.hp)), b: S.b }]); } }
  S.al = A.map(a => JSON.parse(rows[a.cid].data)._sv.al | 0); return S; }
const many = (N, f) => Array.from({ length: N }, (_, i) => bout(f(i + 1)));

test('a fall to quick blows over a slow line names the one who struck, once', () => {
  for (const lag of [0.005, 0.04, 0.1, 0.25]) for (const [gap, n] of [[0.6, 1], [0.12, 1], [0.15, 2]]) for (const S of many(15, seed => ({ seed, lag, gap, n }))) {
    assert.ok(S.dead, 'fell'); assert.equal(S.kills, 1, `lag ${lag}, a blow every ${gap} s by ${n}: ${S.kills} kills`); assert.equal(S.al.filter(a => a < 0).length, 1, 'one pays for it'); }
});

test('one felled by a monster is nobody\'s kill, however many players were striking', () => {
  let mob = 0, player = 0; for (const lag of [0.005, 0.04, 0.1, 0.25]) for (const f of [{ gap: 0.3, dmg: 4, bite: [0.5, 40] }, { gap: 0.3, dmg: 12, bite: [0.7, 40], sip: [0.9, 40] }, { gap: 0.12, dmg: 9, n: 2, bite: [0.4, 25] }]) for (const S of many(60, seed => Object.assign({ seed, lag }, f))) {
    if (S.by === 'mob') { mob++; assert.equal(S.kills, 0, `lag ${lag}: a monster's blow felled it, yet ${S.killer} is named`); assert.ok(S.al.every(a => a === 0)); }
    if (S.by === 'player') { player++; assert.equal(S.kills, 1, `lag ${lag}: a player's blow felled it, nobody is named`); } }
  assert.ok(mob > 200 && player > 20, `both happen: ${mob}, ${player}`);
});

test('drinking potions in the fight: every fall to players alone is counted, none twice', () => {
  for (const lag of [0.04, 0.1]) for (const S of many(60, seed => ({ seed, lag, gap: 0.2, dmg: 30, sip: [0.6, 40] }))) { assert.ok(S.dead); assert.equal(S.kills, 1); }
});

test('a page that tells no count of blows, or a wrong one, is taken at its word as before, and blows long past are not held against it', () => {
  assert.ok(many(15, seed => ({ seed, lag: 0.005, gap: 0.6, old: 1 })).every(S => S.dead && S.kills === 1));
  const live = new Live({ cfg: {}, db: null, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT); const sent = [];
  const p = { hpE: 200, hm: 200, hb: 300, hbT: 100, lvS: 30, ws: { readyState: 1, bufferedAmount: 0, send: s => sent.push(s) } }, hit = (v, t) => { p.hpE -= v; live.struck(p, v, t, null, false); };
  hit(50, 100); live.vit(p, 0, 200, 200, 100.1, 0); assert.equal(p.hpE, 150, 'a report from before the blow gives nothing back'); live.vit(p, 0, 150, 200, 100.2, 50); assert.equal(p.hpE, 150);
  live.vit(p, 0, 190, 200, 100.3, 50); assert.equal(p.hpE, 190, 'a potion counts'); hit(50, 100.4); live.vit(p, 0, 200, 200, 100.5, 50); assert.equal(p.hpE, 150, 'a potion before the blow: both count');
  for (const b of [undefined, NaN, 'x', null, {}, 1e30]) { p.hpE = 150; p.hb = 300; live.vit(p, 0, 200, 200, 100.6, b); assert.equal(p.hpE, 200, String(b)); }
  p.hpE = 150; p.hb = 300; live.vit(p, 0, 160, 200, 100.6, -1e9); assert.equal(p.hpE, 60, 'at most the blows of the last seconds'); live.vit(p, 0, 160, 200, 106, 0); assert.equal(p.hpE, 160, 'and only for those seconds');
  assert.ok(!p.down);
});

test('a shield only their own screen knows of: the server fells nobody who still stands there, and names the striker when they do fall', () => {
  for (const lag of [0.01, 0.1, 0.25]) for (const gap of [0.15, 0.4]) { const L = many(12, seed => ({ seed, lag, gap, dmg: 45, shield: 130 })); assert.ok(L.every(S => S.dead && S.by === 'player' && S.kills === 1), JSON.stringify([lag, gap, L.filter(S => S.by !== 'player' || S.kills !== 1)[0]])); }
});
