'use strict';
// A Zone is one running instance (channel) of one map: it owns every player and mob in it,
// runs the 20 Hz simulation and emits per-client delta snapshots at 10 Hz.
//
// The zone never touches sockets. It talks to the outside only through:
//   in : handle({op:'join'|'leave'|'msg', sid, ...})   (delivered by the bus on topic zone.<id>)
//   out: bus.publish('sess.<sid>', encodedString)       (the gateway forwards it to the socket)
//        bus.publish('chat.global', encodedString)      (every gateway broadcasts it)
//        store.save(key, profile)
// so a zone can later run in its own process with a networked bus (see README "Scaling").
const R = require('../shared/rules');
const PR = require('../shared/protocol');
const { encode } = require('./codec');
const { Grid } = require('./aoi');
const { Player } = require('./player');
const { makeMob, makeScare, tickMob, onHurt, ownerOf } = require('./mob');
const { playerHit, mobHit, goldRoll } = require('./combat');

const { KIND, FL, MOB_ANIM, PC_ANIM, Q, NF } = PR;
const AOI_R = R.aoi.radius, AOI_RH = R.aoi.radius + R.aoi.hysteresis, AOI_R2 = AOI_R * AOI_R, AOI_RH2 = AOI_RH * AOI_RH;
const SK_KIND = { atk: 0, s1: 1, s2: 2, s3: 3 };
const ATK_TOL = 0.15;     // s a swing may arrive early (network jitter)
const FIX_GAP = 0.25;     // s between two corrections; moves in between are dropped

class Zone {
  // opts: { id, map (from loadMap), mapId, ch, bus, store, cfg, rnd?, wall? }
  constructor(o) {
    this.id = o.id; this.mapId = o.mapId; this.ch = o.ch; this.map = o.map; this.col = o.map.collision;
    this.bus = o.bus; this.store = o.store; this.cfg = o.cfg;
    this.rnd = o.rnd || Math.random;
    this.wall = o.wall || (() => performance.now() / 1000);   // real time, for movement budgets
    const b = o.map.bounds;
    this.grid = new Grid(b.x0, b.z0, b.x1, b.z1, AOI_RH / 2);
    this.ents = new Map();      // id -> player | mob | scarecrow
    this.players = new Map();   // id -> player
    this.bySid = new Map();     // session id -> player
    this.nextId = 1;
    this.now = 0; this.tickNo = 0; this.stamp = 0;
    this.snapEvery = Math.max(1, Math.round(o.cfg.TICK_HZ / o.cfg.SNAP_HZ));
    this.evs = [];              // events since the last snapshot: {x, z, to, row}
    this.pending = [];          // delayed hits: {t, p, kind, tid, x, z, n}
    this.tickMs = 0; this.tickMax = 0;
    this.hitOut = { v: 0, crit: false };
    // scratch for snapshot building (reused every viewer, every snapshot)
    this._a = []; this._u = []; this._r = []; this._ev = []; this._v = null;
    this._visit = (e, d2) => {
      const v = this._v, known = v.known;
      if (known.has(e)) { known.set(e, this.stamp); if (e.mask) this._u.push(e.uRow); }
      else if (d2 <= AOI_R2) { known.set(e, this.stamp); this._a.push(this.addRow(e)); }
    };
    this.spawnAll();
  }

  // ---------------- world population ----------------
  spawnAll() {
    const S = this.map.spawn;
    const add = (type, list) => { for (const h of list || []) this.addEnt(makeMob(this.nextId++, type, h, this.col, this.rnd)); };
    for (const k of Object.keys(R.spawnMix)) (S[k] || []).forEach((h, i) => add(R.spawnMix[k][i % R.spawnMix[k].length], [h]));
    if (S.boss) add('boss', [S.boss]);
    for (const p of S.scare || []) this.addEnt(makeScare(this.nextId++, p));
  }
  addEnt(e) { this.ents.set(e.id, e); this.grid.insert(e); }
  removeEnt(e) { this.ents.delete(e.id); this.grid.remove(e); }
  respawn(m) {
    this.removeEnt(m);
    const n = makeMob(this.nextId++, m.type, m.home, this.col, this.rnd);
    this.addEnt(n);
    if (n.boss) this.event(n.x, n.z, null, ['sp', n.id]);
  }

  get count() { return this.players.size; }

