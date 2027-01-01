'use strict';
// When each boss was last killed, kept in the database so that a server restart neither brings a dead boss back
// before its next appearance nor moves the appearance minutes (the salt they are hashed from is kept too).
class BossState {
  constructor(db) { const d = this.d = db.d; d.exec('CREATE TABLE IF NOT EXISTS boss_state (srv TEXT NOT NULL, boss TEXT NOT NULL, t INTEGER NOT NULL, PRIMARY KEY (srv, boss)); CREATE TABLE IF NOT EXISTS boss_won (srv TEXT NOT NULL, boss TEXT NOT NULL, gid INTEGER NOT NULL, t INTEGER NOT NULL, PRIMARY KEY (srv, boss))');
    this.ws = d.prepare('INSERT INTO boss_won (srv, boss, gid, t) VALUES (?, ?, ?, ?) ON CONFLICT (srv, boss) DO UPDATE SET gid = excluded.gid, t = excluded.t'); this.wg = d.prepare('SELECT gid, t FROM boss_won WHERE srv = ? AND boss = ?');
    this.wr = d.prepare('SELECT DISTINCT srv FROM boss_won WHERE gid > 0'); this.wl = d.prepare('SELECT boss, gid FROM boss_won WHERE srv = ? AND gid > 0');
    this.qg = d.prepare('SELECT t FROM boss_state WHERE srv = ? AND boss = ?'); this.qs = d.prepare('INSERT INTO boss_state (srv, boss, t) VALUES (?, ?, ?) ON CONFLICT (srv, boss) DO UPDATE SET t = excluded.t'); this.qa = d.prepare('SELECT boss, t FROM boss_state WHERE srv = ?'); }
  get(srv, boss) { const r = this.qg.get(String(srv), String(boss)); return r ? Number(r.t) : 0; }
  set(srv, boss, t) { this.qs.run(String(srv), String(boss), Math.floor(t)); }
  // the guild that last brought a boss down, until it next falls (0: one without a guild did)
  win(srv, boss, gid, t) { this.ws.run(String(srv), String(boss), gid | 0, Math.floor(t)); }
  won(srv, boss) { const r = this.wg.get(String(srv), String(boss)); return r ? { gid: Number(r.gid), t: Number(r.t) } : null; }
  realms() { return this.wr.all().map(r => r.srv); }   /* where some guild's win still stands */
  wins(srv) { return this.wl.all(String(srv)).map(r => [r.boss, Number(r.gid)]); }
  all(srv) { const m = new Map(); for (const r of this.qa.all(String(srv))) m.set(r.boss, Number(r.t)); return m; }
  // when the realm was first opened (kept): a boss nobody has killed yet first comes at its first hour after this, not the moment the server starts
  // A realm that was already being played before this was kept (it has characters older than an hour the first time this is asked) is not "newly opened":
  // it is marked as open since long ago (1), so the bosses standing there stay as they are instead of vanishing until their next hour.
  opened(srv, now) { let v = this.get('open:' + srv, '-'); if (!v) { now = Math.floor(now || Date.now()); let old = 0; try { const r = this.d.prepare('SELECT MIN(created) t FROM chars WHERE srv = ?').get(String(srv)); old = r && r.t && Number(r.t) < now - 3600e3 ? 1 : 0; } catch (e) { /* no such table: nothing was played */ }
      v = old ? 1 : now; this.set('open:' + srv, '-', v); } return v; }
  // one salt per realm, made once
  salt(srv) { let v = this.get('salt:' + srv, '-'); if (!v) { v = 1 + Math.floor(Math.random() * 9e15); this.set('salt:' + srv, '-', v); } return String(v); }
}
module.exports = { BossState };
