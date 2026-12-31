# Where the ground is worn and where it is green (GROUND.md, "밑그림"): one number for every metre, told from what lies there - roads and clearings wear it, water keeps it green and dark,
# the foot of a cliff is damp - over wide stands of grass and of bare ground. The floors are a chain (grass, thin grass, worn, earth) cut from that one number, and it may
# only change so fast: grass never meets bare earth without what lies between them.
import os, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def noise(h, w, m, seed, o=3, at=(0, 0)):    # places, not a picture: lumps about m metres across, turned so that nothing runs along the screen. The same place gives the same number in every region
    a, z = np.zeros((h, w)), 0.0; y, x = np.mgrid[0:h, 0:w]; x = x + at[0]; y = y + at[1]
    for k in range(o):
        t = 0.6 + 1.1 * k + seed * 0.37; s = m / 2 ** k; u, v = (x * np.cos(t) - y * np.sin(t)) / s, (x * np.sin(t) + y * np.cos(t)) / s; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); fu, fv = u - i, v - j
        fu, fv = fu ** 3 * (fu * (fu * 6 - 15) + 10), fv ** 3 * (fv * (fv * 6 - 15) + 10)

        def g(p, q, k=k):
            n = ((p * 374761393 + q * 668265263 + (seed * 31 + k) * 1274126177) & 0xffffffff).astype(np.uint64); n = ((n ^ (n >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xffffffff); return ((n ^ (n >> np.uint64(16))) & np.uint64(0xffff)).astype(float) / 65535
        a += ((g(i, j) * (1 - fu) + g(i + 1, j) * fu) * (1 - fv) + (g(i, j + 1) * (1 - fu) + g(i + 1, j + 1) * fu) * fv) / 2 ** k; z += 1 / 2 ** k
    return a / z


def dist(h, w, at, pts, closed=False, far=0):  # metres to a line; inside a closed one: less than nothing
    P = [tuple(p) for p in pts] + ([tuple(pts[0])] if closed else [])
    if far and not closed:                   # a long line over wide ground: each piece of it only as far as it matters
        d = np.full((h, w), 1e9, np.float32)
        for (ax, az), (bx, bz) in zip(P, P[1:]):
            i0, i1 = max(0, int(min(ax, bx) - far - at[0])), min(w, int(max(ax, bx) + far - at[0]) + 2); j0, j1 = max(0, int(min(az, bz) - far - at[1])), min(h, int(max(az, bz) + far - at[1]) + 2)
            if i0 < i1 and j0 < j1: q = np.s_[j0:j1, i0:i1]; d[q] = np.minimum(d[q], dist(j1 - j0, i1 - i0, (at[0] + i0, at[1] + j0), [(ax, az), (bx, bz)]))
        return d
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += at[0]; y += at[1]; d = np.full((h, w), 1e9, np.float32); c = np.zeros((h, w), bool)
    for (ax, az), (bx, bz) in zip(P, P[1:]):
        L = max(1e-6, (bx - ax) ** 2 + (bz - az) ** 2); t = np.clip(((x - ax) * (bx - ax) + (y - az) * (bz - az)) / L, 0, 1); d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - az - t * (bz - az)))
        if closed and az != bz: c ^= ((az > y) != (bz > y)) & (x < (bx - ax) * (y - az) / (bz - az) + ax)
    return np.where(c, -d, d) if closed else d


def keep(im, path, **k):                   # save a picture whole or not at all; a machine short of memory gets five more tries
    for t in range(6):
        try: im.save(path + '.new', path.rsplit('.', 1)[1].upper(), **k); os.replace(path + '.new', path); return
        except (ValueError, MemoryError, OSError):
            if t == 5: raise
            time.sleep(10 * (t + 1))


def away(on, r=24):                          # metres from every point to the nearest one that is on (r at most)
    f = np.where(on, 0, r * r).astype(np.float32); g = f.copy()
    for ax in (1, 0):
        for k in range(1, r):
            for d in (k, -k):
                q = np.full_like(f, r * r); a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax] = slice(k, None) if d > 0 else slice(None, -k); b[ax] = slice(None, -k) if d > 0 else slice(k, None); q[tuple(a)] = f[tuple(b)]; np.minimum(g, q + k * k, g)
        f = g.copy()
    return np.sqrt(np.minimum(g, r * r))


class Cut:                                    # a piece of a wide picture with what lies round it
    def __init__(s, a, i, j): s.a, s.i, s.j = a, i, j
    def pad(s, h, w, e): r, c = np.arange(-e, h - e) + s.j, np.arange(-e, w - e) + s.i; return s.a[np.clip(r, 0, s.a.shape[0] - 1)][:, np.clip(c, 0, s.a.shape[1] - 1)]


