'use strict';
// While the copy of the saves before a new map is missing (mapcopy.js): the server is up, the game is not. Every /api call is answered 503 { err: 'maint' }, nobody gets into /live, and the save file is only read.
// The control room opens as far as a login, the reason and the button that tries again. Its administrators are read from the save file into memory; what a login changes there is written back when the game opens.
// It also tries by itself every five minutes. open(copy, hold): opens the game; when it cannot even write down the copy it throws { hold: 1 } and all stays as it is.
const fs = require('fs'), { pathToFileURL } = require('url'), { DatabaseSync } = require('node:sqlite'), { Api } = require('./api'), { Admin } = require('./admin'), Copy = require('./mapcopy');
const TABLES = ['admins', 'admin_tokens', 'admin_fail', 'admin_known', 'admin_meta'], EVERY = 5 * 60e3, KEEP = ['GET me', 'GET audit'], ALL = [...TABLES, 'audit'];
// the saves to read from. Where no file can be made beside them (SQLite wants one even to read) they are read as a file that nobody writes - and nobody does; what is still in a write-ahead file would be missed, so not with one
const look = f => { let d = null; try { d = Copy.open(f); d.prepare('SELECT COUNT(*) n FROM sqlite_master').get(); return d; } catch (e) { if (d) d.close(); let w = 0; try { w = fs.statSync(f + '-wal').size; } catch (e2) {} if (w || !fs.existsSync(f)) throw e; return new DatabaseSync(pathToFileURL(f).href + '?immutable=1', { readOnly: true }); } };
const sqlOf = (d, t) => d.prepare("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?").get(t).sql;

class Hold {
  constructor({ cfg, gw, file, copy, map, open, every, env, free, fatal }) {
    Object.assign(this, { file, copy, open, free, fatal: fatal || (e => { console.error(e); process.exit(1); }), map: map || Copy.mapOf, busy: null, done: 0, next: 0, last: 0, every: every || EVERY });
    const api = Object.create(Api.prototype); api.origins = cfg.ORIGINS ? new Set(cfg.ORIGINS.split(',').map(s => s.trim())) : null; api.route = async (req, res) => { res.setHeader('retry-after', '60'); api.send(res, 503, { err: 'maint' }); }; gw.api = api; gw.hold = this;
    this.desk = () => { const A = this.admin = this.room(cfg, gw, Object.assign({}, env || process.env)); if (!A) return;
      for (const k of [...A.routes.keys()]) if (!KEEP.includes(k)) A.routes.delete(k); const me = A.routes.get('GET me').fn;
      A.route('GET', 'me', 'viewer', a => Object.assign(me(a), { hold: 1 }));
      A.route('GET', 'hold', 'viewer', () => this.view());
      A.route('POST', 'hold/retry', 'operator', async a => { const ok = await this.again(a.id); return Object.assign(this.view(), { ok }); });
      A.audit('system', 'copy.hold', '', '', '', this.why()); gw.admin = A; };
    this.desk(); this.wait();
  }
  why() { return `저장 자료의 사본을 만들지 못해 게임을 열지 않음 · ${this.copy.err}`; }
  view() { return { t: this.copy.t, why: this.copy.err, chars: this.copy.chars, next: this.next, open: this.done }; }
  wait() { clearTimeout(this.T); if (this.done) return; this.next = Date.now() + this.every; this.T = setTimeout(() => this.again('system'), this.every); this.T.unref(); }
  stop() { this.done = 1; clearTimeout(this.T); }
  // the administrators in memory: the same tables with the same rows. A first password from the settings file makes nobody here
  room(cfg, gw, env) { delete env.ADMIN_BOOTSTRAP; let f = null; try { f = look(this.file); const m = new DatabaseSync(':memory:');
      for (const t of ALL) if (Copy.has(f, t)) { m.exec(sqlOf(f, t)); put(m, t, f.prepare(`SELECT * FROM ${t}` + (t === 'audit' ? ' ORDER BY n DESC LIMIT 200' : t === 'admin_tokens' ? ' WHERE admin IN (SELECT id FROM admins)' : '')).all()); }
      this.n0 = Copy.has(f, 'audit') ? f.prepare('SELECT COALESCE(MAX(n), 0) n FROM audit').get().n : 0; return new Admin({ cfg, db: { d: m }, ipOf: r => gw.ipOf(r, true), env }); }
    catch (e) { console.error('[hold] no control room:', e.message); return null; } finally { if (f) f.close(); } }
  // into the saves, before the real control room starts on them
  carry(db) { const A = this.admin; if (!A) return; const m = A.d, d = db.d, c = this.copy; db.tx(() => {
      for (const t of ALL) if (!Copy.has(d, t)) d.exec(sqlOf(m, t));
      for (const t of [...TABLES].reverse()) d.exec(`DELETE FROM ${t}`); for (const t of TABLES) put(d, t, m.prepare(`SELECT * FROM ${t}`).all());
      put(d, 'audit', [...m.prepare('SELECT t, admin, action, target, before, after, note FROM audit WHERE n > ? ORDER BY n').all(this.n0), { t: Date.now(), admin: this.who, action: 'copy.open', target: '', before: '', after: c.file || '', note: '저장 자료의 사본을 만들고 게임을 엶' }]); }); }
  // the control room of the open game takes over: a login that is under way here ends there, with the tries counted so far
  hand(A) { const B = this.admin; if (!B) return; for (const k of ['chain', 'tries', 'pwTry']) A[k] = B[k]; for (const k of ['db', 'd', 'q']) B[k] = A[k]; }
  // one try at a time; who: the administrator who asked, or 'system'
  again(who) { if (this.done) return Promise.resolve(1); return this.busy || (this.busy = this.once(who).finally(() => { this.busy = null; this.wait(); })); }
  async once(who) {
    if (!this.admin) this.desk();
    if (!this.copy.ok) { const c = Copy.make(this.file, this.map() || -1, Date.now(), this.free);   /* it was shut for a map: no map file at all is one that cannot be read */ if (!c.ok) { this.copy = c; if (who !== 'system' && this.admin) this.admin.audit(who, 'copy.fail', '', '', '', c.err); return 0; } this.copy = c; }
    const was = this.copy; this.who = who;
    try { await this.open(was, this); this.done = 1; clearTimeout(this.T); return 1; }
    catch (e) { if (!e.hold) return this.fatal(e); was.err = Copy.say(e); console.error('[hold]', e.message); was.t = Date.now(); return 0; }
  }
}
function put(d, t, rows) { if (!rows.length) return; const c = Object.keys(rows[0]), q = d.prepare(`INSERT INTO ${t} (${c.join(', ')}) VALUES (${c.map(() => '?').join(', ')})`); for (const r of rows) q.run(...c.map(k => r[k])); }
module.exports = { Hold };
