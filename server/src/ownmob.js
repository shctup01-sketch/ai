'use strict';
// 직접 지정: 몬스터의 능력치(kind mob)와 이름(kind mname). key = 몬스터. 값 = 숫자들 (F)
//   늘 처음 값(MT0, RAID0)에서 다시 얹는다. 값을 바꾸면 그 몬스터의 표를 새것으로 갈아 끼운다: 이미 나와 있는 몬스터는 태어날 때의 표(m.T)를 끝까지 쓰고, 다음에 나오는 것부터 새 값이다
//   이름으로 셈하는 것은 없다. 종을 가리키는 것은 모두 안쪽 번호(gid: 처음 이름이 같은 것끼리 하나)다
const E = require('./econ'), { GD, MT, ELEM } = E, { mrEv } = require('./wild'), { bossAt, BOSS_HR } = require('./bosstime'), { reband, band } = require('./weekly'), { might } = require('./ownitem');
const RAID = GD.RAID || (GD.RAID = {}), RESP = [3.3, 6];   /* wild.js: re x 3 x (0.8 ~ 1.4), and 6 seconds lying there */
const KEYS = Object.keys(MT).filter(t => MT[t].name && !/^(pet|f_)|^scare/.test(t)), isKey = new Set(KEYS), MT0 = {}, RAID0 = {};
for (const k of KEYS) MT0[k] = MT[k]; for (const k in RAID) RAID0[k] = RAID[k];
const N0 = {}; for (const k of KEYS) N0[k] = MT[k].name;
const EL0 = {}; for (const k of KEYS) EL0[k] = { elt: MT[k].elt, sil: MT[k].sil };
const TWIN = {}; for (const k of KEYS) (TWIN[N0[k]] = TWIN[N0[k]] || []).push(k);   /* the same creature under more than one number: one name */
const num = n => n.toLocaleString('en-US'), r1 = n => Math.round(n * 10) / 10, r2 = n => Math.round(n * 100) / 100;
// name, smallest, largest, step, unit
const F = { lv: ['레벨', 1, 100, 1], hp: ['체력', 1, 10000000, 1], rg: ['1초 회복', 0, 100000, 1], lo: ['공격력 가장 작은 값', 1, 20000, 1], hi: ['공격력 가장 큰 값', 1, 20000, 1], hit: ['명중', 0, 200, 1], ac: ['AC (낮을수록 단단해요)', -60, 10, 1], mr: ['마법 저항', 0, 150, 1],
  cd: ['공격 간격', 0.5, 10, 0.05, '초'], rng: ['공격 거리', 1, 12, 0.1, 'm'], mv: ['걷는 속도', 0.3, 8, 0.01, 'm/초'], ag: ['먼저 덤비는 거리', 0, 15, 0.1, 'm'], re: ['다시 나오는 시간', 10, 7200, 1, '초'], exp: ['경험치', 1, 1000000, 1], gp: ['루엔 줄 확률', 0, 100, 1, '%'], g0: ['루엔 가장 적은 값', 0, 100000, 1], g1: ['루엔 가장 많은 값', 0, 100000, 1] };
const FK = Object.keys(F), GLV = T => T.boss || T.lv > 40 ? 1 : T.lv <= 10 ? 0.6 : T.lv <= 20 ? 1 : T.lv <= 30 ? 1.4 : 1.8;
const fields = k => { const T = MT0[k]; return FK.filter(f => f === 'rg' ? RAID0[k] : f === 're' ? !BOSS_HR[k] && !T.ani /* an animal has its own time: wild.js FLOCK */ : T.ani ? !['lo', 'hi', 'hit', 'cd', 'rng', 'ag'].includes(f) : T.dragon ? f !== 'cd' && f !== 'rng' : true); };
// g0 is the least that is really given: never under 20 (econ.js goldRoll). The roll itself begins at C0, lower on the first levels; begin: where it begins with another g0
const C0 = {}, begin = (k, g0) => { const d = B[k].g0, c = C0[k]; return g0 < d ? g0 * c / d : g0 - d + c; };
const B = {}; for (const k of KEYS) { const T = MT0[k], R = RAID0[k], D = T.dmg, dm = R ? R.dm : 1, m = GLV(T), G = T.gd ? [T.gd[0], T.gd[1] / m, T.gd[2] / m] /* a coin of its own (region: mt) */ : T.boss && T.gc ? [1, 250, 400] : GD.GOLDR[T.gc] || [0, 0, 0], all = { lv: T.lv, hp: R ? R.hp : T.hp, rg: R && R.rg, lo: (D[0] + D[2]) * dm, hi: (D[0] * D[1] + D[2]) * dm, hit: T.hitB, ac: T.ac, mr: T.mr, cd: 1.95, rng: T.rng ? 7 : 1.5, mv: r2(T.pace), ag: T.aggro, re: Math.round(T.re * RESP[0] + RESP[1]), exp: Math.round(T.exp * (T.tank || 1)), gp: Math.round(G[0] * 100), g0: G[1] && Math.max(T.boss ? 1 : 20, C0[k] = Math.round(G[1] * m)), g1: Math.round(G[2] * m) };
  C0[k] = C0[k] || 0; const v = B[k] = {}; for (const f of fields(k)) v[f] = all[f]; }
