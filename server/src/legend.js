'use strict';
// 전설급: 한 주에 서버 전체에서 몇 개만 나오는 장비와, 우두머리가 드물게 주는 같은 장비. 드랍표 · 주간 몫(weekly.js) · 드랍 배율과는 따로이다.
//   정하는 것은 운영실에서 한다 (owner.js, kind 'legend', key '#'). 처음에는 꺼져 있고, 꺼져 있으면 아무것도 나오지 않는다.
//   값 { on: 켬, lo · hi: 필드에서 한 주에 나올 적은 수와 많은 수, b: 우두머리 몇 번에 한 번 (0: 안 나옴), ids: 목록 }
//   한 주의 수는 월요일 0시(Asia/Seoul)에 정해 legend_week에 둔다. 나온 것은 legend_log에 남는다.
// 게임 화면에는 켜져 있을 때의 목록만 간다 (pub). 나머지는 운영실(view · week)에만 있다.
const E = require('./econ'), { IT, MT, GEARK, canWear, int } = E;
const WEEK = 7 * 86400e3, KST = 9 * 3600e3, MON = 4 * 86400e3, RULE = '#';
const week = t => Math.floor((t + KST - MON) / WEEK), start = w => w * WEEK + MON - KST;
const N0 = { on: 0, lo: 1, hi: 2, b: 7, ids: ['sw_seria', 'bw_orc', 'st_spirit', 'ar_oath'] };
/* the grounds where it may come, and the bosses */
const LAND = ['하르벤 들길', '풀숲 비탈', '하르벤 폐허 묘지'], FLOOR = '하르벤 지하 묘실 ', land = z => !!z && typeof z.n === 'string' && (LAND.includes(z.n) || z.n.startsWith(FLOOR));
const BOSSES = ['boss_mantipus'], TOP = 1e5, NEW = 4e5, GAP = 10, MOST = 20;
const WHO = [['knight', null], ['archer', null], ['archer', 'd'], ['mage', null]], fit = id => typeof id === 'string' && Object.prototype.hasOwnProperty.call(IT, id) && GEARK(id) && WHO.some(([c, j]) => canWear(IT[id], c, j));

// what the owner sets (owner.js)
class OwnLegend {
  constructor({ world } = {}) { this.world = world || null; this.name = '전설급'; this.v = Object.assign({}, N0); }
  has(k) { return k === RULE; }
  def() { return Object.assign({}, N0, { ids: N0.ids.slice() }); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v) || v.on !== 0 && v.on !== 1) return null; const n = (x, a, b) => Number.isInteger(x) && x >= a && x <= b;
    if (!n(v.lo, 0, MOST) || !n(v.hi, 0, MOST) || v.lo > v.hi || !n(v.b, 0, 1000) || !Array.isArray(v.ids) || !v.ids.length || v.ids.length > MOST || !v.ids.every(fit) || new Set(v.ids).size !== v.ids.length) return null;
    return { on: v.on, lo: v.lo, hi: v.hi, b: v.b, ids: v.ids.slice() }; }
  /* who of the monsters met now (of the open land, when that is known) gives it among its usual spoils */
  from(id) { const D = this.own && this.own.K.drop, open = D && D.places ? D.places().open : null, P = E.GD.DPOOL || {}, X = E.GD.XDROP || {}, { baseOf } = require('./owndrop'), is = k => k === id || k[0] === '@' && Array.isArray(P[k.slice(1)]) && P[k.slice(1)].includes(id), L = [];
    for (const t of open || Object.keys(MT)) { if (!MT[t] || !MT[t].name || !open && !(E.GD.DROP[t] || E.GD.BOSSDROP[t])) continue; const O = E.OWN.get(t); if ((O ? O.L : baseOf(t)).concat(O ? O.X : X[t] || []).some(r => r && r[0] && r[1] > 0 && is(String(r[0])))) L.push(MT[t].name); } return [...new Set(L)]; }
  /* said before it is applied: a piece that can be had some other way as well (what monsters drop, the shops sell and the craftsmen make, as it is set now) */
  check(next, ch) { const warn = []; for (const c of ch) if (c.v.on) for (const id of c.v.ids) { const L = [IT[id].pr > 0 ? `상점에서 ${IT[id].pr.toLocaleString('en-US')} 루엔에 팔고 있어요 (상점 값에서 내릴 수 있어요)` : '', E.RCP.some(r => r[2] === id && r[0] !== 'off') ? '제작으로도 만들 수 있어요 (제작에서 끌 수 있어요)' : '', (M => M.length ? `${M.slice(0, 3).join(', ')}${M.length > 3 ? ` 등 몬스터 ${M.length}종` : ''}의 보통 드랍에도 있어요. 그것은 한 주 몫에 들지 않아요 (드랍에서 내릴 수 있어요)` : '')(this.from(id))].filter(Boolean); if (L.length) warn.push(`${IT[id].n}: ${L.join(', ')}.`); } return { err: [], warn }; }
  /* does it stand in the world there is now? (not known: yes) */
  stands(k) { const w = this.world && this.world(); return !w || !w.bosses || w.bosses.some(b => b[0] === k); }
  val(k, v) { return `${v.on ? '켜짐' : '꺼짐'} · 필드 한 주 ${v.lo === v.hi ? v.lo : v.lo + '~' + v.hi}개 · 우두머리 ${v.b ? v.b + '번에 한 번' : '안 나옴'} · ${v.ids.map(i => IT[i].n).join(', ')}`; }
  say(k, v) { return `${this.name}: ${this.val(k, v)}`; }
  first(k) { return this.val(k, N0); }
  apply(map) { this.v = map.get(RULE) || this.def(); }
  /* to the game: the pieces, and where they come from (f: the grounds; b: these bosses) */
  pub() { const v = this.v; return v.on ? { ids: v.ids.slice(), f: v.hi > 0 ? 1 : 0, b: v.b > 0 ? BOSSES.filter(k => this.stands(k)) : [] } : undefined; }
  view() { return { rev: this.own.rev, key: RULE, v: this.own.cur('legend', RULE), v0: this.def(), most: MOST, boss: BOSSES.filter(k => this.stands(k)).map(k => MT[k].name), gear: Object.keys(IT).filter(fit).map(id => [id, IT[id].n, IT[id].k]).sort((a, b) => a[1].localeCompare(b[1], 'ko')) }; }
}

