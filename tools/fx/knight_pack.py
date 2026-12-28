#!/usr/bin/env python3
"""The knight's skills, second half, self-made (numpy): sword light, dust, fire and wings of light; packs them with knight.py's renders.
python tools/fx/knight_pack.py <dir of knight.py's pictures> [look dir] -> rpg/fx/knight.webp + the table KNA printed for the game"""
import sys, os, math
import numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import ball
OUT = os.path.join(HERE, '../../rpg/fx/knight.webp'); SRC = sys.argv[1]; T = 2 * math.pi
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(shape, s, seed): a = gf(np.random.RandomState(seed).normal(size=shape).astype(np.float32), s, mode='wrap'); return a / a.std()
def rgba(L, A=None): L = np.clip(L, 0, 1); A = L.max(-1) if A is None else np.maximum(np.clip(A, 0, 1), L.max(-1)); k = np.maximum(A, 1e-3); return Image.fromarray((np.clip(np.dstack([L / k[..., None], A]), 0, 1) * 255).astype(np.uint8), 'RGBA')
def down(a, k): return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
def slash(N=8, n=208):   # a heavy cut from upper left to lower right: steel light, a torn tail that burns out in threads
    q = 2; y, x = (np.mgrid[0:n * q, 0:n * q] + .5) / (n * q) * 2 - 1; cx, cy = -.10, .16; R = np.hypot(x - cx, (y - cy) * 1.12); A = np.arctan2((y - cy) * 1.12, x - cx); a0, a1 = -2.75, 1.05; u = (A - a0) / (a1 - a0); th = noise((512, 512), (2.2, 34), 5) * .7 + noise((512, 512), (6, 60), 6) * .5; fr = []
    for f in range(N):
        head = sm(-.6, 2.6, f) * 1.04; tail = sm(1.6, N + .4, f) * .95; v = np.clip((u - tail) / max(head - tail, .02), 0, 1); on = (u > tail) * (u < head) * (np.abs(A - (a0 + a1) / 2) < 2.2); w = .40 * v ** .60 * np.sin(np.pi * np.clip(u * .82 + .12, 0, 1)) + .004; r0 = .80 + .03 * np.sin(u * 3); d = (r0 - R) / w
        t = map_coordinates(th, [(R * 640) % 512, (u * 420 - f * 26) % 512], order=1, mode='wrap'); age = f / N; ero = sm(-.35, .55, t * .50 + 1.15 - 1.5 * age - .9 * np.clip(d, 0, 1) * (1.2 - v)); body = np.clip(1 - d, 0, 1) ** 1.25 * (d > 0) * ero * on; edge = np.exp(-((R - r0) / (.010 + .012 * v)) ** 2) * v ** 1.5 * on * (1 - age ** 2); hd = np.exp(-((u - head) / .035) ** 2) * np.exp(-((R - r0 + w * .35) / (w * .6)) ** 2) * (f < 4)
        b = gf(body, 2) * (.55 + .5 * v); e = edge + hd; g = gf(e, 7 * q / 2) * 1.6 + gf(b, 14) * .5; L = np.stack([b * .85 + e * 1.0 + g * .75, b * .92 + e * .98 + g * .52, b * 1.12 + e * .92 + g * .30], -1) * (1 - .55 * age); fr.append(rgba(down(1 - np.exp(-L * 1.5), q)))
    return fr
