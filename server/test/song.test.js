'use strict';
// 백과사전의 음악 (src/song.js, rpg/codex.js): every piece is there, and how often it was listened to
const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path');
const { Song, SONGS, AGAIN } = require('../src/song'), { Db } = require('../src/db');
const R = path.join(__dirname, '../../rpg'), C = fs.readFileSync(path.join(R, 'codex.js'), 'utf8').replace(/\r\n/g, '\n'), i0 = C.indexOf('const SONG = ['), L = new Function(C.slice(i0, C.indexOf(']];', i0) + 3) + 'return SONG;')();
test('the book shows every piece of the game, each with its own name, its picture and its words', () => {
  const F = fs.readdirSync(path.join(R, 'snd/bgm')).filter(f => f.endsWith('.mp3')).map(f => f.slice(0, -4)).sort(); assert.deepEqual(L.map(s => s[0]).sort(), F); assert.deepEqual(SONGS.slice().sort(), F);
  assert.equal(new Set(L.map(s => s[1])).size, L.length); for (const s of L) { assert.ok(fs.existsSync(path.join(R, 'codex', s[4] + '.webp')), s[4]); assert.ok(s[1] && s[2] && s[6].length > 10 && s[5] > 60, s[0]); } });
test('one listening is one more; the same account and piece again only after ten minutes', () => {
  const db = new Db(':memory:'); let t = 1e6; const s = new Song({ db, now: () => t }), play = (id, acc) => s.op_bgplay({}, { id }, { acc });
  assert.deepEqual(s.op_bgsee().r.n, {}); assert.equal(play('dungeon', 'a').r.n.dungeon, 1); assert.equal(play('dungeon', 'a').r.n.dungeon, 1); assert.equal(play('dungeon', 'b').r.n.dungeon, 2); assert.equal(play('field', 'a').r.n.field, 1);
  t += AGAIN; assert.equal(play('dungeon', 'a').r.n.dungeon, 3); assert.equal(play('nothing', 'a').err, 'bad_op'); assert.equal(play('__proto__', 'a').err, 'bad_op'); assert.deepEqual({ ...new Song({ db }).op_bgsee().r.n }, { dungeon: 3, field: 1 }); });
test('the floors under the ground have their own piece, and the pieces carry no name of a person', () => {
  const S = fs.readFileSync(path.join(R, 'index.html'), 'utf8'), A = fs.readFileSync(path.join(R, 'audio.js'), 'utf8'); assert.ok(S.includes("Q.k === 4 ? 'dungeon'")); assert.ok(A.includes("m === 'dungeon' ? 'dungeon'")); assert.ok(/\^cx\[tcsgj\]/.test(S));
  for (const f of ['dungeon', 'field', 'battle']) { const b = fs.readFileSync(path.join(R, 'snd/bgm', f + '.mp3')); assert.ok(!b.includes('TPE1') && !b.includes('APIC'), f); assert.ok(b.length < 7e6); } });
