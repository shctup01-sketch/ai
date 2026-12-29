# The ground that belongs to the houses of a village: beds, work yards and small orchards beside them, fenced from the wall of the house (town.py calls it).
# A yard grows out of a house: its fence begins at the wall, its corners are cut or crooked, one side stands open, a length of it leans or lies broken. Where grass is still bare after that, trees and bushes stand in clumps.
import math
import numpy as np

LONG = {'엮은 울타리': 4.0, '널 울타리': 2.9}      # how far one length of a fence reaches
BROKEN = {'가': '부서진 널 울타리_가', '다': '부서진 널 울타리_나'}


def away(on):                                # half metres to the nearest cell that is on (two sweeps; good to a tenth)
    d = np.where(on, 0.0, 1e4); s = math.sqrt(2)
    for _ in range(2):
        for i in range(1, len(d)): d[i] = np.minimum(d[i], np.minimum(d[i - 1] + 1, np.minimum(np.r_[1e4, d[i - 1][:-1]], np.r_[d[i - 1][1:], 1e4]) + s))
        d = d[::-1]
        for i in range(1, len(d)): d[i] = np.minimum(d[i], np.minimum(d[i - 1] + 1, np.minimum(np.r_[1e4, d[i - 1][:-1]], np.r_[d[i - 1][1:], 1e4]) + s))
        d = d[::-1].T
    return d if on.shape == d.shape else d.T


def runs(c):                                 # where a row of yes and no says yes: (start, the yeses)
    k = 0
    while k < len(c):
        if c[k]:
            m = k
            while m < len(c) and c[m]: m += 1
            yield k, range(k, m); k = m
        k += 1


def side(g, z, s):                           # how far the foot of a house reaches to its side s at depth z (in the bundle's own metres), or None
    t = []
    for p in g['r']:
        for q in p['q']:
            for (a, b), (c, d) in zip(q, q[1:] + q[:1]):
                if min(b, d) <= z <= max(b, d): t.append(a if abs(d - b) < 1e-6 else a + (c - a) * (z - b) / (d - b))
    return (max(t) if s > 0 else min(t)) if t else None


def fence(G, box, w, x0, z0, s, top, down, back, broken, r, up=1):
    """the lengths of a yard's fence, from a point on the wall outward (s: to which side), round a cut corner, along and back again: [(piece, middle x, middle z)] and the box round all"""
    L = LONG[w]; out = []; x, z = x0, z0; turn = ('라', '나') if s > 0 else ('나', '라'); size = {k: (lambda b: (b[2] - b[0], b[3] - b[1]))(box(G[f'{w}_{k}'])) for k in ('나', '라')}
    for i in range(top): out.append((f'{w}_가', x + s * L / 2, z)); x += s * L
    if top >= 0: a, b = size[turn[0]]; out.append((f'{w}_{turn[0]}', x + s * a / 2, z + b / 2)); x += s * a; z += b      # top -1: from the corner of the house straight towards the front
    for i in range(down): out.append((f'{w}_다', x, z + L / 2)); z += L
    a, b = size[turn[1]]; out.append((f'{w}_{turn[1]}', x - s * a / 2, z + b / 2)); x -= s * a; z += b
    for i in range(back): out.append((f'{w}_가', x - s * L / 2, z)); x -= s * L
    if w == '널 울타리' and broken:
        k = [i for i, q in enumerate(out) if q[0][-1] in BROKEN]
        if k: i = k[int(r.integers(len(k)))]; out[i] = (BROKEN[out[i][0][-1]], *out[i][1:])
    return [(q, a + r.normal(0, 0.05), b + r.normal(0, 0.10)) for q, a, b in out], ((min(x0, x0 + s * (top * L + size[turn[0]][0])), z0, max(x0, x0 + s * (top * L + size[turn[0]][0])), z) if top >= 0 else (min(x0, x), z0, max(x0, x), z)), (x, z)


