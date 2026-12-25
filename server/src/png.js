'use strict';
// A small PNG reader for the world's data images (8-bit grey / RGB / RGBA, not interlaced): returns { w, h, ch, px } where px
// holds ch bytes per pixel, rows top to bottom.
const zlib = require('zlib');
function readPng(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error('not a png');
  let o = 8, w = 0, h = 0, bd = 0, ct = 0, il = 0; const idat = [];
  while (o < buf.length) {
    const n = buf.readUInt32BE(o), t = buf.toString('ascii', o + 4, o + 8), d = buf.subarray(o + 8, o + 8 + n);
    if (t === 'IHDR') { w = d.readUInt32BE(0); h = d.readUInt32BE(4); bd = d[8]; ct = d[9]; il = d[12]; }
    else if (t === 'IDAT') idat.push(d); else if (t === 'IEND') break;
    o += 12 + n;
  }
  const ch = { 0: 1, 2: 3, 4: 2, 6: 4 }[ct]; if (bd !== 8 || !ch || il) throw new Error(`png kind not handled (depth ${bd}, colour ${ct}, interlace ${il})`);
  const raw = zlib.inflateSync(Buffer.concat(idat)), stride = w * ch, px = new Uint8Array(w * h * ch);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = y * (stride + 1) + 1, dst = y * stride, up = dst - stride;
    if (f === 0) px.set(raw.subarray(src, src + stride), dst);
    else if (f === 1) { for (let i = 0; i < stride; i++) px[dst + i] = raw[src + i] + (i >= ch ? px[dst + i - ch] : 0); }
    else if (f === 2) { if (y) for (let i = 0; i < stride; i++) px[dst + i] = raw[src + i] + px[up + i]; else px.set(raw.subarray(src, src + stride), dst); }
    else if (f === 3) for (let i = 0; i < stride; i++) px[dst + i] = raw[src + i] + (((i >= ch ? px[dst + i - ch] : 0) + (y ? px[up + i] : 0)) >> 1);
    else for (let i = 0; i < stride; i++) { const a = i >= ch ? px[dst + i - ch] : 0, b = y ? px[up + i] : 0, c = i >= ch && y ? px[up + i - ch] : 0, pa = b - c < 0 ? c - b : b - c, pb = a - c < 0 ? c - a : a - c, q = a + b - 2 * c, pc = q < 0 ? -q : q; px[dst + i] = raw[src + i] + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c); }
  }
  return { w, h, ch, px };
}
module.exports = { readPng };
