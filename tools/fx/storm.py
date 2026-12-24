#!/usr/bin/env python3
"""The mage's 파이어스톰, self-made (numpy): a whirlwind of fire. The flames are a turbulent field wound up by a wind that turns faster towards the middle, ray-marched as glowing gas from the game's camera angle.
python tools/fx/storm.py <dir>   -> rpg/fx/storm.webp (1728 x 1024): 24 frames of 288 x 256, six a row, 20 a second: it flares out along the ground in three arms, stands up into a storm and burns out
36 px a metre, the ground's middle at (144, 186)"""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import map_coordinates, gaussian_filter as gf
from PIL import Image
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); W, H, PX, GY = 288, 256, 36, 186; P = .5; ca, sa = math.cos(P), math.sin(P); r = np.random.RandomState(9); N = (256, 64, 128); S = 112; LEN = 8.4
def field(seed):                                                                   # turns once round in the first axis, wraps in the third
    q = np.random.RandomState(seed); a = 0
    for s, k in ((13, 1.0), (7, .85), (3.6, .6), (1.8, .38), (.9, .2)): b = gf(q.normal(size=N), (s * 1.7, s * .55, s * .8), mode=('wrap', 'nearest', 'wrap')); a = a + b / b.std() * k
    return (a / a.std()).astype(np.float32)
n1, n2 = field(1), field(2); smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
x = (np.arange(W) + .5) / PX - W / PX / 2; v = (GY - np.arange(H) - .5) / PX; X, V, TT = np.meshgrid(x, v, (np.arange(S) + .5) / S * LEN - LEN / 2, indexing='ij'); TT = TT + (r.rand(W, H, 1) - .5) * LEN / S      # the first slice is the nearest
Y = V * sa + TT * ca; Z = V * ca - TT * sa; R = np.hypot(X, Y) + 1e-3; TH = np.arctan2(Y, X); G = Z > 0; Z = np.maximum(Z, 0)
def tap(n, th, rr, z): return map_coordinates(n, [(th / 6.2832 * N[0]) % N[0], np.clip(rr / 4.2 * N[1], 0, N[1] - 1), (z / 6.0 * N[2]) % N[2]], order=1, mode='wrap', prefilter=False)
def frame(f):
    t = (f + .7) / 20; wind = 15 / (1.25 + R) * (t + .10); th = TH - wind; warp = tap(n2, th * 1 + 1.3, R, Z - t * 2.2) * .22
    n = tap(n1, th + Z * .55 + warp, R + warp * .5, Z - t * 5.2); up = smooth(t / .38); top = .4 + 4.1 * up
    wall = (.42 + .10 * Z + .105 * Z * Z) * (.55 + .45 * up); thick = .30 + .16 * Z; fun = np.exp(-(np.abs(R - wall) / thick) ** 2.2) * smooth((top - Z) / 1.5) + .55 * np.exp(-(R / (wall * .8 + .1)) ** 2) * smooth((top * .8 - Z) / 1.4)
    front = 3.5 * (1 - math.exp(-t * 8.5)); arm = np.cos(3 * (TH - t * 6.5 + 1.55 * np.log(R + .5)) + warp * 2.5) * .5 + .5; hi = (.62 + .30 * np.clip(n, -1, 2)) * (1.15 - .16 * R); arms = arm ** 1.6 * np.exp(-np.clip(Z / np.maximum(hi, .15), 0, 9) ** 1.7) * smooth((front - R) / .7) * smooth((R - .1) / .5)
    q = np.maximum(fun * 1.02, arms * 1.05); T = q * (.74 + .42 * n) - .10 - 2.3 * max(0, t - .66) ** 1.35 * (1.0 + .5 * np.clip(R - 1.2, 0, 1) + 1.6 * np.exp(-(R / .75) ** 2)) - .03 * R
    T = np.clip(T, 0, 1.15) * G + (1.3 * np.exp(-(R / .75) ** 2 - (Z / .8) ** 2) * max(0, 1 - t / .16)) * G; smoke = np.clip(q * (.6 + .4 * n), 0, 1) * smooth((t - .55) / .5) * G; dx = LEN / S
    e = np.clip(T - .13, 0, 9); em = np.stack([e ** 1.1 * 13, np.clip(e - .10, 0, 9) ** 1.6 * 11, np.clip(e - .34, 0, 9) ** 2.1 * 12], -1); a = (np.clip(T - .10, 0, 1) * 3.6 + smoke * .30) * dx; tr = np.exp(-np.cumsum(a, 2)); L = (em * (tr * dx)[..., None]).sum(2); A = 1 - tr[:, :, -1]; L = 1 - np.exp(-L * 1.1)
    return np.dstack([L, np.maximum(np.clip(A * 1.15, 0, 1) * .97, L.max(-1))]).transpose(1, 0, 2)
A = Image.new('RGBA', (W * 6, H * 4), (0, 0, 0, 0)); u = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / 12; w = np.minimum(np.arange(H) + .5, H - .5 - np.arange(H)) / 12; ed = np.clip(u, 0, 1)[None, :] * np.clip(w, 0, 1)[:, None]
for f, q in enumerate(ThreadPoolExecutor(3).map(frame, range(24))):
    c = q[..., :3]; c = 1 - (1 - c) * (1 - .30 * c); k = ed * min(1, (24 - f) / 3); a = np.maximum(q[..., 3], c.max(-1)) * k; c = c * k[..., None]; A.paste(Image.fromarray((np.clip(np.dstack([c / np.maximum(a, 1e-3)[..., None], a]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (f % 6 * W, f // 6 * H))
OUT = os.path.join(HERE, '../../rpg/fx/storm.webp'); A.save(OUT, quality=78, alpha_quality=80, method=6); print(A.size, os.path.getsize(OUT)); bg = Image.new('RGBA', A.size, (52, 58, 40, 255)); bg.alpha_composite(A); bg.convert('RGB').save(f'{D}/look.png')