def dust(N=10, w=288, h=168):   # earth thrown out in a ring, seen from the game's camera and lit by its sun
    m = 160; nz = sum(noise((m, m, m), s, 30 + i) * k for i, (s, k) in enumerate(((9, .55), (4, .35), (2, .22), (1, .10)))); W = 5.2; py, px = np.mgrid[0:h, 0:w]; X = (px + .5) / w * W - W / 2; Yv = (h * .66 - py) / w * W; ca, sa = math.cos(.5), math.sin(.5); st = 76; ts = np.linspace(-2.6, 2.6, st); dt = ts[1] - ts[0]; sun = np.array([-.64, -.05, .77]); fr = []
    # screen up = (0, sin p, cos p); into the picture = (0, cos p, -sin p) with y away from the eye
    P = np.stack([np.broadcast_to(X[..., None], (h, w, st)), Yv[..., None] * sa + ts * ca, Yv[..., None] * ca - ts * sa])
    for f in range(N):
        t = (f + .8) / N; Ri = 2.15 * (1 - (1 - t) ** 2.1); hg = .20 + .62 * t ** .7; wd = .16 + .42 * t
        def den(p): r = np.hypot(p[0], p[1]); q = 66 / (.7 + .55 * Ri); nn = map_coordinates(nz, [(p[0] * q) % m, (p[1] * q) % m, (p[2] * q * 1.1 - t * 14) % m], order=1, mode='wrap'); g = np.exp(-((r - Ri * .92) / (wd * 1.25)) ** 2) * np.exp(-(np.clip(p[2], 0, 9) / hg) ** 1.6) * (p[2] > -.03); return np.clip(g * 1.10 + nn * .44 * g ** .35 - .46 - .42 * t, 0, 1.2)
        D = den(P) * 9.5 * (1 - t) ** .55; sh = den(P + sun[:, None, None, None] * .12) + den(P + sun[:, None, None, None] * .30); lit = np.exp(-sh * 1.25); a = D * dt; tr = np.exp(-np.cumsum(a, -1)); k = tr * (1 - np.exp(-a)); al = 1 - tr[..., -1]; c = np.array([.30, .25, .19]) + lit[..., None] * np.array([.52, .43, .31]); L = (k[..., None] * c).sum(2); L = np.dstack([gf(L[..., i], .5) for i in range(3)]); im = np.dstack([L / np.maximum(al, 1e-3)[..., None], al]); fr.append(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8), 'RGBA'))
    return fr
def fire(N=14):   # flames that climb a standing body from a ring on the ground, a loop
    n = (96, 128, 96); dx = 2.7 / 96; G = ball.Gas(n, dx, 23); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((1.35, .18, 1.35))]; R = np.hypot(X, Z); A = np.arctan2(Z, X); ring = np.exp(-((R - .52) / .13) ** 2) * (np.abs(Y - .05) < .10); body = np.clip((.30 - R) / .08, 0, 1) * (Y < 1.6); fr = []; dt = 1 / 72
    for f in range(26 + N + 6):
        for s in range(3):
            t = (f * 3 + s) * dt; G.adv(dt); k = int(t * 2.6 / dx); hot = np.clip(G.T * 1.8, 0, 1); G.U += dt * hot * (15 * np.roll(G.W[0], k, 1) + 26 * np.roll(G.W[1], int(k * 1.3), 1)); fl = np.clip(.30 + .55 * np.cos(5 * A + 1.4 * np.sin(t * 9)) + .45 * np.roll(G.W[0][0], k, 1), 0, 1.3); G.F = np.maximum(G.F, ring * fl * 1.1); G.T = np.maximum(G.T, ring * fl * .75)
            G.burn(dt, 3.2, 1.7); G.U[1] += dt * 15 * G.T; G.swirl(dt, .42); G.U[0] += -Z / (R + .1) * dt * 5 * hot; G.U[2] += X / (R + .1) * dt * 5 * hot; G.U *= 1 - dt * 1.0; G.project(); m = 1 - body * .9; G.U[0] *= m; G.U[2] *= m; e = 1 - np.clip((R - 1.1) / .2, 0, 1); G.T *= e; G.F *= e
        if f >= 26: fr.append(G.shot(.8))
    fr = [ball.seam(fr[N + i], fr[i], (i + 1) / 7) if i < 6 else fr[i] for i in range(N)]; o = []
    yy, xx = np.mgrid[0:128, 0:96]; ft = np.clip((118 + 7 * np.sqrt(np.clip(1 - ((xx - 47.5) / 34) ** 2, 0, 1)) - yy) / 9, 0, 1)[..., None]
    for a in fr: a = np.where(a[..., 3:] > 0, a * np.clip((a[..., 3:] - .07) / .12, 0, 1), 0) * ft; S = Image.new('RGBA', (160, 208), (0, 0, 0, 0)); ball.put(S, a, 0, 0, 160, 208, crop=(0, 3, 96, 128), edge=.05); o.append(S)
    return o
