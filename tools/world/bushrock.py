# bushes whose root lands on a rock's picture: on screen they look stuck into the stone. drop them.
# a bush has no collision, so only o_*.bin changes.   usage: bushrock.py [write]
import json, re, sys, glob, os
import numpy as np
from PIL import Image

W = 'rpg/world'
J = json.load(open(f'{W}/props.json')); P = J['props']; NAMES = list(P)
PPM, SP, WK = 26.83, np.sin(0.5), 39.6 / 26.83
ROCK = re.compile(r'^(boulder|outcrop|crag|cliff|basalt|stalagmite|spire|column|pillar|obelisk)')
JIT = re.compile(r'^(stone|boulder|outcrop|pebbles|tuft|tall|fern|reed|flowers|shroom|stump|log|lily|thorns|basalt|snowdrift|bones)')
rock = np.array([bool(ROCK.match(P[n]['b'])) or P[n]['c'] in ('crag', 'cliff') for n in NAMES])
bush = np.array([P[n]['c'] == 'bush' for n in NAMES])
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
drop = {}; n = 0
for (bi, bj), a in blocks.items():
    keep = np.ones(len(a), bool)
    for k, (i, x16, z16) in enumerate(a):
        if not bush[i]: continue
        z = bj * 256 + z16 / 16; X = (bi * 256 + x16 / 16) * PPM; Y = z * SP * PPM
        lo = np.searchsorted(RX, X - 700); hi = np.searchsorted(RX, X + 1)
        for x0, y0, f, ri, rz in R[lo:hi]:
            if rz >= z or rz < z - 14: continue          # only rocks behind it, near enough to read as one clump
            s = P[NAMES[ri]]['s']; u = int((X - x0) * WK / f); v = int((Y - 4 - y0) * WK / f)
            if 0 <= u < s[3] and 0 <= v < s[4]:
                if ri not in AL: AL[ri] = alpha(s)
                if AL[ri][v, u] > 140: keep[k] = False; break
    if not keep.all(): drop[(bi, bj)] = a[keep]; n += (~keep).sum()
print('bushes on rock faces:', n)
if len(sys.argv) > 1 and sys.argv[1] == 'write':
    for (bi, bj), a in drop.items(): a.astype(np.int16).tofile(f'{W}/o_{bi}_{bj}.bin')
    print('written', len(drop), 'blocks')
