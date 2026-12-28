"""Ground under a closed footprint (a tent, a barrel, a stone) comes out of the path tracer black: no light reaches it.
pack.py used to refill those holes with a blurred, darkened copy of the ground around them; wherever the prop's picture is smaller than
its footprint (or is not drawn at all) that showed as a soft dark smudge, as if something had been rubbed out.
heal(): every hole is given real ground instead: a clean patch of the same ground from close by (same colour and roughness, no hole and
no edge of the picture in it), laid in with a feathered rim and brought to the colour of the hole's own surroundings.
A hole with no clean patch near it (the floor under a whole house) keeps the old soft fill; the building covers it."""
import math
import numpy as np
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter, distance_transform_edt
RIM = 11          # px round the black that is still the dark contact rim: replaced with it
BIG = 110        # px: a hole wider than this lies under something big
ANG = 20; RAD = (1.15, 1.5, 2.0, 2.7, 3.6, 4.8)

def soft_fill(rgb, blk):
    reg = ndi.binary_dilation(blk, np.ones((3, 3), bool), iterations=16); _, (iy, ix) = distance_transform_edt(reg, return_indices=True)
    fill = gaussian_filter(rgb[iy, ix], (9, 9, 0)) * 0.74
    k = gaussian_filter(ndi.binary_dilation(blk, np.ones((3, 3), bool), iterations=7).astype(np.float32), 4)[..., None]
    return rgb * (1 - k) + fill * k

def heal(rgb, solid, blk, log=None):
    """rgb float32 HxWx3, solid = ground present, blk = black holes. Returns the healed rgb (float32)."""
    H, W = blk.shape; st = np.ones((3, 3), bool); blk0 = blk
    # a hole is a black patch with some body: the thin black line under a fence rail or along a wall foot is its contact shadow and stays
    yy, xx = np.mgrid[-4:5, -4:5]; disk = yy * yy + xx * xx <= 16
    blk = ndi.binary_dilation(ndi.binary_opening(blk, disk), st, iterations=4) & blk
    m = ndi.binary_dilation(blk, st, iterations=RIM) & solid
    avoid = ndi.binary_dilation(blk, st, iterations=RIM + 5) | ~solid
    I = np.pad(avoid.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))   # how much to avoid lies in a box, in one look-up
    box = lambda y0, y1, x0, x1: I[y1, x1] - I[y0, x1] - I[y1, x0] + I[y0, x0]
    old = [None]; out = rgb.copy(); lab, n = ndi.label(m, st); cnt = [0, 0]; lum = rgb.mean(-1)

    def patch(y0, y1, x0, x1, comp, tm, ts, depth):
        """comp: the part of a hole inside the box. A clean patch for all of it, or the box is halved and each half finds its own"""
        ring = ndi.binary_dilation(comp, st, iterations=9) & ~avoid[y0:y1, x0:x1]; h, w = y1 - y0, x1 - x0; best = None
        if ring.sum() >= 24: tm = rgb[y0:y1, x0:x1][ring].mean(0); ts = rgb[y0:y1, x0:x1][ring].std(0).mean()
        if tm is not None:
            size = max(h, w); dark = 0.55 * tm.mean()
            for kr, r in enumerate(RAD):
                for a in range(ANG):
                    t = 2 * math.pi * (a + 0.5 * (kr & 1)) / ANG; dy = int(round(math.sin(t) * r * size)); dx = int(round(math.cos(t) * r * size))
                    if y0 + dy < 0 or y1 + dy > H or x0 + dx < 0 or x1 + dx > W or box(y0 + dy, y1 + dy, x0 + dx, x1 + dx): continue
                    d = rgb[y0 + dy:y1 + dy, x0 + dx:x1 + dx][comp]
                    sc = np.abs(d.mean(0) - tm).sum() + 1.5 * abs(d.std(0).mean() - ts) + 0.6 * kr + 150 * (lum[y0 + dy:y1 + dy, x0 + dx:x1 + dx][comp] < dark).mean()   # no shadow, rail or stone carried in
                    if best is None or sc < best[0]: best = (sc, dy, dx, d.mean(0))
                if best is not None and best[0] < 9 and kr >= 1: break
        if best is None or best[0] > 38 or max(h, w) > BIG:   # under a tent or a house, or no clean ground near: the old soft fill (the prop's picture covers it)
            if old[0] is None: old[0] = soft_fill(rgb, blk0)
            k = np.clip(gaussian_filter(comp.astype(np.float32), 2.5) * 2, 0, 1)[..., None]
            out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - k) + old[0][y0:y1, x0:x1] * k; cnt[1] += 1; return
        _, dy, dx, dm = best; f = np.clip((gaussian_filter(comp.astype(np.float32), 2.5) - 0.5) * 2.4, 0, 1)[..., None]   # nothing at the rim, all of it 3 px in
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - f) + (rgb[y0 + dy:y1 + dy, x0 + dx:x1 + dx] + np.clip(tm - dm, -22, 22)) * f; cnt[0] += 1

    for i, sl in enumerate(ndi.find_objects(lab), 1):
        P = 10; y0 = max(0, sl[0].start - P); y1 = min(H, sl[0].stop + P); x0 = max(0, sl[1].start - P); x1 = min(W, sl[1].stop + P)
        patch(y0, y1, x0, x1, lab[y0:y1, x0:x1] == i, None, 0, 0)
    if log is not None: log.append((n, cnt[0], cnt[1]))
    return out
