'use strict';
// The control room's reading side and its few switches, as pages of the admin API (admin.js checks the login and the role):
//   GET  summary · drops · bosses · economy · people · alerts · settings      (viewer and up)
//   POST drops/override {key, mult, dur} · drops/revert {key} · drops/event {mult, hours, exclude_rare} · DELETE drops/event   (owner)
//   POST alerts/state {n, state, memo}                                          (operator and up)
//   POST accounts/password {id, pw}   a new password for a game account; all its logins end, its characters stay  (owner)
// Nothing here changes payment settings, hands out items or 루엔, or suspends anyone. Secrets are never sent: settings shows what is on, not keys.
// Every ten minutes the records are searched for things worth a look (alerts); nothing is punished automatically.
const { GD, IT, MT } = require('./econ');
const { BOSS_HR } = require('./bosstime');
const pics = require('./pics');
const { Q } = require('./weekly');
const { LUX, dayOf, band } = require('./stats');
const { KEYS, LNAME, keyOf, week } = require('./tune');
const { pwOk } = require('./db');
const HOUR = 3600e3, DAY = 86400e3, WEEK = 7 * DAY, KST = 9 * HOUR, MON = 4 * DAY;
const weekStart = t => week(t) * WEEK + MON - KST;
const BOOKS = new Set(); for (const k in GD.DROP) for (const r of GD.DROP[k][2]) if (r[5] === 'B') BOOKS.add(r[0]);
let SCRB = 0; for (const k in GD.BOSSDROP || {}) if (GD.BOSSDROP[k].some(r => r[0] === 'scrA' && r[1] >= 1)) SCRB += (BOSS_HR[k] || []).length * 7; for (const k in GD.XDROP || {}) for (const r of GD.XDROP[k]) if (r[0] === 'scrA' && r[1] >= 1) SCRB += (BOSS_HR[k] || []).length * 7 * (r[2] || 1);
// the watched lines: name, why it matters in a few words, this week's target for the whole realm (null: no target)
const { OWN } = require('./econ');
const LINES = [
  { key: 'day_mob', get name() { return IT.scrW.n + ' (일반 몬스터)'; }, wk: 'D', cap: 1 }, { key: 'zel_mob', get name() { return IT.scrA.n + ' (일반 몬스터)'; }, wk: 'Z', cap: 1 },
  { key: 'day_boss', get name() { return IT.scrW.n + ' (보스 확정)'; }, goal: SCRB, fixed: 1 }, { key: 'zel_boss', get name() { return IT.scrA.n + ' (보스 확정)'; }, goal: SCRB, fixed: 1 },
  { key: 'lux_boss', name: '명품 (보스)', goal: LUX.size * Q.L }, { key: 'lux_mob', name: '명품 (일반 몬스터)', goal: LUX.size * Q.L },
  { key: 'book_boss', name: '스킬북 (보스)', goal: BOOKS.size * Q.B || null }, { key: 'book_mob', name: '스킬북 (일반 몬스터)', wk: 'K', cap: 1 },
  { key: 'mr', name: 'MR 방어구', goal: null } ];
const REOPEN_MS = 3600e3;
const HOURLY = [14300, 26100, 27200, 33000, 33000];   // 그 레벨대 자동사냥 한 시간 루엔 (구성안의 가정값): 큰 거래를 가리는 기준
const IN_KINDS = { 'pick+': '사냥', 'sell+': '상점에 팔기', 'quest+': '예전 퀘스트' }, OUT_KINDS = { 'buy-': '상점에서 사기', 'craft-': '제작 수수료', 'bagx-': '가방 넓히기', 'mkfee-': '거래소 수수료', 'offer-': '도감에 바치기', 'bfgive-': '화톳불에 보태기' };
const P2P = /^(mk|vd)/;   // 사람끼리 오간 루엔 (생긴 것도 사라진 것도 아님)

