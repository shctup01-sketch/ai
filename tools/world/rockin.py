# Small things standing inside a rock (their foot is within the outline of a boulder, an outcrop or a spire): stones, stumps, smaller boulders,
# bushes, pebbles and grass. They showed as little rocks stuck in or on the big one, or were hidden in it for nothing. python3 rockin.py [write]
# (run before solidfix.py, which stamps the collision). Trees on rocks, and the rock walls themselves (cliff, crag) stay as they are.
import json, os, re, sys, collections
import numpy as np
from scipy.spatial import cKDTree
D = 'rpg/world'; P = json.load(open(D + '/props.json'))['props']; N = list(P); W = json.load(open(D + '/world.json')); WR = 'write' in sys.argv
BIG = re.compile(r'^(outcrop|boulder|spire|basalt|zz_lm_searock)'); C = [P[n]['c'] for n in N]; B = [P[n]['b'] for n in N]
SMALL = [c in ('deco', 'bush') or (c == 'stone' and re.match(r'^(stone_|stump)', b) is not None) or b.startswith('boulder') for c, b in zip(C, B)]
def poly(n):
    p = P[n].get('poly')
    if not p or len(p) < 3: return None
    p = np.array(p, float); c = p.mean(0); return c + (p - c) * 0.9
F = [poly(n) if BIG.match(b) else None for n, b in zip(N, B)]; A = [0 if f is None else np.ptp(f, 0).prod() for f in F]
def inside(q, P2):
    x, y = q; r = False; j = len(P2) - 1
    for i in range(len(P2)):
        (xi, yi), (xj, yj) = P2[i], P2[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: r = not r
        j = i
    return r
I = []; O = {}
for k in W['blocks']:
    f = '%s/o_%s.bin' % (D, k)
    if not os.path.exists(f): continue
    bi, bj = map(int, k.split('_')); O[k] = np.fromfile(f, '<i2').reshape(-1, 3); I += [(k, i, int(p), bi * 256 + x / 16, bj * 256 + z / 16) for i, (p, x, z) in enumerate(O[k])]
X = np.array([[q[3], q[4]] for q in I]); T = cKDTree(X); out = set(); cnt = collections.Counter()
for i, q in enumerate(I):
    f = F[q[2]]
    if f is None or i in out: continue
    for j in T.query_ball_point(X[i], float(np.sqrt((f ** 2).sum(1)).max())):
        p = I[j][2]
        if j == i or j in out or not SMALL[p] or (B[p].startswith('boulder') and A[p] >= A[q[2]] * 0.7): continue
        if inside(X[j] - X[i], f): out.add(j); cnt[(C[p] if C[p] != 'stone' else re.sub('_.*', '', B[p]))] += 1
print('taken out', len(out), dict(cnt))
if WR:
    d = collections.defaultdict(list)
    for j in out: d[I[j][0]].append(I[j][1])
    for k, l in d.items(): np.delete(O[k], l, 0).astype('<i2').tofile('%s/o_%s.bin' % (D, k))
