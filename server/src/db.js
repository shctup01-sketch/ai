'use strict';
// Accounts, login tokens and characters, kept in SQLite (node:sqlite, built into Node 22+).
// One file (DATA_DIR/draen.db) in WAL mode: every write is a transaction, so a crash never leaves half a save.
// The same methods can later be backed by Postgres for a large deployment; nothing outside this file touches SQL.
//
//   accounts  id (lower-case login id), scrypt hash + salt, meta JSON (last server, last character), cash balance
//   tokens    sha256(token) -> account, expiry (the raw token only ever lives in the player's browser)
//   chars     one row per character: realm (server), name (unique per realm, case-insensitive), class, level, save JSON
process.removeAllListeners('warning');   // node:sqlite prints an "experimental" warning on load; keep the log clean
const { DatabaseSync } = require('node:sqlite');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const SCRYPT = { N: 16384, r: 8, p: 1, maxmem: 64 * 1024 * 1024 }, KEYLEN = 32;
const TOKEN_DAYS = 30;
const scrypt = (pw, salt) => new Promise((ok, no) => crypto.scrypt(pw, salt, KEYLEN, SCRYPT, (e, k) => e ? no(e) : ok(k)));
const sha = crypto.hash ? s => crypto.hash('sha256', s) : s => crypto.createHash('sha256').update(s).digest('hex');

class Db {
  constructor(file) {
    if (file !== ':memory:') fs.mkdirSync(path.dirname(file), { recursive: true });
    const d = this.d = new DatabaseSync(file);
    d.exec(`PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON; PRAGMA busy_timeout = 3000;
      CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, salt TEXT NOT NULL, hash TEXT NOT NULL, meta TEXT NOT NULL DEFAULT '{}',
        cash INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL, last_login INTEGER, fails INTEGER NOT NULL DEFAULT 0, lock_until INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE IF NOT EXISTS tokens (hash TEXT PRIMARY KEY, acc TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, created INTEGER NOT NULL, expires INTEGER NOT NULL);
      CREATE INDEX IF NOT EXISTS tokens_acc ON tokens(acc);
      CREATE TABLE IF NOT EXISTS chars (cid TEXT PRIMARY KEY, acc TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE, srv TEXT NOT NULL,
        nm TEXT NOT NULL, nm_l TEXT NOT NULL, ch TEXT NOT NULL, lv INTEGER NOT NULL DEFAULT 1, data TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL);
      CREATE UNIQUE INDEX IF NOT EXISTS chars_name ON chars(srv, nm_l);
      CREATE INDEX IF NOT EXISTS chars_acc ON chars(acc);`);
    try { d.exec('ALTER TABLE chars ADD COLUMN del_at INTEGER NOT NULL DEFAULT 0'); } catch (e) { if (!/duplicate column/.test(e.message)) throw e; }   /* when a character that waits to be deleted goes (chardel.js); 0: it stays */
    d.exec('CREATE INDEX IF NOT EXISTS chars_del ON chars(del_at) WHERE del_at > 0');
    const q = s => d.prepare(s);
    this.q = {
      accGet: q('SELECT * FROM accounts WHERE id = ?'),
      accAdd: q('INSERT INTO accounts (id, salt, hash, created, last_login) VALUES (?, ?, ?, ?, ?)'),
      accLogin: q('UPDATE accounts SET last_login = ?, fails = 0, lock_until = 0 WHERE id = ?'),
      accFail: q('UPDATE accounts SET fails = ?, lock_until = ? WHERE id = ?'),
      accPw: q('UPDATE accounts SET salt = ?, hash = ?, fails = 0, lock_until = 0 WHERE id = ?'),
      tokDelAcc: q('DELETE FROM tokens WHERE acc = ?'),
      accMeta: q('UPDATE accounts SET meta = ? WHERE id = ?'),
      accCash: q('UPDATE accounts SET cash = ? WHERE id = ?'),
      tokAdd: q('INSERT INTO tokens (hash, acc, created, expires) VALUES (?, ?, ?, ?)'),
      tokGet: q('SELECT acc, expires FROM tokens WHERE hash = ?'),
      tokDel: q('DELETE FROM tokens WHERE hash = ?'),
      tokGc: q('DELETE FROM tokens WHERE expires < ?'),
      chList: q('SELECT cid, srv, nm, ch, lv, data, updated, del_at FROM chars WHERE acc = ? ORDER BY created'),
      chGet: q('SELECT * FROM chars WHERE cid = ?'),
      chName: q('SELECT cid FROM chars WHERE srv = ? AND nm_l = ?'),
      chCount: q('SELECT COUNT(*) n FROM chars WHERE acc = ? AND srv = ?'),
      chAdd: q('INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'),
      chLook: q('UPDATE chars SET ch = ? WHERE cid = ? AND acc = ?'),
      chWho: q('SELECT acc, srv FROM chars WHERE cid = ?'),
      chSave: q('UPDATE chars SET data = ?, lv = ?, updated = ? WHERE cid = ? AND acc = ?'),
      chWait: q('UPDATE chars SET del_at = ? WHERE cid = ? AND acc = ?'),
      chDue: q('SELECT cid, acc FROM chars WHERE del_at > 0 AND del_at <= ?'),
      chDel: q('DELETE FROM chars WHERE cid = ? AND acc = ?'),
      counts: q('SELECT (SELECT COUNT(*) FROM accounts) accounts, (SELECT COUNT(*) FROM chars) chars'),
    };
  }

