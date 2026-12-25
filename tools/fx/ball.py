#!/usr/bin/env python3
"""The mage's 파이어볼: two 3D gas simulations of our own (numpy/scipy). Self-made, no outside pictures.
python tools/fx/ball.py [path for a look at the frames] -> rpg/fx/ball.webp (1024 x 640)
  y 0   : 16 frames of 256 x 96, four a row: the ball flying to the right, a seamless loop; its middle is at (208, 48), its radius 22
  y 384 : 16 frames of 128 x 128, eight a row: the burst where it strikes"""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.fft import dstn, idstn
from scipy.ndimage import map_coordinates, gaussian_filter as gf
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/ball.webp'); DBG = sys.argv[1] if len(sys.argv) > 1 else None
POOL = ThreadPoolExecutor(4)

class Gas:
    """x right, y up, z towards the eye; open on every side (no pressure outside the box)"""
    def __init__(s, n, dx, seed):
        s.n = n; s.dx = dx; s.U = np.zeros((3,) + n, np.float32); s.T = np.zeros(n, np.float32); s.F = np.zeros(n, np.float32); s.S = np.zeros(n, np.float32)
        s.I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij')).astype(np.float32); l = [2 * np.cos(np.pi * (np.arange(k) + 1) / k) - 2 for k in n]; s.lam = l[0][:, None, None] + l[1][None, :, None] + l[2][None, None]
        s.W = [s.curl(size, seed + i) for i, size in enumerate((.30, .13))]
    def curl(s, size, seed):
        q = np.random.RandomState(seed).normal(size=(3,) + s.n).astype(np.float32); q = np.stack([gf(a, size / s.dx, mode='wrap') for a in q]); w = lambda a, ax: np.roll(a, -1, ax) - np.roll(a, 1, ax)
        c = np.stack([w(q[2], 1) - w(q[1], 2), w(q[0], 2) - w(q[2], 0), w(q[1], 0) - w(q[0], 1)]); return (c / c.std()).astype(np.float32)
    def adv(s, dt): P = s.I - s.U * dt / s.dx; s.F, s.T, s.S, *V = POOL.map(lambda q: map_coordinates(q, P, order=1, mode='nearest', prefilter=False), [s.F, s.T, s.S, *s.U]); s.U = np.stack(V)
    def burn(s, dt, rate, cool):
        b = np.minimum(s.F, dt * rate * (1 + s.F)); s.F = s.F - b; s.T = s.T + b * 1.05; s.S = s.S + b * .4; s.T = np.clip(s.T * (1 - dt * (cool + 2.6 * s.T ** 3)) - dt * .25, 0, 2); s.S *= 1 - dt * .9
    def swirl(s, dt, e):                                                                   # keeps the small curls alive
        g = lambda a, ax: np.gradient(a, axis=ax); U = s.U; c = np.stack([g(U[2], 1) - g(U[1], 2), g(U[0], 2) - g(U[2], 0), g(U[1], 0) - g(U[0], 1)]); m = np.sqrt((c ** 2).sum(0)); n = np.stack([g(m, a) for a in range(3)]); n /= np.sqrt((n ** 2).sum(0)) + 1e-4; k = dt / s.dx * e
        U[0] += k * (n[1] * c[2] - n[2] * c[1]); U[1] += k * (n[2] * c[0] - n[0] * c[2]); U[2] += k * (n[0] * c[1] - n[1] * c[0])
    def project(s, base=(0, 0, 0), push=None):                                             # push: gas made on the spot (a blast swells)
        V = [s.U[a] - base[a] for a in range(3)]; d = np.zeros(s.n, np.float32)
        for a in range(3):
            q = np.pad(V[a], [(1, 1) if k == a else (0, 0) for k in range(3)], mode='edge'); f = .5 * (np.take(q, range(1, s.n[a] + 2), a) + np.take(q, range(0, s.n[a] + 1), a)); d += np.diff(f, axis=a)
        if push is not None: d -= push
        p = idstn(dstn(d, type=2, workers=4) / s.lam, type=2, workers=4).astype(np.float32)
        for a in range(3): s.U[a] -= np.gradient(p, axis=a)
    def shot(s, gain=1.0):                                                                 # seen straight from the side: light through the smoke, nearest slice first
        t = s.T[:, :, ::-1]; e = np.clip(t - .13, 0, 9); em = np.stack([e ** 1.1 * 15, np.clip(e - .09, 0, 9) ** 1.55 * 13, np.clip(e - .30, 0, 9) ** 2.0 * 15], -1) * gain; a = (np.clip(t - .10, 0, 1) * 3.6 + s.S[:, :, ::-1] * .7) * s.dx * SC
        tr = np.exp(-np.cumsum(a, 2)); L = (em * (tr * s.dx * SC)[..., None]).sum(2); A = 1 - tr[:, :, -1]; L = 1 - np.exp(-L); A = np.maximum(np.clip(A * 1.15, 0, 1) * .97, L.max(-1)); return np.dstack([L, A]).transpose(1, 0, 2)[::-1]     # colour multiplied by its cover
SC = 2.4       # optical thickness: these flames are small, yet should look as full as a big fire

def seam(A, B, w):                                       # the loop's seam: an even mix, its cover kept up so that it neither goes see-through nor brightens
    m = A * (1 - w) + B * w; c = np.clip(A[..., 3:] * math.sqrt(1 - w) + B[..., 3:] * math.sqrt(w), 0, 1)
    return np.clip(m * c / np.maximum(m[..., 3:], 1e-4), 0, 1)