class Control {
  constructor({ cfg, db, admin, stats, tune, weekly, live, now, env, skc, trial, own: ownv, align, legend, lbook }) { this.legend = legend || null; this.lbook = lbook || null; this.skc = skc || null; this.align = align || null; this.own = ownv || null; this.trial = trial || null;
    this.cfg = cfg || {}; this.db = db; this.d = db.d; this.admin = admin; this.stats = stats; this.tune = tune; this.weekly = weekly || null; this.live = live || null; this.now = now || Date.now; this.env = env || process.env;
    this.d.exec(`CREATE TABLE IF NOT EXISTS alerts (n INTEGER PRIMARY KEY AUTOINCREMENT, t INTEGER NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, detail TEXT NOT NULL, sev INTEGER NOT NULL DEFAULT 1, state TEXT NOT NULL DEFAULT 'new', memo TEXT NOT NULL DEFAULT '', seen INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE IF NOT EXISTS alert_memo (n INTEGER PRIMARY KEY AUTOINCREMENT, alert INTEGER NOT NULL, t INTEGER NOT NULL, admin TEXT NOT NULL, state TEXT NOT NULL, memo TEXT NOT NULL DEFAULT ''); CREATE INDEX IF NOT EXISTS alert_memo_a ON alert_memo(alert);
      CREATE INDEX IF NOT EXISTS alerts_state ON alerts(state);
      CREATE TABLE IF NOT EXISTS ruen_total (day INTEGER NOT NULL, srv TEXT NOT NULL, sum INTEGER NOT NULL, PRIMARY KEY (day, srv));`);
    for (const c of ['done_at', 'done_sev']) try { this.d.exec(`ALTER TABLE alerts ADD COLUMN ${c} INTEGER NOT NULL DEFAULT 0`); } catch (x) { /* already there */ }
    this.lastScan = 0; this.lastTotal = 0; this.lastOver = 0;
    const A = admin, own = 'owner';
    A.route('GET', 'summary', 'viewer', () => this.summary());
    A.route('GET', 'drops', 'viewer', (a, b, u) => this.drops(u.searchParams.get('srv') || 'draen'));
    A.route('GET', 'bosses', 'viewer', (a, b, u) => this.bosses(u.searchParams.get('srv') || 'draen'));
    A.route('GET', 'economy', 'viewer', (a, b, u) => this.economy(Math.max(1, Math.min(30, +u.searchParams.get('days') || 7))));
    A.route('GET', 'people', 'viewer', () => this.people());
    A.route('GET', 'alerts', 'viewer', () => this.alerts());
    A.route('GET', 'settings', 'viewer', () => this.settings());
    A.route('POST', 'drops/override', own, (a, b) => this.tune.schedule(String(b.key), b.mult, String(b.dur || 'week'), a.id));
    A.route('POST', 'drops/revert', own, (a, b) => this.tune.revert(String(b.key), a.id));
    A.route('POST', 'drops/event', own, (a, b) => this.tune.event(b.mult, b.hours, b.exclude_rare, a.id));
    A.route('DELETE', 'drops/event', own, a => this.tune.eventOff(a.id));
    A.route('GET', 'skills', 'viewer', () => this.skc ? this.skc.view() : { err: 'off' });
    A.route('POST', 'skills/set', own, (a, b) => this.skc ? this.skc.set(b.key, b, a.id) : { err: 'off' });
    A.route('POST', 'skills/reset', own, (a, b) => this.skc ? this.skc.reset(b.key, a.id) : { err: 'off' });
    // ---- what the owner sets himself (owner.js): the same few calls for every kind
    const O = f => (a, b, u) => { if (!this.own) return { err: 'off' }; b = b || {}; if (b.kind !== undefined && typeof b.kind !== 'string' || Array.isArray(b.kinds) && b.kinds.some(k => typeof k !== 'string')) return { err: 'bad_input', code: 400 }; const r = f(a, b, u); return r.err ? { err: r.err, code: r.err === 'stale' || r.err === 'warn' ? 409 : 400, more: { why: r.why, warn: r.warn, key: r.key } } : r; };
    A.route('GET', 'own', 'viewer', O(() => Object.assign(this.own.list(), { old: this.align ? this.align.head() : null })));
    A.route('GET', 'own/old', 'viewer', O((a, b, u) => this.align ? this.align.rows(u.searchParams.get('kind')) : { err: 'off' }));   /* what was set before the values of the plan (align.js) */
    A.route('POST', 'own/old', own, O((a, b) => this.align ? this.align.back(b, a.id) : { err: 'off' }));
    for (const k of ['drop', 'shop', 'item', 'iname', 'mob', 'mname', 'elem', 'regen', 'codex', 'craft', 'crit', 'mage', 'legend', 'lbook', 'aton', 'ruen', 'week']) A.route('GET', 'own/' + k, 'viewer', O(() => this.own.K[k].view()));
    A.route('GET', 'lbook', 'operator', () => this.lbook ? this.lbook.week(c => { const r = this.db.char(c); return r && r.nm; }) : { err: 'off' });
    A.route('GET', 'legend', 'operator', () => this.legend ? this.legend.week(c => { const r = this.db.char(c); return r && r.nm; }) : { err: 'off' });   /* the week's number and when they came: not for everyone who may look */
    A.route('GET', 'own/pics', 'viewer', () => pics.view(this.cfg));
    A.route('POST', 'own/plan', own, O((a, b) => { const K = Object.prototype.hasOwnProperty.call(this.own.m, b.kind), p = K ? this.own.plan(b.kind, b.list) : { bad: 1 }; return p.bad ? { err: 'bad_input', key: p.key } : { n: p.ch.length, rows: p.ch.slice(0, 300).map(c => [c.key, c.was, c.v]), err_list: p.err.slice(0, 50), err_n: p.err.length, warn: p.warn.slice(0, 50), warn_n: p.warn.length, info: this.own.K[b.kind].info ? this.own.K[b.kind].info(p.ch) : undefined }; }));
    A.route('POST', 'own/set', own, O((a, b) => { const p = this.own.m[b.kind] ? this.own.plan(b.kind, b.list) : { bad: 1 }; if (p.bad) return { err: 'bad_input', key: p.key }; if (p.warn.length && !p.err.length && b.sure !== 1) return { err: 'warn', warn: p.warn.slice(0, 50) }; return this.own.set(b.kind, b.list, a.id, b.rev === undefined ? -1 : b.rev); }));
    A.route('POST', 'own/keep', own, O((a, b) => this.own.m[b.kind] ? this.own.seen(b.kind, b.keys, a.id) : { err: 'bad_input' }));
    A.route('POST', 'own/reset', own, O((a, b) => this.own.resetAll(Array.isArray(b.kinds) ? b.kinds : [], a.id, b.rev === undefined ? -1 : b.rev)));
    A.route('POST', 'accounts/password', own, (a, b) => this.accPw(a, b));
    A.route('POST', 'alerts/state', 'operator', (a, b) => this.alertState(a, b));
    this.vt = this.live && this.live.vt ? this.live.vt.open(db, (...x) => admin.audit(...x)) : null;   /* the server's own count of the HP (vital.js) */
    A.route('GET', 'hpcount', 'viewer', () => this.vt ? this.vt.view() : { off: 1 });
    A.route('POST', 'hpcount', own, (a, b) => this.vt && (b.on === 0 || b.on === 1) ? this.vt.set(b.on, a.id) : { code: 400, err: 'bad_input' });
  }
  // the password itself is written nowhere: the record says only whose it was and who changed it
  async accPw(a, b) { const id = typeof b.id === 'string' ? b.id.trim().toLowerCase() : ''; if (!/^[a-z0-9_]{4,16}$/.test(id) || !pwOk(b.pw)) return { code: 400, err: 'bad_input' };
    const may = () => { const t = this.admin.q.tokGet.get(a.h); return !!t && t.admin === a.id && t.role === 'owner'; };   /* whoever asked must still be a logged-in owner when it happens */
    const r = await this.db.setPassword(id, b.pw, () => this.admin.audit(a.id, 'account.password', id, '', '', '게임 계정 비밀번호를 바꿈 · 그 계정의 로그인은 모두 끊김'), may);
    if (r.err) return { code: r.err === 'login' ? 401 : 404, err: r.err };
    if (this.live && this.live.kick) this.live.kick(id, 'auth'); return { ok: 1, chars: this.db.chars(id).length }; }
  all(sql, ...p) { return this.d.prepare(sql).all(...p); }
  one(sql, ...p) { return this.d.prepare(sql).get(...p); }
  // once a minute (index.js): start and end what is due, and now and then look for trouble and note the day's 루엔 total
  tick() { const t = this.now(); this.tune.tick(t); if (this.vt) this.vt.tick(); if (t - this.lastTotal >= HOUR) { this.lastTotal = t; this.totalSoft(t); } if (t - this.lastScan >= 600e3) { this.lastScan = t; this.scan(t); } }
  total(t) { for (const r of this.all("SELECT srv, COALESCE(SUM(json_extract(data, '$.gold')), 0) s FROM chars GROUP BY srv")) this.d.prepare('INSERT OR REPLACE INTO ruen_total (day, srv, sum) VALUES (?, ?, ?)').run(dayOf(t), r.srv, Math.round(r.s)); }

