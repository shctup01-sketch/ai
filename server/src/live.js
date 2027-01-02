'use strict';
// Live world (WebSocket /live): who is where, what they look like, and chat — for every map and dungeon of a realm.
// The whole game world, dungeons included, is one coordinate space per realm (portals are teleports inside it), so each
// realm is one room and a spatial grid decides who sees whom. Positions come from the clients for now (stage 2);
// monsters, combat and rewards move to the server in stage 3.
//
// client -> server                                         server -> client
//   hi   {tok, cid, v, x, z, d, ap:{lk,ly,lv,ttl,gd}}        ok   {id, nm, n}          joined (n = players on this realm)
//   mv   {x, z, d, a, f, h, hm, b}  position (cm), direction 0-7, anim, down/safe, HP, max HP, sum of the blows taken   s    {a, u, r}            players coming into view / moving / leaving
//   ap   {lk, ly, lv, ttl, gd}  look / level / title / guild    a: [id, nm, ap, x, z, d, a]   u: [id, x, z, d, a]   r: [id]
//   chat {c, m, to}  c 0 nearby · 1 whole realm · 2 whisper · 3 party    chat {c, n, m, to}
//   pty  {k, ...}    the party: src/party.js                   pty  {k, ...}
//   ping {c}                                                 cnt  {n}   pong {c}   err {c}   bye {c}
const { encode, decode } = require('./codec');
const { Bucket } = require('./ratelimit');
const { Wild, LK, halfOf, heldFor, HOLD: WHOLD } = require('./wild'), { BossState } = require('./bossstate'), TC = require('./tech');
const { Terrain } = require('./terrain');
const PVP = require('./pvp');
const { Quaff } = require('./quaff');
const { Devices } = require('./device');
const { Party } = require('./party');
const { Support, petCut } = require('./support');
const { Duel } = require('./duel');
const { Vital, facts, guard, sumOf, endsOf } = require('./vital');
const E = require('./econ');
const PX = require('./pixie'), { worn: Worn } = require('./offer');
const R = require('../shared/rules');

const VERSION = 1;
const CELL = 40;                 // m, grid cell
const VIEW_X = 56, VIEW_Z = 72;  // m, half extents of what a client draws (a little over the screen at the widest zoom)
const MAX_SEEN = 80;             // nearest players sent to one client
// A client says how far it shows anything at all (vw: its screen or its little map, whichever reaches farther, and a few metres). Whoever moves beyond that is told of at a quarter of
// the pace, each on a tick of its own; coming and going, looks, skills, bosses and everything within it stay at ten a second. A client that says nothing is sent everything as before
const FAR_MASK = 3;
const BACK_S = 180;              // s, one whose line broke may come back into a full world for this long
// the skills that keep one standing on their own screen when the server's count is at nothing: how long each lasts and when it can come again (s). n_bform: the bear-man takes part of the blows (수호)
const HOLD_S = 1.5, HOLD = (() => { const D = E.GD.SKD || {}, o = {}; for (const [c, id] of [['mage', 'm_mshield'], ['knight', 'k_wall'], ['knight', 'k_will'], ['mage', 'm_stop']]) { const k = (D[c] || []).find(q => q.id === id); if (k) o[id] = { d: k.sb, cd: k.cd }; } o.n_bform = { d: 8, cd: 16 }; return o; })();
const WAY_S = 5;                 // s, a blow sent longer ago than this is taken to have reached the client
const SAY_R = 30;                // m, "nearby" chat reach
const CHAT_CTRL = /[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e]/g;
const CHAT_MAX = 80;
const LOOK_RE = /^[a-z0-9_]{1,24}$/, ITEM_RE = /^[A-Za-z0-9_]{1,40}$/;
const ANIMS = 64;            // anim code (3 bits) + attack count (3 bits)

/* skills are named on the wire by their place in this list, built the same way as the client's (SKNET) */
// the skills the server itself keeps count of (see cast): cooldown and MP from the game data
const CHAIN_R = 10, CHAIN_TO = 1.75, CHAIN_S = 3, SKX = (() => { const D = E.GD.SKD || {}, f = (c, id, cd, mp) => { const k = (D[c] || []).find(q => q.id === id) || {}; return { cd: k.cd || cd, mp: k.mp || mp, job: k.job || null }; }; return { 'knight:s2': f('knight', 's2', 12, 45), 'archer:a_ice': f('archer', 'a_ice', 10, 30) }; })();
// what each skill may do to a monster besides damage, at most (seconds), on how many hits (n) within how long after the cast (w, seconds). From the game's own skills.
const CCX = (() => { const D = E.GD.SKD || {}, o = {}, f = (c, id, C) => { const k = (D[c] || []).find(q => q.id === id); if (k) o[c + ':' + id] = Object.assign({ cd: k.cd || 0, mp: k.mp || 0, job: k.job || null }, C); };
  f('knight', 'k_shove', { stun: 1.5, n: 2, w: 3 }); f('knight', 'k_charge', { stun: 5, n: 10, w: 4 }); f('knight', 's2', { root: 4, stun: 0.1, n: 3, w: 6, one: 1 });
  f('archer', 'a_trap', { root: 3, n: 1, w: 63, one: 1 }); f('archer', 'a_frost', { stun: 2.5, slow: 4, n: 12, w: 23 });
  f('archer', 'n_root', { root: 2, n: 2, w: 4, one: 1 }); f('archer', 'n_quake', { slow: 1, stun: 1, n: 120, w: 6, nb: 1 });   /* nb: no stun on a boss */
  f('mage', 'm_frost', { slow: 3, n: 2, w: 4 }); f('mage', 'm_prison', { stun: 2.5, n: 30, w: 4 }); f('mage', 'm_judge', { stun: 0.5, n: 8, w: 4 }); f('mage', 'm_chain', { stun: 0.15, n: 8, w: 3 });
  f('mage', 'm_tornado', { slow: 0.6, n: 80, w: 5 }); f('mage', 'm_hole', { slow: 0.25, n: 400, w: 9 }); f('mage', 'm_blizzard', { slow: 1, n: 200, w: 7 }); { const k = (D.mage || []).find(q => q.id === 'm_frost'), C = o['mage:m_frost']; if (C) Object.defineProperty(C, 'mp', { get: () => k.mp || 0 }); } return o; })();   /* the bolt's MP can be set in the control room (ownmage.js) */
// the knight's taunt: the server turns the monsters itself at the cast, within r metres (half a metre more for what moved on the way) for s seconds, as the skill's text says. A blow of no damage takes no monster over
const TNT = (() => { const k = ((E.GD.SKD || {}).knight || []).find(q => q.id === 'k_taunt'); return k ? { 'knight:k_taunt': { cd: k.cd || 8, mp: k.mp || 1, job: k.job || null, r: 6.5, s: 6 } } : {}; })();
const DBT = 11;                  // s, the longest a monster's debuff holds a player (the curse: 10), and a moment for the way
const hpTop = lv => 150 + lv * 45 + (E.ITX.v ? E.ITX.v.hp : 0), mpFill = (p, now) => { const X = E.ITX.v, cap = 120 + (p.lvS || 1) * 20 + (X ? X.mp : 0); if (p.mpB == null) { p.mpB = cap; p.mpT = now; } p.mpB = Math.min(cap, p.mpB + (now - p.mpT) * (4 + (p.lvS || 1) * 0.3 + (X ? X.mpr / 3 : 0))); p.mpT = now; };
const HIT_B = 24;   /* a boss: no farther than it heeds anybody itself (wild.js keep) */
const HIT_R = 30;   /* how far off a blow may land: a bow with 호크 아이 reaches 20 m, a meteor or a 템페스트 23, and who cast it walks on while it falls. At 18 such blows were shown on the page and never counted: the HP filled up again (owner, 2 Jan 2027) */
const DMG_RATE = 0.25, DMG_BANK = 10;   /* damage a second on all monsters together = a quarter of the one-hit bound (B); ten seconds of it may be saved up */
/* every ten levels a hero strikes or casts 5 % quicker (the page's LVSP): the two rates below grow by as much */
const fastOf = lv => { const [n, k, top] = E.GD.LVSP; return 1 + k * Math.min(top, Math.floor((lv || 1) / n)); };
const ONE_RATE = 0.3, ONE_BANK = 1.5;   /* on any ONE monster: 0.3 B a second (a fair weapon with every buff deals 0.1~0.25 B), 1.5 B saved up for a skill's big blow */
/* the savings kept per monster (mob.pb: player -> [left, when]) fill up in ONE_BANK / ONE_RATE = 5 s without a blow, whoever it is; only such full ones are let go - a new one would say the same.
   Looked through only when their number has doubled since the last time (from 64 on), so a crowd costs next to nothing and the list never holds much more than twice those of the last 5 s */
const ONE_FULL = ONE_BANK / ONE_RATE + 0.01, onePrune = (O, now) => { if (O.size < (O.lim || 64)) return; for (const [c, o] of O) if (now - o[1] > ONE_FULL) O.delete(c); O.lim = Math.max(64, O.size * 2); };
/* the mage's great spells: how long after the press they leave the staff (s), as the page has it (CSM) */
const CAST = { m_chain: 0.44, m_tornado: 0.6, s2: 0.7, m_pillar: 0.7, m_tempest: 0.7, m_judge: 1.3, m_meteor: 2.1, m_blizzard: 2.5, m_haste: 0.44, m_shower: 0.44, s3: 0.44, m_prison: 0.44, m_hole: 0.44 };
const BLINK = (() => { const k = ((E.GD.SKD || {}).mage || []).find(q => q.id === 'm_blink') || {}; return { cd: k.cd || 12, mp: k.mp || 15 }; })();
const MOVE_MAX = 3.5 * 3, MOVE_BANK = 6;   /* walking: three times the plain pace (every speed buff together is under 2.5 times), six seconds of it saved up for a stalled connection */
const PET_SK = (() => { const L = []; for (const c in E.GD.SKD || {}) for (const k of E.GD.SKD[c]) if (k.job === 'd' && / 소환$/.test(k.n || '')) L.push(k.id); return L; })(), PET_HP = [70, 26], PET_BACK = 5, PET_CAP = E.GD.PETCAP || [0, 6];   /* the summoning skills; the sturdiest summon's HP (base, per level); seconds a fallen one stays away */
const SKOF = { knight: new Set(), archer: new Set(), druid: new Set(), mage: new Set() }; for (const c in E.GD.SKD || {}) for (const k of E.GD.SKD[c]) SKOF[k.job === 'd' ? 'druid' : c].add(k.id);   /* whose skill is which */
// what the 속성 방어 of the one struck leaves of a blow. id: the skill it was struck with, 'atk' without one; a sword may have a spell written on it (mg)
const magicCut = (p, id, ed) => { const who = p.jobS === 'd' ? 'druid' : p.clsS, S = SKOF[who]; return typeof id === 'string' && (id === 'atk' ? who !== 'mage' && who !== 'druid' : S && S.has(id) || !!id && id === p.mgS) ? E.ELEM.cut(E.ELEM.spell(who, id), ed) : E.ELEM.low(ed); };
// is it a weapon that strikes (the knight's and the archer's, skills and all)? Then the armour of the one struck counts (pvp.js). A mage's and a druid's blows are magic, and so is the spell written on a sword, as often as it can burst (one blow that landed in five, and a pillar of fire strikes some four times: three times that is let through)
const mgN = p => p.mgS === 'm_pillar' ? 4 : 1, armOf = (p, id) => { if (p.clsS === 'mage' || p.jobS === 'd') return false; if (!p.mgS || id !== p.mgS) return true; if (p.mgP == null) p.mgP = mgN(p); if (p.mgP < 1) return true; p.mgP--; return false; };
const CCK = ['stun', 'slow', 'root'], PROC = { stun: v => ({ stun: v, cost: 1 }), slow: v => ({ slow: v, cost: 1 }), chain: v => ({ stun: 0.15, cost: 1 / Math.max(1, v) }) };   /* a weapon's own chance effect */
const MGC = { m_judge: { stun: 0.5, cost: 1, c: 0.2 } };   /* and that of the spell written on a sword: as the mage's own (CCX), as often as it bursts (index.html ENCH) */
const SKNET = (() => { const L = [], D = E.GD.SKD || {}; for (const c of Object.keys(D).sort()) for (const k of D[c]) if (!L.includes(k.id)) L.push(k.id); return L; })();
// the summons walking with a druid, as the others see them: one letter and the stage of growth (0-2) for each. suOk: only of a druid, only the kinds learned, each once, as many as the level lets out
const PSU = { n_wolf: 'w', n_eagle: 'e', n_bear: 'b', n_lion: 'l', n_wform: 'g', n_bform: 'm' };
const suOk = (p, su) => { if (!su || p.jobS !== 'd' || !p.skl) return ''; const n = PET_CAP[Math.min(PET_CAP.length - 1, p.lvS || 1)] || 0, st = (p.lvS || 1) >= 25 ? 2 : (p.lvS || 1) >= 10 ? 1 : 0, may = new Set(PET_SK.filter(k => p.skl.has(k)).map(k => PSU[k])); let o = '', c = 0; for (let i = 0; i < su.length && c < n; i += 2) if (may.delete(su[i])) { o += su[i] + Math.min(st, +su[i + 1]); c++; } return o; };
const cleanAp = (a, ch) => {
  a = a && typeof a === 'object' ? a : {};
  const ly = Array.isArray(a.ly) ? a.ly.filter(s => typeof s === 'string' && ITEM_RE.test(s)).slice(0, 4) : [];
  return { ...(typeof a.su === 'string' && /^(?:[weblgm][0-2]){1,6}$/.test(a.su) ? { su: a.su } : {}), mo: typeof a.mo === 'string' && LOOK_RE.test(a.mo) ? a.mo : '', lk: typeof a.lk === 'string' && LOOK_RE.test(a.lk) ? a.lk : ch, ly, lv: Math.max(1, Math.min(999, a.lv | 0)), ...((a.sp | 0) > 0 && (a.sp | 0) !== 100 ? { sp: Math.max(30, Math.min(400, a.sp | 0)) } : {}),
    ttl: typeof a.ttl === 'string' && ITEM_RE.test(a.ttl) ? a.ttl : '', gd: typeof a.gd === 'string' ? a.gd.replace(CHAT_CTRL, '').slice(0, 12) : '' };
};
const num = (v, lim) => Number.isFinite(v) && Math.abs(v) < lim ? Math.round(v) : null;

