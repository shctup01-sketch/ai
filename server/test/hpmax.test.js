'use strict';
// The HP the server counts while a player's own maximum changes: gear put on and off, a level reached, a druid's changes. An honest client loses nothing by it, and the count goes on from where it was.
const test = require('node:test'), assert = require('node:assert');
const { Live } = require('../src/live'), { Tickets } = require('../src/tickets'), { Terrain } = require('../src/terrain');
let TER = null; const ter = () => TER || (TER = new Terrain());
function one(lv, ch, job) { const row = { cid: 'c1', acc: 'a1', nm: '이', ch: ch || 'knight_m', lv, data: JSON.stringify({ lv, exp: 0, ch, job, bag: [], eq: {}, _sv: { al: 0 } }) }, got = [];
  const live = new Live({ cfg: {}, db: { char: c => c === 'c1' ? row : null, saveChar: () => true }, tickets: new Tickets(), terrain: ter() }); clearInterval(live.tickT); clearInterval(live.cntT);
  const p = { id: 1, cid: 'c1', acc: 'a1', nm: '이', realm: live.realm('draen'), x: 0, z: 0, ap: {}, av: 0, def: { ac: 10, ev: 0, dr: 0 }, ws: { readyState: 1, bufferedAmount: 0, send: s => got.push(JSON.parse(String(s))) } }; live.capSet(p, row);
  const say = (h, hm, t) => live.vit(p, 0, h, hm, t, p.bs || 0), hurt = (v, t) => { p.hpE -= v; live.struck(p, v, t, null, false); };
  return { p, row, live, say, hurt, cut: () => got.filter(m => m.t === 'hp') }; }

test('on entering, the client\'s word is taken as it is', () => { const W = one(30); W.say(321, 400, 100); assert.equal(W.p.hpE, 321); assert.equal(W.p.hm, 400); assert.equal(W.cut().length, 0); });

test('gear put on and off in the middle of a hunt: the HP stays what it was, and nothing is taken from an honest player', () => {
  const W = one(40); let t = 100, hp = 500, hm = 500; W.say(hp, hm, t);
  for (let i = 0; i < 200; i++) { t += 0.1; if (i % 7 === 3) { hm = hm === 500 ? 620 : 500; hp = Math.min(hp, hm); } if (i % 10 === 5) { hp -= 40; W.hurt(40, t); } if (i % 15 === 8) hp = Math.min(hm, hp + 45); W.say(hp, hm, t); assert.equal(Math.round(W.p.hpE), hp, 'at ' + i); assert.equal(W.p.hm, hm); }
  assert.equal(W.cut().length, 0); });

test('a smaller maximum brings the count down to it, a larger one adds nothing by itself', () => { const W = one(40); W.say(500, 500, 100); W.say(300, 300, 100.1); assert.equal(W.p.hpE, 300); W.say(300, 700, 100.2); assert.equal(W.p.hpE, 300); assert.equal(W.cut().length, 0); });

test('healing is counted alike whether or not the maximum has just changed', () => { const W = one(40); W.say(500, 500, 100); W.hurt(400, 100.1); W.p.hb = 10; W.say(500, 501, 100.1); assert.ok(W.p.hpE < 150, String(W.p.hpE)); assert.equal(W.cut().length, 1); });

test('a level reached in a hard fight fills the HP, though the healing at hand was used up and the new level is not known here yet', () => {
  const W = one(30); W.say(400, 400, 100); W.hurt(380, 100.1); W.say(20, 400, 100.15); W.p.hb = 0; W.row.lv = 31; W.say(412, 412, 100.2); assert.equal(W.p.hpE, 412); assert.equal(W.p.lvS, 31); assert.equal(W.cut().length, 0);
  /* and known here first */ const V = one(30); V.say(400, 400, 100); V.hurt(380, 100.1); V.say(20, 400, 100.15); V.p.hb = 0; V.row.lv = 31; V.live.capSet(V.p, V.row); V.say(412, 412, 100.2); assert.equal(V.p.hpE, 412); assert.equal(V.cut().length, 0); });

test('the same level asked again and again fills nothing', () => { const W = one(30); W.say(400, 400, 100); W.hurt(380, 100.1); W.say(20, 400, 100.15); for (let i = 0; i < 20; i++) W.live.capSet(W.p, W.row); W.p.hb = 0; W.say(400, 400, 100.2); assert.ok(W.p.hpE < 60, String(W.p.hpE)); });

test('a druid whose shape or gear changes the maximum keeps what it has', () => { const W = one(50, 'archer_m', 'd'); let t = 100, hp = 380, hm = 420; W.say(hp, hm, t);
  for (const m of [560, 420, 560, 420]) { t += 0.5; hm = m; hp = Math.min(hp, hm); W.say(hp, hm, t); assert.equal(W.p.hpE, hp); W.live.capSet(W.p, W.row); t += 0.5; hp = Math.min(hm, hp + 60); W.say(hp, hm, t); assert.equal(W.p.hpE, hp); } assert.equal(W.cut().length, 0); });

test('a level reached just after some healing was cut still fills the HP', () => { const W = one(30); W.say(400, 400, 100); W.hurt(380, 100.1); W.say(20, 400, 100.15); W.p.hb = 5; W.say(200, 400, 100.2); assert.ok(W.p.hpE < 60); W.row.lv = 31; W.say(412, 412, 100.6); assert.equal(W.p.hpE, 412); assert.equal(W.p.lvS, 31); });
