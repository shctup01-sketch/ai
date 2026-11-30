/* 초소 시뮬레이션의 규칙. 화면과 무관해서 브라우저와 Node 양쪽에서 돈다.
   The rules of the outpost: people with needs who decide for themselves what to do next, resources that someone has to
   fetch and carry, buildings the player places. Nothing here draws anything. */
(function (root, factory) { if (typeof module === 'object' && module.exports) module.exports = factory(); else root.SIM = factory(); })(typeof self !== 'undefined' ? self : this, function () {
'use strict';
const DAY = 480, HOUR = DAY / 24;                       // one day is eight minutes at normal speed
const DAYS_PER_YEAR = 4;                                // one day a season: a child is grown in about ten hours of play
const SEASONS = ['봄', '여름', '가을', '겨울'];
const RES = { wood: '나무', scrap: '고철', iron: '철광석', food: '식재료', meal: '식사' };
const TOOLS = { axe: '도끼', pick: '곡괭이' };
const TECH = { tools: { n: '개량 도구', ds: '채집 속도 +25%', cost: 150 }, medicine: { n: '응급 처치', ds: '다친 주민의 회복 +50%', cost: 150 }, weapons: { n: '무기 손질', ds: '좀비에게 주는 피해 +25%', cost: 180 }, compost: { n: '퇴비 만들기', ds: '텃밭 수확 +50%', cost: 150 } };
const BUILD = {
  fire:    { n: '모닥불 취사장', w: 3, d: 3, cost: { wood: 4 }, work: 12, ds: '밥을 짓고, 저녁에 모여 앉는 곳' },
  storage: { n: '창고', w: 4, d: 3, cost: { wood: 10 }, work: 30, ds: '모은 자원을 쌓아 두는 곳' },
  shelter: { n: '숙소', w: 5, d: 2.6, cost: { wood: 16, scrap: 8 }, work: 70, beds: 4, ds: '잠자리 네 개 · 맨바닥보다 훨씬 잘 쉰다' },
  diner:   { n: '식당', w: 5, d: 4, cost: { wood: 20, scrap: 6 }, work: 60, ds: '배고픈 주민이 와서 앉아 먹는다 · 여덟 자리 · 기분이 더 좋아진다' },
  smithy:  { n: '대장간', w: 4, d: 3, cost: { wood: 14, scrap: 12 }, work: 60, ds: '대장장이가 나무 1, 철광석 2로 도끼와 곡괭이를 만든다 · 장비 창고가 있어야 한다' },
  armory:  { n: '장비 창고', w: 3, d: 3, cost: { wood: 12, scrap: 4 }, work: 30, ds: '도끼와 곡괭이를 열 자루까지 보관 · 나무꾼과 광부가 꺼내 쓰면 1.6배 빨리 캔다' },
  clinic:  { n: '병원', w: 5, d: 3, cost: { wood: 18, scrap: 10 }, work: 70, ds: '다친 주민 셋이 누워 치료받는다 · 훨씬 빨리 낫는다' },
  school:  { n: '학교', w: 5, d: 4, cost: { wood: 22, scrap: 6 }, work: 80, ds: '주민이 하루 한 번 들러 맡은 일의 능력을 기른다' },
  tower:   { n: '감시탑', w: 2, d: 2, cost: { wood: 14, scrap: 6 }, work: 40, ds: '경비가 올라가 멀리서 좀비를 쏜다 · 위에 있는 동안은 공격받지 않는다' },
  spike:   { n: '가시 방벽', w: 4, d: 0.8, cost: { wood: 6, scrap: 2 }, work: 12, ds: '길을 막고, 곁을 스치는 좀비를 다치게 한다' },
  lab:     { n: '연구소', w: 4, d: 3, cost: { wood: 18, scrap: 16 }, work: 80, ds: '연구원이 연구해 도구·치료·무기·농사를 개선한다' },
  farm:    { n: '텃밭', w: 5, d: 4, cost: { wood: 6 }, work: 24, ds: '농부가 씨를 뿌려 식재료를 거둔다 · 겨울에는 쉰다' },
};
const JOBS = { woodcutter: '나무꾼', forager: '채집꾼', scavenger: '고철 수집꾼', farmer: '농부', builder: '건설꾼', cook: '요리사', miner: '광부', smith: '대장장이', researcher: '연구원', scout: '탐색꾼', guard: '경비', hauler: '짐꾼' };
const JOB_SKILL = { woodcutter: 'body', forager: 'sense', scavenger: 'sense', farmer: 'hand', builder: 'hand', cook: 'hand', miner: 'body', smith: 'hand', researcher: 'sense', scout: 'sense', guard: 'body', hauler: 'body' };
const NODE = { tree: { r: 'wood', amt: 10, per: 6, carry: 4, n: '나무' }, bush: { r: 'food', amt: 6, per: 5, carry: 5, n: '열매 덤불' }, scrap: { r: 'scrap', amt: 18, per: 7, carry: 4, n: '고철 더미' }, ore: { r: 'iron', amt: 30, per: 9, carry: 3, n: '철광석 바위' } };
const SURN = ['김', '이', '박', '최', '정', '강', '조', '윤', '장', '임', '한', '오'], NAME_M = ['민수', '준서', '도현', '성훈', '태윤', '지호', '영철', '상우', '현우', '동건'], NAME_F = ['하늘', '서연', '지민', '수아', '은지', '미영', '정자', '유나', '소희', '다은'];
const TRAITS = ['부지런함', '느긋함', '용감함', '겁 많음', '다정함', '무뚝뚝함', '손재주', '튼튼함'];
const WALK = 1.25, RUNTIME_KEYS = ['users', 'busy', 'nav', 'navK', 'doorT'];

function rng(S) { S.seed = (S.seed * 1664525 + 1013904223) >>> 0; return S.seed / 4294967296; }
const rr = (S, a, b) => a + rng(S) * (b - a), pk = (S, a) => a[Math.floor(rng(S) * a.length)], clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

function newPerson(S, o) { const sex = o.sex || (rng(S) < 0.5 ? 'm' : 'f');
  return Object.assign({ id: S.nextId++, name: pk(S, SURN) + pk(S, sex === 'm' ? NAME_M : NAME_F), sex, age: o.age || Math.round(rr(S, 20, 42)), job: 'hauler', x: rr(S, -3, 3), z: rr(S, 2, 5), a: 0,
    needs: { hunger: rr(S, 60, 90), energy: rr(S, 65, 95), social: rr(S, 50, 80) }, mood: 60, health: 100, carry: null, task: null, thought: '', trait: pk(S, TRAITS),
    skill: { body: Math.round(rr(S, 2, 8)), hand: Math.round(rr(S, 2, 8)), sense: Math.round(rr(S, 2, 8)) }, rel: {}, bed: null, combat: { lv: 1, xp: 0, kills: 0 }, look: Math.floor(rng(S) * 1e6) }, o, { sex }); }

function create(seed) {
  const S = { v: 1, seed: (seed || 12345) >>> 0, t: 7 * HOUR, nextId: 1, people: [], buildings: [], nodes: [], stock: { wood: 12, scrap: 6, iron: 0, food: 10, meal: 6 }, tools: { axe: 0, pick: 0 }, tech: { cur: null, pts: 0, done: {} }, log: [], zombies: [], speed: 1, stats: { gathered: {}, built: 0, meals: 0 } };
  addBuilding(S, 'fire', 0, 0, 0, true); addBuilding(S, 'storage', 6, -3, 0, true); addBuilding(S, 'shelter', -6.5, -2.5, 0, true);
  const jobs = ['woodcutter', 'forager', 'scout', 'scavenger', 'builder', 'cook'], sexes = ['m', 'f', 'm', 'f', 'm', 'f'];
  jobs.forEach((j, i) => S.people.push(newPerson(S, { job: j, sex: sexes[i] })));
  const used = new Set(); for (const p of S.people) { while (used.has(p.name)) p.name = pk(S, SURN) + pk(S, p.sex === 'm' ? NAME_M : NAME_F); used.add(p.name); }
  // the land around: stands of trees, berry bushes nearer in, wrecks and scrap further out
  for (let c = 0; c < 9; c++) { const a = rr(S, 0, 6.283), r = rr(S, 20, 42), cx = Math.cos(a) * r, cz = Math.sin(a) * r, k = Math.round(rr(S, 5, 10)); for (let i = 0; i < k; i++) addNode(S, 'tree', cx + rr(S, -6, 6), cz + rr(S, -6, 6)); }
  for (let i = 0; i < 16; i++) { const a = rr(S, 0, 6.283), r = rr(S, 13, 34); addNode(S, 'bush', Math.cos(a) * r, Math.sin(a) * r); }
  for (let i = 0; i < 7; i++) { const a = rr(S, 0, 6.283), r = rr(S, 24, 44); addNode(S, 'scrap', Math.cos(a) * r, Math.sin(a) * r); }
  addOre(S);
  note(S, '컨테이너 두 개와 모닥불 하나. 여섯 명이 이곳을 초소로 삼았다.');
  return S; }
function addOre(S) { for (let i = 0; i < 7; i++) { const a = rr(S, 0, 6.283), r = rr(S, 30, 48); addNode(S, 'ore', Math.cos(a) * r, Math.sin(a) * r); } }
function addNode(S, kind, x, z) { if (Math.hypot(x, z) < 11) return null; const n = { id: S.nextId++, kind, x, z, amt: NODE[kind].amt, grow: 0 }; S.nodes.push(n); return n; }
// picks the right particle for the word before it: 나무을(를) -> 나무를, 숙소이(가) -> 숙소가
function josa(text) { return String(text).replace(/([가-힣])(\([^)]*\))?(을\(를\)|이\(가\)|은\(는\))/g, (m, ch, paren, j) => { const fin = (ch.charCodeAt(0) - 0xAC00) % 28 !== 0; return ch + (paren || '') + { '을(를)': fin ? '을' : '를', '이(가)': fin ? '이' : '가', '은(는)': fin ? '은' : '는' }[j]; }); }
function note(S, text, kind) { text = josa(text); S.log.push({ t: S.t, text, kind: kind || '' }); if (S.log.length > 200) S.log.shift(); }

/* ---- time ---- */
const dayOf = S => Math.floor(S.t / DAY), hourOf = S => (S.t % DAY) / HOUR, seasonOf = S => dayOf(S) % DAYS_PER_YEAR, yearOf = S => Math.floor(dayOf(S) / DAYS_PER_YEAR) + 1;
const isNight = S => { const h = hourOf(S); return h >= 21.5 || h < 5.5; }, isEvening = S => { const h = hourOf(S); return h >= 18 && h < 21.5; };
const clock = S => { const h = hourOf(S); return `${String(Math.floor(h)).padStart(2, '0')}:${String(Math.floor(h % 1 * 6) * 10).padStart(2, '0')}`; };

/* ---- buildings ---- */
function addBuilding(S, kind, x, z, rot, done) { const B = BUILD[kind]; if (!B) return null; const b = { id: S.nextId++, kind, x, z, rot: rot || 0, done: !!done, prog: done ? B.work : 0, got: {}, beds: B.beds ? Array(B.beds).fill(0) : null, crop: kind === 'farm' ? { st: 'empty', g: 0 } : null }; S.buildings.push(b); return b; }
const footprint = (b) => { const B = BUILD[b.kind], q = Math.abs(Math.sin(b.rot)) > 0.7; return { w: q ? B.d : B.w, d: q ? B.w : B.d }; };
function canPlace(S, kind, x, z, rot) { const B = BUILD[kind]; if (!B) return '없는 건물이에요'; if (Math.hypot(x, z) > 60) return '초소에서 너무 멀어요'; const f = footprint({ kind, rot: rot || 0 });
  for (const b of S.buildings) { const g = footprint(b); if (Math.abs(b.x - x) < (f.w + g.w) / 2 + 0.6 && Math.abs(b.z - z) < (f.d + g.d) / 2 + 0.6) return '다른 건물과 겹쳐요'; }
  for (const n of S.nodes) if (n.amt > 0 && Math.abs(n.x - x) < f.w / 2 + 0.8 && Math.abs(n.z - z) < f.d / 2 + 0.8) return `${NODE[n.kind].n}가 있는 자리예요`; return ''; }
function place(S, kind, x, z, rot) { const why = canPlace(S, kind, x, z, rot); if (why) return { ok: false, why }; const b = addBuilding(S, kind, x, z, rot, false); note(S, `${BUILD[kind].n} 자리를 정했다.`, 'build'); return { ok: true, b }; }
function demolish(S, id) { const i = S.buildings.findIndex(b => b.id === id); if (i < 0) return { ok: false, why: '없는 건물이에요' }; const b = S.buildings[i], B = BUILD[b.kind];
  if (b.done && S.buildings.filter(x => x.kind === b.kind && x.done).length <= 1 && (b.kind === 'fire' || b.kind === 'storage')) return { ok: false, why: `하나뿐인 ${B.n}은(는) 철거할 수 없어요` };
  const back = {}; for (const [r, n] of Object.entries(B.cost)) { const k = Math.floor((b.done ? n : (b.got[r] || 0)) * (b.done ? 0.5 : 1)); if (k) { S.stock[r] = (S.stock[r] || 0) + k; back[r] = k; } }
  for (const p of S.people) { if (p.bed === b.id) p.bed = null; if (p.task && p.task.b === b.id) dropTask(S, p); }
  S.buildings.splice(i, 1); note(S, `${B.n}을(를) 철거했다.`, 'build'); return { ok: true, back }; }
const sites = S => S.buildings.filter(b => !b.done), done = (S, kind) => S.buildings.filter(b => b.done && b.kind === kind);
const nearest = (list, p) => { let best = null, bd = 1e9; for (const o of list) { const d = dist(o, p); if (d < bd) { bd = d; best = o; } } return best; };
function siteNeeds(b) { const B = BUILD[b.kind]; for (const [r, n] of Object.entries(B.cost)) if ((b.got[r] || 0) + (b.coming && b.coming[r] || 0) < n) return r; return null; }
const siteReady = b => Object.entries(BUILD[b.kind].cost).every(([r, n]) => (b.got[r] || 0) >= n);

/* ---- finding a way: finished buildings are solid; people walk round them and go in and out by the door ---- */
const SOLID = { shelter: [5, 2.5], storage: [4, 3], fire: [1.5, 1.5], farm: [5, 4], diner: [5, 4], smithy: [4, 3], armory: [3, 3], clinic: [5, 3], school: [5, 4], tower: [2, 2], spike: [4, 0.8], lab: [4, 3] }, DOOR = { shelter: [-1.4, 1.25], clinic: [-1.4, 1.5], school: [-1.4, 2.0] }, PAD = 0.42;
const front = b => loc(b, 0, BUILD[b.kind].d / 2 + 0.75), tech = (S, k) => !!(S.tech && S.tech.done[k]);
let CUR = null;
function loc(b, lx, lz) { const c = Math.cos(b.rot), s = Math.sin(b.rot); return { x: b.x + lx * c + lz * s, z: b.z - lx * s + lz * c }; }
function rectOf(b, pad) { const d = SOLID[b.kind]; if (!d) return null; const q = Math.abs(Math.sin(b.rot)) > 0.7, w = (q ? d[1] : d[0]) / 2 + pad, h = (q ? d[0] : d[1]) / 2 + pad; return { x0: b.x - w, x1: b.x + w, z0: b.z - h, z1: b.z + h, b }; }
const inRect = (r, x, z) => x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1;
function segHits(ax, az, bx, bz, r) { let t0 = 0, t1 = 1; const dx = bx - ax, dz = bz - az; for (const [pp, q] of [[-dx, ax - r.x0], [dx, r.x1 - ax], [-dz, az - r.z0], [dz, r.z1 - az]]) { if (Math.abs(pp) < 1e-9) { if (q <= 0) return false; } else { const t = q / pp; if (pp < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; } } } return t1 - t0 > 1e-4; }
const doorPts = b => { const d = b.done && DOOR[b.kind]; return d ? { in: loc(b, d[0], d[1] - 0.75), out: loc(b, d[0], d[1] + 0.85) } : null; };
function route(S, ax, az, bx, bz, enter) {   // enter: the one building this walk is allowed to end inside (a bed, a farm row)
  const rects = S.buildings.map(b => rectOf(b, PAD)).filter(Boolean); let pre = [], post = []; let goal = { x: bx, z: bz };
  for (const r of rects) { if (r.b.id === enter || !inRect(r, bx, bz)) continue; const dl = bx - r.x0, dr = r.x1 - bx, dn = bz - r.z0, df = r.z1 - bz, m = Math.min(dl, dr, dn, df); if (m === dl) bx = r.x0 - 0.1; else if (m === dr) bx = r.x1 + 0.1; else if (m === dn) bz = r.z0 - 0.1; else bz = r.z1 + 0.1; goal = { x: bx, z: bz }; }   // a spot inside a wall is not a place to stand: stop just outside it
  for (const r of rects) { const a = inRect(r, ax, az), g = inRect(r, bx, bz), d = doorPts(r.b); if (a && g) return [goal];
    if (a) { if (d) { pre = [d.in, d.out]; ax = d.out.x; az = d.out.z; } else r.skip = 1; }
    if (g) { if (d) { post = [d.in, goal]; bx = d.out.x; bz = d.out.z; } else r.skip = 1; } }
  const live = rects.filter(r => !r.skip), blocked = (x0, z0, x1, z1) => live.some(r => segHits(x0, z0, x1, z1, r)), end = { x: bx, z: bz };
  if (!blocked(ax, az, bx, bz)) return pre.concat([end], post);
  const N = [{ x: ax, z: az }, end]; for (const r of live) for (const [x, z] of [[r.x0 - 0.12, r.z0 - 0.12], [r.x1 + 0.12, r.z0 - 0.12], [r.x0 - 0.12, r.z1 + 0.12], [r.x1 + 0.12, r.z1 + 0.12]]) if (!live.some(q => inRect(q, x, z))) N.push({ x, z });
  const n = N.length, dist = new Array(n).fill(1e9), prev = new Array(n).fill(-1), seen = new Array(n).fill(false); dist[0] = 0;
  for (;;) { let u = -1; for (let i = 0; i < n; i++) if (!seen[i] && (u < 0 || dist[i] < dist[u])) u = i; if (u < 0 || dist[u] >= 1e9 || u === 1) break; seen[u] = true;
    for (let v = 0; v < n; v++) { if (seen[v]) continue; const d = dist[u] + Math.hypot(N[u].x - N[v].x, N[u].z - N[v].z); if (d < dist[v] && !blocked(N[u].x, N[u].z, N[v].x, N[v].z)) { dist[v] = d; prev[v] = u; } } }
  const mid = []; if (prev[1] >= 0) for (let i = 1; i > 0; i = prev[i]) mid.unshift(N[i]); else mid.push(end);
  return pre.concat(mid, post); }

/* ---- people: what to do next ---- */
function setJob(S, id, job) { const p = S.people.find(x => x.id === id); if (!p || !JOBS[job]) return false; if (p.job !== job) { p.job = job; dropTask(S, p); if (p.tool) { S.tools[p.tool]++; p.tool = null; } note(S, `${p.name}에게 ${JOBS[job]} 일을 맡겼다.`); } return true; }
function dropTask(S, p) { const t = p.task; if (!t) return; if (t.node) { const n = S.nodes.find(x => x.id === t.node); if (n) n.users = Math.max(0, (n.users || 0) - 1); } if (t.k === 'haul' && t.b) { const b = S.buildings.find(x => x.id === t.b); if (b && b.coming) b.coming[t.r] = Math.max(0, (b.coming[t.r] || 0) - t.n); }
  if (t.k === 'farm' || t.k === 'craft' || t.k === 'research') { const b = S.buildings.find(x => x.id === t.b); if (b) b.user = 0; } if (t.k === 'equip') S.tools[t.tool]++; if (t.k === 'watch') { const b = S.buildings.find(x => x.id === t.b); leaveTower(p, b); } if (t.k === 'cook') S.cooking = 0; p.task = null; }
function go(p, x, z, dt, enter) { return walkTo(p, x, z, WALK * (p.carry ? 0.85 : 1) * (p.needs.energy < 15 ? 0.7 : 1) * dt, enter); }
function walkTo(p, x, z, sp, enter) { const key = Math.round(x * 3) + ',' + Math.round(z * 3); if (p.navK !== key || !p.nav || !p.nav.length) { p.navK = key; p.nav = route(CUR, p.x, p.z, x, z, enter); }
  while (p.nav.length) { const w = p.nav[0], last = p.nav.length === 1, tx = w.x, tz = w.z, dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz); if (d <= (last ? Math.max(0.35, sp) : sp)) { p.x = tx; p.z = tz; sp -= d; p.nav.shift(); if (last) { p.navK = null; p.moving = false; return true; } continue; } p.x += dx / d * sp; p.z += dz / d * sp; p.a = Math.atan2(dx, dz); p.moving = true; return false; }
  p.navK = null; p.moving = false; return true; }
