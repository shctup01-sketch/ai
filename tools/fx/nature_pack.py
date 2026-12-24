#!/usr/bin/env python3
"""The druid's skills, second half, self-made (numpy): claw rakes, a paw's print, a full moon, a roar tearing outward; packs them with nature.py's renders and the bands of wind of grace_pack.py.
python tools/fx/nature_pack.py <dir of nature.py's pictures> [look dir] -> rpg/fx/nature.webp + the table NTA printed for the game"""
import sys, os, math
import numpy as np
from scipy.ndimage import gaussian_filter as gf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import grace_pack as G
from grace_pack import T, sm, noise, rgba, down, S3, Image; OUT = os.path.join(HERE, '../../rpg/fx/nature.webp'); fbm = lambda n, y, x: sum(S3(n, y * 2 ** k + 31 * k, x * 2 ** k + 17 * k) / 2 ** k for k in range(4)) / 1.5
def claw(N=7, w=208, h=208):   # three rakes torn through the air from upper right to lower left: white-hot edges, then embers in the cuts
    q = 2; y, x = (np.mgrid[0:h * q, 0:w * q] + .5) / (h * q) * 2 - 1; ca, sa = math.cos(2.15), math.sin(2.15); s0 = x * ca + y * sa; n0 = -x * sa + y * ca; n1, n2 = noise((512, 512), 20, 61), noise((512, 512), (3, 22), 62); fr = []
    for f in range(N):
        t = f / (N - 1); L = np.zeros(x.shape + (3,), np.float32)
        for i in range(4):
            c = (i - 1.5) * .36; ln = (.80, .95, .92, .74)[i]; v = s0 + .06 * (i - 1.5) ** 2; n = n0 - c - .16 * (v ** 2) + .018 * S3(n1, v * 120 + i * 90, n0 * 60); u = (v + ln) / (2 * ln); hd = np.clip((t * 3.4 - .12 * i), 0, 1.02); w0 = .070 * np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** .8), 0, 1) ** .7 * (1 - .60 * sm(.35, 1, t)) + 1e-3; on = (u > 0) * sm(hd, hd - .10, u); d = np.abs(n) / w0; core = np.exp(-d ** 2 * 1.6) * on; rim = np.exp(-((d - 1) / .35) ** 2) * on; heat = (1 - sm(.35, 1., t)) * np.exp(-np.clip(hd - u, 0, 1) * (1.2 + 3 * t)); th = np.clip(.7 + .5 * S3(n2, n * 260, v * 150 + i * 70), .1, 1.6)
            L += (core * (.35 + 1.4 * heat) * th * (1 - .55 * t))[..., None] * np.array([1.0, .80 * (1 - .4 * t), .48 * (1 - .8 * t)]) + (rim * (1 - .7 * t))[..., None] * np.array([1.0, .42, .10]) * .8 + (np.exp(-np.abs(n) / (.05 + .05 * (1 - t))) * on * .4 * (1 - t))[..., None] * np.array([1, .40, .10])
        L *= (np.clip((1 - np.maximum(np.abs(x), np.abs(y))) / .08, 0, 1))[..., None]; fr.append(rgba(down(1 - np.exp(-L * 1.35), q)))
    return fr
