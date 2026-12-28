'use strict';
// Kill tickets: the live world hands one to the player who did the most damage to a monster that died; the kill op takes it
// (once) and rolls EXP and drops for that monster. Kept in memory for 10 minutes.
const LIFE = 6e5;
class Tickets {
  constructor(now) { this.now = now || Date.now; this.m = new Map(); this.n = 0; }
  add(cid, k) { const t = this.now(); for (const [id, v] of this.m) { if (t - v.at <= LIFE) break; this.m.delete(id); }   /* the oldest first: those nobody came for */
    const id = (++this.n).toString(36) + Math.floor(Math.random() * 1e9).toString(36); this.m.set(id, Object.assign({}, k, { cid, at: t })); return id; }
  take(cid, id) { const v = this.m.get(String(id || '')); if (!v || v.cid !== cid || this.now() - v.at > LIFE) return null; this.m.delete(String(id)); return v; }
}
module.exports = { Tickets };
