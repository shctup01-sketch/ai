# A village set up from baked houses (GROUND.md, "마을"): houses, yard things, the wall and its gates become things of the game on pages of their own at the end of props.json.
# island.py calls it. The bundles stay as they were handed over; what is known only here (where a door is, which house may stand where) is in HOUSE.
import itertools, json, math, os
import numpy as np
from PIL import Image, ImageFilter
import groundblock, groundplan

SP = math.sin(0.5); K = 40.84; ID = 'harben'
TURNED, THINGS, WHEAT = '하르벤 집 다섯 둘째 방향 1', ('하르벤 마을 물건 2', '하르벤 마을 물건 3', '하르벤 마당 물건 1', '하르벤 훈련장 2', '하르벤 묘지 1'), '하르벤 밀밭 2'
SETS = ('하르벤 집과 마당 1', '하르벤 대장간 1', '하르벤 여느 집 셋 2', '하르벤 신전 2', '하르벤 여관 1', '하르벤 촌장 집 1', '하르벤 석상과 우물 1', '하르벤 망루 1')
HOUSE = {'집1': dict(door=(-7.4, 0.4)), '집2': dict(door=(4.9, 0.6)), '집3': dict(door=(-12.4, 0.8)), '집5': dict(door=(-0.4, -3.4)), '집4': dict(door=(13.6, 1.2), tall=1), '대장간': dict(door=(1.0, 1.4), d=0.5, fl=0.16, wide=[7, 255, 156, 74, 4.5, 0]),
         '신전': dict(door=(0.0, 5.0), tall=1, own=1), '여관': dict(door=(0.3, 1.4), tall=1, own=1), '촌장집': dict(door=(3.5, 0.9), own=1), '석상': dict(own=1), '망루': dict(own=1),
         '집1b': dict(door=(-2.0, 4.3)), '집2b': dict(door=(-0.7, 4.6)), '집3b': dict(door=(-0.4, 4.0)), '집5b': dict(door=(0.0, 5.4)), '집4b': dict(door=(1.2, 4.6), tall=1)}      # the place before the door, in the bundle's own metres


def crumbs(a):                               # points left over from another piece far off
    c = np.flatnonzero(np.diff(np.r_[0, (a[..., 3] > 0).any(0), 0])); g = []
    for s, e in zip(c[::2], c[1::2]):
        if g and s - g[-1][1] <= 40: g[-1][1] = e
        else: g.append([s, e])
    for s, e in g:
        if e - s < 9 and len(g) > 1: a[:, s:e] = 0
    return a


FEET, LAMPS, DRILL = '하르벤 집 발치 1', '하르벤 문의 불 2', '하르벤 훈련장 2'      # later pictures of the same names: the feet of the houses, two lanterns; and the training ground


def newer(d, *q):                            # a picture of a bundle: the one with better feet if there is one
    f = os.path.join(os.path.dirname(d), FEET, os.path.basename(d), *q); return f if os.path.exists(f) else os.path.join(d, *q)


def shade(d, e, at, turned=None):            # a shade as the game wants it: half the points of what it covers. turned: its new place and size, by name
    e = {**e, **(turned or {})}; s = Image.open(newer(d, '그늘', e['그림'])).convert('RGBA'); w = (max(1, round(e['크기'][0] / 2)), max(1, round(e['크기'][1] / 2)))
    return [np.array(s if s.size == w else s.resize(w, Image.LANCZOS)), *e[at], e['크기']]


