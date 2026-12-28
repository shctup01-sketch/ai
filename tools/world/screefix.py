# python3 tools/world/screefix.py [write]
# Bare stony patches the ground was given around rocks (gen_c: "the turf is worn through around the stones") that have lost their rock:
# the rocks were thinned out of the hunting grounds later (fieldthin.py) but the worn patch stayed in the ground picture and in the
# ground material, a pale smudge with nothing on it. Every small soil/rock patch of the overworld with no rock, stone, cliff or built
# thing on or beside it is given back to the ground around it: the material (d_ blue) and the colour (g_), feathered at the rim.
import json, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
WRITE = len(sys.argv) > 1 and sys.argv[1] == 'write'
D = 'rpg/world'; P = json.load(open(D + '/props.json'))['props']; N = list(P)
SOIL, ROCK = 0, 3
# MATS=11 MAXA=200: the same for another ground (a puddle-sized bit of swamp floor out in the grass reads as a dark smear)
FIXM = tuple(int(x) for x in os.environ.get('MATS', '0,3').split(','))
KEEPC = {'rock', 'stone', 'crag', 'cliff', 'wall', 'bld', 'portal', 'gate', 'floor'}
LOW = 0.6                 # a stone lower than this is a slab in the grass: walked over, and it holds no worn patch
GHOST = 160               # blocked cells in one piece (40 m2): more is the land's own blocking
MAXA, NEAR = int(os.environ.get('MAXA', 900)), 5       # cells (0.25 m2 each): bigger is a road, a yard, a rock field; NEAR cells = 2.5 m around a kept thing
def load(bi, bj):
    f = '%s/d_%d_%d.png' % (D, bi, bj)
    return np.array(Image.open(f).convert('RGB')) if os.path.exists(f) else None
