# The glowing pixie of rpg/index.html (item "빛나는 픽시요정"): her body, drawn from nothing but the shapes below (a small ray marcher in numpy, no models, no
# bought or borrowed art). One picture: a row per heading (0 = toward the camera, turning by 22.5 degrees to 180; the other side is the mirror image), a column per
# pose (three of hovering, legs swaying; one of darting forward). The wings are not in it: the game lays them on itself, one wing picture turned in space.
#   python3 tools/pixie/make.py [--cell 72] [--ss 3] [--out rpg/fx/pixie.webp] [--big /tmp/pixie_big.png]
import numpy as np, sys, os, math
from PIL import Image, ImageFilter
A = dict(zip(sys.argv[1::2], sys.argv[2::2]))
C, SS = int(A.get('--cell', 72)), int(A.get('--ss', 3))
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = A.get('--out', os.path.join(HERE, '../../rpg/fx/pixie.webp'))
PITCH, SPAN = 0.5, 1.36            # the game's camera; how much of the world (body height = 1) a cell shows
F = np.float32
v = lambda *a: np.array(a, F)

def cap(p, a, b, ra, rb):           # a round cone between two points
    pa, ba = p - a, b - a; h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[:, None] * ba, axis=1) - (ra + (rb - ra) * h)
def ell(p, c, r):
    q = (p - c) / r; k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / r, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-5)
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def many(L, k):
    d = L[0]
    for e in L[1:]: d = smin(d, e, k)
    return d

# body space: x = her left, y = forward, z = up; feet about 0, top of the head 1. A pose: how far the legs trail, how each knee bends, the arms, the lean
POSES = [dict(lean=.10, ll=(.02, .10), rl=(-.10, -.26), al=(.23, .05, .52), ar=(-.22, .10, .55), sk=.00),
         dict(lean=.13, ll=(-.03, -.03), rl=(-.06, -.20), al=(.24, .03, .56), ar=(-.23, .07, .51), sk=.35),
         dict(lean=.10, ll=(-.08, -.18), rl=(-.01, -.04), al=(.22, .08, .59), ar=(-.24, .04, .54), sk=.70),
         dict(lean=.62, ll=(-.07, -.20), rl=(-.13, -.30), al=(.17, -.13, .47), ar=(-.17, -.15, .45), sk=.5)]

