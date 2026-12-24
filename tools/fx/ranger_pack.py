#!/usr/bin/env python3
"""The ranger's skills, second half, self-made (numpy): a hawk's eye, a brand of the hunt, the wind drawn after an arrow; packs them with ranger.py's renders, the bands of wind of grace_pack.py and knight.py's blood.
python tools/fx/ranger_pack.py <dir of ranger.py's pictures> <dir of knight.py's pictures> [look dir] -> rpg/fx/ranger.webp + the table RGA printed for the game"""
import sys, os, math
import numpy as np
from scipy.ndimage import gaussian_filter as gf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import grace_pack as G
from grace_pack import T, sm, noise, rgba, down, S3, lit, Image; OUT = os.path.join(HERE, '../../rpg/fx/ranger.webp')
def eye(N=8, w=224, h=144):   # a hawk's eye opens in golden light: hooked lids, a fibred iris, the pupil drawing tight
    q = 3; y, x = np.mgrid[0:h * q, 0:w * q] + .5; x = (x / (h * q) * 2 - w / h); y = y / (h * q) * 2 - 1; n1, n2 = noise((64, 1024), (9, 2.2), 21), noise((512, 512), (3, 14), 22); fr = []
    for f in range(N):
        t = f / (N - 1); op = sm(-.05, .62, t); x0 = x - .03; X = np.clip((x0 + .98) / 1.96, 0, 1); up = -.62 * op * np.clip(np.sin(np.pi * X ** .80), 0, 1) ** .85 - .10 * (X - .5) ; lo = .52 * op * np.sin(np.pi * X ** 1.25) - .10 * (X - .5); ins = sm(-.012, .012, np.minimum(y - up, lo - y)) * (X > 0) * (X < 1); r = np.hypot(x0, y + .02); a = np.arctan2(y + .02, x0); R = .50; pr = .30 - .13 * sm(.35, .9, t); u = np.clip((r - pr) / (R - pr), 0, 1)
        fib = S3(n1, u * 26, a / T * 1024) * .5 + .5; fi2 = S3(n1, u * 40 + 20, a / T * 2048); iris = (r < R + .02) * sm(R + .02, R - .02, r) * sm(pr - .012, pr + .012, r); shade = (.38 + .85 * fib * (1 - .35 * u) + .15 * fi2) * (1 - .85 * sm(.80, 1, u)) * (.75 + .6 * np.exp(-((u - .12) / .16) ** 2)) * (.60 + .40 * sm(-.5, .3, y)); L = (iris * shade)[..., None] * np.stack([1.35 - .1 * u, .80 - .30 * u, .12 + 0 * u], -1)
        L += (np.exp(-(((x0 + .15) / .075) ** 2 + ((y + .20) / .055) ** 2)) * 1.3 + np.exp(-(((x0 - .17) / .05) ** 2 + ((y - .17) / .035) ** 2)) * .35)[..., None] * (r < R)[..., None]; white = (r >= R - .02) * (.16 + .10 * S3(n2, y * 90, x * 90)); L += white[..., None] * np.array([.85, .55, .25]); L *= ins[..., None]; dl = np.minimum(np.abs(y - up), np.abs(y - lo)); lid = np.exp(-(dl / .028) ** 2) * (X > .004) * (X < .996) * (.5 + .5 * np.sin(np.pi * X)); gl = np.exp(-dl / .13) * (X > 0) * (X < 1) * (1 - ins) * (.45 + .4 * S3(n2, dl * 200 + X * 30, X * 420)) * np.clip(np.sin(np.pi * X), 0, 1) ** .5; brow = np.exp(-((y - (up - .20 - .10 * (1 - X))) / (.055 * np.sin(np.pi * np.clip(X * 1.05, 0, 1)) + .003)) ** 2) * (X > .02) * (X < .95) * (.55 + .5 * S3(n2, (y - X * .8) * 160, X * 160)) * op
        tp = sm(0, .10, X) * sm(1, .90, X); gl = gl * tp; brow = brow * tp; G_ = lid[..., None] * np.array([1.2, .92, .45]) * 1.1 + gl[..., None] * np.array([1.0, .58, .12]) * .8 + np.clip(brow, 0, 2)[..., None] * np.array([1.1, .66, .16]); L += G_; b = np.dstack([gf(L[..., i], 14) for i in range(3)]) * .5; fa = sm(0, .16, t) if t < .16 else 1.; e = np.clip((w / h - np.abs(x)) / .12, 0, 1) * np.clip((1 - np.abs(y)) / .12, 0, 1); I = (1 - np.exp(-(L + b * (1 - .7 * ins[..., None])) * 1.25)) * e[..., None] * max(fa, .5); fr.append(rgba(down(I, q), down((ins * .92 * e)[..., None], q)[..., 0]))
    return fr