  // the same sum on the running server: a hundred characters at a time with a pause between, so that nobody's game waits for it (every save is opened: 70 ms at 5,000 characters in one go)
  totalSoft(t) { if (this.summing) return; const by = {}; let at = 0; this.summing = 1;
    const step = () => { let L; try { L = this.all("SELECT rowid r, srv, json_extract(data, '$.gold') g FROM chars WHERE rowid > ? ORDER BY rowid LIMIT 100", at); for (const r of L) { at = r.r; by[r.srv] = (by[r.srv] || 0) + (Number(r.g) || 0); }
        if (L.length === 100) { setTimeout(step, 20).unref(); return; }
        for (const s in by) this.d.prepare('INSERT OR REPLACE INTO ruen_total (day, srv, sum) VALUES (?, ?, ?)').run(dayOf(t), s, Math.round(by[s])); } catch (e) { if (!/not open/.test(e.message)) console.error('[control] total', e.message); } this.summing = 0; };
    step(); }

  // ---- drops: this week against the target, what the chance is now, what is set
  drops(srv) {
    this.stats.flush(this.now());
    const t = this.now(), w0 = weekStart(t), el = Math.max(HOUR, t - w0), V = this.tune.view(), got = Object.fromEntries(this.all('SELECT cat, SUM(n) n FROM drops_log WHERE t >= ? AND srv = ? GROUP BY cat', w0, srv).map(r => [r.cat, r.n]));
    const odds = {}, ML = (r, boss) => this.tune.mulFor ? this.tune.mulFor(r, boss) : 1, EV = (r, boss) => Math.min(1, r[1] * (this.tune.evFor ? this.tune.evFor(r, boss) : 1));   // per key: the chances of its lines right now, the operator's multiplier included (a weekly line: target × multiplier, under its cap)
    const due = {}, W = this.weekly, BK = Object.fromEntries(this.all("SELECT boss, COUNT(*) n FROM boss_log WHERE srv = ? AND ev = 'kill' AND t >= ? GROUP BY boss", srv, w0).map(r => [r.boss, r.n])); let at = '', KD = Object.fromEntries(this.all('SELECT mob, SUM(n) n FROM kills_day WHERE srv = ? AND day >= ? GROUP BY mob', srv, dayOf(w0)).map(r => [r.mob, r.n]));   // due: what the kills of this week so far come to at these chances (at: the monster being looked at)
    const put = (k, p) => { if (k && p > 0 && p < 1) { (odds[k] || (odds[k] = [])).push(p); due[k] = (due[k] || 0) + p * (MT[at].boss || MT[at].dragon ? BK[at] || 0 : /^(day|zel)_mob$/.test(k) && W ? W.get(W.week(t), srv, 'z:' + at) : KD[at] || 0); } };
    for (const type in GD.DROP) { const T = MT[type]; if (!T || T.name == null) continue; at = type; for (const r of (OWN.get(type) || { L: GD.DROP[type][2] }).L) { if (r[6]) { put(keyOf(r, !!T.boss), EV(r, !!T.boss)); continue; } const k = keyOf(r, false); if (!k) continue; let p = r[1], wm = 0; if (r[5] && this.weekly) { const w = this.weekly.p(srv, r, T, t, ML(r, false)); if (w >= 0) { p = w; wm = 1; } } put(k, wm ? p : Math.min(1, p * ML(r, false))); } }
    for (const type in GD.BOSSDROP || {}) if (MT[at = type]) for (const r of (OWN.get(type) || { L: GD.BOSSDROP[type] }).L) put(keyOf(r, true), r[6] ? EV(r, true) : Math.min(1, r[1] * ML(r, true)));
    for (const [type, O] of OWN) if (MT[at = type] && !GD.DROP[type] && !(GD.BOSSDROP || {})[type]) for (const r of O.L) if (r[6]) put(keyOf(r, !!MT[type].boss), EV(r, !!MT[type].boss));   /* a monster that had the table of another */
    const rows = LINES.map(L => { const n = got[L.key] || 0, v = V.keys[L.key], O = (odds[L.key] || []).sort((a, b) => a - b), mult = v ? v.mult : 1, goal0 = L.wk ? W ? W.share(srv, L.wk, t) : 0 : L.goal, goal = goal0 && !L.fixed ? Math.round(goal0 * mult * 10) / 10 : goal0;
      return { key: L.key, name: L.name, goal, goal0, sofar: n, forecast: Math.round(n * WEEK / el), few: this.few(goal, n, L.fixed ? n : due[L.key] || 0, WEEK / el, L.cap), fixed: L.fixed ? 1 : 0, cap: L.cap ? 1 : 0, can: KEYS.includes(L.key) ? 1 : 0,
        one_in: O.length ? [Math.round(1 / O[O.length - 1]), Math.round(1 / O[0])] : null, mult, mult_name: LNAME[mult], active: v ? v.active : null, scheduled: v ? v.scheduled : null }; });
    return { srv, week_start: w0, week_end: w0 + WEEK, now: t, early: el < DAY ? 1 : 0, rows, event: V.event, levels: Object.keys(LNAME).map(Number).sort((a, b) => a - b).map(m => ({ mult: m, name: LNAME[m] })) };
  }
  /* too few were hunted to say anything of a line: a handful of finds, or a shortfall that the number of kills alone explains (n: what came, due: what those kills should have given, k: the rest of the week) */
  few(goal, n, due, k, cap) { if (!goal) return 0; const x = n * k / goal; return x > 1.3 ? n < 5 && due < 5 ? 1 : 0 : x < 0.5 && !cap && (due < 5 || due * k / goal < 0.5) ? 1 : 0; }
  light(rows, early) { let s = 0; if (early) return 0; for (const r of rows) { if (!r.goal || r.few) continue; const x = r.forecast / r.goal; if (x > 2) s = 2; else if ((x > 1.3 || x < 0.5 && !r.cap) && s < 1) s = 1; } return s; }

