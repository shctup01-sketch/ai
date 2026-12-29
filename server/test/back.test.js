'use strict';
// A later version keeps its first town where this one has no ground (z 7000 to 11000, x below 6000). Whoever was saved there
// and comes back to this version stands at the start, on ground; everybody else is where he was.
const test = require('node:test'), assert = require('node:assert'), http = require('http'), WebSocket = require('ws'), fs = require('fs'), path = require('path');
const { Db } = require('../src/db'), { Live, VERSION } = require('../src/live'), { Terrain } = require('../src/terrain');

test('a hero saved in the new Harben of a later version starts at the start; one saved in the field stays there', async () => {
  const db = new Db(':memory:'), live = new Live({ cfg: { WILD: '0' }, db, terrain: new Terrain() }), wss = new WebSocket.Server({ noServer: true }), srv = http.createServer();
  srv.on('upgrade', (q, s, h) => wss.handleUpgrade(q, s, h, ws => live.conn(ws, '1.1.1.1'))); await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const T = live.terrain, hero = T.town.spawn.hero, put = db.d.prepare('INSERT INTO char_pos (cid, x, z) VALUES (?, ?, ?)');
  const come = async (id, nm, at, says) => { const r = await db.register(id, 'abc123'), c = db.createChar(id, 'draen', 'knight_m', nm, { lv: 5 }, 6); if (at) put.run(c.cid, Math.round(at[0] * 100), Math.round(at[1] * 100));
    const ws = new WebSocket(`ws://127.0.0.1:${srv.address().port}/live`); await new Promise((ok, no) => { ws.on('error', no); ws.on('open', () => ws.send(JSON.stringify({ t: 'hi', v: VERSION, tok: r.tok, cid: c.cid, x: Math.round(says[0] * 100), z: Math.round(says[1] * 100), ap: { lk: 'knight_m', ly: [], lv: 5 } }))); ws.on('message', d => { if (JSON.parse(d).t === 'ok') ok(); }); });
    const p = [...live.all].find(q => q.cid === c.cid), q = [p.x / 100, p.z / 100]; ws.close(); return q; };
  const near = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.1;
  try {
    for (const [i, at] of [[60.9, 10139.5], [108.9, 10212.5], [-250, 10350], [300, 9900]].entries()) {
      const q = await come('back' + i, '돌아온' + '가나다라'[i], at, at); assert.ok(near(q, hero), at + ' -> ' + q); assert.ok(!T.blocked(q[0], q[1], 0.3)); }
    const q5 = await come('back5', '돌아온마', [60.9, 10139.5], hero); assert.ok(near(q5, hero));      /* the page has already put him at the start */
    const field = [306, 250]; assert.ok(near(await come('field', '들사람', field, field), field));
    const cave = T.world.portals.find(p => p.to[0] > 8000).to; assert.ok(near(await come('cave', '굴사람', cave, cave), cave));      /* the dungeons lie further east */
  } finally { live.close(); wss.close(); srv.close(); db.close(); }
});

test('the page draws the same line as the server', () => {
  const h = fs.readFileSync(path.join(__dirname, '../../rpg/index.html'), 'utf8'), l = fs.readFileSync(path.join(__dirname, '../src/live.js'), 'utf8');
  assert.ok(h.includes('S.pz > 7000 && S.pz < 11000 && S.px < 6000')); assert.ok(l.includes('z > 7000 && z < 11000 && x < 6000'));
});
