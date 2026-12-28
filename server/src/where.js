'use strict';
// Could a monster of this type be standing here? A coarse map from the world file: each field zone's centre, each dungeon
// floor's arrival point (where its portal lands), the old town rectangle and the boss lairs. A kill reported far from every
// place its type lives earns nothing. Coarse on purpose (zones are a few hundred metres wide and border each other).
const fs = require('fs'), path = require('path');
const { GD } = require('./econ');
const R_ZONE = 520, R_FLOOR = 420, R_BOSS = 160;
function build(file) {
  let w = null; try { w = JSON.parse(fs.readFileSync(file || path.join(__dirname, '../../rpg/world/world.json'), 'utf8')); } catch (e) { return null; }
  const at = new Map(), put = (t, x, z, r) => { if (!at.has(t)) at.set(t, []); at.get(t).push([x, z, r]); };
  const land = {}; for (const p of w.portals || []) if (p.n && p.to) land[p.n] = p.to;
  for (const z of w.zones || []) { const c = z.c || land[z.n]; if (!c || !Array.isArray(z.m)) continue; for (const t of z.m) put(t, c[0], c[1], z.c ? R_ZONE : R_FLOOR); }
  const o = w.old && w.old.rect, old = new Set(); for (const k in GD.SPAWN_MIX || {}) for (const t of GD.SPAWN_MIX[k]) old.add(t);
  for (const t of ['young', 'grey', 'hungry', 'rat', 'hare', 'snake', 'stray', 'boar', 'treant', 'spider', 'wscout', 'hdog', 'fboar', 'bear', 'raider', 'wpig', 'gspider', 'boss', 'scare']) old.add(t);
  for (const [t, x, z] of GD.BOSS_AT || []) put(t, x, z, R_BOSS);
  return { at, old, rect: o ? [Math.min(o[0], o[1]) - 60, Math.max(o[0], o[1]) + 60, Math.min(o[2], o[3]) - 60, Math.max(o[2], o[3]) + 60] : null };
}
class Where {
  constructor(file) { this.m = build(file); }
  ok(t, x, z) {
    const m = this.m; if (!m) return true;   // no world file next to the server: do not judge places
    if (m.rect && m.old.has(t) && x >= m.rect[0] && x <= m.rect[1] && z >= m.rect[2] && z <= m.rect[3]) return true;
    for (const [px, pz, r] of m.at.get(t) || []) if (Math.hypot(px - x, pz - z) <= r) return true;
    return false;
  }
}
module.exports = { Where };
