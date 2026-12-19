#!/usr/bin/env node
'use strict';
// Converts the client's collision mask (rpg/town/grid.png, white = blocked, same rule as the
// client's loadGrid: first channel > 127) into rpg/town/grid.bin, which the server (and later
// the client) can load without an image decoder.
//
// grid.bin layout (little endian):
//   0  4 bytes  magic "DGR1"
//   4  u32      GW (cells along x)
//   8  u32      GH (cells along z)
//  12  u32      flags (bit0 = bitpacked; always 1 for now)
//  16  ...      ceil(GW*GH/8) bytes; cell (i,j) is bit k = j*GW+i, byte k>>3, bit (k&7) LSB first
// World placement (CELLM, Xmin, Zmin) stays in town.json `grid`, which the server cross-checks.
//
// Minimal PNG decoder: 8-bit, non-interlaced, colour types 0/2/4/6 (all that the map tools emit).
// Usage: node tools/grid2bin.js [in.png] [out.bin]
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

function decodePng(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error('not a PNG');
  let off = 8, W = 0, H = 0, depth = 0, ctype = 0, interlace = 0;
  const idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off), type = buf.toString('ascii', off + 4, off + 8), data = buf.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') { W = data.readUInt32BE(0); H = data.readUInt32BE(4); depth = data[8]; ctype = data[9]; interlace = data[12]; }
    else if (type === 'IDAT') idat.push(data);
    else if (type === 'IEND') break;
    off += 12 + len;
  }
  const ch = { 0: 1, 2: 3, 4: 2, 6: 4 }[ctype];
  if (depth !== 8 || !ch || interlace) throw new Error(`unsupported PNG (depth ${depth}, colour type ${ctype}, interlace ${interlace})`);
  const raw = zlib.inflateSync(Buffer.concat(idat)), stride = W * ch, out = Buffer.alloc(H * stride);
  for (let y = 0; y < H; y++) {
    const f = raw[y * (stride + 1)], src = y * (stride + 1) + 1, dst = y * stride;
    for (let x = 0; x < stride; x++) {
      const a = x >= ch ? out[dst + x - ch] : 0, b = y ? out[dst - stride + x] : 0, c = x >= ch && y ? out[dst - stride + x - ch] : 0;
      let v = raw[src + x];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      out[dst + x] = v & 255;
    }
  }
  return { W, H, ch, px: out };
}

function pngToGridBin(pngBuf) {
  const { W, H, ch, px } = decodePng(pngBuf), bits = Buffer.alloc(16 + Math.ceil(W * H / 8));
  bits.write('DGR1', 0, 'ascii'); bits.writeUInt32LE(W, 4); bits.writeUInt32LE(H, 8); bits.writeUInt32LE(1, 12);
  let blocked = 0;
  for (let k = 0; k < W * H; k++) if (px[k * ch] > 127) { bits[16 + (k >> 3)] |= 1 << (k & 7); blocked++; }
  return { buf: bits, W, H, blocked };
}

if (require.main === module) {
  const root = path.resolve(__dirname, '../../rpg/town');
  const src = process.argv[2] || path.join(root, 'grid.png'), dst = process.argv[3] || path.join(root, 'grid.bin');
  const { buf, W, H, blocked } = pngToGridBin(fs.readFileSync(src));
  fs.writeFileSync(dst, buf);
  console.log(`${dst}: ${W}x${H} cells, ${blocked} blocked (${(blocked / (W * H) * 100).toFixed(1)}%), ${buf.length} bytes`);
}
module.exports = { decodePng, pngToGridBin };