def groups(ART):
    """every building and yard thing of the bundles: name -> its strips (picture, corner in points, depth, feet), its shadow and its light"""
    out = {}
    for si, f in enumerate(SETS):
        d = os.path.join(ART, f); D = json.load(open(os.path.join(d, '집 자료.json'), encoding='utf8')); G = {}
        for p in D['조각']:
            if p.get('맨밑'): continue
            n = p['이름'].split('_')[0] + ('' if p['이름'] in HOUSE else f"|{si}|{p.get('묶음') or p['그림']}"); G.setdefault(n, []).append(p)
        for n, L in G.items():
            r = []
            for p in L:
                a = crumbs(np.array(Image.open(newer(d, '조각', p['그림'])).convert('RGBA'))); X, Y = p['왼쪽 위(점)']
                if a[..., 3].any(): r.append(dict(a=a, X=X, Y=Y, x=p['x'], z=p['z'], over=p.get('over'), q=[q for q in p.get('막는자리들') or [p.get('막는자리')] if q]))
            g = dict(r=r, fd=bool(L[0].get('옅어짐')), folder=d)
            for k, m in (('그늘', 'sh'), ('빛', 'gl')):
                e = next((p[k] for p in L if k in p), None)
                if e: g[m] = shade(d, e, '왼쪽 위(점)') if m == 'sh' else [np.array(Image.open(os.path.join(d, k, e['그림'])).convert('RGBA')), *e['왼쪽 위(점)'], e['크기']]
            out[n] = g
    for f, end in ((TURNED, 'b'), *((f, '') for f in THINGS)):      # the newer kind of bundle, each thing round the place it is set down at
        d = os.path.join(ART, f); D = json.load(open(os.path.join(d, '자료.json'), encoding='utf8'))
        TS = {n: {k: q[k] for k in ('밀기', '크기')} for n, q in json.load(open(os.path.join(ART, FEET, '바뀐 그늘.json'), encoding='utf8')).items()} if end else {}
        for o in D['물건']:
            g = dict(r=[dict(a=np.array(Image.open(newer(d, '조각', p['그림'])).convert('RGBA')), X=p['밀기'][0], Y=p['밀기'][1], x=p['x'], z=p['z'], over=None, q=[q for q in p.get('막는자리들') or [p.get('막는자리')] if q]) for p in o['조각']], fd=bool(o.get('옅어짐')), folder=d)
            g['r'] = [p for p in g['r'] if p['a'][..., 3].any()]      # pieces whose old grass was taken away: nothing to draw
            for k, m in (('그늘', 'sh'), ('빛', 'gl')):
                if k in o: e = o[k]; g[m] = shade(d, e, '밀기', TS.get(o['이름'])) if m == 'sh' else [np.array(Image.open(os.path.join(d, k, e['그림'])).convert('RGBA')), *e['밀기'], e['크기']]
            if '맞는 그림' in o: g['hit'] = np.array(Image.open(os.path.join(d, '조각', o['맞는 그림']['그림'])).convert('RGBA'))
            out[o['이름'] + end] = g
    d = os.path.join(ART, WHEAT)            # standing wheat: a row a metre, each in its own turn before or behind who walks in it; nothing blocks
    for o in json.load(open(os.path.join(d, '자료.json'), encoding='utf8'))['물건']:
        for i, p in enumerate(o['조각']): out[f"{o['이름']}|{i:02d}"] = dict(r=[dict(a=np.array(Image.open(os.path.join(d, '조각', p['그림'])).convert('RGBA')), X=p['밀기'][0], Y=p['밀기'][1], x=p['x'], z=p['z'], over=None, q=[])], fd=False, folder=d)
    r = np.random.default_rng(31)            # thin wheat for the edge of a field: a few stalks of a row, in tufts
    for i in range(6):
        g = out[f'밀밭 1|{2 + i:02d}']['r'][0]; a = g['a'].copy(); w = a.shape[1]; x = np.arange(w) / K; m = np.zeros(w)
        for _ in range(4): c, s = r.random() * w / K, 0.18 + 0.3 * r.random(); m = np.maximum(m, np.clip(1.6 - abs(x - c) / s, 0, 1))
        a[..., 3] = (a[..., 3] * m[None]).astype(np.uint8); out[f'성긴 밀 {i}'] = dict(r=[dict(g, a=a, X=-w // 2, Y=g['Y'], x=0, z=g['z'], q=[])], fd=False, folder=d)
    r = np.random.default_rng(33)            # every row of a length of its own, shorter towards the first and the last, and thinning out stalk by stalk: no field is a board
    for f in ('밀밭 1', '밀밭 2'):
        L = sorted(m for m in out if m.startswith(f + '|')); lo = min(out[m]['r'][0]['X'] for m in L); hi = max(out[m]['r'][0]['X'] + out[m]['r'][0]['a'].shape[1] for m in L); sw = [0.0, 0.0]
        for i, m in enumerate(L):
            p = out[m]['r'][0]; a = p['a'] = p['a'].copy(); x = (np.arange(a.shape[1]) + p['X']) / K; e = abs(2 * (i + 0.5) / len(L) - 1) ** 2.4; grain = np.interp(x, np.arange(lo / K - 1, hi / K + 2, 0.32), r.random(int((hi - lo) / K / 0.32) + 12)[:len(np.arange(lo / K - 1, hi / K + 2, 0.32))]); keep = np.ones_like(x)
            for s in (0, 1): sw[s] = 0.45 * sw[s] + r.uniform(0, 2.3); cut = 0.2 + sw[s] * 0.8 + 3.0 * e; d = (x - lo / K if s == 0 else hi / K - x) - cut; keep *= np.clip((d / 1.5 + 0.5 - grain) * 5 + 0.5, 0, 1)
            on = np.r_[0, (keep > 0.5).astype(int), 0]; e0, e1 = np.flatnonzero(np.diff(on) == 1), np.flatnonzero(np.diff(on) == -1); keep[:] = 0
            for u, v in zip(e0, e1):
                if v - u > 0.45 * K: keep[u:v] = 1      # no single stalk cut in half
            h = a.shape[0]; wob = np.interp(np.arange(h), np.arange(0, h + 9, 5), r.uniform(-5, 5, (h + 9 + 4) // 5)) - (np.linspace(1, 0, h) ** 2) * 3; m2 = np.stack([keep[np.clip(np.arange(keep.size) + int(round(q)), 0, keep.size - 1)] for q in wob]); m2 = np.minimum(m2, np.stack([keep[np.clip(np.arange(keep.size) - int(round(q)), 0, keep.size - 1)] for q in wob])); a[..., 3] = (a[..., 3] * m2).astype(np.uint8)
            if not a[..., 3].any(): del out[m]      # nothing left of an outermost row
    return out


def joined(r):                               # one picture of the strips; along a cut each has part of a point, and together they make a whole one
    X, Y = min(p['X'] for p in r), min(p['Y'] for p in r); w, h = max(p['X'] + p['a'].shape[1] for p in r) - X, max(p['Y'] + p['a'].shape[0] for p in r) - Y; C, A = np.zeros((h, w, 3)), np.zeros((h, w))
    for p in sorted(r, key=lambda p: (bool(p.get('over')), p['z'])):
        v = np.s_[p['Y'] - Y:p['Y'] - Y + p['a'].shape[0], p['X'] - X:p['X'] - X + p['a'].shape[1]]; k = p['a'][..., 3] / 255; was = np.minimum(A[v], 1 - k); C[v] = C[v] * was[..., None] + p['a'][..., :3] * k[..., None]; A[v] = was + k; C[v] /= np.maximum(A[v], 1e-6)[..., None]
    a = (np.dstack([C, A * 255]) + 0.5).clip(0, 255).astype(np.uint8); ys, xs = np.nonzero(a[..., 3]); t, l = ys.min(), xs.min(); return a[t:ys.max() + 1, l:xs.max() + 1], X + int(l), Y + int(t)


def box(g): F = [v for p in g['r'] for q in p['q'] for v in q]; return (min(v[0] for v in F), min(v[1] for v in F), max(v[0] for v in F), max(v[1] for v in F)) if F else None


class Plot:                                  # half a metre a cell round the middle of the village
    def __init__(o, R=160): o.R = R; o.n = R * 4; o.a = np.zeros((o.n, o.n), bool); o.z, o.x = (np.mgrid[0:o.n, 0:o.n] + 0.5) / 2 - R
    def disc(o, x, z, r): o.a |= np.hypot(o.x - x, o.z - z) < r
    def rect(o, a, b, c, d): return np.s_[max(0, int((b + o.R) * 2)):max(0, int((d + o.R) * 2) + 1), max(0, int((a + o.R) * 2)):max(0, int((c + o.R) * 2) + 1)]
    def road(o, P, r):
        for a, b in zip(P, P[1:]):
            d = np.subtract(b, a); t = np.clip(((o.x - a[0]) * d[0] + (o.z - a[1]) * d[1]) / max(1e-6, d @ d), 0, 1); o.a |= np.hypot(o.x - a[0] - t * d[0], o.z - a[1] - t * d[1]) < r


def by_name(V): o = {}; [o.setdefault(a['이름'], []).append(a['자리']) for a in V['자리']]; return o


FIELD = {'밀밭 1': (16, 13), '밀밭 2': (13, 11), '벤 밀밭': (13, 9), '채소밭 1': (11, 8), '채소밭 2': (9, 8)}
sized = lambda f: f[4] if len(f) > 4 else FIELD[f[0]]      # a field: [picture, x, z, turn, (width, depth)]


def ring_stones(J):
    """the floor of the training ground: the earth as it was set out, but the line of the duelling ground is told by little heaps of stones with gaps between, off the line by a hand or two, and by a stake at each corner: two rows of stones looked ruled"""
    r = np.random.default_rng(8); q = [(x, -z) for x, z in J['대련장']['네 모서리']]; x0, x1 = min(a for a, _ in q), max(a for a, _ in q); z0, z1 = min(b for _, b in q), max(b for _, b in q); out = []
    for o in J['바닥 그림']:
        n, (x, z) = o['이름'], o['자리']; z = -z
        if n.startswith('테두리 돌') or n == '넘어진 말뚝': continue
        if n.startswith('대련장 땅') and (x < x0 + 5 or x > x1 - 5) and (z < z0 + 3.5 or z > z1 - 3.5): x += 2.6 if x < x0 + 5 else -2.6; z += 1.3 if z < z0 + 3.5 else -1.3      # no square corners
        out.append((n, x, z))
    stone = lambda: f'테두리 돌 {int(r.integers(1, 5))}'
    for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)): out += [('테두리 돌 3', x, z), ('넘어진 말뚝', x + 0.9 * (1 if x == x0 else -1), z + 0.35), (stone(), x - 0.6 + 1.2 * r.random(), z + 0.9 * r.random())]
    for side, (a, b, z) in enumerate(((x0, x1, z0), (x0, x1, z1), (z0, z1, x0), (z0, z1, x1))):
        t = a + r.uniform(3.5, 9); way = -1 if side in (0, 2) else 1
        while t < b - 3:                     # one stone here, a slumped heap there, some a good step outside the line, never two alike side by side
            off = way * r.uniform(-0.2, 1.7); m = int(r.choice((1, 2, 3, 6), p=(0.36, 0.24, 0.2, 0.2))); s = 0.22 + 0.13 * m
            for _ in range(m): u, v = t + r.normal(0, 1.5 * s), z + off + r.normal(0, s); out.append((stone(), u, v) if side < 2 else (stone(), v, u))
            t += r.uniform(3.2, 6) if m < 3 else r.uniform(6.5, 12)
    return out


def feet(solid, ways):
    """trodden paths from the doors to the nearest road, round what stands in between, in steps of half a metre; not dead straight. Worked out once from the roads outward, so paths that go the same way join. Returns path(x, z)"""
    import heapq
    g = np.full(solid.a.shape, np.inf); goal = Plot(solid.R); n = solid.n; back = {}
    for p, hw in ways: goal.road(p, max(0.6, hw - 1.5))
    r = np.kron(np.random.default_rng(3).random((n // 8 + 1, n // 8 + 1)), np.ones((8, 8)))[:n, :n] * 0.8 + 0.6; R = r.tolist(); S = solid.a.tolist(); D = np.where(goal.a, 0, np.inf).tolist(); Q = [(0.0, int(a), int(b)) for a, b in np.argwhere(goal.a)]
    while Q:
        d, j, i = heapq.heappop(Q)
        if d > D[j][i] or d > 90: continue
        for a, b, w in ((0, 1, 1), (0, -1, 1), (1, 0, 1), (-1, 0, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)):
            u, v = j + a, i + b
            if 0 <= u < n and 0 <= v < n and not S[u][v] and d + w * R[j][i] < D[u][v]: D[u][v] = d + w * R[j][i]; back[(u, v)] = (j, i); heapq.heappush(Q, (D[u][v], u, v))
    def path(x, z):
        c = (int((z + solid.R) * 2), int((x + solid.R) * 2)); q = [c]
        if D[c[0]][c[1]] == math.inf: return None
        while q[-1] in back: q.append(back[q[-1]])
        q = [((i + 0.5) / 2 - solid.R, (j + 0.5) / 2 - solid.R) for j, i in q]; q = q[::5] + [q[-1]]; return [tuple(sum(p[m] for p in q[k - 1:k + 2]) / 3 for m in (0, 1)) if 0 < k < len(q) - 1 else q[k] for k in range(len(q))]
    return path


def masks(G):
    """every house as the screen shows it, small: what covers what (16 points of the picture to one; the lower half is where its door is)"""
    M = {}
    for n in HOUSE:
        a, X, Y = joined(G[n]['r']); q = 16; h, w = (a.shape[0] + q - 1) // q, (a.shape[1] + q - 1) // q; p = np.zeros((h * q, w * q)); p[:a.shape[0], :a.shape[1]] = a[..., 3] > 120; M[n] = (p.reshape(h, q, w, q).mean((1, 3)) > 0.5, X / q, Y / q)
    return M


def covered(M, n, u, v, others, up=0):       # how much of the lower half of a house those before it hide; others: [(group, x, z)]; up: 0.4 m a step, how much higher they are taken to be
    m, X, Y = M[n]; low = m.copy(); low[:m.shape[0] // 2] = False; hid = np.zeros_like(low); x0, y0 = round(X + u * K / 16), round(Y + v * K * SP / 16)
    for k, a, b in others:
        if b + (box_of[k][3] if k in box_of else 0) <= v + box_of[n][3]: continue
        p, X2, Y2 = M[k]; i, j = round(X2 + a * K / 16) - x0, round(Y2 + b * K * SP / 16) - y0
        if up: p = np.pad(p, ((up, 0), (0, 0))); p = np.logical_or.reduce([np.roll(p, -k, 0) for k in range(up + 1)]); j -= up
        i0, i1, j0, j1 = max(0, i), min(low.shape[1], i + p.shape[1]), max(0, j), min(low.shape[0], j + p.shape[0])
        if i0 < i1 and j0 < j1: hid[j0:j1, i0:i1] |= p[j0 - j:j1 - j, i0 - i:i1 - i]
    return float((hid & low).sum() / max(1, low.sum()))


box_of = {}


def arrange(H, V, G, roads, c, wall, fix=(), seed=11):
    """who stands where, in metres from the middle (z southward), by the plan of the village (island/harben.json): [(group, x, z)] with x, z what is added to the bundle's own places. Houses stand in rows of one to three along the roads, their fronts nearly in line; which house stands where is tried out many times over:
    none beside its like (26 m, whichever way it is turned), no picture twice on a screen, no front hidden, none on a road, a square, a trader or a field. Then a yard for each, its things chosen anew every time.
    Returns them, the rows no house could be found for, the doors, and the paths from each door to the nearest road"""
    r = np.random.default_rng(seed); P = Plot(); out = []; W = [[(x - c[0], z - c[1]) for x, z in o['점']] for o in roads]; near = [(q, o['폭'] / 2) for q, o in zip(W, roads) if min(math.hypot(*p) for p in q) < 150]
    for n in HOUSE: box_of[n] = box(G[n])
    for q, hw in near: P.road(q, hw + 1.2)
    for a in V['광장']: P.disc(a['p'][0], -a['p'][1], a['r'] * 0.86)
    people = [p for L in H['사람'].values() for p in L] + [[p[0], -p[1]] for n in ('시작 자리', '부활 자리') for p in by_name(V)[n]]
    for x, z in people: P.disc(x, z + 1.2, 3)      # three metres before everyone stay open
    for x, z in H['큰나무'] + H['화톳불']: P.disc(x, z, 1.6)
    for _, x, z in H['물건']: P.disc(x, z, 2.6)
    for n, x, z, *q_ in H['밭']: s = sized((n, x, z, *q_)); P.a[P.rect(x - s[0] / 2, z - s[1] / 2, x + s[0] / 2, z + s[1] / 2)] = True
    a, b, d, e = H['훈련장']; P.a[P.rect(a - 1.5, b - 1.5, d + 1.5, e + 1.5)] = True
    for x, z in H['훈련장 드나드는 곳']: P.disc(x, z, 4.5)
    J = json.load(open(os.path.join(os.path.dirname(G['허수아비_가']['folder']), DRILL, '놓는 자리.json'), encoding='utf8')); own_ = [(o['이름'], o['자리'][0], -o['자리'][1]) for o in J['물건']]      # the training ground as it was set out; its straw men are not things of the land but stand in the town's data: they are struck
    H['대련장'] = [[x, -z] for x, z in J['대련장']['네 모서리']]; H['허수아비'] = [[x, z, n[-1]] for n, x, z in own_ if n.startswith('허수아비')]; H['훈련장 바닥'] = ring_stones(J)
    q = H['묘지']['둘레']; P.a[P.rect(*q)] = True; out += [o for o in own_ if not o[0].startswith('허수아비')] + [tuple(o) for o in H['묘지']['물건']]
    for n, u, v in fix: b = box(G[n]); P.a[P.rect(b[0] + u - 1.5, b[1] + v - 1.5, b[2] + u + 1.5, b[3] + v + 1.5)] = True; out.append((n, u, v))
    for x, z in wall: P.disc(x, z, 5)
    M = masks(G); stand = []; yard = []; KEEP = [(n, x - HOUSE[n]['door'][0], z - HOUSE[n]['door'][1]) for n, (x, z) in H['이름난 집'].items()]
    for (n, u, v), (x, z) in zip(KEEP, H['이름난 집'].values()):
        b = box_of[n]; hit = P.a[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v)].mean()
        if hit > 0.01: print(f'이름난 집 {n}: 길이나 사람과 겹침 {hit:.0%}')
        P.a[P.rect(b[0] + u - 3, b[1] + v - 1, b[2] + u + 3, b[3] + v + 1)] = True; P.a[P.rect(x - 7, z, x + 7, z + 10)] = True; out.append((n, u, v)); stand.append((n, x, z)); yard.append((n, u, v, b))
    kindz = [k for k in HOUSE if k[:2] in ('집1', '집2', '집3', '집4', '집5')]; slots = [(i, j) for i, o in enumerate(H['줄']) for j in range(o['수'])]
    pick = {s: kindz[int(r.integers(len(kindz)))] for s in slots}; gap = {s: 1.6 + 2.2 * r.random() for s in slots}; jit = {s: 2.2 * r.random() - 1.1 for s in slots}

    def row(i):                              # where the houses of a row come to stand
        o = H['줄'][i]; L = [(i, j) for j in range(o['수'])]; w = [box_of[pick[s]][2] - box_of[pick[s]][0] for s in L]; x = o['x'] - (sum(w) + sum(gap[s] for s in L[1:])) / 2; q = []
        for m, s in enumerate(L):
            x += gap[s] if m else 0; b = box_of[pick[s]]; z = o['z'] + o.get('기울기', 0) * (x + w[m] / 2 - o['x']) + jit[s]; q.append((pick[s], x - b[0], z - b[3])); x += w[m]
        return q

    def bad(i, at):                          # what is wrong with a row as it stands
        t = 0.0; L = at[i]; rest = [h for k, q in at.items() if k != i for h in q] + KEEP; mid = lambda h: ((box_of[h[0]][0] + box_of[h[0]][2]) / 2 + h[1], (box_of[h[0]][1] + box_of[h[0]][3]) / 2 + h[2])
        for m, h in enumerate(L):
            n, u, v = h; b = box_of[n]; t += 60 * P.a[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v)].mean(); x, z = mid(h); by = []
            for g in rest + L[:m] + L[m + 1:]:
                X, Z = mid(g)
                if abs(X - x) > 60 or abs(Z - z) > 60: continue
                if g[0][:2] == n[:2]: t += 9 * (math.hypot(X - x, Z - z) < 26.5) + 2.2 * (g[0] == n and abs(X - x) < 48 and abs(Z - z) < 56) + 3.0 * (n[:2] == '집5' and abs(X - x) < 42 and abs(Z - z) < 40)      # the two with the great gable look alike whichever way they are turned
                e = box_of[g[0]]
                if min(b[2] + u, e[2] + g[1]) - max(b[0] + u, e[0] + g[1]) > -1.2 and min(b[3] + v, e[3] + g[2]) - max(b[1] + v, e[1] + g[2]) > -1.2: t += 12 * (g not in L)
                by.append(g)
            t += 30 * max(0, covered(M, n, u, v, by, 4) - 0.03) + 30 * sum(max(0, covered(M, g[0], g[1], g[2], [h], 4) - 0.03) for g in by if abs(mid(g)[0] - x) < 16)
        return t
    at = {i: row(i) for i in range(len(H['줄']))}; N = 0 if '집' in H else 3200
    if not N: at = {i: [(n, x - HOUSE[n]['door'][0], z - HOUSE[n]['door'][1]) for n, x, z in L] for i, L in enumerate(H['집'])}
    for turn in range(N):
        T = 3.0 * (1 - turn / 3200) ** 2 + 0.02; s = slots[int(r.integers(len(slots)))]; i = s[0]; old = (pick[s], gap[s], jit[s], at[i]); was = bad(i, at)
        if was < 0.3 and r.random() < 0.8: continue
        u = r.random()
        if u < 0.7: pick[s] = kindz[int(r.integers(len(kindz)))]
        elif u < 0.85: gap[s] = 1.6 + 2.2 * r.random()
        else: jit[s] = 2.4 * r.random() - 1.2
        at[i] = row(i); now = bad(i, at)
        if now > was and r.random() > math.exp((was - now) / T): pick[s], gap[s], jit[s], at[i] = old
    if N: H['집'] = [[[n, round(u + HOUSE[n]['door'][0], 2), round(v + HOUSE[n]['door'][1], 2)] for n, u, v in L] for L in at.values()]      # worked out once (minutes) and kept in the plan: [house, where its door is]
    if os.environ.get('HOUSES'):             # the houses of the plan looked over once more: where another one in the same place is better all in all, it is taken. Prints the new 집
        all_ = lambda: sum(bad(i, at) for i in at); now = all_(); print('집, 앞', round(now, 1))
        for _ in range(3):
            for i in at:
                for m in range(len(at[i])):
                    n, u, v = old = at[i][m]; b = box_of[n]; best = (now - 0.4, old)
                    for k in kindz:
                        e = box_of[k]; at[i][m] = (k, u + (b[0] + b[2] - e[0] - e[2]) / 2, v + b[3] - e[3]); w = all_()
                        if w < best[0]: best = (w, at[i][m])
                    at[i][m] = best[1]
                    if best[1] != old: now = best[0]; print(old[0], '->', best[1][0], round(old[1]), round(old[2]))
        print('집, 뒤', round(now, 1)); print('집 =', json.dumps([[[n, round(u + HOUSE[n]['door'][0], 2), round(v + HOUSE[n]['door'][1], 2)] for n, u, v in L] for L in at.values()], ensure_ascii=False))
    lost = []
    for i, L in at.items():
        w = bad(i, at)
        if w > 1: lost.append((i, H['줄'][i]['x'], H['줄'][i]['z'], round(w, 1)))
        for n, u, v in L: b = box_of[n]; D = HOUSE[n]['door']; P.a[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v + 0.5)] = True; P.disc(u + D[0], v + D[1] + 1, 1.8); out.append((n, u, v)); stand.append((n, u + D[0], v + D[1])); yard.append((n, u, v, b))
    paths = []
    solid = Plot()
    for n, u, v, b in yard: solid.a[solid.rect(b[0] + u - 0.6, b[1] + v - 0.6, b[2] + u + 0.6, b[3] + v + 0.2)] = True
    for n, x, z, *q_ in H['밭']: s = sized((n, x, z, *q_)); solid.a[solid.rect(x - s[0] / 2, z - s[1] / 2, x + s[0] / 2, z + s[1] / 2)] = True
    path = feet(solid, near)
    for n, x, z in stand:                    # to the road that is nearest on foot
        q = path(x, z + 0.4) or path(x, z + 0.9) or path(x, z + 1.4)
        if q: paths.append(q); P.road(q, 0.9)
        else: lost.append((n, round(x), round(z), '길 없음'))
    q = path(*H['묘지']['문']); paths += [q] if q else []; q and P.road(q, 0.9)
    from dress import Same
    kinds = {}; same = Same(); lines = [0]
    for n in G:
        if '|' in n and not n.startswith('밀밭'): kinds.setdefault(n.split('|')[0], []).append(n)
        elif n[-2:] in ('_가', '_나', '_다', '_라'): kinds.setdefault(n[:-2], []).append(n)
    laid = []
    def put(n, x, z, near=0.3):              # its feet (or, if it has none, the middle of its lower edge) come to lie at x, z
        g = G[n]; b = box(g)
        if b: u, v = x - (b[0] + b[2]) / 2, z - b[3]; s = P.rect(b[0] + u - near, b[1] + v - near, b[2] + u + near, b[3] + v + near)
        else: p = g['r'][0]; u, v = x - (p['X'] + p['a'].shape[1] / 2) / K, z - p['z']; s = P.rect(x - 0.5, z - 0.5, x + 0.5, z + 0.3)
        q = [b[0] + u, b[1] + v, b[2] + u, b[3] + v] if b else None
        if P.a[s].any() or q and any(q[0] < e[2] and e[0] < q[2] and q[1] < e[3] and e[1] < q[3] for e in laid): return False      # no foot in another's
        P.a[s] = True; out.append((n, u, v)); same.add(n, x, z); q and laid.append(q); return True
    def some(k, at, m=1):                    # one of a kind, the one whose like stands farthest away and none nearer than a screen; at(width, depth) -> the middle of its front edge
        L = kinds.get(k, ())
        for d, _, n in sorted(((min(1, same.off(n, *at(1, 1))), r.random(), n) for n in L), reverse=True):
            if d < m or k == '빨랫줄' and min(same.off(q, *at(1, 1)) for q in L) < 1: return False      # washing on a line looks alike from every side
            b = box(G[n]); x, z = at(b[2] - b[0], b[3] - b[1]) if b else at(0.6, 0.6)
            if put(n, x, z, -0.35): return True
        return False
    BIG, SMALL = ('통 셋', '상자 무리', '장작터', '물통과 두레박'), ('통 하나', '상자 하나', '부서진 통', '통', '상자', '바구니', '걸상')
    def things(L, F, w, d, n, own=()):       # n things against a wall or a fence: at a side of the house (w: which sides are open), or before its front
        got = 0; use = list(own) + list(r.permutation(BIG)) + list(r.permutation(SMALL))
        for k in use:
            for _ in range(9):
                q, back = r.random(), 0.2 + 3.4 * r.random(); side = w[int(r.integers(len(w)))] if w and q < 0.62 else 0; t = r.random()
                at = (lambda a, b: (L[0] - a / 2 - 0.35, F - back)) if side < 0 else (lambda a, b: (L[1] + a / 2 + 0.35, F - back)) if side else (lambda a, b: (L[0] + a / 2 + (L[1] - L[0] - a) * t, F + b + 0.7))
                if some(k, at): got += 1; break
            if got >= n: break
        return got
    size = {n: b for n, *_, b in yard}; own = {(round(u, 3), round(v, 3)) for n, u, v, b in yard if HOUSE[n].get('own')}
    for n, u, v, b in yard:                  # what was baked with a house stands where it was baked
        if not HOUSE[n].get('own'): continue
        i = next(k for k, s in enumerate(SETS) if n[:2] in s)
        for m in G:
            if f'|{i}|' in m:
                e = box(G[m]); s = P.rect(e[0] + u, e[1] + v, e[2] + u, e[3] + v) if e else None
                if e and P.a[s].any(): continue
                if e: P.a[s] = True; same.add(m, (e[0] + e[2]) / 2 + u, e[3] + v)
                out.append((m, u, v))
    count = []; import yards
    edge = {i: [(box_of[n][0] + u, box_of[n][2] + u, box_of[n][3] + v) for n, u, v in L] for i, L in at.items()}
    for n, x, z, *q_ in H['밭']: s = sized((n, x, z, *q_)); P.a[P.rect(x - s[0] / 2 - 1, z - s[1] / 2 - 1, x + s[0] / 2 + 1, z + s[1] / 2 + 1)] = True
    ring = sorted(wall, key=lambda p: math.atan2(p[1], p[0])); from PIL import ImageDraw; im = Image.new('L', (P.n, P.n)); ImageDraw.Draw(im).polygon([((x + P.R) * 2, (z + P.R) * 2) for x, z in ring], fill=255); inside = (np.asarray(im) > 0) & (yards.away(np.asarray(im) == 0) > 8)
    for a in H['돌']['큰 광장']: inside &= np.hypot(P.x - a[0], P.z - a[1]) > 20
    for x, z in [min(q, key=lambda p: min(math.dist(p, w) for w in ring)) for q in H['큰길'].values()]: inside &= np.hypot(P.x - x, P.z - z) > 10
    a, b, d, e = H['훈련장']; inside[P.rect(a, b, d, e)] = False
    things_ = Plot()                         # what stands there: houses and what was set by hand
    for n, u, v, b in yard: things_.a[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v)] = True
    for _, x, z in H['물건'] + H['묘지']['물건']: things_.disc(x, z, 1)
    for x, z in H['큰나무'] + H['화톳불']: things_.disc(x, z, 1)
    for n, x, z, *q_ in H['밭']: s = sized((n, x, z, *q_)); things_.a[P.rect(x - s[0] / 2, z - s[1] / 2, x + s[0] / 2, z + s[1] / 2)] = True
    F_, beds, bare, trees, bushes, have = yards.crofts(G, box, P, yard, inside, r, put, some, None, things_.a)
    for q, x, z in F_: b = box(G[q]); out.append((q, x - (b[0] + b[2]) / 2, z - (b[1] + b[3]) / 2)); laid.append([x - (b[2] - b[0]) / 2, z - (b[3] - b[1]) / 2, x + (b[2] - b[0]) / 2, z + (b[3] - b[1]) / 2])
    for i, q in edge.items():
        for k, (a, b, F) in enumerate(q):
            open_ = [s for s, o in ((-1, k == 0 or a - q[k - 1][1] > 3.4), (1, k == len(q) - 1 or q[k + 1][0] - b > 3.4)) if o]; count.append(things((a, b), F, open_, 0, int(r.integers(2, 5))))
    for n, u, v, b in yard[:4]:
        if n == '대장간': put('석탄과 쇠|1|02_석탄과 쇠', u - 4.5, v + 4.7); put('숫돌|1|03_숫돌', u + 8.2, v - 1.1); put('물통|1|09_물통', u + 7.6, v + 0.2)
        if n in ('대장간', '여관'): count.append(things((b[0] + u, b[2] + u), b[3] + v, [-1, 1], 0, 3))
    for n, u, v in out:
        b = box(G[n])
        if b: have[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v)] = True
    T2, B2 = yards.clumps(G, P, have | (P.a & things_.a), inside, [(x, z) for _, x, z in stand] + people, ring, r, some); print(f'집에 딸린 마당 {len(beds) + len(bare)}곳(밭 {len(beds)}), 나무 {len(trees)}+{len(T2)}, 덤불 {len(bushes)}+{len(B2)}, 집마다 놓은 살림 {sorted(count)}')
    H['밭'] = H['밭'] + [list(q) for q in beds]; H['마당'] = bare; H['나무 더'] = trees + T2; H['덤불'] = bushes + B2 + H.get('덤불 더', [])
    wheat = []
    for n, x, z, *q_ in H['밭']:             # a field with a turn that begins elsewhere in the bundle: its rows in another order, so that two fields are not one picture twice
        L = sorted(m for m in G if m.startswith(n + '|')); k = int(q_[0]) if q_ and n.startswith('밀밭') else 0
        for i in range(len(L)): j = (i * (5 if k else 1) + k) % len(L); wheat.append((L[j], x + (float(r.normal(0, 0.25)) if k else 0), z + (i - j) * 1.0))
        if L:                                # its edge: single tufts where it thins out
            s = FIELD[n]
            for _ in range(9): c = int(r.integers(4)); a, b = r.uniform(-0.5, 0.5, 2); wheat.append((f'성긴 밀 {int(r.integers(6))}', x + (a * s[0] * 0.8 if c < 2 else (s[0] / 2 - 1.8 + 1.5 * r.random()) * (1 if c == 2 else -1)), z + (b * s[1] if c > 1 else (s[1] / 2 + 0.2 + 0.9 * r.random()) * (1 if c == 0 else -1))))
    out += wheat
    return out, lost, stand, paths, [(b[0] + u, b[1] + v, b[2] + u, b[3] + v) for _, u, v, b in yard]


def apart_(two):
    """the two halves of one thing (a broken wall) with a gap of a bit under two metres: a walker is let through without scraping, so each half gives way a hand's breadth"""
    A, B = (np.concatenate([np.linspace(q[i], q[(i + 1) % len(q)], 9)[:-1] for i in range(len(q))]) for q in two); d = np.hypot(*(A[:, None] - B[None]).transpose(2, 0, 1)); i, j = np.unravel_index(d.argmin(), d.shape); g = float(d[i, j])
    if 1.3 < g < 2.4:
        v = (B[j] - A[i]) / g * (2.45 - g) / 2
        for q, s in zip(two, (-1, 1)): q[:] = [[round(float(a + s * v[0]), 2), round(float(b + s * v[1]), 2)] for a, b in q]


def pack(G, W, things, walls, gates, c, fires=()):
    """groups and the wall as things of props.json, their pictures on pages at the end. things: [(group, x, z)]; walls: the pieces of the wall [(name, picture, push, feet, x, z)]; gates: groups already at their place. Returns [(prop, x, z)] in the island's metres"""
    f = os.path.join(W, 'props.json'); J = json.load(open(f, encoding='utf8')); PR = J['props']; old = [n for n, p in PR.items() if p.get('wd') == ID]
    if old:
        if list(PR)[-len(old):] != old: raise SystemExit('마을의 물건이 맨 뒤에 있지 않습니다')
        J['pages'] = min(PR[n]['s'][0] for n in old); J['ph'] = J['ph'][:J['pages']]
        for n in old: del PR[n]
    pics = {}; new = {}; place = []; r2 = lambda v: round(float(v), 2)
    def thing(name, g, exact=None):          # one prop. Its own place: the middle of its feet, at the depth of its front strip. exact: where it stands on the island, for what must meet its neighbour to the point
        a, X, Y = joined(g['r']); S = sorted((p for p in g['r'] if not p.get('over')), key=lambda p: p['X']); z = max(p['z'] for p in S); b = box(g); x = (b[0] + b[2]) / 2 if b else (X + a.shape[1] / 2) / K
        if exact: wx, wz = round((exact[0] + x) * 16) / 16, round((exact[1] + z) * 16) / 16; x, z0 = wx - exact[0], wz - exact[1]
        else: z0 = z
        st = []
        for m, p in enumerate(S):
            e = min(a.shape[1], S[m + 1]['X'] - X) if m + 1 < len(S) else a.shape[1]; q = st[-1][1] if st else 0
            if e > q: st.append([q, e, round(p['z'] - z0, 3)])
        px, py = x * K, z0 * K * SP; pics[name] = a
        e = dict(b=name, c='wall' if len(S) > 1 else 'stone', s=[name, 0, 0, a.shape[1], a.shape[0], r2(X - px), r2(Y - py)], t=r2(max(0.3, (z * K * SP - Y) / (K * math.cos(0.5)))), ppm=K, jit=0, wd=ID, foot=[[[r2(u - x), r2(v - z0)] for u, v in q] for p in g['r'] for q in p['q']])
        if len(st) > 1: e['st'] = st
        if len(e['foot']) == 2 and not g['fd']: apart_(e['foot'])
        if g['fd']: e['fd'] = 2
        if 'sh' in g and not exact: a2, X2, Y2, s = g['sh']; pics[name + 'sh'] = a2; e['sh'] = [name + 'sh', 0, 0, a2.shape[1], a2.shape[0], r2(X2 - px), r2(Y2 - py)]
        if 'gl' in g: light(name, g, e, S, x, z0)
        new[name] = e; return (x, z0) if not exact else (wx, wz)
    def light(name, g, e, S, x, z0):         # as in dungeon.py: the picture of its light by upright pieces, and a pool for each flame
        a, X, Y, _ = g['gl']; H = g.get('set', {}); P2 = []
        for m, p in enumerate(S):
            u0, u1 = int(max(0, (p['X'] if m else -1e9) - X)), int(min(a.shape[1], (S[m + 1]['X'] if m + 1 < len(S) else 1e9) - X))
            if u1 <= u0 or a[:, u0:u1, 3].max() < 6: continue
            if P2 and P2[-1][1] == u0 and abs(P2[-1][2] - p['z']) < 0.3: P2[-1][1] = u1; P2[-1][2] = max(P2[-1][2], p['z'])
            else: P2.append([u0, u1, p['z']])
        if not P2: return
        pics[name + '_glow'] = a; new[name + '_glow'] = dict(b=ID + '_glow', c='stone', s=[name + '_glow', 0, 0, a.shape[1], a.shape[0], 0, 0], t=0, ppm=K, jit=0, wd=ID); e['gw'] = dict(of=name + '_glow', at=[r2(X - x * K), r2(Y - z0 * K * SP)], st=[[u, v, round(z - z0, 3)] for u, v, z in P2], d=H.get('d', 0.12), nt=H.get('nt', 1.35))
        if H.get('fl'): e['gw']['fl'] = H['fl']
        if 'lts' in g: e['lts'] = [[r2(u - x), r2(v - z0), t] for u, v, t in g['lts']]; return      # its flames are told, not looked for
        v = a[..., :3].max(2) / 255 * (a[..., 3] / 255); spots = []
        for j, i in np.argwhere(v > 0.72):
            for q in spots:
                if abs(q[0] / q[2] - i) < K and abs(q[1] / q[2] - j) < K: q[0] += i; q[1] += j; q[2] += 1; break
            else: spots.append([float(i), float(j), 1])
        LT, WD = [6.2, 255, 190, 112, 2.1, 0], H.get('wide', [4.6, 255, 176, 92, 1.6, 0]); spots = [(*q, LT) for q in spots if q[2] >= 12 and np.count_nonzero(v[max(0, int(q[1] / q[2]) - 5):int(q[1] / q[2]) + 6, max(0, int(q[0] / q[2]) - 4):int(q[0] / q[2]) + 5] > 0.72) > 40]
        left = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(K * 0.3))) / 255.0; left = left.copy(); yy, xx = np.mgrid[:v.shape[0], :v.shape[1]]
        for q in spots: left[np.hypot(xx - q[0] / q[2], yy - q[1] / q[2]) < K * 2.3] = 0      # a window close to its lamp: the lamp's pool is enough
        while left.max() > 0.2: j, i = np.unravel_index(left.argmax(), left.shape); spots.append((float(i), float(j), 1, WD)); left[np.hypot(xx - i, yy - j) < K * 1.6] = 0
        e['lts'] = []
        for q0, q1, k, T in spots: u, w = X + q0 / k, Y + q1 / k; p = min(S, key=lambda p: abs(p['X'] + p['a'].shape[1] / 2 - u)); up = max(0.2, (p['z'] * K * SP - w) / (K * math.cos(0.5))); e['lts'].append([r2(u / K - x), r2(p['z'] + 0.3 - z0), [T[0], r2(up), *T[1:]]])
    for n in '가나다':                        # the straw men: a picture and a strip of six when struck, named for whoever draws them (the town's scare); the land itself holds none
        k = f"{ID}_scare_{'abc'['가나다'.index(n)]}"; g = G[f'허수아비_{n}']; thing(k, g); new[k]['foot'] = []; a = g['hit']; q = new[k]; pics[k + 'hit'] = a; X, Y = g['r'][0]['X'], g['r'][0]['Y']
        new[k + '_hit'] = dict(b=k, c='stone', s=[k + 'hit', 0, 0, a.shape[1], a.shape[0], X, Y], t=q['t'], ppm=K, jit=0, wd=ID, n=6)
    seen = {}
    for n, u, v in things:
        if n == FIRE: G[n]['lts'] = [(0, 0.4, [7.2, 1.5, 255, 170, 90, 2.3, 0])]
        if n not in seen: G[n]['set'] = HOUSE.get(n, {}); k = f'{ID}_{len(seen):02d}'; seen[n] = (k, *thing(k, G[n]))
        if n == '천막 좌판': new[seen[n][0]]['lts'] = [[0, 0.5, [4.8, 1.9, 255, 176, 92, 1.7, 0]]]      # a lantern under the awning: the market is not dark at night
        k, x, z = seen[n]; new[k]['jn'] = 2 if n in HOUSE else int('울타리' in n or '돌담' in n); place.append((k, round(c[0] + u + x, 3), round(c[1] + v + z, 3)))      # jn: a fence may run into a fence and end at a house; nothing else may (tools/mapcheck)
    of = {q[0]: n for n, q in seen.items()}; place = apart(place, new, of); flames(pics, new, place, [(c[0] + x, c[1] + z) for n, x, z in things if n == FIRE], fires)
    for i, g in enumerate(gates): k = f'{ID}_gate_{i:02d}'; wx, wz = thing(k, g, g['at']); place.append((k, wx, wz))
    for i, (n, a, push, feet, x, z) in enumerate(walls):
        k = f'{ID}_wall_{i:03d}'; wx, wz = round(x * 16) / 16, round(z * 16) / 16; X, Y = round(x * K) + push[0], round(z * K * SP) + push[1]; pics['w' + n] = a      # on whole points of the island, as the baked pieces want it
        new[k] = dict(b=ID + '_wall', c='wall', s=['w' + n, 0, 0, a.shape[1], a.shape[0], r2(X - wx * K), r2(Y - wz * K * SP)], t=4.5, ppm=K, jit=0, wd=ID, fd=1, foot=[[[r2(u + x - wx), r2(v + z - wz)] for u, v in feet]]); place.append((k, wx, wz))
    pages = []; cur = None; at = {}; p0 = J['pages']; side = {}      # what stands in one quarter of the village only (gates, walls, the great houses) is on that quarter's pages: elsewhere they are not in memory
    for k, x, z in place:
        for q in (k, k + '_glow'):
            for m in ('s', 'sh'):
                if q in new and m in new[q]: side.setdefault(new[q][m][0], set()).add(int(x > c[0]) + 2 * int(z > c[1]))
    group = lambda n: next(iter(side[n])) + 1 if len(side.get(n, ())) == 1 else 0; last = None
    for n, a in sorted(pics.items(), key=lambda q: (group(q[0]), -q[1].shape[0])):
        h, w = a.shape[:2]
        if group(n) != last: cur = None; last = group(n)
        if cur is None or (cur[1] + w > 2048 and cur[2] + cur[3] + 2 + h > 2048): cur = [np.zeros((2048, 2048, 4), np.uint8), 0, 0, 0]; pages.append(cur)
        if cur[1] + w > 2048: cur[2] += cur[3] + 2; cur[1] = cur[3] = 0
        cur[0][cur[2]:cur[2] + h, cur[1]:cur[1] + w] = a; at[n] = [p0 + len(pages) - 1, cur[1], cur[2]]; cur[1] += w + 2; cur[3] = max(cur[3], h)
    for i, q in enumerate(pages): im = Image.fromarray(q[0][:q[2] + q[3]]); im.save(os.path.join(W, f'p{p0 + i}.webp'), quality=90, method=6, alpha_quality=100); J['ph'].append(im.height)
    J['pages'] = p0 + len(pages); print('마을 그림 쪽:', [(q[2] + q[3]) for q in pages], '한 귀퉁이에만 있는 그림', sum(group(n) > 0 for n in pics), '/', len(pics))
    for e in new.values():
        for m in ('s', 'sh'):
            if m in e: e[m] = at[e[m][0]] + e[m][3:]
    PR.update(new); json.dump(J, open(f, 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); return place, len(pages)


FIRE = '화톳불 받침'


FADE = []                                    # other places where a road thins out: (x, z, metres round it), set by who calls (village.py)


class Fade:                                  # pieces of road that run up to paved ground: their ruts thin out before it
    def __init__(o, stones): o.s = stones; o.n = 0
    def near(o, x, z): return any(math.hypot(x - a, z - b) < r + 16 for a, b, r in o.s)
    def piece(o, add, out, f, a, x, z, KK):
        im = np.asarray(Image.open(f).convert('RGBA')).copy(); h, w = im.shape[:2]; X = x + (np.arange(w) - a[0])[None] / KK; Z = z + (np.arange(h) - a[1])[:, None] / KK / SP; d = np.min([np.hypot(X - u, Z - v) - r for u, v, r in o.s], 0); t = np.clip((d + 0.5) / 6, 0, 1)
        im[..., 3] = im[..., 3] * t * t * (3 - 2 * t)
        if im[..., 3].max() < 8: return
        o.n += 1; g = os.path.join(out, 'fade.webp'); Image.fromarray(im).save(g, quality=88, method=6, alpha_quality=92); add(f'road_end_{o.n:03d}', g, *a, KK, x, z, 2)


    def wash(o, add, out, f, a, x, z, KK, dry, at):      # the same before water: over nine metres they are washed out (dry: metres to the water, a point a metre)
        im = np.asarray(Image.open(f).convert('RGBA')).copy(); h, w = im.shape[:2]; X = x + (np.arange(w) - a[0])[None] / KK - at[0]; Z = z + (np.arange(h) - a[1])[:, None] / KK / SP - at[1]; d = dry[np.clip(Z.astype(int), 0, dry.shape[0] - 1), np.clip(X.astype(int), 0, dry.shape[1] - 1)]; d = np.asarray(Image.fromarray((d * 15).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(22)), np.float32) / 15; t = np.clip((d - 0.8) / 9, 0, 1)
        im[..., 3] = im[..., 3] * t * t * (3 - 2 * t)
        if im[..., 3].max() < 8: return
        o.n += 1; g = os.path.join(out, 'fade.webp'); Image.fromarray(im).save(g, quality=88, method=6, alpha_quality=92); add(f'road_end_{o.n:03d}', g, *a, KK, x, z, 2)


def paving(add, ART, out, H, c, roads, paths, doors):
    """the stones of the squares, of the first metres of the great roads that leave them, of the ways to the temple and the inn; and the fields"""
    import groundplan
    d = os.path.join(ART, '하르벤 광장 돌바닥 1'); D = json.load(open(os.path.join(d, '포석 자료.json'), encoding='utf8'))['얹는 그림']; r = np.random.default_rng(5); F = os.path.join(ART, '하르벤 밭 1'); E = json.load(open(os.path.join(F, '밭 자료.json'), encoding='utf8'))['얹는 그림']; seen = {}
    def lay(n, x, z, D=D, d=d):
        for m, p in enumerate(D[n]): add(f"pave_{list(D).index(n):02d}_{m}" if d != F else f'field_{list(D).index(n)}', os.path.join(d, '조각', p['그림']), -p['밀기'][0], -p['밀기'][1], K, c[0] + x, c[1] + z, 2)
        seen.setdefault(n, []).append((x, z))
    N = lambda x, z, m, k: groundplan.noise(x.shape[0], x.shape[1], m, k, 2, (0, 0))
    def field(n, x, z, tilt, size=None):                # turned a little on the ground, as the road beside it runs, and frayed: no field is a board
        p = (json.load(open(os.path.join(ART, WHEAT, '자료.json'), encoding='utf8'))['물건'] if n.startswith('밀밭') else None); no = f'field_{len(seen)}_{int(abs(x))}'; seen[no] = [(x, z)]; s0 = FIELD[n]; size = size or s0
        if p: p = next(o for o in p if o['이름'] == n)['바닥']; im = Image.open(os.path.join(ART, WHEAT, '바닥', p['그림'])).convert('RGBA').resize(p['크기'], Image.LANCZOS); tilt = 0
        else: p = E[n][0]; im = Image.open(os.path.join(F, '조각', p['그림'])).convert('RGBA')
        ax, ay = -p['밀기'][0], -p['밀기'][1]; h, w = im.height, im.width; t = math.radians(tilt); W2, H2 = w + 60, h + 160; bx, by = ax + 30, ay + 80; co, si = math.cos(t), math.sin(t)
        im = im.transform((W2, H2), Image.AFFINE, (co, si / SP, ax - co * bx - si / SP * by, -si * SP, co, ay + si * SP * bx - co * by), Image.BICUBIC); a = np.asarray(im, np.float32).copy(); Y, X = np.mgrid[0:H2, 0:W2]; u, v = (X - bx) / K, (Y - by) / K / SP; u, v = u * co + v * si, -u * si + v * co
        row = np.floor((v + h / 2 / K / SP) / 0.55).astype(int); cut = np.repeat(np.random.default_rng(int(abs(x) * 7 + abs(z))).random((200, 2)), 2, 0)[np.clip(row, 0, 399)]; m = u + w / 2 / K; m2 = w / 2 / K - u; left, right = cut[..., 0] * 1.9 + 0.2, cut[..., 1] * 1.9 + 0.2      # each furrow ends where it ends, and grass has eaten into the sides
        n1, n2 = N(X, Y, 40, 53) - 0.5, N(X, Y, 11, 54) - 0.5; a[..., 3] *= groundplan.S(0, 0.7, m - left + 2.4 * n1 + 1.1 * n2) * groundplan.S(0, 0.7, m2 - right - 2.4 * n1 + 1.1 * n2) * groundplan.S(0, 0.6, h / 2 / K / SP - abs(v) - 0.5 + 2.2 * (N(X, Y, 60, 55) - 0.5) + 0.9 * n2) * (1 - 0.75 * groundplan.S(0.62, 0.74, N(X, Y, 26, 56)))
        if tilt or size != s0: q = (abs(u) / (w / 2 / K * min(1, size[0] / s0[0]))) ** 3.2 + (abs(v) / (h / 2 / K / SP * min(1, size[1] / s0[1]))) ** 3.2; a[..., 3] *= groundplan.S(1.02, 0.60, q + 0.9 * (N(X, Y, 46, 51) - 0.5) + 0.3 * (N(X, Y, 9, 52) - 0.5))
        a = a.clip(0, 255).astype(np.uint8); e = Image.fromarray(a[..., 3]).getbbox(); a = a[e[1]:e[3], e[0]:e[2]]; bx -= e[0]; by -= e[1]; g = os.path.join(out, 'field.png'); Image.fromarray(a).save(g); add(no, g, bx, by, K, c[0] + x, c[1] + z, 2)
    def worn(n, x, z, q, wide, k=[0]):       # stones of a road: close together in its middle; towards the grass they lie singly, sunk in earth
        for p in D[n]:
            a = np.asarray(Image.open(os.path.join(d, '조각', p['그림'])).convert('RGBA'), np.float32).copy(); h, w = a.shape[:2]; Y, X = np.mgrid[0:h, 0:w]; u, v = x + (X + p['밀기'][0]) / K, z + (Y + p['밀기'][1]) / K / SP; b = np.full((h, w), 99.0)
            for (x0, z0), (x1, z1) in zip(q, q[1:]):
                L = (x1 - x0) ** 2 + (z1 - z0) ** 2
                if L < 1e-6 or min(math.hypot(x0 - x, z0 - z), math.hypot(x1 - x, z1 - z)) > 14: continue
                t = np.clip(((u - x0) * (x1 - x0) + (v - z0) * (z1 - z0)) / L, 0, 1); b = np.minimum(b, np.hypot(u - x0 - t * (x1 - x0), v - z0 - t * (z1 - z0)))
            s = (int(k[0]) * 37, 0); n1 = groundplan.noise(h, w, 30, 61, 2, s); n2 = groundplan.noise(h, w, 7, 62, 2, s); e = groundplan.S(wide * 0.35, wide, b); a[..., 3] *= groundplan.S(wide + 0.5, wide - 0.5, b + 2.6 * (n1 - 0.5)) * (1 - e * groundplan.S(0.42, 0.62, 0.55 * n1 + 0.45 * n2)); a[..., :3] *= (1 - 0.20 * e)[..., None] * (1 - 0.06 * e[..., None] * np.array([0, 0.6, 2.0]))
            if a[..., 3].max() < 20: continue
            k[0] += 1; g = os.path.join(out, 'worn.png'); Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(g); add(f'pave_way_{k[0]:03d}', g, -p['밀기'][0], -p['밀기'][1], K, c[0] + x, c[1] + z, 2)
    def way(q, a0, a1, wide=2.7):            # stones along a line, from a0 to a1 metres
        s = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(q, q[1:])])]; at = lambda t: np.array([np.interp(t, s, [p[k] for p in q]) for k in (0, 1)]); t = a0 + 3.6
        while t < min(a1, s[-1]): u = at(t + 3) - at(t - 3); g = round(math.degrees(math.atan2(-u[1], u[0])) / 45) * 45 % 180; worn(f'포석 길 {g:03d}', *at(t), q, wide); t += {0: 7.6, 90: 6.6}.get(g, 7.2)
        return at, s[-1]
    d2 = os.path.join(ART, DRILL, '바닥'); D2 = json.load(open(os.path.join(d2, '장식 자료.json'), encoding='utf8'))['얹는 그림']
    for n, x, z in H['훈련장 바닥']:          # packed earth, the stones along the line of the duelling ground, straw: in the order told
        for m, p in enumerate(D2[n]): add(f'drill_{list(D2).index(n):02d}_{m}', os.path.join(d2, '조각', p['그림']), -p['밀기'][0], -p['밀기'][1], K, c[0] + x, c[1] + z, 2)
    big = [(a, b, 20 if n == '큰 광장' else 10) for n, q in H['돌'].items() for a, b in q]
    for n, q in H['돌'].items():
        for x, z in q: lay(n, x, z)
    for n, x, z, *t in H['밭']: field(n, x, z, *(t or [0]))
    for o in roads:
        q = [(x - c[0], z - c[1]) for x, z in o['점']]
        if not o.get('큰길'): continue
        q = q if math.hypot(*q[0]) < math.hypot(*q[-1]) else q[::-1]; f = []; s = 0.0
        for a, b in zip(q, q[1:]):           # half a metre at a time: is it on stone, and how far from it
            n = max(1, int(math.dist(a, b) * 2)); f += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
        on = [min(math.dist(p, b[:2]) - b[2] for b in big) for p in f]; run = []; k = 0
        while k < len(f):
            if on[k] > -1:
                m = k
                while m < len(f) and on[m] > -1: m += 1
                run.append((k, m)); k = m
            k += 1
        for i, m in run:
            p = f[i:m]; far = len(p) / 2; first = on[i] < 1; last = m < len(f)      # it leaves a square, it comes to the next
            if first and last and far < 34: way(p, 0, far); continue
            if first: way(p, 0, 17)
            if last: way(p[::-1], 0, 9)
    for q in paths:
        if any(math.dist(q[0], (x, z)) < 2 for n, x, z in doors if n in ('신전', '여관')): way(q, -2.5, 40, 2.1)