// the n players of L nearest to p, nearest first (the lower id first at the same distance). Positions are whole centimetres, so distance and id fit together in one
// number and a plain sort of numbers does it: comparing objects was half of the tick when two hundred stand in one place
const NEAR = new Float64Array(4096), ID1 = 16777216;
const NIX = new Uint16Array(4096);
function part(K, X, l, r, k) { while (r - l > 12) { const v = K[(l + r) >> 1]; let i = l, j = r; while (i <= j) { while (K[i] < v) i++; while (K[j] > v) j--; if (i <= j) { const t = K[i]; K[i] = K[j]; K[j] = t; const u = X[i]; X[i] = X[j]; X[j] = u; i++; j--; } } if (i <= k) part(K, X, i, r, k); r = j; }
  for (let i = l + 1; i <= r; i++) { const v = K[i], u = X[i]; let j = i - 1; while (j >= l && K[j] > v) { K[j + 1] = K[j]; X[j + 1] = X[j]; j--; } K[j + 1] = v; X[j + 1] = u; } }
function nearest(L, p, n, ps) { const x = p.x, z = p.z, N = L.length; let big = N > NEAR.length;
  if (!big) for (let i = 0; i < N; i++) { const q = L[i], dx = q.x - x, dz = q.z - z; if (q.id >= ID1) { big = true; break; } NEAR[i] = (dx * dx + dz * dz) * ID1 + q.id; NIX[i] = i; }
  if (big) { for (const q of L) q._d = (q.x - x) ** 2 + (q.z - z) ** 2; L.sort((a, b) => a._d - b._d || a.id - b.id); L.length = n; return L; }
  part(NEAR, NIX, 0, N - 1, n - 1); const out = new Array(n); for (let i = 0; i < n; i++) out[i] = L[NIX[i]]; return out; }
// the rows of a snapshot, as text (the same as JSON.stringify of [id, name, look, x, z, dir, anim, time], [id, x, z, dir, anim, time] and [id, x, z, dir, anim, hp]), kept until they change
/* the time on that player's own device, ms round at 100,000 (mv.s): the others draw him along it. It is only handed on: what the server judges goes by its own clock. Of a client that does not say, and of what the server itself does to him, the server's */
const TMR = 100000, tmIn = v => Number.isInteger(v) && v >= 0 && v < TMR ? v : Date.now() % TMR;
function tmNow(q) { const t = Date.now(); return q.tm == null ? t % TMR : t - q.tA < 150 ? q.tm : (q.tm + Math.max(0, t - q.tA)) % TMR; }   /* what it is by now there: of one who has stood for a minute the last word is a minute old */
function stir(q) { q.tm = tmNow(q); q.tA = Date.now(); q.mv++; }
function rowA(q) { if (q.jAv !== q.av || q.jAm !== q.mv) { q.jAv = q.av; q.jAm = q.mv; if (q.jPv !== q.av) { q.jPv = q.av; q.jP = q.id + ',' + JSON.stringify(q.nm) + ',' + JSON.stringify(q.ap); } q.jA = '[' + q.jP + ',' + q.x + ',' + q.z + ',' + q.d + ',' + q.a + ','; } return q.jA + tmNow(q) + ']'; }
function rowU(q) { if (q.jUm !== q.mv) { q.jUm = q.mv; q.jU = '[' + q.id + ',' + q.x + ',' + q.z + ',' + q.d + ',' + q.a + ',' + (q.tm | 0) + ']'; } return q.jU; }
function rowM(m, W, tk) { if (m.jT !== tk) { m.jT = tk; m.jM = '[' + m.id + ',' + Math.round(m.x * 100) + ',' + Math.round(m.z * 100) + ',' + m.d + ',' + W.code(m) + ',' + Math.ceil(m.hp) + (m.lk ? (m.chill > 0 ? ',1,' : ',0,') + (m.st === 'chase' ? '1,' : '0,') + m.lk + ']' : m.st === 'chase' ? (m.chill > 0 ? ',1,1]' : ',0,1]') : m.chill > 0 ? ',1]' : ']'); } return m.jM; }   /* 7th: frozen stiff, only while it is; 9th: what else clings to it (LK), only while something does */

class Realm {
  constructor(id, wild) { this.id = id; this.ps = new Map(); this.grid = new Map(); this.wild = wild; }
  key(x, z) { return Math.floor(x / CELL) * 65536 + Math.floor(z / CELL); }   /* a number, not text: looked up for every cell round every player ten times a second */
  place(p) { const k = this.key(p.x / 100, p.z / 100); if (k === p.cell) return; if (p.cell != null) this.unplace(p); p.cell = k; let s = this.grid.get(k); if (!s) this.grid.set(k, s = new Set()); s.add(p); }
  unplace(p) { const s = this.grid.get(p.cell); if (s) { s.delete(p); if (!s.size) this.grid.delete(p.cell); } p.cell = null; }
  near(p, hx, hz) {
    const x = p.x / 100, z = p.z / 100, out = [];
    const cx0 = Math.floor((x - hx) / CELL), cx1 = Math.floor((x + hx) / CELL), cz0 = Math.floor((z - hz) / CELL), cz1 = Math.floor((z + hz) / CELL);
    for (let cx = cx0; cx <= cx1; cx++) for (let cz = cz0; cz <= cz1; cz++) { const s = this.grid.get(cx * 65536 + cz); if (!s) continue;
      for (const q of s) if (q !== p && Math.abs(q.x / 100 - x) <= hx && Math.abs(q.z / 100 - z) <= hz) out.push(q); }
    return out;
  }
}

class Live {
  // tickets: where kills are handed out (null: monsters stay on the clients, as stage 2); terrain: the world's ground
  constructor({ cfg, db, ipOf, tickets, terrain }) {
    this.cfg = cfg; this.db = db; this.ipOf = ipOf; this.tickets = tickets || null;
    if (this.tickets && terrain === undefined) { try { terrain = new Terrain(); } catch (e) { console.error('[live] no terrain, monsters stay on the clients:', e.message); terrain = null; this.tickets = null; } }
    this.terrain = terrain || null; this.lastPos = new Map(); this.lay = new Map(); this.posQ = null;   /* lay: who left lying dead (1; 2: and their own screen had not shown it yet; 0: in a duel) */
    if (db && db.d) { try { db.d.exec('CREATE TABLE IF NOT EXISTS char_pos (cid TEXT PRIMARY KEY, x INTEGER NOT NULL, z INTEGER NOT NULL)');
      /* map: which world the place is of (world.json "mapv"; none: 0). A place of another world means nothing here: its hero starts in the first town */ if (!db.d.prepare('PRAGMA table_info(char_pos)').all().some(c => c.name === 'map')) db.d.exec('ALTER TABLE char_pos ADD COLUMN map INTEGER NOT NULL DEFAULT 0');
      this.posQ = { get: db.d.prepare('SELECT x, z, map FROM char_pos WHERE cid = ?'), set: db.d.prepare('INSERT INTO char_pos (cid, x, z, map) VALUES (?, ?, ?, ?) ON CONFLICT (cid) DO UPDATE SET x = excluded.x, z = excluded.z, map = excluded.map') }; } catch (e) { console.error('[live] positions are not kept:', e.message); } }   /* where each character was last seen, kept over a restart */ this.bossSt = null; if (db && db.d) { try { this.bossSt = new BossState(db); } catch (e) { console.error('[live] boss times are not kept:', e.message); } }
    this.realms = new Map(); this.byAcc = new Map(); this.byName = new Map(); this.all = new Set(); this.nextId = 1; this.slots = []; this.nSl = 0; this.tk = 0;
    this.stats = { joins: 0, msgs: 0, chat: 0, out: 0 };
    this.max = cfg.MAX_PLAYERS | 0; this.cap = () => 0; this.isMaster = require('./master').isMaster; this.wentT = new Map();   /* cap: the operator's own limit (trial.js), 0 for none; wentT: account -> when it left */
    this.pvp = PVP.settings(cfg); this.pur = new Map(); this.war = new Map(); this.fights = new PVP.Fights(this.pvp.purple); this.R = Math.random; this.party = new Party(this); this.dev = new Devices(); this.sup = new Support(this); this.qf = new Quaff({ char: cid => { const r = this.db && this.db.char(cid); try { return r ? JSON.parse(r.data) : null; } catch (e) { return null; } } }); this.duel = new Duel(this); this.vt = new Vital(this); this.gidOf = null; this.onFall = null;   /* player against player and 성향 (pvp.js); pur: cid -> until when the name is purple */
    this.pc = { ms: 0, max: 0, maxAll: 0, n: 0, total: 0, over: 0, at: 0 }; this.tickT = setInterval(() => this.beat(), 100); this.tickT.unref && this.tickT.unref();
    this.cntT = setInterval(() => { try { this.counts(); } catch (e) { this.oops(e); } }, 10000); this.cntT.unref && this.cntT.unref();
  }
  // how many the world takes at once: the server's MAX_PLAYERS or the operator's limit, whichever is smaller (0: no limit)
  limit() { const c = +this.cap() || 0; return this.max && c ? Math.min(this.max, c) : this.max || c; }
  // no room for this account? One who is in already, one who left BACK_S ago at most (a line that broke, a page opened anew) and the owner are let in all the same, so there may be a few more than the limit for a while
  full(acc) { const n = this.limit(); if (!n || this.byAcc.size < n) return false; return !(acc && (this.byAcc.has(acc) || Date.now() - (this.wentT.get(acc) || 0) <= BACK_S * 1e3 || this.isMaster(acc))); }
  went(acc) { const t = Date.now(), M = this.wentT; M.delete(acc); M.set(acc, t); for (const [a, w] of M) { if (t - w <= BACK_S * 1e3) break; M.delete(a); } }
  // where a character stands now (metres), if it is connected: the API checks kills and pickups against it
  downOf(cid) { for (const p of this.all) if (p.id && p.cid === cid) return !!(p.dead || p.down); return false; }
  posOf(cid) { for (const p of this.all) if (p.id && p.cid === cid) return [p.x / 100, p.z / 100]; return null; }
  // one jump to a place the hero had remembered (op tmgo): false if nobody can stand there
  jumpTo(cid, x, z) { const T = this.terrain, p = [...this.all].find(q => q.id && q.cid === cid); if (!p || p.dead || T && (T.blocked(x, z, 0.05) || T.lockLv && T.locked(x, z))) return false; p.go = { x, z, t: Date.now() / 1000 + 6 }; return true; }
  // the place nearest to a point of the map where the blessed scroll may set one down (op tmto): [x, z] or { err }
  spotAt(x, z, r) { const T = this.terrain; if (!T) return { err: 'tm_bad' }; if (T.lair(x, z)) return { err: 'tm_boss' }; if (T.locked(x, z)) return { err: 'tm_shut' }; const p = x > 12000 && z > 12000 ? null : T.stand(x, z, r); return !p ? { err: 'tm_bad' } : T.lair(p[0], p[1]) ? { err: 'tm_boss' } : T.locked(p[0], p[1]) ? { err: 'tm_shut' } : p; }
  // the teleporter's trip to a hunting ground (op tpgo): where one lands there ("tp" of the zone in world.json), if the hero stands by a teleporter. null: no such ground, or nobody to take them
  fieldAt(cid, n) { const T = this.terrain, q = this.posOf(cid); if (!T || !q) return null; const z = T.world.zones.find(o => o.tp && o.n === n && !o.lk); if (!z) return null;
    for (const t of T.world.towns || []) for (const c of t.npcs || []) if (c[0] === 'teleporter' && Math.hypot(c[1] - q[0], c[2] - q[1]) <= 14) return [z.tp[0], z.tp[1], z.lv, c[1], c[2]]; return null; }   /* and the level of the ground and where the teleporter stands: the price (ops.js op_tpgo) */
  realm(id) { let r = this.realms.get(id); if (!r) this.realms.set(id, r = new Realm(id, this.terrain && this.tickets ? new Wild(this.terrain, { ticket: (cid, k) => this.onKill(id, cid, k), side: cid => this.party.side(cid), clan: cid => this.gidOf ? this.gidOf(cid) : 0, onWon: (type, gid, t) => { if (this.onWon) this.onWon(id, type, gid, t); }, town: (x, z) => this.inTown(x, z), ...(this.bossSt ? { salt: this.bossSt.salt(id), bossT: this.bossSt.all(id), openT: this.bossSt.opened(id), onBossDown: (type, t) => this.bossSt.set(id, type, t) } : {}), onBoss: (type, ev) => { if (this.rec) this.rec.boss(id, type, ev); }, drag: q => this.castBreak(q) }) : null)); return r; }
  // the top damage dealer of a monster that died gets a ticket for its kill op
  // in a party (not for a boss: there each one's own part counts) everyone near gets a ticket for their part of the EXP (sh); the one who earned it also rolls the spoils, for all of them (pt)
  onKill(srv, cid, k) { const S = k.rd ? null : this.party.split(srv, cid, k); if (!S) return this.killTo(srv, cid, k);
    for (const m of S.L) this.killTo(srv, m.cid, Object.assign({}, k, { sh: m.sh, n: S.L.length }, m.cid === cid ? { pt: { md: S.md, L: S.L.map(o => o.cid) } } : { ps: 1 }), m.p); }
  killTo(srv, cid, k, p) { const tk = this.tickets.add(cid, k), r = this.realms.get(srv); if (!p) p = r && [...r.ps.values()].find(q => q.cid === cid); if (p) this.send(p, { t: 'kill', id: k.id, tk, ty: k.t, e: k.e, x: k.x, z: k.z, ps: k.ps }); }
  // to one character, wherever they are in the world (false: not here)
  tell(cid, o) { for (const p of this.all) if (p.id && p.cid === cid) { if (o) this.send(p, o); return true; } return false; }
  // the most one hit may take (a bound, not the damage roll): level, weapon and its enchant, with room for skills and criticals
  capOf(row) { let d = {}; try { d = JSON.parse(row.data); } catch (e) {} const lv = Math.max(1, row.lv | 0), w = d.eq && d.eq.wpn, en = w ? E.int(w.en) : 0, mage = /^mage/.test(row.ch);
    const skl = new Set(); if (d.skl && typeof d.skl === 'object') for (const k in d.skl) if (d.skl[k]) skl.add(k);
    const F = E.GD.MORF || {}, mor = typeof d.mor === 'string' && d.cb && d.cb.look > 0 && F[d.mor] && lv >= F[d.mor][1] ? d.mor : '';   /* the shape this character really wears: saved by the server, book owned, level reached */
    const job = E.jobOf(row.ch, d.job), wi = w && E.IT[w.id] || null, sp = job === 'd' ? E.spOf(d) : 0;
    const pc = wi && Array.isArray(wi.prc) && PROC[wi.prc[1]] ? Object.assign({ c: +wi.prc[0] || 0 }, PROC[wi.prc[1]](+wi.prc[2] || 0)) : null;
    return { d, ed: guard(d), ws: wi && wi.sil ? 1 : 0, mg: wi && typeof w.mg === 'string' ? w.mg : '', px: PX.isOn(d), lv, skl, mor, sp, pc, cls: E.clsOf(row.ch), job, book: d.cb && d.cb.look > 0 ? 1 : 0, al: PVP.clampAl((d._sv || {}).al), cap: Math.round((60 + lv * 6 + en * 12 + (E.ITX.v ? E.ITX.v.dmg * 2 : 0)) * (mage ? 1.5 : 1) * (E.ITX.v ? 1 + E.ITX.v.sp / 10 : 1) * 4) }; }
  capSet(p, row) { const c = this.capOf(row); p.cap = c.cap; p.ed = c.ed; p.wsS = c.ws; p.mgS = c.mg; if (p.lvS && c.lv > p.lvS && p.hm) p.hb = hpTop(c.lv) * 1.5;   /* a new level fills the HP */ p.lvS = c.lv; p.skl = c.skl; p.clsS = c.cls; p.jobS = c.job; p.book = c.book; p.spS = c.sp; p.prS = c.pc; if (p.g) this.vt.load(p, c.d, facts(c.d, c.cls, c.job, c.lv)); if (!!p.px !== c.px) this.pxOf(p, c.d); if (p.morS !== c.mor) { p.morS = c.mor; if (p.ap) { p.ap.mo = c.mor; p.av++; } } this.alSet(p, c.al); this.frOf(p, Worn(c.d)); return c; }
  // the frame round a name, earned by a full page of the book (offer.js): what is saved, never what the page says
  frOf(p, n) { if ((p.frS || '') === n) return; p.frS = n; if (p.ap) { if (n) p.ap.fr = n; else delete p.ap.fr; p.av++; } }
  frSet(cid, n) { const p = this.pxP(cid); if (p) this.frOf(p, n); }