def fly():
    """the ball stands still and the air streams past it. Unit: the ball's radius = .5"""
    n = (192, 80, 80); dx = 5.0 / n[0]; G = Gas(n, dx, 3); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((4.05, 5.0 * 80 / 192 / 2, 5.0 * 80 / 192 / 2))]; R = np.sqrt(X * X + Y * Y + Z * Z); V0 = 11.0; G.U[0] = -V0; fr = []; dt = 1 / 72
    core = np.clip((.50 - R) / .10, 0, 1); rs = np.random.RandomState(1)
    for f in range(20 + 28):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); k = int(t * V0 * .55 / dx); hot = np.clip(G.T * 1.8, 0, 1) * np.clip((.2 - X) / .6, 0, 1); G.U += dt * hot * (17 * np.roll(G.W[0], -k, 1) + 44 * np.roll(G.W[1], -int(k * 1.3), 1))
            j = int(t * 2.2 / dx); v = np.roll(G.W[1][1], -j, 0) + .6 * np.roll(G.W[0][2], -j, 0); vein = np.exp(-(v / .42) ** 2)      # the skin: a dark red crust with white-hot seams that creep back over it
            G.F = np.maximum(G.F, core * (.62 + .55 * vein + .15 * rs.rand(*n))); G.burn(dt, 3.0, 2.3); G.T = G.T * (1 - core) + core * (.46 + .85 * vein); sk = np.exp(-((R - .56) / .07) ** 2) * np.clip(.35 - X, 0, 1); G.F = np.maximum(G.F, sk * 1.25); G.T = np.maximum(G.T, sk * (.45 + .6 * vein))
            y = np.hypot(Y, Z) + 1e-3; pull = dt * 26 * np.clip(y - (.16 + .09 * np.clip(X + 4, 0, 4)), 0, .6) * np.clip(-X, 0, 1); G.U[1] -= Y / y * pull * 1.6; G.U[2] -= Z / y * pull * 1.6; G.T *= 1 - np.clip(dt * 30 * np.clip(y - (.60 + .115 * np.clip(X, -4, 0)), 0, .3) / .3, 0, .6); G.U[1] += dt * 4 * G.T                                     # the wake draws the flames together to a point
            G.swirl(dt, .32); m = core; G.U[0] = G.U[0] * (1 - m) - m * V0 * .35; G.U[1] *= 1 - m * .5; G.U[2] *= 1 - m * .5; G.project((-V0, 0, 0)); s = 1 - np.clip((np.hypot(Y, Z) - .8) / .2, 0, 1); G.T *= s; G.F *= s
        if f >= 20: fr.append(G.shot())
        print('fly', f, float(G.T.max()), float(np.abs(G.U).max()), flush=True)
    N = 16; return [seam(fr[N + i], fr[i], (i + 1) / 7) if i < 6 else fr[i] for i in range(N)]

def burst():
    """a ball of hot gas let go at once: it swells, tears into tongues, rises and smokes out. Unit: 1 = the ball's width"""
    n = (128, 128, 112); dx = 4.4 / 128; G = Gas(n, dx, 11); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((2.2, 1.95, 4.4 * 112 / 128 / 2))]; R = np.sqrt(X * X + Y * Y + Z * Z) + 1e-3; fr = []; dt = 1 / 84; lump = .72 + .16 * G.W[0][0] + .10 * G.W[1][1]
    m = np.clip((.46 * lump / .72 - R) / .12, 0, 1); G.F = m * 1.5; G.T = m * 1.3; G.U = np.stack([X, Y, Z]) / R * m * 15 * lump ** 3 * 1.7
    for f in range(16):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); hot = np.clip(G.T * 1.8, 0, 1); G.U += dt * hot * (60 * G.W[0] + 70 * G.W[1]); G.burn(dt, 3.6, 1.1 + t * 7); G.U[1] += dt * 16 * G.T; G.swirl(dt, .5); G.U *= 1 - dt * 3.4
            G.project(push=np.clip(G.T - .25, 0, 1) * dx * 30 * math.exp(-t * 16))
        fr.append(G.shot(1.1)); print('burst', f, float(G.T.max()), float(np.abs(G.U).max()), flush=True)
    return fr

def put(S, a, x, y, w, h, crop=None, edge=.06):                                       # the flame's own bloom is baked in, so the game lays each picture down once
    H, W = a.shape[:2]
    if crop: a = a[crop[1]:crop[3], crop[0]:crop[2]]; H, W = a.shape[:2]
    im = [np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for k in range(4)]; a = np.clip(np.dstack(im), 0, 1); a[..., :3] = 1 - (1 - a[..., :3]) * (1 - .38 * a[..., :3]); a[..., 3] = np.maximum(a[..., 3], a[..., :3].max(-1)); u = np.minimum(np.arange(w) + .5, w - np.arange(w) - .5) / w; v = np.minimum(np.arange(h) + .5, h - np.arange(h) - .5) / h
    a = a * (np.clip(u / edge, 0, 1)[None, :] * np.clip(v / edge, 0, 1)[:, None])[..., None]; k = np.maximum(a[..., 3:], 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([a[..., :3] / k, a[..., 3]]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (x, y))

if __name__ == '__main__':
    S = Image.new('RGBA', (1024, 640), (0, 0, 0, 0)); A = fly(); B = burst()
    for i, a in enumerate(A): put(S, a, i % 4 * 256, i // 4 * 96, 256, 96, edge=.05)
    for i, a in enumerate(B): put(S, a, i % 8 * 128, 384 + i // 8 * 128, 128, 128, crop=(8, 0, 120, 112))
    if DBG: np.savez_compressed(DBG, A=np.array(A), B=np.array(B)); bg = Image.new('RGBA', S.size, (52, 58, 40, 255)); bg.alpha_composite(S); bg.convert('RGB').save(DBG + '.png')
    S.save(OUT, quality=80, alpha_quality=84, method=6); print(S.size, os.path.getsize(OUT))
