'use strict';
// 직접 지정: 사냥터마다 어느 몬스터가 얼마나 자주 나오나. key = 땅|몬스터, 값 = { c: 0 상 · 1 중 · 2 하 }. key = 'share', 값 = { s: [상, 중, 하] } (합 100).
//   바꾼 것은 다음에 태어나는 몬스터부터 쓰인다. 뽑는 셈은 regen.js. 동물과 우두머리는 여기에 없다.
const RG = require('./regen'), E = require('./econ'), { GD, IT, MT, GEARK } = E, { baseOf, perHour } = require('./owndrop'), { cat } = require('./stats'), { keyOf } = require('./tune');
const CN = ['상', '중', '하'], CSAY = ['상 (가장 자주 나옴)', '중', '하 (드물게 나옴)'], XDROP = GD.XDROP || {}, DPOOL = GD.DPOOL || {}, SURE = 0.15, num = n => n.toLocaleString('en-US'), split = key => { const i = key.lastIndexOf('|'); return [key.slice(0, i), key.slice(i + 1)]; };
// what one of a kind is worth: gold (the mean of many rolls, always the same ones) and EXP
const WORTH = new Map(), worth = k => { let w = WORTH.get(k); if (!w || w.T !== MT[k]) { let s = 0, a = 7; const R = () => (a = a * 16807 % 2147483647) / 2147483647, N = 20000; for (let i = 0; i < N; i++) s += E.goldRoll({ type: k }, MT[k], 0, 1, R)[0]; WORTH.set(k, w = { T: MT[k], g: s / N, e: MT[k].exp * (MT[k].tank || 1) }); } return w; };
// an hour on a ground where the kinds come up with these chances (Map kind → p): gold and EXP
function hour(P) { let g = 0, e = 0, t = 0; for (const [k, p] of P) { const w = worth(k); g += p * w.g; e += p * w.e; t += p / perHour(MT[k]); } return t > 0 ? { g: g / t, e: e / t } : { g: 0, e: 0 }; }

