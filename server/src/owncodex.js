'use strict';
// 직접 지정: 게임 백과사전의 「아이템」 칸. 오너가 고른 물건만, 고른 순서 그대로 보인다. 처음에는 비어 있다.
//   key = items 하나뿐, 값 = { l: [물건, ...] }
const { IT } = require('./econ'), { things } = require('./owndrop'), T = () => things(), ok = id => typeof id === 'string' && id[0] !== '@' && id !== '$' && Object.prototype.hasOwnProperty.call(T(), id), KEY = 'items';
class OwnCodex {
  constructor() { this.name = '백과사전'; this.still = 1; }
  has(key) { return key === KEY; }
  def() { return { l: [] }; }
  /* kept: a list written down before; a thing no longer in the game falls out of it and the rest stays */
  norm(key, v, kept) { const l = v && typeof v === 'object' ? v.l : null; if (!Array.isArray(l) || l.length > 2000) return null; if (kept) return { l: [...new Set(l)].filter(ok) }; return l.every(ok) && new Set(l).size === l.length ? { l: l.slice() } : null; }
  /* what is in the kept list and not shown for now (kept back, index.html HOLD) stays in it, each after the one it stood behind */
  ext(key, v, by, back) { if (back) return v; const r = this.own.m.codex.get(KEY), was = r && r.v && Array.isArray(r.v.l) ? r.v.l : [], l = v.l.slice(); was.forEach((id, i) => { if (typeof id !== 'string' || ok(id) || !Object.prototype.hasOwnProperty.call(IT, id) || l.includes(id)) return; let at = 0; for (let j = i - 1; j >= 0 && !at; j--) at = l.indexOf(was[j]) + 1; l.splice(at, 0, id); }); return { l }; }
  check() { return { err: [], warn: [] }; }
  val(key, v) { return v.l.length ? `${v.l.length}가지` : '비어 있음'; }
  say(key, v) { return `백과사전 아이템: ${this.val(key, v)}${v.l.length ? ' (' + v.l.slice(0, 5).map(i => T()[i].n).join(', ') + (v.l.length > 5 ? ' …' : '') + ')' : ''}`; }
  apply() {}
  pub() { return this.own.cur('codex', KEY).l; }
  /* set: things the owner has set something of (numbers, name, price, or who drops them) */
  view() { const A = T(), set = new Set(), m = this.own.m; for (const k of ['item', 'iname', 'shop']) for (const id of (m[k] || new Map()).keys()) set.add(id); for (const key of (m.drop || new Map()).keys()) set.add(key.slice(key.indexOf('|') + 1)); const items = {}; for (const id in A) if (ok(id)) items[id] = { ...A[id], ...(set.has(id) ? { set: 1 } : {}) };
    return { rev: this.own.rev, l: this.pub(), items }; }
}
module.exports = { OwnCodex };
