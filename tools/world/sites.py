# -*- coding: utf-8 -*-
"""The sights of the hunting grounds: small places made by hand (a sheep pen with its hay, a windmill and its corn, a wreck on the beach), told in island/sites.json.

plan() finds for each the nearest ground where all its feet are free; the wood and what lies about is laid round them afterwards (island.py window). What a site is made of comes either from the
bundles of the woods (dress.kit) or from the village's (town.groups): a thing is told by its name alone. brush() sets the low bushes nobody is stopped by at the foot of rocks, trees and fences.
"""
import json, math, os
import numpy as np

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'island', 'sites.json')
MARKS = ('sign', 'cairn', 'cart', 'skull', 'bones', 'grave', 'camp', 'gibbet', 'shrine', 'fallen')
SIZE = {'0.9': '9', '1.1': '1'}


BEACH = ('부서진 배', '그물 틀', '떠밀려 온')      # they carry sand at their feet: only on the new sand (해안 바닥), never on the pebbles


def marks(D, which, zones, at, way, S, seed=64):
    """what a ground is known by ("상징" in sites.json) stands somewhere on every screen of it: groups out of its own list, a jittered grid over the whole ground, never two of one kind side by side, well away from the sights set down by hand"""
    r = np.random.default_rng(seed); out = []; put = [tuple(q['터']) for q in S]; h, w = which.shape
    for name, C in D.items():
        k = next((i + 1 for i, q in enumerate(zones) if q.get('n') == name), None)
        if not k: continue
        g = C['사이']; y, x = np.nonzero(which == k); last = {}
        if not len(y): continue
        for j, cz in enumerate(np.arange(y.min(), y.max(), g * 0.87)):
            for cx in np.arange(x.min() + (j % 2) * g / 2, x.max(), g):
                u, v = cx + r.uniform(-0.24, 0.24) * g, cz + r.uniform(-0.24, 0.24) * g; a, b = int(v), int(u)
                if not (0 <= a < h and 0 <= b < w) or which[a, b] != k: continue
                X, Z = u + at[0], v + at[1]
                if any(math.hypot(X - p, Z - q) < 0.72 * g for p, q in put): continue
                L = C['묶음']; i = max(range(len(L)), key=lambda i: min([90] + [math.hypot(X - p, Z - q) for p, q in last.get(i, ())]) + 30 * r.random()); last.setdefault(i, []).append((X, Z)); put.append((X, Z))
                out.append({'이름': f'{name} 상징 {len(out)}', '터': [X, Z], '가까이': 160, **({'이음': 1} if C.get('이음') else {}), **{e: q for e, q in L[i].items() if e != '설명'}})
    return out


