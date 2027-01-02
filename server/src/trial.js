'use strict';
// The test run (시험용 게임물): what the operator decides about it, and what follows from that. The values live in the database and are changed in the
// control room (시험 운영); one that is still empty means "not decided yet" and switches nothing on.
//   on       1: this is a test build (the label, the end date, the head count and the closed cash shop count) · 0: none of them does (the official opening)
//   start    first day, yyyy-mm-dd (Asia/Seoul). Only shown.       end   last day; from the next midnight nobody signs up, logs in or plays. Empty: nobody is ever stopped
//   grade    '' | 12 | 15 | 19: the rating applied for              under14   '' | 0 | 1: may children under 14 sign up. Undecided is the same as no
//   max      how many people may take part in all, those who left included (20,000)
//   cap      how many characters may be in the world at once, if that is fewer than the server's MAX_PLAYERS. Empty: MAX_PLAYERS alone (live.js limit, full)
//   keep     days the drop, boss and trade records and the alerts made from them are kept. Empty: they are not erased
//   shop     1: the cash shop is open during the test
//   free     1: during the test the shop is open and filling up costs nothing (no money moves). Only while "on" is 1, so the official opening ends it by itself
//   tpk      what the teleporter asks for a trip to a hunting ground: so many ruen for every 100 m (region.js fare; the first ground is always free, 0: all are). Counts after the test as well
//   cpk      one part of a dungeon's compass falls in so many kills there (0: none). Counts after the test as well
//   GET  /api/trial                          (anyone)     what the first screen needs to know
//   POST /api/leave {id, pw, ok: 1}          (the player) the account and everything that points at it is erased; also after the end date
//   GET  trial · POST trial {...}            (viewer · owner)     GET accounts/look?id= · POST accounts/delete {id}   (owner)
const { guildOut } = require('./chardel'), { GD } = require('./econ');
const DAY = 86400e3, KST = 9 * 3600e3, LONG = 60;
const DEF = { on: 1, start: '', end: '', grade: '', under14: '', max: 20000, cap: '', keep: '', shop: 0, free: 1, tpk: 60, cpk: 1000 };
const dateOk = s => /^\d{4}-\d\d-\d\d$/.test(s) && !isNaN(Date.parse(s + 'T00:00:00Z')) && new Date(s + 'T00:00:00Z').toISOString().slice(0, 10) === s;
const at = s => Date.parse(s + 'T00:00:00Z') - KST;   // that day's first moment in Seoul
const whole = (v, a, b) => { const n = Number(v); return Number.isInteger(n) && n >= a && n <= b ? n : null; };
const FIELD = {
  on: v => whole(v, 0, 1), shop: v => whole(v, 0, 1), free: v => whole(v, 0, 1), tpk: v => whole(v, 0, 1e5), cpk: v => v === 0 || v === '0' ? 0 : whole(v, 50, 1e6), start: v => v === '' || dateOk(v) ? v : null, end: v => v === '' || dateOk(v) ? v : null,
  grade: v => ['', '12', '15', '19'].includes(String(v)) ? String(v) : null, under14: v => ['', '0', '1'].includes(String(v)) ? String(v) : null,
  max: v => whole(v, 1, 1e6), cap: v => v === '' ? '' : whole(v, 1, 1e5), keep: v => v === '' ? '' : whole(v, 30, 3650),
};

