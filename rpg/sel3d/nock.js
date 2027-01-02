// A bow's string where a taut one lies: from nock to nock round the BACK of the limbs. A straight line between the tips would cut through limbs whose ends curl forward.
// Plain numbers only, so the 3D screens (actor.js), the sheets (tools/autorig/studio_bake.html) and the icons (tools/icons/bow_icons.js) all draw the same one.
// limbs(P, ix, r): P = the bow's points [x, y, z] in its own frame, y along the bow; ix = its triangles; r = half the string's thickness, in the same units
const mean = (P, f) => { let n = 0, x = 0, y = 0, z = 0; for (const p of P) if (f(p)) { n++; x += p[0]; y += p[1]; z += p[2]; } return [x / (n || 1), y / (n || 1), z / (n || 1)]; };
// the outline that a thread pulled tight from the first to the last point runs along: [[y, s]..], y rising, s = how far behind
const taut = Q => { const H = []; for (const p of Q) { while (H.length > 1) { const a = H[H.length - 2], b = H[H.length - 1]; if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0) H.pop(); else break; } H.push(p); } return H; };
// fewer corners: none that lies nearer than e to the line without it
const calm = (L, e) => { if (L.length < 3) return L; const a = L[0], b = L[L.length - 1]; let m = 0, k = 0; for (let i = 1; i < L.length - 1; i++) { const d = Math.abs(L[i][1] - (a[1] + (b[1] - a[1]) * (L[i][0] - a[0]) / (b[0] - a[0] || 1))); if (d > m) { m = d; k = i; } } return m <= e ? [a, b] : [...calm(L.slice(0, k + 1), e).slice(0, -1), ...calm(L.slice(k), e)]; };
// the bows whose ends curl forward so far that a straight string cuts through them; the others' string goes straight from tip to tip
export const CURL = ['wood-bow', 'moonwood-bow', 'shadow-thorn-bow', 'oath-bow'];
export function limbs(P, ix, r) {
  let lo = 1e9, hi = -1e9; for (const p of P) { if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1]; } const h = hi - lo, a = mean(P, p => p[1] < lo + h * 0.05), b = mean(P, p => p[1] > hi - h * 0.05), g = mean(P, p => Math.abs(p[1] - (lo + hi) / 2) < h * 0.08);
  const dx = (a[0] + b[0]) / 2 - g[0], dz = (a[2] + b[2]) / 2 - g[2], x = Math.abs(dx) >= Math.abs(dz), side = x ? [Math.sign(dx), 0] : [0, Math.sign(dz)], S = p => p[0] * side[0] + p[2] * side[1], T = p => x ? p[2] : p[0], N = 240, B = new Array(N).fill(null);
  let ea = S(a), eb = S(b); const put = (y, s) => { if (Math.abs(y - a[1]) < h * 0.004) ea = Math.max(ea, s); if (Math.abs(y - b[1]) < h * 0.004) eb = Math.max(eb, s); if (y <= a[1] || y >= b[1]) return; const i = Math.min(N - 1, Math.floor((y - a[1]) / (b[1] - a[1]) * N)); if (!B[i] || s > B[i][1]) B[i] = [y, s]; };
  for (let i = 0; i < ix.length; i++) { const p = P[ix[i]], q = P[ix[i % 3 === 2 ? i - 2 : i + 1]], n = Math.max(1, Math.ceil(Math.abs(q[1] - p[1]) / h * N * 1.5)); for (let k = 0; k < n; k++) { const f = k / n; put(p[1] + (q[1] - p[1]) * f, S(p) + (S(q) - S(p)) * f + r); } }
  const back = [[a[1], ea], ...B.filter(Boolean), [b[1], eb]];
  return { back, x, side, r, ta: T(a), tb: T(b), ya: a[1], yb: b[1] }; }
// the string's corners [x, y, z] in the bow's frame; hand = where fingers hold it (same frame), or nothing: then it is at rest
export function path(L, hand) {
  const at = ([y, s]) => { const t = L.ta + (L.tb - L.ta) * (y - L.ya) / (L.yb - L.ya); return L.x ? [s * L.side[0], y, t] : [t, y, s * L.side[1]]; }, e = L.r * 0.35;
  if (!hand) return calm(taut(L.back), e).map(at);
  const y = Math.min(L.yb, Math.max(L.ya, hand[1])), h = [y, hand[0] * L.side[0] + hand[2] * L.side[1]], lo = calm(taut([...L.back.filter(p => p[0] < y), h]), e), up = calm(taut([h, ...L.back.filter(p => p[0] > y)]), e);
  return [...lo.slice(0, -1).map(at), hand, ...up.slice(1).map(at)]; }
