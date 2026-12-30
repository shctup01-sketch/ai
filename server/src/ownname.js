'use strict';
// 직접 지정: 아이템과 세트의 이름. key = 아이템, 또는 set:세트. 값 = { n }. 셈은 모두 안쪽 번호로 하고 이름은 보이기만 한다
//   스킬북은 스킬의 이름을 따라가고, 캐시 상점의 물건과 루엔은 여기서 바꾸지 않는다
const { GD, IT } = require('./econ'), { LV } = require('./ownshop'), SETS = GD.SETS || {};
const OUT = id => /^(bk_|c_|pet_)/.test(id) || ['gold', 'bl_test', 'sw_thunder', 'pixie1'].includes(id), TWIN = { pixie: ['pixie1'] };   /* TWIN: the same thing under a second number */
const N0 = {}; for (const id in IT) if (IT[id].n && !OUT(id)) N0[id] = IT[id].n; for (const s in SETS) if (SETS[s].name) N0['set:' + s] = SETS[s].name;
const KEYS = Object.keys(N0), MAX = 16, OKC = /^[가-힣A-Za-z0-9 ()·-]+$/, KN = { set: '세트', wpn: '무기', arm: '방어구', acc: '장신구', mat: '재료', use: '물약 · 주문서' };
const kindOf = key => { if (key.slice(0, 4) === 'set:') return 'set'; const k = IT[key].k; return k === 'wpn' || k === 'mat' || k === 'use' ? k : /^(neck|ring|ear|belt)$/.test(k) ? 'acc' : 'arm'; };
// what may be a name (the monsters' too), or null
const nameOk = s => { if (typeof s !== 'string') return null; const n = s.normalize('NFC').trim(); return n.length >= 1 && n.length <= MAX && OKC.test(n) && !/ {2}/.test(n) && /[가-힣A-Za-z0-9]/.test(n) ? n : null; };
class OwnName {
  constructor() { this.name = '아이템 이름'; }
  has(key) { return Object.prototype.hasOwnProperty.call(N0, key); }
  def(key) { return { n: N0[key] }; }
  norm(key, v) { const n = v && typeof v === 'object' ? nameOk(v.n) : null; return n ? { n } : null; }
  // no two of a kind by one name: those that share theirs as shipped may go on
  check(next, ch) { const err = []; for (const c of ch) { const n = c.v.n, k = kindOf(c.key); for (const q of KEYS) if (q !== c.key && kindOf(q) === k && next(q).n === n && !(N0[q] === n && N0[c.key] === n)) { err.push(`이미 쓰는 이름이에요: 「${n}」 (${KN[k]}${N0[q] !== n ? ', 처음 이름 ' + N0[q] : ''})`); break; } } return { err, warn: [] }; }
  val(key, v) { return `「${v.n}」`; }
  say(key, v) { return `${N0[key]}: 이름 「${v.n}」`; }
  first(key) { return `「${N0[key]}」`; }
  apply(map) { for (const key of KEYS) { const n = map.has(key) ? map.get(key).n : N0[key]; if (key.slice(0, 4) === 'set:') SETS[key.slice(4)].name = n; else for (const id of [key, ...TWIN[key] || []]) if (IT[id]) IT[id].n = n; } }
  pub() { const o = {}; for (const [key, v] of this.own.live('iname')) o[key] = v.n; return o; }
  view() { const items = {}; for (const key of KEYS) items[key] = { n: this.own.cur('iname', key).n, d: N0[key], k: kindOf(key), lv: LV[key] || 0 }; return { rev: this.own.rev, max: MAX, items }; }
}
module.exports = { OwnName, N0, KEYS, nameOk, NAMEMAX: MAX };
