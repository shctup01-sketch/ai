'use strict';
// 직접 지정: 제작. 무엇을, 누가, 무엇으로, 얼마에, 한 번에 몇 개 만드는가.
//   key = 게임에 있는 제작은 만드는 물건의 이름(같은 물건의 두 번째 제작은 .2), 오너가 새로 만든 제작은 x1, x2 …
//   값 = { on, who: 맡는 이, out: 만드는 물건, n: 한 번에 몇 개, fee: 비용, m: [[재료, 수], …] }
const E = require('./econ'), { GD, IT, RCP, SHOP_USE } = E, { things } = require('./owndrop'), { LV } = require('./ownshop');
const FMAX = 100000000, NMAX = 10000, QMAX = 9999, MMAX = 8, XMAX = 500, HOLD = new Set(GD.HOLD || []), num = n => n.toLocaleString('en-US');
/* who may take the work: the people of a town (their names: rpg/npcs/npcs.json). Shown are the ones who stand in a town of the open land */
const WHO = { smith: '대장장이', tailor: '재봉사', jeweler: '세공사', merchant: '마을 상인', teleporter: '순간이동사', seria: '탑주 세리아', mkguide: '시장 안내인 로렌', leatherworker: '가죽공', peddler: '떠돌이 상인', keeper: '창고지기', cartographer: '지도 제작자', spiritpriest: '정령사제', elder: '장로 볼든', kael: '카엘', irene: '숲지기 족장 아이린' };
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), T = things(), /* things() has nothing that is kept back */ okOut = id => typeof id === 'string' && id[0] !== '@' && id !== '$' && own(T, id), okMat = id => okOut(id) && !!T[id].st && !T[id].cash;
/* the recipes as shipped. One that is off and has a second way beside it, or makes what is kept back, is no business of the control room */
const BASE = new Map(), ROWS = RCP.map(r => ({ r, v: r.slice(), n: r.n })), ways = {}; for (const r of RCP) ways[r[2]] = (ways[r[2]] || 0) + 1;
for (const r of RCP) { const off = r[0] === 'off'; if (HOLD.has(r[2]) || !IT[r[2]] || off && ways[r[2]] > 1) continue; BASE.set(r.k, { on: off ? 0 : 1, who: off ? 'jeweler' : r[0], out: r[2], n: r.n, fee: r[3], m: r.slice(4).map(x => x.slice()) }); }
const isX = k => /^x[1-9]\d{0,2}$/.test(k) && +k.slice(1) <= XMAX, NONE = () => ({ on: 0, who: 'smith', out: '', n: 1, fee: 0, m: [] }), copy = v => ({ ...v, m: v.m.map(x => x.slice()) });
const whole = (n, a, b) => Number.isInteger(n) && n >= a && n <= b;

