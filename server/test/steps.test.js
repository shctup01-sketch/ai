'use strict';
// Footsteps: which ground is heard, when a foot is down, who else is heard, and what is mixed how loud.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const R = path.join(__dirname, '../../rpg'), S = fs.readFileSync(path.join(R, 'index.html'), 'utf8').replace(/\r\n/g, '\n'), U = fs.readFileSync(path.join(R, 'audio.js'), 'utf8').replace(/\r\n/g, '\n');
const cut = (s, a, b) => { const i = s.indexOf(a), e = s.indexOf(b, i); assert.ok(i > 0 && e > i, a); return s.slice(i, e); };
test('the topmost ground covers what is under it, and the last one stays on a border', () => {
  const footMix = new Function(cut(S, 'function footMix(', '/* the shape of a piece') + 'return footMix;')();
  assert.equal(footMix([['wood', 1], ['water', 1], ['grass', 1]]), 'wood');
  assert.equal(footMix([['dirt', 0.3], ['grass', 1]]), 'grass'); assert.equal(footMix([['dirt', 0.4], ['leaves', 0.5], ['dirt', 1]]), 'dirt');   // the same ground twice counts together
  assert.equal(footMix([['dirt', 0.55], ['grass', 1]], 'grass'), 'grass'); assert.equal(footMix([['dirt', 0.62], ['grass', 1]], 'grass'), 'dirt'); assert.equal(footMix([['dirt', 0.55], ['grass', 1]]), 'dirt');
  assert.equal(footMix([['', 1]]), null); });   // ground that says nothing: the old sound
const near3 = cut(S, 'const stepSide =', 'function stepMe('), oth = cut(S, 'function stepOthers(', '// is there any of this ground material');
test('a foot is heard at the pictures 3.4 and 11.4, and not when the walk begins', () => {
  const stepSide = new Function(near3 + 'return stepSide;')(); let was = stepSide(0, 16); const at = [];
  for (let f = 0; f < 32; f += 0.1) { const s = stepSide(f % 16, 16); if (s !== was) { at.push([+(f % 16).toFixed(1), s]); was = s; } }
  assert.deepEqual(at.map(q => q[1]), [1, 0, 1, 0]); at.forEach((q, i) => assert.ok(Math.abs(q[0] - (i % 2 ? 11.4 : 3.4)) < 0.11, String(q))); });
test('the three nearest who walk are heard, and nobody on the old land', () => {
  const run = foot => { const got = {}, P = { x: 0, z: 0 }, others = [2, 4, 6, 8, 30].map(x => ({ x, z: 0, anim: 'walk', f: 0, wa: { n: 16 } })), w = { t: 1 }; others.push({ x: 1, z: 0, anim: 'idle', f: 0 });
    const f = new Function('P', 'others', 'SND', 'WORLD', 'footAt', 'w', near3 + oth.replace(/clock/g, 'w.t') + 'return stepOthers;')(P, others, { step: o => { assert.ok(!o.me); got[o.x] = (got[o.x] || 0) + 1; } }, {}, () => foot, w);
    for (let i = 0; i < 64; i++) { w.t += 0.09; others.forEach(o => { o.f = i % 16; }); f(); } return got; };
  assert.deepEqual(run('grass'), { 2: 8, 4: 8, 6: 8 }); assert.deepEqual(run(null), {}); });
test('what is mixed: the loudness the owner heard, no take again within four steps, the gear at every second or third step, wet feet for three', () => {
  const L = [], SND = {}, A = { currentTime: 0, decodeAudioData: (b, ok) => ok(b), createBufferSource: () => { const s = { playbackRate: { value: 1 }, connect(g) { s.g = g; }, start(t, o, d) { L.push({ n: s.buffer, t, take: Math.round((o - 0.03) / 0.8), v: s.g.gain.value, r: s.playbackRate.value, d }); } }; return s; } };
  new Function('SND', 'A', 'document', 'pref', 'performance', 'snd', 'pick', 'rnd', 'chain', 'SFX', 'now', 'near', cut(U, 'const STB =', '// ================= the yard of the character screens'))(SND, A, { hidden: false }, { sfx: 2 }, { now: () => 1 },
    p => ({ then: f => { const v = f({ arrayBuffer: () => p.match(/step\/(\w+)/)[1] }); return { then: g => { const q = { then: h => { g(v); return q; }, catch: () => q }; let b; const r = g(v); return { then: h => { Promise.resolve(r).then(h); return { catch() { } }; } }; } }; } }), a => a[Math.random() * a.length | 0], (a, b) => a + Math.random() * (b - a), () => ({ gain: { value: 0 } }), 0, () => 0, () => ({ v: 1, pan: 0 }));
  const go = o => { L.length = 0; SND.step(o); return L.slice(); }, me = (m, i, x) => ({ m, side: i % 2, me: 1, gear: 'metal', ...x });
  for (const m of ['grass', 'water']) go(me(m, 0)); go(me('grass', 0, { reed: 1 })); return new Promise(r => setTimeout(r, 20)).then(() => { for (let i = 0; i < 3; i++) go(me('grass', i)); return new Promise(r => setTimeout(r, 20)); }).then(() => {
    const db = v => 20 * Math.log10(v / 0.549), T = []; let gear = [];
    for (let i = 0; i < 200; i++) { const q = go(me('grass', i)), f = q.find(s => s.n === 'grass'); assert.ok(Math.abs(db(f.v)) <= 1.21 && f.r >= 0.96 && f.r <= 1.04 && f.d === 0.77); assert.equal(f.take % 2, i % 2); assert.ok(!T.slice(-4).includes(f.take)); T.push(f.take); const g = q.find(s => s.n === 'gear_metal'); if (g) { gear.push(i); assert.ok(Math.abs(g.v / f.v - 0.126) < 1e-9 && g.t === 0.03); } }
    gear = gear.slice(1).map((v, i) => v - gear[i]); assert.ok(gear.every(d => d === 2 || d === 3) && gear.includes(2) && gear.includes(3));
    go(me('water', 0)); const w = [0, 1, 2, 3].map(i => { const q = go(me('grass', i)), f = q.find(s => s.n === 'grass'), h = q.find(s => s.n === 'wet'); return h ? +(h.v / f.v).toFixed(3) : 0; }); assert.deepEqual(w, [0.355, 0.224, 0.126, 0]);
    const q = go(me('grass', 0, { reed: 1 })), f = q.find(s => s.n === 'grass'), h = q.find(s => s.n === 'reeds'); assert.ok(Math.abs(h.v / f.v - 0.562 / 0.794) < 1e-9 && f.r < 1);
    assert.ok(go({ m: 'grass', side: 0, x: 3, z: 0 }).every(s => s.n === 'grass' && s.v < 0.549 * 0.55)); for (const m of ['dry', 'dirt', 'mud', 'leaves', 'gravel', 'stone', 'wood', 'sand']) { go(me(m, 0)); } return new Promise(r => setTimeout(r, 20)).then(() => { for (const m of ['dry', 'dirt', 'mud', 'leaves', 'gravel', 'stone', 'wood', 'sand']) assert.ok(go(me(m, 1)).some(s => s.n === m), m); }); }); });
test('every sound the mix names is there', () => { for (const m of cut(U, 'STN = {', '}').match(/\w+(?=: \d)/g)) assert.ok(fs.existsSync(path.join(R, 'snd/step', m + '.mp3')), m); });
