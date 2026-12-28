# extradeco2.py [write] : more low ground clutter (all deco: under 1 m, no collision) for the zones that had the least of it:
# the built dungeons (crypt, tower, prison floors were almost bare next to the cave dungeons) and 모래 폭풍 평원.
# Same placement rule as extradeco.py (jittered cluster grid, on the zone's own floor material, off blocked cells, clear of every
# existing prop), but the area is the zone's own cells (d_i_j.png G = zone id + 1) instead of a disc. Deterministic (seeded).
import json, os, sys, math, random, glob
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
D = 'rpg/world'; WRITE = 'write' in sys.argv
NAMES = list(json.load(open(D + '/props.json'))['props'].keys()); IDX = {n: i for i, n in enumerate(NAMES)}; ZN = [z['n'] for z in json.load(open(D + '/world.json'))['zones']]
JOBS = [  # zone name prefix, floor materials, cluster spacing m, [(prop prefix, weight)]
    dict(n='망자의 지하 묘실', m=(5,), sp=6.5, kinds=[('pebbles_grey', 5), ('bones', 4), ('web', 1)]),
    dict(n='물안개 탑', m=(5,), sp=6.5, kinds=[('pebbles_grey', 6), ('bones', 1)]),
    dict(n='성채 지하 감옥', m=(6,), sp=6.5, kinds=[('pebbles_dark', 5), ('bones', 3), ('pebbles_grey', 2)]),
    dict(n='모래 폭풍 평원', m=(2, 3), sp=10, kinds=[('pebbles_sand', 5), ('tuft_red', 3), ('bones', 0.6)])]
def variants(pfx): return [IDX[n] for n in NAMES if n.startswith(pfx + '_') and n[len(pfx) + 1:].isdigit()]
ALL = {}
for f in glob.glob(D + '/d_*.png'):
    k = os.path.basename(f)[2:-4]; of = '%s/o_%s.bin' % (D, k)
    if os.path.exists(of): ALL[k] = f
tot = 0
ONLY = [a for a in sys.argv[1:] if a != 'write']   # optional zone-name prefixes: run just those jobs
for J in JOBS:
    if ONLY and J['n'] not in ONLY: continue
    zids = [i for i, n in enumerate(ZN) if n.startswith(J['n'])]
    for zid in zids:
        rnd = random.Random(sum(map(ord, ZN[zid]))); kinds = [(variants(p), w) for p, w in J['kinds']]; ws = np.array([w for _, w in kinds], float); ws /= ws.sum(); B = {}
        for k, f in ALL.items():
            a = np.asarray(Image.open(f).convert('RGB'))
            if not (a[..., 1] == zid + 1).any(): continue
            bi, bj = map(int, k.split('_')); B[(bi, bj)] = dict(k=k, Z=a[..., 1] == zid + 1, M=a[..., 2], blk=(a[..., 0] & 1) > 0, o=np.fromfile('%s/o_%s.bin' % (D, k), dtype='<i2').reshape(-1, 3), add=[])
        if not B: continue
        pts = [(bi * 256 + x / 16, bj * 256 + z / 16) for (bi, bj), b in B.items() for _, x, z in b['o']]; T = cKDTree(np.array(pts)) if pts else None
        def ok(x, z, clear):
            b = B.get((int(x // 256), int(z // 256)))
            if not b: return False
            i = int((x - (x // 256) * 256) * 2); j = int((z - (z // 256) * 256) * 2)
            if not (3 <= i < 509 and 3 <= j < 509): return False
            if not b['Z'][j, i] or (~np.isin(b['M'][j - 2:j + 3, i - 2:i + 3], J['m'])).any() or b['blk'][j - 3:j + 4, i - 3:i + 4].any(): return False
            return T is None or not T.query_ball_point((x, z), clear)
        sp = J['sp']; nc = 0
        for (bi, bj), b in sorted(B.items()):
            for gx in np.arange(bi * 256, bi * 256 + 256, sp):
                for gz in np.arange(bj * 256, bj * 256 + 256, sp):
                    x = gx + rnd.uniform(-0.45, 0.45) * sp; z = gz + rnd.uniform(-0.45, 0.45) * sp
                    if rnd.random() < 0.3 or not ok(x, z, 2.6): continue
                    nc += 1; n = rnd.choice((1, 2, 2, 3, 3, 4)); here = []
                    for _ in range(n * 3):
                        if len(here) >= n: break
                        a = rnd.uniform(0, 6.283); d = 0 if not here else rnd.uniform(0.9, 2.6); px, pz = x + math.cos(a) * d, z + math.sin(a) * d
                        if any(math.hypot(px - qx, pz - qz) < 0.9 for qx, qz in here) or not ok(px, pz, 2.0): continue
                        vs = kinds[np.searchsorted(np.cumsum(ws), rnd.random())][0]; p = rnd.choice(vs); here.append((px, pz))
                        ci, cj = int(px // 256), int(pz // 256); B[(ci, cj)]['add'].append((p, round((px - ci * 256) * 16), round((pz - cj * 256) * 16)))
        n_add = sum(len(b['add']) for b in B.values()); tot += n_add
        print('%s: %d clusters, %d props over %d blocks' % (ZN[zid], nc, n_add, len(B)))
        if WRITE:
            for b in B.values():
                if b['add']: np.concatenate([b['o'], np.array(b['add'], dtype='<i2')]).astype('<i2').tofile('%s/o_%s.bin' % (D, b['k']))
print('total', tot, '(written)' if WRITE else '(dry run)')