def brand(N=6, n=176):   # the hunter's mark: antlers, a skull and a downward arrow burnt into the air; it flares, then smoulders
    q = 3; m = n * q; y, x = (np.mgrid[0:m, 0:m] + .5) / m * 2 - 1; ax = np.abs(x); n1, n2 = noise((512, 512), 26, 41), noise((512, 512), 7, 42); d = np.full((m, m), 9., np.float32)
    def seg(px, py, qx, qy, r0, r1): vx, vy = qx - px, qy - py; u = np.clip(((ax - px) * vx + (y - py) * vy) / (vx * vx + vy * vy), 0, 1); return np.hypot(ax - px - u * vx, y - py - u * vy) - (r0 + (r1 - r0) * u)
    P = [(.12, -.05), (.26, -.13), (.41, -.26), (.50, -.44), (.49, -.62), (.40, -.76)]
    for i, (a, b) in enumerate(zip(P, P[1:])): d = np.minimum(d, seg(*a, *b, .050 - .007 * i, .043 - .007 * i))
    for a, b in (((.27, -.14), (.22, -.36)), ((.42, -.28), (.34, -.50)), ((.50, -.46), (.66, -.62)), ((.46, -.34), (.62, -.36))): d = np.minimum(d, seg(*a, *b, .032, .003))
    sk = np.maximum(ax - (.155 - .13 * sm(-.05, .50, y) + .03 * sm(.0, -.10, y)), np.maximum(-.12 - y, y - .50)); ey = np.hypot((ax - .085) / 1.0, (y - .06) / .75) - .043; sk = np.maximum(sk, -ey); sk = np.maximum(sk, -(np.maximum(ax - .012, np.abs(y - .37) - .06))); d = np.minimum(d, sk); r = np.hypot(x, y); A = np.arctan2(y, x); ring = np.maximum(np.abs(r - .87) - .020, .045 - np.abs(((A / T * 4 + .5) % 1) - .5) * T / 4 * r); d = np.minimum(d, ring); ch = seg(0, .97, .13, .80, .022, .022); d = np.minimum(d, ch); d = np.minimum(d, np.maximum(np.abs(r - .76) - .006, 0 * r - 1)); fr = []
    for f in range(N):
        t = f / (N - 1); dd = d + .0045 * S3(n2, y * 300, x * 300) + .030 * (1 - sm(0, .4, t)) * S3(n1, y * 200, x * 200 + 90 * t); core = sm(.008, -.012, dd); em = np.clip(.55 + .35 * S3(n1, y * 220 - 60 * t, x * 220) + .25 * S3(n2, y * 260, x * 260 + 50 * t), .1, 1.6) * (1.5 - .7 * t); gl = np.exp(-np.clip(dd, 0, 9) / (.050 + .05 * (1 - t))) * (.62 + .22 * S3(n1, y * 240 + 120 * t, x * 200)); L = (core * em)[..., None] * np.array([1.5, .62, .30]) + np.clip(gl, 0, 2)[..., None] * np.array([1.0, .10, .05]) * (1.05 - .3 * t); L *= (np.clip((1 - np.maximum(ax, np.abs(y))) / .06, 0, 1))[..., None]; fr.append(rgba(down(1 - np.exp(-L * 1.4), q), down((core * .9)[..., None], q)[..., 0]))
    return fr
