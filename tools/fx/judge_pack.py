# judge.webp made anew: the great blade, the same blade white hot, its breaking, the shaft of light, and the ground of tools/fx/judge2.py
# python tools/fx/judge_pack.py tools/fx/judge/sword.webp <folder of renders> <out.webp>   prints the table for the page (JDA)
import sys, os, math
import numpy as np
from PIL import Image
def _k(x, s, ax, mode):
    if s <= 0: return x
    r = max(1, int(4 * s + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); x = np.moveaxis(x, ax, -1); n = x.shape[-1]
    p = np.pad(x, [(0, 0)] * (x.ndim - 1) + [(r, r)], 'wrap' if mode == 'wrap' else 'symmetric') if r <= n else np.take(x, np.arange(-r, n + r) % n, -1); N = p.shape[-1] + 2 * r; F = np.fft.irfft(np.fft.rfft(p, N) * np.fft.rfft(k, N), N)[..., 2 * r:2 * r + n]; return np.moveaxis(F, -1, ax)
def gf(x, s, mode='reflect'):   # a soft blur, numpy alone
    s = (s, s) if np.isscalar(s) else s; return _k(_k(np.asarray(x, np.float64), s[0], 0, mode), s[1], 1, mode)
def map_coordinates(a, c, order=1, mode='constant'):   # a read between four pixels
    h, w = a.shape; y, x = c; y0 = np.floor(y).astype(int); x0 = np.floor(x).astype(int); fy, fx = y - y0, x - x0; o = 0
    for j, i, k in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)):
        Y, X = y0 + j, x0 + i; v = a[np.clip(Y, 0, h - 1), np.clip(X, 0, w - 1)]; o = o + k * (v if mode == 'nearest' else v * ((Y >= 0) & (Y < h) & (X >= 0) & (X < w)))
    return o
