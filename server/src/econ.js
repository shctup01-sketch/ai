'use strict';
// The server's half of the game rules: everything that creates value (EXP, levels, 루엔, items, skills, cash) is rolled and
// written here, never trusted from the client.
//
//   guard(prev, next)  a save the client sends (PUT or alongside an op) may only lose value, never gain it: lv/exp, 루엔,
//                      the multiset of items (bag + equipment + counters), skills, bag size, cash buffs and purchases are
//                      clamped back to the stored copy wherever they went up. The only gains it lets through are the
//                      client's own deterministic conversions: a skill book read (book gone → skill), a base skill reached by
//                      level, the druid's gift skills, a buff scroll read (scroll gone → buff time).
//   op(name, ...)      the actions that do create value, judged and rolled here: kill, pick, buy, sell, enchant,
//                      craft, bagx, cash charge / buy. Each runs on the stored character and returns what changed.
//
// The numbers come from shared/gamedata.json, dumped from the client by tools/gamedata.js, so both sides play by one table.
const GD = require('../shared/gamedata.json'); require('./region').rules(GD);   /* the numbers of the monsters of the regions that are open */
const ELEM = require('../shared/element.js');   /* 속성: a copy of the page's rpg/element.js, byte for byte (test/files.test.js) - the machine the server runs on gets only server/ and the ground of the world */
ELEM.lay(GD.MT); for (const id in GD.GR || {}) if (GD.IT[id] && GD.IT[id].k === 'wpn') GD.IT[id].sil = ELEM.silver(GD.GR[id].mat);
/* each way to make a thing has a name (k: what it makes, and .2, .3 when there are more ways) and how many come out at a time (n): as the page gives them. rcSig: what it asks, in one line, so that a page that shows an older one is told so */
const rcMark = (r, k, n) => { Object.defineProperty(r, 'k', { value: k, writable: true, configurable: true }); Object.defineProperty(r, 'n', { value: n, writable: true, configurable: true }); return r; }, rcSig = r => [r[0], r[2], r.n, r[3], ...r.slice(4).map(m => m[0] + ':' + m[1])].join('|');
{ const c = {}; for (const r of GD.RCP) { const i = c[r[2]] = (c[r[2]] || 0) + 1, k = r[2] + (i > 1 ? '.' + i : ''); rcMark(r, k, (GD.RCN || {})[k] || 1); } }
const { IT, MT, DROP, BOSSDROP, DPOOL, XDROP, CNT, NEED, PNEED, SKD, SKG, KIT, RCP, SHOP_USE, CSP, CBOX, CDIA, CBL, BAGX, GOLDR, GOLDMAX, GPERK, GSHOP } = GD;

// the dungeon a place belongs to ([key, name, first floor, last floor]), or null (as the client: dunOf)
const dunOf = (x, z) => { if (!(z > 7000 && z < 9500)) return null; const f = Math.floor((Math.floor(x / 256) - 31) / 4); return (GD.DUNG || []).find(d => f >= d[2] && f <= d[3]) || null; };
const DAY = 864e5, num = v => typeof v === 'number' && isFinite(v) ? v : 0, int = v => Math.max(0, Math.floor(num(v)));
// druid_*: a class of its own to the player; in the rules it is the archer line with job 'd' (so is an old archer_* that took the druid job). tagOf: what is shown, clsOf: whose rules apply
const tagOf = (ch, job) => { const t = String(ch || '').split('_')[0]; return t === 'archer' && job === 'd' ? 'druid' : t; }, clsOf = ch => tagOf(ch) === 'druid' ? 'archer' : tagOf(ch);   /* tagOf with the job: an old archer_* that took the druid job is shown as a druid */
const jobOf = (ch, job) => tagOf(ch) === 'druid' ? 'd' : tagOf(ch) === 'archer' ? (job === 'd' ? 'd' : 'r') : null;
const pick = (a, R) => a[Math.floor(R() * a.length) % a.length];

