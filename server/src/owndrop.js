'use strict';
// 직접 지정: 어느 몬스터가 어느 장비와 스킬북을 몇 마리에 하나 주는가. key = 몬스터|장비 (또는 몬스터|@묶음), 값 = { one: N } (0: 안 준다, 1: 반드시).
//   정한 줄은 주간 자동 조정과 묶음 배율을 받지 않는다. 전체 드랍 이벤트와 정예 · 드랍 버프는 다른 줄과 같다.
//   스킬북: 정하지 않은 줄은 스킬 등급의 확률(skillcfg.js), 정한 줄은 정한 숫자 그대로. 기본 제공 스킬의 책은 나오지 않는다.
//   표를 함께 쓰는 몬스터가 있어, 바꾼 몬스터는 제 표를 따로 갖는다(econ.OWN).
const { keyOf } = require('./tune');
const E = require('./econ'), { GD, IT, MT, GEARK } = E, DROP = GD.DROP || {}, BOSSDROP = GD.BOSSDROP || {}, XDROP = GD.XDROP || {}, DPOOL = GD.DPOOL || {};
const { BOSS_HR } = require('./bosstime'), MAXONE = 10000000, OFTEN = 100, DAY = 86400e3;
const baseOf = t => BOSSDROP[t] || (DROP[t] || DROP[(MT[t] || {}).drop] || DROP.w01 || [0, 0, []])[2];
// what can be set: every monster that is fought. Not the animals (materials alone), not what is called or put up
const MOBS = Object.keys(MT).filter(t => MT[t].name && !MT[t].ani && !/^(pet|f_)|^scare/.test(t));
const TEST = new Set(['bl_test', 'sw_thunder', ...(GD.HOLD || [])]);   /* for trying things out, never handed out (tools/drops/build.py TEST), and what is kept back for now (index.html HOLD) */
const isBook = id => Object.prototype.hasOwnProperty.call(IT, id) && /^bk_/.test(id) && IT[id].use === 'learn';
const isMob = new Set(MOBS), poolOk = id => id[0] === '@' && Array.isArray(DPOOL[id.slice(1)]) && GEARK(id), gearOk = id => id[0] === '@' ? poolOk(id) : Object.prototype.hasOwnProperty.call(IT, id) && !TEST.has(id) && (!!GEARK(id) || isBook(id));
const split = key => { const i = key.indexOf('|'); return [key.slice(0, i), key.slice(i + 1)]; };
const baseP = (t, id) => { let p = 0; for (const r of baseOf(t)) if (r && r[0] === id) p += r[1]; for (const r of XDROP[t] || []) if (r[0] === id) p += r[1]; return p; };
const weeklyLine = (t, id) => baseOf(t).find(r => r && r[0] === id && r[5]) || null;
const nameOf = id => id[0] === '@' ? '장비 묶음 ' + id.slice(1) : IT[id].n, num = n => n.toLocaleString('en-US');
// about how many of one kind a hero of its level fells in an hour (자동 전투로 잰 12-30 값에 맞춘 어림)
const perHour = T => Math.round(3600 / (Math.max(1, T.hp) / (6 + 0.23 * T.lv + Math.pow(Math.max(0, T.lv - 25), 1.6) * 0.12) + 4.5));

