'use strict';
// 파티: up to PR.max players of one realm who hunt together. All of it is kept and judged here; the client only asks (pty) and draws what comes back.
// It lives in memory, as in Lineage Classic: a restart of the server (or staying away longer than PR.graceSec) ends one's place in it. The numbers: shared/party.json.
//
// client -> server  {t:'pty', k: ...}                          server -> client  {t:'pty', k: ...}
//   inv  {n, md}   invite by name (md: how loot is shared,       ru   {...}   the rules (once, on entering)
//                  heard only while no party exists yet)        st   {id, ld, md, me, L}  the party: L rows [name, class, level, away, live id]; L null: in none
//   yes  {i} no {i}  answer invitation i                         v    {id, L}  what changed: [row, hp %, mp %, 1 down, x m, z m]
//   out              leave                                       ask  {i, n, c, lv, m, md, s}  someone invites me
//   kick {n}  lead {n}   the leader's: put out, hand over        say  {c, n}  something happened (join, left, kick, lead, end ...)
//   mp   {v}         my MP in percent (only shown)               err  {c}     why not
//   shut {v}         1: I take no invitations
//
// What others may ask of it: kin(a, b), bond(a, b) and allies(a, {r}) for skills on friends, split() for a kill, side() for whose damage counts together.
const E = require('./econ'), PR = require('../shared/party.json');
const { Bucket } = require('./ratelimit');
const pct = (v, m) => Math.max(0, Math.min(100, Math.ceil(v / Math.max(1, m) * 100)));

const DO = new Map([['inv', 'ask'], ['yes', 'yes'], ['no', 'no'], ['out', 'out'], ['kick', 'kick'], ['lead', 'hand'], ['shut', 'shut']]);   /* what a client may ask for, and nothing else of the class */

class Party {
  // live: the world (byName, gidOf, send) · rules: other numbers than the file's (tests) · R: random
  constructor(live, rules) { this.live = live; this.ru = Object.assign({}, PR, rules || {}); this.of = new Map(); this.all = new Set(); this.asks = new Map(); this.not = new Map(); this.nid = 1; this.aid = 1; }
  rules() { const o = {}; for (const k in this.ru) if (!/about$/i.test(k)) o[k] = this.ru[k]; return o; }
  say(p, k, o) { if (p) this.live.send(p, Object.assign({ t: 'pty', k }, o)); }
  err(p, c, n) { this.say(p, 'err', { c, n }); }
  tell(P, k, o, but) { for (const m of P.m) if (m.p && m !== but) this.say(m.p, k, o); }
  mem(P, cid) { return P.m.find(m => m.cid === cid) || null; }
  lead(P) { return P.m.find(m => m.cid === P.ld); }

