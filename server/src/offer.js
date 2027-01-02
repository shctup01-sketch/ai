'use strict';
// 도감에 바치기: 물건 하나와 루엔을 내면 그 칸이 금테로 남는다. 사냥터와 던전 층마다 한 쪽이고, 한 쪽을 채우면 이름 테두리 하나를 얻는다. 능력치, 드랍, 경험치는 그대로다.
//   ofsee           쪽마다 모을 물건과 지금까지 바친 것: { c, P: [[이름, 레벨, [물건 …], 채웠나] …], i, w }
//   offer {id, c}   물건 하나를 바친다 (강화하지 않은 것만, 낀 것은 아니다). c: 화면에 적힌 값 (지금 값과 다르면 아무 일도 없다)
//   offr {n}        채운 쪽의 테두리를 이름에 두른다 ('': 벗는다)
// 캐릭터의 저장에 of = { i: [바친 물건], p: [채운 쪽], w: 두른 쪽 }로 남고, 여기서만 바뀐다 (api.js GUARDED, econ.js guard).
// 쪽은 지금 열린 땅의 몬스터가 주는 것에서 저절로 나온다. 나중에 주는 것이 늘어도 채운 쪽은 채운 그대로다.
const E = require('./econ'), RG = require('./regen'), { GD, IT, int } = E, { RUEN } = require('./ruen');
const HOLD = new Set(GD.HOLD || []), POOL = GD.DPOOL || {}, MOST = 400;
// what may be given: weapons, armour, jewels, materials. Not a book, nothing of the cash shop, nothing kept back, no compass of the old dungeons
const fits = id => typeof id === 'string' && Object.prototype.hasOwnProperty.call(IT, id) && !!IT[id].n && IT[id].k !== 'use' && !HOLD.has(id) && !/^(c_|pet_|bk_|cp_|cmp_)/.test(id);
const plain = b => !!b && int(b.en) === 0 && !b.mg;
const state = d => { const o = d && d.of && typeof d.of === 'object' ? d.of : {}, L = v => Array.isArray(v) ? v.filter(x => typeof x === 'string').slice(0, MOST) : []; return { i: L(o.i), p: L(o.p), w: typeof o.w === 'string' ? o.w : '' }; };
const worn = d => { const s = state(d); return s.w && s.p.includes(s.w) ? s.w : ''; };

class Offer {
  // world: () => the land as it stands · legend: () => the pieces that are 전설급 now
  constructor({ world, legend } = {}) { this.world = world || (() => null); this.legend = legend || (() => []); }
  // every ground that is open, the easiest first: [name, level, things]
  pages() { const w = this.world(), { baseOf } = require('./owndrop'), lg = new Set(this.legend()), M = new Map(); if (!w) return [];
    for (const z of w.zones || []) { if (!Array.isArray(z.m) || z.lk) continue; const q = M.get(z.n) || { n: z.n, lv: z.lv, s: new Set() }; q.lv = Math.min(q.lv, z.lv); M.set(z.n, q); const C = RG.chances(RG.lists(z), RG.shares());
      for (const t of new Set(z.m)) { if (!E.MT[t] || C.has(t) && !(C.get(t) > 0)) continue;   /* a kind that is not born there now */
        const O = E.OWN.get(t); for (const r of (O ? O.L : baseOf(t)).concat(O ? O.X : (GD.XDROP || {})[t] || [])) { if (!r || !(r[1] > 0) || r[5] === 'L') continue;   /* L: a piece of which the whole server sees one a week or so (weekly.js): it may be given, and no page waits for it */
        const k = String(r[0]); for (const id of k[0] === '@' ? POOL[k.slice(1)] || [] : [k]) if (fits(id) && !lg.has(id)) q.s.add(id); } } }
    const at = id => (IT[id].k === 'mat' ? 1 : 0); return [...M.values()].filter(q => q.s.size).sort((a, b) => a.lv - b.lv).map(q => [q.n, q.lv, [...q.s].sort((a, b) => at(a) - at(b) || int(IT[a].sv) - int(IT[b].sv) || (a < b ? -1 : 1))]); }
  // pages that have become full are written down
  sync(s, P) { const had = new Set(s.i), now = []; for (const [n, , L] of P) if (!s.p.includes(n) && L.every(id => had.has(id))) { s.p.push(n); now.push(n); } return now; }
  op_ofsee(d) { const s = state(d), P = this.pages(); if (this.sync(s, P).length) d.of = s; return { r: { c: RUEN.of, P: P.map(([n, lv, L]) => [n, lv, L, s.p.includes(n) ? 1 : 0]), i: s.i, w: worn(d) } }; }
  op_offer(d, a) { const id = String(a.id || ''), P = this.pages(), s = state(d), c = RUEN.of; if (!fits(id) || this.legend().includes(id)) return { err: 'of_not' }; if (s.i.includes(id)) return { err: 'of_did' }; if (int(a.c) !== c) return { err: 'price', c };
    const bag = Array.isArray(d.bag) ? d.bag : [], j = bag.findIndex(b => b && b.id === id && plain(b)); if (j < 0) return { err: bag.some(b => b && b.id === id) ? 'of_en' : d.eq && Object.values(d.eq).some(e => e && e.id === id) ? 'of_worn' : 'of_none' };
    if (int(d.gold) < c) return { err: 'gold' }; if (s.i.length >= MOST) return { err: 'of_not' }; d.gold = int(d.gold) - c; const b = bag[j]; if (IT[id].st && int(b.n) > 1) b.n = int(b.n) - 1; else bag.splice(j, 1);
    s.i.push(id); const full = this.sync(s, P); d.of = s; return { r: { id, c, full } }; }
  op_offr(d, a) { const s = state(d), n = String(a.n || ''); this.sync(s, this.pages()); if (n && !s.p.includes(n)) return { err: 'of_page' }; s.w = n; d.of = s; return { r: { w: n } }; }
}
module.exports = { Offer, fits, state, worn };
