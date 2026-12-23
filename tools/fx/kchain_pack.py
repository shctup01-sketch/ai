#!/usr/bin/env python3
"""python3 tools/fx/kchain_pack.py <dir> -> rpg/fx/kchain.webp (512x272): 4 chain tiles 124x72 (every 128) · hook 192x144 at (0,72) · stake 72x144 at (200,72) · a furrow torn in the ground 512x56 (row 216), grown here from noise"""
import sys, os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/kchain.webp'); S = Image.new('RGBA', (512, 272), (0, 0, 0, 0)); R = np.random.RandomState(4)
def rs(p, w, h, tile=False):
    a = np.asarray(Image.open(p).convert('RGBA'), float) / 255; a[..., :3] *= a[..., 3:]
    if tile: a = np.concatenate([a, a, a], 1)                                   # resized with its neighbours so the ends still meet
    a = np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((w * (3 if tile else 1), h), Image.LANCZOS)) for k in range(4)], -1); a = a.clip(0, 1); A = a[..., 3]; e = gf(A, 1.6, mode=('nearest', 'wrap') if tile else 'constant') * .75; B = np.maximum(A, A + (1 - A) * e); c = np.clip(a[..., :3] * .94, 0, 1) / np.maximum(B, 1e-3)[..., None]; o = np.dstack([c, B])      # a soft dark rim, so iron reads on any ground
    if tile: o = o[:, w:2 * w]
    return Image.fromarray((o.clip(0, 1) * 255).astype(np.uint8), 'RGBA')
for k in range(4):
    t = rs(f'{D}/tile_{k}.png', 124, 72, True); S.paste(t.crop((122, 0, 124, 72)), (k * 128, 0)); S.paste(t.crop((0, 0, 2, 72)), (k * 128 + 126, 0)); S.paste(t, (k * 128 + 2, 0))
S.paste(rs(f'{D}/hook.png', 192, 144), (0, 72)); S.paste(rs(f'{D}/pin.png', 72, 144), (200, 72))
H, W = 56, 512; y, x = np.mgrid[0:H, 0:W]; f = lambda a, b: (lambda n: (n - n.mean()) / n.std())(gf(R.rand(H, W), (a, b))); wob = gf(R.rand(W), 22); wob = (wob - wob.mean()) / wob.std() * 3; u = (y - 28 - wob[None]) / 13; n1, n2, n3 = f(1.1, 1.8), f(2.6, 5), f(5, 14)
h = -np.exp(-((u + .55) / .34) ** 2) * (1 + .25 * n3) - .8 * np.exp(-((u - .55) / .30) ** 2) * (1 + .3 * n2) + .55 * np.exp(-((np.abs(u) - 1.35) / .38) ** 2) * np.clip(1 + .5 * n2, 0, 2) + .10 * n1 + .10 * n2 + .25 * np.exp(-(u / .22) ** 2); h = gf(h, .6); gy, gx = np.gradient(h * 5)
l = np.clip(.62 - gy * .42 - gx * .20, .08, 1.35) * np.clip(1 + .35 * np.minimum(h, 0), .4, 1); c = np.array([.40, .31, .215]) * l[..., None] * (1 + .10 * n1)[..., None]; a = np.clip((1.75 + .22 * n2 + .22 * n1 - np.abs(u)) * 2.4, 0, 1) * np.clip(x / 26 + .3 * n1 * (x < 26), 0, 1) * np.clip((W - 1 - x) / 60 + .25 * n2 * (x > W - 70), 0, 1) * .94; a[0] = a[-1] = 0
S.paste(Image.fromarray((np.dstack([c, a]).clip(0, 1) * 255).astype(np.uint8), 'RGBA'), (0, 216)); S.save(OUT, quality=90, alpha_quality=92, method=6); print(os.path.getsize(OUT))
