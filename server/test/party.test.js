'use strict';
// 파티: who may invite, take in, put out; what is shared of a kill (EXP by level, spoils by lot, 루엔 in equal parts) and what is not (bosses, guild, counts);
// that nothing a client says can put someone into a party or make a share larger; and the question skills on friends ask (bond, allies).
const test = require('node:test');
const assert = require('node:assert');
const { Live } = require('../src/live');
const { Party, RULES } = require('../src/party');
const { Tickets } = require('../src/tickets');
const { Terrain } = require('../src/terrain');
const { Bucket } = require('../src/ratelimit');
const { Ops } = require('../src/ops');
const E = require('../src/econ');

let TER = null; const ter = () => TER || (TER = new Terrain());
const FIELD = [-9504, 5544];
function world() {
  const rows = {}, db = { char: cid => rows[cid] || null, saveChar: (acc, cid, d) => { rows[cid].data = JSON.stringify(d); rows[cid].lv = d.lv; return true; } };
  const live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT);
  const ops = new Ops({ where: null, tickets: live.tickets, R: () => 0.5 }); ops.onParty = (cid, o) => live.tell(cid, o);
  let n = 0;
  const add = (nm, lv, o) => { o = o || {}; const R = live.realm(o.srv || 'draen'), i = ++n, cid = 'c' + i, ch = o.ch || 'knight_m', d = Object.assign({ lv, exp: 0, gold: 0, ch, bag: [], eq: { wpn: { id: 'sw_app', en: 0 } }, _sv: {} }, o.d || {});
    rows[cid] = { cid, acc: 'a' + i, nm, ch, lv, data: JSON.stringify(d), srv: R.id };
    const got = [], p = { id: i, cid, acc: 'a' + i, nm, ch, realm: R, x: FIELD[0] + (o.dx || 0), z: FIELD[1], ap: { pk: 0 }, av: 0, def: { ac: 10, ev: 0, dr: 0 }, hits: new Bucket(100, 100, 0), chat: new Bucket(100, 100, 0), shout: new Bucket(1, 1, 0), seen: new Map(), mseen: new Map(), cell: null,
      ws: { readyState: 1, bufferedAmount: 0, send: s => got.push(JSON.parse(String(s))), close() {} }, hpE: 500, hm: 500, got, d };
    p.jobS = null; live.capSet(p, rows[cid]); R.ps.set(p.id, p); R.place(p); live.all.add(p); live.byName.set(R.id + ':' + nm.toLowerCase(), p); return p; };
  let t = 100; const say = (p, o) => { t += 1; live.party.msg(p, o, t); };
  const pty = (p, k) => p.got.filter(m => m.t === 'pty' && m.k === k).pop();
  const join = (a, b, md) => { say(a, { k: 'inv', n: b.nm, md }); say(b, { k: 'yes', i: pty(b, 'ask').i }); };
  const kill = (p, o) => op(p, 'kill', { k: p.got.filter(m => m.t === 'kill' && !m.used).map(m => { m.used = 1; return Object.assign({ tk: m.tk }, o || {}); }) });
  const op = (p, name, a) => { const c = { cid: p.cid, srv: p.realm.id, pos: [p.x / 100, p.z / 100], nm: p.nm, ch: p.ch, glv: 0, cash: 0 }; return ops.run(name, p.d, a, c); };
  const die = (p, type, o) => live.onKill(p.realm.id, p.cid, Object.assign({ t: type, e: 0, x: FIELD[0] / 100, z: FIELD[1] / 100, id: 1 }, o || {}));
  return { live, ops, rows, add, say, pty, join, kill, op, die, party: live.party, at: () => t, skip: s => { t += s; } };
}
const MOB = Object.keys(E.MT).find(k => { const T = E.MT[k]; return !T.boss && !T.dragon && !(E.GD.RAID || {})[k] && T.lv >= 28 && T.lv <= 32 && T.exp > 300 && !/^pet/.test(k); });

