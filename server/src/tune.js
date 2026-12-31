'use strict';
// 드랍 배율 조정 ("보고 바꾸기"): 실제 확률 = 기본 확률(주간 자동 조정 값) × 운영자 배율.
//   항목(key) 일곱 가지: day_mob · zel_mob (일반 몬스터의 무기 · 방어구 강화 주문서), lux_boss · lux_mob (명품), book_boss · book_mob (스킬북), mr (MR 방어구).
//   보스의 확정 젤 · 데이는 조정하지 않는다. 배율은 다섯 단계뿐: 0.5 · 0.75 · 1 · 1.5 · 2.
//   기간: week (다음 월요일 00:00 Asia/Seoul 자동 조정 때 끝남) / keep (끌 때까지). 한 항목에 조정은 하나.
//   적용: 예약(scheduled) → 다음 정각에 적용(active). 되돌리기는 바로(reverted). 모두 audit에 한 줄씩.
//   전체 드랍 이벤트: 1.5배 / 2배, 최대 72시간, 귀한 물건(위 항목들) 제외가 기본. 항목 배율과 곱해진다.
// 자동 조정(weekly.js)은 처치 수만 보므로 여기 배율이 다음 주 계산을 흔들지 않는다. 상태는 DB에 있어 재시작해도 이어진다.
const { cat } = require('./stats');
const HOUR = 3600e3, WEEK = 7 * 86400e3, KST = 9 * 3600e3, MON = 4 * 86400e3;
const KEYS = ['day_mob', 'zel_mob', 'lux_boss', 'lux_mob', 'book_boss', 'book_mob', 'mr'], LEVELS = [0.5, 0.75, 1, 1.5, 2], LNAME = { 0.5: '아주 귀하게', 0.75: '귀하게', 1: '그대로', 1.5: '잘 나오게', 2: '아주 잘 나오게' };
const EV_MULT = [1.5, 2], EV_MAX_H = 72;
const week = t => Math.floor((t + KST - MON) / WEEK), nextHour = t => (Math.floor(t / HOUR) + 1) * HOUR;
const KIND = { Z: 'zel_mob', D: 'day_mob' };
// which key a drop line belongs to (null: none): the weekly-share lines by their kind, the others by the item
const keyOf = (r, boss) => { const q = r[5]; if (q === 'Z' || q === 'D') return boss ? null : KIND[q]; if (q === 'L') return boss ? 'lux_boss' : 'lux_mob'; if (q === 'B') return boss ? 'book_boss' : 'book_mob'; const c = cat(r[0], boss); return KEYS.includes(c) ? c : null; };

