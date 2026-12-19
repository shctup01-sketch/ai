'use strict';
// World = the zones hosted by this process + the zone directory + the fixed-step loop.
//
// Channel sharding: each map can run several instances ("channels", zone id "<map>-<n>").
// assign() fills the lowest channel below CHANNEL_CAP so players meet each other, and opens a
// new channel when all are full. Extra channels that stay empty are closed again.
// In a multi-process deployment the directory part (assign) moves to a shared service/Redis
// hash of zone loads; zone processes register there and the gateway routes by zone id.
const { Zone } = require('./zone');
const { loadMap } = require('./map');

const EMPTY_CLOSE_S = 300;

class World {
  constructor({ cfg, bus, store }) {
    this.cfg = cfg; this.bus = bus; this.store = store;
    this.zones = new Map();      // zone id -> Zone
    this.unsub = new Map();
    this.tickMs = 0; this.tickMax = 0; this.tickMaxAll = 0; this.tickTotal = 0; this.ticks = 0; this.overruns = 0;
  }
  openZone(mapId, ch) {
    const id = `${mapId}-${ch}`;
    const z = new Zone({ id, mapId, ch, map: loadMap(this.cfg.MAP_DIR), bus: this.bus, store: this.store, cfg: this.cfg });
    z.emptyT = 0;
    this.zones.set(id, z);
    this.unsub.set(id, this.bus.subscribe('zone.' + id, m => z.handle(m)));
    return z;
  }
  closeZone(z) { this.unsub.get(z.id)(); this.unsub.delete(z.id); this.zones.delete(z.id); }

  // returns a zone id for a new player on mapId, or null when every channel is full
  assign(mapId) {
    for (let ch = 1; ch <= this.cfg.MAX_CHANNELS; ch++) {
      const z = this.zones.get(`${mapId}-${ch}`) || this.openZone(mapId, ch);
      if (z.count < this.cfg.CHANNEL_CAP) return z.id;
    }
    return null;
  }

  start() {
    const step = 1 / this.cfg.TICK_HZ;
    let next = performance.now();
    const loop = () => {
      const t0 = performance.now();
      for (const z of this.zones.values()) {
        z.tick(step);
        z.emptyT = z.count ? 0 : z.emptyT + step;
        if (z.ch > 1 && z.emptyT > EMPTY_CLOSE_S) this.closeZone(z);
      }
      const ms = performance.now() - t0;
      this.ticks++; this.tickTotal += ms; this.tickMs = this.tickMs * 0.95 + ms * 0.05; if (ms > this.tickMax) this.tickMax = ms; if (ms > this.tickMaxAll) this.tickMaxAll = ms;
      next += step * 1000;
      const now = performance.now();
      if (now - next > 250) { next = now; this.overruns++; }   // fell far behind (CPU starved): drop time instead of spiralling
      this.timer = setTimeout(loop, Math.max(0, next - now));
    };
    this.timer = setTimeout(loop, 0);
  }
  stop() { clearTimeout(this.timer); }
  saveAll() { for (const z of this.zones.values()) z.saveAll(); }
  players() { let n = 0; for (const z of this.zones.values()) n += z.count; return n; }
  // tickMs = moving average; tickMax = worst since the previous call; tickTotalMs/ticks give exact averages between two calls
  health() {
    const o = { players: this.players(), zones: this.zones.size, tickMs: +this.tickMs.toFixed(3), tickMax: +this.tickMax.toFixed(3), tickMaxAll: +this.tickMaxAll.toFixed(3), ticks: this.ticks, tickTotalMs: Math.round(this.tickTotal), overruns: this.overruns };
    this.tickMax = 0;
    return o;
  }
}

module.exports = { World };
