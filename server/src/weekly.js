'use strict';
// 주간 몫: 일반 몬스터가 주는 명품(L) · 스킬북(B) · 강화 주문서(Z 방어구, D 무기)는 서버 전체에 한 주에 정해진 양만 나오게 한다.
// 이번 주 마리당 확률 = 주간 목표 ÷ 지난주 서버 전체 처치 수. 지난주 기록이 없으면(첫 주) 드랍표에 적힌 값을 쓴다.
//   L, B : 그 종(같은 이름)의 지난주 처치 수. 목표는 명품 1개, 스킬북 2권
//   Z, D : 같은 레벨 구간(1~10 · 11~20 · 21~30 · 31~40 · 41~50 · 51~60 · 61~70)에서 그 주문서를 주는 몬스터들의 지난주 처치 수 합. 목표 14장.
//          캐릭터보다 레벨이 10 이상 낮은 몬스터를 잡은 것은 세지 않는다 (그런 처치는 주문서도 주지 않는다)
// 한 주는 월요일 00:00(Asia/Seoul)에 바뀐다. 이번 주에 이미 목표만큼 나온 물건은 남은 기간 확률이 절반.
const { MT, GD } = require('./econ'), DROP = GD.DROP;
const WEEK = 7 * 86400e3, KST = 9 * 3600e3, MON = 4 * 86400e3;   // 1970-01-05 was a Monday
const Q = { L: 1, B: 2, Z: 14, D: 14 };
// CAP (안전장치, 기획 문서에는 없는 값): 지난주에 어떤 종이 거의 안 잡혔으면 '목표 ÷ 처치 수'가 터무니없이 커진다
// (예: 지난주 3마리 → 명품 확률 33%). 그래서 표에 적힌 첫 주 값의 10배까지만 올린다. 운영실 배율을 곱한 뒤에도 이 상한을 넘지 못한다.
const CAP = 10;
const band = lv => lv <= 10 ? 0 : lv <= 20 ? 1 : lv <= 30 ? 2 : lv <= 40 ? 3 : lv <= 50 ? 4 : lv <= 60 ? 5 : 6;   // Lv41 이상도 10레벨씩 한 구간 (41~50 · 51~60 · 61~70), 구간마다 목표 14장
// a kind of monster goes by its inner number, not by its name: gid, the first of those that shipped under one name (they share the week)
// tid: the monster itself. The enchant scrolls go by it: each kind counts in the band of its own level
const NAMES = {}, NAMEZ = {}; for (const k in MT) { const T = MT[k], g = T.name ? NAMES[T.name] || (NAMES[T.name] = k) : k; Object.defineProperty(T, 'gid', { value: g }); Object.defineProperty(T, 'tid', { value: k }); if (T.name && !NAMEZ[T.name] && DROP[k] && DROP[k][2].some(r => r[5] === 'Z' || r[5] === 'D')) NAMEZ[T.name] = k; }
const SCR = {};   // 'Z0' → the kinds of monsters that give 방어구 강화 주문서 at Lv1~10, ... (reband: anew, when the owner gave one another level)
function reband() { for (const s in SCR) delete SCR[s]; for (const k in DROP) { const T = MT[k]; if (!T) continue; for (const r of DROP[k][2]) if (r[5] === 'Z' || r[5] === 'D') { const s = SCR[r[5] + band(T.lv)] || (SCR[r[5] + band(T.lv)] = new Set()); s.add(k); } } }
reband();

class Weekly {
  constructor({ db, now } = {}) {
    this.now = now || Date.now; this.m = new Map(); this.dirty = new Set(); this.last = 0; this.q = null;
    if (db && db.d) {
      db.d.exec('CREATE TABLE IF NOT EXISTS weekly (wk INTEGER NOT NULL, srv TEXT NOT NULL, k TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (wk, srv, k))');
      this.q = { all: db.d.prepare('SELECT wk, srv, k, n FROM weekly WHERE wk >= ?'), put: db.d.prepare('INSERT INTO weekly (wk, srv, k, n) VALUES (?, ?, ?, ?) ON CONFLICT (wk, srv, k) DO UPDATE SET n = excluded.n'), gc: db.d.prepare('DELETE FROM weekly WHERE wk < ?'), del: db.d.prepare('DELETE FROM weekly WHERE wk = ? AND srv = ? AND k = ?') };
      const w = this.week(this.now()), own = (o, q) => Object.prototype.hasOwnProperty.call(o, q) ? o[q] : null, old = [];
      for (const r of this.q.all.all(w - 1)) { const p = r.k.slice(0, 2), q = r.k.slice(2), g = p === 'k:' ? own(NAMES, q) : p === 'z:' ? own(NAMEZ, q) || own(NAMES, q) : null, key = r.wk + '|' + r.srv + '|' + (g ? p + g : r.k); this.m.set(key, (this.m.get(key) || 0) + r.n); if (g) old.push([r, p + g, key]); }   /* counts kept under the names, from before */
      if (old.length) { db.d.exec('BEGIN'); try { for (const [r, k, key] of old) { this.q.put.run(r.wk, r.srv, k, this.m.get(key)); this.q.del.run(r.wk, r.srv, r.k); } db.d.exec('COMMIT'); } catch (e) { db.d.exec('ROLLBACK'); throw e; } }
    }
  }
  week(t) { return Math.floor((t + KST - MON) / WEEK); }
  get(w, srv, k) { return this.m.get(w + '|' + srv + '|' + k) || 0; }
  add(w, srv, k, n) { const key = w + '|' + srv + '|' + k; this.m.set(key, (this.m.get(key) || 0) + n); this.dirty.add(key); }
  // a kill of T by a character of level lv
  count(srv, T, lv, t) { const w = this.week(t); this.add(w, srv, 'k:' + T.gid, 1); if (lv - T.lv < 10) this.add(w, srv, 'z:' + T.tid, 1); if (t - this.last > 5000) this.flush(t); }
  // this week's chance of the weekly-share line r of monster T
  // mul: 운영실 배율(항목 배율 × 전체 이벤트). 주간 목표도 같은 배율로 늘거나 줄고(목표 × 배율), 결과는 상한(첫 주 값 × CAP)을 넘지 못한다
  p(srv, r, T, t, mul) { const w = this.week(t), kind = r[5]; mul = mul > 0 ? mul : 1; const q = Q[kind] * mul; if (!q) return -1; let n = 0;
    if (kind === 'Z' || kind === 'D') for (const g of SCR[kind + band(T.lv)] || []) n += this.get(w - 1, srv, 'z:' + g); else n = this.get(w - 1, srv, 'k:' + T.gid);
    let p = Math.min(n > 0 ? q / n : r[1] * mul, r[1] * CAP);
    if (this.get(w, srv, this.gk(r, T)) >= q) p /= 2;
    return p; }
  gk(r, T) { return r[5] === 'Z' || r[5] === 'D' ? 'g:' + r[5] + band(T.lv) : 'g:' + r[0]; }
  got(srv, r, T, t) { this.add(this.week(t), srv, this.gk(r, T), 1); this.flush(t); }
  flush(t) { this.last = t === undefined ? this.now() : t; if (!this.q || !this.dirty.size) { this.dirty.clear(); return; }
    for (const key of this.dirty) { const [w, srv, k] = key.split('|'); this.q.put.run(+w, srv, k, this.m.get(key)); } this.dirty.clear();
    const w = this.week(this.last); this.q.gc.run(w - 4); for (const key of this.m.keys()) if (+key.split('|')[0] < w - 1) this.m.delete(key); }
}
module.exports = { Weekly, Q, band, reband };
