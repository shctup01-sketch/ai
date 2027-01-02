'use strict';
// 스킬 설정 ("보고 바꾸기"): 운영자가 스킬마다 등급 · 기본 제공 · 상점 판매 · 상점 가격을 정한다.
//   기본 제공: 레벨이 되면 저절로 배운다. 책은 나오지도 팔지도 않는다.
//   상점 판매: 책을 상점이 정한 값에 판다.
//   둘 다 아님: 드랍 전용. 드랍표에 자리가 있으면 거기서, 없으면 "자동 자리"(스킬 레벨 ~ +9 레벨의 몬스터와 우두머리)에서 나온다.
//   등급이 책의 드랍 확률을 정한다 (드랍표에 적힌 책 확률 대신). 높은 등급일수록 훨씬 귀하다.
//     mob  : 일반 몬스터 한 마리당 확률 (주간 몫 줄은 첫 주 값)
//     week : 주간 몫 줄(B)의 한 주 목표 권수 (한 종당)
//     boss : 우두머리 한 번당 확률
// 운영실 드랍 배율(book_mob · book_boss)은 이 위에 그대로 곱해진다. 바꾸면 바로 적용되고 audit에 남는다.
// 게임 화면에는 드랍 확률 숫자가 가지 않는다 (등급 · 얻는 곳 · 값만).
const E = require('./econ'), { GD, IT, MT, SVMAX } = E, SKD = GD.SKD || {}, DROP = GD.DROP || {}, BOSSDROP = GD.BOSSDROP || {};
const GRADES = [
  { k: 0, n: '일반', mob: 1 / 20000, week: 4, boss: 1 / 4 },
  { k: 1, n: '고급', mob: 1 / 60000, week: 2, boss: 1 / 7 },
  { k: 2, n: '희귀', mob: 1 / 200000, week: 1, boss: 1 / 15 },
  { k: 3, n: '영웅', mob: 1 / 600000, week: 0.5, boss: 1 / 40 },
  { k: 4, n: '전설', mob: 1 / 2000000, week: 0.2, boss: 1 / 120 }];
const gradeOf = lv => lv <= 20 ? 0 : lv <= 35 ? 1 : lv <= 45 ? 2 : lv <= 60 ? 3 : 4;   /* the first grade of a skill, by its level (the game uses the same rule) */
const BK = GD.BK || { BKSV: { 5: 100, 10: 300, 15: 800, 20: 3000, 25: 6000 } };
/* a drop-only book with no place of its own in the tables drops by its grade: the higher the grade, the harder the ground (monster levels) and the boss */
const GBAND = [[11, 24], [21, 34], [31, 42], [51, 61], [62, 70]], GBOSS = [[1, 10], [11, 20], [21, 30], [31, 65], [66, 70]];
const DEF0 = [['bk_knight_s2', 'w23'], ['bk_archer_a_reaper', 'w30'], ['bk_mage_m_haste', 'w28'], ['bk_archer_n_wild', 'h_golem']];   /* until the control room's list is read (lbook.js N0) */
const HOLD = new Set(GD.HOLD || []);   /* books kept back for now (index.html hold): neither given, sold nor dropped, and not named in the control room */
const WAIT = new Set(['archer:n_quake']);   /* a book that stands in no table and gets no automatic place either: it drops only where the owner puts it by hand */ const WEEK0 = 2, PMAX = 100000000, CLSN = { knight: '기사', archer: '레인저 · 드루이드', mage: '마법사' }, JOBN = { r: '레인저', d: '드루이드' };
/* the books of the field: their own chance instead of that of their grade (weekly.js K), and what the merchant gives for one */
const FIELD = new Map(), FIELDSV = 3000; for (const k in DROP) for (const r of DROP[k][2] || []) if (r && r[5] === 'K') FIELD.set(r[0], r[1]);
const svOf = (src, lv, pr, bk) => src === 'drop' ? (FIELD.has(bk) ? FIELDSV : SVMAX) : src === 'shop' ? Math.min(SVMAX, Math.floor(pr * 0.2)) : lv < 30 ? BK.BKSV[lv] || 1000 : SVMAX;