const lim = (k, f) => { let [, a, b] = F[f]; const d = B[k][f], at = MT0[k].at; if (f === 'cd' && at) a = Math.max(a, r2(Math.ceil(at[1] / 50 - 1e-9) * 0.05));   /* no blow before the last one is over */ return [Math.min(a, d), Math.max(b, d)]; };
// the mean of econ.js goldRoll: s + (h - s) x u^p, never under f. It leans to the small side, a boss's to the large
const goldAvg = (v, k) => { const f = v.g0 || 0, h = v.g1 || 0, s = begin(k, f), p = MT0[k].boss ? 0.7 : 2.2; if (!(v.gp > 0)) return 0; if (h <= f) return v.gp / 100 * f; const u = Math.pow((f - s) / (h - s), 1 / p); return v.gp / 100 * (s + (h - s) / (p + 1) + (f - s) * u - (h - s) * Math.pow(u, p + 1) / (p + 1)); };
const nameNow = k => MT[k].name;

// ---- both kinds into the game's own tables
const ST = { v: new Map(), n: new Map(), e: new Map(), mk: new Map() };
function build(k, v) { const T0 = MT0[k], D = B[k], T = Object.assign({}, T0), ch = f => v[f] !== undefined && v[f] !== D[f]; Object.defineProperty(T, 'gid', { value: T0.gid }); Object.defineProperty(T, 'tid', { value: T0.tid });
  T.lv0 = T0.lv; T.lv = v.lv; if (!RAID0[k] && ch('hp')) T.hp = v.hp; if (ch('lo') || ch('hi')) T.dmg = [1, v.hi - v.lo + 1, v.lo - 1]; if (ch('hit')) T.hitB = v.hit; if (ch('ac')) T.ac = v.ac; if (ch('mr')) T.mr = v.mr; if (ch('cd')) T.cdm = v.cd / D.cd; if (ch('rng')) T.rg = v.rng; if (ch('mv')) T.pace = v.mv;
  if (ch('ag')) { T.aggro = v.ag; if (v.ag > 0) { T.ag0 = v.ag; T.calm = 0; } } if (ch('re')) T.re = (v.re - RESP[1]) / RESP[0]; if (ch('exp')) T.exp = v.exp / (T0.tank || 1); if (ch('gp') || ch('g0') || ch('g1') || GLV(T) !== GLV(T0)) T.gd = [v.gp / 100, begin(k, v.g0), v.g1, Math.max(GD.GOLDMAX * GLV(T0), v.g1), GLV(T0), v.g0]; return T; }
const raidOf = (k, v) => { const R = RAID0[k], D = B[k]; return R && Object.assign({}, R, { hp: v.hp, rg: v.rg }, v.lo !== D.lo || v.hi !== D.hi ? { dm: 1 } : {}); };
function put(mob) { for (const k of KEYS) { const v = ST.v.get(k), s = v ? JSON.stringify(v) : '', was = ST.mk.get(k) || ''; if (s !== was) { ST.mk.set(k, s); MT[k] = v ? build(k, v) : MT0[k]; if (RAID0[k]) RAID[k] = v ? raidOf(k, v) : RAID0[k]; } } for (const k of KEYS) { const h = TWIN[N0[k]][0], e = ST.e.get(h) || EL0[k]; MT[k].name = ST.n.get(h) || N0[k]; MT[k].elt = e.elt; MT[k].sil = e.sil; } if (mob) reband(); }

