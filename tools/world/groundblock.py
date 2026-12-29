# What stands in the way on the wide ground (GROUND.md, "막는 자리"): cliffs, water and the feet of things -> the game's half-metre cells (d_*.png). The same names and the
# same rules as tools/world/dungeon.py: a cell is shut when 막는 몫 (0.4) of it is covered, a thing too slight for that shuts the cell it fills most, and ground nobody can walk to is shut.
import math
import numpy as np

F, RISE = 4, 1 / math.tan(0.5)               # fine squares to a cell's side; how many metres further up the ground the top of a cliff a metre high shows (the slant of the pictures: 0.5)
FLOOR, ROCK, WATER = 16, 3, 7                # d_*.png, blue: what the ground is


class Cells:
    """w x h metres from at = (x, z): shut (bool) and mat, two cells to a metre"""
    def __init__(s, w, h, at):
        s.w, s.h, s.at = w, h, at; s.shut = np.zeros((h * 2, w * 2), bool); s.mat = np.full((h * 2, w * 2), FLOOR, np.uint8); s.face = np.zeros((h * 2, w * 2), bool)

    def box(s, pts, m=0):                    # the cells a set of points reaches, as a slice, and their fine squares' places
        p = np.asarray(pts, float); a = np.floor((p.min(0) - m - s.at) * 2).astype(int).clip(0); b = np.ceil((p.max(0) + m - s.at) * 2).astype(int); b = np.minimum(b, [s.w * 2, s.h * 2])
        if (b <= a).any(): return None, None, None
        x = (np.arange((b[0] - a[0]) * F) + 0.5) / F / 2 + a[0] / 2 + s.at[0]; z = (np.arange((b[1] - a[1]) * F) + 0.5) / F / 2 + a[1] / 2 + s.at[1]; return np.s_[a[1]:b[1], a[0]:b[0]], x[None], z[:, None]

    def stamp(s, sl, fine, mat, share=0.4, slight=False):
        h, w = fine.shape; c = fine.reshape(h // F, F, w // F, F).mean((1, 3)); k = c >= share
        if slight and c.any() and not (s.shut[sl] & (c > 0)).any() and not k.any(): k[np.unravel_index(c.argmax(), c.shape)] = True
        s.shut[sl] |= k
        if mat: s.mat[sl][k] = mat
        return k

    def poly(s, P, mat=0, slight=True):
        sl, x, z = s.box(P)
        q = np.asarray(P, float); a = abs(np.dot(q[:, 0], np.roll(q[:, 1], 1)) - np.dot(q[:, 1], np.roll(q[:, 0], 1))) / 2; m = max(np.hypot(*(q - p).T).max() for p in q)
        if sl: s.stamp(sl, inside(P, x, z), mat, share=0.12 if a < 0.45 * m else 0.4, slight=slight)      # a thin thing, a fence say, never fills a cell, and must still shut it

    def cliff(s, o, edge=1.0):               # "점": its foot, "윗줄": the edge above on the plan (none: right over the foot), "높이": one for all or one a point. Shut: all of the face as it shows, and a strip along both lines
        a = np.asarray(o['점'], float); b = np.asarray(o.get('윗줄', o['점']), float); H = np.broadcast_to(np.asarray(o['높이'], float), len(b)); t = b - np.c_[H * 0, H * RISE]
        sl, x, z = s.box(np.vstack([a, t]), edge + 1)
        if not sl: return
        f = inside(np.vstack([a, t[::-1]]), x, z); n = 0 if len(a) != len(t) else len(a) - 1
        for i in range(n): f |= inside([a[i], a[i + 1], t[i + 1], t[i]], x, z)              # a line that doubles back: piece by piece as well
        f |= near(a, x, z, 0.4) | near(t, x, z, edge); s.face[sl] |= s.stamp(sl, f, ROCK)

    def water(s, o):                         # "점": the water's edge all round, "기슭": metres from there to half a metre of depth
        sl, x, z = s.box(o['점'])
        if sl: P = o['점'] + [o['점'][0]]; s.stamp(sl, inside(o['점'], x, z) & ~near(np.asarray(P, float), x, z, o.get('기슭', 1.5)), WATER)

    def open(s, o):                          # "건널 곳": a bridge, a ford, a way up
        sl, x, z = s.box(o['점'], o['폭'] / 2)
        if sl: h, w = z.size, x.size; k = near(np.asarray(o['점'], float), x, z, o['폭'] / 2).reshape(h // F, F, w // F, F).mean((1, 3)) > 0.5; s.shut[sl] &= ~k; s.mat[sl][k] = FLOOR

    def pave(s, o):                          # "길"
        for a, b in zip(o['점'], o['점'][1:]):
            sl, x, z = s.box([a, b], o.get('폭', 4) / 2)
            if sl: s.road[sl] |= near(np.asarray([a, b], float), x[:, 1::2], z[1::2], o.get('폭', 4) / 2).reshape(z.size // F, F // 2, x.size // F, F // 2).mean((1, 3)) > 0.5

    def picture(s, a, mat):                  # a grey picture, a point a metre (the edge points shared): shut where it is more than half
        q = np.clip(np.arange(s.w * 2) / 2 + 0.25, 0, a.shape[1] - 1.001); r = np.clip(np.arange(s.h * 2) / 2 + 0.25, 0, a.shape[0] - 1.001); i, j = q.astype(int), r.astype(int); fx, fz = (q - i)[None], (r - j)[:, None]
        k = (a[j][:, i] * (1 - fx) + a[j][:, i + 1] * fx) * (1 - fz) + (a[j + 1][:, i] * (1 - fx) + a[j + 1][:, i + 1] * fx) * fz > 0.5; s.shut |= k; s.mat[k] = mat; return k

    def close(s, start):                     # what the game's own way-finding cannot lead one to from there is shut as well (dungeon.py), but for land that reaches this region's edge: the way in may be the neighbour's. Returns the walkable cells, the lost ones and that land
        op = np.pad(~s.shut, 1, mode='edge'); nav = op & np.roll(op, 1, 0) & np.roll(op, -1, 0) & np.roll(op, 1, 1) & np.roll(op, -1, 1); nav[[0, -1]] = False; nav[:, [0, -1]] = False; L = label(nav); go = set()
        for p in start if isinstance(start[0], (list, tuple)) else [start]:      # more than one: an isle one comes to by boat
            j, i = int((p[1] - s.at[1]) * 2) + 1, int((p[0] - s.at[0]) * 2) + 1
            if not L[j, i]: raise SystemExit(f'서는 자리 {p}가 막혀 있습니다')
            go.add(int(L[j, i]))
        def reach(n): return ((n | np.roll(n, 1, 0) | np.roll(n, -1, 0) | np.roll(n, 1, 1) | np.roll(n, -1, 1)) & op)[1:-1, 1:-1]
        seen = reach(np.isin(L, list(go))); rim = np.unique(np.concatenate([L[1], L[-2], L[:, 1], L[:, -2]])); side = reach(np.isin(L, rim[rim > 0])) & ~seen; lost = ~s.shut & ~seen & ~side; s.shut |= lost; s.mat[lost] = ROCK; return seen, lost, side


def inside(P, x, z):
    c = np.zeros((z.size, x.size), bool); P = [tuple(p) for p in P]
    for (ax, az), (bx, bz) in zip(P, P[1:] + P[:1]):
        if az != bz: c ^= ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az) + ax)
    return c


def near(P, x, z, r):
    c = np.zeros((z.size, x.size), bool); xv, zv = x.ravel(), z.ravel()
    for (ax, az), (bx, bz) in zip(P[:-1], P[1:]):
        i0, i1 = np.searchsorted(xv, [min(ax, bx) - r, max(ax, bx) + r]); j0, j1 = np.searchsorted(zv, [min(az, bz) - r, max(az, bz) + r])
        if i1 <= i0 or j1 <= j0: continue
        X, Z = xv[None, i0:i1], zv[j0:j1, None]; t = np.clip(((X - ax) * (bx - ax) + (Z - az) * (bz - az)) / max(1e-9, (bx - ax) ** 2 + (bz - az) ** 2), 0, 1); c[j0:j1, i0:i1] |= (X - ax - t * (bx - ax)) ** 2 + (Z - az - t * (bz - az)) ** 2 <= r * r
    return c


def label(on):                               # numbers the pieces that hang together (side by side), run by run
    h, w = on.shape; d = np.diff(np.pad(on, ((0, 0), (1, 1))).astype(np.int8), axis=1); ry, ra = np.nonzero(d == 1); rb = np.nonzero(d == -1)[1]; n = len(ry); up = list(range(n)); st = np.searchsorted(ry, np.arange(h + 1))

    def f(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    A, B = ra.tolist(), rb.tolist()
    for y in range(1, h):
        i, j, ie, je = st[y - 1], st[y], st[y], st[y + 1]
        while i < ie and j < je:
            if A[i] < B[j] and A[j] < B[i]:
                p, q = f(i), f(j)
                if p != q: up[max(p, q)] = min(p, q)
            if B[i] < B[j]: i += 1
            else: j += 1
    r = np.array([f(a) for a in range(n)] or [0]) + 1; L = np.zeros((h, w + 1), np.int64)
    if n: np.add.at(L, (ry, ra), r); np.add.at(L, (ry, rb), -r)
    return L.cumsum(1)[:, :w]


def body(shut):                              # the corners a hero (0.3 m) can stand on: all four cells round it open (tools/mapcheck: walk)
    o = np.pad(~shut, 1); return o[:-1, :-1] & o[1:, :-1] & o[:-1, 1:] & o[1:, 1:]


def way(on, a, b):                           # the shortest way from a to b over the open corners
    from collections import deque
    h, w = on.shape; fr = np.full(h * w, -1, np.int64); o = on.ravel(); s0, t = a[1] * w + a[0], b[1] * w + b[0]; fr[s0] = s0; q = deque([s0])
    while q:
        c = q.popleft()
        if c == t: break
        for d in (1, -1, w, -w):
            v = c + d
            if 0 <= v < h * w and o[v] and fr[v] < 0 and (abs(d) > 1 or v // w == c // w): fr[v] = c; q.append(v)
    L = [t]
    while L[-1] != s0: L.append(int(fr[L[-1]]))
    return [(c % w, c // w) for c in L]


def check(s, G):
    """what tools/mapcheck cannot know, for only the plan says it: a way over a cliff that is not a way up, and roads and clearings with something in them. [(name, x, z, words)]"""
    out = []; V = body(s.shut); X = lambda i, j: (round(float(i / 2 + s.at[0]), 1), round(float(j / 2 + s.at[1]), 1))
    shutup = V.copy(); H, W = V.shape
    for o in G.get('건널 곳', []):
        for a, b in zip(o['점'], o['점'][1:]):
            r = o['폭'] / 2 + 1; i0, i1 = [int((v - s.at[0]) * 2) for v in (min(a[0], b[0]) - r, max(a[0], b[0]) + r)]; j0, j1 = [int((v - s.at[1]) * 2) for v in (min(a[1], b[1]) - r, max(a[1], b[1]) + r)]
            sl = np.s_[max(0, j0):max(0, j1), max(0, i0):max(0, i1)]; q = shutup[sl]
            if q.size: q &= ~near(np.array([a, b], float), np.arange(q.shape[1])[None] / 2 + max(0, i0) / 2 + s.at[0], np.arange(q.shape[0])[:, None] / 2 + max(0, j0) / 2 + s.at[1], r)
    for n, o in enumerate(G.get('벼랑', [])):
        if '높이' not in o: continue
        a = np.asarray(o['점'], float); b = np.asarray(o.get('윗줄', o['점']), float); hs = np.broadcast_to(np.asarray(o['높이'], float), len(b)); t = b - np.c_[hs * 0, hs * RISE]; e = 15
        lo = ((np.vstack([a, t]).min(0) - e - s.at) * 2).astype(int).clip(0); hi = ((np.vstack([a, t]).max(0) + e - s.at) * 2).astype(int); L = label(shutup[lo[1]:hi[1], lo[0]:hi[0]]); up, dn = {}, {}
        for D, P, sg in ((dn, a, 2.0), (up, t, -2.5)):                     # who stands below the foot, and who above the edge
            for (px, pz), (qx, qz) in zip(P, P[1:]):
                for k in np.linspace(0, 1, max(2, int(math.hypot(qx - px, qz - pz)))):
                    i, j = int(round((px + k * (qx - px) - s.at[0]) * 2)) - lo[0], int(round((pz + k * (qz - pz) + sg - s.at[1]) * 2)) - lo[1]
                    if 0 <= i < L.shape[1] and 0 <= j < L.shape[0] and L[j, i]: D.setdefault(int(L[j, i]), (i + lo[0], j + lo[1]))
        for k in set(up) & set(dn):
            w = way(L == k, (dn[k][0] - lo[0], dn[k][1] - lo[1]), (up[k][0] - lo[0], up[k][1] - lo[1])); q = np.array([X(i + lo[0], j + lo[1]) for i, j in w])
            d = np.abs(q[:, None] - (np.vstack([np.linspace(p_, q_, 40) for p_, q_ in zip(a, a[1:])]))[None]); m = q[np.hypot(d[..., 0], d[..., 1]).min(1).argmin()]      # where the way crosses the foot of the cliff, or goes round its end
            out.append(('벼랑 위로 새는 길', float(m[0]), float(m[1]), f'벼랑 {n + 1}번을 여기서 걸어 오를 수 있습니다. 오르는 곳이면 "건널 곳"에 적으세요'))
    for n, o in enumerate(G.get('길', [])):        # a road is walked down its middle, 1.5 m wide
        P = np.asarray(o['점'], float); bad = []; run = 0
        for (px, pz), (qx, qz) in zip(P, P[1:]):
            m = math.hypot(qx - px, qz - pz); u, v = (-(qz - pz) / max(m, 1e-9), (qx - px) / max(m, 1e-9))
            for k in np.linspace(0, 1, max(2, int(m * 2))):
                x, z = px + k * (qx - px), pz + k * (qz - pz); r = [(int((x + u * w - s.at[0]) * 2), int((z + v * w - s.at[1]) * 2)) for w in (-0.75, -0.25, 0.25, 0.75)]
                if any(0 <= j < H - 1 and 0 <= i < W - 1 and s.shut[j, i] for i, j in r):
                    if not run: bad.append([float(x), float(z), 0])
                    bad[-1][2] += 0.5; run = 1
                else: run = 0
        out += [('길이 막힘', round(x, 1), round(z, 1), f'길 {n + 1}번: 여기부터 {l:.0f} m') for x, z, l in bad]
    for n, o in enumerate(G.get('빈터', [])):
        r = o['반지름'] * 0.7; i, j = np.meshgrid(np.arange(max(0, int((o['x'] - r - s.at[0]) * 2)), min(W - 1, int((o['x'] + r - s.at[0]) * 2))), np.arange(max(0, int((o['z'] - r - s.at[1]) * 2)), min(H - 1, int((o['z'] + r - s.at[1]) * 2))))
        k = s.shut[j, i] & (np.hypot(i / 2 + 0.25 + s.at[0] - o['x'], j / 2 + 0.25 + s.at[1] - o['z']) < r)
        if k.any(): out.append(('빈터가 막힘', o['x'], o['z'], f'빈터 {n + 1}번: {k.sum() / 4:.1f} m2가 막혀 있습니다'))
    return out
