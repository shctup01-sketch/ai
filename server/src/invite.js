'use strict';
// Invitation codes for a closed test: with INVITE_ONLY on, a new account is made only with a code that is on, not past its date and not used up.
// Accounts that already exist log in as before. The control room hands codes out, sees who used each, and switches a code off - with or without
// shutting out the accounts that were made with it. The server decides all of it; the game only sends what the player typed.
//   GET  invites                              (operator and up)   {on, game, rows: [{code, max, used, expires, on, block, note, created, by, users: [{acc, t}]}]}
//   POST invites {max, days, note, n}         (owner)             n new codes, each for `max` accounts, good for `days` days (0 = no end)
//   POST invites/state {code, on, block}      (owner)             on 0/1; block 1 = accounts made with it cannot log in while it is off
const crypto = require('crypto'), { view } = require('./pics');
const ABC = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';   // no 0/O, 1/I/L
const norm = s => typeof s === 'string' ? s.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 24) : '';
const make = () => { const b = crypto.randomBytes(10); let s = ''; for (let i = 0; i < 10; i++) s += ABC[b[i] % ABC.length]; return s; };
const show = c => c.replace(/^(.{3})(.{4})(.*)$/, '$1-$2-$3');

class Invite {
  constructor({ cfg, db, admin, live, now }) {
    this.cfg = cfg || {}; this.db = db; this.d = db.d; this.live = live || null; this.now = now || Date.now;
    this.d.exec(`CREATE TABLE IF NOT EXISTS invites (code TEXT PRIMARY KEY, max INTEGER NOT NULL DEFAULT 1, used INTEGER NOT NULL DEFAULT 0, expires INTEGER NOT NULL DEFAULT 0,
        "on" INTEGER NOT NULL DEFAULT 1, block INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', created INTEGER NOT NULL, by TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS invite_use (acc TEXT PRIMARY KEY, code TEXT NOT NULL, t INTEGER NOT NULL); CREATE INDEX IF NOT EXISTS invite_use_code ON invite_use(code);`);
    const q = s => this.d.prepare(s);
    this.q = { get: q('SELECT * FROM invites WHERE code = ?'), add: q('INSERT INTO invites (code, max, expires, note, created, by) VALUES (?, ?, ?, ?, ?, ?)'),
      take: q('UPDATE invites SET used = used + 1 WHERE code = ? AND "on" = 1 AND used < max AND (expires = 0 OR expires > ?)'), back: q('UPDATE invites SET used = MAX(0, used - 1) WHERE code = ?'),
      use: q('INSERT OR REPLACE INTO invite_use (acc, code, t) VALUES (?, ?, ?)'), list: q('SELECT * FROM invites ORDER BY created DESC, code LIMIT 500'), users: q('SELECT acc, code, t FROM invite_use ORDER BY t'),
      state: q('UPDATE invites SET "on" = ?, block = ? WHERE code = ?'), shut: q('SELECT 1 x FROM invite_use u JOIN invites i ON i.code = u.code WHERE u.acc = ? AND i."on" = 0 AND i.block = 1'), accs: q('SELECT acc FROM invite_use WHERE code = ?') };
    db.gate = acc => !!this.q.shut.get(acc);   // an account made with a code that was switched off "with its accounts": no login, and its tokens stop working
    if (admin) {
      admin.route('GET', 'invites', 'operator', () => this.page());
      admin.route('POST', 'invites', 'owner', (a, b) => this.create(a, b || {}));
      admin.route('POST', 'invites/state', 'owner', (a, b) => this.setState(a, b || {}));
      this.audit = (...x) => admin.audit(...x);
    } else this.audit = () => {};
  }
  get only() { return !!this.cfg.INVITE_ONLY; }
  // why a code cannot be used right now (null: it can)
  why(code) { const c = norm(code); if (!c) return 'invite_need'; const r = this.q.get.get(c), t = this.now(); return !r ? 'invite_bad' : !r.on ? 'invite_off' : r.expires && r.expires <= t ? 'invite_old' : r.used >= r.max ? 'invite_full' : null; }
  // one place of the code for this new account: taken in one statement, so two people cannot share the last place
  take(code) { const c = norm(code), e = this.why(c); if (e) return { err: e }; return this.q.take.run(c, this.now()).changes ? { ok: 1, code: c } : { err: this.why(c) || 'invite_full' }; }
  back(code) { this.q.back.run(code); }
  used(code, acc) { this.q.use.run(acc, code, this.now()); }
  page() { const by = {}; for (const u of this.q.users.all()) (by[u.code] = by[u.code] || []).push({ acc: u.acc, t: u.t });
    return { on: this.only ? 1 : 0, now: this.now(), game: view(this.cfg).base, rows: this.q.list.all().map(r => ({ code: show(r.code), max: r.max, used: r.used, expires: r.expires, on: r.on, block: r.block, note: r.note, created: r.created, by: r.by, users: by[r.code] || [] })) }; }
  create(a, b) { const v = (x, d) => x == null || x === '' ? d : Math.floor(+x), max = v(b.max, 1), days = v(b.days, 0), n = v(b.n, 1), note = String(b.note || '').slice(0, 40);
    if (!(max >= 1 && max <= 1000) || !(days >= 0 && days <= 365) || !(n >= 1 && n <= 50)) return { code: 400, err: 'bad_input' };
    const t = this.now(), out = []; for (let i = 0; i < n; i++) { const c = make(); try { this.q.add.run(c, max, days ? t + days * 86400e3 : 0, note, t, a.id); out.push(show(c)); } catch (x) { i--; } }
    this.audit(a.id, 'invite.create', out.length + '개', '', { max, days, note }, out.length === 1 ? out[0].slice(0, 4) + '…' : ''); return { ok: 1, codes: out }; }
  setState(a, b) { const c = norm(b.code), r = this.q.get.get(c); if (!r) return { code: 404, err: 'no_code' }; const on = b.on ? 1 : 0, block = !on && b.block ? 1 : 0;
    this.q.state.run(on, block, c); this.audit(a.id, on ? 'invite.on' : 'invite.off', show(c).slice(0, 4) + '…', { on: r.on, block: r.block }, { on, block }, block ? '이 코드로 가입한 계정의 접속도 막음' : '');
    let out = 0; if (block && this.live && this.live.byAcc) for (const u of this.q.accs.all(c)) { const p = this.live.byAcc.get(u.acc); if (p) { try { this.live.send(p, { t: 'bye', c: 'shut' }); p.ws.close(4010, 'shut'); this.live.leave(p); out++; } catch (x) {} } }
    return { ok: 1, out }; }
}

module.exports = { Invite, norm };
