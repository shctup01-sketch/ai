'use strict';
// The world's ground as the client walks it, for the server's monsters: what is blocked (walls, rocks, water), which zone a
// spot belongs to, a straight line of sight, and a path round obstacles. Ported from rpg/index.html (cellB / blocked /
// cellBD / clearLine / wPath + findPath). Two sources, as in the client:
//   - the old town's own grid (town/grid.png, 0.25 m cells; the world's roads cut through its edge: world.old.cut)
//   - the streamed world blocks everywhere else (world/d_<i>_<j>.png, 256 m at 0.5 m: red bit 0 = blocked, bit 1 = paved,
//     green = zone number). Blocks are read when first needed and the least recently used are dropped.
const fs = require('fs'), path = require('path');
const { readPng } = require('./png');
const WB = 256, C45 = Math.SQRT1_2, KEEP = 96, NW = 520;
const PROBE = [0, 0, 1, 0, -1, 0, 0, 1, 0, -1, 0.7, 0.7, -0.7, 0.7, 0.7, -0.7, -0.7, -0.7];
const inOld = (x, z, m) => { const X = (x + z) * C45, Z = (z - x) * C45; return X > -182 + m && X < 179.2 - m && Z > -165.2 + m && Z < 173.6 - m; };

const LOCK_TOWNS = ['오르덴 성', '베스카 마을', '타른 전초기지'];
class Terrain {
  constructor(root, lockLv) {
    this.root = root || path.join(__dirname, '../../rpg');
    this.world = JSON.parse(fs.readFileSync(path.join(this.root, 'world/world.json'), 'utf8'));
    this.town = JSON.parse(fs.readFileSync(path.join(this.root, 'town/town.json'), 'utf8'));
    this.blk = new Map(); this.used = 0; this.setLock(lockLv === undefined ? require('./config').ZONE_LOCK_LV : lockLv);
    const GM = this.GM = this.town.grid, g = readPng(fs.readFileSync(path.join(this.root, 'town/grid.png'))), G = this.GRID = new Uint8Array(g.w * g.h);
    for (let i = 0; i < G.length; i++) G[i] = g.px[i * g.ch] > 127 ? 1 : 0;
    // the world's roads leave the old town through its grid (as the client does at load)
    for (const pl of this.world.old.cut) for (let i = 0; i + 1 < pl.length; i++) { const [ax, az] = pl[i], [bx, bz] = pl[i + 1], n = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.2);
      for (let q = 0; q <= n; q++) { const x = ax + (bx - ax) * q / n, z = az + (bz - az) * q / n; if (!inOld(x, z, -2)) continue; const ci = Math.floor((x - GM.Xmin) / GM.CELLM), cj = Math.floor((z - GM.Zmin) / GM.CELLM), R = 12;
        for (let dj = -R; dj <= R; dj++) for (let di = -R; di <= R; di++) if (di * di + dj * dj <= R * R && ci + di >= 0 && cj + dj >= 0 && ci + di < GM.GW && cj + dj < GM.GH) G[(cj + dj) * GM.GW + ci + di] = 0; } }
    this.nav = null;
  }
  // one world block's red/green data (null where the world has no block)
  block(bi, bj) {
    if (this.lb && bi === this.lbi && bj === this.lbj) return this.lb.R ? this.lb : null;   /* the same block as a moment ago (it is the latest used already) */
    const key = bi + ',' + bj; let b = this.blk.get(key); this.lbi = bi; this.lbj = bj;
    if (b) { b.u = ++this.used; this.lb = b; return b.R ? b : null; }
    b = { u: ++this.used, R: null, G: null }; const k2 = bi + '_' + bj;
    if (this.world.blocks[k2]) { try { const p = readPng(fs.readFileSync(path.join(this.root, `world/d_${k2}.png`))), R = new Uint8Array(262144), G = new Uint8Array(262144); for (let i = 0; i < 262144; i++) { R[i] = p.px[i * p.ch]; G[i] = p.px[i * p.ch + 1]; } b.R = R; b.G = G; } catch (e) { b.R = null; } }
    this.blk.set(key, b); this.lb = b;
    if (this.blk.size > KEEP) { let old = null; for (const [k, v] of this.blk) if (!old || v.u < old[1].u) old = [k, v]; this.blk.delete(old[0]); }
    return b.R ? b : null;
  }
  // [block, index] of a 0.5 m world cell, or null
  cell(x, z) { const bi = Math.floor(x / WB), bj = Math.floor(z / WB), b = this.block(bi, bj); if (!b) return null; return [b, (((z - bj * WB) * 2) | 0) * 512 + (((x - bi * WB) * 2) | 0)]; }
  inOld(x, z, m) { return inOld(x, z, m || 0); }
  wBlocked(x, z) { const bi = Math.floor(x / WB), bj = Math.floor(z / WB), b = this.block(bi, bj); return !b || (b.R[(((z - bj * WB) * 2) | 0) * 512 + (((x - bi * WB) * 2) | 0)] & 1) === 1; }
  cellB(x, z) { if (!inOld(x, z, 7)) return this.wBlocked(x, z); const GM = this.GM, c = GM.CELLM, i = Math.floor((x - GM.Xmin) / c), j = Math.floor((z - GM.Zmin) / c); return i < 0 || j < 0 || i >= GM.GW || j >= GM.GH || !!this.GRID[j * GM.GW + i]; }
  blocked(x, z, r) { for (let k = 0; k < 18; k += 2) if (this.cellB(x + PROBE[k] * r, z + PROBE[k + 1] * r)) return true; return false; }
  // ---- closed at release: hunting grounds and dungeon floors of the lock level and above, and the towns that lie inside them (the game draws the same line: zLock)
  setLock(lv) { this.lockLv = lv > 0 ? lv : 0; for (const z of this.world.zones) z.lk = this.lockLv > 0 && ((z.k === 0 || z.k === 4) && z.lv >= this.lockLv || LOCK_TOWNS.includes(z.n)) ? 1 : 0; }
  locked(x, z) { if (!this.lockLv || inOld(x, z, 0)) return false; const zn = this.zoneAt(x, z); return !!(zn && zn.lk); }
  zoneAt(x, z) { const c = this.cell(x, z); return c ? this.world.zones[c[0].G[c[1]] - 1] || null : null; }
  red(x, z) { const c = this.cell(x, z); return c ? c[0].R[c[1]] : -1; }
  // can one walk from a to b over open ground within a short way round (a 0.25 m lattice, side steps only, 1.5 m either side)?
  // a straight line that clips a corner still counts; a wall with no way round does not
  reach(ax, az, bx, bz) { if (this.clearLine(ax, az, bx, bz, 0)) return true; const S = 0.25, M = 1.5, x0 = Math.min(ax, bx) - M, z0 = Math.min(az, bz) - M, W = Math.ceil((Math.abs(bx - ax) + 2 * M) / S) + 1, H = Math.ceil((Math.abs(bz - az) + 2 * M) / S) + 1;
    if (W * H > 9000) return false; const seen = new Uint8Array(W * H), at = (x, z) => Math.round((z - z0) / S) * W + Math.round((x - x0) / S), goal = at(bx, bz), q = [at(ax, az)]; seen[q[0]] = 1;
    while (q.length) { const c = q.pop(); if (c === goal) return true; const i = c % W, j = (c / W) | 0;
      for (const [u, v] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) { if (u < 0 || v < 0 || u >= W || v >= H) continue; const e = v * W + u; if (seen[e]) continue; seen[e] = 1; if (e !== goal && this.cellB(x0 + u * S, z0 + v * S)) continue; q.push(e); } }
    return false; }
  clearLine(ax, az, bx, bz, r) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / 0.2); for (let k = 1; k <= n; k++) { const t = k / n; if (this.blocked(ax + (bx - ax) * t, az + (bz - az) * t, r == null ? 0.3 : r)) return false; } return true; }
  // a cell for the path grid: blocked, or within 0.3 m of something blocked
  cellBD(x, z) { if (inOld(x, z, 6.5)) return this.cellB(x, z) || this.cellB(x - 0.3, z) || this.cellB(x + 0.3, z) || this.cellB(x, z - 0.3) || this.cellB(x, z + 0.3) ? 1 : 0;
    return this.wBlocked(x, z) || this.wBlocked(x - 0.3, z) || this.wBlocked(x + 0.3, z) || this.wBlocked(x, z - 0.3) || this.wBlocked(x, z + 0.3) ? 1 : 0; }
  // A* over a local 0.5 m grid sized to the trip (the client's wPath + findPath); a list of [x, z] or null
  findPath(ax, az, tx, tz) {
    const d = Math.hypot(tx - ax, tz - az), lim = NW * 0.5 * 0.42; if (d > lim) { tx = ax + (tx - ax) * lim / d; tz = az + (tz - az) * lim / d; }
    if (!this.nav) this.nav = { c: 0.5, b: new Uint8Array(NW * NW), g: new Float32Array(NW * NW), fr: new Int32Array(NW * NW), st: new Uint32Array(NW * NW), cl: new Uint32Array(NW * NW), stamp: 0, hp: new Int32Array(NW * NW), hf: new Float32Array(NW * NW), bs: new Uint32Array(NW * NW) };
    const N = this.nav, W = Math.min(NW, Math.max(96, Math.ceil(Math.min(d, lim) * 2 * 2.4 + 64) & ~1)), c = N.c, b = N.b; N.W = W;
    N.x0 = Math.floor((ax + tx) / 2 - W * 0.25); N.z0 = Math.floor((az + tz) / 2 - W * 0.25);
    const st = ++N.stamp, bs = N.bs;
    const ok = (i, j) => { if (i < 0 || j < 0 || i >= W || j >= W) return false; const k = j * W + i; if (bs[k] !== st) { bs[k] = st; b[k] = this.cellBD(N.x0 + (i + 0.5) * c, N.z0 + (j + 0.5) * c); } return !b[k]; };
    const near = (i, j) => { if (ok(i, j)) return j * W + i; for (let r = 1; r < 10; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) if (Math.max(Math.abs(di), Math.abs(dj)) === r && ok(i + di, j + dj)) return (j + dj) * W + i + di; return -1; };
    const s0 = near(Math.floor((ax - N.x0) / c), Math.floor((az - N.z0) / c)), t0 = near(Math.floor((tx - N.x0) / c), Math.floor((tz - N.z0) / c)); if (s0 < 0 || t0 < 0) return null;
    const ti = t0 % W, tj = (t0 / W) | 0, hh = i => { const dx = Math.abs(i % W - ti), dz = Math.abs(((i / W) | 0) - tj); return Math.max(dx, dz) + 0.4142 * Math.min(dx, dz); };
    let n = 0; const hp = N.hp, hf = N.hf;
    const push = (i, f) => { let k = n++; while (k > 0) { const p2 = (k - 1) >> 1; if (hf[p2] <= f) break; hp[k] = hp[p2]; hf[k] = hf[p2]; k = p2; } hp[k] = i; hf[k] = f; };
    const pop = () => { const top = hp[0], li = hp[--n], lf = hf[n]; let k = 0; for (;;) { let a = 2 * k + 1; if (a >= n) break; if (a + 1 < n && hf[a + 1] < hf[a]) a++; if (hf[a] >= lf) break; hp[k] = hp[a]; hf[k] = hf[a]; k = a; } hp[k] = li; hf[k] = lf; return top; };
    N.st[s0] = st; N.g[s0] = 0; N.fr[s0] = -1; push(s0, hh(s0)); let found = false, it = 0;
    while (n && it++ < 60000) { const cur = pop(); if (N.cl[cur] === st) continue; N.cl[cur] = st; if (cur === t0) { found = true; break; } const ci = cur % W, cj = (cur / W) | 0, gc0 = N.g[cur];
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { if (!di && !dj) continue; const ni = ci + di, nj = cj + dj; if (!ok(ni, nj)) continue; if (di && dj && (!ok(ci + di, cj) || !ok(ci, cj + dj))) continue;
        const nx = nj * W + ni, ng = gc0 + (di && dj ? 1.4142 : 1); if (N.cl[nx] === st) continue; if (N.st[nx] !== st || ng < N.g[nx]) { N.st[nx] = st; N.g[nx] = ng; N.fr[nx] = cur; push(nx, ng + hh(nx)); } } }
    if (!found) return null; const pts = []; for (let k = t0; k >= 0; k = N.fr[k]) pts.push([N.x0 + (k % W + 0.5) * c, N.z0 + (((k / W) | 0) + 0.5) * c]); pts.reverse();
    // keep only the corners: drop a point when the one after it can be seen from the one before
    const out = []; let a = 0; while (a < pts.length - 1) { let bst = a + 1; for (let k = Math.min(pts.length - 1, a + 40); k > a + 1; k--) if (this.clearLine(pts[a][0], pts[a][1], pts[k][0], pts[k][1], 0.3)) { bst = k; break; } out.push(pts[bst]); a = bst; }
    return out;
  }
}
module.exports = { Terrain, inOld, WB };
