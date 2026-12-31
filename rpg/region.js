// A region that is made ready in a file of its own (world/<key>.json, tools/world/crypt/crypt.py) and laid over the world only when world.json opens it: "add": { "<key>": 1 }. With 0 nothing is read and
// nothing changes. The page and the server both use this file, so both see the same land, the same numbers and the same places. Inside such a file everything counts from its own beginning: zones from 1,
// floors from 0, props by name. It fits any world, whatever that has grown to since.
//   wait: kinds whose pictures are not there yet. They are in the file with all their numbers, but stand nowhere: take a name off the list and it is born
(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.REGION = make(); })(typeof self !== 'undefined' ? self : this, () => {
  // the regions that are open. over: keys opened whatever the file says (tests)
  const open = (W, over) => [...new Set(Object.keys(W.add || {}).filter(k => W.add[k]).concat((over || []).filter(k => k in (W.add || {}))))];
  // the kinds of a region that may stand in it now, by ground
  const live = (R, L) => (L || []).filter(k => !(R.wait || []).includes(k));
  // lays the region over the world (and over its props, on the page). Returns what a block of it needs to be read: { zo: added to its zone numbers, nm: its prop numbers }
  function lay(W, key, R, P) {
    const zo = W.zones.length, fo = (W.floors || (W.floors = [])).length, H = { zo, nm: null }; (W.reg || (W.reg = {}))[key] = H;
    for (const z of R.zones) { const q = Object.assign({}, z), m = live(R, z.m); if (z.m) { q.m = m; q.at = z.at; q.rk = z.rk.map(L => { const l = live(R, L); return l.length ? l : m; }); } W.zones.push(q); }
    W.floors.push(...R.floors); for (const k in R.blocks) { const b = R.blocks[k].slice(); b[2] = Object.assign({}, b[2], { fl: b[2].fl.map(i => i < 0 ? -1 - i : i + fo), reg: key }); W.blocks[k] = b; }
    for (const q of ['signs', 'tps', 'maps']) if (R[q] && R[q].length) W[q] = (W[q] || []).concat(R[q]);
    W.portals = W.portals.concat(R.portals); W.calm = (W.calm || []).concat(R.calm); W.nomark = (W.nomark || []).concat(R.nomark || []); W.far = (W.far || []).concat(R.far || []); if (P && R.see) W.see = (W.see || []).concat(R.see); const B = live(R, R.bosses.filter(Boolean).map(b => b[0])); if (W.bosses) W.bosses = W.bosses.concat(R.bosses.filter(b => b && B.includes(b[0])));
    if (P) { Object.assign(P.props, R.props); if (P.ph) for (const i in R.ph) P.ph[i] = R.ph[i]; const at = new Map(Object.keys(P.props).map((n, i) => [n, i])); H.nm = R.names.map(n => at.has(n) ? at.get(n) : -1); }
    return H; }
  // the numbers of its monsters go over those of the game. A kind keeps everything the region does not name: what it drops, its size, its voice. rgn: who is 상 · 중 · 하 on its grounds
  function rules(R, MT, RGN, DROP, BOSS_AT) { const out = [];
    for (const k in R.mt) { const { new: fresh, ...e } = R.mt[k]; if (fresh && (R.wait || []).includes(k)) continue; MT[k] = Object.assign(fresh ? { calm: 0, cw: 0, dsc: 1, boss: 0, ani: 0, dragon: 0, drop: null, avt: null } : {}, MT[k], e); out.push(k); }
    for (const n in R.rgn) RGN.z[n] = R.rgn[n].map(L => live(R, L)); if (BOSS_AT) for (const b of R.bosses) if (b && live(R, [b[0]]).length && !BOSS_AT.some(q => q[0] === b[0])) BOSS_AT.push(b); for (const k in R.drop) if (!DROP[k] && !(R.wait || []).includes(k)) DROP[k] = R.drop[k]; return out; }
  // the numbers of a block as they lie in its files → those of the world. Where the region lies on land the world already has (tools/world/crypt/join.py) a block is of both: "mix". There the numbers of the
  // world's zones are the world's own, the region's are counted down from 256, and the world's floors are -1, -2 .. in the block's list. file: what the block's files are called; the world's own stay as they are
  const zones = (H, G, mix) => { if (H) for (let i = 0; i < G.length; i++) if (mix ? G[i] > 200 : G[i]) G[i] = mix ? 256 - G[i] + H.zo : G[i] + H.zo; return G; };
  const file = (W, k) => { const b = W.blocks[k], q = b && b[2]; return q && q.n || k; };
  const props = (H, o) => { if (H && H.nm) for (let i = 0; i + 2 < o.length; i += 3) o[i] = H.nm[o[i]]; return o; };
  // the places of a ground that has its own list of them (zone.at: [x, z, which kinds]), by squares of c metres
  function places(z, c) { if (z.sq && z.sq.c === c) return z.sq; const M = z.sq = new Map(); M.c = c; z.at.forEach((a, i) => { const k = Math.floor(a[0] / c) + ',' + Math.floor(a[1] / c); let L = M.get(k); if (!L) M.set(k, L = []); L.push([a[0], a[1], z.rk[a[2]], i]); }); return M; }
  // a place of a ground kept for the place's own kinds: what may stand there of the ground's three lists
  const only = (L, k) => L.map(q => q.filter(t => k.includes(t)));
  // ground that lies apart from the land (far: [[x0, z0, x1, z1, x, z]..]) and where the land's map shows it: at the way in
  const far = (W, x, z) => (W.far || []).find(r => x >= r[0] && z >= r[1] && x < r[2] && z < r[3]) || null;
  const PL = 4;   // one that is born stands this close to its place, m
  const noMark = (W, x, z) => (W.nomark || []).some(r => x >= r[0] && z >= r[1] && x < r[2] && z < r[3]);
  return { open, lay, rules, zones, file, props, places, only, far, noMark, live, PL };
});
