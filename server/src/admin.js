'use strict';
// The control room (운영실): the administrators' own login and the /admin/ pages and API.
//
//   Off unless ADMIN_ENABLE=1 (then every /admin path answers 404 like any unknown path). ADMIN_IPS, when set, also limits who may reach it.
//   Administrators are not game accounts: table admins (id, role owner / operator / viewer), their own tokens (admin_tokens) in an
//   HttpOnly, Secure, SameSite=Strict cookie limited to /admin, gone after 30 minutes without use (12 hours at most).
//   Login = id + password + a one-time code from an authenticator app (TOTP, RFC 6238). The first login shows the secret to put in the
//   app and is only finished by a code from it.
//   ADMIN_OTP=0 (exactly that) leaves the phone code out: id + password is the whole login, no key is shown and none is asked for. Without the line everything is
//   as described here. What an administrator has linked (or not) is left as it is, so taking the line away brings the code back: whoever never linked an app is
//   shown the key at the next login, and every login made without a code ends at that start.
//   Wrong tries: logins of one id are handled one at a time, so every failure is counted (no race between simultaneous tries).
//     · per address: 5 wrong tries from one address lock that address out of that id for 60 s, doubling each time (1 hour at most).
//     · per id, any address: after 5 wrong tries within 15 minutes, addresses that never logged in to that id must wait (10 s, doubling,
//       5 minutes at most) — a stranger who changes address every try is slowed all the same, and the owner at a known address is not
//       locked out by strangers.
//   A one-time code is used up by an atomic UPDATE, so the same code cannot open two logins even at the same instant.
//   Addresses are written to the records only as an HMAC with a secret key (ADMIN_LOG_KEY, or one made at first start), and the
//   view-only role does not see them at all.
//   The first owner comes from ADMIN_BOOTSTRAP="id:password", read once while the table is empty (the variable can be removed afterwards).
//   No CORS headers are ever sent, changes need the x-requested-with header and a same-origin Origin, pages are noindex / no-store.
//   Every login, failure and change is a row in audit; nothing can edit or delete those rows.
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { Bucket } = require('./ratelimit');
const { origin } = require('./pics');

