'use strict';
// The copy a server makes of its saves the first time it starts on a new map: once, whole, told to the control room, and never in the way of the start.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), os = require('os'), path = require('path'), { DatabaseSync } = require('node:sqlite');
const { Db } = require('../src/db'), Copy = require('../src/mapcopy'), { Control } = require('../src/control');
const silent = f => { const a = console.log, b = console.error; console.log = console.error = () => {}; try { return f(); } finally { console.log = a; console.error = b; } };
const row = mapcopy => Control.prototype.settings.call({ cfg: {}, env: {}, admin: {}, mapcopy }).rows.find(r => r.k === 'MAPCOPY');

test('one copy at the first start on a new map, as many characters in it, and none at the next start', () => {
  const D = fs.mkdtempSync(path.join(os.tmpdir(), 'mapcopy-')), db = new Db(path.join(D, 'draen.db')); try {
    const n = db.d.prepare('SELECT COUNT(*) n FROM chars').get().n, r = silent(() => Copy.run(db, 1, 1000)); assert.equal(r.ok, 1, r.err); assert.equal(r.chars, n);
    const L = fs.readdirSync(path.join(D, 'backup')); assert.deepEqual(L, [r.file]); assert.match(L[0], /^before-map1-/); const c = new DatabaseSync(path.join(D, 'backup', L[0]), { readOnly: true }); assert.equal(c.prepare('SELECT COUNT(*) n FROM chars').get().n, n); c.close();
    const again = silent(() => Copy.run(db, 1, 9000)); assert.equal(again.t, 1000); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 1); assert.equal(row(again).bad, 0); assert.match(row(again).v, /복사함/);
    assert.equal(silent(() => Copy.run(db, 2, 9000)).ok, 1); assert.equal(fs.readdirSync(path.join(D, 'backup')).length, 2); assert.equal(Copy.run(db, 0), null); assert.equal(row(null), undefined);
  } finally { db.close(); fs.rmSync(D, { recursive: true, force: true }); }
});

test('where no copy can be made the server goes on, the control room says so in red, and the next start tries again', () => {
  const D = fs.mkdtempSync(path.join(os.tmpdir(), 'mapcopy-')), db = new Db(path.join(D, 'draen.db')); try {
    fs.writeFileSync(path.join(D, 'backup'), 'in the way'); const r = silent(() => Copy.run(db, 1, 1000)); assert.equal(r.ok, 0); assert.ok(r.err); assert.equal(row(r).bad, 1); assert.match(row(r).v, /못 함/);
    fs.rmSync(path.join(D, 'backup')); assert.equal(silent(() => Copy.run(db, 1, 2000)).ok, 1);
  } finally { db.close(); fs.rmSync(D, { recursive: true, force: true }); }
});
