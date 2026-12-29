'use strict';
// 4. 사냥터마다 막는 물건이 얼마나 많은가: 덩어리 수, 좁은 틈, 막다른 주머니, 트인 넓이.   세는 법은 README "사냥터의 막는 물건"
const R = require('./rules'), { place } = require('./world'), { centroid } = require('./geom');
const B = R.B, N = R.N, M = 80;          // 사냥터 둘레로 40 m 더 본다
const BIG = 1600;                        // 400 m2 (칸 수) 보다 크면 덩어리가 아니라 지형이다

// 이어진 칸마다 번호. eight: 모서리만 닿아도 이어진 것. 돌려주는 것: 번호판, 번호마다 칸 수
function label(on, W, H, eight) {
  const L = new Int32Array(W * H), area = [0], st = []; let n = 0;
  for (let s = 0; s < L.length; s++) { if (!on[s] || L[s]) continue; L[s] = ++n; st.push(s); let a = 0;
    while (st.length) { const c = st.pop(), x = c % W, y = (c - x) / W; a++; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!(dx || dy) || (!eight && dx && dy)) continue; const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= W || Y >= H) continue; const q = Y * W + X; if (on[q] && !L[q]) { L[q] = n; st.push(q); } } }
    area.push(a); }
  return { L, area, n };
}
// 칸 가운데에서 가장 가까운 src 칸의 테두리까지 (칸 단위). want 가 있으면 그 칸만 잰다. cap 보다 멀면 cap
function far(src, W, H, cap, want) {
  const V = new Float32Array(W * H), D = new Float32Array(W * H), top = Math.min(cap, W + H);
  for (let x = 0; x < W; x++) { let d = 1e6; for (let y = 0, c = x; y < H; y++, c += W) { d = src[c] ? 0 : d + 1; V[c] = d; } d = 1e6; for (let y = H - 1, c = (H - 1) * W + x; y >= 0; y--, c -= W) { d = src[c] ? 0 : d + 1; if (d < V[c]) V[c] = d; } }
  for (let c = 0; c < V.length; c++) V[c] = V[c] ? (V[c] - 0.5) ** 2 : -1;        // -1: src 칸 자신 (바로 위아래와 거리 0 을 가르려고)
  for (let y = 0; y < H; y++) for (let x = 0, c = y * W; x < W; x++, c++) { if (V[c] < 0 || (want && !want[c])) continue; let b = Math.min(V[c], top * top);
    for (let r = 1; (r - 0.5) ** 2 < b; r++) { const e = (r - 0.5) ** 2; if (x >= r) { const v = Math.max(0, V[c - r]) + e; if (v < b) b = v; } if (x + r < W) { const v = Math.max(0, V[c + r]) + e; if (v < b) b = v; } if (x < r && x + r >= W) break; }
    D[c] = Math.sqrt(b); }
  return D;
}

// 사냥터 z 의 둘레 (칸)
function bounds(w) { const out = new Map(); for (const k of Object.keys(w.W.blocks)) { const p = w.cells(k); if (!p) continue; const [bi, bj] = k.split('_').map(Number); for (let j = 0, q = 0; j < N; j++) for (let i = 0; i < N; i++, q += p.ch) { if (p.px[q] & 1) continue; const g = p.px[q + 1]; if (!g) continue; const x = bi * N + i, y = bj * N + j, b = out.get(g); if (!b) out.set(g, [x, y, x, y]); else { if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y; } } } return out; }

