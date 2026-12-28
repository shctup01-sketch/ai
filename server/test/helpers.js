'use strict';
// Builds a real zone (real map + collision) with a capturing bus, a seeded RNG and a manual clock.
const path = require('path');
const { Zone } = require('../src/zone');
const { loadMap } = require('../src/map');
const { MemoryStore } = require('../src/store');
const { LocalBus } = require('../src/bus');
const { newProfile } = require('../src/player');

const MAP_DIR = path.resolve(__dirname, '../../rpg/town');

// mulberry32: small deterministic PRNG
function seeded(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

function makeZone(seed = 1) {
  const bus = new LocalBus(), inbox = new Map(), clock = { t: 0 };
  const cfg = { TICK_HZ: 20, SNAP_HZ: 10, SAVE_EVERY_S: 1e9 };
  const zone = new Zone({ id: 'test-1', mapId: 'town', ch: 1, map: loadMap(MAP_DIR), bus, store: new MemoryStore(), cfg, rnd: seeded(seed), wall: () => clock.t });
  const join = (sid, name = 'p' + sid, ch = 'knight_m') => {
    const msgs = []; inbox.set(sid, msgs);
    bus.subscribe('sess.' + sid, s => msgs.push(JSON.parse(s)));
    zone.handle({ op: 'join', sid, key: name, profile: newProfile(name, ch) });
    return { p: zone.bySid.get(sid), msgs };
  };
  return { zone, bus, clock, join, seeded };
}

module.exports = { makeZone, seeded, MAP_DIR };
