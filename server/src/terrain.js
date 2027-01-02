'use strict';
// The world's ground as the client walks it, for the server's monsters: what is blocked (walls, rocks, water), which zone a
// spot belongs to, a straight line of sight, and a path round obstacles. Ported from rpg/index.html (cellB / blocked /
// cellBD / clearLine / wPath + findPath). Two sources, as in the client:
//   - the old town's own grid (town/grid.png, 0.25 m cells; the world's roads cut through its edge: world.old.cut), only while world.json names it ("old")
//   - the streamed world blocks everywhere else (world/d_<i>_<j>.png, 256 m at 0.5 m: red bit 0 = blocked, bit 1 = paved,
//     green = zone number). Blocks are read when first needed (index.js reads them all, one by one, right after the start)
//     and all are kept: hunters spread over the world stand on more of them than the 96 there used to be room for, and reading them again and again held everybody up. A block has at most 22
//     different pairs of red and green, so half a byte a cell names its pair: the whole world takes less room than those 96 did.
const fs = require('fs'), path = require('path');
const { readPng } = require('./png'), { REGION, world } = require('./region');
const WB = 256, C45 = Math.SQRT1_2, NW = 520;
const at = (b, k) => b.w ? b.P[k] : (b.P[k >> 1] >> ((k & 1) << 2)) & 15;   // which of the block's pairs a cell has
const PROBE = [0, 0, 1, 0, -1, 0, 0, 1, 0, -1, 0.7, 0.7, -0.7, 0.7, 0.7, -0.7, -0.7, -0.7];
const inOld = (x, z, m) => { const X = (x + z) * C45, Z = (z - x) * C45; return X > -182 + m && X < 179.2 - m && Z > -165.2 + m && Z < 173.6 - m; };