def plan(T, HG, shut, way, sea, at, near, FIELD, sand=True, which=None, zones=()):
    """T: the kits' things by kind; HG: the village's groups; shut: a point a metre, where nothing may stand (closed land, water, cliffs, the village); way: metres to the edge of the nearest road; sea: metres to the open sea (99: far).
    Returns a dict: 'kit' [(name, thing, x, z)], 'town' [(group, x, z)] with x, z as pack() takes them (what is added to the bundle's own places), 'bare' [(x, z, r)], 'open' [(x, z, r)], 'paths' [[(x, z), ..]], 'fields' [[name, x, z, turn]]"""
    from town import box, sized
    with open(FILE, encoding='utf8') as h: S = json.load(h); D = S.get('상징', {}); S = S['자리']; S = S + (marks(D, which, zones, at, way, S) if which is not None else [])
    h, w = shut.shape; X0, Z0 = at; by = {}; mark = {}; out = dict(kit=[], town=[], bare=[], open=[], paths=[], fields=[], floor=[]); use = {}; lost = []; moved = []; done = []
    for q in T.values():
        for t in q:
            if 'name' in t: by.setdefault(t['name'], t)
    for k in MARKS: mark[k] = T.get(k, [])
    if not sand: S = [{**q, '물건': [e for e in q['물건'] if not e[0].startswith(BEACH)]} for q in S if not q.get('물가')]
    def feet(n):                             # the feet of a thing round the middle of them all, and what is to be added to its place for that
        n, _, m = n.partition('*'); f = float(m or 1)
        if n in mark or n in by: t = by.get(n) or (mark[n][0] if mark[n] else None); return None if t is None else ([[(u * f, v * f) for u, v in q] for q in t.get('foot') or []], 0, 0)
        if n in HG: g = HG[n]; b = box(g); u, v = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if b else (0, 0); return [[(a - u, c - v) for a, c in q] for p in g['r'] for q in p['q']], u, v
        return None
    def gap(A, B):                           # metres between two things' feet
        d = 99.0
        for P, Q in ((a, b) for a in A for b in B):
            for u, v in ((P, Q), (Q, P)):
                u, v = np.array(u, float), np.array(v, float); e = np.roll(v, -1, 0) - v
                for p in np.concatenate([u, (u + np.roll(u, -1, 0)) / 2]): t = (((p - v) * e).sum(1) / np.maximum((e * e).sum(1), 1e-9)).clip(0, 1); d = min(d, float(np.hypot(*(v + e * t[:, None] - p).T).min()))
        return d
    ROOMY = {}
    def roomy(q):                            # the things of a mark stand far enough from each other to walk between them: outward from the middle until there is room
        k = json.dumps(q['물건']); out = []
        if k in ROOMY: return ROOMY[k]
        done_ = []
        for n, dx, dz in q['물건']:
            f = feet(n); s = 1.0
            if f and f[0] and (dx or dz):
                while s < 4 and done_ and min(gap([[(u * 1.0 + dx * s, v + dz * s) for u, v in e] for e in f[0]], g) for g in done_) < 2.35: s += 0.06
            if f and f[0]: done_.append([[(u + dx * s, v + dz * s) for u, v in e] for e in f[0]])
            out.append([n, round(dx * s, 2), round(dz * s, 2)])
        ROOMY[k] = out; return out
    def free(q, ox, oz, hard):               # every foot on open ground, clear of roads and of the other sites
        for n, dx, dz in q['물건']:
            f = feet(n)
            if f is None: continue
            P = [(dx, dz)] + [(dx + u, dz + v) for e in f[0] for u, v in e]
            for u, v in P:
                a, b = int(oz + v - Z0), int(ox + u - X0)
                if not (1 <= a < h - 1 and 1 <= b < w - 1) or (shut[a, b] and not hard) or (way[a, b] < 1.6 and not hard): return False
        for n, dx, dz, *_ in q.get('밭', []):
            s = FIELD[n]
            for u in np.linspace(-s[0] / 2 - 1, s[0] / 2 + 1, 5):
                for v in np.linspace(-s[1] / 2 - 1, s[1] / 2 + 1, 5):
                    a, b = int(oz + dz + v - Z0), int(ox + dx + u - X0)
                    if not (0 <= a < h and 0 <= b < w) or shut[a, b] or way[a, b] < 1.6: return False
        return hard or all(math.hypot(ox - a, oz - b) > (20 if '가까이' in q else 26) for a, b in done)
    for q in S:
        x, z = q['터']; q = {**q, '물건': roomy(q)} if '가까이' in q else q
        if not near(x, z, 0): continue
        hard = bool(q.get('막힘')); best = None
        for i in range(1 if hard else q.get('가까이', 1500)):  # outward in a spiral
            r = 1.05 * math.sqrt(i) * 1.6; a = i * 2.39996; u, v = x + r * math.cos(a), z + r * math.sin(a); c = (int(np.clip(v - Z0, 0, h - 1)), int(np.clip(u - X0, 0, w - 1)))
            if q.get('물가') and abs(sea[c] - q['물가']) > 1.6: continue
            if free(q, u, v, hard): best = (u, v, r); break
        if not best: lost.append(q['이름']) if '가까이' not in q else None; continue
        ox, oz = round(best[0] * 4) / 4, round(best[1] * 4) / 4; done.append((ox, oz)); R = 0
        if best[2] > 8: moved.append((q['이름'], round(best[2])))
        for n, dx, dz in q['물건']:
            f = feet(n); base, _, m = n.partition('*')
            if f is None: lost.append(f"{q['이름']}: {n}"); continue
            px, pz = ox + dx, oz + dz; R = max(R, max([math.hypot(dx + u, dz + v) for e in f[0] for u, v in e] or [math.hypot(dx, dz)]))
            if base in by or base in mark:
                L = [by[base]] if base in by else mark[base]; t = max(L, key=lambda t: min([999] + [math.hypot(px - a, pz - b) for a, b in use.get(t['of'], ())])); use.setdefault(t['of'], []).append((px, pz)); out['kit'].append((t['n'] + SIZE.get(m, ''), t, round(px, 2), round(pz, 2)))
            else: out['town'].append((base, px - f[1], pz - f[2]))
            for e in f[0]:
                c = [sum(p[k] for p in e) / len(e) for k in (0, 1)]; out['open'].append((px + c[0], pz + c[1], (2.6 if '가까이' in q else 1.6) + max(math.hypot(p[0] - c[0], p[1] - c[1]) for p in e)))
            if not f[0]: out['open'].append((px, pz, 1.6))
        for n, dx, dz, *k in q.get('밭', []): s = FIELD[n]; out['fields'].append([n, round(ox + dx, 2), round(oz + dz, 2), *k]); out['open'] += [(ox + dx + u, oz + dz + v, 4.5) for u in np.arange(-s[0] / 2, s[0] / 2 + 1, 4) for v in np.arange(-s[1] / 2, s[1] / 2 + 1, 4)]
        if q.get('바닥'): out['floor'].append((q['바닥'], ox, oz, R + 3.5))
        if q.get('이음'): out.setdefault('knots', []).append((ox, oz, R))
        if q.get('맨땅'): out['bare'].append((ox, oz, q['맨땅']))
        for dx, dz in q.get('길', []):       # a path from here to the road, a little crooked
            a0, b0 = int(oz + dz - Z0), int(ox + dx - X0); r = 60; s = np.s_[max(0, a0 - r):a0 + r, max(0, b0 - r):b0 + r]; c = np.argwhere(way[s] < 0.5)
            if not len(c): continue
            c = c + [s[0].start, s[1].start]; d = np.hypot(c[:, 0] - a0 - 4, c[:, 1] - b0); a1, b1 = c[d.argmin()]; g = np.random.default_rng(int(abs(ox) + abs(oz))); L = max(1.0, math.hypot(a1 - a0, b1 - b0)); bend = 0.16 * L * (1 if g.random() < 0.5 else -1)
            out['paths'].append([(ox + dx + (b1 - b0) * t - (a1 - a0) / L * bend * math.sin(math.pi * t), oz + dz + (a1 - a0) * t + (b1 - b0) / L * bend * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)])
    K = out.pop('knots', []); g = np.random.default_rng(77); E = set()      # old cart tracks from one thing to the next, so that no screen of that ground is without a road
    for i, (a, b, r) in enumerate(K):
        for j in sorted((j for j in range(len(K)) if j != i), key=lambda j: math.hypot(K[j][0] - a, K[j][1] - b))[:3]:
            if math.hypot(K[j][0] - a, K[j][1] - b) < 74: E.add((min(i, j), max(i, j)))
    for i, j in sorted(E):
        (a, b, r), (c, d, s) = K[i], K[j]; L = math.hypot(c - a, d - b); u, v = (c - a) / L, (d - b) / L; bend = L * g.uniform(0.06, 0.2) * (1 if g.random() < 0.5 else -1); side = (r + 1.8, s + 1.8)      # it passes in front of the things, not through them
        p = [(a + (c - a) * t - v * bend * math.sin(math.pi * t) + 1.1 * math.sin(7 * t + i), b + side[0] * (1 - t) + side[1] * t + (d - b) * t + u * bend * math.sin(math.pi * t)) for t in np.linspace(0, 1, 12)]
        cell = [(int(np.clip(z - Z0, 0, h - 1)), int(np.clip(x - X0, 0, w - 1))) for x, z in p]
        if sum(bool(shut[q]) for q in cell) > 1: continue
        out['paths'].append(p); out['open'] += [(x, z, 1.9) for x, z in p]
    print(f"볼거리 {len(done)}곳, 물건 {len(out['kit'])}+{len(out['town'])}, 멀리 옮긴 것 {moved}, 못 놓은 것 {lost}"); return out


