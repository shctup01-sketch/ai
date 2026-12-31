#!/usr/bin/env python3
"""python tools/icons/app_icon_head.py <outdir> (needs opencv)  -> head.png : the dragon of the game's own title picture (rpg/loading.webp as it was up to version 416: git show 27ea0db8:rpg/loading.webp) cut out and coiled over the forged D (run app_icon.py d first: d.png, d_mask.png)"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter as gf
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/loading.webp'); OUT = sys.argv[1]; N = 1024
# outline in the 2x crop of the logo (origin 530,0): snout, crest, neck
P = [(476,178),(482,166),(500,160),(516,158),(530,142),(536,118),(546,126),(552,112),(566,116),(582,88),(590,98),(616,66),(658,44),(640,76),(652,78),(700,54),(782,15),(744,58),(752,64),(800,54),(838,56),(806,72),(816,80),(880,84),(966,109),(908,116),(900,124),(946,150),(1008,192),(966,186),(984,214),(1000,250),(1000,300),(860,300),(842,262),(800,226),(742,206),(688,196),(664,190),(640,196),(612,190),(590,206),(586,226),(566,238),(552,248),(530,236),(534,226),(556,220),(562,206),(556,196),(540,198),(520,212),(494,222),(484,204)]
C = Image.open(R).convert('RGB'); x0, y0, w = 530 + 222, -4, 300                     # square cut in picture pixels
k = N / w; src = Image.new('RGB', (w, w)); src.paste(C.crop((x0, 0, x0 + w, w + y0)), (0, -y0)); A = np.asarray(src)
for n in (600, 1200, 2048):                                                             # enlarge in steps; after each, smooth along the edges (no blocks, no stairs) and pull the edges tight again
    A = cv2.resize(A, (n, n), interpolation=cv2.INTER_CUBIC); A = cv2.bilateralFilter(A, 9, 26, 4)
    f = A; lo, hi = cv2.erode(f, np.ones((3, 3))), cv2.dilate(f, np.ones((3, 3))); u = cv2.addWeighted(f, 1.55, cv2.GaussianBlur(f, (0, 0), n / 500), -.55, 0); A = np.clip(u, lo, hi)
a = cv2.resize(A, (N, N), interpolation=cv2.INTER_AREA).astype(float) / 255; L = np.asarray(src.resize((N, N), Image.LANCZOS), float) / 255; a = .62 * a + .38 * gf(L, (.8, .8, 0)); a = np.clip(a + (a - gf(a, (1.6, 1.6, 0))) * .55, 0, 1)
m = Image.new('L', (N, N), 0); ImageDraw.Draw(m).polygon([((x / 2 + 530 - x0) * k, (y / 2 - y0) * k) for x, y in P], fill=255); M = np.asarray(m, float) / 255
b = gf(a, (1.2, 1.2, 0)); sky = np.clip((b[..., 2] - b[..., 0] - .035) / .05, 0, 1); sky = cv2.dilate(sky, np.ones((5, 5))); M = gf(M * (1 - sky), 1.3)      # the evening sky left between the spines goes
y, x = np.mgrid[0:N, 0:N] / N; rs = np.random.RandomState(3)
def lay(img, mk, sc, dx, dy):                                                          # scale and place a layer
    n = int(N * sc); A = Image.fromarray((np.dstack([np.clip(img, 0, 1), mk]) * 255).astype(np.uint8), 'RGBA').resize((n, n), Image.LANCZOS); o = Image.new('RGBA', (N, N), (0, 0, 0, 0)); o.paste(A, (int(dx * N), int(dy * N))); q = np.asarray(o, float) / 255; return q[..., :3], q[..., 3]
over = lambda b, c, m: b * (1 - m[..., None]) + c * m[..., None]
cl = np.asarray(Image.fromarray((rs.rand(14, 14) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255 * .6 + np.asarray(Image.fromarray((rs.rand(50, 50) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), float) / 255 * .4
cl = gf(cl, 9)
g1 = np.exp(-(((x - .5) / .52) ** 2 + ((y - .98) / .42) ** 2)); g2 = np.exp(-(((x - .46) / .42) ** 2 + ((y - .30) / .30) ** 2))
B = np.array([.030, .034, .044]) * (.6 + cl)[..., None] + g2[..., None] * np.array([.17, .19, .24]) * (.35 + cl)[..., None] + (g1 * (.25 + .95 * cl))[..., None] * np.array([.66, .13, .03])
d = np.asarray(Image.open(OUT + '/d.png').convert('RGB').resize((N, N), Image.LANCZOS), float) / 255; dm = gf(np.asarray(Image.open(OUT + '/d_mask.png').resize((N, N), Image.LANCZOS), float) / 255, .7)
BG = B.copy(); fall = np.clip((x * .55 + y - .73) / .17, 0, 1); fall = fall * fall * (3 - 2 * fall)               # the neck sinks into the dark behind the letter
hc, hm = lay(a * (1 - .75 * fall)[..., None], M * (1 - fall ** 2), 1.02, -.005, .018); hl = np.clip(hc * 1.10 - .01, 0, 1)
B = B * (1 - .55 * gf(hm, 14))[..., None]; I = over(B, hl, hm * (1 - np.clip((y - .455) / .03, 0, 1)))
dc, dk = lay(d, dm, .78, .185, .262); dc = np.clip((dc - .5) * 1.28 + .50, 0, 1) * (.80 + .36 * np.clip(1.15 - y, 0, 1))[..., None]; rim = np.clip(dk - np.roll(gf(dk, 1.2), (3, 2), (0, 1)), 0, 1); dc = dc + rim[..., None] * .55
sh = np.roll(gf(dk, 13), (10, 6), (0, 1)); I = I * (1 - .82 * sh)[..., None]; glow = gf(dk, 20) * np.clip((y - .55) * 2.4, 0, 1); I = I + glow[..., None] * np.array([.85, .16, .03]) * .8; I = over(I, dc, dk)
fr = hm * np.clip((.385 - x) / .03, 0, 1); I = I * (1 - .75 * np.roll(gf(fr, 7), (6, 4), (0, 1)) * dk)[..., None]; I = over(I, hl, fr)                       # the jaw lies in front of the letter's tip
for _ in range(70):                                                                     # sparks
    px, py, r = rs.uniform(.03, .97), 1 - abs(rs.normal(0, .30)), rs.uniform(.0012, .0036); e = np.exp(-(((x - px) ** 2 + (y - py) ** 2) / r ** 2)) + .16 * np.exp(-(((x - px) ** 2 + (y - py) ** 2) / (r * 4) ** 2)); I = I + e[..., None] * np.array([1, .46, .12]) * rs.uniform(.4, 1)
v = 1 - .5 * np.clip(np.hypot(x - .5, y - .5) - .42, 0, 1) / .3; Image.fromarray((np.clip(I * v[..., None], 0, 1) * 255).astype(np.uint8)).save(OUT + '/head.png')
im = Image.open(OUT + '/head.png')                                                     # every size the game and the desktop need
if len(sys.argv) > 2:
    D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/icons/')
    def at(n, crop=0):                                                                  # small ones: cropped closer and sharpened, so that the letter still reads
        c = int(N * crop); q = im.crop((c, c, N - c, N - c)).resize((n, n), Image.LANCZOS); return q.filter(ImageFilter.UnsharpMask(.7, 60, 0)) if n < 200 else q
    at(512).save(D + 'app512.png', optimize=True); at(192).save(D + 'app192.png', optimize=True); at(180).save(D + 'app180.png', optimize=True)
    k = .80; e = np.asarray(Image.fromarray((np.clip(BG, 0, 1) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS), float).copy(); n = int(512 * k); o = (512 - n) // 2; t = np.asarray(im.resize((n, n), Image.LANCZOS), float); w1 = np.clip(np.minimum(np.arange(n), np.arange(n)[::-1]) / 60, 0, 1); w1 = np.minimum(w1[:, None], w1[None]); w1 = (w1 * w1 * (3 - 2 * w1))[..., None]; e[o:o + n, o:o + n] = e[o:o + n, o:o + n] * (1 - w1) + t * w1
    Image.fromarray(e.astype(np.uint8)).save(D + 'app512m.png', optimize=True)         # Android cuts its own shape out of this one: everything inside the safe circle
    fr = {256: at(256), 128: at(128), 64: at(64), 48: at(48, .03), 32: at(32, .05), 24: at(24, .06), 16: at(16, .06)}
    fr[256].save(D + 'draen.ico', sizes=[(z, z) for z in fr], append_images=[fr[z] for z in fr if z < 256])