function measure(w, z, bb) {
  const X0 = bb[0] - M, Y0 = bb[1] - M, W = bb[2] - bb[0] + 1 + 2 * M, H = bb[3] - bb[1] + 1 + 2 * M, n = W * H, bl = new Uint8Array(n).fill(1), wz = new Uint8Array(n), Z = w.W.zones[z], at = c => [(c % W + X0 + 0.5) / 2, (Math.floor(c / W) + Y0 + 0.5) / 2];
  for (let bj = Math.floor(Y0 / N); bj <= Math.floor((Y0 + H - 1) / N); bj++) for (let bi = Math.floor(X0 / N); bi <= Math.floor((X0 + W - 1) / N); bi++) { const p = w.has(bi, bj) && w.cells(bi + '_' + bj); if (!p) continue;
    for (let y = Math.max(Y0, bj * N); y < Math.min(Y0 + H, bj * N + N); y++) for (let x = Math.max(X0, bi * N); x < Math.min(X0 + W, bi * N + N); x++) { const q = ((y - bj * N) * N + x - bi * N) * p.ch, c = (y - Y0) * W + x - X0; bl[c] = p.px[q] & 1; if (!bl[c] && p.px[q + 1] === z + 1) wz[c] = 1; } }
  let nw = 0; for (let c = 0; c < n; c++) nw += wz[c]; const ha = nw / 4e4;
  // 덩어리: 이 사냥터의 걷는 땅으로만 둘러싸인 막힌 칸 무리
  const { L, area, n: nl } = label(bl, W, H, true), inn = new Uint8Array(nl + 1), oth = new Uint8Array(nl + 1), edge = new Uint8Array(nl + 1);
  for (let y = 0, c = 0; y < H; y++) for (let x = 0; x < W; x++, c++) { const l = L[c]; if (!l) continue; if (!x || !y || x === W - 1 || y === H - 1) { edge[l] = 1; } for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= W || Y >= H) continue; const q = Y * W + X; if (bl[q]) continue; if (wz[q]) inn[l] = 1; else oth[l] = 1; } }
  const isl = l => l > 0 && area[l] <= BIG && inn[l] && !oth[l] && !edge[l]; let lumps = 0, ia = 0, small = 0; for (let l = 1; l <= nl; l++) if (isl(l)) { lumps++; ia += area[l]; if (area[l] < 20) small++; }
  // 덩어리를 이루는 물건: 물건의 자리나 땅에 닿는 조각(깃발 줄의 두 기둥)이 덩어리에 있으면 센다
  const on = (px, pz) => { const x = Math.floor(px * 2) - X0, y = Math.floor(pz * 2) - Y0; if (x < 1 || y < 1 || x >= W - 1 || y >= H - 1) return false; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (isl(L[(y + dy) * W + x + dx])) return true; return false; };
  let objects = 0; for (let bj = Math.floor(Y0 / N); bj <= Math.floor((Y0 + H - 1) / N); bj++) for (let bi = Math.floor(X0 / N); bi <= Math.floor((X0 + W - 1) / N); bi++) if (w.has(bi, bj)) for (const t of w.things(bi + '_' + bj)) { if (t.q.soft && t.q.b !== 'thorns' || !t.q.full.length) continue; if (on(t.x, t.z) || place(t, true).some(P => on(...centroid(P)))) objects++; }
  // 두 막힌 무리 사이의 틈 (칸 테두리에서 테두리까지). 1 m 가 안 되는 틈(0.5 m)은 아무도 못 지나가니 따로
  const best = new Map(); for (let dy = 0; dy < 5; dy++) for (let dx = -4; dx < 5; dx++) { if (!dy && dx <= 0) continue; const d = Math.hypot(Math.max(0, Math.abs(dx) - 1), Math.max(0, dy - 1)) / 2; if (!d || d > 1.6) continue;
    for (let y = 0; y < H - dy; y++) for (let x = Math.max(0, -dx); x < W - Math.max(0, dx); x++) { const c = y * W + x, e = c + dy * W + dx, a = L[c], b = L[e]; if (!a || !b || a === b || !inn[a] || !inn[b]) continue; const k = Math.min(a, b) * (nl + 1) + Math.max(a, b), v = best.get(k); if (!v || d < v[0]) best.set(k, [d, c, e]); } }
  const gaps = [], q = { gaps: 0, gapsWall: 0, shut: 0, slits: 0 }; for (const [k, [d, c, e]] of best) { const a = isl(Math.floor(k / (nl + 1))), b = isl(k % (nl + 1)); if (!a && !b) continue; if (d < 0.6) { q.slits++; continue; } if (a && b) q.gaps++; else q.gapsWall++; if (d < 1.5) q.shut++; const [x1, z1] = at(c), [x2, z2] = at(e); gaps.push({ x: (x1 + x2) / 2, z: (z1 + z2) / 2, m: d, wall: !(a && b) }); }
  // 트인 넓이
  const D = far(bl, W, H, 400, wz); let f3 = 0, top = 0, tc = 0; for (let c = 0; c < n; c++) if (wz[c]) { if (D[c] >= 6) f3++; if (D[c] > top) { top = D[c]; tc = c; } }
  // 막다른 주머니: 폭 1.6 m 인 몸이 들어가 설 수는 있는데, 넓은 땅에서 걸어서는 못 들어가거나 못 나오는 자리. 0.25 m 눈금
  const W2 = W * 2, H2 = H * 2, up = new Uint8Array(W2 * H2); for (let y = 0, c = 0; y < H2; y++) for (let x = 0; x < W2; x++, c++) up[c] = bl[(y >> 1) * W + (x >> 1)];
  const du = far(up, W2, H2, 5), E = new Uint8Array(up.length); for (let c = 0; c < E.length; c++) E[c] = !up[c] && du[c] >= 3 ? 1 : 0;
  const e = label(E, W2, H2), main = new Uint8Array(e.n + 1); let bg = 0; for (let l = 1; l <= e.n; l++) { if (e.area[l] >= 16000) main[l] = 1; if (e.area[l] > e.area[bg]) bg = l; } main[bg] = 1; for (let x = 0; x < W2; x++) { main[e.L[x]] = 1; main[e.L[(H2 - 1) * W2 + x]] = 1; } for (let y = 0; y < H2; y++) { main[e.L[y * W2]] = 1; main[e.L[y * W2 + W2 - 1]] = 1; } main[0] = 0;
  const mc = new Uint8Array(up.length); for (let c = 0; c < mc.length; c++) mc[c] = main[e.L[c]]; const dm = far(mc, W2, H2, 5), reach = new Uint8Array(n), has = new Uint8Array(n); for (let c = 0; c < up.length; c++) { if (up[c]) continue; const o = ((Math.floor(c / W2)) >> 1) * W + ((c % W2) >> 1); if (dm[c] <= 3.2) reach[o] = 1; if (E[c] && !mc[c]) has[o] = 1; }
  const left = new Uint8Array(n), open = new Uint8Array(n); for (let c = 0; c < n; c++) { left[c] = wz[c] && !reach[c] ? 1 : 0; open[c] = bl[c] ? 0 : 1; }
  const ll = label(left, W, H), lw = label(open, W, H); let mw = 1; for (let l = 1; l <= lw.n; l++) if (lw.area[l] > lw.area[mw]) mw = l; const room = new Uint8Array(ll.n + 1), seal = new Uint8Array(ll.n + 1), sx = new Float64Array(ll.n + 1), sz = new Float64Array(ll.n + 1), sealed = new Set();
  for (let c = 0; c < n; c++) { const shut = wz[c] && lw.L[c] !== mw && lw.area[lw.L[c]] < 4000; if (shut) sealed.add(lw.L[c]); const l = ll.L[c]; if (!l) continue; if (has[c]) room[l] = 1; if (shut) seal[l] = 1; const p = at(c); sx[l] += p[0]; sz[l] += p[1]; }
  const pockets = []; for (let l = 1; l <= ll.n; l++) if (room[l] && !seal[l]) pockets.push({ x: sx[l] / ll.area[l], z: sz[l] / ll.area[l], m2: ll.area[l] / 4 });
  return { zone: z, name: Z.n, th: Z.th || '', lv: Z.lv, ha, lumps, lumpsHa: lumps / ha, small, objects, objectsHa: objects / ha, share: 100 * ia / (nw + ia), ...q, gapsHa: (q.gaps + q.gapsWall) / ha, pockets: pockets.length, pocketM2: pockets.reduce((s, p) => s + p.m2, 0), sealed: sealed.size, free3: 100 * f3 / nw, circle: top / 2, circleAt: at(tc), spots: { gaps, pockets } };
}
// 정한 한도를 넘은 것. 분위기가 숲인 곳은 나무가 더 서도 된다
const limits = f => R.WOODS.test(f.th) ? R.FOREST : R.FIELD;
function over(f) { const m = limits(f), out = []; if (f.lumpsHa > m.lumps) out.push('덩어리'); if (f.gaps + f.gapsWall > m.gaps) out.push('좁은 틈'); if (f.free3 < m.open) out.push('트인 땅'); return out; }
// 고른 블록에 땅이 있는 사냥터를 모두 잰다 (사냥터는 언제나 통째로)
function density(w, sel) { const S = new Set(sel), on = (b) => { for (const k of S) { const [i, j] = k.split('_').map(Number); if (b[0] < i * N + N && b[2] >= i * N && b[1] < j * N + N && b[3] >= j * N) return true; } return false; }, bb = bounds(w), out = []; w.W.zones.forEach((Z, z) => { const b = bb.get(z + 1); if (Z.k === 0 && b && on(b)) out.push(measure(w, z, b)); }); return out; }

module.exports = { density, over, limits, measure, bounds, label, far };
