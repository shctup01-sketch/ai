'use strict';
// 주간 몫: 일반 몬스터가 주는 명품(L) · 스킬북(B) · 강화 주문서(Z 방어구, D 무기)는 서버 전체에 한 주에 정해진 양만 나오게 한다.
// 이번 주 마리당 확률 = 주간 목표 ÷ 지난주 서버 전체 처치 수. 지난주 기록이 없으면(첫 주) 드랍표에 적힌 값을 쓴다.
//   L, B : 그 종(같은 이름)의 지난주 처치 수. 목표는 명품 1개, 스킬북 2권
//   Z, D : 몬스터마다 표에 적힌 확률이 그대로 나온다. 지난주 처치 수로 셈한 장수(처치 수 × 적힌 확률의 합)가 한 주 몫을 넘으면 모두 같은 비율로 줄고, 적힌 확률보다 올라가지는 않는다.
//          캐릭터보다 레벨이 10 이상 낮은 몬스터를 잡은 것은 세지 않는다 (그런 처치는 주문서도 주지 않는다). 운영실에서 직접 정한 줄은 셈에 들지 않는다
//   K : 들에서 구하는 스킬북(index.html BKFLD). 적힌 확률 그대로 나오되, 책마다 한 주 몫이 있다: 지난 7일에 한 시간 넘게 사냥한 사람 열 명에 한 권(일반 · 고급), 스무 명에 한 권(희귀부터), 아무리 적어도 한 권.
//       그 종의 지난주 처치 수로 셈한 권수가 몫을 넘으면 그만큼 줄고, 적힌 확률보다 올라가지는 않는다. 이번 주에 몫만큼 나오면 다음 주까지 더 나오지 않는다 (몫이 1.5권이면 둘째 권은 절반의 확률)
// 한 주는 월요일 00:00(Asia/Seoul)에 바뀐다. 이번 주에 이미 목표만큼 나온 물건은 남은 기간 확률이 절반 (K는 0).
const { MT, GD, OWN } = require('./econ'), DROP = GD.DROP;
const WEEK = 7 * 86400e3, KST = 9 * 3600e3, MON = 4 * 86400e3;   // 1970-01-05 was a Monday
const Q = { L: 1, B: 2 };
// Z, D: 온 땅을 합친 한 주 몫은 사람 수를 따른다. 지난 7일에 한 시간 넘게 사냥한 사람 하나에 PER장, 아무리 적어도 LOW장 (PER이 0이면 아예 나오지 않는다)
//       사람은 계정으로 센다. 사냥한 시간은 몬스터를 잡은 5분 칸의 수로 센다 (열두 칸이 한 시간)
const PER = { Z: 3.25, D: 1.5 }, LOW = { Z: 130, D: 60 }, DAY = 86400e3, SLOT = 300e3, HOURS = 12;
const shareOf = (kind, n) => PER[kind] > 0 ? Math.max(LOW[kind], Math.round(n * PER[kind])) : 0;
// CAP (안전장치, 기획 문서에는 없는 값): 지난주에 어떤 종이 거의 안 잡혔으면 '목표 ÷ 처치 수'가 터무니없이 커진다
// (예: 지난주 3마리 → 명품 확률 33%). 그래서 표에 적힌 첫 주 값의 10배까지만 올린다. 운영실 배율을 곱한 뒤에도 이 상한을 넘지 못한다.
const CAP = 10;
// a kind of monster goes by its inner number, not by its name: gid, the first of those that shipped under one name (they share the week)
// tid: the monster itself. The enchant scrolls go by it
const NAMES = {}, NAMEZ = {}; for (const k in MT) { const T = MT[k], g = T.name ? NAMES[T.name] || (NAMES[T.name] = k) : k; Object.defineProperty(T, 'gid', { value: g }); Object.defineProperty(T, 'tid', { value: k }); if (T.name && !NAMEZ[T.name] && DROP[k] && DROP[k][2].some(r => r[5] === 'Z' || r[5] === 'D')) NAMEZ[T.name] = k; }
const SCR = { Z: new Map(), D: new Map() };   // the monsters that give 방어구 · 무기 강화 주문서, and how often
for (const k in DROP) if (MT[k]) for (const r of DROP[k][2]) if (SCR[r[5]]) SCR[r[5]].set(k, r[1]);
/* the books of the field: how many a week for each who hunts */
const BOOKK = new Map(); { const gr = {}; for (const c in GD.SKD || {}) for (const s of GD.SKD[c]) if (s.bk) gr[s.bk] = s.gr; for (const k in DROP) for (const r of DROP[k][2]) if (r[5] === 'K') BOOKK.set(r[0], gr[r[0]] <= 1 ? 0.1 : 0.05); }
const bookShare = (id, n) => Math.max(1, n * (BOOKK.get(id) || 0));
const SID = { Z: 'scrA', D: 'scrW' };