def trodden(H, c, stones, roads, paths, boxes, w, h, at, N):
    """how much of the ground is trodden bare, a point a metre"""
    import groundplan
    S = groundplan.S; y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += at[0] - c[0]; y += at[1] - c[1]; r = N(4, 41) - 0.5; m = N(11, 42); a = np.zeros((h, w), np.float32)
    rect = lambda q: np.hypot(np.maximum(np.maximum(q[0] - x, x - q[2]), 0), np.maximum(np.maximum(q[1] - y, y - q[3]), 0))
    def soft(q):                             # the same with round corners, however long and narrow
        a_, b_ = (q[2] - q[0]) / 2, (q[3] - q[1]) / 2; k = 0.85 * min(a_, b_); u, v = abs(x - (q[0] + q[2]) / 2) - a_ + k, abs(y - (q[1] + q[3]) / 2) - b_ + k; return np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - k
    for q in boxes: d = rect(q); a = np.maximum(a, S(4.4, 1.6, d + 3 * r))
    for o in roads:                          # the roads themselves: bare in the wheels' way, grass creeping in from the sides
        q = [(u - c[0], v - c[1]) for u, v in o['점']]
        if min(math.hypot(*p) for p in q) < 150: hw = o['폭'] / 2; d = groundplan.dist(h, w, (at[0] - c[0], at[1] - c[1]), q, far=hw + 6); a = np.maximum(a, S(hw + 1.6, hw - 1.6, d + 3.2 * r) * (0.84 + 0.3 * S(0.36, 0.6, m)))
    for q in paths: d = groundplan.dist(h, w, (at[0] - c[0], at[1] - c[1]), q, far=6); a = np.maximum(a, 0.95 * S(1.9, 0.5, d + 1.1 * r))
    for u, v, q in stones: d = np.hypot(x + c[0] - u, y + c[1] - v) - q; a = np.maximum(a, S(5.5, 1.5, d + 4 * r) * (0.74 + 0.4 * S(0.35, 0.6, m)))
    q = H['훈련장']; d = soft((q[0] + 1, q[1] + 1, q[2] - 1, q[3] - 1)) + 5 * (m - 0.5); a = np.maximum(a, S(4.6, -1.5, d + 4.5 * r) * (0.86 + 0.2 * S(0.36, 0.54, 0.6 * m + 0.4 * N(6, 43))))
    for n, u, v, *q_ in H['밭']: s = sized((n, u, v, *q_)); k = '밀밭' in n; d = soft((u - s[0] / 2, v - s[1] / 2, u + s[0] / 2, v + s[1] / 2)) + 4 * (m - 0.5); a = np.maximum(a, (0.95 if k else 0.7) * S(4.2 if k else 3.0, -0.6, d + 4 * r))
    for q in H.get('마당', []): d = soft((q[0] + 0.4, q[1] + 0.4, q[2] - 0.4, q[3] - 0.4)); a = np.maximum(a, S(2.6, 0, d + 3.4 * r) * (0.62 + 0.5 * S(0.34, 0.58, 0.6 * m + 0.4 * N(5, 44))))
    for _, u, v in H['물건']: a = np.maximum(a, 0.8 * S(3.6, 1.2, np.hypot(x - u, y - v) + 2 * r))
    return a.clip(0, 1)


