#!/usr/bin/env node
'use strict';
// 드라엔 맵 검사: 겹침, 충돌, 갈 수 없는 곳.
//   node tools/mapcheck/mapcheck.js [rpg/world] [--blocks 48_48,48_49 | 48_48..49_49] [--out 폴더] [--no-shots] [--cache 폴더]
// 결과: report.json (숫자), problems.csv (모든 자리), shots/ (가장 나쁜 20곳). 꼭 고칠 것이 있으면 끝날 때 1 을 돌려준다.
const fs = require('fs'), path = require('path'), cp = require('child_process'), crypto = require('crypto');
const { World, place } = require('./world'), { overlaps } = require('./overlap'), GR = require('./ground'), { density, over, limits } = require('./density'), R = require('./rules'), B = R.B;

function pick(all, s) { if (!s) return all; const out = new Set(); for (const p of s.split(',')) { const m = p.trim().match(/^(-?\d+)_(-?\d+)(?:\.\.(-?\d+)_(-?\d+))?$/); if (!m) throw new Error('블록 이름이 아니다: ' + p); const [a, b, c, d] = [m[1], m[2], m[3] === undefined ? m[1] : m[3], m[4] === undefined ? m[2] : m[4]].map(Number); for (let i = Math.min(a, c); i <= Math.max(a, c); i++) for (let j = Math.min(b, d); j <= Math.max(b, d); j++) if (all.includes(i + '_' + j)) out.add(i + '_' + j); } if (!out.size) throw new Error('그런 블록이 없다: ' + s); return [...out]; }
const python = () => { for (const p of ['python3', 'python']) { const r = cp.spawnSync(p, ['-c', 'import numpy, PIL'], { stdio: 'ignore' }); if (r.status === 0) return p; } return null; };
function areaOf(w, ks) { const [i, j] = ks[0].split('_').map(Number), m = w.W.mkt; if (m && i * B >= m.x0 && j * B >= m.z0 && i * B < m.x0 + m.w && j * B < m.z0 + m.w) return 'market'; return i * B > 6000 ? 'dungeon' : 'land'; }
function gates(w) { const W = w.W, s = []; for (const t of W.towns || []) { const p = t.a || t.p; s.push({ x: p[0], z: p[1], n: t.n + ' 도착' }); } for (const p of W.portals || []) s.push({ x: p.to[0], z: p.to[1], n: p.n + ' 도착' }); if (W.mkt && W.mkt.in) s.push({ x: W.mkt.in[0], z: W.mkt.in[1], n: W.mkt.n + ' 도착' }); for (const p of W.entrances || []) s.push({ x: p[0], z: p[1], n: '입구' }); if (w.town && w.town.spawn) s.push({ x: w.town.spawn[0], z: w.town.spawn[1], n: '처음 자리' }); return s; }