  // ---- accounts
  // meta: kept with the account (the year of birth); may: asked once more after the slow hashing (something it returns stops the sign-up)
  async register(id, pw, meta, may) {
    if (this.q.accGet.get(id)) return { err: 'id_taken' };
    const salt = crypto.randomBytes(16).toString('hex'), hash = (await scrypt(pw, salt)).toString('hex'), no = may && may(); if (no) return no;
    try { this.q.accAdd.run(id, salt, hash, Date.now(), Date.now()); } catch (e) { if (/UNIQUE|PRIMARY/.test(e.message)) return { err: 'id_taken' }; throw e; }
    if (meta) this.setMeta(id, meta);
    return { ok: 1, tok: this.issue(id) };
  }
  // 5 wrong passwords in a row lock the account for 60 s (per account, on top of the per-IP limit in the API)
  // only: the password is looked at and nothing is opened (leaving the game: allowed to an account that is shut out, too)
  async login(id, pw, only) {
    const a = this.q.accGet.get(id), now = Date.now();
    if (!a) { await scrypt(pw, 'x'.repeat(32)); return { err: 'bad_login' }; }   // same cost whether or not the id exists
    if (!only && this.gate && this.gate(id)) { await scrypt(pw, 'x'.repeat(32)); return { err: 'shut' }; }
    if (a.lock_until > now) return { err: 'locked', wait: Math.ceil((a.lock_until - now) / 1000) };
    const k = await scrypt(pw, a.salt), ok = crypto.timingSafeEqual(k, Buffer.from(a.hash, 'hex')), b = this.q.accGet.get(id);
    if (!b || b.hash !== a.hash) return { err: 'bad_login' };   // the password was changed while this one was being looked at: it opens nothing any more
    if (!ok) { const f = a.fails + 1; this.q.accFail.run(f >= 5 ? 0 : f, f >= 5 ? now + 60000 : 0, id); return { err: 'bad_login' }; }
    if (only) return { ok: 1 }; this.q.accLogin.run(now, id);
    return { ok: 1, tok: this.issue(id) };
  }
  // a new password for an account that exists (the control room, tools/setpw.js). Every login it had ends in the same step; characters, items and cash are not touched.
  // note: written down in that step too, so there is no change without its record. may: looked at again after the slow hashing (false: nothing happens)
  async setPassword(id, pw, note, may) {
    if (!this.q.accGet.get(id)) return { err: 'no_acc' };
    const salt = crypto.randomBytes(16).toString('hex'), hash = (await scrypt(pw, salt)).toString('hex');
    if (may && !may()) return { err: 'login' };
    return this.tx(() => { if (!this.q.accPw.run(salt, hash, id).changes) return { err: 'no_acc' }; const out = Number(this.q.tokDelAcc.run(id).changes); if (note) note(); return { ok: 1, out }; });
  }
  issue(id) { const t = crypto.randomBytes(32).toString('base64url'), now = Date.now(); this.q.tokAdd.run(sha(t), id, now, now + TOKEN_DAYS * 864e5); return t; }
  auth(tok) {
    if (typeof tok !== 'string' || tok.length < 20 || tok.length > 100) return null;
    const r = this.q.tokGet.get(sha(tok)); if (!r) return null;
    if (r.expires < Date.now()) { this.q.tokDel.run(sha(tok)); return null; }
    if (this.gate && this.gate(r.acc)) return null;
    return r.acc;
  }
  logout(tok) { if (typeof tok === 'string') this.q.tokDel.run(sha(tok)); }
  gc() { this.q.tokGc.run(Date.now()); }
  account(id) { const a = this.q.accGet.get(id); if (!a) return null; let meta = {}; try { meta = JSON.parse(a.meta); } catch (e) {} return { id: a.id, meta, cash: a.cash, created: a.created }; }
  setMeta(id, meta) { this.q.accMeta.run(JSON.stringify(meta), id); }
  setCash(id, v) { this.q.accCash.run(Math.max(0, Math.floor(v)), id); }
  tx(fn) { this.d.exec('BEGIN IMMEDIATE'); try { const r = fn(); this.d.exec('COMMIT'); return r; } catch (e) { try { this.d.exec('ROLLBACK'); } catch (e2) {} throw e; } }

