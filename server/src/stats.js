'use strict';
// What the control room looks at: plain records of what happened, gathered in memory and written once a minute (never in the path of a game request).
//
//   drops_log   the watched items only, as they drop: enchant scrolls (젤 · 데이), luxury pieces, skill books, MR armour. Materials are not kept.
//   boss_log    a boss appearing (spawn) and dying (kill: who, which guild, what it gave)
//   ruen_day    루엔 made and spent, summed by day (Asia/Seoul), realm and kind (the op's name with + or -)
//   trades_log  what changed hands for how much: market, stall, 1:1 trade
//   online_5m   every five minutes: how many are in, by level band and class
//   kills_day   kills by species and day (to notice a species hunted far more than usual)
//   sessions    who was in from when to when, with the address only as a salted hash; rows older than 30 days are deleted
// Kills by species and week are already kept by weekly.js (table weekly); the control room reads that one.
const crypto = require('crypto');
const { GD, IT, MT } = require('./econ');
const KST = 9 * 3600e3, DAY = 86400e3;
const LUX = new Set(); for (const k in GD.DROP) for (const r of GD.DROP[k][2]) if (r[5] === 'L') LUX.add(r[0]);
const MRSET = new Set(['hm_seal', 'ck_star']); for (const k in IT) if (IT[k].mrE != null) MRSET.add(k);
// which watched line an item belongs to (null: not watched)
const cat = (id, boss) => id === 'scrA' ? (boss ? 'zel_boss' : 'zel_mob') : id === 'scrW' ? (boss ? 'day_boss' : 'day_mob') : /^bk_/.test(id) ? (boss ? 'book_boss' : 'book_mob') : MRSET.has(id) ? 'mr' : LUX.has(id) ? (boss ? 'lux_boss' : 'lux_mob') : null;
const band = lv => lv <= 10 ? 0 : lv <= 20 ? 1 : lv <= 30 ? 2 : lv <= 40 ? 3 : 4;
const dayOf = t => Math.floor((t + KST) / DAY);

