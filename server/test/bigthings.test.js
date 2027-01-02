// The big things put on the finished land one by one (tools/world/bigthings.py): each has its picture, shade and feet, and what the region lays over the land shows them as well
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const W = path.join(__dirname, '../../rpg/world'), load = f => JSON.parse(fs.readFileSync(path.join(W, f), 'utf8')), J = load('props.json'), R = load('crypt5.json'), P = J.props, N = Object.keys(P);
const S = {}, size = f => { const b = fs.readFileSync(path.join(W, f)); assert.equal(b.toString('latin1', 12, 16), 'VP8L'); const v = b.readUInt32LE(21); return [(v & 16383) + 1, (v >> 14 & 16383) + 1]; };
test('their pictures lie within their own pages, which are lossless, and each has feet and strips', () => {
  const B = N.filter(n => /^big_\d/.test(n)); assert.ok(B.length >= 30); assert.equal(J.ph.length, J.pages);
  for (const n of B) { const p = P[n]; for (const [q, x, y, w, h] of [p.s, p.sh]) { const [W1, H1] = S[q] || (S[q] = size(`p${q}.webp`)); assert.equal(H1, J.ph[q]); assert.ok(x >= 0 && y >= 0 && x + w <= W1 && y + h <= H1, n); }
    assert.ok(p.foot.length); assert.equal(p.jit, 0); assert.equal(p.st[0][0], 0); assert.equal(p.st.at(-1)[1], p.s[3]); for (let i = 1; i < p.st.length; i++) assert.equal(p.st[i][0], p.st[i - 1][1]); } });
test('what lies round them is a copy of what the land has already, on the same small page: all but where its picture lies is the same', () => { let n = 0;
  for (const k of N) { const m = /^big_y(\d+)_(.+?)(_glow)?$/.exec(k); if (!m) continue; const p = P[k], o = P[m[3] ? P[m[2]].gw.of : m[2]], t = q => q && q.slice(3), w = q => { const r = { ...q }; for (const f of ['s', 'sh', 'gw', 'wd']) delete r[f]; return r; }; n++;
    assert.ok(o, k); assert.deepEqual(w(p), w(o)); assert.deepEqual(t(p.s), t(o.s)); assert.deepEqual(t(p.sh), t(o.sh)); if (o.gw) { assert.equal(p.gw.of, k + '_glow'); assert.deepEqual({ ...p.gw, of: 0 }, { ...o.gw, of: 0 }); assert.ok(P[p.gw.of]); }
    for (const q of [p.s, p.sh]) if (q) { assert.equal(q[0], +m[1]); const [W1, H1] = S[q[0]] || (S[q[0]] = size(`p${q[0]}.webp`)); assert.ok(q[1] + q[3] <= W1 && q[2] + q[4] <= H1, k); } } assert.ok(n > 100); });
test('a block the region draws over the land has the same ones as the land below it, and every name is known', () => {
  const read = (k, names) => { const b = fs.readFileSync(path.join(W, `o_${k}.bin`)), L = []; for (let i = 0; i < b.length; i += 6) { const n = names[b.readInt16LE(i)]; assert.ok(n, k); if (/^big_\d/.test(n)) L.push([n, b.readInt16LE(i + 2), b.readInt16LE(i + 4)].join()); } return L.sort(); };
  let all = 0, both = 0; for (const f of fs.readdirSync(W)) { const m = /^o_(-?\d+_-?\d+)\.bin$/.exec(f); if (!m) continue; const own = (R.blocks[m[1]] || [])[2], k = own && own.n; if (!k && R.blocks[m[1]]) { all += read(m[1], R.names).length; continue; } const L = read(m[1], N); all += L.length; if (k) { assert.deepEqual(read(k, R.names), L); both += L.length; } }
  assert.equal(all, 38); assert.ok(both > 0); });
