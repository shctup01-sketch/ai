'use strict';
// Actions that create value, judged on the server. Each runs on the character's stored save d (already guarded) and returns
// { r } (the result the client shows) or { err }. They never trust a number from the client that is not a choice:
// which monster died where, which drop to pick, which item to buy or enchant. Every roll happens here.
const E = require('./econ');
const { IT, MT, RCP, CSP, CBOX, CDIA, SHOP_USE, BAGX, GSHOP } = E;
const SIG0 = new Map(RCP.map(r => [r, E.rcSig(r)]));   /* the recipes as shipped: a page from before they had names asks by the place in the list */
const { int, num } = E, CNT = E.GD.CNT;

const HPR = lv => 12 * (30 + 6 * lv);            // monster HP a hero may put down per second, generous (area spells, pets)
const PVP = require('./pvp'), PX = require('./pixie'), { REGION } = require('./region');
const DROP_LIFE = 300e3, ROLLED = 1800e3, PRIO = 30e3, PICK_R = 6, TOSSN = 60, GC = 48, GNEAR = 42, { bossAt } = require('./bosstime');
// a token bucket kept inside the character's server-only state
function bucket(sv, k, rate, burst, cost, now) { const b = sv[k] || (sv[k] = { v: burst, t: now }); b.v = Math.min(burst, b.v + (now - b.t) / 1000 * rate); b.t = now; if (b.v < cost) return false; b.v -= cost; return true; }

const PR0 = {}, SV0 = {}; for (const id in IT) { PR0[id] = IT[id].pr || 0; SV0[id] = int(IT[id].sv); }   /* the prices the game shipped with: what a page that says none has shown */
const priced = id => ({ err: 'price', id, pr: IT[id].pr || 0, sv: int(IT[id].sv) });
class Ops {
  constructor({ where, R, now, tickets, weekly, tune, skc }) { this.legend = null; this.lbook = null; this.weekly = weekly || null; this.tune = tune || null; this.skc = skc || null; this.where = where; this.tickets = tickets || null; this.R = R || Math.random; this.now = now || Date.now; this.drops = new Map(); this.ground = new Map(); this.pvp = PVP.settings(process.env); this.raidLoot = new Map(); this.onGround = null; this.onParty = null; this.boss = new Map(); this.did = 0; this.bossStore = null; }
  // every ten minutes the drops of everyone who has gone are let go too: they used to stay for as long as the server ran
  dropsOf(cid) { const t0 = this.now(); if (!(t0 - this.swp < 600e3)) { this.swp = t0; for (const [c, m] of this.drops) { for (const [k, v] of m) if (t0 - v.t > DROP_LIFE) m.delete(k); if (!m.size) this.drops.delete(c); } }
    let m = this.drops.get(cid); if (!m) this.drops.set(cid, m = new Map()); const t = this.now(); for (const [k, v] of m) if (t - v.t > DROP_LIFE) m.delete(k); return m; }
  forget(cid) { this.drops.delete(cid); }

  // ctx: { cid, srv, pos: [x, z] | null (live position), cash, glv (guild level), setCash(v) }
  run(name, d, a, ctx) { const f = this['op_' + name]; if (!f || typeof a !== 'object' || !a) return { err: 'bad_op' }; return f.call(this, d, a, ctx); }