const workRate = p => (0.7 + p.skill[JOB_SKILL[p.job] || 'body'] * 0.06) * (p.mood < 30 ? 0.75 : p.mood > 75 ? 1.1 : 1) * (p.needs.hunger < 20 ? 0.7 : 1);
const spot = (b, i, r) => ({ x: b.x + Math.cos(i * 2.4) * r, z: b.z + Math.sin(i * 2.4) * r });
const LOGS = [[0.5, 2.15], [2.6, 2.15], [4.5, 2.15]], SEAT_GAP = 0.5;
function seatPos(b, i) { const [a, r] = LOGS[i >> 1], side = i & 1 ? 1 : -1, lx = Math.cos(a) * r - Math.sin(a) * SEAT_GAP * side, lz = Math.sin(a) * r + Math.cos(a) * SEAT_GAP * side, c = Math.cos(b.rot), sn = Math.sin(b.rot); return { x: b.x + lx * c + lz * sn, z: b.z - lx * sn + lz * c }; }
function takeSeat(S, b, p) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.b === b.id && q.task.seat !== undefined && q.task.seat >= 0).map(q => q.task.seat)); let best = -1, bd = 1e9; for (let i = 0; i < LOGS.length * 2; i++) { if (used.has(i)) continue; const s = seatPos(b, i), d = Math.hypot(s.x - p.x, s.z - p.z); if (d < bd) { bd = d; best = i; } } return best; }
const GROUND = [1.25, 1.85, 3.25, 3.85, 5.35, 5.95, 0.0, 1.55, 3.55, 5.65];   // angles round the fire that fall between the logs
function groundSpot(S, f, p, t) { if (t.gs === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.k === 'sleep' && q.task.gs !== undefined).map(q => q.task.gs)), rects = S.buildings.map(b => rectOf(b, 0.9)).filter(Boolean); t.gs = -1;
    for (let i = 0; i < GROUND.length * 2 && t.gs < 0; i++) { if (used.has(i)) continue; const a = GROUND[i % GROUND.length], r = i < GROUND.length ? (i < 6 ? 4.3 : 6.2) : 8 + (i % 3), x = f.x + Math.cos(a) * r, z = f.z + Math.sin(a) * r; if (!rects.some(q => q.b !== f && inRect(q, x, z))) t.gs = i; } }
  const i = Math.max(0, t.gs), a = GROUND[i % GROUND.length], r = i < GROUND.length ? (i < 6 ? 4.3 : 6.2) : 8 + (i % 3); return { x: f.x + Math.cos(a) * r, z: f.z + Math.sin(a) * r, a }; }
