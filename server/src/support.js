'use strict';
// Skills on friends (the druid's): healing and blessings that land on another player are judged here, never by the caster's client.
//   client -> server   sp {k: skill (its place in SKNET), to: player id | 0 (oneself), pt: summon index}      a skill on everyone near (치유폭풍, 생명의 숲, 대지의 숨결): neither
//   server -> client   fh {k, v, nm, q}  healed (to the one healed)        fb {k, s, nm}  blessed for s seconds (to the one blessed)
//                      fr {k, id, nm, v, h, m, n, q}  what it did (to the caster)       fn {k, c}  refused: the client gives the MP and the cooldown back
// What the caster's client still does by itself: the caster's own HP and own blessings, and its summons on the screen. The 50% cut of 세계수의 가호 is taken here for everyone, the caster too.
// How much is healed comes from the saved level and 주문력 (E.spOf); it goes into the server's count of the HP (hpE) at once. Cooldowns and MP by the server's own count:
// the pool holds and fills a little more than the best druid's can (own MP, 엠틱 with the potion, the eagle), so an honest client is never refused.
const E = require('./econ');
const RANGE = 14, SLACK = 2, HEALK = 0.03;
const dice = (n, s, R) => { let t = 0; for (let i = 0; i < n; i++) t += 1 + Math.floor(R() * s); return t; };
const SK = {
  n_heal: { one: 1, heal: (L, R) => dice(3, 8, R) + L * 2 }, n_regen: { one: 1, dur: 15, hot: L => 6 + L * 0.6 }, n_bark: { one: 1, dur: 180 }, n_wild: { one: 1, dur: 120 }, n_ward: { one: 1, dur: 30, self: 1 },
  n_storm: { r: 18, heal: (L, R) => dice(3, 10, R) + L * 2 }, n_grove: { r: 5, zone: 8, heal: L => 4 + L * 0.5 }, n_breath: { r: 8, part: 0.6 } };
const D = Object.create(null); for (const s of (E.GD.SKD || {}).archer || []) if (SK[s.id]) D[s.id] = Object.assign({ cd: s.cd || 0, mp: s.mp || 0, sb: s.sb || 0 }, SK[s.id]);
const NAMES = (() => { const L = [], G = E.GD.SKD || {}; for (const c of Object.keys(G).sort()) for (const k of G[c]) if (!L.includes(k.id)) L.push(k.id); return L; })();

// a blow on a summon: 바크 스킨 a fifth less, 세계수의 가호 half
const petCut = (h, v, now) => v * (h.bk > now ? 0.8 : 1) * (h.wd > now ? 0.5 : 1);

