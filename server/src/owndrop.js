'use strict';
// 직접 지정: 어느 몬스터가 무엇을 몇 마리에 하나 주는가. 장비, 스킬북, 재료, 물약, 주문서, 묶음, 루엔 주머니까지 떨어질 수 있는 모든 것.
//   key = 몬스터|물건 (또는 몬스터|@묶음, 몬스터|$), 값 = { one: N } (0: 안 준다, 1: 반드시), 쌓이는 것은 { one: N, n: [적게, 많게] } (한 번에 몇 개, 없으면 하나씩).
//   정한 줄은 주간 자동 조정과 묶음 배율을 받지 않는다. 전체 드랍 이벤트와 드랍 버프는 다른 줄과 같다.
//   스킬북: 정하지 않은 줄은 스킬 등급의 확률(skillcfg.js), 정한 줄은 정한 숫자 그대로. 기본 제공 스킬의 책은 나오지 않는다.
//   표를 함께 쓰는 몬스터가 있어, 바꾼 몬스터는 제 표를 따로 갖는다(econ.OWN).
const { keyOf } = require('./tune');
const E = require('./econ'), { GD, IT, MT, GEARK } = E, DROP = GD.DROP || {}, BOSSDROP = GD.BOSSDROP || {}, XDROP = GD.XDROP || {}, DPOOL = GD.DPOOL || {};
const { BOSS_HR } = require('./bosstime'), MAXONE = 10000000, OFTEN = 100, DAY = 86400e3;
const baseOf = t => BOSSDROP[t] || (DROP[t] || DROP[(MT[t] || {}).drop] || DROP.w01 || [0, 0, []])[2];
// what can be set: every monster that is fought and the animals of the field. Not what is called or put up
const MOBS = Object.keys(MT).filter(t => MT[t].name && !/^(pet|f_)|^scare/.test(t));
const TEST = new Set(['bl_test', 'sw_thunder', ...(GD.HOLD || [])]);   /* for trying things out, never handed out (tools/drops/build.py TEST), and what is kept back for now (index.html HOLD) */
const isBook = id => Object.prototype.hasOwnProperty.call(IT, id) && /^bk_/.test(id) && IT[id].use === 'learn';
/* lines of the tables that are no single thing: [name, one of these] */
const ODD = { $: ['루엔 주머니', []], '@s': ['귀환 · 순간이동 주문서 가운데 하나', ['tp_home', 'tp_rand']], '@z': ['축복 · 신성한 갑옷 주문서 가운데 하나', ['bless', 'holy']] }, isOdd = id => Object.prototype.hasOwnProperty.call(ODD, id);
/* the free pixie of a new hero, and the compasses of the dungeons of the old land, that lead nowhere now */
const OFF = id => id === 'pixie1' || /^(cp_|cmp_)/.test(id), CASH = id => /^(c_|pet_)/.test(id);
const isMob = new Set(MOBS), poolOk = id => id[0] === '@' && Array.isArray(DPOOL[id.slice(1)]) && GEARK(id), gearOk = id => isOdd(id) || (id[0] === '@' ? poolOk(id) : Object.prototype.hasOwnProperty.call(IT, id) && !!IT[id].n && !TEST.has(id) && !OFF(id) && (!!GEARK(id) || isBook(id) || !!IT[id].st));
/* what comes several at a time: what lies in one heap in the bag. NMAX: the most at once */
const heap = id => !isOdd(id) && id[0] !== '@' && !!IT[id].st && !isBook(id), NMAX = 100, ONE1 = [1, 1], one1 = n => !n || n[0] === 1 && n[1] === 1;
const baseN = (t, id) => { const r = baseOf(t).find(r => r && r[0] === id) || (XDROP[t] || []).filter(r => r[0] === id).map(r => [id, 0, r[2] || 1, r[2] || 1])[0]; return r && r[2] ? [r[2], r[3] || r[2]] : ONE1; };
// where the control room shows a thing: [kind, the row under it]
const catOf = id => { if (id === '$') return ['etc', '']; if (id === '@s' || id === '@z') return ['scr', '']; if (id[0] === '@') return ['pool', id[1]]; const i = IT[id], k = i.k; if (isBook(id)) return ['book', i.dj || i.job === 'd' ? 'druid' : i.cls || '']; if (k === 'wpn') return ['wpn', i.wt || '']; if (/^(neck|ear|ring|belt)$/.test(k)) return ['acc', k];
  if (k === 'mat') return ['mat', /^m_(shard|mstone|hstone)$/.test(id) ? 'stone' : /^[it]_/.test(id) ? 'made' : 'raw']; if (k !== 'use') return ['arm', k]; return [i.ar ? 'arr' : /^(hp\d|p[chwsm])$/.test(id) ? 'pot' : /^(scr[WA]|tp_|bless$|holy$)/.test(id) ? 'scr' : 'etc', '']; };