function leaveTower(p, b) { if (b) { b.user = 0; if (p.up) { const f = front(b); p.x = f.x; p.z = f.z; } } p.up = false; p.y = 0; }
function dinerSeat(b, i) { const row = i < 4 ? -1 : 1, s = loc(b, ((i % 4) - 1.5) * 1.0, row * 0.55); s.a = b.rot + (row < 0 ? Math.PI : 0); return s; }
function sitOrStand(S, B, p, t, dt) { if (B.kind === 'diner') { if (t.seat === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.b === B.id && q.task.seat >= 0).map(q => q.task.seat)); t.seat = -1; for (let i = 0; i < 8 && t.seat < 0; i++) if (!used.has(i)) t.seat = i; }
    if (t.seat >= 0) { const s = dinerSeat(B, t.seat); return go(p, s.x, s.z, dt, B.id); } const f = loc(B, ((p.id % 5) - 2) * 0.9, BUILD.diner.d / 2 + 0.8); return go(p, f.x, f.z, dt); }  if (t.seat === undefined) t.seat = takeSeat(S, B, p); const s = t.seat >= 0 ? seatPos(B, t.seat) : spot(B, p.id, 3.3); return go(p, s.x, s.z, dt); }

function choose(S, p) {
  const N = p.needs, fire = nearest(done(S, 'fire'), p), store = nearest(done(S, 'storage'), p);
  const eatAt = nearest(done(S, 'diner'), p) || fire, h = hourOf(S);
  if (N.hunger < 35 && eatAt && (S.stock.meal > 0 || S.stock.food > 0)) return { k: 'eat', b: eatAt.id, ph: 0 };
  const cl = S.buildings.find(b => b.done && b.kind === 'clinic' && S.people.filter(q => q.task && q.task.clinic === b.id).length < 3);
  if (p.health < (cl ? 60 : 45) && N.hunger > 30) return { k: 'sleep', ph: 0, hurt: 1, clinic: cl ? cl.id : 0 };
  if (N.energy < 14 || (isNight(S) && N.energy < 92)) return { k: 'sleep', ph: 0 };
  if (isEvening(S) && N.social < 70 && fire) return { k: 'chat', b: fire.id, t: rr(S, 25, 60), ph: 0 };
  if (N.hunger < 55 && eatAt && S.stock.meal > 0 && h > 11.5 && h < 13.5) return { k: 'eat', b: eatAt.id, ph: 0 };
  const sc = done(S, 'school')[0]; if (sc && p.studyDay !== dayOf(S) && h >= 9 + p.id % 6 && h < 17 && p.skill[JOB_SKILL[p.job] || 'body'] < 10) return { k: 'study', b: sc.id, ph: 0, t: 35 };
  if (S.stock.food + S.stock.meal < S.people.length && p.job !== 'forager' && p.job !== 'farmer' && p.job !== 'cook' && p.job !== 'guard') { const f = work(S, p, 'forager'); if (f) { p.hungryWork = 1; return f; } }   // when the stores are nearly empty everyone who can goes out to pick food
  return work(S, p, p.job) || (p.job !== 'builder' && p.job !== 'cook' ? work(S, p, 'builder') : null) || work(S, p, 'hauler') || { k: 'idle', t: rr(S, 6, 14), x: (fire ? fire.x : 0) + rr(S, -5, 5), z: (fire ? fire.z : 0) + rr(S, -5, 5), ph: 0 }; }
