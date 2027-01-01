# The shared effect masks (fx.webp) that still looked drawn with a compass: python tools/fx/rough.py <fx.webp> <fx.json> <out.webp> [look.jpg]
# An even bright circle, a four-pointed star, a starburst of straight spikes: signs from an arcade cabinet, and every skill of every class uses them. Their places, sizes and reach stay; what is
# in them becomes matter: 'ring' and 'ripple' a front of blown dust and grit, torn and uneven; 'swirl' wind without its hoop; 'frost' rime growing over the ground without a seal round it;
# 'star' and 'sparkle' a grain of light, no cross; 'flash1', 'flash3' and 'hit' a blow: a small hot heart, torn lobes, sparks of unlike length; 'chip' a broken stone; 'glow', 'aura', 'ember' fall off at once, no flat disc
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
SRC, TAB, OUT = sys.argv[1:4]; J = json.load(open(TAB)); im = Image.open(SRC).convert('RGBA'); Q = 2; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def blur(a, r):
    k = max(1, int(r * 3 + .5)); g = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r)); g /= g.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, k), g, 'valid'), ax, a)
    return a
def smp(g, y, x):   # bicubic-ish sample of a lattice closed on itself
    h, w = g.shape; y0 = np.floor(y).astype(int); x0 = np.floor(x).astype(int); fy = y - y0; fx = x - x0; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx); q = lambda j, i: g[(y0 + j) % h, (x0 + i) % w]
    return (q(0, 0) * (1 - fx) + q(0, 1) * fx) * (1 - fy) + (q(1, 0) * (1 - fx) + q(1, 1) * fx) * fy
def fbm(y, x, ny, nx, seed, o=4):   # y, x in 0..1, closed both ways
    R = np.random.RandomState(seed); s = 0; t = 0
    for i in range(o): k = .56 ** i; s = s + k * smp(R.rand(int(ny * 2 ** i), int(nx * 2 ** i)), y * int(ny * 2 ** i), x * int(nx * 2 ** i)); t += k
    return s / t
def pol(n): n *= Q; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; return x, y, np.hypot(x, y), (np.arctan2(y, x) / math.tau) % 1
def put(name, a):
    x, y, w, h = J[name]; a = np.clip(a, 0, 1); a = a.reshape(h, Q, w, Q).mean((1, 3)); c = np.zeros((h, w, 4), np.uint8); c[..., :3] = 255; c[..., 3] = (a * 255 + .5).astype(np.uint8); im.paste(Image.fromarray(c, 'RGBA'), (x, y)); DONE.append(name)
DONE = []
def front(n, r0, seed, wide=.20, gap=.42):   # blown outward: sharp-ish at the rim, trailing inward, in gusts
    x, y, R, A = pol(n); w = fbm(A, R * 0 + .3, 7, 1, seed, 4); r = r0 * (1 + (w - .5) * .13); d = (R - r); body = np.where(d > 0, np.exp(-(d / .028) ** 2), np.exp(-np.abs(d / wide) ** 1.3)); st = fbm(A, R * .55 + .1, 46, 3, seed + 1, 3); gr = fbm((y + 1) / 2, (x + 1) / 2, 26, 26, seed + 2, 4); cl = fbm((y + 1) / 2, (x + 1) / 2, 7, 7, seed + 3, 4); gu = sm(gap, gap + .28, fbm(A, R * 0 + .7, 5, 1, seed + 4, 3))
    return body * (.25 + .75 * gu) * sm(.30, .78, .50 * st + .50 * cl) * (.55 + .75 * sm(.45, .75, gr)) * (1 - sm(.94, 1., R))
put('ring', front(192, .84, 3) * 1.05)
put('ripple', np.maximum.reduce([front(192, .88, 21, .12, .46) * .55, front(192, .64, 31, .12, .46) * .75, front(192, .42, 41, .12, .40) * .9]))
x, y, R, A = pol(256); s = 0   # wind drawn in from all round: long torn streaks along a spiral
for k, (f, sd) in enumerate(((5, 7), (11, 8), (23, 9))): a = (A + .30 * np.log(R + .12) / math.log(8) + .04 * fbm((y + 1) / 2, (x + 1) / 2, 5, 5, sd + 30)) % 1; s = s + (.62 ** k) * np.abs(1 - 2 * np.abs(fbm(a, R * .8, f, 3, sd, 3) - .5) * 2) ** 3
put('swirl', s / 1.35 * sm(.05, .30, R) * (1 - sm(.55, .97, R)) * sm(.36, .66, fbm((y + 1) / 2, (x + 1) / 2, 5, 5, 77)) * 1.1)
def rime(n, seed):   # ferns of ice grown out of a few cracks, finer toward the edge, rough ground between
    N = n * Q; c = Image.new('L', (N, N), 0); d = ImageDraw.Draw(c); q = np.random.RandomState(seed); P = lambda p: ((p[0] + 1) * N / 2, (p[1] + 1) * N / 2)
    def fern(p, a, l, w, dep):
        p = np.array(p, float); m = max(3, int(l / .035))
        for i in range(m):
            a += q.normal() * .10; e = p + np.array([math.cos(a), math.sin(a)]) * l / m; t = i / m
            if np.hypot(*e) > .95: return
            d.line([P(p), P(e)], fill=int(255 * (.95 - .5 * t) * (1 if dep == 0 else .8 if dep == 1 else .6)), width=max(1, round(w * (1 - .75 * t) * N / 2)))
            if dep < 2 and q.rand() < (.85 if dep == 0 else .55):
                for g in (-1, 1):
                    if q.rand() < .78: fern(e, a + g * q.uniform(.72, 1.12), l * (.40 if dep == 0 else .42) * (1 - .6 * t) * q.uniform(.6, 1.2), w * .55, dep + 1)
            p = e
    for i in range(11): a = i / 11 * math.tau + q.uniform(-.25, .25); r = q.uniform(.02, .16); fern((r * math.cos(a), r * math.sin(a)), a, q.uniform(.55, .95), .016, 0)
    return np.asarray(c, float) / 255
