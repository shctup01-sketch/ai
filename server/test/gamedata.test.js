'use strict';
// shared/gamedata.json holds what the page's own tables say (tools/gamedata.js writes it): every number of it is worked out anew here, from the page as it is now, without a browser.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), { HOOK, like } = require('../tools/gamedata'), G = JSON.parse(fs.readFileSync(path.join(__dirname, '../shared/gamedata.json'), 'utf8'));   /* read, not required: the server's modules write into theirs */
const now = () => { const P = page(); for (const [n, f] of [['MOBS_', 'mobs/mobs.json'], ['WORLD_', 'world/world.json'], ['PROPS_', 'world/props.json']]) P.X[n] = P.file(f); P.ev('MOB = JSON.parse(MOBS_); wInit(JSON.parse(WORLD_), JSON.parse(PROPS_));'); P.ev(HOOK); return { P, J: JSON.parse(P.ev('__GD()')) }; };

test('the file says what the page says: run node tools/gamedata.js when this fails', () => {
  const { J } = now(), L = [], walk = (a, b, p) => { if (a && b && typeof a === 'object' && typeof b === 'object') { for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) walk(a[k], b[k], p ? p + '.' + k : k); } else if (a !== b) L.push(`${p}: ${JSON.stringify(a)} in the file, ${JSON.stringify(b)} on the page`); };
  walk(G, J, ''); assert.deepEqual(L.slice(0, 40), [], L.length + ' differences'); assert.deepEqual(G, J); assert.ok(Object.keys(J.MT).length > 160 && Object.keys(J.IT).length > 280);
});

test('the attack of every kind is that of its sheet: the blow at most a frame before its hit frame, never after it, and the length to within 2 ms', () => {
  const { P } = now(), KA = P.ev("Object.fromEntries(Object.keys(MT).filter(k => MT[k].name && MOB[MT[k].spr]).map(k => [k, mobKA({ type: k }, 'atk')]))"); let n = 0;
  for (const k in KA) { const A = KA[k], t = G.MT[k]; if (!t) continue; n++; const h = (A.hit != null ? A.hit : 4) * A.ms; assert.ok(t.at[0] < h + 1 && t.at[0] > h - A.ms, k + ' ' + t.at[0] + ' / ' + h); assert.ok(Math.abs(t.at[1] - A.n * A.ms) <= 2.001, k + ' ' + t.at[1] + ' / ' + A.n * A.ms); } assert.ok(n > 150, String(n));
});

test('no shape of a hero is a monster, and of the monsters of one name the first is still the one their weekly shares and their name are kept under', () => {
  for (const k in G.MT) assert.doesNotMatch(k, /^(f_|pet_o)/); const N = {}; for (const k in G.MT) if (!/^pet/.test(k)) N[G.MT[k].name] = N[G.MT[k].name] || k;
  assert.deepEqual(['돌 정령', '두꺼비족', '산적 졸개', '밀렵꾼'].map(n => N[n]), ['w19', 'x_toadfolk', 'x_bandit_grunt', 'x_poacher']);
  assert.equal(JSON.stringify(like({ b: 1, a: { y: 1, x: 2 } }, { a: { x: 3, z: 4, y: 5 }, c: 6, b: 7 })), JSON.stringify({ b: 7, a: { y: 5, x: 3, z: 4 }, c: 6 }));
});