  // ---------------- bus input ----------------
  handle(msg) {
    if (msg.op === 'msg') { const p = this.bySid.get(msg.sid); if (p) this.onMsg(p, msg.m); }
    else if (msg.op === 'join') this.join(msg.sid, msg.key, msg.profile);
    else if (msg.op === 'leave') this.leave(msg.sid);
  }
  send(p, obj) { this.bus.publish('sess.' + p.sid, encode(obj)); }
  err(p, code, extra) { this.send(p, Object.assign({ t: 'err', c: code }, extra)); }
  event(x, z, to, row) { this.evs.push({ x, z, to, row }); }

  join(sid, key, prof) {
    const p = new Player(this.nextId++, sid, prof);
    p.key = key;
    const H = this.map.spawn.hero;
    if (p.x === null || !Number.isFinite(p.x) || this.col.blocked(p.x, p.z, p.r)) { p.x = H[0]; p.z = H[1]; }
    p.safe = R.inSafe(p.x, p.z, this.map.yaw, this.map.ws);
    p.mvT = this.wall(); p.saveAt = this.now + this.cfg.SAVE_EVERY_S * (0.5 + 0.5 * this.rnd());
    this.players.set(p.id, p); this.bySid.set(sid, p); this.addEnt(p);
    this.send(p, { t: 'welcome', id: p.id, you: p.full(), map: this.mapId, zone: this.id, ch: this.ch, rv: R.version, pv: PR.version,
      tick: this.cfg.TICK_HZ, snap: this.cfg.SNAP_HZ, aoi: AOI_R });
  }
  leave(sid) {
    const p = this.bySid.get(sid); if (!p) return;
    p.gone = true; this.bySid.delete(sid); this.players.delete(p.id); this.removeEnt(p);
    this.save(p);
  }
  save(p) {
    this.store.save(p.key, p.profile()).catch(e => console.error('[zone] save failed', p.key, e.message));
  }
  saveAll() { for (const p of this.players.values()) this.save(p); }

  // ---------------- client messages ----------------
  onMsg(p, m) {
    switch (m.t) {
      case 'mv': return this.onMove(p, m);
      case 'atk': return this.onAttack(p, m);
      case 'sk': return this.onSkill(p, m);
      case 'use': return this.onUse(p, m);
      case 'buy': return this.onBuy(p, m);
      case 'eq': return this.onEquip(p, m);
      case 'rv': return this.onRevive(p);
      case 'chat': return this.onChat(p, m);
      default: return this.err(p, 'bad_type');
    }
  }

  onMove(p, m) {
    if (p.dead) return;
    const x = m.x / Q, z = m.z / Q, now = this.wall();
    if (!Number.isFinite(x) || !Number.isFinite(z)) return this.err(p, 'bad_args');
    const M = R.move, rate = p.speed * M.tolerance;
    p.mvBudget = Math.min(rate * M.budgetCap, p.mvBudget + (now - p.mvT) * rate); p.mvT = now;
    if (p.fixUntil > now) return;
    const dist = Math.hypot(x - p.x, z - p.z);
    p.mvBudget -= dist;
    if (p.mvBudget < -M.slack || (dist > 0 && (this.col.blocked(x, z, p.r * 0.9) || !this.col.segmentClear(p.x, p.z, x, z)))) return this.fix(p, now);
    p.x = x; p.z = z;
    if (Number.isInteger(m.d) && m.d >= 0 && m.d < 8) p.d = m.d;
    if (Number.isInteger(m.a) && m.a >= 0 && m.a < 8) p.a = m.a;
    p.safe = R.inSafe(x, z, this.map.yaw, this.map.ws);
    this.grid.move(p);
  }
  // rejected move: count it, then put the client back where the server has it
  fix(p, now) { p.fixes++; this.place(p, now); }
  place(p, now) {
    p.mvBudget = 0; p.fixUntil = now + FIX_GAP;
    this.send(p, { t: 'fix', x: Math.round(p.x * Q), z: Math.round(p.z * Q) });
  }

  target(id) { const e = this.ents.get(id); return e && e.kind !== KIND.player && !e.dead ? e : null; }
  reach(p, T) {
    const C = R.classes[p.cls];
    return (C.range ? C.range + 1 : R.combat.meleeReach) + T.r + R.combat.reachTolerance;
  }
  // swing timing: returns false (and tells the client) when still recovering
  swingReady(p) {
    if (this.now < p.nextAtk - ATK_TOL) { this.err(p, 'cd'); return false; }
    return true;
  }
  // when a hit at distance d lands: wind-up (scaled by attack speed) + projectile flight
  hitDelay(p, d) {
    const C = R.classes[p.cls];
    return R.combat.meleeHitDelay / (1 + p.buffs.atkSpd) + (C.shot ? d / R.combat.shotSpeed[C.shot] : 0);
  }

