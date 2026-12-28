'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { encode, decode } = require('../src/codec');

test('decode rejects malformed input', () => {
  for (const bad of ['', 'x', '[]', '1', 'null', '{"t":1}', '{"a":"b"}']) assert.strictEqual(decode(bad), null, bad);
  assert.deepStrictEqual(decode(Buffer.from('{"t":"mv","x":1}')), { t: 'mv', x: 1 });
  const m = { t: 'snap', tk: 3, a: [[1, 2, 'grey', '회색 늑대', 1, 2, 3, 4, 5, 6, 7, 8]], u: [[1, 3, 10, 20]], r: [4] };
  assert.deepStrictEqual(decode(encode(m)), m);
});
