#!/usr/bin/env python3
"""The shared effect pictures, all self-made (numpy and Pillow, no outside pack): python tools/fx/base.py [look dir] -> rpg/fx/fx.webp + fx.json
White masks, tinted in the game (fxTint). Names, places and reach are those of the older atlas, so every effect that uses them keeps its size."""
import os, sys, json, math
import numpy as np
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../../rpg/fx'); Q = 4
POS = json.load(open(os.path.join(OUT, 'fx.json'))); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); T = 2 * math.pi
def grid(n): y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; return x, y, np.hypot(x, y), np.arctan2(y, x)
def noise(n, s, seed, wrap=True): a = gf(np.random.RandomState(seed).normal(size=(n, n)), s, mode='wrap' if wrap else 'reflect'); return a / a.std()
def fbm(n, s, seed, o=5): return sum(noise(n, max(s / 2 ** i, .6), seed + i) * .62 ** i for i in range(o)) / 1.5
def down(a, n): k = a.shape[0] // n; return a.reshape(n, k, a.shape[1] // k, k).mean((1, 3))
def bloom(a, *g): return 1 - np.prod([1 - np.clip(a, 0, 1)] + [1 - np.clip(gf(a, s) * k, 0, 1) for s, k in g], 0)
def edge(R, a=.9, b=1.): return 1 - sm(a, b, R)
class Pen:   # line work at Q times the size
    def __init__(s, n): s.n = n * Q; s.im = Image.new('L', (s.n, s.n), 0); s.d = ImageDraw.Draw(s.im)
    def p(s, r, a): return (s.n / 2 * (1 + r * math.cos(a)), s.n / 2 * (1 + r * math.sin(a)))
    def ln(s, P, w, v=255): s.d.line([s.p(*q) for q in P], fill=v, width=max(1, round(w * s.n / 2)), joint='curve')
    def ci(s, r, w, v=255, c=(0, 0)): x, y = s.p(*c); k = r * s.n / 2; s.d.ellipse([x - k, y - k, x + k, y + k], outline=v, width=max(1, round(w * s.n / 2)))
    def disc(s, r, v=255, c=(0, 0)): x, y = s.p(*c); k = r * s.n / 2; s.d.ellipse([x - k, y - k, x + k, y + k], fill=v)
    def poly(s, P, v=255): s.d.polygon([s.p(*q) for q in P], fill=v)
    def arr(s): return np.asarray(s.im, np.float32) / 255
def glyph(pen, r, a, h, seed, w=.006):   # DRAEN's own letters: a stave with strokes cut across it
    q = np.random.RandomState(seed); da = h * .30 / r; pen.ln([(r - h / 2, a), (r + h / 2, a)], w)
    for _ in range(q.randint(2, 4)):
        s = q.choice([-1, 1]); u, v = q.uniform(-.45, .45, 2); pen.ln([(r + u * h, a), (r + v * h, a + s * da)], w)
        if q.rand() < .35: pen.ln([(r + v * h, a + s * da), (r + (v - .35 * np.sign(v)) * h, a + s * da)], w)
def bolt(pen, P0, P1, w, seed, depth=0, jag=.16):   # midpoint displacement with branches; r, a in plain x, y here
    q = np.random.RandomState(seed); P = [np.array(P0, float), np.array(P1, float)]
    for it in range(6):
        N = [P[0]]
        for a, b in zip(P, P[1:]): d = b - a; N += [(a + b) / 2 + np.array([-d[1], d[0]]) * q.normal() * jag * 1.25, b]
        P = N
    n = len(P); px = lambda v: tuple((v + 1) * pen.n / 2)
    for i in range(n - 1): pen.d.line([px(P[i]), px(P[i + 1])], fill=255, width=max(1, round(w * (1 - .82 * i / n) * pen.n / 2)))
    if depth < 3:
        for _ in range([4, 2, 1][depth]): i = q.randint(int(n * .15), int(n * .85)); d = P[-1] - P[0]; t = q.choice([-1, 1]) * q.uniform(.35, .95); d = np.array([d[0] * math.cos(t) - d[1] * math.sin(t), d[0] * math.sin(t) + d[1] * math.cos(t)]) * q.uniform(.28, .5); bolt(pen, P[i], P[i] + d, w * .55, q.randint(1 << 30), depth + 1, jag)