  // ---- 빛나는 픽시요정 (pixie.js). p.px = { l: life left (ms), t: when that was counted }, only while she is out and this character is connected.
  // Every operation and save counts what has passed (api.js); one who does neither is counted once a minute, at the end of her life, and on leaving
  pxP(cid) { for (const p of this.all) if (p.id && p.cid === cid) return p; return null; }
  pxOf(p, d) { const on = PX.isOn(d), was = !!p.px; p.px = on ? { l: PX.left(d), t: was ? p.px.t : Date.now() } : null; if (on !== was) { if (p.ap) { if (on) p.ap.px = 1; else delete p.ap.px; p.av++; } } return on !== was; }
  pxTake(cid) { const p = this.pxP(cid); if (!p || !p.px) return 0; const t = Date.now(), ms = Math.max(0, t - p.px.t); p.px.t = t; p.px.l -= ms; return ms; }
  pxSet(cid, d) { const p = this.pxP(cid); if (p && (p.px || PX.isOn(d))) this.pxOf(p, d); }
  pxCount(p) { if (!p.px) return; const ms = this.pxTake(p.cid); if (!(ms > 0)) return; const row = this.db.char(p.cid); if (!row) return; let d; try { d = JSON.parse(row.data); } catch (e) { return; }
    PX.spend(d, ms); this.db.saveChar(row.acc, row.cid, d); if (this.pxOf(p, d)) this.send(p, { t: 'px', on: 0, l: 0 }); }

  // a new socket (already upgraded): it has HELLO_TIMEOUT to say hi
  conn(ws, ip) {
    const now = Date.now() / 1000, c = this.cfg;
    const p = { ws, ip, id: 0, acc: null, cid: null, nm: '', realm: null, x: 0, z: 0, d: 0, a: 0, ap: null, vwx: 1e9, vwz: 1e9, sx: 0, sn: new Int32Array(256), sl: 0, mv: 0, av: 0, cell: null, seen: new Map(),
      last: now, alive: true, bucket: new Bucket(c.MSG_RATE || 30, c.MSG_BURST || 60, now), chat: new Bucket(1, 4, now), shout: new Bucket(0.2, 2, now), lastChat: '', drops: 0, dropT: 0, mseen: new Map(), mn: new Int32Array(384), hits: new Bucket(c.HIT_RATE || 40, c.HIT_BURST || 120, now), def: { ac: 10, ev: 0, dr: 0, mr: 0, lv: 1 }, cap: 0, dead: false, safe: false, mvT: 0, fillT: 0 };
    this.all.add(p);
    p.helloT = setTimeout(() => { if (!p.id) ws.close(4001, 'hello timeout'); }, (c.HELLO_TIMEOUT_S || 10) * 1000);
    ws.on('pong', () => { p.alive = true; });
    ws.on('message', (data, bin) => { try { this.onMsg(p, data, bin); } catch (e) { this.odd(p, e); if (p.id && !(p.realm && p.realm.ps.get(p.id) === p)) { ws.close(4011, 'hello'); this.leave(p); } } });   /* one who came in only by half is not left standing there */
    ws.on('close', () => { try { this.leave(p); } catch (e) { this.oops(e); } });
    ws.on('error', () => {});
  }
  // to everyone of a realm within r metres of a spot
  around(srv, x, z, r, o) { const R = this.realms.get(srv); if (R) for (const q of R.ps.values()) if (Math.hypot(q.x / 100 - x, q.z / 100 - z) <= r) this.send(q, o); }
  send(p, o) { if (p.ws.readyState === 1) this.sendText(p, encode(o)); }
  sendText(p, s) { const ws = p.ws; if (ws.readyState !== 1) return; if (ws.bufferedAmount > (1 << 20)) { ws.terminate(); return; } ws.send(s); this.stats.out += s.length; }
  err(p, c) { this.send(p, { t: 'err', c }); }
  // a word that could not be worked through is answered like one that could not be read; at most one a minute is written down
  odd(p, e) { this.oops(e); this.err(p, 'bad_msg'); }
  // something went wrong in one place: written down, at most once a minute, and the world goes on
  oops(e) { const now = Date.now() / 1000; this.stats.odd = (this.stats.odd || 0) + 1; if (now - (this.oddT || 0) > 60) { this.oddT = now; console.error('live:', e && e.stack || e); } }
  capTry(p, row) { try { this.capSet(p, row); } catch (e) { this.oops(e); } }

