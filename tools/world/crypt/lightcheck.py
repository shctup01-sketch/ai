# python3 tools/world/crypt/lightcheck.py [folder with h_*.webp, else rpg/world]
# The light of every fire on the bare floor round it, worked out as drawLight() of the page does (rpg/index.html): is it the same as if nothing were told of what stands there (h_*.webp),
# and is there an upright line of two metres and more along which it changes at once? Bare: no picture of a standing thing lies there. Ends with 1 if there is such a line, or a bare cell that is told of as high.
import json, math, os, sys
import numpy as np
from PIL import Image

W = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../rpg/world')); HD = sys.argv[1] if len(sys.argv) > 1 else W; SP, CP, PPM, UP = math.sin(0.5), math.cos(0.5), 26.83, 1.6
R = json.load(open(os.path.join(W, 'crypt5.json'), encoding='utf8')); P, N, BL = R['props'], R['names'], R['blocks']; put, pg = [], {}


def smooth(v): v = np.clip(v, 0, 1); return v * v * (3 - 2 * v)


def fall(a): q = np.sqrt(np.clip(a, 0, 1)) * 2.3; return np.where(a < 1, smooth((2.3 - q) / 2) / (1 + 2.25 * q * q), 0)


def alpha(e):
    s = e['s']
    if s[0] not in pg: pg[s[0]] = np.array(Image.open(os.path.join(W, f'p{s[0]}.webp')).convert('RGBA'))[..., 3]
    return pg[s[0]][s[2]:s[2] + s[4], s[1]:s[1] + s[3]]


def grid(k, d):                                 # what is told of a block: points below, 512 x 1024
    f = os.path.join(d, f'h_{(BL[k][2] or {}).get("n", k)}.webp'); return np.asarray(Image.open(f).convert('L'), np.float32) if os.path.exists(f) else np.zeros((512, 1024), np.float32)


for k in BL:
    i, j = map(int, k.split('_')); f = os.path.join(W, f'o_{(BL[k][2] or {}).get("n", k)}.bin')
    if os.path.exists(f): put += [(N[a], i * 256 + x / 16, j * 256 + z / 16) for a, x, z in np.fromfile(f, '<i2').reshape(-1, 3).tolist()]
fires = [(n, x, z, P[n]['lt']) for n, x, z in put if n in P and P[n].get('lt')]; stand = [(n, x, z) for n, x, z in put if n in P and P[n].get('c') != 'floor' and not any(P[n].get(q) for q in ('flat', 'gl', 'im', 'add'))]
lines = most = cells = 0; worst = []; at = (np.arange(4) + 0.5) / 4; H = {k: grid(k, HD) for k in BL}


def floor(i0, i1, j0, j1):                      # in these cells (a quarter of a metre by half a one): where nothing stands in the picture
    bare = np.ones((j1 - j0, i1 - i0), bool); X, Z = (np.arange(i0, i1)[:, None] + at).ravel() / 4, (np.arange(j0, j1)[:, None] + at).ravel() / 2
    for m, mx, mz in stand:
        e = P[m]; s = e['s']; k = e.get('ppm', PPM); q = mx + s[5] / k, mz + s[6] / k / SP
        if q[0] > X[-1] or q[0] + s[3] / k < X[0] or q[1] > Z[-1] or q[1] + s[4] / k / SP < Z[0]: continue
        u0, u1, v0, v1 = max(0, int((q[0] * 4 - i0))), min(i1 - i0, int((q[0] + s[3] / k) * 4 - i0) + 1), max(0, int(q[1] * 2 - j0)), min(j1 - j0, int((q[1] + s[4] / k / SP) * 2 - j0) + 1); a = alpha(e)
        u, v = np.floor((X[u0 * 4:u1 * 4] - q[0]) * k).astype(int), np.floor((Z[v0 * 4:v1 * 4] - q[1]) * k * SP).astype(int); ok = ((v >= 0) & (v < a.shape[0]))[:, None] & ((u >= 0) & (u < a.shape[1]))[None]
        bare[v0:v1, u0:u1] &= ((a[v.clip(0, a.shape[0] - 1)[:, None], u.clip(0, a.shape[1] - 1)[None]] > 24) & ok).reshape(v1 - v0, 4, u1 - u0, 4).mean((1, 3)) < 0.1
    return bare


high = 0
for k in H:                                     # the floor itself is never told of as high
    i, j = map(int, k.split('_')); high += int((floor(i * 1024, i * 1024 + 1024, j * 512, j * 512 + 512) & (H[k] > 4)).sum())
for n, x, z, l in fires:
    r = l[0] * 1.2 * PPM; big = r * 2.3 / PPM; i0, i1, j0, j1 = math.floor((x - big) * 4), math.ceil((x + big) * 4), math.floor((z - big) * 2), math.ceil((z + big) * 2); h = np.zeros((j1 - j0, i1 - i0), np.float32); bare = floor(i0, i1, j0, j1)
    for bj in range(j0 // 512, (j1 - 1) // 512 + 1):
        for bi in range(i0 // 1024, (i1 - 1) // 1024 + 1):
            if f'{bi}_{bj}' in H: a, b, c, d = max(j0, bj * 512), min(j1, bj * 512 + 512), max(i0, bi * 1024), min(i1, bi * 1024 + 1024); h[a - j0:b - j0, c - i0:d - i0] = H[f'{bi}_{bj}'][a - bj * 512:b - bj * 512, c - bi * 1024:d - bi * 1024]
    dx, dy = ((np.arange(i0, i1) + 0.5) / 4 - x) * PPM, ((np.arange(j0, j1) + 0.5) / 2 - z) * PPM * SP; up = np.where(h > l[1] * CP * PPM, (h - l[1] * CP * PPM) / CP * UP, 0); e = (2.5 if len(l) < 6 else l[5]) * (l[2] * 0.3 + l[3] * 0.59 + l[4] * 0.11) / 255; g = 1 / (r * 2.3) ** 2
    lit, free = e * fall((dx[None] ** 2 + ((dy[:, None] + h) / SP) ** 2 + up ** 2) * g), e * fall((dx[None] ** 2 + ((dy / SP) ** 2)[:, None]) * g); off = np.abs(lit - free) * bare; cells += int((off > 0.03).sum()); both = bare[:, 1:] & bare[:, :-1]
    jump = both & (np.abs(np.diff(lit, axis=1)) - np.abs(np.diff(free, axis=1)) > 0.05); run = np.zeros(jump.shape[1], int); long_ = np.zeros(jump.shape[1], int)
    for row in jump: run = (run + 1) * row; long_ = np.maximum(long_, run)
    c = int((long_ >= 4).sum()); lines += c; most = max(most, float(off.max()))
    if c or off.max() > 0.03: worst.append((round(float(off.max()), 2), c, n, round(x, 1), round(z, 1)))
print(f'높다고 적힌 맨바닥 칸 {high}'); print(f'불 {len(fires)}, 맨바닥에서 빛이 달라진 칸(0.25 x 0.5 m) {cells}, 가장 큰 차이 {most:.2f}, 곧은 세로 금 {lines}'); [print(*q) for q in sorted(worst)[::-1][:12]]; sys.exit(lines > 0 or high > 0)