def scene(p, P):
    skin, hair, dress = [], [], []
    hip, ch, nk, hd = v(0, 0, .50), v(0, .012, .665), v(0, .010, .745), v(0, .030, .835)
    skin.append(cap(p, v(0, 0, .56), ch, .040, .060)); skin.append(cap(p, v(-.055, .005, .70), v(.055, .005, .70), .026, .026)); skin.append(cap(p, ch, nk, .034, .020)); skin.append(cap(p, nk, hd, .020, .024))
    skin.append(ell(p, hd + v(0, .004, .012), v(.086, .090, .097))); skin.append(ell(p, hd + v(0, .034, -.050), v(.046, .048, .044)))
    body = many(skin, .025)
    for s, (kx, ax) in ((1, P['ll']), (-1, P['rl'])):
        h, k, a = v(s * .038, 0, .47), v(s * .046, kx + .045, .27), v(s * .036, ax - .01, .085); t = a + v(0, .012 + ax * .25, -.075)
        body = smin(body, many([cap(p, h, k, .044, .027), cap(p, k, a, .028, .014), cap(p, a, t, .015, .008)], .015), .012)
    for s, h in ((1, P['al']), (-1, P['ar'])):
        sh, hn = v(s * .072, .004, .705), v(*h); el = (sh + hn) / 2 + v(s * .035, -.045, -.030); tip = hn + (hn - el) * .22 + v(0, .01, .014)
        body = smin(body, many([cap(p, sh, el, .021, .015), cap(p, el, hn, .015, .010), cap(p, hn, tip, .011, .005)], .010), .012)
    # ears: long, laid back
    for s in (1, -1): body = smin(body, cap(p, hd + v(s * .078, .0, .004), hd + v(s * .150, -.052, .040), .016, .003), .010)
    # hair: a cap and seven locks blown up and back like a small flame
    H = [ell(p, hd + v(0, -.016, .032), v(.098, .097, .092))]
    for i, (x, y, z, r) in enumerate([(.01, -.16, .085, .050), (.05, -.15, .045, .042), (-.05, -.155, .055, .042), (.070, -.12, -.015, .036), (-.070, -.12, -.010, .036), (.025, -.19, .000, .040), (-.025, -.195, -.035, .038)]):
        w = .018 * math.sin(i * 2.1 + P['sk'] * 6); b = hd + v(x * .5, y * .35, z * .45 + .015); m = hd + v(x * .9 + w, y * .8, z * .85); e = hd + v(x * 1.35 + w * 2, y * 1.45, z * 1.35)
        H.append(cap(p, b, m, r, r * .72)); H.append(cap(p, m, e, r * .72, .003))
    hr = many(H, .018)
    face = ell(p, hd + v(0, .070, -.010), v(.074, .062, .078)); hr = np.maximum(hr, -face)
    # the dress: a hanging bellflower. The bodice hugs the chest; the skirt flares and ends in five pointed petals
    bod = np.maximum(many([cap(p, v(0, 0, .555), v(0, .014, .668), .047, .066)], .01), p[:, 2] - .690 - .02 * np.cos(np.arctan2(p[:, 0], p[:, 1]) * 2))
    q = p - v(0, -.008, 0); th = np.arctan2(q[:, 0], q[:, 1]) + P['sk'] * .25; pet = np.abs(np.cos(th * 2.5)); hem = .375 - .075 * pet ** 1.4; u = np.clip((.575 - q[:, 2]) / .22, 0, 1.4)
    R = .044 + .105 * u ** 1.25 + .012 * pet * u; rr = np.hypot(q[:, 0], q[:, 1] * 1.08); sk = np.maximum(np.maximum((rr - R) * .72, hem - q[:, 2]), q[:, 2] - .585)
    sk = np.maximum(sk, -np.maximum((rr - R + .016) * .72, q[:, 2] - .50))
    return body, hr, np.minimum(bod, sk)

def lean(p, a):                    # bend forward round the hips
    y, z = p[:, 1], p[:, 2] - .5; c, s = math.cos(a), math.sin(a); return np.stack([p[:, 0], y * c - z * s, y * s + z * c + .5], 1).astype(F)

