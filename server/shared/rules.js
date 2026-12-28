/* The old hand-built town's safe boxes (its village, training ground and hunters' camp), as the game page has them (ZONES).
 * Every other place of the world tells it by its zone (world.json). Goes with the old town. */
'use strict';
const R = module.exports = {};
// ---------- map regions (client ZONES): safe areas make mobs give up and never aggro ----------
// Tested in "design" coordinates: T2(x,z) = rotate world by -yaw and divide by ws (from town.json)
R.regions = [
  { n: '하르벤 마을', safe: 1, box: [-50.5, 50.5, -44.5, 44.5] },
  { n: '하르벤 훈련장', safe: 1, box: [-30, -6, 50.5, 66.5] },
  { n: '사냥꾼 야영지', safe: 1, box: [4, 24, 53, 69] },
];
R.inSafe = (x, z, yaw, ws) => {
  const c = Math.cos(yaw), s = Math.sin(yaw), X = (x * c + z * s) / ws, Z = (-x * s + z * c) / ws;
  for (const g of R.regions) if (g.safe && X > g.box[0] && X < g.box[1] && Z > g.box[2] && Z < g.box[3]) return true;
  return false;
};