  // ---- kills: [{ t: type, x, z, s: scarecrow? }] — what died where. EXP, 루엔 and items are rolled here
  op_kill(d, a, ctx) {
    const L = Array.isArray(a.k) ? a.k.slice(0, 40) : [], now = this.now(), sv = d._sv, R = this.R, out = []; let up = 0;
    for (const k of L) {
      if (!k || typeof k !== 'object') continue; let x = num(k.x), z = num(k.z);
      if (k.s) { if (!bucket(sv, 'sc', 2, 20, 1, now)) { out.push({ no: 'rate' }); continue; } out.push({ exp: 0 }); continue; }   /* a scarecrow is there to be struck, and gives nothing */
      // stage 3: the monster lived on the server, which handed the top damage dealer a ticket for it; the ticket says what died where
      let tk = null; if (this.tickets) { tk = this.tickets.take(ctx.cid, k.tk); if (!tk) { out.push({ no: 'ticket' }); continue; } k.t = tk.t; k.e = tk.e; k.lv = 0; }
      const T = tk && tk.T || MT[k.t]; if (!T || T.name == null || /^pet/.test(k.t)) { out.push({ no: 'type' }); continue; } (ctx.kT || (ctx.kT = new Map())).set(k, T);
      if (tk) { if (!bucket(sv, 'kn', 10, 80, tk.n > 1 ? 1 / tk.n : 1, now)) { out.push({ no: 'rate' }); continue; } x = tk.x; z = tk.z; }
      else {
        if (ctx.pos && Math.hypot(ctx.pos[0] - x, ctx.pos[1] - z) > 60) { out.push({ no: 'far' }); continue; }
        if (this.where && !this.where.ok(k.t, x, z)) { out.push({ no: 'place' }); continue; }
        if (!bucket(sv, 'kn', 10, 80, 1, now) || !bucket(sv, 'hp', HPR(d.lv), HPR(d.lv) * 40, num(T.hp) * (T.tank || 1), now)) { out.push({ no: 'rate' }); continue; }
      }
      if (!tk && (E.GD.RAID || {})[k.t]) { out.push({ no: 'boss' }); continue; }   /* a boss is a fight for many, kept by the server's own count: there is no claiming one */
      if (T.boss && !tk) { const bk = ctx.srv + ':' + k.t; const B = this.bossStore; if ((this.boss.get(bk) || (B ? B.get('ops:' + ctx.srv, k.t) : 0) || 0) >= bossAt(k.t, now)) { out.push({ no: 'boss' }); continue; } this.boss.set(bk, now); if (B) B.set('ops:' + ctx.srv, k.t, now); }   // 한 번의 출몰에 한 번만: 잡은 뒤로 다음 출몰 시각이 지나야 한다
      const mlv = Math.max(T.lv - 3, Math.min(T.lv + 3, int(k.lv) || T.lv)), m = { type: k.t, T, lv: T.lv, x, z };
      const part = tk && tk.sh > 0 ? tk.sh : 1; if (!T.ani) sv.al = PVP.afterHunt(sv.al, T, this.pvp, part);   /* 성향: every monster killed is a step toward 라우풀 (pvp.js) */
      const lv0 = int(d.lv), g = E.gainExp(d, !num(T.exp) ? 0 : Math.max(1, Math.round(num(T.exp) * (T.tank || 1) * E.expMul(d.lv, mlv) * E.cbm(d, 'xp', now, ctx.glv) * part)), a.pets); up += g.up;
      if (this.weekly && !T.boss) this.weekly.hunt(ctx.srv, ctx.acc, T, lv0, now);   /* a party member's part counts as hunting too */
      if (tk && tk.ps) { out.push({ exp: g.v, sh: g.sh, ps: 1, drops: [] }); continue; }   /* a party member's part of a kill someone else of the party earned: EXP alone. The kill itself (counts, spoils, guild) is that one's */
      const W = this.weekly, U = this.tune, K = this.skc, bkw = r => K && r[5] === 'B' ? K.weekMul(r[0]) : 1, wk = (W || U || K) && { p: W ? r => W.p(ctx.srv, r, T, now, (U ? U.mulFor(r, !!T.boss) : 1) * bkw(r)) : () => -1, got: W ? r => W.got(ctx.srv, r, T, now) : null, mul: U ? (r, boss) => U.mulFor(r, boss) : null, ev: U ? (r, boss) => U.evFor(r, boss) : null,
        bk: K ? (id, boss) => K.chance(id, boss) : null, auto: K ? (t, R, boss) => K.roll(t, R, U ? U.mult(boss ? 'book_boss' : 'book_mob') : 1, T) : null }; if (W && !T.boss) W.count(ctx.srv, T, int(d.lv), now); if (ctx.st && !(tk && tk.rd)) ctx.st.kill(ctx.srv, k.t, now);   // 주간 몫: 종별 처치 수를 세고 이번 주 확률을 쓴다
      const lg = this.legend && tk && !tk.rd ? this.legend.field(ctx, d, k.t, T, x, z, now, lv0) : null;   /* 전설급 (legend.js): apart from everything below */
      const lb = this.lbook && tk && !tk.rd ? this.lbook.field(ctx, d, k.t, T, x, z, now, lv0) : null;   /* 전설 기술서 (lbook.js): the same */
      if (tk && tk.rd) { out.push({ exp: g.v, sh: g.sh, drops: this.raidDrops(ctx, tk, m, T, d, wk, x, z, now) }); d.kills = int(d.kills) + 1; continue; }   /* a boss fought by many: the EXP is this one's, the spoils lie on the ground for all */
      const [LT, jack] = E.loot(m, d, E.cbm(d, 'dr', now, 0), R, wk), [gold, jg] = E.goldRoll(m, T, jack, E.cbm(d, 'gd', now, 0), R), drops = [], pt = this.sharers(tk, ctx), G = new Map();
      /* each thing goes to one of those who share (pt: the party members near the kill), by lot; 루엔 in equal parts, what is left over to the one who earned it. Alone, or in a party that agreed so: all to that one */
      const put = (cid, o, j) => { const di = ++this.did; this.dropsOf(cid).set(di, Object.assign({ x, z, t: now }, o)); const w = { d: di, id: o.id, n: o.n, e: o.e, j }; if (cid === ctx.cid) drops.push(w); else { if (!G.has(cid)) G.set(cid, []); G.get(cid).push(w); } };
      if (gold + jg > 0) { const all = gold + jg, one = Math.floor(all / pt.length), j = jg ? (jack >= 20 ? 2 : 1) : 0; for (const c of pt) { const n = c === ctx.cid ? all - one * (pt.length - 1) : one; if (n > 0) put(c, { id: 'gold', n }, j); } }
      for (const [id, n, e] of LT) { const c = pt.length > 1 ? pt[Math.floor(R() * pt.length) % pt.length] : ctx.cid; put(c, { id, n, e }); if (ctx.st) ctx.st.drop(ctx.srv, c, id, n, !!T.boss || !!T.dragon, k.t, now); }
      for (const [c, L] of G) this.onParty(c, { t: 'pg', x, z, ty: k.t, n: ctx.nm, L });
      if (ctx.st && (T.boss || T.dragon)) ctx.st.boss(ctx.srv, k.t, 'kill', ctx.cid, ctx.gid, LT.map(x => [x[0], x[1]]), now);
      d.kills = int(d.kills) + 1;
      out.push(Object.assign({ exp: g.v, sh: g.sh, drops }, lg ? { lg: lg.id } : null, lb ? { lb: lb.id } : null));
    }
    return { r: { k: out, up } };
  }
  // who gets something of this kill's spoils: the party members who were near it and are still in the world, when the party shares (md auto); else the one who earned it
  sharers(tk, ctx) { const L = tk && tk.pt && tk.pt.md === 'auto' && this.onParty ? tk.pt.L.filter(c => c === ctx.cid || this.onParty(c, null)) : []; return L.length > 1 ? L : [ctx.cid]; }