class Trial {
  constructor({ db, admin, live, stats, now, isMaster, invite }) {
    this.db = db; const d = this.d = db.d; this.live = live || null; this.stats = stats || null; this.now = now || Date.now; this.isMaster = isMaster || require('./master').isMaster; this.invite = invite || null; this.gcT = 0;
    d.exec('CREATE TABLE IF NOT EXISTS trial_cfg (k TEXT PRIMARY KEY, v TEXT NOT NULL); CREATE TABLE IF NOT EXISTS trial_meta (k TEXT PRIMARY KEY, v INTEGER NOT NULL);');
    this.set1 = d.prepare('INSERT OR REPLACE INTO trial_cfg (k, v) VALUES (?, ?)'); this.nAcc = d.prepare('SELECT COUNT(*) n FROM accounts');
    this.c = Object.assign({}, DEF); for (const r of d.prepare('SELECT k, v FROM trial_cfg').all()) if (FIELD[r.k]) { const v = FIELD[r.k](JSON.parse(r.v)); if (v !== null) this.c[r.k] = v; }
    this.left = Number((d.prepare("SELECT v FROM trial_meta WHERE k = 'left'").get() || { v: 0 }).v);
    const g = db.gate; db.gate = acc => this.over() || !!(g && g(acc));   // after the end no login opens anything any more
    this.part(); if (this.live) { this.live.cap = () => this.c.cap; this.live.isMaster = this.isMaster; }
    this.audit = admin ? (...x) => admin.audit(...x) : () => {};
    if (admin) {
      admin.route('GET', 'trial', 'viewer', () => this.page());
      admin.route('POST', 'trial', 'owner', (a, b) => this.change(a, b || {}));
      admin.route('GET', 'accounts/look', 'owner', (a, b, u) => this.look(String(u.searchParams.get('id') || '').trim().toLowerCase()));
      admin.route('POST', 'accounts/delete', 'owner', (a, b) => { const id = String((b || {}).id || '').trim().toLowerCase(), r = this.leave(id); if (r.err) return { code: r.err === 'no_acc' ? 404 : 400, err: r.err };
        this.audit(a.id, 'account.delete', '', '', '', `계정 1개와 캐릭터 ${r.chars}명을 지움`); return r; });
    }
  }
  // ---- what follows from the settings
  part() { GD.CPART = this.c.cpk ? 1 / this.c.cpk : 0; }   /* econ.js loot reads it */
  over(t) { const c = this.c; return !!(c.on && c.end) && (t || this.now()) >= at(c.end) + DAY; }
  taken() { return this.nAcc.get().n + this.left; }
  shut() { return !!this.c.on && this.taken() >= this.c.max; }
  shopOpen() { return !this.c.on || !!this.c.shop || this.free(); }
  free() { return !!(this.c.on && this.c.free); }
  minAge() { const g = +this.c.grade || 0; return this.c.under14 === '1' ? g : Math.max(14, g); }
  // why this person may not sign up (null: they may). by: the year of birth; ok: the box "I am old enough and have read the notice" was ticked. Counted by the calendar year, so the box answers for the birthday
  ageWhy(by, ok) { const y = new Date(this.now() + KST).getUTCFullYear(), b = whole(by, 1900, y); if (b === null) return { err: 'birth_need' }; const min = this.minAge(); if (y - b < min) return { err: 'too_young', min }; return ok === 1 || ok === true ? null : { err: 'agree_need' }; }
  // why nobody may sign up right now
  joinWhy() { return this.over() ? { err: 'test_over' } : this.shut() ? { err: 'test_full' } : null; }
  // acc: who asks, if logged in - busy is whether the door would be shut to this one. top: the world holds as many as it takes
  pub(acc) { const c = this.c; return { on: c.on, start: c.start, end: c.end, grade: c.grade, min: this.minAge(), over: this.over() ? 1 : 0, full: this.shut() ? 1 : 0, busy: this.live && this.live.full(acc) ? 1 : 0, top: this.live && this.live.full() ? 1 : 0, shop: this.shopOpen() ? 1 : 0, free: this.free() ? 1 : 0, tpk: this.c.tpk, cpk: this.c.cpk, inv: this.invite && this.invite.only ? 1 : 0 }; }

  // ---- the control room
  /* the hunting grounds the teleporter knows and how far each is from the first town's (0: free) */
  far() { const W = this.live && this.live.terrain && this.live.terrain.world, t = W && W.towns[0] && (W.towns[0].npcs || []).find(n => n[0] === 'teleporter'); return t ? W.zones.filter(z => z.tp && !z.lk).sort((a, b) => a.lv - b.lv).map(z => [z.n, z.lv <= 1 ? 0 : Math.hypot(z.tp[0] - t[1], z.tp[1] - t[2])]) : []; }
  page() { const c = this.c, todo = []; if (!c.start || !c.end) todo.push('시험 시작일과 끝나는 날'); if (!c.grade) todo.push('신청 등급'); if (c.under14 === '') todo.push('14세 미만 허용 여부'); if (c.keep === '') todo.push('기록 보관 기간'); if (c.cap === '') todo.push('동시 접속 상한');
    return { cfg: Object.assign({}, c), taken: this.taken(), left: this.left, far: this.far(), online: this.live ? this.live.byAcc.size : 0, lim: this.live ? this.live.limit() : 0, srv: this.live ? this.live.max : 0, over: this.over() ? 1 : 0, todo: c.on ? todo : [], long: c.start && c.end && (at(c.end) - at(c.start)) / DAY + 1 > LONG ? LONG : 0 }; }
  change(a, b) { const n = Object.assign({}, this.c); for (const k in b) { if (!FIELD[k]) continue; const v = FIELD[k](b[k]); if (v === null) return { code: 400, err: 'bad_input', k }; n[k] = v; }
    if (n.start && n.end && n.end < n.start) return { code: 400, err: 'bad_dates' };
    const was = {}, is = {}; for (const k in n) if (n[k] !== this.c[k]) { was[k] = this.c[k]; is[k] = n[k]; } if (!Object.keys(is).length) return this.page();
    this.db.tx(() => { for (const k in is) this.set1.run(k, JSON.stringify(is[k])); }); this.c = n; this.part(); this.gcT = 0; this.audit(a.id, 'trial.set', '', was, is); this.tick(); return this.page(); }
  look(id) { const a = this.db.account(id); if (!a) return { code: 404, err: 'no_acc' }; return { id, created: a.created, cash: a.cash, master: this.isMaster(id) ? 1 : 0, chars: this.db.chars(id).map(c => ({ nm: c.nm, lv: c.lv })) }; }

