'use strict';
// 거의 쓰러진 몬스터의 피가 다시 차고 싸움이 풀리던 것 (오너 2027-01-02): 화면이 먼저 쓰러뜨린 몬스터가 서버에는 아직 서 있으면, 하던 싸움을 그대로 잇는다. 멀리서 맞힌 것도 센다
const test = require('node:test');
const assert = require('node:assert');
const { page } = require('./page');

const put = ev => ev("toast = () => {}; blocked = () => false; SVM.on = 1; SVM.ids.clear(); mobs.length = 0; svmAdd([7, 'h_thief', Math.round(P.x * 100) + 300, Math.round(P.z * 100), 0, 0, 17, 17, 0]); globalThis.__m = SVM.ids.get(7); P.target = __m; P.engage = true; P.goal = null; 0");

const row = (a, hp) => `svmUpd([7, __m.nx * 100, __m.nz * 100, 0, ${a}, ${hp}])`;
test('a kill the page foresaw and the server did not count: the hero goes on with the same monster', () => { const { ev } = page({ search: '?play=knight_m' }); put(ev); assert.equal(ev('!!__m'), true);
  ev('P.auto = false; __m.hp = 0; killMob(__m); 0'); assert.equal(ev('__m.dead'), true); assert.equal(ev('P.target === null'), true);
  ev(row(1, 17) + '; 0'); assert.equal(ev('__m.dead'), true, 'a word said before the blow had got there raises nobody'); assert.equal(ev('P.target === null'), true);
  ev('clock += 1.5; ' + row(1, 3) + '; 0'); assert.equal(ev('__m.dead'), false); assert.equal(ev('__m.hp'), 3); assert.equal(ev('P.target === __m'), true, 'back at it'); assert.equal(ev('P.engage'), true); });
test('one that stands still and of which the server says nothing more gets up by its last word', () => { const { ev } = page({ search: '?play=knight_m' }); put(ev); ev(row(0, 17) + '; __m.hp = 0; killMob(__m); SVM.hq.clear(); svmTick(0.016); 0'); assert.equal(ev('__m.dead'), true); ev('clock += 1; SVM.hq.clear(); svmTick(0.016); 0'); assert.equal(ev('__m.dead'), true); ev('clock += 0.6; SVM.hq.clear(); svmTick(0.016); 0'); assert.equal(ev('__m.dead'), false); assert.equal(ev('__m.hp'), 17); });
test('not when it is really dead, when the hero has gone elsewhere, or when another is being fought by then', () => { const { ev } = page({ search: '?play=knight_m' }); put(ev); ev('__m.hp = 0; killMob(__m); ' + row(3, 0) + '; clock += 2; SVM.hq.clear(); svmTick(0.016); 0'); assert.equal(ev('P.target === null'), true); assert.equal(ev('__m.dead'), true);
  put(ev); ev('P.auto = false; __m.hp = 0; killMob(__m); P.goal = [P.x + 9, P.z]; clock += 1.5; ' + row(1, 3) + '; 0'); assert.equal(ev('P.target === null'), true, 'walking off');
  const two = hp => { put(ev); ev(`P.goal = null; P.auto = true; __m.hp = 0; killMob(__m); svmAdd([8, 'h_thief', Math.round(P.x * 100) - 300, Math.round(P.z * 100), 0, 0, ${hp}, 17, 0]); P.target = SVM.ids.get(8); clock += 1.5; ${row(1, 3)}; 0`); return ev('P.target === __m'); }; assert.equal(two(9), false, 'the one already struck is fought out'); assert.equal(two(17), true, 'one not touched yet can wait'); });
test('parts of a point (fire, poison, bleeding) are not lost on the way: what is sent adds up to what was taken, and the blow that ends it is whole', () => {
  const src = require('fs').readFileSync(require('path').join(__dirname, '../../rpg/index.html'), 'utf8').replace(/\r/g, ''), cut = n => { const i = src.indexOf('\nfunction ' + n + '('); assert.ok(i > 0, n); return src.slice(i, src.indexOf('\nfunction ', i + 1)); }, out = [];
  const E = new Function('out', `let clock = 0; const AF = {}, SVM = { ids: new Map(), hq: new Map() }, LIV = { lw: 0 }, livSend = o => { for (const r of o.L) out.push(r[1]); }; ${cut('svmSend')}\n${cut('svmHit')}\nreturn { SVM, svmHit, svmSend };`)(out), m = { sv: 7, hp: 100, lhp: 100, max: 100 }; E.SVM.ids.set(7, m);
  for (let i = 0; i < 20; i++) { m.hp -= 1.4; E.svmHit(m); E.svmSend(0); } const a = out.reduce((x, y) => x + y, 0); assert.ok(a >= 27 && a <= 28, 'sent ' + a); assert.ok(out.every(Number.isInteger));
  m.hp = 0; E.svmHit(m); m.dead = true; E.svmSend(0); assert.equal(out.reduce((x, y) => x + y, 0), 100); });
