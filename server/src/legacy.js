'use strict';
// Things the game no longer has, cleared out of what is stored (run once at start; doing it again changes nothing):
//   · 확인 주문서 / 해제 주문서 — gone with blessed, cursed and unidentified gear. Wherever one still lies (a bag, a
//     blood pledge's storehouse, the market, a stall) it is removed and its owner gets its shop price in 루엔.
//   · the "blessed" / "unidentified" marks on gear are dropped, so a piece is the same piece before and after.
//   · an enchant level, a count or a sum that is no plain number ("9" for 9, below zero) becomes what the server has always counted it as. The game never writes one: only a tampered save did.
//   · a character above the level cap comes back at the cap (before release).
//   · the item market (거래소) is closed: every listing goes back to its owner's bag with the 루엔 waiting on it.
//   · a ranger from before the arrows (V416) gets, once, as many as a new one begins with (_sv.ar).
//   · anything else whose id the game does not know is removed from the shared places, where it could only break a list.
const { GD, IT, int, LV_CAP, give, tagOf, tidyItem, tidySave } = require('./econ');
const OLD = { ident: 28, uncurse: 80 };
const clean = b => { if (!b || typeof b !== 'object') return 0; const ch = tidyItem(b); if (b.bl != null || b.un != null) { delete b.bl; delete b.un; return 1; } return ch; };

function cleanup(db) {
  const d = db.d, has = t => !!d.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?").get(t), out = { chars: 0, refund: 0, removed: 0 };
  const owed = new Map(), owe = (cid, g) => { if (cid && g > 0) owed.set(cid, (owed.get(cid) || 0) + g); }, val = (id, n) => (OLD[id] || 0) * Math.max(1, int(n) || 1);
  d.exec('BEGIN');
  try {
    if (has('guilds')) { const up = d.prepare('UPDATE guilds SET wh = ? WHERE gid = ?'); for (const g of d.prepare('SELECT gid, wh FROM guilds').all()) { let W, ch = 0; try { W = JSON.parse(g.wh); } catch (e) { W = []; ch = 1; } if (!Array.isArray(W)) { W = []; ch = 1; }
      const keep = W.filter(o => { if (o && IT[o.id]) { ch += clean(o); return true; } if (o) owe(o.by, val(o.id, o.n)); out.removed++; ch = 1; return false; }); if (ch) up.run(JSON.stringify(keep), g.gid); } }
    if (has('market')) { const del = d.prepare('DELETE FROM market WHERE u = ?'), up = d.prepare('UPDATE market SET b = ? WHERE u = ?'); for (const r of d.prepare('SELECT u, cid, b, n, g FROM market').all()) { let b = null; try { b = JSON.parse(r.b); } catch (e) { }
      if (b && IT[b.id]) { if (clean(b)) up.run(JSON.stringify(b), r.u); continue; } owe(r.cid, (b ? val(b.id, r.n) : 0) + int(r.g)); del.run(r.u); out.removed++; } }
    if (has('stalls')) { const up = d.prepare('UPDATE stalls SET v = ? WHERE cid = ?'); for (const r of d.prepare('SELECT cid, v FROM stalls').all()) { let v; try { v = JSON.parse(r.v); } catch (e) { continue; } let ch = 0;
      const idOf = x => x && (x.b ? x.b.id : x.id), sift = (L, back) => Array.isArray(L) ? L.filter(x => { const id = idOf(x); if (id && IT[id]) { ch += clean(x.b || x); return true; } owe(r.cid, back(x, id)); out.removed++; ch = 1; return false; }) : L;
      v.sell = sift(v.sell, (x, id) => val(id, x && x.n)); v.buy = sift(v.buy, x => int(x && x.esc)); v.got = sift(v.got, (x, id) => val(id, x && x.n)); if (ch) up.run(JSON.stringify(v), r.cid); } }
    /* the item market is closed: whatever was still listed goes back into its owner's bag (over the bag's size if need be - nothing is lost), with the 루엔 that waited on it */
    const back = new Map(); if (has('market')) { for (const r of d.prepare('SELECT u, cid, b, n, g FROM market').all()) { let b = null; try { b = JSON.parse(r.b); } catch (e) { } owe(r.cid, int(r.g)); if (b && IT[b.id] && int(r.n) > 0) { if (!back.has(r.cid)) back.set(r.cid, []); back.get(r.cid).push([b, int(r.n)]); out.market = (out.market || 0) + 1; } } d.exec('DELETE FROM market'); }
    const up = d.prepare('UPDATE chars SET data = ?, lv = ? WHERE cid = ?');
    for (const r of d.prepare('SELECT cid, ch, data FROM chars').all()) { let D; try { D = JSON.parse(r.data); } catch (e) { continue; } if (!D || typeof D !== 'object') continue; let ch = tidySave(D), g = owed.get(r.cid) || 0; owed.delete(r.cid);
      if (Array.isArray(D.bag)) { const n0 = D.bag.length; D.bag = D.bag.filter(b => { if (b && OLD[b.id]) { g += val(b.id, b.n); return false; } ch += clean(b); return true; }); if (D.bag.length !== n0) ch = 1; }
      if (D.eq && typeof D.eq === 'object') for (const s in D.eq) ch += clean(D.eq[s]);
      for (const [b, n] of back.get(r.cid) || []) { if (!Array.isArray(D.bag)) D.bag = []; if (IT[b.id].st) give(D, b.id, n); else { const o = Object.assign({}, b); delete o.n; D.bag.push(o); } ch = 1; }
      if (D.eq && tagOf(D.ch || r.ch, D.job) === 'archer' && !(D._sv && D._sv.ar)) { D._sv = D._sv && typeof D._sv === 'object' ? D._sv : { gs: 0 }; D._sv.ar = 1; give(D, 'arw', GD.ARW0); out.arrows = (out.arrows || 0) + 1; ch = 1; }
      if (int(D.lv) > LV_CAP) { D.lv = LV_CAP; D.exp = 0; ch = 1; }
      if (g) { D.gold = int(D.gold) + g; out.refund += g; ch = 1; } if (ch) { D._sv = D._sv && typeof D._sv === 'object' ? D._sv : { gs: 0 }; D._sv.gs = (int(D._sv.gs) || 0) + 1;   /* a newer save number: a phone left open since before the restart cannot write its old bag and 루엔 over what was just given back */
        up.run(JSON.stringify(D), Math.max(1, int(D.lv)), r.cid); out.chars++; } }
    d.exec('COMMIT');
  } catch (e) { d.exec('ROLLBACK'); throw e; }
  return out;
}
module.exports = { cleanup, OLD };
