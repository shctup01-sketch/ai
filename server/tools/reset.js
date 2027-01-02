'use strict';
// The official opening: erase what was played on the test server. Run on the server itself, with the game server stopped (docs/opening-reset.md).
//   node tools/reset.js                                                     only shows what is there
//   node tools/reset.js --accounts keep|delete --backup FILE|--no-backup --yes 초기화
//     keep: people log in as before, with no characters and no cash · delete: the accounts go too (the owner's own one stays: its id is never given out again)
// The control room's people and records, the operator's settings and the skill settings stay.
const fs = require('fs'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const WIPE = ['tokens', 'chars', 'char_pos', 'boss_state', 'boss_won', 'alerts', 'alert_memo', 'ruen_total', 'dx', 'dx_day', 'stalls', 'market', 'weekly', 'hunt_day', 'hp_look', 'legend_week', 'legend_log', 'lbook_week', 'lbook_kill', 'bonfire', 'bonfire_day', 'song_heard', 'invite_use', 'drops_log', 'boss_log', 'ruen_day', 'kills_day', 'trades_log', 'online_5m', 'sessions', 'phone_died', 'guilds', 'gmem', 'gapp'];
const KEEP = ['accounts', 'admins', 'admin_tokens', 'admin_fail', 'admin_known', 'admin_meta', 'audit', 'skill_cfg', 'owner_val', 'owner_old', 'owner_mark', 'vital_cfg', 'drop_override', 'drop_event', 'stat_meta', 'invites', 'trial_cfg', 'trial_meta', 'map_copy'];
const say = s => process.stdout.write(s + '\n'), stop = s => { say(s); process.exit(1); };
const A = process.argv.slice(2), val = k => { const i = A.indexOf(k); return i < 0 ? null : A[i + 1] || ''; }, mode = val('--accounts'), bk = val('--backup'), go = A.includes('--yes');
const dir = process.env.DATA_DIR || '/var/lib/draen', file = process.env.DB_FILE || path.join(dir, 'draen.db'); if (!fs.existsSync(file)) stop('저장 파일을 찾지 못했어요: ' + file);
if (process.getuid && process.getuid() !== fs.statSync(file).uid) stop('서버 프로그램과 같은 사용자로 실행해 주세요: sudo -u draen node ' + __filename);
const d = new DatabaseSync(file); d.exec('PRAGMA busy_timeout = 1500; PRAGMA foreign_keys = ON');
const names = d.prepare("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").all().map(r => r.name), n = t => d.prepare(`SELECT COUNT(*) n FROM "${t}"`).get().n, odd = names.filter(t => !WIPE.includes(t) && !KEEP.includes(t));
say('저장 파일: ' + file); say(`계정 ${n('accounts')}개 · 캐릭터 ${n('chars')}명`); say('지울 표: ' + WIPE.filter(t => names.includes(t) && n(t)).map(t => `${t} ${n(t)}`).join(', ')); say('그대로 두는 표: ' + KEEP.filter(t => names.includes(t)).join(', '));
if (odd.length) { d.close(); stop('이 도구가 모르는 표가 있어서 멈췄어요 (지울지 둘지 먼저 정해야 해요): ' + odd.join(', ')); }
if (!go) { d.close(); say('\n지금은 보기만 했어요. 아무것도 지우지 않았어요.\n지우려면: --accounts keep(계정은 남김) 또는 delete(계정도 지움), --backup 파일이름 또는 --no-backup, --yes 초기화'); process.exit(0); }
const no = s => { d.close(); stop(s + ' 아무것도 지우지 않았어요.'); };
if (val('--yes') !== '초기화') no('--yes 다음에 초기화 라고 적어야 해요.'); if (mode !== 'keep' && mode !== 'delete') no('--accounts keep 또는 --accounts delete 를 골라 주세요.');
if (!bk && !A.includes('--no-backup')) no('--backup 파일이름 또는 --no-backup 을 골라 주세요.'); if (bk && fs.existsSync(bk)) no('백업 파일이 이미 있어요: ' + bk + '.');
/* leaving the WAL is only possible when nobody else has the file open: a running server is found out here */
try { if (d.prepare('PRAGMA journal_mode = DELETE').get().journal_mode !== 'delete') throw new Error('busy'); } catch (e) { no('게임 서버가 켜져 있어요. 먼저 서버를 꺼 주세요 (sudo systemctl stop draen).'); }
if (bk) { d.exec(`VACUUM INTO '${bk.replace(/'/g, "''")}'`); fs.chmodSync(bk, 0o600); say('백업을 만들었어요: ' + bk + ' (개인정보가 들어 있으니 필요 없어지면 꼭 지워 주세요)'); }
const { isMaster } = require('../src/master'); d.exec('PRAGMA secure_delete = ON; BEGIN IMMEDIATE');
try {
  for (const t of WIPE) if (names.includes(t)) d.exec(`DELETE FROM "${t}"`);
  if (mode === 'delete') { const del = d.prepare('DELETE FROM accounts WHERE id = ?'); for (const r of d.prepare('SELECT id FROM accounts').all()) if (!isMaster(r.id)) del.run(r.id); }
  /* what is left of an account: its id, password, year of birth. Cash and what was chosen or bought go */
  const up = d.prepare('UPDATE accounts SET cash = 0, meta = ? WHERE id = ?'); for (const r of d.prepare('SELECT id, meta FROM accounts').all()) { let m = {}; try { m = JSON.parse(r.meta); } catch (e) {} const k = {}; for (const f of ['by', 'agt']) if (m[f] != null) k[f] = m[f]; up.run(JSON.stringify(k), r.id); }
  if (names.includes('trial_meta')) d.exec('DELETE FROM trial_meta'); if (names.includes('stat_meta')) d.exec("DELETE FROM stat_meta WHERE k = 'salt'");
  if (names.includes('audit')) { d.exec("UPDATE audit SET target = '(초기화한 계정)' WHERE action LIKE 'account.%' AND target != '' AND target NOT IN (SELECT id FROM accounts)"); d.prepare("INSERT INTO audit (t, admin, action, target, before, after, note) VALUES (?, 'server', 'server.reset', '', '', '', ?)").run(Date.now(), mode === 'delete' ? '시험 자료를 모두 지움 (계정 포함)' : '시험 자료를 모두 지움 (계정은 남김)'); }
  d.exec('COMMIT');
} catch (e) { try { d.exec('ROLLBACK'); } catch (x) {} no('지우다가 멈춰서 모두 되돌렸어요: ' + e.message + '.'); }
d.exec('VACUUM'); const pl = path.join(dir, 'players'); let pn = 0; if (fs.existsSync(pl)) for (const f of fs.readdirSync(pl)) if (/\.json(\.\d+\.tmp)?$/.test(f)) { fs.unlinkSync(path.join(pl, f)); pn++; }   /* the first prototype's saves */
say(`지웠어요. 남은 계정 ${n('accounts')}개 · 캐릭터 ${n('chars')}명${pn ? ` · 옛 저장 파일 ${pn}개도 지움` : ''}`); say('이제 운영실의 시험 운영 화면에서 시험용 표시를 끄고, 끝나는 날을 비웠는지 확인해 주세요. 날짜가 지난 채로 시험 중이면 아무도 못 들어와요.'); d.close();
