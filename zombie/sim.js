/* 초소 시뮬레이션의 규칙. 화면과 무관해서 브라우저와 Node 양쪽에서 돈다.
   The rules of the outpost: people with needs who decide for themselves what to do next, resources that someone has to
   fetch and carry, buildings the player places. Nothing here draws anything. */
(function (root, factory) { if (typeof module === 'object' && module.exports) module.exports = factory(); else root.SIM = factory(); })(typeof self !== 'undefined' ? self : this, function () {
'use strict';
const DAY = 480, HOUR = DAY / 24;                       // one day is eight minutes at normal speed
const DAYS_PER_YEAR = 4;                                // one day a season: a child is grown in about ten hours of play
const SEASONS = ['봄', '여름', '가을', '겨울'];
const RES = { wood: '나무', scrap: '고철', iron: '철광석', parts: '부품', food: '식재료', meat: '고기', meal: '식사' };
const TOOLS = { axe: '도끼', pick: '곡괭이', bow: '활', arrows: '화살' }, TOOL_DUR = { axe: 60, pick: 50, bow: 40 }, NEED = { woodcutter: 'axe', miner: 'pick', hunter: 'bow', guard: 'bow' }, CRAFT = { axe: { wood: 1, iron: 2 }, pick: { wood: 1, iron: 2 }, bow: { wood: 2, scrap: 1 }, arrows: { wood: 1, iron: 1 } };
const ROLES = { fire: ['cook'], diner: ['cook'], storage: ['hauler'], farm: ['farmer'], smithy: ['smith'], armory: ['hauler'], clinic: ['doctor', 'nurse'], school: ['teacher'], tower: ['guard'], lab: ['researcher'], lodge: ['hunter'], hall: ['clerk'], generator: ['engineer'], pump: ['engineer'], partstore: ['hauler'], incinerator: ['hauler'], factory: ['engineer'], radio: ['engineer'] };
const TECH = { tools: { n: '개량 도구', ds: '채집 속도 +25%', cost: 150 }, medicine: { n: '응급 처치', ds: '다친 주민의 회복 +50%', cost: 150 }, weapons: { n: '무기 손질', ds: '좀비에게 주는 피해 +25%', cost: 180 }, compost: { n: '퇴비 만들기', ds: '텃밭 수확 +50%', cost: 150 }, power: { n: '발전 기술', ds: '발전기와 물 펌프를 지을 수 있다', cost: 160 }, spear: { n: '창 설계', ds: '공장에서 창을 만들 수 있다 · 든 사람은 좀비에게 1.5배 피해', cost: 140 }, armor: { n: '보호구 설계', ds: '공장에서 보호구를 만들 수 있다 · 입은 사람은 덜 다친다', cost: 160 }, radio: { n: '무전 기술', ds: '무전탑을 세울 수 있다 · 다른 생존자들과 연락이 닿는다', cost: 300 }, vehicle: { n: '차량 정비', ds: '공장에서 탐색 차량을 만들 수 있다 · 탐색이 두 배 빠르고 두 배 많이 싣고 온다', cost: 220 } };
const PRODUCTS = { spear: { n: '창', cost: { wood: 2, iron: 2 }, work: 25 }, armor: { n: '보호구', cost: { scrap: 4, iron: 2 }, work: 35 }, vehicle: { n: '탐색 차량', cost: { scrap: 20, iron: 6, parts: 8 }, work: 120 } };
const BUILD = {
  fire:    { n: '모닥불 취사장', w: 3, d: 3, cost: { wood: 4 }, work: 12, ds: '밥을 짓고, 저녁에 모여 앉는 곳' },
  storage: { n: '창고', w: 4, d: 3, cost: { wood: 10 }, work: 30, ds: '모은 자원을 쌓아 두는 곳' },
  shelter: { n: '숙소', w: 5, d: 2.6, cost: { wood: 16, scrap: 8 }, work: 70, beds: 4, ds: '잠자리 네 개 · 맨바닥보다 훨씬 잘 쉰다 · 빈 잠자리와 식량이 넉넉하면 생존자가 찾아온다' },
  diner:   { n: '식당', w: 7, d: 4, cost: { wood: 24, scrap: 8 }, work: 70, ds: '요리사가 주방에서 요리하고, 주민은 줄 서서 받아 식탁에서 먹는다 · 여덟 자리' },
  smithy:  { n: '대장간', w: 4, d: 3, cost: { wood: 14, scrap: 12 }, work: 60, ds: '대장장이가 도끼·곡괭이(나무 1, 철광석 2), 활(나무 2, 고철 1), 화살을 만든다 · 장비 창고가 있어야 한다' },
  armory:  { n: '장비 창고', w: 3, d: 3, cost: { wood: 12, scrap: 4 }, work: 30, ds: '도끼·곡괭이·활을 열 개까지, 화살을 보관 · 장비는 쓰면 닳고, 부러지면 여기서 새로 꺼낸다' },
  clinic:  { n: '병원', w: 5, d: 3, cost: { wood: 18, scrap: 10 }, work: 70, ds: '다친 주민 셋이 누워 치료받는다 · 의사와 간호사가 있으면 훨씬 빨리 낫는다' },
  lodge:   { n: '사냥꾼 초소', w: 3, d: 3, cost: { wood: 12, scrap: 2 }, work: 30, ds: '사냥꾼이 여기서 채비해 밖에서 고기를 잡아 온다 · 활과 화살이 있으면 두 배' },
  hall:    { n: '마을 회관', w: 5, d: 4, cost: { wood: 26, scrap: 8 }, work: 80, ds: '촌장이 주민의 집을 배정하는 곳 · 서기가 있으면 모두의 기분이 조금 오른다' },
  partstore: { n: '부품 창고', w: 3, d: 3, cost: { wood: 10, scrap: 6 }, work: 30, ds: '탐색꾼이 찾아온 부품을 스무 개까지 보관한다' },
  generator: { n: '발전기', w: 2, d: 2, cost: { scrap: 12, parts: 5 }, work: 50, tech: 1, need: 'power', ds: '발전 기술 연구 필요 · 엔지니어가 짓고 돌본다 · 나무를 태워 전기를 만든다 · 연구·대장간·병원이 빨라지고 밤이 밝아진다' },
  incinerator: { n: '소각장', w: 3, d: 3, cost: { wood: 4, scrap: 10 }, work: 40, ds: '짐꾼이 좀비 시체를 끌고 와 태운다 · 시체를 반나절 넘게 두면 썩어서 병이 돈다' },
  factory: { n: '공장', w: 6, d: 4, cost: { wood: 20, scrap: 24, parts: 4 }, work: 100, ds: '연구로 설계한 창·보호구·탐색 차량을 엔지니어가 만든다' },
  radio:   { n: '무전탑', w: 2, d: 2, cost: { scrap: 30, iron: 10, parts: 12 }, work: 120, tech: 1, need: 'radio', ds: '무전 기술 연구 필요 · 전기가 들어오면 다른 생존자들과 연락이 닿는다' },
  pump:    { n: '물 펌프', w: 2, d: 2, cost: { scrap: 8, parts: 3 }, work: 40, tech: 1, need: 'power', ds: '발전 기술 연구 필요 · 엔지니어가 짓고 돌본다 · 텃밭이 빨리 자라고 음식이 더 많이 나온다' },
  school:  { n: '학교', w: 5, d: 4, cost: { wood: 22, scrap: 6 }, work: 80, ds: '주민이 하루 한 번 들러 맡은 일의 능력을 기른다' },
  tower:   { n: '감시탑', w: 2, d: 2, cost: { wood: 14, scrap: 6 }, work: 40, ds: '경비가 올라가 멀리서 좀비를 쏜다 · 위에 있는 동안은 공격받지 않는다' },
  spike:   { n: '가시 방벽', w: 4, d: 0.8, cost: { wood: 6, scrap: 2 }, work: 12, ds: '길을 막고, 곁을 스치는 좀비를 다치게 한다' },
  lab:     { n: '연구소', w: 4, d: 3, cost: { wood: 18, scrap: 16 }, work: 80, ds: '연구원이 연구해 도구·치료·무기·농사를 개선한다' },
  farm:    { n: '텃밭', w: 5, d: 4, cost: { wood: 6 }, work: 24, ds: '농부가 씨를 뿌려 식재료를 거둔다 · 겨울에는 쉰다' },
};
const JOBS = { woodcutter: '나무꾼', forager: '채집꾼', scavenger: '고철 수집꾼', farmer: '농부', builder: '건설꾼', cook: '요리사', miner: '광부', hunter: '사냥꾼', smith: '대장장이', engineer: '엔지니어', researcher: '연구원', doctor: '의사', nurse: '간호사', teacher: '교사', clerk: '서기', scout: '탐색꾼', guard: '경비', hauler: '짐꾼', child: '아이' };
const JOB_SKILL = { woodcutter: 'body', forager: 'sense', scavenger: 'sense', farmer: 'hand', builder: 'hand', cook: 'hand', miner: 'body', hunter: 'sense', smith: 'hand', engineer: 'hand', researcher: 'sense', doctor: 'hand', nurse: 'hand', teacher: 'sense', clerk: 'sense', scout: 'sense', guard: 'body', hauler: 'body' };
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
    skill: { body: Math.round(rr(S, 2, 8)), hand: Math.round(rr(S, 2, 8)), sense: Math.round(rr(S, 2, 8)) }, rel: {}, bed: null, loyal: 60, combat: { lv: 1, xp: 0, kills: 0 }, look: Math.floor(rng(S) * 1e6) }, o, { sex }); }

function create(seed) {
  const S = { v: 1, seed: (seed || 12345) >>> 0, t: 7 * HOUR, nextId: 1, people: [], buildings: [], nodes: [], stock: { wood: 12, scrap: 6, iron: 0, parts: 0, food: 10, meat: 0, meal: 6 }, tools: { axe: 0, pick: 0, bow: 0 }, arrows: 0, orders: [], gear: { spear: 0, armor: 0 }, vehicles: 0, vehOut: 0, tech: { cur: null, pts: 0, done: {} }, log: [], zombies: [], speed: 1, stats: { gathered: {}, built: 0, meals: 0 } };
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
function josa(text) { return String(text).replace(/([가-힣])(\([^)]*\))?(을\(를\)|이\(가\)|은\(는\)|와\(과\))/g, (m, ch, paren, j) => { const fin = (ch.charCodeAt(0) - 0xAC00) % 28 !== 0; return ch + (paren || '') + { '을(를)': fin ? '을' : '를', '이(가)': fin ? '이' : '가', '은(는)': fin ? '은' : '는', '와(과)': fin ? '과' : '와' }[j]; }); }
function note(S, text, kind, at) { text = josa(text); const l = { t: S.t, text, kind: kind || '' }; if (at) { l.x = +at.x.toFixed(1); l.z = +at.z.toFixed(1); } S.log.push(l); if (S.log.length > 200) S.log.shift(); }
// a little word that floats up where something was gained or happened; only for the screen, never saved
function fx(S, at, text, k) { (S.fx = S.fx || []).push({ x: at.x, z: at.z, text, k: k || '', t: S.t }); if (S.fx.length > 24) S.fx.shift(); }

/* ---- time ---- */
const dayOf = S => Math.floor(S.t / DAY), hourOf = S => (S.t % DAY) / HOUR, seasonOf = S => dayOf(S) % DAYS_PER_YEAR, yearOf = S => Math.floor(dayOf(S) / DAYS_PER_YEAR) + 1;
const isNight = S => { const h = hourOf(S); return h >= 21.5 || h < 5.5; }, isEvening = S => { const h = hourOf(S); return h >= 18 && h < 21.5; };
const clock = S => { const h = hourOf(S); return `${String(Math.floor(h)).padStart(2, '0')}:${String(Math.floor(h % 1 * 6) * 10).padStart(2, '0')}`; };

