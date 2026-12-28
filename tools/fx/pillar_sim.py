#!/usr/bin/env python3
"""The fire of the mage's 플레임 필라: a real gas simulation (3D, numpy), seen from the game's camera angle. Self-made.
python tools/fx/pillar_sim.py <outdir>   -> fire_000.png ... (RGBA, one per 1/24 s): eruption, standing fire, dying down
Then python tools/fx/pillar.py <outdir> (ground, bpy) and python tools/fx/pillar_pack.py <outdir>"""
import sys, os, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.fft import dctn, idctn
from scipy.ndimage import map_coordinates, gaussian_filter as gf, affine_transform
from PIL import Image
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); Q = float(os.environ.get('Q', '1'))
BW = 5.8; NX = int(88 * Q); NZ = int(196 * Q); DX = BW / NX                                       # 5.8 m wide, 13 m high; the picture shows the middle 4.6 m
FPS = 24; SUB = 3; DT = 1 / FPS / SUB; N0, NL, NE = 12, 34, 14                            # eruption, standing (part of it folds into the loop), after the source is shut
POOL = ThreadPoolExecutor(4); rs = np.random.RandomState(5); sh = (NX, NX, NZ)
g = (np.arange(NX) + .5) * DX - BW / 2; z = (np.arange(NZ) + .5) * DX; X, Y, Z = np.meshgrid(g, g, z, indexing='ij', sparse=True); R = np.hypot(X, Y)
I = np.stack(np.meshgrid(np.arange(NX), np.arange(NX), np.arange(NZ), indexing='ij')).astype(np.float32)
kx = np.cos(np.pi * np.arange(NX) / NX); kz = np.cos(np.pi * np.arange(NZ) / NZ); lam = 2 * (kx[:, None, None] + kx[None, :, None] + kz[None, None]) - 6; lam[0, 0, 0] = 1
U = np.zeros((3,) + sh, np.float32); T = np.zeros(sh, np.float32); F = np.zeros(sh, np.float32); S = np.zeros(sh, np.float32)
grad = lambda a, ax: np.gradient(a, axis=ax)
def adv(q, P): return map_coordinates(q, P, order=1, mode='nearest', prefilter=False)
def curlnoise(size, seed):                                                               # a divergence-free random wind, wraps round in every direction
    q = np.random.RandomState(seed).normal(size=(3,) + sh).astype(np.float32); q = np.stack([gf(a, size / DX, mode='wrap') for a in q]); w = lambda a, ax: np.roll(a, -1, ax) - np.roll(a, 1, ax)
    c = np.stack([w(q[2], 1) - w(q[1], 2), w(q[0], 2) - w(q[2], 0), w(q[1], 0) - w(q[0], 1)]); return (c / c.std()).astype(np.float32)
W1, W2 = curlnoise(.34, 1), curlnoise(.13, 2)
def swell(t, k):                                                                         # slow lumps wandering round the vent, so the source never burns evenly
    a = np.arctan2(Y, X); return .55 + .45 * np.sin(a * 3 + t * 5.1 + k) * np.sin(a * 2 - t * 7.3 + R * 5 + k * 2) 
