'use strict';
// A player's HP by the server's own count: the most it can be, and what may fill it.
//   the most      the class and level (GD.HPL), the gear worn, its sets and the scrolls in force, all from the saved character: the same sum as the client's stats()
//   what fills    a potion drunk (qf), the druid's own healing (sk), a share of the damage dealt, the slow mending of the body, healing from others (support.js), a level reached, standing up again in town.
//                 A skill that takes part of a blow away gives that part back here, for the blow is counted whole when it is sent (live.js)
//   room          a small allowance over all that (ROOM of the maximum, filling again slowly) for words that cross on the way
// Two ways to run, changed in the control room (체력 셈): look (0, the first value) counts beside the count that decides (live.js vit) and only notes what it would have done otherwise;
// on (1) is the count that decides (live.js vitS). A difference by itself never fells anybody: it is held for WAIT_S seconds and then the client is told the HP it has here.
//
// client -> server   qf {k}  a potion was drunk (1 hp1 · 2 hp2 · 3 hp3)      mv {.., q: [n, g, l]}  of the arrows and bolts sent to it: the sum that has come to an end, and of that what a shield stopped and what never reached it
// kept               hp_look: hour, class, cause, how often, how much together, the largest; how often it settled by itself. No names. DAYS days
const E = require('./econ'), { GD, IT } = E;
const POTS = ['hp1', 'hp2', 'hp3'], POT_S = 1.5, ROOM = 0.15, ROOM_S = 40, WAIT_S = 8, WAIT_MAX = 20, DAYS = 7, HOUR = 3600e3;
const UD = new Set(GD.UD || []), RGL = GD.RGL || [3], HPL = GD.HPL || {}, BOLT_M = 14;
const SK = (() => { const o = {}; for (const c in GD.SKD || {}) for (const s of GD.SKD[c]) o[s.id] = s; return o; })(), cdOf = id => (SK[id] || {}).cd || 0, sbOf = id => (SK[id] || {}).sb || 0;
const PART = { k_wall: 0.4, k_will: 1, m_stop: 1 };   /* how much of a blow each takes away while it lasts */
const WHY = { max: '최대 체력', potion: '물약', skill: '치유 기술', up: '일어서기', other: '그 밖' };

// what a saved character's HP goes by. cls: knight · archer · mage, job 'd' for a druid
function facts(d, cls, job, lv) {
  const sum = { hp: 0, hpr: 0, ls: 0, con: 0, udr: 0 }, sets = {}, put = o => { if (o) { for (const k in sum) sum[k] += +o[k] || 0; sum.con += +o.all || 0; } }; let pr = null, shield = 0;
  for (const s in d.eq || {}) { const e = d.eq[s], it = e && IT[e.id]; if (!it) continue; put(it.op); if (it.set) sets[it.set] = (sets[it.set] || 0) + 1; if (it.k === 'shield') shield = 1; if (Array.isArray(it.prc) && it.prc[1] === 'drain') pr = it.prc; }
  for (const s in sets) { const S = (GD.SETS || {})[s]; if (S && sets[s] >= S.n) put(S.o); }
  for (const id in d.bss || {}) if (d.bss[id] > 0 && IT[id]) put(IT[id].op);
  const tab = HPL[job === 'd' ? 'druid' : cls] || HPL.knight || [0, 16], L = Math.max(1, Math.min(tab.length - 1, lv | 0)), skl = d.skl || {}, con = Math.min(40, (+(d.st || {}).con || 0) + sum.con);
  const most = (L > 11 && con >= 14 ? Math.min(14, con - 12) : 1) + Math.max(0, sum.hpr), every = RGL[(cls === 'knight' && L >= 30 ? 11 : Math.max(1, Math.min(10, L))) - 1] || 3;
  return { lv: L, base: tab[L], sp: job === 'd' ? E.spOf(d) : 0, max: Math.max(1, tab[L] + sum.hp), most, rate: most / every, leech: sum.ls / 100 + (cls === 'knight' && skl.k_thirst ? 0.04 : 0), dp: pr ? +pr[0] || 0 : 0, dv: pr ? +pr[2] || 0 : 0, udr: Math.min(75, sum.udr), block: shield && skl.k_guard ? 1 : 0 };
}

