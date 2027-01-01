'use strict';
// 직접 지정: 게임에 적힌 처음 값 위에 오너가 정한 값을 얹는다. 운영실의 여러 화면(장비 드랍 · 상점 값 …)이 함께 쓰는 바탕이다.
//   종류(kind)마다 모듈이 하나 있다 (owndrop.js · ownshop.js). 모듈이 하는 일:
//     name                 화면과 기록에 적는 이름
//     has(key)             그런 것이 게임에 있나
//     def(key)             처음 값 (게임에 적힌 값)
//     norm(key, v)         보낸 값을 바른 꼴로, 틀리면 null
//     check(next)          바꾼 뒤의 모습을 보고 { err: [], warn: [] } (글로). next(key) = 그때의 값
//     apply(map)           정한 값 모두를 게임의 표에 얹는다 (늘 처음 값에서 시작한다)
//     say(key, v)          기록에 적을 한 줄
//     pub()                게임 화면에 보낼 것
//     up(key, v, def)      (있으면) 예전 꼴로 저장된 줄을 지금 꼴로 고친다
//     parts(key)           (있으면) 한 줄이 여러 줄로 나뉘었으면 새 key들, 아니면 null
//     ext(key, v, by)      (있으면) 다른 곳이 맡은 값은 거기에 넣고, 여기에 남길 것만 돌려준다 (null: 남길 것 없음)
// 바꾼 것만 저장한다. 바로 적용되고, 다시 켜도 남고, 한 번에 한 줄씩 audit에 남는다. 정한 뒤에 게임의 처음 값이 달라지면 정한 값이 앞서고, 화면에 알린다(moved).
const { randomInt } = require('crypto');
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b), MAXN = 2000;

