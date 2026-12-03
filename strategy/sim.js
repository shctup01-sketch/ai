/* Frontier Command — rules. Pure JS, runs in the browser and in Node (tests, balance runs).
   Team 0 is the player (south end of the map), team 1 the computer (north end). Units are 1 m tall-ish; one world unit = 1 m. */
(function (root, factory) { if (typeof module === 'object' && module.exports) module.exports = factory(); else root.SIM = factory(); })(this, function () {
'use strict';
const MW = 120, MH = 260, CELL = 2, GW = MW / CELL, GH = MH / CELL, VC = 4, VW = MW / VC, VH = MH / VC;
const TOWER_R = 7, TOWER_RATE = 1 / 14, SUPPLY_MAX = 100;

/* ---- what things are ---- */
const UNITS = {
  worker:   { n: '일꾼',   hp: 40, sp: 3.4, r: 0.55, sight: 8, cost: [50, 0], time: 12, sup: 1, turn: 7, acc: 14, from: 'hq', ground: 1 },
  rifleman: { n: '소총병', hp: 60, sp: 3.1, r: 0.62, sight: 10, cost: [50, 0], time: 16, sup: 1, turn: 6, acc: 10, range: 7, dmg: 7, cd: 0.85, arm: 0, from: 'barracks', fam: 'ground', ground: 1 },
  scout:    { n: '정찰병', hp: 45, sp: 5.2, r: 0.6, sight: 15, cost: [40, 0], time: 12, sup: 1, turn: 8, acc: 16, from: 'barracks', fam: 'ground', ground: 1, intel: 1 },
};
const BLDS = {
  hq:       { n: '본진', w: 12, d: 12, hp: 1500, cost: [400, 0], time: 80, sight: 22, sup: 10, makes: ['worker'] },
  depot:    { n: '보급고', w: 4, d: 4, hp: 400, cost: [100, 0], time: 22, sight: 7, sup: 8 },
  refinery: { n: '가스 채집소', w: 6, d: 6, hp: 450, cost: [75, 0], time: 26, sight: 7, geyser: 1 },
  barracks: { n: '지상병 생산소', w: 12, d: 8, hp: 900, cost: [150, 0], time: 36, sight: 8, makes: ['rifleman', 'scout'], fam: 'ground' },
  lab_g:    { n: '지상병 연구소', w: 8, d: 8, hp: 700, cost: [125, 50], time: 40, sight: 7, need: 'barracks', research: ['atk', 'arm'], fam: 'ground' },
  turret:   { n: '방어 포탑', w: 4, d: 4, hp: 380, cost: [100, 0], time: 26, sight: 10, need: 'barracks', range: 9, dmg: 10, cd: 1.0 },
};
const BUILD_ORDER = ['depot', 'refinery', 'barracks', 'lab_g', 'turret', 'hq'];
const RESEARCH = { atk: { n: '지상병 공격력', cost: [[100, 50], [175, 125], [250, 200]], time: [45, 55, 65] }, arm: { n: '지상병 방어력', cost: [[100, 50], [175, 125], [250, 200]], time: [45, 55, 65] } };
const TOWER_FX = ['', '탑 주변 시야', '채집 +10%', '생산 +10%', '방어 +1', '상대에게 경고', '승리'];

/* ---- small helpers ---- */
function rng(S) { S.rs = (S.rs * 1664525 + 1013904223) >>> 0; return S.rs / 4294967296; }
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const angDiff = (a, b) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; };
const toG = v => Math.floor(v / CELL), gx = x => clamp(toG(x + MW / 2), 0, GW - 1), gz = z => clamp(toG(z + MH / 2), 0, GH - 1);
function note(S, team, text, kind, at) { S.log.push({ t: S.t, team, text, kind: kind || '', x: at && at.x, z: at && at.z }); if (S.log.length > 120) S.log.shift(); }

/* ---- the map ---- */
function create(seed) {
  const S = { v: 1, seed: seed >>> 0 || 7, rs: (seed >>> 0) || 7, t: 0, nextId: 1, units: [], blds: [], minerals: [], geysers: [], rocks: [], towers: [], shots: [], fx: [], log: [], over: null,
    teams: [0, 1].map(i => ({ min: 50, gas: 0, up: { atk: 0, arm: 0 }, towers: 0, warned: false, built: 0 })), intel: [{}, {}], ai: [null, { t: 0, plan: 0, wave: 0 }] };
  S.block = new Uint8Array(GW * GH); S.vis = [new Uint8Array(VW * VH), new Uint8Array(VW * VH)]; S.seen = [new Uint8Array(VW * VH), new Uint8Array(VW * VH)];
  // rock ridges make the long map more than a straight corridor: two side ridges each half and a broken spine in the middle
  const ridge = (x0, z0, x1, z1, r, n) => { for (let i = 0; i <= n; i++) { const k = i / n, x = x0 + (x1 - x0) * k + (rng(S) - 0.5) * 2, z = z0 + (z1 - z0) * k + (rng(S) - 0.5) * 2; S.rocks.push({ x, z, r: r * (0.75 + rng(S) * 0.5) }); } };
  for (const s of [1, -1]) { ridge(-58 * 1, 62 * s, -26, 62 * s, 3.6, 7); ridge(58, 62 * s, 30, 62 * s, 3.6, 6); ridge(-6, 30 * s, 10, 34 * s, 3.2, 3); }
  ridge(-40, -6, -20, 4, 3.4, 4); ridge(20, -4, 40, 6, 3.4, 4);
  for (const r of S.rocks) blockCircle(S, r.x, r.z, r.r);
  // bases at the two ends, mineral arcs behind them, a geyser at the side; four outer expansions
  for (const t of [0, 1]) { const s = t ? -1 : 1, hz = 106 * s; mineralArc(S, 0, hz + 15 * s, 8, 1500, s); S.geysers.push(geyser(S, 15, hz + 6 * s)); }
  for (const [x, z] of [[-42, 88], [42, -88], [-44, 20], [44, -20]]) { const s = z > 0 ? 1 : -1, side = x > 0 ? 1 : -1; mineralArc(S, x + 8 * side, z, 6, 1200, s, side); S.geysers.push(geyser(S, x - 2 * side, z + 11 * s)); }
  // six towers: two near each side, two fought over in the middle
  for (const [x, z] of [[-30, 70], [34, 74], [-34, -74], [30, -70], [-18, 6], [18, -6]]) { S.towers.push({ id: S.nextId++, x, z, owner: -1, cap: 0 }); blockCircle(S, x, z, 1.6); }
  for (const t of [0, 1]) { const s = t ? -1 : 1, hq = addBld(S, t, 'hq', 0, 106 * s, true); for (let i = 0; i < 6; i++) { const u = addUnit(S, t, 'worker', hq.x + (i - 2.5) * 1.4, hq.z - 7 * s); gatherNear(S, u); } }
  computeVis(S);
  return S; }
function mineralArc(S, cx, cz, n, amt, s, side) { for (let i = 0; i < n; i++) { const a = (i - (n - 1) / 2) * 0.32, r = 3.2 + (i % 2) * 1.4; const x = side ? cx + side * (r - 2) : cx + Math.sin(a) * 12, z = side ? cz + (i - (n - 1) / 2) * 3 : cz + s * (Math.cos(a) - 1) * 6 + s * (i % 2) * 1.6; const m = { id: S.nextId++, x: Math.round(x / 2) * 2 + 1, z: Math.round(z / 2) * 2 + 1, amt, max: amt, users: 0 }; S.minerals.push(m); blockRect(S, m.x, m.z, 2, 2, 1); } }
function geyser(S, x, z) { const g = { id: S.nextId++, x: Math.round(x / 2) * 2, z: Math.round(z / 2) * 2, amt: 2500, bld: 0 }; blockRect(S, g.x, g.z, 6, 6, 1); return g; }
function blockCircle(S, x, z, r) { for (let i = gx(x - r); i <= gx(x + r); i++) for (let j = gz(z - r); j <= gz(z + r); j++) { const cx = (i + 0.5) * CELL - MW / 2, cz = (j + 0.5) * CELL - MH / 2; if (Math.hypot(cx - x, cz - z) < r + 0.6) S.block[j * GW + i] = 1; } }
function blockRect(S, x, z, w, d, v) { const i0 = gx(x - w / 2 + 0.01), i1 = gx(x + w / 2 - 0.01), j0 = gz(z - d / 2 + 0.01), j1 = gz(z + d / 2 - 0.01); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) S.block[j * GW + i] = v; }
const freeCell = (S, i, j) => i >= 0 && j >= 0 && i < GW && j < GH && !S.block[j * GW + i];