  // ---- bosses: today's hours, who killed it last, the last seven days
  bosses(srv) {
    const t = this.now(), d0 = t - 7 * DAY, out = [], nameOf = cid => { const r = cid && this.db.char(cid); return r ? r.nm : ''; }, gname = gid => { const g = gid && this.one('SELECT n FROM guilds WHERE gid = ?', gid); return g ? g.n : ''; };
    const W = this.live && this.live.terrain && this.live.terrain.world, here = W && W.bosses ? new Set(W.bosses.map(b => b[0])) : null;   /* a boss that does not stand in this world is not waited for */
    for (const k in BOSS_HR) { const T = MT[k]; if (!T || here && !here.has(k)) continue; const H = BOSS_HR[k];
      const lk = this.one("SELECT * FROM boss_log WHERE srv = ? AND boss = ? AND ev = 'kill' ORDER BY t DESC LIMIT 1", srv, k), ls = this.one("SELECT t FROM boss_log WHERE srv = ? AND boss = ? AND ev = 'spawn' ORDER BY t DESC LIMIT 1", srv, k);
      const K = this.all("SELECT gid, COUNT(*) n FROM boss_log WHERE srv = ? AND boss = ? AND ev = 'kill' AND t >= ? GROUP BY gid", srv, k, d0), n7 = K.reduce((a, r) => a + r.n, 0), top = K.filter(r => r.gid).sort((a, b) => b.n - a.n)[0];
      // the latest hour it was due (the minute within the half hour is the server's secret: "by" = the hour + 30 min)
      const day = Math.floor((t + KST) / DAY); let due = 0; for (const d of [day - 1, day]) for (const h of H) { const at = d * DAY - KST + h * HOUR; if (at <= t && at > due) due = at; }
      const up = due && (!lk || lk.t < due), late = up && t > due + 30 * 60e3 + HOUR;
      out.push({ id: k, name: T.name, lv: T.lv, hours: H, due, state: !due ? 'none' : up ? (late ? 'late' : 'up') : 'down', last_spawn: ls ? ls.t : 0,
        last_kill: lk ? { t: lk.t, by: nameOf(lk.cid), guild: gname(lk.gid), drops: lk.drops ? JSON.parse(lk.drops).map(x => (IT[x[0]] ? IT[x[0]].n : x[0]) + (x[1] > 1 ? ' ×' + x[1] : '')) : [] } : null,
        kills7: n7, top_guild: top && n7 >= 5 ? { name: gname(top.gid), share: +(top.n / n7).toFixed(2) } : null }); }
    out.sort((a, b) => a.lv - b.lv); return { srv, now: t, rows: out };
  }
  bossLight(rows) { let s = 0; for (const r of rows) if (r.state === 'late' || (r.top_guild && r.top_guild.share > 0.8)) s = 1; return s; }