  onMsg(p, data, bin) { if (p.out) return;   /* put out already: what was still on its way counts no more */
    const now = Date.now() / 1000; p.last = now; this.stats.msgs++;
    if (!p.bucket.take(now)) { if (now - p.dropT > 10) p.drops = 0; p.dropT = now; if (++p.drops > 200) p.ws.close(4008, 'rate'); return; }   /* a phone that stood still says a second of words at once: that is forgotten again, a flood is not */
    const m = bin ? null : decode(data); if (!m) return this.err(p, 'bad_msg');
    if (m.t === 'ping') return this.send(p, { t: 'pong', c: m.c });
    if (!p.id) { if (m.t === 'hi' && !p.joining) this.hello(p, m); else this.err(p, 'hello_first'); return; }
    if (m.t === 'mv') {
      let x = num(m.x, 1e8), z = num(m.z, 1e8); if (p.pullT) { if (now < p.pullT && !p.down) { x = p.x; z = p.z; } else p.pullT = 0; }   /* dragged by a boss (tech.js) or held by a knight's chain (chained): it stands where the server put it until then */ if (x == null || z == null || p.du && this.duel.held(p, m, now)) return;
      const jump = Math.hypot(x - p.x, z - p.z) > 2000; if (x !== p.x || z !== p.z) p.mvT = now; if (jump) p.fillT = now + 3;
      // a closed ground (Lv51 and above until the cap is raised): nobody walks, teleports or sends coordinates into it. One who is standing in it (saved there before it closed) goes to the first town
      if (this.terrain && this.terrain.lockLv && p.id && this.terrain.locked(x / 100, z / 100)) { if (this.terrain.locked(p.x / 100, p.z / 100)) { const h = this.terrain.home(); p.x = Math.round(h[0] * 100); p.z = Math.round(h[1] * 100); p.realm.place(p); } p.lockN = (p.lockN || 0) + 1; this.send(p, { t: 'pos', x: p.x, z: p.z, j: 1 }); return; }
      // walks through walls and teleports nobody granted are refused and the client is put back (moveOk). Walking itself has a budget far above any pace the game
      // gives (MOVE_MAX): a client that hops from monster to monster is put back. Granted jumps (portals, scrolls, the mage's blink) are outside it
      if (this.terrain && p.realm.wild && p.id && (x !== p.x || z !== p.z)) { const d = Math.hypot(x - p.x, z - p.z) / 100; p.jumped = 0;
        if (!this.moveOk(p, p.x / 100, p.z / 100, x / 100, z / 100, now)) { this.send(p, { t: 'pos', x: p.x, z: p.z, j: jump ? 1 : 0 }); return; }
        if (d < 20 && !p.jumped) { const MM = MOVE_MAX * (E.ITX.v ? 1 + E.ITX.v.mv / 100 : 1); if (p.mvB == null) { p.mvB = MM * MOVE_BANK; p.mvBT = now; } p.mvB = Math.min(MM * MOVE_BANK, p.mvB + (now - p.mvBT) * MM); p.mvBT = now;
          if (d > p.mvB) { p.fastN = (p.fastN || 0) + 1; this.send(p, { t: 'pos', x: p.x, z: p.z, j: 0 }); return; } p.mvB -= d; } }
      { const d = (m.d | 0) & 7, a = Math.max(0, Math.min(ANIMS - 1, m.a | 0)); if (x !== p.x || z !== p.z || d !== p.d || a !== p.a) { p.x = x; p.z = z; p.d = d; p.a = a; p.tm = tmIn(m.s); p.tA = Date.now(); p.mv++; p.realm.place(p); } }   /* the message also comes when only the HP changed: nothing the others see did, so nothing goes out to them */
      if (m.f != null) { p.safe = !!(m.f & 2) && this.nearTown(x / 100, z / 100); if (p.realm.wild) this.vit(p, m.f, m.h, m.hm, now, m.b, m.q); else p.dead = !!(m.f & 1); } return;
    }
    if (m.t === 'qf') { if (p.dead || p.down) return; const v = this.qf.drink(p.cid, m.k, now); if (v > 0 && p.hb != null) p.hb = Math.min(p.hm * 1.5, p.hb + v); if (p.g) this.vt.drink(p, v, now); return; }   /* a potion drunk (quaff.js): the HP may rise by that much more */
    if (m.t === 'dv') { this.dev.hear(p, m, now); return; }   /* how it runs on the device (device.js) */
    if (m.t === 'det') { p.det = this.detOf(this.db.char(p.cid), m.v); return; }
    if (m.t === 'ap') { const a = cleanAp(m, p.ap.lk); if (a.mo !== (p.morS || '')) { const row = this.db.char(p.cid); if (row) this.capSet(p, row); }   /* a new shape: look at what the server saved, never at what the client says */
      if (a.su) { const was = a.su; if (suOk(p, a.su) !== a.su && now - (p.suT || 0) >= 2) { p.suT = now; const row = this.db.char(p.cid); if (row) this.capSet(p, row); } a.su = suOk(p, was); if (!a.su) delete a.su; }   /* one just learned, or a level just gained: look again at what is saved, at most every 2 s */
      a.mo = p.morS || ''; a.pk = p.pk | 0; if (p.lw) a.lw = p.lw; if (p.px) a.px = 1; if (p.frS) a.fr = p.frS; if (p.af) a.af = p.af; p.ap = a; p.av++; return; }
    if (m.t === 'vw') { const x = num(m.x, 1e6), z = num(m.z, 1e6); if (x != null && z != null) { p.vwx = Math.max(3000, x); p.vwz = Math.max(3000, z); } if (m.s !== undefined) p.sx = halfOf(num(m.s, 1e6)); return; }   /* cm, half extents; s: half of the screen alone */
    if (m.t === 'chat') return this.chat(p, m, now);
    if (m.t === 'h') return this.hits(p, m, now);
    if (m.t === 'ph') return this.pvpHit(p, m, now);
    if (m.t === 'pt') return this.petsOf(p, m, now);
    if (m.t === 'sp') return this.sup.msg(p, m, now);
    if (m.t === 'pty') return this.party.msg(p, m, now);
    if (m.t === 'tp') return this.tpAsk(p, m, now);
    // a skill was cast: those who see the caster are told which and where, in their next snapshot (the look only: no numbers,
    // what it hits is judged as before). At most a few a second each; the point must be near the caster.
    if (m.t === 'sk') { const k = m.k | 0, x = num(m.x, 1e8), z = num(m.z, 1e8); if (!(k >= 0 && k < 256) || x == null || z == null || p.dead || p.down) return;
      const id = SKNET[k]; if (!id) return; const mg = id === p.mgS && !(p.skl && p.skl.has(id));   /* the spell on its sword, burst upon a person: the look of it, nothing else */
      if (!mg) { if (!(p.skl && p.skl.has(id))) { if (now - (p.sklT || 0) < 2) return; p.sklT = now; const row = this.db.char(p.cid); if (row) this.capSet(p, row); if (!p.skl.has(id)) return; } }   /* only a skill this character has learned is shown to the others (one fresh look at most every 2 s, for one just learned) */
      /* b: only begun (the mage's great spells): those about see the motion; the word itself follows when it leaves the staff, and only that one counts */
      const bg = m.b === 1 && !mg; if (bg && !(CAST[id] && p.clsS === 'mage')) return; if (id === 'm_blink') p.cgS = null; if (!bg) { if (!mg && HOLD[id]) this.holdOn(p, id, now); if (!mg && p.g) this.vt.cast(p, id, now); }
      if (bg && !this.castBegin(p, id, now, m.g)) return;   /* before what is only for the eyes of others: a casting begun is taken down even when it is not shown */
      if (!p.skB) p.skB = new Bucket(3, 6, now); if (!p.skB.take(now)) return; if (Math.abs(x - p.x) > 3000 || Math.abs(z - p.z) > 3000) return;
      if (!bg && !mg) this.cast(p, id, now, x / 100, z / 100); if (p.csT !== this.tk + 1) { p.cs = []; p.csT = this.tk + 1; } if (p.cs.length >= 3) p.cs.shift(); p.cs.push([bg ? k + 256 : k, Math.round(x), Math.round(z), tmIn(m.s)]); return; }   /* up to three in one beat, in their order */
    if (m.t === 'df') return this.defs(p, m);
    if (m.t === 'af') return this.afSet(p, m.b | 0, now);
  }
  // ---- moves. The server's ground is the client's cell for cell (src/terrain.js), so:
  //  - a walk (under 20 m) may not end in or cross ground that is blocked;
  //  - a jump (20 m or more) must be a way the game has: a portal (standing on it, to where it leads), or to a place anyone may
  //    be sent to from anywhere — a town's arrival point (return scroll, the teleporter, waking up after a fall), the hero's start,
  //    the market's gate and the market's way home;
  //  - the two moves a player asks for just before (tp): a mage's blink (up to 8 m, over a wall, onto open ground) and a
  //    teleport scroll (up to 40 m, onto open ground, only with one in the bag).
  arrivals() { if (this.arr) return this.arr; const W = this.terrain.world, A = [];
    for (const T of W.towns || []) A.push(T.a || T.p); A.push(this.terrain.start()); if (W.mkt && W.mkt.in) A.push(W.mkt.in);
    const M = W.mkt; if (M) for (const q of W.portals || []) if (q.p[0] >= M.x0 && q.p[0] < M.x0 + (M.w || 256) && q.p[1] >= M.z0 && q.p[1] < M.z0 + (M.w || 256)) A.push(q.to);
    return (this.arr = A); }
  // where a remembered place leads: one kept before the town there went (no "v"), to the first town
  tmPlace(m) { const T = this.terrain; return T && (!m.v && T.inWas(m.x, m.z) || !T.ground(m.x, m.z)) ? T.start() : [m.x, m.z]; }
  mapNo() { return this.terrain ? this.terrain.world.mapv | 0 : 0; }
  jumpOk(ox, oz, nx, nz) { const W = this.terrain.world, near = (a, x, z, r) => Math.hypot(a[0] - x, a[1] - z) <= r;
    for (const q of W.portals || []) if (near(q.to, nx, nz, 4) && near(q.p, ox, oz, q.r + 3)) return true;
    for (const a of this.arrivals()) if (near(a, nx, nz, 4)) return true; return false; }
  moveOk(p, ox, oz, nx, nz, now) {
    const T = this.terrain, d = Math.hypot(nx - ox, nz - oz), g = p.grant, G = p.go;
    if (G) { if (now >= G.t) p.go = null; else if (Math.hypot(nx - G.x, nz - G.z) < 2 && !T.blocked(nx, nz, 0.05)) { p.go = null; p.jumped = 1; return true; } }
    if (g && now >= g.t) p.grant = null; else if (g) { const lim = g.k === 'blink' ? 8.6 : 41; if (d > 1.5 && d <= lim && !T.blocked(nx, nz, 0.05)) { p.grant = null; p.jumped = 1; return true; } }   /* a grant is for ONE jump (an ordinary walking step neither uses it nor rides on it) */
    if (d >= 20) { if (this.jumpOk(ox, oz, nx, nz)) return true; p.tpBad = (p.tpBad || 0) + 1; return false; }
    if (T.blocked(ox, oz, 0.05)) return true;   // already stuck in a wall (a stale position): let it walk out
    if (T.blocked(nx, nz, 0.05) || !T.reach(ox, oz, nx, nz)) { p.wallN = (p.wallN || 0) + 1; return false; }
    return true; }
  // a jump is granted for what was really done: the mage's blink with the skill learned, its cooldown over and MP for it by the server's count;
  // a teleport scroll once for each scroll the saved bag holds (a grant counts against the bag until the save shows the scroll gone)
  tpAsk(p, m, now) { if (now < (p.tpT || 0) || now < (p.pullT || 0)) return; p.tpT = now + 0.5;
    if (m.k === 'blink') { const S = BLINK; if (p.clsS !== 'mage' || !(p.skl && p.skl.has('m_blink'))) return; const cd = p.cdS || (p.cdS = {}); if (now - (cd.m_blink || -1e9) < S.cd * 0.9) return;
      mpFill(p, now); if (p.mpB < S.mp) return;
      p.mpB -= S.mp; cd.m_blink = now; p.grant = { k: 'blink', t: now + 1.5 }; }
    else if (m.k === 'rand') { const row = this.db.char(p.cid); let d = {}; try { d = JSON.parse(row.data); } catch (e) {} let n = 0; for (const b of d.bag || []) if (b && b.id === 'tp_rand') n += Math.max(1, b.n | 0);
      const O = this.randOwed || (this.randOwed = new Map()); let o = O.get(p.cid); if (!o) { if (O.size > 50000) O.clear(); O.set(p.cid, o = { n, owed: 0 }); }
      if (n < o.n) o.owed = Math.max(0, o.owed - (o.n - n)); o.n = n; if (n - o.owed < 1) return; o.owed++; p.grant = { k: 'rand', t: now + 2 }; } }
  // safe ground: on the first map the towns' own safe boxes (shared rules, as the client), elsewhere a town or castle zone of the world map
  inTown(x, z) { const T = this.terrain; if (!T) return false; if (T.inOld && T.inOld(x, z, 0)) return R.inSafe(x, z, T.town.yaw, T.town.ws); const zn = T.zoneAt(x, z); return !!(zn && (zn.k === 1 || zn.k === 2)); }
  nearTown(x, z) { if (!this.terrain) return true; for (const t of this.terrain.world.towns || []) if (Math.hypot(t.p[0] - x, t.p[1] - z) < 140) return true; return false; }
  // a monster's debuff on a player, for the others to see (ap.af: LK). The client says which it feels (one shut in stopped time feels none; it may end early): of those, the ones a
  // monster here really put on it, and no longer than such a one can last (DBT)
  afSet(p, b, now) { let v = 0; p.afT = 0; if (b && p.afG && !p.dead) for (const k in p.afG) if (b & k && p.afG[k] > now) { v |= +k; p.afT = Math.max(p.afT, p.afG[k]); } if (v === (p.af | 0)) return; p.af = v; if (p.ap) { if (v) p.ap.af = v; else delete p.ap.af; p.av++; } }
  // a player's defence as their client works it out (AC, evasion, damage reduction, MR), kept inside what their level allows
  defs(p, m) { const lv = p.cap ? p.lvS : 1, n = (v, lo, hi) => Math.max(lo, Math.min(hi, Math.round(+v || 0)));
    const X = E.ITX.v || { ac: 0, ev: 0, dr: 0, mr: 0 }; p.def = { lv, ac: n(m.ac, -(20 + lv * 2 + X.ac), 10), ev: n(m.ev, 0, 18 + lv / 3 + X.ev), dr: n(m.dr, 0, 6 + lv / 2 + X.dr), mr: n(m.mr, 0, 50 + lv + X.mr) }; }
  // hits on monsters: [[id, damage, stun s, slow s], ...]. Each must reach (18 m), be within the player's hit size, and the
  // player's rate of hits; the monster's HP is the server's
  // w beside L: the whole of the player's own blows, what went past a monster's last HP included (vital.js dealt)
  // [id, damage, stun s, slow s, pet index (-1: the player), root s, chill s, pull x cm, pull z cm, what clings to it (LK: only a look), for how many s]; a pet's blow is measured from the pet, which stays near its owner
  // The two skills that do more than damage (the knight's chain: a pull; the ranger's frost arrow: frozen stiff) leave a ticket when they are cast:
  // the right class, the skill learned (checked by the caller), its own cooldown over, and MP for it by the server's own count (a pool that fills as fast as
  // potions and rest can at most). Only a hit that comes with a live ticket may pull or freeze, once - any other hit asking for it is an ordinary hit.
  cast(p, id, now, x, z) { const c = p.cgS; if (c && c.id === id) { p.cgS = null; if (now < c.to) { if (c.S) this.castGive(p, id, now, x, z); return; } } if (this.castTake(p, id, now)) this.castGive(p, id, now, x, z); }
  castOf(p, id) { const key = p.clsS + ':' + id, X = SKX[key], C = CCX[key], N = TNT[key], S = X || C || N; return !S || (S.job && p.jobS !== S.job) || !(p.skl && p.skl.has(id)) ? null : { S, X, C, N }; }
  // what it costs: mana and its cooldown
  castTake(p, id, now) { const o = this.castOf(p, id); if (!o) return null; const S = o.S, cd = p.cdS || (p.cdS = {}); if (now - (cd[id] || -1e9) < S.cd * 0.9) return null;
    mpFill(p, now); if (p.mpB < S.mp) return null; p.mpB -= S.mp; cd[id] = now; return S; }
  // and what it may do from now on
  castGive(p, id, now, x, z) { const { X, C, N } = this.castOf(p, id) || {}; if (N) { const w = p.realm && p.realm.wild; if (w) this.send(p, { t: 'tn', L: w.taunt(p, N.r, N.s) }); return; } if (X) (p.tkS || (p.tkS = {}))[id] = now + 4;
    if (C) { const L = p.ccS || (p.ccS = []); if (L.length > 12) L.shift(); L.push({ C, n: C.n, until: now + C.w, mob: null, x: Number.isFinite(x) ? x : p.x / 100, z: Number.isFinite(z) ? z : p.z / 100 }); } }
  // a great spell begun (CAST): paid for at once (cgS: what was paid, and until when it can still be on its way). Let go (cast), it is not paid for again.
  // Dragged off before that (castBreak: by a boss, by a knight's chain; the same way for whatever may stun a person one day), it is given back, here and on the page, once: cgS is gone with it
  castBegin(p, id, now, g) { if (now < (p.dragT || 0) || Number.isFinite(g) && g < (p.drG || 0) && now * 1000 - p.drG < 5000) { this.send(p, { t: 'cb', k: SKNET.indexOf(id) }); return false; } const was = (p.cdS || {})[id], S = this.castTake(p, id, now); p.cgS = { id, S, was, to: now + CAST[id] / 0.7 + 1 }; return true; }
  castBreak(p, now) { const c = p.cgS; if (!c) return false; p.cgS = null; now = now || Date.now() / 1000; if (now >= c.to) return false; if (c.S) { mpFill(p, now); p.mpB += c.S.mp; if (c.was === undefined) delete p.cdS[c.id]; else p.cdS[c.id] = c.was; } this.send(p, { t: 'cb', k: SKNET.indexOf(c.id) }); return true; }
  // how long this hit may stun, slow and root (w: which of the three it asks for): the most that a live allowance of a cast skill gives - each one it
  // draws on loses a use - or else the weapon's own chance effect, no oftener than three times its chance. Anything else: nothing.
  // An allowance holds for its own target only: a one-target skill for the first monster it touches, the others for monsters within 25 m of where the skill was cast.
  cc(p, now, w, mob) { const out = { stun: 0, slow: 0, root: 0 }, L = p.ccS;
    if (L) for (let i = L.length - 1; i >= 0; i--) { const t = L[i]; if (now > t.until || t.n <= 0) { L.splice(i, 1); continue; } if (mob && (t.C.one ? t.mob != null && t.mob !== mob.id : Math.hypot(mob.x - t.x, mob.z - t.z) > 25 + mob.r)) continue; let u = 0; for (const k of CCK) if (w[k] && (t.C[k] || 0) > out[k] && !(t.C.nb && k === 'stun' && mob && (mob.T.boss || mob.T.dragon))) { out[k] = t.C[k]; u = 1; } if (u) { t.n--; if (mob && t.C.one) t.mob = mob.id; } }
    const pr = p.prS; if (pr) for (const k of CCK) if (w[k] && !out[k] && pr[k] && (p.prB || 0) >= pr.cost) { p.prB -= pr.cost; out[k] = pr[k]; }
    const mc = MGC[p.mgS]; if (mc) for (const k of CCK) if (w[k] && mc[k] && !out[k] && (p.mgB || 0) >= mc.cost) { p.mgB -= mc.cost; out[k] = mc[k]; }
    return out; }
  ticket(p, id, now) { const t = p.tkS && p.tkS[id]; if (!t || now > t) return false; p.tkS[id] = 0; return true; }
  // a boss that cannot get at them takes no harm: they are told at the first such blow, with the HP it really has (h), and why (q: 1, without the words) once in five seconds;
  // ok: 1 when a blow counts again. pt: only the summon stands where it cannot be got at, not its owner
  noBlow(p, mob, now, pt) { const S = p.nbS || (p.nbS = new Set()), say = now > (p.nbT || 0), first = !pt && !S.has(mob.id); if (!say && !first) return; if (say) p.nbT = now + 5; if (first) { if (S.size > 20) S.clear(); S.add(mob.id); }
    const o = { t: 'nb', id: mob.id, h: Math.ceil(mob.hp) }; if (!say) o.q = 1; if (pt) o.pt = 1; this.send(p, o); }
  hits(p, m, now) {
    const W = p.realm.wild; if (!W || !Array.isArray(m.L) || p.dead) return; if (p.g && m.w > 0) this.vt.dealt(p, Math.min((p.cap || 0) * Math.min(24, m.L.length), num(m.w, 1e8) || 0), now);
    for (const h of m.L.slice(0, 24)) { if (!Array.isArray(h) || !p.hits.take(now)) continue; const mob = W.mobs.get(h[0] | 0); if (!mob || mob.dead) continue;
      const pi = h[4] == null ? -1 : h[4] | 0, pet = pi >= 0 ? (p.pets || [])[pi] : null; if (pi >= 0 && (!pet || pet.dead)) continue; const by = pet || p;
      if (Math.hypot(mob.x - by.x / 100, mob.z - by.z / 100) > (mob.raid ? HIT_B : HIT_R) + mob.r) continue;
      let v = Math.max(0, Math.min(p.cap || 0, Math.floor(+h[1] || 0))), chill = 0, ic = -1, pull = null;
      /* all the damage one player (summons included) may deal in a second: a quarter of the one-hit bound, with ten seconds' worth banked for a burst over many monsters.
         A fair weapon deals about a tenth of this on one target; hits past it count for what is left, then nothing */
      { const R = (p.cap || 0) * DMG_RATE * fastOf(p.lvS); if (p.dmB == null) { p.dmB = R * DMG_BANK; p.dmT = now; } p.dmB = Math.min(R * DMG_BANK, p.dmB + (now - p.dmT) * R); p.dmT = now; const B = (p.cap || 0) / 4 * E.ELEM.most(E.MT[mob.type], p.clsS === 'mage' || p.jobS === 'd', p.wsS), O = mob.pb || (mob.pb = new Map()); let o = O.get(p.cid); if (!o) { onePrune(O, now); O.set(p.cid, o = [B * ONE_BANK, now]); } o[0] = Math.min(B * ONE_BANK, o[0] + (now - o[1]) * B * ONE_RATE * fastOf(p.lvS)); o[1] = now;
        const room = Math.min(p.dmB, o[0]); if (v > room) { v = Math.max(0, Math.floor(room)); p.dmCut = (p.dmCut || 0) + 1; } p.dmB -= v; o[0] -= v; }
      if (!pet && +h[6] > 0) {   /* frost arrow: whether it takes is rolled here, by the monster's MR and the levels (the client's magHit) - dodged altogether, or hit and frozen. The caster is told which */
        const ok = this.ticket(p, 'a_ice', now) && Math.random() < Math.max(0.05, Math.min(0.95, 0.92 + ((p.lvS || 1) - mob.T.lv) * 0.02 - (mob.T.mr || 0) * 0.006));
        if (ok) chill = 10; else v = 0; ic = ok ? 1 : 0; }
      if (!pet && h[7] != null && h[8] != null && this.ticket(p, 's2', now)) {   /* chain: within 10 m, nothing between the two, never into a town or onto a caster standing safe */
        const px = p.x / 100, pz = p.z / 100, T = this.terrain;
        if (Math.hypot(mob.x - px, mob.z - pz) <= CHAIN_R + mob.r + 1 && !p.safe && (!T || (T.clearLine(px, pz, mob.x, mob.z, 0.3) && !this.inTown(+h[7] / 100, +h[8] / 100)))) pull = [+h[7] / 100, +h[8] / 100]; }
      /* stun, slow, root: only what would lengthen the monster's own count is a request, and a request needs an allowance (a pet's blow: the bear's stun, with the skill learned) */
      let st = Math.min(5, +h[2] || 0), sl = Math.min(8, +h[3] || 0), ro = Math.min(6, +h[5] || 0); if (!(st > (mob.stun || 0) + 0.05)) st = 0; if (!(sl > (mob.slow || 0) + 0.05)) sl = 0; if (!(ro > (mob.root || 0) + 0.05)) ro = 0;
      if (!pet && p.prS) p.prB = Math.min(2, (p.prB == null ? 1 : p.prB) + p.prS.c * 3); if (!pet && MGC[p.mgS]) p.mgB = Math.min(2, (p.mgB == null ? 1 : p.mgB) + MGC[p.mgS].c * 3);
      if (st > 0 || sl > 0 || ro > 0) { if (pet) { st = p.jobS === 'd' && p.skl && p.skl.has('n_bear') ? Math.min(st, 1.5) : 0; sl = ro = 0; } else { const a = this.cc(p, now, { stun: st > 0, slow: sl > 0, root: ro > 0 }, mob); st = Math.min(st, a.stun); sl = Math.min(sl, a.slow); ro = Math.min(ro, a.root); } }
      const took = W.hurt(p, mob, v, st, sl, pet, ro, chill, pull, h[9] | 0, +h[10] || 0); if (ic >= 0) this.send(p, { t: 'ice', m: mob.id, ok: ic && !(mob.chill > 0) ? 2 : ic }); if (took === false) this.noBlow(p, mob, now, pet && W.canHit(mob, p)); else if (!pet && p.nbS && p.nbS.delete(mob.id)) this.send(p, { t: 'nb', id: mob.id, ok: 1 }); }
  }
  // the player's summons: [[index, x cm, z cm], ...] — those not listed are gone (fallen or sent away). Within 40 m of their owner
  // Only a druid has them, and no more than the summoning skills learned, nor than its level lets out at once (GD.PETCAP). Each has HP by the server's count (the most a summon of the owner's level can have,
  // mending slowly): monsters' blows take it down, and one that falls is gone for PET_BACK seconds (the summoning skill's cooldown) whatever the client says
  petsOf(p, m, t) { if (!Array.isArray(m.L)) return; const was = p.pets || [], now = [], T = t == null ? Date.now() / 1000 : t; let max = 0; if (p.jobS === 'd' && p.skl) for (const k of PET_SK) if (p.skl.has(k)) max++; max = Math.min(max, PET_CAP[Math.min(PET_CAP.length - 1, p.lvS || 1)]);   /* one at Lv5, six from Lv65 */
    const H = p.petH || (p.petH = []), cap = PET_HP[0] + PET_HP[1] * (p.lvS || 1);
    for (const r of m.L.slice(0, 6)) { if (!Array.isArray(r)) continue; const i = r[0] | 0, x = num(r[1], 1e8), z = num(r[2], 1e8); if (i < 0 || i >= max || x == null || z == null || Math.hypot(x - p.x, z - p.z) > 4000) continue;
      const h = H[i] || (H[i] = { hp: cap, t: T, back: 0 }); if (T < h.back) continue; h.hp = Math.min(cap, (h.hp <= 0 ? cap : h.hp) + (T - h.t) * cap * 0.03); h.t = T;
      const o = was[i] && !was[i].dead ? was[i] : { pet: 1, i, own: p, dead: false, def: {} }; o.x = x; o.z = z; now[i] = o; }
    for (const o of was) if (o && now[o.i] !== o) o.dead = true; p.pets = now; }
  petHurt(q, v, t) { const p = q.own, h = p.petH && p.petH[q.i]; if (!h || q.dead) return; v = petCut(h, v, t); h.hp -= v; if (h.hp <= 0) { q.dead = true; h.back = t + PET_BACK; if (p.pets && p.pets[q.i] === q) p.pets[q.i] = undefined; this.send(p, { t: 'pd', i: q.i }); } }
  // a monster's blow on a player
  bitten(q, v, k, now, mob) { if (q.g) this.vt.blow(q, v, k, mob, now); if (k !== 'arrow' && k !== 'fire') this.struck(q, v, now); if (q.hpE != null && !q.down) q.hpE -= v; if (v > 0) this.duel.other(q); }
  // the player's HP as the server sees it: the client's word, less the monsters' blows, and healing no faster than potions, skills and
  // regeneration can (a bank of 1.5x max HP refilled at 30% of max + 40 a second, which also covers shields and damage cuts; a potion drunk adds its own, quaff.js).
  // Down by the server's count: no more hits from them and the monsters leave them, until their client has shown them down and back up
  // A report was written before the blows still on their way to that client: b, the sum of all blows it has taken since it came in, tells which those are, and they are
  // taken off the HP it reports. Without this a blow was given back by the report that crossed it, and quick blows felled a player on their own screen only, by nobody's hand
  vit(p, f, h, hm, now, b, q) { b = sumOf(p, b); q = endsOf(q);
    if (p.g && p.V) { if (this.vt.on) return this.vitS(p, f, h, hm, now, b, q); this.vt.beside(p, f | 0, Math.max(0, num(h, 1e6) || 0), Math.max(1, num(hm, 1e6) || 1), now, b, q); }
    const cap = hpTop(p.lvS || 1); hm = Math.max(1, Math.min(cap, num(hm, 1e6) || 1)); h = Math.max(0, Math.min(hm, num(h, 1e6) || 0)); const dead = !!(f & 1); p.hpT = now;
    if (p.down) { if (dead) p.sawDead = 1; else if (p.sawDead) { p.down = 0; p.sawDead = 0; p.hpE = h; p.hm = hm; p.hb = hm; } p.dead = !!p.down || dead; return; }
    if (p.hold && (dead || now - p.hold.t > HOLD_S)) return this.holdEnd(p, now, dead);
    if (dead && !p.dead) { if (this.duel.falls(p, now)) return this.down(p, now); this.fell(p, now); } p.dead = dead; if (dead) { p.hpE = h; p.hm = hm; p.hb = hm * 1.5; p.hbT = now; return; }
    if (p.hold && !(b >= p.hold.b)) return;   /* written before that blow, or not to be told: it says nothing of it */
    if (!dead) p.up = 1; const alive = h > 0, way = alive ? this.onWay(p, b, h, now) : null; if (way) h -= way.v;
    if (p.hpE == null) { p.hpE = h; p.hm = hm; p.hb = hm * 1.5; p.hbT = now; if (!alive || h > 0) return; }
    const up = hm > p.hm; if (hm !== p.hm) { p.hm = hm; p.hpE = Math.min(p.hpE, hm); p.hb = Math.min(p.hb, hm * 1.5); }   /* gear put on or off, a level: the count goes on from where it was */
    p.hb = Math.min(hm * 1.5, p.hb + (now - p.hbT) * (hm * 0.3 + 40)); p.hbT = now;
    if (h - p.hpE > p.hb && (now - (p.lvT || 0) > 1 || up && now - (p.lvU || 0) > 0.2) && this.db && p.cid) { p.lvT = now; if (up) p.lvU = now; const row = this.db.char(p.cid); if (row && (row.lv | 0) > (p.lvS || 1)) this.capSet(p, row); }   /* full at once: a level just reached, perhaps, that is not known here yet */
    if (h > p.hpE) { const g = Math.min(h - p.hpE, p.hb); p.hb -= g; p.hpE += g; } else p.hpE = h;
    if (alive && h <= 0) { if (p.hold) this.held(p); if (way.by) this.fall(way.by, p, now, way.fair, way.D); return; }   /* it stands, but what is on its way fells it: by a player's hand, that is a kill; by a monster's, its own screen shows it in a moment (or tick puts it down) */
    if (p.hold && p.hpE <= 0) return this.holdEnd(p, now); if (p.hold) this.held(p);
    if (p.hpE <= 0) this.down(p); else if (h > p.hpE + 1) this.send(p, { t: 'hp', v: Math.floor(p.hpE) }); }
  // the same by the server's own count (vital.js), when that is the one that decides: what the client says of its HP holds as far as something can have filled it
  vitS(p, f, h, hm, now, b, q) {
    const T = this.vt, dead = !!(f & 1); hm = Math.max(1, num(hm, 1e6) || 1); h = Math.max(0, Math.min(hm, num(h, 1e6) || 0)); p.hpT = now;
    if (p.down) { if (dead) p.sawDead = 1; else if (p.sawDead && this.nearTown(p.x / 100, p.z / 100)) { p.down = 0; p.sawDead = 0; T.wipe(p.g); p.hm = Math.min(hm, p.V.max); p.hpE = Math.min(h, p.hm); p.z0 = 0; } p.dead = !!p.down || dead; return; }
    if (p.hold && (dead || now - p.hold.t > HOLD_S)) return this.holdEnd(p, now, dead);
    if (dead && !p.dead) { if (this.duel.falls(p, now)) return this.down(p, now); this.fell(p, now); } p.dead = dead; if (dead) { T.wipe(p.g); p.hpE = 0; p.hm = Math.min(hm, p.V.max); p.g.dead = 1; p.z0 = 0; return; }
    if (p.hold && !(b >= p.hold.b)) return;
    p.up = 1; if (p.g.dead === 1) { p.g.dead = 0; if (this.nearTown(p.x / 100, p.z / 100)) p.hpE = null; else p.g.dead = 2; }
    const way = h > 0 ? this.onWay(p, b, h, now) : null, o = T.see(p, p.hpE, h, hm, now, b, q), tell = o.tell, air = o.way; p.hm = o.hm; p.hpE = o.H;
    if (p.hpE > 0) { p.z0 = p.z1 = 0; if (p.hold) this.held(p); if (tell) this.send(p, { t: 'hp', v: Math.max(1, Math.floor(p.hpE + air)) }); return; }
    if (h > air) { if (p.hold) return this.holdEnd(p, now); }   /* it has taken every blow and says it stands: not by this count */
    else if (way && way.by) { if (p.hold) this.held(p); return this.fall(way.by, p, now, way.fair, way.D); }
    if (!p.z0) p.z0 = now; if (h > air) { if (!p.z1) p.z1 = now; if (now - p.z1 > 0.5) this.down(p, now); return; } p.z1 = 0;   /* half a second for the word that explains it */
    if (T.late(p, b, way ? way.v : 0, now)) this.down(p, now); }   /* blows not yet landed: as long as none is older than WAY_S */
  // blows sent to this player that its client answers for in the order they come (all but a monster's arrows and bolts, which fly on its screen first): their sum, and the last few seconds' one by one
  struck(q, v, now, by, fair, D) { if (!(v > 0)) return; q.bs = (q.bs || 0) + v; const L = q.bl || (q.bl = []); while (L.length && now - L[0][0] > WAY_S) L.shift(); L.push([now, v, by || null, fair, D || null]); }
  // of those, the ones the client had not taken when it wrote b: how much they are together, and whose blow brings h to nothing. A client that tells no b, or one silent about a blow for WAY_S seconds, is believed as it is
  onWay(p, b, h, now) { const o = { v: 0, by: null, fair: false, D: null }, L = p.bl; if (!L || !Number.isFinite(b)) return o; let n = (p.bs || 0) - b, i = L.length; while (i > 0 && n > 0 && now - L[i - 1][0] <= WAY_S) n -= L[--i][1];
    for (; i < L.length; i++) { const w = L[i]; if (o.v < h && o.v + w[1] >= h) { o.by = w[2]; o.fair = w[3]; o.D = w[4]; } o.v += w[1]; } return o; }
  // ---- brought to nothing by a player, by the server's count. One whose own skill may have taken the blow (HOLD) is given HOLD_S seconds to say so: a report from after the blow that shows them
  // standing keeps them up, as far as the healing bank goes (vit); "dead", or no such word in time, or leaving, and they fall. Who struck, whether it was fair and whether it was a duel stay as they were at the blow (p.hold)
  fall(k, q, now, fair, D) { if (!this.holdMay(q, now)) return this.pvpKill(k, q, now, fair, D); q.hold = { t: now, k, fair, D: D || null, b: q.bs || 0 }; }
  holdEnd(q, now, dead) { const o = q.hold; q.hold = null; this.pvpKill(o.k, q, now, o.fair, o.D); if (dead) q.sawDead = 1; this.send(o.k, { t: 'pa', id: q.id, v: 0, h: 0, m: Math.round(q.hm || 1), o: 1 }); }
  // p.hd: skill -> when it began, by the server's clock: the cast it was told of, or else (g) the blow it is taken to have stopped. While it lasts it may keep them up again and again; then not before it can be cast again
  holdHas(p, id) { return !!p.skl && p.skl.has(id) && (id !== 'n_bform' || /m/.test(p.ap && p.ap.su || '')); }   /* the bear-man must be out, as the others see him */
  holdMay(p, now) { const H = p.hd || {}; for (const id in HOLD) if (this.holdHas(p, id)) { const S = HOLD[id], o = H[id]; if (!o || now - o.t <= S.d + 0.5 || now - o.t >= S.cd * 0.9) return true; } return false; }
  holdOn(p, id, now) { if (id === 'n_bform') return; const H = p.hd || (p.hd = {}), o = H[id]; if (!o || o.g && now - o.t <= 2 || now - o.t >= HOLD[id].cd * 0.9) H[id] = { t: now }; }
  held(p) { const now = p.hold.t, H = p.hd || (p.hd = {}); p.hold = null; let best = null; for (const id in HOLD) if (this.holdHas(p, id)) { const S = HOLD[id], o = H[id]; if (o && now - o.t <= S.d + 0.5) return; if ((!o || now - o.t >= S.cd * 0.9) && (!best || S.d > HOLD[best].d)) best = id; } if (best) H[best] = { t: now, g: 1 }; }
  // a client already lying dead on its own screen has shown it: without that, one put down a second time while it lay there (silent, so
  // its HP went stale) never showed "dead" again after reviving and stayed down - no hits either way - until it reconnected
  // a fall of a duel costs nothing, and the server stands them up again (duel.js)
  down(p, now, D) { now = now || Date.now() / 1000; p.hold = null; p.cgS = null; D = p.du ? null : D === undefined ? this.duel.falls(p, now) : D; if (!p.down && !p.dead && !D) this.fell(p, now); p.sawDead = p.dead ? 1 : 0; p.down = 1; p.dead = true; p.hpE = 0; if (D) this.duel.lie(p, D, now); this.send(p, { t: 'hp', v: 0 }); }