/* ---- entities ---- */
function addUnit(S, team, type, x, z) { const U = UNITS[type], u = { id: S.nextId++, team, type, x, z, a: team ? Math.PI : 0, vx: 0, vz: 0, hp: U.hp, cmd: 'idle', path: null, pi: 0, tx: x, tz: z, cd: rng(S) * 0.5, anim: 'idle', home: null, stuckT: 0, sx: x, sz: z }; S.units.push(u); return u; }
function addBld(S, team, type, x, z, done) { const B = BLDS[type], b = { id: S.nextId++, team, type, x, z, w: B.w, d: B.d, hp: done ? B.hp : B.hp * 0.1, done: !!done, prog: done ? 1 : 0, queue: [], rally: null, res: null, aim: 0, cd: 0, builder: 0 }; S.blds.push(b); if (!B.geyser) blockRect(S, x, z, b.w, b.d, 1); return b; }
const unitById = (S, id) => S.units.find(u => u.id === id), bldById = (S, id) => S.blds.find(b => b.id === id);
const mine = (S, team) => S.blds.filter(b => b.team === team), done = (S, team, type) => S.blds.filter(b => b.team === team && b.type === type && b.done);
function supply(S, team) { let used = 0, cap = 0; for (const u of S.units) if (u.team === team && u.hp > 0) used += UNITS[u.type].sup; for (const b of S.blds) if (b.team === team && b.done && BLDS[b.type].sup) cap += BLDS[b.type].sup; for (const b of S.blds) if (b.team === team) for (const q of b.queue) used += UNITS[q.type].sup; return { used, cap: Math.min(SUPPLY_MAX, cap) }; }
const towersOf = (S, team) => S.towers.filter(t => t.owner === team).length;
const bonus = (S, team) => { const n = towersOf(S, team); return { n, gather: n >= 2 ? 1.1 : 1, prod: n >= 3 ? 1.1 : 1, arm: n >= 4 ? 1 : 0 }; };

/* ---- pathfinding on the 2 m grid: A* with 8 neighbours, then pulled tight by line of sight ---- */
function lineFree(S, ax, az, bx, bz, pad) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / 0.6); for (let k = 1; k < n; k++) { const x = ax + (bx - ax) * k / n, z = az + (bz - az) * k / n; for (const [ox, oz] of pad ? [[0, 0], [pad, 0], [-pad, 0], [0, pad], [0, -pad]] : [[0, 0]]) if (!freeCell(S, toG(x + ox + MW / 2), toG(z + oz + MH / 2))) return false; } return true; }
function nearestFree(S, i, j) { if (freeCell(S, i, j)) return [i, j]; for (let r = 1; r < 12; r++) for (let di = -r; di <= r; di++) for (const dj of [-r, r]) { if (freeCell(S, i + di, j + dj)) return [i + di, j + dj]; if (freeCell(S, i + dj, j + di)) return [i + dj, j + di]; } return [i, j]; }
function findPath(S, ax, az, bx, bz) {
  const [si, sj] = nearestFree(S, gx(ax), gz(az)), [ei, ej] = nearestFree(S, gx(bx), gz(bz)), N = GW * GH, start = sj * GW + si, goal = ej * GW + ei;
  if (lineFree(S, ax, az, bx, bz, 0.45)) return [{ x: bx, z: bz }];
  const g = S._g || (S._g = new Float32Array(N)), from = S._f || (S._f = new Int32Array(N)), stamp = S._s || (S._s = new Uint32Array(N)), closed = S._c || (S._c = new Uint32Array(N)); const tag = (S._tag = (S._tag || 0) + 1);
  const heap = [], push = (k, f) => { heap.push([f, k]); let i = heap.length - 1; while (i > 0) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } }, pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let i = 0; for (;;) { const l = i * 2 + 1, r = l + 1; let m = i; if (l < heap.length && heap[l][0] < heap[m][0]) m = l; if (r < heap.length && heap[r][0] < heap[m][0]) m = r; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
  const h = k => { const dx = Math.abs(k % GW - ei), dz = Math.abs(((k / GW) | 0) - ej); return Math.max(dx, dz) + 0.414 * Math.min(dx, dz); };
  stamp[start] = tag; g[start] = 0; from[start] = -1; push(start, h(start)); let found = false, best = start, bestH = h(start), it = 0;
  while (heap.length && it++ < 9000) { const [, k] = pop(); if (closed[k] === tag) continue; closed[k] = tag; if (k === goal) { found = true; break; } const hk = h(k); if (hk < bestH) { bestH = hk; best = k; } const i = k % GW, j = (k / GW) | 0;
    for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) { if (!di && !dj) continue; const ni = i + di, nj = j + dj; if (!freeCell(S, ni, nj)) continue; if (di && dj && (!freeCell(S, i + di, j) || !freeCell(S, i, j + dj))) continue; const nk = nj * GW + ni, ng = g[k] + (di && dj ? 1.414 : 1); if (stamp[nk] !== tag || ng < g[nk]) { stamp[nk] = tag; g[nk] = ng; from[nk] = k; push(nk, ng + h(nk)); } } }
  let k = found ? goal : best; const cells = []; while (k >= 0) { cells.push(k); k = from[k]; } cells.reverse();
  const pts = cells.map(k => ({ x: (k % GW + 0.5) * CELL - MW / 2, z: (((k / GW) | 0) + 0.5) * CELL - MH / 2 })); if (found) pts[pts.length - 1] = { x: bx, z: bz };
  const out = []; let cur = { x: ax, z: az }, idx = 0; while (idx < pts.length - 1) { let far = idx + 1; for (let m = pts.length - 1; m > idx + 1; m--) if (lineFree(S, cur.x, cur.z, pts[m].x, pts[m].z, 0.45)) { far = m; break; } out.push(pts[far]); cur = pts[far]; idx = far; } if (!out.length) out.push(pts[pts.length - 1]); return out; }

