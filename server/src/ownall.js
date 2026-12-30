'use strict';
// every kind of thing the owner sets himself, put together (owner.js: how they are kept)
const { Owner } = require('./owner'), { OwnDrop } = require('./owndrop'), { OwnShop } = require('./ownshop'), { OwnItem } = require('./ownitem'), { OwnName } = require('./ownname'), { OwnRegen } = require('./ownregen');
function ownAll({ db, now, audit, tune, skc, stats, live, weekly } = {}) {
  const own = new Owner({ db, now, audit });
  own.add('drop', new OwnDrop({ tune, weekly, stats, now, world: () => live && live.terrain ? live.terrain.world : null }));
  own.add('shop', new OwnShop({ skc }));
  own.add('item', new OwnItem({ db }));
  own.add('iname', new OwnName());
  own.add('regen', new OwnRegen({ tune, weekly, skc, now, world: () => live && live.terrain ? live.terrain.world : null }));
  if (skc) skc.onSet = () => own.again();   /* a skill set on its own page: the price of its book is the same one */
  if (live) { live.ownPub = () => own.pub(); let was = JSON.stringify(own.pub().item); own.onChange = o => { const is = JSON.stringify(o.item); if (is !== was) { was = is; if (live.gearSet) live.gearSet(); } if (live.ownSay) live.ownSay(o); }; }   /* gearSet: those who are in go by the new numbers at once */
  return own;
}
module.exports = { ownAll };
