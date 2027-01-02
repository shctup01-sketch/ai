




(function (root, make) { if (typeof module === 'object' && module.exports) module.exports = make(); else root.REGION = make(); })(typeof self !== 'undefined' ? self : this, () => {
  
  const open = (W, over) => [...new Set(Object.keys(W.add || {}).filter(k => W.add[k]).concat((over || []).filter(k => k in (W.add || {}))))];
  
  const live = (R, L) => (L || []).filter(k => !(R.wait || []).includes(k));
  
  function lay(W, key, R, P) {
    const zo = W.zones.length, fo = (W.floors || (W.floors = [])).length, H = { zo, nm: null }; (W.reg || (W.reg = {}))[key] = H;
    for (const z of R.zones) { const q = Object.assign({}, z), m = live(R, z.m); if (z.m) { q.m = m; q.at = z.at; } W.zones.push(q); }
    W.floors.push(...R.floors); for (const k in R.blocks) { const b = R.blocks[k].slice(); b[2] = Object.assign({}, b[2], { fl: b[2].fl.map(i => i < 0 ? -1 - i : i + fo), reg: key }); W.blocks[k] = b; }
    for (const q of ['signs', 'maps', 'say']) if (R[q] && R[q].length) W[q] = (W[q] || []).concat(R[q]);
    W.portals = W.portals.concat(R.portals); W.calm = (W.calm || []).concat(R.calm); W.nomark = (W.nomark || []).concat(R.nomark || []); W.far = (W.far || []).concat(R.far || []); if (P && R.see) W.see = (W.see || []).concat(R.see); const B = live(R, R.bosses.filter(Boolean).map(b => b[0])); if (W.bosses) W.bosses = W.bosses.concat(R.bosses.filter(b => b && B.includes(b[0])));
    if (P) { Object.assign(P.props, R.props); if (P.ph) for (const i in R.ph) P.ph[i] = R.ph[i]; const at = new Map(Object.keys(P.props).map((n, i) => [n, i])); H.nm = R.names.map(n => at.has(n) ? at.get(n) : -1); }
    return H; }
  
  function rules(R, MT, RGN, DROP, BOSS_AT) { const out = [];
    for (const k in R.mt) { const { new: fresh, ...e } = R.mt[k]; if (fresh && (R.wait || []).includes(k)) continue; MT[k] = Object.assign(fresh ? { calm: 0, cw: 0, dsc: 1, boss: 0, ani: 0, dragon: 0, drop: null, avt: null } : {}, MT[k], e); out.push(k); }
    for (const n in R.rgn) RGN.z[n] = R.rgn[n].map(L => live(R, L)); if (BOSS_AT) for (const b of R.bosses) if (b && live(R, [b[0]]).length && !BOSS_AT.some(q => q[0] === b[0])) BOSS_AT.push(b); for (const k in R.drop) if (!DROP[k] && !(R.wait || []).includes(k)) DROP[k] = R.drop[k]; return out; }
  
  
  const zones = (H, G, mix) => { if (H) for (let i = 0; i < G.length; i++) if (mix ? G[i] > 200 : G[i]) G[i] = mix ? 256 - G[i] + H.zo : G[i] + H.zo; return G; };
  const file = (W, k) => { const b = W.blocks[k], q = b && b[2]; return q && q.n || k; };
  const props = (H, o) => { if (H && H.nm) for (let i = 0; i + 2 < o.length; i += 3) o[i] = H.nm[o[i]]; return o; };
  
  function places(z, c) { if (z.sq && z.sq.c === c) return z.sq; const M = z.sq = new Map(); M.c = c; z.at.forEach((a, i) => { const k = Math.floor(a[0] / c) + ',' + Math.floor(a[1] / c); let L = M.get(k); if (!L) M.set(k, L = []); L.push([a[0], a[1], i]); }); return M; }
  
  const far = (W, x, z) => (W.far || []).find(r => x >= r[0] && z >= r[1] && x < r[2] && z < r[3]) || null;
  
  
  const RISE = { T: 0.8, W: 0.4, FAR: 3, R: 8, GAP: 1.5 };
  const noMark = (W, x, z) => (W.nomark || []).some(r => x >= r[0] && z >= r[1] && x < r[2] && z < r[3]);
  
  const fare = (g, x, z, k) => !g.tp || g.lv <= 1 || !(k > 0) ? 0 : Math.max(10, Math.round(Math.hypot(g.tp[0] - x, g.tp[1] - z) * k / 1000) * 10);
  return { open, lay, rules, zones, file, props, places, far, noMark, live, RISE, fare };
});
