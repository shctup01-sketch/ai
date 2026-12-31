'use strict';
// Auto battle casts by itself only what stands in for a class's plain blow; the druid's root spike goes by the reuse mark on its slot, in auto battle and out of it
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const H = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), { page } = require('./page'), { ev } = page();

test('of the druid\'s spells only the thorn is cast without a mark', () => { assert.equal(ev('AUTOD.join()'), 'n_thorn');
  const a = H.split('\n').filter(l => /of AUTOD\)/.test(l)); assert.equal(a.length, 1); assert.doesNotMatch(a[0], /n_root/); });
test('the root spike can carry the mark, and the loop that reads the marks casts it', () => { const s = ev("JSON.stringify(SKD.archer.find(s => s.id === 'n_root'))"), q = JSON.parse(s); assert.ok(!q.pas && q.k !== '이동' && !q.sb, 'a spell the reuse mark may stand on');
  const l = H.split('\n').find(l => /for \(const e of Object\.keys\(S\.ar\)\.sort/.test(l)); assert.ok(l && /!S\.ar\[e\]/.test(l), 'no mark, no cast'); });
test('the words on both spells say so', () => { const d = id => ev(`SKD.archer.find(s => s.id === '${id}').d`); assert.match(d('n_thorn'), /자동 사냥 중에는 저절로 쓴다/); assert.doesNotMatch(d('n_root'), /저절로/); assert.match(d('n_root'), /재사용 표시를 켜/); });
