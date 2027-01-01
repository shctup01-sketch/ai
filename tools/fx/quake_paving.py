#!/usr/bin/env python3
"""the paving of the crypt as a tile: the joints of the scan, and on its stones the rock the crypt's own floor is made of.  python tools/fx/quake_paving.py <paving dir> <dir of ground materials> <outdir>   (then tools/fx/quake.py takes outdir as its paving)"""
import sys, os
import numpy as np
from PIL import Image
PAVE, GND, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); N = 2048; TM = 25 / 4 / 2 ** .5
def im(f, n=N, mode='RGB'): return np.asarray(Image.open(f).convert(mode).resize((n, n), Image.LANCZOS), np.float64) / 255
def blur(a, s): f = np.fft.fftfreq(N)[:, None] ** 2 + np.fft.rfftfreq(N)[None] ** 2; return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * s * s * f), (N, N))   # round the edge of the tile too
def over(n, m, what='base_color'): a = im(f'{GND}/{n}/{what}.jpg', max(64, int(N * m / TM)), 'L'); k = -(-N // len(a)); return np.tile(a, (k, k))[:N, :N]
q = np.random.RandomState(5); nz = lambda s: (lambda a: a / a.std())(blur(q.normal(size=(N, N)), s))
h0 = im(PAVE + '/height.jpg', N, 'L'); b = blur(h0, 5); lo, hi = np.quantile(b, [.04, .6]); st = np.clip((b - lo - (hi - lo) * .42) / ((hi - lo) * .16) + .22 * nz(5), 0, 1)   # 1 on a stone, 0 in a joint
ROWS = ((0, 104, (32, 152, 238, 333, 438)), (104, 208, (113, 210, 393)), (208, 312, (36, 172, 253, 460)), (312, 412, (90, 215, 338, 496)), (412, 512, (8, 152, 238, 378))); gap = np.full((N, N), 99.); X, Y = np.meshgrid((np.arange(N) + .5) * 512 / N, (np.arange(N) + .5) * 512 / N); X = X + 1.3 * nz(30); Y = Y + 1.3 * nz(30); tone = np.ones((N, N)); warm = np.zeros((N, N)); x = (np.arange(N) + .5) * 512 / N
for a, c, V in ROWS:
    y = slice(int(a * N / 512), int(c * N / 512)); k = np.searchsorted(V, x) % len(V); t = q.uniform(.78, 1.26, len(V)); w = q.rand(len(V)); tone[y] = t[k]; warm[y] = w[k]; gap = np.minimum(gap, np.minimum(abs(Y - a), 512 - abs(Y - a)))
    for v in V: g = abs(X - v); g[:y.start] = g[y.stop:] = 99; gap = np.minimum(gap, np.minimum(g, abs(512 - g)))
st = st * np.clip((gap - 1.7 - .5 * nz(7)) / 1.4, 0, 1)   # and every stone by itself
lum = .9 * over('moon_flat_macro_01', 2.6) + .6 * over('concrete_wall_007', 2.2); lum = lum / blur(lum, 90); det = np.clip(1 + 1.5 * (lum - 1), .5, 1.6) * np.clip(1 + .13 * nz(60) + .10 * nz(16) + .05 * nz(4), .5, 1.5)
rim = np.clip(st - np.clip(blur(st, 9) * 1.9 - .9, 0, 1), 0, 1) * np.clip(.35 + .5 * nz(10), 0, 1)   # worn edges
base = np.array([.118, .111, .101]) * (1 - warm[..., None]) + np.array([.128, .112, .091]) * warm[..., None]; c = base * (det * tone * (1 + .8 * rim))[..., None]; film = np.clip(.10 + .36 * nz(40), 0, .42) * st; mud = im(f'{GND}/brown_mud_dry/base_color.jpg') ** 2.2; c = c * (1 - film[..., None]) + mud * np.array([.21, .21, .195]) * film[..., None]   # trodden dirt
c = c * st[..., None] + (1 - st[..., None]) * (mud * .25 + np.array([.030, .026, .022])); Image.fromarray((np.clip(c * 2.6, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(OUT + '/base_color.png')
hh = st * (.80 + .05 * nz(50) + .03 * nz(12)) + .10 * (lum - 1) - .08 * rim + .18 * (1 - st); Image.fromarray((np.clip(hh, 0, 1) * 255).astype(np.uint8)).save(OUT + '/height.png'); Image.fromarray((np.clip(.86 + .05 * nz(8) + .1 * (1 - st), 0, 1) * 255).astype(np.uint8)).save(OUT + '/roughness.png')