def gust(N=8, w=352, h=112):   # air torn open by an arrow flying to the right: a cone of threads wound round its path, white (the game tints it), a loop
    q = 2; y, x = np.mgrid[0:h * q, 0:w * q] + .5; u = x / (w * q); v = (y / (h * q) * 2 - 1); n1, n2 = noise((512, 512), (3, 30), 51), noise((512, 512), (8, 50), 52); fr = []
    for f in range(N):
        t = f / N; wd = (.10 + .78 * (1 - u) ** .8) * sm(1.0, .93, u) + .004; s = v / wd; I = np.zeros_like(u)
        for k in range(5): ph = (u * 2.1 + t) * T + k * T / 5; c = np.sin(ph) * (.92 - .10 * k); z = np.cos(ph); I += np.exp(-((s - c) / (.13 + .05 * (z > 0))) ** 2) * (.30 + .55 * (z > 0) * z + .15) * np.clip(.65 + .5 * S3(n1, s * 60 + k * 90, u * 420 + 512 * t), .1, 1.6)
        I += np.exp(-(s / .55) ** 2) * np.clip(.18 + .30 * S3(n1, s * 70, u * 300 + 512 * t) + .2 * S3(n2, s * 60, u * 260 + 512 * t), 0, 1); I += np.exp(-(v / .035) ** 2) * .8 * u ** 1.5; I *= sm(0, .55, u) ** 1.3 * (np.abs(s) < 1.6) * sm(1.0, .975, u) * np.clip((1 - np.abs(v)) / .08, 0, 1); I = 1 - np.exp(-(I * 1.15 + gf(I, 7) * .5)); al = (np.clip(down(I[..., None], q)[..., 0], 0, 1) * 255).astype(np.uint8); fr.append(Image.fromarray(np.dstack([np.full_like(al, 255)] * 3 + [al]), 'RGBA'))
    return fr
def frost(im):   # deep blue in the shade, white on the lit edges
    x = np.asarray(im, np.float32) / 255; l = x[..., :3].mean(-1); l = np.clip((l - .35) / .55, 0, 1); C = np.stack([np.interp(l, (0, .35, .7, 1), c) for c in ((.04, .20, .55, 1), (.14, .46, .82, 1), (.38, .80, 1, 1))], -1); y = np.dstack([C, x[..., 3]]); return lit(Image.fromarray((y * 255).astype(np.uint8), 'RGBA'), 1.0, .18)
if __name__ == '__main__':
    I = lambda n: Image.open(f'{sys.argv[1]}/{n}.png').convert('RGBA'); B = lambda n: Image.open(f'{sys.argv[2]}/{n}.png').convert('RGBA').resize((120, 140), Image.LANCZOS); ga, gb = G.gale()
    SETS = {'arr': [I(f'arr_{i}') for i in range(3)], 'trap': [I(f'trap_{i}') for i in range(6)], 'ward': [frost(I('ward'))], 'fea': [I(f'fea_{i}') for i in range(8)], 'crown': [frost(I(f'crown_{i}')) for i in range(4)], 'eye': eye(), 'brand': brand(), 'gust': gust(), 'galef': ga, 'galeb': gb, 'blf': [B(f'bl_f_{i}') for i in range(10)], 'blb': [B(f'bl_b_{i}') for i in range(10)]}
    W = 1792; x = y = rh = 0; tab = {}; put = []
    for k, fs in SETS.items():
        w, h = fs[0].size
        if x + w * min(len(fs), 3) > W or k in ('crown', 'gust', 'galef', 'galeb', 'blf', 'blb'): x = 0; y += rh; rh = 0
        n0 = min(len(fs), (W - x) // w); tab[k] = [x, y, w, h, n0]
        for i, f in enumerate(fs):
            if i and i % n0 == 0: y += h; x = tab[k][0]; rh = 0
            put.append((f, x, y)); x += w; rh = max(rh, h)
    S = Image.new('RGBA', (W, y + rh), (0, 0, 0, 0)); [S.paste(f, (a, b)) for f, a, b in put]; S.save(OUT, quality=82, alpha_quality=84, method=6); print(S.size, os.path.getsize(OUT) // 1024, 'KB'); print('const RGA =', str(tab).replace("'", '') + ';')
    if len(sys.argv) > 3: b = Image.new('RGBA', S.size, (58, 64, 46, 255)); b.alpha_composite(S); b.convert('RGB').save(sys.argv[3] + '/rg.png')