def crofts(G, box, P, yard, inside, r, put, some, size, near_, limit=60):
    """yards at the sides of the houses, the one first that covers most bare grass. P: what is taken; inside: the ground that counts; put, some: the hands of town.arrange. Returns fences [(piece, x, z)], beds [(picture, x, z, turn, (w, d))], bare ground [box], trees, bushes"""
    out, beds, bare, trees, bushes = [], [], [], [], []; done = set(); have = P.a & near_
    def bald(): return np.where(inside, away(have), 0) / 2
    def gain(b, d): s = P.rect(b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6); return float(np.clip(d[s] - 5, 0, 9).sum())
    d = bald(); tries = []
    for i, (n, u, v, b) in enumerate(yard):
        for s in (-1, 1):
            for w in LONG:
                for top in ((1, 2) if w == '엮은 울타리' else (1, 2, 3)):
                    for down in ((0, 1, 2, 3) if w == '엮은 울타리' else (1, 2, 3, 4)):
                        for deep in (0.3, 0.65): tries.append((i, s, w, top, down, deep))
                for down in ((2, 3) if w == '엮은 울타리' else (2, 3, 4)): tries.append((i, s, w, -1, down, 1.0))
    def shape(t, back, broken=False):
        i, s, w, top, down, deep = t; n, u, v, b = yard[i]; z = b[1] + (b[3] - b[1]) * deep; x = side(G[n], z, s) if top >= 0 else (b[2] - 0.5 if s > 0 else b[0] + 0.5)
        if x is None: return None
        z += 0.3 * (top < 0); x += u - s * 0.15 * (top >= 0); return fence(G, box, w, x, z + v, s, top, down, back, broken, np.random.default_rng(i * 7 + s + 1), 1)
    def fits(t, back):
        q = shape(t, back)
        if q is None: return None
        F, B, end = q; i, s = t[:2]; n, u, v, b = yard[i]; wall = (b[2] + u if s > 0 else b[0] + u); front = b[3] + v
        if t[3] < 0:                         # before the house: what is fenced is as wide as the house at most, and a path may lead out of it
            m = P.a[P.rect(B[0], front + 3.2, B[2], B[3])]
            if m.size == 0 or m.mean() > 0.35 or B[2] - B[0] < 4.5 or abs(end[0] - (b[0] + u if s > 0 else b[2] + u)) < 0 or B[2] - B[0] > b[2] - b[0] + 3: return None
            for q_, x, z in F:
                g = box(G[q_]); w, h = (g[2] - g[0]) / 2, (g[3] - g[1]) / 2; z0 = max(z - h, front + 0.8)
                if z0 < z + h and P.a[P.rect(x - w, z0, x + w, z + h)].any(): return None
            return (B[0], front + 3.2, B[2], B[3])
        if math.hypot(end[0] - wall, max(0, end[1] - front)) < 3.4 and end[1] - front < 3.4: return None      # one must be able to go in
        if (end[0] - wall) * s < 0.5: return None
        a = (max(B[0], wall + 0.6) if s > 0 else B[0], B[1], B[2] if s > 0 else min(B[2], wall - 0.6), B[3])
        m = P.a[P.rect(*a)]
        if m.size == 0 or m.mean() > 0.015: return None
        for q_, x, z in F:
            g = box(G[q_]); w, h = (g[2] - g[0]) / 2, (g[3] - g[1]) / 2; c = P.a[P.rect(x - w, z - h, x + w, z + h)].copy()
            if q_ == F[0][0] and (x, z) == F[0][1:]: continue
            if c.any(): return None
        return a
    while len(done) < limit:
        best = None
        for t in tries:
            if (t[0], t[1]) in done: continue
            for back in (range(t[3] + 1) if t[3] >= 0 else (1, 2)):
                q = shape(t, back)
                if q is None: continue
                g = gain(q[1], d) / ((q[1][2] - q[1][0]) * (q[1][3] - q[1][1]) + 30) ** 0.25
                if g < 12 or best and g <= best[0]: continue
                a = fits(t, back)
                if a: best = (g, t, back, a)
        if not best: break
        _, t, back, a = best; F, B, end = shape(t, back, r.random() < 0.6); done.add((t[0], t[1])); out += F
        for q_, x, z in F: g = box(G[q_]); w, h = (g[2] - g[0]) / 2, (g[3] - g[1]) / 2; P.a[P.rect(x - w - 0.1, z - h - 0.1, x + w + 0.1, z + h + 0.1)] = True; have[P.rect(x - w, z - h, x + w, z + h)] = True
        if t[3] < 0:                         # the bed lies beside the path that runs through
            c = ~P.a[P.rect(a[0] + 0.6, a[1], a[2] - 0.6, a[3] - 0.7)].any(0); run = max(((sum(1 for _ in g), k) for k, g in runs(c)), default=(0, 0)); x0 = a[0] + 0.6 + run[1] / 2; a = (x0 - 0.5, a[1], x0 + run[0] / 2 + 0.3, a[3])
            if run[0] < 6: bare.append(a if run[0] > 2 else best[3]); P.a[P.rect(*a)] = True; have |= P.a & near_; d = bald(); continue
        w, h = a[2] - a[0], a[3] - a[1]; mx, mz = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2; kind = r.random(); room = (w - 1.6, h - 1.8); s = t[1]
        if kind < 0.62 and room[0] > 3 and room[1] > 3:      # a bed: greens in rows, a tub or a basket beside it
            beds.append((('채소밭 1', '채소밭 2')[len(beds) % 2], mx, mz + 0.1, float(r.normal(0, 7)), (min(room[0], 10.5), min(room[1], 7.6)))); have[P.rect(mx - 1, mz - 1, mx + 1, mz + 1)] = True
            for k in ('바구니', '물통과 두레박'): some(k, lambda A, C: (mx - s * (w / 2 - 1.2), a[1] + 1.3 + C))
        elif kind < 0.86 or w < 6:
            bare.append(a)
            for k, m in zip(r.permutation(['장작터', '통 셋', '상자 무리', '수레', '물통과 두레박', '빨랫줄']), range(3)):
                for _ in range(6):
                    f, q = r.random(), r.random()
                    if some(str(k), (lambda A, C: (a[2] - A / 2 - 0.5, a[1] + C + 0.6 + (h - C - 1.4) * q)) if s > 0 and f < 0.6 else (lambda A, C: (a[0] + A / 2 + 0.5, a[1] + C + 0.6 + (h - C - 1.4) * q)) if f < 0.6 else (lambda A, C: (a[0] + A / 2 + 0.5 + (w - A - 1) * q, a[1] + C + 0.6))): break
        else:
            trees.append((mx + s * w * 0.12, a[1] + h * 0.42)); have[P.rect(mx - 1, mz - 1, mx + 1, mz + 1)] = True; bushes.append((mx + s * (w / 2 - 1.3), a[1] + 1.8)); beds.append(('벤 밀밭', mx, mz, float(r.normal(0, 5)), (min(w - 1, 9), min(h - 1.2, 6)))) if r.random() < 0.5 else bare.append(a)
        P.a[P.rect(*a)] = True; have |= P.a & near_; d = bald()
    return out, beds, bare, trees, bushes, have


