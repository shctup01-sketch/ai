'use strict';
// The ruined graveyard and the five floors under it (rpg/world/crypt5.json, built by tools/world/crypt/crypt.py): nothing of it while it is shut; when it is open every door lets one through, every room and
// the way back are reached on the server's own ground, and the page and the server have the same places and numbers. crypt5_check.json holds what the table of rooms says, with nothing written here by hand
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
process.env.WORLD_OPEN = 'crypt5';
const RPG = path.join(__dirname, '../../rpg/'), J = f => JSON.parse(fs.readFileSync(path.join(RPG, f), 'utf8')), RAW = J('world/world.json'), R = J('world/crypt5.json'), CK = JSON.parse(fs.readFileSync(path.join(__dirname, '../../tools/world/crypt/crypt5_check.json'), 'utf8')), CF = JSON.parse(fs.readFileSync(path.join(__dirname, '../../tools/world/crypt/crypt5.json'), 'utf8'));
const { REGION, world, rules } = require('../src/region'), { GD } = require('../src/econ'), { Terrain } = require('../src/terrain'), { Wild, SF } = require('../src/wild'), RG = require('../src/regen'), { page } = require('./page'), D = Math.hypot;
const T = new Terrain(), W = T.world, N0 = RAW.zones.length, OWN = W.zones.slice(N0), FLOORS = OWN.filter(z => z.k === 4 && z.m), Z = R.zones;
const freshGD = () => { const f = require.resolve('../shared/gamedata.json'); return JSON.parse(fs.readFileSync(f, 'utf8')); };
// every place that can be walked to from [x, z] on the server's ground, by half metres, and the way back to where it began
const FL = new Map(), flood = (x, z) => { const k = x + ',' + z; if (!FL.has(k)) FL.set(k, spread(x, z)); return FL.get(k); };
function spread(x, z, max = 2e6) { const key = (i, j) => i * 1e6 + j + 5e5, c = v => Math.floor(v * 2), from = new Map([[key(c(x), c(z)), -1]]), q = [[c(x), c(z)]]; for (let n = 0; n < q.length && n < max; n++) { const [i, j] = q[n]; for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const k = key(i + a, j + b); if (from.has(k) || T.cellBD((i + a + 0.5) / 2, (j + b + 0.5) / 2)) continue; from.set(k, key(i, j)); q.push([i + a, j + b]); } }
  const near = (X, Y, r = 3) => { let b = null; for (let i = c(X - r); i <= c(X + r); i++) for (let j = c(Y - r); j <= c(Y + r); j++) { const k = key(i, j), d = D((i + 0.5) / 2 - X, (j + 0.5) / 2 - Y); if (from.has(k) && (!b || d < b[0])) b = [d, k]; } return b && b[1]; };
  return { has: (X, Y, r) => near(X, Y, r) !== null, way: (X, Y) => { const L = []; for (let k = near(X, Y); k != null && k !== -1; k = from.get(k)) { const i = Math.floor(k / 1e6), j = k - i * 1e6 - 5e5; L.push([(i + 0.5) / 2, (j + 0.5) / 2]); } return L.reverse(); } }; }

test('the region was built from the very table its list of doors and rooms came from', () => { assert.match(R.table, /^[0-9a-f]{40}$/); assert.equal(R.table, CK.table); });

test('while it is shut the world is what world.json says, to the last number', () => {
  assert.equal(RAW.add.crypt5, 0, 'shut in the game'); delete process.env.WORLD_OPEN; try { assert.deepEqual(world(), RAW); const g = freshGD(), was = JSON.stringify(g); rules(g); assert.equal(JSON.stringify(g), was); const t = new Terrain(); assert.equal(t.world.zones.length, N0); assert.equal(Object.keys(t.world.blocks).filter(k => R.blocks[k]).length, 0);
    for (const p of R.portals) assert.ok(!t.world.portals.some(q => q.to[0] === p.to[0] && q.to[1] === p.to[1])); } finally { process.env.WORLD_OPEN = 'crypt5'; }
  for (const k in R.blocks) assert.ok(!RAW.blocks[k], 'no block of the land is taken: ' + k);
});

