#!/usr/bin/env python3
"""The mage's quiet spells, second half, self-made (numpy): a shell of force, a shaft of light, a rift in the air, ribbons of wind; packs them with grace.py's renders.
python tools/fx/grace_pack.py <dir of grace.py's pictures> [look dir] -> rpg/fx/grace.webp + the table GRA printed for the game"""
import sys, os, math
import numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../rpg/fx/grace.webp'); T = 2 * math.pi
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(sh, s, seed): a = gf(np.random.RandomState(seed).normal(size=sh).astype(np.float32), s, mode='wrap'); return a / a.std()
def rgba(L, A=None): L = np.clip(L, 0, 1); A = L.max(-1) if A is None else np.maximum(np.clip(A, 0, 1), L.max(-1)); k = np.maximum(A, 1e-3); return Image.fromarray((np.clip(np.dstack([L / k[..., None], A]), 0, 1) * 255).astype(np.uint8), 'RGBA')
def down(a, k): return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
S3 = lambda a, y, x: map_coordinates(a, np.broadcast_arrays(y % a.shape[0], x % a.shape[1]), order=1, mode='wrap')
def shell(N=10, w=192, h=224):   # an egg of force: plates of light in its skin, thick at the rim, currents running over it (a loop)
    q = 2; y, x = (np.mgrid[0:h * q, 0:w * q] + .5); x = (x / (w * q) * 2 - 1) / .88; y = (y / (h * q) * 2 - 1) / .90; r2 = x * x + y * y; ins = r2 < 1; z = np.sqrt(np.clip(1 - r2, 0, 1)); n1 = noise((256, 512), (10, 16), 3); fr = []; e = sm(1.0, .985, np.sqrt(r2))
    def hexes(u, v):   # distance to the edge of a honeycomb cell
        u = u * 1.1547; v = v + (np.floor(u) % 2) * .5 * 0; q0 = u; r0 = v - u / 2; xr, yr = np.round(q0), np.round(r0); zr = np.round(-q0 - r0); dx, dy, dz = abs(xr - q0), abs(yr - r0), abs(zr + q0 + r0); a = (dx > dy) & (dx > dz); b = ~a & (dy > dz); xr = np.where(a, -yr - zr, xr); yr = np.where(b, -xr - zr, yr); X, Y = q0 - xr, r0 - yr; Z = -X - Y; return .5 - np.maximum(np.maximum(abs(X - Y), abs(Y - Z)), abs(Z - X)) / 2, xr * 57 + yr * 131
    for f in range(N):
        t = f / N; L = np.zeros(x.shape + (3,))
        for sd, k in ((-1, .45), (1, 1)):
            zz = z * sd; lon = np.arctan2(x, zz) + t * T / 12; lat = np.arcsin(np.clip(y, -1, 1)); d, cid = hexes(lon * 12 / T * 1.5 / 1.1547 * 1.0, lat * 3.1); ln = np.exp(-(d / .035) ** 2) + .35 * np.exp(-(d / .12) ** 2); fl = S3(n1, lat * 60 + 256, lon / T * 512 + 512 * t * 0) * .5 + S3(n1, lat * 90 + 80 - 256 * t, lon / T * 1024) * .5; tw = np.clip(np.sin(cid * 1.7 + t * T) * .5 + .5, 0, 1) ** 6; fres = (1 - z) ** 2.2
            c = ln * (.16 + .75 * np.clip(fl, 0, 1.4) + .5 * fres) + tw * .22 * (d > 0) + np.clip(fl - .7, 0, 1) * .5; L += k * c[..., None] * np.array([.40, .66, 1.0])
        L += (fres * .95)[..., None] * np.array([.30, .58, 1.0]) + (np.exp(-((np.sqrt(r2) - .975) / .018) ** 2) * .8)[..., None] * np.array([.75, .9, 1]) + (np.exp(-(((x + .42) / .20) ** 2 + ((y + .58) / .11) ** 2)) * .55)[..., None]; L = L * (e * ins)[..., None]; g = np.dstack([gf(L[..., i], 9) for i in range(3)]) * .55; fr.append(rgba(down(1 - np.exp(-(L + g) * 1.1), q)))
    return fr
