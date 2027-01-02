'use strict';
// What a boss does beside its plain blow (GD.TECH, index.html BTECH: every number of it is there). Two things, each shown first and each to be walked out of:
//   hook   a line of len metres toward somebody who stands off; when its time is up the nearest one in the line is dragged to the boss, along open ground only. Nobody in it: the hook is stuck for a while, and the boss stands there
//   slam   a cone before the boss; everyone in it when its time is up takes a part of their own maximum
// The aim is taken when the sign begins and does not follow anybody. Who is caught, and where to, is decided here; the page shows it (w.ev: [monster, what to tell those who see it]).
const { GD } = require('./econ');
const TECH = GD.TECH || {}, ATK = 2, FIGHT = 12, ACT = { hook: 'hook', pull: 'pull', open: 'open', slam: 'slam', rest: 'rest' };
const dir8 = (x, z) => ((Math.round(Math.atan2(x, z) / (Math.PI / 4)) % 8) + 8) % 8, r3 = n => Math.round(n * 1000) / 1000;
const S = m => m.raid ? TECH[m.type] : undefined;
const inFight = (m, q, now) => { const b = m.rb.get(q.cid); return !!(b && b.last && now - b.last <= FIGHT) || !!(m.hl && m.hl.has(q.cid)); };

// what those who see it are told. l: ms that are left of it, so that one who comes in the middle sees the rest
const word = (m, now) => { const c = m.tc; return c && Object.assign({ t: 'bt', id: m.id, k: c.k, s: c.s, a: r3(Math.atan2(c.x, c.z)), l: Math.max(0, Math.round((c.t - now) * 1000)) }, c.n ? { n: Math.round(c.n * 10) / 10 } : null, c.q ? { q: c.q } : null, c.p); };
const say = (w, m, now, more) => { w.ev.push([m, Object.assign(word(m, now), more)]); };
function put(w, m, now, k, s, sec, o) { const same = m.tc && m.tc.k === k ? m.tc : null; m.tc = Object.assign({ k, s, t: now + sec, x: 0, z: 1 }, same && { x: same.x, z: same.z, n: same.n, q: same.q }, o); m.a = ATK; m.av = ACT[s === 'tell' ? k : s]; m.aT = 0; m.hitDone = 1; m.path = null; m.d = dir8(m.tc.x, m.tc.z); m.mv++; }
// over, one way or the other: it stands as after a plain blow, and a knight who called it meanwhile has its eye now
function end(w, m, now, cut) { if (!m.tc) return; m.tc = null; m.tcT = now; if (cut) w.ev.push([m, { t: 'bt', id: m.id, s: 'x' }]); if (m.dead) return; m.a = 0; m.aT = 0; m.av = null; m.mv++; m.cool = Math.max(m.cool, 0.5); w.heed(m, now); }

// how far a line goes over open ground
function reach(w, m, x, z, n) { let d = 0; while (d < n && !w.T.blocked(m.x + x * (d + 0.5), m.z + z * (d + 0.5), 0.1)) d += 0.5; return Math.min(n, d); }
const foes = (w, m, r) => w.around(m.x, m.z, r).filter(q => !q.dead && !q.pet && !q.safe);

function hook(w, m, now) { const H = S(m).hook, L = foes(w, m, H.b).filter(q => { const x = q.x / 100, z = q.z / 100, d = Math.hypot(x - m.x, z - m.z); return d >= H.a && d <= H.b && inFight(m, q, now) && Math.hypot(x - m.home[0], z - m.home[1]) <= (m.far || 1e9) && w.canHit(m, q) && w.T.clearLine(m.x, m.z, x, z); }); if (!L.length) return false;
  const q = L[Math.floor(w.R() * L.length)], x = q.x / 100 - m.x, z = q.z / 100 - m.z, d = Math.hypot(x, z); m.hkT = now + H.cd; put(w, m, now, 'hook', 'tell', H.t, { x: x / d, z: z / d, n: Math.max(d, reach(w, m, x / d, z / d, H.b)) }); say(w, m, now, { w: H.w }); return true; }
