'use strict';
// The druid's rework: a staff, healing, blessings and summons. What a character of before keeps, and in what shape.
//   · the ten two-handed weapons nobody can hold any more become the staff of the same standing, the enchant as it was - wherever they lie: worn, in a bag,
//     a blood pledge's storehouse, a stall (goods, orders, what waits to be collected), the closed market. (Goods on a trade table never leave the bag before the swap.)
//   · the mage's three heals are gone: whoever learned one, or still carries its book, gets what the book cost.
//   · a druid's own numbers (STR .. WIS) are the new table's; one who holds a bow puts it in the bag and takes up a staff.
// conv() is a plain function of one character and changes nothing the second time: what it looks for is no longer there. run(db) does it for everything stored, once at start
// (index.js, before anyone comes in); given() (api.js) does it again at each login, for a character that came by another way. The game has the same rules (mig2 in rpg/index.html).
const E = require('./econ'), { IT, int } = E;
const TO = { ax_wood: 'st_oak', mc_troll: 'st_crystal', gs_steel: 'st_silver', gs_oath: 'st_silver', ax_orc: 'st_orc', sp_lizard: 'st_spirit', gs_giant: 'st_frost', gs_obsid: 'st_obsid', mc_fire: 'st_flame', sp_garg: 'st_obsid' };
const HEAL = { m_heal: 0, m_gheal: 600000, m_mheal: 1200000 }, HBOOK = /^bk_mage_(m_heal|m_gheal|m_mheal)$/;   /* what each book cost in the shop */
const STATS = { str: 10, dex: 12, con: 14, int: 12, wis: 18, cha: 10 };

// back: where the spell book that had been put into such a weapon goes (마법 부여 is for a knight's sword; the staff cannot hold it, the book is not lost)
let back = null;
const swap = b => { if (!b || typeof b !== 'object' || !Object.prototype.hasOwnProperty.call(TO, b.id)) return 0; b.id = TO[b.id]; if (b.mg) { if (back && E.IMB.includes(b.mg)) back.push('bk_mage_' + b.mg); delete b.mg; } return 1; };
const each = (L, f) => { let n = 0; if (Array.isArray(L)) for (const x of L) n += swap(f ? f(x) : x); return n; };
const ofX = x => x && (x.b || x);
// pr: what the books cost, when the operator had set another price
function conv(d, ch, pr) {
  const o = { w: 0, g: 0, st: 0, bow: 0 }, cost = Object.assign({}, HEAL, pr || {}); if (!d || typeof d !== 'object') return o; ch = ch || d.ch; const cls = E.clsOf(ch), job = E.jobOf(ch, d.job);
  const B0 = back; back = []; o.w += each(d.bag); if (d.eq && typeof d.eq === 'object') for (const k in d.eq) o.w += swap(d.eq[k]);
  if (d.vd && typeof d.vd === 'object') { o.w += each(d.vd.sell, ofX); o.w += each(d.vd.got, ofX); each(d.vd.buy, ofX); }
  if (d.mk && typeof d.mk === 'object') o.w += each(d.mk.ls, ofX); if (d.gd && typeof d.gd === 'object') o.w += each(d.gd.wh, ofX);
  for (const id of back) { E.give(d, id, 1); o.w = o.w || 1; } back = B0;
  if (Array.isArray(d.bag)) d.bag = d.bag.filter(b => { const h = b && HBOOK.exec(b.id || ''); if (!h) return true; o.g += cost[h[1]] * Math.max(1, int(b.n) || 1); return false; });
  if (d.skl && typeof d.skl === 'object') for (const k in HEAL) if (Object.prototype.hasOwnProperty.call(d.skl, k)) { if (d.skl[k]) o.g += cost[k]; delete d.skl[k]; o.sk = 1; }
  for (const k in HEAL) { for (const q of ['qs', 'ab']) if (Array.isArray(d[q]) && d[q].includes(k)) d[q] = d[q].map(e => e === k ? null : e); if (d.ar && typeof d.ar === 'object') delete d.ar[k]; }
  if (cls === 'archer' && job === 'd') {
    if (!d.st || typeof d.st !== 'object' || Object.keys(STATS).some(k => d.st[k] !== STATS[k])) { d.st = Object.assign({}, STATS); o.st = 1; if (d.ar && typeof d.ar === 'object') { delete d.ar.n_wform; delete d.ar.n_bform; } }
    const w = d.eq && d.eq.wpn; if (w && IT[w.id] && IT[w.id].wt !== 'staff') { if (!Array.isArray(d.bag)) d.bag = []; d.bag.push(w); let j = -1; const v = b => int(IT[b.id].add) + int(b.en);
      d.bag.forEach((b, i) => { if (b && IT[b.id] && IT[b.id].wt === 'staff' && (j < 0 || v(b) > v(d.bag[j]))) j = i; }); d.eq.wpn = j < 0 ? { id: 'st_app', en: 0 } : d.bag.splice(j, 1)[0]; o.bow = 1; } }
  if (o.g) d.gold = E.num(d.gold) + o.g;
  if (o.w || o.g || o.st || o.bow) { const q = d.mg2 && typeof d.mg2 === 'object' ? d.mg2 : {}; d.mg2 = { w: int(q.w) + o.w, g: int(q.g) + o.g, st: q.st || o.st ? 1 : 0, bow: q.bow || o.bow ? 1 : 0 }; }   /* told to the player once, by the game, at the next login */
  o.any = o.w || o.g || o.st || o.bow || o.sk ? 1 : 0; return o; }
