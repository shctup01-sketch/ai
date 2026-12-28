# python tools/sel3d/flame.py <out.webp> [scale]     (pip install numpy numba pillow)
# A brazier's fire, really burnt: hot gas and fuel in a small box of air (buoyancy, swirl, pressure), its glow summed up along the line of sight. 40 pictures that close into a loop, 8 x 5.
import sys, math, numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import zoom, gaussian_filter
K = float(sys.argv[2]) if len(sys.argv) > 2 else 1; NX, NZ = int(64 * K), int(144 * K); DT = 1 / 48; CELL = 1.1 / NX; NF, LAP, SUB = 40, 14, 2; rng = np.random.default_rng(3)
@njit(parallel=True, fastmath=True)
def adv(q, u, v, w, k):
    a, b, c = q.shape; o = np.zeros_like(q)
    for i in prange(1, a - 1):
        for j in range(1, b - 1):
            for l in range(1, c - 1):
                x = min(max(i - u[i, j, l] * k, .5), a - 1.5); y = min(max(j - v[i, j, l] * k, .5), b - 1.5); z = min(max(l - w[i, j, l] * k, .5), c - 1.5); X, Y, Z = int(x), int(y), int(z); f, g, h = x - X, y - Y, z - Z
                o[i, j, l] = (1 - f) * ((1 - g) * ((1 - h) * q[X, Y, Z] + h * q[X, Y, Z + 1]) + g * ((1 - h) * q[X, Y + 1, Z] + h * q[X, Y + 1, Z + 1])) + f * ((1 - g) * ((1 - h) * q[X + 1, Y, Z] + h * q[X + 1, Y, Z + 1]) + g * ((1 - h) * q[X + 1, Y + 1, Z] + h * q[X + 1, Y + 1, Z + 1]))
    return o
def sharp(q, u, v, w, k):      # there and back again: what the step blurred is given back
    f = adv(q, u, v, w, k); b = adv(f, u, v, w, -k); return np.clip(f + .5 * (q - b), np.minimum(f * .8, f * 1.2), np.maximum(f * 1.2, f * .8))
@njit(parallel=True, fastmath=True)
def press(u, v, w, p, n):
    a, b, c = u.shape; d = np.zeros_like(u)
    for i in prange(1, a - 1):
        for j in range(1, b - 1):
            for l in range(1, c - 1): d[i, j, l] = .5 * (u[i + 1, j, l] - u[i - 1, j, l] + v[i, j + 1, l] - v[i, j - 1, l] + w[i, j, l + 1] - w[i, j, l - 1])
    for it in range(n):
        for col in range(2):
            for i in prange(1, a - 1):
                for j in range(1, b - 1):
                    for l in range(1 + (i + j + col) % 2, c - 1, 2): p[i, j, l] += 1.7 * ((p[i - 1, j, l] + p[i + 1, j, l] + p[i, j - 1, l] + p[i, j + 1, l] + (p[i, j, l - 1] if l > 1 else p[i, j, l]) + p[i, j, l + 1] - d[i, j, l]) / 6 - p[i, j, l])
    for i in prange(1, a - 1):
        for j in range(1, b - 1):
            for l in range(1, c - 1): u[i, j, l] -= .5 * (p[i + 1, j, l] - p[i - 1, j, l]); v[i, j, l] -= .5 * (p[i, j + 1, l] - p[i, j - 1, l]); w[i, j, l] -= .5 * (p[i, j, l + 1] - p[i, j, l - 1])
def swirl(u, v, w, e):
    gr = lambda q, ax: np.gradient(q, axis=ax); cx, cy, cz = gr(w, 1) - gr(v, 2), gr(u, 2) - gr(w, 0), gr(v, 0) - gr(u, 1); m = np.sqrt(cx**2 + cy**2 + cz**2); nx, ny, nz = gr(m, 0), gr(m, 1), gr(m, 2); l = np.sqrt(nx**2 + ny**2 + nz**2) + 1e-4; nx /= l; ny /= l; nz /= l
    u += e * (ny * cz - nz * cy); v += e * (nz * cx - nx * cz); w += e * (nx * cy - ny * cx)
