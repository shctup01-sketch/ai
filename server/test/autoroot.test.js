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
test('the mark spends no spell on a target beyond its reach, and a mage standing off from its target still reaches it', () => {
  const far = (id, d, r = 0.4) => ev(`(P.x = 10, P.z = 20, arFar('${id}', { x: 10 + ${d}, z: 20, r: ${r} }))`);
  for (const [id, near, off] of [['m_pillar', 13.4, 14], ['m_tornado', 14, 15], ['m_hole', 14, 15], ['m_meteor', 14, 15], ['m_prison', 5, 6], ['m_blizzard', 18, 19], ['a_pierce', 12, 13]]) { assert.equal(far(id, near), false, id); assert.equal(far(id, off), true, id); }
  assert.equal(far('m_judge', 19), false, 'the others look at the distance themselves');
  assert.equal(ev('CSTR.m_prison'), ev('PRR')); assert.match(L.slice(loop, loop + 4).join('\n'), /!T \|\| ZN\.safe \|\| arFar\(e, T\)/);
  for (const [r, want] of [[0.3, 11.8], [0.4, 11.9], [1, 12.5]]) assert.equal(far('m_pillar', want, r), false, 'where the walk to a target ends (range 12 + its size - 0.5)');
  ev("mobs.push({ kind: 'wolf', state: 'chase', x: 12, z: 20, r: 0.4, hp: 1 })"); assert.equal(far('m_prison', 12), false, 'one that came close will do'); ev('mobs.pop()'); });
test('the pillar of fire comes down no farther than 12 m, on the way to a target a step beyond', () => { const H1 = H.slice(H.indexOf("case 'm_pillar': { const ma = mouseAt(12)")).slice(0, 700), f = H1.slice(H1.indexOf('d = T ?'), H1.indexOf('; if (idle('));
  const at = (d, id) => ev(`(() => { P.x = 10; P.z = 20; const T = { x: 10 + ${d}, z: 20 }, ma = null, dx = 0, dz = 1, ${f.replace(/\/\*[^]*?\*\//g, '')}; return [x, z]; })()`);
  assert.deepEqual([...at(6)], [16, 20]); assert.deepEqual([...at(12)], [22, 20]); const p = at(13.2); assert.ok(Math.abs(p[0] - 22) < 1e-9 && 23.2 - p[0] < 1.8); assert.deepEqual([...at(15)], [10, 25]); });