  onAttack(p, m) {
    if (p.dead) return;
    const T = this.target(m.id); if (!T) return this.err(p, 'no_target');
    const d = Math.hypot(T.x - p.x, T.z - p.z);
    if (d > this.reach(p, T)) return this.err(p, 'range');
    if (!this.swingReady(p)) return;
    p.nextAtk = Math.max(this.now, p.nextAtk) + p.atkInterval;
    this.pending.push({ t: this.now + this.hitDelay(p, d), p, kind: '', tid: T.id, x: 0, z: 0 });
    this.event(p.x, p.z, null, ['a', p.id, T.id, SK_KIND.atk]);
  }

  onSkill(p, m) {
    if (p.dead) return;
    const id = m.id, C = R.classes[p.cls], S = Object.hasOwn(C.sk, id) ? C.sk[id] : null;
    if (!S) return this.err(p, 'bad_args');
    if (this.now < p.cd[id] - ATK_TOL) return this.err(p, 'cd');
    if (p.mp < S.mp) return this.err(p, 'mp');
    if (id === 's3') {
      p.mp -= S.mp; p.cd.s3 = this.now + S.cd; p.cryT = R.combat.s3.dur;
      this.event(p.x, p.z, null, ['s', p.id, 0, SK_KIND.s3]);
      return;
    }
    let T = m.k != null ? this.target(m.k) : null;
    const whirl = id === 's2' && !C.range;
    if (!T && !whirl) {
      if (id === 's1') return this.err(p, 'no_target');
      T = this.nearestTarget(p.x, p.z, C.range + 1);                 // client: target or nearest within range+1
      if (!T) return this.err(p, 'no_target');
    }
    const d = T ? Math.hypot(T.x - p.x, T.z - p.z) : 0;
    if (T && d > this.reach(p, T)) return this.err(p, 'range');
    p.mp -= S.mp; p.cd[id] = this.now + S.cd;
    p.nextAtk = Math.max(p.nextAtk, this.now + R.combat.skillLock / (1 + p.buffs.atkSpd));
    this.event(p.x, p.z, null, ['s', p.id, T ? T.id : 0, SK_KIND[id]]);
    const S2 = R.combat.s2;
    if (id === 's1') this.pending.push({ t: this.now + this.hitDelay(p, d), p, kind: 's1', tid: T.id, x: 0, z: 0 });
    else if (whirl) for (const h of S2.whirlHits) this.pending.push({ t: this.now + h, p, kind: 'whirl', tid: 0, x: 0, z: 0 });
    else if (p.cls === 'archer') {
      // volley: the target plus up to two more wolves within multiR of it
      const list = [T];
      this.grid.each(T.x, T.z, S2.multiR, e => { if (list.length <= S2.multiExtra && e !== T && e.kind === KIND.mob && !e.dead) list.push(e); });
      list.forEach((e, i) => this.pending.push({ t: this.now + this.hitDelay(p, Math.hypot(e.x - p.x, e.z - p.z)) + i * S2.multiGap, p, kind: 's2', tid: e.id, x: 0, z: 0 }));
    } else this.pending.push({ t: this.now + this.hitDelay(p, d), p, kind: 'aoe', tid: T.id, x: T.x, z: T.z });
  }
  nearestTarget(x, z, r) {
    let best = null, bd = r * r;
    this.grid.each(x, z, r, (e, d2) => { if (e.kind !== KIND.player && !e.dead && d2 < bd) { bd = d2; best = e; } });
    return best;
  }