const SCRYPT = { N: 16384, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
const scrypt = (pw, salt) => new Promise((ok, no) => crypto.scrypt(pw, salt, 32, SCRYPT, (e, k) => e ? no(e) : ok(k)));
const sha = s => crypto.createHash('sha256').update(s).digest('hex');
const IDLE_MS = 30 * 60e3, MAX_MS = 12 * 3600e3, COOKIE = 'draen_adm', ROLES = ['viewer', 'operator', 'owner'];
const ID_RE = /^[a-z0-9_]{4,24}$/, pwOk = pw => typeof pw === 'string' && pw.length >= 10 && pw.length <= 128;
const B32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
const b32enc = buf => { let bits = 0, v = 0, s = ''; for (const b of buf) { v = (v << 8) | b; bits += 8; while (bits >= 5) { s += B32[(v >>> (bits - 5)) & 31]; bits -= 5; } } if (bits) s += B32[(v << (5 - bits)) & 31]; return s; };
const b32dec = s => { let bits = 0, v = 0; const out = []; for (const c of String(s).toUpperCase().replace(/[^A-Z2-7]/g, '')) { v = (v << 5) | B32.indexOf(c); bits += 5; if (bits >= 8) { out.push((v >>> (bits - 8)) & 255); bits -= 8; } } return Buffer.from(out); };
// the 6-digit code of a 30 s step
function totp(secret, step) { const b = Buffer.alloc(8); b.writeUInt32BE(Math.floor(step / 4294967296), 0); b.writeUInt32BE(step >>> 0, 4);
  const h = crypto.createHmac('sha1', b32dec(secret)).update(b).digest(), o = h[19] & 15; return String(((h.readUInt32BE(o) & 0x7fffffff) % 1e6)).padStart(6, '0'); }
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.webmanifest': 'application/manifest+json; charset=utf-8' };
const MAX_BODY = 64 * 1024;
const FAIL_N = 5, ADDR_LOCK = 60e3, ADDR_LOCK_MAX = 3600e3, ID_WIN = 15 * 60e3, ID_WAIT = 10e3, ID_WAIT_MAX = 300e3, QUEUE_MAX = 8, PW_WIN = 15 * 60e3, WAIT_TRIES = 5, KNOWN_MS = 90 * 86400e3, KNOWN_MAX = 20;

class Admin {
  // db: the Db (its SQLite handle is shared) · ipOf(req) · now(): ms clock · env: the process environment (tests pass their own)
  constructor({ cfg, db, ipOf, now, env, dir }) {
    this.cfg = cfg || {}; const at = origin(this.cfg); this.picsAt = at && ' ' + at; /* the game's own pictures are shown too */ this.db = db; this.ipOf = ipOf || (() => '?'); this.now = now || Date.now; const E = env || process.env;
    this.on = E.ADMIN_ENABLE === '1'; this.otp = E.ADMIN_OTP !== '0'; this.ips = E.ADMIN_IPS ? new Set(E.ADMIN_IPS.split(',').map(s => s.trim()).filter(Boolean)) : null;
    this.dir = dir || path.join(__dirname, '..', 'admin'); this.tries = new Map(); this.routes = new Map(); this.boot = null;
    const d = this.d = db.d;
    d.exec(`CREATE TABLE IF NOT EXISTS admins (id TEXT PRIMARY KEY, role TEXT NOT NULL, salt TEXT NOT NULL, hash TEXT NOT NULL, totp TEXT NOT NULL, totp_ok INTEGER NOT NULL DEFAULT 0,
        totp_step INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL, last_login INTEGER, fails INTEGER NOT NULL DEFAULT 0, lock_until INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE IF NOT EXISTS admin_tokens (hash TEXT PRIMARY KEY, admin TEXT NOT NULL REFERENCES admins(id) ON DELETE CASCADE, created INTEGER NOT NULL, seen INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS audit (n INTEGER PRIMARY KEY AUTOINCREMENT, t INTEGER NOT NULL, admin TEXT NOT NULL, action TEXT NOT NULL, target TEXT NOT NULL DEFAULT '',
        before TEXT NOT NULL DEFAULT '', after TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '');
      CREATE INDEX IF NOT EXISTS audit_t ON audit(t);
      CREATE TABLE IF NOT EXISTS admin_fail (id TEXT NOT NULL, addr TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, until INTEGER NOT NULL DEFAULT 0, last INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (id, addr));
      CREATE TABLE IF NOT EXISTS admin_known (id TEXT NOT NULL, addr TEXT NOT NULL, t INTEGER NOT NULL, PRIMARY KEY (id, addr));
      CREATE TABLE IF NOT EXISTS admin_meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);`);
    // the key the addresses in the records are hashed with: from the environment, else made once and kept beside the data
    let key = E.ADMIN_LOG_KEY; if (!key) { const r = d.prepare("SELECT v FROM admin_meta WHERE k = 'log_key'").get(); key = r ? r.v : crypto.randomBytes(32).toString('hex'); if (!r) d.prepare("INSERT INTO admin_meta (k, v) VALUES ('log_key', ?)").run(key); }
    this.addr = ip => ip === '?' ? '?' : crypto.createHmac('sha256', key).update(String(ip)).digest('hex').slice(0, 16);
    this.chain = new Map(); this.pwTry = new Map(); this.bootLeft = !!E.ADMIN_BOOTSTRAP;
    const q = s => d.prepare(s);
    this.q = { get: q('SELECT * FROM admins WHERE id = ?'), count: q('SELECT COUNT(*) n FROM admins'), owners: q("SELECT id FROM admins WHERE role = 'owner'"), list: q('SELECT id, role, created, last_login, totp_ok FROM admins ORDER BY created'),
      add: q('INSERT INTO admins (id, role, salt, hash, totp, created) VALUES (?, ?, ?, ?, ?, ?)'), fail: q('UPDATE admins SET fails = ?, lock_until = ? WHERE id = ?'),
      okLogin: q('UPDATE admins SET fails = 0, lock_until = 0, last_login = ?, totp_ok = 1, totp_step = ? WHERE id = ? AND totp_step < ?'),
      okPw: q('UPDATE admins SET fails = 0, lock_until = 0, last_login = ? WHERE id = ? AND hash = ?'),   /* a login without the phone code: totp_ok and totp_step stay as they are */
      fGet: q('SELECT n, until, last FROM admin_fail WHERE id = ? AND addr = ?'), fPut: q('INSERT INTO admin_fail (id, addr, n, until, last) VALUES (?, ?, ?, ?, ?) ON CONFLICT (id, addr) DO UPDATE SET n = excluded.n, until = excluded.until, last = excluded.last'),
      fDel: q('DELETE FROM admin_fail WHERE id = ? AND addr = ?'), fDelId: q('DELETE FROM admin_fail WHERE id = ?'), fGc: q('DELETE FROM admin_fail WHERE last < ? AND until < ?'),
      known: q('SELECT 1 x FROM admin_known WHERE id = ? AND addr = ?'), knownAdd: q('INSERT INTO admin_known (id, addr, t) VALUES (?, ?, ?) ON CONFLICT (id, addr) DO UPDATE SET t = excluded.t'), knownDel: q('DELETE FROM admin_known WHERE id = ?'), knownGc: q('DELETE FROM admin_known WHERE t < ?'), knownCap: q('DELETE FROM admin_known WHERE id = ? AND addr NOT IN (SELECT addr FROM admin_known WHERE id = ? ORDER BY t DESC LIMIT ?)'),
      tokDelAdm: q('DELETE FROM admin_tokens WHERE admin = ?'), tokDelOthers: q('DELETE FROM admin_tokens WHERE admin = ? AND hash != ?'), del: q('DELETE FROM admins WHERE id = ?'),
      setPw: q('UPDATE admins SET salt = ?, hash = ? WHERE id = ?'), setTotp: q('UPDATE admins SET totp = ?, totp_ok = 0, totp_step = 0 WHERE id = ?'),
      tokAdd: q('INSERT INTO admin_tokens (hash, admin, created, seen) VALUES (?, ?, ?, ?)'), tokGet: q('SELECT t.admin, t.created, t.seen, a.role FROM admin_tokens t JOIN admins a ON a.id = t.admin WHERE t.hash = ?'),
      tokSeen: q('UPDATE admin_tokens SET seen = ? WHERE hash = ?'), tokDel: q('DELETE FROM admin_tokens WHERE hash = ?'), tokGc: q('DELETE FROM admin_tokens WHERE seen < ? OR created < ?'),
      audit: q('INSERT INTO audit (t, admin, action, target, before, after, note) VALUES (?, ?, ?, ?, ?, ?, ?)'), auditList: q('SELECT n, t, admin, action, target, substr(before, 1, 2000) before, substr(after, 1, 2000) after, note FROM audit ORDER BY n DESC LIMIT ?') };
    // the phone code was switched off or on since the last start: written down; switched on again, every login goes (some were made without a code)
    if (this.on) { const was = d.prepare("SELECT v FROM admin_meta WHERE k = 'otp'").get(), is = this.otp ? '1' : '0';
      if ((was ? was.v : '1') !== is) { d.prepare("INSERT INTO admin_meta (k, v) VALUES ('otp', ?) ON CONFLICT (k) DO UPDATE SET v = excluded.v").run(is); if (this.otp) { d.exec('DELETE FROM admin_tokens'); d.exec('DELETE FROM admin_known'); }
        this.audit('system', this.otp ? 'otp.on' : 'otp.off', '', '', '', this.otp ? '서버 설정으로 휴대폰 인증을 다시 켬 · 로그인은 모두 끊김' : '서버 설정으로 휴대폰 인증을 끔 · 아이디와 비밀번호만으로 들어옴'); } }
    // the first owner: once, while nobody is there
    const b = E.ADMIN_BOOTSTRAP;
    if (this.on && b && !this.q.count.get().n) { const i = b.indexOf(':'), id = i > 0 ? b.slice(0, i).trim().toLowerCase() : '', pw = i > 0 ? b.slice(i + 1) : '';
      if (ID_RE.test(id) && pwOk(pw)) this.boot = this.create(id, pw, 'owner', 'bootstrap'); else console.error('[admin] ADMIN_BOOTSTRAP ignored: it must be id:password (id 4-24 of a-z 0-9 _, password 10 or more characters)'); }
    if (this.on && b && !this.boot) console.warn('[admin] ADMIN_BOOTSTRAP is still set although an administrator exists: it is no longer read. Remove that line from the environment file.');
    // boot_left: the first password is still written in the server's settings file (it opens nothing once changed, but it should go)
    this.route('GET', 'me', 'viewer', a => Object.assign({ id: a.id, role: a.role, boot_left: a.role === 'owner' && this.bootLeft ? 1 : 0 }, this.otp ? {} : { otp_off: 1 }));
    // the view-only role does not see where a failed login came from
    this.route('GET', 'audit', 'viewer', a => ({ rows: this.q.auditList.all(200).map(r => a.role === 'viewer' && /^login/.test(r.action) ? Object.assign(r, { note: '' }) : r) }));
    // one's own password (the other logins of this id end)
    this.route('POST', 'me/password', 'viewer', async (a, body) => { const cur = this.q.get.get(a.id); if (!cur || !pwOk(body.npw) || typeof body.pw !== 'string') return { code: 400, err: 'bad_input' };
      /* a try is counted before the password is looked at (nothing runs between reading and writing the count), so tries sent at the same instant cannot all read "none yet".
         Five in the window: whoever holds this login is not its owner. Every login of the id ends; coming back takes the password and the phone code - and a try still being looked at then counts for nothing. */
      const now = this.now(); let W = this.pwTry.get(a.id); if (!W || now - W.t > PW_WIN) this.pwTry.set(a.id, W = { n: 0, t: now });
      const lock = () => { this.q.tokDelAdm.run(a.id); this.audit(a.id, 'admin.password.lock', a.id, '', '', '현재 비밀번호를 5번 틀려 모든 기기에서 로그아웃됨'); return { code: 401, err: 'login' }; };
      if (W.n >= FAIL_N) return lock(); W.n++;
      const ok = crypto.timingSafeEqual(await scrypt(body.pw.slice(0, 128), cur.salt), Buffer.from(cur.hash, 'hex'));
      if (!this.q.tokGet.get(a.h)) return { code: 401, err: 'login' };   /* this login ended while the password was being looked at */
      if (!ok) { this.audit(a.id, 'admin.password.fail', a.id, '', ''); return W.n >= FAIL_N ? lock() : { code: 403, err: 'bad_pw' }; }
      if (this.pwTry.get(a.id) === W) this.pwTry.delete(a.id);
      const salt = crypto.randomBytes(16).toString('hex'); this.q.setPw.run(salt, (await scrypt(body.npw, salt)).toString('hex'), a.id); this.q.tokDelOthers.run(a.id, a.h); this.audit(a.id, 'admin.password', a.id, '', '', '비밀번호를 바꿈 · 다른 기기의 로그인은 끊김'); return { ok: 1 }; });
    // log out everywhere: every login of this id, this one too
    this.route('POST', 'me/logout_all', 'viewer', a => { this.q.tokDelAdm.run(a.id); this.audit(a.id, 'admin.logout_all', a.id, '', '', '모든 기기에서 로그아웃'); return { ok: 1 }; });
    // an owner: end someone's logins, make someone link the authenticator app again, remove someone
    const other = (a, body) => { const id = String(body.id || '').toLowerCase(), t = ID_RE.test(id) ? this.q.get.get(id) : null; return t || null; };
    this.route('POST', 'admins/logout', 'owner', (a, body) => { const t = other(a, body); if (!t) return { code: 404, err: 'no_admin' }; this.q.tokDelAdm.run(t.id); this.audit(a.id, 'admin.logout_all', t.id, '', '', '모든 기기에서 로그아웃시킴'); return { ok: 1 }; });
    this.route('POST', 'admins/otp', 'owner', (a, body) => { const t = other(a, body); if (!t) return { code: 404, err: 'no_admin' };
      this.q.setTotp.run(b32enc(crypto.randomBytes(20)), t.id); this.q.tokDelAdm.run(t.id); this.q.knownDel.run(t.id); this.audit(a.id, 'totp.reset', t.id, '', '', '휴대폰 인증을 처음부터 다시 연결하게 함 · 로그인은 모두 끊김'); return { ok: 1 }; });
    this.route('POST', 'admins/remove', 'owner', (a, body) => { const t = other(a, body); if (!t) return { code: 404, err: 'no_admin' }; if (t.id === a.id) return { code: 400, err: 'self' };
      { const me = this.q.get.get(a.id); if (!me || me.role !== 'owner') return { code: 401, err: 'login' }; if (!this.q.owners.all().some(o => o.id !== t.id)) return { code: 400, err: 'last_owner' }; }   /* whoever asks must still be an owner right now, and an owner must remain */
      this.q.tokDelAdm.run(t.id); this.q.fDelId.run(t.id); this.q.knownDel.run(t.id); this.q.del.run(t.id); this.audit(a.id, 'admin.delete', t.id, t.role, ''); return { ok: 1 }; });
    this.route('GET', 'admins', 'owner', () => ({ rows: this.q.list.all() }));
    this.route('POST', 'admins', 'owner', async (a, body) => { const id = String(body.id || '').toLowerCase(), role = String(body.role || '');
      if (!ID_RE.test(id) || !pwOk(body.pw) || !ROLES.includes(role)) return { code: 400, err: 'bad_input' }; if (this.q.get.get(id)) return { code: 409, err: 'id_taken' };
      const r = await this.create(id, body.pw, role, a.id, 1); return r || { ok: 1 }; });
  }
  // own: made by an owner - hashing takes a while, so who asked is looked at again in the same step as the insert (they may have been removed meanwhile)
  async create(id, pw, role, by, own) { const salt = crypto.randomBytes(16).toString('hex'), hash = (await scrypt(pw, salt)).toString('hex');
    if (own) { const me = this.q.get.get(by); if (!me || me.role !== 'owner') return { code: 401, err: 'login' }; if (this.q.get.get(id)) return { code: 409, err: 'id_taken' }; }
    this.q.add.run(id, role, salt, hash, b32enc(crypto.randomBytes(20)), this.now()); this.audit(by, 'admin.create', id, '', role); }
  audit(admin, action, target, before, after, note) { this.q.audit.run(this.now(), String(admin), action, String(target || ''), typeof before === 'string' ? before : JSON.stringify(before === undefined ? '' : before), typeof after === 'string' ? after : JSON.stringify(after === undefined ? '' : after), String(note || '')); }
  // other modules add their pages of the API here: fn(admin, body, url) -> object | { code, err }
  // raw: the body is a file; fn(admin, req) reads it itself
  route(method, name, role, fn, raw) { this.routes.set(method + ' ' + name, { role, fn, raw }); }

  head(res, code, type, extra) { res.writeHead(code, Object.assign({ 'content-type': type, 'cache-control': 'no-store', 'x-robots-tag': 'noindex, nofollow, noarchive', 'x-content-type-options': 'nosniff', 'x-frame-options': 'DENY',
    'referrer-policy': 'no-referrer', 'content-security-policy': "default-src 'self'; img-src 'self' data:" + this.picsAt + "; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'" }, extra || {})); }
  send(res, code, obj, extra) { this.head(res, code, 'application/json; charset=utf-8', extra); res.end(JSON.stringify(obj)); }
  cookie(req) { const m = new RegExp('(?:^|;\\s*)' + COOKIE + '=([A-Za-z0-9_-]{20,100})').exec(req.headers.cookie || ''); return m ? m[1] : null; }
  setCookie(tok) { return `${COOKIE}=${tok || ''}; Path=/admin; HttpOnly; Secure; SameSite=Strict; Max-Age=${tok ? Math.floor(MAX_MS / 1000) : 0}`; }
  auth(req) { const t = this.cookie(req); if (!t) return null; const h = sha(t), r = this.q.tokGet.get(h), now = this.now(); if (!r) return null;
    if (now - r.seen > IDLE_MS || now - r.created > MAX_MS) { this.q.tokDel.run(h); return null; } if (now - r.seen > 30e3) this.q.tokSeen.run(now, h); return { id: r.admin, role: r.role, h }; }
  sameOrigin(req) { const o = req.headers.origin; if (!o) return true; try { return new URL(o).host === req.headers.host; } catch (e) { return false; } }
  body(req) { return new Promise((ok, no) => { let n = 0; const parts = [];
    req.on('data', c => { n += c.length; if (n > MAX_BODY) { no(Object.assign(new Error('too big'), { code: 413 })); req.destroy(); } else parts.push(c); });
    req.on('end', () => { if (!n) return ok({}); try { const v = JSON.parse(Buffer.concat(parts).toString('utf8')); ok(v && typeof v === 'object' && !Array.isArray(v) ? v : {}); } catch (e) { no(Object.assign(new Error('bad json'), { code: 400 })); } });
    req.on('error', no); }); }

  // one login at a time per id: what one try changes (failure counts, the used code) is seen by the next
  login(req, res, body) {
    const ip = this.ipOf(req), now = this.now(); if (this.tries.size > 5000) { for (const [k, v] of this.tries) if (now / 1000 - (v.t || 0) > 600) this.tries.delete(k); if (this.tries.size > 5000) this.tries.clear(); }
    let b = this.tries.get(ip); if (!b) this.tries.set(ip, b = new Bucket(0.1, 8, now / 1000)); if (!b.take(now / 1000)) return this.send(res, 429, { err: 'slow_down' });
    const id = String(body.id || '').toLowerCase().slice(0, 24), c = this.chain.get(id) || { p: Promise.resolve(), n: 0 }; if (c.n >= QUEUE_MAX) return this.send(res, 429, { err: 'slow_down' });
    c.n++; this.chain.set(id, c); const run = c.p.then(() => this.login1(res, body, id, ip)); c.p = run.catch(() => {}).then(() => { if (!--c.n) this.chain.delete(id); }); return run;
  }
  async login1(res, body, id, ip) {
    const now = this.now(), pw = typeof body.pw === 'string' ? body.pw.slice(0, 128) : '', code = String(body.code || '').replace(/\D/g, ''), a = ID_RE.test(id) ? this.q.get.get(id) : null, ad = this.addr(ip);
    // an id that is not there is walked through the very same steps as one that is (a stand-in whose password and code never match): the same work, the same counting, the same locks
    if (!a) return this.login2(res, body, id, ip, now, pw, code, { fake: 1, salt: 'x'.repeat(32), hash: '00'.repeat(32), totp: b32enc(crypto.createHash('sha1').update('none:' + id).digest()), totp_ok: 1, totp_step: Infinity }, ad);
    return this.login2(res, body, id, ip, now, pw, code, a, ad);
  }
  async login2(res, body, id, ip, now, pw, code, a, ad) {
    const audit = (...x) => { if (!a.fake) this.audit(...x); };
    const F = this.q.fGet.get(id, ad) || { n: 0, until: 0, last: 0 }, G = this.q.fGet.get(id, '*') || { n: 0, until: 0, last: 0 }, known = !!this.q.known.get(id, ad);
    if (F.until > now) return this.send(res, 429, { err: 'locked', wait: Math.ceil((F.until - now) / 1000) });
    const st = Math.floor(now / 30000); let hit = 0; if (this.otp && code) for (const s of [st - 1, st, st + 1]) if (s > a.totp_step && crypto.timingSafeEqual(Buffer.from(totp(a.totp, s)), Buffer.from(code.padStart(6, '0').slice(-6)))) hit = s;
    /* the id is being tried from many places: a new address waits - unless it brings the right phone code. Someone hammering the id from outside cannot
       make that code, so they cannot keep the real owner out. Tries during the wait are refused without being looked at, so they do not lengthen it */
    if (!known && G.until > now) { const wait = () => this.send(res, 429, { err: 'locked', wait: Math.ceil((G.until - now) / 1000) });
      if (!this.otp) return wait();   /* no phone code to tell the owner by: a new address simply waits, the password alone does not get past it (and is not looked at) */
      /* During the wait a new address gets in only with the right phone code AND the right password. Anything less is answered exactly like the wait itself (so the answer
         never says whether the code was right), is counted against that address, and at most WAIT_TRIES such tries are looked at per wait - the code cannot be guessed at
         through it. None of this lengthens the wait, so a stranger still cannot keep the owner (at a known address) out. */
      const X = this.q.fGet.get(id, '#' + ad) || { n: 0, until: 0 }, xn = X.until === G.until ? X.n : 0; if (xn >= WAIT_TRIES) return wait();   /* counted per address: a stranger using up their own tries takes none from the owner */
      this.q.fPut.run(id, '#' + ad, xn + 1, G.until, now);
      const pwOk1 = crypto.timingSafeEqual(await scrypt(pw, a.salt), Buffer.from(a.hash, 'hex'));
      if (!(a.totp_ok && hit && pwOk1)) { const t = this.now(), fn = F.n + 1, k = Math.floor(fn / FAIL_N); this.q.fPut.run(id, ad, fn, fn % FAIL_N ? 0 : t + Math.min(ADDR_LOCK * 2 ** (k - 1), ADDR_LOCK_MAX), t);
        audit(id, 'login.fail', '', '', '', ad === '?' ? '' : 'addr ' + ad); return wait(); } }
    const bad = quiet => { const t = this.now(), fn = F.n + 1, k = Math.floor(fn / FAIL_N), gn = (t - G.last > ID_WIN ? 0 : G.n) + 1;   /* all in one step: nothing else runs between these lines */
      this.q.fPut.run(id, ad, fn, fn % FAIL_N ? 0 : t + Math.min(ADDR_LOCK * 2 ** (k - 1), ADDR_LOCK_MAX), t);
      this.q.fPut.run(id, '*', gn, gn >= FAIL_N ? t + Math.min(ID_WAIT * 2 ** (gn - FAIL_N), ID_WAIT_MAX) : 0, t);
      this.q.fGc.run(t - 86400e3, t); if (!quiet) audit(id, 'login.fail', '', '', '', ad === '?' ? '' : 'addr ' + ad); return this.send(res, 401, { err: noCode ? 'need_code' : 'bad_login' }); };
    // no code yet: say so without looking at the password (so this answer tells nothing about it). Only an id whose app is not linked yet goes on,
    // and a wrong password there gets the same "the code, please" (so it cannot be told from an id that is linked, or from one that is not there)
    // (the same hashing is still done, so the time taken does not tell a linked id from one that is not linked or not there)
    const noCode = this.otp && !code; if (noCode && a.totp_ok) { await scrypt(pw, a.salt); return bad(1); }   /* counted like any other try (not written to the log: every ordinary login starts this way), so the locks too look the same for every id */
    if (!crypto.timingSafeEqual(await scrypt(pw, a.salt), Buffer.from(a.hash, 'hex'))) return bad();
    if (!this.otp) { if (!this.q.okPw.run(now, id, a.hash).changes) return bad(); return this.enter(res, id, a, ad, now); }   /* removed, or the password changed, while it was being looked at: no */
    // the password is right and the app is not linked yet: show what to put in the authenticator app
    if (!code) return this.send(res, 200, { enroll: { secret: a.totp, uri: `otpauth://totp/${encodeURIComponent('DRAEN 운영실:' + id)}?secret=${a.totp}&issuer=${encodeURIComponent('DRAEN 운영실')}&digits=6&period=30` } });
    if (!hit || !this.q.okLogin.run(now, hit, id, hit).changes) return bad();   /* a code works once: the UPDATE only passes while its step is still unused */
    return this.enter(res, id, a, ad, now);
  }
  // the login is good: a token, and this address is known from now on
  enter(res, id, a, ad, now) {
    const tok = crypto.randomBytes(32).toString('base64url'); this.q.tokAdd.run(sha(tok), id, now, now); this.q.tokGc.run(now - IDLE_MS, now - MAX_MS);
    this.q.fDel.run(id, ad); this.q.fDel.run(id, '*'); this.q.fDel.run(id, '#' + ad); this.q.knownAdd.run(id, ad, now); this.q.knownGc.run(now - KNOWN_MS); this.q.knownCap.run(id, id, KNOWN_MAX); this.q.fGc.run(now - 86400e3, now); this.audit(id, 'login', '', '', '');
    return this.send(res, 200, { ok: 1, id, role: a.role }, { 'set-cookie': this.setCookie(tok) });
  }

  // true when the request was for the control room (and has been answered)
  handle(req, res) {
    const url = (req.url || '/').split('?')[0]; if (url !== '/admin' && !url.startsWith('/admin/')) return false; if (!this.on) return false;
    if (this.ips && !this.ips.has(this.ipOf(req))) return false;
    this.serve(req, res, url).catch(e => { const c = e && Number.isInteger(e.code) && e.code >= 400 && e.code < 600 ? e.code : 0; if (!res.headersSent && !res.destroyed) this.send(res, c || 500, { err: c ? e.message : 'server' }); if (!c) console.error('[admin]', e); });
    return true;
  }
  async serve(req, res, url) {
    if (url === '/admin') { this.head(res, 302, 'text/plain', { location: '/admin/' }); return res.end(); }
    if (url.startsWith('/admin/api/')) {
      const name = url.slice(11), m = req.method;
      if (m !== 'GET' && m !== 'POST' && m !== 'DELETE') return this.send(res, 405, { err: 'method' });
      if (m !== 'GET' && (req.headers['x-requested-with'] !== 'draen-admin' || !this.sameOrigin(req))) return this.send(res, 403, { err: 'forbidden' });
      if (name === 'login' && m === 'POST') return this.login(req, res, await this.body(req));
      const a = this.auth(req); if (!a) return this.send(res, 401, { err: 'login' });
      if (name === 'logout' && m === 'POST') { this.q.tokDel.run(a.h); this.audit(a.id, 'logout', '', '', ''); return this.send(res, 200, { ok: 1 }, { 'set-cookie': this.setCookie('') }); }
      const r = this.routes.get(m + ' ' + name); if (!r) return this.send(res, 404, { err: 'not_found' });
      if (ROLES.indexOf(a.role) < ROLES.indexOf(r.role)) return this.send(res, 403, { err: 'role' });
      if (r.raw) { let o; try { o = await r.fn(a, req); } catch (e) { if (!e.code || typeof e.code !== 'number') throw e; this.send(res, e.code, { err: e.message }, { connection: 'close' }); return req.resume(); } return this.send(res, 200, o); }
      const body = m === 'GET' ? {} : await this.body(req);
      /* the body took a moment to arrive: look again at who is asking (an administrator removed, logged out or lowered meanwhile does nothing more) */
      const a2 = this.auth(req); if (!a2 || a2.id !== a.id) return this.send(res, 401, { err: 'login' }); if (ROLES.indexOf(a2.role) < ROLES.indexOf(r.role)) return this.send(res, 403, { err: 'role' });
      const out = await r.fn(a2, body, new URL(req.url, 'http://x')); if (out && out.err) return this.send(res, out.code || 400, Object.assign({ err: out.err }, out.more));
      return this.send(res, 200, out || { ok: 1 });
    }
    if (req.method !== 'GET') return this.send(res, 405, { err: 'method' });
    // the pages: plain files from server/admin (no path may leave it)
    const rel = url === '/admin/' ? 'index.html' : url.slice(7), file = path.join(this.dir, rel);
    if (!/^[A-Za-z0-9_.-]+$/.test(rel) || !file.startsWith(this.dir + path.sep) || !MIME[path.extname(rel)] || !fs.existsSync(file)) { this.head(res, 404, 'text/plain'); return res.end('not found'); }
    this.head(res, 200, MIME[path.extname(rel)]); res.end(fs.readFileSync(file));
  }
}

module.exports = { Admin, totp, b32enc, b32dec };
