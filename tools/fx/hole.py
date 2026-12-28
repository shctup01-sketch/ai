#!/usr/bin/env python3
"""The mage's 블랙홀, self-made (numpy only): a real one. Every ray of light is bent round the mass (Schwarzschild), so the burning disk behind it is seen over the top and under the bottom.
python tools/fx/hole.py <dir>   -> rpg/fx/hole.webp (1600 x 1280)
y 0: hole and disk, 16 frames of 400 x 176, four a row, 14 a second, a loop; 48 px a metre, middle (200, 88)
y 704: the ground being drawn in, 12 frames of 400 x 192, four a row, 12 a second, a loop; 28 px a metre, middle (200, 96)"""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA'); A = Image.new('RGBA', (1600, 1280), (0, 0, 0, 0))
def fbm(seed, N, ks, st=1):
    q = np.random.RandomState(seed); a = 0
    for s, k in ks: b = gf(q.normal(size=N), (s * st, s), mode='wrap'); a = a + b / b.std() * k
    return (a / a.std()).astype(np.float32)
# ---- rays, two a pixel each way; one unit is the radius of the hole itself, .37 m
Q = 2; W, H = 400, 176; U = .37; el = math.radians(15); yy, xx = np.mgrid[0:H * Q, 0:W * Q]; X = ((xx + .5) / Q - W / 2) / 48 / U; V = (H / 2 - (yy + .5) / Q) / 48 / U; R1, R2 = 2.7, 10.4
fw = np.array([0, math.cos(el), -math.sin(el)]); up = np.array([0, math.sin(el), math.cos(el)]); p = X[..., None] * np.array([1., 0, 0]) + V[..., None] * up - fw * 26; v = np.broadcast_to(fw, p.shape).copy(); h2 = (np.cross(p, v) ** 2).sum(-1); HIT = []; live = np.ones(X.shape, bool); fell = np.zeros(X.shape, bool); near = np.full(X.shape, 99.)
for i in range(620):
    r = np.sqrt((p ** 2).sum(-1)); near = np.minimum(near, r); dt = np.clip(r * .06, .02, .9)[..., None]; a = -1.5 * h2[..., None] * p / (r[..., None] ** 5 + 1e-9); v2 = v + a * dt; p2 = p + v2 * dt; cr = live & (p[..., 2] * p2[..., 2] < 0)
    if cr.any(): k = p[..., 2] / (p[..., 2] - p2[..., 2] + 1e-12); q = p + (p2 - p) * k[..., None]; rr = np.hypot(q[..., 0], q[..., 1]); ok = cr & (rr > R1) & (rr < R2); HIT.append((np.where(ok, rr, 0), np.arctan2(q[..., 1], q[..., 0]), v2 / np.sqrt((v2 ** 2).sum(-1, keepdims=True))))
    p = np.where(live[..., None], p2, p); v = np.where(live[..., None], v2, v); g = live & (r < 1.02); fell |= g; live &= ~g & ~((r > 30) & (i > 40))
    if not live.any(): break
