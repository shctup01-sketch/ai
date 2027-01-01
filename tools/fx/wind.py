# fx/wind.webp for the mage's two spells of the wind: six strokes of lightning from the sky with their branches (the top row), a storm cloud's shadow and three scorches,
# three gusts of driven dust, three blades of wind, four cuts they leave in the ground, four scores on stone, dry stalks, leaves, six drifts of dust, and what the wind does to the ground: four patches of swept soil, four of grass pressed flat.
# python -X utf8 tools/fx/wind.py [out.webp] [folder of the leaf photographs, or an earlier wind.webp to take the leaves from]. numpy and PIL only; the same picture every time
import sys, math, numpy as np
from PIL import Image, ImageDraw
S = 3
def gf(a, r):
    n = int(math.ceil(r * 3)); k = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r)); k /= k.sum(); a = a.astype(np.float32)
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, mode='edge'), k, 'valid'), ax, a)
    return a.astype(np.float32)
def noise(h, w, o0, seed, p=.55):
    rs = np.random.RandomState(seed); a = np.zeros((h, w), np.float32); k = 1.
    while o0 >= 1.5:
        a += k * np.asarray(Image.fromarray(rs.normal(size=(max(2, int(h / o0) + 2), max(2, int(w / o0) + 2))).astype(np.float32), 'F').resize((w, h), Image.BICUBIC)); o0 /= 2; k *= p
    return (a - a.mean()) / a.std()
def path(rs, a, b, j, n):
    P = [np.array(a, float), np.array(b, float)]
    for _ in range(n):
        Q = [P[0]]
        for p, q in zip(P, P[1:]):
            d = q - p; L = math.hypot(*d) + 1e-6; Q += [(p + q) / 2 + np.array([-d[1], d[0]]) / L * rs.normal() * L * j, q]
        P = Q
    return P
def bolt(seed, w=192, h=448):
    """a stroke: a stout trunk, limbs that leave it downwards and split again, each thinner and dimmer than what it left"""
    rs = np.random.RandomState(seed); W, H = w * S, h * S; core = np.zeros((H, W), np.float32); foot = (W * .5, H - 26 * S)
    def draw(P, wd, v):
        im = Image.new('F', (W, H), 0); d = ImageDraw.Draw(im); n = len(P)
        for i in range(n - 1): t = i / n; d.line([tuple(P[i]), tuple(P[i + 1])], fill=v * (1 - .35 * t if wd < 5 * S else 1), width=max(1, int(wd * (1 - .45 * t))))
        core[:] = np.maximum(core, np.asarray(im))
    T = path(rs, (W * (.5 + rs.uniform(-.22, .22)), 0), foot, .13, 6); draw(T, 4.05 * S, 1.)
    def limb(P, wd, v, dep):
        for _ in range(rs.randint(3, 6) if dep == 0 else rs.randint(1, 3)):
            i = rs.randint(int(len(P) * .12), int(len(P) * .8)); p = P[i]; L = H * rs.uniform(.10, .30) / (1 + dep * .9); an = rs.choice([-1, 1]) * rs.uniform(.35, 1.0); q = p + L * np.array([math.sin(an), math.cos(an)]); B = path(rs, p, q, .16, 5); draw(B, wd, v)
            if dep < 2: limb(B, wd * .62, v * .7, dep + 1)
    limb(T, 1.35 * S, .62, 0); core = np.asarray(Image.fromarray(core, 'F').resize((w, h), Image.BOX))
    hot = np.clip(gf(core, .55) * 1.35, 0, 1); near = np.clip(gf(core, 2.4) * 1.5, 0, 1); far = np.clip(gf(core, 11) * 2.0, 0, 1); a = np.clip(hot + near * .55 + far * .26, 0, 1); e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 14, 0, 1)[None]; t = np.clip(np.arange(h) / 70, 0, 1)[:, None]; a = a * e * (.25 + .75 * t)
    m = lambda c: np.array(c, np.float32); col = hot[..., None] * m([1, .985, .95]) + (1 - hot)[..., None] * (near[..., None] * m([.80, .84, .98]) + (1 - near)[..., None] * m([.56, .60, .80])); return np.dstack([np.clip(col, 0, 1), a])
