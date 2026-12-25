# python3 tools/world/dunthin.py [write]
# Dungeons: fewer obstacles where people fight, the theme kept. Inside every dungeon floor (zone k == 4):
#   - a rock/crag/stalagmite/crystal standing out on open floor (away from the cave wall) is removed, except one every RKEEP metres
#     so a big room keeps a feature or two;
#   - any blocking prop in a narrow passage (floor narrower than NARROW m around it) is removed;
#   - along the walls, blockers are thinned to one per WALLGAP metres (they frame the room and stay out of the way).
# Every removed blocker leaves its theme on the floor instead: walk-over debris of the same stone (pebbles, scree, bones) at
# its spot, so the detail stays and only the collision goes. Cells only removed footprints covered are opened.
import json, os, sys, re, random
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
WRITE = len(sys.argv) > 1 and sys.argv[1] == 'write'
D = 'rpg/world'; W = json.load(open(D + '/world.json')); P = json.load(open(D + '/props.json'))['props']; N = list(P); IDX = {n: i for i, n in enumerate(N)}
ZK = [z.get('k') for z in W['zones']]
NARROW, RKEEP, WALLGAP, OPEN = 11.0, 26.0, 7.0, 3.2
CAND = re.compile(r'^(stalagmite|stone_|boulder_|outcrop_|crag_|cliff_|crystal_|spire_ice|ribcage|rubble_|supplies|cage|column_marble|pillar|shroom)')
KEEPALWAYS = re.compile(r'^(zz_lm_|pillar|column_marble|stairs_|wall_|bars_|chest|treasure|brazier|sarcoph|coffin|tomb|torch)')
DEBRIS = {'cave': 'pebbles_cave', 'lava': 'pebbles_lava', 'volc': 'pebbles_lava', 'obsid': 'pebbles_obsid', 'ice': 'pebbles_ice', 'dark': 'pebbles_dark', 'salt': 'pebbles_salt', 'grey': 'pebbles_grey'}
def debris_for(b):
    for k, v in DEBRIS.items():
        if b.endswith('_' + k): return v
    if b in ('stalagmite', 'shroom', 'shroom_glow') or b.startswith('crystal'): return 'pebbles_cave'
    if b in ('ribcage', 'cage'): return 'bones'
    return 'pebbles_grey'
VAR = {}
for n in N:
    m = re.match(r'(.+)_(\d+)$', n)
    if m: VAR.setdefault(m.group(1), []).append(n)
def mask(v, ox, oz):
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im)
    if v.get('poly'): d.polygon([(ox + x * 2, oz + z * 2) for x, z in v['poly']], fill=255)
    elif v.get('rad'): r = v['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
RMB = {}; rng = random.Random(7); tot = dict(blk=0, rm=0, deb=0, opened=0); per = {}
out = {}
for k in W['blocks']:
    bi, bj = map(int, k.split('_'))
    if bi * 256 < 6000: continue
    a = np.array(Image.open(f'{D}/d_{k}.png').convert('RGB')); zid = a[..., 1].astype(int) - 1
    dz = np.zeros(zid.shape, bool)
    for z in np.unique(zid):
        if 0 <= z < len(ZK) and ZK[z] == 4: dz |= zid == z
    if not dz.any(): continue
    o = np.fromfile(f'{D}/o_{k}.bin', dtype=np.int16).reshape(-1, 3); bl = (a[..., 0] & 1) == 1
    M = [None] * len(o); allp = np.zeros_like(bl)
    for i, (p, x, z) in enumerate(o):
        v = P[N[p]]
        if v.get('poly') or v.get('rad'): M[i] = mask(v, x / 8, z / 8); allp |= M[i]
    # the cave's walls are themselves crags and cliffs: everything blocked that joins one big mass is wall (kept); only obstacles
    # standing free on the floor (their own small blocked island) are thinned
    lab, nl = ndi.label(bl); area = np.bincount(lab.ravel()); big = np.isin(lab, np.where(area > 3000)[0][1:] if nl else []) & bl
    terr = big; dist = ndi.distance_transform_edt(~terr) * 0.5          # metres to the wall
    half = ndi.maximum_filter(np.where(bl, 0, dist), size=25)                                  # about half the floor width around a spot (12 m window)
    keep = np.ones(len(o), bool); kept = []; deb = []
    order = sorted(range(len(o)), key=lambda i: -P[N[o[i][0]]]['t'])       # tall ones decide first
    for i in order:
        p, x, z = map(int, o[i]); n = N[p]; v = P[n]; b = v['b']; cx, cz = int(x / 8), int(z / 8)
        if M[i] is None or not (0 <= cx < 512 and 0 <= cz < 512) or not dz[cz, cx] or (M[i] & big).sum() > 0.3 * M[i].sum() or KEEPALWAYS.match(n) or not CAND.match(b): continue
        tot['blk'] += 1; d0, h0 = dist[cz, cx], half[cz, cx]
        near = lambda r: any((x - q[0]) ** 2 + (z - q[1]) ** 2 < (r * 16) ** 2 for q in kept)
        rm = False
        if h0 < NARROW / 2 and b not in ('pillar',): rm = True                 # narrow passage: always clear
        elif d0 > OPEN: rm = near(RKEEP) or v['t'] < 1.0 or b.startswith(('stone_', 'boulder_'))   # out on the floor: a rare feature only
        else: rm = near(WALLGAP) and b != 'pillar'                             # against the wall: thinned
        if rm:
            keep[i] = False; dn = debris_for(b); RMB[b] = RMB.get(b, 0) + 1
            if dn in VAR: deb.append((IDX[rng.choice(VAR[dn])], x, z))
        else: kept.append((x, z))
    nr = int((~keep).sum())
    if not nr: continue
    rest = np.zeros_like(bl)
    for i in np.where(keep)[0]:
        if M[i] is not None: rest |= M[i]
    gone = np.zeros_like(bl)
    for i in np.where(~keep)[0]: gone |= M[i]
    op = bl & gone & ~rest & ~terr; tot['opened'] += int(op.sum()); a[..., 0] = np.where(op, a[..., 0] & 0xFE, a[..., 0])
    o2 = np.concatenate([o[keep], np.array(deb, np.int16).reshape(-1, 3)]); tot['rm'] += nr; tot['deb'] += len(deb)
    zn = W['zones'][int(np.bincount(zid[dz]).argmax())]['n']; per[zn] = per.get(zn, 0) + nr
    out[k] = (a, o2)
print(tot)
print(sorted(RMB.items(), key=lambda q: -q[1]))
for z, n in sorted(per.items(), key=lambda q: -q[1]): print(' ', z, n)
if WRITE:
    for k, (a, o2) in out.items(): Image.fromarray(a).save(f'{D}/d_{k}.png', optimize=True); o2.astype(np.int16).tofile(f'{D}/o_{k}.bin')
    print('written', len(out), 'blocks')
else: print('dry run')