function work(S, p, job) {
  const store = nearest(done(S, 'storage'), p); if (!store) return null;
  const need = job === 'woodcutter' ? 'axe' : job === 'miner' ? 'pick' : null;
  if (need && p.job === job && p.tool !== need && S.tools[need] > 0) { const ar = nearest(done(S, 'armory'), p); if (ar) { S.tools[need]--; return { k: 'equip', b: ar.id, tool: need, ph: 0 }; } }
  if (job === 'woodcutter' || job === 'forager' || job === 'scavenger' || job === 'miner') { const kind = { woodcutter: 'tree', forager: 'bush', scavenger: 'scrap', miner: 'ore' }[job], n = nearest(S.nodes.filter(n => n.kind === kind && n.amt > 0 && (n.users || 0) < 1), p); if (!n) return null; n.users = (n.users || 0) + 1; return { k: 'gather', node: n.id, ph: 0, w: 0, got: 0 }; }
  if (job === 'builder' || job === 'hauler') { for (const b of sites(S).sort((a, c) => a.id - c.id)) { const r = siteNeeds(b); if (r && S.stock[r] > 0) { const n = Math.min(4, S.stock[r], BUILD[b.kind].cost[r] - (b.got[r] || 0) - (b.coming && b.coming[r] || 0)); if (n > 0) { b.coming = b.coming || {}; b.coming[r] = (b.coming[r] || 0) + n; return { k: 'haul', b: b.id, r, n, ph: 0, from: store.id }; } } }
    if (job === 'builder') for (const b of sites(S)) if (siteReady(b) && (b.workers || 0) < 2) return { k: 'build', b: b.id, ph: 0 }; return null; }
  if (job === 'scout') { const h = hourOf(S); if (h < 6 || h > 14.5 || p.needs.hunger < 55 || p.needs.energy < 55) return null; const a = rr(S, 0, 6.283); return { k: 'scout', ph: 0, x: Math.cos(a) * 62, z: Math.sin(a) * 62 }; }
  if (job === 'smith') { const sm = S.buildings.find(b => b.done && b.kind === 'smithy' && !b.user), ars = done(S, 'armory'); if (!sm || !ars.length) return null;
    const want = k => S.people.filter(q => q.job === (k === 'axe' ? 'woodcutter' : 'miner') && q.tool !== k).length + 1 - S.tools[k], k = want('pick') > want('axe') ? 'pick' : 'axe';
    if (want(k) <= 0 || S.tools.axe + S.tools.pick >= ars.length * 10 || S.stock.wood < 1 || (S.stock.iron || 0) < 2) return null; sm.user = p.id; return { k: 'craft', b: sm.id, from: store.id, tool: k, ph: 0, w: 0 }; }
  if (job === 'researcher') { const lab = S.buildings.find(b => b.done && b.kind === 'lab' && !b.user); if (!lab || !S.tech.cur) return null; lab.user = p.id; return { k: 'research', b: lab.id, ph: 0, t: rr(S, 45, 80) }; }
  if (job === 'guard') { const tw = S.buildings.find(b => b.done && b.kind === 'tower' && !b.user); if (tw) { tw.user = p.id; return { k: 'watch', b: tw.id, ph: 0, t: rr(S, 80, 140), cd: 1 }; }
    const f = nearest(done(S, 'fire'), p) || { x: 0, z: 0 }, a = rr(S, 0, 6.283), r = rr(S, 11, 15); return { k: 'patrol', x: f.x + Math.cos(a) * r, z: f.z + Math.sin(a) * r, t: rr(S, 8, 16), ph: 0 }; }
  if (job === 'cook') { const fire = nearest(done(S, 'fire'), p); if (!fire || S.cooking || S.stock.food < 2 || S.stock.meal >= S.people.length * 3) return null; S.cooking = p.id; return { k: 'cook', b: fire.id, from: store.id, ph: 0, w: 0 }; }
  if (job === 'farmer') { const winter = seasonOf(S) === 3; const f = S.buildings.find(b => b.done && b.kind === 'farm' && !b.user && (b.crop.st === 'ripe' || (b.crop.st === 'empty' && !winter) || (b.crop.st === 'grow' && b.crop.care < 1))); if (!f) return null; f.user = p.id; return { k: 'farm', b: f.id, ph: 0, w: 0 }; }
  return null; }