def shade(n=384):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; x2 = x + .08 * noise(n, n, 150, 17, .5); y2 = y + .08 * noise(n, n, 150, 18, .5); r = np.hypot(x, y); q = noise(n, n, 110, 7); a = np.clip((.86 - np.hypot(x2, y2) + q * .10) / .50, 0, 1); a = a * a * (3 - 2 * a) * np.clip(.80 + .13 * noise(n, n, 60, 8), .4, 1) * np.clip((1 - r) / .07, 0, 1); return np.dstack([np.full((n, n), .030), np.full((n, n), .034), np.full((n, n), .050), a]).astype(np.float32)
def scorch(seed, n=128):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; an = np.arctan2(y, x); r = np.hypot(x, y); ring = noise(8, 256, 24, seed)[4]; ray = np.interp((an + math.pi) / (2 * math.pi) * 255, np.arange(256), ring); q = noise(n, n, 22, seed + 40); a = np.clip((.62 + .13 * ray + .10 * q - r) / .42, 0, 1) ** 1.3 * np.clip((1 - r) / .12, 0, 1); a *= np.clip(.78 + .20 * q, .25, 1); c = .035 + .05 * np.clip(noise(n, n, 6, seed + 9), 0, 2) * np.clip(r * 1.6, 0, 1); return np.dstack([c * 1.12, c, c * .9, a * .92]).astype(np.float32)
def gust(seed, w=384, h=160):
    """a gust torn loose: no edge drawn round it. Ragged wisps, each on its own bent path, long and short, the foremost clearer, and the dust they tear along, in rags, thickest behind them. Grey: the game gives it the colour of the ground"""
    k = 2; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); R = W * .62; cx, cy = W / 2, 15 * k + R; an = np.arctan2(x - cx, cy - y); r = np.hypot(x - cx, y - cy); rs = np.random.RandomState(seed)
    jag = gf(noise(H, W, 230, seed + 1, .5), 9) * 8 * k; d = R - r + jag + 2.6 * k * noise(H, W, 54, seed + 8, .7); u = an / .86; s0 = np.zeros((H, W), np.float32); s1 = s0.copy()
    for i in range(84):
        t = rs.beta(1.0, 2.3); c = rs.normal(0, .30 + .12 * t); e = rs.uniform(.04, .26) * (1 - .25 * t); q = (an - c) / e; on = np.abs(q) < 1; path = 2 * k + t * 62 * k + rs.normal() * 2 * k + (an - c) * rs.normal(0, 13) * k + np.sin((an - c) * rs.uniform(4, 11) + rs.uniform(0, 6)) * rs.uniform(.4, 2.2) * k
        wd = rs.uniform(.55, 1.5 + 3.4 * t) * k * (1 - .55 * np.abs(q)); v = rs.uniform(.22, 1) * (1 - t) ** .7; o = s0 if i % 3 == 0 else s1; o[:] = np.maximum(o, on * v * np.clip(1 - q * q, 0, 1) ** 1.2 * np.exp(-((d - path) / np.maximum(wd, .3)) ** 2))
    br = np.clip(.58 + .55 * noise(H, W, 40, seed + 2, .7), 0, 1.25); s0 = np.clip(np.maximum(gf(s0 * br, .8), 1.2 * gf(s1 * br, 1.9)), 0, 1)   # a few short clear strands, the most of it blurred and broken
    nx = np.clip((u * .5 + .5) * 1023, 0, 1023).astype(int); ny = np.clip(d / k * 2.6 + 60, 0, 383).astype(int); st = noise(384, 1024, 190, seed + 3, .66)[ny, nx]; cl = noise(H, W, 64, seed + 4, .68); q = d / k
    env = np.clip(1 - np.abs(u) ** 2.4, 0, 1) * np.clip((q + 3) / 12, 0, 1) * np.clip(1 - q / (84 + 20 * np.sin(u * 3 + seed)), 0, 1) ** .9; du = np.clip(.30 + .36 * st + .44 * cl, 0, 1) * env; du = np.clip(gf(du, 1.6), 0, 1) * .94
    lum = gf(du, 5) - np.roll(gf(du, 5), 8, 0); lit = np.clip(.70 + 1.3 * lum + .09 * cl, .34, 1); A = s0 * .90 + du * (1 - s0 * .90); L = (np.clip(.92 + .10 * st, .7, 1) * s0 * .90 + lit * du * (1 - s0 * .90)) / np.maximum(A, 1e-3)
    e = np.clip(np.minimum(np.minimum(x, W - 1 - x) / (22 * k), np.minimum(y, H - 1 - y) / (8 * k)), 0, 1); A = A * e * e * (3 - 2 * e); f = lambda q: np.asarray(Image.fromarray(q.astype(np.float32), 'F').resize((w, h), Image.BOX)); return np.dstack([f(L)] * 3 + [f(A)])
