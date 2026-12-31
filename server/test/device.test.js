'use strict';
// How the game runs on each device, for the control room: what the page tells is cleaned, not heard too often, kept while the server runs, and those who left come after those who are here.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), WebSocket = require('ws'), fs = require('fs'), path = require('path'), vm = require('vm');
const { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { Devices, clean } = require('../src/device');

test('what a page tells is cut to size, whatever it is', () => {
  assert.deepEqual(clean({ f: 58.4, l: 41, r: 35, q: 60, w: 1280, h: 720, pc: 0, m: 'SM-S938N', o: '안드로이드 16', b: '크롬', g: 'Adreno (TM) 830' }), { f: 58, l: 41, r: 35, q: 60, w: 1280, h: 720, pc: 0, m: 'SM-S938N', o: '안드로이드 16', b: '크롬', g: 'Adreno (TM) 830' });
  assert.deepEqual(clean({ f: 1e9, l: -5, r: 'x', q: {}, w: NaN, h: Infinity, pc: 'y', m: '<img src=x onerror=1>', o: 7, b: 'a'.repeat(500), g: null }), { f: 240, l: 0, r: 0, q: 0, w: 0, h: 0, pc: 1, m: 'img srcx onerror1', o: '', b: 'a'.repeat(30), g: '' });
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
