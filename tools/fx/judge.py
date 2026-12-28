#!/usr/bin/env python3
"""The mage's 하늘의 심판, self-made (numpy only); the sword itself is judge_sword.webp (tools/fx/judge).
python tools/fx/judge.py <dir>   -> rpg/fx/judge.webp (1280 x 1152)
y 0: the sky torn open, 10 frames of 256 x 160, five a row: storm cloud wound round a hole of light, a loop while it turns; 32 px a metre, middle (128, 80)
y 320: the blow, 15 frames of 256 x 224, five a row, 20 a second: light bursting up, dust and stone thrown out; 32 px a metre, the ground's middle (128, 166)
y 992, x 0: the seal laid on the ground, 320 x 154, 5 m across · x 320: the ground broken with light in the cracks, 320 x 154, 6.4 m across · x 640: the light that trails the sword, 480 x 96, its point at the right"""
import sys, os, math
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image, ImageDraw, ImageFilter
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); P = .5; ca, sa = math.cos(P), math.sin(P); r = np.random.RandomState(21); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def fbm(seed, N, ks, mode='wrap'):
    q = np.random.RandomState(seed); a = 0
    for s, k in ks: b = gf(q.normal(size=N), s, mode=mode); a = a + b / b.std() * k
    return (a / a.std()).astype(np.float32)
K = ((6, 1), (3, .6), (1.6, .38), (.8, .22)); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA'); A = Image.new('RGBA', (1280, 1152), (0, 0, 0, 0))
def edge(W, H, m): u = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / m; v = np.minimum(np.arange(H) + .5, H - .5 - np.arange(H)) / m; return np.clip(u, 0, 1)[None] * np.clip(v, 0, 1)[:, None]
# ---- the rift: noise in (angle, radius, height), threefold round so that a third of a turn is a loop
NT = 72; n1 = fbm(1, (NT, 72, 48), ((5, 1), (2.6, .7), (1.3, .45), (.7, .25)))
def rift(f):
    W, H, S = 256, 160, 64; T, V, X = np.meshgrid((np.arange(S) + .5) / S * 8 - 4, (80 - np.arange(H) - .5) / 32, (np.arange(W) + .5) / 32 - 4, indexing='ij'); T = T + (np.random.RandomState(f).rand(1, H, W) - .5) * 8 / S; y = V * sa + T * ca; z = V * ca - T * sa; R = np.hypot(X, y) + 1e-3; th = np.arctan2(y, X) + f / 10 * 2.0944 + 2.6 * np.log(R + .35)
    q = map_coordinates(n1, [(th / 2.0944 * NT) % NT, np.clip(R / 4.2 * 72, 0, 71), np.clip((z + 1.1) / 2.2 * 48, 0, 47)], order=1, mode='wrap'); hole = 1.05 + .10 * q; thick = .62 * np.exp(-((R - 2.0) / 1.15) ** 2) + .05
    d = np.clip(1.0 + q * .62 - np.abs(z) / thick * .9 - np.clip((R - 2.5) / .9, 0, 9), 0, 1.4) * sm((R - hole) / .28) * 5.0 * np.clip((1.05 - z) / .3, 0, 1); dt = 8 / S; a = 1 - np.exp(-d * dt); tr = np.cumprod(np.concatenate([np.ones((1, H, W)), 1 - a[:-1]]), 0); w = a * tr
    glow = np.exp(-np.clip(R - hole, 0, 9) / .42)[..., None]; up = np.clip(.45 + z * .7 + q * .16, 0, 1)[..., None]; c = np.array([.10, .10, .17]) + up * np.array([.34, .35, .44]) + glow * np.array([1.0, .74, .34]) * 1.15; L = (c * w[..., None]).sum(0); al = w.sum(0)
    beam = np.exp(-(R / .62) ** 2) * np.clip((2.0 - z) / 2, 0, 1) * np.exp(-np.clip(-z - .2, 0, 9) * .8) + .9 * np.exp(-((R - .2) / 1.0) ** 4) * np.exp(-(z / .14) ** 2); e = 1 - np.exp(-(beam * tr).sum(0) * dt * 4.2); E = e[..., None] * np.array([1.0, .90, .66]); L = L + E * (1 - L); al = np.maximum(al, e); g = edge(W, H, 12)
    return np.dstack([np.clip(L / np.maximum(al, 1e-3)[..., None], 0, 1), al * g])