def scrape(seed, w=288, h=128):
    """soil the wind has swept: drawn out from left to right, bared and dark in the furrows, a little loose earth heaped pale along them, ragged and thinning out. Grey as well"""
    k = 2; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W; bow = noise(H, W, 260, seed + 1, .5) * 9 * k; v = (y + bow) / H * 2 - 1
    def drawn(o, sd): a = noise(H, W // 9, o, sd, .74); return np.asarray(Image.fromarray(a, 'F').resize((W, H), Image.BICUBIC))
    yy = np.clip(y + bow, 0, H - 1); f0 = bil(drawn(34, seed + 2), yy, x); f1 = bil(drawn(12, seed + 3), yy, x); cl = noise(H, W, 70, seed + 4, .66); hgt = f0 * .8 + f1 * .5
    wide = (.34 + .46 * np.clip(u * 1.6, 0, 1)) * (1 - .25 * u); env = np.clip(1 - np.abs(v) / wide + .20 * cl, 0, 1) ** .8 * np.clip(u * 7 - .3 + .5 * f1, 0, 1) * np.clip((1 - u) * 2.1 + .22 * f0, 0, 1)
    a = np.clip(env * 1.7, 0, 1) * np.clip(.66 + .30 * hgt + .24 * cl, 0, 1); a = gf(a, 1.4); gr = gf(hgt, 2.0); lit = gr - np.roll(gr, 3, 0); L = gf(np.clip(.55 - .12 * hgt + .62 * lit + .12 * rough(H, W, seed), .12, 1), .6)
    e = np.clip(np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / (12 * k), 0, 1); a = np.clip(a * 1.2, 0, .94) * e; f = lambda q: np.asarray(Image.fromarray(q.astype(np.float32), 'F').resize((w, h), Image.BOX)); return np.dstack([f(L)] * 3 + [f(a)])
def rough(H, W, seed): return np.random.RandomState(seed + 77).normal(size=(H, W)).astype(np.float32)
def pressed(seed, w=288, h=128):
    """grass laid flat by the wind, blade by blade, all leaning one way and fanning out a little; the undersides paler, its shadow between"""
    k = 4; W, H = w * k, h * k; rs = np.random.RandomState(seed); im = Image.new('RGBA', (W, H), (34, 36, 22, 0)); d = ImageDraw.Draw(im); B = []
    K = [(rs.uniform(.06, .86), rs.normal(0, .26), rs.normal(0, .30), rs.uniform(.03, .075)) for _ in range(19)]   # tufts, each bent its own way, with bare soil between
    while len(B) < 430:
        u, v, t, w1 = K[rs.randint(len(K))]; u += rs.normal(0, w1); v += rs.normal(0, w1 * 1.5)
        if .02 < u < .92 and abs(v) < .2 + .5 * u: B.append((u, v, t))
    for u, v, t0 in sorted(B, key=lambda q: q[1]):
        L = rs.uniform(8, 30) * k; an = t0 + rs.normal(0, .17); b = rs.normal(0, .22); px, py = u * W, H / 2 + v * H * .62; P = [(px + L * t * math.cos(an + b * t), py + L * t * math.sin(an + b * t)) for t in np.linspace(0, 1, 9)]; c0 = [(86, 88, 48), (70, 76, 40), (104, 100, 60), (122, 114, 74), (58, 62, 34)][rs.choice(5, p=[.28, .28, .2, .1, .14])]; q = rs.uniform(.64, 1.0); wd = rs.uniform(1.3, 2.5) * k
        for o, c, al in ((1.1 * k, (22, 24, 14), 150), (0, tuple(int(z * q) for z in c0), 235)):
            for j in range(8): d.line([(P[j][0], P[j][1] + o), (P[j + 1][0], P[j + 1][1] + o)], fill=c + (al,), width=max(1, int(wd * (1 - .8 * j / 8))))
    a = np.asarray(im, np.float32) / 255; z = a.copy(); z[..., :3] *= z[..., 3:]; z = np.dstack([np.asarray(Image.fromarray(z[..., j], 'F').resize((w, h), Image.BOX)) for j in range(4)]); z[..., :3] /= np.maximum(z[..., 3:], 1e-3); y, x = np.mgrid[0:h, 0:w]; e = np.clip(np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) / 9, 0, 1); z[..., 3] *= np.clip(.78 + .22 * noise(h, w, 50, seed + 1), .3, 1) * e; return z.astype(np.float32)