def flames(pics, new, place, at, wide=()):
    """a flame over every brazier (at: island metres): the frames of the game's own fire, small, each fire beginning with another"""
    from flame import frames
    F, pad = frames(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg'), 0.72, K); n = len(F); names = [f'{ID}_fire_{m}' for m in range(n)]
    if not at: return
    h, w = F[0].shape[:2]
    for m, a in enumerate(F): pics[names[m]] = a; new[names[m]] = dict(b=ID + '_fire', c='stone', s=[names[m], 0, 0, w, h, round(-w / 2, 2), round(pad - h - 1.5 * K * math.cos(0.5) - 0.1 * K * SP, 2)], t=0, ppm=K, jit=0, wd=ID)
    for i, (x, z, up, m) in enumerate(wide):      # and other fires, each with its width and the height it burns at: the same frames with fewer points a metre
        q = K * 0.72 / m; L = [f'{ID}_blaze{i}_{j}' for j in range(n)]
        for j, a in enumerate(L): new[a] = dict(b=ID + '_fire', c='stone', s=[names[j], 0, 0, w, h, round(-w / 2, 2), round(pad - h - up * q * math.cos(0.5), 2)], t=0, ppm=round(q, 3), jit=0, wd=ID)
        k = f'{ID}_blaze_at{i}'; new[k] = {**new[L[0]], 'an': L, 'ant': 80}; place.append((k, x, z))
    for i, (x, z) in enumerate(at): k = f'{ID}_fire_at{i}'; o = i * 5 % n; L = names[o:] + names[:o]; new[k] = {**new[L[0]], 'an': L, 'ant': 74 + i * 5 % 13}; place.append((k, x, z + 0.62))


def bite(A, B, step=0.05):                    # how much ground two things share, and how much of the lesser one that is
    P, Q = np.array([p for q in A for p in q]), np.array([p for q in B for p in q]); lo, hi = np.maximum(P.min(0), Q.min(0)), np.minimum(P.max(0), Q.max(0))
    if (hi <= lo).any(): return 0.0
    X, Z = np.arange(lo[0], hi[0], step)[None] + step / 2, np.arange(lo[1], hi[1], step)[:, None] + step / 2; f = lambda S: np.any([groundblock.inside(q, X, Z) for q in S if len(q) > 2] or [np.zeros((Z.size, X.size), bool)], axis=0); return float((f(A) & f(B)).sum() * step * step)


def apart(place, new, of):
    """no small thing stands in another one, in a fence or in a house: it is moved by a hand's breadth or two, and goes if there is no room"""
    at = lambda t, dx=0, dz=0: [[(u + t[1] + dx, v + t[2] + dz) for u, v in q] for q in new[t[0]]['foot'] if len(q) > 2]; L = [list(t) for t in place]; F = [at(t) for t in L]; span = [max([math.hypot(u, v) for q in new[t[0]]['foot'] for u, v in q] or [0]) for t in L]; size = [sum(abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:] + q[:1]))) / 2 for q in f) for f in F]; gone = set(); note = []
    for i in sorted(range(len(L)), key=lambda i: -size[i]):
        if new[L[i][0]].get('jn') or not F[i]: continue
        near = lambda i=i: [j for j in range(len(L)) if j != i and j not in gone and F[j] and math.hypot(L[i][1] - L[j][1], L[i][2] - L[j][2]) < span[i] + span[j] + 1 and (new[L[j][0]].get('jn') or size[j] >= size[i])]
        N = near(); hit = lambda f: sum(bite(f, F[j]) for j in N)
        if hit(F[i]) < 0.01: continue
        for m, k in itertools.product((0.15, 0.3, 0.45, 0.6, 0.8, 1.0), range(16)):
            d = (round(m * math.cos(k * math.pi / 8) * 16) / 16, round(m * math.sin(k * math.pi / 8) * 16) / 16); f = at(L[i], *d)
            if hit(f) == 0: L[i][1] += d[0]; L[i][2] += d[1]; F[i] = f; note.append(f'{of[L[i][0]]} {m} m'); break
        else: gone.add(i); note.append(f'{of[L[i][0]]} 뺌')
    print(f'서로 파고든 살림 물건 {len(note)}개를 떼어 놓음:', note[:30]); return [tuple(t) for i, t in enumerate(L) if i not in gone]


