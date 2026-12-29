'use strict';
// 1. 겹침: 땅에 닿는 자리가 서로 파고든 물건 쌍
const G = require('./geom'), R = require('./rules'), { place } = require('./world');
const CELL = 8;
// 벽의 긴 방향과, 겹친 곳이 그 방향의 어디쯤인지 (0 = 가운데, 1 = 끝)
function along(P, c) { let L = 0, u = [1, 0]; const H = G.hull(P.flat()); for (let i = 0; i < H.length; i++) for (let j = i + 1; j < H.length; j++) { const l = Math.hypot(H[i][0] - H[j][0], H[i][1] - H[j][1]); if (l > L) { L = l; u = [(H[j][0] - H[i][0]) / l, (H[j][1] - H[i][1]) / l]; } } const pr = H.map(q => q[0] * u[0] + q[1] * u[1]), a = Math.min(...pr), b = Math.max(...pr); return Math.abs((c[0] * u[0] + c[1] * u[1] - (a + b) / 2) / ((b - a) / 2 || 1)); }

// 땅 자체가 막힌 자리인가: 거기는 물건을 치워도 걸어 들어갈 수 없다
function closed(w, x, z) { const i = Math.floor(x / R.B), j = Math.floor(z / R.B), p = w.has(i, j) && w.cells(i + '_' + j); if (!p) return false; const q = ((Math.floor(z * 2) - j * R.N) * R.N + Math.floor(x * 2) - i * R.N) * p.ch; return (p.px[q] & 1) === 1 && p.px[q + 2] === R.CLOSED; }
function judge(a, b, o, w) { const r = strict(a, b, o); if (r[0] === 'bad' && a.q.plant && b.q.plant && !r[1].includes('두 번') && closed(w, a.x, a.z) && closed(w, b.x, b.z) && closed(w, ...o.at)) return ['thick', '막힌 숲 속에서 ' + r[1]]; return r[0] === 'bad' && a.q.dg && a.q.dg === b.q.dg && !r[1].includes('두 번') ? ['set', '한 묶음 안에서 ' + r[1]] : r; }   // 던전 묶음은 한 장면으로 만들어 잘라 낸 것이다: 벽에 기댄 기둥처럼 일부러 겹친 것이 많으니 사람이 눈으로 본다
function strict(a, b, o) {
  const A = a.q, B = b.q, ta = R.TOL[A.q], tb = R.TOL[B.q], dt = Math.max(ta[0], tb[0]), at = Math.max(ta[1], tb[1]), ratio = o.area / Math.min(A.area * a.f * a.f, B.area * b.f * b.f); o.ratio = ratio;
  if (a.p === b.p && Math.hypot(a.x - b.x, a.z - b.z) < 0.1) return ['bad', '같은 물건이 같은 자리에 두 번'];
  if (o.depth <= dt || (o.area <= at && ratio < 0.5)) return ['ok', '닿기만 함'];
  if (A.rock && B.rock) return ratio > R.ROCK_SUNK ? ['bad', '바위가 바위 속에 반 넘게 묻힘'] : ['lean', '바위끼리 기댐'];
  if ((A.wall && B.join) || (B.wall && A.join)) { const w = A.wall ? a : b, v = w === a ? b : a, rw = o.area / (w.q.area * w.f * w.f); if (!v.q.wall) return rw <= R.WALL_IN ? ['joint', '벽이 탑이나 집에 닿아 끝남'] : ['bad', '벽이 통째로 묻힘']; if (rw <= R.WALL_JOINT) { if (along(place(w), o.at) > 0.5 || along(place(v), o.at) > 0.5) return ['joint', '벽 이음매']; return ['bad', '벽이 벽 가운데를 가로지름']; } return ['bad', '벽이 겹쳐 놓임']; }
  if (A.q === 'est' || B.q === 'est') return ['bad', '파고듦 (어림한 발자리)'];
  return ['bad', '파고듦'];
}

// 오목한 발자리는 세모로 나누어 재므로, 조각끼리 잰 깊이는 세모 하나의 크기를 넘지 못한다: 통째로 묻힌 바위도 얕게 나온다.
// 겹친 곳 전체의 넓이를 가장 긴 길이로 나눈 값(평균 두께)은 볼록한 모양에서 참 깊이를 넘지 않으니, 둘 가운데 큰 쪽을 깊이로 본다
function thick(S, area) { const H = G.hull(S); let L = 0; for (const a of H) for (const b of H) L = Math.max(L, Math.hypot(a[0] - b[0], a[1] - b[1])); return L ? area / L : 0; }

function overlaps(w, blocks, inside) {
  const L = []; for (const k of blocks) for (const t of w.things(k)) if (t.q.parts.length) L.push(t);
  const grid = new Map(), key = (i, j) => i * 100003 + j;
  L.forEach((t, n) => { t.P = t.A = null; const r = t.q.r * t.f; t.g = [Math.floor((t.x - r) / CELL), Math.floor((t.x + r) / CELL), Math.floor((t.z - r) / CELL), Math.floor((t.z + r) / CELL)]; for (let i = t.g[0]; i <= t.g[1]; i++) for (let j = t.g[2]; j <= t.g[3]; j++) { const q = key(i, j); let a = grid.get(q); if (!a) grid.set(q, a = []); a.push(n); } });
  const out = [], count = { bad: 0, thick: 0, set: 0, lean: 0, joint: 0, ok: 0 }; let pairs = 0;
  for (const [q, a] of grid) for (let u = 0; u < a.length; u++) for (let v = u + 1; v < a.length; v++) {
    const s = L[a[u]], t = L[a[v]], i0 = Math.max(s.g[0], t.g[0]), j0 = Math.max(s.g[2], t.g[2]); if (key(i0, j0) !== q) continue;        // 한 쌍은 한 번만
    if (Math.hypot(s.x - t.x, s.z - t.z) >= s.q.r * s.f + t.q.r * t.f) continue;
    const P = s.P || (s.P = place(s)), Q = t.P || (t.P = place(t)); let area = 0, dep = 0, cx = 0, cz = 0; const S = [];
    for (const p of P) for (const r of Q) dep = Math.max(dep, G.depth(p, r)); if (!dep) continue; const U = s.A || (s.A = place(s, 'sep')), V = t.A || (t.A = place(t, 'sep'));      // 깊이는 온전한 조각끼리, 넓이는 포개지지 않게 나눈 조각끼리
    for (const p of U) for (const r of V) { const c = G.clip(p, r), m = c.length > 2 ? G.area(c) : 0; if (m <= 0) continue; const o = G.centroid(c); area += m; cx += o[0] * m; cz += o[1] * m; S.push(...c); }
    if (!area) continue; pairs++; dep = Math.max(dep, thick(S, area));
    const o = { area, depth: dep, at: [cx / area, cz / area] }; if (!inside(o.at[0], o.at[1])) continue;
    const [g, why] = judge(s, t, o, w); count[g]++; if (g === 'bad' || g === 'thick' || g === 'set' || g === 'lean') out.push({ kind: g === 'bad' ? 'overlap' : g, x: o.at[0], z: o.at[1], depth: dep, area, ratio: o.ratio, why, a: s, b: t, sure: !['box', 'est'].includes(s.q.q) && !['box', 'est'].includes(t.q.q) });
  }
  for (const t of L) { delete t.P; delete t.A; delete t.g; }
  return { list: out, count, solids: L.length, pairs };
}
module.exports = { overlaps };
