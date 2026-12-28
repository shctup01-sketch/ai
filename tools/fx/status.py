#!/usr/bin/env python3
"""What clings to a body that is burning, poisoned, cursed, bleeding, stunned or caught in a trap. Self-made: the fire and the fumes are our own gas simulation (Gas, ball.py).
python tools/fx/status.py <dir> burn | poison | curse      the simulations, each may run by itself (about a minute) -> <dir>/<name>.npz
python tools/fx/status.py <dir> pack                       -> rpg/fx/status.webp (1536 x 768), <dir>/look.png on the colour of grass
  y 0, 160, 320 : burn, poison, curse: 12 frames of 128 x 160 each, a seamless loop; 64 px a metre, the ground's middle at (64, 144), for a body about 1.5 m high and 0.8 m wide
  y 480 : bleeding, 12 frames of 128 x 160, the same measure
  y 640 : stunned, 12 frames of 112 x 64: the stars going round (one sixth of a turn a loop), 80 px a metre, the middle of the circle at (56, 34)
  y 704 : the ranger's trap shut (from fx/ranger.webp), 96 x 64"""
import sys, os, math
D, PART = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True)
sys.argv = ['ball.py']; exec(open(os.path.join(HERE, 'ball.py'), encoding='utf-8').read().split('\ndef fly():')[0].replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'ball.py'))))
N, SEAM = 12, 6; W, H, PX = 128, 160, 64; WM, HM, FOOT = W / PX, H / PX, 16 / PX

def field(seed):
    n = (96, 120, 64); dx = WM / 96; G = Gas(n, dx, seed); X, Y, Z = (G.I[0] + .5) * dx - WM / 2, (G.I[1] + .5) * dx - FOOT, (G.I[2] + .5) * dx - 64 * dx / 2; r = np.hypot(X, Z * 1.15); a = np.arctan2(Z, X)
    w = .37 * np.sqrt(np.clip(1 - ((Y - .62) / .98) ** 2, 0, 1)); return G, X, Y, Z, r, a, w                                     # w: how wide the body stands at each height
def loop(fr): return [seam(fr[N + i], fr[i], (i + 1) / (SEAM + 1)) if i < SEAM else fr[i] for i in range(N)]
edge = lambda X, Y: np.clip((WM / 2 - .02 - np.abs(X)) / .16, 0, 1) * np.clip((HM - FOOT - .04 - Y) / .22, 0, 1)

def burn():
    """flames that sit on the skin and stream up off the head and the shoulders"""
    G, X, Y, Z, r, a, w = field(5); skin = np.exp(-((r - w) / .045) ** 2) * (w > .05) * np.clip((Y + .02) / .06, 0, 1); dt = 1 / 54; fr = []
    for f in range(16 + N + SEAM):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); k = int(t * 2.6 / G.dx); lick = np.clip(-.30 + .85 * np.roll(G.W[0][0], k, 1) + .45 * np.roll(G.W[1][1], int(k * 1.4), 1), 0, 1.3) * np.clip(1.1 - .35 * Y, .5, 1); src = skin * lick
            G.F = np.maximum(G.F, src * .95); G.T = np.maximum(G.T, src * .62); hot = np.clip(G.T * 1.6, 0, 1); G.U += dt * hot * (9 * np.roll(G.W[0], k, 2) + 13 * np.roll(G.W[1], int(k * 1.3), 2)); G.burn(dt, 5.0, 2.1); G.U[1] += dt * 34 * G.T
            pull = dt * 9 * np.clip(r - .34, 0, .5) * np.clip(Y - .6, 0, 1); G.U[0] -= X / (r + .05) * pull; G.U[2] -= Z / (r + .05) * pull; G.swirl(dt, .42); G.U *= 1 - dt * 1.2; G.project(); e = edge(X, Y); G.T *= e; G.F *= e
        if f >= 16: fr.append(G.shot(1.0))
        print('burn', f, float(G.T.max()), float(np.abs(G.U).max()), flush=True)
    return loop(fr)

def fumes(G, lo, hi, gain, up=2.4):                                                                                             # smoke lit from above, nearest slice first; colours lo in its shade, hi where the light falls
    s = np.clip(G.S, 0, 3)[:, :, ::-1]; ab = np.cumsum(s[:, ::-1], 1)[:, ::-1] * G.dx; d = s * G.dx * gain; tr = np.exp(-np.cumsum(d, 2)); lit = np.exp(-ab * up); c = ((d * tr)[..., None] * (np.array(lo) + (np.array(hi) - np.array(lo)) * lit[..., None])).sum(2); return np.dstack([c, 1 - tr[:, :, -1]]).transpose(1, 0, 2)[::-1]

