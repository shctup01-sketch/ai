'use strict';
// The control room's pages of data: empty at first, then what the records say; who may change what; what gets flagged.
const test = require('node:test');
const assert = require('node:assert');
const http = require('http');
const { Db } = require('../src/db');
const { Api } = require('../src/api');
const { Admin, totp } = require('../src/admin');
const { Stats, dayOf } = require('../src/stats');
const { SkillCfg } = require('../src/skillcfg');
const { Tune } = require('../src/tune');
const { Control, weekStart } = require('../src/control');
const { seeded } = require('./helpers');

async function boot(cfg, aenv) {
  let now = Date.UTC(2026, 11, 23, 3, 10);   // 수요일 12:10 (Asia/Seoul)
  const clock = () => now, db = new Db(':memory:'), stats = new Stats({ db, every: 0, now: clock });
  const adm = new Admin({ db, ipOf: () => '9.9.9.9', env: { ADMIN_ENABLE: '1', ADMIN_BOOTSTRAP: 'boss_one:long-password-1', ...aenv }, now: clock }); await adm.boot;
  const tune = new Tune({ db, now: clock, audit: (...x) => adm.audit(...x) }), skc = new SkillCfg({ db, now: clock, audit: (...x) => adm.audit(...x) }), api = new Api({ cfg: Object.assign({ NO_WHERE: 1, MAX_PLAYERS: 40 }, cfg), db, ipOf: () => '1.2.3.4', stats, tune, skc });
  api.ops.R = seeded(3); api.ops.now = clock; api.weekly.now = clock;
  const ctl = new Control({ cfg: api.cfg, db, admin: adm, stats, tune, skc, weekly: api.weekly, live: cfg && cfg.LIVE_, now: clock, env: {} });
  const srv = http.createServer((req, res) => { if (api.handle(req, res)) return; if (adm.handle(req, res)) return; res.writeHead(404); res.end(); }); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}`;
  const call = async (m, p, body, h) => { const r = await fetch(base + p, { method: m, headers: Object.assign({ 'content-type': 'application/json' }, m === 'GET' ? {} : { 'x-requested-with': 'draen-admin' }, h || {}), body: body ? JSON.stringify(body) : undefined }); return { s: r.status, j: await r.json().catch(() => null), h: r.headers }; };
  const login = async (id, pw) => { adm.tries.clear(); const r = await call('POST', '/admin/api/login', { id, pw, code: totp(adm.q.get.get(id).totp, Math.floor(now / 30000)) }); assert.equal(r.s, 200, JSON.stringify(r.j)); return { cookie: (r.h.get('set-cookie') || '').split(';')[0] }; };
  const own = await login('boss_one', 'long-password-1');
  const tok = (await call('POST', '/api/register', { id: 'hero01', pw: 'abc123' })).j.tok, cid = (await call('POST', '/api/char', { srv: 'draen', ch: 'knight_m', nm: '용사', data: {} }, { authorization: 'Bearer ' + tok })).j.cid;
  const op = (name, a) => call('POST', '/api/op/' + cid, { op: name, a }, { authorization: 'Bearer ' + tok });
  return { base, db, api, adm, stats, tune, ctl, call, login, own, op, cid, tick: ms => { now += ms; }, now: clock, stop: () => { srv.close(); api.close(); stats.close(); db.close(); } };
}

test('every page answers on an empty server; the lights say what is wrong in plain words', async () => {
  const T = await boot();
  try {
    for (const p of ['summary', 'drops', 'bosses', 'economy', 'people', 'alerts', 'settings', 'audit']) { const r = await T.call('GET', '/admin/api/' + p, null, T.own); assert.equal(r.s, 200, p + ' ' + JSON.stringify(r.j)); }
    assert.equal((await T.call('GET', '/admin/api/summary')).s, 401);
    const S = (await T.call('GET', '/admin/api/summary', null, T.own)).j; assert.equal(S.lights.length, 7); assert.equal(S.big.length, 4);
    const L = Object.fromEntries(S.lights.map(l => [l.k, l])); assert.equal(L.pay.s, 2); assert.match(L.pay.say, /시험 결제/); assert.equal(L.alerts.s, 0); assert.equal(L.server.s, 0);
    const D = (await T.call('GET', '/admin/api/drops', null, T.own)).j; assert.equal(D.rows.length, 9); assert.equal(D.week_start, weekStart(T.now())); assert.equal(D.week_end - D.week_start, 7 * 86400e3);
    const R = Object.fromEntries(D.rows.map(r => [r.key, r])); assert.equal(R.day_mob.goal, 56); assert.equal(R.zel_boss.fixed, 1); assert.equal(R.zel_boss.can, 0); assert.equal(R.lux_boss.can, 1); assert.deepEqual(R.lux_boss.one_in, [14, 14]); assert.ok(R.lux_mob.one_in[0] > 50000); assert.equal(R.mr.goal, null); assert.ok(R.mr.one_in[0] >= 500 && R.mr.one_in[1] <= 5000);
    const St = (await T.call('GET', '/admin/api/settings', null, T.own)).j; assert.ok(St.rows.find(r => r.k === 'CASH_TEST').bad); assert.ok(!JSON.stringify(St).match(/password|secret|tok/i));
    const B = (await T.call('GET', '/admin/api/bosses', null, T.own)).j; assert.equal(B.rows.length, 10); assert.deepEqual(B.rows.find(r => r.id === 'draen').hours, [21]);
  } finally { T.stop(); }
  { const T3 = await boot({}, { ADMIN_OTP: '0' }); try { const r = (await T3.call('GET', '/admin/api/settings', null, T3.own)).j.rows.find(x => x.k === 'ADMIN_OTP'); assert.equal(r.v, '꺼짐'); assert.equal(r.bad, 1); } finally { T3.stop(); } }
  const T2 = await boot({ CASH_TEST: '0' }); try { const r = (await T2.call('GET', '/admin/api/settings', null, T2.own)).j.rows.find(x => x.k === 'ADMIN_OTP'); assert.equal(r.v, '켜짐'); assert.equal(r.bad, 0); const S = (await T2.call('GET', '/admin/api/summary', null, T2.own)).j; assert.equal(S.lights.find(l => l.k === 'pay').s, 0); } finally { T2.stop(); }
});

test('only the owner changes drops; the page shows what is scheduled and then active; undo is at once', async () => {
  const T = await boot();
  try {
    await T.call('POST', '/admin/api/admins', { id: 'look_only', pw: 'viewer-password-9', role: 'viewer' }, T.own); const v = await T.login('look_only', 'viewer-password-9');
    assert.equal((await T.call('POST', '/admin/api/drops/override', { key: 'lux_boss', mult: 2, dur: 'week' }, v)).s, 403); assert.equal((await T.call('GET', '/admin/api/drops', null, v)).s, 200);
    let r = await T.call('POST', '/admin/api/drops/override', { key: 'lux_boss', mult: 5, dur: 'week' }, T.own); assert.equal(r.s, 400);
    r = await T.call('POST', '/admin/api/drops/override', { key: 'lux_boss', mult: 2, dur: 'week' }, T.own); assert.equal(r.s, 200); assert.equal(r.j.start_at, Date.UTC(2026, 11, 23, 4));
    let row = (await T.call('GET', '/admin/api/drops', null, T.own)).j.rows.find(x => x.key === 'lux_boss'); assert.equal(row.mult, 1); assert.equal(row.scheduled.mult, 2); assert.deepEqual(row.one_in, [14, 14]);
    T.tick(50 * 60e3); T.ctl.tick(); T.own = await T.login('boss_one', 'long-password-1'); row = (await T.call('GET', '/admin/api/drops', null, T.own)).j.rows.find(x => x.key === 'lux_boss'); assert.equal(row.mult, 2); assert.equal(row.mult_name, '아주 잘 나오게'); assert.deepEqual(row.one_in, [7, 7]); assert.equal(row.active.by, 'boss_one');
    r = await T.call('POST', '/admin/api/drops/revert', { key: 'lux_boss' }, T.own); assert.equal(r.s, 200); row = (await T.call('GET', '/admin/api/drops', null, T.own)).j.rows.find(x => x.key === 'lux_boss'); assert.equal(row.mult, 1); assert.equal(row.active, null);
    for (const h of [0, -3, 'abc', 1000]) assert.equal((await T.call('POST', '/admin/api/drops/event', { mult: 1.5, hours: h }, T.own)).s, 400, 'a bad length is refused, not turned into 48 hours: ' + h);
    r = await T.call('POST', '/admin/api/drops/event', { mult: 1.5, hours: 24 }, T.own); assert.equal(r.s, 200); assert.equal((await T.call('GET', '/admin/api/drops', null, T.own)).j.event.state, 'scheduled');
    r = await T.call('DELETE', '/admin/api/drops/event', null, T.own); assert.equal(r.s, 200); assert.equal((await T.call('GET', '/admin/api/drops', null, T.own)).j.event, null);
    const A = (await T.call('GET', '/admin/api/audit', null, T.own)).j.rows.map(x => x.action); for (const k of ['drop.schedule', 'drop.apply', 'drop.revert', 'event.schedule', 'event.off']) assert.ok(A.includes(k), k);
    // audit rows cannot be changed through the API
    for (const m of ['POST', 'DELETE']) assert.equal((await T.call(m, '/admin/api/audit', {}, T.own)).s, 404);
  } finally { T.stop(); }
});

test('the hourly sum of 루엔 in small steps gives what the sum in one go gives, and never opens more than a hundred saves at once', async () => {
  const T = await boot();
  try { const ins = T.db.d.prepare('INSERT INTO chars (cid, acc, srv, nm, nm_l, ch, lv, data, created, updated) VALUES (?, ?, ?, ?, ?, ?, 1, ?, 1, 1)');
    for (let i = 0; i < 350; i++) ins.run('q' + i, 'hero01', i % 3 ? 'draen' : 'ashveil', 'q' + i, 'q' + i, 'knight_m', JSON.stringify(i % 50 ? { gold: i * 7 } : {}));
    const read = () => T.db.d.prepare('SELECT srv, sum FROM ruen_total ORDER BY srv').all().map(r => [r.srv, r.sum]), all = T.ctl.all, sizes = []; T.ctl.total(T.now()); const one = read(); T.db.d.exec('DELETE FROM ruen_total');
    T.ctl.all = function (q, ...p) { const L = all.call(this, q, ...p); if (/rowid/.test(q)) sizes.push(L.length); return L; };
    T.ctl.totalSoft(T.now()); T.ctl.totalSoft(T.now()); for (let i = 0; T.ctl.summing && i < 100; i++) await new Promise(r => setTimeout(r, 20));
    assert.deepEqual(read(), one); assert.ok(sizes.length === 4 && Math.max(...sizes) === 100, sizes.join());
  } finally { T.stop ? T.stop() : null; }
});

test('what the game did shows up: watched drops against the target, the boss kill, the day\'s 루엔', async () => {
  const T = await boot();
  try {
    const d = JSON.parse(T.db.char(T.cid).data); d.lv = 60; d.gold = 100000; d._sv = d._sv || {}; T.db.saveChar('hero01', T.cid, d);
    const TK = new (require('../src/tickets').Tickets)(); T.api.ops.tickets = TK;   /* a boss is the server's own count: its kill comes with a ticket */
    let r = await T.op('kill', { k: [{ tk: TK.add(T.cid, { t: 'boss_goblin', e: 0, x: 0, z: 0, id: 1 }) }] }); T.api.ops.tickets = null; await T.op('pick', { d: r.j.r.k[0].drops.map(x => x.d) }); await T.op('buy', { id: 'hp1', n: 10 });
    const D = (await T.call('GET', '/admin/api/drops', null, T.own)).j, R = Object.fromEntries(D.rows.map(x => [x.key, x])); assert.equal(R.zel_boss.sofar, 1); assert.equal(R.day_boss.sofar, 1); assert.ok(R.zel_boss.forecast >= 1);
    const B = (await T.call('GET', '/admin/api/bosses', null, T.own)).j.rows.find(x => x.id === 'boss_goblin'); assert.equal(B.kills7, 1); assert.equal(B.last_kill.by, '용사'); assert.ok(B.last_kill.drops.some(x => /강화 주문서/.test(x))); assert.equal(B.state, 'down');
    const late = (await T.call('GET', '/admin/api/bosses', null, T.own)).j.rows.find(x => x.id === 'boss_heart'); assert.equal(late.state, 'late');   // due at 10:00, nobody killed it by 12:10
    const Ec = (await T.call('GET', '/admin/api/economy', null, T.own)).j, today = Ec.days[Ec.days.length - 1]; assert.equal(today.day, dayOf(T.now())); assert.ok(today.in > 0); assert.ok(today.out > 0); assert.ok(today.kinds['사냥'] > 0); assert.ok(today.kinds['상점에서 사기'] < 0);
    T.ctl.total(T.now()); T.tick(86400e3); const d2 = JSON.parse(T.db.char(T.cid).data); d2.gold = d2.gold * 2; T.db.saveChar('hero01', T.cid, d2); T.ctl.total(T.now()); T.own = await T.login('boss_one', 'long-password-1');
    const Ec2 = (await T.call('GET', '/admin/api/economy', null, T.own)).j; assert.ok(Ec2.growth7 > 0.9); assert.equal((await T.call('GET', '/admin/api/summary', null, T.own)).j.lights.find(l => l.k === 'economy').s, 2);
    const P = (await T.call('GET', '/admin/api/people', null, T.own)).j; assert.equal(P.accounts, 1); assert.equal(P.levels[4], 1); assert.equal(P.classes.knight, 1); assert.equal(P.cap, 40);
  } finally { T.stop(); }
});

test('the ten-minute look: long sessions, one address with many characters, a species hunted far more than usual, big hand-overs', async () => {
  const T = await boot();
  try {
    const t = T.now(), S = T.stats; S.sessStart('longone', 'draen', '10.0.0.1', t - 13 * 3600e3);   // still in after 13 hours
    S.sessStart('shortone', 'draen', '10.0.0.2', t - 3 * 3600e3);
    for (let i = 0; i < 6; i++) S.sessStart('farm' + i, 'draen', '10.9.9.9', t - 60e3);
    const day = dayOf(t), q = T.db.d.prepare('INSERT INTO kills_day (day, srv, mob, n) VALUES (?, ?, ?, ?)'); for (let i = 1; i <= 7; i++) q.run(day - i, 'draen', 'w18', 300); q.run(day, 'draen', 'w18', 2000); q.run(day, 'draen', 'w17', 600); for (let i = 1; i <= 7; i++) q.run(day - i, 'draen', 'w17', 500);
    S.trade('draen', 'gold', 1, 9000000, 'trade', 'someone', T.cid, t - 60e3);
    T.ctl.scan(t); const A = (await T.call('GET', '/admin/api/alerts', null, T.own)).j.rows, K = k => A.filter(a => a.kind === k);
    assert.equal(K('macro').length, 1); assert.equal(K('macro')[0].target, 'longone'); assert.equal(K('same_ip').length, 1); assert.ok(!/10\.9/.test(JSON.stringify(A))); assert.match(K('same_ip')[0].detail, /6개/);
    assert.equal(K('mob_rush').length, 1); assert.match(K('mob_rush')[0].detail, /해골 광부/); assert.equal(K('big_trade').length, 1); assert.equal(K('big_trade')[0].sev, 2);
    assert.equal((await T.call('GET', '/admin/api/summary', null, T.own)).j.lights.find(l => l.k === 'alerts').s, 2);
    T.ctl.scan(t + 600e3); assert.equal((await T.call('GET', '/admin/api/alerts', null, T.own)).j.rows.length, A.length);   // the same things are not listed twice
    let r = await T.call('POST', '/admin/api/alerts/state', { n: K('macro')[0].n, state: 'done', memo: '확인함 <b>' }, T.own); assert.equal(r.s, 200);
    const done = (await T.call('GET', '/admin/api/alerts', null, T.own)).j.rows.find(a => a.kind === 'macro'); assert.equal(done.state, 'done'); assert.equal(done.memo, '확인함 b');
    assert.equal((await T.call('POST', '/admin/api/alerts/state', { n: 999, state: 'done' }, T.own)).s, 400);
    // the memo can be rewritten; what it said before stays in the history
    const mn = K('macro')[0].n, rows = async () => (await T.call('GET', '/admin/api/alerts', null, T.own)).j.rows, one = async n => (await rows()).find(x => x.n === n);
    assert.equal((await T.call('POST', '/admin/api/alerts/state', { n: mn, state: 'done', memo: '다시 봤음' }, T.own)).s, 200);
    let m = await one(mn); assert.equal(m.memo, '다시 봤음'); assert.deepEqual(m.hist.map(h => h.memo), ['다시 봤음', '확인함 b']); assert.equal(m.hist[0].admin, 'boss_one');
    // closed, and seen again ten minutes later: stays closed. Seen again an hour later: open again, with the memo and its history kept
    T.ctl.raise(t + 1200e3, 'macro', 'longone', '또 보임', 1); assert.equal((await one(mn)).state, 'done');
    const tc = (await one(mn)).done_at; T.ctl.raise(tc + 3601e3, 'macro', 'longone', '한 시간 뒤 또 보임', 1); m = await one(mn); assert.equal(m.state, 'new'); assert.equal(m.memo, '다시 봤음'); assert.match(m.hist[0].memo, /다시 열림/); assert.equal((await rows()).filter(x => x.kind === 'macro').length, 1);
    // closed and at once worse than when it was closed: open again; one that is being watched goes back to new when it gets worse
    await T.call('POST', '/admin/api/alerts/state', { n: mn, state: 'done' }, T.own); T.ctl.raise(tc + 3700e3, 'macro', 'longone', '더 심함', 2); m = await one(mn); assert.equal(m.state, 'new'); assert.equal(m.sev, 2);
    const sn = K('same_ip')[0].n; await T.call('POST', '/admin/api/alerts/state', { n: sn, state: 'watch' }, T.own); T.ctl.raise(tc + 3700e3, 'same_ip', K('same_ip')[0].target, '같은 정도', 1); assert.equal((await one(sn)).state, 'watch');
    T.ctl.raise(tc + 3700e3, 'same_ip', K('same_ip')[0].target, '더 많아짐', 2); assert.equal((await one(sn)).state, 'new');
  } finally { T.stop(); }
});

test('the screen itself: served from /admin/ with no inline script, nothing outside the folder, and no link to it from the game', async () => {
  const T = await boot();
  try {
    const get = async p => { const r = await fetch(T.base + p); return { s: r.status, h: r.headers, t: await r.text() }; };
    const page = await get('/admin/'); assert.equal(page.s, 200); assert.match(page.h.get('content-security-policy'), /default-src 'self'/); assert.match(page.h.get('x-robots-tag') || '', /noindex/);
    assert.ok(!/<script(?![^>]*\bsrc=)[^>]*>/.test(page.t), 'no inline script'); assert.ok(!/\son[a-z]+=/.test(page.t), 'no inline handlers'); assert.ok(!/https?:\/\//.test(page.t), 'nothing loaded from elsewhere');
    for (const f of ['app.js', 'app.css']) assert.equal((await get('/admin/' + f)).s, 200, f);
    for (const f of ['..%2Fsrc%2Fadmin.js', 'nope.js', 'app.js.map']) assert.equal((await get('/admin/' + f)).s, 404, f);
    const fs = require('fs'), path = require('path'); assert.ok(!/\/admin\b/.test(fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8')), 'the game does not mention the control room');
  } finally { T.stop(); }
});

test('skills: anyone signed in sees the list, only the owner changes it, the game is told the result without any chance', async () => {
  const T = await boot();
  try {
    await T.call('POST', '/admin/api/admins', { id: 'look_only', pw: 'viewer-password-9', role: 'viewer' }, T.own); const v = await T.login('look_only', 'viewer-password-9');
    assert.equal((await T.call('GET', '/admin/api/skills')).s, 401);
    let r = await T.call('GET', '/admin/api/skills', null, v); assert.equal(r.s, 200); assert.equal(r.j.grades.length, 5); assert.ok(r.j.skills.length >= 50);
    assert.equal((await T.call('POST', '/admin/api/skills/set', { key: 'knight:k_def', grade: 3, shop: 1, price: 900000 }, v)).s, 403);
    assert.equal((await T.call('POST', '/admin/api/skills/set', { key: 'knight:k_def', grade: 8 }, T.own)).s, 400);
    r = await T.call('POST', '/admin/api/skills/set', { key: 'knight:k_def', grade: 3, shop: 1, price: 900000 }, T.own); assert.equal(r.s, 200);
    r = await T.call('GET', '/admin/api/skills', null, v); const k = r.j.skills.find(x => x.key === 'knight:k_def'); assert.deepEqual([k.grade, k.shop, k.price, k.changed.by], [3, 1, 900000, 'boss_one']);
    r = await T.call('GET', '/admin/api/audit', null, T.own); assert.ok(r.j.rows.some(x => x.action === 'skill.set' && x.admin === 'boss_one'));
    await T.call('POST', '/api/register', { id: 'skplayer', pw: 'player-pass-1' }); const tok = (await T.call('POST', '/api/login', { id: 'skplayer', pw: 'player-pass-1' })).j.tok;
    const me = await T.call('GET', '/api/me', null, { authorization: 'Bearer ' + tok }); assert.deepEqual(me.j.skc, { 'knight:k_def': [3, 'shop', 900000] });
    r = await T.call('POST', '/admin/api/skills/reset', { key: 'knight:k_def' }, T.own); assert.equal(r.s, 200);
    assert.deepEqual((await T.call('GET', '/api/me', null, { authorization: 'Bearer ' + tok })).j.skc, {});
  } finally { await T.stop(); }
});

test('the HP count: everyone signed in sees it, only the owner switches it, at once and written down', async () => {
  const { Vital } = require('../src/vital'), L = { all: new Set() }; L.vt = new Vital(L); const T = await boot({ LIVE_: L });
  try {
    await T.call('POST', '/admin/api/admins', { id: 'look_only', pw: 'viewer-password-9', role: 'viewer' }, T.own); const v = await T.login('look_only', 'viewer-password-9');
    assert.equal((await T.call('GET', '/admin/api/hpcount')).s, 401); let r = await T.call('GET', '/admin/api/hpcount', null, v); assert.equal(r.s, 200); assert.equal(r.j.on, 0); assert.deepEqual(r.j.rows, []); assert.equal(r.j.days, 7);
    assert.equal((await T.call('POST', '/admin/api/hpcount', { on: 1 }, v)).s, 403); assert.equal(L.vt.on, 0); assert.equal((await T.call('POST', '/admin/api/hpcount', { on: 'yes' }, T.own)).s, 400);
    L.vt.note({ clsS: 'mage' }, 'max', 12, 0); T.ctl.tick(); r = await T.call('POST', '/admin/api/hpcount', { on: 1 }, T.own); assert.equal(r.s, 200); assert.equal(r.j.on, 1); assert.equal(L.vt.on, 1); assert.equal(r.j.rows[0].cls, 'mage');
    r = await T.call('GET', '/admin/api/audit', null, T.own); assert.ok(r.j.rows.some(x => x.action === 'hp.count' && x.admin === 'boss_one')); r = await T.call('POST', '/admin/api/hpcount', { on: 0 }, T.own); assert.equal(L.vt.on, 0);
  } finally { await T.stop(); }
  const T2 = await boot(); try { assert.equal((await T2.call('GET', '/admin/api/hpcount', null, T2.own)).j.off, 1); } finally { await T2.stop(); }
});