SW, IN, OUT = sys.argv[1:4]; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); im8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
S0 = Image.open(SW).convert('RGBA'); H = 640; W = 232; k = H * .985 / S0.height; S0 = S0.resize((round(S0.width * k), round(S0.height * k)), Image.LANCZOS); s = Image.new('RGBA', (W, H)); s.paste(S0, ((W - S0.width) // 2, 0)); S = np.asarray(s).astype(np.float32) / 255; A = S[..., 3]; h, w = A.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
q = np.random.RandomState(6)
def nz(*ks): o = 0; [o := o + (lambda b: b / b.std() * k)(gf(q.normal(size=(h, w)), sg)) for sg, k in ks]; return o / o.std()
# white hot: from the point up, hottest along the edges, old runes lit in the fuller
L = (S[..., :3] * [.3, .55, .15]).sum(-1); L = np.clip(L / .8, 0, 1); up = (h - yy) / h; n = nz((14, 1), (5, .6), (2, .35)); edge = np.clip(A - gf(A, 3.2), 0, 1) * 2.6; heat = np.clip(1.30 - up * 1.75 + n * .13, 0, 1.2) * (.55 + .6 * L) + edge * np.clip(1.25 - up * 1.1, 0, 1)
rune = np.zeros((h, w)); cx = w / 2
for i in range(13):   # signs cut by hand, no two alike, along the middle of the blade
    y0 = h * .36 + i * h * .036; 
    for j in range(q.randint(2, 5)): x0, y1, x2, y3 = cx + q.uniform(-4, 4), y0 + q.uniform(-7, 7), cx + q.uniform(-4, 4), y0 + q.uniform(-7, 7); d = np.hypot(x2 - x0, y3 - y1) + 1e-3; t = np.clip(((xx - x0) * (x2 - x0) + (yy - y1) * (y3 - y1)) / d ** 2, 0, 1); rune = np.maximum(rune, np.exp(-(np.hypot(xx - x0 - t * (x2 - x0), yy - y1 - t * (y3 - y1)) / .95) ** 2))
heat = np.clip(heat + rune * .55 * sm(-.9, .6, n), 0, 1.3); R = np.array([[0, 0, 0, 0], [.25, .30, .07, .02], [.5, .80, .32, .07], [.75, 1, .68, .28], [1, 1, .92, .70], [1.3, 1, 1, .94]]); heat = heat * (.86 + .14 * sm(-1, 1, n)); hot = np.dstack([np.interp(heat, R[:, 0], R[:, i]) for i in (1, 2, 3)] + [A * sm(.02, .35, heat)]); hot2 = gf(hot[..., 3], 5) * .5; hot[..., :3] = np.where(hot[..., 3:] > .02, hot[..., :3], np.array([1, .6, .22])); hot[..., 3] = np.maximum(hot[..., 3], hot2 * (1 - A * .0))
# the breaking (gap: how far to the nearest crack): the blade parts along cracks into pieces; they slip, turn and fall, glowing at the break, and burn away from the edges in
P = []; 
for i in range(74): y = h * (q.beta(1.15, 1.0)); P.append((cx + q.normal() * (13 if y > h * .33 else 40), y))
P = np.array(P); wob = np.stack([gf(q.normal(size=(h, w)), 3), gf(q.normal(size=(h, w)), 3)]); wob = wob / wob.std() * 2.6; D = np.stack([np.hypot((xx + wob[0] - x) * 1.35, yy + wob[1] - y) for x, y in P]); oi = np.argsort(D, 0)[:2]; o2 = np.take_along_axis(D, oi, 0); C = oi[0]; gap = (o2[1] ** 2 - o2[0] ** 2) / (2 * np.maximum(np.hypot(*(P[oi[1]] - P[oi[0]]).transpose(2, 0, 1)), 5)); burn = nz((7, 1), (3, .7)); FW, FH = 336, 720; FR = []
V = [(q.normal() * 46 + (x - cx) * 2.2, -q.uniform(10, 90) - (1 - y / h) * 30, q.normal() * 3.4, .02 + .30 * (y / h) * q.uniform(.5, 1.3), q.uniform(.32, .62)) for x, y in P]
for f in range(14):
    t = (f + .35) / 18; o = np.zeros((FH, FW, 4), np.float32); ox = (FW - w) / 2; oy = 40
    for i, (x, y) in enumerate(P):
        vx, vy, w0, t0, lf = V[i]; u = max(0., t - t0); m = (C == i) & (A > .04)
        if not m.any(): continue
        if u > lf: continue
        dx = vx * u; dy = vy * u + 560 * u * u; an = w0 * u * 2.2; ca, sa = math.cos(an), math.sin(an); yb, xb = np.where(m); r = int(max(np.hypot(xb - x, yb - y).max(), 3)) + 4; X0, Y0 = int(x + dx + ox) - r, int(y + dy + oy) - r; gy, gx = np.mgrid[Y0:Y0 + 2 * r, X0:X0 + 2 * r]; ok = (gy >= 0) & (gy < FH) & (gx >= 0) & (gx < FW); gy, gx = gy[ok], gx[ok]; rx = gx - (x + dx + ox); ry = gy - (y + dy + oy); sx, sy = rx * ca + ry * sa + x, -rx * sa + ry * ca + y; c = [sy, sx]
        msk = map_coordinates(m.astype(np.float32), c, order=1); al = map_coordinates(A, c, order=1) * msk; g = map_coordinates(gap, c, order=1, mode='nearest'); b = map_coordinates(burn, c, order=1, mode='nearest'); e = u / lf; eat = e * 3.1 - 1.5; alive = sm(-.12, .12, b + np.minimum(g, 9) * .10 - eat); rim = np.exp(-((b + np.minimum(g, 9) * .10 - eat) / .34) ** 2) * (e > .05); cr = np.exp(-(g / 1.25) ** 2) * min(1, t * 9 + .4)
        col = np.stack([map_coordinates(S[..., j], c, order=1, mode='nearest') for j in range(3)], -1) * (1 - .3 * e); hv = np.clip(rim * 1.05 + cr * (1.0 - .5 * e), 0, 1.2); hc = np.stack([np.interp(hv, R[:, 0], R[:, j]) for j in (1, 2, 3)], -1); col = col * (1 - np.clip(hv, 0, 1)[:, None]) + hc; a = (al * alive)[:, None]; B = o[gy, gx]; na = a + B[:, 3:] * (1 - a); o[gy, gx] = np.concatenate([(col * a + B[:, :3] * B[:, 3:] * (1 - a)) / np.maximum(na, 1e-4), na], 1)
    FR.append(im8(o).resize((224, 480), Image.LANCZOS))
# the shaft of light: uneven, with dust turning in it, torn at both ends
gh, gw = 512, 128; y, x = np.mgrid[0:gh, 0:gw].astype(np.float32); u = (x - gw / 2 + .5) / (gw / 2); q = np.random.RandomState(9); bn = lambda a, b: (lambda v: v / v.std())(gf(q.normal(size=(gh, gw)), (a, b), mode='wrap')); st = bn(90, 1.6) * .6 + bn(60, 4) * .6; du = bn(5, 5) + .6 * bn(2, 2); sp = (q.rand(gh, gw) > .9972).astype(np.float32); sp = gf(sp, .8) * 5.2; ray = np.exp(-(np.abs(u) / .40) ** 1.9) * np.clip(.52 + .22 * st + .13 * du, 0, 1) + sp * np.exp(-(np.abs(u) / .55) ** 2); ray *= sm(0, .28, y / gh) * (1 - sm(.9, 1, y / gh)); rayi = np.dstack([np.ones((gh, gw)), np.clip(.74 + .24 * ray, 0, 1), np.clip(.56 + .42 * ray, 0, 1), np.clip(ray, 0, 1)])
I = lambda n: Image.open(os.path.join(IN, n + '.png')).convert('RGBA')
G = [('sw', [s]), ('hot', [im8(hot)]), ('ray', [im8(rayi)]), ('brk', FR), ('deb', [I(f'jd_{i}') for i in range(14)]), ('pf', [I(f'jf_{i}') for i in range(8)]), ('pb', [I(f'jb_{i}') for i in range(8)]), ('st', [I(f'js_{i}').resize((48, 48), Image.LANCZOS) for i in range(8)])]
def even(P):
    w, h = P[0].size; m = [w, h]
    for p in P:
        b = p.getchannel('A').point(lambda v: 255 * (v > 6)).getbbox(); m = [min(m[0], b[0], w - b[2]), min(m[1], b[1], h - b[3])] if b else m
    x, y = m[0] // 2 * 2, m[1] // 2 * 2; return [p.crop((x, y, w - x, h - y)) for p in P]
FULL = {n: P[0].height for n, P in G}; G = [(n, even(P) if n in ('deb', 'pf', 'pb', 'brk') else P) for n, P in G]; WW = 2048; x = y = rh = 0; T = {}; put = []
for n, P in sorted(G, key=lambda g: -g[1][0].height):
    w_, h_ = P[0].size; cols = len(P)
    if x + w_ * cols > WW:
        cols = (WW - x) // w_
        if cols * w_ < w_ * 2 or len(P) < 4: x = 0; y += rh; rh = 0; cols = min(len(P), WW // w_)
        elif -(-len(P) // cols) * h_ > max(rh, h_ * 2): x = 0; y += rh; rh = 0; cols = min(len(P), WW // w_)
    rows = -(-len(P) // cols); T[n] = [x, y, w_, h_, cols] + ([FULL[n]] if FULL[n] != h_ else []); put += [(p, x + i % cols * w_, y + i // cols * h_) for i, p in enumerate(P)]; x += cols * w_; rh = max(rh, rows * h_)
O = Image.new('RGBA', (WW, y + rh)); [O.paste(p, (a, b)) for p, a, b in put]; O.save(OUT, quality=89, alpha_quality=93, method=6); t = 'const JDA = {' + ', '.join(f'{k}: {v}' for k, v in T.items()) + '};'; print(O.size, os.path.getsize(OUT) // 1024, 'KB'); print(t); open(OUT.replace('judge.webp', 'jda.txt'), 'w').write(t)