# ---- the blow
n2 = fbm(2, (128, 64, 96), ((8, 1), (4, .8), (2, .5), (1, .3))); RK = [(r.uniform(0, 6.283), r.uniform(1.4, 4.2), r.uniform(2.6, 5.4), r.uniform(.045, .13), r.uniform(0, 6)) for _ in range(34)]; RAY = [(r.uniform(-1.25, 1.25), r.uniform(.6, 1), r.uniform(.03, .085)) for _ in range(17)]
def blow(f):
    W, H, S = 256, 224, 72; t = (f + .6) / 20; T, V, X = np.meshgrid((np.arange(S) + .5) / S * 8 - 4, (166 - np.arange(H) - .5) / 32, (np.arange(W) + .5) / 32 - 4, indexing='ij'); T = T + (np.random.RandomState(50 + f).rand(1, H, W) - .5) * 8 / S; y = V * sa + T * ca; z = V * ca - T * sa; G = z > 0; z = np.maximum(z, 0); R = np.hypot(X, y) + 1e-3; th = np.arctan2(y, X)
    q = map_coordinates(n2, [(th / 6.2832 * 128) % 128, np.clip((R / 4 - t * .35 + 1) * 64, 0, 127) % 64, (z / 3 * 96 - t * 30) % 96], order=1, mode='wrap'); fr = .5 + 2.9 * (1 - math.exp(-t * 6.5)); hi = .30 + 1.15 * (1 - math.exp(-t * 5))                      # a ring of dust rolling out, curling at its lip
    d = np.clip(1.15 - ((R - fr + .28) / (.42 + .55 * t)) ** 2 - (np.clip(z - hi * .32, 0, 9) / (hi * .55)) ** 2 + q * .55, 0, 1.3) * 3.6 * max(0, 1 - t / .74) ** 1.1 * G + np.clip(.9 - (R / (.7 + t)) ** 2 - (z / (.8 + 2.2 * t)) ** 2 + q * .5, 0, 1) * 2.2 * max(0, 1 - t / .60) * min(1, t / .08) * G
    dt = 8 / S; a = 1 - np.exp(-d * dt); tr = np.cumprod(np.concatenate([np.ones((1, H, W)), 1 - a[:-1]]), 0); w = a * tr; hot = np.exp(-R / (.5 + .7 * math.exp(-t * 4))) * math.exp(-t * 5.5); lit = np.clip(.50 + .35 * z + q * .15, 0, 1)[..., None]; c = np.array([.20, .165, .13]) + lit * np.array([.42, .37, .30]) + hot[..., None] * np.array([1.7, 1.25, .62]); L = (c * w[..., None]).sum(0); al = w.sum(0)
    rs = (.62 * math.exp(-t * 7) + .10) * np.exp(-z / 3.2) + .10; e = np.exp(-(R / rs) ** 1.5) * np.clip(.75 + .55 * map_coordinates(n2, [(th / 6.2832 * 128) % 128, np.full_like(z, 20), (z * 3 - t * 60) % 96], order=1, mode='wrap'), .1, 2) * sm((4.6 - z) / 2.4) * G * 3.4 * max(0, 1 - t / .45) ** 1.4 + np.exp(-((R - 3.6 * (1 - math.exp(-t * 9))) / .16) ** 2) * np.exp(-(z / .20) ** 2) * G * 2.6 * max(0, 1 - t / .32); E = (e * (.35 + .65 * tr)).sum(0) * dt
    x2, v2 = X[0], V[0]; an = np.arctan2(x2, np.maximum(v2 - .05, 1e-3)); RR = np.hypot(x2, v2 / ca)
    for a0, l, s in RAY: E = E + np.exp(-((an - a0) / s) ** 2) * np.exp(-(RR / (l * (1.4 + 9 * t))) ** 2) * (v2 > .02) * 1.5 * max(0, 1 - t / .26) * np.clip(RR * 1.6, 0, 1)
    E = E + 2.4 * np.exp(-(np.hypot(x2, (v2 - .4) / .9) / (.55 + 2.2 * t)) ** 2) * max(0, 1 - t / .22) ** 1.5; g3 = 1 - np.exp(-E[..., None] * np.array([1.5, 1.05, .50])); L = L + g3 * (1 - L); al = np.maximum(al, g3.max(-1)); C = np.dstack([np.clip(L / np.maximum(al, 1e-3)[..., None], 0, 1), al])
    s = Image.new('RGBA', (W * 4, H * 4), (0, 0, 0, 0)); dr = ImageDraw.Draw(s)                       # stone thrown out
    for a0, vr, vz, sz, sp in RK:
        zz = vz * t - 7.5 * t * t; rr = .15 + .12 * vr + vr * t * 1.3
        if zz < 0: continue
        px = 128 + rr * math.cos(a0) * 32; py = 166 - (rr * math.sin(a0) * sa + zz * ca) * 32; k = int(255 * min(1, (.75 - t) / .2) * min(1, max(0, t - .05) / .10)) if t < .75 else 0; ro = sp + t * 14; pt = [((px + math.cos(ro + j * 1.257) * sz * 32 * (1 + .35 * math.sin(j * 4 + sp))) * 4, (py + math.sin(ro + j * 1.257) * sz * 28) * 4) for j in range(5)]; dr.polygon(pt, fill=(74, 64, 54, k)); dr.polygon([pt[0], pt[1], (px * 4, py * 4)], fill=(168, 150, 124, k)); dr.polygon([pt[1], pt[2], (px * 4, py * 4)], fill=(118, 104, 86, k))
    b = im(C); b.alpha_composite(s.resize((W, H), Image.LANCZOS)); C = np.asarray(b, float) / 255; C = C.copy(); C[..., 3] *= edge(W, H, 12) * min(1, (15 - f) / 3); return C