test('open: a graveyard and floors under it, one after the other, darker as they go down, named and levelled', () => {
  assert.deepEqual(OWN.map(z => z.n), Z.map(z => z.n)); assert.equal(FLOORS.length, CF['층']['층마다'].length); assert.equal(OWN[0].k, 0); let last = 1; FLOORS.forEach((z, i) => { assert.equal(z.light.min, CF['층']['층마다'][i]['가장 어두운 곳']); assert.ok(z.light.min <= last); last = z.light.min; assert.ok(z.lv < z.hi); if (i) assert.ok(z.lv >= FLOORS[i - 1].lv); });
  assert.equal(new Set(W.zones.map(z => z.n)).size >= new Set(RAW.zones.map(z => z.n)).size + OWN.length, true, 'names of their own'); for (const z of FLOORS) assert.ok(!JSON.stringify(z.light.amb).includes('null'));
});

test('every door lets one through, and from the stairs every room is reached, the way down and the way out', () => {
  const by = (n, a) => W.portals.filter(p => T.zoneAt(...p[a]) && T.zoneAt(...p[a]).n === n); assert.equal(CK.areas.length, FLOORS.length + 1); let doors = 0, rooms = 0;
  CK.areas.forEach((A, i) => { const n = OWN[i].n, start = W.portals.find(p => p.n === n), F = flood(...start.to); assert.ok(!T.blocked(...start.to, 0.4));
    for (const [w, x, z, X, Y, wide] of A.doors) { assert.ok(wide >= 5, `${n} ${w} ${wide}`); const L = T.findPath(x, z, X, Y); assert.ok(L, `${n} ${w}: no way`); let d = 0, p = [x, z]; for (const q of L) { d += D(q[0] - p[0], q[1] - p[1]); p = q; } assert.ok(d < 16, `${n} ${w}: ${d.toFixed(1)} m round`); doors++; }
    for (const [w, x, z] of A.rooms) { assert.ok(F.has(x, z), `${n} ${w}`); rooms++; }
    for (const p of by(n, 'p')) assert.ok(F.has(...p.p, p.r), `${n} → ${p.n}`); for (const p of by(n, 'to')) assert.ok(F.has(...p.to), `into ${n}`); });
  assert.ok(doors > 100 && rooms > 60, `${doors} ${rooms}`);
});

test('one walks from the land to the last room and back: the server lets every step and every stair pass', () => {
  const { Live } = require('../src/live'), names = [...FLOORS.map(z => z.n)], bossRoom = Z[Z.length - 1], P = W.portals, seat = CK.areas[CK.areas.length - 1].rooms.slice(-1)[0]; const L = Object.create(Live.prototype); L.terrain = T; let steps = 0, stairs = 0, metres = 0; const p = {};
  const go = (a, b) => { const F = flood(...a), way = F.way(...b); assert.ok(way.length, `no way ${a} → ${b}`); let [x, z] = a; const put = q => { const d = D(q[0] - x, q[1] - z); assert.ok(L.moveOk(p, x, z, q[0], q[1], 0), `held at ${x} ${z} → ${q}`); [x, z] = q; steps++; metres += d; }; for (let i = 3; i < way.length; i += 4) put(way[i]); put(way[way.length - 1]); return [x, z]; };
  const jump = (at, q) => { assert.ok(D(at[0] - q.p[0], at[1] - q.p[1]) < q.r + 3); assert.ok(L.moveOk(p, ...at, ...q.to, 0), 'the stairs to ' + q.n); stairs++; return q.to; };
  const from = (n, to) => P.find(q => q.n === to && (T.zoneAt(...q.p) || {}).n === n), outside = P.filter(q => q.n === OWN[0].n && !OWN.includes(T.zoneAt(...q.p))); assert.equal(outside.length, CF['가는 길'].length);
  for (const g of outside) { let at = jump(g.p, g), n = OWN[0].n; const line = [OWN[0].n, ...names]; for (const m of names) { const q = from(n, m); at = jump(go(at, q.p), q); n = m; } at = go(at, seat.slice(1)); assert.equal(T.zoneAt(...at).n, bossRoom.n, 'in the last room');
    for (let i = line.length - 2; i >= 0; i--) { const q = from(line[i + 1], line[i]); at = jump(go(at, q.p), q); } const back = P.find(q => q.p[0] !== g.p[0] && OWN[0] === T.zoneAt(...q.p) && q.n === (T.zoneAt(...g.p) || {}).n); at = jump(go(at, back.p), back); assert.ok(!OWN.includes(T.zoneAt(...at))); }
  assert.ok(!L.moveOk(p, ...outside[0].p, ...from(names[0], names[1]).to, 0), 'no jump past the stairs'); assert.ok(steps > 1000 && stairs === outside.length * (names.length + 1) * 2, `${steps} ${stairs}`); console.log(`  walked ${Math.round(metres)} m, ${steps} steps, ${stairs} stairs and gates`);
});

