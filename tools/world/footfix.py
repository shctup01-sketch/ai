# re-stamp prop footprints into the finished blocks' collision (d_i_j.png, R bit0) without regenerating the world:
#   python3 footfix.py <old props.json> [write [dir of the o_ files the old collision was made from, when overlapfix.py has since thinned them]]
# The old footprints (whole-prop hull / radius, as gen_c drew them) are taken out, the ground's own blocking under them is
# filled in from the nearest cells outside, and the new ones are drawn: bushes and low things (top < 1 m) none, each
# part's own outline (foot.json) for everything but buildings, the rest as before.
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = 'rpg/world'; HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(open(sys.argv[1]))['props']; NEW = json.load(open(D + '/props.json'))['props']; FOOT = json.load(open(HERE + '/foot.json'))
NAMES = list(NEW.keys()); assert list(OLD.keys()) == NAMES
OD = sys.argv[3] if len(sys.argv) > 3 else D
W = json.load(open(D + '/world.json')); NOFOOT = ('deco', 'gate', 'floor')
def inst(k, d=D):
    bi, bj = map(int, k.split('_')); out = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            f = '%s/o_%d_%d.bin' % (d, bi + di, bj + dj)
            if not os.path.exists(f): continue
            o = np.fromfile(f, dtype='<i2').reshape(-1, 3)
            for p, x, z in o:
                gx = x / 16 + di * 256; gz = z / 16 + dj * 256
                if -30 < gx < 286 and -30 < gz < 286: out.append((int(p), gx * 2, gz * 2))
    return out
def stamp(L, new):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im)
    for p, ox, oz in L:
        n = NAMES[p]; pj = (NEW if new else OLD)[n]; c = pj['c']
        if c in NOFOOT: continue
        if new and (c == 'bush' or pj['t'] < 1.0): continue
        if new and c != 'bld' and FOOT.get(n):
            for poly in FOOT[n]: d.polygon([(ox + a * 2, oz + b * 2) for a, b in poly], fill=255)
        elif pj.get('poly'): d.polygon([(ox + a * 2, oz + b * 2) for a, b in pj['poly']], fill=255)
        elif pj.get('rad'): r = pj['rad'] * 2 * (0.75 if c == 'tree' else 1); d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
freed = added = 0; nb = 0
for k in W['blocks']:
    f = '%s/d_%s.png' % (D, k)
    if not os.path.exists(f): continue
    a = np.array(Image.open(f).convert('RGB')); R = a[..., 0]; blk = (R & 1) == 1; L = inst(k); LO = inst(k, OD) if OD != D else L
    if not L and not LO: continue
    of = stamp(LO, False); nf = stamp(L, True); ofd = ndi.binary_dilation(of, iterations=1)
    keep = ~ofd                                   # cells the old footprints did not touch: their blocking is the ground's own
    if keep.all(): continue
    if keep.any(): _, (ii, jj) = ndi.distance_transform_edt(~keep, return_indices=True); ground = blk[ii, jj]
    else: ground = np.zeros_like(blk)
    ground = np.where(keep, blk, ground)
    if int(k.split('_')[0]) * 256 > 6000:
        # dungeons: rock thinner than 4 m with nothing standing on it read as open floor, so it is opened (water and lava stay)
        mat = a[..., 2]; wet = (mat == 7) | (mat == 8) | ((R & 4) > 0); yy, xx = np.mgrid[-4:5, -4:5]; disk = xx * xx + yy * yy <= 16
        thick = ndi.binary_opening(ground, structure=disk); ground = ground & (thick | wet)
    else:
        # open land: the ragged apron of rock ground in front of a rock wall reads as open ground, so the edge of the ground's own blocking
        # is drawn back 3 m wherever nothing stands on it (thick mountain walls stay shut, water and lava stay shut)
        mat = a[..., 2]; yy, xx = np.mgrid[-6:7, -6:7]; disk = xx * xx + yy * yy <= 36
        inner = ndi.binary_erosion(ground, structure=disk, border_value=1); cov = ndi.binary_dilation(nf, iterations=2)
        wet = (mat == 7) | (mat == 8) | ((R & 4) > 0); ground = ground & (inner | wet | cov)
    nbk = ground | nf
    if (nbk != blk).any():
        nb += 1; freed += int((blk & ~nbk).sum()); added += int((nbk & ~blk).sum())
        if len(sys.argv) > 2: a[..., 0] = (R & np.uint8(0xFE)) | nbk.astype(np.uint8); Image.fromarray(a).save(f, optimize=True)
print('blocks changed', nb, 'cells freed', freed, 'added', added)  # run once, on the generator's d_ files
