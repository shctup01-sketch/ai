# things scattered into each other (a stalagmite stuck through a boulder, crates through a stalagmite, bones lying across a rock):
# the smaller one is taken out.   python3 overlapfix.py [write]      (run before footfix.py, which re-stamps collision from o_ files)
import json, os, sys, re
import numpy as np
from scipy.spatial import cKDTree
D = 'rpg/world'
P = json.load(open(D + '/props.json'))['props']; NAMES = list(P.keys()); W = json.load(open(D + '/world.json'))
def rad(n):
    p = P[n]
    if p.get('rad'): return p['rad']
    if p.get('poly'): Q = np.array(p['poly']); return float(np.sqrt(((Q - Q.mean(0)) ** 2).sum(1)).mean())
    return p['s'][3] / 39.6 * 0.3                       # no footprint: about a third of the picture's width
KEEP = re.compile(r'^(cliff|crag|outcrop|wall|barricade|bars|arch|cavegate|minegate|stairs|treasure|chest|dragonbones|giantbones|tent|campfire)')
MOVABLE = re.compile(r'^(stalagmite|crystal|boulder|bones|ribcage|supplies|barrel|crate|cart|eggs|totem|cage|lamp|vent|spire|pillar|column|brazier|coffin|rubble|weaponrack|shrine|sarcophagus|tomb)')
SKIP = re.compile(r'^(pebbles|tuft|tall|fern|reed|flowers|shroom|grass|lily|moss|leaves|gravel)')
R = np.array([rad(n) for n in NAMES], np.float32); CLS = [P[n]['c'] for n in NAMES]; BASE = [P[n]['b'] for n in NAMES]
inst = []   # (block key, index in file, prop, x, z)
for k in W['blocks']:
    f = '%s/o_%s.bin' % (D, k)
    if not os.path.exists(f): continue
    bi, bj = map(int, k.split('_')); o = np.fromfile(f, dtype='<i2').reshape(-1, 3)
    for i, (p, x, z) in enumerate(o): inst.append((k, i, int(p), bi * 256 + x / 16, bj * 256 + z / 16))
p = np.array([q[2] for q in inst]); X = np.array([[q[3], q[4]] for q in inst]); r = R[p]
solid = np.array([CLS[q] not in ('deco', 'floor') and not SKIP.match(BASE[q]) for q in p]); keeper = np.array([bool(KEEP.match(BASE[q])) or CLS[q] in ('bld', 'wall', 'gate', 'portal', 'tree', 'cliff', 'crag') for q in p])
mov = np.array([bool(MOVABLE.match(BASE[q])) and not SKIP.match(BASE[q]) for q in p])
POLY = [np.array(P[n]['poly'], np.float32) if P[n].get('poly') else None for n in NAMES]
def pdist(q, Q):
    # distance from point q to polygon Q (negative inside)
    a = Q; b = np.roll(Q, -1, 0); ab = b - a; t = np.clip(((q - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1); d = np.sqrt((((a + ab * t[:, None]) - q) ** 2).sum(1)).min()
    ins = False; x, y = q
    for (x0, y0), (x1, y1) in zip(a, b):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: ins = not ins
    return -d if ins else d
T = cKDTree(X); drop = np.zeros(len(p), bool)
# biggest first: whatever stands is kept, what pokes into it goes
order = np.argsort(-np.where(keeper, r + 100, r))
for i in order:
    if drop[i] or not (solid[i] or mov[i]): continue
    for j in T.query_ball_point(X[i], r[i] + 4.0):
        if j == i or drop[j] or not mov[j] or keeper[j]: continue
        d = np.hypot(*(X[j] - X[i]))
        # solids may stand shoulder to shoulder; bones and the like must not lie on them
        # (a boulder half sunk against a crag is how rock lies; only one stuck deep into another goes)
        lim = (r[i] + r[j]) * (0.55 if BASE[p[j]].startswith('boulder') else 0.8 if solid[j] else 0.95)
        if d < lim and (r[j] <= r[i] or keeper[i]): drop[j] = True
        # long things (a spiked barricade, a row of crates) are measured by their outline, not a circle
        elif POLY[p[i]] is not None and (r[j] <= r[i] or keeper[i]) and pdist(X[j] - X[i], POLY[p[i]]) < r[j] * (0.3 if BASE[p[j]].startswith('boulder') else 1.05): drop[j] = True
print('instances', len(p), 'dropped', int(drop.sum()))
import collections; print(collections.Counter(BASE[p[i]] for i in np.nonzero(drop)[0]).most_common(20))
if len(sys.argv) > 1:
    byk = collections.defaultdict(set)
    for i in np.nonzero(drop)[0]: byk[inst[i][0]].add(inst[i][1])
    for k, s in byk.items():
        f = '%s/o_%s.bin' % (D, k); o = np.fromfile(f, dtype='<i2').reshape(-1, 3); keep = [i for i in range(len(o)) if i not in s]; o[keep].astype('<i2').tofile(f)