  // ---- what a client asks
  msg(p, m, now) {
    if (!p.ptB) p.ptB = new Bucket(2, 8, now);
    if (m.k === 'mp') { const v = +m.v; if (Number.isFinite(v)) p.mpP = Math.max(0, Math.min(100, Math.round(v))); return; }
    if (!p.ptB.take(now)) return this.err(p, 'slow');
    const f = DO.get(m.k); if (f) this[f](p, m, now); }
  shut(p, m) { p.ptNo = m.v ? 1 : 0; }
  ask(p, m, now) {
    const n = typeof m.n === 'string' ? m.n.trim().slice(0, 24) : '', q = n && this.live.byName.get(p.realm.id + ':' + n.toLowerCase()), P = this.of.get(p.cid);
    if (P && P.ld !== p.cid) return this.err(p, 'lead'); if (!q || !q.id) return this.err(p, 'none', n); if (q === p) return this.err(p, 'self');
    if (this.of.has(q.cid)) return this.err(p, P && this.of.get(q.cid) === P ? 'mine' : 'taken', q.nm); if (P && P.m.length >= this.ru.max) return this.err(p, 'full');
    const w = (this.not.get(p.cid + '>' + q.cid) || 0) - now; if (w > 0) return this.err(p, 'wait', q.nm);
    if (q.ptNo) return this.err(p, 'shut', q.nm); const was = this.asks.get(q.cid); if (was && was.until > now) return this.err(p, was.from === p.cid ? 'sent' : 'busy', q.nm);
    const md = P ? P.md : m.md === 'free' || m.md === 'auto' ? m.md : this.ru.loot, a = { i: this.aid++, from: p.cid, md, until: now + this.ru.askSec }; this.asks.set(q.cid, a);
    this.say(q, 'ask', { i: a.i, n: p.nm, c: E.tagOf(p.ch, p.jobS), lv: p.lvS || 1, m: P ? P.m.length : 1, md, s: this.ru.askSec }); this.say(p, 'say', { c: 'ask', n: q.nm }); }
  // the invitation this player really holds (never one named by the client alone), used up by the answer
  take(p, m, now) { const a = this.asks.get(p.cid); if (!a || a.i !== m.i) return null; this.asks.delete(p.cid); return a.until > now ? a : null; }
  no(p, m, now) { const a = this.take(p, m, now); if (!a) return; if (this.not.size > 5000) for (const [k, t] of this.not) if (t < now) this.not.delete(k); this.not.set(a.from + '>' + p.cid, now + this.ru.againSec); this.say(this.who(p.realm, a.from), 'say', { c: 'no', n: p.nm }); }
  yes(p, m, now) {
    const a = this.take(p, m, now); if (!a) return this.err(p, 'late'); if (this.of.has(p.cid)) return this.err(p, 'in');
    const o = this.who(p.realm, a.from); if (!o) return this.err(p, 'late'); let P = this.of.get(o.cid);   /* the one who asked: still here, and still free to take someone in */
    if (P && P.ld !== o.cid) return this.err(p, 'late'); if (P && P.m.length >= this.ru.max) return this.err(p, 'full');
    if (!P) { P = { id: this.nid++, srv: o.realm.id, ld: o.cid, md: a.md, m: [] }; this.all.add(P); this.add(P, o); }
    this.add(P, p); this.tell(P, 'say', { c: 'join', n: p.nm }); this.state(P); }
  out(p) { const P = this.of.get(p.cid); if (P) this.drop(P, this.mem(P, p.cid), 'left'); }
  kick(p, m) { const P = this.of.get(p.cid); if (!P || P.ld !== p.cid) return this.err(p, 'lead'); const q = P.m.find(o => o.nm === m.n); if (q && q.cid !== p.cid) this.drop(P, q, 'kick'); }
  hand(p, m) { const P = this.of.get(p.cid); if (!P || P.ld !== p.cid) return this.err(p, 'lead'); const q = P.m.find(o => o.nm === m.n); if (!q || q.cid === p.cid) return; if (!q.p) return this.err(p, 'away', q.nm); P.ld = q.cid; this.tell(P, 'say', { c: 'lead', n: q.nm }); this.state(P); }

  // ---- coming, going, coming back
  who(realm, cid) { for (const q of realm.ps.values()) if (q.cid === cid) return q; return null; }
  add(P, p) { this.of.set(p.cid, P); P.m.push({ cid: p.cid, nm: p.nm, tg: E.tagOf(p.ch, p.jobS), lv: p.lvS || 1, p, off: 0, k: '' }); }
  drop(P, m, why) {
    const i = P.m.indexOf(m); if (i < 0) return; P.m.splice(i, 1); this.of.delete(m.cid); if (m.p) { this.say(m.p, 'say', { c: why === 'kick' ? 'kicked' : 'gone' }); this.say(m.p, 'st', { L: null }); }
    this.tell(P, 'say', { c: why, n: m.nm });
    if (P.m.length < 2) { this.tell(P, 'say', { c: 'end' }); this.tell(P, 'st', { L: null }); for (const o of P.m) this.of.delete(o.cid); P.m = []; this.all.delete(P); return; }
    if (P.ld === m.cid) { const o = P.m.find(q => q.p) || P.m[0]; P.ld = o.cid; this.tell(P, 'say', { c: 'lead', n: o.nm }); }   /* the next one who came, of those who are here */
    this.state(P); }
  // entered the world: the rules, and the place kept for them in their party
  back(p) { const P = this.of.get(p.cid); this.say(p, 'ru', Object.assign(this.rules(), { in: P && P.srv === p.realm.id ? 1 : 0 })); if (!P) return; if (P.srv !== p.realm.id) return this.drop(P, this.mem(P, p.cid), 'left'); const m = this.mem(P, p.cid); m.p = p; m.off = 0; m.k = ''; this.state(P); }
  // left the world: the invitation goes, the place in the party waits a while
  gone(p, now) { this.asks.delete(p.cid); const P = this.of.get(p.cid), m = P && this.mem(P, p.cid); if (!m || m.p !== p) return; m.p = null; m.off = now; this.state(P); }

  // this character is not coming back (it waits to be deleted: chardel.js, or its account left): no place is kept for it
  forget(cid) { this.asks.delete(cid); const P = this.of.get(cid); if (P) this.drop(P, this.mem(P, cid), 'left'); }