class OwnCraft {
  constructor({ shop, world } = {}) { this.name = '제작'; this.shop = shop || null; this.world = world || (() => null); this.map = new Map(); }
  has(key) { return BASE.has(key) || isX(key); }
  def(key) { return BASE.has(key) ? copy(BASE.get(key)) : NONE(); }
  norm(key, v) { if (!v || typeof v !== 'object' || Array.isArray(v)) return null; const b = BASE.get(key), out = b ? b.out : v.out, mats = b ? new Set(b.m.map(x => x[0])) : new Set(); if (!b && !okOut(out) || b && v.out !== undefined && v.out !== out || !own(WHO, v.who)) return null;
    if (!whole(v.n, 1, NMAX) || !IT[out].st && v.n !== 1 || !whole(v.fee, 0, FMAX) || !Array.isArray(v.m) || !v.m.length || v.m.length > MMAX) return null;
    if (!v.m.every(x => Array.isArray(x) && x.length === 2 && (okMat(x[0]) || mats.has(x[0])) && whole(x[1], 1, QMAX)) || new Set(v.m.map(x => x[0])).size !== v.m.length || v.m.some(x => x[0] === out)) return null;
    return { on: v.on ? 1 : 0, who: v.who, out, n: v.n, fee: v.fee, m: v.m.map(x => [x[0], x[1]]) }; }
  // who stands in a town now
  people() { const w = this.world(), S = new Set(); if (w) for (const t of w.towns || []) if (!t.lk) for (const q of t.npcs || []) if (own(WHO, q[0])) S.add(q[0]); return S.size ? Object.keys(WHO).filter(k => S.has(k)) : ['smith', 'tailor', 'jeweler', 'merchant', 'teleporter', 'seria', 'mkguide']; }
  /* the recipes as they would stand: next(key) = the value of then */
  rows(next, xs) { const L = []; for (const k of BASE.keys()) { const v = next(k); if (v.on) L.push(row(k, v)); } for (const k of xs) { const v = next(k); if (v.on && v.out) L.push(row(k, v)); } return L; }
  xs() { return [...this.own.m.craft.keys()].filter(isX); }
  check(next, ch) { const err = [], warn = [], nm = id => IT[id].n, here = new Set(this.people());
    for (const c of ch) { const v = c.v; if (!v.on || c.back) continue; if (!here.has(v.who)) err.push(`${nm(v.out)}: ${WHO[v.who]}은(는) 지금 마을에 없어요. 다른 엔피시를 골라 주세요.`.replace(/([가-힣])은\(는\)/, (m, a) => a + ((a.charCodeAt(0) - 0xAC00) % 28 ? '은' : '는'))); }
    if (err.length) return { err: [...new Set(err)], warn };
    const xs = new Set(this.xs()), was = this.rows(k => this.own.cur('craft', k), xs); for (const c of ch) if (isX(c.key)) xs.add(c.key); const is = this.rows(next, xs), mine = new Set(ch.filter(c => c.v.on).map(c => c.key));
    /* bought at the shop, made and sold again with a gain */
    if (this.shop) { const S = k => this.own.cur('shop', k), a = this.shop.loops(S, was), b = this.shop.loops(S, is); for (const [k, s] of b) if (!a.has(k) || s.gain > a.get(k).gain) warn.push(s.s);
      /* not endless, for its materials come from hunting, but every one made is worth more at the shop than what went into it */
      const gain = r => { const sv = k => (S(k) || {}).sv || 0; return sv(r[2]) * r.n - r[3] - r.slice(4).reduce((t, [m, n]) => t + sv(m) * n, 0); }, G0 = new Map(was.map(r => [r.k, gain(r)])), end = new Set([...b.keys()].map(k => k.split('|')[0]));
      for (const r of is) { const g = gain(r); if (mine.has(r.k) && !end.has(r[2]) && g > 0 && g > Math.max(0, G0.has(r.k) ? G0.get(r.k) : 0)) warn.push(`${nm(r[2])}: 재료를 그냥 파는 것보다 만들어 되파는 쪽이 한 번에 ${num(g)} 루엔 더 남아요. 사냥으로 버는 루엔이 그만큼 늘어요.`); } }
    /* one kind of material that comes back as more of itself */
    const A = more(was), B = more(is); for (const [id, x] of B) if (!A.has(id) || x < A.get(id)) warn.push(`${nm(id)}: 제작을 되풀이하면 ${nm(id)} 1개가 ${num(Math.floor(100 / x) / 100)}개로 늘어나요. 끝없이 불릴 수 있어요.`);
    /* what no one can get */
    const G = this.got(is); for (const r of is) if (mine.has(r.k)) { const L = r.slice(4).filter(([m]) => !G.has(m)).map(([m]) => nm(m)); if (L.length) warn.push(`${nm(r[2])}: ${L.join(', ')}은(는) 지금 게임에서 얻을 곳이 없어요.`.replace(/([가-힣A-Za-z0-9)])은\(는\)/, (m, a) => { const c = a.charCodeAt(0) - 0xAC00; return a + (c >= 0 && c < 11172 && c % 28 ? '은' : '는'); })); }
    return { err, warn: [...new Set(warn)] }; }
  /* what can be had on the open land: what its monsters drop, what the shops sell, and what is made of that */
  got(L) { const G = new Set(), w = this.world(), D = this.own.K.drop, open = D && D.places ? D.places().open : null; for (const id of SHOP_USE) G.add(id); for (const id in IT) if (IT[id].pr > 0 && !IT[id].st) G.add(id); if (!w) { for (const id in T) if (okOut(id)) G.add(id); return G; }
    const DP = GD.DPOOL || {}, put = id => { if (id === '@s') { G.add('tp_home'); G.add('tp_rand'); } else if (id === '@z') { G.add('bless'); G.add('holy'); } else if (id[0] === '@') for (const i of DP[id.slice(1)] || []) G.add(i); else G.add(id); };
    const { baseOf } = require('./owndrop'); for (const t of open || []) { if (!E.MT[t]) continue; const O = E.OWN.get(t); for (const r of (O ? O.L : baseOf(t)).concat(O ? O.X : (GD.XDROP || {})[t] || [])) if (r && r[0] && r[1] > 0) put(String(r[0])); }
    for (let i = 0, n = -1; i < 12 && n !== G.size; i++) { n = G.size; for (const r of L) if (r.slice(4).every(([m]) => G.has(m))) G.add(r[2]); } return G; }
  val(key, v) { if (!v.out) return '없음'; return `${v.on ? '' : '끔, '}${WHO[v.who]}, ${v.n > 1 ? num(v.n) + '개, ' : ''}비용 ${num(v.fee)}, ${v.m.map(([m, n]) => `${IT[m].n} ${num(n)}`).join(' · ')}`; }
  say(key, v) { return v.out ? `${IT[v.out].n} 제작${isX(key) ? '(새로 만듦)' : ''}: ${this.val(key, v)}` : '새 제작: 없음'; }
  // into the game's own list, always from the first one; what the owner made comes after it
  apply(map) { this.map = map; RCP.length = 0; for (const b of ROWS) { b.r.length = 0; b.r.push(...b.v.map(x => Array.isArray(x) ? x.slice() : x)); b.r.n = b.n; RCP.push(b.r); const v = map.get(b.r.k); if (v) { b.r.length = 0; b.r.push(...row(b.r.k, v)); b.r.n = v.n; } }
    for (const k of [...map.keys()].filter(isX).sort((a, b) => a.slice(1) - b.slice(1))) { const v = map.get(k); if (v.on) RCP.push(row(k, v)); } }
  // for the page: only what is not as shipped
  pub() { const o = {}; for (const [k, v] of this.map) if (v.on || !isX(k)) o[k] = [v.on ? v.who : 'off', v.out, v.n, v.fee, v.m]; return o; }
  view() { const K = [...BASE.keys(), ...this.xs().sort((a, b) => a.slice(1) - b.slice(1))], items = {}, cur = k => this.own.cur('craft', k), G = this.got(this.rows(cur, this.xs())); for (const id in T) if (okOut(id)) items[id] = { ...T[id], n: IT[id].n, sv: IT[id].sv || 0, lv: LV[id] || 0, ...(okMat(id) ? { mt: 1 } : {}), ...(G.has(id) ? {} : { no: 1 }) };
    for (const v of BASE.values()) for (const id of [v.out, ...v.m.map(x => x[0])]) if (!items[id]) items[id] = { n: IT[id].n, k: IT[id].k, wt: '', cls: '', sv: IT[id].sv, c: ['etc', ''], ...(IT[id].st ? { st: 1 } : {}), ...(G.has(id) ? {} : { no: 1 }), old: 1 };
    const kept = this.kept ? [...new Set(this.kept())].filter(isX) : [], used = new Set(kept); let free = 1; while (this.own.m.craft.has('x' + free) || used.has('x' + free)) free++;
    return { rev: this.own.rev, who: this.people().map(k => [k, WHO[k]]), names: WHO, max: { fee: FMAX, n: NMAX, q: QMAX, m: MMAX, x: XMAX }, free, kept, items, list: K.map(k => { const v = cur(k); return { k, v, d: this.def(k), x: isX(k) ? 1 : 0 }; }).filter(r => r.v.out) }; }
}
const row = (k, v) => E.rcMark([v.on ? v.who : 'off', '', v.out, v.fee, ...v.m.map(x => x.slice())], k, v.n);
/* how much of a thing it takes to get one of the same thing back, by whatever way: less than one, and it grows out of nothing. Only ways that go through this one thing alone */
function more(L) { const o = new Map(), M = new Set(L.flatMap(r => r.slice(4).map(x => x[0]))); for (const id of M) { const C = new Map([[id, 1]]); let best = Infinity; for (let i = 0; i < 8; i++) { let ch = 0; for (const r of L) { let s = 0; for (const [m, n] of r.slice(4)) s += n * (C.has(m) ? C.get(m) : Infinity); s /= r.n; if (r[2] === id) { if (s < best) { best = s; ch = 1; } } else if (s < (C.has(r[2]) ? C.get(r[2]) : Infinity)) { C.set(r[2], s); ch = 1; } } if (!ch) break; } if (best < 1 - 1e-9) o.set(id, best); } return o; }
module.exports = { OwnCraft, WHO, BASE };
