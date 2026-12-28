# boulders and outcrops scattered into a wall (palisade, fence, castle wall): on screen the stone sits half inside the stakes.
# each one is pushed straight out from the wall onto open ground (clear of other solids and water), or dropped if there is no room.
# only o_*.bin changes; run after overlapfix.py and before footfix.py.   usage: rockwall.py [write]
import json, re, sys, glob, os
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

W = 'rpg/world'
P = json.load(open(f'{W}/props.json'))['props']; NAMES = list(P)
ROCK = re.compile(r'^(boulder|outcrop)')
def rad(n):
    p = P[n]
    if p.get('rad'): return p['rad']
    if p.get('poly'): Q = np.array(p['poly']); return float(np.sqrt(((Q - Q.mean(0)) ** 2).sum(1)).mean())
    return p['s'][3] / 39.6 * 0.3
POLY = [np.array(P[n]['poly'], float) if P[n].get('poly') else None for n in NAMES]
wall = np.array([P[n]['c'] == 'wall' and POLY[k] is not None for k, n in enumerate(NAMES)])
rock = np.array([bool(ROCK.match(P[n]['b'])) for n in NAMES]); R = np.array([rad(n) for n in NAMES])
SOL = np.array([P[n]['c'] not in ('deco', 'floor') and not re.match(r'^(pebbles|tuft|tall|fern|reed|flowers|shroom|grass|lily|moss|leaves|gravel|stone)', P[n]['b']) for n in NAMES])

def near_pt(q, Q):   # nearest point of polygon Q's outline to q, and whether q is inside
    a = Q; b = np.roll(Q, -1, 0); ab = b - a; t = np.clip(((q - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-9), 0, 1); c = a + ab * t[:, None]
    d = np.sqrt(((c - q) ** 2).sum(1)); k = d.argmin(); ins = False; x, y = q
    for (x0, y0), (x1, y1) in zip(a, b):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: ins = not ins
    return c[k], d[k], ins

blocks = {}
for f in glob.glob(f'{W}/o_*.bin'):
    bi, bj = map(int, re.findall(r'-?\d+', os.path.basename(f))); blocks[(bi, bj)] = np.fromfile(f, dtype=np.int16).reshape(-1, 3)
inst = [(bi, bj, k, int(i), bi * 256 + x16 / 16, bj * 256 + z16 / 16) for (bi, bj), a in blocks.items() for k, (i, x16, z16) in enumerate(a)]
WL = [q for q in inst if wall[q[3]]]; WX = cKDTree(np.array([[q[4], q[5]] for q in WL]))
SL = [q for q in inst if SOL[q[3]]]; SX = cKDTree(np.array([[q[4], q[5]] for q in SL]))
DC = {}
def wet(x, z):
    bi, bj = int(np.floor(x / 256)), int(np.floor(z / 256))
    if (bi, bj) not in DC:
        f = f'{W}/d_{bi}_{bj}.png'; DC[(bi, bj)] = np.array(Image.open(f).convert('RGB')) if os.path.exists(f) else None
    d = DC[(bi, bj)]
    if d is None: return True
    r, g, m = d[int((z - bj * 256) * 2), int((x - bi * 256) * 2)]; return bool(r & 4) or m in (7, 8)
def wall_gap(x, z, r):   # smallest clearance to any wall outline (negative = inside one)
    g = 99.0
    for w in WX.query_ball_point((x, z), r + 12):
        q = WL[w]; c, d, ins = near_pt(np.array([x - q[4], z - q[5]]), POLY[q[3]]); g = min(g, -d if ins else d)
    return g

moved = dropped = 0; out = {k: a.copy() for k, a in blocks.items()}; gone = {k: set() for k in blocks}; taken = []
for bi, bj, k, i, x, z in inst:
    if not rock[i]: continue
    r = R[i]; lim = r * 1.05 + 0.4
    if wall_gap(x, z, r) >= lim: continue
    # the wall nearest to it, and the way out of it
    best = None
    for w in WX.query_ball_point((x, z), r + 12):
        q = WL[w]; v = np.array([x - q[4], z - q[5]]); c, d, ins = near_pt(v, POLY[q[3]])
        g = -d if ins else d
        if best is None or g < best[0]: best = (g, v - c if not ins else c - v, ins)
    n = best[1]; n = n / max(np.hypot(*n), 1e-6) if np.hypot(*n) > 1e-6 else np.array([0.0, 1.0])
    ok = False
    for sgn in (1, -1):
        for s in np.arange(0.5, 10.01, 0.5):
            x2, z2 = x + n[0] * s * sgn, z + n[1] * s * sgn
            if int(np.floor(x2 / 256)) != bi or int(np.floor(z2 / 256)) != bj: break
            if wall_gap(x2, z2, r) < lim or wet(x2, z2): continue
            if any(SL[o][3] != i or abs(SL[o][4] - x) > 1e-3 or abs(SL[o][5] - z) > 1e-3 for o in SX.query_ball_point((x2, z2), r * 0.8) if not wall[SL[o][3]]): continue
            if any(np.hypot(tx - x2, tz - z2) < r + tr for tx, tz, tr in taken): continue
            out[(bi, bj)][k, 1] = int(round((x2 - bi * 256) * 16)); out[(bi, bj)][k, 2] = int(round((z2 - bj * 256) * 16)); taken.append((x2, z2, r * 0.8)); ok = True; moved += 1; break
        if ok: break
    if not ok: gone[(bi, bj)].add(k); dropped += 1
print('rocks in walls: moved', moved, 'dropped', dropped)
if len(sys.argv) > 1 and sys.argv[1] == 'write':
    for key, a in out.items():
        if (a != blocks[key]).any() or gone[key]:
            keep = [j for j in range(len(a)) if j not in gone[key]]; a[keep].astype('<i2').tofile(f'{W}/o_{key[0]}_{key[1]}.bin')