function act(S, p, dt) {
  const t = p.task, N = p.needs; p.moving = false; p.pose = 'idle';
  const B = t.b ? S.buildings.find(b => b.id === t.b) : null; if (t.b && !B) { dropTask(S, p); return; }
  if (t.k === 'fight') { const o = S.zombies.find(x => x.id === t.z && x.hp > 0); if (!o) { p.task = null; return; } const d = dist(o, p);
    if (d > 1.3) { p.thought = '좀비에게 달려드는 중'; const g = p.id * 2.4; walkTo(p, o.x + Math.cos(g) * 0.95, o.z + Math.sin(g) * 0.95, WALK * 2.2 * dt); }   // each comes at it from their own side instead of piling onto one spot
    else { p.thought = '좀비와 싸우는 중'; p.pose = 'fight'; p.a = Math.atan2(o.x - p.x, o.z - p.z); t.cd -= dt; if (t.cd <= 0) { t.cd = 1.15; const c = combatOf(p); o.hp -= (8 + c.lv * 2.5 + p.skill.body * 0.5) * rr(S, 0.8, 1.2) * (tech(S, 'weapons') ? 1.25 : 1); o.hit = S.t; o.tgt = p.id; gainXp(S, p, 4);
        if (o.hp <= 0) { killZ(S, p, o); p.task = null; } } } }
  else if (t.k === 'flee') { const f = nearest(done(S, 'fire'), p) || { x: 0, z: 0 }; p.thought = '좀비를 피해 초소로 달아나는 중'; walkTo(p, f.x + 2.5, f.z + 3.5, WALK * 2.4 * dt); }
  else if (t.k === 'equip') { p.thought = `장비 창고에서 ${TOOLS[t.tool]}을(를) 가지러 가는 중`; const f = front(B); if (go(p, f.x, f.z, dt)) { p.tool = t.tool; p.task = null; } }
  else if (t.k === 'craft') { const st = S.buildings.find(b => b.id === t.from) || nearest(done(S, 'storage'), p), T = TOOLS[t.tool];
    if (t.ph === 0) { p.thought = `${T} 만들 재료를 가지러 가는 중`; if (!st) { dropTask(S, p); return; } const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { if (S.stock.wood < 1 || (S.stock.iron || 0) < 2) { dropTask(S, p); return; } S.stock.wood--; S.stock.iron -= 2; p.carry = { r: 'iron', n: 2 }; t.ph = 1; } }
    else if (t.ph === 1) { p.thought = '재료를 대장간으로 나르는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) { p.carry = null; t.ph = 2; } }
    else if (t.ph === 2) { p.thought = `${T}을(를) 벼리는 중`; p.pose = 'smith'; p.a = Math.atan2(B.x - p.x, B.z - p.z); B.busy = S.t; t.w += dt * workRate(p); if (t.w >= 30) { B.user = 0; p.carry = { r: 'tool', n: 1 }; t.ph = 3; } }
    else { const ar = nearest(done(S, 'armory'), p); p.thought = `다 만든 ${T}을(를) 장비 창고로 가져가는 중`; const f = ar ? front(ar) : null; if (!ar || go(p, f.x, f.z, dt)) { S.tools[t.tool]++; S.stats.tools = (S.stats.tools || 0) + 1; note(S, `${p.name}이(가) ${T}을(를) 한 자루 만들었다.`, 'good'); p.carry = null; p.task = null; } } }
  else if (t.k === 'research') { const T = TECH[S.tech.cur]; if (!T) { dropTask(S, p); return; } if (t.ph === 0) { p.thought = '연구소로 가는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) t.ph = 1; }
    else { p.thought = `${T.n}을(를) 연구하는 중`; p.pose = 'lab'; p.a = Math.atan2(B.x - p.x, B.z - p.z); S.tech.pts += dt * workRate(p); t.t -= dt; if (S.tech.pts >= T.cost) { S.tech.done[S.tech.cur] = 1; S.tech.cur = null; S.tech.pts = 0; note(S, `연구 완료: ${T.n} (${T.ds})`, 'good'); dropTask(S, p); } else if (t.t <= 0) dropTask(S, p); } }
  else if (t.k === 'study') { if (t.ph === 0) { p.thought = '학교로 가는 중'; const f = loc(B, ((p.id % 4) - 1.5) * 1.0, ((p.id >> 2) % 2) * 1.3 - 0.9); if (go(p, f.x, f.z, dt, B.id)) t.ph = 1; }
    else { p.thought = '학교에서 배우는 중'; t.t -= dt; if (t.t <= 0) { p.studyDay = dayOf(S); const k = JOB_SKILL[p.job] || 'body'; p.learn = (p.learn || 0) + 0.34; if (p.learn >= 1 && p.skill[k] < 10) { p.learn -= 1; p.skill[k]++; note(S, `${p.name}이(가) 학교에서 배워 ${{ body: '힘', hand: '손재주', sense: '눈썰미' }[k]}이(가) 올랐다 (${p.skill[k]}).`, 'good'); } p.task = null; } } }
  else if (t.k === 'watch') { if (t.ph === 0) { p.thought = '감시탑으로 가는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) { t.ph = 1; p.x = B.x; p.z = B.z; p.y = 3.05; p.up = true; } }
    else { p.thought = '감시탑에서 망을 보는 중'; p.pose = 'aim'; let o = null, bd = 24; for (const z of S.zombies) if (z.hp > 0) { const d = dist(z, p); if (d < bd) { bd = d; o = z; } } t.cd -= dt;
      if (o) { p.thought = '감시탑에서 좀비를 쏘는 중'; p.a = Math.atan2(o.x - p.x, o.z - p.z); if (t.cd <= 0) { t.cd = 2.4; const c = combatOf(p); o.hp -= (9 + c.lv * 2) * rr(S, 0.7, 1.2) * (tech(S, 'weapons') ? 1.25 : 1); o.hit = S.t; S.shot = { t: S.t, x0: p.x, z0: p.z, x1: o.x, z1: o.z }; gainXp(S, p, 3); if (o.hp <= 0) killZ(S, p, o); } }
      t.t -= dt; if (t.t <= 0 && !o) dropTask(S, p); } }
  else if (t.k === 'patrol') { if (t.ph === 0) { p.thought = '초소 둘레를 순찰하는 중'; if (go(p, t.x, t.z, dt)) t.ph = 1; } else { p.thought = '주변을 살피는 중'; t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'idle') { p.thought = '잠깐 쉬는 중'; if (go(p, t.x, t.z, dt)) { t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'gather') { const n = t.ph === 2 ? null : S.nodes.find(x => x.id === t.node), D = n && NODE[n.kind]; if (t.ph !== 2 && !n) { p.task = null; return; }
    if (t.ph === 0) { p.thought = `${D.n}${n.kind === 'scrap' ? '로' : n.kind === 'tree' ? '를 베러' : n.kind === 'ore' ? '를 캐러' : '을 따러'} 가는 중`; const off = { tree: 0.8, bush: 0.72, scrap: 1.55, ore: 1.05 }[n.kind]; if (go(p, n.x + off, n.z + off, dt)) t.ph = 1; }   // on the side the camera looks from, so the work can be seen
    else if (t.ph === 1) { p.thought = { tree: '나무를 베는 중', bush: '열매를 따는 중', scrap: '쓸 만한 고철을 고르는 중', ore: '철광석을 캐는 중' }[n.kind]; p.pose = n.kind === 'tree' ? 'chop' : n.kind === 'ore' ? 'mine' : n.kind === 'bush' ? 'reach' : 'rummage'; n.busy = S.t; p.a = Math.atan2(n.x - p.x, n.z - p.z); t.w += dt * workRate(p) * ((n.kind === 'tree' && p.tool === 'axe') || (n.kind === 'ore' && p.tool === 'pick') ? 1.6 : 1) * (tech(S, 'tools') ? 1.25 : 1); if (t.w >= D.per) { t.w = 0; if (n.amt > 0) { n.amt--; t.got++; } if (t.got >= D.carry || n.amt <= 0) { n.users = Math.max(0, (n.users || 0) - 1); t.node2 = t.node; t.node = null; if (n.amt <= 0) { n.grow = 0; } p.carry = t.got ? { r: D.r, n: t.got } : null; t.ph = 2; } } }
    else { const st = nearest(done(S, 'storage'), p); if (!st || !p.carry) { p.task = null; return; } p.thought = `${RES[p.carry.r]}을(를) 창고로 나르는 중`; { const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { S.stock[p.carry.r] = (S.stock[p.carry.r] || 0) + p.carry.n; S.stats.gathered[p.carry.r] = (S.stats.gathered[p.carry.r] || 0) + p.carry.n; p.carry = null; p.task = null; } } } }
  else if (t.k === 'haul') { const st = S.buildings.find(b => b.id === t.from) || nearest(done(S, 'storage'), p); if (!st) { dropTask(S, p); return; }
    if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}에 쓸 ${RES[t.r]}을(를) 가지러 가는 중`; if (go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { const n = Math.min(t.n, S.stock[t.r] || 0); if (n <= 0) { dropTask(S, p); return; } S.stock[t.r] -= n; B.coming[t.r] = Math.max(0, (B.coming[t.r] || 0) - (t.n - n)); t.n = n; p.carry = { r: t.r, n }; t.ph = 1; } }
    else { p.thought = `${RES[t.r]}을(를) ${BUILD[B.kind].n} 터로 나르는 중`; if (go(p, B.x, B.z + footprint(B).d / 2 + 0.8, dt)) { B.got[t.r] = (B.got[t.r] || 0) + t.n; B.coming[t.r] = Math.max(0, (B.coming[t.r] || 0) - t.n); p.carry = null; p.task = null; } } }
  else if (t.k === 'build') { if (B.done) { p.task = null; return; } if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}을(를) 지으러 가는 중`; const s = spot(B, p.id, Math.max(footprint(B).w, footprint(B).d) / 2 + 0.7); if (go(p, s.x, s.z, dt)) { t.ph = 1; B.workers = (B.workers || 0) + 1; } }
    else { p.thought = `${BUILD[B.kind].n}을(를) 짓는 중`; p.pose = 'build'; p.a = Math.atan2(B.x - p.x, B.z - p.z); B.prog += dt * workRate(p); if (B.prog >= BUILD[B.kind].work) { B.done = true; B.workers = 0; delete B.coming; S.stats.built++; note(S, `${BUILD[B.kind].n}이(가) 완성됐다.`, 'build'); for (const q of S.people) if (q.task && q.task.k === 'build' && q.task.b === B.id) q.task = null; } } }
  else if (t.k === 'cook') { const st = S.buildings.find(b => b.id === t.from);
    if (t.ph === 0) { p.thought = '식재료를 가지러 가는 중'; if (!st) { dropTask(S, p); return; } if (go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { const n = Math.min(4, S.stock.food); if (n < 2) { dropTask(S, p); return; } S.stock.food -= n; p.carry = { r: 'food', n }; t.ph = 1; } }
    else if (t.ph === 1) { p.thought = '식재료를 취사장으로 나르는 중'; if (go(p, loc(B, 0.98, 0).x, loc(B, 0.98, 0).z, dt, B.id)) { t.n = p.carry.n; p.carry = null; t.ph = 2; } }
    else { p.thought = '밥을 짓는 중'; p.pose = 'cook'; p.a = Math.atan2(B.x - p.x, B.z - p.z); t.w += dt * workRate(p); if (t.w >= 18) { const made = Math.round(t.n * 1.5); S.stock.meal += made; S.stats.meals += made; S.cooking = 0; p.task = null; } } }
  else if (t.k === 'farm') { const c = B.crop; if (t.ph === 0) { p.thought = '텃밭으로 가는 중'; if (go(p, B.x, B.z + footprint(B).d / 2 - 0.4, dt, B.id)) t.ph = 1; }
    else { p.pose = 'tend'; p.a = Math.atan2(B.x - p.x, B.z - p.z); t.w += dt * workRate(p); if (c.st === 'ripe') { p.thought = '다 익은 작물을 거두는 중'; if (t.w >= 20) { { const n = tech(S, 'compost') ? 18 : 12; p.carry = { r: 'food', n }; c.st = 'empty'; c.g = 0; B.user = 0; p.task = { k: 'gather', ph: 2, got: n }; } note(S, `${p.name}이(가) 텃밭에서 작물을 거뒀다.`, 'farm'); } }
      else if (c.st === 'empty') { p.thought = '씨를 뿌리는 중'; if (t.w >= 14) { c.st = 'grow'; c.g = 0; c.care = 1; B.user = 0; p.task = null; } }
      else { p.thought = '밭을 돌보는 중'; if (t.w >= 10) { c.care = 1; B.user = 0; p.task = null; } } } }
  else if (t.k === 'scout') {
    if (t.ph === 0) { p.thought = '초소 밖으로 탐색을 떠나는 중'; if (go(p, t.x, t.z, dt)) { t.ph = 1; t.t = rr(S, 0.2, 0.34) * DAY; p.away = true; } }
    else if (t.ph === 1) { p.thought = '초소 밖을 탐색하는 중'; t.t -= dt; if (t.t <= 0) { p.away = false; const kind = pk(S, ['scrap', 'scrap', 'food', 'wood', 'iron']), n = Math.round(rr(S, 5, 9) * (0.8 + p.skill.sense * 0.05)); p.carry = { r: kind, n }; t.ph = 2; S.stats.trips = (S.stats.trips || 0) + 1;
        gainXp(S, p, 6); if (rng(S) < 0.2) { p.health = Math.max(8, p.health - rr(S, 8, 22) * (1 - Math.min(0.5, (combatOf(p).lv - 1) * 0.05))); note(S, `${p.name}이(가) 탐색 중에 좀비와 마주쳐 다쳤다.`, 'bad'); }
        const chance = S.people.length < 8 ? 0.3 : S.people.length < 16 ? 0.18 : S.people.length < 30 ? 0.08 : 0;   // now and then someone is found out there and walks back with the scout
        if (rng(S) < chance) { const q = newPerson(S, { age: Math.round(rr(S, 16, 52)), x: p.x + 1, z: p.z + 1 }); q.needs.hunger = rr(S, 15, 40); q.needs.energy = rr(S, 25, 55); q.task = { k: 'follow', who: p.id }; q.from = '탐색'; S.people.push(q); t.found = q.id; } } }
    else { const st = nearest(done(S, 'storage'), p); p.thought = t.found ? '만난 생존자와 함께 초소로 돌아오는 중' : `탐색에서 구한 ${RES[p.carry ? p.carry.r : 'scrap']}을(를) 들고 돌아오는 중`; if (!st || go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { if (p.carry) { S.stock[p.carry.r] = (S.stock[p.carry.r] || 0) + p.carry.n; S.stats.gathered[p.carry.r] = (S.stats.gathered[p.carry.r] || 0) + p.carry.n; }
        const q = t.found && S.people.find(x => x.id === t.found); note(S, q ? `${p.name}이(가) 탐색에서 만난 생존자 ${q.name}(${q.age}세)을(를) 데려왔다. 초소 식구가 ${S.people.length}명이 됐다.` : `${p.name}이(가) 탐색에서 ${RES[p.carry.r]} ${p.carry.n}개를 구해 돌아왔다.`, q ? 'join' : ''); if (q) { p.rel[q.id] = 25; q.rel[p.id] = 40; q.task = null; } p.carry = null; p.task = null; } } }
  else if (t.k === 'follow') { const who = S.people.find(x => x.id === t.who); if (!who || !who.task || who.task.k !== 'scout') { p.task = null; return; } p.thought = '낯선 초소로 따라가는 중'; go(p, who.x - Math.sin(who.a) * 1.2, who.z - Math.cos(who.a) * 1.2, dt); }
  else if (t.k === 'eat') { if (t.ph === 0) { p.thought = B.kind === 'diner' ? '식당으로 밥 먹으러 가는 중' : '밥 먹으러 가는 중'; if (sitOrStand(S, B, p, t, dt)) { if (S.stock.meal > 0) { S.stock.meal--; t.good = 1; } else if (S.stock.food > 0) { S.stock.food--; t.good = 0; } else { p.task = null; return; } t.ph = 1; t.t = 10; } }
    else { p.thought = t.good ? '따뜻한 밥을 먹는 중' : '날것을 씹는 중'; p.pose = t.seat >= 0 ? 'sit' : 'idle'; p.a = B.kind === 'diner' && t.seat >= 0 ? dinerSeat(B, t.seat).a : Math.atan2(B.x - p.x, B.z - p.z); t.t -= dt; if (t.t <= 0) { N.hunger = clamp(N.hunger + (t.good ? 70 : 36), 0, 100); p.mood = clamp(p.mood + (t.good ? (B.kind === 'diner' ? 6 : 3) : -4), 0, 100); meet(S, p, 4, 2); p.task = null; } } }
  else if (t.k === 'chat') { if (t.ph === 0) { p.thought = '모닥불가로 가는 중'; if (sitOrStand(S, B, p, t, dt)) t.ph = 1; } else { p.thought = t.seat >= 0 ? '모닥불가에 앉아 이야기하는 중' : '모닥불가에 서서 이야기하는 중'; p.pose = t.seat >= 0 ? 'sit' : 'talk'; p.a = Math.atan2(B.x - p.x, B.z - p.z); N.social = clamp(N.social + dt * 0.9, 0, 100); t.t -= dt; if (t.t <= 0 || N.social > 96) { meet(S, p, 4, 3); p.task = null; } } }
  else if (t.k === 'sleep') { if (t.ph === 0) { if (!p.bed || !S.buildings.find(b => b.id === p.bed && b.done)) { p.bed = null; for (const b of done(S, 'shelter')) { const i = b.beds.indexOf(0); if (i >= 0) { b.beds[i] = p.id; p.bed = b.id; break; } } }
      const c = t.clinic ? S.buildings.find(x => x.id === t.clinic && x.done) : null; if (c && t.ci === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.clinic === c.id).map(q => q.task.ci)); t.ci = [0, 1, 2].find(i => !used.has(i)); if (t.ci === undefined) t.ci = 0; } if (!c) t.clinic = 0;
      const b = c || (p.bed && S.buildings.find(x => x.id === p.bed)), f = nearest(done(S, 'fire'), p), i = b && !c ? b.beds.indexOf(p.id) : 0, bp = c ? loc(c, (t.ci - 1) * 1.4, 0.45) : b ? loc(b, (i - 1.5) * 1.05, 0.45) : groundSpot(S, f || { x: 0, z: 0 }, p, t), tx = bp.x, tz = bp.z; t.la = b ? b.rot : Math.atan2(Math.cos(bp.a), Math.sin(bp.a)); p.thought = c ? '병원으로 가는 중' : b ? '자러 가는 중' : '잘 곳이 없어 모닥불 곁에 눕는 중'; if (go(p, tx, tz, dt, b ? b.id : 0)) { t.ph = 1; t.bed = !!b; } }
    else { p.thought = t.clinic ? '병원에서 치료받는 중' : t.hurt ? '다쳐서 누워 쉬는 중' : t.bed ? '자는 중' : '맨바닥에서 자는 중'; p.pose = 'sleep'; p.a = t.la; N.energy = clamp(N.energy + dt * 100 / (0.3 * DAY) * (t.bed ? 1 : 0.62), 0, 100); if (!t.bed) p.mood = clamp(p.mood - dt * 0.012, 0, 100); if (t.hurt ? (p.health > (t.clinic ? 92 : 75) || N.hunger < 25) : (N.energy >= 99 || (!isNight(S) && N.energy > 60) || N.hunger < 12)) p.task = null; } }
}

/* ---- zombies: they drift about the land, come at whoever they notice, and at night a pack heads for the fire ---- */
const Z_ROAM = 0.5, Z_CHASE = 1.2;
const combatOf = p => p.combat || (p.combat = { lv: 1, xp: 0, kills: 0 });
const inBed = p => !!(p.task && p.task.k === 'sleep' && p.task.ph === 1 && p.task.bed);
const hidden = p => p.away || p.up || inBed(p) || (p.task && p.task.k === 'study' && p.task.ph === 1) || (p.task && (p.task.k === 'scout' || p.task.k === 'follow'));
function gainXp(S, p, n) { const c = combatOf(p); c.xp += n; while (c.xp >= c.lv * 40) { c.xp -= c.lv * 40; c.lv++; note(S, `${p.name}의 전투력이 ${c.lv}단계가 됐다.`, 'good'); } }
function killZ(S, p, o) { o.hp = 0; o.dead = 0; o.moving = false; S.stats.kills = (S.stats.kills || 0) + 1; if (p) { const c = combatOf(p); c.kills = (c.kills || 0) + 1; gainXp(S, p, 10); p.mood = clamp(p.mood + 2, 0, 100); note(S, `${p.name}이(가) 좀비를 쓰러뜨렸다.`, 'kill'); } else note(S, '좀비가 가시 방벽에 걸려 쓰러졌다.', 'kill'); }
function spawnZombie(S, x, z, raid) { const hp = Math.min(90, 40 + dayOf(S) * 2), o = { id: S.nextId++, x, z, a: 0, hp, max: hp, st: raid ? 'raid' : 'roam', cd: 0, wt: 0, look: Math.floor(rng(S) * 1e6) }; S.zombies.push(o); return o; }
function hurt(S, p, dmg) { p.health = clamp(p.health - dmg * (1 - Math.min(0.5, (combatOf(p).lv - 1) * 0.05)), 0, 100); p.hurtT = S.t; p.mood = clamp(p.mood - 1.5, 0, 100); if (p.task && p.task.k === 'sleep') dropTask(S, p); }
function stepZombies(S, dt) { const Z = S.zombies || (S.zombies = []), day = dayOf(S), night = isNight(S), home = done(S, 'fire')[0] || { x: 0, z: 0 };
  S.zt = (S.zt || 0) - dt; if (S.zt <= 0) { S.zt = rr(S, 45, 95); const want = Math.min(10, 3 + Math.floor(day * 0.5)) + (night ? 2 : 0); if (Z.filter(o => o.hp > 0 && o.st === 'roam').length < want) { const a = rr(S, 0, 6.283), r = rr(S, 50, 60); spawnZombie(S, home.x + Math.cos(a) * r, home.z + Math.sin(a) * r, false); } }
  if (day >= 1 && hourOf(S) >= 22.5 && S.raidDay !== day) { S.raidDay = day; const n = Math.min(6, 1 + Math.floor(day * 0.5)), a = rr(S, 0, 6.283); for (let i = 0; i < n; i++) { const b = a + rr(S, -0.2, 0.2), r = rr(S, 44, 54); spawnZombie(S, home.x + Math.cos(b) * r, home.z + Math.sin(b) * r, true); } note(S, `밤이 깊어지자 좀비 ${n}마리가 초소 쪽으로 다가온다.`, 'bad'); }
  let close = false; const spikes = S.buildings.filter(b => b.done && b.kind === 'spike').map(b => rectOf(b, 0.95));
  for (const o of Z) { if (o.hp <= 0) { o.dead = (o.dead || 0) + dt; continue; }
    if (spikes.some(r => inRect(r, o.x, o.z))) { o.hp -= 7 * dt; if (S.t - (o.hit || 0) > 0.6) o.hit = S.t; if (o.hp <= 0) { killZ(S, null, o); continue; } } o.cd = Math.max(0, o.cd - dt); o.moving = false; o.pose = 'idle'; if (dist(o, home) < 15) close = true;
    let tg = o.tgt ? S.people.find(p => p.id === o.tgt) : null; if (tg && (hidden(tg) || dist(tg, o) > 24)) tg = null;
    o.lk = (o.lk || 0) - dt; if (!tg || o.lk <= 0) { o.lk = 1; let bd = tg ? dist(tg, o) - 1.5 : o.st === 'raid' ? 13 : 10; for (const p of S.people) { if (hidden(p)) continue; const d = dist(p, o); if (d < bd) { bd = d; tg = p; } } }
    o.tgt = tg ? tg.id : 0;
    if (tg) { if (dist(tg, o) > 1.05) { walkTo(o, tg.x, tg.z, Z_CHASE * dt); o.chase = 1; } else { o.a = Math.atan2(tg.x - o.x, tg.z - o.z); o.pose = 'attack'; if (o.cd <= 0) { o.cd = 1.7; o.swing = S.t; hurt(S, tg, rr(S, 4, 7.5)); } } }
    else { o.chase = 0; o.wt -= dt; if (o.wt <= 0 || o.wx === undefined) { o.wt = rr(S, 14, 32); const a = rr(S, 0, 6.283), r = o.st === 'raid' ? (o.arr ? rr(S, 4, 11) : 3) : night ? rr(S, 14, 46) : rr(S, 20, 56); o.wx = home.x + Math.cos(a) * r; o.wz = home.z + Math.sin(a) * r; }
      if (walkTo(o, o.wx, o.wz, Z_ROAM * (o.st === 'raid' && !o.arr ? 1.7 : 1) * dt)) { if (o.st === 'raid') { if (!o.arr) o.wt = 0; o.arr = 1; } } } }
  if (close && S.t - (S.alarm || -999) > 90) { S.alarm = S.t; note(S, '좀비가 초소 가까이 들어왔다!', 'bad'); } if (close) S.alarmT = S.t;
  if (Z.some(o => o.hp <= 0 && o.dead > 40)) S.zombies = Z.filter(o => !(o.hp <= 0 && o.dead > 40)); }
// whether to stand and fight or run for the fire: guards and the brave go to meet it, most people only fight near home or when cornered
function threat(S, p) { const Z = S.zombies; if (!Z || !Z.length || p.away || p.up) return; const t = p.task, k = t && t.k; if (k === 'scout' || k === 'follow') return; const c = combatOf(p);
  if (k === 'fight' && p.health >= 28) { const o = Z.find(x => x.id === t.z && x.hp > 0); if (o && dist(o, p) < 14) return; }
  const brave = p.job === 'guard' || p.trait === '용감함' || c.lv >= 3, asleep = k === 'sleep' && t.ph === 1, called = S.t - (S.alarmT || -999) < 5;
  let z = null, bd = asleep ? (called && brave && p.health >= 45 ? 16 : t.bed ? 0 : 4) : p.job === 'guard' ? 18 : 9; for (const o of Z) if (o.hp > 0) { const d = dist(o, p); if (d < bd) { bd = d; z = o; } }
  if (!z) { if (k === 'fight' || k === 'flee') p.task = null; return; }
  const home = nearest(done(S, 'fire'), p), nearHome = home && dist(home, p) < 11, timid = p.trait === '겁 많음' && p.job !== 'guard';
  const fight = p.health < 28 ? bd < 1.5 : timid ? bd < 1.8 || (nearHome && bd < 4) : brave || nearHome || bd < 2.4, want = fight ? 'fight' : 'flee';
  if (k === want) { if (fight) t.z = z.id; return; } if (k === 'flee' && !fight) return;
  dropTask(S, p); p.carry = null; p.busyT = 0; p.task = fight ? { k: 'fight', z: z.id, cd: 0.5 } : { k: 'flee' }; }
// two people near each other warm to one another a little; this is what later grows into friendship and more
function meet(S, p, range, gain) { for (const q of S.people) { if (q === p || dist(p, q) > range) continue; p.rel[q.id] = clamp((p.rel[q.id] || 0) + gain * (p.trait === '다정함' ? 1.4 : p.trait === '무뚝뚝함' ? 0.7 : 1), -100, 100); } }

/* ---- one tick ---- */
function step(S, dt) {
  CUR = S; const d0 = dayOf(S); S.t += dt;
  for (const p of S.people) { const N = p.needs, asleep = p.task && p.task.k === 'sleep' && p.task.ph === 1;
    N.hunger = clamp(N.hunger - dt * 100 / (0.62 * DAY) * (asleep ? 0.45 : 1), 0, 100); if (!asleep) N.energy = clamp(N.energy - dt * 100 / (0.9 * DAY), 0, 100); N.social = clamp(N.social - dt * 100 / (1.3 * DAY), 0, 100);
    if (N.hunger <= 0) { p.health = clamp(p.health - dt * 100 / (1.5 * DAY), 0, 100); if (!p.starveNote) { p.starveNote = 1; note(S, `${p.name}이(가) 굶주리고 있다.`, 'bad'); } } else { p.starveNote = 0; if (p.health < 100 && N.hunger > 50) p.health = clamp(p.health + dt * 100 / (3 * DAY) * (asleep ? (p.task.clinic ? 7 : 3) * (tech(S, 'medicine') ? 1.5 : 1) : 1), 0, 100); }
    const target = clamp(20 + N.hunger * 0.3 + N.energy * 0.2 + N.social * 0.2 + (p.bed ? 8 : 0) + (p.health - 100) * 0.3, 0, 100); p.mood += (target - p.mood) * Math.min(1, dt / 60);
    threat(S, p); const had = !!p.carry;
    if (p.busyT > 0) { p.busyT -= dt; p.moving = false; p.pose = p.busyPose; }   // a moment to bend and pick the load up or set it down
    else { if (!p.task) p.task = choose(S, p); if (p.task) act(S, p, dt); if (!!p.carry !== had && !p.away && !p.up) { p.busyT = 1.1; p.busyPose = p.carry ? 'take' : 'put'; } }
    if (p.task && p.task.k !== 'sleep' && p.task.k !== 'eat' && p.task.k !== 'scout' && p.task.k !== 'follow' && p.task.k !== 'fight' && p.task.k !== 'flee' && N.hunger < 18 && (S.stock.meal > 0 || S.stock.food > 0) && !p.carry) dropTask(S, p);   // hunger interrupts work
    if (p.task && p.task.k !== 'sleep' && p.task.k !== 'eat' && p.task.k !== 'scout' && p.task.k !== 'follow' && p.task.k !== 'fight' && p.task.k !== 'flee' && N.energy < 6 && !p.carry) dropTask(S, p); }
  for (const b of S.buildings) if (b.crop && b.crop.st === 'grow') { const winter = seasonOf(S) === 3; if (!winter) b.crop.g += dt * (b.crop.care > 0 ? 1 : 0.4); b.crop.care = Math.max(0, (b.crop.care || 0) - dt / (0.45 * DAY)); if (b.crop.g >= 1.2 * DAY) b.crop.st = 'ripe'; }
  for (const b of S.buildings) { if (!b.done) continue; const d = doorPts(b); if (d && S.people.some(p => !p.away && (Math.hypot(p.x - d.out.x, p.z - d.out.z) < 1.25 || Math.hypot(p.x - d.in.x, p.z - d.in.z) < 1.0) && p.moving)) b.doorT = S.t; }   // a door stands open while someone is passing through it
  stepZombies(S, dt);
  if (dayOf(S) !== d0) newDay(S);
  const dead = S.people.filter(p => p.health <= 0); for (const p of dead) { dropTask(S, p); for (const b of S.buildings) if (b.beds) b.beds = b.beds.map(x => x === p.id ? 0 : x); const bit = p.hurtT !== undefined && S.t - p.hurtT < 30; note(S, bit ? `${p.name}(${p.age}세)이(가) 좀비에게 당해 숨을 거뒀다.` : `${p.name}(${p.age}세)이(가) 굶주림 끝에 숨을 거뒀다.`, 'death'); S.people.splice(S.people.indexOf(p), 1); for (const q of S.people) q.mood = clamp(q.mood - 8, 0, 100); (S.graves = S.graves || []).push({ name: p.name, age: p.age, day: dayOf(S) + 1, why: bit ? '좀비' : '굶주림' }); }
}
function newDay(S) { const d = dayOf(S), s = seasonOf(S);
  if (s === 0 && d > 0) { for (const p of S.people) p.age++; note(S, `${yearOf(S)}년째 봄이 왔다. 모두 한 살을 먹었다.`, 'time'); } else note(S, `${SEASONS[s]}이(가) 됐다.`, 'time');
  for (const n of S.nodes) { if (n.kind === 'bush' && s !== 3 && n.amt < NODE.bush.amt) n.amt = Math.min(NODE.bush.amt, n.amt + 3); if (n.kind === 'tree' && n.amt <= 0) { n.grow = (n.grow || 0) + 1; if (n.grow >= 8) { n.amt = NODE.tree.amt; n.grow = 0; } } } }
function setResearch(S, k) { if (!TECH[k] || S.tech.done[k]) return false; if (S.tech.cur !== k) { S.tech.cur = k; S.tech.pts = 0; note(S, `${TECH[k].n} 연구를 시작한다.`); } return true; }
function run(S, seconds, dt) { dt = dt || 0.5; for (let t = 0; t < seconds; t += dt) step(S, dt); return S; }
// a save keeps the facts and drops the scratch work; people simply decide again what to do when it is loaded
function save(S) { return JSON.stringify(S, (k, v) => k === 'task' ? null : RUNTIME_KEYS.includes(k) || k === 'coming' || k === 'workers' || k === 'user' || k === 'moving' || k === 'pose' || k === 'lk' || k === 'shot' ? undefined : v); }
function load(str) { const S = JSON.parse(str); S.cooking = 0; S.zombies = S.zombies || []; for (const o of S.zombies) { o.nav = null; o.navK = null; } S.stock.iron = S.stock.iron || 0; S.tools = S.tools || { axe: 0, pick: 0 }; S.tech = S.tech || { cur: null, pts: 0, done: {} }; if (!S.nodes.some(n => n.kind === 'ore')) addOre(S); for (const p of S.people) { p.y = 0; p.up = false; } for (const p of S.people) { p.task = null; p.carry = null; p.away = false; p.nav = null; p.navK = null; } return S; }

return { TECH, TOOLS, setResearch, front, josa, route, loc, LOGS, SEAT_GAP, DAY, HOUR, DAYS_PER_YEAR, SEASONS, RES, BUILD, JOBS, NODE, create, step, run, place, canPlace, demolish, setJob, save, load, dayOf, hourOf, seasonOf, yearOf, isNight, isEvening, clock, footprint, sites, siteReady, note };
});
