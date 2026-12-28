'use strict';
// Map data for a zone: the collision grid (rpg/town/grid.bin, made by tools/grid2bin.js from the
// same grid.png the client uses) plus the spawn table and region transform from town.json.
const fs = require('fs');
const path = require('path');

// Same sampling as the client's blocked(): centre plus 8 points on the body circle.
const OFFS = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]];

class Collision {
  // meta = town.json `grid` {CELLM, Xmin, Zmin, GW, GH}; cells = Uint8Array(GW*GH), 1 = blocked
  constructor(meta, cells) {
    this.c = meta.CELLM; this.x0 = meta.Xmin; this.z0 = meta.Zmin; this.W = meta.GW; this.H = meta.GH; this.cells = cells;
  }
  cellBlocked(x, z) {
    const i = Math.floor((x - this.x0) / this.c), j = Math.floor((z - this.z0) / this.c);
    return i < 0 || j < 0 || i >= this.W || j >= this.H || this.cells[j * this.W + i] === 1;
  }
  blocked(x, z, r) {
    for (let k = 0; k < 9; k++) if (this.cellBlocked(x + OFFS[k][0] * r, z + OFFS[k][1] * r)) return true;
    return false;
  }
  // centre line walk at half-cell steps: catches moves through walls between two legal points
  segmentClear(ax, az, bx, bz) {
    const d = Math.hypot(bx - ax, bz - az), n = Math.ceil(d / (this.c * 0.5));
    for (let k = 1; k < n; k++) { const t = k / n; if (this.cellBlocked(ax + (bx - ax) * t, az + (bz - az) * t)) return false; }
    return true;
  }
  // client free(): jitter a spawn point until it is clear
  free(x, z, rnd) {
    for (let k = 0; k < 40 && this.blocked(x, z, 0.5); k++) { x += (rnd() - 0.5) * 1.5; z += (rnd() - 0.5) * 1.5; }
    return [x, z];
  }
  // client moveEnt() without entity bumping: try the full step, then each axis (wall sliding)
  move(e, dx, dz, r) {
    const nx = e.x + dx, nz = e.z + dz;
    if (!this.blocked(nx, nz, r)) { e.x = nx; e.z = nz; return true; }
    if (dx && !this.blocked(nx, e.z, r)) { e.x = nx; return true; }
    if (dz && !this.blocked(e.x, nz, r)) { e.z = nz; return true; }
    return false;
  }
}

function readGridBin(buf, meta) {
  if (buf.toString('ascii', 0, 4) !== 'DGR1') throw new Error('grid.bin: bad magic');
  const W = buf.readUInt32LE(4), H = buf.readUInt32LE(8);
  if (W !== meta.GW || H !== meta.GH) throw new Error(`grid.bin is ${W}x${H} but town.json grid is ${meta.GW}x${meta.GH}; rerun tools/grid2bin.js`);
  const cells = new Uint8Array(W * H);
  for (let k = 0; k < cells.length; k++) cells[k] = (buf[16 + (k >> 3)] >> (k & 7)) & 1;
  return cells;
}

const cache = new Map();
// Loaded once per process and shared by every channel of the map (read-only).
function loadMap(dir) {
  if (cache.has(dir)) return cache.get(dir);
  const town = JSON.parse(fs.readFileSync(path.join(dir, 'town.json'), 'utf8'));
  const meta = town.grid, cells = readGridBin(fs.readFileSync(path.join(dir, 'grid.bin')), meta);
  const m = {
    collision: new Collision(meta, cells),
    spawn: town.spawn,
    yaw: town.yaw || 0.7854, ws: town.ws || 1.4,
    bounds: { x0: meta.Xmin, z0: meta.Zmin, x1: meta.Xmin + meta.GW * meta.CELLM, z1: meta.Zmin + meta.GH * meta.CELLM },
  };
  cache.set(dir, m);
  return m;
}

module.exports = { Collision, loadMap, readGridBin };
