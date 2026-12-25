# python3 tools/world/fieldthin.py [write]
# Field hunting grounds (zone k == 0): fewer things in the way of a fight, the look kept.
#   - bushes and only really small stones (footprint under SMALL m2) stay where they are but stop blocking; anything bigger
#     (stumps, wide stones, every rock) keeps its full outline so no one is ever drawn standing on top of it;
#   - free-standing rocks (boulder/outcrop/crag/cliff) and thorn patches in a narrow gap (floor narrower than NARROW m) go;
#   - out on open ground rocks keep one every RKEEP metres (a landmark-ish feature now and then), thorns one every TKEEP;
#   - rock walls (any blocked mass bigger than WALLAREA cells: cliffs, canyon sides, water) are terrain and stay.
# Every removed rock leaves walk-over pebbles of its own stone at its spot, so the place keeps its theme.
import json, sys, re, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
WRITE = len(sys.argv) > 1 and sys.argv[1] == 'write'
D = 'rpg/world'; W = json.load(open(D + '/world.json')); P = json.load(open(D + '/props.json'))['props']; N = list(P); IDX = {n: i for i, n in enumerate(N)}
ZK = [z.get('k') for z in W['zones']]
NARROW, RKEEP, TKEEP, WALLAREA = 9.0, 14.0, 5.0, 3000
WALK = re.compile(r'^(stone_|bush)')
SMALL = 0.6
ROCK = re.compile(r'^(boulder_|outcrop_|crag_|cliff_)')
THORN = re.compile(r'^thorns')
KEEP = re.compile(r'^zz_')
VAR = {}
for n in N:
    m = re.match(r'(.+)_(\d+)$', n)
    if m: VAR.setdefault(m.group(1), []).append(n)
def debris_for(b):
    th = b.split('_', 1)[1] if '_' in b else 'grey'
    return 'pebbles_' + th if 'pebbles_' + th in VAR else 'pebbles_grey'
def mask(v, ox, oz):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im)
    if v.get('poly'): d.polygon([(ox + x * 2, oz + z * 2) for x, z in v['poly']], fill=255)
    elif v.get('rad'): r = v['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
rng = random.Random(11); tot = dict(walk=0, rm=0, deb=0, opened=0); per = {}; RMB = {}; out = {}
for k in W['blocks']:
    bi, bj = map(int, k.split('_'))
    if bi * 256 >= 6000: continue
    a = np.array(Image.open(f'{D}/d_{k}.png').convert('RGB')); zid = a[..., 1].astype(int) - 1
    fz = np.zeros(zid.shape, bool)
    for z in np.unique(zid):
        if 0 <= z < len(ZK) and ZK[z] == 0: fz |= zid == z
    if not fz.any(): continue
    o = np.fromfile(f'{D}/o_{k}.bin', dtype=np.int16).reshape(-1, 3); bl = (a[..., 0] & 1) == 1
    M = [None] * len(o)
    for i, (p, x, z) in enumerate(o):
        v = P[N[p]]
        if v.get('poly') or v.get('rad'): M[i] = mask(v, int(x) / 8, int(z) / 8)
    lab, nl = ndi.label(bl); area = np.bincount(lab.ravel()); big = np.isin(lab, np.where(area > WALLAREA)[0][1:] if nl else []) & bl
    dist = ndi.distance_transform_edt(~big) * 0.5
    half = ndi.maximum_filter(np.where(bl, 0, dist), size=21)
    keep = np.ones(len(o), bool); solid = np.ones(len(o), bool); keptR = []; keptT = []; deb = []
    order = sorted(range(len(o)), key=lambda i: -P[N[o[i][0]]]['t'])
    for i in order:
        p, x, z = map(int, o[i]); n = N[p]; v = P[n]; b = v['b']; cx, cz = int(x / 8), int(z / 8)
        if M[i] is None or not (0 <= cx < 512 and 0 <= cz < 512) or not fz[cz, cx] or KEEP.match(n): continue
        if WALK.match(b) and (b.startswith('bush') or M[i].sum() * 0.25 < SMALL): solid[i] = False; tot['walk'] += 1; continue
        isR, isT = ROCK.match(b), THORN.match(b)
        if not (isR or isT) or (M[i] & big).sum() > 0.3 * M[i].sum(): continue
        near = lambda L, r: any((x - q[0]) ** 2 + (z - q[1]) ** 2 < (r * 16) ** 2 for q in L)
        if half[cz, cx] < NARROW / 2: rm = True
        elif isR: rm = near(keptR, RKEEP) and not b.startswith(('crag_', 'cliff_'))
        else: rm = near(keptT, TKEEP)
        if rm:
            keep[i] = solid[i] = False; RMB[b] = RMB.get(b, 0) + 1
            if isR:
                dn = debris_for(b)
                if dn in VAR: deb.append((IDX[rng.choice(VAR[dn])], x, z))
        else: (keptR if isR else keptT).append((x, z))
    if solid.all(): continue
    rest = np.zeros_like(bl)
    for i in np.where(solid)[0]:
        if M[i] is not None: rest |= M[i]
    gone = np.zeros_like(bl)
    for i in np.where(~solid)[0]: gone |= M[i]
    op = bl & gone & ~rest & ~big & fz; tot['opened'] += int(op.sum()); a[..., 0] = np.where(op, a[..., 0] & 0xFE, a[..., 0])
    nr = int((~keep).sum()); tot['rm'] += nr; tot['deb'] += len(deb)
    o2 = np.concatenate([o[keep], np.array(deb, np.int16).reshape(-1, 3)])
    if nr:
        zn = W['zones'][int(np.bincount(zid[fz]).argmax())]['n']; per[zn] = per.get(zn, 0) + nr
    out[k] = (a, o2)
print(tot)
print(sorted(RMB.items(), key=lambda q: -q[1])[:20])
for z, n in sorted(per.items(), key=lambda q: -q[1])[:15]: print(' ', z, n)
if WRITE:
    for k, (a, o2) in out.items(): Image.fromarray(a).save(f'{D}/d_{k}.png', optimize=True); o2.astype(np.int16).tofile(f'{D}/o_{k}.bin')
    print('written', len(out), 'blocks')
else: print('dry run')
