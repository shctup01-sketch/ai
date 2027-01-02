'use strict';
// 백과사전의 아이템 칸: 비어 있으면 한 번 채우고, 오너가 정한 목록은 건드리지 않으며, 비운 뒤에 다시 채우지 않는다
const test = require('node:test'), assert = require('node:assert');
const { Db } = require('../src/db'), { ownAll } = require('../src/ownall'), { Align } = require('../src/align'), { codexFill, FIRST } = require('../src/codexfill'), { IT } = require('../src/econ');
const boot = db => { db = db || new Db(':memory:'); const own = ownAll({ db, audit() { } }); new Align({ db, own }).run(); return { db, own, fill: () => codexFill({ db, own, now: () => 5 }), l: () => own.pub().codex }; };
test('an empty leaf is filled once, with things of the game and each of them once', () => { const t = boot(); assert.deepEqual(t.l(), []); assert.equal(t.fill(), FIRST.length); assert.deepEqual(t.l(), FIRST); assert.equal(new Set(FIRST).size, FIRST.length); assert.ok(FIRST.every(i => IT[i] && IT[i].n)); assert.equal(t.fill(), 0);
  const u = boot(t.db); assert.equal(u.fill(), 0); assert.deepEqual(u.l(), FIRST); });
test('what the owner takes off afterwards stays off, over a restart too', () => { const t = boot(); t.fill(); assert.ok(t.own.set('codex', [{ key: 'items', v: { l: [] } }], 'boss').ok); const u = boot(t.db); assert.equal(u.fill(), 0); assert.deepEqual(u.l(), []); });
test('a list the owner has made is left as it is', () => { const t = boot(); t.own.set('codex', [{ key: 'items', v: { l: ['hp1', 'sw_app'] } }], 'boss'); assert.equal(t.fill(), 0); assert.deepEqual(t.l(), ['hp1', 'sw_app']); });
test('refused or broken off: nothing is marked, and the next start tries again', () => { const t = boot(), set = t.own.set; t.own.set = () => ({ err: 'refused' }); assert.equal(t.fill(), 0); t.own.set = set; assert.deepEqual(t.l(), []); assert.equal(t.fill(), FIRST.length); });