def rays(n, k, seed, r0, r1, sharp, wob=.35):   # tapering blades of light
    x, y, R, A = grid(n); q = np.random.RandomState(seed); o = np.zeros_like(R)
    for i in range(k): a = T * i / k + q.normal() * wob * T / k; L = q.uniform(r0, r1); d = np.abs((A - a + math.pi) % T - math.pi) * R; o = np.maximum(o, np.exp(-(d / (sharp * (1 - np.clip(R / L, 0, 1)) + 1e-4)) ** 2) * (R < L) * np.clip(1 - R / L, 0, 1) ** .8 * (np.abs((A - a + math.pi) % T - math.pi) < 1.2))
    return o
M = {}
# --- circle: a wheel of dragon wings and runes
n = 320; c = Pen(n)
for r, w in ((.80, .008), (.775, .004), (.655, .007), (.635, .003), (.44, .006), (.415, .003), (.20, .006)): c.ci(r, w)
for i in range(44): glyph(c, .715, T * i / 44, .072, 100 + i % 17, .0055)
for i in range(120): c.ln([(.655, T * i / 120), (.672 if i % 5 else .69, T * i / 120)], .003)
for i in range(7):
    a = T * i / 7 - T / 4; b = a + T * 3 / 7; c.ln([(.635, a), (.635, b)], .0065); c.ln([(.60, a), (.60, b)], .003)
for i in range(7):
    a = T * i / 7 - T / 4; c.disc(.077, 0, (.635, a)); c.ci(.077, .006, 255, (.635, a)); c.ci(.058, .003, 255, (.635, a))
    for s in (-1, 1): c.ln([(.60, a), (.635, a + s * .055), (.672, a + s * .02)], .006)   # a horned head in each seal
    c.ln([(.595, a), (.66, a)], .006); g = a + T / 14
    for s in (-1, 1):
        for j in range(4): c.ln([(.22, g), (.30 + j * .034, g + s * (.10 + j * .028)), (.40, g + s * (.05 + j * .075))], .0035)   # wings folded round the heart
for i in range(14): a = T * i / 14; c.poly([(.10 if i % 2 else .06, a), (.13, a + .10), (.195, a), (.13, a - .10)])
a = c.arr(); M['circle'] = bloom(a, (3, .45), (11, .55))
# --- holy: a sun behind a laurel of light
n = 288; c = Pen(n)
for r, w in ((.83, .005), (.80, .012), (.64, .004), (.61, .009), (.33, .004)): c.ci(r, w)
for i in range(16): a = T * i / 16; L = .57 if i % 2 == 0 else .44; c.poly([(.21, a - .13), (L, a), (.21, a + .13)]); c.poly([(.25, a - .03), (L * .8, a), (.25, a + .03)], 90)
c.disc(.185, 0); c.ci(.185, .012); c.ci(.15, .004)
for i in range(48): a = T * i / 48; s = 1 if i % 2 else -1; c.poly([(.665, a), (.715 + s * .025, a + .045), (.775, a + .062), (.725 - s * .012, a + .012)])   # leaves
for i in range(8): a = T * i / 8 + T / 16; c.disc(.05, 0, (.62, a)); c.poly([(.555, a), (.62, a + .055), (.685, a), (.62, a - .055)]); c.poly([(.59, a), (.62, a + .025), (.65, a), (.62, a - .025)], 0)
a = c.arr(); x, y, R, A = grid(n * Q); M['holy'] = bloom(a, (3, .5), (12, .7)); M['holy'] = np.maximum(M['holy'], .42 * np.exp(-(R / .16) ** 2))
# --- flare: a corona, threads of light combed round it
n = 256; x, y, R, A = grid(n * Q); f1 = fbm(n * Q, 60, 11); pol = lambda s, seed, kr, ka: map_coordinates(fbm(512, s, seed), [(A / T * 512 * ka) % 512, (R * 512 * kr) % 512], order=1, mode='wrap')
s1 = pol(16, 21, .12, 3); s2 = pol(10, 31, .9, 1); rr = .78 + .025 * pol(30, 41, .1, 1); M['flare'] = np.clip(np.exp(-((R - rr) / .035) ** 2) * (.8 + .35 * s1) + sm(.40, .78, R) * (R < rr) * (.34 + .20 * s2) + np.exp(-np.clip(R - rr, 0, 9) / .055) * (R > rr) * (.45 + .30 * s1), 0, 1) * edge(R, .9, .99)
# --- spike: a shock front torn into splinters
o = np.zeros_like(R); q = np.random.RandomState(5)
for i in range(64): a = T * i / 64 + q.normal() * .03; L = .60 + .30 * q.rand() ** 2.2; d = np.abs((A - a + math.pi) % T - math.pi); o = np.maximum(o, (d < .035 * np.clip((L - R) / (L - .5), 0, 1)) * (R > .5) * (1 - .6 * sm(.55, L, R)))
M['spike'] = bloom(np.maximum(gf(o, 1.2), np.exp(-((R - .545) / .022) ** 2) * (.85 + .15 * s1) + .35 * sm(.30, .545, R) * (R < .545) * (.8 + .3 * s1)), (5, .5), (16, .5)) * edge(R, .92, 1)
# --- bolt: discharge
c = Pen(n); q = np.random.RandomState(77)
for i in range(11): a = T * i / 11 + q.normal() * .12; L = q.uniform(.6, .92); bolt(c, (.05 * math.cos(a), .05 * math.sin(a)), (L * math.cos(a), L * math.sin(a)), .017, 700 + i)
a = gf(c.arr(), 1); M['bolt'] = np.maximum(bloom(a, (4, .8), (14, .8)), np.exp(-(R / .11) ** 2)) * edge(R)
# --- firecrack: baked ground split open, light in the seams
def vor(n, k, seed, warp):
    q = np.random.RandomState(seed); P = q.uniform(-1.15, 1.15, (k, 2)); x, y, R, A = grid(n); wx, wy = fbm(n, 40, seed) * warp, fbm(n, 40, seed + 50) * warp; D = np.full((3, n, n), 9.)
    for p in P: d = np.hypot(x + wx - p[0], y + wy - p[1]); m = d < D[0]; D[1] = np.where(m, D[0], np.minimum(D[1], d)); D[0] = np.where(m, d, D[0])
    return D[1] - D[0], D[0]
