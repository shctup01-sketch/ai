'use strict';
// rpg/world 를 읽는다: 물건 목록, 물건 자리, 막힌 칸. 물건마다 땅에 닿는 자리(발자리)를 정한다.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const { readPng } = require('../../server/src/png.js');
const G = require('./geom'), R = require('./rules');
const C45 = Math.SQRT1_2, B = R.B, N = R.N;
const inOld = (x, z, m) => { const X = (x + z) * C45, Z = (z - x) * C45; return X > -182 + m && X < 179.2 - m && Z > -165.2 + m && Z < 173.6 - m; };
const sig = p => crypto.createHash('sha1').update(JSON.stringify([p.poly || p.rad || 0, p.t, p.s[3], p.s[4]])).digest('hex').slice(0, 8);

// 게임이 들판의 물건을 자리마다 다른 크기로 그리는 배율 (rpg/index.html wBuild 와 같은 식)
const jit = p => p.c === 'tree' || p.c === 'bush' ? 0.36 : /^(stone|boulder|outcrop|pebbles|tuft|tall|fern|reed|flowers|shroom|stump|log|lily|thorns|basalt|snowdrift|bones)/.test(p.b) ? 0.42 : 0;
function scale(j, a, b, bi, bj) { if (!j) return 1; let h = Math.imul(a + bi * 4099, 73856093) ^ Math.imul(b + bj * 4099, 19349663); h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h ^= h >>> 12; return 1 - j * 0.42 + ((h >>> 0) % 1000) / 1000 * j; }

// 그림만으로 어림한 발자리: 열마다 가장 아래 점이 앞 테두리, 그것을 물건 자리에 점대칭으로 뒤집은 것이 뒤 테두리
function fromPicture(p, fr) {
  const x0 = p.s[5] / (p.ppm || R.PPM), pts = []; if (!fr) return null; let zm = -Infinity; for (const v of fr) if (v !== null && v > zm) zm = v; if (!(zm > 0)) return null;
  fr.forEach((v, i) => { if (v !== null && v > -0.5 * zm) pts.push([x0 + (i + 0.5) / 8, v]); }); if (pts.length < 2) return null;
  const w = pts[pts.length - 1][0] - pts[0][0]; let back = pts.map(q => [-q[0], -q[1]]); const zmin = Math.min(...back.map(q => q[1])), d = zm - zmin; if (d < 0.4 * w) back = back.map(q => [q[0], q[1] - (0.4 * w - d)]);
  return G.hull(pts.concat(back));
}

