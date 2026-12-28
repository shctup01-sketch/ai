# second overlap pass, for what overlapfix.py leaves alone: plants and wood lying into each other
# (a bush sitting on the end of a fallen log, a boulder pushed into a giant mushroom's stem, a stump inside a bush,
# wheat growing out of a tree trunk). Rock against rock stays: crags, outcrops and boulders massed together are how a
# rock field lies. The smaller of the pair goes; a tree is never the one taken out.
#   python3 overlapfix2.py [write]     then footfix.py re-stamps the collision (see overlapfix.py)
import json, os, sys, re, collections
import numpy as np
from scipy.spatial import cKDTree
D = 'rpg/world'
P = json.load(open(D + '/props.json'))['props']; NAMES = list(P.keys()); W = json.load(open(D + '/world.json'))
def rad(n):
    p = P[n]
    if p.get('rad'): return p['rad']
    if p.get('poly'): Q = np.array(p['poly']); return float(np.sqrt(((Q - Q.mean(0)) ** 2).sum(1)).mean())
    return p['s'][3] / 39.6 * 0.3
BASE = [re.sub(r'_\d+$', '', P[n]['b']) for n in NAMES]; CLS = [P[n]['c'] for n in NAMES]; R = np.array([rad(n) for n in NAMES])
ROCK = re.compile(r'^(crag|cliff|outcrop|boulder|stone)'); WOOD = re.compile(r'^(log|stump)'); SOFT = re.compile(r'^(bush|wheat|thorns|haystack)')
def kind(q):
    b = BASE[q]
    if CLS[q] == 'tree': return 'tree'
    if WOOD.match(b): return 'wood'
    if SOFT.match(b) or CLS[q] == 'bush': return 'soft'
    if ROCK.match(b): return 'rock'
    return None
K = [kind(q) for q in range(len(NAMES))]
# which pairs are wrong when they overlap, and who goes: (kind a, kind b) -> the kind that is dropped (None: the smaller)
RULE = {('tree', 'wood'): 'wood', ('tree', 'soft'): 'soft', ('tree', 'rock'): None, ('wood', 'wood'): None, ('wood', 'soft'): 'soft',
        ('wood', 'rock'): None, ('soft', 'soft'): None, ('soft', 'rock'): 'soft'}
inst = []
for k in W['blocks']:
    f = '%s/o_%s.bin' % (D, k)
    if not os.path.exists(f): continue
    bi, bj = map(int, k.split('_')); o = np.fromfile(f, dtype='<i2').reshape(-1, 3)
    for i, (p, x, z) in enumerate(o): inst.append((k, i, int(p), bi * 256 + x / 16, bj * 256 + z / 16))
p = np.array([q[2] for q in inst]); X = np.array([[q[3], q[4]] for q in inst]); r = R[p]; kk = [K[q] for q in p]
T = cKDTree(X); drop = np.zeros(len(p), bool); C = collections.Counter()
for i in np.argsort(-r):
    if drop[i] or kk[i] is None: continue
    for j in T.query_ball_point(X[i], r[i] + 4.0):
        if j == i or drop[j] or kk[j] is None: continue
        a, b = kk[i], kk[j]; key = (a, b) if (a, b) in RULE else (b, a)
        if key not in RULE: continue
        if BASE[p[i]] == BASE[p[j]] == 'thorns': continue   # a thicket is thorn patches grown together
        # a tree is drawn round its trunk: only what reaches in to the trunk counts, not the canopy above it
        ri = r[i] * (0.45 if a == 'tree' else 1); rj = r[j] * (0.45 if b == 'tree' else 1)
        # rocks lean on rocks and on trees' roots: only one sunk well into the other is wrong
        lim = (ri + rj) * (0.5 if 'rock' in (a, b) else 0.7)
        if np.hypot(*(X[j] - X[i])) >= lim: continue
        who = RULE[key]
        loser = (j if b == who else i) if who else (j if r[j] <= r[i] else i)
        if K[p[loser]] == 'tree': continue
        if K[p[loser]] == 'rock' and r[loser] > 1.6: continue   # a big rock stays put; the smaller thing beside it was dropped above already
        drop[loser] = True; C[(BASE[p[i]], BASE[p[j]], BASE[p[loser]])] += 1
        if loser == i: break
print('instances', len(p), 'dropped', int(drop.sum()))
for k, v in C.most_common(25): print(v, k)
if 'write' in sys.argv:
    byk = collections.defaultdict(set)
    for i in np.nonzero(drop)[0]: byk[inst[i][0]].add(inst[i][1])
    for k, s in byk.items():
        f = '%s/o_%s.bin' % (D, k); o = np.fromfile(f, dtype='<i2').reshape(-1, 3); keep = [i for i in range(len(o)) if i not in s]; o[keep].astype('<i2').tofile(f)
