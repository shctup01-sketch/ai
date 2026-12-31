'use strict';
// 직접 지정: 장비와 세트의 능력치. key = 장비, 또는 set:세트. 값 = 숫자들 (F, 0인 옵션은 적지 않는다) 과 who (입을 수 있는 직업: k 기사 r 레인저 d 드루이드 m 마법사)
//   늘 처음 값(GD.GR, GD.SETS)에서 다시 얹는다. 이미 가진 같은 장비도 함께 바뀐다. 강화 단계는 물건마다 따로라 그대로다.
const E = require('./econ'), { GD, IT, MT, ELEM, canWear } = E, { LV } = require('./ownshop'), GR = GD.GR || {}, KIT = GD.KIT || {};
const TEST = new Set(['bl_test', 'sw_thunder']);   /* for trying things out, never handed out */
// name, smallest, largest, unit
const F = { lo: ['공격력 가장 작은 값', 1, 300], hi: ['공격력 가장 큰 값', 1, 300], hit: ['명중', -20, 60], add: ['추가 대미지', 0, 100], ac: ['AC', 0, 30], mrE: ['강화 1당 마법 저항', 0, 10], prP: ['터질 확률', 0, 100, '%'], prV: ['터질 때의 값', 0, 1000],
  safe: ['안전 강화', 0, 10], w: ['무게', 0, 2000], lv: ['착용 레벨', 0, E.LV_CAP], sil: ['은 무기', 0, 1] };
const O = { str: ['힘', 0, 20], dex: ['민첩', 0, 20], con: ['체력(CON)', 0, 20], int: ['지능', 0, 20], wis: ['정신', 0, 20], all: ['모든 능력치', 0, 10], hp: ['HP', 0, 3000], mp: ['MP', 0, 3000], hpr: ['HP 회복', 0, 100], mpr: ['MP 회복', 0, 100],
  mr: ['마법 저항', 0, 100], ev: ['회피', 0, 40], dr: ['대미지 감소', 0, 50], oac: ['옵션 AC', 0, 30], ohit: ['옵션 명중', 0, 60], dmg: ['옵션 추가 대미지', 0, 100], crit: ['치명', 0, 50, '%'], sp: ['주문력', 0, 50], ls: ['흡혈', 0, 20, '%'],
  mv: ['이동 속도', 0, 30, '%'], wc: ['소지 무게', 0, 5000], reach: ['공격 거리', 0, 5], back: ['뒤에서 공격 피해', 0, 200, '%'], multi: ['한 번 더 쏠 확률', 0, 100, '%'], mpls: ['주문 피해의 MP 흡수', 0, 30, '%'], fire: ['화염 마법 피해', 0, 200, '%'],
  ud: ['은에 약한 몬스터에게 주는 피해', 0, 200, '%'], udr: ['은에 약한 몬스터에게 받는 피해 감소', 0, 75, '%'], ef: ['불 속성 방어', 0, 2, '단계'], ew: ['물 속성 방어', 0, 2, '단계'], ea: ['바람 속성 방어', 0, 2, '단계'], ee: ['땅 속성 방어', 0, 2, '단계'], cf: ['제작 수수료 할인', 0, 30, '%'] };