class Stats {
  constructor({ db, now, salt, every } = {}) {
    this.now = now || Date.now; this.buf = { drop: [], boss: [], trade: [], on: [], ss: [], se: [] }; this.ru = new Map(); this.kl = new Map(); this.open = new Map(); this.timer = null; this.census = null; this.last5 = 0;
    const d = this.d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS drops_log (t INTEGER NOT NULL, srv TEXT NOT NULL, cid TEXT NOT NULL, item TEXT NOT NULL, n INTEGER NOT NULL, src TEXT NOT NULL, mob TEXT NOT NULL, cat TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS drops_t ON drops_log(t);
      CREATE TABLE IF NOT EXISTS boss_log (t INTEGER NOT NULL, srv TEXT NOT NULL, boss TEXT NOT NULL, ev TEXT NOT NULL, cid TEXT NOT NULL DEFAULT '', gid INTEGER NOT NULL DEFAULT 0, drops TEXT NOT NULL DEFAULT '');
      CREATE INDEX IF NOT EXISTS boss_t ON boss_log(t);
      CREATE INDEX IF NOT EXISTS boss_sbe ON boss_log(srv, boss, ev, t);
      CREATE TABLE IF NOT EXISTS ruen_day (day INTEGER NOT NULL, srv TEXT NOT NULL, kind TEXT NOT NULL, sum INTEGER NOT NULL, PRIMARY KEY (day, srv, kind));
      CREATE TABLE IF NOT EXISTS kills_day (day INTEGER NOT NULL, srv TEXT NOT NULL, mob TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, srv, mob));
      CREATE TABLE IF NOT EXISTS trades_log (t INTEGER NOT NULL, srv TEXT NOT NULL, item TEXT NOT NULL, n INTEGER NOT NULL, price INTEGER NOT NULL, kind TEXT NOT NULL, a TEXT NOT NULL DEFAULT '', b TEXT NOT NULL DEFAULT '');
      CREATE INDEX IF NOT EXISTS trades_t ON trades_log(t);
      CREATE TABLE IF NOT EXISTS online_5m (t INTEGER NOT NULL, srv TEXT NOT NULL, n INTEGER NOT NULL, lv TEXT NOT NULL, cls TEXT NOT NULL, PRIMARY KEY (t, srv));
      CREATE TABLE IF NOT EXISTS sessions (sid INTEGER PRIMARY KEY AUTOINCREMENT, cid TEXT NOT NULL, srv TEXT NOT NULL, ip_hash TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL DEFAULT 0);
      CREATE INDEX IF NOT EXISTS sessions_start ON sessions(start);
      CREATE INDEX IF NOT EXISTS sessions_end ON sessions(end);
      CREATE TABLE IF NOT EXISTS stat_meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);`);
    const q = s => d.prepare(s);
    this.q = { drop: q('INSERT INTO drops_log (t, srv, cid, item, n, src, mob, cat) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'), boss: q('INSERT INTO boss_log (t, srv, boss, ev, cid, gid, drops) VALUES (?, ?, ?, ?, ?, ?, ?)'),
      ruen: q('INSERT INTO ruen_day (day, srv, kind, sum) VALUES (?, ?, ?, ?) ON CONFLICT (day, srv, kind) DO UPDATE SET sum = sum + excluded.sum'),
      kill: q('INSERT INTO kills_day (day, srv, mob, n) VALUES (?, ?, ?, ?) ON CONFLICT (day, srv, mob) DO UPDATE SET n = n + excluded.n'), gcK: q('DELETE FROM kills_day WHERE day < ?'),
      trade: q('INSERT INTO trades_log (t, srv, item, n, price, kind, a, b) VALUES (?, ?, ?, ?, ?, ?, ?, ?)'), on: q('INSERT OR REPLACE INTO online_5m (t, srv, n, lv, cls) VALUES (?, ?, ?, ?, ?)'),
      ss: q('INSERT INTO sessions (cid, srv, ip_hash, start) VALUES (?, ?, ?, ?)'), se: q('UPDATE sessions SET end = ? WHERE sid = ?'), stale: q('UPDATE sessions SET end = start WHERE end = 0'),
      gcS: q('DELETE FROM sessions WHERE start < ?'), gcO: q('DELETE FROM online_5m WHERE t < ?'), meta: q('SELECT v FROM stat_meta WHERE k = ?'), setMeta: q('INSERT OR REPLACE INTO stat_meta (k, v) VALUES (?, ?)') };
    // the salt of the address hashes: made once, kept in the database (never leaves the server)
    let s = salt || (this.q.meta.get('salt') || {}).v; if (!s) { s = crypto.randomBytes(24).toString('hex'); this.q.setMeta.run('salt', s); } this.salt = s;
    this.q.stale.run();   /* sessions left open by a crash */
    if (every !== 0) { this.timer = setInterval(() => this.tick(), (every || 60) * 1000); this.timer.unref && this.timer.unref(); }
  }
  ipHash(ip) { return crypto.createHmac('sha256', this.salt).update(String(ip)).digest('hex').slice(0, 24); }
  // ---- what the game reports
  drop(srv, cid, item, n, boss, mob, t) { const c = cat(item, boss); if (c) this.buf.drop.push([t || this.now(), srv, cid, item, n | 0 || 1, boss ? 'boss' : 'mob', mob, c]); }
  boss(srv, boss, ev, cid, gid, drops, t) { this.buf.boss.push([t || this.now(), srv, boss, ev, cid || '', gid | 0, drops ? JSON.stringify(drops) : '']); }
  ruen(srv, kind, v, t) { v = Math.round(v); if (!v) return; const k = dayOf(t || this.now()) + '|' + srv + '|' + kind + (v > 0 ? '+' : '-'); this.ru.set(k, (this.ru.get(k) || 0) + Math.abs(v)); }
  kill(srv, mob, t) { const k = dayOf(t || this.now()) + '|' + srv + '|' + mob; this.kl.set(k, (this.kl.get(k) || 0) + 1); }
  trade(srv, item, n, price, kind, a, b, t) { this.buf.trade.push([t || this.now(), srv, item, n | 0, Math.round(price), kind, a || '', b || '']); }
  sessStart(cid, srv, ip, t) { this.sessEnd(cid, t); const r = this.q.ss.run(cid, srv, this.ipHash(ip), t || this.now()); this.open.set(cid, Number(r.lastInsertRowid)); }
  sessEnd(cid, t) { const sid = this.open.get(cid); if (sid == null) return; this.open.delete(cid); this.q.se.run(t || this.now(), sid); }
  // who is in now: [{ srv, lv, ch }]
  snap(list, t) { t = t || this.now(); const by = new Map(); for (const p of list) { let o = by.get(p.srv); if (!o) by.set(p.srv, o = { n: 0, lv: [0, 0, 0, 0, 0], cls: {} }); o.n++; o.lv[band(p.lv | 0)]++; const c = String(p.ch || '').split('_')[0]; o.cls[c] = (o.cls[c] || 0) + 1; }
    const t5 = Math.floor(t / 300e3) * 300e3; for (const [srv, o] of by) this.buf.on.push([t5, srv, o.n, JSON.stringify(o.lv), JSON.stringify(o.cls)]); if (!by.size) this.buf.on.push([t5, '*', 0, '[0,0,0,0,0]', '{}']); }
  tick() { const t = this.now(); if (this.census && t - this.last5 >= 300e3) { this.last5 = t; try { this.snap(this.census(), t); } catch (e) { console.error('[stats] census', e.message); } } this.flush(t); }
  // one transaction for everything gathered since the last time
  flush(t) { t = t || this.now(); const B = this.buf; if (!B.drop.length && !B.boss.length && !B.trade.length && !B.on.length && !this.ru.size && !this.kl.size) return;
    this.d.exec('BEGIN IMMEDIATE');
    try { for (const r of B.drop) this.q.drop.run(...r); for (const r of B.boss) this.q.boss.run(...r); for (const r of B.trade) this.q.trade.run(...r); for (const r of B.on) this.q.on.run(...r);
      for (const [k, v] of this.ru) { const [day, srv, kind] = k.split('|'); this.q.ruen.run(+day, srv, kind, v); }
      for (const [k, v] of this.kl) { const [day, srv, mob] = k.split('|'); this.q.kill.run(+day, srv, mob, v); }
      if (t - (this.gcT || 0) > 3600e3) { this.gcT = t; this.q.gcS.run(t - 30 * DAY); this.q.gcO.run(t - 90 * DAY); this.q.gcK.run(dayOf(t) - 60); }
      this.d.exec('COMMIT'); } catch (e) { try { this.d.exec('ROLLBACK'); } catch (e2) {} console.error('[stats] flush', e.message); return; }
    B.drop.length = B.boss.length = B.trade.length = B.on.length = 0; this.ru.clear(); this.kl.clear(); }
  close() { if (this.timer) clearInterval(this.timer); const t = this.now(); for (const cid of [...this.open.keys()]) this.sessEnd(cid, t); this.flush(t); }
}
module.exports = { Stats, cat, band, dayOf, LUX, MRSET };