// ---- items as a multiset. Gear is keyed by id, enchant level (the old blessed flag only still separates pieces saved before it was removed); stackables and counters by id
const cGet = (d, id) => { if (!Object.hasOwn(CNT, id)) return 0; const p = CNT[id]; let o = d; for (const k of p) o = o && o[k]; return int(o); };
const cSet = (d, id, v) => { const p = CNT[id]; let o = d; for (let i = 0; i < p.length - 1; i++) o = o[p[i]] = o[p[i]] && typeof o[p[i]] === 'object' ? o[p[i]] : {}; o[p[p.length - 1]] = Math.max(0, Math.floor(v)); };
const gkey = b => b.id + '|' + int(b.en);   // a piece of gear is its kind and its enchant level (the old blessed mark is not part of it)
const ikey = b => IT[b.id].st ? b.id : gkey(b);
function items(d) {
  const M = new Map(), add = (k, n) => M.set(k, (M.get(k) || 0) + n);
  for (const id in CNT) { const n = cGet(d, id); if (n) add(id, n); }
  for (const b of Array.isArray(d.bag) ? d.bag : []) if (b && IT[b.id]) add(ikey(b), IT[b.id].st ? Math.max(1, int(b.n) || 1) : 1);
  for (const s in d.eq && typeof d.eq === 'object' ? d.eq : {}) { const b = d.eq[s]; if (b && IT[b.id]) add(ikey(b), 1); }
  return M;
}
const have = (d, id) => CNT[id] ? cGet(d, id) : (d.bag || []).reduce((a, b) => a + (b && b.id === id ? (IT[id].st ? int(b.n) || 1 : 1) : 0), 0);
function take(d, id, n) {
  if (have(d, id) < n) return false;
  if (CNT[id]) { cSet(d, id, cGet(d, id) - n); return true; }
  for (let i = d.bag.length - 1; i >= 0 && n > 0; i--) { const b = d.bag[i]; if (!b || b.id !== id) continue; const k = Math.min(n, IT[id].st ? int(b.n) || 1 : 1); n -= k; if (IT[id].st && int(b.n) > k) b.n = int(b.n) - k; else d.bag.splice(i, 1); }
  return true;
}
function give(d, id, n, x) {
  if (!IT[id] || n <= 0) return;
  if (CNT[id]) return cSet(d, id, cGet(d, id) + n);
  if (!Array.isArray(d.bag)) d.bag = [];
  if (IT[id].st) { const b = d.bag.find(b => b && b.id === id); if (b) b.n = (int(b.n) || 1) + n; else d.bag.push({ id, n }); return; }
  for (let i = 0; i < n; i++) d.bag.push(Object.assign({ id, en: 0 }, x || {}));
}
// a knight's sword may carry one of the mage's spells (마법 부여, at the lord of the mage tower): b.mg, put there only by op imbue for a spell book. The same swords and spells as the client's enchOk and ENCH
const IMB = ['m_chain', 'm_pillar', 'm_meteor', 'm_judge'], imbOk = it => !!it && it.k === 'wpn' && /^s[12]$/.test(it.wt || '') && (!it.cls || it.cls.indexOf('k') >= 0);
const mgOf = b => b && imbOk(IT[b.id]) && IMB.includes(b.mg) ? b.mg : '';
const bagN = d => 40 + 8 * Math.min(BAGX.length, int(d.bx));
const bagUsed = d => (d.bag || []).length;

// ---- numbers. A count, an enchant level or a sum is a plain number, 0 or more. int() reads anything else ("9", [9], -1, null) as 0, while the page, and whoever buys the thing, would read a 9 out of some of them: so what is not such a number never stays in a save
const wf = v => typeof v === 'number' && v >= 0 && v < Infinity;
// a piece or a pile that is kept somewhere, set to what the server counts it as (nothing said: +0, one). A piece of gear is one piece, whatever n it claims. Returns 1 when something was changed
function tidyItem(b) { let ch = 0; const it = b && IT[b.id]; if (!it) return 0;
  if (b.en !== undefined && b.en !== int(b.en)) { b.en = int(b.en); ch = 1; }
  if (it.st) { if (b.n !== undefined && b.n !== (int(b.n) || 1)) { b.n = int(b.n) || 1; ch = 1; } } else if (b.n !== undefined && b.n !== 1) { delete b.n; ch = 1; }
  return ch; }
const NUMS = ['lv', 'exp', 'gold', 'bx', 'kills', 'cbl'], gearOf = d => [...Object.values(d.eq && typeof d.eq === 'object' ? d.eq : {}), ...(Array.isArray(d.bag) ? d.bag : [])].filter(b => b && IT[b.id]);
const cRaw = (d, id) => { let o = d; for (const k of CNT[id]) o = o == null ? o : o[k]; return o; };
// a stored save, the same way (legacy.js at the start, and the stored copy before a save is held against it)
function tidySave(d) { let ch = 0;
  for (const k of NUMS) if (d[k] != null && !wf(d[k])) { d[k] = k === 'lv' ? 1 : 0; ch = 1; }
  for (const id in CNT) { const v = cRaw(d, id); if (v != null && v !== int(v)) { cSet(d, id, int(v)); ch = 1; } }
  for (const b of gearOf(d)) if (tidyItem(b)) ch = 1;
  for (const k in d.pets && typeof d.pets === 'object' ? d.pets : {}) { const p = d.pets[k]; if (p && typeof p === 'object') for (const f of ['lv', 'exp']) if (p[f] != null && !wf(p[f])) { p[f] = f === 'lv' ? 1 : 0; ch = 1; } }
  return ch; }
