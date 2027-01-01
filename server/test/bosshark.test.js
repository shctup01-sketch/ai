'use strict';
// What is heard of the boss of the crypt (rpg/index.html: MVAV, dragHark; rpg/audio.js: MOVX): its skills have a call of their own, and iron is dragged behind the door of its room while one stands outside.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path'), { page } = require('./page');
const SNDS = path.join(__dirname, '../../rpg/snd/mob'), set = P => P.ev(`window.__s = []; SND.mobNeed = id => __s.push(['need', id]); SND.mob = (id, k, x, z) => { __s.push([id, k, x, z]); return true; }; window.__room = { n: 'room', zo: { n: 'room', dun: 1 } }; window.__hall = { n: 'hall', zo: { n: 'hall', dun: 1 } };   /* as the page has it: ZN is the .zo of a zone of the world */ wZone = (x, z) => x > 100 ? __room : __hall; ZN = __hall.zo; P.x = 80; P.z = 0; P.dead = false;
  window.__b = (o) => Object.assign({ kind: 'wolf', type: 'boss_mantipus', x: 110, z: 0, sv: 1, on: 0, anim: 'idle', t: 0, hitT: 0 }, o); window.__go = (n, o) => { __s.length = 0; dragT = 0; const m = __b(o); for (let i = 0; i < n * 10; i++) { clock += 0.1; mobHark(m); } return __s.filter(q => q[1] === 'c'); }; 0`);

test('the files are all there', () => { const all = ['k1', 'k2', 'k3', 'h1', 'h2', 'h3', 'd1', 'd2', 'a1', 'a2']; for (const [d, L] of [['boss_mantipus', [...all, 'g1', 'g2']], ['candle_servant', all], ['priest_guard', all], ['door_drag', ['c1', 'c2', 'c3']]]) for (const f of L) assert.ok(fs.statSync(path.join(SNDS, d, f + '.mp3')).size > 3000, d + '/' + f); });

test('a skill begins with its own call, an ordinary blow with the old one', () => {
  const P = page(); set(P); const of = av => P.ev(`(() => { __s.length = 0; mobHark(__b({ x: 82, anim: 'atk', av: ${av} })); return __s.filter(q => q[0] === 'boss_mantipus').map(q => q[1]).join(); })()`);
  assert.equal(of("'hook'"), 'g'); assert.equal(of("'slam'"), 'g'); assert.equal(of('undefined'), 'k');
});

test('iron is dragged behind the door: now and then, from the side of the room; not inside, not while it fights, not once it is dead, not far off', () => {
  const P = page(); set(P); const L = P.ev('__go(100)'); assert.ok(L.length >= 4 && L.length <= 7, String(L.length)); assert.ok(L.every(q => q[0] === 'door_drag' && q[2] > 83 && q[2] < 100), String(L[0]));
  assert.equal(P.ev('__go(60, { on: 1 }).length'), 0); assert.equal(P.ev('__go(60, { dead: 1 }).length'), 0); assert.equal(P.ev('__go(60, { x: 140 }).length'), 0); assert.equal(P.ev("__go(60, { type: 'boss_crypt' }).length"), 0);
  assert.equal(P.ev('(() => { ZN = __room.zo; P.x = 101; const n = __go(60, { x: 115 }).length; return n; })()'), 0); assert.equal(P.ev('(() => { ZN = __hall.zo; P.x = 80; P.dead = true; const n = __go(60).length; P.dead = false; return n; })()'), 0);
});