class Owner {
  // audit(admin, action, target, before, after, note)
  constructor({ db, now, audit } = {}) { this.now = now || Date.now; this.audit = audit || (() => {}); this.K = Object.create(null); this.m = Object.create(null); this.rev = 1 + randomInt(2 ** 40); this.onChange = null; this.q = null;
    if (db && db.d) { const d = this.d = db.d; d.exec('CREATE TABLE IF NOT EXISTS owner_val (kind TEXT NOT NULL, key TEXT NOT NULL, val TEXT NOT NULL, def TEXT NOT NULL, by TEXT NOT NULL, at INTEGER NOT NULL, PRIMARY KEY (kind, key))');
      const q = s => d.prepare(s); this.q = { all: q('SELECT * FROM owner_val WHERE kind = ?'), put: q('INSERT INTO owner_val (kind, key, val, def, by, at) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (kind, key) DO UPDATE SET val = excluded.val, def = excluded.def, by = excluded.by, at = excluded.at'), del: q('DELETE FROM owner_val WHERE kind = ? AND key = ?') }; } }
  add(kind, K) { this.K[kind] = K; const m = this.m[kind] = new Map();
    if (this.q) for (const r of this.q.all.all(kind)) { let v, d; try { v = JSON.parse(r.val); d = JSON.parse(r.def); } catch (e) { continue; } if (K.up) { const own = !same(v, d); K.up(r.key, v, d); if (own && same(K.norm(r.key, v, 1), d)) continue; }   /* what was changed is no more: nothing is left of it */ m.set(r.key, { v, def: d, by: r.by, at: r.at }); }
    if (K.parts) for (const [k, r] of [...m]) { const L = K.parts(k); if (!L) continue; const put = L.filter(x => !m.has(x)); m.delete(k); for (const x of put) m.set(x, r);
      if (this.q) this.tx(() => { for (const x of put) this.q.put.run(kind, x, JSON.stringify(r.v), JSON.stringify(r.def), r.by, r.at); this.q.del.run(kind, k); }); }
    K.own = this; K.apply(this.live(kind)); return this; }
  tx(f) { if (!this.d) return f(); this.d.exec('BEGIN'); try { f(); this.d.exec('COMMIT'); } catch (e) { this.d.exec('ROLLBACK'); throw e; } }
  // what counts now: the kept values whose thing is still in the game and whose form is still right
  live(kind) { const K = this.K[kind], o = new Map(); for (const [k, r] of this.m[kind]) if (K.has(k)) { const v = K.norm(k, r.v, 1); if (v) o.set(k, v); } return o; }
  cur(kind, key) { const K = this.K[kind], r = this.m[kind].get(key), v = r && K.norm(key, r.v, 1), d = K.def(key); return K.join ? K.join(key, v || null) : v || d; }
  // what a list of wishes would do, without doing it. list: [{ key, v }] (v null: back to the first value)
  // own: a list made here, of whatever length
  plan(kind, list, own) { const K = this.K[kind]; if (!K || !Array.isArray(list) || !list.length || !own && list.length > MAXN) return { bad: 1 };
    const N = new Map(), ch = []; for (const w of list) { if (!w || typeof w.key !== 'string' || !K.has(w.key)) return { bad: 1 }; const v = w.v == null ? K.def(w.key) : K.norm(w.key, w.v); if (!v) return { bad: 1, key: w.key }; N.set(w.key, { v, back: w.v == null }); }
    for (const [key, n] of N) { const was = this.cur(kind, key), has = this.m[kind].has(key); if (!same(was, n.v) || (n.back ? has : !has && K.auto && K.auto(key))) ch.push({ key, was, v: n.v, back: n.back }); }
    const c = K.check(k => N.has(k) ? N.get(k).v : this.cur(kind, k), ch); return { ch, err: c.err || [], warn: c.warn || [] }; }
  // rev: what the screen had seen (a number that begins anywhere, so that one from before a restart fits nothing). Somebody changed something since: it has to look again
  set(kind, list, by, rev, own) { if (rev !== undefined && Number(rev) !== this.rev) return { err: 'stale' }; const K = this.K[kind], P = this.plan(kind, list, own); if (P.bad) return { err: 'bad_input', key: P.key }; if (P.err.length) return { err: 'refused', why: P.err.slice(0, 20) }; if (!P.ch.length) return { ok: 1, n: 0, rev: this.rev };
    const t = this.now(), m = this.m[kind];
    const todo = []; for (const c of P.ch) { const keep = K.ext ? K.ext(c.key, c.v, by, c.back) : c.v, def = K.def(c.key); todo.push([c.key, !keep || c.back || same(keep, def) && !(K.auto && K.auto(c.key)) ? null : keep, def]); }
    this.tx(() => { for (const [key, v, def] of todo) if (this.q) v ? this.q.put.run(kind, key, JSON.stringify(v), JSON.stringify(def), by, t) : this.q.del.run(kind, key); });
    for (const [key, v, def] of todo) if (v) m.set(key, { v, def, by, at: t }); else m.delete(key);
    this.audit(by, 'own.' + kind, P.ch.length === 1 ? P.ch[0].key : P.ch.length + '줄', P.ch.map(c => [c.key, c.was]), P.ch.map(c => [c.key, c.v]), P.ch.slice(0, 6).map(c => K.say(c.key, c.v) + (same(c.was, c.v) ? '' : ` (전에는 ${K.val(c.key, c.was)})`) + (c.back ? ', 처음 값으로' : '')).join(' / ') + (P.ch.length > 6 ? ` … 모두 ${P.ch.length}줄` : ''));
    this.fire(kind); return { ok: 1, n: P.ch.length, rev: this.rev }; }
  // the first value changed under a kept one: the owner's stays, and is no longer pointed at
  seen(kind, keys, by) { const K = this.K[kind], m = K && this.m[kind]; if (!m || !Array.isArray(keys)) return { err: 'bad_input' }; let n = 0;
    for (const k of keys.slice(0, MAXN)) { const r = typeof k === 'string' && m.get(k); if (!r || !K.has(k)) continue; r.def = K.def(k); if (this.q) this.q.put.run(kind, k, JSON.stringify(r.v), JSON.stringify(r.def), r.by, r.at); n++; }
    if (n) this.audit(by, 'own.keep', kind, '', keys.slice(0, 50), `${K.name} · 처음 값이 바뀐 ${n}줄을 정한 값 그대로 두기로 함`); return { ok: 1, n }; }
  // everything of these kinds back to the first values
  resetAll(kinds, by, rev) { if (rev !== undefined && Number(rev) !== this.rev) return { err: 'stale' }; let n = 0; for (const kind of kinds) { if (!this.K[kind]) return { err: 'bad_input' }; } for (const kind of kinds) { const L = this.changed(kind).filter(c => !c.gone).map(c => ({ key: c.key, v: null }));
      if (L.length) { const r = this.set(kind, L, by, undefined, 1); if (r.err) return r; n += r.n; }
      const gone = [...this.m[kind]].filter(([k]) => !this.K[kind].has(k)); for (const [k] of gone) { this.m[kind].delete(k); if (this.q) this.q.del.run(kind, k); }   /* of things no longer in the game */
      if (gone.length) { n += gone.length; this.rev++; this.audit(by, 'own.' + kind, gone.length + '줄', gone.map(([k, r]) => [k, r.v]), '', `${this.K[kind].name} · 게임에 없는 ${gone.length}줄을 지움`); } } return { ok: 1, n, rev: this.rev }; }
  fire(kind) { this.K[kind].apply(this.live(kind)); this.rev++; if (this.onChange) this.onChange(this.pub()); }
  // the tables were written anew by somebody else (skillcfg.js): ours go on top again
  again() { for (const k in this.K) this.K[k].apply(this.live(k)); this.rev++; if (this.onChange) this.onChange(this.pub()); }
  // ---- the list of what is not as the game shipped it
  changed(kind) { const K = this.K[kind], L = []; for (const [key, r] of this.m[kind]) { const gone = !K.has(key); L.push({ kind, key, gone: gone ? 1 : 0, say: gone ? key : K.say(key, this.cur(kind, key)), def: gone ? '' : K.first ? K.first(key, this.cur(kind, key)) : K.say(key, K.def(key)), moved: !gone && !K.still && !same(r.def, K.def(key)) ? 1 : 0, by: r.by, at: r.at }); }
    if (K.more) for (const x of K.more()) if (!this.m[kind].has(x.key)) L.push(Object.assign({ kind, gone: 0, moved: 0, say: K.say(x.key, this.cur(kind, x.key)), def: K.say(x.key, K.def(x.key)) }, x)); return L; }
  list() { const o = []; for (const k in this.K) o.push(...this.changed(k)); return { rev: this.rev, kinds: Object.fromEntries(Object.keys(this.K).map(k => [k, this.K[k].name])), rows: o.sort((a, b) => b.at - a.at) }; }
  pub() { const o = { r: this.rev }; for (const k in this.K) o[k] = this.K[k].pub(); return o; }
}
module.exports = { Owner, same };
