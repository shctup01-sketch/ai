'use strict';
// The status window beside the bag (invHtml in rpg/index.html): what it says and how it is laid out, read without a browser.
const test = require('node:test'), assert = require('node:assert'), { page } = require('./page');
const P = page(), { ev } = P, H = P.file('index.html');
test('status: a value is short; what follows from it stands on a line of its own, in parts that stay whole', () => {
  const h = ev('invHtml()'), rows = [...h.matchAll(/<div(?: class="(\w+)")?><span>([^<]+)<\/span><b[^>]*>([^<]*)<\/b>(?:<i>(.*?)<\/i>)?<\/div>/g)].map(m => [m[2], m[3], m[1], m[4]]);
  const mr = rows.find(r => r[0] === '마법 저항'); assert.ok(mr, 'no 마법 저항'); assert.match(mr[1], /^-?\d+$/); assert.equal(mr[2], 'two'); assert.match(mr[3], /^<u>마법 회피 \+\d+%<\/u>$/);
  for (const r of rows) { assert.ok(r[0].length <= 8, r[0]); assert.ok(r[1].length <= 22, r.join()); }
});
test('status: a label is one line and neither the list nor the bag goes sideways', () => { assert.match(H, /\.kv, \.grid \{ overflow-x: hidden; \}/); assert.match(H, /\.kv > div:not\(\.s6\):not\(\.nm\) > span \{ flex: none; white-space: nowrap;/); assert.match(H, /\.cell img\.ico \{ width: min\(42px, 100%\); height: min\(42px, 100%\);/); });
