'use strict';
// The pictures of the control room (src/pics.js): the ones the game shows, for everything that can be set there, and from the game's page alone
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { origin, view } = require('../src/pics'), { read } = require('../tools/pics'), { Admin } = require('../src/admin'), { Db } = require('../src/db'), P = require('../shared/pics.json'), I = require('../src/ownitem'), M = require('../src/ownmob'), { GD } = require('../src/econ');
const RPG = path.join(__dirname, '../../rpg');

test('shared/pics.json is what the page shows now (else: node tools/pics.js)', () => assert.deepEqual(P, JSON.parse(JSON.stringify(read()))));

test('every item, and every monster that can be set, has a picture', () => {
  assert.deepEqual(Object.keys(GD.IT).filter(k => !P.i[k]), []); assert.deepEqual(Object.keys(M.B).filter(k => !P.m[k]), []);
  /* the files themselves, where they are checked out */
  if (fs.existsSync(path.join(RPG, 'icons'))) assert.deepEqual([...new Set(Object.values(P.i).map(a => a[0]))].filter(n => !fs.existsSync(path.join(RPG, 'icons', n + '.webp'))), []);
  for (const k of Object.keys(M.B)) { const d = path.join(RPG, 'mobs', P.m[k][0]); if (fs.existsSync(path.join(d, 'port.webp'))) assert.ok(fs.existsSync(path.join(d, 'full.webp')), k); }
});

test('where they are: the first of ORIGINS, and nothing else', () => {
  assert.deepEqual([undefined, '', 'x', 'javascript:1', "https://a.test; script-src *", 'https://a.test/b?c', 'https://a.test, https://b.test'].map(o => origin({ ORIGINS: o })), ['', '', '', '', '', 'https://a.test', 'https://a.test']);
  assert.equal(view({}).base, ''); assert.equal(view({ ORIGINS: 'https://a.test', GAME_PATH: '/g/' }).base, 'https://a.test/g/'); assert.equal(view({ ORIGINS: 'https://a.test', GAME_PATH: 'g' }).base, 'https://a.test/g/');
  const head = cfg => { const a = new Admin({ cfg, db: new Db(':memory:'), env: { ADMIN_ENABLE: '1' } }); let h; a.head({ writeHead: (c, x) => { h = x; } }, 200, 'text/html'); return h; };
  const h = head({ ORIGINS: 'https://a.test' }); assert.match(h['content-security-policy'], /img-src 'self' data: https:\/\/a\.test;/); assert.match(h['content-security-policy'], /^default-src 'self';/); assert.equal(h['referrer-policy'], 'no-referrer'); assert.match(head({})['content-security-policy'], /img-src 'self' data:; /);
});