  // ---- picking up: drop ids this character was given. 루엔 into the purse, items into the bag (if there is room)
  // ---- a boss's spoils, the old way: they fall on the ground once (rolled when the first of those who fought brings their ticket, without anyone's bought boosts), where everyone near sees them.
  // For PRIO the guild whose members hurt it most together (or the one without a guild who did) may pick them up; after that anyone standing by them may. They lie for DROP_LIFE. All of it is counted here
  raidDrops(ctx, tk, m, T, d, wk, x, z, now) { const key = ctx.srv + ':' + tk.kid; for (const [k, v] of this.raidLoot) if (now - v.t > ROLLED) this.raidLoot.delete(k);   /* that a kill's spoils were rolled is remembered longer than any ticket for it lives (10 min): a ticket brought after the spoils have gone finds them gone, never a second set */ for (const [k, v] of this.ground) if (now - v.t > DROP_LIFE) this.ground.delete(k);
    let G = this.raidLoot.get(key);
    if (!G) { const R = this.R, [LT, jack] = E.loot(m, d, 1, R, wk), [gold, jg] = E.goldRoll(m, T, jack, 1, R), gid = tk.g != null ? tk.g : ctx.gidOf ? ctx.gidOf(tk.top) || 0 : 0; G = { t: now, L: [] }; this.raidLoot.set(key, G);
      const put = (id, n, e, j) => { const di = ++this.did; this.ground.set(di, { id, n, e, x, z, t: now, srv: ctx.srv, top: tk.top, gid, ty: m.type }); G.L.push({ d: di, id, n, e, j, g: 1 }); };
      if (gold + jg > 0) put('gold', gold + jg, 0, jg ? (jack >= 20 ? 2 : 1) : 0); for (const [id, n, e] of LT) put(id, n, e, 0);
      { const lg = this.legend && this.legend.boss(ctx.srv, m.type, now); if (lg) { put(lg.id, 1, { en: 0 }, 0); this.ground.get(this.did).lg = lg.n; } const lb = this.lbook && this.lbook.boss(ctx.srv, m.type, now); if (lb) { put(lb.id, 1, null, 0); const o = this.ground.get(this.did); o.lg = lb.n; o.lb = 1; } }
      if (ctx.st) { ctx.st.kill(ctx.srv, m.type, now); ctx.st.boss(ctx.srv, m.type, 'kill', tk.top, gid, LT.map(v => [v[0], v[1]]), now); }
      if (this.onGround) this.onGround(ctx.srv, x, z, { t: 'gd', x, z, ty: m.type, w: PRIO / 1000, L: G.L }); }
    return G.L.filter(o => this.ground.has(o.d)).map(o => Object.assign({ w: this.first(this.ground.get(o.d), ctx, now) }, o)); }
  // a thing a fallen 카오틱 dropped (pvp.js): on the ground at once for anyone standing by it, like a boss's spoils after their first 30 s
  // (or what someone threw away: w.ty 'ts', by whom, and where they stood)
  dropHere(srv, x, z, o, w = {}) { const now = this.now(), di = ++this.did, ty = w.ty || 'pk'; if (this.ground.size > 200) this.sweep(now); this.ground.set(di, { id: o.id, n: o.n, e: o.e || null, x, z, t: now - PRIO, t0: now, srv, top: null, gid: 0, ty, by: w.by || '' }); const m = { t: 'gd', x, z, ty, w: 0, L: [{ d: di, id: o.id, n: o.n, e: o.e || null, j: 0, g: 1, l: (DROP_LIFE - PRIO) / 1000 }] }; if (w.from) { m.fx = w.from[0]; m.fz = w.from[1]; } if (this.onGround) this.onGround(srv, x, z, m); return di; }
  sweep(now) { for (const [k, v] of this.ground) if (now - v.t > DROP_LIFE) this.ground.delete(k); }
  // what lies on the ground for everyone is told to those who stand by when it falls. Whoever comes later hears of it here: once as they come near, and all of it again every 12 s, for a page forgets what lay about when it is carried
  // off. ps: everyone in the world (live.js, once a second). By squares of GC metres, so that a crowd and a field full of things cost no more than what lies near each
  tell(ps, send, gidOf) { const now = this.now(); this.sweep(now); if (!this.ground.size) return; const M = new Map(), key = (s, x, z) => s + '|' + x + '|' + z; for (const [di, g] of this.ground) { const k = key(g.srv, Math.floor(g.x / GC), Math.floor(g.z / GC)); let L = M.get(k); if (!L) M.set(k, L = []); L.push([di, g]); }
    for (const p of ps) { if (!p.cid || !p.realm) continue; const x = p.x / 100, z = p.z / 100, cx = Math.floor(x / GC), cz = Math.floor(z / GC), was = p.gS || null, all = (p.gN = (p.gN | 0) + 1) % 12 === 0 || Math.hypot(x - (p.gX === undefined ? x : p.gX), z - p.gZ) > 15, S = new Set(), L = [];
      for (let i = cx - 1; i <= cx + 1; i++) for (let j = cz - 1; j <= cz + 1; j++) for (const [di, g] of M.get(key(p.realm.id, i, j)) || []) { if (Math.hypot(g.x - x, g.z - z) > GNEAR) continue; S.add(di); if (!all && was && was.has(di)) continue; const w = now - g.t >= PRIO ? 0 : this.first(g, { cid: p.cid, gid: gidOf ? gidOf(p.cid) || 0 : 0 }, now); L.push({ d: di, id: g.id, n: g.n, e: g.e, j: 0, x: g.x, z: g.z, w, l: Math.round((g.t + DROP_LIFE - now) / 1000), s: g.ty === 'ts' ? 1 : undefined }); }   /* s: it lies just there, and is not strewn about as a boss's spoils are */
      p.gS = S.size ? S : null; p.gX = x; p.gZ = z;   /* who has just jumped somewhere is told of all that lies there: the page forgets it on the way */ for (let i = 0; i < L.length; i += 60) send(p, { t: 'gl', L: L.slice(i, i + 60) }); } }
  // seconds this one still has to wait for a boss drop (0: may pick it up now)
  first(o, ctx, now) { return now - o.t >= PRIO || ctx.cid === o.top || (o.gid && ctx.gid === o.gid) ? 0 : Math.ceil((PRIO - (now - o.t)) / 1000); }
  op_pick(d, a, ctx) {
    const dm = this.dropsOf(ctx.cid), got = [], now = this.now();
    for (const id of Array.isArray(a.d) ? a.d.slice(0, 80) : []) { const gr = !dm.has(+id) ? this.ground.get(+id) : null;
      if (gr) {   /* a boss's spoils on the ground: still there, this realm, standing by it (the server's own word for where), and one's turn */
        if (now - gr.t > DROP_LIFE) { this.ground.delete(+id); got.push({ d: id, no: 'gone' }); continue; } if (gr.srv !== ctx.srv) { got.push({ d: id, no: 'gone' }); continue; }
        if (!ctx.pos || Math.hypot(ctx.pos[0] - gr.x, ctx.pos[1] - gr.z) > PICK_R) { got.push({ d: id, no: 'far' }); continue; } const w = this.first(gr, ctx, now); if (w > 0) { got.push({ d: id, no: 'prio', w }); continue; }
        if (gr.id === 'gold') d.gold = int(d.gold) + gr.n; else { const it = IT[gr.id]; if (!(CNT[gr.id] || (it.st && E.have(d, gr.id) > 0) || gr.lb) && E.bagUsed(d) >= E.bagN(d)) { got.push({ d: id, no: 'full' }); continue; } E.give(d, gr.id, gr.n, gr.e); if (ctx.st) { if (gr.ty !== 'ts') ctx.st.drop(ctx.srv, ctx.cid, gr.id, gr.n, true, gr.ty, now); else if (gr.by !== ctx.cid) ctx.st.trade(ctx.srv, gr.id, gr.n, 0, 'trade', gr.by, ctx.cid); } }   /* put down by one, taken up by another: it changed hands as by a trade for nothing */
        if (gr.lg) this.legend.got(gr, ctx, now);
        this.ground.delete(+id); got.push(gr.lg ? { d: id, id: gr.id, n: gr.n, [gr.lb ? 'lb' : 'lg']: 1 } : { d: id, id: gr.id, n: gr.n }); if (this.onGround) this.onGround(ctx.srv, gr.x, gr.z, { t: 'gx', d: +id }); continue; }
      const o = dm.get(+id); if (!o) { got.push({ d: id, no: 'gone' }); continue; }
      if (ctx.pos && Math.hypot(ctx.pos[0] - o.x, ctx.pos[1] - o.z) > 60) { got.push({ d: id, no: 'far' }); continue; }
      if (o.id === 'gold') d.gold = int(d.gold) + o.n;
      else { const it = IT[o.id]; if (!(CNT[o.id] || (it.st && E.have(d, o.id) > 0)) && E.bagUsed(d) >= E.bagN(d)) { got.push({ d: id, no: 'full' }); continue; } E.give(d, o.id, o.n, o.e); }
      dm.delete(+id); got.push({ d: id, id: o.id, n: o.n }); }
    return { r: { got } };
  }

