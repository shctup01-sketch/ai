'use strict';
// Persistence seam. Any adapter implements:
//   load(key)        -> Promise<profile | null>
//   save(key, prof)  -> Promise<void>      (must not interleave writes for one key)
//   close()          -> Promise<void>      (flush pending writes)
// JsonFileStore is the default for the test server. For production, add e.g.
//   PgStore:    table players(key text primary key, profile jsonb, updated_at timestamptz);
//               save = INSERT ... ON CONFLICT (key) DO UPDATE
//   RedisStore: SET player:<key> <json>, with Postgres write-behind for durability
// and pick it in index.js via STORE=pg|redis. Keys are "<name>:<character id>".
const fs = require('fs');
const fsp = fs.promises;
const path = require('path');

class JsonFileStore {
  constructor(dir) {
    this.dir = path.join(dir, 'players');
    fs.mkdirSync(this.dir, { recursive: true });
    this.chain = new Map();     // key -> promise of the last queued write
  }
  file(key) { return path.join(this.dir, encodeURIComponent(key) + '.json'); }
  async load(key) {
    await this.chain.get(key);   // a write for this key may still be in flight (quick relog)
    try { return JSON.parse(await fsp.readFile(this.file(key), 'utf8')); }
    catch (e) { if (e.code === 'ENOENT') return null; throw e; }
  }
  // atomic: write a temp file, then rename over the old one; writes per key are serialised
  save(key, prof) {
    const data = JSON.stringify(prof), f = this.file(key);
    const run = async () => { const tmp = f + '.' + process.pid + '.tmp'; await fsp.writeFile(tmp, data); await fsp.rename(tmp, f); };
    const p = (this.chain.get(key) || Promise.resolve()).then(run, run);
    this.chain.set(key, p);
    p.finally(() => { if (this.chain.get(key) === p) this.chain.delete(key); }).catch(() => {});
    return p;
  }
  async close() { await Promise.allSettled([...this.chain.values()]); }
}

// Throwaway store for tests and load runs (STORE=memory).
class MemoryStore {
  constructor() { this.m = new Map(); }
  async load(key) { const v = this.m.get(key); return v ? JSON.parse(v) : null; }
  async save(key, prof) { this.m.set(key, JSON.stringify(prof)); }
  async close() {}
}

module.exports = { JsonFileStore, MemoryStore };