/* ---- buildings ---- */
function addBuilding(S, kind, x, z, rot, done) { const B = BUILD[kind]; if (!B) return null; const b = { id: S.nextId++, kind, x, z, rot: rot || 0, done: !!done, prog: done ? B.work : 0, got: {}, beds: B.beds ? Array(B.beds).fill(0) : null, crop: kind === 'farm' ? { st: 'empty', g: 0 } : null }; S.buildings.push(b); return b; }
const footprint = (b) => { const B = BUILD[b.kind], q = Math.abs(Math.sin(b.rot)) > 0.7; return { w: q ? B.d : B.w, d: q ? B.w : B.d }; };
function canPlace(S, kind, x, z, rot) { const B = BUILD[kind]; if (!B) return '없는 건물이에요'; if (Math.hypot(x, z) > 60) return '초소에서 너무 멀어요'; if (B.need && !(S.tech && S.tech.done[B.need])) return `${TECH[B.need].n} 연구가 먼저 필요해요`; const f = footprint({ kind, rot: rot || 0 });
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
const SOLID = { shelter: [5, 2.5], storage: [4, 3], fire: [1.5, 1.5], farm: [5, 4], diner: [7, 4], smithy: [4, 3], armory: [3, 3], clinic: [5, 3], school: [5, 4], tower: [2, 2], spike: [4, 0.8], lab: [4, 3], lodge: [3, 3], hall: [5, 4], partstore: [3, 3], generator: [2, 2], pump: [2, 2], incinerator: [3, 3], factory: [6, 4], radio: [2, 2] }, DOOR = { shelter: [-1.4, 1.25], clinic: [-1.4, 1.5], school: [-1.4, 2.0], hall: [-1.4, 2.0] }, PAD = 0.42;
const posted = (S, p, ok) => { const b = p.post && S.buildings.find(x => x.id === p.post); return b && ok(b) ? b : S.buildings.find(ok); };   // someone assigned to a building works there first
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
function setJob(S, id, job) { const p = S.people.find(x => x.id === id); if (!p || !JOBS[job] || job === 'child' || p.job === 'child') return false; if (p.job !== job) { p.job = job; dropTask(S, p); if (p.tool && NEED[job] !== p.tool) { if (p.dur > TOOL_DUR[p.tool] * 0.3) S.tools[p.tool]++; p.tool = null; } note(S, `${p.name}에게 ${JOBS[job]} 일을 맡겼다.`); } return true; }
function dropTask(S, p) { const t = p.task; if (!t) return; if (t.k === 'corpse') { const o = S.zombies.find(x => x.id === t.z); if (o) o.by = 0; } if (t.k === 'make') { const b = S.buildings.find(x => x.id === t.b); if (b) { b.user = 0; b.making = null; } if (t.took) { for (const [r, n] of Object.entries(PRODUCTS[t.item].cost)) S.stock[r] = (S.stock[r] || 0) + n; S.orders.unshift(t.item); } } if (t.k === 'scout' && t.car) { S.vehOut = Math.max(0, S.vehOut - 1); t.car = 0; } if (t.node) { const n = S.nodes.find(x => x.id === t.node); if (n) n.users = Math.max(0, (n.users || 0) - 1); } if (t.k === 'haul' && t.b) { const b = S.buildings.find(x => x.id === t.b); if (b && b.coming) b.coming[t.r] = Math.max(0, (b.coming[t.r] || 0) - t.n); }
  p.bowl = 0; if (t.k === 'farm' || t.k === 'craft' || t.k === 'research' || t.k === 'cook' || t.k === 'maintain' || t.k === 'desk') { const b = S.buildings.find(x => x.id === t.b); if (b) b.user = 0; } if (t.k === 'equip') S.tools[t.tool]++; if (t.k === 'watch') { const b = S.buildings.find(x => x.id === t.b); leaveTower(p, b); } p.task = null; }
function go(p, x, z, dt, enter) { return walkTo(p, x, z, WALK * (p.carry ? 0.85 : 1) * (p.needs.energy < 15 ? 0.7 : 1) * dt, enter); }
function walkTo(p, x, z, sp, enter) { const key = Math.round(x * 3) + ',' + Math.round(z * 3); if (p.navK !== key || !p.nav || !p.nav.length) { p.navK = key; p.nav = route(CUR, p.x, p.z, x, z, enter); }
  while (p.nav.length) { const w = p.nav[0], last = p.nav.length === 1, tx = w.x, tz = w.z, dx = tx - p.x, dz = tz - p.z, d = Math.hypot(dx, dz); if (d <= (last ? Math.max(0.35, sp) : sp)) { p.x = tx; p.z = tz; sp -= d; p.nav.shift(); if (last) { p.navK = null; p.moving = false; return true; } continue; } p.x += dx / d * sp; p.z += dz / d * sp; p.a = Math.atan2(dx, dz); p.moving = true; return false; }
  p.navK = null; p.moving = false; return true; }
const workRate = p => (0.7 + p.skill[JOB_SKILL[p.job] || 'body'] * 0.06) * (p.mood < 30 ? 0.75 : p.mood > 75 ? 1.1 : 1) * (p.needs.hunger < 20 ? 0.7 : 1) * (p.sick > 0 ? 0.6 : 1) * (CUR && (CUR.rallyUntil || 0) > CUR.t ? 1.3 : 1);
const spot = (b, i, r) => ({ x: b.x + Math.cos(i * 2.4) * r, z: b.z + Math.sin(i * 2.4) * r });
const LOGS = [[0.5, 2.15], [2.6, 2.15], [4.5, 2.15]], SEAT_GAP = 0.5;
function seatPos(b, i) { const [a, r] = LOGS[i >> 1], side = i & 1 ? 1 : -1, lx = Math.cos(a) * r - Math.sin(a) * SEAT_GAP * side, lz = Math.sin(a) * r + Math.cos(a) * SEAT_GAP * side, c = Math.cos(b.rot), sn = Math.sin(b.rot); return { x: b.x + lx * c + lz * sn, z: b.z - lx * sn + lz * c }; }
function takeSeat(S, b, p) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.b === b.id && q.task.seat !== undefined && q.task.seat >= 0).map(q => q.task.seat)); let best = -1, bd = 1e9; for (let i = 0; i < LOGS.length * 2; i++) { if (used.has(i)) continue; const s = seatPos(b, i), d = Math.hypot(s.x - p.x, s.z - p.z); if (d < bd) { bd = d; best = i; } } return best; }
const GROUND = [1.25, 1.85, 3.25, 3.85, 5.35, 5.95, 0.0, 1.55, 3.55, 5.65];   // angles round the fire that fall between the logs
function groundSpot(S, f, p, t) { if (t.gs === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.k === 'sleep' && q.task.gs !== undefined).map(q => q.task.gs)), rects = S.buildings.map(b => rectOf(b, 0.9)).filter(Boolean); t.gs = -1;
    for (let i = 0; i < GROUND.length * 2 && t.gs < 0; i++) { if (used.has(i)) continue; const a = GROUND[i % GROUND.length], r = i < GROUND.length ? (i < 6 ? 4.3 : 6.2) : 8 + (i % 3), x = f.x + Math.cos(a) * r, z = f.z + Math.sin(a) * r; if (!rects.some(q => q.b !== f && inRect(q, x, z))) t.gs = i; } }
  const i = Math.max(0, t.gs), a = GROUND[i % GROUND.length], r = i < GROUND.length ? (i < 6 ? 4.3 : 6.2) : 8 + (i % 3); return { x: f.x + Math.cos(a) * r, z: f.z + Math.sin(a) * r, a }; }
function wear(S, p, n) { if (!p.tool) return; p.dur = (p.dur === undefined ? TOOL_DUR[p.tool] : p.dur) - n; if (p.dur <= 0) { note(S, `${p.name}의 ${TOOLS[p.tool]}이(가) 닳아 못 쓰게 됐다.`, 'bad'); p.tool = null; p.dur = 0; S.stats.broken = (S.stats.broken || 0) + 1; } }
function leaveTower(p, b) { if (b) { b.user = 0; if (p.up) { const f = front(b); p.x = f.x; p.z = f.z; } } p.up = false; p.y = 0; }
function dinerSeat(b, i) { const row = i < 4 ? -1 : 1, s = loc(b, ((i % 4) - 0.5) * 1.0, row * 0.55); s.a = b.rot + (row < 0 ? Math.PI : 0); return s; }
function sitOrStand(S, B, p, t, dt) { if (B.kind === 'diner') { if (t.seat === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.b === B.id && q.task.seat >= 0).map(q => q.task.seat)); t.seat = -1; for (let i = 0; i < 8 && t.seat < 0; i++) if (!used.has(i)) t.seat = i; }
    if (t.seat >= 0) { const s = dinerSeat(B, t.seat); return go(p, s.x, s.z, dt, B.id); } const f = loc(B, ((p.id % 5) - 1) * 0.9, BUILD.diner.d / 2 + 0.8); return go(p, f.x, f.z, dt); }  if (t.seat === undefined) t.seat = takeSeat(S, B, p); const s = t.seat >= 0 ? seatPos(B, t.seat) : spot(B, p.id, 3.3); return go(p, s.x, s.z, dt); }

function choose(S, p) {
  const N = p.needs, fire = nearest(done(S, 'fire'), p), store = nearest(done(S, 'storage'), p);
  const eatAt = nearest(done(S, 'diner'), p) || fire, h = hourOf(S);
  if (N.hunger < 35 && eatAt && (S.stock.meal > 0 || S.stock.food > 0)) return { k: 'eat', b: eatAt.id, ph: 0 };
  if (p.job === 'child') return childChoose(S, p, N, fire, eatAt, h);
  const cl = S.buildings.find(b => b.done && b.kind === 'clinic' && S.people.filter(q => q.task && q.task.clinic === b.id).length < 3);
  if ((p.health < (cl ? 60 : 45) || (p.sick > 0 && cl)) && N.hunger > 30) return { k: 'sleep', ph: 0, hurt: 1, clinic: cl ? cl.id : 0 };
  if (N.energy < 14 || (isNight(S) && N.energy < 92)) return { k: 'sleep', ph: 0 };
  if (isEvening(S) && N.social < 70 && fire) return { k: 'chat', b: fire.id, t: rr(S, 25, 60), ph: 0 };
  if (N.hunger < 55 && eatAt && S.stock.meal > 0 && h > 11.5 && h < 13.5) return { k: 'eat', b: eatAt.id, ph: 0 };
  const sc = done(S, 'school')[0]; if (sc && p.studyDay !== dayOf(S) && h >= 9 + p.id % 6 && h < 17 && p.skill[JOB_SKILL[p.job] || 'body'] < 10) return { k: 'study', b: sc.id, ph: 0, t: 35 };
  if (S.case && S.case.k === 'protest' && (p.loyal || 60) < 56 && fire && !isNight(S)) return { k: 'protest', b: fire.id, t: 30, ph: 0 };
  if ((p.restDay === dayOf(S)) || (S.strike && (p.loyal || 60) < 34 && rng(S) < 0.6)) return { k: 'idle', strike: p.restDay === dayOf(S) ? 2 : 1, t: 25, x: (fire ? fire.x : 0) + rr(S, -5, 5), z: (fire ? fire.z : 0) + rr(S, -5, 5), ph: 0 };
  if (S.stock.food + S.stock.meal + (S.stock.meat || 0) * 2 < S.people.length && p.job !== 'forager' && p.job !== 'farmer' && p.job !== 'cook' && p.job !== 'guard') { const f = work(S, p, 'forager'); if (f) { p.hungryWork = 1; return f; } }   // when the stores are nearly empty everyone who can goes out to pick food
  if (!S.people.some(q => q.job === 'cook') && S.stock.meal < S.people.length) { const c = work(S, p, 'cook'); if (c) return c; }   // nobody is the cook: whoever is free puts the pot on
  return work(S, p, p.job) || (p.job !== 'builder' && p.job !== 'cook' ? work(S, p, 'builder') : null) || work(S, p, 'hauler') || { k: 'idle', t: rr(S, 6, 14), x: (fire ? fire.x : 0) + rr(S, -5, 5), z: (fire ? fire.z : 0) + rr(S, -5, 5), ph: 0 }; }
function work(S, p, job) {
  const store = nearest(done(S, 'storage'), p); if (!store) return null;
  const need = NEED[job];
  if (need && p.job === job && p.tool !== need && S.tools[need] > 0) { const ar = nearest(done(S, 'armory'), p); if (ar) { S.tools[need]--; return { k: 'equip', b: ar.id, tool: need, ph: 0 }; } }
  if (job === 'woodcutter' || job === 'forager' || job === 'scavenger' || job === 'miner') { const kind = { woodcutter: 'tree', forager: 'bush', scavenger: 'scrap', miner: 'ore' }[job], n = nearest(S.nodes.filter(n => n.kind === kind && n.amt > 0 && (n.users || 0) < 1), p); if (!n) return null; n.users = (n.users || 0) + 1; return { k: 'gather', node: n.id, ph: 0, w: 0, got: 0 }; }
  if (job === 'hauler') { const inc = nearest(done(S, 'incinerator'), p), home = done(S, 'fire')[0] || { x: 0, z: 0 }; if (inc) { let c = null, bd = 45; for (const o of S.zombies) if (o.hp <= 0 && !o.by && !o.gone && o.dead > 4) { const d = dist(o, home); if (d < bd) { bd = d; c = o; } } if (c) { c.by = p.id; return { k: 'corpse', z: c.id, b: inc.id, ph: 0 }; } } }
  if (job === 'builder' || job === 'hauler' || job === 'engineer') { for (const b of sites(S).sort((a, c) => a.id - c.id)) { if (job === 'engineer' && !BUILD[b.kind].tech) continue; const r = siteNeeds(b); if (r && S.stock[r] > 0) { const n = Math.min(4, S.stock[r], BUILD[b.kind].cost[r] - (b.got[r] || 0) - (b.coming && b.coming[r] || 0)); if (n > 0) { b.coming = b.coming || {}; b.coming[r] = (b.coming[r] || 0) + n; return { k: 'haul', b: b.id, r, n, ph: 0, from: store.id }; } } }
    if (job === 'builder' || job === 'engineer') for (const b of sites(S)) if (siteReady(b) && S.people.filter(q => q.task && q.task.k === 'build' && q.task.b === b.id).length < 2 && (BUILD[b.kind].tech ? p.job === 'engineer' : job === 'builder')) return { k: 'build', b: b.id, ph: 0 };
    if (job === 'engineer') { const u = posted(S, p, b => b.done && BUILD[b.kind].tech && !b.user && (b.care || 0) < 0.5); if (u) { u.user = p.id; return { k: 'maintain', b: u.id, ph: 0, w: 0 }; }
      const f = posted(S, p, b => b.done && b.kind === 'factory' && !b.user), it = S.orders[0]; if (f && it && Object.entries(PRODUCTS[it].cost).every(([r, n]) => (S.stock[r] || 0) >= n)) { f.user = p.id; return { k: 'make', b: f.id, item: it, from: store.id, ph: 0, w: 0 }; } } return null; }
  if (job === 'hunter') { const lg = posted(S, p, b => b.done && b.kind === 'lodge'), h = hourOf(S); if (!lg || h < 6 || h > 14.5 || p.needs.hunger < 55 || p.needs.energy < 55) return null; const a = rr(S, 0, 6.283); return { k: 'hunt', b: lg.id, ph: 0, x: Math.cos(a) * 60, z: Math.sin(a) * 60 }; }
  if (job === 'doctor' || job === 'nurse') { const c = posted(S, p, b => b.done && b.kind === 'clinic' && S.people.some(q => q.task && q.task.clinic === b.id && q.task.ph === 1)); if (c) return { k: 'treat', b: c.id, ph: 0, t: 30 };
    if (job === 'nurse') { const q = S.people.find(q => q !== p && q.task && q.task.k === 'sleep' && q.task.hurt && !q.task.clinic && q.task.ph === 1 && !(q.nurse && q.nurse !== p.id && S.t - (q.nursed || 0) < 3)); if (q) return { k: 'tend', who: q.id, ph: 0, t: 25 }; } return null; }
  if (job === 'teacher' || job === 'clerk') { const kind = job === 'teacher' ? 'school' : 'hall', b = posted(S, p, b => b.done && b.kind === kind && !b.user), h = hourOf(S); if (!b || h < 8.5 || h > 17) return null; b.user = p.id; return { k: 'desk', b: b.id, ph: 0, t: rr(S, 60, 100) }; }
  if (job === 'scout') { const h = hourOf(S); if (h < 6 || h > 14.5 || p.needs.hunger < 55 || p.needs.energy < 55) return null; const a = rr(S, 0, 6.283), fc = done(S, 'factory')[0], car = fc && S.vehicles - S.vehOut > 0 ? 1 : 0; if (car) S.vehOut++; return { k: 'scout', ph: 0, x: Math.cos(a) * 62, z: Math.sin(a) * 62, car, fc: car ? fc.id : 0 }; }
  if (job === 'smith') { const sm = posted(S, p, b => b.done && b.kind === 'smithy' && !b.user), ars = done(S, 'armory'); if (!sm || !ars.length) return null;
    const want = k => k === 'arrows' ? ((S.tools.bow > 0 || S.people.some(q => q.tool === 'bow')) && S.arrows < 20 ? 2 - S.arrows / 20 : 0) : S.people.filter(q => NEED[q.job] === k && q.tool !== k).length + 1 - S.tools[k], k = ['pick', 'axe', 'bow', 'arrows'].sort((a, b) => want(b) - want(a))[0], C = CRAFT[k];
    if (want(k) <= 0 || S.tools.axe + S.tools.pick + S.tools.bow >= ars.length * 10 || Object.entries(C).some(([r, n]) => (S.stock[r] || 0) < n)) return null; sm.user = p.id; return { k: 'craft', b: sm.id, from: store.id, tool: k, ph: 0, w: 0 }; }
  if (job === 'researcher') { const lab = posted(S, p, b => b.done && b.kind === 'lab' && !b.user); if (!lab || !S.tech.cur) return null; lab.user = p.id; return { k: 'research', b: lab.id, ph: 0, t: rr(S, 45, 80) }; }
  if (job === 'guard') { const tw = posted(S, p, b => b.done && b.kind === 'tower' && !b.user); if (tw) { tw.user = p.id; return { k: 'watch', b: tw.id, ph: 0, t: rr(S, 80, 140), cd: 1 }; }
    const f = nearest(done(S, 'fire'), p) || { x: 0, z: 0 }, a = rr(S, 0, 6.283), r = rr(S, 11, 15); return { k: 'patrol', x: f.x + Math.cos(a) * r, z: f.z + Math.sin(a) * r, t: rr(S, 8, 16), ph: 0 }; }
  if (job === 'cook') { const K = posted(S, p, b => b.done && b.kind === 'diner' && !b.user) || posted(S, p, b => b.done && b.kind === 'fire' && !b.user); if (!K || (S.stock.food < 2 && (S.stock.meat || 0) < 1) || S.stock.meal >= S.people.length * 3) return null; K.user = p.id; return { k: 'cook', b: K.id, from: store.id, ph: 0, w: 0 }; }
  if (job === 'farmer') { const winter = seasonOf(S) === 3; const f = posted(S, p, b => b.done && b.kind === 'farm' && !b.user && (b.crop.st === 'ripe' || (b.crop.st === 'empty' && !winter) || (b.crop.st === 'grow' && b.crop.care < 1))); if (!f) return null; f.user = p.id; return { k: 'farm', b: f.id, ph: 0, w: 0 }; }
  return null; }