// a save the client sends: what is no number is what the stored copy says, so nobody loses a thing by it and nobody gains one
function tidyNext(prev, next, fixed) {
  for (const k of NUMS) if (!wf(next[k]) && (next[k] != null || k === 'lv' || k === 'exp' || k === 'gold')) { next[k] = prev[k]; fixed.push(k); }
  next.lv = int(next.lv);
  for (const id in CNT) { const v = cRaw(next, id); if (v == null || v === int(v)) continue; cSet(next, id, wf(v) ? int(v) : cGet(prev, id)); if (!wf(v)) fixed.push('n:' + id); }
  if (!Array.isArray(next.bag)) { next.bag = JSON.parse(JSON.stringify(Array.isArray(prev.bag) ? prev.bag : [])); fixed.push('bag'); }
  /* an enchant level that is none: that of a piece of the same kind the stored copy has and this save does not name (+0 first) */
  const L = new Map(), bad = []; for (const b of gearOf(prev)) if (!IT[b.id].st) { if (!L.has(b.id)) L.set(b.id, []); L.get(b.id).push(int(b.en)); }
  for (const b of gearOf(next)) { const st = IT[b.id].st;
    if (st) { if (b.n !== undefined && !wf(b.n)) { b.n = Math.max(1, have(prev, b.id)); fixed.push('n:' + b.id); } }
    else if (wf(b.en)) { const l = L.get(b.id), i = l ? l.indexOf(int(b.en)) : -1; if (i >= 0) l.splice(i, 1); } else bad.push(b);
    if (!st && b.n !== undefined && b.n !== 1) fixed.push('n:' + b.id); if (st || wf(b.en)) tidyItem(b); }
  for (const b of bad) { const l = L.get(b.id) || [], i = l.indexOf(0), was = b.en; b.en = l.length ? l.splice(Math.max(0, i), 1)[0] : 0; if (was !== undefined) fixed.push('en:' + b.id); tidyItem(b); }
  for (const k in next.pets && typeof next.pets === 'object' ? next.pets : {}) { const p = next.pets[k], q = (prev.pets || {})[k] || {}; if (p && typeof p === 'object') for (const f of ['lv', 'exp']) if (!wf(p[f])) { p[f] = wf(q[f]) ? q[f] : f === 'lv' ? 1 : 0; fixed.push('pets'); } }
}

