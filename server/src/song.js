'use strict';
// 백과사전의 음악: how often each piece was listened to there, by everybody together.
//   bgsee           { n: { piece: times } }
//   bgplay {id}     somebody has listened to a piece for a while (the page says so after ten seconds): one more, and the same numbers back.
// The same account and the same piece count again only after AGAIN. Nothing in the save changes, and who listened is not written down.
const SONGS = ['title', 'town_harben', 'field', 'battle', 'dungeon', 'town_grad', 'town_nebel', 'town_seria', 'town_veska', 'town_tarn'], AGAIN = 10 * 60e3;
class Song {
  constructor({ db, now } = {}) { const d = db.d; this.now = now || Date.now; this.last = new Map(); d.exec('CREATE TABLE IF NOT EXISTS song_heard (id TEXT PRIMARY KEY, n INTEGER NOT NULL DEFAULT 0)');
    this.q = { all: d.prepare('SELECT id, n FROM song_heard'), add: d.prepare('INSERT INTO song_heard (id, n) VALUES (?, 1) ON CONFLICT (id) DO UPDATE SET n = n + 1') }; }
  n() { const o = {}; for (const r of this.q.all.all()) if (SONGS.includes(r.id)) o[r.id] = r.n; return o; }
  op_bgsee() { return { r: { n: this.n() } }; }
  op_bgplay(d, a, ctx) { const id = String(a.id || ''), t = this.now(), k = ctx.acc + '|' + id; if (!SONGS.includes(id)) return { err: 'bad_op' };
    if (!(t - this.last.get(k) < AGAIN)) { if (this.last.size > 5000) for (const [q, v] of this.last) if (t - v >= AGAIN) this.last.delete(q); this.last.set(k, t); this.q.add.run(id); } return { r: { n: this.n() } }; }
}
module.exports = { Song, SONGS, AGAIN };
