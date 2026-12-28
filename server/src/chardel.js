'use strict';
// Deleting a character takes a day. Asked for, it only begins to wait: by the server's clock, WAIT long, keeping its place and its name. Until the hour comes it can be kept after all,
// and nobody plays it (the door of the world and the operations are shut to it: hours of hunting would otherwise vanish with it). Asking again does not begin the day anew.
// When the hour has come it goes with whatever names it: its stand, its request to join a guild, its place in one. Leaving the game (trial.js leave) does not wait.
const WAIT = 864e5;

const run = (db, sql, ...p) => { try { return Number(db.d.prepare(sql).run(...p).changes); } catch (e) { if (/no such table/.test(e.message)) return 0; throw e; } };
const rows = (db, sql, ...p) => { try { return db.d.prepare(sql).all(...p); } catch (e) { if (/no such table/.test(e.message)) return []; throw e; } };
// a guild goes on without them: their own deposits go, and a lord's place passes to the highest in rank (then in contribution, then in years). The last one out takes the guild along
function guildOut(db, cid) { const m = rows(db, 'SELECT gid FROM gmem WHERE cid = ?', cid)[0]; if (!m) return; run(db, 'DELETE FROM gmem WHERE cid = ?', cid);
  const g = rows(db, 'SELECT own, wh FROM guilds WHERE gid = ?', m.gid)[0]; if (!g) return; const next = rows(db, 'SELECT cid FROM gmem WHERE gid = ? ORDER BY rk DESC, ct DESC, t LIMIT 1', m.gid)[0];
  if (!next) { run(db, 'DELETE FROM gapp WHERE gid = ?', m.gid); run(db, 'DELETE FROM guilds WHERE gid = ?', m.gid); return; }
  run(db, 'UPDATE guilds SET wh = ? WHERE gid = ?', JSON.stringify(JSON.parse(g.wh).filter(o => o.by !== cid)), m.gid);
  if (g.own === cid) { run(db, 'UPDATE guilds SET own = ? WHERE gid = ?', next.cid, m.gid); run(db, 'UPDATE gmem SET rk = 4 WHERE cid = ?', next.cid); } }

class CharDel {
  constructor({ db, live, now, gone }) { this.db = db; this.live = live || null; this.now = now || Date.now; this.gone = gone || null; }   /* gone(cid): told of each one that went */
  left(at) { return at > 0 ? Math.max(1, at - this.now()) : 0; }   /* ms still to wait; 0: it is not waiting */
  ask(acc, row) { const at = Number(row.del_at) || this.now() + WAIT; this.db.setDel(acc, row.cid, at);
    const p = this.live && this.live.byAcc && this.live.byAcc.get(acc); if (p && p.cid === row.cid) this.live.kick(acc, 'del');
    if (this.live && this.live.party) this.live.party.forget(row.cid);   /* also when it left the world a moment ago: a party keeps no place for one who cannot come back */
    return { ok: 1, del: this.left(at) }; }
  keep(acc, row) { this.db.setDel(acc, row.cid, 0); return { ok: 1 }; }
  // those whose hour has come. Looked at before anything that shows or counts characters, and once a minute
  sweep() { const L = this.db.dueDel(this.now()); for (const c of L) { this.db.tx(() => { guildOut(this.db, c.cid); for (const T of ['gapp', 'stalls', 'char_pos']) run(this.db, `DELETE FROM ${T} WHERE cid = ?`, c.cid); this.db.deleteChar(c.acc, c.cid); });
      if (this.live && this.live.lastPos) this.live.lastPos.delete(c.cid); if (this.gone) this.gone(c.cid); } return L.length; }
}
module.exports = { CharDel, guildOut, WAIT };
