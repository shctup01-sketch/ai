// The pages a region has of its own (tools/world/ownpages.py): what stands there is the same thing in the same size, only its picture lies elsewhere
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const RPG = path.join(__dirname, '../../rpg/world/'), J = f => JSON.parse(fs.readFileSync(RPG + f, 'utf8')), R = J('crypt5.json'), P = J('props.json').props, NEW = s => s && s[0] >= 1000 && s[0] <= 3900;
const bare = p => { const q = Object.assign({}, p); for (const k of ['s', 'sh', 'an', 'gw', 'lo', 'v0', 's0', 'sh0']) delete q[k]; return q; };
test('a thing of the land that has a new name is the land\'s in all but the page its picture lies on', () => { let n = 0; const all = Object.assign({}, P, R.props), old = m => (R.props[m] || {}).v0 || m;
  for (const k in R.props) { const p = R.props[k], q = P[p.v0]; if (!p.v0) continue; n++; assert.ok(q && !P[k], k); assert.deepEqual(bare(p), bare(q), k); for (const f of ['s', 'sh']) { assert.equal(!p[f], !q[f], k); if (p[f]) assert.deepEqual(p[f].slice(3), q[f].slice(3), k); }
    assert.deepEqual((p.an || []).map(old), q.an || [], k); if (q.lo) { assert.equal(old(p.lo), q.lo); assert.ok(all[p.lo], p.lo); } for (const m of p.an || []) assert.ok(all[m], m); }
  });
test('the graveyard shows the things of the land from the land\'s pages, which who walks there has already', () => { let n = 0; for (const k in R.blocks) { if (+k.split('_')[0] > 100) continue; const b = fs.readFileSync(RPG + `o_${(R.blocks[k][2] || {}).n || k}.bin`);
  for (let i = 0; i < b.length; i += 6) { const q = R.names[b.readInt16LE(i)], p = R.props[q] || P[q]; if (!p) continue; assert.ok(!p.v0, q); if (!R.props[q]) n++; } } assert.ok(n > 500, String(n)); });
test('every picture lies inside its page, and the page is there', () => { const used = new Set(); for (const k in R.props) for (const f of ['s', 'sh']) { const s = R.props[k][f]; if (!NEW(s) || f === 's' && R.props[k].im) continue; used.add(s[0]); assert.ok(s[1] >= 0 && s[2] >= 0 && s[2] + s[4] <= R.ph[s[0]], k); }
  assert.ok(used.size > 20); for (const q in R.ph) if (NEW([+q])) { assert.ok(used.has(+q), 'p' + q); const b = fs.readFileSync(RPG + `p${q}.webp`); assert.equal(b.toString('latin1', 12, 16), 'VP8L', 'kept without loss'); assert.equal((b.readUInt32LE(21) >> 14 & 0x3FFF) + 1, R.ph[q], 'p' + q); } });
