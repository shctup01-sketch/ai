# fx/wind.webp for the mage's two spells of the wind: six strokes of lightning from the sky with their branches (the top row), a storm cloud's shadow and three scorches,
# three blades of wind, dry stalks, leaves and six drifts of dust. python -X utf8 tools/fx/wind.py [out.webp] [folder of the leaf photographs]. numpy and PIL only; the same picture every time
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
    T = path(rs, (W * (.5 + rs.uniform(-.22, .22)), 0), foot, .13, 6); draw(T, 2.7 * S, 1.)
    def limb(P, wd, v, dep):
        for _ in range(rs.randint(3, 6) if dep == 0 else rs.randint(1, 3)):
            i = rs.randint(int(len(P) * .12), int(len(P) * .8)); p = P[i]; L = H * rs.uniform(.10, .30) / (1 + dep * .9); an = rs.choice([-1, 1]) * rs.uniform(.35, 1.0); q = p + L * np.array([math.sin(an), math.cos(an)]); B = path(rs, p, q, .16, 5); draw(B, wd, v)
            if dep < 2: limb(B, wd * .62, v * .7, dep + 1)
    limb(T, 1.35 * S, .62, 0); core = np.asarray(Image.fromarray(core, 'F').resize((w, h), Image.BOX))
    hot = np.clip(gf(core, .55) * 1.35, 0, 1); near = np.clip(gf(core, 2.4) * 1.5, 0, 1); far = np.clip(gf(core, 11) * 2.0, 0, 1); a = np.clip(hot + near * .55 + far * .26, 0, 1); e = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / 14, 0, 1)[None]; t = np.clip(np.arange(h) / 70, 0, 1)[:, None]; a = a * e * (.25 + .75 * t)
    m = lambda c: np.array(c, np.float32); col = hot[..., None] * m([1, .985, .95]) + (1 - hot)[..., None] * (near[..., None] * m([.80, .84, .98]) + (1 - near)[..., None] * m([.56, .60, .80])); return np.dstack([np.clip(col, 0, 1), a])
