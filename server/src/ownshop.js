'use strict';
// 직접 지정: 상점이 파는 값과 사들이는 값. key = 물건, 값 = { on: 상점에서 파나, pr: 파는 값, sv: 사들이는 값 }.
//   사들이는 값은 무엇이든 한 개에 1만 루엔까지다 (econ.js SVMAX).
//   스킬북을 파는지와 파는 값은 스킬 설정(skillcfg.js)이 맡는다: 여기서 바꾸면 거기에 들어가고, 거기서 바꾸면 여기에도 보인다. 여기에는 책의 사들이는 값만 남는다.
const { same } = require('./owner'), E = require('./econ'), { GD, IT, SHOP_USE, RCP, CNT, CSP } = E, PMAX = 100000000, SVMAX = E.SVMAX, FEE_MIN = 0.7;   /* 제작비 할인은 30%까지 */
const isBook = id => /^bk_/.test(id) && IT[id].use === 'learn';
// what is bought and sold at a shop: gear, materials, potions, scrolls, books. Not what the cash shop sells, not compasses and their parts
const OUT = id => /^(c_|pet_|cp_|cmp_)/.test(id) || id === 'pixie1' || id === 'tp_mark' || isBook(id) && (GD.HOLD || []).includes(id) || !!(CSP || {})[id];
const KEYS = Object.keys(IT).filter(id => IT[id].n && !OUT(id) && (IT[id].pr > 0 || IT[id].sv > 0 || IT[id].k === 'mat' || (CNT || {})[id]));
const isKey = new Set(KEYS), sold0 = new Set(SHOP_USE), BASE = {}; for (const id of KEYS) BASE[id] = { on: IT[id].pr > 0 && (sold0.has(id) || !IT[id].st || IT[id].use === 'learn') ? 1 : 0, pr: IT[id].pr || 0, sv: IT[id].sv || 0 };
const HOLD = new Set(GD.HOLD || []);   /* kept back for now (index.html HOLD): not to be put on sale */
const num = n => n.toLocaleString('en-US'), money = n => Number.isInteger(n) && n >= 0 && n <= PMAX;

// the level a thing belongs to: the lowest monster that gives it, or for a made thing the highest of what it is made of (0: from the shop alone)
const LV = {}; { const { baseOf } = require('./owndrop'), low = (id, lv) => { if (!(LV[id] <= lv)) LV[id] = lv; };
  for (const t in E.MT) { const T = E.MT[t]; if (!T.name || /^(pet|f_)/.test(t)) continue; for (const r of baseOf(t).concat((GD.XDROP || {})[t] || [])) if (r && r[0]) { if (r[0][0] === '@') for (const i of (GD.DPOOL || {})[r[0].slice(1)] || []) low(i, T.lv); else low(r[0], T.lv); } }
  const seen = new Set(), made = id => { if (LV[id] || seen.has(id)) return LV[id] || 0; seen.add(id); let best = 0; for (const r of RCP) if (r[0] !== 'off' && r[2] === id) { const v = Math.max(0, ...r.slice(4).map(([m]) => made(m))); if (v && (!best || v < best)) best = v; } if (best) LV[id] = best; return best; }; for (const id of KEYS) made(id); }