function act(S, p, dt) {
  const t = p.task, N = p.needs; p.moving = false; p.pose = 'idle';
  const B = t.b ? S.buildings.find(b => b.id === t.b) : null; if (t.b && !B) { dropTask(S, p); return; }
  if (t.k === 'fight') { const o = S.zombies.find(x => x.id === t.z && x.hp > 0); if (!o) { p.task = null; return; } const d = dist(o, p);
    if (d > 1.3) { p.thought = '좀비에게 달려드는 중'; const g = p.id * 2.4; walkTo(p, o.x + Math.cos(g) * 0.95, o.z + Math.sin(g) * 0.95, WALK * 2.2 * dt); }   // each comes at it from their own side instead of piling onto one spot
    else { p.thought = '좀비와 싸우는 중'; p.pose = 'fight'; p.a = Math.atan2(o.x - p.x, o.z - p.z); t.cd -= dt; if (t.cd <= 0) { t.cd = 1.15; const c = combatOf(p); o.hp -= (8 + c.lv * 2.5 + p.skill.body * 0.5) * rr(S, 0.8, 1.2) * (tech(S, 'weapons') ? 1.25 : 1) * (p.spear ? 1.5 : 1); o.hit = S.t; o.tgt = p.id; gainXp(S, p, 4);
        if (o.hp <= 0) { killZ(S, p, o); p.task = null; } } } }
  else if (t.k === 'flee') { const f = nearest(done(S, 'fire'), p) || { x: 0, z: 0 }; p.thought = '좀비를 피해 초소로 달아나는 중'; walkTo(p, f.x + 2.5, f.z + 3.5, WALK * 2.4 * dt); }
  else if (t.k === 'equip') { p.thought = `장비 창고에서 ${TOOLS[t.tool]}을(를) 가지러 가는 중`; const f = front(B); if (go(p, f.x, f.z, dt)) { p.tool = t.tool; p.dur = TOOL_DUR[t.tool]; p.task = null; } }
  else if (t.k === 'craft') { const st = S.buildings.find(b => b.id === t.from) || nearest(done(S, 'storage'), p), T = TOOLS[t.tool], C = CRAFT[t.tool];
    if (t.ph === 0) { p.thought = `${T} 만들 재료를 가지러 가는 중`; if (!st) { dropTask(S, p); return; } const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { if (Object.entries(C).some(([r, n]) => (S.stock[r] || 0) < n)) { dropTask(S, p); return; } for (const [r, n] of Object.entries(C)) S.stock[r] -= n; p.carry = { r: 'iron', n: 2 }; t.ph = 1; } }
    else if (t.ph === 1) { p.thought = '재료를 대장간으로 나르는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) { p.carry = null; t.ph = 2; } }
    else if (t.ph === 2) { p.thought = `${T}을(를) ${t.tool === 'bow' || t.tool === 'arrows' ? '깎아 만드는' : '벼리는'} 중`; p.pose = 'smith'; p.a = Math.atan2(B.x - p.x, B.z - p.z); B.busy = S.t; t.w += dt * workRate(p) * (S.power ? 1.4 : 1); if (t.w >= 30) { B.user = 0; p.carry = { r: 'tool', n: 1 }; t.ph = 3; } }
    else { const ar = nearest(done(S, 'armory'), p); p.thought = `다 만든 ${T}을(를) 장비 창고로 가져가는 중`; const f = ar ? front(ar) : null; if (!ar || go(p, f.x, f.z, dt)) { if (t.tool === 'arrows') S.arrows += 10; else S.tools[t.tool]++; S.stats.tools = (S.stats.tools || 0) + 1; note(S, t.tool === 'arrows' ? `${p.name}이(가) 화살 열 대를 만들었다.` : `${p.name}이(가) ${T}을(를) 하나 만들었다.`, 'good'); p.carry = null; p.task = null; } } }
  else if (t.k === 'research') { const T = TECH[S.tech.cur]; if (!T) { dropTask(S, p); return; } if (t.ph === 0) { p.thought = '연구소로 가는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) t.ph = 1; }
    else { p.thought = `${T.n}을(를) 연구하는 중`; p.pose = 'lab'; p.a = Math.atan2(B.x - p.x, B.z - p.z); S.tech.pts += dt * workRate(p) * (S.power ? 1.5 : 1); t.t -= dt; if (S.tech.pts >= T.cost) { S.tech.done[S.tech.cur] = 1; S.tech.cur = null; S.tech.pts = 0; note(S, `연구 완료: ${T.n} (${T.ds})`, 'good'); dropTask(S, p); } else if (t.t <= 0) dropTask(S, p); } }
  else if (t.k === 'study') { if (t.ph === 0) { p.thought = '학교로 가는 중'; const f = loc(B, ((p.id % 4) - 1.5) * 1.0, ((p.id >> 2) % 2) * 1.3 - 0.9); if (go(p, f.x, f.z, dt, B.id)) t.ph = 1; }
    else { p.thought = '학교에서 배우는 중'; t.t -= dt; if (t.t <= 0 && t.kid) { p.studyDay = dayOf(S); p.edu = p.edu || { body: 0, hand: 0, sense: 0 }; const k = ['body', 'hand', 'sense'].sort((x, y) => p.skill[y] + rr(S, 0, 3) - p.skill[x] - rr(S, 0, 3))[0], n = S.t - (B.duty || -999) < 90 ? 2 : 1; p.edu[k] += n; if (p.edu[k] >= (p.skill[k] - 1) * 5 && p.skill[k] < 10) { p.skill[k]++; } p.task = null; } else if (t.t <= 0) { p.studyDay = dayOf(S); const k = JOB_SKILL[p.job] || 'body'; p.learn = (p.learn || 0) + (S.t - (B.duty || -999) < 60 ? 0.6 : 0.25); if (p.learn >= 1 && p.skill[k] < 10) { p.learn -= 1; p.skill[k]++; note(S, `${p.name}이(가) 학교에서 배워 ${{ body: '힘', hand: '손재주', sense: '눈썰미' }[k]}이(가) 올랐다 (${p.skill[k]}).`, 'good'); } p.task = null; } } }
  else if (t.k === 'watch') { if (t.ph === 0) { p.thought = '감시탑으로 가는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) { t.ph = 1; p.x = B.x; p.z = B.z; p.y = 3.05; p.up = true; } }
    else { p.thought = '감시탑에서 망을 보는 중'; p.pose = 'aim'; let o = null, bd = 24; for (const z of S.zombies) if (z.hp > 0) { const d = dist(z, p); if (d < bd) { bd = d; o = z; } } t.cd -= dt;
      if (o) { p.thought = p.tool === 'bow' && S.arrows > 0 ? '감시탑에서 좀비에게 활을 쏘는 중' : '감시탑에서 좀비에게 돌을 던지는 중'; p.a = Math.atan2(o.x - p.x, o.z - p.z); if (t.cd <= 0) { const bow = p.tool === 'bow' && S.arrows > 0; t.cd = bow ? 2.2 : 3.4; if (bow) { S.arrows--; wear(S, p, 1); } const c = combatOf(p); o.hp -= (9 + c.lv * 2) * rr(S, 0.7, 1.2) * (tech(S, 'weapons') ? 1.25 : 1) * (bow ? 1.5 : 0.45); o.hit = S.t; S.shot = { t: S.t, x0: p.x, z0: p.z, x1: o.x, z1: o.z, by: p.id, bow }; gainXp(S, p, 3); if (o.hp <= 0) killZ(S, p, o); } }
      t.t -= dt; if (t.t <= 0 && !o) dropTask(S, p); } }
  else if (t.k === 'hunt') { if (t.ph === 0) { p.thought = '사냥꾼 초소에서 채비하는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) t.ph = 1; }
    else if (t.ph === 1) { p.thought = '사냥하러 숲으로 나가는 중'; if (go(p, t.x, t.z, dt)) { t.ph = 2; t.t = rr(S, 0.14, 0.24) * DAY; p.away = true; } }
    else if (t.ph === 2) { p.thought = '숲에서 사냥하는 중'; t.t -= dt; if (t.t <= 0) { p.away = false; const bow = p.tool === 'bow' && S.arrows >= 3; if (bow) { S.arrows -= 3; wear(S, p, 3); } const n = Math.round(rr(S, 3, 6) * (0.8 + p.skill.sense * 0.05) * (bow ? 2 : 1)); p.carry = { r: 'meat', n }; t.bow = bow; t.ph = 3; gainXp(S, p, 4); if (rng(S) < 0.1) { p.health = Math.max(8, p.health - rr(S, 8, 20)); note(S, `${p.name}이(가) 사냥 중에 좀비와 마주쳐 다쳤다.`, 'bad'); } } }
    else { const st = nearest(done(S, 'storage'), p); p.thought = '잡은 고기를 메고 돌아오는 중'; if (!st || !p.carry) { p.task = null; return; } const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { S.stock.meat = (S.stock.meat || 0) + p.carry.n; S.stats.gathered.meat = (S.stats.gathered.meat || 0) + p.carry.n; note(S, `${p.name}이(가) ${t.bow ? '활로 ' : '덫과 몽둥이로 '}고기 ${p.carry.n}덩이를 잡아 왔다.`, '', p); fx(S, p, `+${p.carry.n} 고기`); p.carry = null; p.task = null; } } }
  else if (t.k === 'corpse') { const o = S.zombies.find(x => x.id === t.z && !x.gone); if (!o) { p.task = null; return; }
    if (t.ph === 0) { p.thought = '좀비 시체를 치우러 가는 중'; if (go(p, o.x + 0.3, o.z + 0.85, dt)) t.ph = 1; }
    else { p.thought = '시체를 소각장으로 끌고 가는 중'; const f = front(B), arrived = walkTo(p, f.x, f.z, WALK * 0.7 * dt); o.x = p.x - Math.sin(p.a) * 1.0; o.z = p.z - Math.cos(p.a) * 1.0; o.a = p.a; if (arrived) { o.gone = 1; B.burn = Math.max(B.burn || 0, S.t) + 30; S.stats.burned = (S.stats.burned || 0) + 1; p.task = null; } } }
  else if (t.k === 'make') { const P = PRODUCTS[t.item], st = S.buildings.find(b => b.id === t.from) || nearest(done(S, 'storage'), p);
    if (t.ph === 0) { p.thought = `${P.n} 만들 재료를 가지러 가는 중`; if (!st) { dropTask(S, p); return; } const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { if (S.orders[0] !== t.item || Object.entries(P.cost).some(([r, n]) => (S.stock[r] || 0) < n)) { dropTask(S, p); return; } for (const [r, n] of Object.entries(P.cost)) S.stock[r] -= n; S.orders.shift(); t.took = 1; p.carry = { r: 'scrap', n: 4 }; t.ph = 1; } }
    else if (t.ph === 1) { p.thought = '재료를 공장으로 나르는 중'; const f = front(B); if (go(p, f.x, f.z, dt)) { p.carry = null; t.ph = 2; } }
    else { p.thought = `공장에서 ${P.n}을(를) 만드는 중`; p.pose = 'smith'; p.a = Math.atan2(B.x - p.x, B.z - p.z); B.busy = S.t; t.w += dt * workRate(p) * (S.power ? 1.4 : 1); B.making = { k: t.item, pr: clamp(t.w / P.work, 0, 1) }; if (t.w >= P.work) { if (t.item === 'vehicle') S.vehicles++; else S.gear[t.item]++; S.stats.made = (S.stats.made || 0) + 1; note(S, `${p.name}이(가) 공장에서 ${P.n}을(를) 완성했다.`, 'good'); t.took = 0; B.making = null; B.user = 0; p.task = null; } } }
  else if (t.k === 'maintain') { if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}을(를) 손보러 가는 중`; const f = front(B); if (go(p, f.x, f.z, dt)) t.ph = 1; } else { p.thought = `${BUILD[B.kind].n}을(를) 정비하는 중`; p.pose = 'build'; p.a = Math.atan2(B.x - p.x, B.z - p.z); t.w += dt * workRate(p); if (t.w >= 16) { B.care = 1; dropTask(S, p); } } }
  else if (t.k === 'treat') { const pt = S.people.find(q => q.task && q.task.clinic === B.id && q.task.ph === 1); if (!pt) { p.task = null; return; } if (t.ph === 0) { p.thought = '환자를 보러 병원으로 가는 중'; const f = loc(B, (pt.task.ci - 1) * 1.4 + 0.55, -0.5 - (p.job === 'nurse' ? 0.5 : 0)); if (go(p, f.x, f.z, dt, B.id)) t.ph = 1; }
    else { p.thought = p.job === 'doctor' ? `${pt.name}을(를) 치료하는 중` : `${pt.name}을(를) 간호하는 중`; p.pose = 'lab'; p.a = Math.atan2(pt.x - p.x, pt.z - p.z); B[p.job === 'doctor' ? 'doc' : 'nur'] = S.t; t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'tend') { const q = S.people.find(x => x.id === t.who); if (!q || !q.task || q.task.k !== 'sleep' || !q.task.hurt) { p.task = null; return; } if (t.ph === 0) { p.thought = `다친 ${q.name}에게 가는 중`; if (go(p, q.x + 0.75, q.z - 0.5, dt)) t.ph = 1; } else { p.thought = `${q.name}의 상처를 돌보는 중`; p.pose = 'tend'; p.a = Math.atan2(q.x - p.x, q.z - 0.5 - p.z); q.nursed = S.t; q.nurse = p.id; t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'desk') { if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}(으)로 일하러 가는 중`.replace('(으)로', B.kind === 'school' ? '로' : '으로'); const f = loc(B, 1.2, -0.8); if (go(p, f.x, f.z, dt, B.id)) t.ph = 1; } else { p.thought = B.kind === 'school' ? '학교에서 가르치는 중' : '회관에서 장부를 정리하는 중'; p.pose = 'talk'; B.duty = S.t; t.t -= dt; if (t.t <= 0) dropTask(S, p); } }
  else if (t.k === 'protest') { if (!S.case || S.case.k !== 'protest') { p.task = null; return; } if (t.ph === 0) { p.thought = '항의하러 모닥불 앞으로 가는 중'; const s = spot(B, p.id, 4.4); if (go(p, s.x, s.z, dt)) t.ph = 1; } else { p.thought = '모닥불 앞에서 항의하는 중'; p.pose = 'talk'; p.a = Math.atan2(B.x - p.x, B.z - p.z); t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'tag') { const m = S.people.find(x => x.id === t.who); if (!m || m.away) { p.task = null; return; } p.thought = '엄마 곁을 따라다니는 중'; if (dist(m, p) > 1.8) go(p, m.x - Math.sin(m.a) * 0.9, m.z - Math.cos(m.a) * 0.9, dt); t.t -= dt; if (t.t <= 0) p.task = null; }
  else if (t.k === 'play') { if (t.ph === 0) { p.thought = '뛰어노는 중'; if (walkTo(p, t.x, t.z, WALK * (t.run ? 1.9 : 1) * dt)) t.ph = 1; } else { p.thought = '놀다가 숨을 고르는 중'; t.t -= dt; p.needs.social = clamp(p.needs.social + dt * 1.2, 0, 100); if (t.t <= 0) { meet(S, p, 5, 1); p.task = null; } } }
  else if (t.k === 'patrol') { if (t.ph === 0) { p.thought = '초소 둘레를 순찰하는 중'; if (go(p, t.x, t.z, dt)) t.ph = 1; } else { p.thought = '주변을 살피는 중'; t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'idle') { p.thought = t.strike === 1 ? '일하기를 거부하는 중' : t.strike === 2 ? '촌장이 준 휴가로 쉬는 중' : '잠깐 쉬는 중'; if (go(p, t.x, t.z, dt)) { t.t -= dt; if (t.t <= 0) p.task = null; } }
  else if (t.k === 'gather') { const n = t.ph === 2 ? null : S.nodes.find(x => x.id === t.node), D = n && NODE[n.kind]; if (t.ph !== 2 && !n) { p.task = null; return; }
    if (t.ph === 0) { p.thought = `${D.n}${n.kind === 'scrap' ? '로' : n.kind === 'tree' ? '를 베러' : n.kind === 'ore' ? '를 캐러' : '을 따러'} 가는 중`; const off = { tree: 0.8, bush: 0.72, scrap: 1.55, ore: 1.05 }[n.kind]; if (go(p, n.x + off, n.z + off, dt)) t.ph = 1; }   // on the side the camera looks from, so the work can be seen
    else if (t.ph === 1) { p.thought = { tree: '나무를 베는 중', bush: '열매를 따는 중', scrap: '쓸 만한 고철을 고르는 중', ore: '철광석을 캐는 중' }[n.kind]; p.pose = n.kind === 'tree' ? 'chop' : n.kind === 'ore' ? 'mine' : n.kind === 'bush' ? 'reach' : 'rummage'; n.busy = S.t; p.a = Math.atan2(n.x - p.x, n.z - p.z); t.w += dt * workRate(p) * ((n.kind === 'tree' && p.tool === 'axe') || (n.kind === 'ore' && p.tool === 'pick') ? 1.6 : 1) * (tech(S, 'tools') ? 1.25 : 1); if (t.w >= D.per) { t.w = 0; if ((n.kind === 'tree' && p.tool === 'axe') || (n.kind === 'ore' && p.tool === 'pick')) wear(S, p, 1); if (n.amt > 0) { n.amt--; t.got++; } if (t.got >= D.carry || n.amt <= 0) { n.users = Math.max(0, (n.users || 0) - 1); t.node2 = t.node; t.node = null; if (n.amt <= 0) { n.grow = 0; } p.carry = t.got ? { r: D.r, n: t.got } : null; t.ph = 2; } } }
    else { const st = nearest(done(S, 'storage'), p); if (!st || !p.carry) { p.task = null; return; } p.thought = `${RES[p.carry.r]}을(를) 창고로 나르는 중`; { const f = loc(st, 0, 2.15); if (go(p, f.x, f.z, dt)) { S.stock[p.carry.r] = (S.stock[p.carry.r] || 0) + p.carry.n; S.stats.gathered[p.carry.r] = (S.stats.gathered[p.carry.r] || 0) + p.carry.n; fx(S, p, `+${p.carry.n} ${RES[p.carry.r]}`); p.carry = null; p.task = null; } } } }
  else if (t.k === 'haul') { const st = S.buildings.find(b => b.id === t.from) || nearest(done(S, 'storage'), p); if (!st) { dropTask(S, p); return; }
    if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}에 쓸 ${RES[t.r]}을(를) 가지러 가는 중`; if (go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { const n = Math.min(t.n, S.stock[t.r] || 0); if (n <= 0) { dropTask(S, p); return; } S.stock[t.r] -= n; B.coming[t.r] = Math.max(0, (B.coming[t.r] || 0) - (t.n - n)); t.n = n; p.carry = { r: t.r, n }; t.ph = 1; } }
    else { p.thought = `${RES[t.r]}을(를) ${BUILD[B.kind].n} 터로 나르는 중`; if (go(p, B.x, B.z + footprint(B).d / 2 + 0.8, dt)) { B.got[t.r] = (B.got[t.r] || 0) + t.n; B.coming[t.r] = Math.max(0, (B.coming[t.r] || 0) - t.n); p.carry = null; p.task = null; } } }
  else if (t.k === 'build') { if (B.done) { p.task = null; return; } if (t.ph === 0) { p.thought = `${BUILD[B.kind].n}을(를) 지으러 가는 중`; const s = spot(B, p.id, Math.max(footprint(B).w, footprint(B).d) / 2 + 0.7); if (go(p, s.x, s.z, dt)) { t.ph = 1; B.workers = (B.workers || 0) + 1; } }
    else { p.thought = `${BUILD[B.kind].n}을(를) 짓는 중`; p.pose = 'build'; p.a = Math.atan2(B.x - p.x, B.z - p.z); B.prog += dt * workRate(p); if (B.prog >= BUILD[B.kind].work) { B.done = true; B.workers = 0; delete B.coming; S.stats.built++; note(S, `${BUILD[B.kind].n}이(가) 완성됐다.`, 'build', B); fx(S, B, '완성', 'up'); for (const q of S.people) if (q.task && q.task.k === 'build' && q.task.b === B.id) q.task = null; } } }
  else if (t.k === 'cook') { const st = S.buildings.find(b => b.id === t.from), ks = B.kind === 'diner' ? loc(B, -2.9, 0.1) : loc(B, 0.98, 0), pot = B.kind === 'diner' ? loc(B, -2.9, -0.88) : B;
    if (t.ph === 0) { p.thought = '식재료를 가지러 가는 중'; if (!st) { dropTask(S, p); return; } if (go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { if ((S.stock.meat || 0) >= 2) { const n = Math.min(5, S.stock.meat); S.stock.meat -= n; p.carry = { r: 'meat', n }; t.mul = 2.5; } else { const n = Math.min(8, S.stock.food); if (n < 2) { dropTask(S, p); return; } S.stock.food -= n; p.carry = { r: 'food', n }; t.mul = 1.5; } t.ph = 1; } }
    else if (t.ph === 1) { p.thought = B.kind === 'diner' ? '식재료를 식당 주방으로 나르는 중' : '식재료를 취사장으로 나르는 중'; if (go(p, ks.x, ks.z, dt, B.id)) { t.n = p.carry.n; p.carry = null; t.ph = 2; } }
    else { p.thought = t.mul > 2 ? '고기를 굽고 끓이는 중' : '밥을 짓는 중'; p.pose = 'cook'; p.a = Math.atan2(pot.x - p.x, pot.z - p.z); B.busy = S.t; t.w += dt * workRate(p); if (t.w >= 18) { const made = Math.round(t.n * t.mul * (S.water ? 1.25 : 1)); S.stock.meal += made; S.stats.meals += made; B.user = 0; p.task = null; } } }
  else if (t.k === 'farm') { const c = B.crop; if (t.ph === 0) { p.thought = '텃밭으로 가는 중'; if (go(p, B.x, B.z + footprint(B).d / 2 - 0.4, dt, B.id)) t.ph = 1; }
    else { p.pose = c.st === 'ripe' ? 'harvest' : c.st === 'empty' ? 'sow' : 'water'; p.a = Math.atan2(B.x - p.x, B.z - p.z); t.w += dt * workRate(p); if (c.st === 'ripe') { p.thought = '다 익은 작물을 거두는 중'; if (t.w >= 20) { { const n = tech(S, 'compost') ? 18 : 12; p.carry = { r: 'food', n }; c.st = 'empty'; c.g = 0; B.user = 0; p.task = { k: 'gather', ph: 2, got: n }; } note(S, `${p.name}이(가) 텃밭에서 작물을 거뒀다.`, 'farm'); } }
      else if (c.st === 'empty') { p.thought = '씨를 뿌리는 중'; if (t.w >= 14) { c.st = 'grow'; c.g = 0; c.care = 1; B.user = 0; p.task = null; } }
      else { p.thought = '밭을 돌보는 중'; if (t.w >= 10) { c.care = 1; B.user = 0; p.task = null; } } } }
  else if (t.k === 'scout') {
    const fc = t.car ? S.buildings.find(b => b.id === t.fc) : null, park = fc ? loc(fc, 0, BUILD.factory.d / 2 + 1.6) : null;
    if (t.ph === 0) { p.thought = t.car ? '탐색 차량을 타러 가는 중' : '초소 밖으로 탐색을 떠나는 중'; if (park ? go(p, park.x, park.z, dt) : go(p, t.x, t.z, dt)) { t.ph = 1; t.t = rr(S, 0.2, 0.34) * DAY * (t.car ? 0.55 : 1); p.away = true; if (t.car) note(S, `${p.name}이(가) 탐색 차량을 몰고 나갔다.`); } }
    else if (t.ph === 1) { p.thought = '초소 밖을 탐색하는 중'; t.t -= dt; if (t.t <= 0) { p.away = false; const kind = pk(S, ['scrap', 'scrap', 'food', 'wood', 'iron']), n = Math.round(rr(S, 5, 9) * (0.8 + p.skill.sense * 0.05) * (t.car ? 2 : 1)); p.carry = { r: kind, n }; t.ph = 2; S.stats.trips = (S.stats.trips || 0) + 1; if (t.car) { S.vehOut = Math.max(0, S.vehOut - 1); if (park) { p.x = park.x; p.z = park.z; } }
        if (rng(S) < (t.car ? 0.95 : 0.6)) { const cap = done(S, 'partstore').length * 20, k = Math.round(rr(S, 1, 3.4) * (t.car ? 1.6 : 1)); if ((S.stock.parts || 0) + k <= cap) { S.stock.parts = (S.stock.parts || 0) + k; note(S, `${p.name}이(가) 탐색 중에 쓸 만한 부품 ${k}개를 찾았다.`, 'good'); } else if (S.partNote !== dayOf(S)) { S.partNote = dayOf(S); note(S, cap ? '부품 창고가 가득 차서 찾은 부품을 두고 왔다.' : '부품을 찾았지만 둘 곳이 없어 두고 왔다. 부품 창고가 필요하다.', 'bad'); } }
        t.car = 0; gainXp(S, p, 6); if (rng(S) < 0.2) { p.health = Math.max(8, p.health - rr(S, 8, 22) * (1 - Math.min(0.5, (combatOf(p).lv - 1) * 0.05))); note(S, `${p.name}이(가) 탐색 중에 좀비와 마주쳐 다쳤다.`, 'bad'); }
        const chance = (S.people.length < 8 ? 0.55 : S.people.length < 16 ? 0.4 : S.people.length < 30 ? 0.25 : S.people.length < 45 ? 0.1 : 0) + (t.car ? 0.15 : 0), room = S.people.length < 10 || S.buildings.some(b => b.done && b.beds && b.beds.includes(0)), fedOk = S.stock.food + S.stock.meal + (S.stock.meat || 0) * 2 > S.people.length * 1.5;   // now and then someone is found out there and walks back with the scout
        if (rng(S) < chance * (room && fedOk ? 1 : 0.2)) { const q = newPerson(S, { age: Math.round(rr(S, 16, 52)), x: p.x + 1, z: p.z + 1 }); q.needs.hunger = rr(S, 15, 40); q.needs.energy = rr(S, 25, 55); q.task = { k: 'follow', who: p.id }; q.from = '탐색'; S.people.push(q); t.found = q.id; } } }
    else { const st = nearest(done(S, 'storage'), p); p.thought = t.found ? '만난 생존자와 함께 초소로 돌아오는 중' : `탐색에서 구한 ${RES[p.carry ? p.carry.r : 'scrap']}을(를) 들고 돌아오는 중`; if (!st || go(p, loc(st, 0, 2.15).x, loc(st, 0, 2.15).z, dt)) { if (p.carry) { S.stock[p.carry.r] = (S.stock[p.carry.r] || 0) + p.carry.n; S.stats.gathered[p.carry.r] = (S.stats.gathered[p.carry.r] || 0) + p.carry.n; }
        const q = t.found && S.people.find(x => x.id === t.found); note(S, q ? `${p.name}이(가) 탐색에서 만난 생존자 ${q.name}(${q.age}세)을(를) 데려왔다. 초소 식구가 ${S.people.length}명이 됐다.` : `${p.name}이(가) 탐색에서 ${RES[p.carry.r]} ${p.carry.n}개를 구해 돌아왔다.`, q ? 'join' : ''); if (q) { p.rel[q.id] = 25; q.rel[p.id] = 40; q.task = null; } p.carry = null; p.task = null; } } }
  else if (t.k === 'follow') { const who = S.people.find(x => x.id === t.who); if (!who || !who.task || who.task.k !== 'scout') { p.task = null; return; } p.thought = '낯선 초소로 따라가는 중'; go(p, who.x - Math.sin(who.a) * 1.2, who.z - Math.cos(who.a) * 1.2, dt); }
  else if (t.k === 'eat') { const serve = () => { if (S.stock.meal > 0) { S.stock.meal--; t.good = 1; } else if (S.stock.food > 0) { S.stock.food--; t.good = 0; } else return false; return true; };
    if (t.ph === 0 && B.kind === 'diner') {   // line up at the counter, take a bowl, then find a seat
      if (t.qt === undefined) { const tail = loc(B, -2.7, 4.6); p.thought = '식당으로 밥 먹으러 가는 중'; if (go(p, tail.x, tail.z, dt) || Math.hypot(tail.x - p.x, tail.z - p.z) < 5) t.qt = S.t + p.id * 1e-6; }
      else { const ahead = S.people.filter(q => q !== p && q.task && q.task.k === 'eat' && q.task.b === B.id && q.task.ph === 0 && q.task.qt !== undefined && q.task.qt < t.qt).length, s = loc(B, -2.7, 2.8 + ahead * 0.8); p.thought = ahead ? '식당 줄에 서 있는 중' : '배식을 받는 중';
        if (go(p, s.x, s.z, dt)) { p.a = B.rot + Math.PI; if (!ahead) { t.w = (t.w || 0) + dt; if (t.w > 1.0) { if (!serve()) { p.task = null; return; } p.bowl = 1; t.ph = 0.5; } } } } }
    else if (t.ph === 0.5) { p.thought = '밥을 받아 자리로 가는 중'; if (sitOrStand(S, B, p, t, dt)) { t.ph = 1; t.t = 11; } }
    else if (t.ph === 0) { p.thought = '밥 먹으러 가는 중'; if (sitOrStand(S, B, p, t, dt)) { if (!serve()) { p.task = null; return; } p.bowl = 1; t.ph = 1; t.t = 10; } }
    else { p.thought = t.good ? '따뜻한 밥을 먹는 중' : '날것을 씹는 중'; p.pose = t.seat >= 0 ? 'sit' : 'idle'; p.a = B.kind === 'diner' && t.seat >= 0 ? dinerSeat(B, t.seat).a : Math.atan2(B.x - p.x, B.z - p.z); t.t -= dt; if (t.t <= 0) { N.hunger = clamp(N.hunger + (t.good ? 70 : 36), 0, 100); p.mood = clamp(p.mood + (t.good ? (B.kind === 'diner' ? 6 : 3) : -4), 0, 100); meet(S, p, 4, 3); p.bowl = 0; p.task = null; } } }
  else if (t.k === 'chat') { if (t.ph === 0) { p.thought = '모닥불가로 가는 중'; if (sitOrStand(S, B, p, t, dt)) t.ph = 1; } else { p.thought = t.seat >= 0 ? '모닥불가에 앉아 이야기하는 중' : '모닥불가에 서서 이야기하는 중'; p.pose = t.seat >= 0 ? 'sit' : 'talk'; p.a = Math.atan2(B.x - p.x, B.z - p.z); N.social = clamp(N.social + dt * 0.9, 0, 100); t.t -= dt; if (t.t <= 0 || N.social > 96) { meet(S, p, 4, 5); p.task = null; } } }
  else if (t.k === 'sleep') { if (t.ph === 0) { if (!p.bed || !S.buildings.find(b => b.id === p.bed && b.done)) { p.bed = null; if (!p.noHome) for (const b of done(S, 'shelter')) { const i = b.beds.indexOf(0); if (i >= 0) { b.beds[i] = p.id; p.bed = b.id; break; } } }
      const c = t.clinic ? S.buildings.find(x => x.id === t.clinic && x.done) : null; if (c && t.ci === undefined) { const used = new Set(S.people.filter(q => q !== p && q.task && q.task.clinic === c.id).map(q => q.task.ci)); t.ci = [0, 1, 2].find(i => !used.has(i)); if (t.ci === undefined) t.ci = 0; } if (!c) t.clinic = 0;
      const b = c || (p.bed && S.buildings.find(x => x.id === p.bed)), f = nearest(done(S, 'fire'), p), i = b && !c ? b.beds.indexOf(p.id) : 0, bp = c ? loc(c, (t.ci - 1) * 1.4, 0.45) : b ? loc(b, (i - 1.5) * 1.05, 0.45) : groundSpot(S, f || { x: 0, z: 0 }, p, t), tx = bp.x, tz = bp.z; t.la = b ? b.rot : Math.atan2(Math.cos(bp.a), Math.sin(bp.a)); p.thought = c ? '병원으로 가는 중' : b ? '자러 가는 중' : '잘 곳이 없어 모닥불 곁에 눕는 중'; if (go(p, tx, tz, dt, b ? b.id : 0)) { t.ph = 1; t.bed = !!b; } }
    else { p.thought = t.clinic ? (p.sick > 0 ? '병원에서 병을 치료받는 중' : '병원에서 치료받는 중') : t.hurt ? '다쳐서 누워 쉬는 중' : t.bed ? '자는 중' : '맨바닥에서 자는 중'; p.pose = 'sleep'; p.a = t.la; N.energy = clamp(N.energy + dt * 100 / (0.3 * DAY) * (t.bed ? 1 : 0.62), 0, 100); if (!t.bed) p.mood = clamp(p.mood - dt * 0.012, 0, 100); if (t.hurt ? ((p.health > (t.clinic ? 92 : 75) && !(p.sick > 0 && t.clinic)) || N.hunger < 25) : (N.energy >= 99 || (!isNight(S) && N.energy > 60) || N.hunger < 12)) p.task = null; } }
}

/* ---- zombies: they drift about the land, come at whoever they notice, and at night a pack heads for the fire ---- */
const Z_ROAM = 0.5, Z_CHASE = 1.2;
const combatOf = p => p.combat || (p.combat = { lv: 1, xp: 0, kills: 0 });
const inBed = p => !!(p.task && p.task.k === 'sleep' && p.task.ph === 1 && p.task.bed);
const hidden = p => p.away || p.up || inBed(p) || (p.task && (p.task.k === 'study' || p.task.k === 'desk' || p.task.k === 'treat') && p.task.ph === 1) || (p.task && (p.task.k === 'scout' || p.task.k === 'follow'));
function gainXp(S, p, n) { const c = combatOf(p); c.xp += n; while (c.xp >= c.lv * 40) { c.xp -= c.lv * 40; c.lv++; note(S, `${p.name}의 전투력이 ${c.lv}단계가 됐다.`, 'good', p); fx(S, p, `전투 ${c.lv}단계`, 'up'); } }
function killZ(S, p, o) { o.hp = 0; o.dead = 0; o.moving = false; S.stats.kills = (S.stats.kills || 0) + 1; if (p) { const c = combatOf(p); c.kills = (c.kills || 0) + 1; gainXp(S, p, 10); p.mood = clamp(p.mood + 2, 0, 100); note(S, `${p.name}이(가) 좀비를 쓰러뜨렸다.`, 'kill', o); fx(S, o, '처치', 'kill'); } else note(S, '좀비가 가시 방벽에 걸려 쓰러졌다.', 'kill', o); if (S.mark === o.id) S.mark = 0; }
function spawnZombie(S, x, z, raid) { const d = dayOf(S), r = rng(S), kind = d >= 7 && r < 0.1 ? 'brute' : d >= 4 && r < 0.3 ? 'runner' : '', hp = Math.min(90, 40 + d * 2) * (kind === 'brute' ? 2.4 : kind === 'runner' ? 0.6 : 1), o = { id: S.nextId++, kind, x, z, a: 0, hp, max: hp, st: raid ? 'raid' : 'roam', cd: 0, wt: 0, look: Math.floor(rng(S) * 1e6) }; S.zombies.push(o); return o; }
function hurt(S, p, dmg) { p.health = clamp(p.health - dmg * (p.armor ? 0.65 : 1) * (1 - Math.min(0.5, (combatOf(p).lv - 1) * 0.05)), 0, 100); p.hurtT = S.t; if (S.t - (S.alertT || -99) > 14) { S.alertT = S.t; S.alert = { t: S.t, id: p.id, x: p.x, z: p.z, name: p.name }; } p.mood = clamp(p.mood - 1.5, 0, 100); if (p.task && p.task.k === 'sleep') dropTask(S, p); }
function stepZombies(S, dt) { const Z = S.zombies || (S.zombies = []), day = dayOf(S), night = isNight(S), home = done(S, 'fire')[0] || { x: 0, z: 0 };
  S.zt = (S.zt || 0) - dt; if (S.zt <= 0) { S.zt = rr(S, 45, 95); const want = Math.min(10, 3 + Math.floor(day * 0.5)) + (night ? 2 : 0); if (Z.filter(o => o.hp > 0 && o.st === 'roam').length < want) { const a = rr(S, 0, 6.283), r = rr(S, 50, 60); spawnZombie(S, home.x + Math.cos(a) * r, home.z + Math.sin(a) * r, false); } }
  const horde = day % 7 === 6; if (horde && hourOf(S) >= 18 && S.hordeWarn !== day) { S.hordeWarn = day; note(S, '멀리서 울부짖는 소리가 끊이지 않는다. 오늘 밤 큰 무리가 몰려올 것 같다.', 'bad'); }
  if (day >= 1 && hourOf(S) >= 22.5 && S.raidDay !== day) { S.raidDay = day; if (horde) S.hordeNight = day; const grown = S.people.filter(p => p.age >= 18).length, n = horde ? clamp(Math.round(grown * 0.55) + 2, 4, 14) : Math.min(6, 1 + Math.floor(day * 0.5), Math.max(1, Math.round(grown * 0.45))), a = rr(S, 0, 6.283); let first = null; for (let i = 0; i < n; i++) { const b = a + rr(S, -0.2, 0.2), r = rr(S, 44, 54), o = spawnZombie(S, home.x + Math.cos(b) * r, home.z + Math.sin(b) * r, true); first = first || o; } note(S, horde ? `대습격이다! 좀비 ${n}마리가 한꺼번에 초소로 몰려온다.` : `밤이 깊어지자 좀비 ${n}마리가 초소 쪽으로 다가온다.`, 'bad', first); }
  if (S.hordeNight !== undefined && S.hordeNight !== null && day > S.hordeNight && hourOf(S) >= 6) { S.hordeNight = null; if (S.people.length) { S.stats.hordes = (S.stats.hordes || 0) + 1; for (const p of S.people) { p.mood = clamp(p.mood + 8, 0, 100); p.loyal = clamp((p.loyal || 60) + 5, 0, 100); } note(S, '대습격의 밤을 버텨 냈다. 모두가 서로를 다시 보게 됐다.', 'good'); } }
  for (const p of S.people) if (p.infected && S.t >= p.infected) { const o = spawnZombie(S, p.x, p.z, true); o.arr = 1; note(S, `${p.name}이(가) 좀비로 변했다! 물린 상처였다.`, 'bad'); removePerson(S, p); break; }
  let close = false; const spikes = S.buildings.filter(b => b.done && b.kind === 'spike').map(b => rectOf(b, 0.95));
  for (const o of Z) { if (o.hp <= 0) { o.dead = (o.dead || 0) + dt; continue; }
    if (spikes.some(r => inRect(r, o.x, o.z))) { o.hp -= 7 * dt; if (S.t - (o.hit || 0) > 0.6) o.hit = S.t; if (o.hp <= 0) { killZ(S, null, o); continue; } } o.cd = Math.max(0, o.cd - dt); o.moving = false; o.pose = 'idle'; if (dist(o, home) < 15) close = o;
    let tg = o.tgt ? S.people.find(p => p.id === o.tgt) : null; if (tg && (hidden(tg) || dist(tg, o) > 24)) tg = null;
    o.lk = (o.lk || 0) - dt; if (!tg || o.lk <= 0) { o.lk = 1; let bd = tg ? dist(tg, o) - 1.5 : o.st === 'raid' ? 13 : 10; for (const p of S.people) { if (hidden(p)) continue; const d = dist(p, o); if (d < bd) { bd = d; tg = p; } } }
    o.tgt = tg ? tg.id : 0;
    if (tg) { if (dist(tg, o) > 1.05) { walkTo(o, tg.x, tg.z, Z_CHASE * (o.kind === 'runner' ? 1.9 : o.kind === 'brute' ? 0.75 : 1) * dt); o.chase = 1; } else { o.a = Math.atan2(tg.x - o.x, tg.z - o.z); o.pose = 'attack'; if (o.cd <= 0) { o.cd = 1.7; o.swing = S.t; hurt(S, tg, rr(S, 3.5, 6.5) * (o.kind === 'brute' ? 1.6 : o.kind === 'runner' ? 0.8 : 1)); } } }
    else { o.chase = 0; o.wt -= dt; if (o.wt <= 0 || o.wx === undefined) { o.wt = rr(S, 14, 32); const a = rr(S, 0, 6.283), r = o.st === 'raid' ? (o.arr ? rr(S, 4, 11) : 3) : night ? rr(S, 14, 46) : rr(S, 20, 56); o.wx = home.x + Math.cos(a) * r; o.wz = home.z + Math.sin(a) * r; }
      if (walkTo(o, o.wx, o.wz, Z_ROAM * (o.st === 'raid' && !o.arr ? 1.7 : 1) * dt)) { if (o.st === 'raid') { if (!o.arr) o.wt = 0; o.arr = 1; } } } }
  if (close && S.t - (S.alarm || -999) > 90) { S.alarm = S.t; note(S, '좀비가 초소 가까이 들어왔다!', 'bad', close); } if (close) S.alarmT = S.t;
  const keep = (day < 5 ? 0.4 : 1.5) * DAY; if (day === 5 && !S.rotWarn) { S.rotWarn = 1; note(S, '날이 더워지며 시체가 사라지지 않고 썩기 시작한다. 소각장을 지어 태워야 한다.', 'bad'); } if (Z.some(o => o.hp <= 0 && (o.gone || o.dead > keep))) S.zombies = Z.filter(o => !(o.hp <= 0 && (o.gone || o.dead > keep)));
  // bodies left lying near the outpost rot after half a day, and then sickness goes round
  let rot = 0, lying = 0; for (const o of S.zombies) if (o.hp <= 0 && dist(o, home) < 34) { lying++; if (o.dead > 0.5 * DAY) rot++; } S.rot = rot; S.corpses = lying;
  if (rot > 0) { if (!S.rotNote) { S.rotNote = 1; note(S, done(S, 'incinerator').length ? '치우지 못한 좀비 시체가 썩기 시작했다. 짐꾼이 모자란다.' : '좀비 시체가 썩기 시작했다. 소각장을 지어 태우지 않으면 병이 돈다.', 'bad'); }
    for (const p of S.people) if (!p.away && !(p.sick > 0) && !(p.immuneT > S.t) && rng(S) < 0.00011 * Math.min(rot, 10) * dt) { p.sick = 1.5 * DAY; note(S, `${p.name}이(가) 썩는 시체에서 옮은 병에 걸렸다.`, 'bad'); } } else S.rotNote = 0;
  for (const p of S.people) if (p.sick > 0) { const t = p.task, inClinic = t && t.clinic && t.ph === 1, asleep = t && t.k === 'sleep' && t.ph === 1; p.sick -= dt * (inClinic ? 4 * (tech(S, 'medicine') ? 1.5 : 1) : asleep ? 1.5 : 1); if (!inClinic && p.health > 15) p.health = Math.max(15, p.health - dt * 100 / (3.5 * DAY)); if (p.sick <= 0) { p.sick = 0; p.immuneT = S.t + 4 * DAY; note(S, `${p.name}의 병이 나았다.`, 'good'); } } }
// whether to stand and fight or run for the fire: guards and the brave go to meet it, most people only fight near home or when cornered
function command(S, k, arg) { S.cd = S.cd || {}; const left = c => Math.max(0, (S.cd[c] || 0) - S.t);
  if (k === 'alarm') { if (left('alarm') > 0) return { ok: false, why: '종을 다시 치려면 조금 기다려야 해요' }; S.cd.alarm = S.t + 150; S.alarmUntil = S.t + 45; S.alarmT = S.t; note(S, '촌장이 비상종을 쳤다. 싸울 수 있는 사람은 모두 무기를 들고 나선다.', 'bad'); return { ok: true }; }
  if (k === 'rally') { if (left('rally') > 0) return { ok: false, why: '격려는 하루에 한 번이에요' }; S.cd.rally = S.t + DAY; S.rallyUntil = S.t + 90; for (const p of S.people) { p.mood = clamp(p.mood + 8, 0, 100); if (p.age >= 18) p.loyal = clamp((p.loyal === undefined ? 60 : p.loyal) + 3, 0, 100); } note(S, '촌장이 모두를 불러 격려했다. 한동안 손이 빨라진다.', 'good'); return { ok: true }; }
  if (k === 'mark') { const o = S.zombies.find(x => x.id === arg && x.hp > 0); if (!o) return { ok: false, why: '그 좀비는 이미 쓰러졌어요' }; S.mark = S.mark === o.id ? 0 : o.id; return { ok: true, on: !!S.mark }; }
  return { ok: false, why: '없는 명령이에요' }; }
// add or take one worker for a job from the roster: the extra hand comes from the porters, or from whichever job has the most people
function shift(S, job, d) { const A = S.people.filter(p => p.age >= 18 && p.job !== 'child'); if (!JOBS[job] || job === 'child') return false; if (d < 0) { const p = A.filter(q => q.job === job).sort((a, b) => (a.post ? 1 : 0) - (b.post ? 1 : 0))[0]; if (!p || job === 'hauler') return false; return setJob(S, p.id, 'hauler'); }
  let p = A.find(q => q.job === 'hauler' && job !== 'hauler'); if (!p) { const cnt = {}; for (const q of A) if (q.job !== job) cnt[q.job] = (cnt[q.job] || 0) + 1; const spare = ['scavenger', 'builder', 'woodcutter', 'scout', 'forager'], top = Object.keys(cnt).sort((a, b) => cnt[b] - cnt[a] || spare.indexOf(a) - spare.indexOf(b))[0], pickJob = top && cnt[top] >= 2 ? top : spare.find(j => cnt[j]); if (!pickJob) return false; p = A.find(q => q.job === pickJob && !q.post) || A.find(q => q.job === pickJob); } return p ? setJob(S, p.id, job) : false; }
function threat(S, p) { const Z = S.zombies; if (!Z || !Z.length || p.away || p.up) return; const t = p.task, k = t && t.k; if (k === 'scout' || k === 'follow') return; const c = combatOf(p);
  if (k === 'fight' && p.health >= 40) { const o = Z.find(x => x.id === t.z && x.hp > 0); if (o && dist(o, p) < 14) return; }
  const rung = (S.alarmUntil || 0) > S.t && p.job !== 'child' && p.health >= 40, brave = rung || p.job === 'guard' || p.trait === '용감함' || c.lv >= 3, asleep = k === 'sleep' && t.ph === 1, called = rung || S.t - (S.alarmT || -999) < 5;
  let z = null, bd = asleep ? (called && brave && p.health >= 45 ? 16 : t.bed ? 0 : 4) : rung ? 45 : p.job === 'guard' ? 18 : 9; for (const o of Z) if (o.hp > 0) { const d = dist(o, p); if (d < bd) { bd = d; z = o; } }
  { const m = S.mark && Z.find(o => o.id === S.mark && o.hp > 0); if (m && z && dist(m, p) < 30 && (brave || p.job !== 'child')) { z = m; bd = Math.min(bd, dist(m, p)); } }
  if (!z) { if (k === 'fight' || k === 'flee') p.task = null; return; }
  const home = nearest(done(S, 'fire'), p), nearHome = home && dist(home, p) < 11, timid = p.trait === '겁 많음' && p.job !== 'guard';
  const fight = p.job === 'child' ? false : rung ? true : p.health < 40 ? bd < 1.5 : timid ? bd < 1.8 || (nearHome && bd < 4) : brave || (nearHome && p.health >= 55) || bd < 2.4, want = fight ? 'fight' : 'flee';
  if (k === want) { if (fight) t.z = z.id; return; } if (k === 'flee' && !fight) return;
  dropTask(S, p); p.carry = null; p.busyT = 0; p.task = fight ? { k: 'fight', z: z.id, cd: 0.5 } : { k: 'flee' }; }
// two people near each other warm to one another a little; this is what later grows into friendship and more
function meet(S, p, range, gain) { for (const q of S.people) { if (q === p || dist(p, q) > range) continue; p.rel[q.id] = clamp((p.rel[q.id] || 0) + gain * (p.trait === '다정함' ? 1.4 : p.trait === '무뚝뚝함' ? 0.7 : 1), -100, 100); } }

function healRate(S, p) { const t = p.task, c = t.clinic && S.buildings.find(b => b.id === t.clinic); let r = c ? 4 * (S.t - (c.doc || -99) < 3 ? 2 : 1) * (S.t - (c.nur || -99) < 3 ? 1.3 : 1) * (S.power ? 1.3 : 1) : 3 * (S.t - (p.nursed || -99) < 3 ? 2 : 1); return r * (tech(S, 'medicine') ? 1.5 : 1); }
// electricity and water: a machine only runs while an engineer keeps it in order, and the generator eats wood
function utilities(S, dt) { let power = false, water = false; for (const b of S.buildings) { if (!b.done || !BUILD[b.kind].tech) continue; if (b.care === undefined) b.care = 0.6; b.care = Math.max(0, b.care - dt / (1.2 * DAY)); if (b.care <= 0) { if (!b.downNote) { b.downNote = 1; note(S, `${BUILD[b.kind].n}이(가) 고장 나 멈췄다. 엔지니어가 손봐야 한다.`, 'bad'); } continue; } b.downNote = 0;
    if (b.kind === 'generator') { b.fuel = (b.fuel || 0) - dt; if (b.fuel <= 0) { if (S.stock.wood > 0) { S.stock.wood--; b.fuel = DAY / 8; } else continue; } power = true; } else if (b.kind === 'pump') water = true; b.on = S.t; }
  // gear made at the factory goes first to those who face zombies most
  for (const k of ['armor', 'spear']) if (S.gear[k] > 0) { const rank = q => ({ guard: 0, hunter: 1, scout: 2 })[q.job] ?? 3, c = S.people.filter(q => !q[k]).sort((a, b) => rank(a) - rank(b))[0]; if (c) { c[k] = 1; S.gear[k]--; note(S, `${c.name}에게 ${PRODUCTS[k].n}을(를) 지급했다.`); } }
  S.power = power; S.water = water; S.clerk = S.buildings.some(b => b.kind === 'hall' && S.t - (b.duty || -999) < DAY); }
// the chief hands out homes at the hall; an empty id puts someone back out by the fire
function setHome(S, pid, bid) { const p = S.people.find(x => x.id === pid); if (!p) return false; for (const b of S.buildings) if (b.beds) b.beds = b.beds.map(x => x === pid ? 0 : x); p.bed = null; if (!bid) { p.noHome = 1; return true; } const b = S.buildings.find(x => x.id === bid && x.done && x.beds), i = b ? b.beds.indexOf(0) : -1; if (i < 0) return false; b.beds[i] = pid; p.bed = bid; p.noHome = 0; if (p.task && p.task.k === 'sleep') p.task = null; return true; }
function order(S, k) { const P = PRODUCTS[k]; if (!P || !tech(S, k) || !done(S, 'factory').length || S.orders.length >= 6) return false; S.orders.push(k); return true; }
function unorder(S, i) { if (i < 0 || i >= S.orders.length) return false; S.orders.splice(i, 1); return true; }
function assign(S, pid, bid, job) { const p = S.people.find(x => x.id === pid), b = S.buildings.find(x => x.id === bid); if (!p) return false; if (!b) { p.post = null; return true; } if (!(ROLES[b.kind] || []).includes(job)) return false; setJob(S, pid, job); p.post = bid; dropTask(S, p); return true; }
/* ---- life: people fall for each other, marry, have children; children learn and grow up into a job ---- */
const adult = p => p.age >= 18, byId = (S, id) => S.people.find(x => x.id === id);
const related = (a, b) => a.mom === b.id || a.dad === b.id || b.mom === a.id || b.dad === a.id || (a.mom && a.mom === b.mom);
function removePerson(S, p) { dropTask(S, p); for (const b of S.buildings) if (b.beds) b.beds = b.beds.map(x => x === p.id ? 0 : x); const i = S.people.indexOf(p); if (i >= 0) S.people.splice(i, 1); for (const q of S.people) { if (q.spouse === p.id) { q.spouse = 0; q.mood = clamp(q.mood - 20, 0, 100); } if (q.partner === p.id) q.partner = 0; } }
function childChoose(S, p, N, fire, eatAt, h) {
  if (N.hunger < 40 && eatAt && (S.stock.meal > 0 || S.stock.food > 0)) return { k: 'eat', b: eatAt.id, ph: 0 };
  if (N.energy < 14 || (isNight(S) && N.energy < 95)) return { k: 'sleep', ph: 0 };
  const sc = done(S, 'school')[0]; if (p.age >= 6 && sc && p.studyDay !== dayOf(S) && h >= 9 && h < 15) return { k: 'study', b: sc.id, ph: 0, t: 70, kid: 1 };
  const m = byId(S, p.mom); if (p.age < 6 && m && !m.away && !(m.task && m.task.k === 'sleep')) return { k: 'tag', who: m.id, t: rr(S, 20, 40) };
  const c = fire || { x: 0, z: 0 }; return { k: 'play', x: c.x + rr(S, -8, 8), z: c.z + rr(S, -8, 8), t: rr(S, 5, 12), ph: 0, run: rng(S) < 0.6 }; }
function family(S) { const P = S.people, day = dayOf(S);
  for (const p of P) { if (p.partner && !byId(S, p.partner)) p.partner = 0; if (p.spouse && !byId(S, p.spouse)) p.spouse = 0; }
  const free = P.filter(p => adult(p) && !p.spouse && !p.partner && !p.away);
  for (const a of free) { if (a.partner) continue; let best = null, bv = 44; for (const b of free) { if (b === a || b.partner || b.sex === a.sex || Math.abs(a.age - b.age) > 16 || related(a, b)) continue; const v = Math.min(a.rel[b.id] || 0, b.rel[a.id] || 0); if (v > bv) { bv = v; best = b; } }
    if (best) { a.partner = best.id; best.partner = a.id; a.since = best.since = day; note(S, `${a.name}와(과) ${best.name}이(가) 서로 좋아하게 됐다.`, 'love'); } }
  for (const a of P) { const b = a.partner && byId(S, a.partner); if (!b || a.id > b.id) continue; a.rel[b.id] = clamp((a.rel[b.id] || 0) + 4, -100, 100); b.rel[a.id] = clamp((b.rel[a.id] || 0) + 4, -100, 100);
    if (day - a.since >= 3 && Math.min(a.rel[b.id], b.rel[a.id]) >= 60) { a.spouse = b.id; b.spouse = a.id; a.partner = b.partner = 0; a.wed = b.wed = day; S.stats.weddings = (S.stats.weddings || 0) + 1; for (const q of P) q.mood = clamp(q.mood + 6, 0, 100); note(S, `${a.name}와(과) ${b.name}이(가) 모닥불 앞에서 혼례를 올렸다.`, 'love'); const hb = a.bed || b.bed; if (hb) { if (a.bed !== hb) setHome(S, a.id, hb); if (b.bed !== hb) setHome(S, b.id, hb); } } }
  for (const m of P.slice()) { if (m.sex !== 'f' || !m.spouse) continue; const f = byId(S, m.spouse);
    if (m.preg) { if (S.t >= m.preg) { m.preg = 0; m.lastBirth = day; const sex = rng(S) < 0.5 ? 'm' : 'f', c = newPerson(S, { age: 0, sex, x: m.x + 0.5, z: m.z + 0.5 }); c.name = (f ? f.name[0] : m.name[0]) + pk(S, sex === 'm' ? NAME_M : NAME_F); c.mom = m.id; c.dad = f ? f.id : 0; c.job = 'child'; for (const k of ['body', 'hand', 'sense']) c.skill[k] = clamp(Math.round((m.skill[k] + (f ? f.skill[k] : 5)) / 2 * 0.4 + rr(S, -0.6, 0.6)), 1, 5); c.needs = { hunger: 80, energy: 80, social: 80 }; c.rel[m.id] = 90; m.rel[c.id] = 95; if (f) { c.rel[f.id] = 85; f.rel[c.id] = 95; } S.people.push(c); S.stats.births = (S.stats.births || 0) + 1; m.mood = clamp(m.mood + 15, 0, 100); note(S, `${m.name}이(가) ${sex === 'm' ? '아들' : '딸'} ${c.name}을(를) 낳았다. 초소 식구가 ${S.people.length}명이 됐다.`, 'love', m); fx(S, m, '♥ 탄생', 'love'); } continue; }
    if (!f || m.age > 44 || f.away || !m.bed || P.filter(c => c.mom === m.id).length >= 4 || day - (m.lastBirth === undefined ? -99 : m.lastBirth) < 6 || day - (m.wed || 0) < 1) continue;
    if (S.stock.food + S.stock.meal + (S.stock.meat || 0) > P.length * 3 && P.filter(c => c.job === 'child').length < P.filter(adult).length * 0.6 && rng(S) < 0.22) { m.preg = S.t + 3 * DAY; note(S, `${m.name}이(가) 아이를 가졌다.`, 'love'); } }
  const open = j => { const kinds = Object.keys(ROLES).filter(k => ROLES[k].includes(j)); return !kinds.length || kinds.some(k => done(S, k).length); };
  for (const c of P) if (c.job === 'child' && c.age >= 18) { const sc = k => c.skill[k] + ((c.edu || {})[k] || 0) * 0.1, k = ['body', 'hand', 'sense'].sort((x, y) => sc(y) - sc(x))[0], cnt = j => P.filter(q => q.job === j).length, pool = Object.keys(JOBS).filter(j => JOB_SKILL[j] === k && j !== 'hauler' && open(j)).sort((x, y) => cnt(x) - cnt(y)); c.job = pool[0] || 'hauler'; c.loyal = 65; note(S, `${c.name}이(가) 어른이 됐다. 배운 것을 살려 ${JOBS[c.job]} 일을 맡는다.`, 'good'); } }

/* ---- the chief's rulings: what the chief decides changes how people feel about the outpost, and a neglected outpost turns on its chief ---- */
const loy = (S, ok, d) => { for (const p of S.people) if (adult(p) && ok(p)) p.loyal = clamp((p.loyal === undefined ? 60 : p.loyal) + d, 0, 100); };
const CASES = {
  theft: { title: '식량 도둑', find: S => { const a = S.people.filter(p => adult(p) && !p.away).sort((x, y) => x.needs.hunger - y.needs.hunger)[0]; return a ? { a: a.id } : null; },
    text: (S, c, A) => `${A.name}이(가) 밤에 창고에서 식량을 몰래 가져가다 들켰다. 배가 너무 고팠다고 한다.`,
    opts: (S, c, A) => [['이번만 용서한다', () => { A.mood = clamp(A.mood + 10, 0, 100); loy(S, p => p === A, 12); loy(S, p => p !== A, -2); loy(S, p => p !== A && p.trait === '부지런함', -4); return `${A.name}을(를) 용서했다. 고마워하는 사람도 있지만, 열심히 일하던 사람들은 못마땅해한다.`; }],
      ['한동안 창고 짐 나르는 일을 시킨다', () => { A.job = 'hauler'; dropTask(S, A); A.mood = clamp(A.mood - 10, 0, 100); loy(S, p => p === A, -6); loy(S, p => p !== A, 3); return `${A.name}에게 짐꾼 일을 시켰다. 다들 공정한 벌이라고 여긴다.`; }],
      ['초소에서 내쫓는다', () => { loy(S, p => (p.rel[A.id] || 0) > 35, -12); loy(S, p => p.trait === '겁 많음', -5); loy(S, p => p.trait === '무뚝뚝함', 3); removePerson(S, A); return `${A.name}을(를) 초소에서 내쫓았다. 가까웠던 사람들이 촌장을 원망한다.`; }]] },
  brawl: { title: '주먹다짐', find: S => { const A = S.people.filter(p => adult(p) && !p.away); let best = null, bv = 18; for (const a of A) for (const b of A) if (a.id < b.id) { const v = (a.rel[b.id] || 0) + (b.rel[a.id] || 0); if (v < bv) { bv = v; best = { a: a.id, b: b.id }; } } return best; },
    text: (S, c, A, B) => `${A.name}와(과) ${B.name}이(가) 일 문제로 주먹다짐을 했다. 둘 다 상대가 먼저 시작했다고 한다.`,
    opts: (S, c, A, B) => [[`${A.name}의 말을 믿는다`, () => { loy(S, p => p === A, 8); loy(S, p => p === B, -12); A.rel[B.id] = (A.rel[B.id] || 0) - 10; B.rel[A.id] = (B.rel[A.id] || 0) - 15; return `${A.name}의 편을 들었다. ${B.name}은(는) 억울해한다.`; }],
      [`${B.name}의 말을 믿는다`, () => { loy(S, p => p === B, 8); loy(S, p => p === A, -12); B.rel[A.id] = (B.rel[A.id] || 0) - 10; A.rel[B.id] = (A.rel[B.id] || 0) - 15; return `${B.name}의 편을 들었다. ${A.name}은(는) 억울해한다.`; }],
      ['둘 다 같이 시체 치우는 일을 시킨다', () => { loy(S, p => p === A || p === B, -4); loy(S, p => p !== A && p !== B, 3); A.rel[B.id] = (A.rel[B.id] || 0) + 14; B.rel[A.id] = (B.rel[A.id] || 0) + 14; return `둘에게 같은 벌을 줬다. 같이 고생하면서 조금은 풀린 것 같다.`; }]] },
  slack: { title: '일손을 놓은 주민', find: S => { const a = S.people.filter(p => adult(p) && !p.away && p.mood < 46).sort((x, y) => x.mood - y.mood)[0]; return a ? { a: a.id } : null; },
    text: (S, c, A) => `${A.name}이(가) 며칠째 일을 제대로 하지 않는다. 지쳐서 아무것도 하기 싫다고 한다.`,
    opts: (S, c, A) => [['하루 쉬게 한다', () => { A.restDay = dayOf(S); A.mood = clamp(A.mood + 15, 0, 100); loy(S, p => p === A, 10); loy(S, p => p !== A && p.trait === '부지런함', -4); return `${A.name}에게 하루 휴가를 줬다.`; }],
      ['모두 앞에서 꾸짖는다', () => { A.mood = clamp(A.mood - 10, 0, 100); loy(S, p => p === A, -12); loy(S, p => p !== A, 2); return `${A.name}을(를) 모두 앞에서 꾸짖었다. 일은 하겠지만 마음은 더 멀어졌다.`; }],
      ['잘하는 일로 바꿔 준다', () => { const k = ['body', 'hand', 'sense'].sort((x, y) => A.skill[y] - A.skill[x])[0], pool = ['woodcutter', 'forager', 'scavenger', 'builder', 'miner', 'guard'].filter(j => JOB_SKILL[j] === k && j !== A.job); if (pool.length) { A.job = pool[0]; dropTask(S, A); } A.mood = clamp(A.mood + 8, 0, 100); loy(S, p => p === A, 6); return `${A.name}에게 ${JOBS[A.job]} 일을 맡겼다. 한결 나아 보인다.`; }]] },
  ration: { title: '모자란 식량', find: S => (S.stock.food + S.stock.meal + (S.stock.meat || 0) * 2) < S.people.length * 2.5 ? {} : null,
    text: () => '식량이 모자란다. 누구부터 먹일지 정해 달라고 한다.',
    opts: S => [['모두 똑같이 나눈다', () => { loy(S, () => true, 2); return '똑같이 나누기로 했다. 불만은 없지만 모두 배가 고프다.'; }],
      ['일하는 사람부터 먹인다', () => { loy(S, p => S.people.some(c => c.job === 'child' && (c.mom === p.id || c.dad === p.id)), -10); loy(S, p => p.trait === '부지런함', 6); for (const p of S.people) p.needs.hunger = clamp(p.needs.hunger + (p.job === 'child' ? -12 : 8), 0, 100); return '일하는 사람부터 먹이기로 했다. 아이 있는 집이 촌장을 원망한다.'; }],
      ['아이와 환자부터 먹인다', () => { loy(S, p => S.people.some(c => c.job === 'child' && (c.mom === p.id || c.dad === p.id)), 10); loy(S, p => p.trait === '무뚝뚝함', -4); for (const p of S.people) p.needs.hunger = clamp(p.needs.hunger + (p.job === 'child' || p.health < 60 ? 14 : -5), 0, 100); return '아이와 환자부터 먹이기로 했다.'; }]] },
  stranger: { title: '낯선 사람', find: S => S.people.length < 30 && dayOf(S) >= 3 ? { bit: rng(S) < 0.3 ? 1 : 0, sex: rng(S) < 0.5 ? 'm' : 'f' } : null,
    text: () => '초소 앞에 지친 낯선 사람이 서 있다. 팔에 붕대를 감고 있는데, 물린 게 아니라 긁힌 상처라고 한다.',
    opts: (S, c) => { const join = () => { const q = newPerson(S, { sex: c.sex, age: Math.round(rr(S, 17, 50)), x: rr(S, -2, 2), z: 9 }); q.needs.hunger = 30; S.people.push(q); return q; };
      return [['받아들인다', () => { const q = join(); if (c.bit) q.infected = S.t + rr(S, 0.5, 1.1) * DAY; loy(S, p => p.trait === '다정함', 4); loy(S, p => p.trait === '겁 많음', -4); return `${q.name}을(를) 식구로 받아들였다.`; }],
        ['사흘 동안 따로 두고 지켜본다', () => { S.quar = { t: S.t + 3 * DAY, bit: c.bit, sex: c.sex }; loy(S, () => true, 1); return '울타리 밖 천막에서 사흘을 지켜보기로 했다.'; }],
        ['돌려보낸다', () => { loy(S, p => p.trait === '다정함', -6); loy(S, p => p.trait === '겁 많음', 3); return '낯선 사람을 돌려보냈다.'; }]]; } },
  trader: { title: '떠돌이 상인', find: S => dayOf(S) >= 3 ? {} : null, text: () => '떠돌이 상인이 수레를 끌고 왔다. 한 가지만 바꿔 주겠다고 한다.',
    opts: S => { const swap = (give, gn, get, n, label) => [label, () => { if ((S.stock[give] || 0) < gn) return null; S.stock[give] -= gn; if (get === 'arrows') S.arrows += n; else S.stock[get] = (S.stock[get] || 0) + n; return `상인과 ${label.replace(' → ', '을(를) 주고 ').replace(/$/, '을(를) 받았다.')}`; }];
      return [swap('wood', 30, 'parts', 4, '나무 30 → 부품 4'), swap('scrap', 25, 'meal', 14, '고철 25 → 식사 14'), swap('food', 20, 'arrows', 20, '식재료 20 → 화살 20'), ['그냥 보낸다', () => '상인을 그냥 보냈다.']]; } },
  protest: { title: '주민들의 항의', find: () => null, text: S => `주민 ${S.people.filter(p => adult(p) && (p.loyal || 60) < 56).length}명이 모닥불 앞에 모여 일을 멈췄다. 촌장이 자기들 말을 듣지 않는다고 한다.`,
    opts: S => { const n = S.people.length; return [[`창고를 열어 잔치를 연다 (식사 ${n})`, () => { if (S.stock.meal < n) return null; S.stock.meal -= n; loy(S, () => true, 14); for (const p of S.people) { p.mood = clamp(p.mood + 10, 0, 100); p.needs.hunger = clamp(p.needs.hunger + 40, 0, 100); } return '창고를 열어 다 같이 배불리 먹었다. 분위기가 한결 누그러졌다.'; }],
      ['한 사람씩 불러 이야기를 듣는다', () => { if (rng(S) < 0.6) { loy(S, () => true, 8); return '밤늦게까지 한 사람씩 이야기를 들었다. 대부분 마음을 풀고 돌아갔다.'; } loy(S, () => true, -4); return '이야기를 들었지만 말뿐이라는 소리만 들었다.'; }],
      ['경비를 시켜 흩어 놓는다', () => { if (S.people.filter(p => p.job === 'guard').length >= 2) { loy(S, () => true, -8); S.calmUntil = dayOf(S) + 3; return '경비가 사람들을 흩어 놓았다. 조용해졌지만 눈빛이 좋지 않다.'; } riot(S); return '막을 경비가 모자랐다. 항의가 폭동으로 번졌다.'; }]]; } } };
function openCase(S, k, c) { c = c || CASES[k].find(S); if (!c && k !== 'protest') return false; S.case = Object.assign({ k, until: S.t + 0.7 * DAY }, c || {}); note(S, `촌장의 판결이 필요하다: ${CASES[k].title}`, 'verdict'); return true; }
function caseView(S) { const c = S.case; if (!c) return null; const D = CASES[c.k], A = byId(S, c.a), B = byId(S, c.b); if ((c.a && !A) || (c.b && !B)) { S.case = null; return null; } return { k: c.k, title: D.title, text: josa(D.text(S, c, A, B)), opts: D.opts(S, c, A, B).map(o => o[0]), left: Math.max(0, c.until - S.t) }; }
function decide(S, i) { const c = S.case; if (!c) return { ok: false, why: '판결할 일이 없어요' }; const D = CASES[c.k], A = byId(S, c.a), B = byId(S, c.b), o = D.opts(S, c, A, B)[i]; if (!o) return { ok: false, why: '없는 선택이에요' }; const r = o[1](); if (r === null) return { ok: false, why: '줄 것이 모자라요' }; S.case = null; S.stats.verdicts = (S.stats.verdicts || 0) + 1; note(S, r, 'verdict'); return { ok: true, text: josa(r) }; }
function riot(S) { S.riotDay = dayOf(S); S.case = null; const R = S.people.filter(adult).sort((a, b) => (a.loyal || 60) - (b.loyal || 60)).slice(0, 3), stolen = Math.floor(S.stock.meal * 0.4) + Math.floor(S.stock.food * 0.3); S.stock.meal -= Math.floor(S.stock.meal * 0.4); S.stock.food -= Math.floor(S.stock.food * 0.3);
  const pool = S.buildings.filter(b => b.done && ['diner', 'lab', 'school', 'hall', 'smithy', 'armory', 'partstore', 'lodge', 'factory'].includes(b.kind)), b = pool.length ? pk(S, pool) : null; if (b) { b.done = false; b.prog = BUILD[b.kind].work * 0.25; b.user = 0; for (const p of S.people) { if (p.post === b.id) p.post = null; if (p.task && p.task.b === b.id) dropTask(S, p); } }
  const gone = R.slice(0, R.length > 1 ? 2 : 1); for (const p of gone) removePerson(S, p); loy(S, () => true, 14); S.stats.riots = (S.stats.riots || 0) + 1;
  note(S, `폭동이 일어났다! 식량 ${stolen}개가 사라지고${b ? ' ' + BUILD[b.kind].n + '이(가) 부서졌으며' : ''} ${gone.map(p => p.name).join(', ')}이(가) 초소를 떠났다.`, 'death'); }
function civics(S) { const A = S.people.filter(adult); if (!A.length) return;
  for (const p of A) { if (p.loyal === undefined) p.loyal = 60; const tgt = clamp(48 + (p.bed ? 8 : -6) + (p.mood - 50) * 0.5 + (S.power ? 4 : 0) + (p.spouse ? 4 : 0), 0, 100); p.loyal += (tgt - p.loyal) * 0.07; }
  const trust = A.reduce((a, p) => a + p.loyal, 0) / A.length, u = 100 - trust, day = dayOf(S), calm = (S.calmUntil || 0) > day; S.trust = trust; S.strike = u > 52 && !calm;
  if (S.quar && S.t >= S.quar.t) { const q = S.quar; S.quar = null; if (q.bit) { loy(S, () => true, 4); note(S, '따로 두고 지켜보던 낯선 사람이 좀비로 변했다. 받아들였다면 큰일 날 뻔했다.', 'good'); } else { const n = newPerson(S, { sex: q.sex, age: Math.round(rr(S, 17, 50)), x: rr(S, -2, 2), z: 9 }); S.people.push(n); note(S, `사흘을 지켜본 끝에 ${n.name}을(를) 식구로 받아들였다.`, 'join'); } }
  if (S.case || A.length < 5) return;
  if (u > 66 && day - (S.riotDay === undefined ? -99 : S.riotDay) > 4 && !calm) riot(S);
  else if (u > 57 && day - (S.protestDay === undefined ? -99 : S.protestDay) > 3 && !calm) { S.protestDay = day; openCase(S, 'protest', {}); }
  else if (day >= 2 && rng(S) < 0.5) { const ks = Object.keys(CASES).filter(k => k !== 'protest' && k !== S.lastCase && CASES[k].find(S)); if (ks.length) { const k = pk(S, ks); S.lastCase = k; openCase(S, k); } } }

/* ---- what to aim for next: one step at a time, ending with a radio tower that reaches other survivors ---- */
const has = (S, k, n) => done(S, k).length >= (n || 1), job = (S, j) => S.people.some(p => p.job === j);
const GOALS = [
  { n: '텃밭을 짓고 농부를 맡기세요', ok: S => has(S, 'farm') && job(S, 'farmer') }, { n: '숙소를 하나 더 지으세요', ok: S => has(S, 'shelter', 2) }, { n: '식당을 짓고 요리사를 배치하세요', ok: S => has(S, 'diner') && job(S, 'cook') },
  { n: '감시탑을 짓고 경비를 맡기세요', ok: S => has(S, 'tower') && job(S, 'guard') }, { n: '식구를 10명으로 늘리세요', ok: S => S.people.length >= 10, pr: S => [S.people.length, 10] },
  { n: '대장간과 장비 창고에서 도구를 만드세요', ok: S => (S.stats.tools || 0) >= 1 }, { n: '병원을 짓고 의사를 맡기세요', ok: S => has(S, 'clinic') && job(S, 'doctor') },
  { n: '소각장에서 시체를 10구 태우세요', ok: S => (S.stats.burned || 0) >= 10, pr: S => [S.stats.burned || 0, 10] }, { n: '연구소에서 연구를 하나 끝내세요', ok: S => Object.keys(S.tech.done).length >= 1 },
  { n: '발전기를 지어 전기를 켜세요', ok: S => !!S.power }, { n: '공장에서 탐색 차량을 만드세요', ok: S => S.vehicles >= 1 }, { n: '초소에서 첫 아이가 태어나게 하세요', ok: S => (S.stats.births || 0) >= 1 },
  { n: '대습격의 밤을 버텨 내세요 (7일마다)', ok: S => (S.stats.hordes || 0) >= 1 }, { n: '식구를 20명으로 늘리세요', ok: S => S.people.length >= 20, pr: S => [S.people.length, 20] },
  { n: '무전 기술을 연구하고 무전탑에 전기를 넣으세요', ok: S => has(S, 'radio') && !!S.power && S.buildings.some(b => b.kind === 'radio' && b.done && (b.care || 0) > 0) } ];
function goalView(S) { const i = S.goal || 0, G = GOALS[i]; if (!G) return null; const pr = G.pr ? G.pr(S) : null; return { i, n: GOALS.length, name: G.n, pr }; }
function goals(S) { const i = S.goal || 0, G = GOALS[i]; if (!G || !G.ok(S)) return; S.goal = i + 1; S.stock.wood += 10; S.stock.scrap += 6; note(S, `목표 달성: ${G.n.replace(/하세요.*$|세요.*$/, '')} · 나무 10, 고철 6을 얻었다.`, 'good');
  if (S.goal >= GOALS.length) { S.won = dayOf(S) + 1; note(S, '무전탑에서 사람 목소리가 들린다. 다른 생존자들과 연락이 닿았다!', 'good'); } }
/* ---- one tick ---- */
function step(S, dt) {
  CUR = S; const d0 = dayOf(S); S.t += dt;
  for (const p of S.people) { const N = p.needs, asleep = p.task && p.task.k === 'sleep' && p.task.ph === 1;
    N.hunger = clamp(N.hunger - dt * 100 / (0.62 * DAY) * (asleep ? 0.45 : 1) * (p.job === 'child' ? 0.6 : 1), 0, 100); if (!asleep) N.energy = clamp(N.energy - dt * 100 / (0.9 * DAY), 0, 100); N.social = clamp(N.social - dt * 100 / (1.3 * DAY), 0, 100);
    if (N.hunger <= 0) { p.health = clamp(p.health - dt * 100 / (1.5 * DAY), 0, 100); if (!p.starveNote) { p.starveNote = 1; note(S, `${p.name}이(가) 굶주리고 있다.`, 'bad'); } } else { p.starveNote = 0; if (p.health < 100 && N.hunger > 50) p.health = clamp(p.health + dt * 100 / (3 * DAY) * (asleep ? healRate(S, p) : 1) * (S.water ? 1.15 : 1), 0, 100); }
    const target = clamp(20 + N.hunger * 0.3 + N.energy * 0.2 + N.social * 0.2 + (p.bed ? 8 : 0) + (p.health - 100) * 0.3 + (S.power ? 4 : 0) + (S.water ? 3 : 0) + (S.clerk ? 3 : 0) - (p.sick > 0 ? 12 : 0), 0, 100); p.mood += (target - p.mood) * Math.min(1, dt / 60);
    threat(S, p); const had = !!p.carry;
    if (p.busyT > 0) { p.busyT -= dt; p.moving = false; p.pose = p.busyPose; }   // a moment to bend and pick the load up or set it down
    else { if (!p.task) p.task = choose(S, p); if (p.task) act(S, p, dt); if (!!p.carry !== had && !p.away && !p.up) { p.busyT = 1.1; p.busyPose = p.carry ? 'take' : 'put'; } }
    if (p.task && p.task.k !== 'sleep' && p.task.k !== 'eat' && p.task.k !== 'scout' && p.task.k !== 'follow' && p.task.k !== 'fight' && p.task.k !== 'flee' && N.hunger < 18 && (S.stock.meal > 0 || S.stock.food > 0) && !p.carry) dropTask(S, p);   // hunger interrupts work
    if (p.task && p.task.k !== 'sleep' && p.task.k !== 'eat' && p.task.k !== 'scout' && p.task.k !== 'follow' && p.task.k !== 'fight' && p.task.k !== 'flee' && N.energy < 6 && !p.carry) dropTask(S, p); }
  for (const b of S.buildings) if (b.crop && b.crop.st === 'grow') { const winter = seasonOf(S) === 3; if (!winter) b.crop.g += dt * (b.crop.care > 0 ? 1 : 0.4) * (S.water ? 1.4 : 1); b.crop.care = Math.max(0, (b.crop.care || 0) - dt / (0.45 * DAY)); if (b.crop.g >= 1.2 * DAY) b.crop.st = 'ripe'; }
  for (const b of S.buildings) { if (!b.done) continue; const d = doorPts(b); if (d && S.people.some(p => !p.away && (Math.hypot(p.x - d.out.x, p.z - d.out.z) < 1.25 || Math.hypot(p.x - d.in.x, p.z - d.in.z) < 1.0) && p.moving)) b.doorT = S.t; }   // a door stands open while someone is passing through it
  stepZombies(S, dt); utilities(S, dt); S.goalT = (S.goalT || 0) - dt; if (S.goalT <= 0) { S.goalT = 1; goals(S); if (S.case && S.t > S.case.until) { const k = S.case.k; S.case = null; if (k === 'protest') riot(S); else if (k !== 'trader' && k !== 'stranger') { loy(S, () => true, -7); note(S, '촌장이 판결을 미뤘다. 주민들이 수군거린다.', 'bad'); } } if (!S.people.length && !S.over) { S.over = dayOf(S) + 1; note(S, '초소에 아무도 남지 않았다.', 'death'); } }
  if (dayOf(S) !== d0) newDay(S);
  const dead = S.people.filter(p => p.health <= 0); for (const p of dead) { dropTask(S, p); for (const b of S.buildings) if (b.beds) b.beds = b.beds.map(x => x === p.id ? 0 : x); const bit = p.hurtT !== undefined && S.t - p.hurtT < 30; note(S, bit ? `${p.name}(${p.age}세)이(가) 좀비에게 당해 숨을 거뒀다.` : `${p.name}(${p.age}세)이(가) 굶주림 끝에 숨을 거뒀다.`, 'death'); S.people.splice(S.people.indexOf(p), 1); for (const q of S.people) q.mood = clamp(q.mood - 8, 0, 100); (S.graves = S.graves || []).push({ name: p.name, age: p.age, day: dayOf(S) + 1, why: bit ? '좀비' : '굶주림' }); }
}
function newDay(S) { const d = dayOf(S), s = seasonOf(S);
  if (s === 0 && d > 0) { for (const p of S.people) p.age++; note(S, `${yearOf(S)}년째 봄이 왔다. 모두 한 살을 먹었다.`, 'time'); } else note(S, `${SEASONS[s]}이(가) 됐다.`, 'time');
  family(S); civics(S);
  // word gets round: a fed, calm outpost draws survivors in by itself, more so when there are beds to spare
  { const n = S.people.length, fed = (S.stock.food + S.stock.meal + (S.stock.meat || 0) * 2) / Math.max(1, n), beds = S.buildings.reduce((a, b) => a + (b.done && b.beds ? b.beds.filter(x => !x).length : 0), 0);
    if (d >= 1 && n > 0 && n < 45 && fed > 2.5 && (n < 10 || beds > 0) && (S.trust === undefined || S.trust >= 45) && rng(S) < 0.5 + (beds > 1 ? 0.2 : 0) + (S.power ? 0.1 : 0)) { const k = Math.min(n < 10 ? 2 : beds, 1 + (rng(S) < 0.45 ? 1 : 0) + (beds >= 4 && rng(S) < 0.3 ? 1 : 0)), a = rr(S, 0, 6.283), names = []; for (let i = 0; i < k; i++) { const q = newPerson(S, { age: Math.round(rr(S, 16, 50)), x: Math.cos(a) * 52 + i, z: Math.sin(a) * 52 + i }); q.needs.hunger = rr(S, 20, 45); q.needs.energy = rr(S, 30, 60); S.people.push(q); names.push(q.name); }
      note(S, `모닥불 연기를 보고 생존자 ${names.join(', ')}이(가) 찾아왔다. 초소 식구가 ${S.people.length}명이 됐다.`, 'join', S.people[S.people.length - 1]); } }
  for (const n of S.nodes) { if (n.kind === 'bush' && s !== 3 && n.amt < NODE.bush.amt) n.amt = Math.min(NODE.bush.amt, n.amt + 3); if (n.kind === 'tree' && n.amt <= 0) { n.grow = (n.grow || 0) + 1; if (n.grow >= 8) { n.amt = NODE.tree.amt; n.grow = 0; } } } }
function setResearch(S, k) { if (!TECH[k] || S.tech.done[k]) return false; if (S.tech.cur !== k) { S.tech.cur = k; S.tech.pts = 0; note(S, `${TECH[k].n} 연구를 시작한다.`); } return true; }
function run(S, seconds, dt) { dt = dt || 0.5; for (let t = 0; t < seconds; t += dt) step(S, dt); return S; }
// a save keeps the facts and drops the scratch work; people simply decide again what to do when it is loaded
function save(S) { return JSON.stringify(S, (k, v) => k === 'task' ? null : RUNTIME_KEYS.includes(k) || k === 'coming' || k === 'workers' || k === 'user' || k === 'moving' || k === 'pose' || k === 'lk' || k === 'shot' || k === 'bowl' || k === 'by' || k === 'making' || k === 'fx' || k === 'alert' ? undefined : v); }
function load(str) { const S = JSON.parse(str); S.orders = S.orders || []; S.gear = S.gear || { spear: 0, armor: 0 }; S.vehicles = S.vehicles || 0; S.vehOut = 0; S.stock.parts = S.stock.parts || 0; S.stock.meat = S.stock.meat || 0; S.arrows = S.arrows || 0; if (S.tools) S.tools.bow = S.tools.bow || 0; S.zombies = S.zombies || []; for (const o of S.zombies) { o.nav = null; o.navK = null; } S.stock.iron = S.stock.iron || 0; S.tools = S.tools || { axe: 0, pick: 0, bow: 0 }; S.tech = S.tech || { cur: null, pts: 0, done: {} }; if (!S.nodes.some(n => n.kind === 'ore')) addOre(S); for (const p of S.people) { p.y = 0; p.up = false; } for (const p of S.people) { p.task = null; p.carry = null; p.away = false; p.nav = null; p.navK = null; } return S; }

return { command, shift, GOALS, goalView, caseView, decide, openCase, riot, family, civics, adult, PRODUCTS, order, unorder, TECH, TOOLS, TOOL_DUR, ROLES, NEED, setResearch, setHome, assign, front, josa, route, loc, LOGS, SEAT_GAP, DAY, HOUR, DAYS_PER_YEAR, SEASONS, RES, BUILD, JOBS, NODE, create, step, run, place, canPlace, demolish, setJob, save, load, dayOf, hourOf, seasonOf, yearOf, isNight, isEvening, clock, footprint, sites, siteReady, note };
});