test('inviting: the one who invites leads; only the leader invites; eight at most; one party at a time', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), c = W.add('다다', 30);
  W.join(a, b); const s = W.pty(a, 'st'); assert.equal(s.ld, '가가'); assert.deepEqual(s.L.map(r => r[0]), ['가가', '나나']); assert.equal(W.pty(b, 'st').me, 1); assert.equal(s.md, RULES.loot);
  W.say(b, { k: 'inv', n: '다다' }); assert.equal(W.pty(b, 'err').c, 'lead'); assert.equal(W.pty(c, 'ask'), undefined);
  const d = W.add('라라', 30); W.join(c, d); W.say(a, { k: 'inv', n: '다다' }); assert.equal(W.pty(a, 'err').c, 'taken', 'someone in another party');
  for (let i = 0; i < 6; i++) W.join(a, W.add('마' + i + i, 30)); assert.equal(W.pty(a, 'st').L.length, 8);
  W.add('초과', 30); W.say(a, { k: 'inv', n: '초과' }); assert.equal(W.pty(a, 'err').c, 'full');
  W.say(a, { k: 'inv', n: '없음' }); assert.equal(W.pty(a, 'err').c, 'none'); const e = W.add('혼자', 30); W.say(e, { k: 'inv', n: '혼자' }); assert.equal(W.pty(e, 'err').c, 'self');
  const far = W.add('딴곳', 30, { srv: 'ashveil' }); W.say(e, { k: 'inv', n: '딴곳' }); assert.equal(W.pty(e, 'err').c, 'none', 'another realm'); assert.equal(W.pty(far, 'ask'), undefined);
});

test('nobody is put into a party without their own yes to the invitation they hold', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), c = W.add('다다', 30);
  W.say(a, { k: 'inv', n: '나나' }); const i = W.pty(b, 'ask').i;
  W.say(c, { k: 'yes', i }); assert.equal(W.pty(c, 'err').c, 'late', 'someone else\'s invitation'); W.say(a, { k: 'yes', i }); assert.equal(W.party.of.size, 0, 'the inviter cannot answer for the other');
  W.say(b, { k: 'yes', i: i + 1 }); W.say(b, { k: 'yes' }); assert.equal(W.party.of.size, 0, 'a made-up number');
  W.say(b, { k: 'no', i }); assert.equal(W.pty(a, 'say').c, 'no'); W.say(b, { k: 'yes', i }); assert.equal(W.party.of.size, 0, 'used up by the no');
  W.say(a, { k: 'inv', n: '나나' }); assert.equal(W.pty(a, 'err').c, 'wait', 'five seconds after a no'); W.skip(6); W.say(a, { k: 'inv', n: '나나' }); const j = W.pty(b, 'ask').i; assert.ok(j > i);
  W.skip(RULES.askSec + 1); W.say(b, { k: 'yes', i: j }); assert.equal(W.pty(b, 'err').c, 'late'); assert.equal(W.party.of.size, 0, 'too late');
  W.say(b, { k: 'shut', v: 1 }); W.say(a, { k: 'inv', n: '나나' }); assert.equal(W.pty(a, 'err').c, 'shut');
  W.say(a, { k: 'inv', n: '다다' }); W.party.gone(a, W.at()); a.realm.ps.delete(a.id); W.say(c, { k: 'yes', i: W.pty(c, 'ask').i }); assert.equal(W.pty(c, 'err').c, 'late', 'the inviter has gone');
  for (const m of [{ k: 'constructor' }, { k: '__proto__' }, { k: 'inv', n: { x: 1 } }, { k: 'inv' }, { k: 'kick', n: 5 }, { k: 'mp', v: 'x' }, {}, { k: 'tick' }]) W.say(c, m);
});

test('leaving, putting out, handing over; the next one in line leads; one alone is no party', () => {
  const W = world(), [a, b, c] = ['가가', '나나', '다다'].map(n => W.add(n, 30)); W.join(a, b); W.join(a, c);
  W.say(b, { k: 'kick', n: '다다' }); assert.equal(W.pty(b, 'err').c, 'lead'); assert.equal(W.pty(a, 'st').L.length, 3);
  W.say(a, { k: 'lead', n: '다다' }); assert.equal(W.pty(b, 'st').ld, '다다'); W.say(c, { k: 'lead', n: '가가' }); assert.equal(W.pty(b, 'st').ld, '가가');
  W.say(a, { k: 'out' }); assert.equal(W.pty(a, 'st').L, null); assert.equal(W.pty(b, 'st').ld, '나나', 'the next who came'); assert.deepEqual(W.pty(c, 'st').L.map(r => r[0]), ['나나', '다다']);
  W.say(b, { k: 'kick', n: '나나' }); assert.equal(W.pty(b, 'st').L.length, 2, 'not oneself'); W.say(b, { k: 'kick', n: '다다' }); assert.equal(W.pty(c, 'say').c, 'kicked');
  assert.equal(W.pty(b, 'st').L, null, 'one alone is no party'); assert.equal(W.party.of.size, 0); assert.equal(W.party.all.size, 0);
});

