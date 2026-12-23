#!/usr/bin/env python3
"""python3 tools/fx/bolt.py -> rpg/fx/bolt.webp : lightning for 체인 라이트닝, self-made (grown at random, light spread by blurring).
40 px a metre. 5 rows of 128 px: a long (10 m, 448 px), a middle (6 m, 288 px) and a short bolt (3 m, 168 px), each with 24 px of margin at both ends ·
row 640: 8 pictures of current crawling over a body, 112 px · row 752: 4 bursts, 160 px · 2 burnt figures on the ground, 160 px (to be laid flat). Alpha = brightness."""
import os, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/bolt.webp'); K = 4; R = np.random.RandomState(11)
def crook(a, b, amp, lev):                                                    # split in the middle again and again, sideways, with a few sharp kinks
    P = [np.array(a, float), np.array(b, float)]
    for l in range(lev):
        Q = [P[0]]
        for p, q in zip(P, P[1:]):
            d = q - p; n = np.array([-d[1], d[0]]); m = p + d * R.uniform(.36, .64) + n * R.normal(0, amp * (1.5 if R.rand() < .12 else 1)); Q += [m, q]
        P = Q
    return np.array(P)
class Pic:
    def __init__(s, w, h): s.w, s.h = w, h; s.L = np.zeros((h * K, w * K), np.float32)
    def line(s, P, w0, w1, v):                                                # tapering stroke, brightness v; the brighter wins where strokes meet
        im = Image.new('L', (s.w * K, s.h * K), 0); d = ImageDraw.Draw(im); n = len(P) - 1
        for i in range(n):
            w = (w0 + (w1 - w0) * i / n) * K; k = int(255 * v * (1 - .55 * (i / n) * (w1 < w0))); a, b = P[i] * K, P[i + 1] * K; d.line([*a, *b], fill=k, width=max(1, round(w))); r = w / 2
            if r > 1: d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=k)
        s.L = np.maximum(s.L, np.asarray(im, np.float32) / 255)
    def out(s, wide=1.0):
        L = s.L; f = lambda q: gf(L, q * K).reshape(s.h, K, s.w, K).mean((1, 3)); c = f(.22); a, b, d = f(1.3), f(4.0), f(11.0)
        rgb = c[..., None] * [1.25, 1.3, 1.35] + a[..., None] * np.array([.62, .92, 1.5]) * 1.25 + b[..., None] * np.array([.20, .46, 1.35]) * 1.55 * wide + d[..., None] * np.array([.26, .20, 1.1]) * 1.9 * wide
        x = np.abs(np.arange(s.w) + .5 - s.w / 2); y = np.abs(np.arange(s.h) + .5 - s.h / 2); e = np.clip((s.w / 2 - x) / 9, 0, 1)[None] * np.clip((s.h / 2 - y) / 14, 0, 1)[:, None]; rgb = (1 - np.exp(-rgb * 1.15)) * e[..., None] ** .8
        al = rgb.max(-1); return Image.fromarray((np.dstack([rgb / np.maximum(al, 1e-3)[..., None], al]) * 255).clip(0, 255).astype(np.uint8), 'RGBA')
def branch(pic, P, i, ang, ln, w, v, depth):
    d = P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)]; t = math.atan2(d[1], d[0]) + ang; q = P[i] + ln * np.array([math.cos(t), math.sin(t)]); B = crook(P[i], q, .17, 5 if ln > 30 else 4); pic.line(B, w, .25, v)
    if depth:
        for _ in range(R.randint(1, 3)): branch(pic, B, R.randint(len(B) // 5, len(B) * 3 // 4), R.choice([-1, 1]) * R.uniform(.35, .9), ln * R.uniform(.3, .55), w * .6, v * .75, depth - 1)
def bolt(w, n):
    p = Pic(w, 128); P = crook((24, 64), (w - 24, 64), .105 if w > 300 else .12, 7 if w > 200 else 6); P[:, 1] = 64 + (P[:, 1] - 64) * min(1, 34 / np.abs(P[:, 1] - 64).max())
    for _ in range(n): branch(p, P, R.randint(len(P) // 10, len(P) * 4 // 5), R.choice([-1, 1]) * R.uniform(.3, .85), R.uniform(26, 62), 1.1, .72, 2)
    S = crook((24, 64), (w - 24, 64), .09, 6); S[:, 1] = P[np.linspace(0, len(P) - 1, len(S)).astype(int), 1] * .7 + S[:, 1] * .3; p.line(S, .8, .8, .55)       # a second, thinner thread beside the main one
    p.line(P, 3.3, 2.8, 1); return p.out()
A = Image.new('RGBA', (960, 912), (0, 0, 0, 0))
for r in range(5):
    for x, w, n in ((0, 448, 9), (448, 288, 6), (736, 168, 3)): A.paste(bolt(w, n), (x, r * 128))
for i in range(8):                                                            # current over a body: arcs lying on an upright egg, some jumping off
    p = Pic(112, 112)
    for j in range(6):
        z = R.uniform(-.85, .85); a0 = R.uniform(-1.2, 1.2); m = 10; T = np.linspace(0, 1, m); az = a0 + T * R.choice([-1, 1]) * R.uniform(.7, 1.9); zz = z + T * R.uniform(-.9, .9) + np.cumsum(R.normal(0, .07, m)); zz = zz.clip(-.95, .95); rr = np.sqrt(1 - zz ** 2); C = np.stack([56 + 25 * rr * np.sin(az), 56 - 36 * zz], 1)
        Q = np.concatenate([crook(C[k], C[k + 1], .2, 2)[:-1] for k in range(m - 1)]); p.line(Q, 1.5, .5, R.uniform(.7, 1))
    for j in range(3): a = R.uniform(0, 6.28); s = np.array([56 + 23 * math.cos(a), 56 + 33 * math.sin(a)]); p.line(crook(s, s + np.array([math.cos(a), math.sin(a)]) * R.uniform(9, 18), .25, 4), 1.2, .3, .8)
    A.paste(p.out(.7), (i * 112, 640))
for i in range(4):                                                            # the burst where it strikes
    p = Pic(160, 160); n = R.randint(9, 13)
    for j in range(n):
        a = (j + R.uniform(-.35, .35)) / n * 6.283; ln = R.uniform(26, 66); P = crook((80, 80), (80 + ln * math.cos(a), 80 + ln * math.sin(a)), .13, 5); p.line(P, 2.4, .25, 1)
        if ln > 38: branch(p, P, len(P) // 2, R.choice([-1, 1]) * R.uniform(.4, .8), ln * .4, 1, .7, 1)
    p.line(np.array([[78., 80.], [82., 80.]]), 9, 9, 1); A.paste(p.out(), (i * 160, 752))
for i in range(2):                                                            # the figure lightning burns into the ground
    p = Pic(160, 160); n = 7
    for j in range(n):
        a = (j + R.uniform(-.3, .3)) / n * 6.283; ln = R.uniform(40, 64); P = crook((80, 80), (80 + ln * math.cos(a), 80 + ln * math.sin(a)), .12, 6); p.line(P, 1.8, .4, .9)
        for _ in range(5): branch(p, P, R.randint(6, len(P) * 4 // 5), R.choice([-1, 1]) * R.uniform(.45, 1.0), ln * R.uniform(.25, .5), .9, .65, 1)
    A.paste(p.out(.6), (640 + i * 160, 752))
A.save(OUT, quality=84, alpha_quality=90, method=6); print(A.size, os.path.getsize(OUT))