def clumps(G, P, have, inside, fronts, wall, r, some, tall=12.0):
    """where grass is still bare: a tree with bushes and a log pile or a stool in its shade, else bushes. No tree before a door. Returns trees, bushes"""
    trees, bushes = [], []
    for turn in range(90):
        d = np.where(inside, away(have), 0) / 2; free = away(P.a) / 2
        if d.max() < tall: break
        j, i = np.unravel_index(d.argmax(), d.shape); x, z = (i + 0.5) / 2 - P.R, (j + 0.5) / 2 - P.R; c = None
        for q in range(60):                  # the nearest free spot to the middle of the bare ground
            a, m = q * 2.4, 0.42 * q ** 0.9; u, w = x + m * math.cos(a), z + m * math.sin(a); e = (int((w + P.R) * 2), int((u + P.R) * 2))
            if free[e] > 1.7 and inside[e]: c = (u, w); break
        if c is None: have[max(0, j - 6):j + 7, max(0, i - 6):i + 7] = True; continue      # a road or a square lies there: nothing stands on it
        u, w = c; dark = any(abs(u - a) < 7.5 and -1 < w - b < 15 for a, b in fronts); edge = min(math.hypot(u - a, w - b) for a, b in wall) < 8.5; e = (int((w + P.R) * 2), int((u + P.R) * 2))
        if not dark and not edge and all(math.hypot(u - a, w - b) > 17 for a, b in trees): trees.append((u, w)); P.disc(u, w, 1.4); L = [(2.6, 0.5), (2.2, 2.6)]
        else: bushes.append((u, w)); P.disc(u, w, 1.2); L = [(2.3, 0.7)]
        for m, a in L:
            a += r.random(); f = (u + m * math.cos(a), w + m * math.sin(a) * 0.9); e = (int((f[1] + P.R) * 2), int((f[0] + P.R) * 2))
            if not P.a[e]: bushes.append(f)
        for k in r.permutation(['장작터', '걸상', '통 하나', '상자 하나', '부서진 통'])[:2]: some(str(k), lambda A, C: (u - 2.6 + 5.2 * r.random(), w + 2.0 + C))
        have[max(0, int((w + P.R) * 2) - 2):int((w + P.R) * 2) + 3, max(0, int((u + P.R) * 2) - 2):int((u + P.R) * 2) + 3] = True
    return trees, bushes
