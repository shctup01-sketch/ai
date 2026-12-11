'use strict';
// The only place that turns messages into bytes and back. v1 is JSON text frames; a binary
// codec (e.g. hand-rolled DataView or msgpack) can replace these two functions without
// touching the zone or gateway, as long as it round-trips the same object shapes.

function encode(msg) { return JSON.stringify(msg); }

// Returns a plain object with a string `t`, or null for anything malformed.
function decode(data) {
  let o;
  try { o = JSON.parse(typeof data === 'string' ? data : data.toString('utf8')); } catch (e) { return null; }
  return o && typeof o === 'object' && !Array.isArray(o) && typeof o.t === 'string' ? o : null;
}

module.exports = { encode, decode };