def blade(seed, w=384, h=192):
    """a blade of wind: air pressed so hard that it shows. It flies upwards in the picture. One clear edge, stout in the middle and running out into two hairs, hard in front and softer behind, with a dark line at its back where the ground is seen bent through it; and two or three lines trail after it, broken, no two of a length. Grey, and it gives no light"""
    k = 4; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); rs = np.random.RandomState(seed); u = (x - W / 2) / (W * .478); sk = rs.choice([-1, 1]) * rs.uniform(.22, .34); dp = H * .50; n1 = lambda o, sd, p=.55: gf(noise(4, W, o * k, sd, p), 3)[1][None]
    bow = lambda d, m: 14 * k + d * (np.abs(u) ** 2.1 * .86 + .14 * np.abs(u) ** 4) + sk * d * .42 * u * (1 - u * u) + n1(150, seed + m) * .9 * k
    def line(top, wd, soft):                                                                           # wd: how stout at each place, in points
        q = (y - top) / np.sqrt(1 + np.gradient(top[0])[None] ** 2) / k; return q, np.clip(q / .7 + 1, 0, 1) * np.where(q < wd * .42, 1, np.exp(-((q - wd * .42) / np.maximum(wd * soft, .25)) ** 2)) * np.clip(wd / .55, 0, 1)
    end = np.clip(1 - np.abs(u - sk * .25) ** 1.7, 0, 1) * (np.abs(u) < 1); wd = (11.5 * end ** 1.8 + .55 * np.clip(end * 9, 0, 1)) * np.clip(1 + .10 * n1(34, seed + 2), .7, 1.3); top = bow(dp, 1); q, edge = line(top, wd, .58)
    grain = np.clip(.90 + .10 * noise(H, W, 26 * k, seed + 5, .7), .6, 1); core = np.exp(-((q - wd * .20) / np.maximum(wd * .30, .5)) ** 2); dark = np.exp(-((q - wd * 1.25 - 1.2) / (1.3 + wd * .34)) ** 2) * np.clip(end * 1.6, 0, 1) ** 1.3
    tr = np.zeros((H, W), np.float32); n = 2 + seed % 2
    for i in range(n):                                                                                 # the lines after it
        b = (25 + 17 * i + rs.uniform(-3, 3)) * k; a0 = rs.uniform(-.80, -.42) if i % 2 == 0 else rs.uniform(-.40, -.05); a1 = a0 + rs.uniform(.62, 1.12) * (1 - .18 * i); v = np.clip((u - a0) / (a1 - a0), 0, 1); m = np.sin(v * math.pi) * (u > a0) * (u < a1); gap = np.clip((n1(40, seed + 20 + i, .7) + .9) * 1.7, 0, 1); _, l = line(bow(dp * (.90 - .07 * i), 10 + i) + b, (2.9 - .7 * i) * m ** .8 * gap, .6); tr = np.maximum(tr, l * (.62 - .13 * i) * m ** .35 * gap)
    film = np.clip(1 - q / (30 * end + 1), 0, 1) ** 2 * (q > 0) * end * np.clip(.16 + .07 * noise(H, W, 60 * k, seed + 6, .6), 0, 1); A = np.clip(edge * grain * (.50 + .46 * np.exp(-(q / np.maximum(wd * .42, .7)) ** 2)) * np.clip(.93 + .16 * noise(H, W, 46 * k, seed + 7, .7), .55, 1.05), 0, 1); col = A * (.80 + .18 * core)
    for a, v in ((gf(tr, 1.2), .84), (dark * .40, .08), (film, .78)): col = col + (1 - A) * a * v; A = A + (1 - A) * a
    L = col / np.maximum(A, 1e-3); e = np.clip(np.minimum(np.minimum(x, W - 1 - x) / (4 * k), np.minimum(y, H - 1 - y) / (8 * k)), 0, 1); A = A * e; f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32), 'F').resize((w, h), Image.BOX)); z = f(A); return np.dstack([f(L * A) / np.maximum(z, 1e-3)] * 3 + [z])
