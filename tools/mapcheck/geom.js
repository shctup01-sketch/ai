'use strict';
// 도형 계산: 볼록 다각형끼리 얼마나 파고들었나 (깊이 m, 겹친 넓이 m2). 바깥 꾸러미는 쓰지 않는다.
const EPS = 1e-9;

function area(P) { let s = 0; for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; }

function centroid(P) {
  let s = 0, x = 0, y = 0;
  for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n], c = a[0] * b[1] - b[0] * a[1]; s += c; x += (a[0] + b[0]) * c; y += (a[1] + b[1]) * c; }
  if (Math.abs(s) < EPS) { const n = P.length; return [P.reduce((t, p) => t + p[0], 0) / n, P.reduce((t, p) => t + p[1], 0) / n]; }
  return [x / (3 * s), y / (3 * s)];
}

const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

function hull(pts) {
  const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = L => { const h = []; for (const q of L) { while (h.length > 1 && cross(h[h.length - 2], h[h.length - 1], q) <= EPS) h.pop(); h.push(q); } h.pop(); return h; };
  if (p.length < 3) return p;
  return half(p).concat(half(p.slice().reverse()));
}

function isConvex(P) { let s = 0; for (let i = 0, n = P.length; i < n; i++) { const c = cross(P[i], P[(i + 1) % n], P[(i + 2) % n]); if (Math.abs(c) < 1e-6) continue; if (s && Math.sign(c) !== s) return false; s = Math.sign(c); } return true; }

// 오목한 발자리는 세모로 나눈다 (귀 자르기). 결과는 모두 반시계 방향의 볼록 조각
function convexParts(P) {
  let p = P.filter((q, i) => { const r = P[(i + 1) % P.length]; return Math.hypot(q[0] - r[0], q[1] - r[1]) > 1e-6; });
  if (p.length < 3) return [];
  const A = area(p); if (Math.abs(A) < 1e-6) return []; if (A < 0) p = p.slice().reverse();
  if (isConvex(p)) return [p];
  const out = [], inside = (q, a, b, c) => cross(a, b, q) > EPS && cross(b, c, q) > EPS && cross(c, a, q) > EPS;
  for (let guard = 0; p.length > 3 && guard < 4000; guard++) {
    let cut = -1;
    for (let i = 0; i < p.length; i++) { const a = p[(i + p.length - 1) % p.length], b = p[i], c = p[(i + 1) % p.length]; const k = cross(a, b, c); if (k < -EPS) continue; if (k <= EPS || !p.some(q => q !== a && q !== b && q !== c && inside(q, a, b, c))) { cut = i; if (k > EPS) out.push([a, b, c]); break; } }
    if (cut < 0) return [hull(P)];          // 스스로 꼬인 모양: 껍질로 대신한다
    p.splice(cut, 1);
  }
  if (area(p) > EPS) out.push(p);
  return out;
}

const circle = (r, n = 16) => { const k = r * Math.sqrt((2 * Math.PI / n) / Math.sin(2 * Math.PI / n)); return Array.from({ length: n }, (_, i) => [Math.cos(i * 2 * Math.PI / n) * k, Math.sin(i * 2 * Math.PI / n) * k]); };   // 넓이가 참 원과 같은 다각형

// 볼록 다각형 두 개가 겹친 곳 (Sutherland-Hodgman). 둘 다 반시계 방향
function clip(A, B) {
  let out = A;
  for (let i = 0, n = B.length; i < n && out.length; i++) {
    const a = B[i], b = B[(i + 1) % n], inp = out; out = [];
    for (let j = 0, m = inp.length; j < m; j++) {
      const p = inp[j], q = inp[(j + 1) % m], cp = cross(a, b, p), cq = cross(a, b, q);
      if (cp >= 0) out.push(p);
      if ((cp > 0 && cq < 0) || (cp < 0 && cq > 0)) { const t = cp / (cp - cq); out.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); }
    }
  }
  return out;
}

// 서로 포개진 볼록 조각들을, 같은 땅을 덮으면서 포개지지 않는 볼록 조각들로 바꾼다 (넓이를 두 번 세지 않게)
function apart(parts) {
  const out = [], half = (P, a, b, s) => { const o = []; for (let j = 0; j < P.length; j++) { const p = P[j], q = P[(j + 1) % P.length], u = s * cross(a, b, p), v = s * cross(a, b, q); if (u >= 0) o.push(p); if ((u > 0 && v < 0) || (u < 0 && v > 0)) { const t = u / (u - v); o.push([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]); } } return o.length > 2 && area(o) > 1e-7 ? o : null; };
  parts.forEach((P, n) => { let L = [P]; for (let m = 0; m < n; m++) { const B = parts[m], next = []; for (let A of L) { if (!depth(A, B)) { next.push(A); continue; } for (let i = 0; i < B.length && A; i++) { const a = B[i], b = B[(i + 1) % B.length], o = half(A, a, b, -1); if (o) next.push(o); A = half(A, a, b, 1); } } L = next; } out.push(...L); });
  return out;
}

// 떼어 놓으려면 가장 짧게 몇 m 밀어야 하나 (0 이면 안 닿는다). 볼록끼리의 분리축
function depth(A, B) {
  let best = Infinity;
  for (const [P, Q] of [[A, B], [B, A]]) for (let i = 0, n = P.length; i < n; i++) {
    const a = P[i], b = P[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < 1e-7) continue;
    const nx = (b[1] - a[1]) / l, ny = -(b[0] - a[0]) / l, c = a[0] * nx + a[1] * ny; let m = Infinity;   // 바깥 방향
    for (const q of Q) m = Math.min(m, q[0] * nx + q[1] * ny - c);
    if (m >= 0) return 0; if (-m < best) best = -m;
  }
  return best;
}

function inPoly(P, x, y) { let k = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) k = !k; } return k; }

// 점에서 다각형 테두리까지의 거리. 안쪽이면 음수
function signedDist(P, x, y) {
  let d = Infinity;
  for (let i = 0, n = P.length; i < n; i++) { const a = P[i], b = P[(i + 1) % n], ux = b[0] - a[0], uy = b[1] - a[1], l = ux * ux + uy * uy, t = l < EPS ? 0 : Math.max(0, Math.min(1, ((x - a[0]) * ux + (y - a[1]) * uy) / l)); d = Math.min(d, Math.hypot(a[0] + ux * t - x, a[1] + uy * t - y)); }
  return inPoly(P, x, y) ? -d : d;
}

module.exports = { area, centroid, hull, convexParts, circle, clip, apart, depth, inPoly, signedDist };