class OwnDrop {
  constructor({ tune, weekly, world, stats, now, skc } = {}) { this.name = '장비 드랍'; this.skc = skc || null; this.tune = tune || null; this.weekly = weekly || null; this.world = world || (() => null); this.stats = stats || null; this.now = now || Date.now; }
  has(key) { const [t, id] = split(key); return isMob.has(t) && gearOk(id); }
  // the chance of a line nobody set: of a book it is that of its skill's grade (0: a given skill), or of its automatic place
  firstP(t, id) { const K = this.skc, p = baseP(t, id); if (!K || !isBook(id)) return p; if (p > 0) { const g = K.chance(id, !!MT[t].boss); return g < 0 ? p : g; } const a = (K.auto[t] || []).find(a => a[0] === id); return a ? a[1] : 0; }
  given(id) { return isBook(id) && !!this.skc && this.skc.chance(id, false) === 0; }
  def(key) { const p = this.firstP(...split(key)); return { one: p > 0 ? Math.max(1, Math.round(1 / p)) : 0 }; }
  /* a line of the week, or one that a multiplier of its kind moves: set to the very number of the table it is still set, for it no longer follows them */
  auto(key) { const [t, id] = split(key), w = weeklyLine(t, id); return this.def(key).one > 0 && (!!w || id[0] !== '@' && !!keyOf([id], !!MT[t].boss)); }
  norm(key, v) { const n = v && typeof v === 'object' ? v.one : NaN; return Number.isInteger(n) && n >= 0 && n <= MAXONE ? { one: n } : null; }
  check(next, ch) { const err = [], warn = []; for (const c of ch) { const [t, id] = split(c.key); if (c.v.one > 0 && !c.back && this.given(id)) err.push(`${nameOf(id)}: 기본 제공 스킬이라 책이 나오지 않아요. 스킬 화면에서 먼저 바꿔 주세요.`); if (!MT[t].boss && c.v.one > 0 && c.v.one < OFTEN && !c.back) warn.push(`Lv${MT[t].lv} ${MT[t].name} · ${nameOf(id)}: ${c.v.one === 1 ? '잡을 때마다' : num(c.v.one) + '마리에 하나'}. 아주 자주 나와요.`); } return { err, warn }; }
  val(key, v) { return v.one === 0 ? '안 나옴' : v.one === 1 ? '반드시' : `${num(v.one)}${MT[split(key)[0]].boss ? '번' : '마리'}에 하나`; }
  say(key, v) { const [t, id] = split(key); return `${MT[t].name} Lv${MT[t].lv}: ${nameOf(id)} ${this.val(key, v)}`; }
  apply(map) { E.OWN.clear(); this.map = map; const by = new Map(); for (const [key, v] of map) { const [t, id] = split(key); if (!by.has(t)) by.set(t, new Map()); by.get(t).set(id, v.one); }
    for (const [t, M] of by) { const L = baseOf(t).filter(r => !r || !M.has(r[0])); for (const [id, one] of M) if (one > 0) L.push([id, 1 / one, 0, 0, 1, '', 1]); E.OWN.set(t, { L, X: (XDROP[t] || []).filter(r => !M.has(r[0])), M }); } }
  // for the page's encyclopedia: what a monster gives more (2: without fail), and what no longer (0). Never how often
  pub() { const o = {}; for (const [key, v] of this.map) { const [t, id] = split(key), p = baseP(t, id), was = p >= 1 ? 2 : p > 0 ? 1 : 0, is = this.given(id) ? 0 : v.one === 1 ? 2 : v.one > 0 ? 1 : 0; if (was !== is || is && isBook(id)) (o[t] = o[t] || {})[id] = is; } return o; }
  // ---- what the control room shows
  places() { const w = this.world(), Z = {}, open = new Set(); if (w) { for (const z of w.zones || []) if (Array.isArray(z.m) && !z.lk) for (const t of new Set(z.m)) { (Z[t] = Z[t] || []).push(z.n); open.add(t); } for (const b of w.bosses || []) open.add(b[0]); } return { Z, open, known: !!w }; }
  view() { const P = this.places(), srv = 'draen', t = this.now(), kills = {}; if (this.stats) { const { dayOf } = require('./stats'), d1 = dayOf(t); this.stats.flush && this.stats.flush(t); for (const r of this.stats.d.prepare('SELECT mob, SUM(n) n FROM kills_day WHERE day >= ? AND day < ? GROUP BY mob').all(d1 - 7, d1)) kills[r.mob] = r.n; }
    /* a boss with skills of its own (TECH) that stands in no world yet is not named */
    const mobs = MOBS.filter(k => !(GD.TECH || {})[k] || P.open.has(k)).map(k => { const T = MT[k], M = (E.OWN.get(k) || {}).M, ids = new Set(), L = []; for (const r of baseOf(k).concat(XDROP[k] || [])) if (r && gearOk(String(r[0]))) ids.add(r[0]); if (M) for (const id of M.keys()) ids.add(id); if (this.skc) for (const [id] of this.skc.auto[k] || []) ids.add(id);
      for (const id of ids) { const own = M && M.has(id), d = this.def(k + '|' + id).one, wl = weeklyLine(k, id); let one = own ? M.get(id) : d; if (!own && !d && isBook(id)) continue; if (!own && d > 1) { const r = wl || [id], mk = this.tune && keyOf(r, !!T.boss), bk = isBook(id), mul = (mk ? this.tune.mult(mk) : 1) * (bk && wl && this.skc ? this.skc.weekMul(id) : 1), fp = this.firstP(k, id), p = wl && this.weekly ? this.weekly.p(srv, bk ? [id, fp, ...wl.slice(2)] : wl, T, t, mul) : fp * mul; if (p > 0) one = Math.max(1, Math.round(1 / p)); } L.push([id, one, d, own ? 1 : 0, wl ? 1 : 0, this.auto(k + '|' + id) ? 1 : 0]); }
      return { k, n: T.name, lv: T.lv, boss: T.boss ? 1 : 0, z: P.Z[k] || [], open: !P.known || P.open.has(k) ? 1 : 0, kh: T.boss ? 0 : perHour(T), kw: kills[k] || 0, wk: T.boss ? (BOSS_HR[k] || []).length * 7 : 0, L }; }).sort((a, b) => a.lv - b.lv || a.n.localeCompare(b.n, 'ko'));
    const items = {}; for (const id in IT) if (gearOk(id)) items[id] = { n: IT[id].n, k: IT[id].k, wt: IT[id].wt || '', sv: IT[id].sv, cls: IT[id].cls || '', ...(isBook(id) ? { bk: 1, given: this.given(id) ? 1 : 0 } : {}) }; const pools = {}; for (const p in DPOOL) if (poolOk('@' + p)) pools['@' + p] = DPOOL[p].filter(i => IT[i]);
    return { rev: this.own.rev, often: OFTEN, max: MAXONE, mobs, items, pools, zones: P.known ? (this.world().zones || []).filter(z => (z.m || []).length && !z.lk).map(z => ({ n: z.n, lv: z.lv, hi: z.hi || z.lv })) : [] }; }
}
module.exports = { OwnDrop, baseOf, perHour };