const RAW = { oac: 'ac', ohit: 'hit' }, OK = Object.keys(O), raw = k => RAW[k] || k, PRN = { drain: 'HP 흡수', hit: '추가 피해', poison: '중독 (초당)', chain: '연쇄 대상 수', stun: '기절 (초)', slow: '둔화 (초)' }, PRMAX = { drain: 500, hit: 1000, poison: 200, chain: 12, stun: 5, slow: 10 };
const OPK = ['sp', 'int', 'wis', 'all', 'hp', 'hpr', 'ls', 'con', 'udr', 'ef', 'ew', 'ea', 'ee'];   /* what the server itself counts with (tools/gamedata.js op) */
const KEYS = Object.keys(GR).filter(id => IT[id] && !TEST.has(id)), isKey = new Set(KEYS), S0 = JSON.parse(JSON.stringify(GD.SETS || {})), setOf = k => k.slice(0, 4) === 'set:' && Object.prototype.hasOwnProperty.call(S0, k.slice(4)) ? k.slice(4) : null;
const PCS = {}; for (const id of KEYS) if (IT[id].set) (PCS[IT[id].set] = PCS[IT[id].set] || []).push(id);
const whoOf = g => (g.cls.includes('k') ? 'k' : '') + (g.cls.includes('a') ? (g.dj ? 'd' : 'rd') : '') + (g.cls.includes('m') ? 'm' : ''), CN = { k: '기사', r: '레인저', d: '드루이드', m: '마법사' }, wwho = wt => wt === 's1' ? 'k' : wt === 'bow' ? 'r' : wt === 'staff' ? 'dm' : '';
// the numbers a thing has, in their order
const fields = key => { if (setOf(key)) return ['n']; const g = GR[key], it = IT[key], L = it.k === 'wpn' ? ['lo', 'hi', 'hit', 'add'] : g.ac != null ? ['ac', 'mrE'] : []; if (g.o.pr) L.push('prP', 'prV'); if (!it.acc) L.push('safe'); return L.concat('w', 'lv', it.k === 'wpn' ? 'sil' : []); };
// longer reach is the knight's alone (a bow and a staff have their own range)
const without = key => setOf(key) || !['bow', 'staff'].includes(IT[key].wt) ? [] : ['reach'];
const opts = (o, v) => { for (const k of OK) if (o[raw(k)]) v[k] = o[raw(k)]; return v; };
const B = {}; for (const id of KEYS) { const g = GR[id], it = IT[id], v = {}, all = { lo: g.ws && g.ws[0] + g.ws[2], hi: g.ws && g.ws[0] * g.ws[1] + g.ws[2], hit: g.hit, add: g.add, ac: g.ac, mrE: g.mrE != null ? g.mrE : it.mrE != null ? it.mrE : it.k === 'cloak' ? 2 : it.k === 'helm' || it.k === 'armor' ? 1 : 0, prP: g.o.pr && Math.round(g.o.pr[0] * 1000) / 10, prV: g.o.pr && g.o.pr[2], safe: g.safe, w: g.w, lv: g.lv, sil: it.sil };
  for (const k of fields(id)) v[k] = all[k]; if (it.k !== 'wpn') v.who = whoOf(g); B[id] = opts(g.o, v); }
for (const s in S0) B['set:' + s] = opts(S0[s].o, { n: S0[s].n });
const lim = (key, k) => { if (k === 'n') return [2, PCS[setOf(key)].length]; const L = F[k] || O[k]; return k === 'prV' ? [0, PRMAX[GR[key].o.pr[1]] || 1000] : k === 'w' || k === 'wc' ? [L[1], Math.max(L[2], (B[key] || {})[k] || 0)] : [L[1], L[2]]; };
const nameOf = key => setOf(key) ? GD.SETS[setOf(key)].name : IT[key].n, num = n => n.toLocaleString('en-US'), label = (key, k) => k === 'n' ? '필요한 벌 수' : k === 'prV' ? '터질 때 ' + (PRN[GR[key].o.pr[1]] || '값') : k === 'add' && IT[key].wt === 'staff' ? '주문력(지팡이)' : (F[k] || O[k])[0], unit = k => (F[k] || O[k] || [])[3] || '';
const whoN = w => w === 'krdm' ? '모든 직업' : [...w].map(c => CN[c]).join('·');

