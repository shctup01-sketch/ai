#!/usr/bin/env python3
"""rpg/fx/quake.webp from the pictures of tools/fx/quake.py, with the cracks made here.  python tools/fx/quake_pack.py <folder of renders> <out.webp>   prints the table for the page (QKA)
sb: six slabs tipping up, a row each, 7 pictures a row · cr: six cracks seen from above, each running from the left end to the right, 7 m long; their lit edge is the lower one · st: six stones"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
IN, OUT = sys.argv[1:3]
I = lambda n: Image.open(os.path.join(IN, n + '.png')).convert('RGBA')
def blur(a, s):   # a soft blur, numpy alone
    r = max(1, int(3 * s + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); a = np.asarray(a, np.float64)
    for ax in (0, 1): x = np.moveaxis(a, ax, -1); n = x.shape[-1]; p = np.pad(x, [(0, 0), (r, r)], 'edge'); N = n + 4 * r; a = np.moveaxis(np.fft.irfft(np.fft.rfft(p, N) * np.fft.rfft(k, N), N)[..., 2 * r:2 * r + n], -1, ax)
    return a
def noise(q, w, h, s): a = blur(q.normal(size=(h + 40, w + 40)), s)[20:-20, 20:-20]; return a / a.std()
CW, CH = 384, 160   # 7 m by 2.9 m
def crack(v, w=CW, h=CH, S=3):
    """the ground torn open: a trunk a foot wide that runs from the left end, breaks its line, forks and thins out at the right. Dark inside; the wall the sun falls on brown, its edge fresh and pale, the other edge in shade; crumbs along it"""
    q = np.random.RandomState(700 + v); W, H = w * S, h * S; D = Image.new('L', (W, H), 0); d = ImageDraw.Draw(D)
    def run(x, y, a, L, w0, dep):   # short straight breaks with hard corners; each side of the split has a line of its own
        x0, y0, l, sg = x, y, 0., q.choice([-1, 1]); A, B = [], []; r0 = w0 * (.9 if dep == 0 else .6); nxt = S * q.uniform(45, 80)
        while l < L:
            t = l / L; st = S * (q.uniform(10, 30) if dep == 0 else q.uniform(6, 17)) * (1 - .4 * t); sg = -sg if q.rand() < .74 else sg; k = a + sg * q.uniform(.10, .62) + .22 * math.sin(l / S * .024 + v * 2)
            if not 16 * S < y0 + math.sin(k) * st < H - 16 * S: k = -k * .7
            r = w0 * (1 - t ** 1.7) * (q.uniform(.55, .85) if q.rand() < .35 else q.uniform(.9, 1.3)) + .5 * S; nx, ny = -math.sin(k), math.cos(k); u = q.uniform(.3, .7)
            A.append((x0 + nx * r0, y0 + ny * r0)); B.append((x0 - nx * r0, y0 - ny * r0)); A.append((x0 + math.cos(k) * st * u + nx * r * q.uniform(.75, 1.3), y0 + math.sin(k) * st * u + ny * r * q.uniform(.7, 1.25))); u = q.uniform(.3, .7); B.append((x0 + math.cos(k) * st * u - nx * r * q.uniform(.75, 1.3), y0 + math.sin(k) * st * u - ny * r * q.uniform(.7, 1.25)))
            x0 += math.cos(k) * st; y0 += math.sin(k) * st; l += st; r0 = r * .9
            if x0 > W - 6 * S: break
            if dep < 2 and l > nxt: nxt = l + S * q.uniform(34, 80) * (1 + dep); run(x0, y0, k - sg * q.uniform(.6, 1.2), min(L - l, S * 150) * q.uniform(.30, .62) + 10 * S, max(.8 * S, r * q.uniform(.34, .52)), dep + 1)
        d.polygon(A + [(x0, y0)] + B[::-1], fill=255)
    run(2 * S, H / 2, q.uniform(-.08, .08), W * .98, q.uniform(8.2, 9.8) * S, 0)
    M = np.asarray(D, np.float64) / 255; M = blur(M, .6 * S) + (noise(q, W, H, 1.6 * S) * .13 + noise(q, W, H, .5 * S) * .08) * np.clip(blur(M, 1.4 * S) * 4, 0, 1); hole = np.clip((M - .42) / .2, 0, 1); dn = lambda a, k: np.roll(a, int(k * S), 0)
    wide = blur(hole, 5 * S); g = noise(q, W, H, 1.2 * S); g2 = noise(q, W, H, .5 * S); g3 = noise(q, W, H, 4 * S)
    lit = np.clip(blur(np.clip(dn(hole, 3.4) - hole, 0, 1), .5 * S) * (.50 + .42 * g + .60 * g3), 0, 1); wall = np.clip(hole - dn(hole, -4.6), 0, 1) * np.clip(.75 + .3 * g2, 0, 1)   # the edge the light falls on, and the earth below it
    sh = np.clip(dn(hole, -2.2) - hole, 0, 1); loose = np.clip(wide * 2.1 - .10 + .13 * g + .07 * g3, 0, 1) * (1 - hole); crumb = ((g2 > 1.75) * np.clip(wide * 4, 0, 1)) * (1 - hole)
    dark = np.array([.040, .028, .021]); soil = np.array([.30, .255, .21]); light = np.array([.64, .575, .49]); deep = np.clip(blur(hole, 2.2 * S) * 1.25 - .2, 0, 1)
    a = np.clip(loose * .55 + sh * .55 + crumb * .85, 0, .92); c = soil[None, None] * (1 + .25 * g2[..., None]) * (1 - .6 * sh[..., None]); c = np.where((crumb > 0)[..., None], light * .72, c); c = c * (1 - lit[..., None]) + light * (.9 + .16 * g2[..., None]) * lit[..., None]; a = np.maximum(a, lit * .95)
    inn = dark * (2.2 - 1.2 * deep[..., None]) * (1 - wall[..., None]) + soil * .62 * (1 + .3 * g2[..., None]) * wall[..., None]; c = c * (1 - hole[..., None]) + hole[..., None] * inn; a = np.maximum(a, hole)
    e = np.clip(np.minimum(np.arange(H), np.arange(H)[::-1]) / (9. * S), 0, 1)[:, None]; a = a * e; O = np.dstack([np.clip(c, 0, 1) * a[..., None], a]); O = O.reshape(h, S, w, S, 4).mean((1, 3)); al = O[..., 3:]; O[..., :3] = O[..., :3] / np.maximum(al, 1e-4); return Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def slab(v, f):   # rock and soil solid, darker than they were rendered, wet at the foot; the hole black; the shadow as it fell
    p = np.asarray(I(f'qb_{v}_{f}'), np.float64) / 255; c = p[..., :3]; y = np.linspace(0, 1, p.shape[0])[:, None, None]; foot = np.clip((y - .50) / .16, 0, 1); al = p[..., 3:]
    L = (c * al).mean(2); L = L / np.maximum(al[..., 0], .05); A = np.maximum(blur(al[..., 0], 2.2), .05); fine = L - blur(L * al[..., 0], 2.2) / A; A = np.maximum(blur(al[..., 0], 9), .05); big = L - blur(L * al[..., 0], 9) / A   # its grain and its planes, which the small size takes from it, are brought out again
    c = np.where(c.mean(2, keepdims=True) < .06, c, np.clip((c + (1.0 * fine + .75 * big)[..., None] * (al > .9)) * 1.18 - .165, .07, .60)) * (1 - .22 * foot); c = np.maximum(c, np.array([.052, .038, .029]) * (al > .9))
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.clip((p[..., 3] - .07) / .93, 0, 1)]) * 255 + .5).astype(np.uint8), 'RGBA')
B = [[slab(v, f) for f in range(7)] for v in range(6)]
def box(L): b = [p.getchannel('A').point(lambda v: 255 * (v > 6)).getbbox() for p in L]; return min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)
b = [box(r) for r in B]; x0 = min(q[0] for q in b); w = max(q[2] for q in b) - x0; T = [0]
for q in b: T.append(T[-1] + q[3] - q[1] + 2)
yc = T[-1]; WW = max(w * 7, CW * 4); O = Image.new('RGBA', (WW, yc + CH * 2))
for v in range(6): [O.paste(B[v][f].crop((x0, b[v][1], x0 + w, b[v][3])), (f * w, T[v])) for f in range(7)]
[O.paste(crack(v), (v % 4 * CW, yc + v // 4 * CH)) for v in range(6)]; [O.paste(Image.fromarray((np.asarray(I(f'qs_{i}').resize((48, 48), Image.LANCZOS)) * np.array([.94, .87, .78, 1])).astype(np.uint8), 'RGBA'), (CW * 2 + i * 48, yc + CH)) for i in range(6)]
O.save(OUT, quality=88, alpha_quality=92, method=6); O.save(os.path.join(IN, 'sheet.png')); print(O.size, os.path.getsize(OUT) // 1024, 'KB')
# sb: how wide a picture is, where its ground point lies across, pixels to a metre; rows: [top of the row in the sheet, height, where the ground point lies down in it]
pm = 288 / 4.2; gy = 116 + .35 * math.cos(.5) * pm; print(f"const QKA = {{ w: {O.size[0]}, h: {O.size[1]}, sb: [{w}, {144 - x0}, {pm:.1f}], rows: [{', '.join(f'[{T[v]}, {b[v][3] - b[v][1]}, {gy - b[v][1]:.0f}]' for v in range(6))}], yc: {yc}, xs: {CW * 2} }};")