  // ---- player against player and 성향 (the rules and the numbers: pvp.js)
  // the name the others see (ap.pk: 0 평범, 1 보라, 2 카오틱; ap.lw: its colour, PVP.step, told to them only when the step changes) and the player's own 성향, told whenever either changes
  alSet(p, al, now) { if (!this.pur) return; now = now || Date.now() / 1000; const pu = this.pur.get(p.cid) || 0; if (pu && pu <= now) this.pur.delete(p.cid); const st = PVP.status(al, pu, now), lw = PVP.step(al, pu, now);
    if (st === p.pk && lw === p.lw && al === p.al && p.alTold) return; p.al = al; p.pk = st; p.lw = lw; p.alTold = 1; if (p.ap && ((p.ap.pk | 0) !== st || (p.ap.lw | 0) !== lw)) { p.ap.pk = st; p.ap.lw = lw; p.av++; }
    this.send(p, { t: 'al', v: al, pk: st, lw, pu: st === 1 ? Math.ceil(pu - now) : 0, on: this.pvp.on ? 1 : 0, ml: this.pvp.minLv }); }
  alSave(p, f) { const row = this.db.char(p.cid); if (!row) return null; let d; try { d = JSON.parse(row.data); } catch (e) { return null; } if (!d || typeof d !== 'object') return null; d._sv = d._sv || {}; const out = f(d); this.db.saveChar(row.acc, row.cid, d); return out; }
  // why this one may not strike that one (null: may). Towns and safe ground by the server's own map; the first levels; one guild; the fallen. Two on a town's duelling ground (duel.js): any level and one guild, but still not one party
  pvpNo(p, q, now) { const S = this.pvp, D = p.realm.wild && q && q.id && q !== p && q.realm === p.realm ? this.duel.both(p, q) : null;   /* asked first: a duelling ground is open even with PVP 0 */ if (!S.on && !D || !p.realm.wild) return 'off'; if (!q || q === p || !q.id || q.realm !== p.realm) return 'none'; if (p.dead || p.down || q.dead || q.down || q.hpE == null) return 'down';
    if (!D) { if (this.duel.apart(p, q)) return 'line'; if ((p.lvS || 1) < S.minLv) return 'low'; if ((q.lvS || 1) < S.minLv) return 'guard'; } const px = p.x / 100, pz = p.z / 100, qx = q.x / 100, qz = q.z / 100;
    if (Math.hypot(px - qx, pz - qz) > S.range) return 'far'; if (!D && (this.inTown(px, pz) || this.inTown(qx, qz))) return 'safe';
    if (!D && this.gidOf) { const g = this.gidOf(p.cid); if (g && g === this.gidOf(q.cid)) return 'guild'; }
    if (this.party.side(p.cid) === this.party.side(q.cid)) return 'party';
    if (this.terrain && this.terrain.clearLine && !this.terrain.clearLine(px, pz, qx, qz, 0.2)) return 'wall'; return null; }
  // ph {L: [[player id, damage, spell, w], ...]}: each blow names its target. w 1: it is the knight's chain that bites (chained), 2: a blow of a sword with a spell on it (pa.w says that it landed: then the spell may burst).
  //  The damage is bounded as a blow on a monster is (the one-hit bound of the saved
  // weapon and level, the same budget a second), then the defender's dodge and damage reduction as the server holds them. HP is the server's count (hpE)
  pvpHit(p, m, now) { if (!Array.isArray(m.L)) return; const S = this.pvp;
    for (const h of m.L.slice(0, 4)) { if (!Array.isArray(h) || !p.hits.take(now)) continue; const q = p.realm.ps.get(h[0] | 0), no = this.pvpNo(p, q, now);
      if (no) { if (now - (p.pvNoT || 0) > 1) { p.pvNoT = now; this.send(p, { t: 'pn', c: no, id: h[0] | 0 }); } continue; }
      let v = Math.max(0, Math.min(p.cap || 0, Math.floor(+h[1] || 0)));
      { const R = (p.cap || 0) * DMG_RATE * fastOf(p.lvS); if (p.dmB == null) { p.dmB = R * DMG_BANK; p.dmT = now; } p.dmB = Math.min(R * DMG_BANK, p.dmB + (now - p.dmT) * R); p.dmT = now; if (v > p.dmB) { v = Math.max(0, Math.floor(p.dmB)); p.dmCut = (p.dmCut || 0) + 1; } p.dmB -= v; }
      v = Math.round(v * magicCut(p, h[2], q.ed));   /* magic of an element: what the one struck wears against it. Which element a spell has is written in element.js */
      /* who started it (PVP.Fights): a blow on one who is neither 카오틱 nor 보라 and did not begin this fight turns the striker's name purple - also when that one has struck back since */
      const D = this.duel.both(p, q); if (!D) { this.pvMark(p, now); this.pvMark(q, now); }   /* a duel leaves no mark on either: no purple name, no fight begun, no healing cut */
      const fair = D ? true : this.fights.strike(p.cid, q.cid, PVP.status(q.al || 0, this.pur.get(q.cid) || 0, now) !== 0, now); if (D) this.duel.struck(q, D, now); else this.duel.other(q);
      if (!fair) { this.pur.set(p.cid, now + S.purple); this.alSet(p, p.al || 0, now); }
      const stood = q.hpE > 0, arm = armOf(p, h[2]), full = v > 0 ? PVP.blow(v, q.def, S, this.R, arm) : 0; if (arm && full > 0 && p.mgS && h[2] !== p.mgS) p.mgP = Math.min(2 * mgN(p), (p.mgP == null ? mgN(p) : p.mgP) + 0.6 * mgN(p)); v = D && full > 0 ? this.duel.cap(p, q, full, now) : full; const over = full > 0 && !(v > 0); v = v > 0 ? this.sup.cut(q, v, now) : 0; if (v > 0) { if (q.g) this.vt.blow(q, v, '', null, now); q.hpE -= v; this.struck(q, v, now, p, fair, D); }   /* stood: one a monster has just felled (its client will say so in a moment) is not felled again by this blow */
      const kill = stood && q.hpE <= 0 && !q.hold; if (kill && this.holdMay(q, now)) this.fall(p, q, now, fair, D);
      if (h[3] === 1 && this.ticket(p, 's2', now) && full > 0 && stood && q.hpE > 0) this.chained(p, q, now, D);   /* before the blow is told: who hears of the blow first reads a scroll home, and the chain would take him back out of the town */
      if (!over) this.send(q, { t: 'ph', id: p.id, v }); this.send(p, Object.assign({ t: 'pa', id: q.id, v, h: Math.max(q.hold ? 1 : 0, Math.ceil(q.hpE)), m: Math.round(q.hm || 1) }, over ? { o: 1 } : null, full > 0 && h[3] === 2 ? { w: 1 } : null));   /* o: it landed, but a duel lets no more through just now: no number, and no miss either */
      if (kill && !q.hold) this.pvpKill(p, q, now, fair, D); } }
  // the knight's chain has bitten a person: dragged along open ground to just before the knight and bound there for CHAIN_S seconds, as a monster is - with the same bound on how long several may hold one between them (wild.js heldFor).
  // Never into a town or out of a duelling ground. bd: who, whom, from where to where (cm), how long the drag and the bond last (ms)
  chained(p, q, now, D) { const T = this.terrain, px = p.x / 100, pz = p.z / 100, x0 = q.x / 100, z0 = q.z / 100, d = Math.hypot(px - x0, pz - z0) || 1, ux = (px - x0) / d, uz = (pz - z0) / d; if (d > CHAIN_R + 1.5 || !D && p.safe) return; let n = 0;   /* a duelling ground lies inside its town: there the knight stands in safety and may still throw the chain */
    for (let s = 0.2; s <= d - CHAIN_TO + 1e-6; s += 0.2) { const x = x0 + ux * s, z = z0 + uz * s; if (T && T.blocked(x, z, 0.3) || (D ? this.duel.at(x, z) !== D : this.inTown(x, z))) break; n = s; }
    const f = 0.28 + n * 0.032, L = heldFor(q, now, f + CHAIN_S, WHOLD), r = Math.max(0, L - f); q.x = Math.round((x0 + ux * n) * 100); q.z = Math.round((z0 + uz * n) * 100); this.castBreak(q, now); q.pullT = Math.max(q.pullT || 0, now + f + r); q.dragT = now + f; q.drG = Math.round(now * 1000);   /* dragT: to where the drag ends; bound after that, one may still cast. drG: when it was dragged last. The page says with each casting it begins which drag it has seen last (g) */
    stir(q); q.realm.place(q); q.mvB = 4; q.mvBT = now; q.grant = q.go = null; this.around(p.realm.id, x0, z0, 45, { t: 'bd', k: p.id, q: q.id, x0: Math.round(x0 * 100), z0: Math.round(z0 * 100), x: q.x, z: q.z, a: Math.round(Math.atan2(ux, uz) * 1000) / 1000, f: Math.round(f * 1000), r: Math.round(r * 1000), g: q.drG }); }
  // fighting a player: from here on for healT seconds the druid's heals are worth less on this one (told to its client, which counts its own heals; at 1 nothing is cut and nothing is sent)
  pvMark(p, now) { const S = this.pvp; p.pvT = now + S.healT; if (this.war.size > 4000) for (const [c, t] of this.war) if (now - t > 600) this.war.delete(c); this.war.set(p.cid, now); if (S.heal >= 1 || now - (p.pvS || -1e9) < 1) return; p.pvS = now; this.send(p, { t: 'pv', k: S.heal, s: S.healT + 1 }); }
  // for the altar (atone.js): is the name purple, and how many seconds ago did this one last fight a person. A new line to the server changes neither
  warOf(cid, now) { now = now || Date.now() / 1000; for (const p of this.all) if (p.id && p.cid === cid && (p.dead || p.down)) return { pu: 1, t: 0 }; return { pu: (this.pur && this.pur.get(cid) || 0) > now ? 1 : 0, t: now - (this.war.has(cid) ? this.war.get(cid) : -1e9) }; }
  alNow(cid, al) { for (const p of this.all) if (p.id && p.cid === cid) this.alSet(p, al); }
  // a player fell to a player: the killer's 성향 drops unless the fallen was 카오틱, 보라, or had begun the fight between the two
  pvpKill(k, q, now, fair, D) { if (D) { this.around(k.realm.id, q.x / 100, q.z / 100, 45, { t: 'pk', k: k.nm, v: q.nm, f: 2 }); return this.down(q, now, D); } const S = this.pvp, al = PVP.afterKill(k.al || 0, fair ? 1 : 0, S);
    if (al < 0) this.alSave(k, d => { if (al !== (k.al || 0)) { d._sv.al = al; d._sv.pk = (d._sv.pk | 0) + 1; } d._sv.pkT = Date.now(); }); else if (al !== (k.al || 0)) this.alSave(k, d => { d._sv.al = al; d._sv.pk = (d._sv.pk | 0) + 1; d._sv.pkT = Date.now(); }); if (al !== (k.al || 0)) this.alSet(k, al, now);   /* pkT: when this one last felled a person */
    this.around(k.realm.id, q.x / 100, q.z / 100, 45, { t: 'pk', k: k.nm, v: q.nm, f: fair ? 1 : 0 }); this.fights.end(k.cid, q.cid); this.down(q, now, null); }
  // a fall, by anyone's hand or a monster's: one thing may drop where they fell (카오틱 always, full 라우풀 never: pvp.js), and part of the level's EXP is lost (more for a 카오틱). Once per fall
  fell(p, now) { if (!this.pvp.on || !p.realm || !p.realm.wild || (p.lvS || 1) < this.pvp.minLv || now - (p.fellT || -1e9) < 5) return; p.fellT = now;
    if (!p.up && this.lay.has(p.cid)) return;   /* back on the line still lying as it left, however long ago: that fall is paid for */
    const out = this.alSave(p, d => PVP.fall(d, this.pvp, this.R)); if (!out || (!out.exp && !out.drop)) return;
    this.send(p, { t: 'pl', exp: out.exp, id: out.drop ? out.drop.id : '', n: out.drop ? out.drop.n : 0 });
    if (out.drop && this.onFall) this.onFall(p.realm.id, p.x / 100, p.z / 100, out.drop); }

