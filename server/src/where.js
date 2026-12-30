'use strict';
// Could a monster of this type have died here? The ground itself answers: the zone a spot belongs to (green of the world blocks, as the
// spawn sites read it) must be one the type lives in, or such a zone must lie within EDGE of it, for a monster drawn a little way over the
// border. The old town keeps its rectangle and the bosses a circle round their lairs. A kill reported anywhere else earns nothing.
// Asked only when the kill carries no ticket of the server's own (WILD=0, or no ground to run the monsters on): see op_kill.
const fs = require('fs'), path = require('path');
const { GD } = require('./econ'), { Terrain } = require('./terrain'), { world } = require('./region');
const EDGE = 30, STEP = 2, R_BOSS = 160, R_FAUNA = 45;
// used only when the world blocks cannot be read: a circle round each zone's centre and each dungeon floor's arrival point
const R_ZONE = 520, R_FLOOR = 420;
const NEAR = []; for (let j = -EDGE; j <= EDGE; j += STEP) for (let i = -EDGE; i <= EDGE; i += STEP) if (i * i + j * j <= EDGE * EDGE) NEAR.push([i, j]); NEAR.sort((a, b) => a[0] * a[0] + a[1] * a[1] - b[0] * b[0] - b[1] * b[1]);
function build(file) {
  let w = null; try { w = world(file); } catch (e) { return null; }
  const put = (M, t, x, z, r) => { if (!M.has(t)) M.set(t, []); M.get(t).push([x, z, r]); }, at = new Map(), lair = new Map(), zoned = new Set();
  const land = {}; for (const p of w.portals || []) if (p.n && p.to) land[p.n] = p.to;
  for (const z of w.zones || []) { if (!Array.isArray(z.m)) continue; for (const t of z.m) zoned.add(t); const c = z.c || land[z.n]; if (c) for (const t of z.m) put(at, t, c[0], c[1], z.c ? R_ZONE : R_FLOOR); }
  const o = (w.old || w.was || {}).rect, old = new Set(); for (const k in GD.SPAWN_MIX || {}) for (const t of GD.SPAWN_MIX[k]) old.add(t);
  for (const t of ['young', 'grey', 'hungry', 'rat', 'hare', 'snake', 'stray', 'boar', 'treant', 'spider', 'wscout', 'hdog', 'fboar', 'bear', 'raider', 'wpig', 'gspider', 'boss', 'scare']) old.add(t);
  for (const [t, x, z] of w.bosses || GD.BOSS_AT || []) put(lair, t, x, z, R_BOSS);
  for (const [t, x, z] of w.fauna || []) put(lair, t, x, z, R_FAUNA);   // the animals beside the grounds: round each one's own place
  return { at, lair, old, zoned, rect: o ? [Math.min(o[0], o[1]) - 60, Math.max(o[0], o[1]) + 60, Math.min(o[2], o[3]) - 60, Math.max(o[2], o[3]) + 60] : null };
}
const within = (L, x, z) => !!L && L.some(([px, pz, r]) => Math.hypot(px - x, pz - z) <= r);
class Where {
  // ground: the Terrain the server already holds; without one it is read when first asked
  constructor(file, ground) { this.file = file || path.join(__dirname, '../../rpg/world/world.json'); this.m = build(this.file); this.T = ground || undefined; }
  ground() {
    if (this.T === undefined) { try { this.T = new Terrain(path.resolve(path.dirname(this.file), '..')); } catch (e) { console.error('[where] no ground, places are judged by distance:', e.message); this.T = null; } }
    return this.T; }
  ok(t, x, z) {
    const m = this.m; if (!m) return true;   // no world file next to the server: do not judge places
    if (!Number.isFinite(x) || !Number.isFinite(z)) return false;
    if (m.rect && m.old.has(t) && x >= m.rect[0] && x <= m.rect[1] && z >= m.rect[2] && z <= m.rect[3]) return true;
    if (within(m.lair.get(t), x, z)) return true;
    if (!m.zoned.has(t)) return false;   /* it lives in no zone at all */
    const T = this.ground(); if (!T) return within(m.at.get(t), x, z);
    for (const [i, j] of NEAR) { const Z = T.zoneAt(x + i, z + j); if (Z && Z.m && Z.m.includes(t)) return true; }   /* its own spot first, then outward */
    return false;
  }
}
module.exports = { Where, EDGE };