def bare_ground(S, w, h, at, N):
    """how far the ground round a site is trodden bare (0..1), a point a metre; the paths too"""
    import groundplan
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += at[0]; y += at[1]; r = N(5, 141) - 0.5; m = N(12, 142); a = np.zeros((h, w), np.float32)
    for u, v, q in S['bare']: d = np.hypot(x - u, (y - v) * 1.1) - q; a = np.maximum(a, groundplan.S(2.6, -1.6, d + 5 * r + 3 * (m - 0.5)) * (0.72 + 0.4 * groundplan.S(0.36, 0.62, m)))
    for q in S['paths']: d = groundplan.dist(h, w, at, q, far=6); a = np.maximum(a, 1.0 * groundplan.S(2.5, 0.9, d + 1.6 * r + 0.8 * (m - 0.5)))
    return a.clip(0, 1)


def tide(T, sea, shut, at, used, seed=91):
    """what the tide left: along the whole shore, two to four metres from the water, twigs and now and then a trunk; far apart and never evenly"""
    r = np.random.default_rng(seed); D = {}; out = []; put = [(a, b) for _, _, a, b in used]
    for q in T.values():
        for t in q:
            if str(t.get('name', '')).startswith('떠밀려 온'): D.setdefault('잔가지' if '잔가지' in t['name'] else '나무', []).append(t)
    if not D: return out
    c = np.argwhere((sea > 2.4) & (sea < 4.6) & ~shut); r.shuffle(c); last = {}
    for a, b in c:
        x, z = b + at[0], a + at[1]; k = '나무' if r.random() < 0.34 else '잔가지'
        if any((x - u) ** 2 + (z - v) ** 2 < (15 + 16 * ((u * 7 + v * 3) % 1)) ** 2 for u, v in put): continue
        t = max(D[k], key=lambda t: min([999] + [math.hypot(x - u, z - v) for u, v in last.get(t['of'], ())]) + 6 * r.random())
        if any((x - u) ** 2 + (z - v) ** 2 < 50 ** 2 for u, v in last.get(t['of'], ())): continue
        P = [(a + v, b + u) for e in t.get('foot') or [] for u, v in e]
        if any(not (0 <= i < shut.shape[0] and 0 <= j < shut.shape[1]) or shut[int(i), int(j)] for i, j in P): continue
        last.setdefault(t['of'], []).append((x, z)); put.append((x, z)); out.append((t['n'], t, float(x), float(z)))
    return out


