#!/usr/bin/env python3
"""rpg/fx/quake.webp from the pictures of tools/fx/quake.py, with the cracks made here.  python tools/fx/quake_pack.py <folder of renders> <out.webp>   prints the table for the page (QKA)
pl: three patches of ground heaving up, 8 pictures each · rk: six blocks of bedrock · st: six stones · cr: six cracks seen from above, each running from the left end to the right, 7 m long"""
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
def crack(v, w=384, h=128, S=3):
    """a split in dry ground: a broken line that wanders, splits and thins out, its edges crumbled; dark soil inside, the near lip in shade, the far lip fresh and pale"""
    q = np.random.RandomState(300 + v); W, H = w * S, h * S; D = Image.new('L', (W, H), 0); d = ImageDraw.Draw(D)
    def run(x, y, a, L, w0, dep):   # short straight breaks with hard corners; each side of the split has a line of its own
        x0, y0, l, sg = x, y, 0., q.choice([-1, 1]); A, B = [], []; r0 = w0 * (.1 if dep == 0 else .5)
        while l < L:
            t = l / L; st = S * q.uniform(6, 21) * (1 - .45 * t); sg = -sg if q.rand() < .78 else sg; k = a + sg * q.uniform(.12, .62) + .18 * math.sin(l / S * .031 + v * 2)
            if not 9 * S < y0 + math.sin(k) * st < H - 9 * S: k = -k * .7
            r = w0 * (1 - t) ** .8 * (q.uniform(.25, .7) if q.rand() < .45 else q.uniform(.9, 1.55)) * min(1, .2 + l / (26 * S) if dep == 0 else 1) + .25 * S; nx, ny = -math.sin(k), math.cos(k); u = q.uniform(.3, .7)
            A.append((x0 + nx * r0, y0 + ny * r0)); B.append((x0 - nx * r0, y0 - ny * r0)); A.append((x0 + math.cos(k) * st * u + nx * r * q.uniform(.7, 1.3), y0 + math.sin(k) * st * u + ny * r * q.uniform(.5, 1.2))); u = q.uniform(.3, .7); B.append((x0 + math.cos(k) * st * u - nx * r * q.uniform(.7, 1.3), y0 + math.sin(k) * st * u - ny * r * q.uniform(.5, 1.2)))
            x0 += math.cos(k) * st; y0 += math.sin(k) * st; l += st; r0 = r * .8
            if x0 > W - 5 * S: break
            if dep < 2 and q.rand() < (.30 if dep == 0 else .22): run(x0, y0, k - sg * q.uniform(.55, 1.15), (L - l) * q.uniform(.12, .40) + 8 * S, r * .6, dep + 1)
        d.polygon(A + [(x0, y0)] + B[::-1], fill=255)
    run(3 * S, H / 2 + q.uniform(-8, 8) * S, q.uniform(-.1, .1), W * .97, q.uniform(2.6, 3.6) * S, 0)
    M = np.asarray(D, np.float64) / 255; M = blur(M, .45 * S) + (noise(q, W, H, 1.0 * S) * .11 + noise(q, W, H, .4 * S) * .07) * np.clip(blur(M, 1.2 * S) * 4, 0, 1); hole = np.clip((M - .40) / .2, 0, 1)
    near = blur(hole, 2.0 * S); wide = blur(hole, 6.5 * S); g = noise(q, W, H, 1.0 * S); g2 = noise(q, W, H, .45 * S)
    lip = np.clip(near * 1.9 - .22 + g * .16, 0, 1) * (1 - hole); pale = np.clip(np.roll(hole, 2 * S, 0) - hole, 0, 1) * np.clip(.7 + g * .35, 0, 1); sh = np.clip(np.roll(hole, -2 * S, 0) - hole, 0, 1)
    crumb = (g2 > 2.0) * np.clip(wide * 5, 0, 1) * (1 - hole); dark = np.array([.075, .055, .042]); mid = np.array([.43, .39, .34]); light = np.array([.74, .69, .62])
    a = np.clip(lip * .62 + crumb * .8 + sh * .45 + np.clip(wide * 1.2, 0, .30), 0, 1); c = mid[None, None] * (1 + .22 * g2[..., None]) * (1 - .55 * sh[..., None]); c = c * (1 - pale[..., None]) + light * pale[..., None]; c = np.where((crumb > 0)[..., None], light * .8, c); a = np.maximum(a, pale * .85)
    inn = np.clip(blur(hole, 1.2 * S) * 1.15, 0, 1)[..., None]; c = c * (1 - hole[..., None]) + hole[..., None] * (dark * (1.9 - 1.1 * inn) * (1 + .2 * g[..., None])); a = np.maximum(a, hole * .97)
    O = np.dstack([c * a[..., None], a]); O = O.reshape(h, S, w, S, 4).mean((1, 3)); al = O[..., 3:]; O[..., :3] = O[..., :3] / np.maximum(al, 1e-4); return Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def plate(v, f):   # the old top of the ground is left thin, so that the grass, earth or paving that lies there shows on it; what broke open is solid
    p = np.asarray(I(f'qp_{v}_{f}'), np.float64) / 255; m = np.asarray(I(f'qm_{v}_{f}'), np.float64) / 255; top = np.clip(m[..., 0] * m[..., 3] * 1.1 - .05, 0, 1); Y = p[..., :3].mean(2); w = top * (p[..., 3] > .5); k = Y / max(1e-3, (Y * w).sum() / max(1, w.sum())) - 1
    thin = np.clip(.26 + 1.1 * np.maximum(0, -k) + .35 * np.maximum(0, k), 0, .8); O = p.copy(); O[..., :3] *= (1 - .38 * top - .22 * (1 - top))[..., None]; O[..., 3] *= 1 - top * (1 - thin); return Image.fromarray((O * 255 + .5).astype(np.uint8), 'RGBA')