test('its walls hold: nobody walks from a room into the rock', () => { const L = Object.create(require('../src/live').Live.prototype); L.terrain = T; const p = {}; let n = 0;
  for (const A of CK.areas.slice(1)) for (const [, x, z] of A.rooms) for (let a = 0; a < 8; a++) { const u = Math.cos(a * Math.PI / 4), v = Math.sin(a * Math.PI / 4); for (let d = 1; d < 60; d++) if (T.blocked(x + u * d, z + v * d, 0.05)) { assert.ok(!L.moveOk(p, x + u * (d - 1), z + v * (d - 1), x + u * d, z + v * d, 0)); n++; break; } } assert.ok(n > 300, String(n)); });

test('the places of its monsters: on open ground of their own floor, off the calm ground, nobody whose picture is waiting, none in the room before the last one', () => {
  for (const [i, z] of OWN.entries()) if (z.at) { const F = flood(...W.portals.find(p => p.n === z.n).to); assert.ok(z.at.length > 100); for (const [x, y, r] of z.at) { assert.ok(!T.blocked(x, y, 0.5)); assert.equal(T.zoneAt(x, y), z); assert.ok(F.has(x, y, 1)); assert.ok(z.rk[r].length); for (const c of R.calm) assert.ok(D(c[0] - x, c[1] - y) >= c[2] - 0.6, `${z.n} ${x} ${y}`); }
    for (const k of z.m) assert.ok(GD.MT[k] && !R.wait.includes(k)); assert.deepEqual(z.m, Z[i].m.filter(k => !R.wait.includes(k))); }
  const A = CK.areas[CK.areas.length - 1], z = FLOORS[FLOORS.length - 1]; assert.equal(A.gather.length, 1); for (const q of A.rooms) if (A.gather.includes(q[0])) { assert.ok(!z.at.some(a => D(a[0] - q[1], a[1] - q[2]) < 12), 'nobody stands there'); assert.ok(!(W.calm || []).some(c => D(c[0] - q[1], c[1] - q[2]) < c[2]), 'and no rule of its own'); }
});

test('the server fills a floor from those places and nowhere else', () => { let now = 1e12; const z = FLOORS[0], w = new Wild(T, { now: () => now, salt: 's', R: Math.random }), C = SF.C, seen = new Set(); let n = 0; w.scan([]); const S = new Map(z.at.map((a, i) => [z.n + ':' + i, a]));
  for (let i = Math.floor(Math.min(...z.at.map(a => a[0])) / C) - 1, e = Math.max(...z.at.map(a => a[0])) / C + 1; i <= e; i++) for (let j = Math.floor(Math.min(...z.at.map(a => a[1])) / C) - 1, f = Math.max(...z.at.map(a => a[1])) / C + 1; j <= f; j++) for (const s of w.cell(i, j).s) { if (s.Z !== z) continue; assert.ok(S.has(s.k), s.k); seen.add(s.k); const b = w.born(s, true); if (b) { n++; assert.ok(z.m.includes(b[0])); assert.ok(D(b[1] - s.x, b[2] - s.z) <= REGION.PL + 0.01); } }
  assert.equal(seen.size, z.at.length); assert.ok(n > z.at.length * 0.9, `${n} of ${z.at.length}`); });

test('two in five of those that stand there or more give 루엔, and the numbers are those of other monsters of their level', () => { const sh = RG.shares(), RAWMT = freshGD().MT;
  for (const z of OWN) if (z.at) { let coin = 0, sum = 0; for (const [, , r] of z.at) { const L = REGION.only(RG.lists(z), z.rk[r]); let t = 0, c = 0; L.forEach((q, i) => { if (q.length) { t += sh[i]; c += sh[i] * q.filter(k => GD.MT[k].gc > 0).length / q.length; } }); if (t) { sum++; coin += c / t; } } assert.ok(coin / sum >= 0.395, `${z.n} ${(coin / sum).toFixed(3)}`); }
  const land = new Set(); for (const z of RAW.zones) if (z.k === 0) for (const k of z.m || []) land.add(k); for (const k in R.mt) { const e = R.mt[k], q = GD.MT[k]; if (!q) { assert.ok(R.wait.includes(k)); continue; } const was = RAWMT[k]; if (was && was.lv >= q.lv) { assert.ok(q.exp * (q.tank || 1) <= was.exp * (was.tank || 1) && q.gold <= was.gold, `${k}: no more than it gives now`); continue; } const most = Math.max(...Object.keys(RAWMT).filter(n => !RAWMT[n].boss && !RAWMT[n].ani && Math.abs(RAWMT[n].lv - q.lv) <= 3 && RAWMT[n].exp).map(n => RAWMT[n].exp * (RAWMT[n].tank || 1))); assert.ok(q.exp * (q.tank || 1) <= most, `${k} ${q.exp} ${most}`); assert.equal(q.name, e.name || q.name); } });

