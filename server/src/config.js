'use strict';
// All runtime settings come from the environment so the same build runs locally, on a free
// PaaS and on a large deployment. Gameplay numbers live in shared/rules.js instead.
const path = require('path');

const num = (k, d) => { const v = process.env[k]; return v === undefined || v === '' ? d : Number(v); };
const str = (k, d) => process.env[k] || d;

module.exports = {
  PORT: num('PORT', 8080),
  HOST: str('HOST', '0.0.0.0'),
  MAX_PLAYERS: num('MAX_PLAYERS', 40),          // per process (gateway), across all zones
  TICK_HZ: num('TICK_HZ', 20),
  SNAP_HZ: num('SNAP_HZ', 10),
  // a level (e.g. 51) closes the grounds, dungeon floors and bosses of that level and above, and the towns inside them. 0 (the default) leaves everything open.
  ZONE_LOCK_LV: num('ZONE_LOCK_LV', 0),
  ZONE: str('ZONE', 'town'),                    // map id players enter
  CHANNEL_CAP: num('CHANNEL_CAP', 150),         // players per channel (zone instance) before a new one opens
  MAX_CHANNELS: num('MAX_CHANNELS', 4),         // per map, per process
  DATA_DIR: path.resolve(str('DATA_DIR', path.join(__dirname, '..', 'data'))),
  MAP_DIR: path.resolve(str('MAP_DIR', path.join(__dirname, '..', '..', 'rpg', 'town'))),
  SAVE_EVERY_S: num('SAVE_EVERY_S', 60),
  MAX_MSG_BYTES: num('MAX_MSG_BYTES', 2048),
  MSG_RATE: num('MSG_RATE', 30),                // client messages per second (token refill)
  MSG_BURST: num('MSG_BURST', 60),
  MAX_CONN_PER_IP: num('MAX_CONN_PER_IP', 8),   // loopback is exempt (local bots)
  TRUST_PROXY: num('TRUST_PROXY', 0) === 1,     // use X-Forwarded-For (set to 1 behind Caddy/nginx/Render), but only from the proxies below
  // whose X-Forwarded-For is believed: 'loopback' (a proxy on this machine), 'private' (10/8, 172.16/12, 192.168/16 too), exact addresses,
  // IPv4 ranges like 10.1.0.0/16, or '*' (anyone — only where the host's own edge always rewrites the header)
  TRUSTED_PROXIES: str('TRUSTED_PROXIES', 'loopback'),
  IDLE_TIMEOUT_S: num('IDLE_TIMEOUT_S', 90),
  HELLO_TIMEOUT_S: num('HELLO_TIMEOUT_S', 10),
  ORIGINS: str('ORIGINS', ''),                  // comma-separated allowed Origin headers; empty = any
  LOG_LEVEL: str('LOG_LEVEL', 'info'),
  WILD: str('WILD', '1'),                       // 0: monsters stay on the clients (stage 2 rules for kills)
  CASH_TEST: str('CASH_TEST', '0'),             // 0 (default): no free top-ups; 1: the cash shop hands out free test top-ups - only ever on a closed test server
};
