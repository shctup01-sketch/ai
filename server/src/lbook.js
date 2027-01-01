'use strict';
// 전설 기술서: 몇 가지 책을 정해진 몬스터 한 종씩만 주고, 모두 합쳐 서버 전체에서 한 주에 한두 권만 나오게 한다. 사람이 몇 명이든 같다.
//   월요일 0시(Asia/Seoul)에 그 주의 권수와 어느 책인지(겹치지 않게)를 정해 lbook_week에 둔다. 못 나온 책은 다음 주로 넘기지 않는다.
//   정해진 책의 한 마리당 확률 = 1 ÷ (그 몬스터가 그 주에 앞으로 잡힐 수). 지난주에 잡힌 수에서 셈한다. 아무리 적게 잡혀도 1/t보다 쉬워지지 않는다.
//   정하는 것은 운영실에서 한다 (owner.js, kind 'lbook', key '#'): { on: 켬, lo · hi: 한 주의 적은 권수와 많은 권수, t: 가장 쉬운 확률(몇 마리에 하나), b: 우두머리 몇 번에 한 번 (0: 안 나옴), L: [[책, 몬스터], ...] }
// 이 목록의 책은 늘 전설 등급이고, 상점과 등급 표(skillcfg.js)에서는 나오지 않는다. 전설급 장비의 한 주 몫(legend.js)과는 따로 세고, 나온 기록과 알림은 함께 쓴다.
const E = require('./econ'), { IT, MT, GD, int } = E, { week, start, land, BOSSES, OwnLegend } = require('./legend');
const WEEK = 7 * 86400e3, RULE = '#', NEW = 40000, GAP = 10, MOST = 12, num = n => n.toLocaleString('en-US');
const N0 = { on: 1, lo: 1, hi: 2, t: 10000, b: 14, L: [['bk_knight_s2', 'w23'], ['bk_archer_a_reaper', 'w30'], ['bk_mage_m_haste', 'w28'], ['bk_archer_n_wild', 'h_golem']] };
const own = (o, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(o, k);
const SK = {}; for (const c in GD.SKD || {}) for (const s of GD.SKD[c]) if (s.bk && s.lv > 1 && !s.gift) SK[s.bk] = Object.assign({ cls: c }, s);
const isBook = id => own(SK, id) && own(IT, id) && !(GD.HOLD || []).includes(id), isMob = k => own(MT, k) && !!MT[k].name && !MT[k].boss && !MT[k].ani && !MT[k].dragon && !/^(pet|f_)/.test(k);
const copy = v => Object.assign({}, v, { L: v.L.map(r => r.slice()) });

// what the owner sets (owner.js)
class OwnLbook {
  constructor({ world, skc } = {}) { this.world = world || null; this.skc = skc || null; this.name = '전설 기술서'; this.v = copy(N0); }
  has(k) { return k === RULE; }
  def() { return copy(N0); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v) || v.on !== 0 && v.on !== 1) return null; const n = (x, a, b) => Number.isInteger(x) && x >= a && x <= b;
    if (!n(v.lo, 0, MOST) || !n(v.hi, 0, MOST) || v.lo > v.hi || !n(v.t, 1000, 1e7) || !n(v.b, 0, 1000) || !Array.isArray(v.L) || !v.L.length || v.L.length > MOST || !v.L.every(r => Array.isArray(r) && r.length === 2 && isBook(r[0]) && isMob(r[1])) || new Set(v.L.map(r => r[0])).size !== v.L.length) return null;
    return copy({ on: v.on, lo: v.lo, hi: v.hi, t: v.t, b: v.b, L: v.L }); }
  /* the grounds where a monster is met now (of the land that is open, when that is known) */
  at(k) { const D = this.own && this.own.K.drop; if (!D || !D.places) return null; const P = D.places(); return P.known ? (P.Z[k] || []).filter(n => land({ n })) : null; }
  check(next, ch) { const warn = []; for (const c of ch) { const v = c.v; if (!v.on) continue; if (v.hi > v.L.length) warn.push(`책이 ${v.L.length}가지라 한 주에 ${v.L.length}권까지만 나와요. 한 주에 같은 책은 한 권뿐이에요.`); if (v.hi > 2) warn.push(`한 주에 ${v.hi}권까지 나와요. 처음 값은 ${N0.hi}권이에요. 전설 책의 값이 빨리 떨어져요.`); if (v.t < N0.t) warn.push(`사람이 적은 주에 ${num(v.t)}마리에 하나까지 쉬워져요. 처음 값은 ${num(N0.t)}마리예요.`);
      for (const [id, k] of v.L) { const Z = this.at(k); if (Z && !Z.length) warn.push(`${IT[id].n}: ${MT[k].name}은(는) 전설 책이 나오는 땅에 없어요. 이 책은 나오지 않아요.`); } } return { err: [], warn }; }
  stands(k) { return OwnLegend.prototype.stands.call(this, k); }
  val(k, v) { return `${v.on ? '켜짐' : '꺼짐'} · 한 주 ${v.lo === v.hi ? v.lo : v.lo + '~' + v.hi}권 · 가장 쉬워도 ${num(v.t)}마리에 하나 · 우두머리 ${v.b ? v.b + '번에 한 번' : '안 나옴'} · ${v.L.map(([i, m]) => `${IT[i].n} (${MT[m].name})`).join(', ')}`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  first(k) { return this.val(k, N0); }
  /* the books of the list leave the shops and the drops by grade: the prices of the books the owner set go on top again */
  apply(map) { this.v = map.get(RULE) || this.def(); if (this.skc && this.skc.setApart(this.v.L) && this.own && this.own.K.shop) this.own.K.shop.apply(this.own.live('shop')); }
  /* to the game: which monster gives which book, and these bosses (a: every book of the list, also while nothing comes) */
  pub() { const v = this.v; return { a: v.L.map(r => r[0]), L: v.on && v.hi > 0 ? v.L.map(r => r.slice()) : [], b: v.on && v.b > 0 ? BOSSES.filter(k => this.stands(k)) : [] }; }
  view() { const D = this.own && this.own.K.drop, P = D && D.places ? D.places() : null, lvOf = k => MT[k].lv, seen = P && P.known ? Object.keys(MT).filter(k => isMob(k) && (P.Z[k] || []).some(n => land({ n }))) : Object.keys(MT).filter(isMob), v = this.own.cur('lbook', RULE), M = [...new Set(seen.concat(v.L.map(r => r[1]), N0.L.map(r => r[1])))];
    return { rev: this.own.rev, key: RULE, v, v0: this.def(), most: MOST, boss: BOSSES.filter(k => this.stands(k)).map(k => MT[k].name), books: Object.keys(SK).filter(isBook).map(id => [id, IT[id].n, SK[id].job || SK[id].cls]).sort((a, b) => a[1].localeCompare(b[1], 'ko')), mobs: M.map(k => [k, MT[k].name, lvOf(k), P && P.known ? [...new Set((P.Z[k] || []).filter(n => land({ n })))] : []]).sort((a, b) => a[2] - b[2] || a[1].localeCompare(b[1], 'ko')) }; }
}

