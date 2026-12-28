# ghostblk.py [write] : small blocked specks of the overworld grid (d_i_j.png, R bit0) that no prop stands on or near and that are
# not part of the terrain's own blocking (ridge / water run far larger): invisible walls. With `write` they are opened.
import json, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = 'rpg/world'; props = json.load(open(D + '/props.json'))['props']; NAMES = list(props); out = []; tot = 0; WR = len(sys.argv) > 1 and sys.argv[1] == 'write'
for f in sorted(glob.glob(D + '/d_*.png')):
    k = os.path.basename(f)[2:-4]; bi, bj = map(int, k.split('_'))
    if abs(bi) >= 100 or abs(bj) >= 100: continue          # dungeons: the walls are in the tiles, not props
    a = np.array(Image.open(f).convert('RGB')); blk = (a[..., 0] & 1) == 1
    if not blk.any() or blk.all(): continue
    im = Image.new('L', (blk.shape[1], blk.shape[0]), 0); d = ImageDraw.Draw(im)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            g = '%s/o_%d_%d.bin' % (D, bi + di, bj + dj)
            if not os.path.exists(g): continue
            for p, x, z in np.fromfile(g, dtype='<i2').reshape(-1, 3):
                pj = props[NAMES[p]]; gx = (x / 16 + di * 256) * 2; gz = (z / 16 + dj * 256) * 2
                if not (-60 < gx < 572 and -60 < gz < 572): continue
                poly = pj.get('poly')
                if poly and len(poly) > 2: d.polygon([(gx + u * 2, gz + v * 2) for u, v in poly], fill=255)
                d.ellipse((gx - 3, gz - 3, gx + 3, gz + 3), fill=255)
    near = ndi.binary_dilation(np.asarray(im) > 0, iterations=4)          # 2 m around every prop
    L, n = ndi.label(blk, structure=np.ones((3, 3)))
    if not n: continue
    ar = ndi.sum(blk, L, range(1, n + 1)); hit = ndi.maximum(near, L, range(1, n + 1)); sl = ndi.find_objects(L); ch = False
    for i in range(n):
        s = sl[i]
        if ar[i] > 12 or hit[i] or s[0].start == 0 or s[1].start == 0 or s[0].stop == blk.shape[0] or s[1].stop == blk.shape[1]: continue
        out.append((k, int(ar[i]), (s[1].start + s[1].stop) / 4 + bi * 256, (s[0].start + s[0].stop) / 4 + bj * 256)); tot += ar[i]
        if WR: a[..., 0][L == i + 1] &= 0xFE; ch = True
    if ch: Image.fromarray(a).save(f, optimize=True)
print(len(out), 'specks', int(tot), 'cells', 'opened' if WR else '(dry run)')
import collections; print(collections.Counter(o[0] for o in out).most_common(10)); print(out[:8])