// ---- the guard
// the spells on the swords (called once next holds no piece prev did not have): of one kind and enchant level (gkey) next may show only the marks prev had there. A mark that is new, or another one, goes away again;
// one that is missing though the sword cannot have gone comes back. Returns the marks that were refused
function guardMg(prev, next, fixed) {
  const G = new Map(), bad = [];
  for (const b of gearOf(prev)) if (imbOk(IT[b.id])) { const k = gkey(b); let g = G.get(k); if (!g) G.set(k, g = { n: 0, mg: [], open: [] }); g.n++; const m = mgOf(b); if (m) g.mg.push(m); }
  for (const b of gearOf(next)) { const g = imbOk(IT[b.id]) && G.get(gkey(b)), m = mgOf(b); if (g) g.n--;
    if (m && g) { const i = g.mg.indexOf(m); if (i >= 0) { g.mg.splice(i, 1); continue; } }
    if (m) { bad.push(m); if (g) g.open.unshift(b); } else if (g) g.open.push(b); if (b.mg !== undefined) { delete b.mg; fixed.push('mg:' + b.id); } }
  for (const g of G.values()) for (const b of g.open) if (g.mg.length > Math.max(0, g.n)) { b.mg = g.mg.shift(); fixed.push('mg:' + b.id); }   /* g.n: swords of this kind that went away, which may have been the marked ones */
  return bad;
}
// the test mark (tw) is put on gear only by the game without a server (?allw=1); the server never gives one. Whatever a save shows was put there by hand, to keep the piece from falling at a death (pvp.js mayFall): it goes, also what older saves hold
function dropTw(next, fixed) { for (const b of gearOf(next)) if (b.tw !== undefined) { delete b.tw; fixed.push('tw:' + b.id); } }
const OLDQ = ['qi', 'qa', 'qn', 'qv', 'qGoal', 'qDone'];   // where a character stood in the quests the game had until V387
const skOf = cls => SKD[cls] || [];
// which page holds the character: its mark stays in the stored save (_sv.sid). m: { sid: the page's own mark, from: the mark its copy came with }. A page whose copy is older than the last one that played
// gets a no, and nothing of it is taken; a page without a mark (from before this) is let through as before
const MARK = /^[0-9a-z]{6,40}$/;
function holds(d, m) { if (typeof m.sid !== 'string' || !MARK.test(m.sid)) return true; const v = d._sv = d._sv || { gs: 0 }; if (v.sid && v.sid !== m.sid && v.sid !== m.from) return false; v.sid = m.sid; return true; }
function guard(prev, next, cash) {
  const fixed = [];
  next._sv = prev._sv || {}; next.gem = cash; tidySave(prev); tidyNext(prev, next, fixed);
  // level and EXP: never up
  if (!(int(next.lv) >= 1)) next.lv = prev.lv;
  if (int(next.lv) > int(prev.lv) || (int(next.lv) === int(prev.lv) && num(next.exp) > num(prev.exp)) || !(num(next.exp) >= 0)) { if (int(next.lv) !== int(prev.lv) || num(next.exp) !== num(prev.exp)) fixed.push('exp'); next.lv = prev.lv; next.exp = prev.exp; }
  // 루엔
  if (!(num(next.gold) >= 0) || num(next.gold) > num(prev.gold)) { if (num(next.gold) !== num(prev.gold)) fixed.push('gold'); next.gold = prev.gold; }
  next.gold = int(next.gold);
  for (const k of ['bx', 'kills']) if (!(num(next[k]) >= 0) || num(next[k]) > num(prev[k])) next[k] = prev[k];
  for (const k of OLDQ) if (prev[k] === undefined) delete next[k]; else next[k] = prev[k];   /* the old quests are gone: how far one had come stays in the save exactly as it was, and nothing reads it (docs/quests.md) */
  if (num(next.cbl) > num(prev.cbl)) { next.cbl = prev.cbl; fixed.push('cbl'); }
  for (const k of ['cb', 'cdf', 'tpm']) next[k] = prev[k];   /* tpm: the places remembered for the blessed teleport scroll are the server's (ops tmset, tmdel, tmgo) */
  if (JSON.stringify(next.cbw || null) !== JSON.stringify(prev.cbw || null)) next.cbw = prev.cbw;
  if (!next.eq || typeof next.eq !== 'object') next.eq = JSON.parse(JSON.stringify(prev.eq || {}));   /* a save that names no equipment keeps what was worn, and it is counted with the bag below: what was worn cannot lie in the bag as well */
  // items: whatever is more than the stored copy had goes away again (from the bag first, then the equipment)
  const P = items(prev), N = items(next), used = {};
  for (const [k, n] of P) { const m = N.get(k) || 0; if (m < n && IT[k]) used[k] = n - m; }   // stackables gone (read, drunk, sold, thrown away)
  for (const [k, n] of N) { let over = n - (P.get(k) || 0); if (over <= 0) continue; fixed.push('item:' + k);
    if (CNT[k]) { cSet(next, k, cGet(next, k) - over); continue; }
    const bag = Array.isArray(next.bag) ? next.bag : (next.bag = []);
    for (let i = bag.length - 1; i >= 0 && over > 0; i--) { const b = bag[i]; if (!b || !IT[b.id] || ikey(b) !== k) continue; if (IT[b.id].st) { const t = Math.min(over, int(b.n) || 1); over -= t; if ((int(b.n) || 1) > t) b.n = (int(b.n) || 1) - t; else bag.splice(i, 1); } else { bag.splice(i, 1); over--; } }
    for (const s in next.eq || {}) if (over > 0 && next.eq[s] && IT[next.eq[s].id] && ikey(next.eq[s]) === k) { delete next.eq[s]; over--; } }
  if (Array.isArray(next.bag)) next.bag = next.bag.filter(b => b && IT[b.id]);
  for (const s in next.eq) if (!next.eq[s] || !IT[next.eq[s].id] || IT[next.eq[s].id].st) delete next.eq[s];
  { const c0 = clsOf(prev.ch), j0 = jobOf(prev.ch, prev.job);   /* worn gear must be what this class (and path) may wear: anything else goes back to the bag */
    for (const s in next.eq) if (!canWear(IT[next.eq[s].id], c0, j0) || IT[next.eq[s].id].lv > int(next.lv)) { if (!Array.isArray(next.bag)) next.bag = []; next.bag.push(next.eq[s]); delete next.eq[s]; fixed.push('eq:' + s); } }   /* a full bag takes it all the same (an item is never destroyed); the bag then holds no more until there is room */
  // skills: what the stored copy had, plus the free ones (base skills up to the level, druid gifts) and books that were read
  const cls = clsOf(prev.ch), lv = int(next.lv), ps = prev.skl && typeof prev.skl === 'object' ? prev.skl : {}, ns = next.skl && typeof next.skl === 'object' ? next.skl : {}, out = {};
  next.job = jobOf(prev.ch, prev.job);   // the path comes with the character (ranger / druid), never from the client
  for (const id in ns) { if (!ns[id]) continue; const s = skOf(cls).find(x => x.id === id);
    if (ps[id] || (s && s.src === 'base' && (!s.job || s.job === next.job)) || (s && s.gift && next.job === 'd' && (SKG[cls] || []).includes(id)) || (s && s.bk && (!s.job || s.job === next.job) && used[s.bk] > 0 && (used[s.bk]--, 1))) out[id] = 1;   /* a book of the other path (ranger / druid) teaches nothing */
    else fixed.push('skl:' + id); }
  for (const s of skOf(cls)) if ((s.src === 'base' || s.gift && next.job === 'd') && (!s.job || s.job === next.job)) out[s.id] = 1;   /* a given skill is had from the start: skills have no level */
  for (const id in ps) if (ps[id] && !out[id] && skOf(cls).some(s => s.id === id)) { out[id] = 1; fixed.push('skl:' + id); }   /* what was learned stays learned: an older save, from a device left open, does not know of a book read since - and the book is gone */
  next.skl = out;
  // the spells on the swords; a book that went away for a refused one (a page from before op imbue wrote the mark itself) is given back
  dropTw(next, fixed);
  for (const m of guardMg(prev, next, fixed)) { const k = 'bk_mage_' + m; if (used[k] > 0) { used[k]--; give(next, k, 1); } }
  // buffs read from a scroll: as much time as the scrolls that went away
  const pb = prev.bss || {}, nb = next.bss && typeof next.bss === 'object' ? next.bss : {}, ob = {};
  for (const id in nb) { const it = IT[id]; let cap = num(pb[id]); if (it && used[id] > 0) cap = it.use === 'cbuff' ? Math.min(14400, cap + used[id] * it.dur) : it.use === 'buff' ? 1200 : cap; const v = num(nb[id]); if (v > 0) ob[id] = Math.min(v, cap); }
  next.bss = ob;
  if (prev.pixie && have(next, 'pixie1') > 0) next.pixie = prev.pixie; else delete next.pixie;   /* how much life the pixie has left, and whether she is out: the server's alone (pixie.js); thrown away, she is gone */
  if (prev.of) next.of = prev.of; else delete next.of;   /* what was given to the book, and the frame round the name: only offer.js changes it */
  // titles only from the ones bought; a druid's pets never above the owner
  if (next.mor && next.mor !== prev.mor && !((prev.cb || {}).look > 0 && (GD.MORF || {})[next.mor] && int(prev.lv) >= GD.MORF[next.mor][1])) next.mor = prev.mor || '';   /* a shape only with the book of forms, and only one it may take */
  if (next.ttl && !Object.keys(CSP).some(id => CSP[id].ttl === next.ttl && (prev.cb || {})[id])) next.ttl = prev.ttl || '';
  // a summon's level and EXP come from the kills the server counted (petShare) and nowhere else: a save may bring them down (a summon that fell loses some), never up. A new one starts at Lv1
  { const pp = prev.pets && typeof prev.pets === 'object' ? prev.pets : {}, np = next.pets && typeof next.pets === 'object' && !Array.isArray(next.pets) ? next.pets : {}, K = GD.PSUM || {}, out = {};
    for (const k in K) { const q = Object.prototype.hasOwnProperty.call(pp, k) && pp[k], p = Object.prototype.hasOwnProperty.call(np, k) && np[k]; if ((!q || typeof q !== 'object') && (!p || typeof p !== 'object')) continue;
      const ql = q ? Math.max(1, int(q.lv)) : 1, qe = q ? num(q.exp) : 0, o = Object.assign({}, p || q); o.lv = Math.max(1, int(o.lv)); o.exp = Math.max(0, num(o.exp)); if (p && (o.lv > ql || o.lv === ql && o.exp > qe)) { o.lv = ql; o.exp = qe; fixed.push('pets'); }
      if (o.lv > lv) { o.lv = lv; o.exp = 0; } out[k] = o; } if (next.pets || prev.pets) next.pets = out; }
  return fixed;
}

