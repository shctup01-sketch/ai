# extradeco.py [write] : scatter extra low ground clutter (pebbles, small stones, bones: all under 1 m, so no collision is needed,
# the same rule footfix.py uses) over the bare salt pan of 소금 호수 (sand-material flats and the salt shallows) and the sand of 해안 모래밭, appending to the o_ files.
# Points sit on the zone's own ground material, off blocked cells and clear of every existing prop. Deterministic (seeded).
import json, os, sys, math, random
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
D = 'rpg/world'; WRITE = 'write' in sys.argv
NAMES = list(json.load(open(D + '/props.json'))['props'].keys()); IDX = {n: i for i, n in enumerate(NAMES)}
SALT, SAND = 14, 2
JOBS = [  # zone centre, radius m, ground material, cluster spacing m, [(prop prefix, weight)]
    dict(n='소금 호수', c=(1638, 2658), r=260, m=(SAND, SALT), sp=12, kinds=[('pebbles_salt', 6), ('stone_salt', 3), ('bones', 0.7)]),
    dict(n='해안 모래밭', c=(-326, 170), r=330, m=(SAND,), sp=11, kinds=[('pebbles_sand', 5), ('stone_sand', 3), ('pebbles_temp', 1.5), ('bones', 0.3)])]
def variants(pfx): return [IDX[n] for n in NAMES if n.startswith(pfx + '_') and n[len(pfx) + 1:].isdigit()]
tot = 0
for J in JOBS:
    rnd = random.Random(sum(map(ord, J['n'])))
    cx, cz = J['c']; R = J['r']; kinds = [(variants(p), w) for p, w in J['kinds']]; ws = np.array([w for _, w in kinds]); ws /= ws.sum()
    B = {}
    for bi in range(int((cx - R) // 256), int((cx + R) // 256) + 1):
        for bj in range(int((cz - R) // 256), int((cz + R) // 256) + 1):
            k = '%d_%d' % (bi, bj); f = '%s/d_%s.png' % (D, k); of = '%s/o_%s.bin' % (D, k)
            if not os.path.exists(f) or not os.path.exists(of): continue
            a = np.asarray(Image.open(f).convert('RGB')); B[(bi, bj)] = dict(k=k, M=a[..., 2], blk=(a[..., 0] & 1) > 0, o=np.fromfile(of, dtype='<i2').reshape(-1, 3), add=[])
    pts = [(bi * 256 + x / 16, bj * 256 + z / 16) for (bi, bj), b in B.items() for _, x, z in b['o']]
    T = cKDTree(np.array(pts)) if pts else None
    def ok(x, z, clear):
        b = B.get((int(x // 256), int(z // 256)))
        if not b: return False
        i = int((x - (x // 256) * 256) * 2); j = int((z - (z // 256) * 256) * 2)
        if not (2 <= i < 510 and 2 <= j < 510): return False
        M = b['M'][j - 2:j + 3, i - 2:i + 3]; K = b['blk'][j - 3:j + 4, i - 3:i + 4]
        if (~np.isin(M, J['m'])).any() or K.any(): return False
        return T is None or not T.query_ball_point((x, z), clear)
    # cluster centres: a jittered grid over the disc
    sp = J['sp']; placed = []; nc = 0
    for gx in np.arange(cx - R, cx + R, sp):
        for gz in np.arange(cz - R, cz + R, sp):
            x = gx + rnd.uniform(-0.45, 0.45) * sp; z = gz + rnd.uniform(-0.45, 0.45) * sp
            if math.hypot(x - cx, z - cz) > R or rnd.random() < 0.3 or not ok(x, z, 3.0): continue
            nc += 1; n = rnd.choice((1, 2, 2, 3, 3, 4)); here = []
            for _ in range(n * 3):
                if len(here) >= n: break
                a = rnd.uniform(0, 6.283); d = 0 if not here else rnd.uniform(0.9, 2.6); px, pz = x + math.cos(a) * d, z + math.sin(a) * d
                if any(math.hypot(px - qx, pz - qz) < 0.9 for qx, qz in here) or not ok(px, pz, 2.2): continue
                vs = kinds[np.searchsorted(np.cumsum(ws), rnd.random())][0]; p = rnd.choice(vs); here.append((px, pz))
                bi, bj = int(px // 256), int(pz // 256); B[(bi, bj)]['add'].append((p, round((px - bi * 256) * 16), round((pz - bj * 256) * 16)))
            placed += here
    n_add = sum(len(b['add']) for b in B.values()); tot += n_add
    print('%s: %d clusters, %d props over %d blocks' % (J['n'], nc, n_add, len(B)))
    if WRITE:
        for b in B.values():
            if b['add']: np.concatenate([b['o'], np.array(b['add'], dtype='<i2')]).astype('<i2').tofile('%s/o_%s.bin' % (D, b['k']))
print('total', tot, '(written)' if WRITE else '(dry run)')