test('a lost connection keeps its place for a while, and comes back to it', () => {
  const W = world(), [a, b, c] = ['가가', '나나', '다다'].map(n => W.add(n, 30)); W.join(a, b); W.join(a, c); const T = W.at();
  W.party.gone(a, T); assert.equal(W.pty(b, 'st').L[0][3], 1, 'shown as away'); W.party.tick(T + RULES.graceSec - 1); assert.equal(W.pty(b, 'st').L.length, 3);
  const a2 = Object.assign({}, a, { id: 99, got: [] }); a2.ws = { readyState: 1, bufferedAmount: 0, send: s => a2.got.push(JSON.parse(String(s))) }; W.party.back(a2);
  assert.equal(W.pty(a2, 'st').ld, '가가', 'still the leader'); assert.equal(W.pty(b, 'st').L[0][4], 99); assert.equal(W.pty(a2, 'ru').max, 8); assert.ok(!('maxAbout' in W.pty(a2, 'ru')));
  W.party.gone(a2, T + 200); W.party.tick(T + 200 + RULES.graceSec + 1); assert.equal(W.pty(b, 'st').ld, '나나'); assert.equal(W.pty(b, 'st').L.length, 2);
  W.party.gone(b, T + 900); W.party.gone(c, T + 900); W.party.tick(T + 2000); assert.equal(W.party.of.size, 0); assert.equal(W.party.all.size, 0, 'nothing is left behind');
});

test('EXP: shared by level among those near and standing, a little more in all for each one; far, fallen or absent ones get none', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), c = W.add('다다', 30, { dx: 100 * (RULES.range + 5) }), d = W.add('라라', 30); W.join(a, b); W.join(a, c); W.join(a, d); d.dead = true;
  const solo = W.add('솔로', 30); W.die(solo, MOB); const one = W.kill(solo).r.k[0].exp; assert.ok(one > 100);
  W.die(a, MOB); assert.equal(c.got.filter(m => m.t === 'kill').length, 0, 'far'); assert.equal(d.got.filter(m => m.t === 'kill').length, 0, 'fallen');
  const x = W.kill(a).r.k[0], y = W.kill(b).r.k[0]; const half = one * (1 + RULES.expBonus) / 2; assert.ok(Math.abs(x.exp - half) <= 1 && Math.abs(y.exp - half) <= 1, `${x.exp} ${y.exp} ~ ${half}`); assert.equal(y.ps, 1); assert.equal(a.d.exp, x.exp); assert.equal(b.d.exp, y.exp);
  assert.equal(a.d.kills, 1); assert.equal(b.d.kills | 0, 0, 'one kill is counted once');
  /* a high level does not pull a low one up */
  const W2 = world(), hi = W2.add('고렙', 60), lo = W2.add('저렙', 10); W2.join(hi, lo); const S = W2.party.split('draen', hi.cid, { x: FIELD[0] / 100, z: FIELD[1] / 100 }).L; assert.ok(S[1].sh < 0.03 && S[0].sh > 0.97); assert.ok(Math.abs(S[0].sh + S[1].sh - 1.04) < 1e-9);
  const W8 = world(), L = Array.from({ length: 8 }, (_, i) => W8.add('팔' + i, 40)); for (let i = 1; i < 8; i++) W8.join(L[0], L[i]); const s8 = W8.party.split('draen', L[3].cid, { x: FIELD[0] / 100, z: FIELD[1] / 100 }).L; assert.equal(s8.length, 8); assert.ok(Math.abs(s8.reduce((q, m) => q + m.sh, 0) - 1.28) < 1e-9);
});