class Tune {
  // audit(admin, action, target, before, after, note)
  constructor({ db, now, audit } = {}) {
    this.now = now || Date.now; this.audit = audit || (() => {}); const d = this.d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS drop_override (n INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, mult REAL NOT NULL, dur TEXT NOT NULL, start_at INTEGER NOT NULL, end_at INTEGER NOT NULL DEFAULT 0, by TEXT NOT NULL, created INTEGER NOT NULL, state TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS drop_override_state ON drop_override(state);
      CREATE TABLE IF NOT EXISTS drop_event (n INTEGER PRIMARY KEY AUTOINCREMENT, mult REAL NOT NULL, start_at INTEGER NOT NULL, end_at INTEGER NOT NULL, exclude_rare INTEGER NOT NULL DEFAULT 1, by TEXT NOT NULL, created INTEGER NOT NULL, state TEXT NOT NULL);`);
    const q = s => d.prepare(s);
    this.q = { live: q("SELECT * FROM drop_override WHERE state IN ('scheduled', 'active') ORDER BY n"), add: q('INSERT INTO drop_override (key, mult, dur, start_at, by, created, state) VALUES (?, ?, ?, ?, ?, ?, ?)'), set: q('UPDATE drop_override SET state = ?, end_at = ? WHERE n = ?'),
      evLive: q("SELECT * FROM drop_event WHERE state IN ('scheduled', 'active') ORDER BY n"), evAdd: q('INSERT INTO drop_event (mult, start_at, end_at, exclude_rare, by, created, state) VALUES (?, ?, ?, ?, ?, ?, ?)'), evSet: q('UPDATE drop_event SET state = ?, end_at = ? WHERE n = ?') };
    this.m = {}; this.ev = null; this.tick();
  }
  load() { this.rows = this.q.live.all(); this.evs = this.q.evLive.all(); this.m = {}; for (const r of this.rows) if (r.state === 'active') this.m[r.key] = r.mult; this.ev = this.evs.find(e => e.state === 'active') || null; }
  // the clock moved: start what was scheduled, end what is over (once a minute, and before every change)
  tick(t) { t = t === undefined ? this.now() : t; this.load(); let ch = 0;
    for (const r of this.rows) {
      if (r.state === 'scheduled' && r.start_at <= t) { for (const o of this.rows) if (o.key === r.key && o.state === 'active') { this.q.set.run('ended', t, o.n); o.state = 'ended'; }
        this.q.set.run('active', 0, r.n); r.state = 'active'; this.audit('system', 'drop.apply', r.key, '', { mult: r.mult, dur: r.dur }, `${LNAME[r.mult]} ×${r.mult} 적용됨 (${r.by} 예약)`); ch = 1; }
      if (r.state === 'active' && r.dur === 'week' && week(t) > week(r.start_at)) { this.q.set.run('ended', t, r.n); r.state = 'ended'; this.audit('system', 'drop.end', r.key, { mult: r.mult }, { mult: 1 }, '이번 주만: 월요일 자동 조정과 함께 끝남'); ch = 1; } }
    for (const e of this.evs) { if (e.state === 'scheduled' && e.start_at <= t) { this.q.evSet.run('active', e.end_at, e.n); e.state = 'active'; this.audit('system', 'event.apply', 'all', '', { mult: e.mult, exclude_rare: e.exclude_rare }, `전체 드랍 ×${e.mult} 시작`); ch = 1; }
      if (e.state === 'active' && e.end_at <= t) { this.q.evSet.run('ended', e.end_at, e.n); this.audit('system', 'event.end', 'all', { mult: e.mult }, { mult: 1 }, '전체 드랍 이벤트 끝남'); ch = 1; } }
    if (ch) this.load(); }
  // ---- used by the drop rolls
  mult(key) { return this.m[key] || 1; }
  // the multiplier of one drop line of a monster (boss: an 우두머리's table)
  mulFor(r, boss) { if (r[0] === '$') return 1; const k = keyOf(r, boss), rare = k || /^(zel|day)_/.test(cat(r[0], boss) || ''), e = this.ev; return (k ? this.mult(k) : 1) * (e && !(e.exclude_rare && rare) ? e.mult : 1); }
  // a line the owner set himself: the event alone, never the multiplier of its kind
  evFor(r, boss) { if (r[0] === '$') return 1; const e = this.ev; return e && !(e.exclude_rare && (keyOf(r, boss) || /^(zel|day)_/.test(cat(r[0], boss) || ''))) ? e.mult : 1; }
  // ---- changes (by: the administrator's id)
  schedule(key, mult, dur, by) { mult = Number(mult); if (!KEYS.includes(key) || !LEVELS.includes(mult) || (dur !== 'week' && dur !== 'keep')) return { err: 'bad_input' };
    const t = this.now(); this.tick(t); const cur = this.mult(key);
    for (const r of this.rows) if (r.key === key && r.state === 'scheduled') this.q.set.run('replaced', t, r.n);
    if (mult === 1) return this.revert(key, by);
    const at = nextHour(t); this.q.add.run(key, mult, dur, at, by, t, 'scheduled'); this.audit(by, 'drop.schedule', key, { mult: cur }, { mult, dur, start_at: at }, `${LNAME[mult]} ×${mult} · ${dur === 'week' ? '이번 주만' : '끌 때까지'} · 다음 정각 적용 예약`); this.load(); return { ok: 1, start_at: at }; }
  revert(key, by) { if (!KEYS.includes(key)) return { err: 'bad_input' }; const t = this.now(); this.tick(t); const cur = this.mult(key); let n = 0;
    for (const r of this.rows) if (r.key === key && (r.state === 'scheduled' || r.state === 'active')) { this.q.set.run('reverted', t, r.n); n++; }
    if (n) this.audit(by, 'drop.revert', key, { mult: cur }, { mult: 1 }, '바로 자동 값으로 되돌림'); this.load(); return { ok: 1, n }; }
  event(mult, hours, excludeRare, by) { mult = Number(mult); hours = hours === undefined || hours === null || hours === '' ? 48 : Math.round(Number(hours));   /* no length given = 48 hours; 0, a word or a negative number is refused, not turned into 48 */
    if (!EV_MULT.includes(mult) || !Number.isFinite(hours) || hours < 1 || hours > EV_MAX_H) return { err: 'bad_input' };
    const t = this.now(); this.tick(t); if (this.evs.some(e => e.state === 'scheduled' || e.state === 'active')) return { err: 'event_exists' };
    const at = nextHour(t), ex = excludeRare === false || excludeRare === 0 ? 0 : 1; this.q.evAdd.run(mult, at, at + hours * HOUR, ex, by, t, 'scheduled');
    this.audit(by, 'event.schedule', 'all', '', { mult, hours, exclude_rare: ex, start_at: at }, `전체 드랍 ×${mult} · ${hours}시간 · 귀한 물건 ${ex ? '제외' : '포함'} · 다음 정각 시작 예약`); this.load(); return { ok: 1, start_at: at, end_at: at + hours * HOUR }; }
  eventOff(by) { const t = this.now(); this.tick(t); let n = 0; for (const e of this.evs) if (e.state === 'scheduled' || e.state === 'active') { this.q.evSet.run('reverted', t, e.n); n++; }
    if (n) this.audit(by, 'event.off', 'all', '', { mult: 1 }, '전체 드랍 이벤트를 바로 끔'); this.load(); return { ok: 1, n }; }
  // what the control room shows
  view() { const o = {}; for (const k of KEYS) o[k] = { mult: this.mult(k), name: LNAME[this.mult(k)], active: null, scheduled: null }; for (const r of this.rows) o[r.key][r.state] = { mult: r.mult, name: LNAME[r.mult], dur: r.dur, start_at: r.start_at, by: r.by };
    return { keys: o, event: this.evs.map(e => ({ mult: e.mult, start_at: e.start_at, end_at: e.end_at, exclude_rare: e.exclude_rare, state: e.state, by: e.by }))[0] || null }; }
}
module.exports = { Tune, KEYS, LEVELS, LNAME, keyOf, week, nextHour };