  // ---- economy: 루엔 in and out by day, the total, what things sell for
  economy(days) {
    const t = this.now(), d1 = dayOf(t), d0 = d1 - days + 1; this.stats.flush(t);
    const byDay = {}; for (let d = d0; d <= d1; d++) byDay[d] = { day: d, in: 0, out: 0, kinds: {} };
    for (const r of this.all('SELECT day, kind, SUM(sum) s FROM ruen_day WHERE day >= ? GROUP BY day, kind', d0)) { const o = byDay[r.day]; if (!o || P2P.test(r.kind) && r.kind !== 'mkfee-') continue; const plus = r.kind.endsWith('+'), nm = (plus ? IN_KINDS : OUT_KINDS)[r.kind] || (plus ? '그 밖에 생김' : '그 밖에 사라짐'); o.kinds[nm] = (o.kinds[nm] || 0) + (plus ? r.s : -r.s); if (plus) o.in += r.s; else o.out += r.s; }
    const tot = this.all('SELECT day, SUM(sum) s FROM ruen_total WHERE day >= ? GROUP BY day ORDER BY day', d0 - 1), first = tot.find(r => r.day >= d1 - 7), last = tot[tot.length - 1], grow = first && last && first.s > 0 && last.day > first.day ? +(last.s / first.s - 1).toFixed(3) : null;
    // market and stall sales, per piece: this week against the week before
    const px = (a, b) => Object.fromEntries(this.all("SELECT item, SUM(price) p, SUM(n) n, COUNT(*) c FROM trades_log WHERE kind IN ('market', 'stall') AND price > 0 AND t >= ? AND t < ? GROUP BY item", a, b).map(r => [r.item, r]));
    const now7 = px(t - 7 * DAY, t + 1), old7 = px(t - 14 * DAY, t - 7 * DAY);
    const prices = Object.values(now7).sort((a, b) => b.c - a.c).slice(0, 12).map(r => { const o = old7[r.item], avg = r.p / r.n, was = o ? o.p / o.n : 0; return { id: r.item, name: IT[r.item] ? IT[r.item].n : r.item, avg: Math.round(avg), sold: r.n, change: was ? +(avg / was - 1).toFixed(3) : null }; });
    return { now: t, days: Object.values(byDay), total: tot.map(r => ({ day: r.day, sum: r.s })), growth7: grow, prices };
  }
  ecoLight(e) { let s = 0; if (e.growth7 != null) { if (e.growth7 > 0.25) s = 2; else if (e.growth7 > 0.1) s = 1; } if (!s && e.prices.some(p => p.change != null && p.change <= -0.3)) s = 1; return s; }

  // ---- people: how many are in, who they are
  people() {
    const t = this.now(), H = this.live ? this.live.health() : { live: 0 }, cap = this.live && this.live.limit ? this.live.limit() : this.cfg.MAX_PLAYERS || 0;
    const on = this.all("SELECT t, SUM(n) n FROM online_5m WHERE t >= ? AND srv != '*' GROUP BY t ORDER BY t", t - DAY), peak = on.reduce((a, r) => Math.max(a, r.n), H.live || 0);
    const lv = [0, 0, 0, 0, 0]; for (const r of this.all('SELECT lv, COUNT(*) n FROM chars GROUP BY lv')) lv[band(r.lv)] += r.n;
    const cls = {}; for (const r of this.all('SELECT ch, COUNT(*) n FROM chars GROUP BY ch')) { const c = r.ch.split('_')[0]; cls[c] = (cls[c] || 0) + r.n; }
    const acc = this.one('SELECT COUNT(*) n, SUM(CASE WHEN COALESCE(last_login, created) < ? THEN 1 ELSE 0 END) idle FROM accounts', t - 7 * DAY);
    const fresh = this.all('SELECT CAST((created + ?) / ? AS INTEGER) day, COUNT(*) n FROM accounts WHERE created >= ? GROUP BY day ORDER BY day', KST, DAY, t - 7 * DAY);
    const W = this.live && this.live.pace ? this.live.pace() : null, over = W ? W.overruns - this.lastOver : 0; if (W) this.lastOver = W.overruns;
    return { now: t, online: H.live || 0, realms: H.liveRealms || {}, cap, peak, series: on, levels: lv, classes: cls, accounts: acc.n, idle7: acc.n ? +((acc.idle || 0) / acc.n).toFixed(3) : 0, fresh, new_today: (fresh.find(r => r.day === dayOf(t)) || { n: 0 }).n,
      devices: this.live && this.live.devices ? this.live.devices() : [], died: this.live && this.live.died ? this.live.died() : null, tick: W ? { ms: W.tickMs, max: W.tickMax, overruns: over } : null };
  }

