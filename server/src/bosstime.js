'use strict';
// 우두머리 출몰 시각 (게임 화면 rpg/index.html의 bossAt과 같은 계산): 하루 두 번(흑룡 드라엔은 한 번), 정해진 시(Asia/Seoul)부터
// 30분 안의 어느 때. 한 번 나타나면 잡힐 때까지 있고, 잡히면 다음 출몰 시각까지 나오지 않는다.
const { GD } = require('./econ'), BOSS_HR = GD.BOSS_HR || {};
const slot = (type, day, i, salt) => { let h = 2166136261; for (const c of (salt || '') + type + ':' + day + ':' + i) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return day * 86400e3 - 9 * 3600e3 + BOSS_HR[type][i] * 3600e3 + ((h >>> 0) % 1800) * 1000; };
// bossAt(type, t): the latest appearance at or before t (ms) · bossAt(type, t, 1): the first one after t
function bossAt(type, t, next, salt) { const H = BOSS_HR[type]; if (!H) return next ? t : 0; const d0 = Math.floor((t + 9 * 3600e3) / 86400e3); let best = next ? Infinity : -Infinity;
  for (let d = d0 - 1; d <= d0 + 1; d++) for (let i = 0; i < H.length; i++) { const v = slot(type, d, i, salt); if (next ? v > t && v < best : v <= t && v > best) best = v; } return best; }
module.exports = { bossAt, BOSS_HR };