def poison():
    """heavy fumes seep out of the body, coil up along it and thin away above the head"""
    G, X, Y, Z, r, a, w = field(9); skin = np.exp(-((r - w - .02) / .07) ** 2) * (w > .05) * np.clip((Y + .02) / .06, 0, 1); dt = 1 / 40; fr = []
    for f in range(20 + N + SEAM):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); k = int(t * 1.0 / G.dx); src = skin * np.clip(np.roll(G.W[0][1], k, 1) - 1.0, 0, 1.2) * 1.9; G.S = np.maximum(G.S, src); G.U += dt * np.clip(G.S, 0, 1) * (5 * np.roll(G.W[0], k, 2) + 5 * np.roll(G.W[1], k, 2)); G.U[1] += dt * 6.5 * np.clip(G.S, 0, 1); pull = dt * 5 * np.clip(r - .42, 0, .5); G.U[0] -= X / (r + .05) * pull; G.U[2] -= Z / (r + .05) * pull
            G.swirl(dt, .7); G.U *= 1 - dt * 1.2; G.S *= 1 - dt * (2.2 + 1.6 * np.clip(Y - .9, 0, 1) + 7 * np.clip(r - .62, 0, .4)); G.project(); G.S *= edge(X, Y)
        if f >= 20: fr.append(fumes(G, (.02, .20, .03), (.60, 1.0, .14), 3.6, 6.5))
        print('poison', f, float(G.S.max()), float(np.abs(G.U).max()), flush=True)
    return loop(fr)

def curse():
    """black-violet shreds that wind round the chest and the head and hang down from them"""
    G, X, Y, Z, r, a, w = field(13); dt = 1 / 40; fr = []; ring = lambda y0, R, ph, t: np.exp(-((r - R) / .05) ** 2) * np.exp(-((Y - y0 - .11 * np.sin(a * 2 + ph)) / .045) ** 2) * np.clip(-.1 + 1.1 * np.sin(a * 1 - t * 2 * math.pi / (N * 3 * dt) + ph), 0, 1)
    for f in range(20 + N + SEAM):
        for q in range(3):
            t = (f * 3 + q) * dt; G.adv(dt); k = int(t * .5 / G.dx); src = ring(1.50, .36, 0, t) + ring(1.10, .46, 2.1, t) + ring(.70, .44, 4.2, t); G.S = np.maximum(G.S, src * 1.7); m = np.clip(G.S, 0, 1); G.U += dt * m * (4 * np.roll(G.W[0], -k, 2) + 7 * np.roll(G.W[1], k, 2))
            sp = 3.4 * np.exp(-((r - .45) / .22) ** 2); g = dt * 9 * np.clip(m + .25, 0, 1); G.U[0] += g * (-Z / (r + .05) * sp - G.U[0]) * .6; G.U[2] += g * (X / (r + .05) * sp - G.U[2]) * .6; G.U[1] -= dt * 1.3 * m
            G.swirl(dt, .5); G.U *= 1 - dt * .8; G.S *= 1 - dt * (2.4 + 8 * np.clip(r - .62, 0, .4)); G.project(); G.S *= edge(X, Y)
        if f >= 20: fr.append(fumes(G, (.05, .0, .11), (.74, .30, 1.0), 7, 7))
        print('curse', f, float(G.S.max()), float(np.abs(G.U).max()), flush=True)
    return loop(fr)

if PART != 'pack': np.savez_compressed(f'{D}/{PART}.npz', A=np.array({'burn': burn, 'poison': poison, 'curse': curse}[PART](), np.float32)); sys.exit()

