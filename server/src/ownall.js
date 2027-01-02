'use strict';
// every kind of thing the owner sets himself, put together (owner.js: how they are kept)
const { Owner } = require('./owner'), { OwnDrop } = require('./owndrop'), { OwnShop } = require('./ownshop'), { OwnItem } = require('./ownitem'), { OwnName } = require('./ownname'), { OwnMob, OwnMobName, OwnElem } = require('./ownmob'), { OwnRegen } = require('./ownregen'), { OwnCodex } = require('./owncodex'), { OwnCraft } = require('./owncraft'), { OwnCrit } = require('./owncrit'), { OwnMage } = require('./ownmage'), { OwnLegend } = require('./legend'), { OwnRuen } = require('./ruen'), { OwnLbook } = require('./lbook'), { OwnAton } = require('./atone'), { OwnWeek } = require('./ownweek');
function ownAll({ db, now, audit, tune, skc, stats, live, weekly } = {}) {
  const own = new Owner({ db, now, audit });
  const world = () => live && live.terrain ? live.terrain.world : null;
  own.add('drop', new OwnDrop({ skc, tune, weekly, stats, now, world }));
  own.add('lbook', new OwnLbook({ world, skc }));   /* before the shop: it takes its books off the shelves */
  const shop = new OwnShop({ skc }); own.add('shop', shop);
  own.add('craft', new OwnCraft({ shop, world }));
  own.add('item', new OwnItem({ db }));
  own.add('iname', new OwnName());
  own.add('mob', new OwnMob({ skc, world, stats, now }));
  own.add('mname', new OwnMobName({ world }));
  own.add('elem', new OwnElem());
  own.add('regen', new OwnRegen({ tune, weekly, skc, now, world }));
  own.add('codex', new OwnCodex());
  own.add('crit', new OwnCrit());
  own.add('mage', new OwnMage());
  own.add('legend', new OwnLegend({ world }));
  own.add('aton', new OwnAton());
  own.add('ruen', new OwnRuen());
  own.add('week', new OwnWeek({ weekly, now }));
  if (skc) skc.world = world;   /* which bosses stand there: skillcfg.js places */
  if (skc) skc.onSet = () => own.again();   /* a skill set on its own page: the price of its book is the same one */
  if (live) { live.ownPub = () => own.pub(); let was = JSON.stringify(own.pub().item); own.onChange = o => { const is = JSON.stringify(o.item); if (is !== was) { was = is; if (live.gearSet) live.gearSet(); } if (live.ownSay) live.ownSay(o); }; }   /* gearSet: those who are in go by the new numbers at once */
  return own;
}
module.exports = { ownAll };