// ---- what the numbers mean: heroes of the monster's level in the usual gear of that level, plain blows alone
const mix = [['k', '기사'], ['r', '레인저'], ['d', '드루이드'], ['m', '마법사']], WAIT = 4.5;   /* walking from one to the next */
function versus(k, v, lv) { const T0 = MT0[k], R = RAID0[k], foe = { lv: v.lv, ac: v.ac, mr: v.mr, hitB: v.hit || 0, lo: v.lo || 0, hi: v.hi || 0, cd: v.cd || 2.65, magic: T0.rng === 2, ani: T0.ani, elt: MT[k].elt, sil: MT[k].sil }; const o = mix.map(([c]) => [c, ...[[0, 0], [7, 4]].flatMap(en => { const q = might(c, lv, en, foe, mrEv); const net = q.dps - (R ? v.rg : 0); return [net > 0 ? r1(v.hp / net) : -1, T0.ani ? 0 : r1(q.taken), q.hp]; })]);
  const r = { lv, c: o }; if (R) { r.n = R.n; r.min = R.min; r.sec = R.n * R.c > v.rg ? Math.round(v.hp / (R.n * R.c - v.rg)) : -1; r.enr = R.enr; } else { const t = o.reduce((s, x) => s + x[1], 0) / o.length, kh = 3600 / (t + WAIT); r.kh = Math.round(kh); r.xh = Math.round(kh * v.exp); r.gh = Math.round(kh * goldAvg(v, k)); } return r; }
const means = (k, v) => { const D = B[k], lv = Math.min(100, v.lv), a = versus(k, v, lv), b = versus(k, D, D.lv); if (!RAID0[k]) { a.xp = b.xh ? Math.round(a.xh / b.xh * 100) : a.xh ? -1 : 100; a.gp = b.gh ? Math.round(a.gh / b.gh * 100) : a.gh ? -1 : 100; } return a; };