P = [[plate(v, f) for f in range(8)] for v in range(3)]
def block(v):   # bedrock fresh out of the soil: darker and wet at the foot
    p = np.asarray(I(f'qk_{v}'), np.float64) / 255; y = np.linspace(0, 1, p.shape[0])[:, None]; c = np.clip(p[..., :3], 0, 1) ** 1.12 * 1.22; foot = np.clip((y - .46) / .26, 0, 1) ** 1.3; p = np.dstack([np.clip(c, 0, .96) * (1 - .6 * foot[..., None]), p[..., 3]]); return Image.fromarray((p * 255 + .5).astype(np.uint8), 'RGBA')
B = [block(v) for v in range(6)]
def box(L): b = [p.getchannel('A').point(lambda v: 255 * (v > 8)).getbbox() for p in L]; return min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)
x0, y0, x1, y1 = box([p for v in P for p in v]); x0 = min(x0, 304 - x1); x1 = 304 - x0; pw, ph = x1 - x0, y1 - y0
X0, Y0, X1, Y1 = box(B); X0 = min(X0, 208 - X1); X1 = 208 - X0; kw, kh = X1 - X0, Y1 - Y0
WW = max(pw * 8, 384 * 6); O = Image.new('RGBA', (WW, ph * 3 + max(kh, 256)))
for v in range(3): [O.paste(P[v][f].crop((x0, y0, x1, y1)), (f * pw, v * ph)) for f in range(8)]
y = ph * 3; [O.paste(b.crop((X0, Y0, X1, Y1)), (i * kw, y)) for i, b in enumerate(B)]; xs = kw * 6
xc = xs + 8; cols = (WW - xc) // 384
if cols < 3 or kh < 256: cols = 3; N = Image.new('RGBA', (max(WW, xc + 384 * 3), y + max(kh, 256 + 48))); N.paste(O, (0, 0)); O = N
[O.paste(crack(v), (xc + v % 3 * 384, y + v // 3 * 128)) for v in range(6)]; [O.paste(Image.fromarray((np.asarray(I(f'qs_{i}').resize((48, 48), Image.LANCZOS)) * np.array([.66, .66, .66, 1])).astype(np.uint8), 'RGBA'), (xc + i * 48, y + 256)) for i in range(6)]
O.save(OUT, quality=88, alpha_quality=92, method=6); print(O.size, os.path.getsize(OUT) // 1024, 'KB')
# foot: where the ground point lies in the cut picture; ppm: pixels to a metre
fp = (152 - x0, 104 + .12 * math.cos(.5) * 304 / 4.4 - y0); fk = (104 - X0, 128 + .95 * math.cos(.5) * 256 / 2.5 / (256 / 208) - Y0)
print(f"const QKA = {{ w: {O.size[0]}, h: {O.size[1]}, pl: [{pw}, {ph}, {fp[0]:.0f}, {fp[1]:.0f}, {304/4.4:.1f}], rk: [{kw}, {kh}, {fk[0]:.0f}, {fk[1]:.0f}, {208/2.5:.1f}], yk: {y}, xc: {xc} }};")
