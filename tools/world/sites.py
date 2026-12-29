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


def plan(T, HG, shut, way, sea, at, near, FIELD, sand=True):
    """T: the kits' things by kind; HG: the village's groups; shut: a point a metre, where nothing may stand (closed land, water, cliffs, the village); way: metres to the edge of the nearest road; sea: metres to the open sea (99: far).
    Returns a dict: 'kit' [(name, thing, x, z)], 'town' [(group, x, z)] with x, z as pack() takes them (what is added to the bundle's own places), 'bare' [(x, z, r)], 'open' [(x, z, r)], 'paths' [[(x, z), ..]], 'fields' [[name, x, z, turn]]"""
    from town import box, sized
    with open(FILE, encoding='utf8') as h: S = json.load(h)['자리']
    h, w = shut.shape; X0, Z0 = at; by = {}; mark = {}; out = dict(kit=[], town=[], bare=[], open=[], paths=[], fields=[]); use = {}; lost = []; moved = []; done = []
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
        return hard or all(math.hypot(ox - a, oz - b) > 26 for a, b in done)
    for q in S:
        x, z = q['터']
        if not near(x, z, 0): continue
        hard = bool(q.get('막힘')); best = None
        for i in range(1 if hard else 1500):  # outward in a spiral
            r = 1.05 * math.sqrt(i) * 1.6; a = i * 2.39996; u, v = x + r * math.cos(a), z + r * math.sin(a); c = (int(np.clip(v - Z0, 0, h - 1)), int(np.clip(u - X0, 0, w - 1)))
            if q.get('물가') and abs(sea[c] - q['물가']) > 1.6: continue
            if free(q, u, v, hard): best = (u, v, r); break
        if not best: lost.append(q['이름']); continue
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
                c = [sum(p[k] for p in e) / len(e) for k in (0, 1)]; out['open'].append((px + c[0], pz + c[1], 1.6 + max(math.hypot(p[0] - c[0], p[1] - c[1]) for p in e)))
            if not f[0]: out['open'].append((px, pz, 1.6))
        for n, dx, dz, *k in q.get('밭', []): s = FIELD[n]; out['fields'].append([n, round(ox + dx, 2), round(oz + dz, 2), *k]); out['open'] += [(ox + dx + u, oz + dz + v, 4.5) for u in np.arange(-s[0] / 2, s[0] / 2 + 1, 4) for v in np.arange(-s[1] / 2, s[1] / 2 + 1, 4)]
        if q.get('맨땅'): out['bare'].append((ox, oz, q['맨땅']))
        for dx, dz in q.get('길', []):       # a path from here to the road, a little crooked
            a0, b0 = int(oz + dz - Z0), int(ox + dx - X0); r = 60; s = np.s_[max(0, a0 - r):a0 + r, max(0, b0 - r):b0 + r]; c = np.argwhere(way[s] < 0.5)
            if not len(c): continue
            c = c + [s[0].start, s[1].start]; d = np.hypot(c[:, 0] - a0 - 4, c[:, 1] - b0); a1, b1 = c[d.argmin()]; g = np.random.default_rng(int(abs(ox) + abs(oz))); L = max(1.0, math.hypot(a1 - a0, b1 - b0)); bend = 0.16 * L * (1 if g.random() < 0.5 else -1)
            out['paths'].append([(ox + dx + (b1 - b0) * t - (a1 - a0) / L * bend * math.sin(math.pi * t), oz + dz + (a1 - a0) * t + (b1 - b0) / L * bend * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)])
    print(f"볼거리 {len(done)}곳, 물건 {len(out['kit'])}+{len(out['town'])}, 멀리 옮긴 것 {moved}, 못 놓은 것 {lost}"); return out


def bare_ground(S, w, h, at, N):
    """how far the ground round a site is trodden bare (0..1), a point a metre; the paths too"""
    import groundplan
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += at[0]; y += at[1]; r = N(5, 141) - 0.5; m = N(12, 142); a = np.zeros((h, w), np.float32)
    for u, v, q in S['bare']: d = np.hypot(x - u, (y - v) * 1.1) - q; a = np.maximum(a, groundplan.S(2.6, -1.6, d + 5 * r + 3 * (m - 0.5)) * (0.72 + 0.4 * groundplan.S(0.36, 0.62, m)))
    for q in S['paths']: d = groundplan.dist(h, w, at, q, far=6); a = np.maximum(a, 0.9 * groundplan.S(2.0, 0.5, d + 1.4 * r))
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
