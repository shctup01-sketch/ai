#!/usr/bin/env python3
"""The mage's 마나 샤워, self-made (numpy only): a heaped cloud lit from above with mana glowing inside it, and the shining rain it lets fall.
python tools/fx/mana.py <dir>   -> rpg/fx/mana.webp (1024 x 1440), 50 px a metre
y 0: the cloud, 16 frames of 256 x 144, four a row, 10 a second, a loop; its middle at (128, 76)
y 576: rain, splashes and threads of mana winding up into the body, 18 frames of 168 x 288, six a row, 20 a second, a loop; the ground's middle at (84, 244)"""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); PX = 50; P = .5; ca, sa = math.cos(P), math.sin(P); r = np.random.RandomState(12)
# ---- the cloud
G = 26; NX, NY, NZ = int(5.0 * G), int(3.4 * G), int(2.6 * G); gx, gy, gz = np.meshgrid((np.arange(NX) + .5) / G - 2.5, (np.arange(NY) + .5) / G - 1.7, (np.arange(NZ) + .5) / G - .9, indexing='ij')
def fbm(seed):
    q = np.random.RandomState(seed); a = 0
    for s, k in ((7, 1), (3.6, .62), (1.9, .40), (1.0, .24)): b = gf(q.normal(size=gx.shape), s); a = a + b / b.std() * k
    return (a / a.std()).astype(np.float32)
A0, A1, A2 = fbm(1), fbm(2), fbm(3); PF = [(-1.45, .0, .05, .58), (-.80, .35, .16, .74), (-.75, -.45, .10, .66), (.0, .1, .22, .92), (.05, -.70, .06, .62), (.80, .30, .18, .78), (.85, -.40, .08, .66), (1.50, .05, .02, .54), (-.42, .15, .72, .62), (.45, .05, .80, .66), (.02, .1, 1.08, .46)]      # x, y, height, radius
def cloud(f):
    t = f / 16 * 2 * math.pi; n = A0 * .72 + (A1 * math.cos(t) + A2 * math.sin(t)) * .50; s = np.full(gx.shape, -9., np.float32)
    for i, (x, y, z, R) in enumerate(PF): q = 1 - np.sqrt((gx - x - .04 * math.sin(t + i)) ** 2 + (gy - y) ** 2 + ((gz - z - .03 * math.cos(t + i * 2)) * 1.12) ** 2) / R; s = np.logaddexp(s * 9, q * 9) / 9
    d = np.clip((s + n * .15 - .02) * 5, 0, 1) * np.clip((gz + .42 + n * .08) / .22, 0, 1) * 7.5                       # a flat, ragged floor
    sh = np.zeros_like(d); acc = np.zeros(d.shape[:2])
    for k in range(NZ - 1, -1, -1): sh[:, :, k] = acc; acc = np.roll(acc, -1, 0) * .5 + acc * .5 + d[:, :, k] / G                      # light falls from above, a little from the left
    sun = np.exp(-sh * .85) * .82 + np.exp(-sh * .20) * .18; core = np.zeros_like(d)
    for i, (x, y, z, w) in enumerate(((-.8, 0, .0, .50), (.1, -.2, .12, .62), (.9, .05, .0, .48))): core += np.exp(-((gx - x) ** 2 + (gy - y) ** 2 + ((gz - z) * 1.2) ** 2) / w ** 2) * (.75 + .35 * math.sin(t * (1 + i % 2) + i * 2.1))
    vein = np.exp(-(np.abs(A1 * math.cos(t) + A2 * math.sin(t)) / .16)) * np.clip(core, 0, 1)
    H, W, S = 144, 256, 72; T, V, X = np.meshgrid((np.arange(S) + .5) / S * 4.4 - 2.2, (76 - np.arange(H) - .5) / PX, (np.arange(W) + .5) / PX - 2.56, indexing='ij'); y = V * sa + T * ca; z = V * ca - T * sa + .22; ij = [(X + 2.5) * G - .5, (y + 1.7) * G - .5, (z + .9) * G - .5]; g = lambda a: map_coordinates(a, ij, order=1, mode='constant')
    dd, ss, cc, vv = g(d), g(sun), g(core), g(vein); dt = 4.4 / S; a = 1 - np.exp(-dd * dt); tr = np.cumprod(np.concatenate([np.ones((1, H, W)), 1 - a[:-1]]), 0); w = a * tr; ss = np.clip(ss, 0, 1)[..., None]
    c = np.array([.035, .07, .21]) * (1 - ss) + np.array([.62, .77, 1.0]) * ss + cc[..., None] * np.array([.05, .34, .85]) * .95 + vv[..., None] * np.array([.35, .60, .75]) * .9; L = (c * w[..., None]).sum(0); al = w.sum(0); u = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / 8; v = np.minimum(np.arange(H) + .5, H - .5 - np.arange(H)) / 8; e = np.clip(u, 0, 1)[None] * np.clip(v, 0, 1)[:, None]
    return np.dstack([np.clip(L / np.maximum(al, 1e-3)[..., None], 0, 1), al * e * .97])
# ---- the rain
N = 18; W, H, GX, GY = 168, 288, 84, 244; Q = 3; DR = []
while len(DR) < 78:
    a, d = r.uniform(0, 6.283), 1.42 * math.sqrt(r.rand()); x, y = d * math.cos(a), d * math.sin(a)
    if y > -.1 and abs(x) < .38: continue                                            # none falls through the body from behind
    DR.append((x, y, (len(DR) * .618 + r.uniform(0, .02)) % 1, r.uniform(.8, 1.25), r.uniform(0, 6.283)))