def slow(v, seed, at):                       # no step of the chain in less than 2 to 5 m: what rises faster is held back from its lower side
    h, w = v.shape; s = 1 / (2 + 3 * noise(h, w, 9, seed + 90, 2, at)); v = v.copy()
    for _ in range(24):
        o = v.copy()
        for ax in (0, 1):
            for d in (1, -1):
                r = np.roll(v, d, ax); e = [slice(None)] * 2; e[ax] = 0 if d == 1 else -1; r[tuple(e)] = 1e9; v = np.minimum(v, r + s)
        if np.abs(o - v).max() < 1e-3: break
    return v


def plan(C, w, h, at, T=512):
    """0 = grass .. 3 = earth for every metre, and the wide light and dark of the ground (1 = as it is), red, green, blue"""
    if max(w, h) > T + 1:                    # a whole island: piece by piece (a place gives the same number whichever piece it is told in)
        v, t = np.zeros((h, w), np.float32), np.zeros((h, w, 3), np.float32); pic = C.get('지형 그림', {})

        def one(q):
            i, j = q; n, m = min(T + 1, h - j), min(T + 1, w - i); d = {k: Cut(a, i, j) for k, a in pic.items()}
            if '물' in d and d['물'].pad(n, m, 60).min() > 0.5: v[j:j + n, i:i + m] = 0; t[j:j + n, i:i + m] = 0.6; return      # open sea
            v[j:j + n, i:i + m], t[j:j + n, i:i + m] = plan({**C, '지형 그림': d}, m, n, (at[0] + i, at[1] + j))
        with ThreadPoolExecutor(min(12, os.cpu_count() or 4)) as X: list(X.map(one, [(i, j) for j in range(0, h - 1, T) for i in range(0, w - 1, T)]))
        return v, t
    e = 24; w += 2 * e; h += 2 * e; at = (at[0] - e, at[1] - e)      # worked out wider than asked and cut: the neighbour region tells the same for the shared edge
    sd = C.get('씨', 1); N = lambda m, k, o=3: noise(h, w, m, sd * 100 + k, o, at)
    big = 0.72 * N(110, 1, 2) + 0.28 * N(55, 2, 2); g = C.get('풀 몫', 0.5)                # wide stands: a whole screen of grass, a whole screen of worn ground
    dry = (lambda q: (q if isinstance(q, Cut) else Cut(q, 0, 0)).pad(h, w, e) - 0.5)(C['지형 그림']['들 결']) if '들 결' in C.get('지형 그림', {}) else 0.0; big = big + dry      # one ground drier than another
    q = np.interp(big, [0.25, 0.25 + 0.38 * g, 0.40 + 0.38 * g, 0.72], [-0.9, 0.2, 1.7, 3.3])
    if '들 상한' in C: q = np.minimum(q, C['들 상한'] + 0.5 * (N(13, 19, 2) - 0.5))      # open land never wears bare by itself: only roads, clearings and the feet of cliffs do
    v = q + 1.0 * (N(2.6, 3, 2) - 0.5) + 0.7 * (N(9, 4, 2) - 0.5)
    v += 1.9 * S(0.70, 0.80, N(4.5, 5, 1)) * S(0.45, 0.6, N(40, 6, 2)) - 1.7 * S(0.72, 0.82, N(4, 7, 1)) * S(0.5, 0.62, N(35, 8, 2))      # here and there a small bare spot, or a tuft that held on
    r = N(6, 9, 3) - 0.5; wet = np.zeros((h, w))
    hit = lambda o, m: at[0] - m < o['x'] < at[0] + w + m and at[1] - m < o['z'] < at[1] + h + m      # does it reach this piece at all
    for o in [o for o in C.get('숲', []) if hit(o, o['반지름'] * 1.2 + 4)]: d = np.hypot(np.mgrid[0:h, 0:w][1] + at[0] - o['x'], np.mgrid[0:h, 0:w][0] + at[1] - o['z']); k = S(o['반지름'] * 1.15, o['반지름'] * 0.5, d + 3 * r); v = v * (1 - k) + k * (1.4 + 1.2 * r)
    pic = lambda n: [away((lambda q: q if isinstance(q, Cut) else Cut(q, 0, 0))(C['지형 그림'][n]).pad(h, w, e) > 0.5)] if n in C.get('지형 그림', {}) else []
    for d in [dist(h, w, at, o['점'], o.get('닫힘', 1)) for o in C.get('물', [])] + pic('물') + pic('얕은 물'): k = S(14, 5, d + 7 * r); v = v * (1 - k) + k * (0.1 + 1.1 * r + 1.4 * S(9, 4, d + 3 * r)); wet = np.maximum(wet, S(9, 1, d + 4 * r))
    for d in [dist(h, w, at, o['점']) for o in C.get('벼랑', [])] + pic('벼랑'): k = S(9, 3, d + 5 * r); v = v * (1 - k) + k * np.maximum(v, 1.7 + 1.5 * r); wet = np.maximum(wet, 0.8 * S(6, 1, d + 3 * r))
    for o in [o for o in C.get('빈터', []) if hit(o, o['반지름'] + 20)]: d = np.hypot(np.mgrid[0:h, 0:w][1] + at[0] - o['x'], np.mgrid[0:h, 0:w][0] + at[1] - o['z']); v = np.maximum(v, o.get('닳음', 3.2) - 1.9 * S(28, 45, o['반지름']) * S(0.46, 0.62, 0.65 * N(17, 14, 2) + 0.35 * N(5, 15, 2)) - 4.1 * S(o['반지름'] * 0.7, o['반지름'] * 0.7 + 11, d + 6 * r))      # a wide one is not bare all over: one floor alone shows its 25 m tile
    if C.get('길'):                          # trodden unevenly: here wide and bare, there narrow with the grass coming back over it
        F_ = 4 + 9 * N(26, 10, 2); wide = 0.35 + 1.05 * S(0.30, 0.68, N(24, 16, 2)); worn = 1.5 * S(0.48, 0.68, N(19, 17, 2)); e2 = N(7, 18, 2) - 0.5
        for o in C['길']: hw = o.get('폭', 4) / 2; f = o['번짐'] * (0.6 + 0.8 * N(26, 10, 2)) if '번짐' in o else F_; d = dist(h, w, at, o['점'], far=hw * 1.5 + 20) + sum((hw * 1.4 + 14) * S(8, 0, np.hypot(np.mgrid[0:h, 0:w][1] + at[0] - p[0], np.mgrid[0:h, 0:w][0] + at[1] - p[1])) for p, e in zip((o['점'][0], o['점'][-1]), o.get('끝', (0, 0))) if e and hit({'x': p[0], 'z': p[1]}, 10)); v = np.maximum(v, o.get('닳음', 3.3) - worn - 4.1 * S(hw * wide, hw * wide + f, d + 2.4 * r + 3 * e2))
    lum = 1 + C.get('빛깔', 1) * (0.30 * (N(85, 11, 2) - 0.5) + 0.16 * (N(42, 12, 2) - 0.5) + C.get('잔 얼룩', 0) * (N(15, 21, 2) - 0.5)); sun = 0.0
    if '큰 얼룩' in C:                       # sunlit rises, dry and yellow, and shaded hollows, dark and green, a part of a screen across; quieter where the place picture says so (the village, the sand)
        E_ = C['큰 얼룩']; m1, m2 = E_['크기']; far = (lambda q: (q if isinstance(q, Cut) else Cut(q, 0, 0)).pad(h, w, e))(C['지형 그림']['얼룩 자리']) if '얼룩 자리' in C.get('지형 그림', {}) else 1.0
        sun = E_['세기'] * far * (S(0.34, 0.66, 0.7 * N(m1, 31, 2) + 0.3 * N(m2, 32, 2)) - 0.5); lum = 1 + 0.07 * far + C.get('빛깔', 1) * ((0.30 - 0.18 * far) * (N(85, 11, 2) - 0.5) + 0.12 * (N(42, 12, 2) - 0.5) + 0.36 * (N(15, 21, 2) - 0.5)) + sun
        lo = 0.88; lum = np.where(lum < lo + 0.12, lo + 0.12 * np.exp(np.minimum(0, lum - lo - 0.12) / 0.12), lum)      # never down to black
    lum = lum * (1 - 0.24 * wet); warm = 0.10 * C.get('빛깔', 1) * (N(70, 13, 2) - 0.5 + 0.8 * bool(C.get('잔 얼룩')) * (N(23, 22, 2) - 0.5))
    return slow(np.clip(v, -0.6, 3.4), sd, at)[e:-e, e:-e], np.dstack([lum * (1 + warm) * (1 + 0.2 * sun), lum, lum * (1 - warm) * (1 - 0.24 * np.maximum(sun, 0) - 0.06 * np.maximum(-np.asarray(sun), 0))])[e:-e, e:-e]


def chain(v, n):                             # the amounts of the 2nd, 3rd and 4th floor, laid from the most worn (the bottom) to the greenest
    return np.dstack([S(k + 0.5 + 0.62, k + 0.5 - 0.62, v) if k >= 0 else np.zeros(v.shape) for k in range(n - 2, n - 5, -1)])