  // ---- NPC shop: buy what the shops sell, at their price; sell at the shop's price. The page says which price it showed (pr · sv): another one now, and nothing happens until it is asked again
  op_buy(d, a) {
    const id = String(a.id), n = Math.min(100, Math.max(1, int(a.n))), it = IT[id]; if (!it) return { err: 'bad_item' };
    if (!(SHOP_USE.includes(id) || (it.pr > 0 && !it.st) || (it.use === 'learn' && it.pr > 0)) || !(it.pr > 0)) return { err: 'not_sold' };
    if (num(a.pr === undefined ? PR0[id] : a.pr) !== it.pr) return priced(id);
    if (!it.st && n > 1) return { err: 'one' };
    const cost = it.pr * n; if (int(d.gold) < cost) return { err: 'gold' };
    if (!CNT[id] && !(it.st && E.have(d, id) > 0) && E.bagUsed(d) + (it.st ? 1 : n) > E.bagN(d)) return { err: 'full' };
    const c = n * (it.lot || 1);   /* lot: so many for the one price (arrows) */ d.gold = int(d.gold) - cost; E.give(d, id, c); return { r: { id, n: c, cost } };
  }
  // c: 'c_<counter>' or 'b<bag index>' (as the client's cells), n: how many (0 = all)
  // a bag cell as the page names it ('c_<id>' a counter, 'b<i>' a place in the bag, a.id what should lie there), a.n how many of it (0: all): { id, b, max, n } or { err }
  cell(d, a) { const c = String(a.c || ''); let id, b = null, max;
    if (c.startsWith('c_')) { id = c.slice(2); if (!CNT[id]) return { err: 'bad_cell' }; max = E.cGet(d, id); }
    else { b = /^b\d+$/.test(c) && (d.bag || [])[+c.slice(1)]; if (!b || !IT[b.id] || (a.id && a.id !== b.id) || a.en !== undefined && (int(a.en) !== int(b.en) || String(a.mg || '') !== String(b.mg || ''))) return { err: 'bad_cell' };   /* en, mg: which of two swords of one name was meant */ id = b.id; max = IT[id].st ? int(b.n) || 1 : 1; }
    const n = int(a.n) ? Math.min(int(a.n), max) : max; return n > 0 ? { id, b, max, n } : { err: 'none' }; }
  out(d, o) { if (o.b) { if (int(o.b.n) > o.n) o.b.n = int(o.b.n) - o.n; else d.bag.splice(d.bag.indexOf(o.b), 1); } else E.cSet(d, o.id, o.max - o.n); }
  op_sell(d, a) {
    const o = this.cell(d, a); if (o.err) return o; const { id, n } = o, it = IT[id];
    if (a.sell && num(a.sv === undefined ? SV0[id] : a.sv) !== int(it.sv)) return priced(id);
    this.out(d, o);
    const g = a.sell ? Math.min(E.SVMAX, int(it.sv)) * n : 0; d.gold = int(d.gold) + g; return { r: { id, n, gold: g } };
  }
  // thrown away: it lies a step beside whoever let it go (a.f: to which side), for anyone to pick up, like what a fallen 카오틱 drops. What may not change hands (market.js) cannot lie there: it is gone for good, and only if
  // the page said so (a.gone). The server knows where they stand; the dead and whoever is not in the world put nothing down
  op_toss(d, a, ctx) { const o = int(a.n) > 0 ? this.cell(d, a) : { err: 'none' }; if (o.err) return o; const { id, b, n } = o;
    if (!PVP.mayLie(b || { id })) { if (!a.gone) return { err: 'toss_gone' }; this.out(d, o); return { r: { id, n, gone: 1 } }; }
    const p = ctx.pos; if (!p || ctx.down) return { err: 'toss_no' }; const now = this.now(); if (!bucket(d._sv || (d._sv = {}), 'ts', 0.5, 30, 1, now)) return { err: 'toss_many' };
    const near = []; for (const g of this.ground.values()) if (g.srv === ctx.srv && Math.hypot(g.x - p[0], g.z - p[1]) < 12) near.push(g); if (near.length >= TOSSN) return { err: 'toss_full' };
    const T = this.where && this.where.T, free = (x, z) => !T || !T.blocked(x, z, 0.3) && !T.blocked((x + p[0]) / 2, (z + p[1]) / 2, 0.1); let at = null, f = num(a.f);
    for (const gap of [0.5, 0]) { for (const r of [1.6, 2, 1.1]) { for (const k of [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.4, -2.4, 3.14]) { const x = p[0] + Math.sin(f + k) * r, z = p[1] + Math.cos(f + k) * r; if (free(x, z) && !near.some(g => Math.hypot(g.x - x, g.z - z) < gap)) { at = [x, z]; break; } } if (at) break; } if (at) break; }
    at = (at || p).map(v => Math.round(v * 100) / 100); const e = b && !IT[id].st ? {} : null; if (e) for (const k of Object.keys(b).slice(0, 16)) if (!/^(id|n|u|by)$/.test(k) && k.length < 12 && (Number.isFinite(b[k]) || typeof b[k] === 'boolean' || typeof b[k] === 'string' && b[k].length < 32)) e[k] = b[k];
    this.out(d, o); return { r: { id, n, d: this.dropHere(ctx.srv, at[0], at[1], { id, n, e }, { ty: 'ts', by: ctx.cid, from: p }) } }; }
  op_bagx(d) { const i = int(d.bx), c = BAGX[i]; if (c == null) return { err: 'max' }; if (int(d.gold) < c) return { err: 'gold' }; d.gold = int(d.gold) - c; d.bx = i + 1; return { r: { bx: d.bx, cost: c } }; }