OUT = os.path.join(HERE, '../../rpg/fx/status.webp'); SS = 3
def over(u, v): return v + u * (1 - v[..., 3:])
def size(a, w, h): return np.clip(np.dstack([np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for k in range(4)]), 0, 1)
def bloom(a, s, g): b = np.dstack([gf(a[..., k], s) for k in range(3)]) * g; o = a.copy(); o[..., :3] = 1 - (1 - a[..., :3]) * (1 - np.clip(b, 0, 1)); o[..., 3] = np.maximum(a[..., 3], np.clip(b.max(-1), 0, 1)); return o
def grid(w, h, s=SS): return np.mgrid[0:h * s, 0:w * s][::-1] / s + .5 / s
def flat(c, m): return np.dstack([np.clip(c, 0, 1) * m[..., None], m])                                                            # colour multiplied by its cover
def rim(a, e=6): h, w = a.shape[:2]; u = np.minimum(np.arange(w) + .5, w - .5 - np.arange(w)) / e; v = np.minimum(np.arange(h) + .5, h - .5 - np.arange(h)) / e; return a * (np.clip(u, 0, 1)[None, :] * np.clip(v, 0, 1)[:, None])[..., None]
def put(S, a, x, y): h, w = a.shape[:2]; k = np.maximum(a[..., 3:], 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([a[..., :3] / k, a[..., 3]]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (x, y))
yy, xx = np.mgrid[0:H, 0:W] + .5; core = np.exp(-(((xx - 64) / 17) ** 4 + ((yy - 98) / 34) ** 4))                                 # over the body itself everything is thinner, so that it still can be made out

def bubbles(a, f):                                                                                                               # they swell on the skin, climb and burst
    X, Y = grid(W, H); o = np.zeros((H * SS, W * SS, 4)); r = np.random.RandomState(4)
    for i in range(15):
        x0, y0, R, ph, sw = r.uniform(34, 94), r.uniform(62, 138), r.uniform(2.6, 5.6), (i * .618) % 1, r.uniform(-1, 1); p = (f / N + ph) % 1; q = p / .82; x = x0 + 3.5 * math.sin(p * 6 + i) + sw * 6 * p; y = y0 - 34 * p
        if q < 1:
            R *= max(.1, min(1, q * 2.6)) ** .7; d = np.hypot(X - x, Y - y) / R; m = np.clip((1 - d) * R * 1.2, 0, 1); lit = np.exp(-(((X - x) / R + .38) ** 2 + ((Y - y) / R + .42) ** 2) / .055); low = np.exp(-(((X - x) / R - .30) ** 2 + ((Y - y) / R - .45) ** 2) / .16); e = np.clip(d, 0, 1) ** 3
            c = np.array([.20, .52, .04]) + e[..., None] * np.array([.42, .48, .10]) + low[..., None] * np.array([.35, .42, .05]) + lit[..., None] * np.array([.9, .9, .8]); o = over(o, flat(c, m * np.clip(.42 + .6 * e + lit + .3 * low, 0, 1)))
        else:
            u = (q - 1) / .22
            for j in range(6): an = j * 1.047 + i; b = np.clip(1.5 - np.hypot(X - x - math.cos(an) * R * (1 + 1.1 * u), Y - y - math.sin(an) * R * (1 + 1.1 * u)), 0, 1) * (1 - u); o = over(o, flat(np.array([.78, 1, .35]) * np.ones(X.shape + (1,)), b))
    return over(a, size(o, W, H))

def blood(f):                                                                                                                     # two open cuts across the body and the drops that run and fall from them
    X, Y = grid(W, H); o = np.zeros((H * SS, W * SS, 4)); r = np.random.RandomState(21); p0 = f / N; pul = .5 + .5 * math.cos(p0 * 2 * math.pi)
    for cx, cy, L, an, w in ((60, 74, 23, .62, 3.3), (69, 92, 19, .52, 2.8), (56, 104, 13, .70, 2.3)):
        u = ((X - cx) * math.cos(an) + (Y - cy) * math.sin(an)) / L; v = -(X - cx) * math.sin(an) + (Y - cy) * math.cos(an) + 2.6 * u * u; wd = w * np.clip(1 - u * u, 0, 1) ** .8 * (.92 + .16 * pul); m = np.clip((wd - np.abs(v)) * 1.3, 0, 1); k = np.clip(np.abs(v) / np.maximum(wd, .1), 0, 1); c = np.array([.30, .0, .01]) + (k ** 1.5)[..., None] * np.array([.62, .06, .05]); hl = np.exp(-((v + wd * .55) / .55) ** 2) * np.clip(1 - (u * 1.3) ** 2, 0, 1); c = c + hl[..., None] * np.array([.6, .45, .42]); o = over(o, flat(c, m))
    for i in range(13):
        cx, cy, L, an = ((60, 74, 23, .62), (69, 92, 19, .52), (56, 104, 13, .70))[i % 3]; s = r.uniform(-.85, .95); x0 = cx + math.cos(an) * L * s; y0 = cy + math.sin(an) * L * s; gnd = 141 + r.uniform(-5, 5); ph = (i * .618) % 1; R = r.uniform(1.5, 2.5); p = (p0 + ph) % 1; hold, land = .30, .80; vx = r.uniform(-5, 5)
        if p < land:
            q = max(0, p - hold) / (land - hold); x = x0 + vx * q; y = y0 + 2.5 * min(1, p / hold) + (gnd - y0) * q * q; g = R * min(1, .3 + p / hold * .7); st = 1 + 1.5 * q; dy = (Y - y) / st; tp = np.clip(1 + np.clip(-(Y - y) / (g * st * 2.2), 0, 1) * 1.6, 1, 3); d = np.hypot((X - x) * tp, dy); m = np.clip((g - d) * 1.4, 0, 1); c = np.array([.50, .01, .02]) + np.clip(d / g, 0, 1)[..., None] * np.array([.24, .03, .03]) + np.exp(-(((X - x + g * .35) / (g * .3)) ** 2 + ((Y - y + g * .3) / (g * .5)) ** 2))[..., None] * np.array([.5, .7, .7])
        else:
            q = (p - land) / (1 - land); x, y = x0 + vx, gnd; e = np.hypot((X - x) / (1.5 + 5.5 * q), (Y - y) / (.8 + 2.4 * q)); m = np.clip((1 - e) * 3, 0, 1) * (1 - q) ** .8; c = np.ones(X.shape + (1,)) * np.array([.52, .01, .02])
            for j in (-1, 1): h = math.sin(q * math.pi) * 6; b = np.clip(1.3 - np.hypot(X - x - j * 6 * q, Y - y + h), 0, 1) * (1 - q); o = over(o, flat(np.array([.72, .04, .05]) * np.ones(X.shape + (1,)), b))
        o = over(o, flat(c, m))
    return size(o, W, H)

def stars(f):                                                                                                                     # six stars on a slanted circle, the far ones small and dim, light drawn out behind each
    w, h = 112, 64; X, Y = grid(w, h); o = np.zeros((h * SS, w * SS, 4)); tilt = -.10; L = []
    for i in range(6):
        for j in range(9): L.append((i, j, (i + f / N) * math.pi / 3 - j * .062))
    for i, j, a in sorted(L, key=lambda q: (math.sin(q[2]), -q[1])):
        d = (math.sin(a) + 1) / 2; ex, ey = math.cos(a) * 41, math.sin(a) * 13; x = 56 + ex * math.cos(tilt) - ey * math.sin(tilt); y = 34 + ex * math.sin(tilt) + ey * math.cos(tilt)
        if j: R = (3.2 + 1.8 * d) * (1 - j / 10); g = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (R * R * .7)) * (.20 + .28 * d) * (1 - j / 9); o = over(o, flat(np.ones(X.shape + (1,)) * np.array([1, .72, .18]), g)); continue
        R = 5.4 + 3.6 * d; th = np.arctan2(Y - y, X - x) + f / N * math.pi / 2.5 * 2 + i; rr = np.hypot(X - x, Y - y); k = 5; q = np.abs(((th / (2 * math.pi) * k) % 1) - .5) * 2; rad = R * (.44 + .56 * q ** 1.5); m = np.clip((rad - rr) * 1.3, 0, 1); ol = np.clip((rad + 1.3 - rr) * 1.3, 0, 1); c = np.array([1.0, .74, .12]) + np.clip(1 - rr / R * 1.25, 0, 1)[..., None] * np.array([.1, .28, .75]); br = .55 + .45 * d; gl = np.exp(-(rr / (R * 1.15)) ** 2) * .55 * br
        o = over(o, flat(np.ones(X.shape + (1,)) * np.array([1, .66, .16]), gl)); o = over(o, flat(np.ones(X.shape + (1,)) * np.array([.42, .20, .02]), ol * br)); o = over(o, flat(c * br, m))
    return size(o, w, h)

