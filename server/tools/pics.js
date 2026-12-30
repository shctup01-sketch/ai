'use strict';
// Which picture the game shows for each item and monster, for the control room (server/src/pics.js): asked of the page itself, and written to shared/pics.json. Run after new items, monsters or pictures in rpg/index.html:
//   node tools/pics.js
// { i: { item: [picture, filter] }, m: { monster: [folder, tint] } }: rpg/icons/<picture>.webp and rpg/mobs/<folder>/port.webp, full.webp. test/pics.test.js looks whether it is up to date
const fs = require('fs'), path = require('path'), { GD } = require('../src/econ'), { page } = require('../test/page');
function read() { const { X, ev, file } = page(), i = {}, m = {}; X.__w = JSON.parse(file('world/world.json')); X.__p = JSON.parse(file('world/props.json')); ev('wInit(window.__w, window.__p)');   /* the land's own monsters come with the map */
  const P = JSON.parse(ev(`JSON.stringify({ i: Object.keys(IT).map(k => { let h = ''; try { h = iIcon(k); } catch (e) {} return [k, h]; }), m: Object.keys(MT).map(k => [k, MT[k].spr, MT[k].tint || 0]) })`));
  for (const [k, h] of P.i) { const n = (/src="icons\/([\w-]+)\.webp/.exec(h) || [])[1], f = (/style="filter:([^"]+)"/.exec(h) || [])[1]; if (GD.IT[k] && n && n !== 'undefined') i[k] = f ? [n, f] : [n]; }
  for (const [k, s, t] of P.m) if (GD.MT[k] && s) m[k] = t ? [s, t] : [s];
  return { i, m }; }
module.exports = { read };
if (require.main === module) { const o = read(), f = path.join(__dirname, '../shared/pics.json'), L = q => Object.entries(q).map(([k, v]) => JSON.stringify(k) + ':' + JSON.stringify(v)).join(',\n'); fs.writeFileSync(f, `{"i":{\n${L(o.i)}\n},"m":{\n${L(o.m)}\n}}\n`); console.log(Object.keys(o.i).length, 'items', Object.keys(o.m).length, 'monsters'); }