// ---- multipliers, EXP and levels (as the client: expMul, cbm, gainExp, sumExp, baseLearn)
const expMul = (plv, lv) => { const d = plv - lv; return d >= 5 ? Math.max(0.1, 1 - 0.1 * (d - 4)) : d < 0 ? Math.min(1.25, 1 - 0.05 * d) : 1; };
function cbm(d, k, now, glv) {
  let v = k === 'xp' && glv ? (GPERK[glv] || GPERK[GPERK.length - 1]).xp : 0;
  if (!GD.CBUFF) return 1 + v / 100;   // the bought boosts are switched off (index.html CBUFF_ON)
  for (const id in d.bss || {}) if (num(d.bss[id]) > 0 && IT[id] && IT[id].cb) v += IT[id].cb[k] || 0;
  if (num(d.cbl) > now) v += CBL[k] || 0;
  return 1 + v / 100;
}
const need = lv => NEED[lv] || NEED[NEED.length - 1], LV_CAP = GD.LV_CAP || 50;   // levels stop at the cap; exp past it is kept
function baseLearn(d) { const cls = clsOf(d.ch), got = []; d.skl = d.skl || {};
  for (const s of skOf(cls)) if ((s.src === 'base' || s.gift) && !d.skl[s.id] && (!s.job || s.job === d.job)) { d.skl[s.id] = 1; got.push(s.id); } return got; }
