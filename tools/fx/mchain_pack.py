#!/usr/bin/env python3
"""python tools/fx/mchain_pack.py <dir of mchain.py, or - for the ground alone> -> rpg/fx/mchain.webp (512x216, laid out as kchain.webp: 4 chain tiles 124x72 every 128 · hook 192x144 at (0,72), pointing right)
and rpg/fx/mcrack.webp (994x964): the paving broken where 만티푸스 is about to strike, 56 px to a metre, the boss at the left. Fans of 90 degrees, 8 m, with 0.86 m beyond the arc: cracked (0,0,496,704), heaved up (498,0,496,704);
strips 16 m long, 1.6 m wide with 0.34 m beyond each side: cracked (0,706,900,128), torn (0,836,900,128). The stones end along their own cracks, up to 0.3 m within the ground that is struck, and a few hair cracks run on out of it.
rpg/fx/mheat.webp (497x482, half as fine, black where nothing: added to the ground): what still glows in the widest gaps of it.
A strip and a fan are worked out as ground: stone split into pieces round points that lie closer near the blow, each piece tipped and lifted a little, the light falling over it. What is kept is only how much darker or
lighter that makes the ground (black or pale, the rest clear), so it goes on any floor."""
import sys, os
import numpy as np
from PIL import Image
D = sys.argv[1]; FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/fx/')
def rs(p, w, h, tile=False, flip=False, dark=1.0):
    a = np.asarray(Image.open(p).convert('RGBA'), float) / 255; a = a[:, ::-1] if flip else a; a[..., :3] *= a[..., 3:] * dark
    if tile: a = np.concatenate([a, a, a], 1)
    a = np.stack([np.asarray(Image.fromarray(a[..., k].astype(np.float32)).resize((w * (3 if tile else 1), h), Image.LANCZOS)) for k in range(4)], -1).clip(0, 1); A = a[..., 3:]; c = np.where(A > .004, a[..., :3] / np.maximum(A, .004), 0)
    o = np.dstack([c.clip(0, 1), A]); o = o[:, w:2 * w] if tile else o
    return Image.fromarray((o * 255 + .5).astype(np.uint8), 'RGBA')
S = Image.new('RGBA', (512, 216), (0, 0, 0, 0))
for k in range(4 if D != '-' else 0):
    t = rs(f'{D}/tile_{k}.png', 124, 72, True, False, .95); S.paste(t.crop((122, 0, 124, 72)), (k * 128, 0)); S.paste(t.crop((0, 0, 2, 72)), (k * 128 + 126, 0)); S.paste(t, (k * 128 + 2, 0))
if D != '-': S.paste(rs(f'{D}/hook.png', 192, 144, False, True, 1.12), (0, 72))
if D != '-': S.save(FX + 'mchain.webp', quality=90, alpha_quality=92, method=6)

