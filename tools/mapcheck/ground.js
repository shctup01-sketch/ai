'use strict';
// 2. 충돌: 보이는데 지나가지는 칸, 안 보이는데 막힌 칸.   3. 입구에서 걸어서 닿지 않는 빈 땅
const G = require('./geom'), R = require('./rules'), { place, covers, inOld, must } = require('./world');
const B = R.B, N = R.N;
// 칸의 표시
const F = { SOLID: 1, NEAR: 2, TREE: 4, PIC: 8, SOFT: 16, FEET: 32, CLIFF: 64 };

// 서로 이어진 블록 무리 (대륙, 던전 한 층, 시장)
function pieces(w) { const left = new Set(Object.keys(w.W.blocks)), out = []; for (const k of Object.keys(w.W.blocks)) { if (!left.delete(k)) continue; const p = [k]; for (const q of p) { const [i, j] = q.split('_').map(Number); for (const n of [`${i + 1}_${j}`, `${i - 1}_${j}`, `${i}_${j + 1}`, `${i}_${j - 1}`]) if (left.delete(n)) p.push(n); } out.push(p); } return out; }
const box = ks => { const a = ks.map(k => k.split('_').map(Number)), i = a.map(q => q[0]), j = a.map(q => q[1]); return [Math.min(...i), Math.min(...j), Math.max(...i), Math.max(...j)]; };

// 블록 무리를 한 장으로 이어 붙인 판
class Board {
  constructor(w, ks, rgb) {
    const [i0, j0, i1, j1] = box(ks); this.i0 = i0; this.j0 = j0; this.W = (i1 - i0 + 1) * N; this.H = (j1 - j0 + 1) * N; this.x0 = i0 * B; this.z0 = j0 * B; const n = this.W * this.H; this.n = n;
    this.r = new Uint8Array(n).fill(255); this.g = new Uint8Array(n); this.m = new Uint8Array(n); this.rgb = new Map(); this.ks = new Set(ks);     // r = 255: 블록이 없다
    for (const k of ks) { const p = w.cells(k); if (!p) continue; const [bi, bj] = k.split('_').map(Number), ox = (bi - i0) * N, oz = (bj - j0) * N, c = p.ch; for (let j = 0; j < N; j++) for (let i = 0, o = (oz + j) * this.W + ox, q = j * N * c; i < N; i++, o++, q += c) { this.r[o] = p.px[q]; this.g[o] = p.px[q + 1]; this.m[o] = p.px[q + 2]; } if (rgb) { const v = w.rgb(k); if (v) this.rgb.set(k, v); } }
  }
  cell(x, z) { const i = Math.floor((x - this.x0) * 2), j = Math.floor((z - this.z0) * 2); return i < 0 || j < 0 || i >= this.W || j >= this.H ? -1 : j * this.W + i; }
  pos(c) { return [this.x0 + (c % this.W + 0.5) / 2, this.z0 + (Math.floor(c / this.W) + 0.5) / 2]; }
  shut(c) { return c < 0 || (this.r[c] & 1) === 1; }
  color(c, ch) { const i = c % this.W, j = (c / this.W) | 0, v = this.rgb.get(`${this.i0 + (i >> 9)}_${this.j0 + (j >> 9)}`); return v ? v[((j & 511) * N + (i & 511)) * 3 + ch] : -1; }
  lum(c) { const a = this.color(c, 0); return a < 0 ? -1 : 0.299 * a + 0.587 * this.color(c, 1) + 0.114 * this.color(c, 2); }
}

