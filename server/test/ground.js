'use strict';
// A small world for the tests, made on the spot in the temp folder, so that a test does not hang on where a street or a wall of the real map happens to be (the map is rebuilt; these places stay).
// It is laid out as a world without the old hand-built town: blocks only, no town/ folder at all.
//   START  -9.9, 3.96     the first town's start, inside its safe ground; a wall stands 30 m to the east of it
//   FIELD  -95.04, 55.44  hunting ground of the first levels, beside that town
//   three more places (a castle, two villages; the last village has a thin wall 10 m to its east), a way down into a floor of a dungeon, and an open floor round every boss
const fs = require('fs'), os = require('os'), path = require('path'), zlib = require('zlib');
const { Terrain } = require('../src/terrain'), { GD } = require('../src/econ');
const START = [-9.9, 3.96], FIELD = [-95.04, 55.44];
const ZONES = [
  { n: '첫 마을', k: 1, lv: 1, t: 1 }, { n: '첫 들', k: 0, lv: 1, t: 1, m: ['young', 'h_thief', 'h_straw'] }, { n: '먼 들', k: 0, lv: 31, t: 1, m: ['w01', 'w06', 'boar', 'w31', 'w32', 'w33'] }, { n: '첫 성', k: 2, lv: 1, t: 1 },
  { n: '먼 마을', k: 1, lv: 31, t: 1 }, { n: '굴 1층', k: 4, lv: 6, t: 0, m: ['w09', 'w08', 'w07'] }, { n: '굴 2층', k: 4, lv: 11, t: 0, m: ['w10', 'w11', 'w12'] } ];
const TOWNS = [
  { n: '첫 마을', p: [-0.7, -4.9], s: START, t: 1, c: 0, npcs: [] }, { n: '첫 성', p: [300, -300], a: [300, -303], t: 1, c: 1, npcs: [] },
  { n: '먼 마을', p: [600, -300], a: [600, -303], t: 1, c: 0, npcs: [] }, { n: '끝 마을', p: [900, -300], a: [900, -303], t: 1, c: 0, npcs: [] } ];
const FLOOR = [[6100, 100], [6400, 100]];   // the two floors' arrival points
// boxes over the open ground, in metres: x0, x1, z0, z1, the zone's number, and 1 blocked, 2 paved
const BOX = [[-60, 40, -60, 30, 1, 2], [20, 22, -30, 30, 1, 1], [-140, -130, 80, 84, 2, 1],
  [240, 360, -360, -240, 4, 2], [540, 660, -360, -240, 5, 2], [840, 960, -360, -240, 5, 2], [910, 911, -360, -240, 5, 1]];
const zoneOf = (x, z) => x > 6000 ? (x < 6300 ? 6 : 7) : x > 230 ? 3 : 2;
function png(px) { const raw = Buffer.alloc(512 * 1537); for (let y = 0; y < 512; y++) px.copy(raw, y * 1537 + 1, y * 1536, y * 1536 + 1536);
  const part = (t, d) => { const b = Buffer.alloc(12 + d.length); b.writeUInt32BE(d.length, 0); b.write(t, 4, 'ascii'); d.copy(b, 8); return b; }, h = Buffer.alloc(13); h.writeUInt32BE(512, 0); h.writeUInt32BE(512, 4); h[8] = 8; h[9] = 2;   /* no check sums: only src/png.js reads these, and it does not ask for them */
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), part('IHDR', h), part('IDAT', zlib.deflateSync(raw, { level: 1 })), part('IEND', Buffer.alloc(0))]); }
function make(root) {
  const D = path.join(root, 'world'), blocks = {}, plain = {}; fs.mkdirSync(D, { recursive: true });
  const add = (bi, bj) => { const k = bi + '_' + bj; if (blocks[k]) return; blocks[k] = [0, []]; const x0 = bi * 256, z0 = bj * 256, z = zoneOf(x0 + 128, z0), L = BOX.filter(b => b[1] > x0 && b[0] < x0 + 256 && b[3] > z0 && b[2] < z0 + 256), one = !L.length && zoneOf(x0, z0) === zoneOf(x0 + 255, z0);
    let b = one && plain[z]; if (!b) { const px = Buffer.alloc(786432); for (let j = 0; j < 512; j++) for (let i = 0; i < 512; i++) { const x = x0 + i / 2 + 0.25, y = z0 + j / 2 + 0.25, o = (j * 512 + i) * 3; px[o + 1] = zoneOf(x, y); for (const q of L) if (x > q[0] && x < q[1] && y > q[2] && y < q[3]) { px[o] = q[5]; px[o + 1] = q[4]; } } b = png(px); if (one) plain[z] = b; }
    fs.writeFileSync(path.join(D, `d_${k}.png`), b); };
  for (let i = -2; i <= 9; i++) for (let j = -2; j <= 7; j++) add(i, j);
  for (const [x, z] of FLOOR) add(Math.floor(x / 256), Math.floor(z / 256));
  for (const [, x, z] of GD.BOSS_AT) for (const u of [-60, 60]) for (const v of [-60, 60]) add(Math.floor((x + u) / 256), Math.floor((z + v) / 256));
  const portals = [{ p: [100, -100], r: 2.6, to: FLOOR[0], n: '굴 1층' }, { p: [6110, 110], r: 2.4, to: [100, -94], n: '지상' }, { p: [6130, 130], r: 2.4, to: FLOOR[1], n: '굴 2층' }];
  fs.writeFileSync(path.join(D, 'world.json'), JSON.stringify({ B: 256, view: { PPM: 26.83, PITCH: 0.5, X0: 0, TOP: 0 }, blocks, zones: ZONES, towns: TOWNS, portals, mt: {}, terr: ['', '첫 땅'] }));
  return root;
}
let T = null, ROOT = null;
const root = () => { if (!ROOT) { ROOT = make(fs.mkdtempSync(path.join(os.tmpdir(), 'draen-ground-'))); process.on('exit', () => { try { fs.rmSync(ROOT, { recursive: true, force: true }); } catch (e) {} }); } return ROOT; };
const ground = () => T || (T = new Terrain(root()));
module.exports = { ground, root, START, FIELD, TOWNS, ZONES, FLOOR };