  // ---- characters
  chars(acc) { return this.q.chList.all(acc).map(r => ({ cid: r.cid, srv: r.srv, nm: r.nm, ch: r.ch, lv: r.lv, up: r.updated, del: Number(r.del_at), data: r.data })); }
  who(cid) { return this.q.chWho.get(cid) || null; }   /* whose, without the save */
  char(cid) { return this.q.chGet.get(cid) || null; }
  nameTaken(srv, nm) { return !!this.q.chName.get(srv, nm.toLowerCase()); }
  count(acc, srv) { return this.q.chCount.get(acc, srv).n; }
  createChar(acc, srv, ch, nm, data, max) {
    const cid = Date.now().toString(36) + crypto.randomBytes(4).toString('hex'), now = Date.now();
    try {
      this.d.exec('BEGIN IMMEDIATE');
      if (this.q.chCount.get(acc, srv).n >= max) { this.d.exec('ROLLBACK'); return { err: 'slots_full' }; }
      if (this.q.chName.get(srv, nm.toLowerCase())) { this.d.exec('ROLLBACK'); return { err: 'name_taken' }; }
      this.q.chAdd.run(cid, acc, srv, nm, nm.toLowerCase(), ch, data.lv | 0 || 1, JSON.stringify(Object.assign(data, { cid: undefined })), now, now);
      this.d.exec('COMMIT');
    } catch (e) { try { this.d.exec('ROLLBACK'); } catch (e2) {} if (/UNIQUE/.test(e.message)) return { err: 'name_taken' }; throw e; }
    return { ok: 1, cid };
  }
  setLook(acc, cid, ch) { return this.q.chLook.run(ch, cid, acc).changes > 0; }
  saveChar(acc, cid, data) { const r = this.q.chSave.run(JSON.stringify(data), Math.max(1, data.lv | 0), Date.now(), cid, acc); return r.changes > 0; }
  setDel(acc, cid, at) { return this.q.chWait.run(at, cid, acc).changes > 0; }
  dueDel(now) { return this.q.chDue.all(now); }
  deleteChar(acc, cid) { return this.q.chDel.run(cid, acc).changes > 0; }
  counts() { return this.q.counts.get(); }
  close() { try { this.d.close(); } catch (e) {} }
}

// what a game account's password must be: 6-64 letters, with a letter and a digit
const pwOk = pw => typeof pw === 'string' && pw.length >= 6 && pw.length <= 64 && /[A-Za-z]/.test(pw) && /[0-9]/.test(pw);
module.exports = { Db, pwOk };