function slam(w, m, now, x, z) { const L = S(m).slam, a = L.off ? (dir8(x, z) * 45 - L.off) * Math.PI / 180 : Math.atan2(x, z);   /* off: the cone lies so many degrees to its right of the way it faces, one of eight (the broken floor is drawn for these) */ m.slT = now + L.cd; m.tc = null; put(w, m, now, 'slam', 'tell', L.t, { x: Math.sin(a), z: Math.cos(a), n: L.r }); say(w, m, now, { w: L.arc }); return true; }

// the hook lands: the nearest in the line. It is dragged straight at the boss (clearLine: the whole way is open)
function thrown(w, m, now) { const H = S(m).hook, c = m.tc; let b = null, bd = 1e9; for (const q of foes(w, m, c.n + 1)) { const x = q.x / 100 - m.x, z = q.z / 100 - m.z, al = x * c.x + z * c.z; if (al <= 0 || al > c.n || Math.abs(x * c.z - z * c.x) > H.w / 2 || al >= bd || !w.canHit(m, q) || !w.T.clearLine(m.x, m.z, q.x / 100, q.z / 100)) continue; b = q; bd = al; }
  if (!b) { put(w, m, now, 'hook', 'open', H.miss, { q: 0 }); return say(w, m, now); }
  const x0 = b.x / 100, z0 = b.z / 100, d = Math.hypot(x0 - m.x, z0 - m.z), ux = (m.x - x0) / d, uz = (m.z - z0) / d; const go = Math.max(0, d - H.to);
  b.x = Math.round((x0 + ux * go) * 100); b.z = Math.round((z0 + uz * go) * 100); if (w.drag) w.drag(b); b.pullT = b.dragT = now + H.fly + H.free; b.drG = Math.round(now * 1000); m.tcQ = b; put(w, m, now, 'hook', 'pull', H.fly + H.free, { q: b.id || 0, n: d, p: { x: b.x, z: b.z, x0: Math.round(x0 * 100), z0: Math.round(z0 * 100), f: Math.round(H.fly * 1000), g: b.drG } }); say(w, m, now); }
// the axe comes down
function down(w, m, now, out) { const L = S(m).slam, c = m.tc, half = Math.cos(L.arc / 360 * Math.PI); for (const q of foes(w, m, L.r + 1)) { const x = q.x / 100 - m.x, z = q.z / 100 - m.z, d = Math.hypot(x, z); if (d > L.r || (d > 0.4 && (x * c.x + z * c.z) / d < half) || !w.canHit(m, q)) continue;
    const kn = /^knight/.test(q.ch || ''), f = q.def || {}, max = q.hm || ((GD.HPL || {})[(q.ch || 'knight').split('_')[0]] || [])[f.lv || 1] || 100; out.push([q, m, Math.max(1, Math.round(max * (kn ? L.kn : L.hit) * m.dm / m.raid.dm) - (f.dr || 0)), 'slam']); }
  put(w, m, now, 'slam', 'rest', L.rest); say(w, m, now); }

// once a tick, before the plain blow. True: it is busy with one of the two
function step(w, m, now, Q, out) { const T = S(m); if (!T) return false; const c = m.tc;
  if (!m.cbT) { if (c) end(w, m, now, 1); m.hkT = 0; return false; } if (!m.hkT) { m.hkT = now + T.hook.first; m.slT = now + T.slam.first; }
  if (c) { m.fgT = now; if (now < c.t + (c.s === 'tell' ? T.late : 0)) return true;   /* late: a word takes its time both ways; who is outside on their own screen when the sign is over is outside here too */
    if (c.s === 'tell') { if (c.k === 'hook') thrown(w, m, now); else down(w, m, now, out); return true; }
    if (c.s === 'pull') { const q = m.tcQ; m.tcQ = null; if (now >= m.slT - T.slam.early && q && !q.dead && !q.safe && w.pset.has(q)) return slam(w, m, now, q.x / 100 - m.x, q.z / 100 - m.z); }
    end(w, m, now); return true; }
  if (m.st !== 'chase' || !Q || m.a === ATK || m.stun > 0 || m.cool > 0 || now - (m.tcT || 0) < T.gap) return false;
  if (now >= m.hkT && !(m.root > 0) && hook(w, m, now)) return true; const x = Q.x / 100 - m.x, z = Q.z / 100 - m.z;
  return now >= m.slT && !Q.pet && Math.hypot(x, z) <= T.slam.near && slam(w, m, now, x, z); }


module.exports = { TECH, step, end, word };