// the pets out with the hero (keys of d.pets the client says are summoned) get as much EXP as the hero does, each for itself (the hero's own is not cut); full ones get none
function petShare(d, v, out) {
  const L = [...new Set(Array.isArray(out) ? out : [])].filter(k => d.pets && d.pets[k] && typeof d.pets[k] === 'object').filter(k => { const S = (GD.PSUM || {})[k]; return !!S && !!(d.skl && d.skl[S.sk]); }).slice(0, (GD.PETCAP || [])[Math.min(100, int(d.lv))] || 0);   /* the ones it learned to call, as many as its level lets out at once: with more than three, the rest used to get nothing */
  const pn = lv => PNEED[lv] || PNEED[PNEED.length - 1], full = st => int(st.lv) >= d.lv && num(st.exp) >= pn(int(st.lv)) - 1;
  const A = L.filter(k => !full(d.pets[k])); if (!A.length) return 0; const each = v;
  for (const k of A) { const st = d.pets[k]; st.lv = Math.max(1, int(st.lv)); st.exp = num(st.exp) + each;
    while (st.exp >= pn(st.lv)) { if (st.lv >= d.lv) { st.exp = pn(st.lv) - 1; break; } st.exp -= pn(st.lv); st.lv++; } }
  return Math.round(each);
}
function gainExp(d, v, pets) { const sh = pets ? petShare(d, v, pets) : 0; d.exp = num(d.exp) + v; let up = 0;
  while (d.exp >= need(d.lv) && d.lv < LV_CAP) { d.exp -= need(d.lv); d.lv++; up++; } if (up) baseLearn(d); return { v, sh, up }; }

// ---- 루엔 and loot (as the client: goldRoll, loot)
const goldC = T => T.gc;
const GLV = T => T.boss || T.lv > 40 ? 1 : T.lv <= 10 ? 0.6 : T.lv <= 20 ? 1 : T.lv <= 30 ? 1.4 : 1.8;   // 루엔 레벨 배수 (최대치도 같은 배수)
function goldRoll(m, T, jack, gm, R) { gm = gm || 1; const O = T.gd, Rr = O ? O[0] > 0 ? O : null : T.boss && goldC(T) ? [1, 250, 400] : GOLDR[goldC(T)], lm = O ? 1 : GLV(T), mx = O ? O[3] : GOLDMAX * lm; let g = 0, jg = 0;   /* gd: set by the owner (ownmob.js), as it is given: no multiplier of the level on top. [how often, where the roll begins, the most, the cap, for the bags, the least that is given] */
  if (Rr && R() < Math.min(1, Rr[0] * (1 + (gm - 1) / 2))) g = (Rr[1] + (Rr[2] - Rr[1]) * Math.pow(R(), T.boss ? 0.7 : 2.2)) * gm * lm;
  if (jack) jg = (jack >= 20 ? 150 + R() * 250 : 40 + R() * 160) * (O ? O[4] : lm);
  g = g > 0 ? Math.round(Math.max(O ? O[5] : 20, Math.min(g, mx))) : 0; jg = Math.round(Math.min(jg, mx - g)); return [g, jg]; }
