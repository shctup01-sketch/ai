#!/usr/bin/env python3
"""Where a knight's sword hand is in every picture of the body sheets. python3 tools/fx/khand.py [rpg folder] [-m <folder for test pictures>] -> prints the line KHD of rpg/index.html

The eight rows of a sheet show the same pose turned by 45 degrees each, through a known camera (tools/autorig/knight/render.html: 18 degrees wide, 15.34 game metres off, 0.5066 rad down on a point 1.38 m high).
The sword is a layer of its own (w_sword_basic_*.webp), so for each frame one straight line in space (end of the hilt, direction, 1.9 m long) is fitted to its eight pictures at once:
every point of the sword lies on the line, every point of the line lies on something drawn (sword, body or shield, which may hide it). The wide part, the guard, tells the hilt from the tip; the hand is 0.31 m from the end of the hilt.
-m: every picture with a ring round the place found, to be looked through."""
import json, sys, os, itertools
import numpy as np
from PIL import Image, ImageDraw
from multiprocessing import Pool
A = [a for a in sys.argv[1:]]; MK = A.pop(A.index('-m') + 1) if '-m' in A else None; A = [a for a in A if a != '-m']
R = A[0] if A else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg'); C = 192; WHO = ('knight_m', 'knight_f'); HAND = .31; LN = 1.9; K, CY, CD, PH = 39.63, 1.3805, 15.34, .5066
TH = np.arange(8) * np.pi / 4; CT, ST = np.cos(TH), np.sin(TH); L = json.load(open(R + '/chars/chars.json', encoding='utf8'))
files = lambda who, r: [f"{R}/{L[who]['dir']}{x}" for x in (f'{r}.webp', f'w_shield_wood_round_{r}.webp', f'w_sword_basic_{r}.webp')]
scale = lambda who, r: next(v for v in L[who]['ka'].values() if v['r'] == r).get('s', 1)      # how much wider the camera of this sheet was
def load(who, r):
    a = [np.asarray(Image.open(x).convert('RGBA')).astype(np.float32) for x in files(who, r)]; sw = (a[2][..., 3] > 40) & (a[2][..., :3].max(2) > 22)      # without its shadow, which is black
    op = (a[0][..., 3] > 200) | (a[1][..., 3] > 200) | sw; n = sw.shape[1] // C; return [m.reshape(8, C, n, C).transpose(2, 0, 1, 3) for m in (sw, op)]
def proj(P, s):                                                                 # (..., 3) across, up, forward of the body -> (..., 8, 2) in the cell of each direction
    x, y, z = P[..., 0:1], P[..., 1:2] - CY, P[..., 2:3]; X = x * CT + z * ST; Z = z * CT - x * ST; c, n = np.cos(PH), np.sin(PH); m = K / s / (1 - (y * n + Z * c) / CD / s); return np.stack([96 + X * m, 96 - (y * c - Z * n) * m], -1)
def near(m, mx=8):                                                              # distance to the nearest set point, cut at mx
    H, W = m.shape; ys, xs = np.nonzero(m); o = np.full((H, W), float(mx), np.float32)
    for dy, dx in itertools.product(range(-mx, mx + 1), repeat=2):
        d = np.hypot(dx, dy)
        if d < mx: Y, X = ys + dy, xs + dx; ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W); np.minimum.at(o, (Y[ok], X[ok]), d)
    return o
TS = np.linspace(.02, .98, 22)
class Frame:
    def __init__(f, sw, op, s, n=70):
        f.s = s; f.D = np.stack([near(o) for o in op]); q = np.random.RandomState(1); P = []
        for d in range(8):
            y, x = np.nonzero(sw[d])
            if len(y) > n: i = q.choice(len(y), n, False); y, x = y[i], x[i]
            P.append(np.stack([x + .5, y + .5], -1).astype(float))
        N = max(1, max(map(len, P))); f.X = np.zeros((8, N, 2)); f.M = np.zeros((8, N))
        for d, p in enumerate(P): f.X[d, :len(p)] = p; f.M[d, :len(p)] = 1
    def res(f, q):
        u = q[3:6] / np.linalg.norm(q[3:6]); a, b = proj(np.stack([q[:3], q[:3] + u * LN]), f.s); ab = b - a; l2 = (ab ** 2).sum(-1) + 1e-6; t = np.clip(((f.X - a[:, None]) * ab[:, None]).sum(-1) / l2[:, None], 0, 1)
        e = np.linalg.norm(f.X - a[:, None] - t[..., None] * ab[:, None], axis=-1); e = np.clip(e - 1, 0, 12) * f.M / np.sqrt(np.maximum(1, f.M.sum(1)))[:, None]; i = np.clip((a[:, None] + TS[None, :, None] * ab[:, None]).astype(int), 0, C - 1)
        return np.concatenate([e.ravel(), f.D[np.arange(8)[:, None], i[..., 1], i[..., 0]].ravel() / np.sqrt(len(TS))])
