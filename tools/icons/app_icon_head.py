#!/usr/bin/env python3
"""python3 tools/icons/app_icon_head.py <outdir>  -> head.png : the dragon of the game's own title picture (rpg/loading.webp) cut out and coiled over the forged D (run app_icon.py d first: d.png, d_mask.png)"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/loading.webp'); OUT = sys.argv[1]; N = 1024
# outline in the 2x crop of the logo (origin 530,0): snout, crest, neck
P = [(476,178),(482,166),(500,160),(516,158),(530,142),(536,118),(546,126),(552,112),(566,116),(582,88),(590,98),(616,66),(658,44),(640,76),(652,78),(700,54),(782,15),(744,58),(752,64),(800,54),(838,56),(806,72),(816,80),(880,84),(966,109),(908,116),(900,124),(946,150),(1008,192),(966,186),(984,214),(1000,250),(1000,300),(860,300),(842,262),(800,226),(742,206),(688,196),(664,190),(640,196),(612,190),(590,206),(586,226),(566,238),(552,248),(530,236),(534,226),(556,220),(562,206),(556,196),(540,198),(520,212),(494,222),(484,204)]
C = Image.open(R).convert('RGB'); x0, y0, w = 530 + 222, -4, 300                     # square cut in picture pixels
k = N / w; src = Image.new('RGB', (w, w)); src.paste(C.crop((x0, 0, x0 + w, w + y0)), (0, -y0)); big = src.resize((N, N), Image.BICUBIC)
a = np.asarray(big, float) / 255; det = a - gf(a, (5, 5, 0)); a = np.clip(a + det * .9 + (a - gf(a, (2, 2, 0))) * .8, 0, 1)
m = Image.new('L', (N, N), 0); ImageDraw.Draw(m).polygon([((x / 2 + 530 - x0) * k, (y / 2 - y0) * k) for x, y in P], fill=255); M = gf(np.asarray(m, float) / 255, 2.2)
y, x = np.mgrid[0:N, 0:N] / N; rs = np.random.RandomState(3)
def lay(img, mk, sc, dx, dy):                                                          # scale and place a layer
    n = int(N * sc); A = Image.fromarray((np.dstack([np.clip(img, 0, 1), mk]) * 255).astype(np.uint8), 'RGBA').resize((n, n), Image.LANCZOS); o = Image.new('RGBA', (N, N), (0, 0, 0, 0)); o.paste(A, (int(dx * N), int(dy * N))); q = np.asarray(o, float) / 255; return q[..., :3], q[..., 3]
over = lambda b, c, m: b * (1 - m[..., None]) + c * m[..., None]
cl = np.asarray(Image.fromarray((rs.rand(14, 14) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255 * .6 + np.asarray(Image.fromarray((rs.rand(50, 50) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255 * .4
cl = gf(cl, 9)
g1 = np.exp(-(((x - .5) / .52) ** 2 + ((y - .98) / .42) ** 2)); g2 = np.exp(-(((x - .46) / .42) ** 2 + ((y - .30) / .30) ** 2))
B = np.array([.030, .034, .044]) * (.6 + cl)[..., None] + g2[..., None] * np.array([.17, .19, .24]) * (.35 + cl)[..., None] + (g1 * (.25 + .95 * cl))[..., None] * np.array([.66, .13, .03])
d = np.asarray(Image.open(OUT + '/d.png').convert('RGB').resize((N, N), Image.LANCZOS), float) / 255; dm = gf(np.asarray(Image.open(OUT + '/d_mask.png').resize((N, N), Image.LANCZOS), float) / 255, .7)
hc, hm = lay(a, M * (1 - np.clip((x * 0 + y - .425) / .05, 0, 1)), 1.0, .012, .035); hl = hc * 1.12 + .015
B = B * (1 - .55 * gf(hm, 14))[..., None]; I = over(B, hl, hm)
dc, dk = lay(d, dm, .76, .135, .27); sh = np.roll(gf(dk, 13), (10, 6), (0, 1)); I = I * (1 - .80 * sh)[..., None]; glow = gf(dk, 20) * np.clip((y - .55) * 2.4, 0, 1); I = I + glow[..., None] * np.array([.85, .16, .03]) * .8; I = over(I, dc * 1.06, dk)
for _ in range(70):                                                                     # sparks
    px, py, r = rs.uniform(.03, .97), 1 - abs(rs.normal(0, .30)), rs.uniform(.0012, .0036); e = np.exp(-(((x - px) ** 2 + (y - py) ** 2) / r ** 2)) + .16 * np.exp(-(((x - px) ** 2 + (y - py) ** 2) / (r * 4) ** 2)); I = I + e[..., None] * np.array([1, .46, .12]) * rs.uniform(.4, 1)
v = 1 - .5 * np.clip(np.hypot(x - .5, y - .5) - .42, 0, 1) / .3; Image.fromarray((np.clip(I * v[..., None], 0, 1) * 255).astype(np.uint8)).save(OUT + '/head.png')