  // ---- alerts
  // hist: the earlier memos and what happened to the alert (newest first) — a memo can be rewritten, the old words stay here
  alerts() { const rows = this.all("SELECT * FROM alerts ORDER BY (state = 'done'), n DESC LIMIT 200"), H = {};
    if (rows.length) for (const h of this.all(`SELECT alert, t, admin, state, memo FROM alert_memo WHERE alert IN (${rows.map(r => r.n | 0).join(',')}) ORDER BY n DESC`)) (H[h.alert] || (H[h.alert] = [])).push(h);
    for (const r of rows) r.hist = (H[r.n] || []).slice(0, 20); return { now: this.now(), rows }; }
  alertState(a, b) { const n = b.n | 0, st = String(b.state || ''), cur = this.one('SELECT * FROM alerts WHERE n = ?', n); if (!cur || !['new', 'watch', 'done'].includes(st)) return { code: 400, err: 'bad_input' };
    const memo = typeof b.memo === 'string' ? b.memo.replace(/[<>]/g, '').slice(0, 300) : cur.memo, t = this.now(); if (st === cur.state && memo === cur.memo) return { ok: 1 };
    this.d.prepare('UPDATE alerts SET state = ?, memo = ?, done_at = ?, done_sev = ? WHERE n = ?').run(st, memo, st === 'done' ? t : 0, st === 'done' ? cur.sev : 0, n);
    this.d.prepare('INSERT INTO alert_memo (alert, t, admin, state, memo) VALUES (?, ?, ?, ?, ?)').run(n, t, a.id, st, memo);   /* every version of the memo is kept */
    this.admin.audit(a.id, st === cur.state ? 'alert.memo' : 'alert.state', '#' + n, { state: cur.state, memo: cur.memo }, { state: st, memo }, memo); return { ok: 1 }; }
  // the same trouble seen again: one row, kept up to date. A row someone closed opens again when the trouble is back an hour or more after
  // it was closed, or at once when it got worse than it was then; one that is only being watched goes back to 'new' when it gets worse.
  raise(t, kind, target, detail, sev) { sev = sev || 1; const cur = this.one("SELECT * FROM alerts WHERE kind = ? AND target = ? AND (state != 'done' OR seen > ?) ORDER BY n DESC LIMIT 1", kind, target, t - 30 * DAY);
    if (cur) { const worse = sev > (cur.state === 'done' ? cur.done_sev || cur.sev : cur.sev), back = cur.state === 'done' && (worse || t - (cur.done_at || cur.seen) >= REOPEN_MS), up = cur.state === 'watch' && worse;
      this.d.prepare('UPDATE alerts SET seen = ?, detail = ?, sev = ?, state = ?, done_at = ? WHERE n = ?').run(t, detail, back ? sev : Math.max(cur.sev, sev), back || up ? 'new' : cur.state, back ? 0 : cur.done_at || 0, cur.n);
      if (back || up) { const why = worse ? '더 심해져서 다시 열림' : '다시 나타나서 다시 열림'; this.d.prepare('INSERT INTO alert_memo (alert, t, admin, state, memo) VALUES (?, ?, ?, ?, ?)').run(cur.n, t, 'system', 'new', why); this.admin.audit('system', 'alert.reopen', '#' + cur.n, { state: cur.state, sev: cur.sev }, { state: 'new', sev }, why); }
      return; }
    this.d.prepare('INSERT INTO alerts (t, kind, target, detail, sev, seen) VALUES (?, ?, ?, ?, ?, ?)').run(t, kind, target, detail, sev || 1, t); }
  // what is worth a look (every ten minutes). Nothing is done to anyone here.
  scan(t) {
    this.stats.flush(t); const nm = cid => { const r = this.db.char(cid); return r ? `${r.nm} (Lv${r.lv})` : cid };
    // 1) hunting with hardly a break for 12 hours: sessions chained across gaps under 10 minutes
    const by = new Map(); for (const s of this.all('SELECT cid, start, end FROM sessions WHERE sid IN (SELECT sid FROM sessions WHERE start >= ? UNION SELECT sid FROM sessions WHERE end = 0 UNION SELECT sid FROM sessions WHERE end >= ?) ORDER BY start, sid', t - 14 * HOUR, t - 14 * HOUR)) (by.get(s.cid) || by.set(s.cid, []).get(s.cid)).push(s);
    for (const [cid, L] of by) { let a = L[0].start, e = L[0].end || t; for (const s of L.slice(1)) { if (s.start - e < 600e3) e = Math.max(e, s.end || t); else { a = s.start; e = s.end || t; } } if (e >= t - 600e3 && e - a >= 12 * HOUR) this.raise(t, 'macro', cid, `${nm(cid)} · ${Math.floor((e - a) / HOUR)}시간째 거의 쉬지 않고 접속 중`, 1); }
    // 2) many characters in from one address at the same time
    for (const r of this.all('SELECT ip_hash, COUNT(*) n FROM sessions WHERE end = 0 GROUP BY ip_hash HAVING n > 5')) this.raise(t, 'same_ip', r.ip_hash, `같은 주소에서 캐릭터 ${r.n}개가 동시에 접속 중`, r.n >= 10 ? 2 : 1);
    // 3) a species hunted far more than usual: today against the average of the seven days before
    const d1 = dayOf(t); for (const r of this.all('SELECT srv, mob, n FROM kills_day WHERE day = ? AND n >= 500', d1)) { const p = this.one('SELECT SUM(n) s, COUNT(*) c FROM kills_day WHERE srv = ? AND mob = ? AND day >= ? AND day < ?', r.srv, r.mob, d1 - 7, d1); if (!p || !p.c) continue; const avg = p.s / 7;
      if (r.n > avg * 3) this.raise(t, 'mob_rush', r.srv + ':' + r.mob + ':' + d1, `${(MT[r.mob] || {}).name || r.mob} · 오늘 ${r.n}마리 (지난 7일 하루 평균 ${Math.round(avg)}마리의 ${(r.n / Math.max(1, avg)).toFixed(1)}배)`, 1); }
    // 4) a large amount of 루엔 handed over in a 1:1 trade, or any 루엔 to a character under seven days old
    for (const r of this.all("SELECT * FROM trades_log WHERE kind = 'trade' AND item = 'gold' AND t >= ?", t - 900e3)) { const to = this.db.char(r.b); if (!to) continue; const big = r.price > HOURLY[band(to.lv)] * 200, young = t - to.created < 7 * DAY;
      if (big || young) this.raise(t, 'big_trade', r.a + '>' + r.b + ':' + r.t, `${nm(r.a)} → ${nm(r.b)} · ${r.price.toLocaleString('en-US')} 루엔${big ? ' (그 레벨대 한 시간 벌이의 200배를 넘음)' : ''}${young ? ' (받는 캐릭터가 만든 지 7일이 안 됨)' : ''}`, big ? 2 : 1); }
  }