function run(dir, opt = {}) {
  const T0 = Date.now(), W0 = JSON.parse(fs.readFileSync(path.join(dir, 'world.json'), 'utf8')), all = Object.keys(W0.blocks), sel = pick(all, opt.blocks), S = new Set(sel);
  const cache = opt.cache || path.join(__dirname, '.cache', crypto.createHash('sha1').update(path.resolve(dir)).digest('hex').slice(0, 10)); fs.mkdirSync(cache, { recursive: true });
  const ring = new Set(sel); for (const k of sel) { const [i, j] = k.split('_').map(Number); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) if (W0.blocks[`${i + a}_${j + b}`]) ring.add(`${i + a}_${j + b}`); }
  const warn = [], py = python(); if (!py) warn.push('python3 (numpy, pillow) 이 없어 그림 자료를 못 뽑았다: 그림으로 보는 검사와 사진이 빠졌다');
  else { const f = path.join(cache, 'blocks.json'); fs.writeFileSync(f, JSON.stringify([...ring])); const r = cp.spawnSync(py, [path.join(__dirname, 'bake.py'), path.resolve(dir), cache, f], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf8', PYTHONUTF8: '1' } }); if (r.status !== 0) throw new Error('bake.py: ' + r.stderr); }
  const w = new World(dir, cache), inside = (x, z) => S.has(Math.floor(x / B) + '_' + Math.floor(z / B)), list = [], parts = [], seeds = gates(w);
  const ov = overlaps(w, [...ring], inside); list.push(...ov.list);
  const tot = { through: {}, blocked: {}, reach: { spots: 0, unreached: 0, pockets: 0, small: 0, smallSpots: 0, hidden: 0 }, apron: { cells: 0, objects: 0 }, small: {}, far: {} }, add = (o, q) => { for (const k in q) o[k] = Array.isArray(q[k]) ? [0, 1].map(i => ((o[k] || [0, 0])[i]) + q[k][i]) : (o[k] || 0) + q[k]; };
  for (const p of GR.pieces(w)) {
    if (!p.some(k => S.has(k))) continue; const kind = areaOf(w, p), whole = new GR.Board(w, p, kind === 'dungeon'), wkw = GR.walk(w, whole, seeds);             // 걷기는 언제나 이어진 땅 전체에서
    const near = p.filter(k => ring.has(k)), full = near.length === p.length, b = new GR.Board(w, near, true), wk = full ? wkw : cut(w, whole, wkw, b);
    const dark = kind === 'dungeon' ? GR.floorLight(b, wk) : 0, area = { kind, dark }, things = near.flatMap(k => w.things(k)), mouths = (w.W.portals || []).map(q => ({ x: q.p[0], z: q.p[1], r: q.r, n: q.n }));
    for (const s of wkw.stuck) if (inside(s.x, s.z)) list.push({ kind: 'arrival', x: s.x, z: s.z, n: 1, why: s.n + (s.far ? ': 3 m 안에 설 자리가 없다' : ': 도착 자리가 막혀 있다') });
    if (!wkw.ins.length) list.push({ kind: 'arrival', x: (GR.box(p)[0] + 0.5) * B, z: (GR.box(p)[1] + 0.5) * B, n: 1, why: '이 땅에는 들어오는 입구가 없다' });
    for (const m of mouths) if (inside(m.x, m.z) && whole.cell(m.x, m.z) >= 0 && wkw.near(m.x, m.z, Math.max(0.5, m.r), 2) < 0) list.push({ kind: 'arrival', x: m.x, z: m.z, n: 1, why: m.n + ' 문까지 걸어서 못 간다' });
    const t = GR.passable(w, b, wk, things, inside, mouths); list.push(...t.list); add(tot.through, t.sum); const ap = GR.aprons(w, b, wk, things, inside); tot.apron.cells += ap.cells; tot.apron.objects += ap.objects;
    const v = GR.invisible(w, b, wk, things, inside, area); for (const k of ['wall', 'gap', 'black', 'edge']) list.push(...v[k]); add(tot.blocked, v.sum); add(tot.small, v.small); add(tot.far, v.far);
    let spots = 0; for (let v2 = 0; v2 < wk.V.length; v2++) if (wk.V[v2] === 2) spots++;
    const po = GR.pockets(whole, wkw, inside, dark); if (dark) for (const q of po.list) q.dark = 1; list.push(...po.list.map(q => ({ ...q, cells: q.cells.map(c => whole.pos(c)) , abs: 1 }))); add(tot.reach, { spots, unreached: po.list.reduce((s, q) => s + q.n, 0) + po.smallN, pockets: po.list.length, small: po.small, smallSpots: po.smallN, hidden: po.hidden });
    if (kind !== 'dungeon' && w.W.region) list.push(...cutLand(w, whole, wkw, inside));
    for (const q of list) if (q.cells && !q.abs) { q.cells = q.cells.map(c => b.pos(c)); q.abs = 1; }
    parts.push({ kind, blocks: p.length, entrances: wkw.ins.map(s => s.n) });
  }
  if (w.bad) list.push(...w.bad.map(([k, i, p]) => ({ kind: 'data', x: 0, z: 0, n: 1, why: `o_${k}.bin 의 ${i}번째: 물건 번호 ${p} 가 없다` })));
  const guess = {}; for (const k of ring) for (const t of w.things(k)) if (!t.q.soft && (t.q.q === 'est' || t.q.note)) guess[t.q.n] = (guess[t.q.n] || 0) + 1;
  const fields = density(w, sel);
  return { w, sel, ring, list, tot, ov, parts, warn, guess, fields, ms: Date.now() - T0 };
}
// 걸어서 설 수 있는 자리의 한 화면(가로 48 m, 세로 56 m) 안에 땅 조각이 없으면, 땅이 칼로 자른 듯 끝나 보인다. 블록마다 하나씩 적는다.
// 땅이 바다와 숲으로 끝나게 지은 세상(world.json 의 region)에서만 잰다
const VIEW = [24, 28];
function cutLand(w, whole, wk, inside) { const has = (x, z) => !!w.W.blocks[Math.floor(x / B) + '_' + Math.floor(z / B)], L = {}, [vx, vz] = VIEW;
  for (let c = 0; c < whole.W * whole.H; c++) { const [x, z] = whole.pos(c), u = x - Math.floor(x / B) * B, v = z - Math.floor(z / B) * B; if (u >= vx && u <= B - vx && v >= vz && v <= B - vz) continue;
    if (has(x - vx, z - vz) && has(x + vx, z - vz) && has(x - vx, z + vz) && has(x + vx, z + vz) || !inside(x, z) || !wk.reached(c)) continue;
    const k = Math.floor(x / B) + '_' + Math.floor(z / B), q = L[k] || (L[k] = { kind: 'cut', x, z, n: 0, cells: [], abs: 1 }); q.n++; if (q.cells.length < 400) q.cells.push([x, z]); }
  return Object.values(L).map(q => ({ ...q, m2: q.n / 4, why: `여기 서면 화면 안에서 땅이 잘려 보인다 (${q.n / 4} m2)` })); }
// 넓은 땅에서 걸어 본 결과를 작은 판으로 옮긴다
function cut(w, B0, k0, b) { const W = b.W + 1, H = b.H + 1, V = new Uint8Array(W * H), di = (b.x0 - B0.x0) * 2, dj = (b.z0 - B0.z0) * 2; for (let j = 0; j < H; j++) { const o = (j + dj) * k0.W + di; V.set(k0.V.subarray(o, o + W), j * W); } return { ...k0, V, W, H, reached(c) { const v = ((c / b.W) | 0) * W + c % b.W; return V[v] === 2 || V[v + 1] === 2 || V[v + W] === 2 || V[v + W + 1] === 2; } }; }

// 이름, 꼭 고칠 것인가, 나쁜 정도
const KIND = {
  overlap: ['겹침: 파고듦', 1, q => q.area * (0.5 + q.ratio)], walkthrough: ['보이는데 지나가짐', 1, q => q.reach / 4 + q.n / 40], wall: ['안 보이는데 막힘', 1, q => q.m2], pocket: ['걸어서 못 가는 빈 땅', 1, q => q.m2 / 4], arrival: ['입구가 막힘', 1, () => 1e6], cut: ['땅이 잘려 보임', 1, q => q.m2], data: ['자료가 깨짐', 1, () => 1e6],
  thick: ['막힌 숲 속에서 나무와 덤불이 겹침', 0, q => q.area * (0.5 + q.ratio)],
  graze: ['물건 가장자리 칸이 열림 (들어갈 수는 없음)', 0, q => q.n], set: ['던전 묶음 안에서 파고듦', 0, q => q.area * (0.5 + q.ratio)], lean: ['바위끼리 기댐', 0, q => q.area], walkmaybe: ['지나가질지도 (발자리가 정확하지 않은 물건)', 0, q => q.reach / 4], gap: ['물건 사이 틈이 막힘', 0, q => q.m2], edge: ['산 가장자리가 티 안 남', 0, q => q.m2], black: ['검은 바닥을 걸음', 0, q => q.m2],
};
const nm = t => t ? `${t.q.n} @${t.k}#${t.i}` : '';
function worst(list, n = 20) {     // 네 가지를 돌아가며 나쁜 순서로. 가까운 것은 한 번만
  const by = ['arrival', 'overlap', 'walkthrough', 'wall', 'pocket'].map(k => list.filter(q => q.kind === k).sort((a, b) => KIND[k][2](b) - KIND[k][2](a))), out = []; let left = true;
  while (out.length < n && left) { left = false; for (const L of by) { while (L.length && out.length < n) { const q = L.shift(); left = true; if (out.some(o => o.kind === q.kind && Math.hypot(o.x - q.x, o.z - q.z) < 6)) continue; out.push(q); break; } } }
  return out;
}
function scene(r, q) { let h = 7; const pts = q.cells || (q.a ? place(q.a).flat().concat(q.b ? place(q.b).flat() : []) : []); for (const p of pts) h = Math.max(h, Math.abs(p[0] - q.x) + 2, Math.abs(p[1] - q.z) + 2); h = Math.min(h, 32); const items = []; for (const k of r.ring) { const [i, j] = k.split('_').map(Number); if (i * B > q.x + h + 40 || (i + 1) * B < q.x - h - 40 || j * B > q.z + h + 40 || (j + 1) * B < q.z - h - 40) continue; for (const t of r.w.things(k)) if (Math.abs(t.x - q.x) < h + 14 && t.z > q.z - h - 14 && t.z < q.z + h + 34) items.push({ n: t.q.n, x: t.x, z: t.z, f: +t.f.toFixed(4), hi: t === q.a || t === q.b ? 1 : 0, flat: t.q.flat ? 1 : 0, soft: t.q.soft ? 1 : 0, P: place(t).map(P => P.map(a => [+a[0].toFixed(2), +a[1].toFixed(2)])) }); }
  return { kind: q.kind, title: KIND[q.kind][0], x: q.x, z: q.z, h, text: describe(q), items, cells: (q.cells || []).map(c => [c[0], c[1]]) }; }
function describe(q) { if (q.a && q.b) return `${q.a.q.n} + ${q.b.q.n}: ${q.why}, 깊이 ${q.depth.toFixed(2)} m, 넓이 ${q.area.toFixed(1)} m2 (작은 쪽의 ${Math.round(q.ratio * 100)} %)`; if (q.a) return `${q.a.q.n}: ${q.why}, ${q.of}칸 가운데 ${q.n}칸이 열림 (사람이 닿는 칸 ${q.reach})`; if (q.why) return q.why; return `${q.n}${q.kind === 'pocket' ? '자리' : '칸'}, ${q.m2.toFixed(1)} m2`; }

function report(r) {
  const c = {}; for (const k in KIND) c[k] = 0; for (const q of r.list) c[q.kind]++; const by = {}; for (const q of r.list) if (q.kind === 'overlap') by[q.why] = (by[q.why] || 0) + 1; const t = r.tot, fail = Object.keys(KIND).filter(k => KIND[k][1]).reduce((s, k) => s + c[k], 0);
  return { fail, seconds: r.ms / 1000, blocks: r.sel.length, pieces: r.parts, counts: c,
    overlap: { solids: r.ov.solids, pairsTouching: r.ov.pairs, bad: r.ov.count.bad, sure: r.list.filter(q => q.kind === 'overlap' && q.sure).length, closedWood: r.ov.count.thick, set: r.ov.count.set, lean: r.ov.count.lean, joint: r.ov.count.joint, touching: r.ov.count.ok, why: by },
    collision: { objects: t.through.objects || 0, objectsOpen: t.through.badObjects || 0, objectsGrazed: t.through.graze || 0, objectsMaybe: t.through.guess || 0, lowSkipped: t.through.low || 0, cellsChecked: t.through.need || 0, cellsOpen: t.through.open || 0, cellsOpenReached: t.through.reach || 0, apronCells: t.apron.cells, apronRocks: t.apron.objects, blockedCells: t.blocked.blocked || 0, byThing: t.blocked.seen || 0, byTerrain: t.blocked.terrain || 0, invisibleCells: t.blocked.none || 0, gapCells: t.blocked.gap || 0, edgeCells: t.blocked.edge || 0, blackCells: t.blocked.black || 0, smallPieces: t.small, notTouchingPath: t.far },
    reach: t.reach, fields: r.fields.map(({ spots, ...f }) => ({ ...f, limit: limits(f), over: over(f) })), guessedFeet: r.guess, warnings: r.warn };
}
// 사냥터의 막는 물건. 한도를 넘으면 주의로 적고, 끝값에는 들어가지 않는다
function fieldText(L) { if (!L.length) return []; const S = (k, a = L) => a.reduce((s, f) => s + f[k], 0), ha = S('ha'), md = k => { const a = L.map(f => f[k]).sort((x, y) => x - y), i = a.length >> 1; return a.length % 2 ? a[i] : (a[i - 1] + a[i]) / 2; }, row = f => `    ${f.name}: 1 ha에 ${f.lumpsHa.toFixed(1)}개, 좁은 틈 ${f.gaps + f.gapsWall}, 주머니 ${f.pockets}, 3 m 트인 땅 ${f.free3.toFixed(0)} %${over(f).length ? '  [주의: ' + over(f).join(', ') + ']' : ''}`, lim = m => `1 ha에 ${m.lumps}개, 좁은 틈 ${m.gaps}, 3 m 트인 땅 ${m.open} %`, ov = L.filter(f => over(f).length), nk = k => L.filter(f => over(f).includes(k)).length;
  return [`[사냥터의 막는 물건] ${L.length}곳, 걷는 땅 ${ha.toFixed(1)} ha`, `  한도                   ${lim(R.FIELD)} (분위기가 숲인 곳은 ${lim(R.FOREST)})`, `  주의: 한도를 넘은 곳    ${ov.length}곳 (덩어리 ${nk('덩어리')}, 좁은 틈 ${nk('좁은 틈')}, 트인 땅 ${nk('트인 땅')})`, `  막는 덩어리             1 ha에 ${(S('lumps') / ha).toFixed(1)}개 (가운데 값 ${md('lumpsHa').toFixed(1)}, 모두 ${S('lumps').toLocaleString('en-US')}개)`, `  좁은 틈 (0.6~1.6 m)     ${(S('gaps') + S('gapsWall')).toLocaleString('en-US')}곳`, `  막다른 주머니           ${S('pockets').toLocaleString('en-US')}곳 (${Math.round(S('pocketM2')).toLocaleString('en-US')} m2)`, `  3 m 안에 막는 것이 없는 땅  ${(L.reduce((s, f) => s + f.free3 * f.ha, 0) / ha).toFixed(1)} %`, '  가장 빽빽한 곳', ...L.slice().sort((a, b) => b.lumpsHa - a.lumpsHa).slice(0, 5).map(row), '']; }
function fieldFiles(out, L) { const e = s => '"' + String(s).replace(/"/g, '""') + '"', n = (v, d = 1) => v.toFixed(d), save = (f, rows) => fs.writeFileSync(path.join(out, f), '\ufeff' + rows.map(r => r.join(',')).join('\n') + '\n');
  save('fields.csv', [['사냥터', '레벨', '걷는 땅 ha', '막는 덩어리', '1 ha에', '그 가운데 5 m2 못 되는 것', '막는 물건', '1 ha에 물건', '막힌 넓이 %', '좁은 틈: 덩어리끼리', '좁은 틈: 가장자리와', '그 가운데 길찾기가 못 지나는 것', '0.5 m 틈', '막다른 주머니', '주머니 m2', '갇힌 자리', '3 m 트인 땅 %', '가장 큰 빈 원 반지름 m', '빈 원 x', '빈 원 z', '한도를 넘은 것'], ...L.map(f => [e(f.name), f.lv, n(f.ha, 2), f.lumps, n(f.lumpsHa), f.small, f.objects, n(f.objectsHa), n(f.share, 2), f.gaps, f.gapsWall, f.shut, f.slits, f.pockets, n(f.pocketM2), f.sealed, n(f.free3), n(f.circle), n(f.circleAt[0]), n(f.circleAt[1]), e(over(f).join(', '))])]);
  save('field_spots.csv', [['사냥터', '종류', 'x', 'z', '크기'], ...L.flatMap(f => [...f.spots.gaps.map(g => [e(f.name), g.wall ? '좁은 틈 (가장자리와)' : '좁은 틈', n(g.x, 2), n(g.z, 2), n(g.m, 2) + ' m']), ...f.spots.pockets.map(p => [e(f.name), '막다른 주머니', n(p.x, 2), n(p.z, 2), n(p.m2, 2) + ' m2'])])]); }
function text(o) { const n = v => (v || 0).toLocaleString('en-US'), c = o.collision; return [`맵 검사 결과  블록 ${o.blocks}개, ${o.seconds.toFixed(1)}초`, '',
  `[꼭 고칠 것] 모두 ${n(o.fail)}곳`, `  겹침 (파고듦)          ${n(o.overlap.bad)}쌍  (단단한 물건 ${n(o.overlap.solids)}개, 발자리가 확실한 것 ${n(o.overlap.sure)}쌍)`, ...Object.entries(o.overlap.why).sort((a, b) => b[1] - a[1]).map(([k, v]) => `      ${k}: ${n(v)}`),
  `  보이는데 지나가짐       ${n(o.counts.walkthrough)}개 물건  (칸 ${n(c.cellsOpen)} / 살핀 칸 ${n(c.cellsChecked)}, 사람이 실제로 들어가는 칸 ${n(c.cellsOpenReached)})`, `  안 보이는데 막힘        ${n(o.counts.wall)}곳  (칸 ${n(c.invisibleCells)}, 그보다 작은 것 ${n((c.smallPieces.wall || [0])[0])}곳)`, `  걸어서 못 가는 빈 땅    ${n(o.counts.pocket)}곳  (${n(o.reach.unreached / 4)} m2, 그보다 작은 것 ${n(o.reach.small)}곳)`, `  입구가 막힘            ${n(o.counts.arrival)}곳`, `  땅이 잘려 보임         ${n(o.counts.cut)}곳`, ...(o.counts.data ? [`  깨진 자료              ${n(o.counts.data)}개`] : []), '',
  '[사람이 볼 것]', `  물건 가장자리가 열림     ${n(o.counts.graze)}개 물건 (사람이 그 속에 들어가지는 못함)`, ...(o.overlap.closedWood ? [`  주의: 막힌 숲 속에서 겹침  ${n(o.overlap.closedWood)}쌍 (걸어 들어갈 수 없는 땅의 나무와 덤불끼리)`] : []), ...(o.overlap.set ? [`  주의: 던전 묶음 안에서 파고듦  ${n(o.overlap.set)}쌍 (한 장면으로 만들어 잘라 낸 것끼리. 화면에서 어색한지만 본다)`] : []), `  바위끼리 기댐          ${n(o.overlap.lean)}쌍`, `  지나가질지도           ${n(o.counts.walkmaybe)}개 물건 (발자리 자료가 실제보다 큰 물건)`, `  물건 사이 틈이 막힘     ${n(o.counts.gap)}곳 (칸 ${n(c.gapCells)})`, `  산 가장자리가 티 안 남   ${n(o.counts.edge)}곳 (칸 ${n(c.edgeCells)})`, `  검은 바닥을 걸음        ${n(o.counts.black)}곳 (칸 ${n(c.blackCells)})`, `  바위 그림의 밑동을 밟음  바위 ${n(c.apronRocks)}개 (칸 ${n(c.apronCells)})`, '',
  ...fieldText(o.fields), `[괜찮은 것] 벽 이음매 ${n(o.overlap.joint)}, 닿기만 한 쌍 ${n(o.overlap.touching)}, 막지 않아도 되는 낮은 물건 ${n(c.lowSkipped)}`, ...(Object.keys(o.guessedFeet).length ? [`발자리 자료가 없거나 낡아 어림한 물건 ${Object.keys(o.guessedFeet).length}가지 (report.json 의 guessedFeet)`] : []), ...o.warnings.map(q => '주의: ' + q)].join('\n'); }

function main() {
  const a = process.argv.slice(2), opt = {}; let dir = path.join(__dirname, '../../rpg/world'); for (let i = 0; i < a.length; i++) if (a[i] === '--no-shots') opt.noShots = 1; else if (a[i].startsWith('--')) { if (a[i + 1] === undefined) throw new Error(a[i] + ' 뒤에 값이 없다'); opt[a[i].slice(2)] = a[++i]; } else dir = a[i];
  const out = opt.out || path.join(process.cwd(), 'mapcheck-out'); fs.mkdirSync(out, { recursive: true }); const r = run(dir, opt), o = report(r), W = worst(r.list, +(opt.shots || 20));
  const esc = s => /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s, rows = r.list.slice().sort((p, q) => KIND[q.kind][1] - KIND[p.kind][1] || (p.kind < q.kind ? -1 : p.kind > q.kind ? 1 : KIND[q.kind][2](q) - KIND[p.kind][2](p)));
  fs.writeFileSync(path.join(out, 'problems.csv'), '\ufeff' + ['종류,꼭 고칠 것,x,z,블록,나쁜 정도,물건 1,물건 2,설명', ...rows.map(q => [KIND[q.kind][0], KIND[q.kind][1] ? '예' : '', q.x.toFixed(2), q.z.toFixed(2), Math.floor(q.x / B) + '_' + Math.floor(q.z / B), KIND[q.kind][2](q).toFixed(2), nm(q.a), nm(q.b), describe(q)].map(s => esc(String(s))).join(','))].join('\n') + '\n');
  o.worst = W.map((q, i) => ({ no: i + 1, kind: KIND[q.kind][0], x: +q.x.toFixed(2), z: +q.z.toFixed(2), text: describe(q) })); fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(o, null, 1));
  if (r.fields.length) fieldFiles(out, r.fields);
  let t = text(o); fs.writeFileSync(path.join(out, 'report.txt'), t + '\n\n가장 나쁜 ' + W.length + '곳\n' + o.worst.map(q => `  ${q.no}. ${q.kind} (${q.x}, ${q.z})  ${q.text}`).join('\n') + '\n'); console.log(t);
  const py = !opt.noShots && python(); if (py && W.length) { const f = path.join(out, 'scenes.json'); fs.writeFileSync(f, JSON.stringify(W.map(q => scene(r, q)))); const s = cp.spawnSync(py, [path.join(__dirname, 'shots.py'), path.resolve(dir), f, path.join(out, 'shots')], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } }); if (s.status !== 0) console.error('shots.py: ' + s.stderr); else fs.rmSync(f); }
  console.log(`\n결과 폴더: ${out}`); process.exitCode = o.fail ? 1 : 0;
}
if (require.main === module) main();
module.exports = { run, report, worst, scene, text, KIND, pick };