test('a share cannot be made larger, used twice or used by another; the share in the message is not listened to', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), z = W.add('남남', 30); W.join(a, b); W.die(a, MOB);
  const tb = b.got.find(m => m.t === 'kill').tk; assert.equal(W.op(z, 'kill', { k: [{ tk: tb }] }).r.k[0].no, 'ticket');
  const r = W.kill(b, { sh: 100, ps: 0, n: 1, e: 1, pt: { md: 'auto', L: [b.cid] } }).r.k[0]; assert.equal(r.ps, 1); assert.equal(r.drops.length, 0); const e0 = b.d.exp; assert.equal(W.op(b, 'kill', { k: [{ tk: tb }] }).r.k[0].no, 'ticket'); assert.equal(b.d.exp, e0);
});

test('spoils: by lot among those near, 루엔 in equal parts with the odd ones to the one who earned it; each picks up only their own', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), c = W.add('다다', 30); W.join(a, b); W.join(a, c); let seq = [0]; let i = 0;
  const all = { [a.cid]: 0, [b.cid]: 0, [c.cid]: 0 }, gold = { [a.cid]: 0, [b.cid]: 0, [c.cid]: 0 }; let s = 7; W.ops.R = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
  for (let k = 0; k < 400; k++) { W.die(a, MOB); a.d._sv = {}; const x = W.kill(a).r.k[0]; b.got.length = b.got.length; const P = [[a, x.drops]]; for (const q of [b, c]) { for (const m of q.got.filter(m => m.t === 'pg')) P.push([q, m.L]); q.got = q.got.filter(m => m.t !== 'pg' && m.t !== 'kill'); q.ws.send = v => q.got.push(JSON.parse(String(v))); }
    const g = P.map(([q, L]) => (L.find(d => d.id === 'gold') || { n: 0 }).n); if (g[0]) { assert.equal(g.length, 3, '루엔 goes to all three'); assert.ok(g[0] - g[1] < 3 && g[0] >= g[1] && g[1] === g[2]); }
    for (const [q, L] of P) for (const d of L) if (d.id === 'gold') gold[q.cid] += d.n; else all[q.cid]++;
    if (k === 0 || P[1]) { const m = P[1] && P[1][1][0]; if (m && i++ < 3) { assert.equal(W.op(a, 'pick', { d: [m.d] }).r.got[0].no, 'gone', 'not another\'s'); const o = P[1][0], g0 = o.d.gold, w = W.op(o, 'pick', { d: [m.d] }).r.got[0]; assert.equal(w.id, m.id); if (m.id === 'gold') assert.equal(o.d.gold - g0, m.n); assert.equal(W.op(o, 'pick', { d: [m.d] }).r.got[0].no, 'gone'); } } }
  const T = Object.values(all), n = T.reduce((x, y) => x + y, 0); assert.ok(n > 60, 'things fell: ' + n); for (const v of T) assert.ok(v > n / 3 * 0.6 && v < n / 3 * 1.4, JSON.stringify(all)); assert.ok(i > 0);
});

test('a party that agreed so leaves the spoils to the one who did the most; the choice is made before the party and holds', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), c = W.add('다다', 30); W.join(a, b, 'free'); assert.equal(W.pty(b, 'st').md, 'free'); W.join(a, c, 'auto'); assert.equal(W.pty(c, 'st').md, 'free', 'not changed afterwards');
  let s = 5; W.ops.R = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; }; let n = 0; for (let k = 0; k < 40; k++) { W.die(b, MOB); n += W.kill(b).r.k[0].drops.length; } assert.ok(n > 0); assert.equal(a.got.filter(m => m.t === 'pg').length + c.got.filter(m => m.t === 'pg').length, 0);
});

test('spoils go only to those still in the world', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30); W.join(a, b); W.die(a, MOB); W.live.all.delete(b); let s = 5; W.ops.R = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
  assert.deepEqual(W.ops.sharers({ pt: { md: 'auto', L: [a.cid, b.cid] } }, { cid: a.cid }), [a.cid]); W.kill(a); assert.equal(b.got.filter(m => m.t === 'pg').length, 0);
});