  // ---- settings: what is switched on (read only; no keys, no tokens)
  settings() { const c = this.cfg, E = this.env, C = this.mapcopy, when = t => new Date(t + 9 * 3600e3).toISOString().slice(0, 16).replace('T', ' ');
    return { rows: [ ...(C ? [{ k: 'MAPCOPY', name: '새 지도 전의 저장 자료 복사', v: C.ok ? C.file ? `복사함 (${when(C.t)}, 캐릭터 ${C.chars}명)` : '복사할 것이 없었음' : '못 함', bad: C.ok ? 0 : 1, why: C.ok ? C.file ? `새 지도로 처음 켜질 때 서버가 스스로 한 벌 떠서 다시 열어 확인했습니다. 파일: backup/${C.file}` : '새 지도로 처음 켜질 때 저장된 계정과 캐릭터가 없었습니다.' : `새 지도로 처음 켜질 때 저장 자료를 복사하지 못했습니다. (${C.err})` }] : []),
      { k: 'CASH_TEST', name: '시험 결제 (캐시 무료 충전)', v: c.CASH_TEST !== '0' ? '켜짐' : this.trial && this.trial.free() ? '켜짐 (시험 기간)' : '꺼짐', bad: c.CASH_TEST !== '0' ? 1 : 0, why: this.trial && this.trial.free() && c.CASH_TEST === '0' ? '시험 기간에만 캐시를 돈 없이 채울 수 있습니다. 「시험 운영」에서 끄거나 시험용 표시를 끄면 함께 꺼집니다.' : '정식으로 열기 전에 꼭 꺼야 합니다. 켜져 있으면 누구나 캐시를 공짜로 채울 수 있어요.' },
      { k: 'PAYMENT', name: '실제 결제 연결', v: '아직 없음', bad: 0, why: '결제 회사와 연결되면 여기에 표시됩니다.' },
      { k: 'WILD', name: '몬스터를 서버가 움직임', v: c.WILD === '0' ? '꺼짐' : '켜짐', bad: c.WILD === '0' ? 1 : 0, why: '꺼져 있으면 사냥 판정을 각자 화면에 맡기게 되어 속임수에 약해집니다.' },
      ...(this.trial ? [{ k: 'CAP', name: '동시 접속 상한', v: this.trial.c.cap ? this.trial.c.cap + '명' : '정하지 않음', bad: 0, why: '이 수가 차면 새로 들어오지 못합니다. 시험 운영 화면에서 바꿉니다. 비워 두면 아래의 서버 한도만 걸립니다.' }] : []), { k: 'MAX_PLAYERS', name: '동시 접속 한도', v: c.MAX_PLAYERS ? c.MAX_PLAYERS + '명' : '없음', bad: 0, why: '서버 설정값입니다. 이 수가 차면 새로 들어오지 못합니다. 위의 상한이 더 작으면 그 수를 따릅니다. 끊긴 지 3분 안에 돌아오는 사람과 운영자 계정은 들어옵니다.' },
      { k: 'DROP_AUTO', name: '드랍 자동 조정 시각', v: '매주 월요일 00:00 (한국 시간)', bad: 0, why: '지난주에 잡힌 수를 보고 귀한 물건의 확률을 다시 맞춥니다.' },
      { k: 'ADMIN_OTP', name: '운영실 휴대폰 인증', v: this.admin.otp ? '켜짐' : '꺼짐', bad: this.admin.otp ? 0 : 1, why: this.admin.otp ? '들어올 때 비밀번호와 휴대폰 인증 숫자를 둘 다 확인합니다.' : '지금은 아이디와 비밀번호만으로 들어옵니다. 비밀번호가 새면 막을 것이 없으니 길고 다른 데서 안 쓰는 것으로 정하고, 정식으로 열기 전에 다시 켜는 것을 권합니다.' },
      { k: 'ADMIN_IPS', name: '운영실 접속 주소 제한', v: E.ADMIN_IPS ? '켜짐' : '꺼짐', bad: 0, why: '켜면 정해 둔 주소에서만 운영실이 열립니다.' },
      { k: 'ORIGINS', name: '게임 접속 허용 주소', v: c.ORIGINS ? '정해 둠' : '모두 허용', bad: 0, why: '정해 두면 다른 사이트가 이 서버를 빌려 쓰지 못합니다.' } ] }; }