const GEARK = k => k[0] === '@' ? !['@s', '@z', '@e', '@b'].includes(k) : k !== '$' && IT[k] && !IT[k].st && IT[k].k !== 'use';
const SVMAX = 10000;   /* 루엔: the most a shop ever gives for one of anything */
const ITX = { v: null };   /* what the gear gives more than as shipped, when the owner set it so (ownitem.js) */
function canWear(it, cls, job) { return it.who !== undefined ? it.who.includes(cls === 'archer' ? job === 'd' ? 'd' : 'r' : cls[0]) : it.k !== 'wpn' ? (!it.cls || it.cls.indexOf(cls[0]) >= 0) && (!it.dj || cls !== 'archer' || job === 'd') : cls === 'archer' ? it.wt === (job === 'd' ? 'staff' : 'bow') : cls === 'mage' ? it.wt === 'staff' : it.wt === 's1'; }
// a knight holding anything but a one-handed sword: it goes to the bag (even a full one) and the best sword carried, or a plain one, takes its place; the same as the client
const swordOnly = d => { const w = d.eq && d.eq.wpn; if (!w || !IT[w.id] || IT[w.id].wt === 's1') return false; if (!Array.isArray(d.bag)) d.bag = []; d.bag.push(w); let j = -1; d.bag.forEach((b, i) => { if (b && IT[b.id] && IT[b.id].wt === 's1' && (j < 0 || IT[b.id].sv > IT[d.bag[j].id].sv)) j = i; }); d.eq.wpn = j < 0 ? { id: 'sw_app', en: 0 } : d.bag.splice(j, 1)[0]; return true; };
// 우두머리는 전용 표(BOSSDROP), 그 밖은 DROP. 여섯째 칸이 있는 줄은 주간 몫(명품 L · 스킬북 B · 강화 주문서 Z D):
// wk.p(줄)이 이번 주 확률을 주면 그 값을, 아니면 표의 첫 주 값을 쓴다. 버프 배수 없음, 강화 주문서는 레벨이 10 이상 낮은 몬스터에게서 안 나온다
const OWN = new Map();   /* monsters whose gear the owner set (owndrop.js): type → { L: its lines, X: its extra ones } */
function loot(m, d, drm, R, wk) {
  const T = m.T || MT[m.type] || {}, B = (BOSSDROP || {})[m.type], D = B ? [0, 1, B] : DROP[m.type] || DROP[T.drop] || DROP.w01, L = [], cls = clsOf(d.ch), far = int(d.lv) - (T.lv || 1) >= 10;
  const add = (id, n) => { if (!IT[id]) return; const o = IT[id].st && L.find(l => l[0] === id); if (o) o[1] += n; else L.push([id, n]); }; let jack = 0;
  const mineOf = G => G.filter(id => IT[id] && canWear(IT[id], cls, d.job));
  const O = OWN.get(m.type); for (const r of O ? O.L : D[2]) { if (!r || !r[0]) continue; const q = r[5]; if (far && (q === 'Z' || q === 'D' || r[7])) continue; let p = r[1], wm = 0, rr = r;
    if (wk && wk.bk && r[0][0] === 'b' && r[0][1] === 'k') { const g = wk.bk(r[0], !!B || !!T.boss); if (g === 0) continue; if (g > 0 && !r[6]) { rr = r.slice(); rr[1] = p = g; } }   /* 스킬북: 등급이 확률을 정한다 (기본 제공이 된 스킬의 책은 안 나온다; 직접 지정한 줄은 정한 확률) */
    if (q) { const w = wk ? wk.p(rr) : -1; if (w >= 0) { p = w; wm = 1; } } else if (p < 1) p *= r[0] === '$' ? 1 : drm;
    if (p < 1 && wk && wk.mul && !wm) p = Math.min(1, p * (r[6] ? wk.ev ? wk.ev(r, !!B) : 1 : wk.mul(r, !!B)));   /* 운영실 배율 · 전체 드랍 이벤트 (확정 드랍은 그대로). 주간 몫 줄은 wk.p가 배율을 이미 넣어 돌려준다(목표 × 배율, 상한 안) */
    if (R() >= p) continue; if (q && wk && wk.got) wk.got(rr);
    const n = r[2] ? r[2] + Math.floor(R() * (r[3] - r[2] + 1)) : 1, k = r[0];
    if (k === '$') jack += n; else if (k === '@s') add(pick(['tp_home', 'tp_rand'], R), 1); else if (k === '@z') add(pick(['bless', 'holy'], R), 1); else if (k === '@e') add(R() < 0.4 ? 'scrW' : 'scrA', 1);
    else if (k === '@b') for (let i = 0; i < n; i++) add(pick(['pc', 'ph', 'pw'], R), 1);
    else if (k[0] === '@') { let G = DPOOL[k.slice(1)] || []; if (r[6]) G = G.filter(id => IT[id]);   /* the place of a piece not given out yet stays empty, so that the others do not come more often; on a line the owner set every hit gives something */
      const mine = mineOf(G); if (mine.length && R() < 0.6) G = mine; if (G.length) add(pick(G, R), 1); }
    else add(k, n); }
  for (const [id, c, n] of O ? O.X : XDROP[m.type] || []) if (R() < c) add(id, n || 1);
  if (wk && wk.auto) { const id = wk.auto(m.type, R, !!B); if (id && !(O && O.M.has(id))) add(id, 1); }   /* 드랍표에 자리가 없는 드랍 전용 스킬북 */
  if (!T.ani) { const D = dunOf(m.x, m.z); if (D && R() < GD.CPART) add('cp_' + D[0], 1); if (T.lv >= 15 && T.gc >= 1 && T.gc <= 3 && R() < GD.MARKP) add('tp_mark', 1); }   /* 나침반 부품과 축순: 버프 배수 없이 */
  return [L.map(([id, n]) => { return [id, n, IT[id].st ? null : { en: IT[id].acc || R() > 0.1 ? 0 : 1 + (R() * 3 | 0) }]; }), jack];
}