class Ground:
    """closed cells of a quarter metre round the middle of the village, for telling whether a thing's foot is free"""
    def __init__(s, R): s.R, s.a = R, np.zeros((R * 8, R * 8), bool)
    def cells(s, q, x, z):
        q = np.array(q, float) + [x + s.R, z + s.R]; (u0, v0), (u1, v1) = np.floor(q.min(0) * 4).astype(int), np.ceil(q.max(0) * 4).astype(int) + 1; u0, v0 = max(0, u0), max(0, v0); X = (np.arange(u0, max(u0 + 1, u1))[None] + 0.5) / 4; Z = (np.arange(v0, max(v0 + 1, v1))[:, None] + 0.5) / 4; import groundblock
        return np.s_[v0:v0 + Z.size, u0:u0 + X.size], groundblock.inside(q, X, Z)
    def put(s, q, x, z):
        c, m = s.cells(q, x, z); a = s.a[c]; a |= m[:a.shape[0], :a.shape[1]]
    def way(s, pts, r):
        for (a, b), (u, v) in zip(pts, pts[1:]):
            for k in np.arange(0, 1, 0.5 / max(0.5, math.hypot(u - a, v - b))): s.put([[-r, -r], [r, -r], [r, r], [-r, r]], a + (u - a) * k, b + (v - b) * k)
    def hit(s, foot, x, z): return any((s.a[c] & m[:s.a[c].shape[0], :s.a[c].shape[1]]).any() for c, m in (s.cells(q, x, z) for q in foot))