  // the detection choice belongs to those who bought the look change ticket; everyone else stays on the monsters' own nature
  bookOf(row) { try { const d = JSON.parse(row.data); return d.cb && d.cb.look > 0 ? 1 : 0; } catch (e) { return 0; } }
  detOf(row, v) { return (v === 1 || v === 2) && this.bookOf(row) ? v : 0; }
  hello(p, m) {
    if (m.v !== VERSION) return this.err(p, 'version');
    const acc = this.db.auth(m.tok); if (!acc) return this.err(p, 'auth');
    const row = typeof m.cid === 'string' ? this.db.char(m.cid) : null; if (!row || row.acc !== acc) return this.err(p, 'no_char'); if (row.del_at > 0) return this.err(p, 'del_wait');   /* it waits to be deleted (chardel.js) */
    if (this.vt.on && m.hv !== 1) return this.err(p, 'version');   /* a page from before the HP was counted here: it is to be loaded anew */
    if (this.full(acc)) return this.err(p, 'full');
    // one character per account in the world: the older connection makes way
    // a page that only comes back (a phone that wakes) does not push out the one that is being played, nor does one with a copy older than what was played since
    const dir = (m.d | 0) & 7, look = cleanAp(m.ap, row.ch), tmI = tmIn(m.s), det = this.detOf(row, m.det);   /* read first: what cannot be read stops it before anything has changed */
    const old = this.byAcc.get(acc), no = () => { this.send(p, { t: 'bye', c: 'else' }); p.ws.close(4009, 'else'); this.leave(p); };
    if (m.sid) { if (old && m.re && old.sid !== m.sid) return no(); const d = JSON.parse(row.data), was = (d._sv || {}).sid; if (!E.holds(d, m)) return no(); if (d._sv.sid !== was) { this.db.saveChar(acc, row.cid, d); row.data = JSON.stringify(d); } p.sid = m.sid; }
    if (old) { this.send(old, { t: 'bye', c: 'dup' }); old.ws.close(4009, 'dup'); this.leave(old); }
    clearTimeout(p.helloT);
    p.id = this.nextId++; p.sl = this.slots.length ? this.slots.pop() : this.nSl++; p.acc = acc; p.tok = m.tok; p.cid = row.cid; p.nm = row.nm; p.realm = this.realm(row.srv);
    p.x = num(m.x, 1e8) || 0; p.z = num(m.z, 1e8) || 0; p.d = dir; p.ap = look; p.tm = tmI; p.tA = Date.now(); p.fillT = Date.now() / 1000 + 3; p.ch = row.ch; p.det = det;
    // back in the world: where the server last saw this character, unless the client starts at a place anyone may be sent to
    // A character the server has never seen starts where new characters and arrivals do (the client's word only if it is such a place), else at the first town.
    let lp = this.lastPos.get(row.cid), moved = false; if (!lp && this.posQ) { const r = this.posQ.get.get(row.cid); if (r && (this.terrain ? this.terrain.keeps(r.map, r.x / 100, r.z / 100) : !(r.map | 0))) lp = [Number(r.x), Number(r.z)]; }
    if (lp && this.terrain && !this.terrain.ground(lp[0] / 100, lp[1] / 100)) lp = null;
    // who left lying dead gets up in the town, as the button does: never again where they fell (there the same monster felled them anew, and each fall cost EXP)
    const H = this.terrain ? this.startCm() : null, off = H ? Math.hypot(H[0] - p.x, H[1] - p.z) : 0, was = this.lay.get(row.cid), lay = !H ? 0 : was > 0 ? was : lp && lp[0] === H[0] && lp[1] === H[1] && off > 3000 ? 1 : 0;
    if (lay) { this.lay.set(row.cid, lay); if (off > 100) { p.x = H[0]; p.z = H[1]; moved = true; } }
    else if (this.terrain && !this.jumpOk(1e9, 1e9, p.x / 100, p.z / 100)) {
      if (lp) { if (Math.hypot(lp[0] - p.x, lp[1] - p.z) > 3000) { p.x = lp[0]; p.z = lp[1]; moved = true; } }
      else { const h = this.terrain.start(); p.x = Math.round(h[0] * 100); p.z = Math.round(h[1] * 100); moved = true; } }
    if (this.terrain && this.terrain.lockLv && this.terrain.locked(p.x / 100, p.z / 100)) { const h = this.terrain.home(); p.x = Math.round(h[0] * 100); p.z = Math.round(h[1] * 100); moved = true; }   /* enters at a closed ground: the first town */
    if (m.hv === 1) this.vt.begin(p);
    { p.morS = null; p.frS = ''; const c = this.capSet(p, row); p.def.lv = c.lv; p.capT = Date.now(); if (p.px) this.send(p, { t: 'px', on: 1, l: p.px.l }); }
    p.realm.ps.set(p.id, p); p.realm.place(p); this.byAcc.set(acc, p); this.byName.set(row.srv + ':' + row.nm.toLowerCase(), p); this.stats.joins++; if (this.rec) this.rec.sessStart(p.cid, row.srv, p.ip);
    this.send(p, { t: 'ok', id: p.id, nm: p.nm, n: p.realm.ps.size, wild: p.realm.wild ? 1 : 0, rq: 1 }); if (this.ownPub) this.send(p, Object.assign({ t: 'own' }, this.ownPub())); if (this.flagsOf) for (const f of this.flagsOf(row.srv)) this.send(p, f); if (this.fireOf) { const f = this.fireOf(row.srv); if (f) this.send(p, f); } if (this.downAt) this.downSay(p); if (moved) this.send(p, Object.assign({ t: 'pos', x: p.x, z: p.z, j: 1 }, lay ? { up: lay } : null));   /* up: one who still lies there on their own screen gets up; 2: they fell while the line was down and are told so */
    this.party.back(p);
  }

