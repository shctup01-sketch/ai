'use strict';
// Potions drunk, as the HP count of live.js (vit) hears of them: the page says "one was drunk" (qf), and it holds as far as the saved bag had such potions and no quicker than they can be drunk.
// What a potion gives is then added to what the HP may rise by.
//   client -> server   qf {k}   1 hp1 · 2 hp2 · 3 hp3
// A save and the word of it come by two ways, in either order: owed = drunk, and not yet missing from a save; pre = missing from a save, and not yet told
const E = require('./econ'), { IT } = E, POTS = ['hp1', 'hp2', 'hp3'], POT_S = 1.5, SAVED = 3;
class Quaff {
  constructor(o = {}) { this.of = new Map(); this.char = o.char || (() => null); this.now = o.now || (() => Date.now() / 1000); }
  load(cid, d, n) { let o = this.of.get(cid); if (!o) { if (this.of.size > 20000) this.of.delete(this.of.keys().next().value); this.of.set(cid, o = { n: [0, 0, 0], owed: [0, 0, 0], ot: [0, 0, 0], pre: [0, 0, 0], pt: 0, b: SAVED, bt: 0, look: 0 }); } o.n = n || Quaff.count(d); return o; }
  // api.js: a save was kept over another: how many of each there were before it, and how many in it
  static count(d) { return POTS.map(k => E.have(d, k)); }
  gone(cid, was, is) { const t = this.now(); let o = this.of.get(cid); if (!o) { if (!was.some((n, i) => n > is[i])) return; o = this.load(cid, null, is); }
    for (let i = 0; i < 3; i++) { const u = was[i] - is[i]; if (!(u > 0)) continue; const a = Math.min(u, o.owed[i]); o.owed[i] -= a; if (u > a) { o.pre[i] = (t - o.pt < 30 ? o.pre[i] : 0) + u - a; o.pt = t; } } }
  saved(cid, d) { if (this.of.has(cid)) this.load(cid, d); }
  // how much HP the potion just drunk may give, 0 when there was none
  drink(cid, k, now) { const i = (k | 0) - 1, it = IT[POTS[i]]; if (!it || !it.heal) return 0; let o = this.of.get(cid); const look = () => { const d = this.char(cid); if (!d) return false; o = this.load(cid, d); o.look = now; return true; };
    if (!o && !look()) return 0; o.b = Math.min(SAVED, o.b + (now - o.bt) / (POT_S * 0.95)); o.bt = now; if (o.b < 1) return 0;
    const ok = () => { if (o.owed[i] && now - o.ot[i] > 600) { o.owed[i]--; o.ot[i] = now; } if (o.pre[i] > 0 && now - o.pt < 30) { o.pre[i]--; return true; } if (o.n[i] - o.owed[i] < 1) return false; o.owed[i]++; o.ot[i] = now; return true; };
    if (!ok()) { if (now - o.look < 1 || !look() || !ok()) return 0; } o.b--; return it.heal[1]; }
}
module.exports = { Quaff, POTS };
