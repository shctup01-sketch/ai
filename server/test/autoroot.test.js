'use strict';
// Every spell goes by the reuse mark on its slot, in auto battle and out of it alike; auto battle casts none by itself
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const H = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), { page } = require('./page'), { ev } = page(), L = H.split('\n');
const loop = L.findIndex(l => /for \(const e of Object\.keys\(S\.ar\)\.sort/.test(l));

test('the game calls a spell by itself in one place only: the loop that reads the marks', () => { assert.ok(loop > 0);
  const at = []; L.forEach((l, i) => { if (/AUTOQ = 1/.test(l)) at.push(i); }); assert.equal(at.length, 1); assert.ok(at[0] > loop && at[0] - loop < 4);
  assert.doesNotMatch(H, /\bAUTO1\b|\bAUTOD\b|\bauSum\b/); });
test('no mark, no cast; auto battle changes nothing about it', () => { const l = L.slice(loop, loop + 4).join('\n'); assert.match(l, /!S\.ar\[e\]/); assert.doesNotMatch(l, /P\.auto/); });
test('any spell but a lasting one or a mere move can carry the mark', () => { assert.match(ev('arOk.toString()'), /!SKI\[e\]\.pas && SKI\[e\]\.k !== '이동' && known\(e\)/); });
test('the words on the first spells say so', () => { for (const [c, id, job] of [['mage', 's1'], ['archer', 'n_thorn'], ['archer', 'n_root']]) { const d = ev(`SKD.${c}.find(s => s.id === '${id}').d`); assert.match(d, /재사용 표시를 켜 두면/, id); assert.doesNotMatch(d, /저절로/); } });
test('a companion is called only when it is not there, and never beyond the number allowed', () => { const f = ev('sumGone.toString()'); assert.match(f, /!SUM\.some\(q => q\.sum === k\)/); assert.match(f, /sumN\(\) < petCap/); assert.equal(ev("sumGone('n_heal')"), false); });
test('the words the player reads carry no trace of the old setting', () => { assert.doesNotMatch(H, /소환수가 쓰러지면 다시 부르기/); assert.doesNotMatch(H, /자동 사냥 중에는 저절로 쓴다/); });