/* every single thing of the game there is to hand out, as the control room shows it (names and prices of now) */
const things = () => { const o = {}; for (const id in IT) if (gearOk(id)) o[id] = { n: IT[id].n, k: IT[id].k, wt: IT[id].wt || '', sv: IT[id].sv, cls: IT[id].cls || '', c: catOf(id), ...(heap(id) ? { st: 1 } : {}), ...(CASH(id) ? { cash: 1 } : {}), ...(isBook(id) ? { bk: 1 } : {}) }; return o; };
const split = key => { const i = key.indexOf('|'); return [key.slice(0, i), key.slice(i + 1)]; };
const baseP = (t, id) => { let p = 0; for (const r of baseOf(t)) if (r && r[0] === id) p += r[1]; for (const r of XDROP[t] || []) if (r[0] === id) p += r[1]; return p; };
const weeklyLine = (t, id) => baseOf(t).find(r => r && r[0] === id && r[5]) || null;
const nameOf = id => isOdd(id) ? ODD[id][0] : id[0] === '@' ? ({ w: '무기', a: '방어구', r: '장신구' }[id[1]] || '모든 장비') + ' 묶음 ' + id.slice(2) : IT[id].n, num = n => n.toLocaleString('en-US');
/* what must not pour out: gear, books, 강화 주문서, and a heap worth much at the shop */
const dear = (id, n) => id !== '$' && (id[0] === '@' ? !isOdd(id) : !heap(id) || /^scr[WA]$/.test(id) || CASH(id) || (IT[id].sv || 0) * ((n || ONE1)[0] + (n || ONE1)[1]) / 2 >= 200);
// about how many of one kind a hero of its level fells in an hour (자동 전투로 잰 12-30 값에 맞춘 어림)
const perHour = T => Math.round(3600 / (Math.max(1, T.hp) / (6 + 0.23 * T.lv + Math.pow(Math.max(0, T.lv - 25), 1.6) * 0.12) + 4.5));

