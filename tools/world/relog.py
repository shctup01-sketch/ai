# swap the old procedural fallen logs (log_*: smooth cylinders) for the Meshy logs (zz_lg_log_*), in place, and move their collision:
#   python3 tools/world/relog.py [write]
# Each old log keeps its spot; the new one is picked from the old one's lean (a log drawn on a slant gets a leaning variant) and
# its position (so neighbours differ). Collision: the old outline's cells are opened where nothing else stands, the new outline stamped.
import json, os, sys, re, glob
import numpy as np
from PIL import Image, ImageDraw
D = 'rpg/world'; WRITE = 'write' in sys.argv
P = json.load(open(D + '/props.json'))['props']; NAMES = list(P); IDX = {n: i for i, n in enumerate(NAMES)}
OLD = {IDX[n] for n in NAMES if re.fullmatch(r'log_\d+', n)}
NEW = [n for n in NAMES if n.startswith('zz_lg_log_')]
FLAT = [n for n in NEW if n[-1] in '03']; LEAN = [n for n in NEW if n[-1] in '12']
def pick(old, x, z):
    w, h = P[NAMES[old]]['s'][3:5]; L = LEAN if h > w * 0.55 else FLAT
    return IDX[L[(x * 7 + z * 13) // 16 % len(L)]]
def outline(n, ox, oz, k=1.0):   # same footprint the game and landmarks.py use: the poly in metres, cells are 0.5 m
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); p = P[n]
    if p.get('poly'): d.polygon([(ox + a * 2 * k, oz + b * 2 * k) for a, b in p['poly']], fill=255)
    elif p.get('rad'): r = p['rad'] * 2; d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    return np.asarray(im) > 0
# a log only blocks its middle: a hunting field should not fill with walls of fallen trunks, but no one walks through the trunk itself
def core(n, ox, oz):
    Q = np.array(P[n]['poly']); c = Q.mean(0); im = Image.new('L', (512, 512), 0)
    ImageDraw.Draw(im).polygon([(ox + (c[0] + (a - c[0]) * 0.62) * 2, oz + (c[1] + (b - c[1]) * 0.45) * 2) for a, b in Q], fill=255); return np.asarray(im) > 0
if 'core' in sys.argv:   # already swapped: shrink the stamped outlines of the new logs to their core
    NEWI = {IDX[n] for n in NEW}; tot = 0
    for f in sorted(glob.glob(D + '/o_*.bin')):
        k = f[len(D) + 3:-4]; o = np.fromfile(f, '<i2').reshape(-1, 3); m = np.isin(o[:, 0], list(NEWI))
        if not m.any(): continue
        a = np.array(Image.open('%s/d_%s.png' % (D, k)).convert('RGB')); full = np.zeros((512, 512), bool); cr = full.copy(); keep = full.copy()
        for p, x, z in o[m]: full |= outline(NAMES[p], x / 8, z / 8); cr |= core(NAMES[p], x / 8, z / 8)
        for p, x, z in o[~m]:
            if P[NAMES[p]]['c'] not in ('deco', 'floor', 'bush', 'gate'): keep |= outline(NAMES[p], x / 8, z / 8)
        clr = full & ~cr & ~keep & ((a[..., 0] & 4) == 0); tot += int((clr & ((a[..., 0] & 1) > 0)).sum())
        a[..., 0] = np.where(clr, a[..., 0] & 0xFE, a[..., 0]); Image.fromarray(a).save('%s/d_%s.png' % (D, k), optimize=True)
    print('core: cells opened', tot); sys.exit()
tot = opened = stamped = nb = 0
for f in sorted(glob.glob(D + '/o_*.bin')):
    k = f[len(D) + 3:-4]; o = np.fromfile(f, '<i2').reshape(-1, 3).copy()
    m = np.isin(o[:, 0], list(OLD))
    if not m.any(): continue
    a = np.array(Image.open('%s/d_%s.png' % (D, k)).convert('RGB')); nb += 1
    olds = o[m].copy()
    for r in np.nonzero(m)[0]: o[r, 0] = pick(int(o[r, 0]), int(o[r, 1]), int(o[r, 2]))
    gone = np.zeros((512, 512), bool); keep = np.zeros((512, 512), bool)
    for p, x, z in olds: gone |= outline(NAMES[p], x / 8, z / 8)
    for p, x, z in o:
        n = NAMES[p]
        if P[n]['c'] in ('deco', 'floor', 'bush', 'gate'): continue
        keep |= outline(n, x / 8, z / 8)
    wet = (a[..., 0] & 4) > 0
    clr = gone & ~keep & ~wet; new = np.zeros((512, 512), bool)
    for p, x, z in o[m]: new |= core(NAMES[p], x / 8, z / 8)
    opened += int((clr & ~new & ((a[..., 0] & 1) > 0)).sum()); stamped += int((new & ((a[..., 0] & 1) == 0)).sum())
    a[..., 0] = np.where(clr, a[..., 0] & 0xFE, a[..., 0]); a[..., 0] = np.where(new, a[..., 0] | 1, a[..., 0]); tot += int(m.sum())
    if WRITE: o.astype('<i2').tofile(f); Image.fromarray(a).save('%s/d_%s.png' % (D, k), optimize=True)
print('logs', tot, 'blocks', nb, 'cells opened', opened, 'stamped', stamped, 'written' if WRITE else '(dry)')