def score(seed, w=288, h=48):
    """the same over stone: it does not open, it is scored. A thin scratch skips along, bright with fresh stone dust in the middle and dark at both lips. Lit from the upper left. Grey"""
    k = 6; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W * 2 - 1; rs = np.random.RandomState(seed); n1 = lambda o, sd, p=.6: gf(noise(4, W, o * k, sd, p), 2)[1][None]
    mid = H / 2 + n1(150, seed + 1) * 1.5 * k + n1(26, seed + 2, .75) * .75 * k + rs.uniform(-3, 3) * k * u * u; end = np.clip(1 - np.abs(u / .95) ** 2.4, 0, 1); wd = end ** .8 * (3.5 + 1.5 * n1(30, seed + 3, .8)).clip(1.2, 6) * k * np.clip((n1(40, seed + 4, .7) + 1.25) * 1.6, .1, 1); d = y - mid; r = np.abs(d)
    gr = np.clip(.9 + .16 * noise(H, W, 5 * k, seed + 5, .8), .5, 1.2); pale = np.clip((wd - r) / (.6 * k) + .5, 0, 1) * (wd > .25 * k); lip = np.exp(-((r - wd - 1.9 * k) / (2.3 * k)) ** 2) * np.clip(wd / (1.1 * k), 0, 1) * np.where(d < 0, .92, .74); dust = np.exp(-(r / (8 * k)) ** 2) * end * np.clip(.16 + .15 * noise(H, W, 14 * k, seed + 6, .75), 0, .3)
    A = np.clip(pale * .92, 0, 1); col = A * np.clip(.60 * gr, 0, 1)
    for a, v in ((lip, .05), (dust, .72)): col = col + (1 - A) * a * v; A = A + (1 - A) * a
    col = gf(col, 1.1 * k); A = gf(A, 1.1 * k)                                                       # it is shown at a third of this size
    f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32), 'F').resize((w, h), Image.BOX)); z = f(A); return np.dstack([np.clip(f(col) / np.maximum(z, 1e-3), 0, 1)] * 3 + [z])