class Weekly {
  constructor({ db, now } = {}) {
    this.now = now || Date.now; this.m = new Map(); this.dirty = new Set(); this.last = 0; this.q = null; this.ht = new Map(); this.hd = new Set(); this.hn = {};
    if (db && db.d) {
      db.d.exec('CREATE TABLE IF NOT EXISTS weekly (wk INTEGER NOT NULL, srv TEXT NOT NULL, k TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (wk, srv, k))');
      this.q = { all: db.d.prepare('SELECT wk, srv, k, n FROM weekly WHERE wk >= ?'), put: db.d.prepare('INSERT INTO weekly (wk, srv, k, n) VALUES (?, ?, ?, ?) ON CONFLICT (wk, srv, k) DO UPDATE SET n = excluded.n'), gc: db.d.prepare('DELETE FROM weekly WHERE wk < ?'), del: db.d.prepare('DELETE FROM weekly WHERE wk = ? AND srv = ? AND k = ?') };
      db.d.exec('CREATE TABLE IF NOT EXISTS hunt_day (day INTEGER NOT NULL, srv TEXT NOT NULL, acc TEXT NOT NULL, n INTEGER NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (day, srv, acc))');
      this.q.hput = db.d.prepare('INSERT INTO hunt_day (day, srv, acc, n, at) VALUES (?, ?, ?, ?, ?) ON CONFLICT (day, srv, acc) DO UPDATE SET n = excluded.n, at = excluded.at'); this.q.hgc = db.d.prepare('DELETE FROM hunt_day WHERE day < ?');
      for (const r of db.d.prepare('SELECT day, srv, acc, n, at FROM hunt_day WHERE day > ?').all(this.day(this.now()) - 7)) this.ht.set(r.day + '|' + r.srv + '|' + r.acc, { n: r.n, at: r.at });
      const w = this.week(this.now()), own = (o, q) => Object.prototype.hasOwnProperty.call(o, q) ? o[q] : null, old = [];
      for (const r of this.q.all.all(w - 1)) { const p = r.k.slice(0, 2), q = r.k.slice(2), g = p === 'k:' ? own(NAMES, q) : p === 'z:' ? own(NAMEZ, q) || own(NAMES, q) : null, key0 = /^g:[ZD]\d$/.test(r.k) ? r.k.slice(0, 3) : '', key = r.wk + '|' + r.srv + '|' + (g ? p + g : key0 || r.k); this.m.set(key, (this.m.get(key) || 0) + r.n); if (g || key0) old.push([r, g ? p + g : key0, key]); }   /* counts kept under the names, and the scrolls by bands of levels, from before */
      if (old.length) { db.d.exec('BEGIN'); try { for (const [r, k, key] of old) { this.q.put.run(r.wk, r.srv, k, this.m.get(key)); this.q.del.run(r.wk, r.srv, r.k); } db.d.exec('COMMIT'); } catch (e) { db.d.exec('ROLLBACK'); throw e; } }
    }
  }
  week(t) { return Math.floor((t + KST - MON) / WEEK); }
  get(w, srv, k) { return this.m.get(w + '|' + srv + '|' + k) || 0; }
  add(w, srv, k, n) { const key = w + '|' + srv + '|' + k; this.m.set(key, (this.m.get(key) || 0) + n); this.dirty.add(key); }
  // a kill of T by a character of level lv
  count(srv, T, lv, t) { const w = this.week(t); this.add(w, srv, 'k:' + T.gid, 1); if (lv - T.lv < 10) this.add(w, srv, 'z:' + T.tid, 1); if (t - this.last > 5000) this.flush(t); }
  day(t) { return Math.floor((t + KST) / DAY); }
  // someone of this account has just brought down T: the five minutes it falls in are hunted ones
  hunt(srv, acc, T, lv, t) { if (!acc || T.ani || lv - T.lv >= 10) return; const k = this.day(t) + '|' + srv + '|' + acc, at = Math.floor(t / SLOT); let o = this.ht.get(k); if (!o) this.ht.set(k, o = { n: 0, at: 0 }); if (o.at === at) return; o.n++; o.at = at; this.hd.add(k); if (t - this.last > 5000) this.flush(t); }
  // the account is gone: what was hunted under it is no longer counted nor written down (trial.js leave)
  forget(acc) { for (const k of [...this.ht.keys()]) if (k.slice(k.indexOf('|', k.indexOf('|') + 1) + 1) === acc) { this.ht.delete(k); this.hd.delete(k); } this.hn = {}; }
  // how many people hunted for more than an hour in the seven days up to today (counted anew once a minute)
  heads(srv, t) { const c = this.hn[srv]; if (c && t >= c.t && t - c.t < 60e3) return c.n; const d0 = this.day(t) - 7, by = new Map(); for (const [k, o] of this.ht) { const [d, s, a] = k.split('|'); if (s === srv && +d > d0) by.set(a, (by.get(a) || 0) + o.n); } let n = 0; for (const v of by.values()) if (v > HOURS) n++; this.hn[srv] = { t, n }; return n; }
  // the scrolls of a kind for one week (K: all the books of the field together)
  share(srv, kind, t) { const n = this.heads(srv, t); if (kind !== 'K') return shareOf(kind, n); let s = 0; for (const id of BOOKK.keys()) s += bookShare(id, n); return Math.round(s * 10) / 10; }
  // this week's chance of the weekly-share line r of monster T
  // mul: 운영실 배율(항목 배율 × 전체 이벤트). 주간 목표도 같은 배율로 늘거나 줄고(목표 × 배율), 명품과 책의 결과는 상한(첫 주 값 × CAP)을 넘지 못한다
  p(srv, r, T, t, mul) { const w = this.week(t), kind = r[5]; mul = mul > 0 ? mul : 1; const goal = SCR[kind] ? this.share(srv, kind, t) : kind === 'K' ? bookShare(r[0], this.heads(srv, t)) : Q[kind], q = goal * mul; if (!(goal >= 0)) return -1; if (SCR[kind] && !goal) return 0; let p;
    if (SCR[kind]) { const all = this.due(srv, kind, w); p = r[1] * mul * (all > goal ? goal / all : 1); }
    else if (kind === 'K') { const all = this.get(w - 1, srv, 'k:' + T.gid) * r[1]; p = r[1] * mul * (all > goal ? goal / all : 1); }
    else { const n = this.get(w - 1, srv, 'k:' + T.gid); p = Math.min(n > 0 ? q / n : r[1] * mul, r[1] * CAP); }
    const got = this.get(w, srv, this.gk(r, T)); if (kind === 'K') p *= Math.max(0, Math.min(1, q - got)); else if (got >= q) p /= 2;
    return p; }
  // how many scrolls of a kind the kills of last week come to, by the chances as they are written
  due(srv, kind, w) { let n = 0; for (const [k, c] of SCR[kind]) { const O = OWN.get(k); if (!(O && O.M.has(SID[kind]))) n += this.get(w - 1, srv, 'z:' + k) * c; } return n; }
  gk(r) { return SCR[r[5]] ? 'g:' + r[5] : 'g:' + r[0]; }
  got(srv, r, T, t) { this.add(this.week(t), srv, this.gk(r, T), 1); this.flush(t); }
  flush(t) { this.last = t === undefined ? this.now() : t; if (!this.q || !this.dirty.size && !this.hd.size) { this.dirty.clear(); this.hd.clear(); return; }
    for (const key of this.dirty) { const [w, srv, k] = key.split('|'); this.q.put.run(+w, srv, k, this.m.get(key)); } this.dirty.clear();
    for (const k of this.hd) { const [d, srv, a] = k.split('|'), o = this.ht.get(k); this.q.hput.run(+d, srv, a, o.n, o.at); } this.hd.clear();
    const d0 = this.day(this.last) - 7; if (this.hg !== d0) { this.hg = d0; this.q.hgc.run(d0); for (const k of this.ht.keys()) if (+k.split('|')[0] < d0) this.ht.delete(k); }
    const w = this.week(this.last); this.q.gc.run(w - 4); for (const key of this.m.keys()) if (+key.split('|')[0] < w - 1) this.m.delete(key); }
}
module.exports = { Weekly, Q, PER, LOW, shareOf, BOOKK };