e1, d1 = vor(n * Q, 34, 3, .022); e2, d2 = vor(n * Q, 170, 8, .02); fal = 1 - sm(.35, .90 + 0 * R, R + .05 * f1); w = .012 + .045 * np.clip(1 - R / .7, 0, 1); seam = np.exp(-(e1 / w) ** 1.6) + .55 * np.exp(-(e2 / (w * .4)) ** 1.4) * np.clip(1.1 - R, 0, 1)
M['firecrack'] = np.clip(bloom(np.clip(seam, 0, 1), (6, .5), (22, .7)) * fal + (.10 + .05 * f1) * fal, 0, 1)
# --- swirl: three winds chasing each other
sp = A + 2.3 * np.log(R + .05); st = pol(12, 51, .35, 1); arm = np.clip(.5 + .5 * np.cos(3 * sp + .5 * st), 0, 1) ** 2.2; fil = map_coordinates(fbm(512, 9, 61), [(sp / T * 512 * 1) % 512, (R * 512 * .16) % 512], order=1, mode='wrap'); M['swirl'] = np.clip(arm * (.62 + .40 * fil) * sm(.24, .42, R) * (1 - sm(.62, .93, R)) + np.exp(-((R - .90) / .010) ** 2) * (.30 + .5 * arm), 0, 1)
# --- frost: a ward of six-fold ice
c = Pen(n)
for r, w in ((.95, .008), (.925, .003), (.60, .006), (.455, .010)): c.ci(r, w)
for i in range(6):
    a = T * i / 6 + T / 12; c.ln([(.455, a), (.925, a)], .008)
    for r, L in ((.56, .10), (.66, .13), (.76, .10), (.85, .06)):
        for s in (-1, 1): X, Y = r * math.cos(a), r * math.sin(a); t = a + s * T / 6; c.ln([(r, a), (math.hypot(X + L * math.cos(t), Y + L * math.sin(t)), math.atan2(Y + L * math.sin(t), X + L * math.cos(t)))], .006)
    c.poly([(.40, a), (.455, a + .07), (.53, a), (.455, a - .07)]); b = a + T / 12; c.poly([(.86, b), (.905, b + .028), (.945, b), (.905, b - .028)])
    for k in (-2, -1, 1, 2): glyph(c, .69, b + k * .09, .085, 300 + (i * 5 + k) % 13, .006)