def step(t, src):
    global U, T, F, S
    P = I - U * DT / DX; F, T, S, *V = POOL.map(lambda q: adv(q, P), [F, T, S, *U]); k = int(t * 9.5 / DX); k2 = int(t * 12 / DX); hot = np.clip(T * 1.6, 0, 1) * np.clip(Z / 1.2, .25, 1); W = DT * hot * (34 * np.roll(W1, k, 3) + 46 * np.roll(W2, k2, 3)); U = V + W
    if src > 0:
        m = np.exp(-(R / .52) ** 6) * np.exp(-(Z / .30) ** 2) * src; w = m * (.55 + .75 * swell(t, 0) + .35 * rs.rand(NX, NX, 1)); F = np.maximum(F, np.clip(w * 1.35, 0, 1.5)); T = np.maximum(T, np.clip(w * 1.1, 0, 1.3)); U[2] = U[2] * (1 - m) + m * (19 + 22 * (src - 1) + 4.0 * swell(t, 2))
        ring = np.exp(-((R - 1.25) / .26) ** 2) * np.exp(-(Z / .22) ** 2) * np.clip(swell(t * 1.4, 4) - .45, 0, 1) * 1.7 * min(src, 1); F = np.maximum(F, ring); T = np.maximum(T, ring * .85)          # low tongues round the vent
    burn = np.minimum(F, DT * (1.5 + 1.6 * F)); F = F - burn; T = T + burn * 1.05; S = S + burn * .35; T = T * (1 - DT * (.75 + 2.4 * T ** 3)) - DT * .20; T = T * (1 - np.clip(DT * 9 * np.clip(R - (.95 - .035 * Z), 0, 1.5), 0, .6)) * (1 - np.clip(DT * .35 * np.clip(Z - 5, 0, 9), 0, .5)); T = np.clip(T, 0, 2); S = S * (1 - DT * .8)
    U[2] += DT * 17.0 * T
    tw = DT * 5.2 * np.clip(T, 0, 1) * np.exp(-Z / 7); U[0] += -Y / (R + .35) * tw * 2.2; U[1] += X / (R + .35) * tw * 2.2; pull = DT * 30 * np.clip(R - .55, 0, 1.2) * np.exp(-((Z - 4) / 5) ** 4); U[0] -= X / (R + .1) * pull; U[1] -= Y / (R + .1) * pull   # it turns, and draws in at the waist
    c = np.stack([grad(U[2], 1) - grad(U[1], 2), grad(U[0], 2) - grad(U[2], 0), grad(U[1], 0) - grad(U[0], 1)]); m = np.sqrt((c ** 2).sum(0)); n = np.stack([grad(m, a) for a in range(3)]); n /= np.sqrt((n ** 2).sum(0)) + 1e-4; e = DT / DX * .030 * 14          # keep the small curls alive
    U[0] += e * (n[1] * c[2] - n[2] * c[1]); U[1] += e * (n[2] * c[0] - n[0] * c[2]); U[2] += e * (n[0] * c[1] - n[1] * c[0]); U *= (1 - DT * .5)
    U[2][:, :, 0] = np.maximum(U[2][:, :, 0], 0); d = np.zeros(sh, np.float32); fx = .5 * (U[0][1:] + U[0][:-1]); fy = .5 * (U[1][:, 1:] + U[1][:, :-1]); fz = .5 * (U[2][:, :, 1:] + U[2][:, :, :-1])
    d[:-1] += fx; d[1:] -= fx; d[:, :-1] += fy; d[:, 1:] -= fy; d[:, :, :-1] += fz; d[:, :, 1:] -= fz; d[:, :, 0] -= np.maximum(U[2][:, :, 0], 0); d[:, :, -1] += np.maximum(U[2][:, :, -1], 0)
    p = dctn(d, type=2, workers=4) / lam; p[0, 0, 0] = 0; p = idctn(p, type=2, workers=4).astype(np.float32); U[0] -= grad(p, 0); U[1] -= grad(p, 1); U[2] -= grad(p, 2)
PI = .5; ca, sa = math.cos(PI), math.sin(PI); OH = int(320 * 1); OW = 160; WM = 4.6; HM = WM * OH / OW; FOOT = 1.05     # picture: 4.6 m wide; the vent's centre stands FOOT m above its lower edge
def shot(k):
    u = (np.arange(OH) + .5) * HM / OH - FOOT; tt = (np.arange(NX) + .5) * DX / ca - BW / 2 / ca; UU, TT = np.meshgrid(u, tt, indexing='ij'); zz = UU / ca + TT * sa; yy = -TT * ca    # every ray crosses the column's axis plane at its middle
    P = np.stack(np.broadcast_arrays(((np.arange(OW) + .5) * WM / OW - WM / 2 + BW / 2)[:, None, None] / DX - .5, ((yy + BW / 2) / DX - .5)[None], (zz / DX - .5)[None])).astype(np.float32); t = map_coordinates(T, P, order=1, mode='constant', prefilter=False); s = map_coordinates(S, P, order=1, mode='constant', prefilter=False)
    e = np.clip(t - .13, 0, 9); em = np.stack([e ** 1.1 * 15, np.clip(e - .09, 0, 9) ** 1.55 * 13, np.clip(e - .30, 0, 9) ** 2.0 * 15], -1); a = (np.clip(t - .10, 0, 1) * 3.4 + s * .45) * DX
    tr = np.exp(-np.cumsum(a[:, :, ::-1], 2)); L = (em[:, :, ::-1] * (tr * DX)[..., None]).sum(2); A = 1 - tr[:, :, -1]                                                     # nearest slice first
    L = 1 - np.exp(-L * 1.0); A = np.maximum(np.clip(A * 1.15, 0, 1) * .97, L.max(-1)); im = np.dstack([L, A]).transpose(1, 0, 2)[::-1]; Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{OUT}/raw_{k:03d}.png')
    # stored straight (not multiplied by its cover) in pack
n = N0 + NL + NE
for f in range(n):
    for s in range(SUB):
        t = (f * SUB + s) * DT; src = (1.9 - .9 * min(1, t / .22)) if f < N0 + NL else max(0, 1 - (f - N0 - NL + s / SUB) / 3); step(t, src)
    shot(f); print(f, float(T.max()), float(np.abs(U).max()), flush=True)