// ---- what a change means: a hero of a class and level in the usual gear of that level, without enchants, against a usual monster of that level
const SLOT = ['armor', 'helm', 'cloak', 'shirt', 'gloves', 'boots', 'shield', 'neck', 'ring', 'ear', 'belt'], fits = (id, c) => (setOf(id) ? 'krdm' : IT[id].k === 'wpn' ? wwho(IT[id].wt) : B[id].who).includes(c), CMAIN = { k: 'str', r: 'dex', d: 'wis', m: 'int' };
const usual = (c, k, lv) => { let best = null, bs = -1; for (const id of KEYS) { const it = IT[id]; if (it.k !== k || !fits(id, c) || !(LV[id] <= lv)) continue; const b = B[id], s = k === 'wpn' ? (b.lo + b.hi) / 2 + b.add * (it.wt === 'staff' ? 5 : 1) : b.ac != null ? b.ac : LV[id] / 10; if (s > bs) { bs = s; best = id; } } return best; };
const FOE = lv => { let a = 0, h = 0, d = 0, n = 0; for (const t in MT) { const T = MT[t]; if (!T.name || T.boss || T.ani || !T.exp || Math.abs(T.lv - lv) > 2 || /^(pet|f_)|^scare/.test(t)) continue; const D = T.dmg; a += T.ac; h += T.hitB || 0; d += D[0] * (D[1] + 1) / 2 + D[2]; n++; } return n ? { ac: a / n, hitB: h / n, dmg: d / n } : { ac: 8, hitB: 4, dmg: 4 + lv }; };
function force(c, lv, worn, val) { const s = { ac: 0, hit: 0, dmg: 0, crit: 5, dr: 0, ev: 0, sp: 0, hp: 0, fire: 0 }, st = { str: 0, dex: 0, con: 0, int: 0, wis: 0 }, cnt = {}; let w = null, pr = 0; const put = v => { for (const k in st) st[k] += (v[k] || 0) + (v.all || 0); s.hit += v.ohit || 0; s.ac += v.oac || 0; for (const k of ['dmg', 'crit', 'dr', 'ev', 'sp', 'hp', 'fire']) s[k] += v[k] || 0; };
  for (const id of worn) { const v = val(id); put(v); if (IT[id].k === 'wpn') w = v; else s.ac += v.ac || 0; if (v.prP) { const q = GR[id].o.pr[1]; pr += v.prP / 100 * v.prV * (q === 'poison' ? 5 : q === 'hit' || q === 'drain' ? 1 : 0); } const S = IT[id].set; if (S) cnt[S] = (cnt[S] || 0) + 1; }
  for (const S in cnt) { const v = val('set:' + S); if (cnt[S] >= v.n) put(v); } if (c === 'd') st.wis += st.int;
  const foe = FOE(lv), main = Math.min(40, 18 + st[CMAIN[c]]), sb = Math.max(0, Math.floor((main - 8) / 3)), lo = w ? w.lo : 1, hi = w ? w.hi : 2, cr = Math.min(1, s.crit / 100); let dps;
  if (c === 'k' || c === 'r') { const H = lv + sb + (w ? w.hit : 0) + s.hit; let n = 1; for (let d = 2; d <= 19; d++) if (d + H - 10 > 10 - foe.ac) n++; dps = n / 20 * ((1 - cr) * (lo + hi) / 2 + cr * hi + sb + (w ? w.add : 0) + s.dmg + Math.floor(lv / 7) + pr); }
  else { const sp = Math.floor((main - 18) / 2) + (w ? w.add : 0) + s.sp; dps = (1 + sp / 10) * ((1 - cr) + cr * 1.7) * (1 + (c === 'm' ? s.fire : 0) / 100); }
  const ac = 10 - s.ac - Math.floor(lv / 7), H = lv + Math.round(foe.hitB / 4) - s.ev; let n = 0; if (ac >= 0) { for (let d = 2; d <= 19; d++) if (d + H - 1 > 10 - ac) n++; } else for (let d = 2; d <= 19; d++) n += Math.max(0, Math.min(-ac, d + H - 12)) / -ac;
  return { dps, taken: (n + 1) / 20 * Math.max(1, foe.dmg - s.dr), hp: s.hp }; }
const LVOF = key => setOf(key) ? Math.max(1, ...PCS[setOf(key)].map(i => LV[i] || 1)) : Math.max(1, LV[key] || 1, B[key].lv || 0);
// how much a set of values changes for each class that can wear it, at Lv20 and at the level the thing belongs to: [class, level, damage dealt %, damage taken %, HP]
function effect(key, was, is) { const out = [], sk = setOf(key), wear = sk ? PCS[sk] : [key]; for (const lv of [...new Set([20, LVOF(key)])]) for (const c of 'krdm') { if (!wear.every(id => fits(id, c))) continue; const by = {}; for (const k of ['wpn', ...SLOT]) { const u = usual(c, k, lv); if (u) by[k] = u; } for (const id of sk ? wear.slice(0, Math.max(was.n, is.n)) : wear) by[IT[id].k] = id;
  const go = v => force(c, lv, Object.values(by), k => k === key ? v : B[k]), a = go(was), b = go(is); out.push([c, lv, Math.round((b.dps / a.dps - 1) * 1000) / 10, Math.round((b.taken / a.taken - 1) * 1000) / 10, b.hp - a.hp]); } return out; }