def standing(h, w, at, c, things, G, roads, paths, doors, npcs, HP, fields):
    """where grass may not grow in the village (a point a metre): under and close by what stands there, on the ways, before doors and people, on the paving, the fields and the ground for practice"""
    y, x = np.mgrid[0:h, 0:w]; x = x + at[0] - c[0]; y = y + at[1] - c[1]; o = np.zeros((h, w), bool); far = lambda a, b, r: np.hypot(x - a, y - b) < r
    for n, a, b in things:
        P = np.array([p for u in G[n]['r'] for q in u['q'] for p in q] or [[0, 0]], float) + [a, b]; i, j = int(P[:, 0].min() - 0.4 - at[0] + c[0]), int(P[:, 1].min() - 0.4 - at[1] + c[1]); k, l = int(P[:, 0].max() + 1.4 - at[0] + c[0]), int(P[:, 1].max() + 1.4 - at[1] + c[1])
        if max(k - i, l - j) < 26: o[max(0, j):max(0, l), max(0, i):max(0, k)] = True
    for r in paths: o |= groundplan.dist(h, w, (at[0] - c[0], at[1] - c[1]), r, far=4) < 1.3
    for r in roads: o |= groundplan.dist(h, w, at, r['점'], far=r['폭'] / 2 + 2) < r['폭'] / 2 + 0.2
    for a, b in doors: o |= far(a, b + 1, 2.6)
    for a, b in npcs: o |= far(a, b, 4)
    for k, r in (('큰 광장', 21), ('작은 광장 1', 13), ('작은 광장 2', 13)):
        for a, b in HP['돌'][k]: o |= far(a, b, r)
    for n, a, b, *_ in fields: o |= (abs(x - a) < 9) & (abs(y - b) < 6)
    a, b, a2, b2 = HP['훈련장']; o |= (x > a) & (x < a2) & (y > b) & (y < b2); return o