test('one model, one name', () => { const by = new Map(); for (const z of W.zones) for (const k of z.m || []) { const q = GD.MT[k]; if (!q || q.ani) continue; const key = q.spr || k; if (!by.has(key)) by.set(key, new Set()); by.get(key).add(q.name); } for (const z of OWN) for (const k of z.m || []) assert.equal(by.get(GD.MT[k].spr || k).size, 1, k); });

test('the page has the same land, numbers and places, and the pages of the book name them', () => { const P = page(), { X, ev } = P, w = JSON.parse(JSON.stringify(RAW)), pr = J('world/props.json'), n0 = Object.keys(pr.props).length; X.REGION = REGION; X.__R = JSON.parse(JSON.stringify(R)); X.__w = w; X.__p = pr; w.add.crypt5 = 1; REGION.lay(w, 'crypt5', X.__R, pr); assert.equal(Object.keys(pr.props).length, n0 + Object.keys(R.props).length, 'names of its own'); assert.ok(w.reg.crypt5.nm.every(i => i >= 0), 'every prop it places is there');
  ev('REGS.push(["crypt5", __R]); wInit(window.__w, window.__p)'); assert.equal(JSON.stringify(w.zones.map(z => [z.n, z.lv, z.m, z.at])), JSON.stringify(W.zones.map(z => [z.n, z.lv, z.m, z.at]))); const M = JSON.parse(ev(`JSON.stringify(${JSON.stringify(Object.keys(R.mt))}.map(k => MT[k] && [MT[k].name, MT[k].lv, MT[k].hp, MT[k].exp, MT[k].tank || 0, MT[k].dmg, MT[k].gold || 0]))`));
  Object.keys(R.mt).forEach((k, i) => { const q = GD.MT[k]; assert.deepEqual(M[i], q ? [q.name, q.lv, q.hp, q.exp, q.tank || 0, q.dmg, q.gold || 0] : null, k); });
  let e = null; X.document.body.appendChild = q => { e = q; }; ev('cdxLoad.on = 0; cdxLoad()'); const vm = require('vm'); vm.runInContext(P.file('codex.js'), X); if (e && e.onload) e.onload(); const C = X.CX, book = t => { C.tab = t; C.cat[t] = 'all'; return X.cdxHtml(); }; let h = book('mob'); for (const z of FLOORS) for (const k of z.m) { C.sel.mob = k; h = book('mob'); assert.ok(h.includes(z.n.replace(/ \d+층$/, '')), `${k} ${z.n}`); assert.ok(!/undefined|NaN/.test(h.replace(/<[^>]*>/g, ' ')), k); } assert.ok(!book('boss').includes(GD.MT[R.bosses[0][0]].name), 'its picture is waiting: not in the book');
});

test('when the pictures come and the list is empty: the two new kinds and the one in the last room are there, and he stays in it', () => { const O = JSON.parse(JSON.stringify(R)); O.wait = []; const g = freshGD(), w = JSON.parse(JSON.stringify(RAW)); REGION.lay(w, 'crypt5', O); REGION.rules(O, g.MT, g.RGN, g.DROP, g.BOSS_AT); const all = new Set(w.zones.slice(N0).flatMap(z => z.m || [])); for (const k of R.wait) { assert.ok(g.MT[k], k); if (!g.MT[k].boss) { assert.ok(all.has(k), k); assert.ok(g.DROP[k], 'gives something: ' + k); } }
  const [k, x, z] = O.bosses[0], room = OWN[OWN.length - 1]; assert.ok(w.bosses.some(b => b[0] === k) && g.BOSS_AT.some(b => b[0] === k)); assert.equal(T.zoneAt(x, z), room); assert.equal(g.RAID ? g.RAID[k].min : 10, 10);
  const far = GD.BOSS_RULE.cave; for (let a = 0; a < 32; a++) { const X = x + Math.cos(a * Math.PI / 16) * (far - 1), Y = z + Math.sin(a * Math.PI / 16) * (far - 1); if (!T.blocked(X, Y, 0.3)) assert.equal(T.zoneAt(X, Y), room, `as far as it goes: ${a}`); } });