const main = (id, v) => IT[id].k === 'wpn' ? (v.lo + v.hi) / 2 + v.add * (IT[id].wt === 'staff' ? 5 : 1) : v.ac;
const kin = id => KEYS.filter(q => q !== id && IT[q].k === IT[id].k && IT[q].wt === IT[id].wt && LV[q] > 0);

// the same hero against one monster (ownmob.js): seconds matter here. en: [on the weapon, on every other piece]. Plain blows alone; the mage's fireball and the druid's thorn lance are theirs
//   dps: damage a second · taken: damage a second from the monster · hp
const HB = {}, kitOf = (c, lv) => HB[c + lv] || (HB[c + lv] = ['wpn', ...SLOT].map(k => usual(c, k, lv)).filter(Boolean)), CK = { k: 'knight', r: 'archer', d: 'druid', m: 'mage' }, clamp = p => Math.max(0.05, Math.min(0.95, p)), ST1 = { k: { dex: 12, wis: 11 }, r: { dex: 18, wis: 11 }, d: { dex: 12, wis: 18 }, m: { dex: 10, wis: 16 } };   /* a new hero's own; what the class lives by is 18 */
function might(c, lv, en, foe, mrEv) { const ed = [0, 0, 0, 0, 0], s = { ac: 0, hit: 0, dmg: 0, crit: 5, dr: 0, ev: 0, mr: 0, sp: 0, hp: 0, fire: 0 }, st = { str: 0, dex: 0, con: 0, int: 0, wis: 0 }, cnt = {}; let w = null; const of = key => this_own ? this_own.cur('item', key) : B[key], put = v => { for (const k in st) st[k] += (v[k] || 0) + (v.all || 0); s.hit += v.ohit || 0; s.ac += v.oac || 0; for (const k of ['dmg', 'crit', 'dr', 'ev', 'mr', 'sp', 'hp', 'fire']) s[k] += v[k] || 0; for (let i = 1; i < 5; i++) ed[i] += v[ELEM.DEF[i]] || 0; };
  for (const id of kitOf(c, lv)) { const v = of(id); put(v); if (IT[id].k === 'wpn') w = v; else if (v.ac) { s.ac += v.ac + en[1]; if (v.mr > 0) s.mr += (v.mrE || 0) * en[1]; }   /* as the game: only gear that has the option gets it by the enchantment too */ const S = IT[id].set; if (S) cnt[S] = (cnt[S] || 0) + 1; } for (const S in cnt) { const v = of('set:' + S); if (cnt[S] >= v.n) put(v); } if (c === 'd') st.wis += st.int;
  const S1 = ST1[c], main = Math.min(40, 18 + st[CMAIN[c]]), sb = Math.max(0, Math.floor((main - 8) / 3)), cr = Math.min(1, s.crit / 100), fast = 1 + 0.05 * Math.min(7, Math.floor(lv / 10)); let dps;
  if (c === 'k' || c === 'r') { const lo = w ? w.lo : 1, hi = w ? w.hi : 2, H = lv + sb + (w ? w.hit + en[0] : 0) + s.hit, add = sb + (w ? w.add + en[0] : 0) + s.dmg + Math.floor(lv / 7); let n = 1; for (let d = 2; d <= 19; d++) if (d + H - 10 > 10 - foe.ac) n++; dps = n / 20 * ((1 - cr) * ((lo + hi) / 2 + add) + cr * 1.5 * (hi + add)) / ((c === 'k' ? 1.05 : 1.3 / 1.6) / fast); }
  else { const sp = Math.max(0, Math.floor((main - 18) / 2)) + (w ? w.add + en[0] : 0) + s.sp, base = c === 'm' ? 2 + lv / 8 : 4 + lv / 25, mul = (1 + sp / 10) * (1 + (c === 'm' ? s.fire : 0) / 100); dps = clamp(0.92 + (lv - foe.lv) * 0.02 - foe.mr * 0.006) * mul * ((1 - cr) * (7 + base) + cr * 1.5 * (12 + base)) / ((c === 'm' ? 1.5 : 2) / fast + 0.1); } dps *= ELEM.mul(foe, c === 'm' ? 1 : c === 'd' ? 4 : 0, w && w.sil);
  const ac = 10 - s.ac - Math.floor((st.dex + S1.dex >= 15 ? lv / 6 : st.dex + S1.dex >= 12 ? lv / 7 : lv / 8)), H = foe.lv + Math.round(foe.hitB / 4) - s.ev; let n = 0, p, v = (foe.lo + foe.hi) / 2; if (foe.magic) { p = clamp(0.9 + (foe.lv - lv) * 0.02 - mrEv(s.mr + Math.max(0, S1.wis + st.wis - 10))); v *= 0.75 * ELEM.cut(foe.elt, ed); }
  else { if (ac >= 0) { for (let d = 2; d <= 19; d++) if (d + H - 1 > 10 - ac) n++; } else { for (let d = 2; d <= 19; d++) n += Math.max(0, Math.min(-ac, d + H - 12)) / -ac; v -= Math.floor(-ac / 4) / 2; } p = (n + 1) / 20; }
  return { dps, taken: foe.ani ? 0 : p * Math.max(1, v - s.dr) / foe.cd, hp: ((GD.HPL || {})[CK[c]] || [])[lv] + s.hp }; }