// ---- a new character: the starting state is the server's, whatever the client sent
function fresh(data, ch) {
  const cls = clsOf(ch), kit = tagOf(ch) === 'druid' ? 'druid' : cls, d = JSON.parse(JSON.stringify(GD.S0));
  for (const k of ['nm', 'ch', 'acc', 'srv', 'ct', 'st']) if (data[k] !== undefined) d[k] = data[k];
  d.eq = {}; for (const s in KIT[kit] || {}) d.eq[s] = { id: KIT[kit][s], en: 0 }; d.kit = { [kit]: 1 }; d.eqc = cls; d.bag = []; delete d.en; delete d.off;
  d.skl = {}; d.lv = 1; d.job = jobOf(ch, null); baseLearn(d); d._sv = { gs: 0 };
  if (kit === 'archer') { d.bag.push({ id: 'arw', n: GD.ARW0 }); d._sv.ar = 1; }   /* the arrows a ranger begins with; ar: had them (legacy.js) */
  d.bag.push({ id: 'pixie', n: 1 });   /* 빛나는 픽시요정 한 마리: a new one, not yet let out */
  return d;
}

// 주문력 of a druid by what is saved (as the client's stats()): WIS over 18, every 2 one more; the staff and its enchant; gear and sets. INT on gear counts as WIS for a druid
function spOf(d) { let wis = 0, sp = 0, add = 0; const sets = {}, put = o => { if (o) { sp += int(o.sp); wis += int(o.wis) + int(o.int) + 2 * int(o.all); } };
  for (const s in d.eq || {}) { const e = d.eq[s], it = e && IT[e.id]; if (!it) continue; put(it.op); if (it.k === 'wpn' && it.wt === 'staff') add += int(it.add) + Math.max(0, int(e.en)); if (it.set) sets[it.set] = (sets[it.set] || 0) + 1; }
  for (const s in sets) { const S = (GD.SETS || {})[s]; if (S && sets[s] >= S.n) put(S.o); } for (const id in d.bss || {}) if (d.bss[id] > 0 && IT[id]) put(IT[id].op);
  return Math.max(0, Math.floor((Math.min(40, Math.min(18, int((d.st || {}).wis) || 18) + wis) - 18) / 2)) + add + sp; }

module.exports = { ELEM, SVMAX, rcMark, rcSig, holds, spOf, dunOf, baseLearn, GD, IT, MT, RCP, CSP, CBOX, CDIA, SHOP_USE, BAGX, GSHOP, items, have, take, give, gkey, ikey, bagN, bagUsed, cGet, cSet, IMB, imbOk, tidyItem, tidySave, guard, gainExp, cbm, expMul, goldRoll, loot, OWN, GEARK, canWear, ITX, swordOnly, fresh, clsOf, tagOf, jobOf, num, int, need, LV_CAP, DAY };