// every skill, with what the game shipped with (the first values)
const ALL = [], BY = Object.create(null), BYBK = Object.create(null);   /* no inherited names: a key such as __proto__ is simply not a skill */
for (const c of Object.keys(SKD)) for (const s of SKD[c]) { const it = s.bk && IT[s.bk], lock = s.lv <= 1 || s.gift ? 1 : 0;
  const o = { key: c + ':' + s.id, cls: c, id: s.id, n: s.n, lv: s.lv, job: s.job || null, bk: s.bk || null, lock, s, def: { grade: GRADES[s.gr] ? s.gr : gradeOf(s.lv), base: s.src === 'base' || lock ? 1 : 0, shop: s.src === 'shop' ? 1 : 0, price: s.src === 'shop' && it ? it.pr : 0 } };
  ALL.push(o); BY[o.key] = o; if (o.bk) BYBK[o.bk] = o; }
// where each book has a place in the drop tables: monsters (weekly: a weekly-share line) and bosses
const PLACE = Object.create(null);
const put = (bk, t, boss, wk) => { if (BYBK[bk]) (PLACE[bk] = PLACE[bk] || []).push({ t, boss, wk }); };
for (const k in DROP) for (const r of DROP[k][2] || []) if (r && /^bk_/.test(r[0])) put(r[0], k, MT[k] && MT[k].boss ? 1 : 0, r[5] === 'B' || r[5] === 'K' ? 1 : 0);
for (const k in BOSSDROP) for (const r of BOSSDROP[k] || []) if (r && /^bk_/.test(r[0])) put(r[0], k, 1, 0);