def dunes(T, edge, shut, at, seed=77):
    """reed grass where the sand ends in the green, in loose groups: edge (0..1), how much of the one lies over the other there"""
    from dress import Same
    r = np.random.default_rng(seed); out = []; same = Same(); mid = []; K = T.get('dune', [])
    if not K: return out
    c = np.argwhere((edge > 0.25) & (edge < 0.85) & ~shut); r.shuffle(c)
    for a, b in c:
        x, z = b + at[0], a + at[1]
        if any((x - u) ** 2 + (z - v) ** 2 < q * q for u, v, q in mid): continue
        mid.append((x, z, r.uniform(9, 24))); t0 = r.random() * 6.28
        for i in range(int(r.integers(1, 5))):
            d = 0 if i == 0 else r.uniform(1.8, 4.2); u, v = x + math.cos(t0 + 1.9 * i) * d, z + math.sin(t0 + 1.9 * i) * d * 0.8; j = (int(v - at[1]), int(u - at[0]))
            if not (0 <= j[0] < shut.shape[0] and 0 <= j[1] < shut.shape[1]) or shut[j]: continue
            t = max(K, key=lambda t: (min(60, same.near(t['of'], u, v)), r.random()))
            if same.near(t['of'], u, v) > 7: same.add(t['of'], u, v); out.append((t['n'], t, round(float(u), 2), round(float(v), 2)))
    return out