blocks = sorted(os.path.basename(f)[2:-4] for f in glob.glob(D + '/d_*.png'))
import collections; DBG = collections.Counter() if os.environ.get('DBG') else None
tot = 0; totc = 0; totg = 0; per = {}
for k in blocks:
    bi, bj = map(int, k.split('_'))
    if abs(bi) >= 20 or abs(bj) >= 20: continue   # the dungeons (blocks 31.. along the far row) are not fields: their blocking is the rooms' own
    if os.environ.get('ONLY') and k not in os.environ['ONLY'].split(','): continue
    c = load(bi, bj)
    if c is None: continue
    Mm = np.full((1536, 1536), 255, np.uint8); Bm = np.zeros((1536, 1536), bool)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a = c if (di, dj) == (0, 0) else load(bi + di, bj + dj)
            if a is None: continue
            Mm[(dj + 1) * 512:(dj + 2) * 512, (di + 1) * 512:(di + 2) * 512] = a[..., 2]; Bm[(dj + 1) * 512:(dj + 2) * 512, (di + 1) * 512:(di + 2) * 512] = (a[..., 0] & 1) == 1
    pts = []; im = Image.new('L', (1536, 1536), 0); dr = ImageDraw.Draw(im); im2 = Image.new('L', (1536, 1536), 0); dr2 = ImageDraw.Draw(im2)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            g = '%s/o_%d_%d.bin' % (D, bi + di, bj + dj)
            if not os.path.exists(g): continue
            for p, x, z in np.fromfile(g, dtype='<i2').reshape(-1, 3):
                pj = P[N[p]]; pts.append(((x / 16 + (di + 1) * 256) * 2, (z / 16 + (dj + 1) * 256) * 2, pj['b'])); gx = (x / 16 + (di + 1) * 256) * 2; gz = (z / 16 + (dj + 1) * 256) * 2; poly = pj.get('poly')
                low = pj['b'].startswith('stone_') and pj['t'] < LOW
                # what may hold a blocked spot: anything with a footprint that is not a weed, a bush, pebbles or a low slab
                if (pj['c'] not in ('deco', 'bush') or pj['b'].startswith('thorns')) and not low:
                    if poly and len(poly) > 2: dr2.polygon([(gx + u * 2, gz + v * 2) for u, v in poly], fill=255)
                    dr2.ellipse((gx - 3, gz - 3, gx + 3, gz + 3), fill=255)          # a trunk, a post: its foot
                if low or (pj['c'] not in KEEPC and not N[p].startswith('zz_') and not N[p].startswith('zn_')): continue
                if poly and len(poly) > 2: dr.polygon([(gx + u * 2, gz + v * 2) for u, v in poly], fill=255)
                dr.ellipse((gx - 2, gz - 2, gx + 2, gz + 2), fill=255)
    keep = ndi.binary_dilation(np.asarray(im) > 0, iterations=NEAR)
    # the land's own blocking (ridges, cliffs, water edges: large masses) keeps its stony foot as well
    Lb, nb = ndi.label(Bm, structure=np.ones((3, 3))); gh = np.zeros((1536, 1536), bool)
    if nb:
        ab = ndi.sum(Bm, Lb, range(1, nb + 1)); big = np.isin(Lb, 1 + np.flatnonzero(ab > 400)); keep |= ndi.binary_dilation(big, iterations=NEAR)
        # blocked spots nothing stands on (a rock taken away, pebbles and a slab left behind): opened
        solid = ndi.binary_dilation(np.asarray(im2) > 0, iterations=1); hs = ndi.maximum(solid, Lb, range(1, nb + 1)); so = ndi.find_objects(Lb)
        for i in range(nb):
            q = so[i]
            if ab[i] > GHOST or hs[i] or np.isin(Mm[q][Lb[q] == i + 1], (7, 8, 12)).mean() > 0.2 or q[0].start == 0 or q[1].start == 0 or q[0].stop == 1536 or q[1].stop == 1536: continue
            gh[q] |= Lb[q] == i + 1
            if DBG is not None and 512 <= (q[0].start + q[0].stop) / 2 < 1024 and 512 <= (q[1].start + q[1].stop) / 2 < 1024:
                cz, cx = (q[0].start + q[0].stop) / 2, (q[1].start + q[1].stop) / 2; nr = min(pts, key=lambda t: (t[0] - cx) ** 2 + (t[1] - cz) ** 2) if pts else None
                DBG[(int(np.bincount(Mm[q][Lb[q] == i + 1]).argmax()), nr[2] if nr and (nr[0] - cx) ** 2 + (nr[1] - cz) ** 2 < 16 else '-', 'S' if ab[i] <= 12 else 'M' if ab[i] <= 50 else 'L')] += int(ab[i])
    gh = gh[512:1024, 512:1024]; ng = int(gh.sum()); totg += ng; dirty = False
    if ng and WRITE: c[..., 0] = np.where(gh, c[..., 0] & 0xFE, c[..., 0]); dirty = True
    S = np.isin(Mm, FIXM); L, n = ndi.label(S, structure=np.ones((3, 3)))
    if not n:
        if dirty: Image.fromarray(c).save('%s/d_%d_%d.png' % (D, bi, bj), optimize=True)
        continue
    ar = ndi.sum(S, L, range(1, n + 1)); hit = ndi.maximum(keep, L, range(1, n + 1)); sl = ndi.find_objects(L); fix = np.zeros((1536, 1536), bool); cnt = 0
    for i in range(n):
        s = sl[i]
        if ar[i] > MAXA or hit[i] or s[0].start == 0 or s[1].start == 0 or s[0].stop == 1536 or s[1].stop == 1536: continue
        if s[0].stop <= 512 or s[0].start >= 1024 or s[1].stop <= 512 or s[1].start >= 1024: continue
        fix[s] |= L[s] == i + 1; cnt += 1
    if not cnt:
        if dirty: Image.fromarray(c).save('%s/d_%d_%d.png' % (D, bi, bj), optimize=True)
        continue
    per[k] = cnt; tot += cnt; totc += int(fix[512:1024, 512:1024].sum())
    if not WRITE: continue
    # material: each fixed cell takes the nearest material that is not a fixed cell and not soil/rock
    bad = fix | S; idx = ndi.distance_transform_edt(bad, return_distances=False, return_indices=True); Mn = Mm[idx[0], idx[1]]
    c[..., 2] = np.where(fix[512:1024, 512:1024], Mn[512:1024, 512:1024], c[..., 2]); Image.fromarray(c).save('%s/d_%d_%d.png' % (D, bi, bj), optimize=True)
    # colour: the worn colour reaches a little past the material patch; take the ground colour from outside it (wide smooth fill) and keep
    # half of the patch's own fine grain so it does not go flat
    gf = '%s/g_%d_%d.webp' % (D, bi, bj); G = np.asarray(Image.open(gf).convert('RGB')).astype(np.float32)
    m = ndi.binary_dilation(fix, iterations=3)[512:1024, 512:1024]; m2 = np.repeat(m, 2, axis=1).astype(np.float32)        # g is 1024 x 512: two px per cell across
    w = ndi.gaussian_filter(m2, (1.5, 3.0)); w = np.clip(w * 1.6, 0, 1)
    out = 1 - m2; num = np.stack([ndi.gaussian_filter(G[..., q] * out, (7, 14)) for q in range(3)], -1); den = ndi.gaussian_filter(out, (7, 14))[..., None]
    for _ in range(3):                                                    # holes wider than the blur: widen until every px has an answer
        if (den > 0.02).all(): break
        num = np.stack([ndi.gaussian_filter(num[..., q], (10, 20)) for q in range(3)], -1); den = ndi.gaussian_filter(den[..., 0], (10, 20))[..., None]
    fill = num / np.maximum(den, 1e-4); lo = np.stack([ndi.gaussian_filter(G[..., q], (2.5, 5)) for q in range(3)], -1); fill = fill + (G - lo) * 0.5
    G2 = G + (fill - G) * w[..., None]; Image.fromarray(np.clip(G2 + 0.5, 0, 255).astype(np.uint8)).save(gf, 'WEBP', quality=int(os.environ.get('Q', 90)), method=6)
print(totg, 'ghost blocked cells;', tot, 'orphan patches', totc, 'cells in', len(per), 'blocks', 'fixed' if WRITE else '(dry run)')
print(sorted(per.items(), key=lambda t: -t[1])[:12])
if DBG is not None: print(DBG.most_common(40))