class OwnShop {
  constructor({ skc } = {}) { this.name = '상점 값'; this.skc = skc || null; this.bk = {}; if (skc) for (const s of skc.view().skills) { const o = skc.of(s.key); if (o && o.bk && isKey.has(o.bk)) this.bk[o.bk] = s.key; } }
  has(id) { return isKey.has(id); }
  // a book as the skill settings have it now
  book(id) { const k = this.bk[id]; if (!k) return null; const v = this.skc.v[k], o = this.skc.of(k); return { v, o, sv: this.skc.svAt(k) }; }
  def(id) { if (!this.bk[id]) return Object.assign({}, BASE[id]); const o = this.skc.of(this.bk[id]), d = o.def; return { on: d.shop ? 1 : 0, pr: d.shop ? d.price : 0, sv: this.skc.svOf0(this.bk[id]) }; }
  // the kept value (a book: its buying price alone) with what the skill settings say
  join(id, v) { const B = this.book(id); if (!B) return v || this.def(id); return { on: B.v.shop ? 1 : 0, pr: B.v.shop ? B.v.price : 0, sv: v ? this.under(B, v.sv) : B.sv }; }
  // the price of a book was lowered on the skill page: it is never bought back for as much as it costs
  under(B, sv) { return B.v.shop ? Math.min(sv, B.v.price - 1) : sv; }
  norm(id, v, kept) { if (!v || typeof v !== 'object') return null; if (kept && money(v.sv) && v.sv > SVMAX) v = Object.assign({}, v, { sv: SVMAX }); if (kept && this.bk[id]) return money(v.sv) ? { sv: v.sv } : null; const on = v.on && !(kept && HOLD.has(id)) ? 1 : 0, pr = v.pr, sv = v.sv; return money(pr) && money(sv) && !(on && pr < 1) ? { on, pr: this.bk[id] && !on ? 0 : pr, sv } : null; }
  ext(id, v, by, back) { if (!this.bk[id]) return v; const k = this.bk[id], B = this.book(id), c = B.v; if ((c.shop ? 1 : 0) !== v.on || v.on && c.price !== v.pr || back && c.base !== B.o.def.base) this.skc.set(k, { grade: c.grade, base: back ? B.o.def.base : 0, shop: v.on, price: v.pr }, by, 1); return back || v.sv === this.skc.svAt(k) && same(v, this.def(id)) ? null : { sv: v.sv }; }
  // the cheapest way to have a thing when all of it comes from the shop: bought, or made of bought things. Infinity: not that way alone
  cost(next, L = RCP) { const M = new Map(), go = id => { if (M.has(id)) return M.get(id).c; const o = { c: Infinity, r: null }; M.set(id, o); const v = isKey.has(id) && next(id); let c = v && v.on ? v.pr / (IT[id].lot || 1) : Infinity, rr = null; for (const r of L) { if (r[0] === 'off' || r[2] !== id) continue; let s = Math.round(r[3] * FEE_MIN); for (const [m, n] of r.slice(4)) s += n * go(m); s /= r.n; if (s < c) { c = s; rr = r; } } o.c = c; o.r = rr; return c; }; return { go, M }; }
  loops(next, L = RCP) { const C = this.cost(next, L), o = new Map(); for (const r of L) { if (r[0] === 'off' || !isKey.has(r[2])) continue; let s = Math.round(r[3] * FEE_MIN); for (const [m, n] of r.slice(4)) s += n * C.go(m); const sv = next(r[2]).sv * r.n; if (sv > s) o.set(r[2] + '|' + r.slice(4).join(), { gain: sv - s, s: `${IT[r[2]].n}${r.n > 1 ? ' ' + num(r.n) + '개' : ''}: 상점에서 산 재료(${r.slice(4).map(([m, n]) => `${IT[m].n} ${n}`).join(', ')})로 만드는 데 ${num(Math.ceil(s))}, 사들이는 값 ${num(sv)}. 만들어 되팔면 루엔이 남아요.` }); } return o; }
  check(next, ch) { const err = [], warn = []; for (const c of ch) { const v = c.v; if (v.on && HOLD.has(c.key)) err.push(`${IT[c.key].n}: 아직 열지 않은 장비라 상점에서 팔 수 없어요.`); if (v.sv > SVMAX) err.push(`${IT[c.key].n}: 상점이 사들이는 값은 1만 루엔까지예요.`); const lot = IT[c.key].lot || 1; if (v.on && v.sv * lot >= v.pr) err.push(lot > 1 ? `${IT[c.key].n}: ${num(lot)}개를 되팔면 ${num(v.sv * lot)}이라 파는 값(${num(v.pr)})보다 작아야 해요.` : `${IT[c.key].n}: 사들이는 값(${num(v.sv)})은 파는 값(${num(v.pr)})보다 작아야 해요.`); const B = this.book(c.key); if (B && !c.back && v.on && this.skc.far.has(c.key)) err.push(`${IT[c.key].n}: 전설 기술서 목록에 있는 책이라 상점에서 팔 수 없어요. 전설 기술서 화면에서 먼저 빼 주세요.`); if (B && !c.back && v.on && (B.v.base || B.o.lock)) err.push(`${IT[c.key].n}: 기본 제공 스킬이라 책을 팔 수 없어요. 스킬 화면에서 먼저 바꿔 주세요.`); }
    if (!err.length) { const was = this.loops(k => this.own.cur('shop', k)); for (const [k, s] of this.loops(next)) if (!was.has(k) || s.gain > was.get(k).gain || ch.some(c => c.key === k.split('|')[0])) warn.push(s.s); } return { err, warn }; }
  val(id, v) { return `${v.on ? '파는 값 ' + num(v.pr) : '상점에서 안 팖'}, 사들이는 값 ${num(v.sv)}`; }
  say(id, v) { return `${IT[id].n}: ${this.val(id, v)}`; }
  // into the game's own tables, always from the first values
  apply(map) { this.map = map; const S = new Set(SHOP_USE);
    for (const id of KEYS) { const it = IT[id], v = map.get(id); if (this.bk[id]) { const B = this.book(id); it.sv = v ? this.under(B, v.sv) : B.sv; continue; } const x = v || BASE[id]; it.pr = v ? (v.on ? v.pr : 0) : BASE[id].pr; it.sv = x.sv; if (it.st) x.on ? S.add(id) : S.delete(id); }
    SHOP_USE.length = 0; for (const id of sold0) if (S.has(id)) SHOP_USE.push(id); for (const id of KEYS) if (S.has(id) && !sold0.has(id)) SHOP_USE.push(id); }
  // for the page: what differs from the shipped prices, and every book (the skill settings may have changed since the page was opened)
  pub() { const o = {}; for (const id of KEYS) if (this.bk[id] || this.map.has(id)) o[id] = [IT[id].pr > 0 ? 1 : 0, IT[id].pr, IT[id].sv]; return o; }
  more() { return Object.keys(this.bk).filter(id => { if (this.skc.far.has(id)) return false;   /* said by the line of the 전설 기술서 */ const B = this.book(id), d = B.o.def; return B.v.base !== d.base || B.v.shop !== d.shop || B.v.shop && B.v.price !== d.price; }).map(id => { const c = this.skc.m[this.bk[id]] || {}; return { key: id, by: c.by || '', at: c.at || 0 }; }); }
  view() { return { rev: this.own.rev, max: PMAX, smax: SVMAX, items: KEYS.map(id => { const it = IT[id], v = this.own.cur('shop', id), d = this.def(id), B = this.book(id); return { id, n: it.n, k: isBook(id) ? 'book' : it.k === 'mat' ? 'mat' : it.ar ? 'arr' : it.st ? 'use' : it.k === 'wpn' ? 'wpn' : it.acc ? 'acc' : 'arm', s: it.k === 'wpn' ? it.wt : it.k, lv: B ? B.o.lv : it.st && it.k !== 'mat' ? 0 : LV[id] || 0, on: v.on, pr: v.pr, sv: v.sv, d: [d.on, d.pr, d.sv], ...(it.lot ? { lot: it.lot } : {}), base: B && B.v.base ? 1 : 0 }; }) }; }
}
module.exports = { OwnShop, KEYS, isKey, LV };
