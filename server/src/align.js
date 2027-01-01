'use strict';
// 운영실에서 직접 정한 값을 한 번 처음 값(설계서 값)으로 맞춘다. 그 전에 있던 줄은 owner_old에 그대로 옮겨 적는다: 무엇이, 얼마였고, 누가 언제 정했나.
//   맞추는 것: 드랍 · 상점 · 제작 · 아이템 · 몬스터 · 사냥터 몬스터, 드랍 배율과 전체 드랍 이벤트, 상점에서 파는 책의 값과 파는지.
//   그대로: 이름 · 속성과 몸집 · 백과사전 · 치명타, 스킬의 등급과 나오는 곳, 시험 운영과 그 밖의 모든 것.
//   옮겨 적기와 지우기와 표시(owner_mark)는 한 묶음이다: 다 되거나 아무것도 안 된다. 표시가 있으면 다시 하지 않는다.
const { same } = require('./owner'), { KEYS: MULTS, LNAME } = require('./tune');
const MARK = 'plan-2027-01-01', KINDS = ['drop', 'shop', 'craft', 'item', 'mob', 'regen'], MNAME = { day_mob: '무기 강화 주문서 (일반 몬스터)', zel_mob: '방어구 강화 주문서 (일반 몬스터)', lux_boss: '명품 (보스)', lux_mob: '명품 (일반 몬스터)', book_boss: '스킬북 (보스)', book_mob: '스킬북 (일반 몬스터)', mr: 'MR 방어구', event: '전체 드랍 이벤트' };
/* the grade a book was shipped with before, where the plan has changed it: a line that only carried it along goes by the plan */ const GR0 = { 'knight:s2': 2, 'archer:n_wild': 1, 'mage:m_haste': 3, 'mage:m_pillar': 3 };
const num = n => n.toLocaleString('en-US');

