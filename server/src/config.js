'use strict';
// All runtime settings come from the environment so the same build runs locally, on a free
// PaaS and on a large deployment. Gameplay numbers live in shared/ instead.
const path = require('path');

const num = (k, d) => { const v = process.env[k]; return v === undefined || v === '' ? d : Number(v); };
const str = (k, d) => process.env[k] || d;

module.exports = {
  PORT: num('PORT', 8080),
  HOST: str('HOST', '0.0.0.0'),
  MAX_PLAYERS: num('MAX_PLAYERS', 40),          // players in the world at once (live.js limit): this or the control room's own limit (시험 운영), whichever is smaller; 0: no limit
  // a level (e.g. 51) closes the grounds, dungeon floors and bosses of that level and above, and the towns inside them. 0 (the default) leaves everything open.
  ZONE_LOCK_LV: num('ZONE_LOCK_LV', 0),
  DATA_DIR: path.resolve(str('DATA_DIR', path.join(__dirname, '..', 'data'))),
  MAX_MSG_BYTES: num('MAX_MSG_BYTES', 2048),
  MSG_RATE: num('MSG_RATE', 30),                // client messages per second (token refill)
  MSG_BURST: num('MSG_BURST', 60),
  MAX_CONN_PER_IP: num('MAX_CONN_PER_IP', 8),   // loopback is exempt
  TRUST_PROXY: num('TRUST_PROXY', 0) === 1,     // use X-Forwarded-For (set to 1 behind Caddy/nginx/Render), but only from the proxies below
  // whose X-Forwarded-For is believed: 'loopback' (a proxy on this machine), 'private' (10/8, 172.16/12, 192.168/16 too), exact addresses,
  // IPv4 ranges like 10.1.0.0/16, or '*' (anyone — only where the host's own edge always rewrites the header)
  TRUSTED_PROXIES: str('TRUSTED_PROXIES', 'loopback'),
  IDLE_TIMEOUT_S: num('IDLE_TIMEOUT_S', 90),
  HELLO_TIMEOUT_S: num('HELLO_TIMEOUT_S', 10),
  RESTART_NOTICE_S: num('RESTART_NOTICE_S', 60), // the players in the world are told this long before the server goes down for a new version (farewell.js); 70 at most
  ORIGINS: str('ORIGINS', ''),                  // comma-separated allowed Origin headers; empty = any
  GAME_PATH: str('GAME_PATH', '/ai/rpg/'),      // where the game's page is on the first of ORIGINS (pics.js)
  H3_MAX: num('H3_MAX', 40),                    // files of the 3D figures sent at the same time (hero3d.js); more wait a moment
  LOG_LEVEL: str('LOG_LEVEL', 'info'),
  WILD: str('WILD', '1'),                       // 0: monsters stay on the clients (stage 2 rules for kills)
  // player against player and 성향 (src/pvp.js). PVP 0 turns fighting off everywhere but on a town's duelling ground (src/duel.js) (성향 still rises with hunting)
  PVP: str('PVP', '1'),
  INVITE_ONLY: num('INVITE_ONLY', 1),          // 1: a new account needs an invitation code (closed test); 0: anyone may register
  PVP_MIN_LV: num('PVP_MIN_LV', 16),            // below this level nobody strikes or is struck
  PVP_PURPLE_S: num('PVP_PURPLE_S', 60),        // seconds a name stays purple after striking first
  PVP_PK_PEN: num('PVP_PK_PEN', 3000),          // 성향 lost for killing one who did nothing
  PVP_DMG: num('PVP_DMG', 1),                   // a blow on a player, as a share of the same blow on a monster
  PVP_AC: num('PVP_AC', 0.5),                     // how often a weapon's blow goes past a player, in percent for each point of AC below zero (0: armour counts for nothing between players)
  PVP_AC_MAX: num('PVP_AC_MAX', 50),            // ... and never more often than this, in percent
  PVP_HEAL: num('PVP_HEAL', 1),                 // what a druid's heal is worth on one who fought a player within the last 8 seconds (1: not cut, 0.5: half)
  PVP_DROP_LAW: num('PVP_DROP_LAW', 0.01),       // chance one at 성향 0 drops a thing on falling; shrinks in a straight line to 0 at full 라우풀 (+32767)
  PVP_DROP_CHAOS: num('PVP_DROP_CHAOS', 1),     // chance a fallen 카오틱 drops a thing (1: always)
  PVP_EXP_LOSS: num('PVP_EXP_LOSS', 0.05),      // share of the level's EXP lost on falling at 성향 0 and above
  PVP_EXP_LOSS_CHAOS: num('PVP_EXP_LOSS_CHAOS', 0.1),   // ... by a 카오틱 (below zero)
  PVP_EXP_LOSS_FULL: num('PVP_EXP_LOSS_FULL', 0.15),    // ... at the very bottom (-32767)
  PVP_HUNT_GAIN: num('PVP_HUNT_GAIN', 1),       // 성향 gained per monster level killed
  PVP_ATONE_WAIT: num('PVP_ATONE_WAIT', 600),   // seconds after felling a person before a 속죄의 두루마리 may be burnt (src/atone.js; the rest of its numbers: the control room)
  CASH_TEST: str('CASH_TEST', '0'),             // 0 (default): no free top-ups; 1: the cash shop hands out free test top-ups - only ever on a closed test server
};