  leave(p) {
    if (p.id && p.px && this.all.has(p)) { try { this.pxCount(p); } catch (e) { console.error('[live] pixie:', e.message); } }
    if (!this.all.delete(p)) return; p.out = 1; clearTimeout(p.helloT); if (!p.id) return; this.dev.left(p, Date.now() / 1000); if (p.g) this.vt.out(p); if (p.hold) this.holdEnd(p, Date.now() / 1000);
    const lies = (p.dead || p.down) && !p.du; if (p.dead || p.down) { this.lay.set(p.cid, p.du ? 0 : p.down && !p.sawDead ? 2 : 1); if (this.lay.size > 5000) this.lay.delete(this.lay.keys().next().value); } else if (p.up) this.lay.delete(p.cid);
    if (this.rec) try { this.rec.sessEnd(p.cid); } catch (e) { this.oops(e); }
    this.party.gone(p, Date.now() / 1000); this.duel.gone(p); const r = p.realm, at = lies && this.terrain ? this.startCm() : [p.x, p.z]; r.ps.delete(p.id); r.unplace(p); this.lastPos.set(p.cid, at); try { this.posKeep(p, at); } catch (e) { this.oops(e); } if (this.lastPos.size > 50000) this.lastPos.delete(this.lastPos.keys().next().value);
    if (this.byAcc.get(p.acc) === p) { this.byAcc.delete(p.acc); this.went(p.acc); }
    const k = r.id + ':' + p.nm.toLowerCase(); if (this.byName.get(k) === p) this.byName.delete(k);
    this.slots.push(p.sl); for (const q of r.ps.values()) if (p.sl << 2 < q.sn.length && q.sn[p.sl << 2] === p.id) q.sn[p.sl << 2] = 0; for (const q of r.ps.values()) if (q.seen.delete(p.id)) (q.gone || (q.gone = [])).push(p.id);
  }

