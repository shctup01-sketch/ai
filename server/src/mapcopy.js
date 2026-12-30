'use strict';
// The first time a server starts on a new map (world.json "mapv") it makes a copy of the save file by itself, before anything has opened that file to write:
// <the file's folder>/backup/before-map<number>-<time>.db. The copy is opened and counted before it gets that name (until then it ends in .part). What came of it is kept (map_copy) and shown in the control room.
// Without the copy the game does not open (hold.js) and the save file stays as it is. Nothing to copy (no file yet, or nobody in it), a copy made before, or a world without a number: it opens at once.
const fs = require('fs'), path = require('path');
const open = f => { const d = new (require('node:sqlite').DatabaseSync)(f, { readOnly: true }); d.exec('PRAGMA busy_timeout = 3000'); return d; };
const has = (d, t) => !!d.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?").get(t), count = (d, t = 'chars') => has(d, t) ? d.prepare(`SELECT COUNT(*) n FROM ${t}`).get().n : 0;
const size = f => { try { return fs.statSync(f).size; } catch (e) { return 0; } }, mb = n => (n / 1048576).toFixed(1) + 'MB';
const room = dir => { try { const s = fs.statfsSync(dir); return s.bavail * s.bsize; } catch (e) { return Infinity; } };   /* a disk that does not say how much is left: the copy itself will tell */

const WHY = [[/ENOSPC|disk is full|SQLITE_FULL/i, '디스크가 가득 찼습니다'], [/EACCES|EPERM|EROFS|readonly|unable to open/i, '저장 폴더에 파일을 쓸 수 없습니다'], [/EEXIST|ENOTDIR/, '사본을 둘 폴더(backup) 자리에 다른 파일이 있습니다'], [/disk I\/O|SQLITE_IOERR/i, '디스크를 읽거나 쓰지 못했습니다'], [/malformed|not a database/i, '저장 파일을 읽지 못했습니다']];
const say = e => { const m = String(e.message || e), w = WHY.find(x => x[0].test(m)); return w ? w[1] : m.slice(0, 200); };   /* in the control room's words; the log has the machine's own */
// null: nothing to do with maps. ok 1: the game may open (n: it still has to be written down, see note). ok 0: it may not, and err says why
function make(file, mapv, now = Date.now(), free = room) {
  if (!mapv || !file || file === ':memory:') return null; const out = { map: mapv, t: now, file: '', bytes: 0, chars: 0, ok: 0, err: '', n: 1 }; let d = null, to = '', part = ''; const need = () => 2 * (size(file) + size(file + '-wal')), short = (dir, n = need()) => { const left = free(dir); return left < n ? `디스크에 남은 공간이 모자랍니다 (남은 공간 ${mb(left)}, 필요한 공간 ${mb(n)})` : ''; };
  try {
    if (mapv < 0) throw new Error('지도 파일(world.json)을 읽지 못했습니다');
    if (!fs.existsSync(file)) return Object.assign(out, { ok: 1 });
    d = open(file); const was = has(d, 'map_copy') && d.prepare('SELECT * FROM map_copy WHERE map = ?').get(mapv); if (was && was.ok) return Object.assign({}, was);
    out.chars = count(d); if (!out.chars && !count(d, 'accounts')) return Object.assign(out, { ok: 1 });
    const dir = path.join(path.dirname(file), 'backup'); fs.mkdirSync(dir, { recursive: true });
    for (const x of fs.readdirSync(dir)) if (/^before-map.*\.db\.part(-journal)?$/.test(x)) fs.rmSync(path.join(dir, x), { force: true });   /* begun by a server that was stopped meanwhile */
    const no = short(dir); if (no) throw new Error(no);
    to = path.join(dir, `before-map${mapv}-${new Date(now).toISOString().replace(/[:.]/g, '-')}.db`); if (fs.existsSync(to)) throw new Error('같은 이름의 파일이 이미 있습니다: ' + path.basename(to)); part = to + '.part';
    d.exec(`VACUUM INTO '${part.replace(/'/g, "''")}'`);
    const c = open(part); let n, q; try { n = count(c); q = Object.values(c.prepare('PRAGMA quick_check').get())[0]; } finally { c.close(); }
    if (q !== 'ok' || n !== out.chars) throw new Error(`the copy does not read well (${q}, ${n} of ${out.chars})`);
    fs.renameSync(part, to); part = ''; out.file = path.basename(to); out.bytes = size(to); out.ok = 1; console.log(`[mapcopy] map ${mapv}: a copy of the saves was made, ${out.chars} characters, ${out.bytes} bytes: ${to}`);
  } catch (e) { out.err = say(e); if (/disk I\/O|unable to open|full/i.test(e.message)) out.err = short(path.dirname(file)) || out.err; console.error('[mapcopy] no copy of the saves was made:', e.message); if (part) for (const x of ['', '-journal']) try { fs.rmSync(part + x, { force: true }); } catch (e2) {} }   /* half a copy is of no use and takes room */
  finally { if (d) try { d.close(); } catch (e) {} }
  return out;
}
// written down in the saves, the first thing that is
function note(db, c) { if (!c || !c.n) return;
  db.d.exec("CREATE TABLE IF NOT EXISTS map_copy (map INTEGER PRIMARY KEY, t INTEGER NOT NULL, file TEXT NOT NULL, bytes INTEGER NOT NULL, chars INTEGER NOT NULL, ok INTEGER NOT NULL, err TEXT NOT NULL DEFAULT '')");
  db.d.prepare('INSERT OR REPLACE INTO map_copy (map, t, file, bytes, chars, ok, err) VALUES (?, ?, ?, ?, ?, ?, ?)').run(c.map, c.t, c.file, c.bytes, c.chars, c.ok, c.err); }
// the number of the map (0: it has none, or there is no world here; -1: there is a world but it cannot be read)
const mapOf = (file = path.join(__dirname, '../../rpg/world/world.json')) => { try { return JSON.parse(fs.readFileSync(file, 'utf8')).mapv | 0; } catch (e) { return e.code === 'ENOENT' ? 0 : -1; } };
module.exports = { make, note, mapOf, open, has, say };
