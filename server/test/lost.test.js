'use strict';
// What a newcomer runs into first: the auto hunt in the village, the names on the world map, the craftsman's list.
const test = require('node:test'), assert = require('node:assert/strict'), { page } = require('./page.js');

test('auto hunt begun where nothing can be hunted says so, elsewhere it does not', () => { const { ev } = page();
  ev('window.__L = []; window.__T = []; log = t => __L.push(t); toast = t => __T.push(t); P.dead = false; P.auto = false; ZN = { n: "a", safe: 1 }; autoBtn()');
  assert.equal(ev('P.auto'), true); assert.equal(ev('__L.length'), 2); assert.equal(ev('__T.length'), 1);
  ev('autoBtn()'); assert.equal(ev('P.auto'), false); assert.equal(ev('__T.length'), 1, 'stopping says nothing about it');
  ev('ZN = { n: "b" }; __L.length = 0; autoBtn()'); assert.equal(ev('__L.length'), 1); assert.equal(ev('__T.length'), 1); });

test('a craftsman shows what can be made in the open lands before what cannot', () => { const { ev } = page();
  for (const who of ['tailor', 'jeweler', 'smith']) for (const tab of ev(`(() => { CRT.of = null; craftHtml('${who}'); return [...craftHtml('${who}').matchAll(/data-a="crt_(\\w+)"/g)].map(m => m[1]).concat(''); })()`)) {
    const h = ev(`(() => { if ('${tab}') { CRT.of = '${who}'; CRT.tab = '${tab}'; } return craftHtml('${who}'); })()`), F = h.split('<div class="item">').slice(1).map(x => x.includes('class="far"')), i = F.indexOf(true);
    assert.ok(i < 0 || F.slice(i).every(Boolean), who + ' ' + tab + ': ' + F.map(Number).join('')); } });

test('world map: a tap on a ground says how to get there, on a town it draws the town large, beside them nothing', () => { const { ev, file } = page({ search: '' }); ev(`WORLD = ${file('world/world.json')}`);
  ev('window.__S = []; wmSay = t => __S.push(t); wmDraw = () => {}; wmClamp = () => {}; window.__z = WORLD.zones.find(z => z.k === 0 && z.tp && !z.lk); window.__t = WORLD.towns.find(t => !t.lk); WM.hit = [[100 * FD, 100 * FD, __z], [400 * FD, 100 * FD, null, __t]]; WM.k = 0.1');
  ev('wmTap(104 * FD, 108 * FD)'); assert.match(ev('__S.at(-1)'), /추천 Lv \d+~\d+ · 순간이동사/); assert.ok(ev('__S.at(-1).startsWith(__z.n)'));
  ev('wmTap(250 * FD, 100 * FD)'); assert.equal(ev('__S.at(-1)'), ''); assert.equal(ev('WM.k'), 0.1);
  ev('wmTap(400 * FD, 104 * FD)'); assert.ok(ev('__S.at(-1).startsWith(__t.n)')); assert.ok(ev('WM.k / FD') > 4.2, 'large enough for the people to be drawn'); });

test('arrows that are only made can be laid out in a trade and sold on a stall, at what making them costs', () => { const { ev } = page();
  for (const id of ['arw_s', 'arw_t']) { assert.ok(ev(`IT.${id}.ar`)); assert.equal(ev(`mkOk('${id}')`), true, id); const v = ev(`mkBase('${id}')`); assert.ok(v >= 1 && v < 100, id + ' ' + v); assert.ok(ev(`mkPool().includes('${id}')`), id); }
  assert.equal(ev("mkOk('nothing')"), false); });

test('trade: the number written beside a pile is what is laid out, and never more than there is', () => { const { ev } = page();
  ev("window.__Q = []; $('modal').querySelectorAll = () => __Q; S.bag = [{ id: 'arw_s', n: 1000 }, { id: 'arw_t', n: 300 }]; window.__my = [{ k: 'b0', n: 1000 }, { k: 'b1', n: 300 }]");
  const put = (...v) => ev(`__Q = ${JSON.stringify(v.map((x, i) => ({ dataset: { tq: String(i) }, value: x })))}; trNums(__my)`), my = () => ev('__my.map(m => m.n).join()');
  assert.equal(!!put('1000', '300'), false); assert.equal(!!put('100', '300'), true); assert.equal(my(), '100,300'); assert.equal(!!put('', '0'), false, 'an empty box changes nothing'); assert.equal(my(), '100,300');
  put('5000', '7.9'); assert.equal(my(), '1000,7'); });