def paw(n=224):   # a beast's print pressed into the ground, seen from straight above, light welling out of it
    q = 3; m = n * q; y, x = (np.mgrid[0:m, 0:m] + .5) / m * 2 - 1; n1, n2 = noise((512, 512), 14, 71), noise((512, 512), 4, 72); ax = np.abs(x); el = lambda cx, cy, a, b, r: (lambda X, Y: np.sqrt((X / a) ** 2 + (Y / b) ** 2) - 1)((ax - cx) * math.cos(r) + (y - cy) * math.sin(r), -(ax - cx) * math.sin(r) + (y - cy) * math.cos(r))
    pad = np.minimum(np.minimum(el(0, .30, .36, .27, 0) * .28, el(.20, .44, .20, .19, .3) * .19), el(0, .12, .20, .16, 0) * .17); toes = np.minimum(el(.17, -.33, .135, .215, -.08) * .15, el(.47, -.06, .125, .20, -.42) * .14); cl = np.minimum(np.hypot((ax - .20) / 1., (y + .70) / 3.4) - .035, np.hypot(((ax - .60) + (y + .38) * .5) / 1., (y + .38) / 3.) - .035); d = np.minimum(np.minimum(pad, toes), cl) + .012 * S3(n1, y * 220, x * 220) + .004 * S3(n2, y * 300, x * 300); ins = sm(.008, -.012, d); rim = np.exp(-(d / .022) ** 2); gl = np.exp(-np.clip(d, 0, 9) / .11); L = (ins * np.clip(.42 + .30 * S3(n1, y * 260, x * 260) + .15 * S3(n2, y * 260, x * 260), .05, 1.3) + rim * 1.1 + gl * .42 * (1 - ins)) ; L *= np.clip((1 - np.hypot(x, y)) / .12, 0, 1); I = 1 - np.exp(-L * 1.3); al = (np.clip(down(I[..., None], q)[..., 0], 0, 1) * 255).astype(np.uint8); return [Image.fromarray(np.dstack([np.full_like(al, 255)] * 3 + [al]), 'RGBA')]
def moon(n=208):   # a full moon, craters and seas, in its own haze
    q = 3; m = n * q; y, x = ((np.mgrid[0:m, 0:m] + .5) / m * 2 - 1) / .72; r = np.hypot(x, y); z = np.sqrt(np.clip(1 - r * r, 0, 1)); n1 = noise((512, 512), 34, 81); n2 = noise((512, 512), 5, 82); u, v = np.arctan2(x, z) * 110 + 256, np.arcsin(np.clip(y, -1, 1)) * 110 + 256; sea = sm(.0, .9, fbm(n1, v, u)); H = .10 * fbm(n2, v * .6, u * .6); rs = np.random.RandomState(9)
    for _ in range(90): a, b = rs.uniform(-1.3, 1.3, 2); R = .025 + .16 * rs.rand() ** 4; D = np.hypot((u - 256) / 110 - a, (v - 256) / 110 - b) / R; H += R * 3.2 * (-.55 * np.exp(-(D / .75) ** 4) + .45 * np.exp(-((D - 1) / .16) ** 2)) + (R > .09) * .10 * np.exp(-np.clip(D - 1, 0, 9) / 1.6) * (D > 1) * np.clip(np.sin(np.arctan2((v - 256) / 110 - b, (u - 256) / 110 - a) * 11), 0, 1)
    gy, gx = np.gradient(gf(H, 1.5)); sh = np.clip(1 - 1.7 * (gx + gy) * 6, .6, 1.3); lum = (.80 - .34 * sea) * sh * (.52 + .48 * z ** .6); disc = sm(1.0, .985, r); L = (disc * lum)[..., None] * np.array([1.0, .96, .86]) * 1.05; hal = np.exp(-np.clip(r - 1, 0, 9) / .13) * (1 - disc) * .55; L += hal[..., None] * np.array([.62, .74, 1.0]) * np.clip((1 / .72 - r) / .25, 0, 1)[..., None]; return [rgba(down(np.clip(L, 0, 1), q), down(disc[..., None], q)[..., 0])]
