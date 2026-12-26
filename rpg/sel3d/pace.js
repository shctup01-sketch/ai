// How sharp the yard is drawn, by what the device really manages. Drawing starts sharp; it gets coarser only when the picture has been slow for a while, comes back when there is room again,
// and is left alone where a coarser picture would not be any faster (a phone that saves its battery shows 30 pictures a second however little there is to draw).
// px: dots drawn per point of the page, from fine to coarse; at: where to begin; set(px): do it. frame(ms since the last picture) is told every picture; rest(ms): do not judge for so long
export function pacer({ px, at = 0, set }) {
  let i = at, L = [], sum = 0, off = 1500, slow = 0, good = 0, best = 0, was = 0, stay = false, again = 0;   // best: finer than this proved too much; was: how long a picture took before the last step down
  const go = n => { i = n; L = []; sum = 0; slow = good = 0; off = Math.max(off, 500); set(px[i]); };
  return { get px() { return px[i]; }, rest(ms) { off = Math.max(off, ms); L = []; sum = 0; slow = 0; },
    frame(ms) { if (!(ms > 0 && ms < 1000)) return; if (off > 0) { off -= ms; return; } L.push(ms); sum += ms; if (L.length < 24 || sum < 700) return;
      const m = L.sort((a, b) => a - b)[L.length >> 1]; L = []; sum = 0;   // the middle one: a single hitch while something loads says nothing about the device
      if (was) { const w = was; was = 0; if (m > w * 0.93) { stay = true; return go(i - 1); } }   // coarser was no faster: back, and leave it
      // sharp only while it is also even; from the middle on, sharpness weighs more
      if (m > (px[i] > 1.7 ? 28 : 38)) { good = 0; if (!stay && i < px.length - 1 && ++slow > 1) { was = m; best = Math.max(best, i + 1); go(i + 1); } }
      // what was too much once may only have been a busy moment: tried again, later each time, three times in all
      else { slow = 0; if (m < 19 && i > 0 && again < 3) { if (++good > (i > best ? 2 : 6 + 8 * again)) { if (i <= best) again++; go(i - 1); } } else good = 0; } } };
}
