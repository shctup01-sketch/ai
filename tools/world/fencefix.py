# fencefix.py [write] : the wrought-iron fence's fine footprint (foot.json) used to be its two stone posts only, so the run of bars between
# them did not block. foot.json now has the whole run as one strip; this stamps that strip into the finished blocks' collision
# (d_i_j.png, R bit0) for every placed ironfence, adding cells only (footfix.py is a run-once tool and must not be re-run over the world).
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
D = 'rpg/world'; HERE = os.path.dirname(os.path.abspath(__file__)); WRITE = 'write' in sys.argv
NAMES = list(json.load(open(D + '/props.json'))['props'].keys()); FOOT = json.load(open(HERE + '/foot.json'))
IDS = {i: FOOT[n] for i, n in enumerate(NAMES) if n.startswith('ironfence_')}
W = json.load(open(D + '/world.json')); tot = nb = nf = 0
for k in W['blocks']:
    f = '%s/d_%s.png' % (D, k)
    if not os.path.exists(f): continue
    bi, bj = map(int, k.split('_')); im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); c = 0
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            of = '%s/o_%d_%d.bin' % (D, bi + di, bj + dj)
            if not os.path.exists(of): continue
            for p, x, z in np.fromfile(of, dtype='<i2').reshape(-1, 3):
                if int(p) not in IDS: continue
                ox = (x / 16 + di * 256) * 2; oz = (z / 16 + dj * 256) * 2
                if not (-30 < ox < 542 and -30 < oz < 542): continue
                for poly in IDS[int(p)]: d.polygon([(ox + a * 2, oz + b * 2) for a, b in poly], fill=255, outline=255)
                c += di == 0 and dj == 0
    if not c and not np.asarray(im).any(): continue
    a = np.array(Image.open(f).convert('RGB')); R = a[..., 0]; add = (np.asarray(im) > 0) & ((R & 1) == 0); nf += c
    if add.any():
        nb += 1; tot += int(add.sum())
        if WRITE: a[..., 0] = R | add.astype(np.uint8); Image.fromarray(a).save(f, optimize=True)
print('fences', nf, 'blocks changed', nb, 'cells added', tot, '(written)' if WRITE else '(dry run)')