def shot(P, head, n):
    c, s = math.cos(head), math.sin(head); cp, sp = math.cos(PITCH), math.sin(PITCH); g = (np.arange(n) + .5) / n - .5; X, Y = np.meshgrid(g * SPAN, -g * SPAN)
    # world: X right, Yw toward the camera, Z up. The camera looks down by PITCH
    view = v(0, -cp, -sp); up = v(0, -sp, cp); o = v(0, 0, .52) - view * 1.6
    O = (o + X.reshape(-1, 1) * v(1, 0, 0) + Y.reshape(-1, 1) * up).astype(F)
    def loc(w): return lean(np.stack([w[:, 0] * c - w[:, 1] * s, w[:, 0] * s + w[:, 1] * c, w[:, 2]], 1).astype(F), P['lean'])   # heading 0: forward = toward the camera
    dirl = lambda q: q
    t = np.zeros(n * n, F) + .8; live = np.arange(n * n); hit = np.zeros(n * n, bool)
    for _ in range(64):
        w = O[live] + t[live, None] * view; d = np.minimum.reduce(scene(loc(w), P)); t[live] += np.clip(d, -.02, .2) * .8; h = d < .0012; hit[live[h]] = True; live = live[~h & (t[live] < 2.6)]
        if not len(live): break
    I = np.nonzero(hit)[0]; w = O[I] + t[I, None] * view; ds = scene(loc(w), P); m = np.argmin(np.stack(ds), 0); e = .0035
    f = lambda q: np.minimum.reduce(scene(loc(q.astype(F)), P)); N = np.stack([f(w + v(*(e * (np.arange(3) == i)))) - f(w - v(*(e * (np.arange(3) == i)))) for i in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    l = loc(w); z = l[:, 2]
    # light: it comes from inside her. Bright where she faces us, a cool rim at the edge, a soft shade underneath
    key = np.clip(N @ (v(-.45, .55, .75) / 1.034), 0, 1); fill = .5 + .5 * N[:, 2]; fac = np.clip(-(N @ view), 0, 1); rim = (1 - fac) ** 2.2
    ao = np.clip(f(w + N * .03) / .03, 0, 1) * .35 + .65
    sk = v(1.0, .84, .64); hk = np.clip((z - .80) / .16, 0, 1)[:, None]; hr = v(.74, .66, 1.0) * (1 - hk) + v(1.0, .93, .98) * hk; k = np.clip((z - .30) / .38, 0, 1)[:, None]; dr = v(.52, .36, .95) * (1 - k) + v(.30, .82, .86) * k
    th = np.arctan2(l[:, 0], l[:, 1]) + P['sk'] * .25; vein = np.abs(np.sin(th * 2.5)) ** 12; dr = dr * (1 - .22 * vein[:, None])
    # the face: two dark almond eyes, enough to read as one at this size
    hd = v(0, .030, .835); fx, fz = l[:, 0] - hd[0], l[:, 2] - hd[2]; eye = (np.hypot((np.abs(fx) - .036) / .0155, (fz + .006 - np.abs(fx) * .15) / .021) < 1) & (l[:, 1] > hd[1] + .03) & (m == 0)
    col = np.where((m == 0)[:, None], sk, np.where((m == 1)[:, None], hr, dr)); col = np.where(eye[:, None], v(.10, .10, .22), col)
    L = (.62 + .66 * key + .30 * fill) * ao; out = col * L[:, None] + rim[:, None] * v(.62, .95, .92) * .60 * (~eye)[:, None]; glow = (m == 0) * .16; out = out + glow[:, None] * v(1, .9, .7)
    out = np.clip(out, 0, None); out = 1 - np.exp(-out * 1.75); img = np.zeros((n * n, 4), F); img[I, :3] = out; img[I, 3] = 1; return img.reshape(n, n, 4)

def wing(w, h):                    # one wing, its root in the middle of the left edge: a dragonfly's, clear between the veins, a bright rim, from sea green to rose
    y, x = np.mgrid[0:h, 0:w].astype(F); x = (x + .5) / w; y = ((y + .5) / h - .5) * 2
    top = -.80 * np.sin(np.pi * np.clip(x, 0, 1) ** .62) ** .75 * (.35 + .65 * x ** .5); bot = .92 * np.sin(np.pi * np.clip(x, 0, 1) ** 1.25) ** .8; e = np.minimum(y - top, bot - y) * h / 2; ins = np.clip(e / 6 + .5, 0, 1)
    rim = np.exp(-np.clip(e, 0, None) ** 2 / 90); q = (y - top) / np.maximum(bot - top, 1e-3); vn = np.zeros_like(x)
    for k, b in ((.10, .02), (.24, .06), (.42, .10), (.62, .06), (.82, -.04)): vn = np.maximum(vn, np.exp(-((q - k - b * np.sin(x * 3)) * h / 2 / 5) ** 2 * np.maximum(bot - top, .05) ** 2 * 1.6))
    cr = np.abs(np.sin((x * 9 + q * 1.7) * np.pi)) ** 40 * .55 * (x > .25); vn = np.maximum(vn, cr) * np.clip((1.02 - x) * 8, 0, 1)
    a = ins * np.clip(.26 + .62 * rim + .50 * vn, 0, .96); u = np.clip(x * 1.15 + (q - .5) * .25, 0, 1)[..., None]; col = v(.66, 1.0, .92) * (1 - u) + v(1.0, .72, .93) * u; col = col + (1 - col) * (rim * .55 + vn * .35)[..., None]
    return np.concatenate([np.clip(col, 0, 1), a[..., None]], 2).astype(F)

def down(img, k):                  # averaged with the colour weighed by the coverage
    n, m = img.shape[0] // k, img.shape[1] // k; a = img.reshape(n, k, m, k, 4); al = a[..., 3:].mean((1, 3)); rgb = (a[..., :3] * a[..., 3:]).mean((1, 3)) / np.maximum(al, 1e-4); return np.concatenate([rgb, al], 2)

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    J = [(P, math.pi * h / 8) for h in range(9) for P in POSES]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(shot, [j[0] for j in J], [j[1] for j in J], [C * SS] * len(J)))
    WH = C // 2; S = np.zeros((9 * C + WH, len(POSES) * C, 4), F)
    for i, r in enumerate(R): y, x = i // len(POSES) * C, i % len(POSES) * C; S[y:y + C, x:x + C] = down(r, SS)
    S[9 * C:, :WH * 3] = down(wing(WH * 3 * 4, WH * 4), 4)[:, :WH * 3]
    im = Image.fromarray((np.clip(S, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); im.save(OUT, 'WEBP', quality=82, alpha_quality=88, method=6); print(OUT, im.size, os.path.getsize(OUT))
    if '--icon' in A:                 # the bag's picture of her: large, wings spread, in her own light
        n, U = 128 * 3, 1.30; SPAN = U; hd = math.pi * .19; body = shot(dict(POSES[0], lean=.16), hd, n); Y, X = np.mgrid[0:n, 0:n].astype(F); X = ((X + .5) / n - .5) * U; Y = (.5 - (Y + .5) / n) * U
        out = np.zeros((n, n, 4), F); d = np.hypot(X, Y - .03)
        def over(rgb, a):
            global out
            a = a[..., None]; al = a + out[..., 3:] * (1 - a); out = np.concatenate([(rgb * a + out[..., :3] * out[..., 3:] * (1 - a)) / np.maximum(al, 1e-4), al], 2)
        over(v(.70, .98, .86), np.exp(-(d / .30) ** 2) * .55 + np.clip(1 - d / .56, 0, 1) ** 1.6 * .28); T = wing(432, 144); c, s = math.cos(hd), math.sin(hd); cp, sp = math.cos(PITCH), math.sin(PITCH)
        P2 = lambda q: np.array([q[0] * c + q[1] * s, -(q[1] * c - q[0] * s) * sp + q[2] * cp]); O = P2((0, -.09, .15))
        for sd, el, ln, wd in ((1, -.42, .46, .25), (-1, -.42, .46, .25), (1, .62, .60, .30), (-1, .62, .60, .30)):
            q = np.array([sd * .93, -.36, el]); q /= np.linalg.norm(q); z = np.array([0, 0, -1.]) + q * q[2]; z /= np.linalg.norm(z); a, b = P2(q) * ln, P2(z) * wd; M = np.linalg.inv(np.stack([a, b], 1)); dx, dy = X - O[0], Y - O[1]
            u, w = M[0, 0] * dx + M[0, 1] * dy, M[1, 0] * dx + M[1, 1] * dy + .5; ok = (u >= 0) & (u < 1) & (w >= 0) & (w < 1); t = T[np.clip((w * 144).astype(int), 0, 143), np.clip((u * 432).astype(int), 0, 431)]; over(t[..., :3], t[..., 3] * ok * .92)
        over(body[..., :3], body[..., 3]); R = np.random.RandomState(4)
        for i in range(16): a = R.rand() * 6.28; r = .28 + .26 * R.rand(); m = np.hypot(X - math.cos(a) * r, Y - math.sin(a) * r); over(v(.95, 1, .85), np.exp(-(m / (.007 + .007 * R.rand())) ** 2) * .95)
        ic = Image.fromarray((np.clip(down(out, 3), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); ic.save(A['--icon'], 'WEBP', quality=84, method=6); print(A['--icon'], ic.size, os.path.getsize(A['--icon']))
    if '--big' in A:
        B = Image.new('RGBA', (im.width * 3, im.height * 3), (22, 26, 34, 255)); q = im.resize(B.size, Image.LANCZOS); B.alpha_composite(q); B.save(A['--big'])