test('no place there is remembered with the scroll', () => { for (const [i, z] of OWN.entries()) if (z.at) assert.equal(REGION.noMark(W, ...z.at[0]), i > 0, z.n); });

test('its files: each there, and a floor is no heavier to come into than a ground of the land', () => { const size = f => fs.statSync(path.join(RPG, 'world', f)).size, of = k => [['d', 'png'], ['x', 'webp'], ['h', 'webp'], ['g', 'webp'], ['o', 'bin']].map(([t, e]) => `${t}_${k}.${e}`).filter(f => fs.existsSync(path.join(RPG, 'world', f))).reduce((s, f) => s + size(f), 0);
  for (const k in R.blocks) for (const f of [`d_${k}.png`, `x_${k}.webp`, `o_${k}.bin`]) assert.ok(fs.existsSync(path.join(RPG, 'world', f)), f); for (const p in R.ph) size(`p${p}.webp`); for (const f of R.floors) size(f.im); const land = Object.keys(RAW.blocks).map(of), most = Math.max(...land), own = Object.keys(R.blocks).map(of); assert.ok(Math.max(...own) <= most, `${Math.max(...own)} ${most}`); });

test('over the wire: one who stands at the way in goes down, floor by floor, and comes up again; a jump from elsewhere is put back', async () => {
  const http = require('http'), WebSocket = require('ws'), { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { Tickets } = require('../src/tickets'), db = new Db(':memory:'), live = new Live({ cfg: {}, db, tickets: new Tickets(), terrain: T }), wss = new WebSocket.Server({ noServer: true }), srv = http.createServer();
  srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, ws => live.conn(ws, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  try { const from = (a, b) => W.portals.find(q => q.n === b.n && T.zoneAt(...q.p) === a), g = W.portals.find(q => q.n === OWN[0].n && !OWN.includes(T.zoneAt(...q.p))), r = await db.register('walker', 'abc123'), c = db.createChar('walker', 'draen', 'knight_m', '묘지기', { lv: 30 }, 6), ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}/live`), box = [], cm = v => Math.round(v * 100), wait = ms => new Promise(ok => setTimeout(ok, ms)); ws.on('message', d => box.push(JSON.parse(d)));
    await new Promise(ok => ws.on('open', ok)); ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: r.tok, cid: c.cid, x: cm(g.p[0]), z: cm(g.p[1]), ap: { lk: 'knight_m', ly: ['sword1'], lv: 30 } })); for (let i = 0; i < 100 && !box.some(m => m.t === 'ok'); i++) await wait(20); assert.ok(box.some(m => m.t === 'ok'), JSON.stringify(box).slice(0, 200));
    const me = () => [...live.all].find(q => q.cid === c.cid), mv = async (x, z) => { box.length = 0; ws.send(JSON.stringify({ t: 'mv', x: cm(x), z: cm(z), d: 0, a: 0 })); await wait(60); return !box.some(m => m.t === 'pos') && Math.abs(me().x - cm(x)) < 2 && Math.abs(me().z - cm(z)) < 2; }, put = (x, z) => { const q = me(); q.x = cm(x); q.z = cm(z); q.realm.place(q); };
    const line = [OWN[0], ...FLOORS]; put(...g.p); assert.ok(await mv(...g.to)); assert.equal(await mv(...from(line[2], line[1]).to), false, 'no jump from the wrong place');
    for (let i = 0; i + 1 < line.length; i++) { const q = from(line[i], line[i + 1]); put(...q.p); assert.ok(await mv(...q.to), q.n); assert.equal(T.zoneAt(me().x / 100, me().z / 100), line[i + 1]); } for (let i = line.length - 1; i > 0; i--) { const q = from(line[i], line[i - 1]); put(...q.p); assert.ok(await mv(...q.to), 'up to ' + q.n); }
    const z = FLOORS[0], a = z.at[0]; put(a[0] + 6, a[1] + 6); me().fillT = 1e12; for (let i = 0; i < 40 && !me().mseen.size; i++) await wait(100); assert.ok(me().mseen.size > 0, 'its monsters are seen'); ws.close();
  } finally { live.close(); wss.close(); srv.close(); db.close(); } });