class Align {
  constructor({ db, own, tune, skc, now, audit } = {}) { this.own = own; this.tune = tune || null; this.skc = skc || null; this.now = now || Date.now; this.audit = audit || (() => {}); this.db = db; const d = this.d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS owner_old (n INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, key TEXT NOT NULL, val TEXT NOT NULL, def TEXT NOT NULL, by TEXT NOT NULL, at INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS owner_mark (k TEXT PRIMARY KEY, at INTEGER NOT NULL, n INTEGER NOT NULL);`);
    /* the numbers of the owner's own recipes of before are not given out again: a new one never stands in the way of an old one (owncraft.js) */ if (own && own.K.craft) own.K.craft.kept = () => this.q.keys.all('craft').map(r => r.key);
    this.q = { keys: d.prepare('SELECT key FROM owner_old WHERE kind = ?'), mark: d.prepare('SELECT at, n FROM owner_mark WHERE k = ?'), all: d.prepare('SELECT * FROM owner_old ORDER BY n'), cnt: d.prepare('SELECT kind, COUNT(*) n FROM owner_old GROUP BY kind') }; }
  done() { return this.q.mark.get(MARK) || null; }
  // once, when the game starts. Gives how many lines were moved, or null when it was done before
  run() { if (this.done()) return null; const d = this.d, t = this.now(), own = this.own, L = []; if (this.tune) this.tune.tick(t);
    for (const k of KINDS) for (const [key, r] of own.m[k]) L.push([k, key, r.v, r.def, r.by, r.at]);
    const ov = this.tune ? this.tune.rows : [], ev = this.tune ? this.tune.evs : [], live = r => r.state === 'active' || r.state === 'scheduled';
    for (const r of ov) if (live(r)) L.push(['mult', r.key, { mult: r.mult, dur: r.dur }, { mult: 1 }, r.by, r.created]); for (const e of ev) if (live(e)) L.push(['mult', 'event', { mult: e.mult, end: e.end_at }, { mult: 1 }, e.by, e.created]);
    const bk = []; if (this.skc) for (const key in this.skc.m) { const o = this.skc.of(key), c = this.skc.m[key]; if (c.shop ? !o.def.shop || c.price !== o.def.price : o.def.shop && !c.base) { bk.push([key, o.def, { grade: c.grade === GR0[key] ? o.def.grade : c.grade, base: c.base, shop: o.def.shop, price: o.def.price }]); L.push(['price', key, { price: c.shop ? c.price : 0 /* 0: not sold */ }, { price: o.def.price }, c.by, c.at]); } }
    this.db.tx(() => { const put = d.prepare('INSERT INTO owner_old (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?)'); for (const [k, key, v, def, by, at] of L) put.run(k, key, JSON.stringify(v), JSON.stringify(def), by || '', at || 0);
      if (d.prepare('SELECT COUNT(*) n FROM owner_old').get().n !== L.length) throw new Error('owner_old: not every line was copied');
      const del = d.prepare('DELETE FROM owner_val WHERE kind = ?'); for (const k of KINDS) del.run(k);
      for (const r of ov) if (live(r)) this.tune.q.set.run('reverted', t, r.n); for (const e of ev) if (live(e)) this.tune.q.evSet.run('reverted', t, e.n);
      for (const [key, D, v] of bk) if (v.grade === D.grade && !v.base) d.prepare('DELETE FROM skill_cfg WHERE key = ?').run(key); else d.prepare('UPDATE skill_cfg SET grade = ?, shop = ?, price = ? WHERE key = ?').run(v.grade, v.shop, v.price, key);
      d.prepare('INSERT INTO owner_mark (k, at, n) VALUES (?, ?, ?)').run(MARK, t, L.length); });
    if (!L.length) return 0; for (const k of KINDS) own.m[k].clear(); if (this.tune) this.tune.load(); for (const [key, D, v] of bk) if (v.grade === D.grade && !v.base) delete this.skc.m[key]; else Object.assign(this.skc.m[key], v); if (this.skc) this.skc.apply(); own.again();
    this.audit('system', 'own.plan', '', '', '', `설계서 값으로 맞춤: 모두 ${num(L.length)}줄. 전에 정한 값은 "바꾼 것" 맨 위에 그대로 있음`); return L.length; }

  // ---- what was set before, and putting it back
  name(kind) { return kind === 'mult' ? '드랍 배율' : kind === 'price' ? '스킬북 파는 값' : this.own.K[kind].name; }
  head() { const m = this.done(); return m && m.n ? { at: m.at, n: m.n, kinds: this.q.cnt.all().map(r => [r.kind, this.name(r.kind), r.n]) } : null; }
  // one line in words: what it is with its earlier value, what it is now, whether it can be put back, and if not and it is not the same already, why (no)
  row(r) { const o = { n: r.n, kind: r.kind, by: r.by, at: r.at }, v = JSON.parse(r.val);
    if (r.kind === 'mult') { const e = r.key === 'event', c = e ? 1 : this.tune ? this.tune.mult(r.key) : 1, S = !e && this.tune && this.tune.rows.find(x => x.key === r.key && x.state === 'scheduled'); return Object.assign(o, { say: `${MNAME[r.key] || r.key}: ×${v.mult}${e ? '' : v.dur === 'week' ? ', 이번 주만' : ', 끌 때까지'}`, is: S ? `×${S.mult} 예약됨` : `×${c}`, ...(e ? { no: '드랍 현황에서 다시 시작해 주세요' } : S ? { no: '바꾸기로 예약된 값이 있어요' } : {}), can: !e && MULTS.includes(r.key) && !!LNAME[v.mult] && c !== v.mult && !S ? 1 : 0 }); }
    if (r.kind === 'price') { const s = this.skc && this.skc.of(r.key); if (!s) return Object.assign(o, { say: r.key, is: '', gone: 1, can: 0 }); const c = this.skc.v[r.key]; return Object.assign(o, { say: `${s.n} 책: ${v.price ? num(v.price) : '상점에서 안 팖'}`, is: c.shop ? num(c.price) : '상점에서 안 팖', ...(c.shop || !v.price ? {} : { no: this.skc.far.has(s.bk) ? '전설 기술서 목록의 책이라 상점에서 팔지 않아요' : '지금은 상점에서 팔지 않는 책이에요' }), can: c.shop && c.price !== v.price ? 1 : 0 }); }
    const K = this.own.K[r.kind], w = K.has(r.key) ? K.norm(r.key, v, 1) : null; if (!w) return Object.assign(o, { say: r.key, is: '', gone: 1, can: 0 }); const c = this.own.cur(r.kind, r.key), x = K.join ? K.join(r.key, w) : w, eq = same(c, x), no = !eq && K.barred ? K.barred(r.key, x) : ''; return Object.assign(o, { say: K.say(r.key, x), is: K.val(r.key, c), ...(no ? { no } : {}), can: eq || no ? 0 : 1 }); }
  rows(kind) { return { rev: this.own.rev, rows: this.q.all.all().filter(r => r.kind === kind).map(r => this.row(r)) }; }
  // put these lines (or all of one kind) back as they were set before. Nothing is done if one of them is refused; what is worth a second look is asked first (sure)
  back({ ids, kind, sure, rev }, by) { if (rev !== undefined && Number(rev) !== this.own.rev) return { err: 'stale' }; if (!Array.isArray(ids) && typeof kind !== 'string') return { err: 'bad_input' };
    const want = Array.isArray(ids) ? new Set(ids) : null, L = this.q.all.all().filter(r => want ? want.has(r.n) : r.kind === kind).filter(r => this.row(r).can), by1 = new Map(); if (!L.length) return { ok: 1, n: 0 };
    for (const r of L) { if (!by1.has(r.kind)) by1.set(r.kind, []); by1.get(r.kind).push(r); } const warn = [], sets = [];
    for (const [k, R] of by1) { if (k === 'mult' || k === 'price') continue; const K = this.own.K[k], list = R.map(r => { const w = K.norm(r.key, JSON.parse(r.val), 1); return { key: r.key, v: K.join ? K.join(r.key, w) : w }; }), P = this.own.plan(k, list, 1); if (P.bad) return { err: 'bad_input', key: P.key }; if (P.err.length) return { err: 'refused', why: P.err.slice(0, 20) }; warn.push(...P.warn); sets.push([k, list]); }
    if (warn.length && sure !== 1) return { err: 'warn', warn: warn.slice(0, 50) };
    for (const [k, list] of sets) { const r = this.own.set(k, list, by, undefined, 1); if (r.err) return r; }
    for (const r of by1.get('price') || []) this.skc.set(r.key, Object.assign({}, this.skc.cur(this.skc.of(r.key)), { price: JSON.parse(r.val).price, shop: JSON.parse(r.val).price ? 1 : 0 }), by);
    for (const r of by1.get('mult') || []) { const v = JSON.parse(r.val); this.tune.schedule(r.key, v.mult, v.dur, by); }
    this.audit(by, 'own.back', '', '', '', `전에 정한 값으로 되살림: ${num(L.length)}줄`); return { ok: 1, n: L.length, rev: this.own.rev }; }
}
module.exports = { Align, KINDS, MARK };
