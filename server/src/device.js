'use strict';
// How the game runs on the device of the one who plays: told by the page once a minute (index.html dvSay), shown in the control room (접속자), so that "it lags" can be told
// apart: the device is slow, the line is slow, or the browser draws without the graphics chip. Kept in memory while the server runs, never written down, and no more than this.
const KEEP = 60, LEAST = 20;   /* how many of those who left are remembered · not heard more often than this many seconds */
const int = (v, lo, hi) => { v = Math.round(Number(v)); return Number.isFinite(v) ? Math.max(lo, Math.min(hi, v)) : 0; };
const word = (v, n) => typeof v === 'string' ? v.replace(/[^\p{L}\p{N} .,()/+_:-]/gu, '').trim().slice(0, n) : '';
/* f, l: frames a second, usual and when slow · x: the longest stall (ms) and n: the frames of more than 0.1 s, of the last minute · c: the game's own work in a frame (ms) · r, rm: to the server and back (ms), last and shortest · d: screen points to a pixel (x 100) · u: minutes since the game was opened · z: the ground it stands on
   k: how often the game died there within a day (the page finds its own unfinished note at the next start, index.html DIED) · ku, kz, kt: the last time: minutes after it was opened, where, and how many minutes ago · rg: memory of the device (GB, as far as the browser tells) · lt: how lightly it runs for that (0 as always) */
const clean = m => ({ f: int(m.f, 0, 240), l: int(m.l, 0, 240), x: int(m.x, 0, 60000), n: int(m.n, 0, 6000), c: int(m.c, 0, 5000), r: int(m.r, 0, 60000), rm: int(m.rm, 0, 60000), d: int(m.d, 0, 1000), u: int(m.u, 0, 100000), z: word(m.z, 20), q: int(m.q, 0, 100), w: int(m.w, 0, 8000), h: int(m.h, 0, 8000), pc: m.pc ? 1 : 0, m: word(m.m, 40), o: word(m.o, 30), b: word(m.b, 30), g: word(m.g, 60), k: int(m.k, 0, 99), ku: int(m.ku, 0, 100000), kz: word(m.kz, 20), kt: int(m.kt, 0, 10000), rg: int(m.rg, 0, 64), lt: int(m.lt, 0, 2) });
class Devices {
  constructor() { this.gone = []; }
  hear(p, m, now) { if (p.dvT && now - p.dvT < LEAST) return false; p.dvT = now; p.dv = clean(m); return true; }
  left(p, now) { if (!p.dv || !p.nm) return; this.gone = this.gone.filter(g => g.cid !== p.cid); this.gone.unshift({ cid: p.cid, n: p.nm, t: now, dv: p.dv }); if (this.gone.length > KEEP) this.gone.length = KEEP; }
  // those in the world first (one whose game died, then the slowest at the top), then those who left, the last first
  view(ps, now) { const here = new Set(), L = []; for (const p of ps) { here.add(p.cid); L.push({ n: p.nm, on: 1, t: now, dv: p.dv || null }); }
    return L.sort((a, b) => (b.dv ? b.dv.k : 0) - (a.dv ? a.dv.k : 0) || (a.dv ? a.dv.f : 999) - (b.dv ? b.dv.f : 999)).slice(0, 200).concat(this.gone.filter(g => !here.has(g.cid)).slice(0, 30).map(g => ({ n: g.n, on: 0, t: g.t, dv: g.dv }))); }
}
module.exports = { Devices, clean };
