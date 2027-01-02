'use strict';
// What of the monsters the published game carries (tools/build/openmobs.js, run by rpgpack.py at every deploy): everything that open land, the book of forms and the druids can show, and the portraits of all
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), os = require('os'), path = require('path');
const { open, close } = require('../../tools/build/openmobs'), { page } = require('./page'), { Terrain } = require('../src/terrain'), { Wild } = require('../src/wild');
const RPG = path.join(__dirname, '../../rpg'), SHARED = path.join(__dirname, '../shared'), J = f => JSON.parse(fs.readFileSync(path.join(RPG, f), 'utf8')), MOB = J('mobs/mobs.json');

test('every monster the server puts on the open land, every form and every summon has its sheets in the published game', () => {
  const O = open(RPG), T = new Terrain(RPG), W = T.world, { X, ev, file } = page(); X.__w = JSON.parse(file('world/world.json')); X.__p = JSON.parse(file('world/props.json')); ev('wInit(window.__w, window.__p)');
  const spr = JSON.parse(ev('JSON.stringify(Object.fromEntries(Object.keys(MT).map(k => [k, MT[k].spr])))')), pets = JSON.parse(ev(`JSON.stringify(Object.keys(PETD).flatMap(k => PETD[k].spr ? [PETD[k].spr] : ['pet_' + k + '_a', 'pet_' + k + '_b']))`)), forms = JSON.parse(ev('JSON.stringify(Object.keys(MORF))'));
  for (const r in W.add || {}) { const mt = J(`world/${r}.json`).mt || {}; for (const k in mt) if (mt[k].spr) spr[k] = mt[k].spr; }   /* monsters a region brings with it */
  const kinds = new Set(new Wild(T, { salt: 's' }).fixed.map(s => s.type)); for (const z of W.zones) for (const k of [...(z.m || []), ...((z.ag || {}).m || []), ...((z.ag || {}).o || [])]) kinds.add(k); for (const q of [...(W.fauna || []), ...(W.bosses || [])]) kinds.add(q[0]);
  assert.ok(kinds.size > 30 && forms.length > 20 && pets.length > 5, [kinds.size, forms.length, pets.length].join());
  assert.deepEqual([...kinds, ...forms].filter(k => !O.keep.includes(spr[k])), []); assert.deepEqual(pets.filter(s => !O.keep.includes(s)), []); assert.deepEqual(O.keep.filter(s => !MOB[s]), []);
  /* the files themselves, where they are checked out: each sheet of the list, whole or cut into its directions */
  for (const s of O.keep) { const d = path.join(RPG, MOB[s].dir || `mobs/${s}/`); if (!fs.existsSync(path.join(d, 'port.webp'))) continue; const L = fs.readdirSync(d);
    if (MOB[s].pg) { for (const q of ['', 'm']) { const e = path.join(d, q), B = JSON.parse(fs.readFileSync(path.join(e, 'boss.json'), 'utf8')), on = new Set(fs.readdirSync(e)); for (const a in MOB[s].ka) { const F = Object.values((B.motions[MOB[s].ka[a].m] || { files: {} }).files).flat(); assert.ok(F.length >= 8, `${s} ${a}`); for (const f of F) assert.ok(on.has(f), `${s} ${q} ${f}`); } } continue; }   /* one laid on sheets by movement and direction (boss.json), for computers and in m/ for phones */
    for (const a in MOB[s].ka) { const r = MOB[s].ka[a].r; assert.ok(L.some(f => new RegExp(`^${r}(s|_\\d)?\\.webp$`).test(f)), `${s} ${a}`); } }
});

// a small site of its own: the real lists, and two files in every folder
const site = edit => { const d = fs.mkdtempSync(path.join(os.tmpdir(), 'openmobs-')), put = (f, s) => { fs.mkdirSync(path.dirname(path.join(d, f)), { recursive: true }); fs.writeFileSync(path.join(d, f), s); };
  const W = J('world/world.json'), F = { 'world/world.json': W, 'mobs/mobs.json': MOB }; for (const r in W.add) F[`world/${r}.json`] = J(`world/${r}.json`); if (edit) edit(W, F); for (const f in F) put(f, JSON.stringify(F[f]));
  put('audio.js', fs.readFileSync(path.join(RPG, 'audio.js'))); for (const s in MOB) if (s !== '_readme') { for (const f of ['0.webp', '0b.webp', 'port.webp', 'full.webp']) put(`mobs/${s}/${f}`, s); put(`snd/mob/${s}/k1.mp3`, s); } put('snd/mob/door_drag/c1.mp3', 'x'); return d; };
const has = (d, f) => fs.existsSync(path.join(d, f)), wipe = d => fs.rmSync(d, { recursive: true, force: true });

test('closed land goes out of the site: sheets, voice and line; the portraits stay, and nothing of what is open is touched', () => {
  const d = site(), o = close(d, SHARED), M = JSON.parse(fs.readFileSync(path.join(d, 'mobs/mobs.json'), 'utf8'));
  try { assert.ok(o.gone.length > 40 && o.gone.includes('boss_heart'), String(o.gone.length));
    for (const s in MOB) if (s !== '_readme') { const g = o.gone.includes(s); assert.equal(has(d, `mobs/${s}/0.webp`), !g, s); assert.equal(has(d, `mobs/${s}/0b.webp`), !g, s); assert.equal(s in M, !g, s); assert.ok(has(d, `mobs/${s}/port.webp`) && has(d, `mobs/${s}/full.webp`), s); if (!g) assert.deepEqual(M[s], MOB[s]); }
    assert.ok(has(d, 'snd/mob/leech_bog/k1.mp3'), 'the voice another monster borrows'); assert.ok(!has(d, 'snd/mob/boss_heart/k1.mp3')); assert.ok(has(d, 'snd/mob/door_drag/c1.mp3'), 'a sound that is no monster\'s'); } finally { wipe(d); }
});

test('what opens brings its pictures along: a boss that is set up, a ground that gets a new kind, a region; what a region holds back stays out', () => {
  const keep = edit => { const d = site(edit); try { return open(d, SHARED).keep; } finally { wipe(d); } }, was = keep(); for (const s of ['boss_heart', 'hornet', 'yeti']) assert.ok(!was.includes(s), s);
  const PIC = require('../shared/pics.json').m, of = s => Object.keys(PIC).find(k => PIC[k][0] === s), reg = Object.keys(J('world/world.json').add)[0];
  assert.ok(keep(W => { W.bosses = [[of('boss_heart'), 0, 0]]; }).includes('boss_heart')); assert.ok(keep(W => { W.zones[0].m = [of('hornet')]; }).includes('hornet'));
  assert.ok(keep((W, F) => { F[`world/${reg}.json`].zones[0].m.push(of('yeti')); }).includes('yeti')); assert.ok(!keep((W, F) => { const R = F[`world/${reg}.json`]; R.zones[0].m.push(of('yeti')); R.wait = [of('yeti')]; }).includes('yeti'));
});

test('a monster whose picture nobody knows stops it before anything is taken out', () => {
  const d = site(W => { W.zones[0].m = ['nobody']; }); try { assert.throws(() => close(d, SHARED), /nobody/); for (const s in MOB) if (s !== '_readme') assert.ok(has(d, `mobs/${s}/0.webp`), s); } finally { wipe(d); }
});