  // ---- enchanting an equipped piece: safe up to its safe level, then a falling chance; a failure destroys it
  op_enchant(d, a) {
    const s = String(a.slot), e = d.eq && d.eq[s], it = e && IT[e.id]; if (!it || it.acc) return { err: 'bad_slot' };
    const sc = it.k === 'wpn' ? 'scrW' : 'scrA', n = int(e.en); if (!E.take(d, sc, 1)) return { err: 'no_scroll' };
    const p = n < it.safe ? 1 : Math.max(0.1, 0.55 - (n - it.safe) * 0.12), R = this.R;
    if (R() < p) { e.en = n + 1; return { r: { ok: 1, en: n + 1 } }; }
    delete d.eq[s]; return { r: { ok: 0, gone: 1 } };
  }

  // ---- 마법 부여: a mage's spell book of the bag into a knight's sword, worn (w 'eq') or in the bag (w 'b<index>'); id, en and mg say which sword the player saw there. The book is used up, a spell already on the sword gives way
  op_imbue(d, a) {
    const c = String(a.w || ''), w = c === 'eq' ? d.eq && d.eq.wpn : /^b\d+$/.test(c) ? (d.bag || [])[+c.slice(1)] : null, sid = a.s;
    if (!w || w.id !== a.id || int(w.en) !== int(a.en) || (w.mg || '') !== (a.mg || '') || !E.imbOk(IT[w.id])) return { err: 'bad_cell' };
    if (!E.IMB.includes(sid)) return { err: 'bad_item' }; if (!E.take(d, 'bk_mage_' + sid, 1)) return { err: 'mats' };
    w.mg = sid; return { r: { w: c === 'eq' ? c : 'b' + d.bag.indexOf(w), id: w.id, mg: sid } };
  }