with ThreadPoolExecutor(4) as ex:
    for f, a in enumerate(ex.map(rift, range(10))): A.paste(im(a), (f % 5 * 256, f // 5 * 160))
    for f, a in enumerate(ex.map(blow, range(15))): A.paste(im(a), (f % 5 * 256, 320 + f // 5 * 224))
# ---- the seal: engraved in light, laid flat
Z = 1280; s = Image.new('L', (Z, Z), 0); dr = ImageDraw.Draw(s); c0 = Z / 2; circ = lambda R, w: dr.ellipse([c0 - R, c0 - R, c0 + R, c0 + R], outline=255, width=w); pol = lambda a, R: (c0 + R * math.cos(a), c0 + R * math.sin(a))
for R, w in ((600, 9), (574, 4), (470, 5), (452, 10), (250, 7), (232, 3)): circ(R, w)
for j in range(8): a = j * math.pi / 4; dr.line([pol(a, 452), pol(a + 3 * math.pi / 4, 452)], fill=235, width=6)
for j in range(8):                                                                   # eight blades pointing in at the mark
    a = j * math.pi / 4 + math.pi / 8; dr.polygon([pol(a, 90), pol(a + .10, 215), pol(a, 238), pol(a - .10, 215)], fill=255); dr.polygon([pol(a, 604), pol(a + .035, 556), pol(a, 500), pol(a - .035, 556)], fill=255)
for j in range(48):                                                                  # letters of no language, made of strokes
    a = (j + .5) * 2 * math.pi / 48; q = np.random.RandomState(300 + j); ax = lambda u, v: pol(a + u * .045, 522 + v * 32); dr.line([ax(0, -1), ax(0, 1)], fill=255, width=6)
    for _ in range(q.randint(1, 4)): v0 = q.uniform(-1, 1); dr.line([ax(0, v0), ax(q.choice([-1, 1]) * .8, np.clip(v0 + q.uniform(-.7, .7), -1, 1))], fill=255, width=5)
for w in (0, 1): dr.line([pol(w * math.pi / 2, 70), pol(w * math.pi / 2 + math.pi, 70)], fill=255, width=9)
s = s.resize((640, 640), Image.LANCZOS); l = np.asarray(s, float) / 255; g = gf(l, 3) * 1.2 + gf(l, 11) * 1.5; E = l[..., None] * np.array([1.25, 1.1, .8]) + g[..., None] * np.array([1.0, .62, .18]); E = 1 - np.exp(-E * 1.5); a = E.max(-1); SEAL = np.dstack([E / np.maximum(a, 1e-3)[..., None], a]); im(SEAL).resize((320, 154), Image.LANCZOS).save(f'{D}/seal.png'); A.paste(im(SEAL).resize((320, 154), Image.LANCZOS), (0, 992))
# ---- broken ground: jagged fissures running out from the blow, light down in them, lifted slabs
Z = 640; h = np.zeros((Z, Z)); li = Image.new('L', (Z * 2, Z * 2), 0); dr = ImageDraw.Draw(li); q = np.random.RandomState(8)
def crack(x, y, a, L, w):
    while L > 0 and w > .8:
        s0 = q.uniform(14, 34); a2 = a + q.normal() * .38; x2, y2 = x + math.cos(a2) * s0, y + math.sin(a2) * s0; dr.line([(x, y), (x2, y2)], fill=255, width=int(round(w))); dr.ellipse([x2 - w / 2, y2 - w / 2, x2 + w / 2, y2 + w / 2], fill=255)
        if q.rand() < .26 and w > 5: crack(x2, y2, a2 + q.choice([-1, 1]) * q.uniform(.5, 1.0), L * .45, w * .55)
        x, y, a = x2, y2, a2 * .7 + a * .3; L -= s0; w *= .925
for j in range(11): crack(Z, Z, j * 2 * math.pi / 11 + q.uniform(-.2, .2), q.uniform(430, 640), q.uniform(26, 40))
l = np.asarray(li.resize((Z, Z), Image.LANCZOS), float) / 255; yy, xx = np.mgrid[0:Z, 0:Z]; R = np.hypot(xx - Z / 2, yy - Z / 2) / (Z / 2); n = fbm(5, (Z, Z), ((40, 1), (16, .7), (6, .5), (2, .35))); dark = np.clip(gf(l, 7) * 1.5 + np.clip(.55 - R * 1.5 + n * .12, 0, 1) * .9, 0, 1) * sm((1 - R) * 2.5); lip = np.clip(np.roll(gf(l, 2.2), (4, 3), (0, 1)) - gf(l, 2.2), 0, 1) * 1.6; hot = l * np.clip(1.25 - R * 1.15, 0, 1)
E = hot[..., None] * np.array([1.6, 1.15, .55]) + gf(hot, 6)[..., None] * np.array([1.0, .55, .14]) * 1.1; E = 1 - np.exp(-E * 1.6); C = np.dstack([np.full((Z, Z), .085), np.full((Z, Z), .068), np.full((Z, Z), .055)]) * (1 + n[..., None] * .2); C = C * (1 - lip[..., None]) + np.array([.52, .46, .37]) * lip[..., None]; al = np.maximum(dark * .86, lip * sm((1 - R) * 3)); C = C + E * (1 - C); al = np.maximum(al, E.max(-1)) * sm((1 - R) * 8); A.paste(im(np.dstack([C, al])).resize((320, 154), Image.LANCZOS), (320, 992))
# ---- the wake
W, H = 960, 192; xx, yy = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H * 2 - 1); n = fbm(6, (H, W), ((3, 1),)) * 0; st = np.random.RandomState(3).normal(size=(H, W)); st = gf(st, (1.6, 60)); st /= st.std(); st2 = gf(np.random.RandomState(4).normal(size=(H, W)), (4, 30)); st2 /= st2.std(); w = .06 + .62 * np.clip((1 - xx) / .22, 0, 1) ** .7 * np.clip(xx / .55, 0, 1) ** .55; d = np.abs(yy + st2 * .03) / w; e = np.exp(-d ** 2.4) * (.55 + .38 * st) * xx ** 1.3 * 1.5 + np.exp(-((d - .92) / .10) ** 2) * (.6 + .5 * st) * xx ** 1.6 * .9 + np.exp(-(yy / .045) ** 2) * xx ** 2 * 1.3; e = np.clip(e, 0, 9) * np.clip((1 - xx) / .015, 0, 1); E = 1 - np.exp(-e[..., None] * np.array([1.5, 1.08, .55])); a = E.max(-1); A.paste(im(np.dstack([E / np.maximum(a, 1e-3)[..., None], a * edge(W, H, 10)])).resize((480, 96), Image.LANCZOS), (640, 992))
OUT = os.path.join(HERE, '../../rpg/fx/judge.webp'); A.save(OUT, quality=80, alpha_quality=80, method=6); print(A.size, os.path.getsize(OUT)); bg = Image.new('RGBA', A.size, (52, 58, 40, 255)); bg.alpha_composite(A); bg.convert('RGB').save(f'{D}/look.png')