sh = (NX, NX, NZ); u, v, w, p, T, F = (np.zeros(sh, np.float32) for _ in range(6)); g = (np.arange(NX) + .5) / NX - .5; X, Y, Z = np.meshgrid(g * 1.1, g * 1.1, np.arange(NZ) * CELL, indexing='ij'); logs = [(-.12, .02, .11), (.1, .05, .1), (.01, -.1, .12), (.17, -.06, .06), (-.04, .13, .07), (-.2, -.05, .055)]
frames = []; k = DT / SUB / CELL
for f in range(60 + NF + LAP):
    for s in range(SUB):
        t = (f + s / SUB) * DT; src = np.zeros(sh, np.float32)
        for i, (a, b, r) in enumerate(logs): r = r * (1 + .22 * math.sin(t * (5.1 + i) + i * 2) * math.sin(t * 2.3 + i)); src = np.maximum(src, np.clip(1.6 - 1.6 * np.sqrt((X - a - .02 * math.sin(t * 3 + i))**2 + (Y - b)**2 + ((Z - .05) * 1.2)**2) / r, 0, 1))
        if s == 0: nz = zoom(rng.random((9, 9, 18), dtype=np.float32), (NX / 9, NX / 9, NZ / 18), order=1)[:NX, :NX, :NZ]; kx, ky = [zoom(rng.standard_normal((7, 7, 13)).astype(np.float32), (NX / 7, NX / 7, NZ / 13), order=1)[:NX, :NX, :NZ] for _ in (0, 1)]
        u += kx * T * .16; v += ky * T * .16      # the air is never still: broad shoves that make the tongues whip and part
        src *= .35 + 1.0 * nz; F = np.maximum(F, src); T = np.maximum(T, src * 1.0)
        w += (T * 11.5) * DT / SUB; swirl(u, v, w, .10); u *= .996; v *= .996; gust = .5 * math.sin(t * 2.4) + .35 * math.sin(t * 5.3 + 1); u += gust * T * DT / SUB
        press(u, v, w, p, 28); u, v, w = adv(u, u, v, w, k), adv(v, u, v, w, k), adv(w, u, v, w, k); T, F = sharp(T, u, v, w, k), sharp(F, u, v, w, k); F = np.maximum(F - (.72 + 1.0 * (1 - F)) * DT / SUB, 0); T = np.maximum(T * (1 - 1.1 * DT / SUB) - .1 * DT / SUB, 0)
        for q in (u, v, w): q[[0, -1]] = 0; q[:, [0, -1]] = 0; q[..., 0] = 0
    if f >= 60: frames.append(F.copy())
    if f % 20 == 0: print(f, float(w.max()), float((F.max((0, 1)) > .1).sum() * CELL), flush=True)
def look(F):      # soot glows by its heat: yellow-white in the thick of it, orange, then deep red where it cools; blue-less
    h = np.clip(F, 0, 1.1); h = gaussian_filter(h, .6); e = np.maximum(h - .06, 0)**1.35; A = lambda c: (e * c).sum(1) * CELL * 15
    d = A(1.); hot = (e * h).sum(1) / np.maximum(e.sum(1), 1e-5); m = np.clip((hot - .2) / .75, 0, 1); R, G, B = d * 1.5, d * (.13 + .42 * m**1.3), d * (.008 + .15 * m**3); I = np.stack([R, G, B], -1).transpose(1, 0, 2)[::-1]; return 1 - np.exp(-I)
L = [look(q) for q in frames]; out = []
for i in range(NF): a = L[i]; j = i + NF; out.append(a if j >= len(L) else a * (i / LAP) + L[j] * (1 - i / LAP))
W, H = 128, 224; S = Image.new('RGB', (W * 8, H * 5))
for i, a in enumerate(out):
    n, m = a.shape[0], a.shape[1]; a = a[int(n * .22):, int(m * .17):m - int(m * .17)]**(1 / 2.2); fy = np.clip((np.arange(a.shape[0]) / a.shape[0]) * 12, 0, 1)[:, None, None]; S.paste(Image.fromarray((np.clip(a * fy, 0, 1) * 255).astype('uint8')).resize((W, H), Image.LANCZOS), (i % 8 * W, i // 8 * H))
S.save(sys.argv[1], quality=80, method=6); S.save(sys.argv[1] + '.png')