test('a boss is as before: each by their own part, nothing shared, and a party is no larger crowd', () => {
  const W = world(), a = W.add('가가', 60), b = W.add('나나', 60); W.join(a, b); W.live.onKill('draen', a.cid, { t: 'boss', e: 0, x: FIELD[0] / 100, z: FIELD[1] / 100, id: 5, rd: 1, kid: 'k', top: a.cid });
  assert.equal(a.got.filter(m => m.t === 'kill').length, 1); assert.equal(b.got.filter(m => m.t === 'kill').length, 0); const tk = [...W.live.tickets.m.values()][0]; assert.equal(tk.sh, undefined); assert.equal(tk.pt, undefined);
});

test('a party\'s blows count together against others: the kill is theirs, and in it the one who did the most earns it', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), z = W.add('남남', 30); W.join(a, b); const won = []; const w = W.live.realm('draen').wild; w.ticket = cid => won.push(cid);
  const mob = by => ({ dead: 0, mv: 0, by: new Map(by), T: E.MT[MOB], type: MOB, x: 0, z: 0, site: null, id: 1 });
  w.kill(mob([[a.cid, 30], [b.cid, 31], [z.cid, 39]])); w.kill(mob([[a.cid, 20], [b.cid, 10], [z.cid, 70]])); w.kill(mob([[z.cid, 5]])); assert.deepEqual(won, [b.cid, z.cid, z.cid]);
});

test('one party never fights itself; party chat reaches the party alone', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), z = W.add('남남', 30); assert.equal(W.live.pvpNo(a, b, 100), null); W.join(a, b); assert.equal(W.live.pvpNo(a, b, 100), 'party'); assert.equal(W.live.pvpNo(a, z, 100), null);
  W.live.chat(a, { c: 3, m: '모이세요' }, 200); assert.equal(b.got.pop().m, '모이세요'); assert.equal(a.got.pop().c, 3); assert.equal(z.got.filter(m => m.t === 'chat').length, 0);
  W.live.chat(z, { c: 3, m: '나도' }, 200); assert.equal(z.got.pop().c, 'no_party'); assert.equal(a.got.filter(m => m.t === 'chat').length, 0);
});

test('what members see of each other: health, MP, place - and only what changed', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30); W.join(a, b); b.hpE = 125; W.say(b, { k: 'mp', v: 40 }); a.got.length = 0; W.party.tick(500); let v = W.pty(a, 'v'); assert.deepEqual(v.L, [[1, 25, 40, 0, Math.round(b.x / 100), Math.round(b.z / 100)]]);
  a.got.length = 0; W.party.tick(501); assert.equal(a.got.length, 0, 'nothing changed: nothing sent'); b.dead = true; W.party.tick(502); v = W.pty(a, 'v'); assert.deepEqual(v.L[0].slice(0, 4), [1, 0, 40, 1]);
  W.say(b, { k: 'mp', v: 1e9 }); assert.equal(b.mpP, 100); b.lvS = 31; W.party.tick(503); assert.equal(W.pty(a, 'st').L[1][2], 31, 'a new level is told');
});

test('bond and allies: party, guild, on the screen, standing - in one question', () => {
  const W = world(), a = W.add('가가', 30), b = W.add('나나', 30), g = W.add('길길', 30), z = W.add('남남', 30), far = W.add('먼먼', 30, { dx: 3000 }), down = W.add('눕눕', 30); W.join(a, b); W.join(a, far); W.join(a, down); down.down = 1;
  W.live.gidOf = c => c === a.cid || c === g.cid ? 7 : c === z.cid ? 8 : 0;
  assert.deepEqual(W.party.bond(a, b), { self: false, party: true, guild: false, dist: 0, seen: true, up: true }); assert.equal(W.party.bond(a, g).guild, true); assert.equal(W.party.bond(a, g).party, false);
  const f = W.party.bond(a, far); assert.equal(f.party, true); assert.equal(f.seen, false); assert.equal(f.dist, 30); assert.equal(W.party.bond(a, down).up, false); const n = W.party.bond(a, z); assert.ok(!n.party && !n.guild); assert.equal(W.party.bond(a, null).party, false); assert.equal(W.party.bond(b, z).guild, false, 'both without a guild are not one guild');
  const N = L => L.map(p => p.nm).sort().join(); assert.equal(N(W.party.allies(a)), '가가,길길,나나'); assert.equal(N(W.party.allies(a, { self: false, guild: false })), '나나'); assert.equal(N(W.party.allies(a, { party: false })), '가가,길길'); assert.equal(N(W.party.allies(z)), '남남');
  /* a skill with a reach of its own; one who is both in the party and in the guild comes once */
  W.live.gidOf = c => c === z.cid ? 8 : 7; z.x = a.x + 100; b.x = a.x + 1700; g.x = a.x + 1900; for (const p of [z, b, g]) p.realm.place(p); assert.equal(N(W.party.allies(a, { r: 18 })), '가가,나나'); assert.equal(N(W.party.allies(a, { r: 31 })), '가가,길길,나나,먼먼');
  assert.equal(W.party.kin(a, b), 'party'); assert.equal(W.party.kin(a, g), 'guild'); assert.equal(W.party.kin(a, z), ''); assert.equal(W.party.kin(a, a), ''); assert.equal(W.party.kin(a, null), '');
});

