'use strict';
// 함께 켜는 화톳불: 마을 북쪽 성문 안의 꺼진 화톳불에 모두가 루엔을 보탠다. 목표만큼 모이면 켜지고, 켜진 동안 하르벤 들길과 묘지 어귀의 길가 화로가 더 켜지고 밤이 조금 밝다.
//   bfsee        { got, goal, step, day, mine, l }   mine: 오늘 내가 보탠 것, l: 꺼질 때까지 남은 ms (꺼져 있으면 0)
//   bfgive {c}   한 번 값을 보탠다. c: 화면에 적힌 값 (지금 값과 다르면 아무 일도 없다)
// 켜진 불은 다음 날 아침 6시(Asia/Seoul)에 꺼지고 모은 것은 0이 된다. 못 채운 날의 것은 그대로 이어진다. 한 사람의 하루 몫은 계정으로 세고, 자정에 새로 센다.
// 모은 것과 켜진 때는 서버마다 한 줄로 남는다 (bonfire). 값은 운영실(ruen.js)에서 바꾼다.
const { GD, int } = require('./econ'), { RUEN } = require('./ruen');
const KST = 9 * 3600e3, DAY = 86400e3, BONF = GD.BONF || { p: [0, 0], on: 0 }, R = 6, dayNo = t => Math.floor((t + KST) / DAY), out = t => (dayNo(t) + 1) * DAY - KST + 6 * 3600e3;

class Bonfire {
  // say(srv, m): told to everyone there
  constructor({ db, now, say } = {}) { this.now = now || Date.now; this.say = say || (() => {}); this.box = new Set(); const d = db.d; d.exec('CREATE TABLE IF NOT EXISTS bonfire (srv TEXT PRIMARY KEY, got INTEGER NOT NULL DEFAULT 0, lit INTEGER NOT NULL DEFAULT 0); CREATE TABLE IF NOT EXISTS bonfire_day (day INTEGER NOT NULL, srv TEXT NOT NULL, acc TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, srv, acc));');
    const q = s => d.prepare(s); this.q = { get: q('SELECT got, lit FROM bonfire WHERE srv = ?'), put: q('INSERT INTO bonfire (srv, got, lit) VALUES (?, ?, ?) ON CONFLICT (srv) DO UPDATE SET got = excluded.got, lit = excluded.lit'), mine: q('SELECT n FROM bonfire_day WHERE day = ? AND srv = ? AND acc = ?'), add: q('INSERT INTO bonfire_day (day, srv, acc, n) VALUES (?, ?, ?, ?) ON CONFLICT (day, srv, acc) DO UPDATE SET n = n + excluded.n'), old: q('DELETE FROM bonfire_day WHERE day < ?') }; }
  // lit: until when (ms), 0 when it is out. One that has burnt out begins again at nothing
  at(srv) { const r = this.q.get.get(srv), t = this.now(), lit = r ? Number(r.lit) : 0; return lit && lit <= t ? { got: 0, lit: 0 } : { got: r ? Number(r.got) : 0, lit }; }
  mine(srv, acc) { const r = this.q.mine.get(dayNo(this.now()), srv, acc); return r ? Number(r.n) : 0; }
  pub(srv, acc) { const o = this.at(srv); return { got: o.got, goal: RUEN.goal, step: RUEN.step, day: RUEN.day, mine: this.mine(srv, acc), l: o.lit ? o.lit - this.now() : 0 }; }
  // what whoever comes in is told (null: it is out)
  msg(srv, on) { const o = this.at(srv); return o.lit ? { t: 'bf', l: o.lit - this.now(), ...(on ? { on: 1 } : {}) } : null; }
  op_bfsee(d, a, ctx) { return { r: this.pub(ctx.srv, ctx.acc) }; }
  op_bfgive(d, a, ctx) { const q = ctx.pos, c = RUEN.step, o = this.at(ctx.srv); if (!BONF.on || ctx.down || !q || Math.hypot(q[0] - BONF.p[0], q[1] - BONF.p[1]) > R) return { err: 'bf_far' }; if (o.lit) return { err: 'bf_lit' };
    if (int(a.c) !== c) return { err: 'price', c }; if (this.mine(ctx.srv, ctx.acc) + c > RUEN.day) return { err: 'bf_day' }; if (int(d.gold) < c) return { err: 'gold' };
    d.gold = int(d.gold) - c; const got = o.got + c, t = this.now(), lit = got >= RUEN.goal ? out(t) : 0; this.q.put.run(ctx.srv, got, lit); this.q.add.run(dayNo(t), ctx.srv, ctx.acc, c); if (lit) { this.q.old.run(dayNo(t) - 7); this.box.add(ctx.srv); } return { r: this.pub(ctx.srv, ctx.acc) }; }
  // once what was given is kept: everyone hears that it burns
  tell() { for (const s of this.box) { const m = this.msg(s, 1); if (m) this.say(s, m); } this.box.clear(); }
}
module.exports = { Bonfire, BONF, out };