def shaft(N=8, w=144, h=352):   # light let down from above, streaming in threads, spilling where it lands (a loop)
    y, x = (np.mgrid[0:h, 0:w] + .5); v = y / h; u = (x / w * 2 - 1); hw = .40 + .22 * v ** 1.5; d = u / hw; n1, n2 = noise((512, 256), (70, 3), 5), noise((512, 256), (24, 1.6), 6); fr = []
    for f in range(N):
        t = f / N; a = S3(n1, v * 256 - 512 * t, d * 46 + 60); b = S3(n2, v * 330 - 512 * t, d * 60 + 160); body = np.exp(-(d / .62) ** 4) * (.42 + .30 * a + .22 * b) + .75 * np.exp(-(d / .20) ** 2) * (.7 + .3 * b) + .22 * np.exp(-(u / .55) ** 2); body *= sm(0, .30, v) * (.55 + .45 * v); base = v - .925; pool = np.exp(-((u / .46) ** 2 + (base / .045) ** 2)) * .9; body *= 1 - sm(.915, .965, v + .02 * d * d); L = np.clip(body, 0, 2)[..., None] * np.array([1.0, .90, .62]) + pool[..., None] * np.array([1.0, .88, .55]); L *= (np.clip((1 - np.abs(u)) / .12, 0, 1) * np.clip((1 - v) / .02, 0, 1))[..., None]; fr.append(rgba(1 - np.exp(-L * 1.15)))
    return fr
def rift(N=10, w=176, h=256):   # the air torn open: a black slit, its burning edge, space dragged round it; it opens and shuts
    q = 2; y, x = (np.mgrid[0:h * q, 0:w * q] + .5) / (h * q) * 2; x = x - w / h; y = y - 1; n1, n2 = noise((512, 512), 22, 8), noise((512, 512), (4, 18), 9); fr = []
    for f in range(N):
        t = f / (N - 1); op = math.sin(math.pi * (.10 + .84 * t)) ** .8; H = .80 * (.55 + .45 * op); W = .30 * op + .004; wob = .035 * S3(n1, y * 200 + 90 * t, x * 60 + 10) + .012 * S3(n1, y * 700, x * 100 + 400 * t); hw = W * np.sqrt(np.clip(1 - (y / H) ** 2, 0, 1)) ** 1.2 + .001; d = (np.abs(x + wob * .8) - hw - wob * .5) / .10; ov = np.hypot(x / (W + .20), y / (H + .10)); A = np.arctan2(y / H, x / (W + .05)); sw = S3(n2, np.log(ov + .1) * 130 - 80 * t, (A + 2.6 * np.log(ov + .08) + t * 2.4) / T * 512); ends = sm(1.12, .90, np.abs(y) / H); inside = sm(.12, -.12, d) * ends
        rim = np.exp(-np.abs(d) * 3.6) * sm(1.30, .92, np.abs(y) / H) * (.8 + .4 * S3(n1, y * 420 + 200 * t, x * 90)); hal = np.exp(-np.clip(ov - .55, 0, 9) * 3.2) * np.clip(.30 + .42 * sw, 0, 1.3) * sm(1.75, .9, ov); L = rim[..., None] * np.array([1.25, .95, 1.5]) + hal[..., None] * np.array([.62, .30, 1.0]) + (inside * np.clip(sw, 0, 2) * .16)[..., None] * np.array([.5, .3, 1]); st = np.exp(-(x / .012) ** 2) * np.clip(1 - np.abs(y) / .98, 0, 1) ** 1.5 * (1.1 - op); L += st[..., None] * np.array([1, .9, 1.2]); L *= (np.clip((1 - np.abs(y)) / .08, 0, 1) * np.clip((w / h - np.abs(x)) / .08, 0, 1))[..., None] * (1 - .55 * t ** 3); g = np.dstack([gf(L[..., i], 10) for i in range(3)]) * .6; I = 1 - np.exp(-(L * (1 - .8 * inside[..., None]) + g * (1 - .7 * inside[..., None])) * 1.2); fr.append(rgba(down(I, q), down((inside * .93)[..., None], q)[..., 0]))
    return fr