  resolvePending() {
    const L = this.pending; let w = 0;
    for (let i = 0; i < L.length; i++) {
      const h = L[i];
      if (h.t > this.now) { L[w++] = h; continue; }
      const p = h.p; if (p.gone || p.dead) continue;
      if (h.kind === 'whirl') { this.grid.each(p.x, p.z, R.combat.s2.whirlR, e => { if (e.kind !== KIND.player && !e.dead) this.hurt(e, p, 's2'); }); continue; }
      const T = this.ents.get(h.tid);
      if (h.kind === 'aoe') { const ax = T && !T.dead ? T.x : h.x, az = T && !T.dead ? T.z : h.z; this.grid.each(ax, az, R.combat.s2.aoeR, e => { if (e.kind !== KIND.player && !e.dead) this.hurt(e, p, 's2'); }); continue; }
      if (!T || T.dead) continue;
      // melee swings must still connect at the hit frame (client checks 2.6 + T.r)
      if (!R.classes[p.cls].range && Math.hypot(T.x - p.x, T.z - p.z) > R.combat.meleeReach + T.r + R.combat.reachTolerance) continue;
      this.hurt(T, p, h.kind);
    }
    L.length = w;
  }

  // client hurtMob(): miss roll (basic attacks only), damage, stagger, aggro, death
  hurt(m, p, sk) {
    const r = playerHit(p, m, sk, this.rnd, this.hitOut);
    if (!r.v) { this.event(m.x, m.z, null, ['m', p.id, m.id]); onHurt(m, p, 0); return; }
    m.hp -= r.v;
    this.event(m.x, m.z, null, ['h', p.id, m.id, r.v, (r.crit ? 1 : 0) | (sk ? 2 : 0)]);
    if (m.kind === KIND.scare) { if (m.hp <= 0) m.hp = m.max; return; }
    onHurt(m, p, r.v);
    if (m.hp <= 0) this.killMob(m, p);
  }

  killMob(m, killer) {
    m.dead = true; m.hp = 0; m.a = MOB_ANIM.die; m.deadT = 0; m.biteT = -1; if (R.mobs[m.type].boss) m.backAt = require('./bosstime').bossAt(m.type, Date.now(), 1);
    const o = ownerOf(m, this.players) || killer, T = R.mobs[m.type];
    this.event(m.x, m.z, null, ['k', m.id, o.id]);
    m.tgt = null; m.dmgBy.clear();
    // everything goes straight into the owner's inventory (free auto-pickup)
    const g = goldRoll(T, m.boost, this.rnd);
    o.gold += g; this.event(0, 0, o, ['gold', g]);
    this.gainExp(o, Math.max(1, Math.round(T.exp * (m.boost ? R.elite.exp : 1) * R.expMult(o.lv, m.lv))));
    if (this.rnd() < T.pot && (!T.drops || T.drops.pot)) this.give(o, 'pot', T.drops ? T.drops.pot : 1);
    if (T.drops) {
      if (T.drops.scrA) this.give(o, 'scrA', T.drops.scrA);
      if (this.rnd() < T.drops.scrW) this.give(o, 'scrW', 1);
      const bp = {}; for (let i = 0; i < (T.drops.buffPots || 0); i++) { const k = R.buffPots[Math.floor(this.rnd() * R.buffPots.length)]; bp[k] = (bp[k] || 0) + 1; }
      for (const k in bp) this.give(o, k, bp[k]);
    }
    o.kills++;
    this.event(0, 0, o, ['kill', m.type]);
  }
  give(p, item, n) { p.inv[item] = (p.inv[item] || 0) + n; p.invV++; this.event(0, 0, p, ['item', item, n]); }
  gainExp(p, v) {
    p.exp += v; this.event(0, 0, p, ['exp', v]);
    let up = false;
    while (p.lv < R.LV_CAP && p.exp >= R.need(p.lv)) { p.exp -= R.need(p.lv); p.lv++; up = true; }
    if (up) { p.recalc(); p.hp = p.stats.maxHp; p.mp = p.stats.maxMp; this.event(p.x, p.z, null, ['l', p.id, p.lv]); }
  }

  // client mobAttack() + hurtPlayer()
  mobAttack(m, p) {
    const v = mobHit(m, p, this.rnd);
    if (!v) { this.event(p.x, p.z, null, ['m', m.id, p.id]); return; }
    p.hp -= v; p.hurtT = R.regen.hurtBlock;
    this.event(p.x, p.z, null, ['h', m.id, p.id, v, 0]);
    if (p.hp <= 0) { p.hp = 0; p.dead = true; p.a = PC_ANIM.death; p.cryT = 0; this.event(p.x, p.z, null, ['k', p.id, m.id]); }
  }