def fit(fn, q, it=25, h=.02):
    r = fn(q); c = r @ r; mu = 1.; E = np.eye(len(q)) * h
    for _ in range(it):
        J = np.stack([(fn(q + e) - fn(q - e)) / (2 * h) for e in E], 1); g = J.T @ r; H = J.T @ J; d = 0
        for _ in range(6):
            s = np.linalg.solve(H + mu * np.diag(np.diag(H) + 1e-6), -g); r2 = fn(q + s); c2 = r2 @ r2
            if c2 < c: q = q + s; d = c - c2; r, c = r2, c2; mu *= .4; break
            mu *= 3
        if d < 1e-4 * c: break
    return c, q
DIR = np.array([v for v in itertools.product((-1, 0, 1), repeat=3) if any(v)], float); DIR /= np.linalg.norm(DIR, axis=1)[:, None]
def one(a):
    who, r, i = a; sw, op = load(who, r); f = Frame(sw[i], op[i], scale(who, r)); B = []
    for p in itertools.product(np.arange(-1.6, 1.7, .4), np.arange(.4, 3.7, .4), np.arange(-1.6, 1.9, .4)):
        j = np.clip(proj(np.array(p), f.s).astype(int), 0, C - 1)
        if f.D[np.arange(8), j[:, 1], j[:, 0]].sum() > 30: continue
        for u in DIR: q = np.array([*p, *u]); e = f.res(q); B.append((e @ e, tuple(q)))
    c, q = min((fit(f.res, np.array(q)) for _, q in sorted(B)[:14]), key=lambda t: t[0]); q[3:6] /= np.linalg.norm(q[3:6]); a, b = proj(np.stack([q[:3], q[:3] + q[3:6] * LN]), f.s); T = []
    for d in range(8):                                                          # where along it the wide part is
        ab = b[d] - a[d]; l = np.hypot(*ab)
        if l > 18: X = f.X[d][f.M[d] > 0] - a[d]; t = X @ ab / l ** 2; w = np.abs(X[:, 0] * ab[1] - X[:, 1] * ab[0]) / l; T += list(t[(w > 2.4) & (t > 0) & (t < 1)])
    if np.mean(np.array(T) < .5) < .5: q = np.concatenate([q[:3] + q[3:6] * LN, -q[3:6]])
    return who, r, i, c, q[:3] + q[3:6] * HAND
def marks(H):
    for who in WHO:
        for r in range(7):
            im = [Image.open(x).convert('RGBA') for x in files(who, r)]; n = im[0].size[0] // C; S = Image.new('RGBA', im[0].size, (90, 110, 90, 255)); [S.alpha_composite(x) for x in im]; D = ImageDraw.Draw(S)
            for i in range(n):
                for d, (x, y) in enumerate(proj(H[who, r, i], scale(who, r))): D.ellipse((i * C + x - 3, d * C + y - 3, i * C + x + 3, d * C + y + 3), outline=(0, 255, 255))
            S.convert('RGB').save(f'{MK}/{who}_{r}.png')
if __name__ == '__main__':
    J = [(w, r, i) for w in WHO for r in range(7) for i in range(load(w, r)[0].shape[0])]
    with Pool(max(1, os.cpu_count() - 3)) as p: H = p.map(one, J, chunksize=2)
    Z = '0123456789abcdefghijklmnopqrstuvwxyz'; T = {w: [''] * 7 for w in WHO}; two = lambda v: (lambda n: Z[n // 36] + Z[n % 36])(int(round((v + 3.2) * 200)))
    for w, r, i, c, h in H: T[w][r] += ''.join(map(two, h))
    print('const KHD = { ' + ', '.join(f'{w}: [' + ', '.join(f"'{x}'" for x in t) + ']' for w, t in T.items()) + ' };'); print('worst fit', max(h[3] for h in H), file=sys.stderr)
    if MK: marks({h[:3]: h[4] for h in H})