def shade(n=384):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); q = noise(n, n, 120, 7); a = np.clip((1.0 - r + q * .085) / .42, 0, 1); a = a * a * (3 - 2 * a) * np.clip(.80 + .13 * noise(n, n, 60, 8), .4, 1) * np.clip((1 - r) / .07, 0, 1); return np.dstack([np.full((n, n), .030), np.full((n, n), .034), np.full((n, n), .050), a]).astype(np.float32)
def scorch(seed, n=128):
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; an = np.arctan2(y, x); r = np.hypot(x, y); ring = noise(8, 256, 24, seed)[4]; ray = np.interp((an + math.pi) / (2 * math.pi) * 255, np.arange(256), ring); q = noise(n, n, 22, seed + 40); a = np.clip((.62 + .13 * ray + .10 * q - r) / .42, 0, 1) ** 1.3 * np.clip((1 - r) / .12, 0, 1); a *= np.clip(.78 + .20 * q, .25, 1); c = .035 + .05 * np.clip(noise(n, n, 6, seed + 9), 0, 2) * np.clip(r * 1.6, 0, 1); return np.dstack([c * 1.12, c, c * .9, a * .92]).astype(np.float32)
def blade(seed, w=384, h=160):
    """a crescent of driven air, thin as breath: many fine strands along an arc, the leading edge a little clearer, torn at the back"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); R = w * .62; cx, cy = w / 2, 12 + R; r = np.hypot(x - cx, y - cy); an = np.arctan2(x - cx, cy - y); u = np.clip(an / .86 * .5 + .5, 0, 1); d = (r - (R - 6)) * -1; env = np.clip(np.sin(u * math.pi), 0, 1) ** .8 * (np.abs(an) < .86)
    th = 8 + 52 * env; tt = np.clip(d / th, 0, 1); rs = np.random.RandomState(seed); st = noise(96, 16, 40, seed, .85); st = np.asarray(Image.fromarray(st, 'F').resize((512, 160), Image.BICUBIC)); st = np.asarray(Image.fromarray(rs.normal(size=(160, 6)).astype(np.float32), 'F').resize((512, 160), Image.BICUBIC)) * .8 + st * .6
    fy, fx = np.clip(d * 1.5 + 4 * np.sin(u * 5 + seed), 0, 158.9), np.clip(u * 511, 0, 510.9); iy, ix = fy.astype(int), fx.astype(int); ty, tx = fy - iy, fx - ix; st = gf(st, 1.1); s = (st[iy, ix] * (1 - tx) + st[iy, ix + 1] * tx) * (1 - ty) + (st[iy + 1, ix] * (1 - tx) + st[iy + 1, ix + 1] * tx) * ty; s = s / s.std() * .9; lead = np.exp(-(d - 2.5) ** 2 / 7) * .85; body = np.clip(.30 + .30 * s, 0, 1) * (1 - tt) ** 1.5 * (d > 0); a = np.clip((lead + body) * env * np.clip((d + 3) / 3, 0, 1), 0, 1); a = gf(a, .7) * .8; v = .78 + .14 * np.clip(s, -1, 1)
    # the earth it carries: torn clouds of dust behind the edge, drawn out along the arc, thicker than the air itself
    nx, ny = np.clip(u * 511, 0, 511).astype(int), np.clip(d * 2.0 + 20, 0, 255).astype(int); cl = noise(256, 512, 90, seed + 50, .62)[ny, nx] * .7 + noise(h, w, 34, seed + 60, .7) * .6; q = np.clip(d / (th * 1.25), 0, 1.2); du = np.clip(.42 + .42 * cl, 0, 1) * np.clip((d + 1) / 9, 0, 1) * np.clip(1.08 - q, 0, 1) ** .8 * env ** .7; du = gf(du, 1.0) * .72
    A = a + du * (1 - a); sh = np.clip(1 + .16 * cl, .7, 1.3); C = [(v * k0 * a + k1 * sh * du * (1 - a)) / np.maximum(A, 1e-3) for k0, k1 in ((.98, .60), (.965, .535), (.90, .43))]; return np.dstack([*C, A]).astype(np.float32)
def stalks(n=6, c=40):
    o = np.zeros((c, c * n, 4), np.float32)
    for i in range(n):
        rs = np.random.RandomState(70 + i); k = 6; im = Image.new('RGBA', (c * k, c * k)); d = ImageDraw.Draw(im); L = rs.uniform(.55, .85) * c * k; b = rs.uniform(-.25, .25); P = [((c * k - L) / 2 + L * t, c * k / 2 + b * L * math.sin(t * math.pi) + rs.normal() * 1.5) for t in np.linspace(0, 1, 14)]; col = [(158, 138, 92), (122, 108, 70), (140, 128, 98), (104, 92, 62)][i % 4]
        for j in range(13): f = 1 - .45 * j / 13; q = rs.uniform(.80, 1.12); d.line([P[j], P[j + 1]], fill=tuple(int(v * q) for v in col) + (255,), width=int(15 * f) + 3)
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
O = np.zeros((448 + 384 + 160, 1152, 4), np.float32)
for i in range(6): O[:448, i * 192:(i + 1) * 192] = bolt([3, 11, 29, 41, 58, 86][i])
O[448:832, :384] = shade()
for i in range(3): O[448:576, 384 + i * 128:512 + i * 128] = scorch(5 + i)
O[448:488, 768:1008] = stalks()
if len(sys.argv) > 2: O[488:568, 768:1008] = leaves(sys.argv[2])
for i in range(6): O[576 + i // 3 * 128:704 + i // 3 * 128, 384 + i % 3 * 256:640 + i % 3 * 256] = wisp(101 + i)
for i in range(3): O[832:992, i * 384:(i + 1) * 384] = blade(21 + i)
out = sys.argv[1] if len(sys.argv) > 1 else 'rpg/fx/wind.webp'; Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(out, quality=88, method=6, alpha_quality=90, exact=False); print(out, O.shape)