/* ---- orders ---- */
function moveTo(S, u, x, z, cmd) { u.cmd = cmd || 'move'; u.tx = x; u.tz = z; u.path = findPath(S, u.x, u.z, x, z); u.pi = 0; u.target = 0; u.stuckT = 0; u.sx = u.x; u.sz = u.z; u.job = null; }
function order(S, ids, cmd, x, z) { const L = ids.map(id => unitById(S, id)).filter(u => u && u.hp > 0); if (!L.length) return; const team = L[0].team;
  if (cmd === 'hold') { for (const u of L) { u.cmd = 'hold'; u.path = null; u.job = null; u.target = 0; } return; }
  if (cmd === 'retreat') { const hq = done(S, team, 'hq')[0] || mine(S, team)[0]; if (!hq) return; x = hq.x; z = hq.z + (team ? 12 : -12); }
  // spread the group over a loose formation round the goal so they arrive side by side instead of piling on one spot
  const n = L.length, cols = Math.ceil(Math.sqrt(n)), cx = L.reduce((a, u) => a + u.x, 0) / n, cz = L.reduce((a, u) => a + u.z, 0) / n, fa = Math.atan2(x - cx, z - cz), sp = 1.5;
  const slots = []; for (let i = 0; i < n; i++) { const r = Math.floor(i / cols), c = i % cols, ox = (c - (cols - 1) / 2) * sp, oz = -r * sp; slots.push({ x: x + ox * Math.cos(fa) + oz * Math.sin(fa), z: z - ox * Math.sin(fa) + oz * Math.cos(fa) }); }
  const sorted = L.slice().sort((a, b) => ((a.x - cx) * Math.cos(fa) - (a.z - cz) * Math.sin(fa)) - ((b.x - cx) * Math.cos(fa) - (b.z - cz) * Math.sin(fa)));
  sorted.forEach((u, i) => { const s = slots[i]; const [fi, fj] = nearestFree(S, gx(s.x), gz(s.z)); const sx = freeCell(S, gx(s.x), gz(s.z)) ? s.x : (fi + 0.5) * CELL - MW / 2, sz = freeCell(S, gx(s.x), gz(s.z)) ? s.z : (fj + 0.5) * CELL - MH / 2; if (u.type === 'worker' && cmd !== 'move' && cmd !== 'retreat') { moveTo(S, u, sx, sz, 'move'); return; } moveTo(S, u, sx, sz, cmd === 'attack' ? 'attack' : cmd === 'retreat' ? 'retreat' : 'move'); }); }
function setRally(S, bid, x, z) { const b = bldById(S, bid); if (b) b.rally = { x, z }; }