// ---- 걷기. 몸이 설 수 있는 곳은 네 칸이 모두 열린 모서리이고, 여덟 방향으로 이어진다 (게임의 blocked(x, z, 0.3) 과 같다)
function walk(w, b, seeds) {
  const W = b.W + 1, H = b.H + 1, V = new Uint8Array(W * H), town = w.town && b.i0 <= 0 && b.j0 <= 0 && b.x0 + b.W / 2 > 0 ? w.town : null;     // 0 못 섬, 1 설 수 있음, 2 걸어서 닿음
  for (let j = 1; j < H - 1; j++) for (let i = 1, v = j * W + 1, c = (j - 1) * b.W; i < W - 1; i++, v++, c++) if (!((b.r[c] | b.r[c + 1] | b.r[c + b.W] | b.r[c + b.W + 1]) & 1)) V[v] = 1;
  const at = v => [b.x0 + (v % W) / 2, b.z0 + Math.floor(v / W) / 2];
  const PR = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [.7, .7], [-.7, .7], [.7, -.7], [-.7, -.7]];
  if (town) for (let z = -260; z <= 260; z += 0.5) for (let x = -260; x <= 260; x += 0.5) { if (!inOld(x, z, 5)) continue; const v = Math.round((z - b.z0) * 2) * W + Math.round((x - b.x0) * 2); V[v] = PR.some(p => { const X = x + p[0] * R.BODY, Z = z + p[1] * R.BODY; return inOld(X, Z, 7) ? w.oldBlocked(X, Z) : b.shut(b.cell(X, Z)); }) ? 0 : 1; }
  let st = new Int32Array(1 << 16), n = 0; const D = [1, -1, W, -W, W + 1, W - 1, -W + 1, -W - 1], push = v => { if (n === st.length) { const t = new Int32Array(n * 2); t.set(st); st = t; } st[n++] = v; };
  const fill = (v, mark, each) => { V[v] = mark; push(v); let c = 0; while (n) { const q = st[--n]; c++; if (each) each(q); for (const d of D) if (V[q + d] === 1) { V[q + d] = mark; push(q + d); } } return c; };
  const near = (x, z, r, want) => { const ci = Math.round((x - b.x0) * 2), cj = Math.round((z - b.z0) * 2), k = Math.ceil(r * 2); let best = -1, bd = r + 1e-6; for (let j = -k; j <= k; j++) for (let i = -k; i <= k; i++) { const I = ci + i, J = cj + j; if (I < 0 || J < 0 || I >= W || J >= H) continue; const v = J * W + I, d = Math.hypot(b.x0 + I / 2 - x, b.z0 + J / 2 - z); if (V[v] >= want && d <= bd) { bd = d; best = v; } } return best; };
  const stuck = [], ins = [];
  for (const s of seeds) { const c = b.cell(s.x, s.z); if (c < 0 || b.r[c] === 255) continue; ins.push(s); const v = near(s.x, s.z, 3, 1), bad = PR.some(p => { const X = s.x + p[0] * R.BODY, Z = s.z + p[1] * R.BODY; return town && inOld(X, Z, 7) ? w.oldBlocked(X, Z) : b.shut(b.cell(X, Z)); }); if (v < 0 || bad) stuck.push({ ...s, far: v < 0 }); if (v >= 0 && V[v] === 1) fill(v, 2); }
  return { V, W, H, at, near, fill, stuck, ins, reached(c) { const v = ((c / b.W) | 0) * W + c % b.W; return V[v] === 2 || V[v + 1] === 2 || V[v + W] === 2 || V[v + W + 1] === 2; }, stands(x, z) { for (const p of PR) if (b.shut(b.cell(x + p[0] * R.BODY, z + p[1] * R.BODY))) return false; return true; } };
}

function pockets(b, wk, inside, dark) {
  const list = []; let small = 0, smallN = 0, hidden = 0, free = 0;
  for (let v = 0; v < wk.V.length; v++) { if (wk.V[v] === 2) free++; if (wk.V[v] !== 1) continue; let sx = 0, sz = 0, L = [], i0 = 1e9, i1 = -1, j0 = 1e9, j1 = -1, a = 0; const n = wk.fill(v, 3, q => { const i = q % wk.W, j = (q / wk.W) | 0; sx += i; sz += j; i0 = Math.min(i0, i); i1 = Math.max(i1, i); j0 = Math.min(j0, j); j1 = Math.max(j1, j); if ((a++ < 3000 || (a & 7) === 0) && L.length < 6000) L.push(q); });
    const mx = sx / n, mz = sz / n; let c = L[0], bd = 1e18; for (const q of L) { const d = (q % wk.W - mx) ** 2 + (((q / wk.W) | 0) - mz) ** 2; if (d < bd) { bd = d; c = q; } } const [x, z] = wk.at(c); if (!inside(x, z)) continue;
    if (dark) { const l = L.map(q => b.lum(b.cell(...wk.at(q)))).filter(q => q >= 0).sort((p, q) => p - q); if (l.length && l[l.length >> 1] < dark * R.DARK) { hidden += n; continue; } }
    if (n < R.POCKET) { small++; smallN += n; } else list.push({ kind: 'pocket', x, z, n, m2: n / 4, w: Math.max(i1 - i0, j1 - j0) / 2, cells: L.map(q => b.cell(...wk.at(q))) }); }
  return { list, small, smallN, hidden, free };
}

