'use strict';
// The duelling ground (대련장): a marked piece of a town where players may strike each other and nobody loses anything.
// Where it is: world.json, the town's own "duel": its corners [[x, z], ...] in metres. A town without one is as safe as ever. All of it is judged here, by the places the server holds.
//
//   who may fight   both inside the same ground. Any level, one guild too; never two of one party (pvp's other rules stay: live.js pvpNo)
//   the price       none: no 성향, no purple or red name, no count of kills, no EXP, nothing dropped. A blow struck here is not remembered either: outside, it excuses nothing
//   a fall          LIE seconds down, then the server stands the fallen one up just outside with full HP. Until the client shows them standing there, nothing it says of place or HP counts
//   just left       struck here and fallen within GRACE seconds, still in the town (a blow on its way as they crossed the line): a fall of the duel
//   how fast        one may take from one other at most RATE of that one's full HP a second, and BANK at once (kept as a share, for each two apart: three on one take three shares)
//                   what is over that is lost. In the field and on the scarecrows nothing is held back
//   healing         from outside to one inside, or the other way, does nothing (support.js)
//
//   server -> client   du {k: 'down', s}  fallen in a duel: up again in s seconds        du {k: 'up', x, z}  standing there (cm), with everything full
const LIE = 3, GRACE = 10, BACK = 60, OUT = 2, RATE = 0.18, BANK = 0.25;

class Duel {
  constructor(live) { this.live = live; this.free = new Map();   /* cid -> {u: until when a fall in this town costs nothing, A: the ground} */
    this.L = []; const W = live.terrain && live.terrain.world; for (const T of W && W.towns || []) { const P = T.duel; if (!Array.isArray(P) || P.length < 3) continue; const X = P.map(q => q[0]), Z = P.map(q => q[1]); this.L.push({ T, P, x0: Math.min(...X), x1: Math.max(...X), z0: Math.min(...Z), z1: Math.max(...Z), out: null }); } }
  // the ground a spot (metres) lies in, or null
  at(x, z) { for (const A of this.L) { if (x < A.x0 || x > A.x1 || z < A.z0 || z > A.z1) continue; let c = false; for (let i = 0, j = A.P.length - 1; i < A.P.length; j = i++) { const [ax, az] = A.P[i], [bx, bz] = A.P[j]; if (az > z !== bz > z && x < (bx - ax) * (z - az) / (bz - az) + ax) c = !c; } if (c) return A; } return null; }
  of(p) { return this.L.length ? this.at(p.x / 100, p.z / 100) : null; }
  // the ground both are in, or null · is there a line between the two?
  both(p, q) { const A = this.of(p); return A && A === this.of(q) ? A : null; }
  apart(p, q) { return this.L.length > 0 && this.of(p) !== this.of(q); }
  // a blow of a duel landed on q
  struck(q, A, now) { if (this.free.size > 5000) for (const [c, f] of this.free) if (f.u < now) this.free.delete(c); this.free.set(q.cid, { u: now + GRACE, A }); }
  // how much of a blow of v from p counts on q here. The shares wait on the struck one, by who strikes: they go when that one falls or leaves the world
  cap(p, q, v, now) { const M = q.duB || (q.duB = new Map()), full = q.hm > 0 ? q.hm : 1; if (M.size > 40) for (const [c, o] of M) if (now - o[1] > BANK / RATE) M.delete(c);   /* one that old is full again */
    let o = M.get(p.cid); if (!o) M.set(p.cid, o = [BANK, now]); o[0] = Math.min(BANK, o[0] + Math.max(0, now - o[1]) * RATE); o[1] = now; const w = Math.min(v, Math.floor(o[0] * full + 1e-6)); o[0] -= w / full; return w; }
  // a blow from anything else: what comes of it is no duel
  other(q) { if (this.free.size) this.free.delete(q.cid); }
  // the ground whose fall this would be, or null
  falls(p, now) { if (!this.L.length) return null; const A = this.of(p); if (A) return A; const f = this.free.get(p.cid); return f && f.u > now && this.live.inTown(p.x / 100, p.z / 100) ? f.A : null; }
  // the open spots just outside, looked for once
  exits(A) { if (A.out) return A.out; const T = this.live.terrain, L = [], n = A.P.length; let s = 0; for (let i = 0; i < n; i++) { const a = A.P[i], b = A.P[(i + 1) % n]; s += a[0] * b[1] - b[0] * a[1]; } s = s > 0 ? 1 : -1;
    for (let i = 0; i < n; i++) { const [ax, az] = A.P[i], [bx, bz] = A.P[(i + 1) % n], d = Math.hypot(bx - ax, bz - az), ux = (bx - ax) / d, uz = (bz - az) / d, ox = uz * s, oz = -ux * s;
      for (let k = 0.5; k < d; k++) { const ex = ax + ux * k, ez = az + uz * k, x = ex + ox * OUT, z = ez + oz * OUT; if (this.at(x, z) || T.blocked(x, z, 0.35) || !this.live.inTown(x, z) || !T.clearLine(ex - ox * 0.5, ez - oz * 0.5, x, z, 0.2) || (A.T.scare || []).some(q => Math.hypot(q[0] - x, q[1] - z) < 1)) continue; L.push([x, z]); } }
    if (!L.length) L.push(A.T.a || A.T.p); return A.out = L; }
  // fallen: the server keeps them from here on
  lie(p, A, now) { p.duB = null; const x = p.x / 100, z = p.z / 100; let b = null, bd = Infinity; for (const q of this.exits(A)) { const d = Math.hypot(q[0] - x, q[1] - z); if (d < bd) { bd = d; b = q; } }
    p.du = { t: now + LIE, x: Math.round(b[0] * 100), z: Math.round(b[1] * 100), up: 0 }; this.free.set(p.cid, { u: now + BACK, A }); this.live.send(p, { t: 'du', k: 'down', s: LIE }); }
  // what a fallen one's client says of itself (mv). true: it does not count
  held(p, m, now) { const D = p.du; if (!D.up || (m.f | 0) & 1 || m.f == null || !(Math.hypot(m.x - D.x, m.z - D.z) <= 300)) return true;
    p.du = null; p.down = 0; p.sawDead = 0; p.dead = false; p.hpE = p.hm; p.hb = (p.hm || 1) * 1.5; p.hbT = p.hpT = now; if (p.g) this.live.vt.whole(p, now); return false; }
  tick(ps, now) { for (const p of ps) { const D = p.du; if (!D || now < D.t) continue; D.t = now + 2;   /* said again every 2 s until the client is seen standing there */
      if (!D.up) { D.up = 1; p.x = D.x; p.z = D.z; p.a = 0; this.live.stir(p); p.realm.place(p); } this.live.send(p, { t: 'du', k: 'up', x: D.x, z: D.z }); } }
  // gone while lying there: the place kept is the one outside
  gone(p) { if (p.du) { p.x = p.du.x; p.z = p.du.z; p.du = null; } }
}
module.exports = { Duel, LIE, GRACE, RATE, BANK };
