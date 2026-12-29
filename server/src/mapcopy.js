'use strict';
// The first time a server starts on a new map (world.json "mapv"), before anything of the new version has touched the saves, it makes a copy of the save file by itself:
// <the file's folder>/backup/before-map<number>-<time>.db. The copy is opened and counted before it is believed. What came of it is kept (map_copy) and shown in the control room.
// One that failed is tried again at the next start. Nothing here can keep the server from starting.
const fs = require('fs'), path = require('path');
const count = d => { const has = d.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'chars'").get(); return has ? d.prepare('SELECT COUNT(*) n FROM chars').get().n : 0; };
function run(db, mapv, now = Date.now()) {
  if (!db || !db.d || !(mapv > 0)) return null; const d = db.d, out = { map: mapv, t: now, file: '', bytes: 0, chars: 0, ok: 0, err: '' };
  try {
    d.exec("CREATE TABLE IF NOT EXISTS map_copy (map INTEGER PRIMARY KEY, t INTEGER NOT NULL, file TEXT NOT NULL, bytes INTEGER NOT NULL, chars INTEGER NOT NULL, ok INTEGER NOT NULL, err TEXT NOT NULL DEFAULT '')");
    const was = d.prepare('SELECT * FROM map_copy WHERE map = ?').get(mapv); if (was && was.ok) return Object.assign({}, was);
    try {
      const f = (d.prepare('PRAGMA database_list').all().find(x => x.name === 'main') || {}).file || ''; out.chars = count(d);
      if (!f) throw new Error('the saves are not in a file');
      const dir = path.join(path.dirname(f), 'backup'), to = path.join(dir, `before-map${mapv}-${new Date(now).toISOString().replace(/[:.]/g, '-')}.db`); fs.mkdirSync(dir, { recursive: true });
      d.exec(`VACUUM INTO '${to.replace(/'/g, "''")}'`);
      const c = new (require('node:sqlite').DatabaseSync)(to, { readOnly: true }); let n, q; try { n = count(c); q = Object.values(c.prepare('PRAGMA quick_check').get())[0]; } finally { c.close(); }
      if (q !== 'ok' || n !== out.chars) throw new Error(`the copy does not read well (${q}, ${n} of ${out.chars})`);
      out.file = path.basename(to); out.bytes = fs.statSync(to).size; out.ok = 1; console.log(`[mapcopy] map ${mapv}: a copy of the saves was made, ${out.chars} characters, ${out.bytes} bytes: ${to}`);
    } catch (e) { out.err = String(e.message || e).slice(0, 200); console.error('[mapcopy] no copy of the saves was made:', out.err); }
    d.prepare('INSERT INTO map_copy (map, t, file, bytes, chars, ok, err) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT (map) DO UPDATE SET t = excluded.t, file = excluded.file, bytes = excluded.bytes, chars = excluded.chars, ok = excluded.ok, err = excluded.err').run(out.map, out.t, out.file, out.bytes, out.chars, out.ok, out.err);
  } catch (e) { out.ok = 0; out.err = String(e.message || e).slice(0, 200); console.error('[mapcopy]', out.err); }
  return out;
}
const mapOf = file => { try { return JSON.parse(fs.readFileSync(file || path.join(__dirname, '../../rpg/world/world.json'), 'utf8')).mapv | 0; } catch (e) { return 0; } };
module.exports = { run, mapOf };
