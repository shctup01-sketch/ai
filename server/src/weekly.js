'use strict';
// 주간 몫: 일반 몬스터가 주는 명품(L) · 스킬북(B) · 강화 주문서(Z 방어구, D 무기)는 서버 전체에 한 주에 정해진 양만 나오게 한다.
// 이번 주 마리당 확률 = 주간 목표 ÷ 지난주 서버 전체 처치 수. 지난주 기록이 없으면(첫 주) 드랍표에 적힌 값을 쓴다.
//   L, B : 그 종(같은 이름)의 지난주 처치 수. 목표는 명품 1개, 스킬북 2권
//   Z, D : 몬스터마다 표에 적힌 확률이 그대로 나온다. 지난주 처치 수로 셈한 장수(처치 수 × 적힌 확률의 합)가 한 주 몫을 넘으면 모두 같은 비율로 줄고, 적힌 확률보다 올라가지는 않는다.
//          캐릭터보다 레벨이 10 이상 낮은 몬스터를 잡은 것은 세지 않는다 (그런 처치는 주문서도 주지 않는다). 운영실에서 직접 정한 줄은 셈에 들지 않는다
// 한 주는 월요일 00:00(Asia/Seoul)에 바뀐다. 이번 주에 이미 목표만큼 나온 물건은 남은 기간 확률이 절반.
const { MT, GD, OWN } = require('./econ'), DROP = GD.DROP;
const WEEK = 7 * 86400e3, KST = 9 * 3600e3, MON = 4 * 86400e3;   // 1970-01-05 was a Monday
const Q = { L: 1, B: 2, Z: 130, D: 60 };   // Z, D: 온 땅을 합쳐 한 주에
// CAP (안전장치, 기획 문서에는 없는 값): 지난주에 어떤 종이 거의 안 잡혔으면 '목표 ÷ 처치 수'가 터무니없이 커진다
// (예: 지난주 3마리 → 명품 확률 33%). 그래서 표에 적힌 첫 주 값의 10배까지만 올린다. 운영실 배율을 곱한 뒤에도 이 상한을 넘지 못한다.
const CAP = 10;
// a kind of monster goes by its inner number, not by its name: gid, the first of those that shipped under one name (they share the week)
// tid: the monster itself. The enchant scrolls go by it
const NAMES = {}, NAMEZ = {}; for (const k in MT) { const T = MT[k], g = T.name ? NAMES[T.name] || (NAMES[T.name] = k) : k; Object.defineProperty(T, 'gid', { value: g }); Object.defineProperty(T, 'tid', { value: k }); if (T.name && !NAMEZ[T.name] && DROP[k] && DROP[k][2].some(r => r[5] === 'Z' || r[5] === 'D')) NAMEZ[T.name] = k; }
const SCR = { Z: new Map(), D: new Map() };   // the monsters that give 방어구 · 무기 강화 주문서, and how often
for (const k in DROP) if (MT[k]) for (const r of DROP[k][2]) if (SCR[r[5]]) SCR[r[5]].set(k, r[1]);
const SID = { Z: 'scrA', D: 'scrW' };

class Weekly {
  constructor({ db, now } = {}) {
    this.now = now || Date.now; this.m = new Map(); this.dirty = new Set(); this.last = 0; this.q = null;
    if (db && db.d) {
      db.d.exec('CREATE TABLE IF NOT EXISTS weekly (wk INTEGER NOT NULL, srv TEXT NOT NULL, k TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (wk, srv, k))');
      this.q = { all: db.d.prepare('SELECT wk, srv, k, n FROM weekly WHERE wk >= ?'), put: db.d.prepare('INSERT INTO weekly (wk, srv, k, n) VALUES (?, ?, ?, ?) ON CONFLICT (wk, srv, k) DO UPDATE SET n = excluded.n'), gc: db.d.prepare('DELETE FROM weekly WHERE wk < ?'), del: db.d.prepare('DELETE FROM weekly WHERE wk = ? AND srv = ? AND k = ?') };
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
  // this week's chance of the weekly-share line r of monster T
  // mul: 운영실 배율(항목 배율 × 전체 이벤트). 주간 목표도 같은 배율로 늘거나 줄고(목표 × 배율), 명품과 책의 결과는 상한(첫 주 값 × CAP)을 넘지 못한다
  p(srv, r, T, t, mul) { const w = this.week(t), kind = r[5]; mul = mul > 0 ? mul : 1; const q = Q[kind] * mul; if (!(Q[kind] >= 0)) return -1; if (SCR[kind] && !Q[kind]) return 0; let p;
    if (SCR[kind]) { const all = this.due(srv, kind, w); p = r[1] * mul * (all > Q[kind] ? Q[kind] / all : 1); }
    else { const n = this.get(w - 1, srv, 'k:' + T.gid); p = Math.min(n > 0 ? q / n : r[1] * mul, r[1] * CAP); }
    if (this.get(w, srv, this.gk(r, T)) >= q) p /= 2;
    return p; }
  // how many scrolls of a kind the kills of last week come to, by the chances as they are written
  due(srv, kind, w) { let n = 0; for (const [k, c] of SCR[kind]) { const O = OWN.get(k); if (!(O && O.M.has(SID[kind]))) n += this.get(w - 1, srv, 'z:' + k) * c; } return n; }
  gk(r) { return SCR[r[5]] ? 'g:' + r[5] : 'g:' + r[0]; }
  got(srv, r, T, t) { this.add(this.week(t), srv, this.gk(r, T), 1); this.flush(t); }
  flush(t) { this.last = t === undefined ? this.now() : t; if (!this.q || !this.dirty.size) { this.dirty.clear(); return; }
    for (const key of this.dirty) { const [w, srv, k] = key.split('|'); this.q.put.run(+w, srv, k, this.m.get(key)); } this.dirty.clear();
    const w = this.week(this.last); this.q.gc.run(w - 4); for (const key of this.m.keys()) if (+key.split('|')[0] < w - 1) this.m.delete(key); }
}
module.exports = { Weekly, Q };
