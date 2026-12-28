'use strict';
// 빛나는 픽시요정: a small light that goes with a character by night. A new one (item 'pixie', stacks) has a whole life; the one that has been let out
// is 'pixie1', never more than one, and how much life it has left is d.pixie = { on, l (ms) } - so lives never mix in a stack. The life runs only while she is
// out and the character is connected: live.js keeps the time (in memory, to the millisecond) and hands over what has passed; nothing the client saves changes d.pixie.
// The numbers (life, price) are PIXIE in rpg/index.html, through shared/gamedata.json (IT.pixie).
const E = require('./econ');
const LIFE = () => Math.max(1, E.IT.pixie.life || 1200) * 1000;
const left = d => d && d.pixie && typeof d.pixie === 'object' ? Math.max(0, Math.min(LIFE(), E.num(d.pixie.l))) : 0;
const isOn = d => !!(d && d.pixie && d.pixie.on && left(d) > 0 && E.have(d, 'pixie1') > 0);
// ms of light that have passed. True when the life ran out: she and the item are gone
function spend(d, ms) { if (!d.pixie) return false; if (E.have(d, 'pixie1') < 1) { delete d.pixie; return false; }
  const l = left(d) - Math.max(0, E.num(ms)); if (l > 0) { d.pixie = { on: d.pixie.on ? 1 : 0, l }; return false; }
  E.take(d, 'pixie1', E.have(d, 'pixie1')); delete d.pixie; return true; }
// out / back in the bag. The one already begun goes first; a new one is begun only when there is none
function set(d, on) {
  if (E.have(d, 'pixie1') < 1) { delete d.pixie; if (!on) return { r: { on: 0, l: 0 } }; if (E.have(d, 'pixie') < 1) return { err: 'none' };
    const b = d.bag.find(b => b && b.id === 'pixie'); if (E.int(b.n) > 1) { E.take(d, 'pixie', 1); E.give(d, 'pixie1', 1); } else { b.id = 'pixie1'; b.n = 1; }   /* the last of them stays in its own place in the bag */
    d.pixie = { on: 1, l: LIFE() }; }
  else d.pixie = { on: on ? 1 : 0, l: d.pixie ? left(d) : LIFE() };
  return { r: { on: d.pixie.on, l: d.pixie.l } };
}
module.exports = { LIFE, left, isOn, spend, set };