def straw(T, L, shut, way, wet, at, keep, dry, much, wide, field, seed=91, fences=(), plants=None):
    """dry grass, knee high: at the foot of what stands in the open, along the roads, and in long bands that follow the dry patches of the ground. Between two bands the ground is free for fighting. dry (0..1): gold or green; much (0..1): how many; wide (0..1): where the wide stands may be (not where small animals live: they would be lost in them); field: a slow noise the bands run along; plants: how much of the other plants each place has {heath, flower, fern: (0..1)}"""
    from dress import Same
    r = np.random.default_rng(seed); K = {}; out = []; h, w = shut.shape; same = Same(); spots = Same()
    for k in ('tuft', 'clump'):
        for t in T.get(k, []): K.setdefault((k, t['like'][0]), []).append(t)
    for t in T.get('swath', []): K.setdefault(('swath', t['like'][0]), {}).setdefault(t['at'], []).append(t)
    for k in ('heath', 'flower', 'fern', 'nettle'):
        if T.get(k): K[(k, None)] = T[k]
    if not K: return out
    LEAST = {'tuft': 2.2, 'clump': 4.5, 'swath': 8.0, 'heath': 6.0, 'flower': 6.0, 'fern': 5.0, 'nettle': 5.0}; ROOM = {'tuft': 0.5, 'clump': 1.15, 'swath': 2.9, 'heath': 1.7, 'flower': 1.5, 'fern': 1.5, 'nettle': 1.5}; put_ = {}
    def put(k, c, x, z, least=None):
        a, b = int(z - at[1]), int(x - at[0])
        if not (2 <= a < h - 2 and 2 <= b < w - 2) or shut[a, b] or wet[a, b] or keep[a, b] or way[a, b] < {'tuft': 0.3, 'clump': 0.9, 'swath': 2.2}.get(k, 1.4): return False
        i, j = int(x // 4), int(z // 4)
        if any(math.hypot((x - u) * 0.9, z - v) < (ROOM[k] + q) * 0.62 + 0 for m in (-1, 0, 1) for n in (-1, 0, 1) for u, v, q, e in put_.get((i + m, j + n), ())): return False
        S = K[(k, c)]; N = list(S) if k == 'swath' else S; of = (lambda t: t) if k == 'swath' else (lambda t: t['of']); t = max(N, key=lambda t: (min(24, same.near(of(t), x, z)), r.random()))
        if same.near(of(t), x, z) < (least or LEAST[k]): return False
        same.add(of(t), x, z); put_.setdefault((i, j), []).append((x, z, ROOM[k], k)); f = ('', '9', '1')[int(r.integers(3))] if k != 'swath' else ''
        for q in S[t] if k == 'swath' else [t]: out.append((q['n'] + f, q, round(float(x), 2), round(float(z + q['dz']), 2)))
        return True
    def hue(x, z): a, b = min(h - 1, max(0, int(z - at[1]))), min(w - 1, max(0, int(x - at[0]))); g = '금' if dry[a, b] > 0.5 or much[a, b] > 0.8 else '풀'; return g if r.random() < 0.77 else ('풀' if g == '금' else '금')
    def inn(x, z, a): i, j = int(z - at[1]), int(x - at[0]); return a[i, j] if 0 <= i < h and 0 <= j < w else 0
    A = [(x, z, max([math.hypot(u, v) for q in t.get('foot') or [] for u, v in q] or [0.7]), t['k']) for _, t, x, z in L if t['k'] in ('stone', 'earth', 'big', 'dead', 'old', 'log', 'fallen', 'small', 'bush', 'cairn', 'grave', 'lamp', 'post')] + [(x, z, 0.8, 'fence') for x, z in fences]
    # ---- the plant each ground is known by: heath by its stones, ferns and nettles in the shade of rocks and bushes, flowers in beds of their own, about one to a screen: thick in the middle, a few strayed ones round it
    if plants:
        F, H, B = plants['fern'], plants['heath'], plants['flower']
        for i in r.permutation(len(A)):
            x, z, q = (float(v) for v in A[i][:3]); m = inn(x, z, F); t0 = r.uniform(-0.6, 2.2)
            if r.random() < m * 0.85:
                k = 'fern' if r.random() < 0.55 else 'nettle'; turn = r.choice((-1, 1)); d = q * 0.85 + r.uniform(0.9, 1.4)
                for j in range(int(r.integers(2, 6))):
                    t = t0 + turn * j * 2.1 / (d + 0.6); put(k, None, x + math.cos(t) * d, z + math.sin(t) * d * 0.85)
                    if r.random() < 0.35: k = 'nettle' if k == 'fern' else 'fern'
            elif A[i][3] in ('stone', 'earth') and r.random() < inn(x, z, H) and spots.near('h', x, z) > 15:
                spots.add('h', x, z)
                for j in range(int(r.integers(1, 4))): t = t0 + j * r.uniform(1.0, 1.7); d = q * 0.85 + r.uniform(0.9, 2.2); put('heath', None, x + math.cos(t) * d, z + math.sin(t) * d * 0.85)
        def bed(k, c, x, z, R, n, least):
            for j in range(n):
                q = R * r.random() ** (0.8 if j < n * 0.75 else 0.2) * (1.0 if j < n * 0.75 else 1.35); t = r.random() * 6.28; put(k, c, x + math.cos(t) * q, z + math.sin(t) * q * 0.8, least)
        for k, M, gap_ in (('flower', B, 14), ('gold', np.where(much > 0.8, 0.85, 0) * (plants['flower'] < 0.05), 14)):
            c = np.argwhere((M > 0.05) & ~shut & (way > 5)); r.shuffle(c)
            for a, b in c[:len(c) // 8]:
                x, z = b + at[0] + r.random(), a + at[1] + r.random(); m = min(1.0, M[a, b] * 1.1)
                if spots.near(k, x, z) < gap_ * r.uniform(0.85, 1.4) / max(0.45, m) ** 0.7 or r.random() > 0.3 + m: continue
                spots.add(k, x, z); R = r.uniform(3.2, 6.6)
                if k == 'flower': bed('flower', None, x, z, R, int(R * R * 1.9), 2.0); bed('tuft', hue(x, z), x, z, R * 1.2, int(R * 2.2), 1.4)
                else: bed('clump', '금', x, z, R, int(R * R * 1.1), 2.6); bed('tuft', '금', x, z, R * 1.25, int(R * 3), 1.4)
        for k, M, gap_ in (('heath', H, 13), ('fern', F, 13)):
            c = np.argwhere((M > 0.05) & ~shut & (way > 2)); r.shuffle(c)
            for a, b in c[:len(c) // 12]:
                x, z = b + at[0] + r.random(), a + at[1] + r.random()
                if spots.near(k[0], x, z) < gap_ * r.uniform(0.7, 1.5) or r.random() > M[a, b]: continue
                spots.add(k[0], x, z); t0 = r.random() * 6.28
                for j in range(int(r.integers(2, 6))): d = 0 if j == 0 else r.uniform(2.0, 4.4); put(k, None, x + math.cos(t0 + 2.0 * j) * d, z + math.sin(t0 + 2.0 * j) * d * 0.85)
    # ---- bands
    gz, gx = np.gradient(field.astype(np.float32)); c = np.argwhere(~shut & ((np.min([np.abs(field - q) for q in (0.36, 0.5, 0.64)], axis=0) < 0.012) | (much > 0.8) & (np.min([np.abs(field - q) for q in (0.43, 0.57)], axis=0) < 0.012)) & (way > 3) & (much > 0.05)); r.shuffle(c)
    for a, b in c[:len(c) // 2]:
        m = much[a, b]
        if spots.near('b', b, a) < 24 - 13 * m or r.random() > 0.25 + 0.75 * m: continue
        x, z = float(b), float(a); s = 1 if r.random() < 0.5 else -1; run = 0.0; long = r.uniform(7, 13 + 11 * m); first = True
        while run < long:
            i, j = int(z), int(x)
            if not (3 <= i < h - 3 and 3 <= j < w - 3): break
            u, v = gx[i, j], gz[i, j]; n = math.hypot(u, v) or 1; tx, tz = -v / n * s, u / n * s; nx, nz = u / n, v / n; thin = 1 - abs(2 * run / long - 1) ** 2; spots.add('b', x, z); X, Z = x + at[0], z + at[1]; o = r.normal(0, 0.9); mid = thin > 0.35
            if mid and inn(X, Z, wide) > 0.5 and r.random() < 0.8 and put('swath', hue(X, Z), X + nx * o, Z + nz * o): go = r.uniform(3.3, 4.6)
            else: put('clump', hue(X, Z), X + nx * o, Z + nz * o); go = r.uniform(1.5, 2.6)
            if mid and r.random() < 0.75: q = o + r.choice((-1, 1)) * r.uniform(1.5, 2.6); put('clump', hue(X, Z), X + nx * q + tx * go / 2, Z + nz * q + tz * go / 2)
            for _ in range(int(r.integers(1, 4))): q = r.normal(0, 2.6); e = r.uniform(-1, 1) * go; put('tuft', hue(X, Z), X + nx * q + tx * e, Z + nz * q + tz * e)
            x += tx * go; z += tz * go; run += go
        for _ in range(3): put('tuft', hue(x + at[0], z + at[1]), x + at[0] + r.normal(0, 2), z + at[1] + r.normal(0, 1.6))
    # ---- at the foot of things
    for i in r.permutation(len(A)):
        x, z, q = (float(v) for v in A[i][:3]); m = inn(x, z, much)
        if r.random() > 0.35 + 0.6 * m: continue
        t0 = r.random() * 6.28; g = hue(x, z)
        for j in range(int(r.integers(1, 3 + (q > 1.4)))): t = t0 + j * r.uniform(0.7, 1.2); d = q * 0.85 + r.uniform(0.5, 1.0); put('clump', g if r.random() < 0.8 else hue(x, z), x + math.cos(t) * d, z + math.sin(t) * d * 0.85)
        for j in range(int(r.integers(2, 6))): t = t0 + r.uniform(-0.9, 2.4); d = q * 0.85 + r.uniform(0.3, 2.6); put('tuft', hue(x, z), x + math.cos(t) * d, z + math.sin(t) * d * 0.85)
    # ---- along the roads, in lots
    gap = np.asarray(field[::-1, ::-1]) if field.shape == way.shape else field; c = np.argwhere((way > 0.4) & (way < 2.6) & ~shut); r.shuffle(c); here = Same()
    for a, b in c[:len(c) // 3]:
        if gap[a, b] < 0.47 or here.near('r', b, a) < 4.8: continue
        here.add('r', b, a); x, z = b + at[0] + r.random(), a + at[1] + r.random(); r.random() < 0.7 and put('clump', hue(x, z), x, z)
        for _ in range(int(r.integers(2, 5))): put('tuft', hue(x, z), x + r.normal(0, 1.5), z + r.normal(0, 1.1))
    return out


def lamps(T, roads, shut, way, wet, at, keep, lights, where, seed=95):
    """old lamp posts beside the roads: sixteen to thirty metres apart, never like the milestones of a highway; of five about one is out and one has lost its lamp. At most three lit ones on a screen and ten lights in all (lights: those that are there already). where (0..1): the grounds that have them"""
    from dress import Same
    r = np.random.default_rng(seed); out = []; lit = []; mid = []; K, E = T.get('lamp', []), T.get('post', []); h, w = shut.shape; same = Same()
    if not K: return out
    see = lambda P, x, z: sum(abs(u - x) < 48 and abs(v - z) < 56 for u, v in P)
    for o in roads:
        P = np.array(o['점'], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = r.uniform(4, 14); side = 1
        while t < s[-1] - 2:
            i = min(len(P) - 2, int(np.searchsorted(s, t, 'right')) - 1); e = (P[i + 1] - P[i]) / max(1e-6, s[i + 1] - s[i]); p = P[i] + e * (t - s[i]); side = side if r.random() < 0.35 else -side; t += r.uniform(17, 31)
            for q in (side, -side):
                d = o['폭'] / 2 + r.uniform(0.9, 1.7); x, z = p[0] - e[1] * d * q, p[1] + e[0] * d * q; a, b = int(z - at[1]), int(x - at[0])
                if not (3 <= a < h - 3 and 3 <= b < w - 3) or where[a, b] < 0.5 or r.random() > where[a, b] + 0.2 or shut[a - 1:a + 2, b - 1:b + 2].any() or wet[a, b] or keep[a, b] or way[a, b] < 0.7 or any(math.hypot(x - u, z - v) < 15 for u, v in mid): continue
                k = r.random(); on = k < 0.62 and see(lit, x, z) < 2 and see(lit + lights, x, z) < 10; S = E if k > 0.8 else K; u = max(S, key=lambda u: (min(60, same.near(u['of'], x, z)), r.random())); same.add(u['of'], x, z); mid.append((x, z)); on and lit.append((x, z)); out.append((u['lit'] if on else u['n'], u, round(float(x), 2), round(float(z), 2))); break
    return out


def wrack(LT, sea, shut, at, seed=83):
    """weed and shells where the tide turned, two to seven metres from the water: long ones only where the shore runs across the screen as they do. [(name, x, z)]"""
    r = np.random.default_rng(seed); names = {n: k for k, n in LT['laid'].items() if n in LT.get('beach', [])}; out = []; put = []; gz, gx = np.gradient(sea)
    if not names: return out
    c = np.argwhere((sea > 1.8) & (sea < 7.5) & ~shut); r.shuffle(c)
    for a, b in c:
        x, z = b + at[0] + r.random(), a + at[1] + r.random(); d = sea[a, b]
        if any((x - u) ** 2 + (z - v) ** 2 < q * q for u, v, q, _ in put): continue
        flat = abs(gz[a, b]) > 1.6 * abs(gx[a, b]); L = [n for n, k in names.items() if (flat or not ('줄' in k or '물자국' in k)) and (('물자국' in k) <= (d < 3.6)) and (('조개' in k) <= (d > 2.4))]
        L = [n for n in L if not any(m == n and (x - u) ** 2 + (z - v) ** 2 < 30 ** 2 for u, v, _, m in put)]
        if not L: continue
        n = L[int(r.integers(len(L)))]; put.append((x, z, r.uniform(2.2, 9), n)); out.append((n, round(float(x), 2), round(float(z), 2)))
    return out


def brush(T, L, shut, way, wet, at, keep, seed=57, share=0.4, fences=(), many=None):
    """low bushes, in twos and threes at the foot of what stands in the open (rocks, trees, logs, fences), a dry one where grass and earth meet. Nobody is stopped by them. The same picture is never twice on a screen. fences: more places to stand by [(x, z)]"""
    from dress import Same
    r = np.random.default_rng(seed); K = {k: T.get(k, []) for k in ('brush', 'thorn', 'dry')}; same = Same(); out = []; h, w = shut.shape
    if not any(K.values()): return out
    def put(k, x, z):
        a, b = int(z - at[1]), int(x - at[0])
        if not (0 <= a < h and 0 <= b < w) or wet[a, b] or keep[a, b] or way[a, b] < (3 if k == 'thorn' else 0.6): return False
        S = sorted(((min(2.0, same.off(t['of'], x, z)) + 0.1 * r.random(), i, t) for i, t in enumerate(K[k]) if same.off(t['of'], x, z) >= 1), reverse=True)
        if not S: return False
        t = S[0][2]; same.add(t['of'], x, z); out.append((t['n'] + ('', '9', '1')[int(r.integers(3))], t, round(float(x), 2), round(float(z), 2))); return True
    spots = [(x, z, max([math.hypot(u, v) for q in t.get('foot') or [] for u, v in q] or [0.8]), t['k']) for _, t, x, z in L if t['k'] in ('stone', 'earth', 'big', 'dead', 'old', 'log', 'fallen', 'small', 'cairn', 'grave')]; r.shuffle(spots)
    for x, z, q, k in [(float(a), float(b), float(c), d) for a, b, c, d in spots] + [(x, z, 0.6, 'fence') for x, z in fences]:
        a, b = int(z - at[1]), int(x - at[0])
        if not (0 <= a < h and 0 <= b < w) or shut[a, b] or r.random() > share: continue
        t0 = r.uniform(-0.5, 3.6); n = int(r.integers(2, 4)); kind = 'thorn' if r.random() < 0.3 else 'dry' if way[a, b] < 7 and r.random() < 0.7 else 'brush'
        for i in range(n): t = t0 + i * r.uniform(0.55, 1.0); d = q * 0.8 + r.uniform(0.7, 1.7); put(kind if i == 0 or r.random() < 0.5 else ('brush', 'dry')[int(r.integers(2))], x + math.cos(t) * d, z - math.sin(t) * d * 0.8 + 0.4)
    for _ in range(int(h * w / 2200) if many is not None else 0):      # out in the open, in beds: many tells how many of them this ground has (0..1)
        a, b = int(r.integers(h)), int(r.integers(w)); x, z = b + at[0], a + at[1]
        if shut[a, b] or way[a, b] < 5 or r.random() > many[a, b]: continue
        k = ('brush', 'dry', 'thorn')[int(r.choice(3, p=(0.55, 0.3, 0.15)))]; n = int(r.integers(2, 5)); t0 = r.random() * 6.28
        for i in range(n): d = 0 if i == 0 else r.uniform(1.5, 3.4); put(k if r.random() < 0.7 else 'brush', x + math.cos(t0 + 2.1 * i) * d, z + math.sin(t0 + 2.1 * i) * d * 0.8)
    for _ in range(int(h * w / 9000)):       # by themselves where a road's earth ends in grass
        a, b = int(r.integers(h)), int(r.integers(w))
        if 1.2 < way[a, b] < 3.4 and not shut[a, b]: put('dry', b + at[0], a + at[1])
    return out


def snug(L, spots, kept):
    """a gap one can hardly pass: the smaller of the two things is pushed up to the other. What finds no room there and belongs to no site is left out. L: [(name, thing, x, z)], changed in place"""
    def rim(q): t, x, z = q[1:4]; return np.concatenate([np.concatenate([np.linspace(e[i], e[(i + 1) % len(e)], 9)[:-1] for i in range(len(e))]) for e in t['foot'] if len(e) > 2] or [np.zeros((1, 2))]) + (x, z)
    def gap(a, b): d = np.hypot(*(a[:, None] - b[None]).transpose(2, 0, 1)); i, j = np.unravel_index(d.argmin(), d.shape); return float(d[i, j]), b[j] - a[i]
    size = lambda q: max(math.hypot(u, v) for e in q[1]['foot'] for u, v in e); moved = gone = 0; left = []
    for a, b, *out in spots:
        if out and out[0][0] == '+':   # said by hand: another like the nearest of its kind stands here
            q = min((q for q in L if q[0].startswith(out[0][1:])), key=lambda q: math.hypot(q[2] - a, q[3] - b)); L.append((q[0], q[1], a, b)); continue
        if out:                              # said by hand: this one goes, if it still stands there (never a numbered thing of the village's bundles: their numbers change)
            assert not out[0].startswith('harben'); q = min((q for q in L if q[0].startswith(out[0])), key=lambda q: math.hypot(q[2] - a, q[3] - b)); near_ = math.hypot(q[2] - a, q[3] - b) < 5
            if near_: L.remove(q); gone += 1
            else: left.append((a, b, out[0]))
            continue
        C = [(i, rim(L[i])) for i in range(len(L)) if L[i][1].get('foot') and math.hypot(L[i][2] - a, L[i][3] - b) < 14]; C = sorted([(float(np.hypot(*(R - (a, b)).T).min()), i, R) for i, R in C], key=lambda q: q[0]); two = [q for q in C if q[0] < 1.9][:2]
        if len(two) < 2: left.append((a, b)); continue
        two.sort(key=lambda q: size(L[q[1]])); done = False
        for (_, i, R), (_, j, S) in (two, two[::-1]):
            d, v = gap(R, S)
            # a length of a fence stays with its neighbours; one that stands alone may be moved
            if d > 2.2 or d < 0.3 or ('wall' in L[i][0] or L[i][1].get('c') == 'wall') and any(gap(R, Q)[0] < 0.35 for _, m, Q in C if m != i): continue
            for w in (v / d * (d - 0.22), -v / d * (2.15 - d)):   # up to it, or if no room is there, clear of it
                R2 = R + w
                if all(gap(R2, Q)[0] > 0.12 and not 0.4 < gap(R2, Q)[0] < 1.8 for _, m, Q in C if m not in (i, j) and abs(Q[:, 0] - R2[:, 0].mean()).min() < 6):
                    n, t, x, z = L[i][:4]; L[i] = (n, t, round(x + float(w[0]), 2), round(z + float(w[1]), 2), *L[i][4:]); moved += 1; done = True; break
            if done: break
        if not done:
            c = [q[1] for q in two if (L[q[1]][0], L[q[1]][2], L[q[1]][3]) not in kept]
            if c: L.pop(c[0]); gone += 1
            else: left.append((a, b))
    print(f'좁은 틈: 붙인 것 {moved}개, 뺀 것 {gone}개, 그대로 둔 자리 {left}')