class SkillCfg {
  // audit(admin, action, target, before, after, note)
  constructor({ db, now, audit } = {}) {
    this.now = now || Date.now; this.audit = audit || (() => {}); this.m = Object.create(null); this.q = null;
    if (db && db.d) { db.d.exec('CREATE TABLE IF NOT EXISTS skill_cfg (key TEXT PRIMARY KEY, grade INTEGER NOT NULL, base INTEGER NOT NULL, shop INTEGER NOT NULL, price INTEGER NOT NULL, by TEXT NOT NULL, at INTEGER NOT NULL)');
      const q = s => db.d.prepare(s); this.q = { all: q('SELECT * FROM skill_cfg'), put: q('INSERT INTO skill_cfg (key, grade, base, shop, price, by, at) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (key) DO UPDATE SET grade = excluded.grade, base = excluded.base, shop = excluded.shop, price = excluded.price, by = excluded.by, at = excluded.at'), del: q('DELETE FROM skill_cfg WHERE key = ?') };
      for (const r of this.q.all.all()) if (BY[r.key] && !BY[r.key].lock) this.m[r.key] = { grade: r.grade, base: r.base, shop: r.shop, price: r.price, by: r.by, at: r.at }; }
    this.apart(DEF0); this.apply();
  }
  // the books that come another way (lbook.js: [[book, monster], ...]): always 전설, never in a shop, and not by their grade. Gives whether it changed
  apart(L) { const s = JSON.stringify(L); if (s === this.farS) return false; this.farS = s; this.far = new Map(L); return true; }
  setApart(L) { if (!this.apart(L)) return false; this.apply(); return true; }
  // for the shop prices set by the owner (ownshop.js): one skill, what its book is bought back for now, and at first
  of(key) { return BY[key] || null; }
  svAt(key) { const o = BY[key], v = this.v[key]; return svOf(this.srcOf(v), o.lv, v.price, o.bk); }
  svOf0(key) { const o = BY[key]; return svOf(this.srcOf(o.def), o.lv, o.def.price, o.bk); }
  cur(o) { if (o.bk && HOLD.has(o.bk)) return { grade: o.def.grade, base: 0, shop: 0, price: 0 }; if (o.bk && this.far.has(o.bk)) return { grade: 4, base: 0, shop: 0, price: 0 }; const c = this.m[o.key]; return c ? { grade: c.grade, base: c.base, shop: c.shop, price: c.price } : Object.assign({}, o.def); }
  srcOf(v) { return v.base ? 'base' : v.shop ? 'shop' : 'drop'; }
  // the settings into the game's own tables (what the shop sells, what levelling teaches), and the automatic drop places
  apply() { this.v = Object.create(null);
    for (const o of ALL) { const v = this.cur(o), src = this.srcOf(v); this.v[o.key] = v; o.s.src = src; const it = o.bk && IT[o.bk];
      if (it) { it.pr = src === 'shop' ? v.price : 0; it.sv = svOf(src, o.lv, v.price, o.bk); }
    } this.autos(); }
  // the automatic places, by the monsters' levels as they are now
  autos() { this.auto = Object.create(null); for (const t in MT) { const L = this.autoOf(t, MT[t].lv); if (L.length) this.auto[t] = L; } }
  autoOf(t, lv) { return this.autoAt(t, lv).map(o => [o.bk, GRADES[this.v[o.key].grade][MT[t].boss ? 'boss' : 'mob']]); }
  autoAt(t, lv) { const T = MT[t]; return !(T.boss ? BOSSDROP[t] || DROP[t] : DROP[t] || DROP[T.drop]) ? [] : ALL.filter(o => { if (!o.bk || PLACE[o.bk] || HOLD.has(o.bk) || WAIT.has(o.key) || this.far.has(o.bk)) return false; const v = this.v[o.key], b = (T.boss ? GBOSS : GBAND)[v.grade]; return this.srcOf(v) === 'drop' && lv >= b[0] && lv <= b[1]; }); }
  booksAt(t, lv) { return this.autoAt(t, lv).map(o => o.n); }
  // ---- used by the drop rolls
  // the chance of a book line of a drop table (0: this book does not drop any more). A book of the field has its own; given another grade it comes by so much more or less often
  chance(bk, boss) { const o = BYBK[bk]; if (!o) return -1; const v = this.v[o.key]; if (v.base || HOLD.has(bk) || this.far.has(bk)) return 0; const g = GRADES[v.grade]; return boss ? g.boss : FIELD.has(bk) ? FIELD.get(bk) * g.mob / GRADES[o.def.grade].mob : g.mob; }
  // how the weekly goal of a weekly-share book line scales with its grade
  weekMul(bk) { const o = BYBK[bk]; return o && !FIELD.has(bk) ? GRADES[this.v[o.key].grade].week / WEEK0 : 1; }
  // a book from the automatic places of this monster, or null (one roll; mul: the control room's multiplier)
  // T: the monster's own table, when it was born before its level was changed
  roll(type, R, mul, T) { const L = T && MT[type] && T.lv !== MT[type].lv ? this.autoOf(type, T.lv) : this.auto[type]; if (!L) return null; let x = R() / (mul > 0 ? mul : 1); for (const [bk, p] of L) { if (x < p) return bk; x -= p; } return null; }
  // ---- what the game gets (no chances): only what differs from the first values
  pub() { const o = {}; for (const bk of this.far.keys()) { const s = BYBK[bk], d = s && s.def; if (s && (d.grade !== 4 || d.base || d.shop)) o[s.key] = [4, 'drop', 0]; } for (const k in this.m) { if (this.far.has(BY[k].bk) || HOLD.has(BY[k].bk)) continue; const v = this.m[k]; o[k] = [v.grade, v.base ? 'base' : v.shop ? 'shop' : 'drop', v.price]; } return o; }
  // ---- what the control room shows
  // where a book comes from as things are: its lines in the drop tables, or its automatic places, and over both what the owner set by hand
  // (owndrop.js, E.OWN): 0 takes a monster away, a number keeps it or adds it (such a line has no weekly share). Monsters of one name are one entry.
  // A boss with skills of its own (TECH) that stands in no world yet is not named (world: ownall.js)
  places(o, v) { const src = this.srcOf(v); if (src === 'base' || !o.bk) return []; const far = this.far.get(o.bk), P = far ? [] : PLACE[o.bk] || [], L = new Map(), w = this.world ? this.world() : null, by = new Map();
    if (P.length) for (const p of P) L.set(p.t, { boss: p.boss, wk: p.wk, ...(!p.boss && FIELD.has(o.bk) ? { one: Math.round(1 / this.chance(o.bk, 0)) } : {}) }); else if (src === 'drop') for (const t in this.auto) if (this.auto[t].some(a => a[0] === o.bk)) L.set(t, { boss: MT[t].boss ? 1 : 0, wk: 0, auto: 1 });
    if (far) L.set(far, { boss: 0, wk: 0, lb: 1 });
    for (const [t, O] of E.OWN) if (O.M.has(o.bk)) { if (O.M.get(o.bk) > 0) L.set(t, { boss: MT[t].boss ? 1 : 0, wk: 0, own: 1 }); else L.delete(t); }
    for (const [t, p] of L) { if (w && (GD.TECH || {})[t] && !(w.bosses || []).some(b => b[0] === t)) continue; const n = (MT[t] || {}).name || t, k = n + p.boss, was = by.get(k); if (!was) by.set(k, { n, ...p }); else if (p.wk) was.wk = 1; }
    return [...by.values()]; }
  view() { return { grades: GRADES.map(g => ({ k: g.k, n: g.n, mob: Math.round(1 / g.mob), week: g.week, boss: Math.round(1 / g.boss) })), bands: GBAND.map((b, i) => `Lv${b[0]}~${b[1]} 몬스터 · Lv${GBOSS[i][0]}~${GBOSS[i][1]} 우두머리`), classes: CLSN, jobs: JOBN,
    skills: ALL.filter(o => !HOLD.has(o.bk)).map(o => { const v = this.v[o.key], c = this.m[o.key]; return { key: o.key, cls: o.cls, n: o.n, lv: o.s.rl || o.lv, job: o.job, lock: o.lock, far: o.bk && this.far.has(o.bk) ? 1 : 0, wait: WAIT.has(o.key) ? 1 : 0, grade: v.grade, base: v.base, shop: v.shop, price: v.price, def: o.def, changed: c ? { by: c.by, at: c.at } : null, places: this.places(o, v) }; }) }; }
  // ---- changes (by: the administrator's id)
  set(key, b, by, quiet) { const o = typeof key === 'string' ? BY[key] : null; if (!o || !b || typeof b !== 'object') return { err: 'bad_input' }; if (o.lock || HOLD.has(o.bk)) return { err: 'locked' }; if (o.bk && this.far.has(o.bk)) return { err: 'lbook' };
    const grade = Number(b.grade), base = b.base ? 1 : 0, shop = !base && b.shop ? 1 : 0, price = shop ? Math.round(Number(b.price)) : 0;
    if (!Number.isInteger(grade) || !GRADES[grade] || (shop && !(price >= 1 && price <= PMAX))) return { err: 'bad_input' };
    const was = this.cur(o), v = { grade, base, shop, price }, same = k => was[k] === v[k];
    if (same('grade') && same('base') && same('shop') && same('price')) return { ok: 1, same: 1 };
    const t = this.now(), d = o.def; if (d.grade === grade && d.base === base && d.shop === shop && d.price === price) { delete this.m[o.key]; if (this.q) this.q.del.run(o.key); }
    else { this.m[o.key] = Object.assign({ by, at: t }, v); if (this.q) this.q.put.run(o.key, grade, base, shop, price, by, t); }
    this.apply(); this.audit(by, 'skill.set', o.key, was, v, `${o.n} · ${GRADES[grade].n} · ${base ? '기본 제공' : shop ? '상점 판매 ' + price.toLocaleString('en') + ' 루엔' : '드랍 전용'}`); if (this.onSet && !quiet) this.onSet(); return { ok: 1 }; }
  reset(key, by) { const o = typeof key === 'string' ? BY[key] : null; if (!o) return { err: 'bad_input' }; return o.lock ? { err: 'locked' } : this.set(key, o.def, by); }
}
module.exports = { SkillCfg, GRADES, gradeOf, WAIT };