S = Image.new('RGBA', (1536, 768), (0, 0, 0, 0)); A = {k: np.load(f'{D}/{k}.npz')['A'] for k in ('burn', 'poison', 'curse')}
for f in range(N):
    a = size(A['burn'][f], W, H); a = bloom(a, 5, .55) * (1 - .42 * core)[..., None]; put(S, rim(a), f * W, 0)
    a = size(A['poison'][f], W, H) * (1 - .45 * core)[..., None] * np.clip((146 - yy) / 26, 0, 1)[..., None]; a = bloom(a, 4, .25); put(S, rim(bubbles(a, f)), f * W, 160)
    a = size(A['curse'][f], W, H) * (1 - .30 * core)[..., None]; put(S, rim(bloom(a, 3.5, .5)), f * W, 320)
    put(S, rim(blood(f), 3), f * W, 480); put(S, rim(stars(f), 3), f * 112, 640)
T = Image.open(os.path.join(HERE, '../../rpg/fx/ranger.webp')).convert('RGBA').crop((960 + 192, 128, 960 + 384, 256)).resize((96, 64), Image.LANCZOS); t = np.asarray(T, float) / 255; m = np.clip(t[..., 3:] * 1.5, 0, 1); d = np.clip(gf(m[..., 0], 1.3) * 2.6, 0, 1); put(S, over(flat(np.ones((64, 96, 1)) * np.array([.05, .04, .03]), d), flat(np.clip(t[..., :3] * 1.45 + .06, 0, 1), m[..., 0])), 0, 704)     # brighter, with a dark edge: it has to show against fur and boots
S.save(OUT, quality=82, alpha_quality=86, method=6); print(S.size, os.path.getsize(OUT)); bg = Image.new('RGBA', S.size, (74, 84, 50, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
