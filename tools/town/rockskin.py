# Where two rocks of a pile ran into each other, the picture of the front one was baked with a brown or black gash (the inside of the other).
# The gash is filled with the rock's own grey stone, keeping its facets: python3 tools/town/rockskin.py [write]   (previews to argv 'out=<png>')
import json, sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); WR = 'write' in sys.argv; o = [a[4:] for a in sys.argv if a.startswith('out=')]; D = 'rpg/town/'
argv, sys.argv = sys.argv, ['x']; import rockfix as R; sys.argv = argv
t = R.t; pg = {}; done = []; show = []
for n in [516, 517, 518, 519, 524, 526, 527, 529, 531, 1293, 1295, 1296, 1302, 1303, 1307]:
    if n in R.out: continue
    s = t['spr'][t['units'][n]['s']]; im = pg.setdefault(s[0], np.array(Image.open(D + 'a%d.webp' % s[0]).convert('RGBA')).astype(np.float32)); a = im[s[2]:s[2] + s[4], s[1]:s[1] + s[3]]; m = a[..., 3] > 128
    rgb = a[..., :3]; lum = rgb.mean(2); warm = ndi.gaussian_filter(rgb[..., 0] - rgb[..., 2], 1.2); L = ndi.gaussian_filter(lum, 1.0)
    bad = m & ((warm > 7) | (L < 20)); bad = ndi.binary_opening(bad, iterations=1); lab, k = ndi.label(bad); sz = np.bincount(lab.ravel()); keep = sz > 60; keep[0] = False; bad = ndi.binary_dilation(keep[lab], iterations=5) & m
    if bad.sum() < 80 or bad.sum() > m.sum() * 0.75: continue
    good = m & ~bad; old = a.copy(); w = good.astype(np.float32); sg = 9.0
    base = np.stack([ndi.gaussian_filter(rgb[..., c] * w, sg) for c in range(3)], 2); ww = ndi.gaussian_filter(w, sg); far = rgb[good].mean(0); base = (base + far * 0.02) / (ww + 0.02)[..., None]
    # the facets of the gash itself, as light and dark around its own mean; black holes have none, they get the grain of the good stone
    ref = ndi.gaussian_filter(lum * bad, 7) / np.maximum(ndi.gaussian_filter(bad.astype(np.float32), 7), 1e-3); fac = np.clip(L / np.maximum(ref, 26), 0.72, 1.18)
    yy, xx = np.where(good); rs = np.random.RandomState(n); gr = lum - ndi.gaussian_filter(lum, 1.5); q = rs.randint(0, len(yy), a.shape[:2]); grain = np.clip(ndi.gaussian_filter(gr[yy[q], xx[q]], 0.6) * 1.5, -9, 9)
    yb = np.where(m.any(1))[0]; v = (np.arange(a.shape[0]) - yb[0]) / max(1, np.ptp(yb)); dark = 1 - 0.28 * np.clip((v - 0.62) / 0.38, 0, 1)      # the foot of a rock lies in its own shade
    new = base * fac[..., None] * dark[:, None, None] + grain[..., None]; k = np.clip(ndi.gaussian_filter(bad.astype(np.float32), 2.0) * 1.15, 0, 1)[..., None] * m[..., None]
    a[..., :3] = np.clip(rgb * (1 - k) + new * k, 0, 255); done.append((n, s[0], int(bad.sum()))); show.append((n, old, a.copy()))
print(done)
if o:
    W = 1500; im = Image.new('RGB', (W, 1900), (90, 110, 80)); x = y = h = 0
    for n, p, q in show:
        for z in (p, q):
            c = Image.fromarray(z.astype(np.uint8)); 
            if x + c.width + 6 > W: x = 0; y += h + 6; h = 0
            im.paste(c, (x, y), c); x += c.width + 6; h = max(h, c.height)
    im.crop((0, 0, W, y + h)).save(o[0])
if WR:
    for i in {d[1] for d in done}: Image.fromarray(pg[i].astype(np.uint8)).save(D + 'a%d.webp' % i, quality=90, method=6, exact=False)