const LOCK_TOWNS = ['오르덴 성', '베스카 마을', '타른 전초기지'];
class Terrain {
  constructor(root, lockLv) {
    this.root = root || path.join(__dirname, '../../rpg');
    this.world = world(path.join(this.root, 'world/world.json'));
    this.old = !!this.world.old; this.town = this.old ? JSON.parse(fs.readFileSync(path.join(this.root, 'town/town.json'), 'utf8')) : {};   /* a world that names no old town is blocks all over: nothing under town/ is read */
    this.blk = new Map(); this.lb = null; this.lbi = this.lbj = NaN; this.setLock(lockLv === undefined ? require('./config').ZONE_LOCK_LV : lockLv);
    this.nav = null; this.GM = this.GRID = null; if (!this.old) return;
    const GM = this.GM = this.town.grid, g = readPng(fs.readFileSync(path.join(this.root, 'town/grid.png'))), G = this.GRID = new Uint8Array(g.w * g.h);
    for (let i = 0; i < G.length; i++) G[i] = g.px[i * g.ch] > 127 ? 1 : 0;
    // the world's roads leave the old town through its grid (as the client does at load)
    for (const pl of this.world.old.cut) for (let i = 0; i + 1 < pl.length; i++) { const [ax, az] = pl[i], [bx, bz] = pl[i + 1], n = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.2);
      for (let q = 0; q <= n; q++) { const x = ax + (bx - ax) * q / n, z = az + (bz - az) * q / n; if (!inOld(x, z, -2)) continue; const ci = Math.floor((x - GM.Xmin) / GM.CELLM), cj = Math.floor((z - GM.Zmin) / GM.CELLM), R = 12;
        for (let dj = -R; dj <= R; dj++) for (let di = -R; di <= R; di++) if (di * di + dj * dj <= R * R && ci + di >= 0 && cj + dj >= 0 && ci + di < GM.GW && cj + dj < GM.GH) G[(cj + dj) * GM.GW + ci + di] = 0; } }
  }
  // where one arrives in the first town, and where a new hero first stands and a fallen one wakes up ("s" of that town). The page reads the same: startAt
  home() { const t = (this.world.towns || [])[0]; return t ? t.a || t.p : [0, 0]; }
  start() { const t = (this.world.towns || [])[0]; return t && t.s || this.home(); }
  // one world block's red/green data (null where the world has no block): P: which pair a cell has, R and G: the pairs
  block(bi, bj) {
    if (bi === this.lbi && bj === this.lbj) return this.lb;   /* the same block as a moment ago */
    const key = bi * 4096 + bj; let b = this.blk.get(key);
    if (b === undefined) { const k2 = bi + '_' + bj; b = null; if (!this.world.blocks[k2]) return null; try { b = this.read(k2); } catch (e) { console.error('[terrain]', k2, e.message); } this.blk.set(key, b); }
    this.lbi = bi; this.lbj = bj; return this.lb = b;
  }
  read(k2) { const p = readPng(fs.readFileSync(path.join(this.root, `world/d_${REGION.file(this.world, k2)}.png`))), px = p.px, c = p.ch, R = [], G = [], id = new Int16Array(65536).fill(-1), A = new Uint8Array(262144);
    for (let i = 0, o = 0; i < 262144; i++, o += c) { const v = px[o] << 8 | px[o + 1]; let n = id[v]; if (n < 0) { if (R.length > 255) throw new Error('too many kinds of ground'); n = id[v] = R.length; R.push(px[o]); G.push(px[o + 1]); } A[i] = n; }
    const reg = this.world.blocks[k2][2], H = reg && reg.reg && this.world.reg[reg.reg]; if (H) REGION.zones(H, G, reg.mix);   /* a region's own zone numbers → the world's */
    if (R.length > 16) return { w: 1, P: A, R, G }; const P = new Uint8Array(131072); for (let i = 0; i < 131072; i++) P[i] = A[i * 2] | A[i * 2 + 1] << 4; return { w: 0, P, R, G }; }
  // reads one block that is not here yet; false when all are (index.js calls it between two ticks until then)
  warm() { for (const k2 in this.world.blocks) { const [i, j] = k2.split('_').map(Number); if (!this.blk.has(i * 4096 + j)) { this.block(i, j); return true; } } return false; }
  // [block, index] of a 0.5 m world cell, or null
  cell(x, z) { const bi = Math.floor(x / WB), bj = Math.floor(z / WB), b = this.block(bi, bj); if (!b) return null; return [b, (((z - bj * WB) * 2) | 0) * 512 + (((x - bi * WB) * 2) | 0)]; }
  // the ground of a town that is gone (world.was): a place kept there before it went means the first town now. As the page: inWas
  inWas(x, z) { const w = this.world.was && this.world.was.rect; if (!w) return false; const X = (x + z) * C45, Z = (z - x) * C45; return X > w[0] && X < w[1] && Z > w[2] && Z < w[3]; }
  // does a place kept under another map number still count? Only one from just before, where that map had the same land ("was" says what of it went)
  keeps(map, x, z) { const v = this.world.mapv | 0; return (map | 0) === v || !!this.world.was && (map | 0) === v - 1 && !this.inWas(x, z); }
  /* is there anything to stand on here, or within r metres? Nothing where a land has been closed again: whoever was last seen in it starts in the first town */
  ground(x, z, r = 3) { for (let d = 0; d <= r; d += 0.5) for (let k = d ? 16 : 1; k--;) if (!this.cellB(x + Math.cos(k * Math.PI / 8) * d, z + Math.sin(k * Math.PI / 8) * d)) return true; return false; }
  /* the nearest place within r metres of (x, z) where one can stand and walk off: null where there is none. A nook shut in by rocks does not count (the blessed scroll's landing: live.js spotAt) */
  stand(x, z, r) { for (let d = 0; d <= r; d++) for (let n = d ? Math.ceil(d * 6.3) : 1, k = 0; k < n; k++) { const a = x + Math.cos(k / n * 2 * Math.PI) * d, b = z + Math.sin(k / n * 2 * Math.PI) * d; if (!this.blocked(a, b, 0.4) && this.roomy(a, b)) return [Math.round(a * 100) / 100, Math.round(b * 100) / 100]; } return null; }
  roomy(x, z, n = 700) { const i0 = Math.floor(x * 2), j0 = Math.floor(z * 2), seen = new Set(['0_0']), q = [[0, 0]]; while (q.length && seen.size < n) { const [i, j] = q.pop(); for (const [u, v] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) { const k = u + '_' + v; if (!seen.has(k) && !this.cellBD((i0 + u + 0.5) / 2, (j0 + v + 0.5) / 2)) { seen.add(k); q.push([u, v]); } } } return seen.size >= n; }
  /* a dungeon room kept by a boss: nobody is set down in it */
  lair(x, z) { const Z = this.zoneAt(x, z); return !!Z && Z.k === 4 && (this.world.bosses || []).some(b => this.zoneAt(b[1], b[2]) === Z); }
  inOld(x, z, m) { return this.old && inOld(x, z, m || 0); }
  wBlocked(x, z) { const bi = Math.floor(x / WB), bj = Math.floor(z / WB), b = this.block(bi, bj); return !b || (b.R[at(b, (((z - bj * WB) * 2) | 0) * 512 + (((x - bi * WB) * 2) | 0))] & 1) === 1; }
  solid(x, z) { const bi = Math.floor(x / WB), bj = Math.floor(z / WB), b = this.block(bi, bj); return !!b && (b.R[at(b, (((z - bj * WB) * 2) | 0) * 512 + (((x - bi * WB) * 2) | 0))] & 1) === 1; }   /* as wBlocked, but where the world has no block nothing stands */
  cellB(x, z) { if (!this.old || !inOld(x, z, 7)) return this.wBlocked(x, z); const GM = this.GM, c = GM.CELLM, i = Math.floor((x - GM.Xmin) / c), j = Math.floor((z - GM.Zmin) / c); return i < 0 || j < 0 || i >= GM.GW || j >= GM.GH || !!this.GRID[j * GM.GW + i]; }
  blocked(x, z, r) { for (let k = 0; k < 18; k += 2) if (this.cellB(x + PROBE[k] * r, z + PROBE[k + 1] * r)) return true; return false; }
  // ---- closed at release: hunting grounds and dungeon floors of the lock level and above, and the towns that lie inside them (the game draws the same line: zLock)
  setLock(lv) { this.lockLv = lv > 0 ? lv : 0; for (const z of this.world.zones) z.lk = this.lockLv > 0 && ((z.k === 0 || z.k === 4) && z.lv >= this.lockLv || LOCK_TOWNS.includes(z.n)) ? 1 : 0; }
  locked(x, z) { if (!this.lockLv || this.inOld(x, z, 0)) return false; const zn = this.zoneAt(x, z); return !!(zn && zn.lk); }
  zoneAt(x, z) { const c = this.cell(x, z); return c ? this.world.zones[c[0].G[at(c[0], c[1])] - 1] || null : null; }
  red(x, z) { const c = this.cell(x, z); return c ? c[0].R[at(c[0], c[1])] : -1; }
  // can one walk from a to b over open ground within a short way round (a 0.25 m lattice, side steps only, 1.5 m either side)?
  // a straight line that clips a corner still counts; a wall with no way round does not
  reach(ax, az, bx, bz) { if (this.clearLine(ax, az, bx, bz, 0)) return true; const S = 0.25, M = 1.5, x0 = Math.min(ax, bx) - M, z0 = Math.min(az, bz) - M, W = Math.ceil((Math.abs(bx - ax) + 2 * M) / S) + 1, H = Math.ceil((Math.abs(bz - az) + 2 * M) / S) + 1;
    if (W * H > 9000) return false; const seen = new Uint8Array(W * H), at = (x, z) => Math.round((z - z0) / S) * W + Math.round((x - x0) / S), goal = at(bx, bz), q = [at(ax, az)]; seen[q[0]] = 1;
    while (q.length) { const c = q.pop(); if (c === goal) return true; const i = c % W, j = (c / W) | 0;
      for (const [u, v] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]]) { if (u < 0 || v < 0 || u >= W || v >= H) continue; const e = v * W + u; if (seen[e]) continue; seen[e] = 1; if (e !== goal && this.cellB(x0 + u * S, z0 + v * S)) continue; q.push(e); } }
    return false; }
  // may a big one at a get at one at b? The way is as wide as a walker (0.3) where it stands and narrows to nothing at b, so somebody close against a wall is not hidden by that wall
  sight(ax, az, bx, bz) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / 0.2); for (let k = 1; k <= n; k++) { const t = k / n; if (this.blocked(ax + (bx - ax) * t, az + (bz - az) * t, 0.3 * (1 - t))) return false; } return true; }
  clearLine(ax, az, bx, bz, r) { const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / 0.2); for (let k = 1; k <= n; k++) { const t = k / n; if (this.blocked(ax + (bx - ax) * t, az + (bz - az) * t, r == null ? 0.3 : r)) return false; } return true; }
  // a cell for the path grid: blocked, or within 0.3 m of something blocked
  cellBD(x, z) { if (this.old && inOld(x, z, 6.5)) return this.cellB(x, z) || this.cellB(x - 0.3, z) || this.cellB(x + 0.3, z) || this.cellB(x, z - 0.3) || this.cellB(x, z + 0.3) ? 1 : 0;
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