  onUse(p, m) {
    if (p.dead) return;
    const id = m.item, it = Object.hasOwn(R.items, id) ? R.items[id] : null;
    if (!it || it.kind === 'misc') return this.err(p, 'bad_args');
    if (!(p.inv[id] > 0)) return this.err(p, 'no_item');
    if (it.kind === 'heal') {
      if ((p.potCd[it.cdGroup] || 0) > this.now) return this.err(p, 'cd');
      if (p.hp >= p.stats.maxHp) return this.err(p, 'hp_full');
      const h = it.heal[0] + Math.floor(this.rnd() * (it.heal[1] - it.heal[0] + 1));
      p.hp = Math.min(p.stats.maxHp, p.hp + h); p.potCd[it.cdGroup] = this.now + it.cd;
      this.event(p.x, p.z, null, ['hl', p.id, h]);
    } else {
      if (it.cls && it.cls !== p.cls) return this.err(p, 'class');
      p.bf[id] = it.dur; p.recalc(); p.bfV++;          // re-drinking refreshes the duration
      this.event(p.x, p.z, null, ['bf', p.id, id]);
    }
    p.inv[id]--; p.invV++;
  }

  // equip / unequip one gear slot: m = {s: slot, on: 0|1}
  onEquip(p, m) {
    if (p.dead || typeof m.s !== 'string' || !Object.hasOwn(R.classes[p.cls].eq, m.s)) return this.err(p, 'bad_args');
    const i = p.off.indexOf(m.s);
    if (m.on && i >= 0) p.off.splice(i, 1); else if (!m.on && i < 0) p.off.push(m.s); else return;
    p.recalc(); p.hp = Math.min(p.stats.maxHp, p.hp);
  }

  onBuy(p, m) {
    const price = Object.hasOwn(R.shop.items, m.item) ? R.shop.items[m.item] : 0, n = m.n === undefined ? 1 : m.n;
    if (!price || !Number.isInteger(n) || n < 1 || n > R.shop.maxQty) return this.err(p, 'bad_args');
    const mer = this.map.spawn.merchant;
    if (!mer || Math.hypot(p.x - mer[0], p.z - mer[1]) > R.shop.range) return this.err(p, 'range');
    if (p.gold < price * n) return this.err(p, 'gold');
    p.gold -= price * n; p.inv[m.item] = (p.inv[m.item] || 0) + n; p.invV++;
    this.event(0, 0, p, ['buy', m.item, n, price * n]);
  }

  onRevive(p) {
    if (!p.dead) return;
    const H = this.map.spawn.hero;
    p.dead = false; p.hp = p.stats.maxHp; p.mp = p.stats.maxMp; p.a = PC_ANIM.idle; p.x = H[0]; p.z = H[1]; p.hurtT = 0;
    p.safe = R.inSafe(p.x, p.z, this.map.yaw, this.map.ws); this.grid.move(p);
    this.place(p, this.wall());
  }

  // text already length/flood checked by the gateway
  onChat(p, m) {
    const out = encode({ t: 'chat', id: p.id, n: p.name, m: m.m, g: m.g ? 1 : 0 });
    if (m.g) { this.bus.publish('chat.global', out); return; }
    this.grid.each(p.x, p.z, R.chat.localR, e => { if (e.kind === KIND.player) this.bus.publish('sess.' + e.sid, out); });
  }

  // ---------------- simulation ----------------
  tick(dt) {
    const t0 = performance.now();
    this.now += dt; this.tickNo++;
    this.resolvePending();
    for (const p of this.players.values()) this.tickPlayer(p, dt);
    for (const e of this.ents.values()) if (e.kind !== KIND.player) tickMob(this, e, dt);
    if (this.tickNo % this.snapEvery === 0) this.snapshot();
    const ms = performance.now() - t0;
    this.tickMs = this.tickMs * 0.95 + ms * 0.05; if (ms > this.tickMax) this.tickMax = ms;
    return ms;
  }
  tickPlayer(p, dt) {
    if (p.cryT > 0) p.cryT = Math.max(0, p.cryT - dt);
    let expired = false;
    for (const k in p.bf) { p.bf[k] -= dt; if (p.bf[k] <= 0) { delete p.bf[k]; expired = true; } }
    if (expired) { p.recalc(); p.bfV++; }
    if (p.dead) return;
    p.hurtT = Math.max(0, p.hurtT - dt);
    p.mp = Math.min(p.stats.maxMp, p.mp + dt * (R.regen.mp + p.buffs.mpRegen));
    if (p.hurtT <= 0) p.hp = Math.min(p.stats.maxHp, p.hp + dt * R.regen.hp);
    if (this.now >= p.saveAt) { p.saveAt = this.now + this.cfg.SAVE_EVERY_S; this.save(p); }
  }

