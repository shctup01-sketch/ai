'use strict';
// A kind with a sheet between standing and walking (mobs.json ka.go): played when it sets off and backwards when it stops; the others are as they were
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const { page } = require('./page'), RPG = path.join(__dirname, '../../rpg/'), M = JSON.parse(fs.readFileSync(RPG + 'mobs/mobs.json', 'utf8')), DT = 1 / 60;
const { ev } = page(); ev('SP = 0.5; PPM = 26.83; MOB = ' + JSON.stringify(M) + '; 0');
const T = ev("Object.keys(MT).find(t => MOB[MT[t].spr] && MOB[MT[t].spr].walk && !MOB[MT[t].spr].float && !MT[t].dragon)"), SPR = ev(`MT['${T}'].spr`), V = 2.3;
/* one body: what it does (walk, idle, atk) from when on; what is shown, picture by picture */
function play(L, go, o) { o = o || {}; ev(`MOB['${SPR}'].ka.go = ${go ? '{ r: 5, n: 6, ms: 50 }' : 'undefined'}; if (!${!!go}) delete MOB['${SPR}'].ka.go; MIM['${SPR}'] = { sp: ${o.none ? '{}' : '{ 43: {} }'}, use: {}, bl: {}, job: {} };
    window.Q = { type: '${T}', dir: 3, anim: 'idle', t: 0, f: 0, hp: 1, max: 1, chillT: 0 }; 0`); const out = []; let t = 0;
  for (const [an, sec] of L) { ev(`if (Q.anim !== '${an}') { Q.anim = '${an}'; Q.t = 0; } 0`); for (const e = t + sec; t < e - 1e-9; t += DT) out.push([t, ...ev(`(() => { const m = Q; m.t += ${DT} * 1000; m.walkV = ${V}; let A = mobKA(m, m.anim); if (m.anim === 'walk') A = { r: mobMoveKA(m, ${V}).r, n: mobMoveKA(m, ${V}).n, ms: mobWalkMs(m, ${V}), loop: 1 };
      m.f = mobJoin(m, ${DT}, frameOf(A, m.t)[0]); const g = mobGoKA(m); return [g ? 'go' : m.anim, m.f]; })()`)]); } return out; }
const runs = P => { const R = []; for (const [t, a, f] of P) { const l = R[R.length - 1]; if (l && l[0] === a) { l[1].push(f); l[3] = t; } else R.push([a, [f], t, t]); } return R; };

test('standing, the six pictures in order, the first of walking; stopping, the six backwards and the first of standing', () => {
  const R = runs(play([['idle', 0.5], ['walk', 1.5], ['idle', 1]], 1)); assert.deepEqual(R.map(r => r[0]), ['idle', 'go', 'walk', 'go', 'idle']);
  assert.deepEqual([...new Set(R[1][1])], [0, 1, 2, 3, 4, 5]); assert.equal(R[2][1][0], 0); assert.deepEqual([...new Set(R[3][1])], [5, 4, 3, 2, 1, 0]); assert.equal(R[4][1][0], 0);
  const k = ev(`mobMoveKA(Q, ${V}).ms / mobWalkMs(Q, ${V})`); assert.ok(Math.abs(R[2][2] - R[1][2] - 0.3 / k) < 0.04, 'as fast as its walk'); assert.ok(Math.abs(R[4][2] - R[3][2] - 0.3) < 0.04); });
test('one that changes its mind halfway goes back from where it is', () => { const R = runs(play([['idle', 0.2], ['walk', 0.1], ['idle', 1]], 1)); assert.deepEqual(R.map(r => r[0]), ['idle', 'go', 'idle']); const F = R[1][1], top = Math.max(...F); assert.ok(top < 5); for (let i = 1; i < F.length; i++) assert.ok(Math.abs(F[i] - F[i - 1]) <= 1); });
test('a blow in the middle ends it, and after the blow it sets off anew', () => { const R = runs(play([['idle', 0.2], ['walk', 0.05], ['atk', 0.3], ['walk', 1]], 1)); assert.deepEqual(R.map(r => r[0]), ['idle', 'go', 'atk', 'go', 'walk']); });
test('without its strip unpacked, or without such a sheet, all is as it was', () => { const L = [['idle', 0.5], ['walk', 1], ['idle', 0.5]], a = play(L, 0); assert.deepEqual(play(L, 1, { none: 1 }), a); assert.ok(!a.some(r => r[1] === 'go')); });
test('the page calls it where a monster is moved and drawn, and a sheet of it holds six pictures', () => { const S = fs.readFileSync(RPG + 'index.html', 'utf8'); assert.equal(S.split('m.f = mobJoin(m, dt, f)').length, 3); assert.ok(S.includes('let k = mobGoKA(m) ||')); for (const k in M) if (M[k].ka && M[k].ka.go) assert.equal(M[k].ka.go.n, 6, k); });