// the most it could be with the best of the gear this character owns, worn or in the bag: what holds for a moment when the client has changed gear and the save that shows it is still on its way
function could(d, V) { const best = {}, rings = [], sets = {}; let own = 0, top = 0; const it1 = b => { const it = b && IT[b.id]; if (!it || !it.gear && !it.acc) return; const hp = it.op && +it.op.hp || 0; if (it.set) sets[it.set] = (sets[it.set] || 0) + 1; if (!hp) return; if (it.k === 'ring') rings.push(hp); else best[it.k] = Math.max(best[it.k] || 0, hp); };
  for (const s in d.eq || {}) it1(d.eq[s]); for (const b of Array.isArray(d.bag) ? d.bag : []) it1(b); for (const k in best) top += best[k]; rings.sort((a, b) => b - a); top += (rings[0] || 0) + (rings[1] || 0);
  for (const s in sets) { const S = (GD.SETS || {})[s]; if (S && sets[s] >= S.n && S.o) own += +S.o.hp || 0; } return Math.max(V.max, V.base + top + own); }

class Vital {
  constructor(live) { this.live = live; this.on = 0; this.by = new Map(); this.pots = new Map(); this.last = new Map(); this.rec = new Map(); this.q = null; this.audit = () => {}; this.now = Date.now; this.o = { H: 0, hm: 1, way: 0, tell: 0 }; this.gcH = -1; this.bad = 0; }
  // the control room's part: the switch and the notes live in the database
  open(db, audit) { const d = db.d; this.audit = audit || this.audit;
    d.exec('CREATE TABLE IF NOT EXISTS vital_cfg (k TEXT PRIMARY KEY, v INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS hp_look (h INTEGER NOT NULL, cls TEXT NOT NULL, why TEXT NOT NULL, n INTEGER NOT NULL, sum INTEGER NOT NULL, top INTEGER NOT NULL, soft INTEGER NOT NULL, PRIMARY KEY (h, cls, why))');
    this.q = { set: d.prepare('INSERT OR REPLACE INTO vital_cfg (k, v) VALUES (?, ?)'), put: d.prepare('INSERT INTO hp_look (h, cls, why, n, sum, top, soft) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (h, cls, why) DO UPDATE SET n = n + excluded.n, sum = sum + excluded.sum, top = MAX(top, excluded.top), soft = soft + excluded.soft'),
      old: d.prepare('DELETE FROM hp_look WHERE h < ?'), all: d.prepare('SELECT cls, why, SUM(n) n, SUM(sum) s, MAX(top) top, SUM(soft) soft FROM hp_look WHERE h >= ? GROUP BY cls, why ORDER BY n DESC, cls, why') };
    const r = d.prepare("SELECT v FROM vital_cfg WHERE k = 'on'").get(); this.on = r && Number(r.v) ? 1 : 0; return this; }
  // once a minute: what was noted goes to the database, and what is older than DAYS days goes away
  tick() { if (!this.q) return; const h = Math.floor(this.now() / HOUR); if (this.rec.size) { const L = [...this.rec.values()]; this.rec.clear(); for (const r of L) this.q.put.run(r.h, r.cls, r.why, r.n, Math.round(r.s), Math.round(r.top), r.soft); } if (h !== this.gcH) { this.gcH = h; this.q.old.run(h - DAYS * 24); } }
  view() { this.tick(); const h = Math.floor(this.now() / HOUR); return { on: this.on, days: DAYS, rows: this.q.all.all(h - DAYS * 24).map(r => ({ cls: r.cls, why: r.why, name: WHY[r.why] || r.why, n: Number(r.n), sum: Number(r.s), top: Number(r.top), soft: Number(r.soft) })) }; }
  // the switch. Whoever is in with a page that does not say what this count needs is let go, comes back, and is told to load the page anew (hello)
  set(on, by) { on = on ? 1 : 0; if (on === this.on) return this.view(); const was = this.on; this.q.set.run('on', on); this.on = on; this.audit(by, 'hp.count', '', { on: was }, { on });
    for (const p of [...this.live.all]) { if (!p.id) continue; if (on && !p.g) { p.ws.close(4010, 'version'); continue; } if (p.g) { this.wipe(p.g); if (!on && p.hm) p.hb = p.hm * 1.5; } } return this.view(); }
  note(p, why, v, soft) { const h = Math.floor(this.now() / HOUR), cls = p.jobS === 'd' ? 'druid' : p.clsS || '?', k = h + cls + why; let r = this.rec.get(k); if (!r) this.rec.set(k, r = { h, cls, why, n: 0, s: 0, top: 0, soft: 0 }); if (soft) r.soft++; else { r.n++; r.s += v; if (v > r.top) r.top = v; } }