  // ---- crafting: the recipe's materials and fee for its result (cf: the hero's craft discount, at most 30%)
  op_craft(d, a) {
    const r = a.k === undefined ? RCP[int(a.i)] : RCP.find(r => r.k === a.k); if (!r || r[0] === 'off') return { err: a.k === undefined ? 'bad_recipe' : 'recipe' }; if ((a.k === undefined ? SIG0.get(r) : a.s) !== E.rcSig(r)) return { err: 'recipe' };   /* the owner changed it since: nothing is taken, the page shows the new one */
    const q = IT[r[2]].st ? Math.min(100, Math.max(1, int(a.q))) : 1, fee = Math.round(r[3] * (1 - Math.min(30, Math.max(0, num(a.cf))) / 100)) * q;
    if (int(d.gold) < fee) return { err: 'gold' }; if (!r.slice(4).every(([id, n]) => E.have(d, id) >= n * q)) return { err: 'mats' };
    for (const [id, n] of r.slice(4)) E.take(d, id, n * q); d.gold = int(d.gold) - fee; E.give(d, r[2], r.n * q); return { r: { id: r[2], n: r.n * q, fee } };
  }

  // ---- 빛나는 픽시요정: let out, or back in the bag (pixie.js). The life that has passed was taken off before this (api.js)
  op_pixie(d, a, ctx) { if (!ctx.pos) return { err: 'net' }; return PX.set(d, a.on ? 1 : 0); }

