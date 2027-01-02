'use strict';
// How the game runs on each device, for the control room: what the page tells is cleaned, not heard too often, kept while the server runs, and those who left come after those who are here.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), WebSocket = require('ws'), fs = require('fs'), path = require('path'), vm = require('vm');
const { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { Devices, clean } = require('../src/device');

test('what a page tells is cut to size, whatever it is', () => {
  assert.deepEqual(clean({ f: 58.4, l: 41, x: 1240.4, n: 7, c: 9, rm: 31, d: 300, u: 42, z: '하르벤 앞들', r: 35, q: 60, w: 1280, h: 720, pc: 0, m: 'SM-S938N', o: '안드로이드 16', b: '크롬', g: 'Adreno (TM) 830' }), { f: 58, l: 41, x: 1240, n: 7, c: 9, r: 35, rm: 31, d: 300, u: 42, z: '하르벤 앞들', q: 60, w: 1280, h: 720, pc: 0, m: 'SM-S938N', o: '안드로이드 16', b: '크롬', g: 'Adreno (TM) 830' });
  assert.deepEqual(clean({ f: 1e9, l: -5, x: 1e12, n: -1, c: 'x', d: 1e9, z: '<b>' + '가'.repeat(99), r: 'x', q: {}, w: NaN, h: Infinity, pc: 'y', m: '<img src=x onerror=1>', o: 7, b: 'a'.repeat(500), g: null }), { f: 240, l: 0, x: 60000, n: 0, c: 0, r: 0, rm: 0, d: 1000, u: 0, z: 'b' + '가'.repeat(19), q: 0, w: 0, h: 0, pc: 1, m: 'img srcx onerror1', o: '', b: 'a'.repeat(30), g: '' });
  const D = new Devices(), p = { cid: 'c', nm: '가' }; assert.equal(D.hear(p, { f: 10 }, 100), true); assert.equal(D.hear(p, { f: 60 }, 110), false); assert.equal(p.dv.f, 10); assert.equal(D.hear(p, { f: 60 }, 121), true); assert.equal(p.dv.f, 60);
  for (let i = 0; i < 200; i++) D.left({ cid: 'k' + i, nm: 'n' + i, dv: clean({ f: i }) }, i); assert.equal(D.gone.length, 60); D.left({ cid: 'k199', nm: 'n199', dv: clean({}) }, 500); assert.equal(D.gone.filter(g => g.cid === 'k199').length, 1); D.left({ cid: 'z', nm: 'z' }, 1); assert.ok(!D.gone.some(g => g.cid === 'z'), 'nothing heard, nothing kept');
});

test('over the line: the slowest first, one who has told nothing yet is there too, one who left stays in sight, and nobody else hears of it', async () => {
  const db = new Db(':memory:'), live = new Live({ cfg: {}, db }), wss = new WebSocket.Server({ noServer: true }), srv = http.createServer(); srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, w => live.conn(w, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const join = async (id, nm) => { const r = await db.register(id, 'abc123'), c = db.createChar(id, 'draen', 'knight_m', nm, { lv: 5 }, 6), ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}/live`), box = []; ws.on('message', d => box.push(JSON.parse(d))); await new Promise(ok => ws.on('open', ok));
    ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: r.tok, cid: c.cid, x: 0, z: 0, ap: { lk: 'knight_m', ly: ['sword1'], lv: 5 } })); for (let i = 0; i < 100 && !box.some(m => m.t === 'ok'); i++) await new Promise(r => setTimeout(r, 20)); return { ws, box, say: o => ws.send(JSON.stringify(o)) }; }, rest = () => new Promise(r => setTimeout(r, 120));
  try { const a = await join('aaaa', '빠른이'), b = await join('bbbb', '느린이'), c = await join('cccc', '방금온이'); a.say({ t: 'dv', f: 60, l: 55, m: 'SM-1' }); b.say({ t: 'dv', f: 12, l: 6, m: 'SM-2' }); await rest();
    assert.deepEqual(live.devices().map(d => [d.n, d.on, d.dv && d.dv.f]), [['느린이', 1, 12], ['빠른이', 1, 60], ['방금온이', 1, null]]); assert.ok(![a, b, c].some(x => x.box.some(m => JSON.stringify(m).includes('SM-'))));
    b.ws.close(); await rest(); assert.deepEqual(live.devices().map(d => [d.n, d.on]), [['빠른이', 1], ['방금온이', 1], ['느린이', 0]]); a.ws.close(); c.ws.close(); await rest();
  } finally { live.close(); wss.close(); srv.close(); db.close(); }
});

test('the page knows a phone, a browser and an app\'s own window by what they say of themselves', async () => {
  const s = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), i = s.indexOf('async function dvWho()'), src = s.slice(i, s.indexOf('function gqTick(', i));
  const who = (userAgent, data, gpu) => vm.runInNewContext(src + ';dvWho()', { navigator: { userAgent, userAgentData: data }, document: { createElement: () => ({ getContext: () => gpu === null ? null : { RENDERER: 1, getExtension: n => /debug/.test(n) ? { UNMASKED_RENDERER_WEBGL: 2 } : null, getParameter: () => gpu || 'Adreno (TM) 830' } }) } });
  const A = 'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36', hi = o => ({ getHighEntropyValues: async () => o }), eq = async (p, w) => assert.deepEqual({ ...await p }, w);
  await eq(who(A, hi({ model: 'SM-S938N', platformVersion: '16.0.0' })), { m: 'SM-S938N', o: '안드로이드 16', b: '크롬', g: 'Adreno (TM) 830' }); await eq(who(A), { m: '', o: '안드로이드 10', b: '크롬', g: 'Adreno (TM) 830' });
  await eq(who('Mozilla/5.0 (Linux; Android 15; SM-S938N Build/AP3A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/140.0 Mobile Safari/537.36 KAKAOTALK 11.0'), { m: 'SM-S938N', o: '안드로이드 15', b: '카카오톡 안', g: 'Adreno (TM) 830' });
  await eq(who('Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0 Mobile Safari/537.36'), { m: '', o: '안드로이드 10', b: '삼성 인터넷', g: 'Adreno (TM) 830' });
  await eq(who('Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Mobile/15E148 Safari/604.1', undefined, 'Apple GPU'), { m: '아이폰', o: 'iOS 18', b: '사파리', g: 'Apple GPU' });
  await eq(who('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36', undefined, 'ANGLE (NVIDIA, NVIDIA GeForce RTX 2070 SUPER (0x00001E84) Direct3D11 vs_5_0 ps_5_0, D3D11)'), { m: '', o: '윈도', b: '크롬', g: 'NVIDIA GeForce RTX 2070 SUPER' });
  assert.equal((await who(A, undefined, 'ANGLE (Qualcomm, Adreno (TM) 830, OpenGL ES 3.2 V@0800.40)')).g, 'Adreno (TM) 830'); assert.match((await who(A, undefined, 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)')).g, /SwiftShader/);
  await eq(who(A, undefined, null), { m: '', o: '안드로이드 10', b: '크롬', g: '없음' });
});

test('a minute of play: the longest stall and how many, the work of a frame; not the time the page lay hidden, nor behind a cover', async () => { const h = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), i = h.indexOf('const DV = {'), out = [];
  const G = vm.createContext({ LIV: { on: 1, rtt: 40 }, COVER: 0, NQ: { k: 0 }, UI: {}, GQ: { v: 0, auto: 1 }, gc: { width: 1, height: 1 }, ZN: { n: '하르벤 앞들' }, window: { devicePixelRatio: 3 }, document: { addEventListener() {} }, performance: { now: () => 6e5 }, livSend: o => out.push(o) }), ev = c => vm.runInContext(c, G); ev(h.slice(i, h.indexOf('async function dvWho()', i)) + ';DV.who = Promise.resolve({});');
  ev("for (let i = 0; i < 600; i++) { DV.c += 6; DV.cn++; dvTick(16.7); } dvTick(140); dvTick(2600); COVER = 1; dvTick(900); COVER = 0; NQ.k = 1; dvTick(900); NQ.k = 0; DV.hid = 6e5; dvTick(8000); DV.hid = -1e9; dvTick(90000); DV.rm = 33; for (let i = 0; i < 400; i++) { DV.c += 6; DV.cn++; dvTick(16.7); } 0"); await new Promise(r => setImmediate(r));
  const o = out; assert.equal(o.length, 1); assert.deepEqual([o[0].f, o[0].x, o[0].n, o[0].c, o[0].rm, o[0].r, o[0].d, o[0].u, o[0].z], [60, 2600, 2, 6, 33, 40, 300, 10, '하르벤 앞들']); assert.deepEqual([...ev('[DV.x, DV.n, DV.rm]')], [0, 0, 0], 'the next minute begins anew'); });

const row = (() => { const s = fs.readFileSync(path.join(__dirname, '../admin/app.js'), 'utf8'), a = s.indexOf('const CHIPLESS'); return new Function('esc', 'pill', 'num', 'when', s.slice(a, s.indexOf('/* ---- 이상 징후 */', a)) + ' return devRow;')(x => String(x), (c, t) => `[${c} ${t}]`, x => String(x), () => '방금'); })();
test('the control room: one reason, the line is never blamed for a screen that is slow, and an older page still shows', () => { const of = o => row({ n: '가', on: 1, dv: clean(Object.assign({ f: 60, l: 55, r: 40, rm: 35, c: 6, u: 10, x: 60, d: 300, q: 100, m: 'SM-1', g: 'Adreno', b: '크롬', z: '하르벤 앞들' }, o)) }, 0), why = h => (h.match(/class="effect"/g) || []).length;
  assert.match(of({}), /g 매끄러워요/); assert.equal(why(of({})), 0); assert.match(of({}), /하르벤 앞들/); assert.match(of({}), /연결 35ms/);
  for (const f of [5, 20, 29]) { const h = of({ f, l: 3, r: 3000, rm: 900 }); assert.doesNotMatch(h, /연결이 느려요/, 'at ' + f); assert.equal(why(h), 1); }
  assert.match(of({ rm: 700, r: 900 }), /y 연결이 느려요/); assert.doesNotMatch(of({ rm: 40, r: 900 }), /느려요/, 'the line itself is quick'); assert.match(of({ f: 20, c: 45 }), /계산이 밀려/); assert.match(of({ f: 20, c: 8 }), /그림 그리기가 밀려/); assert.match(of({ x: 1800, n: 3 }), /가끔 끊겨요.*뚝 멈춰요.*가장 길게 1\.8초/s); assert.match(of({ f: 12, g: 'SwiftShader' }), /그래픽 가속/);
  const old = row({ n: '나', on: 0, t: 1, dv: clean({ f: 22, l: 10, r: 80, m: 'SM-2' }) }, 0); assert.match(old, /이 휴대폰이 버거워해요/); assert.doesNotMatch(old, /끊김|계산|켠 지/); assert.match(row({ n: '다', on: 1, dv: null }, 0), /재는 중/); });