  // ---- the first screen: seven lights (0 green · 1 yellow · 2 red) and four big numbers
  summary() {
    const t = this.now(), D = this.drops('draen'), B = this.bosses('draen'), Ec = this.economy(7), P = this.people(), A = this.all("SELECT sev, COUNT(*) n FROM alerts WHERE state != 'done' GROUP BY sev"), open = A.reduce((a, r) => a + r.n, 0), cash = this.cfg.CASH_TEST !== '0', free = !!(this.trial && this.trial.free());
    const today = Ec.days[Ec.days.length - 1] || { in: 0, out: 0 }, L = (k, name, s, say) => ({ k, name, s, say });
    const dl = this.light(D.rows, D.early), few = D.rows.filter(r => r.goal && r.few).length, off = D.rows.filter(r => r.goal && !r.few && !D.early && (r.forecast / r.goal > 1.3 || r.forecast / r.goal < 0.5 && !r.cap)).map(r => r.name);
    const bl = this.bossLight(B.rows), el = this.ecoLight(Ec), pl = P.cap && P.peak >= P.cap * 0.9 ? 1 : 0, sl = P.tick && (P.tick.overruns > 0 || P.tick.max > 50) ? 1 : 0, al = A.some(r => r.sev >= 2) ? 2 : open ? 1 : 0;
    return { now: t, lights: [
      L('pay', '결제', cash ? 2 : free ? 1 : 0, cash ? '시험 결제가 켜져 있습니다. 정식으로 열기 전에 꺼야 해요.' : free ? '시험 기간이라 캐시를 무료로 채울 수 있습니다. 정식으로 열면 꺼집니다.' : '시험 결제가 꺼져 있습니다.'),
      L('drops', '드랍 공급', dl, D.early ? '이번 주가 시작된 지 하루가 안 되어 아직 판단하지 않습니다.' : dl ? `목표에서 벗어난 것: ${off.join(', ')}` : few ? '잡은 수가 적어 아직 판단하기 이릅니다.' : '귀한 물건이 목표만큼 나오고 있습니다.'),
      L('alerts', '이상 징후', al, open ? `살펴볼 일이 ${open}건 있습니다.` : '살펴볼 일이 없습니다.'),
      L('boss', '보스', bl, bl ? '오래 안 잡힌 보스가 있거나 한 혈맹이 거의 다 잡고 있습니다.' : '보스가 제때 잡히고 있습니다.'),
      L('economy', '경제', el, el ? '루엔이 빠르게 늘거나 시세가 크게 떨어졌습니다.' : Ec.growth7 == null ? '아직 비교할 기록이 모이지 않았습니다.' : '루엔과 시세가 안정적입니다.'),
      L('people', '접속자', pl, pl ? '접속자가 한도에 가까워졌습니다.' : '자리에 여유가 있습니다.'),
      L('server', '서버', sl, sl ? '서버가 버거워하고 있습니다 (처리 시간이 길어짐).' : '서버가 여유 있게 돌고 있습니다.') ],
      big: [{ name: '지금 접속자', v: P.online, unit: '명' }, { name: '오늘 새 가입', v: P.new_today, unit: '명' }, { name: '오늘 늘어난 루엔', v: today.in - today.out, unit: '루엔' }, { name: '살펴볼 일', v: open, unit: '건' }] };
  }
}
module.exports = { Control, LINES, weekStart };