class OwnMob {
  constructor({ skc, world, stats, now } = {}) { this.name = '몬스터 능력치'; this.skc = skc || null; this.world = world || (() => null); this.stats = stats || null; this.now = now || Date.now; }
  has(k) { return isKey.has(k); }
  def(k) { return Object.assign({}, B[k]); }
  // a line kept from before: the least 루엔 was written as where the roll begins, an animal had a time to come back. As it would be written now.
  // Where the owner had changed anything else of its 루엔 the least stays as it was: raised, it could pass the most (and the whole line be dropped), and the monster would give more than it did
  up(k, v, d) { if (!isKey.has(k) || !v || !d) return; if (d.g0 === C0[k] && d.g0 !== B[k].g0) { if (v.g0 === d.g0 && v.g1 === d.g1 && v.gp === d.gp && GLV(v) === GLV(d)) v.g0 = B[k].g0; d.g0 = B[k].g0; } if (MT0[k].ani) { delete v.re; delete d.re; } }
  norm(k, v, kept) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}, D = B[k];
    for (const f of fields(k)) { let n = v[f] === undefined && kept ? D[f] : v[f]; const [a, b] = lim(k, f), s = F[f][3]; if (typeof n !== 'number' || !(n >= a && n <= b)) return null; if (n !== D[f]) { const q = Math.round(n / s); if (Math.abs(q * s - n) > 1e-6) return null; n = s === 1 ? q : r2(q * s); } o[f] = n; }
    return o.lo > o.hi || o.g0 > o.g1 || o.gp > 0 && !(o.g1 > 0) ? null : o; }
  // ch: [{ key, was, v, back }]
  check(next, ch) { const warn = []; for (const c of ch) { if (c.back) continue; const k = c.key, v = c.v, D = B[k], nm = `${nameNow(k)}(Lv${v.lv})`, g = goldAvg(v, k), g0 = goldAvg(D, k), R = RAID0[k];
      if (v.exp > D.exp * 2) warn.push(D.exp > 0 ? `${nm}: 경험치가 처음의 ${r1(v.exp / D.exp)}배예요. (${num(D.exp)} → ${num(v.exp)})` : `${nm}: 처음에는 경험치를 주지 않던 몬스터예요.`); if (g > g0 * 2) warn.push(g0 > 0 ? `${nm}: 루엔이 처음의 ${r1(g / g0)}배예요.` : `${nm}: 처음에는 루엔을 주지 않던 몬스터예요.`);
      if (v.lv !== c.was.lv) { const a = band(c.was.lv), b = band(v.lv), z = E.GD.DROP[k] && E.GD.DROP[k][2].some(r => r[5] === 'Z' || r[5] === 'D'); if (z && a !== b) warn.push(`${nameNow(k)}: 레벨 구간이 Lv${a * 10 + 1}~${a * 10 + 10}에서 Lv${b * 10 + 1}~${b * 10 + 10}으로 옮겨져, 강화 주문서도 새 구간의 몫에서 나와요.`);
        if (this.skc) { const x = this.skc.booksAt(k, c.was.lv), y = this.skc.booksAt(k, v.lv), out = x.filter(i => !y.includes(i)), into = y.filter(i => !x.includes(i)), say = L => L.slice(0, 4).join(', ') + (L.length > 4 ? ` 등 ${L.length}권` : ''); if (out.length || into.length) warn.push(`${nameNow(k)}: 레벨로 정해지는 스킬북이 달라져요.${out.length ? ' 안 나옴: ' + say(out) + '.' : ''}${into.length ? ' 새로 나옴: ' + say(into) + '.' : ''}`); } }
      if (R && (v.hp !== D.hp || v.rg !== D.rg)) { const s = R.n * R.c - v.rg > 0 ? v.hp / (R.n * R.c - v.rg) : Infinity; if (s > R.enr) warn.push(`${nm}: 권장 인원 ${R.n}명이 쉬지 않고 쳐도 ${s === Infinity ? '회복이 더 빨라 잡을 수 없어요' : `약 ${Math.round(s / 60)}분이 걸려, ${R.enr / 60}분 뒤의 광폭화 전에 못 잡아요`}.`); } }
    return { err: [], warn }; }
  info(ch) { return { eff: ch.slice(0, 12).map(c => [c.key, means(c.key, c.was), means(c.key, c.v)]) }; }
  part(k, v, w) { const D = B[k], L = []; if (v.lo !== undefined && (v.lo !== D.lo || v.hi !== D.hi)) L.push(`공격력 ${num(w.lo)}~${num(w.hi)}`); if (v.g0 !== D.g0 || v.g1 !== D.g1) L.push(`루엔 ${num(w.g0)}~${num(w.g1)}`); for (const f of fields(k)) if (!['lo', 'hi', 'g0', 'g1'].includes(f) && v[f] !== D[f]) L.push(`${F[f][0].replace(/ \(.*/, '')} ${num(w[f])}${F[f][4] || ''}`); return L.join(', '); }
  val(k, v) { return this.part(k, v, v) || '처음 값'; }
  first(k, v) { return this.part(k, v, B[k]) || '지금과 같아요'; }
  say(k, v) { return `${nameNow(k)}: ${this.val(k, v)}`; }
  apply(map) { ST.v = map; put(1); if (this.skc) this.skc.autos(); }
  pub() { const o = {}; for (const [k, v] of ST.v) { o[k] = Object.assign({}, v); if (RAID0[k]) o[k].dm = RAID[k].dm; if (MT[k].gd) o[k].gd = MT[k].gd; } return o; }
  view() { const w = this.world(), Z = {}, open = new Set(), kills = {}, t = this.now(); if (w) { for (const z of w.zones || []) if (Array.isArray(z.m) && !z.lk) for (const q of new Set(z.m)) { (Z[q] = Z[q] || []).push(z.n); open.add(q); } for (const b of w.bosses || []) open.add(b[0]); for (const f of w.fauna || []) open.add(f[0]); }
    if (this.stats) { const { dayOf } = require('./stats'), d1 = dayOf(t); this.stats.flush && this.stats.flush(t); for (const r of this.stats.d.prepare('SELECT mob, SUM(n) n FROM kills_day WHERE day >= ? AND day < ? GROUP BY mob').all(d1 - 7, d1)) kills[r.mob] = r.n; }
    /* a boss with skills of its own (TECH) that stands in no world yet is not named */
    const mobs = KEYS.filter(k => !(GD.TECH || {})[k] || open.has(k)).map(k => { const T = MT0[k], v = this.own.cur('mob', k), L = {}; for (const f of fields(k)) { const a = lim(k, f); if (a[0] !== F[f][1] || a[1] !== F[f][2]) L[f] = a; } return { k, n: nameNow(k), n0: N0[k], kind: T.boss ? 'boss' : T.ani ? 'ani' : 'mob', el: T.elite && !T.boss ? 1 : 0, open: !w || open.has(k) ? 1 : 0, z: Z[k] || [], kw: kills[k] || 0, f: fields(k), v, d: B[k], lim: L, m: means(k, v), rd: RAID0[k] ? 1 : 0, hr: BOSS_HR[k] ? BOSS_HR[k].length : 0, tw: TWIN[N0[k]].length }; }).sort((a, b) => a.v.lv - b.v.lv || a.n.localeCompare(b.n, 'ko'));
    return { rev: this.own.rev, F, mix, mobs, zones: w ? (w.zones || []).filter(z => (z.m || []).length && !z.lk).map(z => ({ n: z.n, lv: z.lv, hi: z.hi || z.lv })) : [] }; }
}