// 물건 한 가지의 성질. parts: 땅에 닿는 볼록 조각들(m), q: 얼마나 믿나, full: 막힌 칸을 찍을 때 쓴 가장 넓은 테두리
function kind(n, p, F, sp) {
  const k = { n, b: p.b, c: p.c, t: p.t || 0, s: p.s, sh: p.sh, j: p.jit === undefined ? jit(p) : p.jit, dg: p.dg || '', note: '' };
  k.flat = !!p.flat || p.c === 'floor' || (p.c === 'deco' && p.t < 1.3);        // 게임이 바닥 층에 그리는 것
  k.soft = k.flat || p.c === 'deco' || p.c === 'bush';                          // 풀, 덤불, 자갈: 겹쳐도 되고 지나가도 된다
  const outline = p.poly && p.poly.length > 2 ? p.poly : p.rad ? G.circle(p.rad) : null;
  k.full = outline ? G.convexParts(outline) : [];
  k.rock = R.ROCK.test(p.b) || p.c === 'crag' || p.c === 'cliff' || p.c === 'rock'; k.tree = p.c === 'tree'; k.plant = k.tree || R.BUSH.test(p.b); k.cliff = k.flat && R.CLIFF.test(n); k.wall = R.WALL.test(p.b) || (p.jn === undefined ? p.c === 'wall' && !R.JOIN.test(p.b) : p.jn === 1); k.join = k.wall || p.jn === 2 || R.JOIN.test(p.b);
  if (k.soft) { k.parts = []; k.q = 'none'; k.must = false; return finish(k); }
  const T = F[n];
  if (p.foot) { k.parts = p.foot.flatMap(G.convexParts); k.q = 'exact'; }                                   // 새 맵: 만든 사람이 적은 발자리. 문은 두 기둥만 적는다: 그 사이는 일부러 연 자리다
  else if (T && T.k === sig(p)) { k.parts = T.f.flatMap(G.convexParts); k.q = 'exact'; if (T.h) k.t = T.h; }     // feet.json 의 보충
  else {
    if (T) k.note = 'feet.json 이 옛 그림의 것이라 안 썼다';
    if (k.tree) { k.parts = [G.circle((p.rad || 0.5) * R.TRUNK)]; k.q = 'trunk'; }
    else if (outline) { const c = G.centroid(outline); if (R.MESHY_ROCK.test(p.b)) { k.parts = G.convexParts(outline.map(a => [c[0] + (a[0] - c[0]) * R.TOP_SHRINK, c[1] + (a[1] - c[1]) * R.TOP_SHRINK])); k.q = 'top'; } else { k.parts = k.full; k.q = R.BOX.test(p.b) ? 'box' : 'exact'; } }
    else { const e = fromPicture(p, sp && sp[3]); k.parts = e ? G.convexParts(e) : []; k.q = 'est'; k.note = e ? '발자리 자료가 없어 그림으로 어림' : '발자리를 알 수 없음'; }
  }
  if (!k.full.length) k.full = k.parts;
  return finish(k);
}
function finish(k) {
  const all = k.parts.flat(); k.r = all.reduce((m, a) => Math.max(m, Math.hypot(a[0], a[1])), 0); k.R = k.full.flat().reduce((m, a) => Math.max(m, Math.hypot(a[0], a[1])), k.r); k.sep = k.parts.length > 1 ? G.apart(k.parts) : k.parts; k.area = k.sep.reduce((s, q) => s + G.area(q), 0);
  let w = 0; if (all.length) { w = Infinity; const H = G.hull(all); for (let i = 0; i < H.length; i++) { const a = H[i], b = H[(i + 1) % H.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; let m = 0; for (const q of H) m = Math.max(m, Math.abs((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / l); w = Math.min(w, m); } }
  k.w = w;     // 가장 좁은 폭
  return k;
}
const must = (k, f) => !k.soft && k.parts.length > 0 && !R.LOOSE.test(k.b) && (k.tree || k.t * f >= R.TALL || (k.t * f >= R.LOW && k.w * f >= R.WIDE));

// 땅 자료(o_*.bin)가 아니라 게임 화면이 스스로 세우는 것: 함께 켜는 화톳불과 길가의 화로 (rpg/index.html 의 BONF.p, BFR.road. 막힌 칸은 tools/world/bonfire_feet.py 가 찍는다)
function onPage(f) { if (!fs.existsSync(f)) return []; const s = fs.readFileSync(f, 'utf8'), b = /const BONF = \{ p: (\[[^\]]*\])/.exec(s), r = /road: (\[\[.*?\]\])/.exec(s); return (b ? [['bonfire', ...JSON.parse(b[1])]] : []).concat(r ? JSON.parse(r[1]).map(q => ['harben_141', q[0], q[1]]) : []); }

class World {
  constructor(dir, cache) {
    this.dir = dir; const rd = f => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')); this.W = rd('world.json'); this.J = rd('props.json');
    const F = JSON.parse(fs.readFileSync(path.join(__dirname, 'feet.json'), 'utf8')), S = fs.existsSync(path.join(cache, 'sprites.json')) ? JSON.parse(fs.readFileSync(path.join(cache, 'sprites.json'), 'utf8')) : {};
    this.cache = cache; this.S = S; this.sb = fs.existsSync(path.join(cache, 'sprites.bin')) ? fs.readFileSync(path.join(cache, 'sprites.bin')) : null;
    this.K = Object.entries(this.J.props).map(([n, p]) => { const k = kind(n, p, F, S[n]); const s = S[n]; if (s && s[1]) { k.m = { o: s[0], nx: s[1], nz: s[2], x0: p.s[5] / (p.ppm || R.PPM), z0: p.s[6] / ((p.ppm || R.PPM) * R.SP) }; k.front = s[3]; } return k; });
    this.d = new Map(); this.o = new Map();
    this.put = new Map(); for (const [n, x, z] of onPage(path.join(dir, '../index.html'))) { const q = n === 'bonfire' ? kind(n, { b: n, c: 'stone', t: 1.5, s: [0, 0, 0, 1, 1, 0, 0], rad: 1.25, jit: 0 }, {}) : this.K[Object.keys(this.J.props).indexOf(n)]; if (!q) continue; const k = Math.floor(x / B) + '_' + Math.floor(z / B), L = this.put.get(k) || []; this.put.set(k, L); L.push({ k, i: -1, p: -1, q, x, z, f: 1 }); }
    const tj = path.join(dir, '../town/town.json'), gp = path.join(dir, '../town/grid.png'); this.town = null;
    if (this.W.old && fs.existsSync(tj) && fs.existsSync(gp)) this.town = this.readTown(JSON.parse(fs.readFileSync(tj, 'utf8')), readPng(fs.readFileSync(gp)));
  }
  readTown(T, g) { const GM = T.grid, A = new Uint8Array(g.w * g.h); for (let i = 0; i < A.length; i++) A[i] = g.px[i * g.ch] > 127 ? 1 : 0;       // 옛 마을의 막힌 칸. 길이 지나가는 자리는 게임처럼 연다 (terrain.js)
    for (const pl of this.W.old.cut) for (let i = 0; i + 1 < pl.length; i++) { const [ax, az] = pl[i], [bx, bz] = pl[i + 1], n = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.2); for (let q = 0; q <= n; q++) { const x = ax + (bx - ax) * q / n, z = az + (bz - az) * q / n; if (!inOld(x, z, -2)) continue; const ci = Math.floor((x - GM.Xmin) / GM.CELLM), cj = Math.floor((z - GM.Zmin) / GM.CELLM), r = 12; for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) if (di * di + dj * dj <= r * r && ci + di >= 0 && cj + dj >= 0 && ci + di < GM.GW && cj + dj < GM.GH) A[(cj + dj) * GM.GW + ci + di] = 0; } }
    return { GM, A, spawn: T.spawn && T.spawn.hero }; }
  has(bi, bj) { return !!this.W.blocks[bi + '_' + bj]; }
  cells(k) { let a = this.d.get(k); if (a === undefined) { const f = path.join(this.dir, `d_${k}.png`); a = null; if (fs.existsSync(f)) { const p = readPng(fs.readFileSync(f)); if (p.w !== N || p.h !== N) throw new Error(`d_${k}.png: ${N} x ${N} 이 아니다`); a = p; } this.d.set(k, a); } return a; }
  things(k) { let L = this.o.get(k); if (L) return L; L = (this.put.get(k) || []).slice(); const f = path.join(this.dir, `o_${k}.bin`), [bi, bj] = k.split('_').map(Number); this.o.set(k, L); if (!fs.existsSync(f)) return L; const b = fs.readFileSync(f);
    for (let i = 0; i + 5 < b.length; i += 6) { const p = b.readInt16LE(i), a = b.readInt16LE(i + 2), c = b.readInt16LE(i + 4), q = this.K[p]; if (!q) { (this.bad = this.bad || []).push([k, i / 6, p]); continue; } L.push({ k, i: i / 6, p, q, x: bi * B + a / 16, z: bj * B + c / 16, f: scale(q.j, a, c, bi, bj) }); }
    return L; }
  rgb(k) { const f = path.join(this.cache, `g_${k}.rgb`); return fs.existsSync(f) ? fs.readFileSync(f) : null; }
  oldBlocked(x, z) { const { GM, A } = this.town, i = Math.floor((x - GM.Xmin) / GM.CELLM), j = Math.floor((z - GM.Zmin) / GM.CELLM); return i < 0 || j < 0 || i >= GM.GW || j >= GM.GH || A[j * GM.GW + i] === 1; }
}
// 물건 하나의 발자리를 세상 좌표로. full: 줄이지 않은 가장 넓은 테두리, 'sep': 서로 포개지지 않게 나눈 조각 (넓이를 잴 때)
const place = (t, full, f) => { const s = f === undefined ? t.f : f; return (full === 'sep' ? t.q.sep || t.q.parts : full ? t.q.full : t.q.parts).map(P => P.map(a => [t.x + a[0] * s, t.z + a[1] * s])); };
// 물건의 그림이 이 땅 자리를 덮나
function covers(w, t, x, z) { const m = t.q.m; if (!m) return false; const i = Math.floor(((x - t.x) / t.f - m.x0) * 8), j = Math.floor(((z - t.z) / t.f - m.z0) * 4); return i >= 0 && j >= 0 && i < m.nx && j < m.nz && w.sb[m.o + j * m.nx + i] === 1; }

module.exports = { World, place, covers, inOld, must, kind, scale };
