'use strict';
// The realm's monsters, run by the server (stage 3). Ported from rpg/index.html: spawn sites (sfTown / sfCell / sfRoom /
// bossSites, the same hashes, so a site is where the offline game puts it), the monster AI (updateMobs: idle, wander,
// chase, attack, home), the hit and damage rolls of a monster's attack (mobHitChance / mobAttack / mobSpell).
// Players' hits are bounded here (reach, rate, size) and take the monster's HP; when it dies, the player who did the most
// damage gets a kill ticket that the kill op turns into EXP and drops.
// Only sites near players are awake: they spawn as someone comes near and a calm monster left alone long enough goes away.
const { GD, ELEM } = require('./econ');
const { bossAt } = require('./bosstime'), RG = require('./regen'), TC = require('./tech'), { REGION } = require('./region');
const MT = GD.MT, MIX = GD.SPAWN_MIX || {}, BR = GD.BOSS_RULE || { on: 1, cave: 25, field: 40, mend: 0.1, of: {} };   // BR: on: whether bosses keep to their lairs at all (far 0: this one does not); how far from its lair a boss goes (metres; of: one boss's own), and what part of its health it gets back a second on the way home
const CROWD_R = 40, CROWD_ACT = 30, MORE = { young: 'young', wolves: 'boar', grey: 'gspider' };   /* the first hunting grounds: one more of these at every hearth of their ground (ten people start there at once) */
const HUT = 20;   // seconds a struck monster keeps coming from far away (60 m, not 24)
const BORN = 3;   // seconds a boss of many does nothing after it has come
const FGT = 10;   // seconds after the last blow, given or taken, before a monster may mend: nothing heals in the middle of a fight (bosses keep their own rule: raid)
// Everything here goes by the small map, which is the same for everybody: monsters are there within X, Z (metres to either side) of a player, whatever they look at the game on. They come back only within that and
// out of everybody's screen (SZ up and down, the same for all; to the sides each one's own half, p.sx: what the page says, SX when it says nothing or less, SXM at most), and those that nobody is within FX, FZ of go: a monster after AWAY seconds, an animal after AWAYA. PLACE: how far from its site one is born.
// Animals are shown only AX, AZ around a player (a little over the screen; on a wide one a metre beyond its edge). The page has the same numbers (index.html: SF)
const SF = { C: 16, X: 42, Z: 54, SX: 26, SXM: 37, SZ: 31, FX: 52, FZ: 64, AX: 34, AZ: 39, NEAR: 9, PLACE: 8, AWAY: 180, AWAYA: 20, COOL: 3, CORPSE: 6, MEAN: 1.35 };
// Round a hunter (someone who struck a monster in the last CROWD_ACT seconds) with fewer than N living monsters within R metres, a place on somebody's screen whose rest is over fills up all the same: its monster is
// born beside the screen, on the side the hunter heads for first, and walks to its place (scan: enter). OF: a ground with a number of its own, 0: none there. GAP: seconds between two that come in for hunters standing together, on the grounds that have one. Places, rests and shares stay as they are, and a crowd shortens no rest here (full: the whole of it). OUT: metres beyond the screen's edge,
// NEAR: no place closer to the hunter than this, STOP: one walking past a hunter of another place this near stays where it is, TRY: places looked at in one scan for one hunter, ALL: for all of them together; who found none looks again after WAIT seconds
const FILL = { N: 4, OF: { '해안 모래밭 (1)': 1, '해안 모래밭 (2)': 1, '하르벤 앞들': 0 }, GAP: { '해안 모래밭 (2)': 15, '하르벤 들길': 6 }, R: 30, OUT: 1.5, NEAR: 6, STOP: 16, TRY: 3, WAIT: 2, ALL: 15 };
const FLOCK = { R: 15, BACK: 180, MORE: 120, W: 12 };   // an animal is back after BACK to BACK + MORE seconds, within R metres of the middle of its flock and close to those of it that live; places of one kind in a row and within W metres are a flock
const WX = 70, WZ = 82, SLEEP = 0.62, SLOW = 4, DIRX = [0, 1, 1, 1, 0, -1, -1, -1].map((v, i) => Math.sin(i * Math.PI / 4)), DIRZ = [0, 1, 1, 1, 0, -1, -1, -1].map((v, i) => Math.cos(i * Math.PI / 4));
const A = { idle: 0, walk: 1, atk: 2, dead: 3 };
// the dragon's attacks (dragonPick / dragonHit in the client): roar first, then bite, claw, tail sweep or fire breath; sent as anim codes 4-7
const AV = { skill: 4, breath: 5, claw: 6, tail: 7, hook: 8, pull: 9, open: 10, slam: 11, rest: 12 }, DRJ = { fwd: 3.0, sd: 0.45, yaw: 0.45, wash: 3.4, u0: 0.42, u1: 0.84 }, HS = 1.625;
const sfH = (a, b, c) => { let h = Math.imul(a | 0, 374761393) ^ Math.imul(b | 0, 668265263) ^ Math.imul(c | 0, 1274126177); h = Math.imul(h ^ (h >>> 13), 1103515245); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
function sfRich(x, z) { const L = 48, fx = x / L, fz = z / L, i = Math.floor(fx), j = Math.floor(fz), sm = t => t * t * (3 - 2 * t), u = sm(fx - i), v = sm(fz - j), a = sfH(i, j, 7), b = sfH(i + 1, j, 7), c = sfH(i, j + 1, 7), d = sfH(i + 1, j + 1, 7), n = (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v; return n < 0.36 ? 0.4 : n < 0.6 ? 1 : n < 0.72 ? 2 : 3; }
const dirOf = (dx, dz) => ((Math.round(Math.atan2(dx, dz) / (Math.PI / 4)) % 8) + 8) % 8;
const dice = (n, s, R) => { let t = 0; for (let i = 0; i < n; i++) t += 1 + Math.floor(R() * s); return t; };
const chance = v => Math.max(0.05, Math.min(0.95, v));
// MR dodges at most 40 points of a spell or a debuff (the client's mrEv / dbChance)
const mrEv = mr => Math.min(0.4, Math.max(0, mr || 0) * 0.006), dbChance = (mlv, plv, mr) => Math.max(0.05, Math.min(0.95, 0.5 + (mlv - plv) * 0.02 - mrEv(mr)));
const MDB = GD.MDB || {}, DB_CD = GD.DB_CD || 12;

// what a debuff makes a body look like, one bit each, as the client's AF. LKC: those only the attacker's client knows - the kind of a stun (frozen in ice) or of what holds it by the feet
// (a trap, roots; neither: chains), and LKD, what it counts itself: fire, poison, bleeding
const HOLD = [6, 10, 0.5], HOLDB = [1.5, 5, 4];   // see held
function heldFor(m, now, L, H, ice) { const on = now < m.hdE; if (!(now < m.hdF)) m.hdU = 0; const s = on ? m.hdE : now, e = Math.min(now + L, s + H[ice && (on || !m.hdU) ? 1 : 0] - m.hdU); if (e - now < 0.05) return 0; if (e > s) { m.hdU += e - s; m.hdE = e; m.hdF = e + m.hdU * H[2]; } return e - now; }
const LK = { stun: 1, slow: 2, root: 4, burn: 8, poison: 16, bleed: 32, ice: 64, trap: 128, curse: 256, vine: 512 }, LKD = [LK.burn, LK.poison, LK.bleed], LKC = LK.burn | LK.poison | LK.bleed | LK.ice | LK.trap | LK.vine;
// 동물 (MT ani): run: seconds it runs after a blow, far: no farther than this from its place, calm: its pace when it strolls, turns: the ways it tries, off the one straight away from who struck it
const ANI = { run: 5, far: 20, calm: 0.5, turns: [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.3, -2.3] };
const LOWG = 5;   // a ground is low for a monster when the highest level it is for (world.json hi) is more than this below the monster's own
const TNF = 12;   // a knight's blow on a boss counts for the taunt this many seconds
// those after the same one stand round it, not in one another. D: looked at within this many metres. W: half the width of a body, at least. EV: seconds between two looks. LEN: metres of the ring to share out, FIT: with more of them they stand closer. MAX: so many find a place, more than that press in as they can.
// Each comes in to its own place on the ring from which it strikes, the first come keeps the place it has; a blow is never put off for it - one that already stands in reach steps aside only while it recovers.
const RING = { D: 7, W: 0.42, K: 1.25, EV: 0.25, LEN: 7, FIT: [1, 0.75, 0.55], MAX: 16, STEP: 0.16 };
class Wild {
  // T: Terrain · opts: { R (random), now (ms clock), ticket(cid, kill) }
  constructor(T, o = {}) { RG.name(T.world && T.world.zones);
    this.T = T; this.R = o.R || Math.random; this.now = o.now || Date.now; this.salt = o.salt === undefined ? String(Math.random()) : o.salt; this.bossT = o.bossT || null; this.openT = o.openT || 0;   /* bossT: Map type -> when it was last killed (ms), from before a restart */ this.onBossDown = o.onBossDown || null; this.onWon = o.onWon || null; this.drag = o.drag || null;   /* 출몰 분을 화면 쪽 계산으로 미리 알 수 없게 */ this.ticket = o.ticket || (() => null); this.onBoss = o.onBoss || null; this.town = o.town || (() => false); this.side = o.side || null; this.clan = o.clan || null;   /* side(cid): whose damage counts together (a party); clan(cid): the guild (0: none), for a boss */
    this.cells = new Map(); this.rest = new Map(); this.fixed = []; this.mobs = new Map(); this.nid = 1; this.fsl = []; this.nsl = 0; this.scanT = 0; this.sn = 0; this.hn = new Map(); this.ho = new Map(); this.rgN = 0; this.ev = [];   /* ev: [monster, message]: what a boss is about to do, for those who see it (tech.js) */
    const S2 = T.world.spawn || T.town.spawn || {};   /* world.spawn: the places of the monsters round a town that is gone */
    for (const k of Object.keys(MIX)) (S2[k] || []).forEach((h, i) => { const r = sfRich(h[0], h[1]), n = r < 1 ? 1 : r === 1 ? 2 : r === 2 ? 3 : 4;
      for (let q = 0; q < n; q++) { const a = sfH(i, q, k.length * 31 + 11) * 6.283, d = q ? 1.5 + sfH(i, q, 13) * 2 : 0; this.fixed.push({ x: h[0] + Math.cos(a) * d, z: h[1] + Math.sin(a) * d, type: MIX[k][(i + q * 3) % MIX[k].length], ready: 0, mob: null, k: `t:${k}:${i}:${q}`, jit: 1 }); }
      if (MORE[k] && MT[MORE[k]]) { const a = sfH(i, 9, k.length * 31 + 17) * 6.283; this.fixed.push({ x: h[0] + Math.cos(a) * 3.2, z: h[1] + Math.sin(a) * 3.2, type: MORE[k], ready: 0, mob: null, k: `t:${k}:${i}:x`, jit: 1 }); } });
    /* killed before the restart: not back until its next appearance. Never killed in this realm: its first appearance after the realm opened - a new server does not
       start with every boss already standing there; once that hour has come it stays until killed, restarts or not */
    const back = type => { const t = (this.bossT && this.bossT.get(type)) || this.openT; return t ? bossAt(type, t, 1, this.salt) / 1000 : 0; };
    if (S2.boss && MT.boss) this.fixed.push({ x: S2.boss[0], z: S2.boss[1], type: 'boss', ready: back('boss'), mob: null, k: 'tboss', boss: 1, jit: 1 });
    for (const [type, x, z] of T.world.bosses || GD.BOSS_AT || []) /* world.json "bosses": those that stand in this world */ if (MT[type] && !(T.lockLv > 0 && (MT[type].lv0 || MT[type].lv) >= T.lockLv)) this.fixed.push({ x, z, type, ready: back(type), mob: null, k: 'boss:' + type, boss: 1 });
  }
  // ---- spawn sites (sfCell + sfRoom): up to 20 per 16 m cell, as many as the zone's density and the ground's richness ask
  room(x, z) { const T = this.T; if (T.blocked(x, z, 0.55)) return false; const N = 33, H = 16, ok = new Int8Array(N * N), q = [H * N + H]; ok[H * N + H] = 1; let n = 0;
    const wb = (X, Z) => T.solid(X, Z), fr = (i, j) => { const X = x + (i - H) * 0.5, Z = z + (j - H) * 0.5; return !wb(X, Z) && !wb(X + 0.5, Z) && !wb(X - 0.5, Z) && !wb(X, Z + 0.5) && !wb(X, Z - 0.5); };
    while (q.length) { const c = q.pop(), i = c % N, j = (c / N) | 0; n++; if (n >= 300 || i === 0 || j === 0 || i === N - 1 || j === N - 1) return true;
      for (const [a, b] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) { const e = b * N + a; if (ok[e]) continue; ok[e] = 1; if (fr(a, b)) q.push(e); } }
    return false; }
  // the animals that live beside the monsters of the grounds: world.json "fauna" [[kind, x, z]..], a place for each (tools/world/fauna.py). They are no part of a ground's draw, its crowd or its numbers.
  // One that was killed is back somewhere else round the middle of its flock (F). Their places are made once and kept: a square thrown away does not forget them
  fauna(key) { if (!this.fa) { this.fa = new Map(); let F = null; (this.T.world.fauna || []).forEach((f, i) => { if (!MT[f[0]]) return; const k = Math.floor(f[1] / SF.C) + ',' + Math.floor(f[2] / SF.C); if (!F || F.type !== f[0] || Math.hypot(F.L[0].x - f[1], F.L[0].z - f[2]) > FLOCK.W) F = { type: f[0], L: [] };
        const s = { x: f[1], z: f[2], type: f[0], ready: 0, mob: null, k: 'f' + i, fa: 1, F, at: null, moved: 0, miss: 0 }; F.L.push(s); let L = this.fa.get(k); if (!L) this.fa.set(k, L = []); L.push(s); }); } return this.fa.get(key) || []; }
  cell(cx, cz) {
    const key = cx + ',' + cz; let c = this.cells.get(key); if (c) { c.u = this.sn; return c; } const C = SF.C, T = this.T; c = { cx, cz, s: [], u: this.sn };
    if (T.red((cx + 0.5) * C, (cz + 0.5) * C) >= 0) { const rich = sfRich((cx + 0.5) * C, (cz + 0.5) * C);
      for (let q = 0; q < 20; q++) { const x = (cx + sfH(cx, cz, q * 2 + 1)) * C, z = (cz + sfH(cx, cz, q * 2 + 2)) * C, r = T.red(x, z); if (r < 0 || (r & (x > 6000 ? 1 : 3))) continue;
        const Z = T.zoneAt(x, z); if (!Z || !Z.m || Z.lk || Z.at || T.inOld(x, z, -12)) continue;   /* a closed ground has no monsters */
        const want = 2 * C * C / (Z.k === 4 ? 80 : 375) * rich * (Z.mo || 1) / SF.MEAN;   /* mo: a ground that holds more (or fewer) than others. The page's sfCell has the same sum */
        if (q >= Math.floor(want) + (sfH(cx, cz, 99) < want % 1 ? 1 : 0)) continue; if (!this.room(x, z)) continue;
        const id = key + ':' + q; c.s.push({ x, z, Z, type: null, ready: this.rest.get(id) || 0, mob: null, k: id }); } }   /* Z: its ground. Who stands there is drawn when one is born (born) */
    for (const Z of this.listed()) for (const [x, z, i] of REGION.places(Z, C).get(key) || []) { const id = Z.n + ':' + i; c.s.push({ x, z, Z, type: null, ready: this.rest.get(id) || 0, mob: null, k: id, at: 1 }); }   /* a ground with places of its own (rpg/region.js). The page's sfCell has the same */
    for (const s of this.fauna(key)) c.s.push(s);
    this.cells.set(key, c); return c;
  }
  listed() { return this.lz || (this.lz = this.T.world.zones.filter(Z => Z.at && !Z.lk)); }   /* the grounds whose places are listed one by one */
  free(x, z) { for (let k = 0; k < 40 && this.T.blocked(x, z, 0.5); k++) { x += (this.R() - 0.5) * 1.5; z += (this.R() - 0.5) * 1.5; } return [x, z]; }
  // may one be born here now? Out of everybody's screen. fill: for those who have just arrived themselves (p.fillT) it is enough that it is not right beside them; the others who are there see nothing come
  clear(x, z, fill) { return (!fill || this.nearD(x, z, SF.NEAR) >= SF.NEAR) && !this.inView(x, z, fill ? this.now() / 1000 : 0); }
  // how many that attack first live in this 16 m square already
  fierce(x, z) { const C = SF.C, i = Math.floor(x / C), j = Math.floor(z / C); let n = 0; for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) { const c = this.cells.get((i + a) + ',' + (j + b)); if (c) for (const s of c.s) { const m = s.mob; if (m && !m.dead && m.T.aggro && !s.fa && Math.floor(m.born[0] / C) === i && Math.floor(m.born[1] / C) === j) n++; } } return n; }
  // a place of a hunting ground: [kind, x, z] of who is born there this time. Anywhere within PLACE metres on the same ground with room round it, or on the place itself. The kind is drawn (regen.js);
  // none that attacks first stands near a gate (the world's "calm": [[x, z, r]..]) and only one in a 16 m square, so that a few come at once, never a pack: then it is drawn again among the calm ones
  born(s, fill, any) { const T = this.T, R = this.R, Z = s.Z, in_ = s.x > 6000 ? 1 : 3, up = Z.rise ? (X, Y) => this.near3(X, Y, fill) : null; let x = s.x, z = s.z, ok = !up;
    for (let k = 0; k < 6; k++) { const a = R() * 6.2832, d = SF.PLACE * Math.sqrt(R()), X = s.x + Math.cos(a) * d, Y = s.z + Math.sin(a) * d, r = T.red(X, Y); if (r < 0 || (r & in_) || T.zoneAt(X, Y) !== Z || T.inOld(X, Y, -12) || !(up ? up(X, Y) : any || this.clear(X, Y, fill)) || !this.room(X, Y) || s.at && !T.clearLine(s.x, s.z, X, Y, 0.3)) continue; x = X; z = Y; ok = true; break; }
    if (!ok && !up(x, z)) return null; const L = RG.lists(Z), sh = RG.shares(); let t = RG.draw(L, sh, R()); if (t && MT[t].aggro && RG.calm(L, sh) && ((T.world.calm || []).some(p => Math.hypot(p[0] - x, p[1] - z) < p[2]) || this.fierce(x, z))) t = RG.draw(L, sh, R(), k => !MT[k].aggro);
    return t && [t, x, z]; }
  // on a floor under the ground (REGION.RISE) one comes up also where people see it: far enough from everybody, not where another stands, and beside one person only one every so often. Those who arrive find them there, none right beside them
  near3(x, z, fill) { const now = this.now() / 1000, Q = REGION.RISE; if (fill && this.nearD(x, z, SF.NEAR) < SF.NEAR) return false; for (const q of this.around(x, z, Q.R)) { const d = Math.hypot(q.x / 100 - x, q.z / 100 - z); if (d < Q.FAR || d < Q.R && !q.pet && now < (q.riT || 0)) return false; }
    const g = this.squares(), C = 32; for (let i = Math.floor((x - 1.2) / C); i <= Math.floor((x + 1.2) / C); i++) for (let j = Math.floor((z - 1.2) / C); j <= Math.floor((z + 1.2) / C); j++) for (const m of g.get(i * 65536 + j) || []) if (!m.dead && !m.gone && Math.hypot(m.x - x, m.z - z) < 1.2) return false; return true; }
  rise(m, x, z) { const now = this.now() / 1000, Q = REGION.RISE; for (const q of this.around(x, z, Q.R)) if (!q.pet && Math.hypot(q.x / 100 - x, q.z / 100 - z) < Q.R) q.riT = now + Q.GAP; if (this.inView(x, z, now)) { m.up = Q.T + Q.W; m.mv++; }
    const k = Math.floor(x / 32) * 65536 + Math.floor(z / 32), g = this.squares(), c = g.get(k); if (c) c.push(m); else g.set(k, [m]); }   /* up: how long it still does nothing; the first of it (over W) it is only coming up */
  // an animal: where it was, or - after it was killed - a new place round the middle of its flock, beside one of it that lives. Null: no such place out of sight now
  graze(s, fill) { if (!s.moved) return !s.at ? [s.x, s.z] : this.clear(s.at[0], s.at[1], fill) ? s.at : null; const T = this.T, R = this.R, F = s.F, Z = T.zoneAt(s.x, s.z), tn = this.town(s.x, s.z); let cx = 0, cz = 0; for (const q of F.L) { cx += q.x / F.L.length; cz += q.z / F.L.length; }
    const kin = F.L.filter(q => q !== s && q.mob && !q.mob.dead);
    for (let k = 0; k < 12; k++) { const b = kin.length && k < 9 ? kin[Math.floor(R() * kin.length)].mob.born : null, a = R() * 6.2832, d = b ? 1.5 + 4.5 * R() : FLOCK.R * Math.sqrt(R()), x = (b ? b[0] : cx) + Math.cos(a) * d, z = (b ? b[1] : cz) + Math.sin(a) * d, r = T.red(x, z);
      if (r < 0 || (r & 3) || Math.hypot(x - cx, z - cz) > FLOCK.R || T.zoneAt(x, z) !== Z || (!tn && this.town(x, z)) || !this.clear(x, z, fill) || !this.room(x, z)) continue; s.at = [x, z]; s.moved = 0; return s.at; }
    if (++s.miss < 20) return null; s.at = null; s.moved = s.miss = 0; return [s.x, s.z]; }   /* no such place time after time: where it was at first */
  // fill: somebody has just arrived there. Returns null when there is no place for it now
  spawn(s, chase, fill, way) {   /* way(x, z): where it comes in from, for a place that is on somebody's screen (enter) */
    let type = s.type, x, z, w = null; if (s.Z) { const b = this.born(s, fill, way); if (b && way && !(w = way(b[1], b[2]))) return null; if (!b) return null; [type, x, z] = b; } else if (s.fa) { const b = this.graze(s, fill); if (!b) return null; [x, z] = b; } else [x, z] = s.jit ? this.free(s.x, s.z) : [s.x, s.z];
    const T = MT[type], R = this.R, rd = (GD.RAID || {})[type] || null, hp = rd ? rd.hp : T.hp;
    const m = { id: this.nid++, sl: this.fsl.length ? this.fsl.pop() : this.nsl++, np: null, q: 0, off: 0, lag: 0, type, T, dm: 1, x, z, home: [x, z], born: [x, z], d: Math.floor(R() * 8), a: A.idle, aT: 0, hp, max: hp, r: 0.38 * (T.sc || 1), lv: T.lv,
      st: 'idle', wait: 1 + R() * 3, wt: null, cool: 0, tgt: null, seek: 0, by: new Map(), dead: 0, site: s, awayT: 0, stun: 0, slow: 0, path: null, pathT: 0, losT: 0, seeT: 0, mv: 1, hitDone: 0, av: null, root: 0, pcT: 0 };
    if (w) { m.x = w[0]; m.z = w[1]; m.st = 'home'; m.inn = 1; }   /* inn: still walking in */
    if (rd) { m.raid = rd; m.dm = rd.dm; m.rb = new Map(); m.cbT = 0; m.lastT = 0; m.rT = 0; m.swT = 0; m.enr = 0; m.ret = 0; const Z = this.T.zoneAt(x, z); m.far = !BR.on ? 0 : (BR.of || {})[type] || (Z && Z.k === 4 ? BR.cave : BR.field); }   /* a boss is a fight for many (raidOf in the game's table) */
    if (rd && s.boss) { m.cool = BORN; m.seeT = m.swT = this.now() / 1000 + BORN; }   /* those beside it have a moment to step back: until then it heeds nobody by itself and strikes nobody */
    s.mob = m; this.mobs.set(m.id, m); if (s.Z && s.Z.rise || s.boss && this.pg) this.rise(m, x, z); if (s.boss && this.onBoss) this.onBoss(s.type, 'spawn'); return m;
  }
  // ---- who is where, in 16 m squares, rebuilt each tick: a crowd in one place must not cost players x monsters
  grid(ps) { const g = new Map(), C = SF.C; let i = 0; for (const q of ps) { q._i = i++; const k = Math.floor(q.x / 100 / C) * 65536 + Math.floor(q.z / 100 / C); let L = g.get(k); if (!L) g.set(k, L = []); L.push(q); } this.pg = g; this.pset = new Set(ps); }
  // the players within r of a point, in the order they stand in ps (so choices among them stay as they were)
  // a crowded ground fills up again faster: 1 for one hunter (nothing changes alone), then shorter with each one more within CROWD_R, down to a fifth.
  // The rate rises slower than the head count, so nobody earns more than alone - they only wait less.
  // On every hunting ground, whatever is born there (s.Z; never the animals or a boss), and only hunters who are really at it count: someone who struck a monster in the last CROWD_ACT seconds (walking does not count:
  // a macro can walk), one per account - a row of second characters parked or marched about on the ground speeds nothing up. Addresses are not looked at: a PC room is many people.
  crowd(x, z, s) { if (s && !s.Z) return 1;
    const now = this.now() / 1000, A = new Set(); let n = 0;
    for (const q of this.around(x, z, CROWD_R)) { if (q.dead || q.pet || now - (q.actT || -1e9) > CROWD_ACT || Math.hypot(q.x / 100 - x, q.z / 100 - z) >= CROWD_R) continue;
      const a = q.acc || q.cid; if (A.has(a)) continue; A.add(a); n++; }
    return Math.max(0.2, 1 / (1 + 0.6 * Math.max(0, n - 1))); }
  around(x, z, r) { const C = SF.C, g = this.pg, L = [], i0 = Math.floor((x - r) / C), i1 = Math.floor((x + r) / C), j0 = Math.floor((z - r) / C), j1 = Math.floor((z + r) / C);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const c = g.get(i * 65536 + j); if (c) for (const q of c) L.push(q); } if (L.length > 1) L.sort((a, b) => a._i - b._i); return L; }
  // how far the nearest player is, looking no farther than r (1e9 when nobody is that near)
  nearD(x, z, r) { const C = SF.C, g = this.pg, i0 = Math.floor((x - r) / C), i1 = Math.floor((x + r) / C), j0 = Math.floor((z - r) / C), j1 = Math.floor((z + r) / C); let b = null, bd = Infinity;
    if (this.pset.size <= (i1 - i0 + 1) * (j1 - j0 + 1)) { for (const q of this.pset) { const dx = q.x / 100 - x, dz = q.z / 100 - z, d = dx * dx + dz * dz; if (d < bd) { bd = d; b = q; } } }   /* fewer players than squares to look in */
    else for (let i = i0; i <= i1; i++) for (let j = j0, k = i * 65536 + j0; j <= j1; j++, k++) { const c = g.get(k); if (c) for (const q of c) { const dx = q.x / 100 - x, dz = q.z / 100 - z, d = dx * dx + dz * dz; if (d < bd) { bd = d; b = q; } } }
    this.nb = b; const dn = b ? Math.hypot(b.x / 100 - x, b.z / 100 - z) : 1e9; return dn <= r ? dn : 1e9; }
  // is this place on anybody's screen? t: leaving out those who have just arrived (their three seconds are not over at t)
  inView(x, z, t) { const C = SF.C, g = this.pg, hx = SF.SXM, hz = SF.SZ, i0 = Math.floor((x - hx) / C), i1 = Math.floor((x + hx) / C), j0 = Math.floor((z - hz) / C), j1 = Math.floor((z + hz) / C), at = q => Math.abs(q.x / 100 - x) < (q.sx || SF.SX) && Math.abs(q.z / 100 - z) < hz && !(t && t < (q.fillT || 0));
    if (this.pset.size <= (i1 - i0 + 1) * (j1 - j0 + 1)) { for (const q of this.pset) if (at(q)) return true; return false; }
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const c = g.get(i * 65536 + j); if (c) for (const q of c) if (at(q)) return true; } return false; }
  // which part of the way to the edge of where monsters are kept (FX, FZ) the nearest player stands: 0 beside them, 1 at that edge. Looked for only where the one found last has gone; beyond WX, WZ nobody counts (9)
  off(m) { const of = q => Math.max(Math.abs(q.x / 100 - m.x) / SF.FX, Math.abs(q.z / 100 - m.z) / SF.FZ), c = m.np; if (c !== null && this.pset.has(c)) { const d = of(c); if (d <= SLEEP) return d; }
    const C = SF.C, g = this.pg, i0 = Math.floor((m.x - WX) / C), i1 = Math.floor((m.x + WX) / C), j0 = Math.floor((m.z - WZ) / C), j1 = Math.floor((m.z + WZ) / C); let b = null, bd = WX / SF.FX;
    if (this.pset.size <= (i1 - i0 + 1) * (j1 - j0 + 1)) { for (const q of this.pset) { const d = of(q); if (d < bd) { bd = d; b = q; } } }
    else for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const c = g.get(i * 65536 + j); if (c) for (const q of c) { const d = of(q); if (d < bd) { bd = d; b = q; } } }
    m.np = b; return b ? bd : 9; }
  // a hunter with few monsters left round them: one place of those near them whose rest is over gets its monster from beside the screen (FILL). One in a scan at most
  enter(p, now) { const px = p.x / 100, pz = p.z / 100, hx = p.hx, hz = p.hz; p.hx = (hx || 0) * 0.8 + px - (p.ox === undefined ? px : p.ox); p.hz = (hz || 0) * 0.8 + pz - (p.oz === undefined ? pz : p.oz); p.ox = px; p.oz = pz;   /* where they have been heading these last seconds */
    if (p.cx === undefined || Math.abs(px - p.cx) > 45 || Math.abs(pz - p.cz) > 45) { p.cx = px; p.cz = pz; } else { p.cx += (px - p.cx) * 0.012; p.cz += (pz - p.cz) * 0.012; }   /* and the middle of where they have been this last minute: what comes in walks to a place round that, and leads nobody away */
    if (p.dead || p.safe || p.pet || now - (p.actT || -1e9) > CROWD_ACT || now < (p.fillT || 0) || now < (p.enT || 0) || this.enN >= FILL.ALL) return;
    const T = this.T, Z = T.zoneAt(px, pz); if (!Z || !Z.m || Z.lk || Z.rise) return; const of = FILL.OF[RG.idOf(Z)], gap = FILL.GAP[RG.idOf(Z)] || 0, N = of === undefined ? FILL.N : of; if (!N) return;
    if (this.round(px, pz, N) >= N) { p.enT = now + 1; return; }
    const C = SF.C, W = p.sx || SF.SX, L = [], i0 = Math.floor((px - W) / C), i1 = Math.floor((px + W) / C), j0 = Math.floor((pz - SF.SZ) / C), j1 = Math.floor((pz + SF.SZ) / C);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (const s of this.cell(i, j).s) { if (s.mob || s.Z !== Z || now < Math.max(s.ready, s.full || 0)) continue; const d = Math.hypot(s.x - px, s.z - pz); if (d >= FILL.NEAR && d < FILL.R && Math.hypot(s.x - p.cx, s.z - p.cz) < FILL.R && !this.clear(s.x, s.z)) L.push(s); }
    const a = Math.hypot(p.hx, p.hz) || 1, R = this.R;
    p.enT = now + FILL.WAIT; for (let t = 0; t < FILL.TRY && L.length; t++) { this.enN++; const s = L.splice(Math.floor(R() * L.length), 1)[0];
      const m = this.spawn(s, null, false, (x, z) => { let b = null, bv = 1e9; for (let k = 0; k < 8; k++) { const q = R() * 6.2832, c = Math.cos(q), e = Math.sin(q), r = Math.min((W + FILL.OUT) / Math.abs(c), (SF.SZ + FILL.OUT) / Math.abs(e)), X = px + c * r, Y = pz + e * r, v = Math.hypot(X - x, Y - z) - 8 * (c * p.hx + e * p.hz) / a;
        if (v < bv && !T.blocked(X, Y, 0.6) && T.zoneAt(X, Y) === Z && !this.town(X, Y) && this.clear(X, Y) && T.clearLine(X, Y, x, z)) { bv = v; b = [X, Y]; } } return b; });
      if (m) { const k = Math.floor(m.x / 32) * 65536 + Math.floor(m.z / 32), c = this.mg.get(k); if (c) c.push(m); else this.mg.set(k, [m]); p.enT = 0; if (gap) for (const q of this.pset) if (Math.abs(q.x / 100 - px) < FILL.R && Math.abs(q.z / 100 - pz) < FILL.R) q.enT = now + gap; return; } } }
  round(px, pz, N) { const g = this.squares(), C = 32, r = FILL.R, w = r + 14, i0 = Math.floor((px - w) / C), i1 = Math.floor((px + w) / C), j0 = Math.floor((pz - w) / C), j1 = Math.floor((pz + w) / C); let n = 0;   /* living monsters round there and those on their way there, N at most */
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const c = g.get(i * 65536 + j); if (c) for (const m of c) if (!m.dead && !m.gone && !m.T.ani && !m.T.boss && (Math.hypot(m.x - px, m.z - pz) < r || Math.hypot(m.home[0] - px, m.home[1] - pz) < r) && ++n >= N) return n; } return n; }
  // wake the sites round each player (X, Z): as one arrives (a jump of over 20 m) everything not right beside somebody fills in, afterwards a site comes back only out of everybody's screen
  scan(ps) {
    const now = this.now() / 1000, C = SF.C, seen = [new Map(), new Map()]; this.sn++; if (!this.pg || this.pgFor !== ps) { this.grid(ps); this.pgFor = ps; }
    const may = (s, p, px, pz, fill) => { if (s.mob || now < s.ready || Math.abs(s.x - px) > SF.X || Math.abs(s.z - pz) > SF.Z) return; const M = seen[fill ? 1 : 0]; let ok = M.get(s); if (ok === undefined) M.set(s, ok = s.boss || s.Z && s.Z.rise ? true : this.clear(s.x, s.z, fill));   /* a boss comes at its hour whoever waits in its room: kept away by anybody's eyes, one who sat there kept it from the whole realm */ if (ok) { this.spawn(s, !fill && !p.dead && !p.safe ? p : null, fill); if (!s.mob && s.Z && s.Z.rise) M.set(s, false); } };   /* looked at once for each site and scan */
    for (const p of ps) { const px = p.x / 100, pz = p.z / 100, fill = now < (p.fillT || 0), i0 = Math.floor((px - SF.X) / C), i1 = Math.floor((px + SF.X) / C), j0 = Math.floor((pz - SF.Z) / C), j1 = Math.floor((pz + SF.Z) / C);
      for (const s of this.fixed) may(s, p, px, pz, fill); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) for (const s of this.cell(i, j).s) may(s, p, px, pz, fill); }
    this.mg = null; this.enN = 0; for (let i = 0, n = ps.length, o = n ? this.sn * 37 % n : 0; i < n; i++) this.enter(ps[(i + o) % n], now);
    /* squares nobody has been near for a minute (120 scans) go. Those round 160 hunters far from each other are more than 4,000: thrown away at every scan, they were worked out anew at the next */
    if (this.cells.size > 4000 && this.sn % 20 === 0) for (const [k, c] of this.cells) if (c.u < this.sn - 120 && !c.s.some(s => s.mob)) this.cells.delete(k);
    if (this.rest.size > 20000) for (const [k, t] of this.rest) if (t < now) this.rest.delete(k);
  }
  // ---- what a player sees of a monster's attack: hit chance by level / AC / evasion (mobHitChance), then damage
  bite(m, p) {
    const R = this.R, f = p.def || {}, ac = f.ac == null ? 10 : f.ac, H = m.lv + Math.round((m.T.hitB || 0) / 4) - (f.ev || 0); let n = 0, ch;
    if (ac >= 0) { for (let d = 2; d <= 19; d++) if (d + H - 1 > 10 - ac) n++; ch = (n + 1) / 20; } else { const Ac = -ac; for (let d = 2; d <= 19; d++) { const k = d + H - 1 - 10; n += Math.max(0, Math.min(Ac, k - 1)) / Ac; } ch = (n + 1) / 20; }
    if (R() > ch) return 0; const D = m.T.dmg;
    let v = Math.round((dice(D[0], D[1], R) + D[2]) * m.dm); if (ac < 0) v -= Math.floor(R() * (Math.floor(-ac / 4) + 1)); return Math.max(1, v - (f.dr || 0));
  }
  // a debuff spell (poison / curse / slow) goes with the monster's attack, once in DB_CD seconds: returns which one took, or null
  debuff(m, p, now) { const L = MDB[m.type]; if (!L || now < (m.dbT || 0)) return null; m.dbT = now + DB_CD; const f = p.def || {}; return this.R() < dbChance(m.lv, f.lv || 1, f.mr) ? L[Math.floor(this.R() * L.length)] : null; }
  petBite(m) { if (this.R() > 0.8) return 0; const D = m.T.dmg; return Math.max(1, Math.round((dice(D[0], D[1], this.R) + D[2]) * m.dm)); }
  // a caster's spell has the element of the caster: what is worn against it takes its part (p.ed, live.js capSet)
  spell(m, p) { const R = this.R, f = p.def || {}; if (R() > chance(0.9 + (m.lv - (f.lv || 1)) * 0.02 - mrEv(f.mr))) return 0; const D = m.T.dmg; return Math.max(1, Math.round((dice(D[0], D[1], R) + D[2]) * m.dm * 0.75 * ELEM.cut((MT[m.type] || {}).elt, p.ed))); }
  // Stunned, held by the feet or frozen stiff a monster gets at nobody. HOLD[0] seconds of that in all are the most, however many hunters add to it and also with gaps between (one frozen, HOLD[1]); after that nothing holds it for
  // HOLD[2] times as long. The seconds are forgotten once it has been loose that long, so a hunter alone loses nothing. A boss: HOLDB. Counted on the monster's own clock (tm), as the stun is: a server that beats late must not
  // give the old endless hold back. Without this three archers who took turns, or ten round a boss, were never once struck. A slow is no hold
  // returns how many of the L seconds asked for take
  held(m, now, L, boss, ice) { return heldFor(m, m.tm || 0, L, boss ? HOLDB : HOLD, ice); }
  // ---- a player's hit (already bounded by the caller): takes HP, wakes the monster on them; at 0 the top damage dealer gets the kill
  // pet: the summon that struck (its owner gets the credit); it draws the monster unless the owner hit it in the last 3 s (pcAggro)
  // chill: frozen stiff (the archer's ice arrow) - moves and strikes at a fifth of its speed for that long. pull: [x, z] where a chain drags it to (the knight's chain)
  // lk: what the attacker says clings to it that the counts here do not tell (LKC), sec: how long the fire, the poison or the bleeding will go on. A look for the others' screens, nothing else
  // returns false when the blow did not count: from where the boss cannot get at the one who strikes (canHit)
  hurt(p, m, v, stun, slow, pet, root, chill, pull, lk, sec) {
    if (m.dead || m.up > REGION.RISE.W) return; if (m.far && !(this.canHit(m, p) && (!pet || this.canHit(m, pet)))) return false; const now = this.now() / 1000; if (!pet || v > 0) p.actT = now;
    if (m.raid) {   /* one attacker (their summons with them) takes no more than c a second from a boss, four seconds' worth saved up at most: whatever the client claims, alone it is less than the boss heals */
      const c = m.raid.c; let b = m.rb.get(p.cid); if (!b) m.rb.set(p.cid, b = { v: c * 4, t: now, last: 0 }); b.v = Math.min(c * 4, b.v + (now - b.t) * c); b.t = now; v = Math.max(0, Math.min(Math.floor(v), Math.floor(b.v))); b.v -= v;
      if (v > 0) { b.last = now; if (!m.cbT) { m.cbT = now; m.swT = now + 8; m.rT = 1; (this.fights || (this.fights = new Set())).add(m); } m.lastT = now; } }
    v = Math.max(0, Math.min(v, m.hp)); m.hp -= v; if (v > 0) m.fgT = now; { const c = p.cid, only = !(v > 0 || stun > 0 || slow > 0 || root > 0 || chill > 0 || pull) && m.tnP === p && m.tnU > now; if (!only) { if (m.tz) m.tz.delete(c); } else if (!m.by.has(c)) (m.tz || (m.tz = new Set())).add(c); m.by.set(c, (m.by.get(c) || 0) + v); } m.mv++;   /* tz: who has only called it (taunt), and not struck it */
    const boss = m.T.boss || m.T.dragon; if (stun > 0) stun = this.held(m, now, Math.min(boss ? 1.5 : 5, stun), boss); if (root > 0) root = this.held(m, now, Math.min(boss ? 1.5 : 6, root), boss); if (chill > 0) chill = this.held(m, now, Math.min(boss ? 5 : 10, chill), boss, 1);
    if (stun > 0) m.stun = Math.max(m.stun, Math.min(boss ? 1.5 : 5, stun)); if (slow > 0) m.slow = Math.max(m.slow, Math.min(8, slow)); if (root > 0) m.root = Math.max(m.root, Math.min(boss ? 1.5 : 6, root));
    if (slow > 0.3) m.lkW = 1; if (lk > 0) { lk &= LKC; if (stun > 0) m.lkS = lk & LK.ice; if (root > 0) m.lkR = lk & (LK.trap | LK.vine); for (const b of LKD) if (lk & b && sec > 0) (m.lkD || (m.lkD = {}))[b] = now + Math.min(6, sec) + 0.15; } else { if (stun > 0) m.lkS = 0; if (root > 0) m.lkR = 0; } m.lk = this.look(m, now);
    if (m.ret) { if (m.hp <= 0) this.kill(m); return; }   /* on its way home it turns on nobody */
    if (chill > 0) { if (!(m.chill > 0)) m.mv++; m.chill = Math.max(m.chill || 0, Math.min(boss ? 5 : 10, chill)); }
    if (pull && !boss && Number.isFinite(pull[0]) && Number.isFinite(pull[1]) && Math.hypot(pull[0] - p.x / 100, pull[1] - p.z / 100) <= Math.hypot(m.x - p.x / 100, m.z - p.z / 100) + 0.5 && Math.hypot(pull[0] - m.x, pull[1] - m.z) <= 11.5 && !this.T.blocked(pull[0], pull[1], Math.min(m.r, 0.3)) && (!this.T.clearLine || this.T.clearLine(m.x, m.z, pull[0], pull[1], Math.min(m.r, 0.3))))   /* toward the puller, no farther than the chain, over open ground all the way */ { m.x = pull[0]; m.z = pull[1]; m.path = null; m.wt = null; if (!(m.tnU > now)) { m.st = 'chase'; m.tgt = p; } else if (m.st === 'wander') m.st = 'idle'; }
    if (m.T.ani) { m.st = 'flee'; m.tgt = null; m.path = null; m.wt = null; m.fwT = 0; m.flP = pet || p; m.flT = now + ANI.run; if (m.hp <= 0) this.kill(m); return; }
    if (pet) { if (m.st !== 'chase' || !m.tgt || m.tgt.dead || (!m.tgt.pet && now > m.pcT && !(m.psN > 2) && !(m.tnP === m.tgt && m.tnU > now))) { m.st = 'chase'; m.tgt = pet; m.path = null; } }
    else { m.pcT = now + 3; if (m.tgt && m.tgt.pet) m.psN = (m.psN | 0) + 1; if (m.st !== 'chase' || !m.tgt || m.tgt.dead || m.tgt.pet || !boss && m.tgt !== p && !m.by.has(m.tgt.cid) && m.tnP !== m.tgt) { m.st = 'chase'; m.tgt = p; m.path = null; } } if (!boss) m.hutT = now + HUT;   /* one that was only after somebody turns on the first who strikes it */ m.prov = Math.max(m.prov || 0, now + 4);
    if (m.hp <= 0) this.kill(m);
  }
  // the knight's taunt (live.js cast has judged the skill): every monster within r metres turns on them, whoever it was after, and nobody's summon draws it away for sec seconds.
  // Bosses too (decided 2026-12-28), and all it changes in one is whom it looks at. A boss in the middle of an attack ends that one as it began it and turns only then (tnW).
  // Once somebody has struck it (cbT) a boss heeds only a knight who is in that fight: who has done it damage in the last TNF seconds (rb; decided 2026-12-28). Before that, anybody's.
  // A boss turns only on a knight it could get at (gets): not on one behind a wall or a gap too narrow for it, neither at the cast nor at that later turn. And none is taunted from safe ground, nor does the taunt let it
  // follow somebody onto it (prov) - blows do that, anybody's, for 4 s each (hurt), taunt or not. A taunt is no blow: a fight nobody strikes in is over after 30 s at the latest (raid)
  // A boss on its way home (keep) heeds no taunt either: whoever taunts leads it no farther from its lair than one who runs ahead of it
  // returns the ids of those that heed it
  taunt(p, r, sec) { const now = this.now() / 1000, L = [], foe = m => { const b = m.cbT && m.rb && m.rb.get(p.cid); return !m.cbT || !!(b && b.last && now - b.last <= TNF); };
    for (const m of this.near(p)) { const boss = m.raid || m.T.boss || m.T.dragon; if (m.dead || m.gone || m.ret || m.up > REGION.RISE.W || m.T.ani || (boss && p.safe) || Math.hypot(m.x - p.x / 100, m.z - p.z / 100) > r + m.r || (boss && (!foe(m) || !this.gets(m, p))) || (m.tnN > 1 && m.tnP !== p && now < m.tnU && !m.tnP.dead)) continue;
      L.push(m.id); p.actT = now; if (m.tnP !== p) m.tnN = (m.tnN | 0) + 1; m.tnP = p; m.tnU = now + sec; if (!boss) m.prov = Math.max(m.prov || 0, m.tnU); if (boss && m.a === A.atk) m.tnW = 1; else this.turn(m, p); } return L; }
  // one that strikes from afar needs to see the knight; any other must have the way open as it looks for it itself (tick: a walker's width). A knight's place comes rounded to the centimetre: close to a wall the one he really stands on may be a hair beside it
  gets(m, p) { const T = this.T, x = p.x / 100, z = p.z / 100; if (m.T.rng) return T.sight(m.x, m.z, x, z); if (T.clearLine(m.x, m.z, x, z)) return true; if (!T.blocked(x, z, 0.3)) return false;
    for (const a of [-0.01, 0, 0.01]) for (const b of [-0.01, 0, 0.01]) if (T.clearLine(m.x, m.z, x + a, z + b)) return true; return false; }
  // an animal that was struck: where it runs to next. It keeps to open ground, out of the towns and near its own place; with no way open it stays where it is and looks again
  flee(m, now) { if (now > m.flT) { m.wt = null; m.flP = null; m.st = Math.hypot(m.x - m.home[0], m.z - m.home[1]) > 8 ? 'home' : 'idle'; m.wait = 1 + this.R() * 2; return; }
    if (m.wt && now < m.fwT) return; m.wt = null; m.fwT = now + 0.8; const T = this.T, q = m.flP, a0 = Math.atan2(m.x - q.x / 100, m.z - q.z / 100), sg = this.R() < 0.5 ? 1 : -1;
    for (const d of [5, 2.5]) for (const t of ANI.turns) { const a = a0 + t * sg, x = m.x + Math.sin(a) * d, z = m.z + Math.cos(a) * d; if (Math.hypot(x - m.home[0], z - m.home[1]) > ANI.far || T.blocked(x, z, 0.5) || !T.clearLine(m.x, m.z, x, z) || this.town(x, z)) continue; m.wt = [x, z]; return; } m.fwT = now + 0.4; }
  // the blow is over: it turns on the knight who called it in the middle of it
  heed(m, now) { if (!m.tnW) return; const q = m.tnP; if (m.tnU > now && !q.dead && !q.safe && this.pset.has(q) && this.gets(m, q)) this.turn(m, q); m.tnW = 0; }
  turn(m, p) { m.tnW = 0; if (m.tgt !== p || m.st !== 'chase') { m.st = 'chase'; m.tgt = p; m.path = null; m.mv++; } }
  // healing counts for a boss's EXP as blows do: only what really came back, to one who has struck this boss, and no faster than one may strike it (c a second).
  // The spoils and the top place go by damage alone
  healed(p, q, v) { if (!this.fights || !this.fights.size) return; const now = this.now() / 1000; for (const m of this.fights) { if (m.dead || !m.cbT) { this.fights.delete(m); continue; } if (!m.rb.has(q.cid) || Math.hypot(m.x - q.x / 100, m.z - q.z / 100) > 40) continue;
      const c = m.raid.c, H = m.hl || (m.hl = new Map()); let h = H.get(p.cid); if (!h) H.set(p.cid, h = { v: 0, b: c * 4, t: now }); h.b = Math.min(c * 4, h.b + (now - h.t) * c); h.t = now; const g = Math.min(v, h.b); h.b -= g; h.v += g; } }
  // what a monster is seen to suffer from, as bits (LK): its own counts, and what was said of them
  look(m, now) { let b = 0; if (m.stun > 0) b |= LK.stun | (m.lkS | 0); if (m.slow > 0) { if (m.lkW) b |= LK.slow; } else m.lkW = 0; if (m.root > 0) b |= LK.root | (m.lkR | 0); if (m.lkD) { let n = 0; for (const k of LKD) if (m.lkD[k] > now) { b |= k; n++; } if (!n) m.lkD = null; } return b; }
  kill(m) {
    m.dead = 1; TC.end(this, m, this.now() / 1000, 1); m.lk = 0; m.lkD = null; m.a = A.dead; m.aT = 0; m.deadT = 0; m.mv++; if (m.site && m.site.boss && this.onBossDown) this.onBossDown(m.type, this.now()); let best = null, bv = -1; for (const [cid, v] of m.by) if (v > bv) { bv = v; best = cid; }
    if (this.side && !m.raid && m.by.size > 1) {   /* a party's blows are one: the side that hurt it most, and in it the one who did the most */
      const S = new Map(); for (const [cid, v] of m.by) { const k = this.side(cid); S.set(k, (S.get(k) || 0) + v); } let top = this.side(best); for (const [k, v] of S) if (v > S.get(top)) top = k;
      bv = -1; for (const [cid, v] of m.by) if (v > bv && this.side(cid) === top) { bv = v; best = cid; } }
    if (m.raid && best) {   /* a boss: everyone who did a fair part (a quarter of one's share among the recommended number) gets the kill's EXP; the spoils fall on the ground once, and the side that hurt it most may take them first (ops.js): a guild by the sum of its members' damage, one without a guild by their own */
      let gid = 0; if (this.clan) { const C = new Map(), of = new Map(); for (const [cid, v] of m.by) { const g = this.clan(cid) || 0; of.set(cid, g); if (g) C.set(g, (C.get(g) || 0) + v); }
        let w = of.get(best) ? 0 : bv; for (const [g, v] of C) if (v > w) { w = v; gid = g; } if (gid) { bv = -1; for (const [cid, v] of m.by) if (v > bv && of.get(cid) === gid) { bv = v; best = cid; } } }
      let tot = 0; for (const v of m.by.values()) tot += v; const need = tot / (m.raid.n * 4), kid = m.id + ':' + Math.round(this.now());
      const part = new Map(m.by); if (m.hl) for (const [cid, h] of m.hl) part.set(cid, (part.get(cid) || 0) + h.v);   /* a healer's share: what they healed beside what they struck */
      for (const [cid, v] of part) if (v >= need && v > 0) this.ticket(cid, { t: m.type, e: 0, x: +m.x.toFixed(1), z: +m.z.toFixed(1), id: m.id, rd: 1, kid, top: best, ...(this.clan ? { g: gid } : {}), T: m.T });
      if (this.clan && this.onWon) try { this.onWon(m.type, gid, this.now()); } catch (e) { console.error('[bosswon]', e); } return; }   /* last of all: whatever goes wrong with the flags, everybody has their due */
    if (best) this.ticket(best, { t: m.type, x: +m.x.toFixed(1), z: +m.z.toFixed(1), id: m.id, T: m.T });
  }
  // the grounds of the first levels lie beside those of high ones. A monster does not set on somebody who stands on ground low for it (by the ground, not by the person's level), wherever it is itself,
  // and lets go of one who goes there, unless that one, their party or their summons have struck it (by) or the knight's taunt holds it. Whoever strikes it is answered as ever. Not for a 우두머리, nor in a dungeon
  low(m, x, z) { if (m.raid || m.T.boss || m.T.dragon) return false; const Z = this.T.zoneAt(x, z); return !!Z && Z.k === 0 && Z.hi > 0 && (m.T.lv0 || m.lv) - Z.hi > LOWG; }   /* lv0: the level it shipped with, when the owner gave it another */
  struckBy(m, q) { const hit = c => !(m.tz && m.tz.has(c)); if (m.by.has(q.cid) && hit(q.cid)) return true; if (!this.side || !m.by.size) return false; const s = this.side(q.cid); for (const c of m.by.keys()) if (hit(c) && this.side(c) === s) return true; return false; }
  letGo(m, Q, now) { const o = Q.pet ? Q.own : Q; return this.low(m, Q.x / 100, Q.z / 100) && !(m.tnU > now && m.tnP === o) && !this.struckBy(m, o); }
  // a pet target counts while its owner is here and still has it out; when it goes, the monster turns on the owner
  tgtOf(m, ps) { const q = m.tgt; if (!q) return null; if (q.pet) { const o = q.own; if (!(this.pset ? this.pset.has(o) : ps.includes(o)) || o.dead) return null; if (!q.dead && o.pets && o.pets[q.i] === q) return q; m.tgt = o; return o; } return (this.pset ? this.pset.has(q) : ps.includes(q)) && !q.dead ? q : null; }
  // the dragon's next attack
  dpick(m, now, dP) { if (!m.roared) { m.roared = 1; m.av = 'skill'; m.cool = 2.6; return; } const r = this.R(); if (now >= (m.bcd || 0) && r < 0.3) return this.breath(m, now, dP); m.av = r < 0.58 ? null : r < 0.8 ? 'claw' : 'tail'; m.cool = 2.3 + this.R() * 0.7; }
  breath(m, now, dP) { m.bcd = now + 10 + this.R() * 5; m.av = 'breath'; m.cool = 3.2; m.btk = 0; m.bg = Math.max(DRJ.fwd * HS * (m.T.dsc || 1) + 1.6, Math.min(13, (dP || 6) + 1)); }
  code(m) { return m.a === A.atk && m.av ? AV[m.av] : m.a === A.walk && m.stun > 0 ? A.idle : m.a; }   /* a stunned one stands: its legs do not go on under it */
  // the fire sweeps from side to side; everyone in front of it, from under its chest to where it washes over the ground, burns
  burn(m, u, ps, out) { const k = HS * (m.T.dsc || 1), sw = Math.sin(6.283 * 2.3 * (u - 0.485)), a = Math.atan2(DIRX[m.d], DIRZ[m.d]) + DRJ.yaw * sw, ux = Math.sin(a), uz = Math.cos(a);
    for (const q of ps) { if (q.dead || Math.abs(q.x / 100 - m.x) > 40 || !this.canHit(m, q)) continue; const px = q.x / 100 - m.x, pz = q.z / 100 - m.z, al = px * ux + pz * uz, off = Math.abs(px * uz - pz * ux);
      if (al > m.r * 0.8 && al < (m.bg || 7) + DRJ.wash + 0.6 && off < 1.4 + al * 0.13 + Math.abs(DRJ.sd * k * sw)) out.push([q, m, this.roll(m, q, 0.55), 'drag']); } }
  roll(m, p, mul) { const D = m.T.dmg, f = p.def || {}; return Math.max(1, Math.round((dice(D[0], D[1], this.R) + D[2]) * mul * (m.raid ? m.dm : 1)) - (f.dr || 0)); }
  // ---- a boss in a fight, once a second: it heals (rg a second - more than one attacker may take), after enr seconds it rages (three times the damage, twice the healing),
  // with fewer than min attackers in the last 12 s it is in wrath (2.5 times the damage, and it heals as fast as min players can hit at their cap: fewer than min never bring it down), and every 8 s it sweeps everyone within 7 m. Left alone for 30 s it is whole again
  raid(m, now, dt, out) { const rd = m.raid; if (!m.cbT) return;
    if (now - m.lastT > 30 || (m.st === 'home' && now - m.lastT > FGT)) {   /* the one it was on going down does not end the fight the others are still in */ this.whole(m); return; }
    if ((m.rT -= dt) > 0) return; m.rT += 1; let n = 0; for (const b of m.rb.values()) if (now - b.last < 12) n++;
    const enr = now - m.cbT > rd.enr ? 1 : 0; if (enr !== m.enr) { m.enr = enr; m.mv++; } m.lone = n < rd.min ? 1 : 0; m.dm = rd.dm * (m.lone ? 2.5 : 1) * (enr ? 3 : 1);
    if (m.hp < m.max) { m.hp = Math.min(m.max, m.hp + (m.lone ? Math.max(rd.rg * 1.5, rd.min * rd.c) : rd.rg) * (enr ? 2 : 1)); m.mv++; }
    if (!TC.TECH[m.type] && now >= m.swT && m.st === 'chase' && !(m.stun > 0)) { m.swT = now + 8; for (const q of this.around(m.x, m.z, 7.5)) { if (q.dead || q.safe || q.pet || Math.hypot(q.x / 100 - m.x, q.z / 100 - m.z) > 7 + m.r || !this.canHit(m, q)) continue; const D = m.T.dmg, f = q.def || {}; out.push([q, m, Math.max(1, Math.round((dice(D[0], D[1], this.R) + D[2]) * 0.6 * m.dm) - (f.dr || 0)), m.T.dragon ? 'drag' : m.T.rng === 2 ? 'fire' : 'melee']); } } }
  // ---- where a boss can go: the ground round its lair joined to it, in 0.5 m cells as findPath sees them: 1 what it can walk to without going farther from its lair than it may, 3 the rest that is joined to it (2 closed). The ground does not change, so it is worked out once for each lair
  lair(m) { const s = m.site; if (s.ar) return s.ar; const T = this.T, half = m.far + 22, N = Math.ceil(half * 2) * 2, x0 = Math.floor(m.home[0] - half), z0 = Math.floor(m.home[1] - half), c = new Uint8Array(N * N), q = [], out = [], add = k => { if (c[k]) return; const x = x0 + (k % N + 0.5) / 2, z = z0 + (((k / N) | 0) + 0.5) / 2; if (T.cellBD(x, z)) c[k] = 2; else if (lab === 1 && Math.hypot(x - m.home[0], z - m.home[1]) > m.far + 1) out.push(k); else { c[k] = lab; q.push(k); } }; let lab = 1;
    const i0 = Math.floor((m.home[0] - x0) * 2), j0 = Math.floor((m.home[1] - z0) * 2); for (let r = 0; r < 10 && !q.length; r++) for (let j = -r; j <= r && !q.length; j++) for (let i = -r; i <= r && !q.length; i++) if (Math.max(Math.abs(i), Math.abs(j)) === r) add((j0 + j) * N + i0 + i);
    for (; lab < 4; lab += 2) { while (q.length) { const k = q.pop(), i = k % N, j = (k / N) | 0; if (i > 0) add(k - 1); if (i < N - 1) add(k + 1); if (j > 0) add(k - N); if (j < N - 1) add(k + N); } if (lab === 1) for (const k of out) if (!c[k]) { c[k] = 3; q.push(k); } }
    return s.ar = { c, N, x0, z0, see: new Map() }; }
  // the nearest spot of that ground within r of a place that also passes ok: [x, z] or null. all: the farther ground too
  spotBy(A, x, z, r, step, ok, all) { const is = v => v === 1 || (all && v === 3), i0 = Math.floor((x - A.x0) * 2), j0 = Math.floor((z - A.z0) * 2), n = Math.ceil(r * 2); let b = null, bd = r; if (step === 1 && is(A.c[j0 * A.N + i0])) return [x, z];
    for (let j = Math.max(0, j0 - n); j <= Math.min(A.N - 1, j0 + n); j += step) for (let i = Math.max(0, i0 - n); i <= Math.min(A.N - 1, i0 + n); i += step) { if (!is(A.c[j * A.N + i])) continue; const X = A.x0 + (i + 0.5) / 2, Z = A.z0 + (j + 0.5) / 2, d = Math.hypot(X - x, Z - z); if (d <= bd && (!ok || ok(X, Z))) { bd = d; b = [X, Z]; } } return b; }
  // from where a boss could strike somebody: beside them, or - one that shoots - from as far as it shoots with nothing between. null: from nowhere
  spot(m, p) { const x = p.x / 100, z = p.z / 100, A = this.lair(m), T = this.T, b = this.spotBy(A, x, z, 0.8 + m.r, 1, null, Math.hypot(x - m.home[0], z - m.home[1]) > m.far); if (b || !m.T.rng || !T.sight) return b;
    const far = Math.min(12, m.T.rg || 7) - 0.5, k = Math.floor(x * 2) + ',' + Math.floor(z * 2) + ',' + far; let s = A.see.get(k); if (s === undefined) { if (A.see.size > 2000) A.see.clear(); A.see.set(k, s = this.spotBy(A, x, z, far, 2, (X, Z) => T.sight(X, Z, x, z))); } return s; }
  // can a boss get at somebody? Whoever stands where it cannot - on a ledge, behind a wall with no way round, over the water - cannot hurt it either, nor does it strike them.
  // Only that: whoever stands on ground joined to the boss's own can always be got at, however far off they shoot from. In doubt, yes. Other monsters: always yes
  canHit(m, p) { if (!m.far || !Number.isFinite(p.x) || !Number.isFinite(p.z)) return true; const A = this.lair(m), x = p.x / 100, z = p.z / 100, H = A.N / 2; if (x < A.x0 || z < A.z0 || x >= A.x0 + H || z >= A.z0 + H || this.spot(m, p)) return true;
    return this.T.clearLine(m.x, m.z, x, z) || !this.spotBy(A, m.x, m.z, 1, 1, null, 1); }
  // ---- a boss keeps to its lair. Too far from it, or the one it is after gone or out of its reach: it turns to another who is in the fight and near enough; with none, it goes home,
  // heeds nobody on the way and gets its health back as it goes (whole again: that fight is over). So one who runs off does not end the fight of the others, and nobody leads it away
  keep(m, now, dt, Q, dP) { const off = Math.hypot(m.x - m.home[0], m.z - m.home[1]);
    if (m.ret) { if (m.hp < m.max) { m.hp = Math.min(m.max, m.hp + m.max * BR.mend * dt); m.mv++; } if (m.hp >= m.max && m.cbT) this.whole(m);
      if (now - m.ret > m.far / m.T.pace * 2 + 15) { m.x = m.home[0]; m.z = m.home[1]; m.path = null; m.mv++; }   /* held up somewhere: it is home all the same */
      else if (off >= 0.5) { m.st = 'home'; m.tgt = null; return null; } m.ret = 0; m.st = 'idle'; m.tgt = null; m.wait = 1; return null; }
    if (m.st !== 'chase' || !Q || m.a === A.atk) return Q;
    if (now > (m.gT || 0) || m.gP !== Q) { m.gT = now + 0.5; if (m.gP !== Q) { m.gP = Q; m.ng = 0; } m.ng = this.canHit(m, Q) ? 0 : m.ng || now; }
    const far = off > m.far || dP > 24; if (!far && !m.ng) return Q;
    let b = null, bd = 24; for (const q of this.around(m.x, m.z, 24)) { const h = m.rb.get(q.cid), d = Math.hypot(q.x / 100 - m.x, q.z / 100 - m.z); if (q.dead || q.safe || !h || !h.last || now - h.last > 12 || d >= bd || Math.hypot(q.x / 100 - m.home[0], q.z / 100 - m.home[1]) > m.far || !this.canHit(m, q)) continue; b = q; bd = d; }
    if (b) { if (b !== Q) { m.tgt = b; m.path = null; } return b; } if (!far && now - m.ng < 3) return Q;
    m.ret = now; m.st = 'home'; m.tgt = null; m.seek = 0; m.path = null; return null; }
  whole(m) { TC.end(this, m, this.now() / 1000, 1); m.cbT = 0; m.rb.clear(); m.hl = null; m.by.clear(); m.enr = 0; m.dm = m.raid.dm; m.hp = m.max; m.mv++; }
  // the place of each of L (all after Q) on the ring round it: m.sa the angle, m.sR how far out. Null: none free, it goes straight in as if it were alone
  ring(Q, L, now) { if (now < (Q.rgT || 0) && Q.rgL === L.length) return; Q.rgT = now + RING.EV; Q.rgL = L.length; const T = this.T, x = Q.x / 100, z = Q.z / 100, on = []; L.sort((a, b) => a.rgN - b.rgN);
    let sum = 0; for (let i = 0; i < L.length && i < RING.MAX; i++) if (!L[i].T.rng) sum += 2 * Math.max(RING.W, L[i].r * RING.K); const w0 = Math.min(1, RING.LEN / (sum || 1));   /* how close they must stand for all to have room */
    for (let i = 0; i < L.length; i++) { const m = L[i]; m.sa = null; if (m.dead || i >= RING.MAX) continue; const Tt = m.T, d = Math.hypot(m.x - x, m.z - z), b = Math.max(RING.W, m.r * RING.K), a0 = Math.atan2(m.x - x, m.z - z), fix = m.raid || Tt.dragon || d < 0.05, R = fix ? d : Tt.rng ? Math.min(d, (Tt.rg || 7) - 0.3) : (Tt.rg || 1.5) - 0.4 + m.r;
      const free = (a, w) => { const X = x + Math.sin(a) * R, Z = z + Math.cos(a) * R; for (const o of on) if (Math.hypot(o.x - X, o.z - Z) < (o.b + b) * w) return false; return !T.blocked(X, Z, 0.3) && T.clearLine(X, Z, x, z); };
      let a = a0; if (!fix) { let ok = false; for (const w of RING.FIT) { if (ok) break; for (let k = 0; k * RING.STEP <= Math.PI && !ok; k++) for (const s of k ? [1, -1] : [1]) if (free(a0 + s * k * RING.STEP, w * w0)) { a = a0 + s * k * RING.STEP; ok = true; break; } } if (!ok) continue; m.sa = a; m.sR = R; }
      on.push({ x: x + Math.sin(a) * R, z: z + Math.cos(a) * R, b }); } }
  // the way to that place: straight, or round the one it is after when that stands between. [vx, vz, how far]
  aside(m, qx, qz) { const a = Math.atan2(m.x - qx, m.z - qz), da = Math.atan2(Math.sin(m.sa - a), Math.cos(m.sa - a)), X = qx + Math.sin(m.sa) * m.sR - m.x, Z = qz + Math.cos(m.sa) * m.sR - m.z, d = Math.hypot(X, Z); if (d < 1e-3) return [0, 0, 0];
    if (Math.abs(da) < 1 || Math.hypot(m.x - qx, m.z - qz) > m.sR + 2.5) return [X / d, Z / d, d]; const s = Math.sign(da), o = (m.sR + 0.15 - Math.hypot(m.x - qx, m.z - qz)) * 0.8, vx = Math.cos(a) * s + Math.sin(a) * o, vz = -Math.sin(a) * s + Math.cos(a) * o, v = Math.hypot(vx, vz); return [vx / v, vz / v, d]; }
  // ---- the AI, once per tick for each awake monster (dt in seconds); hits on players come back as [player, monster, v, kind]
  tick(dt0, ps) { let dt = dt0;
    const now = this.now() / 1000, T = this.T, out = []; this.pf = 3; this.det1 = 0; for (const q of ps) if (q.det === 1) { this.det1 = 1; break; }
    this.grid(ps); this.pgFor = ps; this.mg = null; this.scanT -= dt; if (this.scanT <= 0) { this.scanT = 0.5; this.scan(ps); }
    this.tn = (this.tn || 0) + 1; { const o = this.ho; this.ho = this.hn; this.hn = o; o.clear(); }   /* hn: who is after whom, gathered in this tick and used in the next */
    for (const m of this.mobs.values()) { let dt = dt0;
      if (m.dead) { m.deadT += dt; m.aT += dt; if (m.deadT > SF.CORPSE) { const s = m.site, Tt = m.T; s.ready = s.boss ? bossAt(s.type, now * 1000, 1, this.salt) / 1000 : s.fa ? now + FLOCK.BACK + this.R() * FLOCK.MORE : (s.full = Tt.re * SF.COOL * (0.8 + this.R() * 0.6) * (s.Z && s.Z.rest || 1), now + s.full * this.crowd(m.x, m.z, s)); s.full += now;   /* 우두머리는 다음 출몰 시각에 */ if (s.fa) s.moved = 1; else if (!s.boss && !s.jit) this.rest.set(s.k, s.ready); s.mob = null; this.mobs.delete(m.id); this.fsl.push(m.sl); m.gone = 1; } continue; }
      if (m.raid) this.raid(m, now, dt, out);
      // a calm monster nobody is near heals, and after a while goes (it comes back when someone comes)
      /* one that nobody has on the screen and that is after nobody is looked at once in SLOW ticks, with the time of all of them: it is nearly all there is of the work, and nobody sees it */
      if (m.inn && m.st !== 'home') m.inn = 0;   /* it has gone after somebody: from then on its place is its place, as with any other */
      const calm = m.st !== 'chase'; if (calm && m.off && !m.raid && !m.lk && (this.tn + m.id) % SLOW) { m.lag += dt; continue; } const q = this.off(m); if (m.lag) { dt += m.lag; m.lag = 0; } m.off = q > SLEEP ? 1 : 0;
      if (q > 1 && calm && !m.site.boss) { const ani = m.T.ani; if (!ani && m.hp < m.max && now - (m.fgT || 0) <= FGT) ; else if (!ani && m.hp < m.max) m.hp = Math.min(m.max, m.hp + m.max * 0.05 * dt); else { m.awayT += dt; if (m.awayT > (ani ? SF.AWAYA : SF.AWAY)) { m.site.mob = null; this.mobs.delete(m.id); this.fsl.push(m.sl); m.gone = 1; continue; } } } else m.awayT = 0;
      if (q > (calm ? 1 : 2)) { if (!calm && !m.raid) { m.st = 'home'; m.tgt = null; m.seek = 0; m.path = null; m.np = null; }   /* whoever it was after is gone */ if (m.ret) { m.x = m.home[0]; m.z = m.home[1]; m.ret = 0; m.st = 'idle'; m.path = null; } continue; }
      m.aT += dt; m.tm = (m.tm || 0) + dt; m.cool = Math.max(0, m.cool - dt); if (m.stun > 0) m.stun -= dt; if (m.slow > 0) m.slow -= dt; if (m.root > 0) m.root -= dt; if (m.chill > 0) { m.chill -= dt; if (!(m.chill > 0)) { m.mv++; m.cool = Math.min(m.cool, 2.2 * (m.T.cdm || 1)); } } if (m.lk) { const b = this.look(m, now); if (b !== m.lk) { m.lk = b; m.mv++; } }
      if (m.up > 0) { m.up -= dt; if (m.up > 0) continue; m.up = 0; }   /* it has just come up (RISE) */
      const Tt = m.T; let Q = this.tgtOf(m, ps);
      // first attackers see a player within 1.5x their aggro range, from farther (2x + 4 m) one who is moving and in plain sight
      /* each player's own choice (det): 1 = every monster notices them, 2 = none does (bosses always do), 0 = the monster's own nature */
      const aAll = Tt.boss ? Tt.aggro : Tt.ani || Tt.calm ? 0 : Tt.ag0 || 3, aMax = this.det1 ? Math.max(Tt.aggro, aAll) : Tt.aggro;
      if (aMax && m.st !== 'chase' && !m.ret && now > m.seeT) { m.seeT = now + 0.15 + this.R() * 0.1;
        for (const q of this.around(m.x, m.z, aMax * 2 + 4)) { if (q.dead || q.safe) continue; const ag = q.det === 1 ? aAll : q.det === 2 && !Tt.boss ? 0 : Tt.aggro; if (!ag) continue; const d = Math.hypot(q.x / 100 - m.x, q.z / 100 - m.z), nr = ag * 1.5, far = now - (q.mvT || 0) < 1.5 ? ag * 2 + 4 : nr;
          if ((d < nr || (d < far && T.clearLine(m.x, m.z, q.x / 100, q.z / 100))) && (!m.far || (Math.hypot(q.x / 100 - m.home[0], q.z / 100 - m.home[1]) <= m.far && this.canHit(m, q))) && !this.low(m, q.x / 100, q.z / 100)) { m.st = 'chase'; m.tgt = Q = q; m.path = null; break; } } }
      if (m.st === 'chase' && (!Q || (Q.safe && now > (m.prov || 0)) || this.letGo(m, Q, now))) { m.st = 'home'; m.tgt = null; m.seek = 0; m.path = null; Q = null; }
      if (m.a === A.atk) m.fgT = now; if (m.st === 'home' && m.hp < m.max && now - (m.fgT || 0) > FGT) m.hp = Math.min(m.max, m.hp + m.max * 0.06 * dt);
      if (m.far) Q = this.keep(m, now, dt, Q, Q ? Math.hypot(Q.x / 100 - m.x, Q.z / 100 - m.z) : 0);
      const qx = Q ? Q.x / 100 : 0, qz = Q ? Q.z / 100 : 0, dP = Q ? Math.hypot(qx - m.x, qz - m.z) : 1e9; let rg_ = null;
      if (Q && m.st === 'chase' && dP < RING.D) { let L = this.hn.get(Q); if (!L) this.hn.set(Q, L = []); L.push(m); if (m.rgQ !== Q) { m.rgQ = Q; m.rgN = ++this.rgN; m.sa = null; } rg_ = this.ho.get(Q); if (rg_ && rg_.length > 1) this.ring(Q, rg_, now); else { m.sa = null; m.sm = 0; } } else if (m.rgQ) { m.rgQ = null; m.sa = null; m.sm = 0; }
      if (!m.far && m.st === 'chase' && dP > (m.seek || now < (m.hutT || 0) ? 60 : 24)) {   /* hutT: struck a moment ago it comes however far off the one who struck it stands (owner, 2 Jan 2027) */ m.seek = 0; m.tgt = null; if (this.low(m, m.x, m.z)) { m.st = 'home'; m.path = null; } /* led onto low ground it does not settle there: it goes back to its place */ else { m.st = 'idle'; m.home = [m.x, m.z]; m.wait = 1 + this.R() * 2; } }
      if (m.raid && TC.step(this, m, now, Q, out)) continue;   /* one of the two things some bosses do beside it (tech.js) */
      // the attack: wind up, land on its hit frame (the sheet's timing), then recover
      if (m.a === A.atk) { const at = (m.av && Tt.avt && Tt.avt[m.av]) || Tt.at || [450, 900];
        if (m.av === 'breath') { const u = m.aT * 1000 / at[1]; if (u >= DRJ.u0 && u < DRJ.u1 && (m.btk -= dt) <= 0) { m.btk = 0.28; this.burn(m, u, ps, out); } }
        else if (!m.hitDone && m.aT * 1000 >= at[0]) { m.hitDone = 1; const d = Q ? Math.hypot(qx - m.x, qz - m.z) : 1e9;
          if (m.av === 'tail') { for (const q of ps) if (!q.dead && Math.hypot(q.x / 100 - m.x, q.z / 100 - m.z) < 5.2 && this.canHit(m, q)) out.push([q, m, this.roll(m, q, 1.35), 'drag']); }
          else if (m.av === 'skill') { }
          else if (Q && Q.pet) { if (d < (Tt.rng ? (Tt.rg || 7) + 2 : (Tt.rg || 1.5) + m.r + 0.3)) out.push([Q, m, this.petBite(m), Tt.rng === 1 ? 'arrow' : Tt.rng === 2 ? 'fire' : 'melee']); }
          else if (Q && Tt.dragon) { if (d < 2.2 + m.r + 0.3) { const v = this.bite(m, Q); out.push([Q, m, v ? this.roll(m, Q, m.av === 'claw' ? 1.15 : 1) : 0, 'drag']); } }
          else if (Q) { const rg = Tt.rng ? Tt.rg || 7 : 0;
            if (rg ? d < rg + 2 : d < (Tt.rg || 1.5) + m.r + 0.3) { const k = this.debuff(m, Q, now); if (k) out.push([Q, m, 0, 'db:' + k]); out.push([Q, m, Tt.rng === 2 ? this.spell(m, Q) : this.bite(m, Q), Tt.rng === 1 ? 'arrow' : Tt.rng === 2 ? 'fire' : 'melee']); } } }
        if (m.aT * 1000 >= at[1]) { m.a = A.idle; m.aT = 0; m.av = null; m.mv++; this.heed(m, now); }
        continue; }
      if (m.stun > 0) continue;
      if (m.st === 'flee') this.flee(m, now);
      let sp = 0, vx = 0, vz = 0, lim = 1e9;   /* lim: no farther than where it is going, however long the step */
      if (m.st === 'chase' && Q) { const dx = qx - m.x, dz = qz - m.z, rg = Tt.rng ? Tt.rg || 7 : 0, rm = Tt.rng ? 1.5 : Tt.rg || 1.5;
        // the dragon breathes from 5-12 m when the way is open instead of coming in (dragonFar)
        if (Tt.dragon && m.roared && now >= (m.bcd || 0) && dP >= 5 && dP <= 12 && !Q.pet && T.clearLine(m.x, m.z, qx, qz)) { m.d = dirOf(dx, dz); this.breath(m, now, dP); m.a = A.atk; m.aT = 0; m.hitDone = 0; m.mv++; }
        else if (rg ? dP > rg || !(m.raid ? T.sight(m.x, m.z, qx, qz) : T.clearLine(m.x, m.z, qx, qz)) : dP > rm - 0.6 + m.r + 0.3) { vx = dx / dP; vz = dz / dP; sp = Tt.pace; if (m.seek && dP <= 10) m.seek = 0; if (m.sa != null && !rg) { const w = this.aside(m, qx, qz); if (w[2] > 0.05) { vx = w[0]; vz = w[1]; lim = w[2]; } } }
        else { const nd = dirOf(dx, dz); if (nd !== m.d) { m.d = nd; m.mv++; } if (m.cool <= 0) { m.a = A.atk; m.aT = 0; m.hitDone = 0; m.av = null; m.tnN = m.psN = 0; m.cool = (1.7 + this.R() * 0.5) * (Tt.cdm || 1) * (m.chill > 0 ? 5 : 1); if (Tt.dragon) this.dpick(m, now, dP); m.mv++; }
          else if (m.sa != null && m.cool > 0.25) { const w = this.aside(m, qx, qz); if (m.sm ? w[2] > 0.1 : w[2] > 0.26) { m.sm = 1; vx = w[0]; vz = w[1]; lim = w[2]; sp = Tt.pace * 0.7; } else m.sm = 0; } } }
      else if (m.st === 'home') { if (m.inn && !T.blocked(m.x, m.z, 0.5) && T.zoneAt(m.x, m.z) === m.site.Z && this.around(m.x, m.z, FILL.STOP).some(q => !q.dead && !q.pet && q.cx !== undefined && Math.hypot(m.home[0] - q.cx, m.home[1] - q.cz) > FILL.R && Math.hypot(m.x - q.cx, m.z - q.cz) < FILL.R)) m.home = [m.x, m.z];   /* one walking in that comes upon a hunter whose ground its place is not on stays there: nobody follows it away */
        const dx = m.home[0] - m.x, dz = m.home[1] - m.z, d = Math.hypot(dx, dz); if (d < 0.5) { m.st = 'idle'; m.inn = 0; } else { vx = dx / d; vz = dz / d; sp = Tt.pace; lim = d; } }
      else if (m.st === 'flee') { if (m.wt) { const dx = m.wt[0] - m.x, dz = m.wt[1] - m.z, d = Math.hypot(dx, dz); if (d < 0.35) m.wt = null; else { vx = dx / d; vz = dz / d; sp = Tt.pace; lim = d; } } }
      else if (m.st === 'wander') { const dx = m.wt[0] - m.x, dz = m.wt[1] - m.z, d = Math.hypot(dx, dz); if (d < 0.35) { m.st = 'idle'; m.wait = 2 + this.R() * 4; } else { vx = dx / d; vz = dz / d; sp = Tt.cw || Tt.pace * (Tt.ani ? ANI.calm : 1); lim = d; } }
      else { m.wait -= dt; if (m.wait <= 0) {   /* a stroll round its own place, and only where the whole way is open: up to five places are tried, so one beside a wall turns to the open side */
          let ok = false; for (let i = 0; i < 5 && !ok; i++) { const a = this.R() * 6.28, r = 1 + this.R() * 3, wx = m.home[0] + Math.cos(a) * r, wz = m.home[1] + Math.sin(a) * r, k = dirOf(wx - m.x, wz - m.z), d = Math.hypot(wx - m.x, wz - m.z); m.wt = [m.x + DIRX[k] * d, m.z + DIRZ[k] * d]; ok = !T.blocked(m.wt[0], m.wt[1], 0.5) && T.clearLine(m.x, m.z, m.wt[0], m.wt[1]); }
          m.st = ok ? 'wander' : 'idle'; m.wait = 1; m.held = 0; } }
      if (m.chill > 0) sp *= 0.2; else if (m.slow > 0) sp *= 0.5; if (m.root > 0) sp = 0;
      // held up by a rock or a wall on the way to its target (or home): a path round it, followed until the target is in sight again
      const go = sp && (m.st === 'chase' || m.st === 'home'), tx = m.st === 'chase' ? qx : m.home[0], tz = m.st === 'chase' ? qz : m.home[1];
      if (go && !m.path && now > m.losT) { const fa = Math.hypot(tx - m.x, tz - m.z), lg = m.st === 'chase' && fa > 24; m.losT = now + (!lg ? 0.5 : this.pf > 2 ? 1.2 : 0.1) + this.R() * 0.3; if (this.pf > (lg ? 2 : 0) && fa > 1.2 && !T.clearLine(m.x, m.z, tx, tz)) { this.pf -= lg ? 3 : 1;   /* a long way is a dear one: no more than one of them a tick, and by itself */ const g = m.far && Q ? this.spot(m, Q) : null, np = g ? T.findPath(m.x, m.z, g[0], g[1]) : T.findPath(m.x, m.z, tx, tz); if (np && np.length) { m.path = np; m.pathT = now + 2; m.npN = 0; } else if (lg && (m.npN = (m.npN | 0) + 1) > 4) m.hutT = m.seek = m.npN = 0;   /* no way there, asked five times */ } }
      if (go && m.path) { if (!m.path.length || (now > m.pathT && T.clearLine(m.x, m.z, tx, tz))) m.path = null; else { const w = m.path[0], dx = w[0] - m.x, dz = w[1] - m.z, d = Math.hypot(dx, dz); if (d < 0.4) m.path.shift(); else { vx = dx / d; vz = dz / d; lim = d; } } } else if (!go) m.path = null;
      /* a monster walks straight at where it is going; only its facing is one of 8 (walking along the 8 directions alone made it tack left-right toward
         anything at an in-between angle). The facing is held (the client's face8): it changes only when the way is more than 0.5 rad off it */
      if (sp) { let e = Math.atan2(vx, vz) - m.d * Math.PI / 4; e = Math.abs(Math.atan2(Math.sin(e), Math.cos(e)));
        if (m.a !== A.walk || e > (now - (m.dT || 0) < 0.22 ? 1.25 : 0.5)) { const nd = dirOf(vx, vz); if (nd !== m.d) { m.d = nd; m.dT = now; } } const s = Math.min(sp * dt, lim), rr = go ? Math.min(m.r, 0.3) : m.r;
        const nx = m.x + vx * s, nz = m.z + vz * s; let moved = true; const ox = m.x, oz = m.z;
        if (!T.blocked(nx, nz, rr)) { m.x = nx; m.z = nz; } else if (!T.blocked(nx, m.z, rr)) m.x = nx; else if (!T.blocked(m.x, nz, rr)) m.z = nz; else { moved = false; if (go && !m.path) m.losT = 0; }
        /* held up (stopped, or only scraping along something): a stroll ends and it soon picks another way; one that is after somebody stands until it can go on. The legs move only while the body does */
        m.held = Math.hypot(m.x - ox, m.z - oz) < s * (go ? 0.2 : 0.6) ? (m.held || 0) + dt : 0;
        if (m.held > 0.2 && m.st === 'wander') { m.held = 0; m.st = 'idle'; m.wait = 0.15 + this.R() * 0.35; } else if (m.held > 0.2 && m.st === 'flee') { m.held = 0; m.wt = null; m.fwT = 0; }
        const an = m.held > 0.2 || m.st === 'idle' ? A.idle : A.walk; if (m.a !== an) { m.a = an; m.aT = 0; m.mv++; } if (moved) m.mv++; }
      else if (m.a === A.walk) { m.a = A.idle; m.aT = 0; m.mv++; }
    }
    return out;
  }
  // is this one (of near) shown to a player? had: they have it already - then a little farther, so that nothing comes and goes at the edge
  shown(p, m, had) { const x = Math.abs(m.x - p.x / 100), z = Math.abs(m.z - p.z / 100); const ax = Math.max(SF.AX, (p.sx || 0) + 1); return m.T.ani ? had ? x < ax + 4 && z < SF.AZ + 4 : x < ax && z < SF.AZ : had || m.T.boss || x < SF.X && z < SF.Z; }
  // the monsters a player is shown, as rows: [id, type, x cm, z cm, dir, anim, hp, max, flags (2 comes in seeking, 4 frozen stiff, 8 after somebody, from 16 on: LK), its own numbers or 0, tenths of a second it is still coming up]
  row(m) { const own = m.T !== MT[m.type] && (m.T.lv !== MT[m.type].lv || m.T.ac !== MT[m.type].ac || m.T.mr !== MT[m.type].mr) ? [m.T.lv, m.T.ac, m.T.mr] : 0, up = m.up > REGION.RISE.W ? Math.max(1, Math.round((m.up - REGION.RISE.W) * 10)) : 0; return [m.id, m.type, Math.round(m.x * 100), Math.round(m.z * 100), m.d, this.code(m), Math.ceil(m.hp), m.max, (m.seek ? 2 : 0) | (m.chill > 0 ? 4 : 0) | (m.st === 'chase' ? 8 : 0) | (m.lk | 0) << 4].concat(up ? [own, up] : own ? [own] : []); }   /* the last: one born before the owner changed its kind keeps its numbers */
  squares() { let g = this.mg; const C = 32; if (!g) { g = this.mg = new Map(); for (const m of this.mobs.values()) { const k = Math.floor(m.x / C) * 65536 + Math.floor(m.z / C); let c = g.get(k); if (!c) g.set(k, c = []); c.push(m); } } return g; }   /* the monsters in squares of 32 m: built once a tick, used by every player */
  near(p) { const px = p.x / 100, pz = p.z / 100, L = [], C = 32, g = this.squares();
    const i0 = Math.floor((px - SF.FX) / C), i1 = Math.floor((px + SF.FX) / C), j0 = Math.floor((pz - SF.FZ) / C), j1 = Math.floor((pz + SF.FZ) / C);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const c = g.get(i * 65536 + j); if (c) for (const m of c) if (!m.gone && Math.abs(m.x - px) < SF.FX && Math.abs(m.z - pz) < SF.FZ) L.push(m); } return L; }
}
const halfOf = s => Math.max(SF.SX, Math.min(SF.SXM, s / 100 || 0));   /* half a screen's width: cm as the page says it → metres that count */
module.exports = { halfOf, heldFor, HOLD, Wild, SF, FILL, sfH, sfRich, A, AV, mrEv, dbChance, LK };