test('a character that waits to be deleted keeps no place in a party, whether it is led out of the world or left it a moment before', () => {
  const W = world(), [a, b, c, d] = ['가가', '나나', '다다', '라라'].map(n => W.add(n, 30)); W.join(a, b); W.join(a, c); const { CharDel } = require('../src/chardel'), was = [];
  const cd = new CharDel({ db: { setDel: (acc, cid, at) => was.push([cid, at]) }, live: W.live, now: () => 1e12 }); W.live.byAcc.set('a1', a); [a, b, c, d].forEach((p, i) => { p.sl = i; p.sn = new Int32Array(64); });
  cd.ask('a1', { cid: a.cid, del_at: 0 }); assert.equal(was[0][0], a.cid); assert.equal(W.party.of.has(a.cid), false, 'led out: no waiting for graceSec'); assert.equal(W.pty(b, 'st').ld, '나나', 'the next one leads'); assert.deepEqual(W.pty(c, 'st').L.map(r => r[0]), ['나나', '다다']);
  W.party.gone(c, W.at()); W.live.all.delete(c); assert.equal(W.pty(b, 'st').L.length, 2, 'only away: the place waits'); cd.ask('a3', { cid: c.cid, del_at: 0 }); assert.equal(W.pty(b, 'st').L, null, 'one alone is no party'); assert.equal(W.party.of.size, 0); assert.equal(W.party.all.size, 0);
  W.say(b, { k: 'inv', n: '라라' }); cd.ask('a4', { cid: d.cid, del_at: 0 }); assert.equal(W.party.asks.size, 0, 'nor an invitation');
});

test('potions fall for a party as for one alone: as many in all, by lot among those near; the 마나 물약 goes into the bag of the one it fell to', () => {
  const T = Object.keys(E.MT).find(k => E.MT[k].name === '산호 골렘' && (E.GD.DROP[k] || [0, 1, []])[2].some(r => r[0] === 'pm')); assert.ok(T); const C = E.GD.DROP[T][2].find(r => r[0] === 'pm')[1];
  const seeded = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, N = 10000;
  const run = names => { const W = world(), P = names.map(n => W.add(n, 43)), got = P.map(() => 0); let first = null; for (const q of P.slice(1)) W.join(P[0], q); W.ops.R = seeded(11);
    for (let k = 0; k < N; k++) { W.die(P[0], T); P[0].d._sv = {}; const L = [W.kill(P[0]).r.k[0].drops]; for (const q of P.slice(1)) { L.push(q.got.filter(m => m.t === 'pg').flatMap(m => m.L)); q.got.length = 0; }
      L.forEach((D, i) => { for (const d of D) if (d.id === 'pm') { got[i] += d.n; if (i && !first) { first = 1; const o = P[i]; assert.equal(E.have(o.d, 'pm'), 0); W.op(o, 'pick', { d: [d.d] }); assert.equal(E.have(o.d, 'pm'), d.n); assert.equal(E.have(P[0].d, 'pm'), 0); } } }); }
    return got; };
  const one = run(['혼자'])[0], G = run(['가가', '나나', '다다']), all = G.reduce((a, b) => a + b, 0); assert.ok(Math.abs(one / N - C) < C * 0.2, String(one)); assert.ok(Math.abs(all / N - C) < C * 0.2, String(G)); for (const g of G) assert.ok(g > all / 3 * 0.7 && g < all / 3 * 1.3, String(G));
});