yy, xx = np.mgrid[0:H * Q, 0:W * Q]
def rain(f):
    E = np.zeros((H * Q, W * Q, 3), np.float32); at = lambda x, y, z: ((GX + x * PX) * Q, (GY - (y * sa + z * ca) * PX) * Q)
    def seg(p, q, w0, w1, c0, c1, k):                                                # a tapering streak of light from p to q
        m = 3.2 * max(w0, w1) + 2; x0, x1 = int(max(0, min(p[0], q[0]) - m)), int(min(W * Q, max(p[0], q[0]) + m)); y0, y1 = int(max(0, min(p[1], q[1]) - m)), int(min(H * Q, max(p[1], q[1]) + m))
        if x1 <= x0 or y1 <= y0: return
        X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]; dx, dy = q[0] - p[0], q[1] - p[1]; L = dx * dx + dy * dy + 1e-6; u = np.clip(((X - p[0]) * dx + (Y - p[1]) * dy) / L, 0, 1); d = np.hypot(X - p[0] - u * dx, Y - p[1] - u * dy); w = w0 + (w1 - w0) * u; g = np.exp(-(d / w) ** 2) + .22 * np.exp(-(d / (w * 2.4)) ** 2); E[y0:y1, x0:x1] += (g * k)[..., None] * (np.array(c0) + (np.array(c1) - np.array(c0)) * u[..., None])
    t = f / N; X = (xx / Q - GX) / PX; Y = (GY - yy / Q) / PX / sa; R = np.hypot(X, Y); th = np.arctan2(Y, X); rip = .5 + .5 * np.sin(R * 13 - t * 4 * math.pi + .9 * np.sin(3 * th + 2 * math.pi * t)); E += (np.clip(1 - R / 1.55, 0, 1) ** 1.3 * (.10 + .34 * rip ** 3))[..., None] * np.array([.18, .50, 1.0])
    for x, y, ph, s, an in DR:
        u = (t + ph) % 1; near = 1 - .22 * y
        if u < .60:
            z = 4.35 * (1 - u / .60); l = (.42 + .10 * s) * near; k = min(1, u * 9); a, b = at(x, y, z + l), at(x, y, z); seg(a, b, .5 * Q, 1.25 * s * near * Q, (.02, .10, .45), (.40, .85, 1.25), .85 * k); seg(at(x, y, z + .07), b, .9 * s * Q, 1.0 * s * near * Q, (.5, .7, .8), (1, 1, 1), .9 * k)
        else:
            q = (u - .60) / .40; k = (1 - q) ** 1.4; rr = .05 + .34 * q ** .6 * s; px, py = at(x, y, 0); d = np.hypot((xx - px) / (rr * PX * Q), (yy - py) / (rr * PX * Q * sa)); E += (np.exp(-((d - 1) * rr * PX / 1.1) ** 2) * k * .40)[..., None] * np.array([.30, .70, 1.1])
            for j in range(5):
                a = an + j * 1.257; vv = .30 * s * (.8 + .4 * ((j * 7 + ph * 10) % 1)); tt = q * .40; h = 2.3 * s * tt - 4.9 * tt * tt * 1.6
                if h > 0: a1 = at(x + math.cos(a) * vv * q, y + math.sin(a) * vv * q, h); a0 = at(x + math.cos(a) * vv * max(0, q - .08), y + math.sin(a) * vv * max(0, q - .08), h * .82); seg(a0, a1, .5 * Q, .85 * Q, (.2, .5, .9), (.8, .95, 1), k * .9)
    for j in range(3):                                                              # what falls is drunk in: three threads winding up into the body
        for i in range(26):
            def pt(i): u = i / 26; a = j * 2.0944 + t * 2.0944 + u * 5.2; R = 1.0 * (1 - u) ** .8 + .16; return at(R * math.cos(a), R * math.sin(a), .06 + 1.45 * u ** 1.25), math.sin(a)
            (p, s0), (q, _) = pt(i), pt(i + 1); u = i / 26; k = math.sin(math.pi * min(1, u * 1.02)) ** .8 * (.78 if s0 < .1 else .20) * (.7 + .3 * math.sin(2 * math.pi * (u * 2 - t) + j)); seg(p, q, (1.0 + .7 * (1 - u)) * Q, (1.0 + .7 * (1 - u)) * Q, (.16, .50, 1.05), (.26, .64, 1.15), .85 * k)
    E = E.reshape(H, Q, W, Q, 3).mean((1, 3)); E = 1 - np.exp(-E * 1.75); a = E.max(-1); u = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / 6; e = np.clip(u, 0, 1)[None]; return np.dstack([np.clip(E / np.maximum(a, 1e-3)[..., None], 0, 1), a * e])
S = Image.new('RGBA', (1024, 1440), (0, 0, 0, 0)); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')
with ThreadPoolExecutor(4) as ex:
    for f, a in enumerate(ex.map(cloud, range(16))): S.paste(im(a), (f % 4 * 256, f // 4 * 144))
    for f, a in enumerate(ex.map(rain, range(18))): S.paste(im(a), (f % 6 * 168, 576 + f // 6 * 288))
OUT = os.path.join(HERE, '../../rpg/fx/mana.webp'); S.save(OUT, quality=80, alpha_quality=80, method=6); print(S.size, os.path.getsize(OUT)); bg = Image.new('RGBA', S.size, (52, 58, 40, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