class Legend {
  // set: () => what is set now; zoneAt(x, z): the ground of a spot; say(srv, id): told to everyone there
  constructor({ db, now, R, set, zoneAt, say } = {}) { this.now = now || Date.now; this.R = R || Math.random; this.set = set || (() => N0); this.zoneAt = zoneAt || (() => null); this.say = say || null; this.n = new Map(); this.box = []; this.timer = null; this.at = 0; this.up = 0;
    const d = this.d = db.d; d.exec(`CREATE TABLE IF NOT EXISTS legend_week (wk INTEGER NOT NULL, srv TEXT NOT NULL, q INTEGER NOT NULL DEFAULT -1, out INTEGER NOT NULL DEFAULT 0, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (wk, srv));
      CREATE TABLE IF NOT EXISTS legend_log (n INTEGER PRIMARY KEY AUTOINCREMENT, t INTEGER NOT NULL, srv TEXT NOT NULL, src TEXT NOT NULL, mob TEXT NOT NULL, item TEXT NOT NULL, cid TEXT NOT NULL DEFAULT '', got INTEGER NOT NULL DEFAULT 0); CREATE INDEX IF NOT EXISTS legend_log_t ON legend_log(t);`);
    const q = s => d.prepare(s); this.q = { get: q('SELECT q, out, n FROM legend_week WHERE wk = ? AND srv = ?'), q: q('INSERT INTO legend_week (wk, srv, q) VALUES (?, ?, ?) ON CONFLICT (wk, srv) DO UPDATE SET q = excluded.q WHERE q < 0'), n: q('INSERT INTO legend_week (wk, srv, n) VALUES (?, ?, ?) ON CONFLICT (wk, srv) DO UPDATE SET n = n + excluded.n'),
      take: q('UPDATE legend_week SET out = out + 1 WHERE wk = ? AND srv = ? AND out < q'), log: q('INSERT INTO legend_log (t, srv, src, mob, item, cid, got) VALUES (?, ?, ?, ?, ?, ?, ?)'), got: q('UPDATE legend_log SET cid = ?, got = ? WHERE n = ? AND t = ? AND item = ? AND got = 0'), srvs: q("SELECT DISTINCT srv FROM legend_week WHERE wk >= ? AND srv != ''"), weeks: q("SELECT wk, srv, q, out, n FROM legend_week WHERE srv != '' ORDER BY wk DESC, srv LIMIT 60"), logs: q('SELECT t, srv, src, mob, item, cid, got FROM legend_log WHERE substr(item, 1, 3) != \'bk_\' ORDER BY n DESC LIMIT 200') }; }
  run(every) { this.at = this.now(); this.timer = setInterval(() => { try { this.tick(); } catch (e) { console.error('[legend]', e.message); } }, every || 5000); this.timer.unref(); return this; }
  close() { if (this.timer) clearInterval(this.timer); this.timer = null; if (this.at) this.hour(this.now()); this.flush(); }
  // the count of kills is kept in memory and written now and then (never inside a request); the week's number is settled as the week begins
  tick() { const t = this.now(); if (this.at) { this.up += Math.max(0, Math.min(t - this.at, 60e3)); this.at = t; if (this.up >= 60e3) this.hour(t); } this.flush(); if (!this.set().on) return; const w = week(this.now()); for (const r of this.q.srvs.all(w - 1)) this.row(w, r.srv); }
  /* how long of the week the server has been counting (the row without a server name, in seconds) */
  hour(t) { const s = Math.floor(this.up / 1000); if (s > 0) this.q.n.run(week(t), '', s); this.up -= s * 1000; }
  flush() { for (const [k, n] of this.n) { const i = k.indexOf('|'); this.q.n.run(+k.slice(0, i), k.slice(i + 1), n); } this.n.clear(); }
  row(w, srv) { let r = this.q.get.get(w, srv); if (r && r.q >= 0) return r; const S = this.set(); this.q.q.run(w, srv, S.lo + Math.floor(this.R() * (S.hi - S.lo + 1))); return this.q.get.get(w, srv); }
  kills(w, srv) { const r = this.q.get.get(w, srv); return (r ? r.n : 0) + (this.n.get(w + '|' + srv) || 0); }
  /* a week that was counted only in part stands for a whole one of the same kind; less than a day of it says nothing */
  part(w) { const u = this.q.get.get(w, ''); return u ? Math.min(1, u.n * 1000 / WEEK) : 1; }
  last(w, srv) { const part = this.part(w); return part < 1 / 7 ? 0 : this.kills(w, srv) / part; }
  p(srv, r, t) { const w = week(t), n = this.last(w - 1, srv); return n > 0 ? Math.min((r.q - r.out) / Math.max(1, n * (start(w + 1) - t) / WEEK), 1 / TOP) : 1 / NEW; }
  one() { const L = this.set().ids; return L[Math.floor(this.R() * L.length)]; }

