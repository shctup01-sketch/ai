#!/usr/bin/env python3
"""python3 tools/fx/bliz_pack.py <dir> -> rpg/fx/bliz.webp (1024x768): 5 ice clusters 200x232 · 4 falling lances 72x192 (row 232) · 3 frost patches 336x176 (row 424) · flying snow: 2 sheets of flakes 256x168 and 2 gusts 256x168 (row 600), grown here from noise"""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter as gf, affine_transform
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/bliz.webp'); S = Image.new('RGBA', (1024, 768), (0, 0, 0, 0)); R = np.random.RandomState(6)
def rs(im, w, h): return Image.merge('RGBA', [c.resize((w, h), Image.LANCZOS) for c in im.split()])
def ice(p, k=1.0):
    a = np.asarray(Image.open(p).convert('RGBA'), float) / 255; c = a[..., :3]; m = a[..., 3]; l = c @ [.35, .45, .20]; o = m > .5; lo, hi = np.percentile(l[o], [3, 88]); q = np.clip((l - lo) / (hi - lo), 0, 1.3); b = gf(q * m, 3) / np.maximum(gf(m, 3), 1e-3); q = np.clip(q + (q - b) * 1.6, 0, 1.25)      # faces pulled apart, then coloured from deep water to white
    e = np.hypot(*np.gradient(gf(l, .6))); q = np.clip(q + np.clip(e * 7, 0, .5), 0, 1.2); K = np.array([[.07, .22, .38], [.20, .47, .68], [.48, .76, .92], [.80, .94, 1.0], [1, 1, 1]]); c2 = np.stack([np.interp(q, [0, .3, .62, .9, 1.15], K[:, j]) for j in range(3)], -1)
    return Image.fromarray((np.dstack([c2, m * (.90 + .10 * np.clip(q, 0, 1))]) * 255).clip(0, 255).astype(np.uint8), 'RGBA')
for i in range(5):
    im = ice(f'{D}/cl_{i}.png').crop((18, 0, 238, 255)); S.paste(rs(im, 200, 232), (i * 200, 0))
for i in range(4): S.paste(rs(ice(f'{D}/sh_{i}.png'), 72, 192), (i * 72, 232))
for i in range(3): S.paste(rs(Image.open(f'{D}/fr_{i}.png').convert('RGBA'), 336, 176), (i * 336, 424))
W, H = 256, 168; yy, xx = np.mgrid[0:H, 0:W]; ed = np.clip(1.12 - np.hypot((xx + .5 - W / 2) / (W / 2), (yy + .5 - H / 2) / (H / 2)), 0, .5) * 2; ed = ed * ed * (3 - 2 * ed)
for i in range(2):                                                            # flakes streaked by the wind (which blows toward the lower left, along +x of the sheet)
    a = np.zeros((H, W))
    for _ in range(120):
        x, y, r, L = R.uniform(8, W - 8), R.uniform(6, H - 6), R.choice([.7, 1.0, 1.5, 2.4], p=[.45, .3, .18, .07]), R.uniform(3, 11); v = R.uniform(.45, 1); u = np.clip((xx - x) / L, -1, 0); d = np.hypot(xx - x - u * L, yy - y); a = np.maximum(a, v * np.clip(1.4 - d / r, 0, 1) * (1 + u * .85))
    S.paste(Image.fromarray(np.dstack([np.full((H, W, 3), 250), np.clip(a * ed, 0, 1) * 255]).astype(np.uint8), 'RGBA'), (i * 256, 600))
for i in range(2):                                                            # a gust: torn threads of driven snow
    n = sum(gf(R.rand(H, W), (s, s * 7), mode='wrap') / gf(R.rand(H, W), (s, s * 7), mode='wrap').std() * w for s, w in ((1.2, .5), (2.6, .8), (6, 1.0), (13, .9))); n = (n - n.mean()) / n.std(); a = np.clip(n * .34 + .30, 0, 1) ** 1.4 * ed; c = np.dstack([225 + 28 * a, 236 + 18 * a, 250 + 4 * a]); S.paste(Image.fromarray(np.dstack([c, a * 235]).clip(0, 255).astype(np.uint8), 'RGBA'), (512 + i * 256, 600))
S.save(OUT, quality=84, alpha_quality=88, method=6); print(S.size, os.path.getsize(OUT))