class Lbook {
  // set: () => what is set now; zoneAt(x, z): the ground of a spot; legend: the one that keeps the record of what came and tells everyone (legend.js)
  constructor({ db, now, R, set, zoneAt, legend } = {}) { this.now = now || Date.now; this.R = R || Math.random; this.set = set || (() => N0); this.zoneAt = zoneAt || (() => null); this.legend = legend; this.n = new Map(); this.timer = null; this.at = 0; this.up = 0; const d = this.d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS lbook_week (wk INTEGER NOT NULL, srv TEXT NOT NULL, bk TEXT NOT NULL, q INTEGER NOT NULL DEFAULT 1, out INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (wk, srv, bk));
      CREATE TABLE IF NOT EXISTS lbook_kill (wk INTEGER NOT NULL, srv TEXT NOT NULL, mob TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (wk, srv, mob));`);
    const q = s => d.prepare(s); this.q = { rows: q('SELECT bk, q, out FROM lbook_week WHERE wk = ? AND srv = ? ORDER BY bk'), put: q('INSERT OR IGNORE INTO lbook_week (wk, srv, bk, q) VALUES (?, ?, ?, ?)'), take: q('UPDATE lbook_week SET out = 1 WHERE wk = ? AND srv = ? AND bk = ? AND out = 0'),
      kill: q('INSERT INTO lbook_kill (wk, srv, mob, n) VALUES (?, ?, ?, ?) ON CONFLICT (wk, srv, mob) DO UPDATE SET n = n + excluded.n'), n: q('SELECT n FROM lbook_kill WHERE wk = ? AND srv = ? AND mob = ?'), gc: q('DELETE FROM lbook_kill WHERE wk < ?'), srvs: q('SELECT DISTINCT srv FROM lbook_kill WHERE wk >= ? AND srv <> \'\''),
      weeks: q('SELECT wk, srv, bk, q, out FROM lbook_week WHERE wk > ? ORDER BY wk DESC, srv, bk'), logs: q("SELECT t, srv, src, mob, item, cid, got FROM legend_log WHERE substr(item, 1, 3) = 'bk_' ORDER BY n DESC LIMIT 200") }; }
  run(every) { this.at = this.now(); this.timer = setInterval(() => { try { this.tick(); } catch (e) { console.error('[lbook]', e.message); } }, every || 5000); this.timer.unref(); return this; }
  close() { if (this.timer) clearInterval(this.timer); this.timer = null; if (this.at) this.hour(this.now()); this.flush(); }
  /* how long of the week the kills have been counted (the row without a server and a monster, in seconds) */
  hour(t) { this.up += Math.max(0, Math.min(t - this.at, 90e3)); this.at = t; const s = Math.floor(this.up / 1000); if (s > 0) this.q.kill.run(week(t), '', '', s); this.up -= s * 1000; }
  part(w) { const u = this.q.n.get(w, '', ''); return u ? Math.min(1, u.n * 1000 / WEEK) : 1; }
  // the kills are kept in memory and written now and then (never inside a request); the books of a week are settled as it begins
  tick() { const t = this.now(); if (this.at && t - this.at >= 60e3) this.hour(t); this.flush(); const w = week(this.now()); if (this.gcW !== w) { this.gcW = w; this.q.gc.run(w - 8); } if (!this.set().on) return; for (const r of this.q.srvs.all(w - 1)) this.row(w, r.srv); }
  flush() { for (const [k, n] of this.n) { const [w, srv, mob] = k.split('|'); this.q.kill.run(+w, srv, mob, n); } this.n.clear(); }
  // the week: how many books (q of the line without a name), and which (a line for each)
  row(w, srv) { let L = this.q.rows.all(w, srv); if (L.length) return L; const S = this.set(), pool = S.L.map(r => r[0]), q = Math.min(pool.length, S.lo + Math.floor(this.R() * (S.hi - S.lo + 1))); this.d.exec('SAVEPOINT lbook');
    try { this.q.put.run(w, srv, '', q); for (let i = 0; i < q; i++) this.q.put.run(w, srv, pool.splice(Math.floor(this.R() * pool.length), 1)[0], 1); this.d.exec('RELEASE lbook'); } catch (e) { this.d.exec('ROLLBACK TO lbook; RELEASE lbook'); throw e; } return this.q.rows.all(w, srv); }
  kills(w, srv, mob) { const r = this.q.n.get(w, srv, mob); return (r ? r.n : 0) + (this.n.get(w + '|' + srv + '|' + mob) || 0); }
  /* a week counted only in part stands for a whole one; less than a day of it says nothing */
  last(w, srv, mob) { const part = this.part(w); return part < 1 / 7 ? 0 : this.kills(w, srv, mob) / part; }
  p(srv, mob, t) { const S = this.set(), w = week(t), n = this.last(w - 1, srv, mob); return Math.min(1 / S.t, n > 0 ? 1 / Math.max(1, n * (start(w + 1) - t) / WEEK) : 1 / NEW); }

  // a monster killed by the one whose save d is: the book goes into the bag at once, a full one too, whatever it weighs. → { id } or null. lv: the level the hunter had before this kill
  field(ctx, d, type, T, x, z, t, lv) { if (T.ani || T.boss || T.dragon || int(lv) - T.lv > GAP || !land(this.zoneAt(x, z))) return null; const w = week(t), k = w + '|' + ctx.srv + '|' + type; this.n.set(k, (this.n.get(k) || 0) + 1);
    const S = this.set(); if (!S.on) return null; const mine = S.L.filter(r => r[1] === type); if (!mine.length) return null; const L = this.row(w, ctx.srv);
    for (const [id] of mine) { const r = L.find(r => r.bk === id); if (!r || r.out || this.R() >= this.p(ctx.srv, type, t) || !this.q.take.run(w, ctx.srv, id).changes) continue; E.give(d, id, 1); this.legend.note(ctx, 'field', type, id, t); return { id }; } return null; }
  // a boss fallen: one of the books lies with its other spoils → { id, n: the line of the record } or null
  boss(srv, type, t) { const S = this.set(); if (!S.on || !(S.b > 0) || !BOSSES.includes(type) || this.R() >= 1 / S.b) return null; const id = S.L[Math.floor(this.R() * S.L.length)][0]; return { id, n: this.legend.line(srv, type, id, t) }; }

  // ---- for the control room alone
  week(nm) { this.flush(); const t = this.now(), w = week(t), S = this.set(), who = new Map(), name = c => { if (!c) return ''; if (!who.has(c)) who.set(c, nm(c) || '(없는 캐릭터)'); return who.get(c); }, mob = id => (S.L.find(r => r[0] === id) || [])[1];
    if (S.on) for (const r of this.q.srvs.all(w - 1)) this.row(w, r.srv); const G = new Map(); for (const r of this.q.weeks.all(w - 30)) { const k = r.wk + '|' + r.srv; let g = G.get(k); if (!g) G.set(k, g = { wk: r.wk, from: start(r.wk), srv: r.srv, q: 0, L: [] }); if (!r.bk) { g.q = r.q; continue; } const m = mob(r.bk), now = r.wk === w; g.L.push(Object.assign({ n: (IT[r.bk] || {}).n || r.bk, out: r.out }, now ? { m: m ? MT[m].name : '', k: m ? this.kills(w, r.srv, m) : 0, one: m && !r.out && S.on ? Math.round(1 / this.p(r.srv, m, t)) : 0 } : {})); }
    return { wk: w, weeks: [...G.values()], log: this.q.logs.all().map(r => ({ t: r.t, srv: r.srv, src: r.src, mob: (MT[r.mob] || {}).name || r.mob, item: (IT[r.item] || {}).n || r.item, id: r.item, who: name(r.cid), got: r.got })) }; }
}
module.exports = { Lbook, OwnLbook, N0 };