  // a monster of a ground, killed by the one whose save d is: what it gives goes into the bag at once, a full one too (econ.js lets it lie there). → { id } or null
  // lv: the level the hunter had before this kill
  field(ctx, d, type, T, x, z, t, lv) { if (T.ani || T.boss || T.dragon || int(lv) - T.lv > GAP || !land(this.zoneAt(x, z))) return null;
    const w = week(t), k = w + '|' + ctx.srv; this.n.set(k, (this.n.get(k) || 0) + 1); if (!this.set().on) return null;
    const r = this.row(w, ctx.srv); if (r.out >= r.q || this.R() >= this.p(ctx.srv, r, t) || !this.q.take.run(w, ctx.srv).changes) return null;
    const id = this.one(); E.give(d, id, 1, { en: 0 }); this.note(ctx, 'field', type, id, t); return { id }; }
  /* what came, kept and to be told (lbook.js too) */
  note(ctx, src, type, id, t) { this.q.log.run(t, ctx.srv, src, type, id, ctx.cid, t); this.box.push([ctx.srv, id]); }
  line(srv, type, id, t) { return Number(this.q.log.run(t, srv, 'boss', type, id, '', 0).lastInsertRowid); }
  // a boss fallen: lies with its other spoils → { id, n: the line of the record } or null
  boss(srv, type, t) { const S = this.set(); if (!S.on || !(S.b > 0) || !BOSSES.includes(type) || this.R() >= 1 / S.b) return null; const id = this.one(); return { id, n: this.line(srv, type, id, t) }; }
  /* g: what lay on the ground { lg: the line of the record, t, id, ty }. A line that was not kept is written now */
  got(g, ctx, t) { const id = g.id; if (!this.q.got.run(ctx.cid, t, g.lg, g.t, id).changes) this.q.log.run(g.t, ctx.srv, 'boss', g.ty, id, ctx.cid, t); this.box.push([ctx.srv, id]); }
  // told once what happened is kept (api.js): what was given, never who or where
  tell(ok) { const L = this.box; this.box = []; if (ok && this.say) for (const [srv, id] of L) this.say(srv, id); }

  // ---- for the control room alone
  week(nm) { this.flush(); const t = this.now(), w = week(t), who = new Map(), name = c => { if (!c) return ''; if (!who.has(c)) who.set(c, nm(c) || '(없는 캐릭터)'); return who.get(c); };
    if (this.set().on) for (const r of this.q.srvs.all(w - 1)) this.row(w, r.srv);
    return { wk: w, weeks: this.q.weeks.all().map(r => ({ wk: r.wk, from: start(r.wk), srv: r.srv, q: r.q, out: r.out, n: r.n })), log: this.q.logs.all().map(r => ({ t: r.t, srv: r.srv, src: r.src, mob: (MT[r.mob] || {}).name || r.mob, item: (IT[r.item] || {}).n || r.item, id: r.item, who: name(r.cid), got: r.got })) }; }
}
module.exports = { Legend, OwnLegend, week, start, land, N0, BOSSES };