  // ---- one player's count. H: the HP (look only; while on it is p.hpE) · C: what may still fill it, [how much, until when], the soonest gone first
  // room, slow, share, block, pot: small stores that fill again · as: the arrows and bolts sent, L: the last of them one by one · un: skill -> until when it lasts
  begin(p) { p.g = { H: null, C: [], T: 0, room: 0, slow: 0, sB: 0, sT: 0, dr: 0, bk: 0, bkM: 0, pot: 3, potT: 0, heal: 2, healT: 0, hot: null, as: 0, r: 0, gs: 0, ls: 0, L: [], un: {}, cd: {}, dead: 0, lT: 0, lV: 0, lW: '', tT: 0, no: '', noT: 0, seeT: 0, lN: 0, oldT: 0, hmT: 0, hmV: 0, may: 0, mayT: 0 }; this.by.set(p.cid, p); const o = this.last.get(p.cid); if (o) { this.last.delete(p.cid); if (Date.now() / 1000 - o.t < 60) { p.g.un = o.un; p.g.C = o.C; p.g.hot = o.hot; } } return p.g; }
  // gone: what was still filling its HP is kept a minute for a line that only broke
  out(p) { if (this.by.get(p.cid) === p) this.by.delete(p.cid); const g = p.g; if (!g || p.dead || p.down) return; this.last.delete(p.cid); this.last.set(p.cid, { t: Date.now() / 1000, un: g.un, C: g.C, hot: g.hot }); if (this.last.size > 3000) this.last.delete(this.last.keys().next().value); }
  wipe(g) { g.H = null; g.C.length = 0; g.hot = null; g.T = 0; g.lT = 0; g.lV = 0; g.lN = 0; g.dead = 0; }
  give(g, v, till) { if (!(v > 0)) return; const C = g.C, n = C.length; let i = n; while (i > 0 && C[i - 1][1] > till + 0.5) i--; if (i > 0 && C[i - 1][1] > till - 0.5) { C[i - 1][0] += v; return; } C.splice(i, 0, [v, till]); }
  // the saved character was read (live.js capSet): V is put in p.V there. A level more than before fills the HP
  load(p, d, V) { const was = p.V; p.V = V; const g = p.g; if (!g) return; if (was && V.lv > was.lv) this.give(g, V.max, Date.now() / 1000 + 10); this.bag(p.cid, d); }
  // potions in the saved bag, and those drunk that no save has shown yet
  bag(cid, d) { let o = this.pots.get(cid); if (!o) { if (this.pots.size > 20000) this.pots.delete(this.pots.keys().next().value); this.pots.set(cid, o = { n: [0, 0, 0], owed: [0, 0, 0], ot: [0, 0, 0], pre: [0, 0, 0], pt: 0 }); } for (let i = 0; i < 3; i++) o.n[i] = E.have(d, POTS[i]); return o; }
  // a save came in over prev (api.js merge): so many fewer were in it. stale: the stored bag stood, and what had been drunk is back in it
  gone(cid, prev, d, stale) { const o = this.pots.get(cid); if (!o) return; const t = this.now() / 1000; if (stale) { o.owed.fill(0); return; }
    for (let i = 0; i < 3; i++) { const u = E.have(prev, POTS[i]) - E.have(d, POTS[i]); if (!(u > 0)) continue; const a = Math.min(u, o.owed[i]); o.owed[i] -= a; if (u > a) { o.pre[i] = (t - o.pt < 30 ? o.pre[i] : 0) + u - a; o.pt = t; } } }
  // what is saved now (api.js, after every save and operation)
  saved(cid, d) { const p = this.by.get(cid); if (p && p.g) this.load(p, d, facts(d, p.clsS, p.jobS, Math.max(1, d.lv | 0))); }
  drink(p, k, now) { const g = p.g, i = (k | 0) - 1, it = IT[POTS[i]]; if (!g || !it || !it.heal || p.dead || p.down) return;
    g.pot = Math.min(3, g.pot + (now - g.potT) / (POT_S * 0.95)); g.potT = now; if (g.pot < 1) { g.no = 'potion'; g.noT = now; return; }
    const ok = () => { const o = this.pots.get(p.cid); if (!o) return false; if (o.owed[i] && now - o.ot[i] > 600) o.owed[i] = 0; if (o.pre[i] > 0 && now - o.pt < 30) { o.pre[i]--; return true; } if (o.n[i] - o.owed[i] < 1) return false; o.owed[i]++; o.ot[i] = now; return true; };
    if (!ok()) { this.look(p, now); if (!ok()) { g.no = 'potion'; g.noT = now; return; } }
    g.pot--; this.give(g, it.heal[1] + 1, now + 4); }
  // the saved character once more, at most once a second
  look(p, now) { const g = p.g; if (now - g.seeT < 1) return false; g.seeT = now; const row = this.live.db && this.live.db.char(p.cid); if (!row) return false; const c = this.live.capSet(p, row); g.may = could(c.d, p.V); g.mayT = now; return true; }
  // a skill was cast, one this character has learned (live.js sk)
  cast(p, id, now) { const g = p.g, S = SK[id]; if (!g || !S || !p.V) return; const L = p.V.lv, k = 1 + p.V.sp * 0.03;
    if (id === 'n_heal') { g.heal = Math.min(2, g.heal + (now - g.healT) / (cdOf(id) * 0.9 || 1)); g.healT = now; if (g.heal < 1) { g.no = 'skill'; g.noT = now; return; } g.heal--; this.give(g, (24 + L * 2) * k + 1, now + 4); return; }
    if (!(PART[id] || id === 'm_mshield' || id === 'n_storm' || id === 'n_regen' || id === 'n_grove' || id === 'n_breath')) return;
    if (now - (g.cd[id] || -1e9) < cdOf(id) * 0.9 - 0.5) { g.no = 'skill'; g.noT = now; return; } g.cd[id] = now;
    if (PART[id]) { g.un[id] = now + sbOf(id) * 1.15 + 1; let v = 0; for (const b of p.bl || []) if (now - b[0] < 1.5) v += b[1]; for (const b of g.L) if (now - b[0] < 2.5) v += b[1]; this.give(g, v * PART[id], now + 5); }   /* and those on their way when it was cast */
    else if (id === 'm_mshield') this.give(g, 20 + L * 3, now + sbOf(id) * 1.15 + 1);
    else if (id === 'n_storm') this.give(g, (30 + L * 2) * k + 1, now + 5);
    else if (id === 'n_breath') this.give(g, p.V.max * 0.6 + 1, now + 4);
    else { const o = id === 'n_regen' ? { id, v: (6 + L * 0.6) * k + 1, n: 5, e: 3, t: now + 2 } : { id, v: (4 + L * 0.5) * k + 1, n: 8, e: 1, t: now }; g.hot = (g.hot || []).filter(h => h.id !== id); g.hot.push(o); } }
  // a blow was sent to this player: v is what the server took off. mob: who struck, null for a player
  blow(p, v, kind, mob, now) { const g = p.g; if (!g || !(v > 0)) return; if (g.H != null) g.H -= v; const V = p.V; let part = 0; for (const id in PART) if (g.un[id] > now && PART[id] > part) part = PART[id];
    if (part < 0.4 && p.jobS === 'd' && p.skl && p.skl.has('n_bform') && /m/.test(p.ap && p.ap.su || '')) part = 0.4;
    let c = v * part; if (V && V.udr && mob && UD.has(mob.type)) c += Math.ceil(v * V.udr / 100); if (c > 0) this.give(g, c + 1, now + 6);
    if (kind === 'arrow' || kind === 'fire') { g.as += v; const L = g.L; while (L.length && now - L[0][0] > 9) L.shift(); L.push([now, v, mob ? mob.x : 0, mob ? mob.z : 0]); if (V && V.block) { g.bkM = Math.max(g.bkM * 0.98, v * 5); g.bk = Math.min(g.bkM, (g.bk || g.bkM) + v * 0.35); } } }
  // healed by another: the report that crosses it still shows the HP from before
  given(p, v, now) { const g = p.g; if (!g || !(v > 0)) return; if (g.H != null) g.H = Math.min(p.V.max, g.H + v); this.give(g, v, now + 5); }
  // damage dealt: v as the client said it, inside the one-hit bound
  dealt(p, v, now) { const g = p.g, V = p.V; if (!g || !V || !(V.leech > 0 || V.dp > 0)) return; const R = (p.cap || 0) * 0.25; g.sB = Math.min(R * 10, (g.sT ? g.sB : R * 10) + (g.sT ? (now - g.sT) * R : 0)); g.sT = now; v = Math.min(v, g.sB); if (!(v > 0)) return; g.sB -= v;
    if (V.leech > 0) this.give(g, v * V.leech + 1, now + 4); if (V.dp > 0) g.dr = Math.min(V.dv * 3, g.dr + V.dv * V.dp * 1.5); }
  // up on their feet again by the server's hand (duel.js)
  whole(p, now) { const g = p.g; if (!g) return; this.wipe(g); this.give(g, p.V ? p.V.max : 1, now + 10); }