// 다각형에서 m 미터 안에 가운데가 드는 칸마다 부른다
function raster(b, P, m, fn) { let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (const a of P) { x0 = Math.min(x0, a[0]); x1 = Math.max(x1, a[0]); z0 = Math.min(z0, a[1]); z1 = Math.max(z1, a[1]); }
  const i0 = Math.max(0, Math.floor((x0 - m - b.x0) * 2)), i1 = Math.min(b.W - 1, Math.floor((x1 + m - b.x0) * 2)), j0 = Math.max(0, Math.floor((z0 - m - b.z0) * 2)), j1 = Math.min(b.H - 1, Math.floor((z1 + m - b.z0) * 2)), E = P.map((a, i) => { const q = P[(i + 1) % P.length], l = Math.hypot(q[0] - a[0], q[1] - a[1]) || 1; return [a[0], a[1], (q[1] - a[1]) / l, -(q[0] - a[0]) / l]; });
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const x = b.x0 + (i + 0.5) / 2, z = b.z0 + (j + 0.5) / 2; let d = -Infinity; for (const e of E) { const q = (x - e[0]) * e[2] + (z - e[1]) * e[3]; if (q > d) d = q; if (d > m) break; } if (d <= m) fn(j * b.W + i, d, x, z); } }     // d: 볼록 다각형 밖으로 나온 거리 (안쪽은 음수)

// 가는 볼록 다각형의 한가운데 줄: 긴 쪽 u 를 따라 0.25 m 마다, 그 자리 폭의 가운데 점 (양 끝 0.4 m 는 뺀다)
function spine(p, u) { const a = p.map(q => [q[0] * u[0] + q[1] * u[1], q[1] * u[0] - q[0] * u[1]]), s0 = Math.min(...a.map(q => q[0])), s1 = Math.max(...a.map(q => q[0])), mid = (s0 + s1) / 2, m = Math.floor(Math.max(0, (s1 - s0) / 2 - 0.4) / 0.25), out = [];
  for (let q = -m; q <= m; q++) { const s = mid + q * 0.25; let lo = Infinity, hi = -Infinity; for (let i = 0; i < a.length; i++) { const c = a[i], d = a[(i + 1) % a.length]; if (Math.min(c[0], d[0]) > s || Math.max(c[0], d[0]) < s) continue; const f = Math.abs(d[0] - c[0]) < 1e-9 ? 0 : (s - c[0]) / (d[0] - c[0]), v = c[1] + (d[1] - c[1]) * f; lo = Math.min(lo, v, f ? v : c[1]); hi = Math.max(hi, v); } if (hi < lo) continue; const v = (lo + hi) / 2; out.push([s * u[0] - v * u[1], s * u[1] + v * u[0]]); } return out; }