M, Q = 56, 2                                                                  # px to a metre; worked out twice as fine
def blur(a, r): h, w = a.shape; g = np.exp(-2 * (np.pi * r) ** 2 * (np.fft.fftfreq(h)[:, None] ** 2 + np.fft.rfftfreq(w)[None] ** 2)); return np.fft.irfft2(np.fft.rfft2(a) * g, a.shape).astype(np.float32)
def noise(R, H, W, r):
    k = max(1, int(r / 3)); n = np.asarray(Image.fromarray(blur(R.rand(H // k + 3, W // k + 3), r / k)).resize((W, H), Image.BICUBIC)); return (n - n.mean()) / n.std()
def broken(R, W, H, x0, seeds, inside, near, force, way, out):
    """seeds: points (m); inside(x, z): the ground that breaks; near(x, z): 1 at the blow, 0 far; force: 0 only cracks .. 1 heaved up; way(x, z): the direction the blow runs there, along which the stone splits widest; out(x, z): metres beyond the ground that is struck. -> RGBA at M"""
    w, h, m = W * Q, H * Q, M * Q; z, x = np.mgrid[0:h, 0:w].astype(np.float32); x = x / m + x0; z = z / m - H / M / 2; X = x + .045 * noise(R, h, w, 34) + .013 * noise(R, h, w, 9) + .004 * noise(R, h, w, 3); Z = z + .045 * noise(R, h, w, 34) + .013 * noise(R, h, w, 9) + .004 * noise(R, h, w, 3)
    F1 = np.full((h, w), 9e9, np.float32); F2 = F1.copy(); I = np.zeros((h, w), np.int32); J = I.copy()
    for i, (a, b) in enumerate(seeds):
        y0, x_ = int((b + H / M / 2) * m), int((a - x0) * m); W_ = (slice(max(0, y0 - 250), max(0, y0 + 250)), slice(max(0, x_ - 250), max(0, x_ + 250)))      # no point matters farther than 2.2 m away
        d = np.hypot(X[W_] - a, Z[W_] - b); f1, f2, i1, j1 = F1[W_], F2[W_], I[W_], J[W_]; c = d < f1; e = ~c & (d < f2); F2[W_] = np.where(c, f1, np.where(e, d, f2)); J[W_] = np.where(c, i1, np.where(e, i, j1)); F1[W_] = np.where(c, d, f1); I[W_] = np.where(c, i, i1)
    P = np.array(seeds, np.float32); sep = np.hypot(P[I, 0] - P[J, 0], P[I, 1] - P[J, 1]); gap = (F2 * F2 - F1 * F1) / np.maximum(2 * sep, .05)                         # metres to the crack between two pieces
    IN = np.array([inside(a, b) for a, b in seeds]); n = len(seeds); N = np.array([near(a, b) for a, b in seeds], np.float32); live = IN[I]; edge = IN[I] != IN[J]; both = IN[I] | IN[J]
    ex, ez = P[None, :, 0] - P[:, None, 0], P[None, :, 1] - P[:, None, 1]; el = np.maximum(np.hypot(ex, ez), 1e-3); wx, wz = way((P[None, :, 0] + P[:, None, 0]) / 2, (P[None, :, 1] + P[:, None, 1]) / 2)
    al_ = np.abs(-ez / el * wx + ex / el * wz); q = np.exp(R.randn(n, n) * .75); q = np.triu(q) + np.triu(q, 1).T; WT = q * (.22 + 1.5 * al_ ** 3) * (.45 + .75 * (N[:, None] + N[None]) / 2)      # how wide each crack is: a few that run with the blow, many like hairs
    WT = np.where(WT < .34 * (1 - force), 0, WT); wt = blur(np.where(edge | both, WT[I, J], 0), 9); wid = np.minimum((.003 + .021 * wt) * (1 + 1.0 * force), sep * .16) * np.clip(1 + .30 * noise(R, h, w, 20), .3, 1.9); wid = np.where(edge, np.maximum(wid, .020 * (1 + .5 * force)), wid); open_ = both & ((WT[I, J] > 0) | edge)
    # hair cracks that run on out of the broken ground: some of the cracks between two whole stones that lie by its border, so each starts at it, thinner the farther out
    O_ = np.array([out(a, b) for a, b in seeds], np.float32); by = np.zeros(n, bool); by[np.unique(np.where(live, J, I)[edge])] = 1; by &= ~IN; q2 = R.rand(n, n); q2 = np.triu(q2) + np.triu(q2, 1).T; hair = ~both & by[I] & by[J] & (q2[I, J] < .42); oz = out(x, z); wid = np.where(hair, .013 * (1 + .4 * force) * np.clip(1 - oz / .78, 0, 1) * np.clip(1 + .45 * noise(R, h, w, 14), .35, 1.7) + 1e-5, wid); open_ = open_ | (hair & (oz < .78))
    wid = np.where(edge, wid * np.clip(1 + .42 * noise(R, h, w, 26), .45, 1.9), wid)
    cr = np.where(open_, np.clip(1 - gap / wid, 0, 1), 0); tx, tz = (R.randn(n) * .20 * (.30 + N) * force).astype(np.float32), (R.randn(n) * .20 * (.30 + N) * force).astype(np.float32); up = (R.rand(n) * .10 * (.3 + N) * force).astype(np.float32)
    ht = np.where(live, up[I] + tx[I] * (x - P[I, 0]) + tz[I] * (z - P[I, 1]), 0) + .0030 * noise(R, h, w, 5) * live * (.15 + force); bev = np.where(open_, np.clip(1 - gap / (wid * 2.4), 0, 1) ** 2 * .020 * (1 + force), 0); ht = blur(ht - bev - cr * .05, 1.1)
    gz, gx = np.gradient(ht, 1 / m); L = np.array([-.38, .80, -.46]); L = L / np.linalg.norm(L); s = (-gx * L[0] + L[1] - gz * L[2]) / np.sqrt(1 + gx * gx + gz * gz) / L[1]; ao = blur(ht, 7 * Q) - ht; s = s - np.clip(ao * 7, 0, .5) * both; s = s * (1 - .93 * np.clip(cr * 1.6, 0, 1)); s = np.where(both | hair, s, 1 + (s - 1) * np.clip(1 - gap / .25, 0, 1))
    s = 1 + (s - 1) * (live + (1 - live) * .8); dust = np.clip(blur(live.astype(np.float32), 10) - .15, 0, 1) * (.10 + .10 * near(x, z)) * (1 + .25 * noise(R, h, w, 18)); s = s + np.clip(dust, 0, .4) * (cr < .05) * 1.5; fresh = np.clip(np.exp(-((gap - wid) / .085) ** 2) * (gap > wid * .7) * np.where(edge, .75, .22) * open_ * (1 + .5 * noise(R, h, w, 7)), 0, .85); s = np.where(cr > .3, s, s + fresh * (.75 + .25 * force))      # stone freshly broken is pale: along the border, and as dust over what breaks
    k = np.clip(1 - s, 0, 1); l = np.clip((s - 1) * .85, 0, .72); a = np.maximum(k, l); c = np.where(l > k, 226, 9); o = np.dstack([c, c * .955, c * .87, a * 255]); a_ = o[..., 3:] / 255; o[..., :3] *= a_
    o = o.reshape(H, Q, W, Q, 4).mean((1, 3)); al = np.maximum(o[..., 3:] / 255, 1e-3); o[..., :3] = o[..., :3] / al; return Image.fromarray(o.clip(0, 255).astype(np.uint8), 'RGBA')
def spread(R, n, box, ok, gap):                                                # points kept apart, closer where gap says so
    L = []
    for _ in range(n * 60):
        if len(L) >= n: break
        a, b = box[0] + R.rand() * (box[1] - box[0]), box[2] + R.rand() * (box[3] - box[2])
        if ok(a, b) and all(np.hypot(a - p, b - q) > gap(a, b) for p, q in L): L.append((a, b))
    return L
T = np.pi / 4; RAD = 8.0; g = .17; radial = lambda a, b: (a / np.maximum(np.hypot(a, b), 1e-3), b / np.maximum(np.hypot(a, b), 1e-3)); ahead = lambda a, b: (1 + 0 * a, 0 * b)
fan = lambda a, b: (np.hypot(a, b) < RAD) & (np.abs(np.arctan2(b, a)) < T) & (a > 0)
def fans():
    R = np.random.RandomState(11); B = []                                         # pairs of points on either side of the border: the crack between them is the border
    for s in (1, -1):
        r = .5
        while r < RAD - .15:
            i = min(.30, .05 * r) * R.rand() ** 1.3
            for o in (g + i, i - g * (.8 + .5 * R.rand())): B.append(((r + R.randn() * .05) * np.cos(T) + o * np.sin(T), s * ((r + R.randn() * .05) * np.sin(T) - o * np.cos(T))))
            r += .34 + .42 * R.rand()
    t = -T + .03
    while t < T - .02:
        i = .30 * R.rand() ** 1.3
        for o in (g + i, i - g * (.8 + .5 * R.rand())): u = t + R.randn() * .008; B.append(((RAD - o) * np.cos(u), (RAD - o) * np.sin(u)))
        t += (.34 + .42 * R.rand()) / RAD
    far = lambda a, b: (.26 + .085 * np.hypot(a, b)) * (.6 + .8 * (np.sin(a * 5.1 + b * 3.7) * np.sin(b * 6.3 - a * 2.9) > 0)); C = spread(R, 520, (0, 9.1, -6.5, 6.5), lambda a, b: all(np.hypot(a - p, b - q) > .33 for p, q in B), far); return B + C
SF = fans(); near = lambda a, b: np.clip(1.15 - np.hypot(a, b) / 8.5, 0, 1)
fan_out = lambda a, b: np.where(np.abs(np.arctan2(b, a)) < T, np.maximum(np.hypot(a, b) - RAD, 0), np.where((a + np.abs(b)) * np.sqrt(.5) < RAD, (np.abs(b) - a) * np.sqrt(.5), np.hypot(a - RAD * np.cos(T), np.abs(b) - RAD * np.sin(T))))
strip = lambda a, b: (np.abs(b) < .8) & (a > .3); strip_out = lambda a, b: np.maximum(np.abs(b) - .8, 0)
def strips():
    R = np.random.RandomState(5); B = []
    for s in (1, -1):
        x = .35
        while x < 16.4:
            v = .8 - .20 * R.rand() ** 1.4
            for o in (.10 + .05 * R.rand(), -.12): B.append((x + R.randn() * .04, s * (v + o)))
            x += .22 + .34 * R.rand()
    return B + spread(R, 420, (.2, 16.2, -1.12, 1.12), lambda a, b: all(np.hypot(a - p, b - q) > .20 for p, q in B), lambda a, b: .24 + .22 * (np.sin(a * 4.3 + b * 5) > .1))
SS = strips(); along = lambda a, b: .45 + 0 * a
O = Image.new('RGBA', (994, 964), (0, 0, 0, 0))
for i, f in enumerate((0, 1)):
    O.paste(broken(np.random.RandomState(3), 496, 704, 0, SF, fan, near, f, radial, fan_out), (498 * i, 0)); O.paste(broken(np.random.RandomState(4), 900, 128, 0, SS, strip, along, f * .8, ahead, strip_out), (0, 706 + 130 * i))
O.save(FX + 'mcrack.webp', quality=80, alpha_quality=80, method=6)
# the glow: only in the widest gaps, and in places, as embers lie
E = np.asarray(O).astype(np.float32) / 255; h, w = E.shape[:2]; R = np.random.RandomState(8); soft = lambda s: (lambda n: (n - n.min()) / (n.max() - n.min()))(noise(R, h, w, s))
cr = np.clip((E[..., 3] - .62) / .3, 0, 1) * (E[..., :3].mean(2) < .22); lo = np.where(np.arange(h)[:, None] >= 705, .06, .12); wide = np.clip((np.maximum(blur(cr, 3.2), 0) - lo) / .26, 0, 1) * cr
pat = np.clip((soft(34) * .6 + soft(12) * .4 - .42) / .20, 0, 1); core = np.clip(blur(wide, .7) * 1.35, 0, 1) * pat; spill = np.maximum(blur(wide * pat, 5), 0) * (1 - cr) * .9
G = (np.array([150, 26, 6.]) + np.array([105, 78, 24.]) * core[..., None]) * np.clip(core * .95 + spill * .5, 0, 1)[..., None]
Image.fromarray(G.clip(0, 255).astype(np.uint8)).resize((497, 482), Image.BOX).save(FX + 'mheat.webp', quality=84, method=6); print([os.path.getsize(FX + n) for n in ('mchain.webp', 'mcrack.webp', 'mheat.webp')])