  // a report: h of hm, b (live.js struck) and q as above. H0: the count so far (null: none yet). The answer (one object, used again): H the count now, hm the maximum that holds,
  // way what is still on its way to that client, tell 1 when it is to be told
  see(p, H0, h, hm, now, b, q) {
    const g = p.g, V = p.V, o = this.o, dt = g.T ? Math.min(60, Math.max(0, now - g.T)) : 0, M = V.max; let top = Math.min(hm, M); o.tell = 0;
    if (g.hmT && (M >= g.hmV || now - g.hmT > WAIT_MAX * 2)) g.hmT = 0;   /* the save has come */
    if (hm > M) { if (!g.hmT) { g.hmT = now; g.hmV = 0; } g.hmV = Math.max(g.hmV, hm); if (now - g.hmT < WAIT_MAX) { if (now - (g.mayT || 0) > 5) this.look(p, now); if (g.may > p.V.max) top = Math.min(hm, g.may); else top = Math.min(hm, p.V.max); } }   /* gear just changed: what it owns may hold until the save comes */ o.hm = top;
    if (!g.T) { g.room = M * ROOM; g.slow = V.most * 2; g.dr = V.dv * 3; } g.T = now;
    g.room = Math.min(M * ROOM, g.room + dt * M * ROOM / ROOM_S); g.slow = Math.min(V.most * 4, g.slow + dt * V.rate * 1.1);
    if (V.leech > 0 && p.safe) this.give(g, Math.min(M, (p.cap || 0) * 0.25 * V.leech * dt), now + 2);   /* the straw men of a town: blows on them are not told to the server */
    if (g.hot) { for (let i = g.hot.length - 1; i >= 0; i--) { const t = g.hot[i]; while (t.n > 0 && now >= t.t) { this.give(g, t.v, now + 5); t.t += t.e; t.n--; } if (t.n <= 0) g.hot.splice(i, 1); } if (!g.hot.length) g.hot = null; }
    let air = 0; if (g.as > 0) { const r = g.r = Array.isArray(q) ? +q[0] || 0 : 0; air = Math.max(0, g.as - r); if (Array.isArray(q)) this.ends(p, g, +q[1] || 0, +q[2] || 0, now); }
    let way = air; if (Number.isFinite(b) && (p.bs || 0) > b) way += p.bs - b; o.way = way;
    const C = g.C; while (C.length && C[0][1] < now) C.shift();
    let H = H0, need = 0, over = 0; for (let i = 0; i < 2; i++) { const at = Math.min(h, top) - way; need = 0; if (H != null && at > H) need = this.pay(g, at - H); H = at - need; over = Math.min(h, hm) - top;
      if (need + over <= 1 || i || !this.look(p, now)) break; top = o.hm = Math.max(top, Math.min(hm, p.V.max)); }   /* short: a look at what is saved, which may have changed */
    const lack = need + over;
    if (lack > 1) { const why = over > need ? 'max' : g.dead === 2 ? 'up' : now - g.noT < 5 && g.no ? g.no : 'other'; if (!g.lT) { g.lT = now; g.lV = 0; } if (lack > g.lV) { g.lV = lack; g.lW = why; }
      if (now - g.lT >= (g.lW === 'max' ? WAIT_MAX : WAIT_S)) { if (now - g.tT > 1) { g.tT = now; o.tell = 1; } if (g.lV > 0 && !g.lN) { g.lN = 1; this.note(p, g.lW, g.lV, 0); } } }
    else if (g.lT) { if (!g.lN) this.note(p, g.lW, g.lV, 1); g.lT = 0; g.lV = 0; g.lN = 0; if (g.dead === 2) g.dead = 0; }
    o.H = H; return o; }
  // takes need out of the stores; what is left of it
  pay(g, need) { const C = g.C; while (need > 0 && C.length) { const c = C[0]; if (c[0] > need) { c[0] -= need; return 0; } need -= c[0]; C.shift(); } let v = Math.min(need, g.slow); g.slow -= v; need -= v; v = Math.min(need, g.dr); g.dr -= v; need -= v; v = Math.min(need, g.room); g.room -= v; return need - v; }
  // arrows and bolts that did no harm: stopped by the shield, or outrun (it stands far enough from where they were let fly)
  ends(p, g, gs, ls, now) { if (gs > g.gs) { const v = gs - g.gs; g.gs = gs; if (p.V.block) { const c = Math.min(v, g.bk); g.bk -= c; this.give(g, c, now + 5); } }
    if (ls > g.ls) { const v = ls - g.ls; g.ls = ls; let c = 0; for (let i = g.L.length - 1; i >= 0 && c < v; i--) { const a = g.L[i]; if (a[4] || now - a[0] < 1.4 || Math.hypot(p.x / 100 - a[2], p.z / 100 - a[3]) < BOLT_M) continue; a[4] = 1; c += a[1]; } this.give(g, Math.min(v, c), now + 5); } }