def wing(w=272, h=336):   # one wing of light (the other is its mirror): root at the left edge, a third of the way up
    q = 3; H, W = h * q, w * q; y, x = (np.mgrid[0:H, 0:W] + .5) / (w * q); L = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32); rs = np.random.RandomState(4); arm = lambda s: (0.03 + .43 * s + .05 * math.sin(s * 3), .86 - .72 * math.sin(s * 1.62) ** .9)
    for row, (k, l0, l1, wd, br) in enumerate(((13, .56, .40, .050, .72), (12, .36, .27, .046, .86), (11, .19, .16, .040, 1.0))):
        for i in range(k):
            s = i / (k - 1); ox, oy = arm(.10 + .90 * s if row < 2 else s); an = 1.46 - 1.32 * s ** 1.15 + rs.normal() * .02 + row * .04; Ln = (l0 * (.52 + .58 * math.sin(.35 + s * 1.9)) if row == 0 else l0 + (l1 - l0) * abs(s - .5)) * (1 + rs.normal() * .03); ca, sa = math.cos(an), math.sin(an); t = ((x - ox) * ca + (y - oy) * sa) / Ln; m = (t > -.02) & (t < 1.02); v = -(x - ox) * sa + (y - oy) * ca - .16 * Ln * t * t; hw = wd * np.clip(np.minimum(t * 6 + .35, 1), 0, 1) * np.sqrt(np.clip(1 - np.clip((t - .62) / .40, 0, 1) ** 2, 0, 1)); d = np.abs(v) / np.maximum(hw, 1e-4); a = sm(1.05, .90, d) * m
            sh = .30 + .55 * (1 - d) * .6 + .34 * sm(.75, 1, d) + .5 * np.exp(-(v / .0035) ** 2) + .13 * np.sin((t * 90 + d * 22) + 3 * np.sin(t * 9 + i)); sh = sh * (1.05 - .45 * t) * br; c = np.stack([sh * 1.05, sh * .92, sh * (.66 + .1 * row)], -1); L = L * (1 - a[..., None]) + np.clip(c, 0, 1.4) * a[..., None]; al = np.maximum(al * (1 - a * .15), a * (.92 - .35 * np.clip(t, 0, 1)))
    P = np.zeros((H, W), np.float32)
    for i in range(240): ox, oy = arm(i / 239); r = .026 * (1 - i / 239) ** .5 + .008; P = np.maximum(P, sm(r, r * .3, np.hypot(x - ox, y - oy)))
    L = np.maximum(L, P[..., None] * np.array([1.2, 1.1, .85])); al = np.maximum(al, P); glow = np.dstack([gf(L[..., i] * al, 16) for i in range(3)]) * .8 + np.dstack([gf(L[..., i] * al, 45) for i in range(3)]) * .5; out = L * al[..., None] + glow; e = np.minimum(1, np.minimum(np.minimum(y / .05, (h / w - y) / .05), (1 - x) / .05)); return rgba(down(np.clip(out * e[..., None], 0, 1), q))
def cut(im, box=None): return im.crop(box or im.getbbox())
if __name__ == '__main__':
    I = lambda n: Image.open(f'{SRC}/{n}.png').convert('RGBA'); SETS = {'shield': [I('shield')], 'helm': [I('helm')], 'wing': [wing()], 'slab': [I(f'slab_{i}').resize((120, 264), Image.LANCZOS) for i in range(4)], 'ban': [I(f'ban_{i}').resize((132, 264), Image.LANCZOS) for i in range(8)], 'fire': fire(), 'slash': slash(), 'blf': [I(f'bl_f_{i}').resize((160, 187), Image.LANCZOS) for i in range(10)], 'blb': [I(f'bl_b_{i}').resize((160, 187), Image.LANCZOS) for i in range(10)], 'dust': dust()}
    W = 1536; x = y = rh = 0; tab = {}; put = []
    for k, fs in SETS.items():
        w, h = fs[0].size
        if x + w > W or k in ('fire', 'slash', 'blf', 'dust'): x = 0; y += rh; rh = 0
        tab[k] = [x, y, w, h, (W - x) // w]; n0 = (W - x) // w
        for i, f in enumerate(fs):
            if i and i % n0 == 0: y += h; x = tab[k][0]; rh = 0
            put.append((f, x, y)); x += w; rh = max(rh, h)
    S = Image.new('RGBA', (W, y + rh), (0, 0, 0, 0)); [S.paste(f, (a, b)) for f, a, b in put]; S.save(OUT, quality=82, alpha_quality=84, method=6); print(S.size, os.path.getsize(OUT) // 1024, 'KB'); print('const KNA =', str(tab).replace("'", '') + ';')
    if len(sys.argv) > 2: b = Image.new('RGBA', S.size, (58, 64, 46, 255)); b.alpha_composite(S); b.convert('RGB').save(sys.argv[2] + '/kn.png')
