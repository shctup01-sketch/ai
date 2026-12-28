'use strict';
// Server-side monsters: spawning (with the 5% elite roll) and the AI from the client's
// updateMobs(): idle -> wander -> chase -> bite -> home when the target dies or is safe (full heal), also home when the target gets away, plus respawn timers.
// Multiplayer differences: a mob chases one target player (the first one in aggro range or the
// first one to hit it) and remembers damage per player so the top damage dealer owns the drops.
const R = require('../shared/rules');
const { KIND, MOB_ANIM: A } = require('../shared/protocol');

const AI = R.mobAI;

function makeMob(id, type, home, col, rnd) {
  const T = R.mobs[type];
  const boost = !T.elite && !T.boss && rnd() < R.elite.chance;     // random elite: young/grey only
  const [x, z] = col.free(home[0], home[1], rnd);
  const flat = boost ? Math.round(T.dmg[2] * R.elite.dmg) : T.dmg[2];
  const hp = boost ? Math.round(T.hp * R.elite.hp) : T.hp;
  return {
    id, kind: KIND.mob, type, name: (boost ? R.elite.prefix : '') + T.name,
    elite: !!(T.elite || boost), boost, boss: !!T.boss,
    size: T.boss || T.sc >= 1.3 ? 'large' : 'small', lv: T.lv, ac: T.ac, hitB: T.hitB, dmg: [T.dmg[0], T.dmg[1], flat],
    x, z, d: Math.floor(rnd() * 8), a: A.idle, hp, max: hp, r: AI.radius * T.sc,
    home, state: 'idle', wait: 1 + rnd() * 3, wt: [0, 0], cool: 0, animT: 0, biteT: -1,
    tgt: null, dmgBy: new Map(), dead: false, deadT: 0,
    _cell: -1, _slot: 0, net: null, mask: 0, uRow: null,
  };
}

function makeScare(id, p) {
  const S = R.scare;
  return { id, kind: KIND.scare, type: 'scare', name: S.name, elite: false, boost: false, boss: false, size: S.size, lv: S.lv, ac: S.ac,
    x: p[0], z: p[1], d: 0, a: 0, hp: S.hp, max: S.hp, r: S.r, dead: false, dmgBy: null, _cell: -1, _slot: 0, net: null, mask: 0, uRow: null };
}

const dirOf = (dx, dz) => ((Math.round(Math.atan2(dx, dz) / (Math.PI / 4)) % 8) + 8) % 8;

// Nearest living player in aggro range outside safe regions (reused closure state, no allocation).
let qBest = null, qBd = 0;
const qFn = (e, d2) => { if (e.kind === KIND.player && !e.dead && !e.safe && d2 < qBd) { qBd = d2; qBest = e; } };
function nearestPlayer(zone, x, z, r) { qBest = null; qBd = r * r; zone.grid.each(x, z, r, qFn); return qBest; }
let anyNear = false;
const anyFn = e => { if (e.kind === KIND.player) anyNear = true; };
function playerNear(zone, x, z, r) { anyNear = false; zone.grid.each(x, z, r, anyFn); return anyNear; }

function goHome(m) { m.state = 'home'; m.tgt = null; m.hp = m.max; m.dmgBy.clear(); }