for i in range(72): c.ln([(.925, T * i / 72), (.90 if i % 6 else .88, T * i / 72)], .003)
c.ln([(.455, T * i / 6) for i in (0, 2, 4, 0)], .005); c.ln([(.455, T * i / 6) for i in (1, 3, 5, 1)], .005); M['frost'] = bloom(c.arr(), (3, .5), (10, .55))
# --- vortex: matter wound tight
sp = A + 3.1 * np.log(R + .03); a1 = np.clip(.5 + .5 * np.cos(5 * sp), 0, 1) ** 1.8; fil = map_coordinates(fbm(512, 8, 71), [(sp / T * 512) % 512, (np.log(R + .03) * 40) % 512], order=1, mode='wrap'); M['vortex'] = np.clip(a1 * (.70 + .5 * fil) + .16 + .16 * fil, 0, 1) * (1 - sm(.50, .92, R + .04 * fil)) * (.35 + .65 * sm(.02, .16, R))
# --- scorch: embers eating through ground
ve = np.exp(-(vor(n * Q, 420, 13, .05)[0] / .011) ** 1.3); M['scorch'] = np.clip((ve * .62 * np.clip(1.15 - R * 1.25 + .16 * f1, 0, 1) ** 1.2 + .22 * np.exp(-(R / .5) ** 2) + np.exp(-(R / .17) ** 2) * .95), 0, 1) * edge(R + .04 * f1, .7, .95)
# --- hit: a blow that bites, two torn crescents and splinters
n = 224; x, y, R, A = grid(n * Q); nz = fbm(n * Q, 26, 81); o = np.zeros_like(R)
for cx, cy, r, ox, oy, ro in ((-.02, -.03, .62, .17, -.11, .60), (.02, .05, .56, -.18, .10, .56)):
    a = sm(r + .012, r - .012, np.hypot(x - cx, y - cy) + .012 * nz) * sm(ro - .10, ro + .05, np.hypot(x - ox * 1.7, y - oy * 1.7) + .03 * nz); o = np.maximum(o, a)