def cut(seed, w=288, h=48):
    """what a blade leaves where it met the ground: one thin cut, deep in the middle, running out at both ends, not quite straight, its lip chipped and a few crumbs beside it. Lit from the upper left. Grey"""
    k = 4; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W * 2 - 1; rs = np.random.RandomState(seed); n1 = lambda o, sd: gf(noise(6, W, o, sd, .62), 2)[2][None]
    mid = H / 2 + n1(520, seed + 1) * 2.2 * k + n1(60, seed + 2) * .55 * k + rs.uniform(-5, 5) * k * u * u; wide = (np.clip(1 - np.abs(u / .93) ** 2.2, 0, 1) ** .8) * (2.5 + .8 * n1(90, seed + 3)) * k * np.clip(1 + .5 * n1(24, seed + 4), .35, 2)
    d = y - mid; on = np.clip((wide - np.abs(d)) / (.8 * k) + .2, 0, 1) * (wide > .2 * k); deep = np.clip(1 - np.abs(d) / np.maximum(wide, 1), 0, 1); rg = gf(rough(H, W, seed), 1.6) * 5
    lipn = np.clip(.45 + .8 * n1(34, seed + 5), 0, 1.3); lip = np.clip(1 - np.abs(np.abs(d) - wide - .9 * k) / (1.6 * k), 0, 1) * lipn * (np.clip(1 - np.abs(u / .9) ** 3, 0, 1)); up = d < 0
    A = np.clip(on * (.55 + .45 * deep) * .95 + lip * np.where(up, .34, .60), 0, .95); L = np.where(on > .4, .05 + .05 * rg.clip(0, 1) + .16 * (d > 0) * (1 - deep), np.where(up, .20, .86) + .16 * rg)
    im = Image.new('L', (W, H), 0); li = Image.new('L', (W, H), 0); D, E = ImageDraw.Draw(im), ImageDraw.Draw(li)
    for _ in range(46):                                                                                # crumbs, each a small broken bit with a bright and a dark side
        cx = rs.uniform(-.88, .88); px = (cx + 1) / 2 * W; py = H / 2 + rs.normal(0, 7.5) * k; r = rs.uniform(.35, 1.25) * k * (1.5 if rs.rand() < .12 else 1); an = np.sort(rs.uniform(0, 6.283, 6)); P = [(px + r * math.cos(a) * rs.uniform(.7, 1.2), py + r * .8 * math.sin(a) * rs.uniform(.7, 1.2)) for a in an]; D.polygon([(a + .5 * k, b + .6 * k) for a, b in P], fill=max(0, 120)); E.polygon([(a + .5 * k, b + .6 * k) for a, b in P], fill=14); D.polygon(P, fill=235); E.polygon(P, fill=int(rs.uniform(105, 205)))
    ca = np.asarray(im, np.float32) / 255 * .8; cl = np.asarray(li, np.float32) / 255; L = (ca * cl + (1 - ca) * A * L) / np.maximum(ca + (1 - ca) * A, 1e-3); A = ca + (1 - ca) * A; e = np.clip(np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / (3 * k), 0, 1); A = A * e
    f = lambda z: np.asarray(Image.fromarray(z.astype(np.float32), 'F').resize((w, h), Image.BOX)); z = f(A); return np.dstack([f(np.clip(L, 0, 1) * A) / np.maximum(z, 1e-3)] * 3 + [z])
