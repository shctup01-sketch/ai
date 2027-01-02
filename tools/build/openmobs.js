'use strict';
/* Which monsters' sheets the published game needs. rpgpack.py runs it on the assembled site copy, never on the repo:
     node tools/build/openmobs.js <rpg folder>           says which: {"keep": [folders of mobs/], "voice": [folders of snd/mob/]}
     node tools/build/openmobs.js <rpg folder> close     takes the others out: their sheets, their voices and their lines in mobs.json (so that the game never asks for a sheet that is not there)
   No list is kept by hand. A monster is in when something that is open today can show it:
     - the land: world.json zones (m, ag), fauna and bosses, and the same of each region that world.json opens ("add"), without those a region still holds back ("wait");
     - the forms of the book of forms (MORF);
     - the druids' forms and summons (folders pet_*, df_*).
   A region or a boss that is opened brings its pictures along by itself. A boss that stands nowhere is out until then.
   The portraits (port.webp, full.webp) of every monster stay published: the book of monsters and the control room show them. */
const fs = require('fs'), path = require('path');
const SHARED = path.join(__dirname, '../../server/shared');
function open(rpg, shared = SHARED) {
  const J = (d, f) => JSON.parse(fs.readFileSync(path.join(d, f), 'utf8')), W = J(rpg, 'world/world.json'), PIC = J(shared, 'pics.json').m, GD = J(shared, 'gamedata.json'), MOB = J(rpg, 'mobs/mobs.json');
  const kinds = new Map(), add = (k, spr) => { if (!kinds.has(k)) kinds.set(k, spr); };   // kind -> its folder
  const land = (D, mt, wait) => { const see = k => { if (!wait.includes(k)) add(k, (mt[k] || {}).spr || ((W.mt || {})[k] || {}).spr || (PIC[k] || [])[0]); };
    for (const z of D.zones || []) for (const k of [...(z.m || []), ...((z.ag || {}).m || []), ...((z.ag || {}).o || [])]) see(k);
    for (const q of [...(D.fauna || []), ...(D.bosses || [])]) if (q) see(q[0]); };
  land(W, {}, []); for (const r in W.add || {}) if (W.add[r]) { const R = J(rpg, `world/${r}.json`); land(R, R.mt || {}, R.wait || []); }
  for (const k in GD.MORF || {}) add(k, (PIC[k] || [])[0]);
  const lost = [...kinds].filter(([, s]) => !s || !MOB[s]).map(([k]) => k); if (lost.length) throw new Error('no picture known for ' + lost.join(', '));
  const keep = new Set(kinds.values()); for (const s in MOB) if (/^(pet|df)_/.test(s)) keep.add(s);
  for (const s of [...keep]) { const d = /^mobs\/(\w+)\//.exec(MOB[s].dir || ''); if (d) keep.add(d[1]); }   // sheets lent by another monster
  // two monsters have another's voice (audio.js MOVA)
  const V = /const MOVA = (\{[^}]*\})/.exec(fs.readFileSync(path.join(rpg, 'audio.js'), 'utf8')); if (!V) throw new Error('audio.js: MOVA'); const lent = Object.fromEntries([...V[1].matchAll(/(\w+): '(\w+)'/g)].map(m => [m[1], m[2]]));
  return { keep: [...keep].sort(), voice: [...new Set([...keep].map(s => lent[s] || s))].sort() }; }
const FACE = ['port.webp', 'full.webp'];
function close(rpg, shared) { const O = open(rpg, shared), ALL = JSON.parse(fs.readFileSync(path.join(rpg, 'mobs/mobs.json'), 'utf8')), out = { keep: O.keep.length, gone: [], bytes: 0 };   /* the list comes first: if it cannot be made, nothing has been touched */
  for (const [top, stay, face] of [['mobs', O.keep, FACE], ['snd/mob', O.voice, []]]) { const D = path.join(rpg, top); if (!fs.existsSync(D)) continue;
    for (const d of fs.readdirSync(D).sort()) { const p = path.join(D, d); if (stay.includes(d) || top !== 'mobs' && !ALL[d] /* a sound that is no monster's voice (the iron dragged before the boss's door) */ || !fs.statSync(p).isDirectory()) continue; if (top === 'mobs') out.gone.push(d);
      for (const f of fs.readdirSync(p)) if (!face.includes(f)) { out.bytes += fs.statSync(path.join(p, f)).size; fs.unlinkSync(path.join(p, f)); } } }
  const f = path.join(rpg, 'mobs/mobs.json'), M = JSON.parse(fs.readFileSync(f, 'utf8')); for (const k in M) if (k !== '_readme' && !O.keep.includes(k)) delete M[k]; fs.unlinkSync(f); fs.writeFileSync(f, JSON.stringify(M)); return out; }
module.exports = { open, close };
if (require.main === module) { const [, , rpg, go] = process.argv; if (go !== 'close') console.log(JSON.stringify(open(rpg))); else { const o = close(rpg); console.log(`monsters: ${o.keep} published, ${o.gone.length} of closed land left out (${(o.bytes / 1e6).toFixed(1)} MB)`); } }