class OwnDrop {
  constructor({ tune, weekly, world, stats, now, skc } = {}) { this.name = '몬스터 드랍'; this.skc = skc || null; this.tune = tune || null; this.weekly = weekly || null; this.world = world || (() => null); this.stats = stats || null; this.now = now || Date.now; }
  has(key) { const [t, id] = split(key); return isMob.has(t) && gearOk(id) && !(id === '$' && MT[t].ani); }   /* an animal carries no 루엔 */
  // the chance of a line nobody set: of a book it is that of its skill's grade (0: a given skill), or of its automatic place
  firstP(t, id) { const K = this.skc, p = baseP(t, id); if (!K || !isBook(id)) return p; if (p > 0) { const g = K.chance(id, !!MT[t].boss); return g < 0 ? p : g; } const a = (K.auto[t] || []).find(a => a[0] === id); return a ? a[1] : 0; }
  /* a book of the list of the week (lbook.js): no line of a monster gives it */
  far(id) { return !!this.skc && this.skc.far.has(id); }
  given(id) { return isBook(id) && !!this.skc && this.skc.chance(id, false) === 0; }
  def(key) { const [t, id] = split(key), p = this.firstP(t, id), n = heap(id) ? baseN(t, id) : ONE1; return p > 0 ? { one: Math.max(1, Math.round(1 / p)), ...(one1(n) ? {} : { n }) } : { one: 0 }; }
  /* a line of the week, or one that a multiplier of its kind moves: set to the very number of the table it is still set, for it no longer follows them */
  auto(key) { const [t, id] = split(key), w = weeklyLine(t, id); return this.def(key).one > 0 && (!!w || id[0] !== '@' && !!keyOf([id], !!MT[t].boss)); }
  norm(key, v) { const o = v && typeof v === 'object' ? v.one : NaN; if (!(Number.isInteger(o) && o >= 0 && o <= MAXONE)) return null; const n = v.n; if (n === undefined) return { one: o };
    if (!heap(split(key)[1]) || !Array.isArray(n) || n.length !== 2 || !n.every(Number.isInteger) || n[0] < 1 || n[1] < n[0] || n[1] > NMAX) return null; return o && !one1(n) ? { one: o, n: [n[0], n[1]] } : { one: o }; }
  /* a book that comes another way cannot be given by hand: why, in a few words ('' when it can) */
  barred(key, v) { const id = split(key)[1]; return !(v.one > 0) ? '' : this.far(id) ? '전설 기술서 화면에서 정하는 책이에요' : this.given(id) ? '기본 제공 스킬이라 책이 나오지 않아요' : ''; }
  check(next, ch) { const err = [], warn = []; for (const c of ch) { const [t, id] = split(c.key); if (c.v.one > 0 && !c.back && this.far(id)) err.push(`${nameOf(id)}: 전설 기술서 목록에 있는 책이에요. 한 주에 정해진 권수만 나오고, 나오는 몬스터는 전설 기술서 화면에서 정해요.`); else if (c.v.one > 0 && !c.back && this.given(id)) err.push(`${nameOf(id)}: 기본 제공 스킬이라 책이 나오지 않아요. 스킬 화면에서 먼저 바꿔 주세요.`); if (c.v.one > 0 && !c.back && CASH(id)) warn.push(`${MT[t].name} · ${nameOf(id)}: 캐시 상점 물건이에요. 몬스터가 주면 캐시 상점에서 살 까닭이 줄어요.`); if (!MT[t].boss && c.v.one > 0 && c.v.one < (dear(id, c.v.n) ? OFTEN : id === '$' ? 5 : 0) && !c.back) warn.push(`Lv${MT[t].lv} ${MT[t].name} · ${nameOf(id)}: ${c.v.one === 1 ? '잡을 때마다' : num(c.v.one) + '마리에 하나'}. 아주 자주 나와요.`); } return { err, warn }; }
  val(key, v) { return v.one === 0 ? '안 나옴' : (v.one === 1 ? '반드시' : `${num(v.one)}${MT[split(key)[0]].boss ? '번' : '마리'}에 하나`) + (one1(v.n) ? '' : `, 한 번에 ${v.n[0] === v.n[1] ? v.n[0] : v.n.join('~')}개`); }
  say(key, v) { const [t, id] = split(key); return `${MT[t].name} Lv${MT[t].lv}: ${nameOf(id)} ${this.val(key, v)}`; }
  apply(map) { E.OWN.clear(); this.map = map; const by = new Map(); for (const [key, v] of map) { const [t, id] = split(key); if (!by.has(t)) by.set(t, new Map()); by.get(t).set(id, v); }
    for (const [t, M] of by) { const L = baseOf(t).filter(r => !r || !M.has(r[0])); for (const [id, v] of M) if (v.one > 0) { const n = id === '$' ? (n => one1(n) ? [8, 12] : n)(baseN(t, id)) : one1(v.n) ? [0, 0] : v.n; L.push([id, 1 / v.one, n[0], n[1], 1, '', 1, id === 'scrW' || id === 'scrA' ? 1 : 0]); }   /* the last: an 강화 주문서, that one ten levels above does not get */
      E.OWN.set(t, { L, X: (XDROP[t] || []).filter(r => !M.has(r[0])), M: new Map([...M].map(([id, v]) => [id, v.one])), N: new Map([...M].map(([id, v]) => [id, v.n || ONE1])) }); } }
  // for the page's encyclopedia: what a monster gives more (2: without fail; [2, 1, 3]: one to three of them), and what no longer (0). Never how often
  pub() { const o = {}; for (const [key, v] of this.map) { const [t, id] = split(key), p = baseP(t, id), was = p >= 1 ? 2 : p > 0 ? 1 : 0, is = this.given(id) ? 0 : v.one === 1 ? 2 : v.one > 0 ? 1 : 0, nn = is && heap(id) && String(v.n || ONE1) !== String(baseN(t, id)); if (was !== is || nn || is && isBook(id)) (o[t] = o[t] || {})[id] = is && !one1(v.n) ? [is, ...v.n] : is; } return o; }
  // ---- what the control room shows
  places() { const w = this.world(), Z = {}, open = new Set(); if (w) { for (const z of w.zones || []) if (Array.isArray(z.m) && !z.lk) for (const t of new Set(z.m)) { (Z[t] = Z[t] || []).push(z.n); open.add(t); } for (const b of w.bosses || []) open.add(b[0]); for (const [t] of w.fauna || []) if (!open.has(t)) { open.add(t); Z[t] = ['들판 곳곳']; } } return { Z, open, known: !!w }; }
  view() { const P = this.places(), srv = 'draen', t = this.now(), kills = {}; if (this.stats) { const { dayOf } = require('./stats'), d1 = dayOf(t); this.stats.flush && this.stats.flush(t); for (const r of this.stats.d.prepare('SELECT mob, SUM(n) n FROM kills_day WHERE day >= ? AND day < ? GROUP BY mob').all(d1 - 7, d1)) kills[r.mob] = r.n; }
    /* a boss with skills of its own (TECH) that stands in no world yet is not named */
    const mobs = MOBS.filter(k => !(GD.TECH || {})[k] || P.open.has(k)).map(k => { const T = MT[k], M = (E.OWN.get(k) || {}).M, ids = new Set(), L = []; for (const r of baseOf(k).concat(XDROP[k] || [])) if (r && gearOk(String(r[0]))) ids.add(r[0]); if (M) for (const id of M.keys()) ids.add(id); if (this.skc) for (const [id] of this.skc.auto[k] || []) ids.add(id);
      for (const id of ids) { const own = M && M.has(id), d0 = this.def(k + '|' + id), d = d0.one, wl = weeklyLine(k, id); let one = own ? M.get(id) : d; if (!own && !d && isBook(id)) continue; if (!own && d > 1) { const r = wl || [id], mk = this.tune && keyOf(r, !!T.boss), bk = isBook(id), mul = (mk ? this.tune.mult(mk) : 1) * (bk && wl && this.skc ? this.skc.weekMul(id) : 1), fp = this.firstP(k, id), p = wl && this.weekly ? this.weekly.p(srv, bk ? [id, fp, ...wl.slice(2)] : wl, T, t, mul) : fp * mul; if (p > 0) one = Math.max(1, Math.round(1 / p)); } L.push([id, one, d, own ? 1 : 0, wl ? 1 : 0, this.auto(k + '|' + id) ? 1 : 0, own ? E.OWN.get(k).N.get(id) : d0.n || ONE1, d0.n || ONE1]); }
      return { k, n: T.name, lv: T.lv, boss: T.boss ? 1 : 0, ani: T.ani ? 1 : 0, z: P.Z[k] || [], open: !P.known || P.open.has(k) ? 1 : 0, kh: T.boss ? 0 : perHour(T), kw: kills[k] || 0, wk: T.boss ? (BOSS_HR[k] || []).length * 7 : 0, L }; }).sort((a, b) => a.lv - b.lv || a.n.localeCompare(b.n, 'ko'));
    const items = things(); for (const id in items) if (isBook(id)) { items[id].given = this.given(id) ? 1 : 0; if (this.far(id)) items[id].far = 1; }
    /* the lines that are no single thing stand among the items too, each worth what its things are on the average */
    const pools = {}, mid = L => L.length ? L.reduce((a, i) => a + (IT[i].sv || 0), 0) / L.length : 0; for (const p in DPOOL) if (poolOk('@' + p)) pools['@' + p] = DPOOL[p].filter(i => IT[i] && IT[i].n); for (const p in ODD) pools[p] = ODD[p][1]; for (const p in pools) items[p] = { n: nameOf(p), k: 'pool', wt: '', cls: '', sv: mid(pools[p]), c: catOf(p) };
    return { rev: this.own.rev, often: OFTEN, max: MAXONE, nmax: NMAX, mobs, items, pools, zones: P.known ? (this.world().zones || []).filter(z => (z.m || []).length && !z.lk).map(z => ({ n: z.n, lv: z.lv, hi: z.hi || z.lv })) : [] }; }
}
module.exports = { OwnDrop, baseOf, perHour, nameOf, things };