class OwnRegen {
  constructor({ tune, weekly, skc, world, now } = {}) { this.name = '사냥터 몬스터'; this.still = 0; this.tune = tune || null; this.weekly = weekly || null; this.skc = skc || null; this.world = world || (() => null); this.now = now || Date.now; }
  // the places that have monsters, each with its own classes and chances: { id, n, lv, hi, z, m } (regen.js name: two of one name whose monsters are not the same are two places). Without a map: the grounds of the first table
  places() { const w = this.world(); if (this.G && this.Gw === w) return this.G; const G = new Map(), Zs = w ? w.zones || [] : Object.keys(RG.RGN.z).map(n => ({ n, m: RG.RGN.z[n].flat() })); this.Gw = w; RG.name(Zs);
    for (const z of Zs) { const m = RG.kindsOf(z), id = RG.idOf(z); if (!m.length) continue; const lv = z.lv || 1, hi = z.hi || lv, p = G.get(id); if (p) { p.lv = Math.min(p.lv, lv); p.hi = Math.max(p.hi, hi); } else G.set(id, { id, n: z.n, lv, hi, z, m }); } return this.G = [...G.values()]; }
  has(key) { if (key === 'share') return true; const [n, k] = split(key), g = this.places().find(g => g.id === n); return !!g && g.m.includes(k); }
  // a line kept under the bare name of two places: one for each of them that has the monster
  parts(key) { const [n, k] = split(key), L = this.places().filter(g => g.n === n && g.id !== n && g.m.includes(k)); return L.length ? L.map(g => g.id + '|' + k) : null; }
  def(key) { return key === 'share' ? { s: RG.RGN.sh.slice() } : { c: RG.firstOf(...split(key)) }; }
  norm(key, v) { if (!v || typeof v !== 'object') return null; if (key === 'share') return Array.isArray(v.s) && v.s.length === 3 && v.s.every(n => Number.isInteger(n) && n >= 0 && n <= 100) ? { s: v.s.slice() } : null; return [0, 1, 2].includes(v.c) ? { c: v.c } : null; }
  // the chances of a ground with these values
  odds(g, next) { const L = [[], [], []]; for (const k of g.m) L[next(g.id + '|' + k).c].push(k); return RG.real(L, next('share').s, RG.MATE * (g.z.mo || 1)); }
  check(next, ch) { const err = [], warn = [], sh = next('share').s, all = ch.some(c => c.key === 'share'), cur = k => this.own.cur('regen', k); if (sh[0] + sh[1] + sh[2] !== 100) err.push(`나오는 비율을 모두 더하면 100이어야 해요. 지금은 ${sh[0] + sh[1] + sh[2]}이에요.`);
    else for (const g of this.places()) { if (!all && !ch.some(c => split(c.key)[0] === g.id)) continue; const A = this.odds(g, cur), B = this.odds(g, next), a = hour(A), b = hour(B), gone = g.m.filter(k => !(B.get(k) > 0) && A.get(k) > 0);
      if (gone.length) warn.push(`${g.id}: ${gone.map(k => MT[k].name).join(', ')} - 이제 아예 나오지 않아요. 거기서만 나오는 물건도 함께 안 나와요.`);
      const say = (w, x, y) => { const r = x > 0 ? y / x - 1 : 0; if (Math.abs(r) > SURE) warn.push(`${g.id}: 1시간 사냥으로 얻는 ${w}이 지금보다 ${Math.round(Math.abs(r) * 100)}% ${r > 0 ? '늘어요' : '줄어요'} (약 ${num(Math.round(x))} → ${num(Math.round(y))}).`); }; say('루엔', a.g, b.g); say('경험치 양', a.e, b.e); }
    return { err, warn }; }
  val(key, v) { return key === 'share' ? `상 ${v.s[0]} · 중 ${v.s[1]} · 하 ${v.s[2]}` : CSAY[v.c]; }
  say(key, v) { if (key === 'share') return '나오는 비율: ' + this.val(key, v); const [n, k] = split(key); return `${n} · ${MT[k].name} Lv${MT[k].lv}: ${this.val(key, v)}`; }
  apply(map) { this.map = map; this.places(); RG.SET.of.clear(); RG.SET.sh = null; for (const [key, v] of map) if (key === 'share') { if (v.s[0] + v.s[1] + v.s[2] === 100) RG.SET.sh = v.s; } else RG.SET.of.set(key, v.c); RG.SET.v++; }
  pub() { return undefined; }   /* the server alone draws: nothing of this goes to the players */
  // the good things a monster gives, as they come now: [name, one in how many, what: L 명품, B 스킬북, S 강화 주문서, G 장비, 1 where a week's number is set]
  good(k) { const T = MT[k], O = E.OWN.get(k), K = this.skc, U = this.tune, W = this.weekly || this.own && this.own.K.drop && this.own.K.drop.weekly, t = this.now(), L = [], svOf = id => id[0] === '@' ? (P => P.length ? P.reduce((a, i) => a + IT[i].sv, 0) / P.length : 0)((DPOOL[id.slice(1)] || []).filter(i => IT[i])) : IT[id].sv || 0;
    const put = (r, own) => { const id = r[0]; if (!id || id[0] !== '@' && !IT[id]) return; const bk = /^bk_/.test(id), c = cat(id, false), kind = r[5] === 'L' || c === 'lux_mob' ? 'L' : bk ? 'B' : id === 'scrA' || id === 'scrW' ? 'S' : GEARK(id) ? 'G' : ''; if (!kind) return; let rr = r, p = r[1]; const set = own && r[6], wk = !set && r[5];
      if (bk && K) { const g = K.chance(id, false); if (g === 0) return; if (g > 0 && !set) { rr = r.slice(); rr[1] = p = g; } } const key = !set && U ? keyOf(rr, false) : null, mul = (key ? U.mult(key) : 1) * (bk && wk && K ? K.weekMul(id) : 1); if (wk && W) { const q = W.p('draen', rr, T, t, mul); if (q >= 0) p = q; } else p = Math.min(1, p * mul);
      if (p > 0) L.push([id[0] === '@' ? '장비 묶음 ' + id.slice(1) : IT[id].n, Math.max(1, Math.round(1 / p)), kind, wk ? 1 : 0, svOf(id)]); };
    if (O) { for (const r of O.L) if (r) put(r, 1); for (const r of O.X) put(r); } else { for (const r of baseOf(k)) if (r) put(r); for (const r of XDROP[k] || []) put(r); } if (K && K.auto && K.auto[k]) for (const [id, p] of K.auto[k]) if (!(O && O.M.has(id))) put([id, p]);
    const by = q => L.filter(x => x[2] === q).sort((a, b) => b[4] - a[4]); return [...by('L'), ...by('B'), ...by('S'), ...by('G').slice(0, 3)].map(x => x.slice(0, 4)); }
  view() { const M = {}, lk = z => z.lk ? 1 : 0, G = this.places().slice().sort((a, b) => a.lv - b.lv || a.hi - b.hi).map(g => ({ id: g.id, n: g.n, lv: g.lv, hi: g.hi, lk: lk(g.z), w: RG.MATE * (g.z.mo || 1), L: g.m.map(k => { if (!M[k]) { const w = worth(k); M[k] = { n: MT[k].name, lv: MT[k].lv, ag: MT[k].aggro ? 1 : 0, g: Math.round(w.g * 10) / 10, e: w.e, h: perHour(MT[k]), d: this.good(k) }; } const key = g.id + '|' + k; return [k, this.own.cur('regen', key).c, this.def(key).c, this.map.has(key) ? 1 : 0]; }) }));
    return { rev: this.own.rev, names: CN, share: this.own.cur('regen', 'share').s, share0: RG.RGN.sh, grounds: G, mobs: M }; }
}
module.exports = { OwnRegen, hour, worth };
