'use strict';
// A new password for a game account whose owner forgot it, run on the server itself (works with the control room off):
//   sudo -u draen node /opt/draen/repo/server/tools/setpw.js <account id>
// The password is typed twice and not shown; it is never taken from the command line, so it stays out of the shell's history and the process list.
// Every login of the account ends (someone playing on it is put out within half a minute); characters, items and cash stay. Only the fact goes into the record of the control room.
const fs = require('fs'), path = require('path');
const say = s => process.stdout.write(s + '\n'), stop = s => { say(s); process.exit(1); };

// one hidden line from the keyboard (or, for the tests, a line of what is piped in)
let piped = null;
function ask(q) {
  process.stdout.write(q); const I = process.stdin;
  if (!I.isTTY) { if (!piped) piped = fs.readFileSync(0, 'utf8').split(/\r?\n/); process.stdout.write('\n'); return Promise.resolve(piped.shift() || ''); }
  return new Promise(ok => { let s = ''; I.setRawMode(true); I.setEncoding('utf8'); I.resume();
    const done = v => { I.off('data', on); I.setRawMode(false); I.pause(); process.stdout.write('\n'); ok(v); };
    const on = t => { for (const c of t) { if (c === '\r' || c === '\n') return done(s); if (c === '\u0003') { done(''); process.exit(1); } if (c === '\u007f' || c === '\b') s = s.slice(0, -1); else if (c >= ' ') s += c; } };
    I.on('data', on); });
}

async function main() {
  const id = String(process.argv[2] || '').trim().toLowerCase(); if (!/^[a-z0-9_]{4,16}$/.test(id) || process.argv.length > 3) stop('쓰는 법: setpw.js 게임아이디   (비밀번호는 여기에 적지 않고, 물어볼 때 넣어요)');
  const file = process.env.DB_FILE || path.join(process.env.DATA_DIR || '/var/lib/draen', 'draen.db'); if (!fs.existsSync(file)) stop('저장 파일을 찾지 못했어요: ' + file);
  /* as root, the files SQLite puts beside the database would belong to root and the server could no longer write */
  if (process.getuid && process.getuid() !== fs.statSync(file).uid) stop('서버 프로그램과 같은 사용자로 실행해 주세요: sudo -u draen node ' + __filename + ' ' + id);
  const { Db, pwOk } = require('../src/db'), db = new Db(file);
  try {
    const a = db.account(id); if (!a) { say(`${id} 라는 게임 계정이 없어요.`); process.exitCode = 1; return; }
    const L = db.chars(id); say(`계정 ${id} · 캐릭터 ${L.length}명${L.length ? ': ' + L.map(c => `${c.nm}(Lv${c.lv})`).join(', ') : ''}`); { const r = db.d.prepare('SELECT created, last_login FROM accounts WHERE id = ?').get(id), D = t => t ? new Date(t).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' }) : '없음'; say(`만든 날: ${D(r.created)} · 마지막으로 로그인된 때: ${D(r.last_login)}`); } say('글자를 쳐도 화면에는 보이지 않아요. 다 쳤으면 Enter 를 눌러 주세요.');
    const p = await ask('새 비밀번호 (영어와 숫자 섞어 6자 이상): '); if (!pwOk(p)) { say('비밀번호는 영어와 숫자를 섞어 6~64자여야 해요. 아무것도 바꾸지 않았어요.'); process.exitCode = 1; return; }
    if (await ask('한 번 더: ') !== p) { say('두 번 친 비밀번호가 서로 달라요. 아무것도 바꾸지 않았어요.'); process.exitCode = 1; return; }
    const audit = db.d.prepare("INSERT INTO audit (t, admin, action, target, before, after, note) VALUES (?, 'server', 'account.password', ?, '', '', ?)");
    const r = await db.setPassword(id, p, () => audit.run(Date.now(), id, '서버에서 게임 계정 비밀번호를 바꿈 · 그 계정의 로그인은 모두 끊김'));
    if (r.err) { say('바꾸지 못했어요: ' + r.err); process.exitCode = 1; return; }
    say('바꿨어요. 이제 새 비밀번호로 로그인하면 돼요. 캐릭터와 아이템은 그대로예요.');
  } finally { db.close(); }
}
main().catch(e => { console.error('바꾸지 못했어요:', e.message); process.exit(1); });
