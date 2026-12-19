# things standing inside a building / gate / big structure footprint: python3 phys3.py [write]
import json, os, sys, collections
import numpy as np
P = json.load(open('rpg/world/props.json'))['props']; vals = list(P.values()); names = list(P.keys())
W = json.load(open('rpg/world/world.json'))
def inpoly(px, pz, Q):
    c = False; n = len(Q)
    for i in range(n):
        x0, z0 = Q[i]; x1, z1 = Q[(i + 1) % n]
        if (z0 > pz) != (z1 > pz) and px < x0 + (x1 - x0) * (pz - z0) / (z1 - z0): c = not c
    return c
SOLID = ('bld', 'portal', 'gate')
cnt = collections.Counter(); ex = collections.defaultdict(list); tot = 0; files = 0
for k in W['blocks']:
    f = 'rpg/world/o_%s.bin' % k
    if not os.path.exists(f): continue
    o = np.fromfile(f, dtype='<i2'); bi, bj = map(int, k.split('_'))
    big = []
    for i in range(0, len(o) - 2, 3):
        p = vals[o[i]]
        if p['c'] in SOLID and p.get('poly'):
            x = o[i + 1] / 16; z = o[i + 2] / 16; Q = p['poly']; cx = sum(q[0] for q in Q) / len(Q); cz = sum(q[1] for q in Q) / len(Q)
            big.append((i, x, z, [(x + cx + (q[0] - cx) * 0.85, z + cz + (q[1] - cz) * 0.85) for q in Q], p['b']))
    if not big: continue
    keep = []; d = 0
    for i in range(0, len(o) - 2, 3):
        p = vals[o[i]]; x = o[i + 1] / 16; z = o[i + 2] / 16; hit = None
        if p['c'] not in SOLID and p['c'] != 'wall' and p['c'] != 'floor':
            for (j, bx, bz, Q, bn) in big:
                if j != i and abs(x - bx) < 30 and abs(z - bz) < 30 and inpoly(x, z, Q): hit = bn; break
        if hit:
            cnt[(p['b'], hit)] += 1; d += 1
            if len(ex[(p['b'], hit)]) < 2: ex[(p['b'], hit)].append((round(bi * 256 + x), round(bj * 256 + z)))
        else: keep.append(i)
    tot += d
    if d and len(sys.argv) > 1:
        idx = np.array(keep, dtype=np.int64); np.stack([o[idx], o[idx + 1], o[idx + 2]], 1).astype('<i2').ravel().tofile(f); files += 1
print('inside structures', tot, 'files', files)
for (b, h), n in sorted(cnt.items(), key=lambda t: -t[1])[:60]: print(b, 'in', h, n, ex[(b, h)])