  // ---- once a minute: everyone out when the last day is over; now and then the old records go
  tick() { const t = this.now();
    if (this.over(t) && this.live) for (const acc of [...this.live.byAcc.keys()]) this.live.kick(acc, 'over');
    if (this.c.keep && t - this.gcT >= 3600e3) { this.gcT = t; this.purge(t - this.c.keep * DAY); } }
  run(sql, ...p) { try { return Number(this.d.prepare(sql).run(...p).changes); } catch (e) { if (/no such table/.test(e.message)) return 0; throw e; } }
  rows(sql, ...p) { try { return this.d.prepare(sql).all(...p); } catch (e) { if (/no such table/.test(e.message)) return []; throw e; } }
  purge(before) { if (this.stats) this.stats.flush(); return this.db.tx(() => { let n = 0; for (const T of ['drops_log', 'boss_log', 'trades_log', 'alerts']) n += this.run(`DELETE FROM ${T} WHERE t < ?`, before);
    this.run("UPDATE legend_log SET cid = '' WHERE t < ?", before);
    this.run('DELETE FROM alert_memo WHERE alert NOT IN (SELECT n FROM alerts)'); return n; }); }

  // ---- leaving: the account, its characters and whatever names them. Records of the game's economy stay as numbers, without who it was
  leave(id) {
    if (!this.db.account(id)) return { err: 'no_acc' }; if (this.isMaster(id)) return { err: 'master' };   /* the owner's id is never given out again, so it could not come back */
    if (this.live) this.live.kick(id, 'left'); if (this.stats) this.stats.flush();
    if (this.weekly) this.weekly.forget(id); const L = this.db.chars(id); if (this.live && this.live.party) for (const c of L) this.live.party.forget(c.cid);
    this.db.tx(() => {
      for (const c of L) { guildOut(this.db, c.cid);
        for (const T of ['gapp', 'stalls', 'char_pos', 'sessions']) this.run(`DELETE FROM ${T} WHERE cid = ?`, c.cid);
        for (const T of ['drops_log', 'boss_log', 'legend_log']) this.run(`UPDATE ${T} SET cid = '' WHERE cid = ?`, c.cid);
        this.run("UPDATE trades_log SET a = '' WHERE a = ?", c.cid); this.run("UPDATE trades_log SET b = '' WHERE b = ?", c.cid);
        this.run('DELETE FROM alert_memo WHERE alert IN (SELECT n FROM alerts WHERE instr(target, ?) > 0)', c.cid); this.run('DELETE FROM alerts WHERE instr(target, ?) > 0', c.cid);
        for (const s of this.rows('SELECT cid, v FROM stalls WHERE srv = ? AND instr(v, ?) > 0', c.srv, c.nm)) { const v = JSON.parse(s.v); let did = 0; for (const h of v.h || []) for (const w of [' → ', ' ← ']) if (typeof h.t === 'string' && h.t.endsWith(w + c.nm)) { h.t = h.t.slice(0, -c.nm.length) + '모험가'; did = 1; } if (did) this.run('UPDATE stalls SET v = ? WHERE cid = ?', JSON.stringify(v), s.cid); } }
      for (const T of ['dx', 'dx_day', 'hunt_day', 'bonfire_day', 'invite_use', 'tokens', 'chars']) this.run(`DELETE FROM ${T} WHERE acc = ?`, id);
      this.run("UPDATE audit SET target = '(탈퇴한 계정)' WHERE target = ? AND action LIKE 'account.%'", id);
      this.run('DELETE FROM accounts WHERE id = ?', id); this.run("INSERT INTO trial_meta (k, v) VALUES ('left', 1) ON CONFLICT (k) DO UPDATE SET v = v + 1");
    });
    this.left++; if (this.live) for (const c of L) this.live.lastPos.delete(c.cid); if (this.live && this.live.guildsGone) this.live.guildsGone(); return { ok: 1, chars: L.length };
  }
}
module.exports = { Trial, DEF };