// One AI step. Returns nothing; emits events through zone.
function tickMob(zone, m, dt) {
  if (m.kind === KIND.scare) return;
  if (m.dead) { m.deadT += dt; if (m.backAt ? Date.now() >= m.backAt : m.deadT > R.mobs[m.type].re) { m.backAt = 0; zone.respawn(m); } return; }   // a boss waits for its next hour (zone.js sets backAt)
  if (m.animT > 0) { m.animT -= dt; if (m.animT <= 0) { m.animT = 0; m.a = A.idle; } }
  if (m.biteT >= 0) {           // bite lands at the hit frame if the target is still close
    m.biteT -= dt;
    if (m.biteT < 0) { const p = m.tgt; if (p && !p.dead && Math.hypot(p.x - m.x, p.z - m.z) < AI.atkHit + m.r + R.move.radius) zone.mobAttack(m, p); }
  }
  m.cool = Math.max(0, m.cool - dt);
  // idle mobs far from every player do nothing (cheap channels when the map is empty)
  if (m.state !== 'chase' && m.state !== 'home' && !playerNear(zone, m.x, m.z, AI.sleepR)) return;
  const T = R.mobs[m.type];
  if (m.state !== 'chase' && m.state !== 'home' && T.aggro > 0) {
    const p = nearestPlayer(zone, m.x, m.z, T.aggro);
    if (p) { m.state = 'chase'; m.tgt = p; }
  }
  let p = m.tgt;
  if (m.state === 'chase' && (!p || p.dead || p.gone || p.safe)) { goHome(m); p = null; }   // no leash: only a dead, gone or safe target sends it home
  else if (m.state === 'chase' && Math.hypot(p.x - m.x, p.z - m.z) > AI.giveUp) { goHome(m); p = null; }   // the target got away: back to its spawn point (the respawn uses m.home, so it must not drift)
  const busy = m.a === A.atk || m.a === A.hit;
  if (busy) return;
  let vx = 0, vz = 0, mv = 0;
  if (m.state === 'chase') {
    const dx = p.x - m.x, dz = p.z - m.z, d = Math.hypot(dx, dz);
    if (d > AI.atkStart + m.r + R.move.radius) { vx = dx / d; vz = dz / d; mv = T.mv ? T.mv[0] : m.boss ? AI.speedChaseBoss : AI.speedChase; }
    else {
      m.d = dirOf(dx, dz);
      if (m.cool <= 0) { m.a = A.atk; m.animT = AI.atkAnim; m.biteT = AI.atkWindup; m.cool = AI.atkCool[0] + zone.rnd() * AI.atkCool[1]; }
    }
  } else if (m.state === 'home') {
    const dx = m.home[0] - m.x, dz = m.home[1] - m.z, d = Math.hypot(dx, dz);
    if (d < AI.homeArrive) m.state = 'idle'; else { vx = dx / d; vz = dz / d; mv = T.mv ? T.mv[0] * 0.75 : AI.speedHome; }
  } else if (m.state === 'wander') {
    const dx = m.wt[0] - m.x, dz = m.wt[1] - m.z, d = Math.hypot(dx, dz);
    if (d < 0.3) { m.state = 'idle'; m.wait = AI.idleWait[0] + zone.rnd() * AI.idleWait[1]; } else { vx = dx / d; vz = dz / d; mv = T.mv ? T.mv[1] : AI.speedWander; }
  } else {
    m.wait -= dt;
    if (m.wait <= 0) {
      const ang = zone.rnd() * 6.28, r = AI.wanderR[0] + zone.rnd() * AI.wanderR[1];
      m.wt[0] = m.home[0] + Math.cos(ang) * r; m.wt[1] = m.home[1] + Math.sin(ang) * r;
      m.state = zone.col.blocked(m.wt[0], m.wt[1], 0.5) ? 'idle' : 'wander'; m.wait = 1;
    }
  }
  if (mv) {
    m.d = dirOf(vx, vz);
    if (!zone.col.move(m, vx * mv * dt, vz * mv * dt, m.r) && m.state === 'wander') m.state = 'idle';
    m.a = A.walk; zone.grid.move(m);
  } else if (m.a === A.walk) m.a = A.idle;
}

// Mob got hit (or missed) by player p: stagger, start chasing p if it had no live target.
function onHurt(m, p, dmg) {
  if (m.kind !== KIND.mob) return;
  if (dmg > 0) {
    m.dmgBy.set(p.id, (m.dmgBy.get(p.id) || 0) + dmg);
    if (m.a !== A.atk) { m.a = A.hit; m.animT = AI.hitStagger; }
  }
  if (m.state !== 'chase' || !m.tgt || m.tgt.dead || m.tgt.gone) { m.state = 'chase'; m.tgt = p; }
}

// Top damage dealer among players still present (drops & exp owner).
function ownerOf(m, players) {
  let best = null, bd = 0;
  for (const [pid, d] of m.dmgBy) { const p = players.get(pid); if (p && d > bd) { bd = d; best = p; } }
  return best;
}

module.exports = { makeMob, makeScare, tickMob, onHurt, ownerOf, dirOf };
