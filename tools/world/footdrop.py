# take the collision of props that were removed (overlapfix2.py) out of the finished blocks, and nothing else:
#   python3 footdrop.py <dir of the o_ files before the removal> [write]
# footfix.py rebuilds every footprint from scratch and is meant to run once on the generator's output; this only clears the
# cells under the removed props' own outlines (as footfix draws them) that no remaining prop covers, and leaves the ground's
# own blocking alone (water, and any cell whose surroundings are blocked by something that is not a prop).
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = 'rpg/world'; HERE = os.path.dirname(os.path.abspath(__file__)); OD = sys.argv[1]
P = json.load(open(D + '/props.json'))['props']; NAMES = list(P.keys()); FOOT = json.load(open(HERE + '/foot.json')); W = json.load(open(D + '/world.json'))
def load(d, k):
    f = '%s/o_%s.bin' % (d, k)
    return [tuple(map(int, q)) for q in np.fromfile(f, dtype='<i2').reshape(-1, 3)] if os.path.exists(f) else []
def near(d, k):
    bi, bj = map(int, k.split('_')); out = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for p, x, z in load(d, '%d_%d' % (bi + di, bj + dj)):
                gx = x / 16 + di * 256; gz = z / 16 + dj * 256
                if -30 < gx < 286 and -30 < gz < 286: out.append((p, gx * 2, gz * 2))
    return out
def stamp(L):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im)
    for p, ox, oz in L:
        n = NAMES[p]; pj = P[n]; c = pj['c']
        if c in ('deco', 'gate', 'floor') or c == 'bush' or pj['t'] < 1.0: continue
        if c != 'bld' and FOOT.get(n):
            for poly in FOOT[n]: d.polygon([(ox + a * 2, oz + b * 2) for a, b in poly], fill=255)
        elif pj.get('poly'): d.polygon([(ox + a * 2, oz + b * 2) for a, b in pj['poly']], fill=255)
        elif pj.get('rad'): r = pj['rad'] * 2 * (0.75 if c == 'tree' else 1); d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
tot = nb = 0
for k in W['blocks']:
    old = load(OD, k); new = load(D, k)
    if len(old) == len(new): continue
    gone = list((set_old := __import__('collections').Counter(old)) - __import__('collections').Counter(new))
    bi, bj = map(int, k.split('_')); Lg = [(p, x / 16 * 2, z / 16 * 2) for p, x, z in gone]
    Dm = stamp(Lg)
    if not Dm.any(): continue
    f = '%s/d_%s.png' % (D, k); a = np.array(Image.open(f).convert('RGB')); R = a[..., 0]; blk = (R & 1) == 1
    K = ndi.binary_dilation(stamp(near(D, k)), iterations=1)
    wet = (a[..., 2] == 7) | (a[..., 2] == 8) | ((R & 4) > 0)
    # blocking around the removed outline that no prop explains is the ground's (a rock wall, a bank): leave that outline alone
    lab, n = ndi.label(Dm); clr = np.zeros_like(Dm)
    for i in range(1, n + 1):
        m = lab == i; ring = ndi.binary_dilation(m, iterations=4) & ~m
        if (ring & blk & ~K).sum() > 0.25 * ring.sum(): continue
        clr |= m
    clr &= blk & ~K & ~wet
    if clr.any():
        nb += 1; tot += int(clr.sum())
        if 'write' in sys.argv: a[..., 0] = np.where(clr, R & np.uint8(0xFE), R); Image.fromarray(a).save(f, optimize=True)
print('blocks', nb, 'cells cleared', tot)