  // ---- what the members see: everything when who is in it changed, twice a second only what moved
  state(P) { const L = P.m.map(m => [m.nm, m.tg, m.lv, m.p ? 0 : 1, m.p ? m.p.id : 0]), ld = (this.lead(P) || P.m[0]).nm; P.m.forEach((m, i) => { m.k = ''; if (m.p) this.say(m.p, 'st', { id: P.id, ld, md: P.md, me: i, L }); }); this.vit(P); }
  vit(P) { const L = []; P.m.forEach((m, i) => { const p = m.p; if (!p) return; const r = [i, p.dead || p.down ? 0 : p.hpE == null ? 100 : pct(p.hpE, p.hm), p.mpP == null ? 100 : p.mpP, p.dead || p.down ? 1 : 0, Math.round(p.x / 100), Math.round(p.z / 100)], k = r.join(); if (k !== m.k) { m.k = k; L.push(r); } });
    if (L.length) this.tell(P, 'v', { id: P.id, L }); }
  tick(now) {
    for (const P of [...this.all]) { let ch = 0;
      for (const m of P.m.slice()) { if (!P.m.length) break; if (!m.p) { if (now - m.off > this.ru.graceSec) this.drop(P, m, 'lost'); continue; } const lv = m.p.lvS || 1, tg = E.tagOf(m.p.ch, m.p.jobS); if (lv !== m.lv || tg !== m.tg) { m.lv = lv; m.tg = tg; ch = 1; } }
      if (P.m.length) { if (ch) this.state(P); else this.vit(P); } }
    if (this.asks.size) for (const [c, a] of this.asks) if (a.until <= now) this.asks.delete(c); }
  // everyone of p's party who is here, p too (null: in none)
  mates(p) { const P = this.of.get(p.cid); return P ? P.m.filter(m => m.p).map(m => m.p) : null; }

  // ---- a kill (not a boss: those go by each one's own part). Those who share it: the members alive within PR.range of it; the one who earned it always does.
  // Returns null (nobody to share with) or [{cid, sh}] - sh: the part of the monster's EXP, by level to the power expPower, the whole grown by expBonus for each one more
  split(srv, cid, k) { const P = this.of.get(cid); if (!P || P.srv !== srv) return null;
    const L = P.m.filter(m => m.cid === cid || m.p && !m.p.dead && !m.p.down && Math.hypot(m.p.x / 100 - k.x, m.p.z / 100 - k.z) <= this.ru.range); if (L.length < 2) return null;
    const w = m => Math.pow(Math.max(1, m.lv), this.ru.expPower), all = L.reduce((a, m) => a + w(m), 0), g = 1 + this.ru.expBonus * (L.length - 1);
    return { md: P.md, L: L.map(m => ({ cid: m.cid, p: m.p, sh: w(m) / all * g })) }; }
  // whose damage on a monster counts together
  side(cid) { const P = this.of.get(cid); return P ? 'p' + P.id : cid; }

  // ---- for skills on friends (치유폭풍, 힐, 버프). a, b: players in the world.
  // kin: are the two in one party or one guild ('party', 'guild' or '')
  kin(a, b) { if (!a || !b || a === b || a.realm !== b.realm) return ''; const P = this.of.get(a.cid); if (P && this.of.get(b.cid) === P) return 'party'; const g = this.live.gidOf ? this.live.gidOf(a.cid) : 0; return g && g === this.live.gidOf(b.cid) ? 'guild' : ''; }
  // bond: everything about the two at once - in one party, in one guild, how far apart (m), on one screen (PR.view), and whether b stands
  bond(a, b) { const same = !!a && !!b && a.realm === b.realm, P = same && this.of.get(a.cid), dx = same ? Math.abs(a.x - b.x) / 100 : 1e9, dz = same ? Math.abs(a.z - b.z) / 100 : 1e9, g = same && a !== b && this.live.gidOf ? this.live.gidOf(a.cid) : 0;
    return { self: same && a === b, party: !!P && this.of.get(b.cid) === P, guild: !!g && g === this.live.gidOf(b.cid), dist: Math.hypot(dx, dz), seen: dx <= this.ru.view[0] && dz <= this.ru.view[1], up: same && !!b.id && !b.dead && !b.down }; }
  // allies: everyone alive near a who is in a's party or guild, each once however they are tied to a, a first (unless o.self is false); by the server's own places.
  // o.r: how near, in metres (without it: a's screen, PR.view) · o.party / o.guild false leaves those out
  allies(a, o) { o = o || {}; const out = o.self === false || a.dead || a.down ? [] : [a], P = this.of.get(a.cid), g = o.guild !== false && this.live.gidOf ? this.live.gidOf(a.cid) : 0; if (!P && !g) return out;
    const r = o.r > 0 ? +o.r : 0; for (const q of a.realm.near(a, r || this.ru.view[0], r || this.ru.view[1])) if (!q.dead && !q.down && (!r || Math.hypot(q.x - a.x, q.z - a.z) <= r * 100) && (o.party !== false && P && this.of.get(q.cid) === P || g && this.live.gidOf(q.cid) === g)) out.push(q); return out; }
}
module.exports = { Party, RULES: PR };
