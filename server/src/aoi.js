'use strict';
// Uniform spatial grid for interest management and proximity queries.
// Entities carry their own bookkeeping (_cell, _slot) so insert/move/remove are O(1)
// with swap-remove, and moving inside a cell costs nothing.
class Grid {
  constructor(x0, z0, x1, z1, cellSize) {
    this.x0 = x0; this.z0 = z0; this.cs = cellSize;
    this.W = Math.max(1, Math.ceil((x1 - x0) / cellSize)); this.H = Math.max(1, Math.ceil((z1 - z0) / cellSize));
    this.cells = new Array(this.W * this.H);
    for (let i = 0; i < this.cells.length; i++) this.cells[i] = [];
  }
  cellOf(x, z) {
    const i = Math.min(this.W - 1, Math.max(0, Math.floor((x - this.x0) / this.cs)));
    const j = Math.min(this.H - 1, Math.max(0, Math.floor((z - this.z0) / this.cs)));
    return j * this.W + i;
  }
  insert(e) { const c = this.cellOf(e.x, e.z), arr = this.cells[c]; e._cell = c; e._slot = arr.length; arr.push(e); }
  remove(e) {
    const arr = this.cells[e._cell], last = arr.pop();
    if (last !== e) { arr[e._slot] = last; last._slot = e._slot; }
    e._cell = -1;
  }
  move(e) { if (this.cellOf(e.x, e.z) !== e._cell) { this.remove(e); this.insert(e); } }
  // Calls fn(e, d2) for every entity within r of (x,z). No allocation.
  each(x, z, r, fn) {
    const cs = this.cs, i0 = Math.max(0, Math.floor((x - r - this.x0) / cs)), i1 = Math.min(this.W - 1, Math.floor((x + r - this.x0) / cs));
    const j0 = Math.max(0, Math.floor((z - r - this.z0) / cs)), j1 = Math.min(this.H - 1, Math.floor((z + r - this.z0) / cs)), r2 = r * r;
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const arr = this.cells[j * this.W + i];
      for (let k = 0; k < arr.length; k++) { const e = arr[k], dx = e.x - x, dz = e.z - z, d2 = dx * dx + dz * dz; if (d2 <= r2) fn(e, d2); }
    }
  }
}

module.exports = { Grid };