  chat(p, m, now) {
    const text = typeof m.m === 'string' ? m.m.replace(CHAT_CTRL, '').trim().slice(0, CHAT_MAX) : '';
    if (!text) return this.err(p, 'bad_args');
    const c = m.c === 1 || m.c === 2 || m.c === 3 ? m.c : 0, mates = c === 3 ? this.party.mates(p) : null; if (c === 3 && !mates) return this.err(p, 'no_party');
    if (text === p.lastChat && c !== 2) return this.err(p, 'flood');
    if (!p.chat.take(now) || (c === 1 && !p.shout.take(now))) return this.err(p, c === 1 ? 'shout' : 'flood');
    p.lastChat = text; this.stats.chat++;
    if (c === 2) {
      const to = typeof m.to === 'string' ? m.to.trim().toLowerCase() : '', q = this.byName.get(p.realm.id + ':' + to);
      if (!q) return this.err(p, 'no_target');
      const o = { t: 'chat', c: 2, n: p.nm, to: q.nm, m: text }; this.send(q, o); if (q !== p) this.send(p, o); return;
    }
    const o = { t: 'chat', c, n: p.nm, m: text }; if (mates) { for (const q of mates) this.send(q, o); return; }
    if (c === 1) { for (const q of p.realm.ps.values()) this.send(q, o); return; }
    this.send(p, o); for (const q of p.realm.near(p, SAY_R, SAY_R)) this.send(q, o);
  }

  // 10 Hz: each client gets who came into its view, who moved, who left
  // one beat, and how it went: how long it took, and whether it came far too late (over a quarter of a second: the machine cannot keep up)
  stir(q) { stir(q); }
  beat() { const c = this.pc, t0 = performance.now(); if (c.at && t0 - c.at > 350) { c.over++; this.slowSay(t0); } c.at = t0; try { this.tick(); this.badT = 0; } catch (e) { this.oops(e); if ((this.badT = (this.badT || 0) + 1) >= 50) throw e; }   /* one beat gone wrong is passed over; five seconds of nothing else is a world that stands still, and a server started anew is better than that */ const ms = performance.now() - t0; c.n++; c.total += ms; c.ms = c.ms * 0.95 + ms * 0.05; if (ms > c.max) c.max = ms; if (ms > c.maxAll) c.maxAll = ms; }
  // the machine cannot keep up (a new version being read, a copy of the saves): three beats that came late within 15 s, and the players are told that it is the server and not their line. Once in ten minutes at most
  slowSay(t) { const L = this.late || (this.late = []); L.push(t); while (L.length && t - L[0] > 15e3) L.shift(); if (L.length < 3 || this.slowT && t - this.slowT < 600e3) return; this.slowT = t; L.length = 0; for (const p of this.all) if (p.id) this.send(p, { t: 'sl' }); }
  // tickMs: moving average; tickMax: the worst since somebody asked last; tickTotalMs / ticks: the exact average between two calls
  pace() { const c = this.pc, o = { tickMs: +c.ms.toFixed(3), tickMax: +c.max.toFixed(3), tickMaxAll: +c.maxAll.toFixed(3), ticks: c.n, tickTotalMs: Math.round(c.total), overruns: c.over }; c.max = 0; return o; }
  tick() {
    this.tk++; if (this.tk % 5 === 0) this.party.tick(Date.now() / 1000);
    if (this.tk % 10 === 4 && this.spoils) this.spoils.tell(this.all, (p, o) => this.send(p, o), this.gidOf);   /* what lies on the ground near each (ops.js) */
    for (const r of this.realms.values()) { if (!r.wild || !r.ps.size) continue; const ps = [...r.ps.values()];
      for (const p of ps) if ((p.id + this.tk) % 50 === 0) { const row = this.db.char(p.cid); if (row) this.capTry(p, row); }   /* each player once every 5 s, spread over the ticks instead of everyone in one */
      const now = Date.now() / 1000;
      for (let [q, mob, v, k] of r.wild.tick(0.1, ps)) { if (q.pet) { this.send(q.own, { t: 'mh', id: mob.id, v, k, pt: q.i }); this.petHurt(q, v, now); continue; }
        if (k[0] === 'd' && k[1] === 'b' && k[2] === ':') { const b = LK[k.slice(3)] | 0; (q.afG || (q.afG = {}))[b] = now + DBT; this.send(q, { t: 'db', id: mob.id, k: k.slice(3), lv: mob.lv }); continue; }   /* a debuff that took: the client shows and runs it */
        v = this.sup.cut(q, v, now); this.send(q, { t: 'mh', id: mob.id, v, k }); this.bitten(q, v, k, now, mob); }
      if (r.wild.ev.length) for (const [mob, o] of r.wild.ev.splice(0)) { if (o.s === 'pull') { const q = r.ps.get(o.q); if (q) { stir(q); r.place(q); q.mvB = 4; q.mvBT = now; q.grant = q.go = null; } } for (const p of ps) if (p.mseen.has(mob.id) || p.id === o.q) this.send(p, o); }   /* what a boss is about to do, and whom it dragged where */
      for (const p of ps) if (p.af && (p.dead || now > p.afT)) this.afSet(p, 0, now);
      this.sup.tick(r, now); if (this.duel.L.length) this.duel.tick(ps, now);
      for (const p of ps) if (p.hold) { if (now - p.hold.t > HOLD_S) this.holdEnd(p, now); } else if (!p.down && !p.dead && p.hpE != null && p.hpE <= 0 && now - (p.hpT || 0) > 1.5 && !(p.g && this.vt.on && this.vt.wait(p, now))) this.down(p); }
    for (const r of this.realms.values()) { const now = this.tk; for (const p of r.ps.values()) {
      let vis = r.near(p, VIEW_X, VIEW_Z);
      if (vis.length > MAX_SEEN) vis = nearest(vis, p, MAX_SEEN, r.ps);
      /* the rows go out as text: one player's or monster's row reads the same to everyone who sees them, so it is written once a tick (or once a change) and joined into each message */
      let A = '', U = '', C = '', n = 0; const R = p.gone || []; p.gone = null;
      let SN = p.sn; for (let vi = 0; vi < vis.length; vi++) { const q = vis[vi]; n++; const k = q.sl << 2;
        if (k >= SN.length || SN[k] !== q.id) { if (k >= SN.length) { const o = SN; SN = p.sn = new Int32Array((k + 4) * 2); SN.set(o); } A += (A ? ',' : '') + rowA(q); SN[k] = q.id; SN[k + 1] = q.mv; SN[k + 2] = q.av; SN[k + 3] = now; p.seen.set(q.id, k); }
        else { SN[k + 3] = now; if (SN[k + 2] !== q.av) { A += (A ? ',' : '') + rowA(q); SN[k + 2] = q.av; SN[k + 1] = q.mv; } else if (SN[k + 1] !== q.mv && (((now + q.id) & FAR_MASK) === 0 || Math.abs(q.x - p.x) <= p.vwx && Math.abs(q.z - p.z) <= p.vwz)) { U += (U ? ',' : '') + rowU(q); SN[k + 1] = q.mv; } }
        if (q.csT === now) for (const c of q.cs) C += (C ? ',' : '') + '[' + q.id + ',' + c[0] + ',' + c[1] + ',' + c[2] + ',' + c[3] + ']'; }
      if (p.seen.size > n) for (const [id, k] of p.seen) if (SN[k + 3] !== now) { p.seen.delete(id); SN[k] = 0; R.push(id); }
      let o = ''; if (A) o += ',"a":[' + A + ']'; if (U) o += ',"u":[' + U + ']'; if (R.length) o += ',"r":[' + R.join() + ']'; if (C) o += ',"c":[' + C + ']';
      if (r.wild) { let MA = '', MU = '', k = 0, MN = p.mn; const late = [], MR = [], W = r.wild;
        for (const mob of W.near(p)) { const j = mob.sl * 3, had = j < MN.length && MN[j] === mob.id; if (!W.shown(p, mob, had)) continue; k++; if (!had) { if (j >= MN.length) { const b = MN; MN = p.mn = new Int32Array((j + 3) * 2); MN.set(b); } MA += (MA ? ',' : '') + JSON.stringify(W.row(mob)); MN[j] = mob.id; MN[j + 1] = mob.mv; MN[j + 2] = now; p.mseen.set(mob.id, j); if (mob.tc) late.push(TC.word(mob, Date.now() / 1000)); } else { MN[j + 2] = now; if (MN[j + 1] !== mob.mv && (((now + mob.id) & FAR_MASK) === 0 || mob.T.boss || Math.abs(mob.x * 100 - p.x) <= p.vwx && Math.abs(mob.z * 100 - p.z) <= p.vwz)) { MU += (MU ? ',' : '') + rowM(mob, W, now); MN[j + 1] = mob.mv; } } }
        if (p.mseen.size > k) for (const [id, j] of p.mseen) if (MN[j] !== id || MN[j + 2] !== now) { p.mseen.delete(id); if (MN[j] === id) MN[j] = 0; MR.push(id); }
        if (MA) o += ',"ma":[' + MA + ']'; if (MU) o += ',"mu":[' + MU + ']'; if (MR.length) o += ',"mr":[' + MR.join() + ']'; if (late.length) p.late = late; }
      if (o) this.sendText(p, '{"t":"s","tk":' + now + o + '}'); for (const q of p.late || []) this.send(p, q); p.late = null;
    } }
    { const t = Date.now(); for (const p of this.all) if (p.px && (t - p.px.t >= p.px.l || t - p.px.t > 60000)) this.pxCount(p); }   /* 빛나는 픽시요정: the end of a life, and a count once a minute */
  }
  // where everyone stands, written down now and then (every 30 s, those who moved) and all at once before the server goes down: a crash or a hurried stop then loses half a minute of walking at most
  // where new characters start (and the dead get up), in cm; and where a character is to be found again: one who lies dead, there
  startCm() { const h = this.terrain.start(); return [Math.round(h[0] * 100), Math.round(h[1] * 100)]; }
  restCm(p) { return (p.dead || p.down) && !p.du && this.terrain ? this.startCm() : [p.x, p.z]; }
  posKeep(p, at) { if (!this.posQ || !p.cid) return; const A = at || this.restCm(p), x = Math.round(A[0]), z = Math.round(A[1]); if (p.pkx === x && p.pkz === z) return; try { this.posQ.set.run(p.cid, x, z, this.mapNo()); p.pkx = x; p.pkz = z; } catch (e) {} }
  saveAll() { const L = [...this.all].filter(p => p.id); if (!this.posQ || !L.length) return 0; try { this.db.d.exec('BEGIN'); } catch (e) { for (const p of L) this.posKeep(p); return L.length; } try { for (const p of L) this.posKeep(p); } finally { try { this.db.d.exec('COMMIT'); } catch (e) {} } return L.length; }
  // the server is about to go down for a new version (farewell.js): the seconds left, to everyone or to one who has just come in
  devices() { const L = []; for (const r of this.realms.values()) for (const p of r.ps.values()) L.push(p); return this.dev.view(L, Date.now() / 1000); }
  inWorld() { let n = 0; for (const r of this.realms.values()) n += r.ps.size; return n; }
  downSay(one) { if (!this.downAt) return; const o = encode({ t: 'dn', s: Math.max(0, Math.ceil((this.downAt - Date.now()) / 1000)) }); if (one) return this.sendText(one, o); for (const p of this.all) if (p.id) this.sendText(p, o); }
  counts() { if ((this.cntN = (this.cntN | 0) + 1) % 3 === 0) this.saveAll(); for (const r of this.realms.values()) { const o = encode({ t: 'cnt', n: r.ps.size }); for (const p of r.ps.values()) this.sendText(p, o); } }
  // the owner set something: every page in the world hears of it at once
  gearSet() { const L = this.db ? [...this.all].filter(p => p.id && p.cid) : [], go = () => { for (const p of L.splice(0, 50)) { if (!this.all.has(p)) continue; const row = this.db.char(p.cid); if (row) this.capTry(p, row); } if (L.length) setImmediate(go); }; go(); }   /* fifty at a time: the world goes on in between */
  ownSay(o) { const s = encode(Object.assign({ t: 'own' }, o)); for (const p of this.all) if (p.id) this.sendText(p, s); }
  // the world is left at once by everyone of this account (its password was changed)
  kick(acc, why) { const p = this.byAcc.get(acc); if (!p) return 0; this.send(p, { t: 'bye', c: why }); try { p.ws.close(4010, why); } catch (e) {} this.leave(p); return 1; }
  heartbeat(idleS) {
    const now = Date.now() / 1000;
    for (const p of this.all) { if (!p.alive || now - p.last > idleS) { p.ws.terminate(); continue; } if (p.id && p.tok && this.db.auth(p.tok) !== p.acc) { this.kick(p.acc, 'auth'); continue; }   /* its login has ended (a password changed by tools/setpw.js, an account shut out) */ p.alive = false; try { p.ws.ping(); } catch (e) {} }
  }
  // everyone in the world now, for the control room's five-minute count
  census() { const L = []; for (const [id, r] of this.realms) for (const p of r.ps.values()) L.push({ srv: id, lv: p.lvS || 1, ch: p.ch || '' }); return L; }
  health() { let n = 0; for (const r of this.realms.values()) n += r.ps.size; return { live: n, liveRealms: Object.fromEntries([...this.realms].map(([k, r]) => [k, r.ps.size])) }; }
  close() { clearInterval(this.tickT); clearInterval(this.cntT); this.saveAll(); for (const p of this.all) { try { this.pxCount(p); } catch (e) {} } for (const p of this.all) p.ws.close(1001, this.downAt ? 'restart' : 'server shutdown'); }
  cut() { for (const p of [...this.all]) { try { p.ws.terminate(); } catch (e) {} } }
}

module.exports = { Live, VERSION, SKNET };
