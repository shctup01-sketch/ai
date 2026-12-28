# bushes, trees, stumps, logs, small stones and weeds whose root lands on a rock's picture: on screen they look stuck onto the stone. move them off or drop them.
# only o_*.bin changes here; footfix.py then redraws the collision of what is left.   usage: bushrock.py [write]
import json, re, sys, glob, os
import numpy as np
from PIL import Image

W = 'rpg/world'
J = json.load(open(f'{W}/props.json')); P = J['props']; NAMES = list(P)
PPM, SP, WK = 26.83, np.sin(0.5), 39.6 / 26.83
ROCK = re.compile(r'^(boulder|outcrop|crag|cliff|basalt|stalagmite|spire|column|pillar|obelisk)')
JIT = re.compile(r'^(stone|boulder|outcrop|pebbles|tuft|tall|fern|reed|flowers|shroom|stump|log|lily|thorns|basalt|snowdrift|bones)')
rock = np.array([bool(ROCK.match(P[n]['b'])) or P[n]['c'] in ('crag', 'cliff') for n in NAMES])
bush = np.array([P[n]['c'] in ('bush', 'tree') or re.match(r'^(stump|log|stone_|pebbles_|tuft|tall|fern|reed|flowers|shroom|grass|thorns|bones|weed|dry|sapling|shrub)', P[n]['b']) is not None for n in NAMES])   # small stones and weeds too: a pebble or tuft drawn on a boulder's face reads as growing out of it
def jit(p): return 0.36 if p['c'] in ('tree', 'bush') else 0.42 if JIT.match(p['b']) else 0
def i32(v): v &= 0xFFFFFFFF; return v - (1 << 32) if v >= 1 << 31 else v
def imul(a, b): return i32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))
def fac(p, x16, z16, bi, bj):          # the same per-spot size as the game (wBuild)
    j = jit(p)
    if not j: return 1.0
    h = imul(x16 + bi * 4099, 73856093) ^ imul(z16 + bj * 4099, 19349663); h = imul(h ^ ((h & 0xFFFFFFFF) >> 15), 0x2c1b3c6d); h ^= (h & 0xFFFFFFFF) >> 12
    return 1 - j * 0.42 + ((h & 0xFFFFFFFF) % 1000) / 1000 * j
PG = {}
def alpha(s):
    k = s[0]
    if k not in PG: PG[k] = np.array(Image.open(f'{W}/p{k}.webp').convert('RGBA'))[:, :, 3]
    return PG[k][s[2]:s[2] + s[4], s[1]:s[1] + s[3]]
AL = {}
blocks = {}
for f in glob.glob(f'{W}/o_*.bin'):
    bi, bj = map(int, re.findall(r'-?\d+', os.path.basename(f)))
    blocks[(bi, bj)] = np.fromfile(f, dtype=np.int16).reshape(-1, 3)
# every rock of the world, in screen px (x*PPM, z*SP*PPM), with its picture box
R = []
for (bi, bj), a in blocks.items():
    for i, x16, z16 in a:
        if not rock[i]: continue
        p = P[NAMES[i]]; f = fac(p, int(x16), int(z16), bi, bj); s = p['s']
        X = (bi * 256 + x16 / 16) * PPM; Y = (bj * 256 + z16 / 16) * SP * PPM
        R.append((X + s[5] * f / WK, Y + s[6] * f / WK, f, i, bj * 256 + z16 / 16))
R.sort(); RX = np.array([r[0] for r in R])
from scipy.spatial import cKDTree
def onrock(X, Y, z):
    lo = np.searchsorted(RX, X - 700); hi = np.searchsorted(RX, X + 1)
    for x0, y0, f, ri, rz in R[lo:hi]:
        if rz >= z or rz < z - 14: continue          # only rocks behind it, near enough to read as one clump
        s = P[NAMES[ri]]['s']; u = int((X - x0) * WK / f); v = int((Y - 4 - y0) * WK / f)
        if 0 <= u < s[3] and 0 <= v < s[4]:
            if ri not in AL: AL[ri] = alpha(s)
            if AL[ri][v, u] > 140: return True
    return False
# everything solid in the world, to keep a moved thing clear of it
SOL = np.array([P[n]['c'] not in ('deco', 'floor') and not re.match(r'^(pebbles|tuft|tall|fern|reed|flowers|shroom|grass|lily|moss|leaves|gravel)', P[n]['b']) for n in NAMES])
allp = []
for (bi, bj), a in blocks.items():
    for i, x16, z16 in a:
        if SOL[i]: allp.append((bi * 256 + x16 / 16, bj * 256 + z16 / 16))
KD = cKDTree(np.array(allp)); taken = []; DC = {}
def wet_or_rock(bi, bj, x, z):          # the ground itself: water or a pool
    if (bi, bj) not in DC: DC[(bi, bj)] = np.array(Image.open(f'{W}/d_{bi}_{bj}.png').convert('RGB'))
    d = DC[(bi, bj)]; j = int((z - bj * 256) * 2); i = int((x - bi * 256) * 2)
    if not (0 <= i < 512 and 0 <= j < 512): return True
    r, g, m = d[j, i]; return bool(r & 4) or m in (7, 8)
drop = {}; n = moved = 0
for (bi, bj), a in blocks.items():
    keep = np.ones(len(a), bool); b = a.copy()
    for k, (i, x16, z16) in enumerate(a):
        if not bush[i]: continue
        z = bj * 256 + z16 / 16; x = bi * 256 + x16 / 16; X = x * PPM
        if not onrock(X, z * SP * PPM, z): continue
        n += 1; ok = False
        # step it forward, off the stone, onto open ground clear of everything else
        for dz in np.arange(0.5, 8.01, 0.5):
            z2 = z + dz; zz = int(round((z2 - bj * 256) * 16))
            if zz >= 4096: break
            if onrock(X, z2 * SP * PPM, z2) or wet_or_rock(bi, bj, x, z2): continue
            near = [q for q in KD.query_ball_point((x, z2), 1.6) if abs(allp[q][0] - x) > 1e-3 or abs(allp[q][1] - z) > 1e-3]
            if near or any(abs(tx - x) < 1.6 and abs(tz - z2) < 1.6 for tx, tz in taken): continue
            b[k, 2] = zz; taken.append((x, z2)); ok = True; moved += 1; break
        if not ok: keep[k] = False
    if (b != a).any() or not keep.all(): drop[(bi, bj)] = b[keep]
print('on rock faces:', n, 'moved off', moved, 'dropped', n - moved)
if len(sys.argv) > 1 and sys.argv[1] == 'write':
    for (bi, bj), a in drop.items(): a.astype(np.int16).tofile(f'{W}/o_{bi}_{bj}.bin')
    print('written', len(drop), 'blocks')