// the price the operator had set for a heal's book, if any
function prices(d) { const o = {}; try { for (const r of d.prepare("SELECT key, shop, price FROM skill_cfg WHERE key IN ('mage:m_heal', 'mage:m_gheal', 'mage:m_mheal')").all()) if (int(r.price) > 0 && int(r.shop)) o[r.key.slice(5)] = Math.max(int(r.price), HEAL[r.key.slice(5)]); } catch (e) {} return o; }

// is there anything to change? (looked for as text, before a whole read) and, if there is, a copy of the save file as it was: <file's folder>/backup/before-druid2-<time>.db
function needs(d, has) { const T = [['chars', 'data'], ['guilds', 'wh'], ['stalls', 'v'], ['market', 'b']], K = Object.keys(TO).concat(Object.keys(HEAL), Object.keys(HEAL).map(k => 'bk_mage_' + k));
  for (const [t, c] of T) if (has(t)) for (const k of K) if (d.prepare(`SELECT 1 FROM ${t} WHERE instr(${c}, ?) LIMIT 1`).get('"' + k + '"')) return true;
  for (const r of d.prepare("SELECT ch, data FROM chars WHERE ch LIKE 'druid%' OR ch LIKE 'archer%'").all()) { let D; try { D = JSON.parse(r.data); } catch (e) { continue; } if (conv(D, r.ch).any) return true; } return false; }
function copy(db) { const fs = require('fs'), path = require('path'); let f = ''; try { f = (db.d.prepare('PRAGMA database_list').all().find(x => x.name === 'main') || {}).file || ''; if (!f) return ''; const dir = path.join(path.dirname(f), 'backup'), to = path.join(dir, 'before-druid2-' + new Date().toISOString().replace(/[:.]/g, '-') + '.db'); fs.mkdirSync(dir, { recursive: true }); db.d.exec(`VACUUM INTO '${to.replace(/'/g, "''")}'`); return to; } catch (e) { console.error('[druid2] no copy of the save file was made:', e.message); return ''; } }