  // ---- the blessed teleport scroll: places remembered where the server itself sees the hero standing (never coordinates from the client).
  //   A dungeon takes part only for one who carries its magic compass: to remember a place in it, to use the scroll in it, to go into it
  tmNo(d, x, z) { const D = E.dunOf(x, z); return !!D && !(E.have(d, 'cmp_' + D[0]) > 0); }
  tmShut(x, z) { const w = this.where && this.where.T && this.where.T.world; return !!w && REGION.noMark(w, x, z); }   /* the floors of a region: no place there is remembered */
  op_tmset(d, a, ctx) { if (!ctx.pos) return { err: 'net' }; const [x, z] = ctx.pos, L = Array.isArray(d.tpm) ? d.tpm : []; if (this.tmNo(d, x, z)) return { err: 'compass' }; if (x > 12000 && z > 12000 || this.tmShut(x, z)) return { err: 'tm_bad' }; if (L.length >= E.GD.MARKN) return { err: 'tm_full' };
    d.tpm = L.concat({ n: String(a.n || '').replace(/[<>&"'\x00-\x1f]/g, '').slice(0, 40) || '기억한 자리', x, z, ...(ctx.map ? { v: ctx.map } : null) }); return { r: { n: d.tpm.length } }; }
  op_tmdel(d, a) { const i = Number(a.i); if (!Array.isArray(d.tpm) || !d.tpm[i]) return { err: 'tm_bad' }; d.tpm.splice(i, 1); return { r: { n: d.tpm.length } }; }
  op_tmgo(d, a, ctx) { const m = Array.isArray(d.tpm) ? d.tpm[Number(a.i)] : null; if (!m) return { err: 'tm_bad' }; if (!ctx.pos || !ctx.jump) return { err: 'net' }; if (this.tmNo(d, ctx.pos[0], ctx.pos[1]) || this.tmNo(d, m.x, m.z)) return { err: 'compass' };
    if (E.have(d, 'tp_mark') < 1) return { err: 'no_mark' }; const [x, z] = ctx.place ? ctx.place(m) : [m.x, m.z]; if (!ctx.jump(x, z)) return { err: 'tm_bad' }; E.take(d, 'tp_mark', 1); return { r: { x, z } }; }

  /* to the place on the map that was pressed twice: the server looks for the nearest spot one can stand on (r: how far off the finger may be), and only then is a scroll gone */
  op_tmto(d, a, ctx) { const x = Number(a.x), z = Number(a.z), r = Math.max(3, Math.min(40, Number(a.r) || 3)); if (!Number.isFinite(x) || !Number.isFinite(z)) return { err: 'tm_bad' }; if (!ctx.pos || !ctx.jump || !ctx.spot) return { err: 'net' }; if (this.tmNo(d, ctx.pos[0], ctx.pos[1]) || this.tmNo(d, x, z)) return { err: 'compass' };
    if (E.have(d, 'tp_mark') < 1) return { err: 'no_mark' }; const p = ctx.spot(x, z, r); if (p.err) return { err: p.err }; if (this.tmNo(d, p[0], p[1])) return { err: 'compass' }; if (!ctx.jump(p[0], p[1])) return { err: 'tm_bad' }; E.take(d, 'tp_mark', 1); return { r: { x: p[0], z: p[1] } }; }

  // the teleporter: from the village to a hunting ground, for what the control room says (tpk, by the distance: region.js fare)
  op_tpgo(d, a, ctx) { if (!ctx.field || !ctx.jump) return { err: 'net' }; const p = ctx.field(String(a.n || '')); if (!p) return { err: 'tp_far' }; const c = REGION.fare({ tp: p, lv: p[2] }, p[3], p[4], int(ctx.tpk)); if (int(a.c) !== c) return { err: 'price', c };   /* the page shows another price than the one that counts now */ if (int(d.gold) < c) return { err: 'gold' };
    if (!ctx.jump(p[0], p[1])) return { err: 'tm_bad' }; d.gold = int(d.gold) - c; return { r: { x: p[0], z: p[1], c } }; }

  // ---- cash: charging (test payments until a real payment provider is wired) and the cash shop
  op_cpay(d, a, ctx) {
    if (!ctx.cashTest) return { err: 'no_payments' }; const i = int(a.i), c = CDIA[i]; if (!c) return { err: 'bad_pack' };
    const first = !(ctx.meta.cdf || {})[i], add = c[0] + (first ? c[1] * 2 : c[1]); ctx.meta.cdf = Object.assign({}, ctx.meta.cdf, { [i]: 1 }); ctx.setCash(ctx.cash + add); d.cdf = ctx.meta.cdf;
    return { r: { add, first: first ? 1 : 0 } };
  }
  // the book of forms (cash shop, bought once): the same class in its other body, or the shape of a monster. Only the look changes
  op_look(d, a, ctx) {
    if (!(d.cb && d.cb.look > 0)) return { err: 'no_book' }; const [c, g] = String(ctx.ch || '').split('_'), ch = c + '_' + (g === 'm' ? 'f' : 'm');
    if (!ctx.setLook || !ctx.setLook(ch)) return { err: 'bad_char' }; d.ch = ch; return { r: { ch } };
  }
  op_mor(d, a) {
    if (!(d.cb && d.cb.look > 0)) return { err: 'no_book' }; const k = typeof a.k === 'string' ? a.k : '', F = (E.GD.MORF || {})[k];
    if (k && (!F || !MT[k])) return { err: 'bad_form' }; if (k && int(d.lv) < F[1]) return { err: 'low_level' }; d.mor = k; return { r: { mor: k } };
  }
  op_cbuy(d, a, ctx) {
    const id = String(a.id), p = CSP[id]; if (!p || p.off) return { err: 'bad_item' }; const cb = d.cb || (d.cb = {}), wk = Math.floor((this.now() / E.DAY + 3) / 7);
    let left = 99; if (p.lim) left = Math.min(left, p.lim - int(cb[id])); if (p.wk) left = Math.min(left, p.wk - (d.cbw && d.cbw.w === wk ? int(d.cbw[id]) : 0));
    if (id === 'bag') left = Math.min(left, BAGX.length - int(d.bx)); if (id === 'fox' && E.have(d, 'pet_fox')) left = 0; left = Math.max(0, left);
    if (!left) return { err: 'limit' }; const q = Math.max(1, Math.min(int(a.q) || 1, p.q ? Math.min(10, left) : 1)), cost = p.pr * q; if (a.pr !== undefined && a.pr !== p.pr) return { err: 'price', id, pr: p.pr }; if (ctx.cash < cost) return { err: 'cash' };
    let L = []; const R = this.R;
    if (p.box) { const T = CBOX[p.box] || [], s = T.reduce((x, r) => x + r[2], 0); for (let k = 0; k < (p.cnt || 1) * q; k++) { let r = R() * s, e = T[0]; for (const t of T) { if ((r -= t[2]) < 0) { e = t; break; } } L.push([e[0], e[1]]); } }
    else if (p.got) L = p.got.map(([g, n]) => [g, g[0] === '@' ? n : n * q]);
    if (id === 'newbie' && E.have(d, 'pet_fox')) L = L.filter(g => g[0] !== 'pet_fox');
    const M = {}; for (const [g, n] of L) M[g] = (M[g] || 0) + n; L = Object.entries(M);
    const real = L.filter(([g]) => g[0] !== '@'), slots = real.filter(([g]) => !IT[g] || !IT[g].st || !E.have(d, g)).length;
    if (slots > E.bagN(d) - E.bagUsed(d)) return { err: 'full', need: slots - (E.bagN(d) - E.bagUsed(d)) };
    let cash = ctx.cash - cost; cb[id] = int(cb[id]) + q; if (p.wk) { if (!d.cbw || d.cbw.w !== wk) d.cbw = { w: wk }; d.cbw[id] = int(d.cbw[id]) + q; }
    for (const [g, n] of L) { if (g === '@bag') d.bx = Math.min(BAGX.length, int(d.bx) + n); else if (g === '@bless') d.cbl = Math.max(this.now(), num(d.cbl)) + n * E.DAY; else E.give(d, g, n); }
    if (id === 'newbie' && !L.some(g => g[0] === 'pet_fox')) { cash += 1500; L.push(['@gem', 1500]); }
    if (p.ttl) d.ttl = p.ttl;
    ctx.setCash(cash); return { r: { id, q, cost, items: L } };
  }
}
module.exports = { Ops, bucket };
