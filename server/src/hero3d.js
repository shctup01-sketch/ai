'use strict';
// The living figures of the character screens (our own models with their motions). They are never part of this public repository and never open to everyone:
// they lie in DATA_DIR/hero3d on the server's own disk and go out
// only to someone who is logged in. How they get there: a version of the game names the one set it belongs with (server/shared/hero3d.json: only its fingerprint, the
// SHA-256 of the list of files with their own SHA-256), and the server takes exactly that set from whoever brings it (POST /api/h3, tools/sel3d/push.mjs) and nothing else:
// no password or key is needed, because nobody can make other files with the same fingerprint. The owner can still put or take away a set in the control room.
// Files are streamed from disk, never held in memory; only so many go out at the same time.
const fs = require('fs'), path = require('path'), crypto = require('crypto'), { pipeline } = require('stream');
const { Bucket } = require('./ratelimit');
const NAME = /^(?:w\/)?[a-z0-9][a-z0-9_-]{0,47}\.(?:glb|json)$/, MAGIC = 'DRAENH3\n', MAX_ALL = 80 * 1024 * 1024, MAX_ONE = 12 * 1024 * 1024, MAX_N = 200, MAX_HEAD = 64 * 1024;
const bad = m => Object.assign(new Error(m), { code: 400 });

const sumOf = L => crypto.createHash('sha256').update(JSON.stringify(L.map(f => ({ n: f.n, s: f.s, h: f.h })))).digest('hex');   /* the fingerprint of a set */

class Hero3d {
  constructor({ dir, max = 16, perAcc = 6, rate = 2, burst = 90, stall = 30e3, pin = '', headT = 10e3 }) {
    Object.assign(this, { dir, max, perAcc, rate, burst, stall, headT }); this.pin = /^[0-9a-f]{64}$/.test(pin) ? pin : ''; this.heads = 0; this.live = 0; this.by = new Map(); this.accB = new Map(); this.sent = { files: 0, bytes: 0, busy: 0 }; this.load();
  }
  // what is there: name -> { s size, h hash }. tag names this set (it is part of the address, so a new set is never mixed with an old one in someone's browser)
  load() {
    this.files = new Map(); this.tag = ''; this.at = 0;
    try { const cur = fs.readFileSync(path.join(this.dir, 'current'), 'utf8').trim(); if (!/^[0-9a-f]{12}$/.test(cur)) return; const root = path.join(this.dir, cur), j = JSON.parse(fs.readFileSync(path.join(root, 'list.json'), 'utf8'));
      for (const f of j.files) if (NAME.test(f.n) && fs.statSync(path.join(root, f.n)).size === f.s) this.files.set(f.n, f); this.root = root; this.at = j.at || 0; if (this.files.size === j.files.length) this.tag = cur; else this.files.clear(); } catch (e) { this.files.clear(); this.tag = ''; }
  }
  info() { return { tag: this.tag, n: this.files.size, bytes: [...this.files.values()].reduce((s, f) => s + f.s, 0), at: this.at, live: this.live, sent: this.sent }; }

  // GET /api/h3/<tag>/<name>, for the account acc (already checked). send(code, obj) answers in words
  serve(req, res, acc, rest, send) {
    const i = rest.indexOf('/'), tag = rest.slice(0, i), name = rest.slice(i + 1), f = NAME.test(name) ? this.files.get(name) : null;
    if (!this.tag || tag !== this.tag || !f) return send(404, { err: 'not_found' });
    const et = `"${f.h.slice(0, 24)}"`, H = { 'cache-control': 'private, max-age=2592000, immutable', etag: et, 'x-content-type-options': 'nosniff' };
    if (req.headers['if-none-match'] === et) { res.writeHead(304, H); return res.end(); }
    const now = Date.now() / 1000; let b = this.accB.get(acc); if (!b) { if (this.accB.size > 5000) this.accB.clear(); this.accB.set(acc, b = new Bucket(this.rate, this.burst, now)); } if (!b.take(now)) return send(429, { err: 'slow_down' });
    const mine = this.by.get(acc) || 0; if (this.live >= this.max || mine >= this.perAcc) { this.sent.busy++; res.setHeader('retry-after', '1'); return send(503, { err: 'busy' }); }
    this.live++; this.by.set(acc, mine + 1); let over = 0; const done = () => { if (over) return; over = 1; this.live--; const n = this.by.get(acc) - 1; if (n > 0) this.by.set(acc, n); else this.by.delete(acc); };
    const rs = fs.createReadStream(path.join(this.root, name), { highWaterMark: 64 * 1024 }); rs.once('error', () => { done(); if (!res.headersSent) send(404, { err: 'not_found' }); else res.destroy(); });
    rs.once('open', () => { if (res.destroyed) { rs.destroy(); return done(); }   /* gone again before the file was open */ res.setTimeout(this.stall, () => res.destroy());   /* someone who takes nothing for half a minute gives the place back */
      res.writeHead(200, Object.assign(H, { 'content-type': name.endsWith('.json') ? 'application/json; charset=utf-8' : 'model/gltf-binary', 'content-length': f.s })); pipeline(rs, res, e => { done(); if (!e) { this.sent.files++; this.sent.bytes += f.s; } }); });
  }

