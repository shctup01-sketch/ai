'use strict';
// How the game runs on the device of the one who plays: told by the page once a minute (index.html dvSay), shown in the control room (접속자), so that "it lags" can be told
// apart: the device is slow, the line is slow, or the browser draws without the graphics chip. Kept in memory while the server runs, and no more than this. Written down is one thing only (Died):
// a game that died on somebody's device, as the page tells of it at its next start: what device, how much memory, after how many minutes and where. A new version empties the memory, and those are the notes one looks for afterwards.
const KEEP = 60, LEAST = 20;   /* how many of those who left are remembered · not heard more often than this many seconds */
const int = (v, lo, hi) => { v = Math.round(Number(v)); return Number.isFinite(v) ? Math.max(lo, Math.min(hi, v)) : 0; };
const word = (v, n) => typeof v === 'string' ? v.replace(/[^\p{L}\p{N} .,()/+_:-]/gu, '').trim().slice(0, n) : '';
/* f, l: frames a second, usual and when slow · x: the longest stall (ms) and n: the frames of more than 0.1 s, of the last minute · c: the game's own work in a frame (ms) · r, rm: to the server and back (ms), last and shortest · d: screen points to a pixel (x 100) · u: minutes since the game was opened · z: the ground it stands on
   k: how often the game died there within a day (the page finds its own unfinished note at the next start, index.html DIED) · ku, kz, kt: the last time: minutes after it was opened, where, and how many minutes ago · rg: memory of the device (GB, as far as the browser tells) · lt: how lightly it runs for that (0 as always) */
const clean = m => ({ f: int(m.f, 0, 240), l: int(m.l, 0, 240), x: int(m.x, 0, 60000), n: int(m.n, 0, 6000), c: int(m.c, 0, 5000), r: int(m.r, 0, 60000), rm: int(m.rm, 0, 60000), d: int(m.d, 0, 1000), u: int(m.u, 0, 100000), z: word(m.z, 20), q: int(m.q, 0, 100), w: int(m.w, 0, 8000), h: int(m.h, 0, 8000), pc: m.pc ? 1 : 0, m: word(m.m, 40), o: word(m.o, 30), b: word(m.b, 30), g: word(m.g, 60), k: int(m.k, 0, 99), ku: int(m.ku, 0, 100000), kz: word(m.kz, 20), kt: int(m.kt, 0, 10000), rg: int(m.rg, 0, 64), lt: int(m.lt, 0, 2) });
const EACH = 5, MOST = 2000, DAYS = 30, SAME = 180e3, SHOW = 40;   /* lines kept of one account · of all · for how long · two that lie closer together are one and the same death (the page says minutes) · shown in the control room */
class Died {
  constructor(d) { d.exec("CREATE TABLE IF NOT EXISTS phone_died (n INTEGER PRIMARY KEY AUTOINCREMENT, t INTEGER NOT NULL, acc TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, cid TEXT NOT NULL, m TEXT NOT NULL, rg INTEGER NOT NULL, u INTEGER NOT NULL, z TEXT NOT NULL); CREATE INDEX IF NOT EXISTS phone_died_acc ON phone_died (acc, t)"); const q = s => d.prepare(s);
    this.q = { had: q('SELECT 1 FROM phone_died WHERE acc = ? AND m = ? AND t BETWEEN ? AND ? LIMIT 1'), add: q('INSERT INTO phone_died (t, acc, cid, m, rg, u, z) VALUES (?, ?, ?, ?, ?, ?, ?)'), old: q('DELETE FROM phone_died WHERE t < ?'), each: q('DELETE FROM phone_died WHERE acc = ? AND n NOT IN (SELECT n FROM phone_died WHERE acc = ? ORDER BY t DESC LIMIT ' + EACH + ')'), most: q('DELETE FROM phone_died WHERE n NOT IN (SELECT n FROM phone_died ORDER BY t DESC LIMIT ' + MOST + ')'),
      last: q('SELECT d.t, d.m, d.rg, d.u, d.z, c.nm n FROM phone_died d LEFT JOIN chars c ON c.cid = d.cid ORDER BY d.t DESC LIMIT ' + SHOW), by: q('SELECT m, rg, COUNT(*) k, COUNT(DISTINCT acc) who FROM phone_died GROUP BY m, rg ORDER BY k DESC, m LIMIT 8'), all: q('SELECT COUNT(*) k, COUNT(DISTINCT acc) who FROM phone_died') }; this.swept = 0; }
  sweep(ms) { if (ms - this.swept < 36e5) return; this.swept = ms; this.q.old.run(ms - DAYS * 864e5); }
  /* the page tells of its last one every minute for a day: written once */
  hear(p, v, ms) { this.sweep(ms); if (!v.k || !p.acc || v.kt > 1440) return false; const t = ms - v.kt * 60e3, m = v.pc ? 'PC' : v.m || v.o || '휴대폰'; if (p.dvK && Math.abs(p.dvK - t) < SAME) return false; p.dvK = t; if (this.q.had.get(p.acc, m, t - SAME, t + SAME)) return false;
    this.q.add.run(t, p.acc, p.cid, m, v.rg, v.ku, v.kz); this.q.each.run(p.acc, p.acc); this.q.most.run(); return true; }
  view(ms) { this.sweep(ms); return { ...this.q.all.get(), days: DAYS, by: this.q.by.all(), last: this.q.last.all() }; }
}
class Devices {
  constructor(d) { this.gone = []; this.died = null; if (d) try { this.died = new Died(d); } catch (e) { console.error('[device] what died is not written down:', e.message); } }
  hear(p, m, now) { if (p.dvT && now - p.dvT < LEAST) return false; p.dvT = now; p.dv = clean(m); if (this.died) try { this.died.hear(p, p.dv, Date.now()); } catch (e) { console.error('[device]', e.message); } return true; }
  left(p, now) { if (!p.dv || !p.nm) return; this.gone = this.gone.filter(g => g.cid !== p.cid); this.gone.unshift({ cid: p.cid, n: p.nm, t: now, dv: p.dv }); if (this.gone.length > KEEP) this.gone.length = KEEP; }
  // those in the world first (one whose game died, then the slowest at the top), then those who left, the last first
  view(ps, now) { const here = new Set(), L = []; for (const p of ps) { here.add(p.cid); L.push({ n: p.nm, on: 1, t: now, dv: p.dv || null }); }
    return L.sort((a, b) => (b.dv ? b.dv.k : 0) - (a.dv ? a.dv.k : 0) || (a.dv ? a.dv.f : 999) - (b.dv ? b.dv.f : 999)).slice(0, 200).concat(this.gone.filter(g => !here.has(g.cid)).slice(0, 30).map(g => ({ n: g.n, on: 0, t: g.t, dv: g.dv }))); }
}
module.exports = { Devices, Died, clean };