def bushes(HP, G, HO, wl, gates, L, kinds, doors, VI, PATH, c, near, r_):
    """the bushes of the yards, added to L: each takes the picture and the spot, three metres round its own, where it touches nothing that stands there; where there is no such spot none is set. Returns the yards' things without those that stand in a gate or in the wall"""
    full = Ground(170)
    for o in wl: full.put(o[3], o[4] - c[0], o[5] - c[1])
    for g in gates: [full.put(q, g['at'][0] - c[0], g['at'][1] - c[1]) for u in g['r'] for q in u['q']]
    HO = [o for o in HO if o[0] == '망루' or not any(full.hit(u['q'], *o[1:3]) for u in G[o[0]]['r'])]
    for n, a, b in HO + [tuple(o) for o in HP['물건']]: [full.put(q, a, b) for u in G[n]['r'] for q in u['q']]
    for _, t, a, b in L: [full.put(q, a - c[0], b - c[1]) for q in t['foot']]
    for a, b in [d[-2:] for d in doors] + [(q[1] - c[0], q[2] - c[1]) for q in VI['npcs']]: full.put([[-1.5, -0.6], [1.5, -0.6], [1.5, 2.4], [-1.5, 2.4]], a, b)
    for r in PATH: full.way(r, 0.9)
    for r in VI['roads']: full.way([(a - c[0], b - c[1]) for a, b in r['점']], r['폭'] / 2)
    gone = 0
    for a, b in HP['덤불']:
        for m, u in [(0, 0)] + [(m, u) for m in (0.5, 1, 1.5, 2, 2.5, 3) for u in range(8)]:
            x, z = a + m * math.cos(u * 0.785), b + m * math.sin(u * 0.785); ok = [t for t in kinds if not full.hit(t['foot'], x, z)]
            if ok: break
        if not ok: gone += 1; continue
        t = max(ok, key=lambda t: (min(200, near.near(t['of'], c[0] + x, c[1] + z)), r_.random())); q = (round(c[0] + x, 2), round(c[1] + z, 2)); near.add(t['of'], *q); L.append((t['n'], t, *q)); [full.put(f, x, z) for f in t['foot']]
    print(f"덤불 {len(HP['덤불'])}개 가운데 자리가 없어 뺀 것 {gone}개"); return HO