  // ---------------- snapshots ----------------
  // Per entity, once per snapshot: quantise the dynamic fields, diff against the previous
  // snapshot, and cache the update row. Every viewer that already knows the entity gets the
  // very same row object, so the per-viewer cost is one membership test.
  netUpdate(e) {
    let fl = 0;
    if (e.elite) fl |= FL.elite; if (e.dead) fl |= FL.dead; if (e.boss) fl |= FL.boss;
    if (e.kind === KIND.player) { if (e.cryT > 0) fl |= FL.cry; for (const k in e.bf) { fl |= FL.potion; break; } }
    const x = Math.round(e.x * Q), z = Math.round(e.z * Q), hp = Math.max(0, Math.ceil(e.hp));
    const first = !e.net; if (first) { e.net = new Int32Array(NF); e.uRow = []; }
    const n = e.net; let mask = 0;
    if (n[0] !== x) { n[0] = x; mask |= 1; } if (n[1] !== z) { n[1] = z; mask |= 2; }
    if (n[2] !== e.d) { n[2] = e.d; mask |= 4; } if (n[3] !== e.a) { n[3] = e.a; mask |= 8; }
    if (n[4] !== hp) { n[4] = hp; mask |= 16; } if (n[5] !== e.max) { n[5] = e.max; mask |= 32; }
    if (n[6] !== fl) { n[6] = fl; mask |= 64; } if (n[7] !== e.lv) { n[7] = e.lv; mask |= 128; }
    e.mask = first ? 0 : mask;
    if (e.mask) { const u = e.uRow; u.length = 0; u.push(e.id, mask); for (let i = 0; i < NF; i++) if (mask & (1 << i)) u.push(n[i]); }
  }
  addRow(e) {
    if (e.aStamp !== this.stamp) { const n = e.net; e.aRow = [e.id, e.kind, e.type, e.name, n[0], n[1], n[2], n[3], n[4], n[5], n[6], n[7]]; e.aStamp = this.stamp; }
    return e.aRow;
  }
  snapshot() {
    this.stamp++;
    for (const e of this.ents.values()) this.netUpdate(e);
    const a = this._a, u = this._u, r = this._r, ev = this._ev, evs = this.evs;
    for (const v of this.players.values()) {
      a.length = 0; u.length = 0; r.length = 0; ev.length = 0; this._v = v;
      this.grid.each(v.x, v.z, AOI_RH, this._visit);
      for (const [e, st] of v.known) if (st !== this.stamp) { r.push(e.id); v.known.delete(e); }
      for (let i = 0; i < evs.length; i++) {
        const E = evs[i];
        if (E.to ? E.to === v : (E.x - v.x) * (E.x - v.x) + (E.z - v.z) * (E.z - v.z) <= AOI_RH2) ev.push(E.row);
      }
      const me = this.meDelta(v);
      if (!a.length && !u.length && !r.length && !ev.length && !me) continue;
      const msg = { t: 'snap', tk: this.tickNo };
      if (a.length) msg.a = a; if (u.length) msg.u = u; if (r.length) msg.r = r; if (ev.length) msg.ev = ev; if (me) msg.me = me;
      this.bus.publish('sess.' + v.sid, encode(msg));
    }
    evs.length = 0;
    this._v = null;
  }
  // private fields that changed since the last snapshot, or null
  meDelta(p) {
    const s = p.sent, st = p.stats; let o = null;
    const put = (k, v) => { if (s[k] !== v) { s[k] = v; (o || (o = {}))[k] = v; } };
    put('hp', Math.ceil(p.hp)); put('mp', Math.floor(p.mp)); put('mhp', st.maxHp); put('mmp', st.maxMp);
    put('lv', p.lv); put('exp', p.exp); put('need', R.need(p.lv)); put('gold', p.gold);
    put('spd', p.speed); put('aint', Math.round(p.atkInterval * 1000) / 1000);
    if (s.invV !== p.invV) { s.invV = p.invV; (o || (o = {})).inv = p.inv; }
    if (s.bfV !== p.bfV) { s.bfV = p.bfV; (o || (o = {})).bf = p.bfOut(); }
    return o;
  }
}

module.exports = { Zone };