class Support {
  constructor(live) { this.live = live; this.zones = new Map(); this.stats = { n: 0, no: 0, healed: 0 }; }
  pool(p, now) { const L = p.lvS || 1, X = E.ITX.v, cap = 60 + 8.5 * L + (X ? X.mp : 0); if (p.spB == null) { p.spB = cap; p.spT = now; } p.spB = Math.min(cap, p.spB + (now - p.spT) * (2.5 + (2 + L / 10 + (X ? X.mpr : 0)) / 3)); p.spT = now; return p.spB; }
  no(p, k, c) { this.stats.no++; this.live.send(p, { t: 'fn', k, c }); }
  msg(p, m, now) {
    const k = m.k | 0, id = NAMES[k], S = D[id]; if (!S || !p.realm || !p.realm.wild) return; if (p.dead || p.down) return this.no(p, k, 'down');
    if (p.jobS !== 'd') return this.no(p, k, 'sk'); if (!(p.skl && p.skl.has(id))) { if (now - (p.sklT || 0) >= 2) { p.sklT = now; const row = this.live.db.char(p.cid); if (row) this.live.capSet(p, row); } if (!(p.skl && p.skl.has(id))) return this.no(p, k, 'sk'); }
    let q = null, pet = null; if (S.one) {
      if (m.pt != null) { const i = m.pt | 0; pet = p.pets && p.pets[i] && !p.pets[i].dead && p.petH && p.petH[i]; if (!pet) return; }
      else if (m.to | 0) { q = p.realm.ps.get(m.to | 0); const c = this.why(p, q); if (c) return this.no(p, k, c); if (S.heal && q.hpE >= q.hm - 0.5) return this.no(p, k, 'full'); }
      else if (S.self) q = p; else return; }
    const cd = p.cdS || (p.cdS = {}); if (now - (cd[id] || -1e9) < Math.max(0.5, S.cd * 0.9)) return this.no(p, k, 'cd'); if (this.pool(p, now) < S.mp) return this.no(p, k, 'mp'); p.spB -= S.mp; cd[id] = now; this.stats.n++;
    const L = p.lvS || 1, sp = 1 + (p.spS || 0) * HEALK, R = this.live.R;
    if (pet) return this.onPet(p, pet, id, S, L, sp, now);
    if (S.one) {
      if (S.heal) { const v = this.heal(q, S.heal(L, R) * sp, p, now); this.live.send(q, { t: 'fh', k, v, nm: p.nm }); this.live.send(p, { t: 'fr', k, id: q.id, nm: q.nm, v, h: Math.ceil(q.hpE), m: Math.round(q.hm) }); return; }
      if (S.hot) q.rgS = { v: S.hot(L) * sp, n: Math.round(S.dur / 3), t: now + 3, by: p, k };
      if (id === 'n_ward') { q.wdT = now + S.dur; if (q === p) return; }
      this.live.send(q, { t: 'fb', k, s: S.dur, nm: p.nm }); this.live.send(p, { t: 'fr', k, id: q.id, nm: q.nm, v: 0, h: Math.ceil(q.hpE), m: Math.round(q.hm) }); return; }
    // everyone near: party and guild
    if (S.zone) { let Z = this.zones.get(p.realm.id); if (!Z) this.zones.set(p.realm.id, Z = []); if (Z.length < 200) Z.push({ by: p, x: p.x, z: p.z, r: S.r, end: now + S.zone, t: now, v: S.heal(L) * sp, k }); return; }
    if (p.petH) for (const h of p.petH) if (h && h.hp > 0) h.hp = Math.min(this.petMax(p), h.hp + (S.part ? this.petMax(p) * S.part : S.heal(L, R) * sp) * this.pvK(p, now));
    let n = 0, tot = 0; for (const o of this.live.party.allies(p, { r: S.r + 1, self: false })) { if (this.live.duel.apart(p, o)) continue; const v = this.heal(o, S.part ? o.hm * S.part : S.heal(L, R) * sp, p, now); this.live.send(o, { t: 'fh', k, v, nm: p.nm }); n++; tot += v; }
    if (n) this.live.send(p, { t: 'fr', k, v: tot, n, nm: '아군' }); }
  // why this one cannot be helped (null: can). Anyone standing near with nothing between the two; a 보라 or 카오틱 only by their own party or guild
  why(p, q) { if (!q || !q.id || q.realm !== p.realm) return 'gone'; if (q.dead || q.down || q.hpE == null) return 'down'; if (q !== p) { const d = Math.hypot(p.x - q.x, p.z - q.z) / 100; if (d > RANGE + SLACK) return 'far'; if (this.live.duel.apart(p, q)) return 'line';
      if ((q.pk | 0) && !this.live.party.kin(p, q)) return 'red'; const T = this.live.terrain; if (T && T.clearLine && d > 1 && !T.clearLine(p.x / 100, p.z / 100, q.x / 100, q.z / 100, 0.2)) return 'wall'; } return null; }
  // healing on one who is fighting a player is worth less (PVP_HEAL, pvp.js), but not on a duelling ground (duel.js); the summons go by their owner
  pvK(q, now) { return q.pvT > now && !this.live.duel.of(q) ? this.live.pvp.heal : 1; }
  // HP given: only what was missing. The one healed will report the higher HP in a moment, so the bank that watches for healing too fast (vit) is told of it
  heal(q, v, by, now) { if (!q || q.dead || q.down || q.hpE == null || by && by !== q && this.live.duel.apart(by, q)) return 0; v *= this.pvK(q, now); v = Math.max(0, Math.round(Math.min(v, q.hm - q.hpE))); if (!v) return 0; q.hpE += v; q.hb = Math.min((q.hm || 1) * 2, (q.hb || 0) + v); if (q.g) this.live.vt.given(q, v, now); this.stats.healed += v;
    if (by && by !== q && by.realm && by.realm.wild && by.realm.wild.healed) by.realm.wild.healed(by, q, v); return v; }
  petMax(p) { return 70 + 26 * (p.lvS || 1); }
  onPet(p, h, id, S, L, sp, now) { sp *= S.heal || S.hot ? this.pvK(p, now) : 1; if (S.heal) h.hp = Math.min(this.petMax(p), h.hp + S.heal(L, this.live.R) * sp); else if (S.hot) h.hp = Math.min(this.petMax(p), h.hp + S.hot(L) * sp * 5); else if (id === 'n_bark') h.bk = now + S.dur; else if (id === 'n_ward') h.wd = now + S.dur; }
  // 세계수의 가호: a blow is halved, whoever struck it
  cut(q, v, now) { return v > 0 && q.wdT > now ? Math.max(1, Math.round(v * 0.5)) : v; }
  // ten times a second for each realm: healing that goes on for a while
  tick(r, now) {
    for (const q of r.ps.values()) { if (q.wdT && (q.wdT <= now || q.dead || q.down)) q.wdT = 0; const g = q.rgS; if (!g) continue; if (q.dead || q.down) { q.rgS = null; continue; } if (now < g.t) continue; g.t += 3; if (--g.n <= 0) q.rgS = null;
      const v = this.heal(q, g.v, g.by, now); if (v) this.live.send(q, { t: 'fh', k: g.k, v, q: 1 }); }
    const Z = this.zones.get(r.id); if (!Z || !Z.length) return; for (let i = Z.length - 1; i >= 0; i--) { const z = Z[i]; if (now >= z.end || !r.ps.has(z.by.id)) { Z.splice(i, 1); continue; } if (now < z.t) continue; z.t += 1;
      for (const q of r.near(z, z.r, z.r)) { if (q === z.by || q.dead || q.down || Math.hypot(q.x - z.x, q.z - z.z) > z.r * 100 || !this.live.party.kin(z.by, q)) continue; const v = this.heal(q, z.v, z.by, now); if (v) this.live.send(q, { t: 'fh', k: z.k, v, q: 1 }); } } }
}
module.exports = { Support, petCut, SK, RANGE };