def stalks(n=6, c=40):
    o = np.zeros((c, c * n, 4), np.float32)
    for i in range(n):
        rs = np.random.RandomState(70 + i); k = 6; im = Image.new('RGBA', (c * k, c * k)); d = ImageDraw.Draw(im); L = rs.uniform(.30, .92) * c * k; b = rs.uniform(-.06, .06); kn = rs.uniform(.35, .8); kb = rs.choice([0, 0, -1, 1]) * rs.uniform(.25, .7); P = [((c * k - L) / 2 + L * t, c * k / 2 + b * L * math.sin(t * math.pi) + max(0, t - kn) * kb * L + rs.normal() * 1.2) for t in np.linspace(0, 1, 14)]; col = [(116, 110, 78), (90, 88, 58), (104, 100, 74), (78, 76, 50)][i % 4]
        for j in range(13): f = 1 - .45 * j / 13; q = rs.uniform(.80, 1.12); d.line([P[j], P[j + 1]], fill=tuple(int(v * q) for v in col) + (255,), width=int(10 * f) + 3)
        o[:, i * c:(i + 1) * c] = np.asarray(im.resize((c, c), Image.LANCZOS)) / 255
    return o
def bil(a, y, x):
    h, w = a.shape; y = np.clip(y, 0, h - 1.001); x = np.clip(x, 0, w - 1.001); i = y.astype(int); j = x.astype(int); f = y - i; g = x - j; return (a[i, j] * (1 - g) + a[i, j + 1] * g) * (1 - f) + (a[i + 1, j] * (1 - g) + a[i + 1, j + 1] * g) * f
def wisp(seed, w=256, h=128):
    """dust the wind drags along the ground: a patch of loose earth is let go and carried by a turning, gusting flow, step by step, until it is torn into strands. Its own grey only (the game gives it the colour of the ground), lit from above"""
    k = 2; W, H = w * k, h * k; y, x = np.mgrid[0:H, 0:W].astype(np.float32); rs = np.random.RandomState(seed); d = np.zeros((H, W), np.float32); src = np.zeros((H, W), np.float32)
    for _ in range(9): cx, cy, r = rs.uniform(.16, .62) * W, rs.uniform(.40, .72) * H, rs.uniform(.03, .075) * H * 2; src = np.maximum(src, np.exp(-((x - cx) ** 2 / 3 + (y - cy) ** 2) / (r * r)) * rs.uniform(.5, 1))
    src *= np.clip(.55 + .42 * noise(H, W, 40, seed + 1, .75), 0, 1.4)
    for t in range(46):
        if t % 12 == 0: A = noise(H, W, 120, seed * 31 + t, .62) * 15 + noise(H, W, 34, seed * 37 + t, .6) * 3.4; vy, vx = -np.gradient(A, axis=1), np.gradient(A, axis=0)
        u = 3.0 + 4.6 * (1 - y / H) + vx * 2.0; v = vy * 1.7 - .45; d = bil(d, y - v, x - u) * .994
        if t < 30: d = d + (1 - np.clip(d, 0, 1)) * src * .16 * (1 - t / 34)
    n = 13; kx = np.hanning(2 * n + 3)[1:-1]; kx /= kx.sum(); d = .72 * np.apply_along_axis(lambda q: np.convolve(np.pad(q, n, mode='edge'), kx, 'valid'), 1, gf(d, 1.2)) + .28 * gf(d, .9)   # as the eye sees it go by
    e = np.clip(np.minimum(np.minimum(x, W - 1 - x) / (W * .16), np.minimum(y, H - 1 - y) / (H * .22)), 0, 1); d = d * e * e * (3 - 2 * e); d = np.clip(d / np.percentile(d, 99.3), 0, 1)
    bend = 26 * k * ((x / W - .5) * 2) ** 2 - 9 * k; d = bil(d, y - bend, x) * (np.abs(y - bend - H / 2) < H / 2)   # bowed as the path it is carried on
    lum = gf(d, 5) - np.roll(gf(d, 5), 7, 0); lit = np.clip(.84 + 1.6 * lum + .10 * noise(H, W, 18, seed + 5), .42, 1); a = np.clip(d * 1.25, 0, 1) ** .85 * .92; e = np.clip(np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / (9 * k), 0, 1); a = a * e
    f = lambda q: np.asarray(Image.fromarray(q.astype(np.float32), 'F').resize((w, h), Image.BOX)); return np.dstack([f(lit)] * 3 + [f(a)])