  // the set this version of the game belongs with is not here yet (and the owner has not taken it away on purpose)
  wants() { if (!this.pin || this.tag === this.pin.slice(0, 12)) return false; try { return fs.readFileSync(path.join(this.dir, 'off'), 'utf8').trim() !== this.pin; } catch (e) { return true; } }
  // POST /api/h3: that set, from anybody. Looked at before a single file is written: a list that is not the named one is cut off at once, and so is one who does not send
  async bring(req) {
    if (!this.wants()) throw Object.assign(new Error('not_wanted'), { code: 409 }); if (this.heads >= 4) throw Object.assign(new Error('busy'), { code: 409 }); this.heads++; let on = 1; const free = () => { if (on) { on = 0; this.heads--; } };
    const tm = setTimeout(() => req.destroy(), this.headT); req.setTimeout(this.stall, () => req.destroy()); try { return await this.put(req, null, { sum: this.pin, seen: () => { clearTimeout(tm); free(); } }); } finally { clearTimeout(tm); free(); }
  }

  // a new set: MAGIC, 4 bytes (length of the list), the list { files: [{ n, s, h }] }, the files one after the other. Written to disk as it arrives, looked through, then put in place in one step
  // may(): the one who sends it is still allowed to, asked again once everything has arrived
  // pin: { sum, seen() }: only the set with this fingerprint; the place is taken only once its list has been seen to be the right one
  async put(req, may, pin) {
    let tmp = '', out = null, mine = 0; const take = () => { if (this.putting) throw Object.assign(new Error('busy'), { code: 409 }); this.putting = mine = 1; fs.mkdirSync(this.dir, { recursive: true }); tmp = fs.mkdtempSync(path.join(this.dir, 'in-')); }; if (!pin) take();
    try { let head = Buffer.alloc(0), list = null, k = 0, left = 0, sum = null, total = 0; const names = new Set();
      const open = () => { const f = list[k]; left = f.s; sum = crypto.createHash('sha256'); fs.mkdirSync(path.dirname(path.join(tmp, f.n)), { recursive: true }); out = fs.openSync(path.join(tmp, f.n), 'wx'); };
      const shut = () => { fs.closeSync(out); out = null; if (sum.digest('hex') !== list[k].h) throw bad('bad_file'); k++; };
      const eat = async c => { while (c.length) { if (k >= list.length) throw bad('bad_file'); if (out === null) open(); const n = Math.min(left, c.length), p = c.subarray(0, n); await new Promise((ok, no) => fs.write(out, p, 0, n, null, (e, w) => e ? no(e) : w === n ? ok() : no(new Error('short write')))); sum.update(p); left -= n; c = c.subarray(n); if (!left) shut(); } };
      for await (const c of req) { total += c.length; if (total > MAX_ALL) throw Object.assign(new Error('too_big'), { code: 413 }); if (list) { await eat(c); continue; }
        head = Buffer.concat([head, c]); if (head.length < 12) continue; if (head.toString('latin1', 0, 8) !== MAGIC) throw bad('bad_file'); const n = head.readUInt32LE(8); if (n > MAX_HEAD) throw bad('bad_file'); if (head.length < 12 + n) continue;
        try { list = JSON.parse(head.toString('utf8', 12, 12 + n)).files; } catch (e) { throw bad('bad_file'); }
        if (!Array.isArray(list) || !list.length || list.length > MAX_N) throw bad('bad_file'); for (const f of list) { if (!f || typeof f.n !== 'string' || !NAME.test(f.n) || names.has(f.n) || !Number.isInteger(f.s) || f.s < 1 || f.s > MAX_ONE || !/^[0-9a-f]{64}$/.test(f.h)) throw bad('bad_file'); names.add(f.n); }
        if (pin) { if (sumOf(list) !== pin.sum) throw Object.assign(new Error('not_wanted'), { code: 409 }); pin.seen(); take(); }
        await eat(head.subarray(12 + n)); }
      if (!list || k !== list.length || !names.has('grips.json')) throw bad('bad_file');
      if (may && !may()) throw Object.assign(new Error('login'), { code: 401 });
      list = list.map(f => ({ n: f.n, s: f.s, h: f.h })); const tag = sumOf(list).slice(0, 12), to = path.join(this.dir, tag), was = this.tag; fs.writeFileSync(path.join(tmp, 'list.json'), JSON.stringify({ at: Date.now(), files: list }));
      fs.rmSync(path.join(this.dir, 'off'), { force: true }); if (tag === was) return this.info(); fs.rmSync(to, { recursive: true, force: true }); fs.renameSync(tmp, to); fs.writeFileSync(path.join(this.dir, 'current.new'), tag); fs.renameSync(path.join(this.dir, 'current.new'), path.join(this.dir, 'current')); this.load();
      if (was && was !== tag) fs.rmSync(path.join(this.dir, was), { recursive: true, force: true }); return this.info();
    } finally { if (mine) this.putting = 0; if (out !== null) try { fs.closeSync(out); } catch (e) {} if (tmp) fs.rmSync(tmp, { recursive: true, force: true }); }
  }
  // the owner takes them away again: everyone sees the pictures
  clear() { const was = this.tag; if (this.pin) { fs.mkdirSync(this.dir, { recursive: true }); fs.writeFileSync(path.join(this.dir, 'off'), this.pin); } fs.rmSync(path.join(this.dir, 'current'), { force: true }); if (was) fs.rmSync(path.join(this.dir, was), { recursive: true, force: true }); this.load(); return this.info(); }
}
module.exports = { Hero3d, MAGIC, sumOf };