def gale(N=10, w=176, h=208):   # bands of wind wound round a body, white (the game tints them): far half and near half, a loop
    q = 2; n1 = noise((256, 1024), (2.4, 60), 12); n2 = noise((256, 1024), (9, 30), 13); o = {}
    for half in (1, -1):
        fr = []
        for f in range(N):
            t = f / N; I = np.zeros((h * q, w * q), np.float32); K = 1500; J = 34
            for b in range(4):
                s = np.linspace(0, 1, K)[None, :]; v = np.linspace(-1, 1, J)[:, None]; a = b * T / 4 + t * T / 4 * 1.0 * 1 + s * 5.0; R = .56 + .16 * np.sin(s * 3 + b) + .05 * np.sin(b * 2.4); zz = .08 + s * 1.85 + .05 * np.sin(a * 2 + b) + v * .17 * np.sin(np.pi * s) ** .6; X = R * np.cos(a); Y = R * np.sin(a); al = np.sin(np.pi * s) ** .9 * np.clip(.42 + .55 * S3(n1, (v + 1) * 60 + b * 50, s * 700 - 1024 * t) + .25 * S3(n2, (v + 1) * 40 + b * 70, s * 500 - 1024 * t), 0, 1.5) * (1 - v ** 2) ** .7 * (np.sin(a) * half > 0) * (1 - .9 * np.cos(a) ** 8); px = ((X / 2.2 + .5) * w * q); py = (h * q * .90 + (Y * math.sin(.5) - zz * math.cos(.5)) / 2.2 * w * q); m = (px > 1) & (px < w * q - 2) & (py > 1) & (py < h * q - 2); px, py, al = np.broadcast_to(px, m.shape)[m], py[m], np.broadcast_to(al, m.shape)[m]; np.add.at(I, (py.astype(int), px.astype(int)), al * .20)
            I = gf(I, 1.1); I = 1 - np.exp(-(I * 1.25 + gf(I, 6) * .5)); e = np.clip(np.minimum(np.arange(w * q), w * q - 1 - np.arange(w * q)) / 16, 0, 1); I = down((I * e)[..., None], q)[..., 0]; al = (np.clip(I, 0, 1) * 255).astype(np.uint8); fr.append(Image.fromarray(np.dstack([np.full_like(al, 255)] * 3 + [al]), 'RGBA'))
        o[half] = fr
    return o[1], o[-1]
def lit(im, a, g): x = np.asarray(im, np.float32) / 255; L = x[..., :3] * x[..., 3:]; k = np.dstack([gf(L[..., i], 5) for i in range(3)]) * g; return rgba(np.clip(L * a + k, 0, 1), x[..., 3] * a)
if __name__ == '__main__':
    I = lambda n: Image.open(f'{sys.argv[1]}/{n}.png').convert('RGBA'); ga, gb = gale(); half = lambda im: im.resize((im.width * 3 // 4, im.height * 3 // 4), Image.LANCZOS)
    SETS = {'dial': [I('dial')], 'hand': [I('hand_0'), I('hand_1')], 'cry': [I(f'cry_{i}') for i in range(8)], 'rift': rift(), 'shell': shell(), 'shaft': shaft(), 'galef': ga, 'galeb': gb, 'lotf': [half(lit(I(f'lot_f_{i}'), .86, .45)) for i in range(8)], 'lotb': [half(lit(I(f'lot_b_{i}'), .86, .45)) for i in range(8)]}
    W = 1936; x = y = rh = 0; tab = {}; put = []
    for k, fs in SETS.items():
        w, h = fs[0].size
        if x + w * min(len(fs), 2) > W or k in ('rift', 'shell', 'galef', 'galeb', 'lotf', 'lotb'): x = 0; y += rh; rh = 0
        n0 = min(len(fs), (W - x) // w); tab[k] = [x, y, w, h, n0]
        for i, f in enumerate(fs):
            if i and i % n0 == 0: y += h; x = tab[k][0]; rh = 0
            put.append((f, x, y)); x += w; rh = max(rh, h)
    S = Image.new('RGBA', (W, y + rh), (0, 0, 0, 0)); [S.paste(f, (a, b)) for f, a, b in put]; S.save(OUT, quality=82, alpha_quality=84, method=6); print(S.size, os.path.getsize(OUT) // 1024, 'KB'); print('const GRA =', str(tab).replace("'", '') + ';')
    if len(sys.argv) > 2: b = Image.new('RGBA', S.size, (58, 64, 46, 255)); b.alpha_composite(S); b.convert('RGB').save(sys.argv[2] + '/gr.png')