sp1 = rays(n * Q, 15, 83, .55, .98, .020, .9); M['hit'] = np.clip(bloom(np.maximum(o * (.8 + .16 * nz), sp1 * .95), (4, .45), (18, .5)), 0, 1) * edge(R, .93, 1)
# --- crack: the ground split from one blow
c = Pen(n); q = np.random.RandomState(19)
for i in range(8): a = T * i / 8 + q.normal() * .2; L = q.uniform(.62, .95); bolt(c, (0, 0), (L * math.cos(a), L * math.sin(a)), .034, 1900 + i, 1, .11)
M['crack'] = bloom(gf(c.arr(), .8), (3, .45), (12, .45)) * edge(R)
# --- flashes
n = 192; x, y, R, A = grid(n * Q); M['flash1'] = np.clip(rays(n * Q, 19, 91, .45, .95, .085) * .75 + np.exp(-(R / .26) ** 2) + .35 * np.exp(-(R / .5) ** 2), 0, 1) * edge(R, .8, .98)
M['flash3'] = np.clip(rays(n * Q, 9, 95, .55, .98, .055, .8) + rays(n * Q, 22, 96, .25, .6, .03, .9) * .7 + np.exp(-(R / .15) ** 2) + .28 * np.exp(-(R / .4) ** 2), 0, 1) * edge(R, .86, 1)
s1 = map_coordinates(fbm(512, 14, 101), [(A / T * 512 * 2) % 512, (R * 90) % 512], order=1, mode='wrap'); M['ring'] = np.clip(np.exp(-((R - .84) / .026) ** 2) * (.86 + .16 * s1) + .42 * np.exp(-np.clip(.84 - R, 0, 9) / .10) * (R < .84) * (.75 + .3 * s1) + .30 * np.exp(-np.clip(R - .84, 0, 9) / .05) * (R >= .84), 0, 1) * edge(R, .93, 1)
M['ripple'] = np.clip(sum(np.exp(-((R - r) / w) ** 2) * v * (.85 + .18 * s1) + .22 * v * np.exp(-np.clip(r - R, 0, 9) / .05) * (R < r) for r, w, v in ((.43, .030, 1), (.65, .022, .75), (.84, .016, .5))), 0, 1)
# --- tongues: fire standing in a row, repeats sideways
Y, Xs = np.mgrid[0:n * Q, 0:n * Q] / (n * Q); u = 1 - Y; nn = fbm(n * Q, 46, 111); w2 = fbm(n * Q, 90, 121); smp = lambda a, dx, dy: map_coordinates(a, [((Y + dy) * n * Q) % (n * Q), ((Xs + dx) * n * Q) % (n * Q)], order=1, mode='wrap'); wv = smp(nn, .045 * w2, u * .5); q = np.random.RandomState(7); o = np.zeros_like(Y); hot = o.copy()
for i in range(13): x0 = (i + q.uniform(-.3, .3)) / 13; L = q.uniform(.45, .98); wd = q.uniform(.035, .062); v = u / L; d = np.abs((Xs - x0 - .055 * np.sin(v * 3.3 + i * 2.1) * v - .018 * wv * v + .5) % 1 - .5) / (wd * np.clip(1 - v, 0, 1) ** .75 * (.8 + .5 * np.sin(np.pi * np.clip(v + .12, 0, 1))) + 1e-4); o = np.maximum(o, sm(1.15, .25, d) * (v < 1)); hot = np.maximum(hot, sm(.8, 0, d) * (v < 1) * (1 - v))
M['tongues'] = np.clip(gf(o * (.50 + .16 * smp(nn, 0, u * .7)) * (1 - .35 * u) + .45 * hot + .5 * sm(.16, 0, u), 1.5), 0, 1)
# --- small ones
n = 128; x, y, R, A = grid(n * Q); f1 = fbm(n * Q, 44, 131); f2 = fbm(n * Q, 44, 141); M['dust'] = np.clip(np.exp(-(R / .42) ** 2) * (.72 + .38 * f1), 0, 1) * edge(R, .6, .95)
M['smoke'] = np.clip(sm(.78, .30, R + .17 * f2) * (.60 + .34 * f1), 0, 1) * edge(R, .8, .98)
star = lambda a, b, l: np.exp(-(np.abs(a) / (.012 + 1e-3)) ** 1.2) * np.clip(1 - np.abs(b) / l, 0, 1) ** 2.2; dx, dy = (x + y) / 2 ** .5, (x - y) / 2 ** .5; M['star'] = np.clip(star(x, y, .95) + star(y, x, .75) + .55 * (star(dx, dy, .34) + star(dy, dx, .34)) + np.exp(-(R / .055) ** 2) + .25 * np.exp(-(R / .16) ** 2), 0, 1)
t = (x + 1) / 2; M['streak'] = np.clip(np.exp(-(y / (.012 + .030 * np.sin(np.pi * t) ** 2)) ** 2) * np.sin(np.pi * t) ** 1.5 + .35 * np.exp(-(y / .085) ** 2) * np.sin(np.pi * t) ** 3 + .5 * np.exp(-((x / .10) ** 2 + (y / .05) ** 2)), 0, 1)
hh = np.clip((y + 1) / 2, 0, 1); wd = .045 + .36 * hh ** .85; M['flame'] = np.clip(np.exp(-(np.abs(x + .05 * f1 * (1 - hh)) / wd) ** 2.4) * sm(0, .30, hh) * (1 - .7 * sm(.88, 1, hh)) * (.78 + .20 * map_coordinates(f2, [((y * .35 + 1) * n * Q / 2) % (n * Q), np.clip((x + 1) * n * Q / 2, 0, n * Q - 1)], order=1, mode='wrap')), 0, 1)
M['aura'] = np.clip((np.exp(-(R / .36) ** 2.4) + .30 * np.exp(-(R / .6) ** 2)) * edge(R, .7, .98), 0, 1)
n = 96; x, y, R, A = grid(n * Q); M['glow'] = np.clip(np.exp(-(R / .20) ** 2) * .75 + .42 * np.exp(-(R / .40) ** 2), 0, 1) * edge(R, .7, .98); dx, dy = (x + y) / 2 ** .5, (x - y) / 2 ** .5; M['sparkle'] = np.clip(star(x * .75, y, .85) + star(y * .75, x, .85) + .5 * (star(dx, dy, .5) + star(dy, dx, .5)) + np.exp(-(R / .09) ** 2) + .3 * np.exp(-(R / .22) ** 2), 0, 1)
n = 48; c = Pen(n); P = [(-.05, -.86), (.44, -.18), (.22, .80), (-.36, .42), (-.42, -.30)]; m = (.04, -.05); s = lambda v: ((v[0] + 1) * c.n / 2, (v[1] + 1) * c.n / 2)
for i, v in enumerate((235, 120, 165, 95, 210)): c.d.polygon([s(P[i]), s(P[(i + 1) % 5]), s(m)], fill=v)
for i in range(5): c.d.line([s(P[i]), s(m)], fill=255, width=3)
M['chip'] = gf(c.arr(), 1.2); n = 32; x, y, R, A = grid(n * Q); M['ember'] = np.clip(np.exp(-(R / .20) ** 2) + .35 * np.exp(-(R / .45) ** 2), 0, 1) * edge(R, .75, .98)
W = 1024; H = 1418; at = np.zeros((H, W), np.float32)
for k, (px, py, w, h) in POS.items(): at[py:py + h, px:px + w] = down(np.clip(M[k], 0, 1), w)
al = (at * 255 + .5).astype(np.uint8); im = Image.fromarray(np.dstack([np.full_like(al, 255)] * 3 + [al]), 'RGBA'); f = os.path.join(OUT, 'fx.webp'); im.save(f, quality=88, alpha_quality=82, method=6); print(len(POS), 'pictures', os.path.getsize(f) // 1024, 'KB')
if len(sys.argv) > 1: b = Image.new('RGBA', im.size, (20, 20, 26, 255)); b.alpha_composite(im); b.convert('RGB').save(sys.argv[1] + '/base.png')