def fort(folder, c):
    """the wall and the gates as told in 담 자료.json, set down round c: wall pieces, gates by their parts, and their shadows as one picture (the darkest counts, never the sum), cut into tiles: [(picture, x, z of its corner)] at half the points"""
    lit = os.path.join(os.path.dirname(folder), '하르벤 문의 불 1'); LD = {g['이름']: g for g in json.load(open(os.path.join(lit, '문의 불 자료.json'), encoding='utf8'))['문']}; D = json.load(open(os.path.join(folder, '담 자료.json'), encoding='utf8')); pic = lambda k, n: np.array(Image.open(next(q for q in (os.path.join(folder, k, n.replace('.webp', '.png')), os.path.join(folder, k, n)) if os.path.exists(q))).convert('RGBA')); T = D['토막']; T = T if isinstance(T, dict) else {t['이름']: t for t in T}; W = []; gates = []; sh = []; got = {}
    for o in D['하르벤 담']:
        t = T[o['토막']]; n = o['토막']; got.setdefault(n, (pic('조각', t['그림']), pic('그늘', t['그늘']['그림']) if '그늘' in t else None)); x, z = c[0] + o['x'], c[1] + o['z']; W.append((n, got[n][0], t['밀기'], t['막는자리'], x, z))
        if got[n][1] is not None: sh.append((got[n][1], round(x * K) + t['그늘']['밀기'][0], round(z * K * SP) + t['그늘']['밀기'][1]))
    for d in D['문']:
        P = {}; at = (round((c[0] + d['x']) * K) / K, round((c[1] + d['z']) * K * SP) / K / SP)
        for p in d['조각']: P.setdefault(p.get('묶음') or p['그림'], []).append(p)
        for who, L in P.items():
            who = who.replace(' ', '_'); lamp = LD.get(d['이름'], {}); g = {}; op = lambda k, n: np.array(Image.open(next(q for q in (os.path.join(os.path.dirname(folder), LAMPS, k, n), os.path.join(lit, k, n)) if os.path.exists(q))).convert('RGBA'))
            for e in lamp.get('빛', []):
                if e['묶음'] == who:      # the fires of the gate, laid on after its own pieces; each tower has one flame that lights the ground
                    mine = [q for q in lamp['불'] if min(math.hypot(q['x'] - p['x'], q['z'] - p['z']) for p in L) < 2.6 and '다리' not in who]; g = dict(gl=[op('빛', e['그림']), *e['밀기'], e['크기']], set=dict(d=0.5), lts=[(q['x'], q['z'] + 0.4, [6.4, q["높이"], 255, 172, 92, 2.0, 0]) for q in mine])
            more = [dict(a=op('조각', e['그림']), X=e['밀기'][0], Y=e['밀기'][1], x=0, z=max(p['z'] for p in L), over=1, q=[]) for e in lamp.get('겹 그림', []) if e['묶음'] == who]
            gates.append(dict(**g, at=at, fd=bool(L[0].get('옅어짐')), r=[dict(a=pic('조각', p['그림']), X=p['밀기'][0], Y=p['밀기'][1], x=p['x'], z=p['z'], q=[p['막는자리']] if p.get('막는자리') else []) for p in L] + more))
            for p in L:
                if '그늘' in p: e = p['그늘']; sh.append((pic('그늘', e['그림']), round(at[0] * K) + e['밀기'][0], round(at[1] * K * SP) + e['밀기'][1]))
    import groundblock                       # a piece of the wall whose foot lies in a tower's is not seen: it goes
    foot = [[[g['at'][0] + u, g['at'][1] + v] for u, v in q] for g in gates for p in g['r'] for q in p['q']]; n0 = len(W); T9 = np.stack(np.meshgrid(np.linspace(0.06, 0.94, 7), np.linspace(0.06, 0.94, 5)), -1).reshape(-1, 2)      # points spread over a piece's foot
    def inn(o): q = np.array(o[3], float); lo, hi = q.min(0), q.max(0); p = [a for a in lo + T9 * (hi - lo) if groundblock.inside(q, np.array([[a[0]]]), np.array([[a[1]]]))[0, 0]] or [q.mean(0)]; return np.mean([any(groundblock.inside(g, np.array([[a[0] + o[4]]]), np.array([[a[1] + o[5]]]))[0, 0] for g in foot) for a in p])
    W = [o for o in W if inn(o) < 0.8]; print(f'문탑 속에 든 담 {n0 - len(W)}토막을 뺌')
    tiles = {}; TW, TH = 512, 256
    for a, X, Y in sh:
        a = a[..., 3]; X, Y = X // 2, Y // 2
        for j in range(Y // TH, (Y + a.shape[0] - 1) // TH + 1):
            for i in range(X // TW, (X + a.shape[1] - 1) // TW + 1):
                t = tiles.setdefault((i, j), np.zeros((TH, TW), np.uint8)); y0, y1, x0, x1 = max(Y, j * TH), min(Y + a.shape[0], j * TH + TH), max(X, i * TW), min(X + a.shape[1], i * TW + TW); s = np.s_[y0 - j * TH:y1 - j * TH, x0 - i * TW:x1 - i * TW]; t[s] = np.maximum(t[s], a[y0 - Y:y1 - Y, x0 - X:x1 - X])
    return W, gates, [(t, i * TW * 2 / K, j * TH * 2 / K / SP) for (i, j), t in sorted(tiles.items()) if t.max() > 5], D