function run(db) {
  const d = db.d, has = t => !!d.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?").get(t), out = { chars: 0, gear: 0, refund: 0, guilds: 0, stalls: 0 }, pr = prices(d);
  if (!needs(d, has)) return out; out.copy = copy(db);
  const gb = {}; d.exec('BEGIN');
  try {
    if (has('guilds')) { const up = d.prepare('UPDATE guilds SET wh = ? WHERE gid = ?'); for (const g of d.prepare('SELECT gid, wh FROM guilds').all()) { let W; try { W = JSON.parse(g.wh); } catch (e) { continue; } let n = 0; if (Array.isArray(W)) for (const x of W) { back = []; n += swap(x); for (const id of back) (gb[x.by] = gb[x.by] || []).push(id); back = null; } if (n) { up.run(JSON.stringify(W), g.gid); out.gear += n; out.guilds++; } } }
    if (has('market')) { const up = d.prepare('UPDATE market SET b = ? WHERE u = ?'); for (const r of d.prepare('SELECT u, b FROM market').all()) { let b; try { b = JSON.parse(r.b); } catch (e) { continue; } if (swap(b)) { up.run(JSON.stringify(b), r.u); out.gear++; } } }
    const bk = {}, owed = new Map();   /* a heal's book in a storehouse or on a stall: its owner gets the price */
    const books = (L, f, who) => { if (!Array.isArray(L)) return L; return L.filter(x => { const b = f(x), h = b && HBOOK.exec(b.id || ''); if (!h) return true; const n = Math.max(1, int(x.n) || int(b.n) || 1), cid = who(x); owed.set(cid, (owed.get(cid) || 0) + Object.assign({}, HEAL, pr)[h[1]] * n); return false; }); };
    if (has('guilds')) { const up = d.prepare('UPDATE guilds SET wh = ? WHERE gid = ?'); for (const g of d.prepare('SELECT gid, wh FROM guilds').all()) { let W; try { W = JSON.parse(g.wh); } catch (e) { continue; } if (!Array.isArray(W)) continue; const K = books(W, ofX, x => x.by); if (K.length !== W.length) up.run(JSON.stringify(K), g.gid); } }
    if (has('stalls')) { const up = d.prepare('UPDATE stalls SET v = ? WHERE cid = ?'); for (const r of d.prepare('SELECT cid, v FROM stalls').all()) { let v; try { v = JSON.parse(r.v); } catch (e) { continue; } if (!v || typeof v !== 'object') continue;
      back = []; const n = each(v.sell, ofX) + each(v.got, ofX); for (const id of back) (bk[r.cid] = bk[r.cid] || []).push(id); back = null; const m = each(v.buy, ofX), who = () => r.cid; let c = n + m; for (const k of ['sell', 'got']) { const K = books(v[k], ofX, who); if (Array.isArray(K) && K.length !== v[k].length) { v[k] = K; c++; } }
      if (Array.isArray(v.buy)) { const K = v.buy.filter(x => { const b = ofX(x); if (!b || !HBOOK.test(b.id || '')) return true; owed.set(r.cid, (owed.get(r.cid) || 0) + int(x.esc)); return false; }); if (K.length !== v.buy.length) { v.buy = K; c++; } }   /* an order for such a book: the 루엔 held for it goes back */
      if (c) { up.run(JSON.stringify(v), r.cid); out.gear += n; out.stalls++; } } }
    const up = d.prepare('UPDATE chars SET data = ? WHERE cid = ?');
    for (const r of d.prepare('SELECT cid, ch, data FROM chars').all()) { let D; try { D = JSON.parse(r.data); } catch (e) { continue; } if (!D || typeof D !== 'object') continue; const o = conv(D, r.ch, pr), g = owed.get(r.cid) || 0, bs = (bk[r.cid] || []).concat(gb[r.cid] || []); for (const id of bs) { E.give(D, id, 1); o.any = 1; }
      if (g) { D.gold = E.num(D.gold) + g; D.mg2 = Object.assign({ w: 0, g: 0, st: 0, bow: 0 }, D.mg2); D.mg2.g += g; }
      if (!o.any && !g) continue; D._sv = D._sv && typeof D._sv === 'object' ? D._sv : { gs: 0 }; D._sv.gs = (int(D._sv.gs) || 0) + 1;   /* a newer save number: a phone left open since before the restart cannot write its old gear back */
      up.run(JSON.stringify(D), r.cid); out.chars++; out.gear += o.w; out.refund += o.g + g; }
    d.exec('COMMIT');
  } catch (e) { d.exec('ROLLBACK'); throw e; }
  return out;
}
module.exports = { conv, run, needs, copy, prices, TO, HEAL, STATS };