// 걸어온 사람의 가운데가 물건 속(테두리에서 DEEP 안쪽)에 설 수 있나. 가는 물건은 그 위에 서는 자리(stand)로 이미 쟀다
function enters(b, wk, P, bad) { for (const [c, o] of bad) { if (o.stand && wk.reached(c)) return true; const i = c % b.W, j = (c / b.W) | 0; for (const [u, v] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { if (wk.V[(j + v) * wk.W + i + u] !== 2) continue; const x = b.x0 + (i + u) / 2, z = b.z0 + (j + v) / 2; if (P.some(p => G.signedDist(p, x, z) <= -R.DEEP)) return true; } } return false; }

// ---- 보이는데 지나가진다: 막아야 하는 물건의 발자리 안쪽인데 열린 칸
function passable(w, b, wk, things, inside, mouths) {
  const list = [], seen = new Map(), sum = { need: 0, open: 0, reach: 0, objects: 0, badObjects: 0, low: 0, guess: 0, graze: 0, apron: 0, apronObjects: 0 };
  for (const t of things) {
    if (t.q.soft || !t.q.parts.length) continue; if (!inside(t.x, t.z) || (w.town && inOld(t.x, t.z, 7))) continue; if (!must(t.q, t.f)) { sum.low++; continue; }
    const P = place(t), P1 = place(t, false, 1), own = t.q.q === 'box' || t.q.q === 'est', bad = new Map(), all = new Set(); sum.objects++;
    const hit = (c, x, z, extra) => { all.add(c); if (b.shut(c)) return; if (mouths.some(m => Math.hypot(m.x - x, m.z - z) < m.r + 1)) return; const o = bad.get(c) || {}; bad.set(c, { ...o, ...extra }); };
    for (let n = 0; n < P.length; n++) {
      const p = P[n], c = G.centroid(p), thick = -G.signedDist(p, c[0], c[1]) * (t.q.tree ? 0 : 1);
      let any = 0; if (thick >= R.THIN) raster(b, p, -R.IN, (k, d, x, z) => { any = 1; if (own && !covers(w, t, x, z)) return; hit(k, x, z, { size: !G.inPoly(P1[n], x, z) }); });
      if (!any) { // 가는 것(칸 가운데가 하나도 안쪽에 들지 않은 작은 것도): 긴 쪽을 따라 0.25 m 마다, 사람이 그 위에 설 수 있으면 지나가지는 것이다
        let L = 0, u = [1, 0]; for (let i = 0; i < p.length; i++) for (let j = i + 1; j < p.length; j++) { const l = Math.hypot(p[i][0] - p[j][0], p[i][1] - p[j][1]); if (l > L) { L = l; u = [(p[j][0] - p[i][0]) / l, (p[j][1] - p[i][1]) / l]; } }
        for (const [x, z] of spine(p, u)) { if (own && !covers(w, t, x, z)) continue; const k = b.cell(x, z); if (k < 0) continue; if (wk.stands(x, z)) hit(k, x, z, { stand: 1 }); else all.add(k); }
      }
    }
    sum.need += all.size; if (!bad.size) continue; let reach = 0, size = 0; for (const [c, o] of bad) { if (wk.reached(c)) reach++; if (o.size) size++; if (!seen.has(c)) { seen.set(c, 1); sum.open++; if (wk.reached(c)) sum.reach++; } }
    const deep = own || enters(b, wk, P, bad); if (own) sum.guess++; else if (deep) sum.badObjects++; else sum.graze++;
    list.push({ kind: own ? 'walkmaybe' : deep ? 'walkthrough' : 'graze', x: t.x, z: t.z, n: bad.size, of: all.size, reach, why: size > bad.size / 2 ? '그림이 막힌 자리보다 크게 그려짐' : bad.size >= all.size * 0.9 ? '통째로 지나가짐' : '일부가 열림', a: t, cells: [...bad.keys()] });
  }
  return { list, sum };
}
// 땅속에 묻힌 바위 밑동이 앞으로 그려져, 사람이 바위 그림을 밟고 서는 자리
function aprons(w, b, wk, things, inside) { const by = new Map(), seen = new Set(); let n = 0, obj = 0; for (const t of things) { if (!t.q.rock || !t.q.front || !inside(t.x, t.z)) continue; let own = 0; const m = t.q.m, P = place(t, true); if (!m || !P.length) continue; const x0 = t.x + m.x0 * t.f;
    for (let i = 0; i < m.nx; i += 4) { const v = t.q.front[i]; if (v === null || v === undefined) continue; const x = x0 + (i + 0.5) / 8 * t.f; let f = -1e9; for (const p of P) for (let q = 0; q < p.length; q++) { const a = p[q], c = p[(q + 1) % p.length]; if ((a[0] <= x) !== (c[0] <= x)) f = Math.max(f, a[1] + (c[1] - a[1]) * (x - a[0]) / (c[0] - a[0])); } if (f < -1e8) continue; const end = t.z + v * t.f - 0.5; for (let z = f + 0.5; z < end; z += 0.5) { const c = b.cell(x, z); if (c < 0 || b.shut(c) || !wk.reached(c)) continue; own++; if (!seen.has(c)) { seen.add(c); n++; } } }
    if (own > 3) { obj++; const e = by.get(t.q.n) || { b: t.q.b, n: 0, cells: 0 }; e.n++; e.cells += own; by.set(t.q.n, e); } }
  return { cells: n, objects: obj, by: [...by.values()] }; }

// ---- 안 보이는데 막혔다
function invisible(w, b, wk, things, inside, area) {
  const E = new Uint8Array(b.n), old = w.town;
  for (const t of things) { const q = t.q;
    if (!q.soft) { for (const f of t.f === 1 ? [1] : [1, t.f]) { for (const P of place(t, true, f)) raster(b, P, R.SOLID_GAP, (c, d) => { E[c] |= d <= 0.75 ? F.SOLID | F.NEAR : F.NEAR; }); if (q.parts !== q.full) for (const P of place(t, false, f)) raster(b, P, 0.75, c => { E[c] |= F.SOLID | F.NEAR; }); }
      if (q.tree) raster(b, [[t.x + 0.01, t.z], [t.x, t.z + 0.01], [t.x - 0.01, t.z]].reverse(), R.TREE_GAP, c => { E[c] |= F.TREE; }); }
    else if (q.c === 'bush') for (const P of place(t, true)) raster(b, P, 0.75, c => { E[c] |= F.SOFT; });
    if ((!q.flat || q.cliff) && q.m) { const on = q.cliff ? F.CLIFF : F.PIC; const m = q.m, i0 = Math.max(0, Math.floor((t.x + m.x0 * t.f - b.x0) * 2)), j0 = Math.max(0, Math.floor((t.z + m.z0 * t.f - b.z0) * 2)), i1 = Math.min(b.W - 1, Math.floor((t.x + (m.x0 + m.nx / 8) * t.f - b.x0) * 2)), j1 = Math.min(b.H - 1, Math.floor((t.z + (m.z0 + m.nz / 4) * t.f - b.z0) * 2));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const c = j * b.W + i; if (!(E[c] & on) && covers(w, t, b.x0 + (i + 0.5) / 2, b.z0 + (j + 0.5) / 2)) E[c] |= on; } } }
  // 밝기의 기준: 그 층에서 사람이 걷는 바닥의 가운데 값 (던전)
  const W = b.W, sum = { blocked: 0, seen: 0, terrain: 0, gap: 0, none: 0, black: 0, edge: 0 }, S = new Uint8Array(b.n), fluid = m => m === 7 || m === 8;       // S: 1 아무것도 없음, 2 물건 사이 틈, 3 바위 땅, 4 검은 바닥을 걷는다, 5 티 안 나는 산 가장자리
  const dark = area.dark, skip = c => { if (!old) return false; const [x, z] = b.pos(c); return Math.abs(x) < 262 && Math.abs(z) < 262 && inOld(x, z, 7); };
  for (let c = 0; c < b.n; c++) {
    if (b.r[c] === 255) continue;
    if (!(b.r[c] & 1)) { if (dark && !(E[c] & (F.PIC | F.SOLID)) && wk.reached(c)) { const l = b.lum(c); if (l >= 0 && l < dark * R.BLACK) S[c] = 4; } continue; }
    if (skip(c)) continue; sum.blocked++; if (E[c] & F.SOLID) { sum.seen++; continue; }
    const i = c % W, j = (c / W) | 0; let ok = fluid(b.m[c]) || b.g[c] === 0;
    if (!ok) for (let v = -2; v <= 2 && !ok; v++) for (let u = -2; u <= 2; u++) { const I = i + u, J = j + v; if (I < 0 || J < 0 || I >= W || J >= b.H) continue; const q = J * W + I; if (b.r[q] !== 255 && fluid(b.m[q])) { ok = true; break; } }
    if (!ok && area.kind === 'market') { ok = b.m[c] !== 19 && b.m[c] !== 5; for (let v = -2; v <= 2 && !ok; v++) for (let u = -2; u <= 2; u++) { const I = i + u, J = j + v; if (I < 0 || J < 0 || I >= W || J >= b.H) continue; const m = b.m[J * W + I]; if (m !== 19 && m !== 5) { ok = true; break; } } }
    if (!ok && dark) { const l = b.lum(c); ok = l >= 0 && l < dark * R.DARK; }
    if (!ok && area.kind === 'land') { const z = w.W.zones[b.g[c] - 1]; ok = !!z && z.k === 3; }
    if (ok) { sum.terrain++; S[c] = 6; continue; }
    S[c] = E[c] & (F.NEAR | F.TREE | F.PIC | F.SOFT) ? 2 : area.kind === 'land' && b.m[c] === 3 ? 3 : 1;
  }
  // 바위 땅의 큰 덩어리는 산이다. 작으면 벼랑 그림이 덮은 칸은 보이는 바위이고, 나머지는 안 보이는 벽
  const st = []; for (let c = 0; c < b.n; c++) if (S[c] === 3) { const L = [c]; S[c] = 7; let edge = false; for (let q = 0; q < L.length; q++) { const k = L[q], i = k % W; for (const d of [-1, 1, -W, W, -W - 1, -W + 1, W - 1, W + 1]) { const o = k + d; if (o < 0 || o >= b.n || Math.abs(o % W - i) > 1) { edge = true; continue; } if (b.r[o] === 255 || (S[o] === 6 && (b.g[o] === 0 || (w.W.zones[b.g[o] - 1] || {}).k === 3))) edge = true; if (S[o] === 3) { S[o] = 7; L.push(o); } } } const big = L.length > R.TERRAIN || (edge && L.length > 400); if (big) sum.terrain += L.length; for (const k of L) if (big) S[k] = 6; else if (E[k] & F.CLIFF) { S[k] = 0; sum.seen++; } else S[k] = 1; }
  // 산 가장자리인데 바닥 빛깔이 안쪽과 같아 막힌 줄 모르는 칸
  if (area.kind === 'land' && b.rgb.size) for (let c = 0; c < b.n; c++) { if (S[c] !== 6 || fluid(b.m[c]) || E[c] & (F.PIC | F.TREE | F.NEAR)) continue; let t = false; const i = c % W, j = (c / W) | 0; if (i < 4 || j < 4 || i >= W - 4 || j >= b.H - 4) continue; for (const d of [1, -1, W, -W]) if (!(b.r[c + d] & 1) && b.m[c + d] === b.m[c] && wk.reached(c + d)) { t = true; break; } if (!t || !inside(...b.pos(c))) continue;
    let a = [0, 0, 0, 0], o = [0, 0, 0, 0]; for (let v = -3; v <= 3; v++) for (let u = -3; u <= 3; u++) { const q = c + v * W + u; if (b.r[q] === 255) continue; const s = b.r[q] & 1 ? a : o; for (let h = 0; h < 3; h++) s[h] += b.color(q, h); s[3]++; } if (a[3] && o[3] && Math.hypot(a[0] / a[3] - o[0] / o[3], a[1] / a[3] - o[1] / o[3], a[2] / a[3] - o[2] / o[3]) < R.SAME) S[c] = 5; }
  // 덩어리로 묶는다. 걸어 다니는 땅에 맞닿은 것만 사람이 부딪친다
  const out = { wall: [], gap: [], black: [], edge: [] }, small = { wall: [0, 0], gap: [0, 0], black: [0, 0], edge: [0, 0] }, far = { wall: 0, gap: 0 }, NM = { 1: 'wall', 2: 'gap', 4: 'black', 5: 'edge' };
  for (let c = 0; c < b.n; c++) { const s = S[c]; if (s !== 1 && s !== 2 && s !== 4 && s !== 5) continue; const nm = NM[s], L = [c]; S[c] = 9; let touch = s > 3; for (let q = 0; q < L.length; q++) { const k = L[q], i = k % W; for (const d of [-1, 1, -W, W, -W - 1, -W + 1, W - 1, W + 1]) { const o = k + d; if (o < 0 || o >= b.n || Math.abs(o % W - i) > 1) continue; if (S[o] === s) { S[o] = 9; L.push(o); } if (!touch && !(b.r[o] & 1) && wk.reached(o)) touch = true; } }
    let sx = 0, sz = 0; for (const k of L) { sx += k % W; sz += (k / W) | 0; } sx /= L.length; sz /= L.length; let m = L[0], bd = 1e18; for (const k of L) { const d = (k % W - sx) ** 2 + (((k / W) | 0) - sz) ** 2; if (d < bd) { bd = d; m = k; } } const [x, z] = b.pos(m); if (!inside(x, z)) continue;
    if (nm === 'wall') sum.none += L.length; else if (nm === 'gap') sum.gap += L.length; else sum[nm] += L.length;
    if (!touch) { far[nm] += L.length; continue; } if (L.length < R.PIECE) { small[nm][0]++; small[nm][1] += L.length; continue; } out[nm].push({ kind: nm, x, z, n: L.length, m2: L.length / 4, mat: b.m[m], cells: L.length > 6000 ? L.filter((_, i) => i % Math.ceil(L.length / 6000) === 0) : L }); }
  return { ...out, small, far, sum };
}
function floorLight(b, wk) { const h = new Uint32Array(256); let n = 0; for (let c = 0; c < b.n; c += 3) if (!(b.r[c] & 1) && wk.reached(c)) { const l = b.lum(c); if (l >= 0) { h[Math.round(l)]++; n++; } } let s = 0; for (let i = 0; i < 256; i++) { s += h[i]; if (s * 2 >= n) return n ? i : 0; } return 0; }

module.exports = { pieces, box, Board, walk, pockets, passable, aprons, invisible, floorLight, raster, spine };