def howl(N=8, w=288, h=176):   # a roar: domes of torn air racing out over the ground, dust ripped along under them
    q = 2; X = (np.mgrid[0:h * q, 0:w * q][1] + .5) / (w * q) * 2 - 1; Y = ((np.mgrid[0:h * q, 0:w * q][0] + .5) / (h * q) - .62) * 2 * h / w; n1, n2 = noise((512, 512), (4, 16), 91), noise((512, 512), 12, 92); fr = []; g = Y / math.sin(.5); rg = np.hypot(X, g); az = np.arctan2(g, X) / T * 512
    for f in range(N):
        t = f / (N - 1); L = np.zeros_like(X)
        for k in range(3):
            R = .94 * (1 - (1 - np.clip(t * 1.15 - .16 * k, 0, 1)) ** 2)
            if R < .03: continue
            al = (1 - t) ** .8 * (1 - .22 * k); u = rg / R; th = np.clip(.55 + .6 * S3(n1, u * 90 + 60 * k, az * 3 + 40 * t), 0, 1.7); L += np.exp(-((u - 1) / .055) ** 2) * th * al * 1.0 + (u < 1) * np.clip(u, 0, 1) ** 5 * .30 * th * al; hh = .62 * R; e = np.sqrt((X / R) ** 2 + (np.clip(-Y, 0, 9) / hh) ** 2); L += (Y < 0) * np.exp(-((e - 1) / .045) ** 2) * np.clip(.35 + .5 * S3(n1, e * 90, np.arctan2(-Y, X) * 160 + 30 * k), 0, 1.4) * al * .75 + (Y < 0) * (e < 1) * np.clip(e, 0, 1) ** 6 * .20 * al
        L *= np.clip((1 - np.abs(X)) / .06, 0, 1) * np.clip((h / w * .76 - Y) / .03, 0, 1) * np.clip((Y + h / w * 1.24) / .05, 0, 1); I = 1 - np.exp(-(L + gf(L, 7) * .4) * 1.3); al = (np.clip(down(I[..., None], q)[..., 0], 0, 1) * 255).astype(np.uint8); fr.append(Image.fromarray(np.dstack([np.full_like(al, 255)] * 3 + [al]), 'RGBA'))
    return fr
def tone(im, g=1.5, s=.74, k=1.05): x = np.asarray(im, np.float32) / 255; c = np.clip(x[..., :3], 0, 1) ** g * k; l = c.mean(-1, keepdims=True); c = np.clip(l + (c - l) * s, 0, 1); return Image.fromarray((np.dstack([c, x[..., 3]]) * 255).astype(np.uint8), 'RGBA')
if __name__ == '__main__':
    I = lambda n: Image.open(f'{sys.argv[1]}/{n}.png').convert('RGBA'); ga, gb = G.gale()
    SETS = {'leaf': [tone(I(f'leaf_{k}_{f}')) for k in range(2) for f in range(8)], 'spr': [tone(I(f'spr_{i}')) for i in range(5)], 'paw': paw(), 'moon': moon(), 'sap': [tone(I(f'sap_{i}'), 1.6, .85, 1.0) for i in range(6)], 'vinf': [tone(I(f'vin_f_{i}'), 1.5) for i in range(8)], 'vinb': [tone(I(f'vin_b_{i}'), 1.7, .8, .9) for i in range(8)], 'rootf': [tone(I(f'root_f_{i}'), 1.0, .85, 1.0) for i in range(5)], 'rootb': [tone(I(f'root_b_{i}'), 1.1, .8, .9) for i in range(5)], 'claw': claw(), 'howl': howl(), 'galef': ga, 'galeb': gb}
    W = 1776; x = y = rh = 0; tab = {}; put = []
    for k, fs in SETS.items():
        w, h = fs[0].size
        if x + w * min(len(fs), 3) > W or k in ('spr', 'sap', 'vinf', 'vinb', 'rootf', 'rootb', 'claw', 'howl', 'galef', 'galeb'): x = 0; y += rh; rh = 0
        n0 = min(len(fs), (W - x) // w); tab[k] = [x, y, w, h, n0]
        for i, f in enumerate(fs):
            if i and i % n0 == 0: y += h; x = tab[k][0]; rh = 0
            put.append((f, x, y)); x += w; rh = max(rh, h)
    S = Image.new('RGBA', (W, y + rh), (0, 0, 0, 0)); [S.paste(f, (a, b)) for f, a, b in put]; S.save(OUT, quality=82, alpha_quality=84, method=6); print(S.size, os.path.getsize(OUT) // 1024, 'KB'); print('const NTA =', str(tab).replace("'", '') + ';')
    if len(sys.argv) > 2: b = Image.new('RGBA', S.size, (58, 64, 46, 255)); b.alpha_composite(S); b.convert('RGB').save(sys.argv[2] + '/nt.png')