/* ---- workers ---- */
function gatherNear(S, u, prefer) { const hq = nearestHq(S, u); if (!hq) return; let best = null, bd = 1e9; for (const m of S.minerals) { if (m.amt <= 0) continue; const d = dist(m, hq) + m.users * 3 + dist(m, u) * 0.3; if (dist(m, hq) < 22 && d < bd) { bd = d; best = m; } } if (!best) for (const m of S.minerals) { if (m.amt <= 0) continue; const d = dist(m, u) + m.users * 3; if (d < bd) { bd = d; best = m; } } if (!best) { u.job = null; u.cmd = 'idle'; return; } u.job = { k: 'min', m: best.id, ph: 0, w: 0 }; best.users++; u.cmd = 'gather'; const ap = approach(S, best, u); u.path = findPath(S, u.x, u.z, ap.x, ap.z); u.pi = 0; }
function gatherGas(S, u, ref) { u.job = { k: 'gas', b: ref.id, ph: 0, w: 0 }; u.cmd = 'gather'; const ap = edgePoint(ref, u); u.path = findPath(S, u.x, u.z, ap.x, ap.z); u.pi = 0; }
function nearestHq(S, u) { let best = null, bd = 1e9; for (const b of S.blds) if (b.team === u.team && b.type === 'hq' && b.done) { const d = dist(b, u); if (d < bd) { bd = d; best = b; } } return best; }
function approach(S, m, u) { const hq = nearestHq(S, u) || u, d = dist(m, hq) || 1; return { x: m.x + (hq.x - m.x) / d * 1.7, z: m.z + (hq.z - m.z) / d * 1.7 }; }
function edgePoint(b, p) { const hw = b.w / 2 + 0.7, hd = b.d / 2 + 0.7; return { x: clamp(p.x, b.x - hw, b.x + hw), z: clamp(p.z, b.z - hd, b.z + hd) }; }
const nearRect = (b, p, pad) => Math.abs(p.x - b.x) < b.w / 2 + pad && Math.abs(p.z - b.z) < b.d / 2 + pad;
function stepWorker(S, u, dt) { const J = u.job, T = S.teams[u.team];
  if (!J) return;
  if (J.k === 'build') { const b = bldById(S, J.b); if (!b || b.done) { u.job = null; gatherNear(S, u); return; } if (nearRect(b, u, 1.4)) { u.path = null; u.anim = 'work'; u.a = Math.atan2(b.x - u.x, b.z - u.z); b.builder = u.id; b.prog = Math.min(1, b.prog + dt / BLDS[b.type].time); b.hp = Math.min(BLDS[b.type].hp, b.hp + BLDS[b.type].hp * 0.9 * dt / BLDS[b.type].time); if (b.prog >= 1) { b.done = true; b.hp = Math.max(b.hp, BLDS[b.type].hp * 0.98); note(S, u.team, `${BLDS[b.type].n} 완성`, 'build', b); if (b.type === 'refinery') { const g = S.geysers.find(g => g.bld === b.id); if (g) { let n = 0; for (const w of S.units.filter(w => w.team === u.team && w.type === 'worker' && w.job && w.job.k === 'min').sort((a, c) => dist(a, b) - dist(c, b))) { if (n++ >= 2) break; releaseMin(S, w); gatherGas(S, w, b); } gatherGas(S, u, b); return; } } u.job = null; gatherNear(S, u); } } else if (!u.path) { const ep = edgePoint(b, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; } return; }
  if (J.k === 'min') { const m = S.minerals.find(m => m.id === J.m), hq = nearestHq(S, u); if (!hq) { u.job = null; return; }
    if (J.ph === 0) { if (!m || m.amt <= 0) { releaseMin(S, u); gatherNear(S, u); return; } const ap = approach(S, m, u); if (Math.hypot(ap.x - u.x, ap.z - u.z) < 0.8 || (!u.path && dist(m, u) < 3)) { u.path = null; J.ph = 1; J.w = 0; } else if (!u.path) { u.path = findPath(S, u.x, u.z, ap.x, ap.z); u.pi = 0; } }
    else if (J.ph === 1) { if (!m || m.amt <= 0) { releaseMin(S, u); gatherNear(S, u); return; } u.anim = 'work'; u.a = Math.atan2(m.x - u.x, m.z - u.z); J.w += dt; if (J.w >= 2.6) { const n = Math.min(5, m.amt); m.amt -= n; u.carry = { r: 'min', n }; J.ph = 2; const ep = edgePoint(hq, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; if (m.amt <= 0) { blockRect(S, m.x, m.z, 2, 2, 0); note(S, u.team, '광물 하나가 바닥났다', '', m); } } }
    else if (J.ph === 2) { if (nearRect(hq, u, 1.3)) { T.min += Math.round(u.carry.n * bonus(S, u.team).gather * 10) / 10; u.carry = null; J.ph = 0; u.path = null; if (!m || m.amt <= 0) { releaseMin(S, u); gatherNear(S, u); } } else if (!u.path) { const ep = edgePoint(hq, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; } } return; }
  if (J.k === 'gas') { const b = bldById(S, J.b), hq = nearestHq(S, u), g = b && S.geysers.find(g => g.bld === b.id); if (!b || !hq || !g || g.amt <= 0) { u.job = null; u.hidden = false; gatherNear(S, u); return; }
    if (J.ph === 0) { if (nearRect(b, u, 1.3)) { u.path = null; if (S.units.some(o => o !== u && o.job && o.job.k === 'gas' && o.job.b === b.id && o.job.ph === 1)) { u.anim = 'idle'; return; } J.ph = 1; J.w = 0; u.hidden = true; } else if (!u.path) { const ep = edgePoint(b, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; } }
    else if (J.ph === 1) { J.w += dt; if (J.w >= 1.4) { const n = Math.min(4, g.amt); g.amt -= n; u.carry = { r: 'gas', n }; u.hidden = false; J.ph = 2; const ep = edgePoint(hq, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; } }
    else { if (nearRect(hq, u, 1.3)) { T.gas += Math.round(u.carry.n * bonus(S, u.team).gather * 10) / 10; u.carry = null; J.ph = 0; u.path = null; } else if (!u.path) { const ep = edgePoint(hq, u); u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; } } } }
function releaseMin(S, u) { if (u.job && u.job.k === 'min') { const m = S.minerals.find(m => m.id === u.job.m); if (m) m.users = Math.max(0, m.users - 1); } u.job = null; u.carry = null; }

/* ---- building ---- */
function canPlace(S, team, type, x, z) { const B = BLDS[type]; if (!B) return '없는 건물'; const T = S.teams[team];
  if (T.min < B.cost[0] || T.gas < B.cost[1]) return '자원이 모자라요';
  if (B.need && !done(S, team, B.need).length) return `${BLDS[B.need].n}이(가) 먼저 있어야 해요`;
  if (B.geyser) { const g = S.geysers.find(g => !g.bld && Math.hypot(g.x - x, g.z - z) < 5); if (!g) return '가스 분출구 위에만 지을 수 있어요'; return ''; }
  if (Math.abs(x) + B.w / 2 > MW / 2 - 2 || Math.abs(z) + B.d / 2 > MH / 2 - 2) return '맵 밖이에요';
  const i0 = gx(x - B.w / 2 + 0.01), i1 = gx(x + B.w / 2 - 0.01), j0 = gz(z - B.d / 2 + 0.01), j1 = gz(z + B.d / 2 - 0.01);
  for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { if (S.block[j * GW + i]) return '다른 것과 겹쳐요'; if (!S.seen[team][Math.floor(j * CELL / VC) * VW + Math.floor(i * CELL / VC)]) return '가 보지 않은 곳이에요'; }
  for (const m of S.minerals) if (m.amt > 0 && Math.abs(m.x - x) < B.w / 2 + 3 && Math.abs(m.z - z) < B.d / 2 + 3 && type !== 'hq') return '광물 바로 옆은 일꾼 길이라 비워 둬요';
  if (type === 'hq' && S.blds.some(b => b.type === 'hq' && Math.hypot(b.x - x, b.z - z) < 24)) return '다른 본진과 너무 가까워요';
  for (const u of S.units) if (u.team !== team && u.hp > 0 && Math.abs(u.x - x) < B.w / 2 + 1 && Math.abs(u.z - z) < B.d / 2 + 1) return '적이 서 있어요';
  return ''; }
function snapGeyser(S, x, z) { const g = S.geysers.find(g => !g.bld && Math.hypot(g.x - x, g.z - z) < 5); return g ? { x: g.x, z: g.z } : { x, z }; }
function build(S, team, type, x, z, wid) { if (BLDS[type].geyser) ({ x, z } = snapGeyser(S, x, z)); else { x = Math.round(x / 2) * 2 + (BLDS[type].w / 2 % 2 ? 1 : 0); z = Math.round(z / 2) * 2 + (BLDS[type].d / 2 % 2 ? 1 : 0); } const why = canPlace(S, team, type, x, z); if (why) return { ok: false, why };
  const T = S.teams[team], B = BLDS[type]; let w = wid && unitById(S, wid); if (!w || w.type !== 'worker') { let bd = 1e9; for (const u of S.units) if (u.team === team && u.type === 'worker' && u.hp > 0 && !(u.job && u.job.k === 'build')) { const d = Math.hypot(u.x - x, u.z - z) + (u.carry ? 6 : 0); if (d < bd) { bd = d; w = u; } } }
  if (!w) return { ok: false, why: '일꾼이 없어요' };
  T.min -= B.cost[0]; T.gas -= B.cost[1]; const b = addBld(S, team, type, x, z, false); if (B.geyser) { const g = S.geysers.find(g => g.x === x && g.z === z); if (g) g.bld = b.id; }
  // anyone standing where the walls go steps aside
  for (const u of S.units) if (u.hp > 0 && !B.geyser && Math.abs(u.x - x) < b.w / 2 + u.r && Math.abs(u.z - z) < b.d / 2 + u.r) pushOut(u, b);
  releaseMin(S, w); if (w.carry && w.carry.r) { T[w.carry.r === 'min' ? 'min' : 'gas'] += w.carry.n; w.carry = null; } w.hidden = false; w.job = { k: 'build', b: b.id }; w.cmd = 'gather'; const ep = edgePoint(b, w); w.path = findPath(S, w.x, w.z, ep.x, ep.z); w.pi = 0; T.built++; return { ok: true, b }; }
function train(S, bid, type) { const b = bldById(S, bid); if (!b || !b.done) return { ok: false, why: '아직 짓는 중이에요' }; const B = BLDS[b.type], U = UNITS[type]; if (!B.makes || !B.makes.includes(type)) return { ok: false, why: '여기서 만들 수 없어요' };
  const T = S.teams[b.team]; if (b.queue.length >= 5) return { ok: false, why: '대기열이 가득 찼어요' }; if (T.min < U.cost[0] || T.gas < U.cost[1]) return { ok: false, why: '자원이 모자라요' }; const sp = supply(S, b.team); if (sp.used + U.sup > sp.cap) return { ok: false, why: '인구가 가득 찼어요 · 보급고를 지으세요' };
  T.min -= U.cost[0]; T.gas -= U.cost[1]; b.queue.push({ type, t: 0 }); return { ok: true }; }
function cancel(S, bid, i) { const b = bldById(S, bid); if (!b || !b.queue[i]) return; const U = UNITS[b.queue[i].type], T = S.teams[b.team]; T.min += U.cost[0]; T.gas += U.cost[1]; b.queue.splice(i, 1); }
function research(S, bid, key) { const b = bldById(S, bid); if (!b || !b.done || !BLDS[b.type].research || !BLDS[b.type].research.includes(key)) return { ok: false, why: '여기서 연구할 수 없어요' }; if (b.res) return { ok: false, why: '이미 연구 중이에요' }; const T = S.teams[b.team], lv = T.up[key]; if (lv >= 3) return { ok: false, why: '최고 단계예요' }; const c = RESEARCH[key].cost[lv]; if (T.min < c[0] || T.gas < c[1]) return { ok: false, why: '자원이 모자라요' }; T.min -= c[0]; T.gas -= c[1]; b.res = { key, t: 0, time: RESEARCH[key].time[lv] }; return { ok: true }; }
function pushOut(u, b) { const hw = b.w / 2 + u.r, hd = b.d / 2 + u.r, dx = u.x - b.x, dz = u.z - b.z; if (Math.abs(dx) >= hw || Math.abs(dz) >= hd) return; if (hw - Math.abs(dx) < hd - Math.abs(dz)) u.x = b.x + Math.sign(dx || 1) * hw; else u.z = b.z + Math.sign(dz || 1) * hd; }

/* ---- motion: steer along the path with a turning rate and acceleration, keep apart from neighbours, never through walls ---- */
function steer(S, u, dt, grid) { const U = UNITS[u.type]; let want = 0, wa = u.a;
  if (u.path && u.pi < u.path.length) { const p = u.path[u.pi], dx = p.x - u.x, dz = p.z - u.z, d = Math.hypot(dx, dz), last = u.pi === u.path.length - 1;
    if (d < (last ? 0.35 : 1.1)) { u.pi++; if (u.pi >= u.path.length) { u.path = null; if (u.cmd === 'move' || u.cmd === 'retreat') u.cmd = 'idle'; if (u.cmd === 'attack' && !u.target) u.cmd = 'idle'; } }
    else { wa = Math.atan2(dx, dz); want = U.sp * (last ? Math.min(1, d / 1.6 + 0.25) : 1); } }
  const da = angDiff(u.a, wa); u.a += clamp(da, -U.turn * dt, U.turn * dt);
  const face = Math.max(0, Math.cos(da)), spd = Math.hypot(u.vx, u.vz), target = want * (face > 0.5 ? face : face * 0.3), ns = spd + clamp(target - spd, -U.acc * 1.6 * dt, U.acc * dt);
  u.vx = Math.sin(u.a) * ns; u.vz = Math.cos(u.a) * ns;
  // separation from nearby units, softer for workers on their rounds so mineral lines do not jam
  const ghost = u.type === 'worker' && u.job && (u.job.k === 'min' || u.job.k === 'gas'); let px = 0, pz = 0;
  if (!ghost) for (const o of near(grid, u.x, u.z)) { if (o === u || o.hp <= 0 || o.hidden) continue; if (o.type === 'worker' && o.job && (o.job.k === 'min' || o.job.k === 'gas')) continue; const dx = u.x - o.x, dz = u.z - o.z, d = Math.hypot(dx, dz), R = U.r + UNITS[o.type].r + 0.15; if (d < R && d > 0.001) { const k = (R - d) / d; px += dx * k; pz += dz * k; } else if (d <= 0.001) { px += rng(S) - 0.5; pz += rng(S) - 0.5; } }
  u.x += u.vx * dt + px * Math.min(1, dt * 8); u.z += u.vz * dt + pz * Math.min(1, dt * 8);
  // walls: buildings, rocks, minerals are solid
  const i = gx(u.x), j = gz(u.z); if (!freeCell(S, i, j)) { const [fi, fj] = nearestFree(S, i, j), cx = (fi + 0.5) * CELL - MW / 2, cz = (fj + 0.5) * CELL - MH / 2, dx = cx - u.x, dz = cz - u.z, d = Math.hypot(dx, dz) || 1, m = Math.min(d, 6 * dt + 0.05); u.x += dx / d * m; u.z += dz / d * m; }
  u.x = clamp(u.x, -MW / 2 + 1, MW / 2 - 1); u.z = clamp(u.z, -MH / 2 + 1, MH / 2 - 1);
  u.moving = Math.hypot(u.vx, u.vz) > 0.4;
  // stuck: re-plan
  if (u.path) { u.stuckT += dt; if (u.stuckT > 1.6) { if (Math.hypot(u.x - u.sx, u.z - u.sz) < 0.6) { const end = u.path[u.path.length - 1]; u.path = findPath(S, u.x, u.z, end.x, end.z); u.pi = 0; u.blockedN = (u.blockedN || 0) + 1; if (u.blockedN > 4) { u.path = null; u.blockedN = 0; if (u.cmd === 'move') u.cmd = 'idle'; } } else u.blockedN = 0; u.stuckT = 0; u.sx = u.x; u.sz = u.z; } } }
function makeGrid(S) { const G = new Map(); for (const u of S.units) { if (u.hp <= 0) continue; const k = Math.floor(u.x / 4) + ',' + Math.floor(u.z / 4); let a = G.get(k); if (!a) G.set(k, a = []); a.push(u); } return G; }
function near(G, x, z) { const out = [], cx = Math.floor(x / 4), cz = Math.floor(z / 4); for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) { const a = G.get((cx + i) + ',' + (cz + j)); if (a) for (const o of a) out.push(o); } return out; }

/* ---- combat ---- */
const isVis = (S, team, x, z) => !!S.vis[team][clamp(Math.floor((z + MH / 2) / VC), 0, VH - 1) * VW + clamp(Math.floor((x + MW / 2) / VC), 0, VW - 1)];
function enemyNear(S, u, R) { let best = null, bd = R; for (const o of S.units) { if (o.team === u.team || o.hp <= 0 || o.hidden) continue; const d = dist(o, u); if (d < bd && isVis(S, u.team, o.x, o.z)) { bd = d + (o.type === 'worker' ? 2.5 : 0); best = o; } } for (const b of S.blds) { if (b.team === u.team) continue; const d = Math.max(0, Math.hypot(Math.max(0, Math.abs(b.x - u.x) - b.w / 2), Math.max(0, Math.abs(b.z - u.z) - b.d / 2))); if (d + 4 < bd && isVis(S, u.team, b.x, b.z)) { bd = d + 4; best = b; } } return best; }
const reach = (u, o) => o.w ? Math.hypot(Math.max(0, Math.abs(o.x - u.x) - o.w / 2), Math.max(0, Math.abs(o.z - u.z) - o.d / 2)) : dist(o, u) - UNITS[o.type].r;
function fire(S, from, to, dmg, team, kind) { const T = S.teams[team], E = S.teams[1 - team], arm = to.w ? 1 : (UNITS[to.type].arm || 0) + E.up.arm + bonus(S, 1 - team).arm; const d = Math.max(0.5, dmg + (kind === 'turret' ? 0 : T.up.atk) - arm), tx = to.x + (rng(S) - 0.5) * (to.w ? to.w * 0.5 : 0.4), tz = to.z + (rng(S) - 0.5) * (to.d ? to.d * 0.5 : 0.4), fl = Math.hypot(tx - from.x, tz - from.z) / 55;
  S.shots.push({ x0: from.x, z0: from.z, y0: kind === 'turret' ? 2.9 : 1.45, x1: tx, z1: tz, y1: to.w ? 1.4 : 0.9, t: 0, T: fl, to: to.id, d, team, kind, from: from.id }); }
function stepCombat(S, u, dt) { const U = UNITS[u.type]; if (!U.dmg) return; u.cd = Math.max(0, u.cd - dt); u.shooting = Math.max(0, (u.shooting || 0) - dt);
  if (u.cmd === 'retreat' || u.cmd === 'move') return;
  let t = u.target && (unitById(S, u.target) || bldById(S, u.target)); if (t && (t.hp <= 0 || (!t.w && !isVis(S, u.team, t.x, t.z)))) t = null;
  if (!t || (u.cmd !== 'chase' && reach(u, t) > U.range + 0.3)) { const R = u.cmd === 'hold' ? U.range + 0.3 : U.sight; t = enemyNear(S, u, R); u.target = t ? t.id : 0; }
  if (!t) { if (u.cmd === 'chase') { u.cmd = u.after || 'idle'; if (u.cmd === 'attack') { u.path = findPath(S, u.x, u.z, u.tx, u.tz); u.pi = 0; } } return; }
  const r = reach(u, t);
  if (r > U.range) { if (u.cmd === 'hold') return; if (u.cmd !== 'chase') { u.after = u.cmd === 'attack' ? 'attack' : 'idle'; u.cmd = 'chase'; } if (!u.path || u.repath <= 0) { const ep = t.w ? edgePoint(t, u) : t; u.path = findPath(S, u.x, u.z, ep.x, ep.z); u.pi = 0; u.repath = 0.7; } u.repath -= dt; return; }
  u.path = null; const want = Math.atan2(t.x - u.x, t.z - u.z), da = angDiff(u.a, want); u.a += clamp(da, -U.turn * dt, U.turn * dt); u.aiming = true;
  if (Math.abs(da) < 0.35 && u.cd <= 0) { u.cd = U.cd * (0.9 + rng(S) * 0.2); u.shooting = 0.25; fire(S, u, t, U.dmg, u.team, 'gun'); } }
function hit(S, sh) { const t = unitById(S, sh.to) || bldById(S, sh.to); if (!t || t.hp <= 0) return; t.hp -= sh.d; t.hitT = S.t; S.fx.push({ k: 'hit', x: sh.x1, z: sh.z1, y: sh.y1, t: S.t });
  if (!t.w && t.cmd === 'idle' && !t.target && UNITS[t.type].dmg) { const src = unitById(S, sh.from) || bldById(S, sh.from); if (src) t.target = src.id; }
  if (!t.w && t.type === 'worker' && t.team === 1 && S.ai[1]) S.ai[1].alarm = S.t;
  if (t.hp <= 0) kill(S, t); }
function kill(S, t) { if (t.w) { S.fx.push({ k: 'boom', x: t.x, z: t.z, big: t.w, t: S.t, team: t.team, type: t.type }); note(S, t.team, `${BLDS[t.type].n}이(가) 파괴됐다`, 'bad', t); S.blds.splice(S.blds.indexOf(t), 1); if (!BLDS[t.type].geyser) blockRect(S, t.x, t.z, t.w, t.d, 0); else { const g = S.geysers.find(g => g.bld === t.id); if (g) { g.bld = 0; } } for (const u of S.units) if (u.job && u.job.b === t.id) { u.job = null; u.hidden = false; } checkEnd(S); return; }
  t.hp = 0; releaseMin(S, t); S.fx.push({ k: 'die', id: t.id, x: t.x, z: t.z, a: t.a, type: t.type, team: t.team, t: S.t }); S.units.splice(S.units.indexOf(t), 1); }
function checkEnd(S) { if (S.over) return; for (const t of [0, 1]) if (!S.blds.some(b => b.team === t && b.type === 'hq')) { S.over = { win: 1 - t, why: '본진 파괴', t: S.t }; note(S, -1, t === 0 ? '본진이 무너졌다. 패배.' : '적 본진을 무너뜨렸다! 승리!', t === 0 ? 'bad' : 'good'); } }

/* ---- vision: every unit, building and held tower lights a circle on a 4 m grid ---- */
function computeVis(S) { for (const t of [0, 1]) { const V = S.vis[t], E = S.seen[t]; V.fill(0); const lit = (x, z, r) => { const i0 = Math.max(0, Math.floor((x - r + MW / 2) / VC)), i1 = Math.min(VW - 1, Math.floor((x + r + MW / 2) / VC)), j0 = Math.max(0, Math.floor((z - r + MH / 2) / VC)), j1 = Math.min(VH - 1, Math.floor((z + r + MH / 2) / VC)); for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) { const cx = (i + 0.5) * VC - MW / 2, cz = (j + 0.5) * VC - MH / 2; if ((cx - x) * (cx - x) + (cz - z) * (cz - z) <= r * r) { V[j * VW + i] = 1; E[j * VW + i] = 1; } } };
    for (const u of S.units) if (u.team === t && u.hp > 0) lit(u.x, u.z, UNITS[u.type].sight); for (const b of S.blds) if (b.team === t) lit(b.x, b.z, BLDS[b.type].sight + b.w / 2); for (const w of S.towers) if (w.owner === t) lit(w.x, w.z, 14); } }

/* ---- towers ---- */
function stepTowers(S, dt) { for (const w of S.towers) { let n0 = 0, n1 = 0; for (const u of S.units) if (u.hp > 0 && u.type !== 'worker' && Math.hypot(u.x - w.x, u.z - w.z) < TOWER_R) { if (u.team) n1++; else n0++; }
    w.n0 = n0; w.n1 = n1; if ((n0 && n1) || (!n0 && !n1)) { w.contest = n0 && n1; continue; } w.contest = false; const s = n0 ? 1 : -1, was = w.owner; w.cap = clamp(w.cap + s * TOWER_RATE * Math.min(4, n0 || n1) * dt, -1, 1);
    if (w.cap >= 1) w.owner = 0; else if (w.cap <= -1) w.owner = 1; else if ((w.owner === 0 && w.cap < 0) || (w.owner === 1 && w.cap > 0)) w.owner = -1;
    if (was !== w.owner) { if (w.owner >= 0) note(S, w.owner, `통신탑을 점령했다 (${towersOf(S, w.owner)}/6)`, w.owner ? 'bad' : 'good', w); else note(S, was, '통신탑을 잃었다', was ? 'good' : 'bad', w); } }
  for (const t of [0, 1]) { const n = towersOf(S, t), T = S.teams[t]; T.towers = n; if (n >= 5 && !T.warned) { T.warned = true; note(S, 1 - t, '경고: 상대가 통신탑 5개를 차지했다! 하나만 더 빼앗기면 진다', 'bad'); } if (n < 5) T.warned = false; if (n >= 6 && !S.over) { S.over = { win: t, why: '통신탑 6개 점령', t: S.t }; note(S, -1, t ? '적이 통신탑 6개를 모두 차지했다. 패배.' : '통신탑 6개를 모두 차지했다! 승리!', t ? 'bad' : 'good'); } } }

/* ---- production, research, turrets ---- */
function stepBlds(S, dt) { for (const b of S.blds.slice()) { if (!b.done) continue; const B = BLDS[b.type], bo = bonus(S, b.team);
    if (b.queue.length) { const q = b.queue[0], U = UNITS[q.type]; q.t += dt * bo.prod; if (q.t >= U.time) { b.queue.shift(); const s = b.team ? -1 : 1, rp = b.rally, ex = b.x + (rp ? Math.sign(rp.x - b.x) * 0 : 0), ez = b.z - s * (b.d / 2 + 1.2); const u = addUnit(S, b.team, q.type, ex + (rng(S) - 0.5) * 2, ez); u.a = b.team ? Math.PI : 0;
        if (q.type === 'worker') { if (rp) moveTo(S, u, rp.x, rp.z, 'move'); else gatherNear(S, u); }
        else if (rp) moveTo(S, u, rp.x + (rng(S) - 0.5) * 3, rp.z + (rng(S) - 0.5) * 3, 'attack');
        else { const a = rng(S) * Math.PI - (s > 0 ? Math.PI : 0), r = Math.max(b.w, b.d) / 2 + 2 + rng(S) * 3; moveTo(S, u, b.x + Math.cos(a) * r, b.z - s * Math.abs(Math.sin(a)) * r - s * 1, 'move'); } } }
    if (b.res) { b.res.t += dt * bo.prod; if (b.res.t >= b.res.time) { S.teams[b.team].up[b.res.key]++; note(S, b.team, `${RESEARCH[b.res.key].n} ${S.teams[b.team].up[b.res.key]}단계 완료`, 'good', b); b.res = null; } }
    if (B.dmg) { b.cd = Math.max(0, b.cd - dt); let best = null, bd = B.range; for (const o of S.units) { if (o.team === b.team || o.hp <= 0 || o.hidden) continue; const d = dist(o, b); if (d < bd) { bd = d; best = o; } } if (best) { const want = Math.atan2(best.x - b.x, best.z - b.z), da = angDiff(b.aim, want); b.aim += clamp(da, -4 * dt, 4 * dt); if (Math.abs(da) < 0.2 && b.cd <= 0) { b.cd = B.cd; b.shooting = 0.2; fire(S, b, best, B.dmg, b.team, 'turret'); } } b.shooting = Math.max(0, (b.shooting || 0) - dt); } } }

/* ---- scouting: a scout close to an enemy building reads what it is doing ---- */
function stepIntel(S) { for (const u of S.units) { if (!UNITS[u.type].intel || u.hp <= 0) continue; for (const b of S.blds) { if (b.team === u.team || Math.hypot(b.x - u.x, b.z - u.z) > 12 + b.w / 2) continue; const I = S.intel[u.team]; const was = I[b.id]; I[b.id] = { type: b.type, x: b.x, z: b.z, done: b.done, making: b.queue.map(q => q.type), res: b.res && b.res.key, t: S.t }; if (!was) note(S, u.team, `정찰: 적 ${BLDS[b.type].n} 발견${b.queue.length ? ' · ' + UNITS[b.queue[0].type].n + ' 생산 중' : ''}${b.res ? ' · ' + RESEARCH[b.res.key].n + ' 연구 중' : ''}`, 'intel', b); } }
  for (const t of [0, 1]) for (const id in S.intel[t]) if (!bldById(S, +id)) delete S.intel[t][id]; }

/* ---- the computer player ---- */
function spotNear(S, team, type, cx, cz, r0) { const B = BLDS[type]; for (let k = 0; k < 80; k++) { const a = rng(S) * Math.PI * 2, r = r0 + rng(S) * 14 + k * 0.15, x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r * 0.8; const sx = Math.round(x / 2) * 2 + (B.w / 2 % 2 ? 1 : 0), sz = Math.round(z / 2) * 2 + (B.d / 2 % 2 ? 1 : 0); if (canPlace(S, team, type, sx, sz)) continue; // keep a lane free round it
      let ok = true; const i0 = gx(sx - B.w / 2 - 2), i1 = gx(sx + B.w / 2 + 2), j0 = gz(sz - B.d / 2 - 2), j1 = gz(sz + B.d / 2 + 2); for (let i = i0; i <= i1 && ok; i++) for (let j = j0; j <= j1; j++) if (S.block[j * GW + i]) { ok = false; break; } if (ok) return { x: sx, z: sz }; } return null; }
function stepAI(S, team, dt) { const A = S.ai[team]; if (!A) return; A.t -= dt; if (A.t > 0) return; A.t = 0.8; const T = S.teams[team], hq = done(S, team, 'hq')[0] || mine(S, team).find(b => b.type === 'hq'); if (!hq) return; const s = team ? -1 : 1;
  const W = S.units.filter(u => u.team === team && u.type === 'worker'), army = S.units.filter(u => u.team === team && UNITS[u.type].dmg), sp = supply(S, team), has = k => mine(S, team).filter(b => b.type === k), building = k => has(k).some(b => !b.done);
  const tryBuild = (k, cx, cz, r) => { if (canPlace(S, team, k, 0, 0) === '자원이 모자라요') return false; if (BLDS[k].geyser) { const g = S.geysers.find(g => !g.bld && Math.hypot(g.x - hq.x, g.z - hq.z) < 24); return g ? build(S, team, k, g.x, g.z).ok : false; } const p = spotNear(S, team, k, cx, cz, r); return p ? build(S, team, k, p.x, p.z).ok : false; };
  if (W.length < 20 && hq.done && hq.queue.length < 1) train(S, hq.id, 'worker');
  if (sp.cap - sp.used < 4 + has('barracks').length * 2 && sp.cap < SUPPLY_MAX && !building('depot')) tryBuild('depot', hq.x, hq.z - 6 * s, 10);
  if (W.length >= 10 && !has('refinery').length) tryBuild('refinery');
  if (W.length >= 12 && has('barracks').length < 1) tryBuild('barracks', hq.x, hq.z - 15 * s, 5);
  if (S.t > 240 && has('barracks').length < 2 && T.min > 200) tryBuild('barracks', hq.x, hq.z - 18 * s, 6);
  if (S.t > 420 && has('barracks').length < 3 && T.min > 300) tryBuild('barracks', hq.x, hq.z - 20 * s, 8);
  if (has('barracks').some(b => b.done) && !has('lab_g').length && S.t > 200) tryBuild('lab_g', hq.x, hq.z - 8 * s, 10);
  if (S.t > 300 && has('turret').length < 2 && T.min > 150) tryBuild('turret', hq.x, hq.z - 22 * s, 4);
  for (const L of has('lab_g').filter(b => b.done && !b.res)) research(S, L.id, T.up.atk <= T.up.arm ? 'atk' : 'arm');
  for (const b of has('barracks').filter(b => b.done && b.queue.length < 2)) { const scouts = S.units.filter(u => u.team === team && u.type === 'scout').length; if (!scouts && S.t > 150 && rng(S) < 0.3) train(S, b.id, 'scout'); else train(S, b.id, 'rifleman'); }
  for (const u of S.units) if (u.team === team && u.type === 'scout' && u.cmd === 'idle') { const eh = S.blds.find(b => b.team !== team && b.type === 'hq'); if (eh) moveTo(S, u, eh.x + (rng(S) - 0.5) * 30, eh.z + s * 14, 'move'); }
  for (const u of W) if (!u.job && u.cmd === 'idle') gatherNear(S, u);
  // defend home first, then take towers, then go for the base
  const idle = army.filter(u => u.cmd === 'idle' || (u.cmd === 'attack' && !u.path && !u.target)); const threat = S.units.find(o => o.team !== team && o.hp > 0 && Math.hypot(o.x - hq.x, o.z - hq.z) < 34 && UNITS[o.type].dmg);
  if (threat && army.length) { order(S, army.filter(u => u.cmd !== 'chase').map(u => u.id), 'attack', threat.x, threat.z); A.def = S.t; return; }
  const mineT = S.towers.filter(w => w.owner !== team).sort((a, b) => Math.hypot(a.x - hq.x, a.z - hq.z) - Math.hypot(b.x - hq.x, b.z - hq.z));
  const need = 6 + A.wave * 3; if (idle.length >= Math.min(need, 22) && S.t - (A.sent || 0) > 25) { A.sent = S.t; A.wave++; const eh = S.blds.find(b => b.team !== team && b.type === 'hq'); const goal = (S.t > 720 || army.length > 26 || !mineT.length) && eh ? eh : mineT[0]; if (goal) order(S, idle.map(u => u.id), 'attack', goal.x, goal.z + s * (goal.w ? goal.d / 2 + 4 : 0)); }
  else if (!idle.length) { /* nothing */ }
  for (const u of army) if (u.cmd === 'idle' && mineT.length && Math.hypot(u.x - mineT[0].x, u.z - mineT[0].z) < 10) moveTo(S, u, mineT[0].x + (rng(S) - 0.5) * 6, mineT[0].z + (rng(S) - 0.5) * 6, 'attack'); }

/* ---- one tick ---- */
function step(S, dt) { if (S.over) return; S.t += dt; const G = makeGrid(S);
  for (const u of S.units.slice()) { if (u.hp <= 0) continue; u.aiming = false; if (u.type === 'worker') stepWorker(S, u, dt); else stepCombat(S, u, dt); if (!u.hidden) steer(S, u, dt, G);
    u.anim = u.hidden ? 'hidden' : u.anim === 'work' && !u.moving && u.job ? 'work' : u.moving ? (u.cmd === 'chase' || u.cmd === 'retreat' || UNITS[u.type].sp > 4 ? 'run' : 'walk') : u.aiming || u.shooting > 0 ? 'aim' : 'idle'; if (u.anim !== 'work' || u.moving) u.anim = u.hidden ? 'hidden' : u.moving ? (u.cmd === 'chase' || u.cmd === 'retreat' || UNITS[u.type].sp > 4 ? 'run' : 'walk') : u.aiming || u.shooting > 0 ? 'aim' : (u.job && u.job.k === 'min' && u.job.ph === 1) || (u.job && u.job.k === 'build' && !u.path) ? 'work' : 'idle'; }
  for (let i = S.shots.length - 1; i >= 0; i--) { const sh = S.shots[i]; sh.t += dt; if (sh.t >= sh.T) { hit(S, sh); S.shots.splice(i, 1); } }
  stepBlds(S, dt); S.visT = (S.visT || 0) - dt; if (S.visT <= 0) { S.visT = 0.2; computeVis(S); stepIntel(S); } stepTowers(S, dt); for (const t of [0, 1]) stepAI(S, t, dt);
  if (S.fx.length > 200) S.fx.splice(0, S.fx.length - 200); }

return { MW, MH, CELL, GW, GH, VC, VW, VH, UNITS, BLDS, BUILD_ORDER, RESEARCH, TOWER_FX, TOWER_R, create, step, order, setRally, canPlace, build, train, cancel, research, supply, towersOf, bonus, isVis, findPath, snapGeyser, unitById, bldById, nearestHq };
});