x, y, R, A = pol(256); F = rime(256, 5); cl = fbm((y + 1) / 2, (x + 1) / 2, 8, 8, 91, 5); sheet = sm(.42, .70, cl) * (1 - sm(.35, .95, R + (cl - .5) * .5)); put('frost', (F * .85 + blur(F, 2.2) * .55 + sheet * .34) * (1 - sm(.84, 1., R)))
def mote(n, core, hal, seed): x, y, R, A = pol(n); w = R * (1 + .35 * (fbm(A, R * 0, 5, 1, seed, 2) - .5)); return np.exp(-(w / core) ** 1.5) + hal * np.exp(-(w / (core * 3.4)) ** 1.1) * (1 - sm(.6, 1., R))
put('sparkle', mote(96, .085, .30, 3)); put('star', mote(128, .070, .30, 5)); put('ember', mote(32, .22, .40, 7) * (1 - sm(.7, 1., pol(32)[2])))
def fall(n, k, p, lift=1.): x, y, R, A = pol(n); return lift * (1 / (1 + (R / k) ** 2) ** p) * (1 - sm(.55, 1., R))
put('glow', fall(96, .30, 1.7)); put('aura', fall(128, .42, 1.9))
def blow(n, seed, heart, lobes, sparks, reach):
    x, y, R, A = pol(n); N = n * Q; q = np.random.RandomState(seed); cl = fbm((y + 1) / 2, (x + 1) / 2, 6, 6, seed, 5); w = fbm(A, R * 0 + .2, 6, 1, seed + 1, 3); st = fbm(A, R * .4, 30, 2, seed + 2, 3)
    b = np.exp(-(R / heart) ** 1.6) + lobes * np.exp(-(R / (heart * (1.6 + 2.6 * (w - .35)).clip(.5))) ** 2.2) * sm(.34, .70, .6 * cl + .4 * st); c = Image.new('L', (N, N), 0); d = ImageDraw.Draw(c)
    for i in range(sparks):   # grit thrown out: short bright lines at some way from the heart, each of its own length
        a = q.uniform(0, math.tau); r0 = heart * q.uniform(.5, 1.9); l = reach * abs(q.normal()) * .17 + .02; r0 += reach * q.uniform(0, .42) * (i % 3 == 0); r1 = min(.97, r0 + l); g = q.uniform(.25, .95); m = 7
        for j in range(m): u0, u1 = j / m, (j + 1) / m; f = lambda u: ((1 + math.cos(a) * (r0 + (r1 - r0) * u)) * N / 2, (1 + math.sin(a) * (r0 + (r1 - r0) * u)) * N / 2); d.line([f(u0), f(u1)], fill=int(255 * g * (.25 + .75 * u1)), width=max(1, round(N * .0042 * (.4 + u1) * (1 if i % 4 else 1.6))))
    s = np.asarray(c, float) / 255; return (b + s * .9 + blur(s, 2.4) * .6) * (1 - sm(.86, 1., R))
put('flash1', blow(192, 11, .17, .75, 46, .95)); put('flash3', blow(192, 14, .13, .55, 38, 1.1)); put('hit', blow(224, 17, .20, .95, 60, .85))
if len(sys.argv) > 5:   # a real broken stone for 'chip': the light on it, from a render
    c = Image.open(sys.argv[5]).convert('RGBA'); b = c.getbbox(); c = c.crop(b); k = 44 / max(c.size); c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS); a = np.asarray(c, float) / 255; l = a[..., :3].max(-1); l = l / max(.01, np.percentile(l[a[..., 3] > .5], 97)); o = np.zeros((48, 48, 4), np.uint8); o[..., :3] = 255; y0, x0 = (48 - c.height) // 2, (48 - c.width) // 2; o[y0:y0 + c.height, x0:x0 + c.width, 3] = (np.clip(.22 + .78 * l, 0, 1) * a[..., 3] * 255).astype(np.uint8); im.paste(Image.fromarray(o, 'RGBA'), tuple(J['chip'][:2])); DONE.append('chip')
im.save(OUT, quality=90, alpha_quality=94, method=6); print('fx.webp', DONE)
if len(sys.argv) > 4 and sys.argv[4] != '-':
    c = 230; W = 8; o = Image.new('RGB', (W * c, -(-len(DONE) // W) * (c + 4)), (34, 40, 24))
    for i, n in enumerate(DONE): x, y, w, h = J[n]; a = im.crop((x, y, x + w, y + h)).split()[3].resize((c, c), Image.LANCZOS); o.paste((255, 225, 170), (i % W * c, i // W * (c + 4)), a)
    o.save(sys.argv[4], quality=88)
