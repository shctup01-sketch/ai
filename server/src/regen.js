'use strict';
// Which monster stands on a place of a hunting ground: drawn anew each time one is born there. A ground's kinds are sorted into three classes, 상 · 중 · 하 (0, 1, 2); a class has its share (70 · 20 · 10),
// the kinds of one class have equal parts of it, and the share of a class with nobody in it goes to the others in proportion. GD.RGN: the first classes { z: { ground: [[상], [중], [하]] }, sh: [70, 20, 10] };
// what the owner sets goes on top (ownregen.js: SET). A kind the table does not name is 상. The page has the same draw for playing offline (index.html: rgClass, rgDraw)
const { GD } = require('./econ'), MT = GD.MT, RGN = GD.RGN || { z: {}, sh: [70, 20, 10] };
const SET = { of: new Map(), sh: null, v: 0 };   // of: 'id of the ground|kind' → class, sh: the shares, v: goes up with every change
const kindsOf = Z => [...new Set(Z.m || [])].filter(k => MT[k] && !MT[k].ani && !MT[k].boss);   // the animals of the land are no monsters of a ground
// A ground goes by its name. Where grounds of one name have not the same monsters, each such place has an id of its own, the name and a number: by how many kinds live there, whatever the order on the map
const IDS = new WeakMap(), idOf = Z => IDS.get(Z) || Z.n, nameOf = id => id.replace(/ \(\d+\)$/, ''), signOf = Z => [kindsOf(Z).sort().join(), Z.mo || 1, Z.lk ? 1 : 0].join('|');
function name(zones) { const by = new Map(); for (const Z of zones || []) { const m = kindsOf(Z); if (!m.length) continue; const s = signOf(Z), o = by.get(Z.n) || by.set(Z.n, new Map()).get(Z.n), q = o.get(s); if (q) q.Z.push(Z); else o.set(s, { s, n: m.length, Z: [Z] }); }
  for (const [n, o] of by) [...o.values()].sort((a, b) => a.n - b.n || (a.s < b.s ? -1 : 1)).forEach((q, i, L) => { for (const Z of q.Z) IDS.set(Z, L.length > 1 ? `${n} (${i + 1})` : n); }); }
// n: a ground's id, or its name
function firstOf(n, k) { const L = RGN.z[n] || RGN.z[nameOf(n)]; if (L) for (let i = 0; i < 3; i++) if (L[i] && L[i].includes(k)) return i; return 0; }
const classOf = (n, k) => { const v = SET.of.get(n + '|' + k); return v === undefined ? firstOf(n, k) : v; };
// a ground's three lists, worked out once after each change
const kept = new WeakMap();
function lists(Z) { let c = kept.get(Z); if (!c || c.v !== SET.v || c.m !== Z.m || c.id !== idOf(Z)) { const L = [[], [], []]; for (const k of kindsOf(Z)) L[classOf(idOf(Z), k)].push(k); kept.set(Z, c = { v: SET.v, m: Z.m, id: idOf(Z), L }); } return c.L; }
// the chance of each kind of three lists: Map kind → 0..1. All of them equal when no class that has somebody has a share
function chances(L, sh) { const o = new Map(); let sum = 0; for (let i = 0; i < 3; i++) if (L[i].length) sum += sh[i]; const n = L[0].length + L[1].length + L[2].length; for (let i = 0; i < 3; i++) for (const k of L[i]) o.set(k, sum > 0 ? sh[i] / sum / L[i].length : 1 / n); return o; }
function draw(L, sh, r, ok) { let P = chances(ok ? L.map(q => q.filter(ok)) : L, sh), k = null; for (const [t, p] of P) { if (!(p > 0)) continue; k = t; if ((r -= p) < 0) break; } return k; }
// may one that attacks first be drawn again among the calm ones: is there a calm kind that has a share at all?
const calm = (L, sh) => L.some((q, i) => sh[i] > 0 && q.some(k => !MT[k].aggro));
// how often each kind is really seen: of those that attack first only one is born in a square, the others are drawn again among the calm ones (wild.js: born). n: how many others live in a square (measured on the map)
const MATE = 1;
function real(L, sh, n) { const P = chances(L, sh); if (!calm(L, sh)) return P; let A = 0; for (const [k, p] of P) if (MT[k].aggro) A += p; if (!(A > 0)) return P; let lo = 0, hi = A; for (let i = 0; i < 40; i++) { const a = (lo + hi) / 2; if (a < A * Math.exp(-n * a)) lo = a; else hi = a; }
  const Q = chances(L.map(q => q.filter(k => !MT[k].aggro)), sh), o = new Map(); for (const [k, p] of P) o.set(k, MT[k].aggro ? p * lo / A : p + (A - lo) * (Q.get(k) || 0)); return o; }
const shares = () => SET.sh || RGN.sh;
module.exports = { SET, RGN, name, idOf, nameOf, kindsOf, firstOf, classOf, lists, chances, draw, shares, calm, real, MATE };