const { nameOk, NAMEMAX } = require('./ownname'), HEAD = KEYS.filter(k => TWIN[N0[k]][0] === k);
class OwnMobName {
  constructor({ world } = {}) { this.name = '몬스터 이름'; this.world = world || (() => null); }
  has(k) { return isKey.has(k) && TWIN[N0[k]][0] === k; }
  def(k) { return { n: N0[k] }; }
  norm(k, v) { const n = v && typeof v === 'object' ? nameOk(v.n) : null; return n ? { n } : null; }
  check(next, ch) { const err = []; for (const c of ch) { if (/^정예 /.test(c.v.n)) err.push('「정예」로 시작하는 이름은 정예 몬스터에게 저절로 붙어요. 다른 이름을 적어 주세요.'); for (const q of HEAD) if (q !== c.key && next(q).n === c.v.n) { err.push(`이미 쓰는 이름이에요: 「${c.v.n}」 (Lv${MT[q].lv} 몬스터${N0[q] !== c.v.n ? ', 처음 이름 ' + N0[q] : ''})`); break; } } return { err, warn: [] }; }
  val(k, v) { return `「${v.n}」`; }
  say(k, v) { return `${N0[k]}: 이름 「${v.n}」`; }
  first(k) { return `「${N0[k]}」`; }
  apply(map) { ST.n = new Map([...map].map(([k, v]) => [k, v.n])); put(0); }
  pub() { const o = {}; for (const [k, n] of ST.n) for (const q of TWIN[N0[k]]) o[q] = n; return o; }
  view() { const mobs = {}, w = this.world(), there = new Set(((w || {}).bosses || []).map(b => b[0])); for (const k of HEAD) for (const q of TWIN[N0[k]]) if (!(w && (GD.TECH || {})[q] && !there.has(q)))   /* as with its numbers (OwnMob.view) */ mobs[q] = { h: k, n: MT[k].name, d: N0[k] }; return { rev: this.own.rev, max: NAMEMAX, mobs }; }
}
// ---- 속성: of every creature (elt 0 무 · 1 불 · 2 물 · 3 바람 · 4 땅, sil 1: weak to silver) and, under the key RULE, the four numbers they go by (element.js N). Those of one name have one element
const RULE = '#', EF = { up: ['이기는 속성 피해', 0, 100], down: ['지는 속성 피해 감소', 0, 90], sil: ['은 무기의 피해', 0, 100], def: ['속성 방어 한 단계', 0, 45] };
class OwnElem {
  constructor() { this.name = '속성'; }
  has(k) { return k === RULE || isKey.has(k) && TWIN[N0[k]][0] === k; }
  def(k) { return Object.assign({}, k === RULE ? ELEM.N0 : EL0[k]); }
  norm(k, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}, L = k === RULE ? EF : { elt: ['', 0, 4], sil: ['', 0, 1] }; for (const f in L) { const n = v[f]; if (!Number.isInteger(n) || n < L[f][1] || n > L[f][2]) return null; o[f] = n; } return o; }
  check() { return { err: [], warn: [] }; }
  val(k, v) { return k === RULE ? `이기는 속성 +${v.up}%, 지는 속성 −${v.down}%, 은 무기 +${v.sil}%, 속성 방어 한 단계 −${v.def}%` : ELEM.NAME[v.elt] + (v.sil ? ', 은에 약함' : ''); }
  say(k, v) { return `${k === RULE ? '속성 규칙' : MT[k].name + ' 속성'}: ${this.val(k, v)}`; }
  first(k) { return this.val(k, this.def(k)); }
  apply(map) { ST.e = new Map([...map].filter(([k]) => k !== RULE)); ELEM.set(map.get(RULE)); put(0); }
  pub() { const m = {}; for (const [h, e] of ST.e) for (const q of TWIN[N0[h]]) m[q] = [e.elt, e.sil]; return { n: Object.assign({}, ELEM.N), m }; }
  view() { const mobs = {}; for (const h of HEAD) for (const q of TWIN[N0[h]]) mobs[q] = { h, v: this.own.cur('elem', h), d: this.def(h) }; return { rev: this.own.rev, key: RULE, F: EF, names: ELEM.NAME, beats: ELEM.BEATS, n: this.own.cur('elem', RULE), n0: this.def(RULE), mobs }; }
}
module.exports = { OwnMob, OwnMobName, OwnElem, B, N0, KEYS, F, fields, means };