def leaves(src, c=40):
    """dry leaves from photographs (ambientCG LeafSet017 and LeafSet029, CC0): four leaves, each lying flat, turned and nearly on edge, curled a little"""
    o = np.zeros((c * 2, c * 6, 4), np.float32); B = [('LeafSet029', (840, 1455, 1305, 1950)), ('LeafSet029', (1545, 1500, 1965, 1905)), ('LeafSet017', (1260, 90, 1810, 660)), ('LeafSet017', (120, 740, 850, 1400))]; dry = [(1.0, .86, .62), (.90, .68, .46), (.86, .74, .50), (.74, .66, .44)]; n = 0
    for (nm, bx), t in zip(B, dry):
        p = src + '/' + nm + '/' + nm + '_2K-PNG_'; im = np.dstack([np.asarray(Image.open(p + 'Color.png').convert('RGB').crop(bx), np.float32) / 255, np.asarray(Image.open(p + 'Opacity.png').convert('L').crop(bx), np.float32) / 255]); h, w = im.shape[:2]; g = im[..., :3].mean(2, keepdims=True); im[..., :3] = np.clip((im[..., :3] * .35 + g * .65) * np.array(t) * 1.02, 0, 1)
        for q, (sx, curl) in enumerate(((1, .06), (.62, .16), (.30, .22))):
            N = 240; yy, xx = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1; X = xx / sx / .92; Y = yy / .92 + curl * (X * X - .4); m = np.dstack([bil(im[..., j], (Y * .5 + .5) * (h - 1), (X * .5 + .5) * (w - 1)) for j in range(4)]) * ((np.abs(X) < 1) & (np.abs(Y) < 1))[..., None]; m[..., :3] *= np.clip(1 - .30 * X * (q > 0) - .12 * q, .5, 1.25)[..., None]
            a = m[..., 3:]; z = np.dstack([m[..., :3] * a, a]); z = np.dstack([np.asarray(Image.fromarray(z[..., j].astype(np.float32), 'F').resize((c - 4, c - 4), Image.BOX)) for j in range(4)]); z[..., :3] /= np.maximum(z[..., 3:], 1e-3); o[(n // 6) * c + 2:(n // 6) * c + c - 2, (n % 6) * c + 2:(n % 6) * c + c - 2] = z; n += 1
    return o
O = np.zeros((448 + 384 + 160 + 256 + 288, 1152, 4), np.float32)
for i in range(6): O[:448, i * 192:(i + 1) * 192] = bolt([3, 11, 29, 41, 58, 86][i])
O[448:832, :384] = shade()
for i in range(3): O[448:576, 384 + i * 128:512 + i * 128] = scorch(5 + i)
O[448:488, 768:1008] = stalks()
if len(sys.argv) > 2: O[488:568, 768:1008] = np.asarray(Image.open(sys.argv[2]).convert('RGBA').crop((768, 488, 1008, 568)), np.float32) / 255 if sys.argv[2].endswith('.webp') else leaves(sys.argv[2])
for i in range(6): O[576 + i // 3 * 128:704 + i // 3 * 128, 384 + i % 3 * 256:640 + i % 3 * 256] = wisp(101 + i)
for i in range(3): O[832:992, i * 384:(i + 1) * 384] = gust(21 + i)
for i in range(4): O[992:1120, i * 288:(i + 1) * 288] = scrape(31 + i); O[1120:1248, i * 288:(i + 1) * 288] = pressed(51 + i)
for i in range(3): O[1248:1440, i * 384:(i + 1) * 384] = blade(61 + i)
for i in range(4): O[1440:1488, i * 288:(i + 1) * 288] = cut(71 + i); O[1488:1536, i * 288:(i + 1) * 288] = score(81 + i)
out = sys.argv[1] if len(sys.argv) > 1 else 'rpg/fx/wind.webp'; Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(out, quality=88, method=6, alpha_quality=90, exact=False); print(out, O.shape)