print('crossings', len(HIT), 'fell', fell.mean())
n1 = fbm(1, (512, 128), ((7, .7), (3.5, 1), (1.8, .8), (1, .4)), 5); T0 = 3.2
def disk(f):
    C = np.zeros(X.shape + (3,)); tr = np.ones(X.shape)
    for rr, th, d in HIT:
        ok = rr > 0; u = np.clip((rr - R1) / (R2 - R1), 0, 1); om = 2.6 * (3 / np.maximum(rr, 1)) ** 1.5; n = 0
        for j in (0, .5): ph = (f / 16 + j) % 1; w = 1 - abs(2 * ph - 1); n = n + w * map_coordinates(n1, [((th - om * T0 * (ph - .5)) / 6.2832 * 512 + 97 * j * 2) % 512, (np.log(np.maximum(rr, 1)) * 105) % 128], order=1, mode='wrap')   # gas nearer in runs faster; two flows take turns, so it loops
        den = np.clip(.55 + .62 * n, 0, 2) * sm(u / .05) * sm((1 - u) / .55) * (1 - .35 * u); vx, vy = -np.sin(th), np.cos(th); be = .52 * (3 / np.maximum(rr, 1)) ** .5; dop = 1 / (1 + be * (vx * d[..., 0] + vy * d[..., 1])); heat = np.clip(1.25 - u * 1.15, 0, 2) * dop ** 1.5
        col = np.stack([.62 * heat + .85 * np.clip(heat - .7, 0, 9), .20 * heat + .95 * np.clip(heat - .85, 0, 9), 1.15 * heat + .4 * np.clip(heat - .9, 0, 9)], -1); a = (1 - np.exp(-den * 2.6)) * ok; C += col * (den * a * tr * .74)[..., None]; tr = tr * (1 - a * .82)
    ring = np.exp(-((near - 1.53) / .035) ** 2) * ~fell + .35 * np.exp(-((near - 1.75) / .16) ** 2) * ~fell; C += (ring * tr)[..., None] * np.array([1.2, .95, 1.7]) * .9; bl = np.dstack([gf(C[..., k], 9) for k in range(3)]); C = C + bl * .55 + np.dstack([gf(C[..., k], 34) for k in range(3)]) * .35 * (~fell)[..., None]
    L = 1 - np.exp(-C * 1.25); dark = np.where(fell, 1., .85 * np.exp(-np.clip(near - 1.2, 0, 9) / .55)); al = np.maximum(dark, L.max(-1)); P = np.dstack([L, al]).reshape(H, Q, W, Q, 4).mean((1, 3)); e = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / 14; g = np.minimum(np.arange(H) + .5, H - .5 - np.arange(H)) / 14; e = np.clip(e, 0, 1)[None] * np.clip(g, 0, 1)[:, None]; al = P[..., 3]; return np.dstack([np.clip(P[..., :3] / np.maximum(al, 1e-3)[..., None], 0, 1), al * e])
# ---- the ground: everything runs inward along the spiral; fivefold round
n2 = fbm(2, (160, 144), ((3.0, 1), (1.3, .7), (.7, .4))); n3 = gf(np.random.RandomState(3).normal(size=(160, 144)), (.75, 7), mode='wrap'); n3 /= n3.std()
def ground(f):
    w, h = 400, 192; yy, xx = np.mgrid[0:h * 2, 0:w * 2]; X = ((xx + .5) / 2 - 200) / 28; Y = (96 - (yy + .5) / 2) / 28 / math.sin(.5); R = np.hypot(X, Y) + 1e-3; th = np.arctan2(Y, X); l = np.log(R); s = th + 1.55 * l; ij = [(s / 1.25664 * 160) % 160, (l / .9 * 144 + f / 12 * 144) % 144]; a = map_coordinates(n2, ij, order=1, mode='wrap'); b = map_coordinates(n3, ij, order=1, mode='wrap')
    arm = .5 + .5 * np.cos(5 * s); out = sm((7.0 - R) / 3.8); st = np.clip(b * .55 + a * .30 + arm * .55 - .55, 0, 1.6) ** 1.3 * out * (.35 + 1.1 * np.exp(-R / 2.6)); E = 1 - np.exp(-st[..., None] * np.array([1.05, .55, 2.1])); dark = np.clip(.93 * np.exp(-(R / 2.3) ** 2) + (.36 + .22 * a - .20 * arm) * sm((6.4 - R) / 4.5), 0, .95); al = 1 - (1 - dark) * (1 - E.max(-1)); C = np.array([.035, .012, .075]) * (1 - E) + E; P = np.dstack([C * al[..., None], al]).reshape(h, 2, w, 2, 4).mean((1, 3)); return np.dstack([np.clip(P[..., :3] / np.maximum(P[..., 3:], 1e-3), 0, 1), P[..., 3]])
with ThreadPoolExecutor(4) as ex:
    for f, a in enumerate(ex.map(disk, range(16))): A.paste(im(a), (f % 4 * 400, f // 4 * 176))
    for f, a in enumerate(ex.map(ground, range(12))): A.paste(im(a), (f % 4 * 400, 704 + f // 4 * 192))
OUT = os.path.join(HERE, '../../rpg/fx/hole.webp'); A.save(OUT, quality=74, alpha_quality=70, method=6); print(A.size, os.path.getsize(OUT)); bg = Image.new('RGBA', A.size, (66, 72, 48, 255)); bg.alpha_composite(A); bg.convert('RGB').save(f'{D}/look.png')