  // at nothing by this count and no word from the client: it has 1.5 s from the blow on to say what it was, longer while an arrow or a bolt is still on its way
  wait(p, now) { if (!p.z0) p.z0 = now; return now - p.z0 <= (p.g.as > p.g.r ? 2.8 : 1.5); }

  // is there a blow the client has said nothing of for longer than any way takes (way: those of the last WAY_S seconds it has not taken yet)
  late(p, b, way, now) { const g = p.g; let old = !Number.isFinite(b) || (p.bs || 0) - b > way + 0.5; if (!old && g.as > g.r) { let v = 0; for (const a of g.L) if (now - a[0] <= 5) v += a[1]; old = g.as - g.r > v + 0.5; } if (!old) { g.oldT = 0; return false; } if (!g.oldT) g.oldT = now; return now - g.oldT > 3; }   /* and three seconds more, for a line that stood still both ways */

  // beside the count that decides
  beside(p, f, h, hm, now, b, q) { const g = p.g; if (!p.V) return; if (p.down || p.hold) { this.wipe(g); return; } if (f & 1) { this.wipe(g); g.dead = 1; return; }
    if (g.dead === 1) { g.dead = 0; if (!this.live.nearTown(p.x / 100, p.z / 100)) { g.dead = 2; g.H = 0; } }
    const o = this.see(p, g.H, Math.max(0, Math.min(hm, h)), hm, now, b, q); g.H = o.H; if (g.lN) { g.H = Math.min(h, hm) - o.way; g.lT = 0; g.lV = 0; g.lN = 0; g.dead = 0; } }   /* noted: the count goes on from the client's word */
}
module.exports = { Vital, facts, POTS, WHY, WAIT_S, WAIT_MAX, ROOM, DAYS };
