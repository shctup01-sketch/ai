'use strict';
// Going back to version 391: the kills of the week are kept under the inner numbers of the monsters ('k:bear') since 392, 391 looks for them under their names. This writes them under the names.
// Run on the server itself with the game server stopped, before 391 is started (this file goes with 392 and later; it needs nothing of 391).
//   node tools/weekback.js                                       only shows what it would do
//   node tools/weekback.js --yes [--backup FILE]                 does it
// Going forward again needs nothing: from 392 on the names are read and turned into numbers at the start.
const fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite'), GD = require('../shared/gamedata.json');
const say = s => process.stdout.write(s + '\n'), stop = s => { say(s); process.exit(1); };
const A = process.argv.slice(2), go = A.includes('--yes'), i = A.indexOf('--backup'), bk = i < 0 ? null : A[i + 1] || '', odd = A.filter((a, j) => a !== '--yes' && a !== '--backup' && !(i >= 0 && j === i + 1));
if (odd.length || bk === '' || bk && bk.startsWith('--')) stop('이렇게 써요: node tools/weekback.js [--yes] [--backup 파일이름]');
const dir = process.env.DATA_DIR || '/var/lib/draen', file = process.env.DB_FILE || path.join(dir, 'draen.db'); if (!fs.existsSync(file)) stop('저장 파일을 찾지 못했어요: ' + file);
if (process.getuid && process.getuid() !== fs.statSync(file).uid) stop('서버 프로그램과 같은 사용자로 실행해 주세요: sudo -u draen node ' + __filename);
const d = new DatabaseSync(file); d.exec('PRAGMA busy_timeout = 1500'); const no = s => { d.close(); stop(s + ' 아무것도 바꾸지 않았어요.'); };
if (!d.prepare("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'weekly'").get()) no('처치 수를 적는 표(weekly)가 없어요.');
const nameOf = k => { const p = k.slice(0, 2), t = k.slice(2); return (p === 'k:' || p === 'z:') && Object.prototype.hasOwnProperty.call(GD.MT, t) && GD.MT[t].name ? p + GD.MT[t].name : null; };   /* the names as shipped, not the owner's: 391 knows no others */
const L = d.prepare('SELECT wk, srv, k, n FROM weekly').all().map(r => [r, nameOf(r.k)]).filter(x => x[1]);
say('저장 파일: ' + file); say(`이름으로 바꿀 줄: ${L.length}개, 처치 수를 모두 더하면 ${L.reduce((a, [r]) => a + r.n, 0)}`); if (!L.length) { d.close(); say('바꿀 것이 없어요.'); process.exit(0); }
if (!go) { d.close(); say('지금은 보기만 했어요. 바꾸려면: --yes (먼저 사본을 남기려면 --backup 파일이름)'); process.exit(0); }
if (bk && fs.existsSync(bk)) no('백업 파일이 이미 있어요: ' + bk + '.');
/* leaving the WAL is only possible when nobody else has the file open: a running server is found out here */
try { if (d.prepare('PRAGMA journal_mode = DELETE').get().journal_mode !== 'delete') throw new Error('busy'); } catch (e) { no('게임 서버가 켜져 있어요. 먼저 서버를 꺼 주세요.'); }
if (bk) { d.exec(`VACUUM INTO '${bk.replace(/'/g, "''")}'`); fs.chmodSync(bk, 0o600); say('사본을 만들었어요: ' + bk); }
d.exec('BEGIN IMMEDIATE'); try { const put = d.prepare('INSERT INTO weekly (wk, srv, k, n) VALUES (?, ?, ?, ?) ON CONFLICT (wk, srv, k) DO UPDATE SET n = n + excluded.n'), del = d.prepare('DELETE FROM weekly WHERE wk = ? AND srv = ? AND k = ?'); for (const [r, k] of L) { del.run(r.wk, r.srv, r.k); put.run(r.wk, r.srv, k, r.n); } d.exec('COMMIT'); } catch (e) { try { d.exec('ROLLBACK'); } catch (x) {} no('쓰다가 멈춰서 모두 되돌렸어요: ' + e.message + '.'); }
d.close(); say('바꿨어요. 이제 391을 켜도 처치 수를 그대로 읽어요.');