let this_own = null;   /* the numbers of the gear as they are now */

// a line from before 속성: four resistances in per cent are now one or two steps of 속성 방어, and a silver weapon has its mark in place of the first 15 % against the undead
const OLD = { rf: 'ef', rw: 'ew', ra: 'ea', re: 'ee' };
function older(key, v, d) { const wpn = IT[key] && IT[key].k === 'wpn' && d.sil === undefined; for (const o of [v, d]) { for (const k in OLD) if (o[k] !== undefined) { const n = o[k]; delete o[k]; if (n > 0 && !o[OLD[k]]) o[OLD[k]] = n < 30 ? 1 : 2; } if (wpn) { if (B[key].sil && o.ud === 15) delete o.ud; if (o.sil === undefined) o.sil = B[key].sil; } } }

class OwnItem {
  constructor({ db } = {}) { this.name = '아이템 능력치'; this.db = db || null; this.map = new Map(); }
  has(key) { return isKey.has(key) || !!setOf(key); }
  def(key) { return Object.assign({}, B[key]); }
  up(key, v, d) { if (!this.has(key) || !v || !d || typeof v !== 'object' || typeof d !== 'object') return; older(key, v, d); const o = this.norm(key, d, 1); if (o) { for (const k in d) delete d[k]; Object.assign(d, o); } }   /* d in the order of the first values, so that the same is seen to be the same */
  // kept: a value from before a number was added to the game takes that one from the first values
  norm(key, v, kept) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const o = {}, int = (k, n) => { const [a, b] = lim(key, k); return typeof n === 'number' && n >= a && n <= b && (Number.isInteger(n) || k === 'prP' && Math.abs(n * 10 - Math.round(n * 10)) < 1e-6); }; const D = B[key], no = without(key);
    for (const k of fields(key)) { const n = v[k] === undefined && kept ? D[k] : v[k]; if (!int(k, n)) return null; o[k] = n; } if (o.lo > o.hi) return null;
    if (D.who !== undefined) { const w = typeof v.who === 'string' ? [...'krdm'].filter(c => v.who.includes(c)).join('') : kept ? D.who : ''; if (!w) return null; o.who = w; }
    for (const k of OK) { if (v[k] === undefined || v[k] === 0 || kept && no.includes(k)) continue; if (no.includes(k) || !int(k, v[k])) return null; o[k] = v[k]; } return o; }
  check(next, ch) { const err = [], warn = []; for (const c of ch) { if (setOf(c.key)) continue; const v = c.v, id = c.key;
      for (const k in KIT) if (Object.values(KIT[k]).includes(id)) { if (v.lv > 1) err.push(`${IT[id].n}: 처음 주는 장비라 착용 레벨을 1보다 올릴 수 없어요.`); const q = { knight: 'k', archer: 'r', druid: 'd', mage: 'm' }[k]; if (v.who !== undefined && !v.who.includes(q)) err.push(`${IT[id].n}: ${CN[q]}에게 처음 주는 장비라 그 직업을 뺄 수 없어요.`); }
      if (c.back) continue; if (v.mrE !== c.was.mrE && !(v.mr > 0)) warn.push(`${IT[id].n}: 마법 저항 옵션이 없어서 「강화 1당 마법 저항」이 아직 효과가 없어요. 마법 저항을 1 이상 더하면 효과가 나요.`); const m = main(id, v), m0 = main(id, c.was); if (m == null || m === m0) continue; const over = [], under = [];
      for (const q of kin(id)) { if (!LV[id] || LV[q] === LV[id] || ![...'krdm'].some(x => fits(q, x) && fits(id, x))) continue; const a = main(q, this.own ? this.own.cur('item', q) : B[q]), b = main(q, next(q)); if (LV[q] > LV[id] && m > b && m0 <= a) over.push(q); if (LV[q] < LV[id] && m < b && m0 >= a) under.push(q); }
      const say = L => L.slice(0, 3).map(q => `${IT[q].n}(Lv${LV[q]})`).join(', ') + (L.length > 3 ? ` 등 ${L.length}가지` : ''); if (over.length) warn.push(`${IT[id].n}(Lv${LV[id]}): 레벨이 더 높은 ${say(over)}보다 좋아져요.`); if (under.length) warn.push(`${IT[id].n}(Lv${LV[id]}): 레벨이 더 낮은 ${say(under)}보다 나빠져요.`); }
    return { err: [...new Set(err)], warn }; }
  // how many characters have one of these, and what the change means
  // which of these each character has: read through once, and good for five minutes
  owned() { const t = Date.now(); if (!this.oc || t - this.oc.t > 3e5) { const L = [], one = new Map(); for (const r of this.db.d.prepare('SELECT data FROM chars').iterate()) { const re = /"id":"([a-z]+_\w+)"/g, S = new Set(); let m; while ((m = re.exec(r.data))) if (isKey.has(m[1])) { let k = one.get(m[1]); if (!k) one.set(m[1], k = KEYS.find(q => q === m[1])); S.add(k); } if (S.size) L.push([...S]); } this.oc = { t, L }; } return this.oc.L; }
  info(ch) { if (!ch.length) return { eff: [], own: 0 }; const ids = ch.map(c => c.key).flatMap(k => setOf(k) ? PCS[setOf(k)] : [k]), o = { eff: ch.slice(0, 12).map(c => [c.key, effect(c.key, c.was, c.v)]) }; if (this.db && this.db.d) { const S = new Set(ids); o.own = this.owned().filter(L => L.some(k => S.has(k))).length; } return o; }
  // what is not as shipped
  val(key, v) { const D = B[key], L = []; if (v.lo !== D.lo || v.hi !== D.hi) L.push(`공격력 ${v.lo}~${v.hi}`); for (const k of fields(key).concat(OK)) if (k !== 'lo' && k !== 'hi' && (v[k] || 0) !== (D[k] || 0)) L.push(k === 'sil' ? `은 무기 ${v.sil ? '맞음' : '아님'}` : `${label(key, k)} ${num(v[k] || 0)}${unit(k)}`); if (v.who !== D.who) L.push('직업 ' + whoN(v.who)); return L.join(', ') || '처음 값'; }
  // the first numbers of what is changed now
  first(key, v) { const D = B[key], L = []; if (v.lo !== D.lo || v.hi !== D.hi) L.push(`공격력 ${D.lo}~${D.hi}`); for (const k of fields(key).concat(OK)) if (k !== 'lo' && k !== 'hi' && (v[k] || 0) !== (D[k] || 0)) L.push(k === 'sil' ? `은 무기 ${D.sil ? '맞음' : '아님'}` : `${label(key, k)} ${num(D[k] || 0)}${unit(k)}`); if (v.who !== D.who) L.push('직업 ' + whoN(D.who)); return L.join(', ') || '지금과 같아요'; }
  say(key, v) { return `${nameOf(key)}: ${this.val(key, v)}`; }
  // into the game's own tables, always from the first values. ITX: how much more the best gear gives than as shipped
  apply(map) { this.map = map; this_own = this.own; const X = { ac: 0, ev: 0, dr: 0, mr: 0, dmg: 0, sp: 0, mv: 0, hp: 0, mp: 0, mpr: 0 }, top = {}; const of = key => map.get(key) || B[key];
    const parts = (v, w) => ({ ac: (v.ac || 0) + (v.oac || 0) + ((v.dex || 0) + (v.all || 0)) / 3, ev: v.ev || 0, dr: v.dr || 0, mr: (v.mr || 0) + (v.mr > 0 ? 10 * (v.mrE || 0) : 0) + 2 * ((v.wis || 0) + (v.all || 0)), mv: v.mv || 0, hp: v.hp || 0, mp: v.mp || 0, mpr: v.mpr || 0, dmg: (w ? v.hi + v.add : 0) + (v.dmg || 0) + ((v.str || 0) + (v.dex || 0) + (v.all || 0)) / 3 + (v.prP ? v.prV : 0), sp: (w ? v.add : 0) + (v.sp || 0) + ((v.int || 0) + (v.wis || 0) + (v.all || 0)) / 2 + (v.fire || 0) / 10 });
    for (const key in B) { const id = setOf(key) ? null : key, v = of(key), slot = id ? IT[id].k : key, a = parts(B[key], id && IT[id].k === 'wpn'), b = parts(v, id && IT[id].k === 'wpn'), t = top[slot] = top[slot] || { n: slot === 'ring' ? 2 : 1, a: {}, b: {} }; for (const k in a) { t.a[k] = Math.max(t.a[k] || 0, a[k]); t.b[k] = Math.max(t.b[k] || 0, b[k]); }
      const o = {}; for (const k of OPK) if (v[k]) o[k] = v[k]; if (!id) { const S = GD.SETS[setOf(key)]; S.n = v.n; S.o = Object.assign({}, S0[setOf(key)].o); for (const k of OK) if (v[k]) S.o[raw(k)] = v[k]; else delete S.o[raw(k)]; continue; }
      const it = IT[id]; if (Object.keys(o).length) it.op = o; else delete it.op; if (v.prP !== undefined) it.prc = [Math.round(v.prP * 10) / 1000, GR[id].o.pr[1], v.prV]; if (v.sil !== undefined) it.sil = v.sil; if (it.wt === 'staff') it.add = v.add; if (v.safe !== undefined) it.safe = v.safe; it.w = v.w; it.lv = v.lv; if (map.has(id) && v.who !== B[id].who) it.who = v.who; else delete it.who; }
    for (const s in top) for (const k in X) X[k] += Math.max(0, top[s].b[k] - top[s].a[k]) * top[s].n; E.ITX.v = map.size ? X : null; }
  pub() { const o = {}; for (const [key, v] of this.map) o[key] = v; return o; }
  view() { const it = {}; for (const key in B) { const s = setOf(key), v = this.own.cur('item', key); it[key] = s ? { n: nameOf(key), k: 'set', lv: LVOF(key), v, d: B[key], pcs: PCS[s] } : { n: IT[key].n, k: IT[key].k, wt: IT[key].wt || '', lv: LV[key] || 0, set: IT[key].set || '', v, d: B[key] }; it[key].f = fields(key); if (without(key).length) it[key].no = without(key); if (!s && GR[key].o.pr) it[key].pr = PRN[GR[key].o.pr[1]] || '값'; const L = {}; for (const k of fields(key).concat(OK)) { const a = lim(key, k); if (k === 'n' || k === 'prV' || a[1] !== (F[k] || O[k])[2]) L[k] = a; } it[key].lim = L; if (typeof (s ? S0[s].o : GR[key].o).t === 'string') it[key].t = (s ? S0[s].o : GR[key].o).t; }
    return { rev: this.own.rev, F, O, CN, items: it }; }
}
module.exports = { OwnItem, B, effect, KEYS, might, kitOf };
