# The island dressed (GROUND.md, "띠"): shores of baked strips, cliffs of baked lengths, woods and rocks where nobody walks. island.py calls it, piece by piece, on its own pictures of the land.
import json, math, os, pickle, hashlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import strips

SP = strips.SP


def one(a): L, Q, closed, kw = a; return strips.chain(L, Q, closed, **kw)


def shore(water, sea, at, lake_dir, sea_dir, cache, near=0.10, threads=4):
    """water, sea: a point a metre (sea: near the open sea). Every shore is laid with strips; returns the pieces (name, picture, x, z) and the water as it lies now"""
    from island import rings
    h, w = water.shape; A, da = strips.pieces(lake_dir, '물가 자료.json'); B, db = strips.pieces(sea_dir, '물가 자료.json')
    Q = [{**p, 'kind': 0} for p in A] + [{**p, 'kind': 1} for p in B]; bank = (da['기슭'], db['기슭']); F = 1 - water.astype(np.float32)
    for _ in range(6):
        for ax in (0, 1): F = (np.roll(F, 1, ax) + 2 * F + np.roll(F, -1, ax)) / 4
    F[:2] = F[-2:] = 0; F[:, :2] = F[:, -2:] = 0; jobs = []; small = []; area = lambda L: abs(np.dot(L[:, 0], np.roll(L[:, 1], 1)) - np.dot(L[:, 1], np.roll(L[:, 0], 1))) / 2
    for L in rings(F):
        if np.hypot(*(L[0] - L[-1])) > 3 or area(L) < 500: small.append(L); continue
        L = strips.calm(strips.even(L, 1.0), 6, True); g = lambda q: sea[np.clip(int(q[1]), 0, h - 1), np.clip(int(q[0]), 0, w - 1)]; on = np.mean([g(q) for q in L[::5]])
        k = np.array([g(q) for q in L], bool); m = 25; k = np.convolve(np.r_[k[-m:], k, k[:m]].astype(float), np.ones(2 * m + 1) / (2 * m + 1), 'valid') > 0.5      # the open sea has its own shore; it does not change with every bay
        jobs.append((L, Q, True, dict(want=k.astype(int), near=near)))
    key = hashlib.md5(pickle.dumps([(a[0], a[3]['want'], near) for a in jobs]) + open(strips.__file__, 'rb').read() + open(__file__, 'rb').read() + b''.join(open(os.path.join(d, '물가 자료.json'), 'rb').read() for d in (lake_dir, sea_dir))).hexdigest(); f = os.path.join(cache, 'shore.pkl')
    if os.path.exists(f):
        o = pickle.load(open(f, 'rb'))
        if o['key'] == key: return o
    with ProcessPoolExecutor(threads) as X: R = list(X.map(one, jobs))
    out = []; bad = []; poly = []
    for (L, _, _, kw), (ch, far, slip) in zip(jobs, R):
        if ch is None: bad.append([round(float(v)) for v in L[0] + at]); poly.append((L, kw['want'])); continue
        l = strips.line(ch); poly.append((l, np.array([ch[min(len(ch) - 1, i // 6)][0]['kind'] for i in range(len(l))]))); out += [(p['kind'], p['n'], float(x + at[0]), float(z + at[1])) for p, x, z in ch]
    # the water as the strips lay it: land inside a ring that has the water outside, and the other way round, the widest first
    im = Image.new('L', (2 * w, 2 * h), 255); d = ImageDraw.Draw(im); q = Image.new('L', (2 * w, 2 * h), 255); e = ImageDraw.Draw(q); q2 = Image.new('L', (2 * w, 2 * h), 255); e2 = ImageDraw.Draw(q2); sg = lambda L: (np.dot(L[:, 0], np.roll(L[:, 1], -1)) - np.dot(L[:, 1], np.roll(L[:, 0], -1))) / 2
    for l, k in sorted(poly, key=lambda a: -abs(sg(a[0]))):
        wet = sg(l) > 0                        # clockwise on the screen: the water, on its right hand, is inside
        P = [(float(a * 2 + 1), float(b * 2 + 1)) for a, b in l]; d.polygon(P, fill=255 if wet else 0); e.polygon(P, fill=255 if wet else 0); e2.polygon(P, fill=255 if wet else 0)
    for l, k in poly:                          # shut from where it is half a metre deep
        for i in range(len(l) - 1): a, b = l[i] * 2 + 1, l[i + 1] * 2 + 1; r = 2 * bank[int(k[i])]; e.line([tuple(a), tuple(b)], fill=0, width=int(round(2 * r))); e.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=0)
        for i in range(len(l) - 1): a, b = l[i] * 2 + 1, l[i + 1] * 2 + 1; r = 2.6; e2.line([tuple(a), tuple(b)], fill=0, width=5); e2.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=0)      # and drawn from about 1.3 m in: the strips have the edge themselves
    small_ = lambda im: np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255; o = dict(key=key, pieces=out, water=small_(im), deep=small_(q), drawn=small_(q2), bad=bad, small=len(small), n=len(jobs), far=[None if c is None else round(f_, 1) for c, f_, _ in R], twice=sum(strips.twice(c) for c, _, _ in R if c), beside=sum(strips.beside(c) for c, _, _ in R if c)); pickle.dump(o, open(f, 'wb')); return o


def cliffs(L, folder, at, ok, low=24.0, step=3.4):
    """L: the lines of island.lines(). Those that face the screen are covered with whole lengths, side by side from the left: a length is never cut, the line gives way to it. ok(x, z): may a cliff's foot lie here"""
    with open(os.path.join(folder, '벼랑 자료.json'), encoding='utf8') as h: D = json.load(h)['띠']
    N = list(D); out = []; left = 0.0; base = {n: float(np.mean([q[1] for q in D[n]['밑줄']])) for n in N}
    for l in L:
        if l['보임'] != '앞' or l['물가']: continue
        P = np.array(l['점']); x0, x1 = P[:, 0].min(), P[:, 0].max()
        if x1 - x0 < low * 0.8: left += x1 - x0; continue
        X = np.arange(x0, x1 + 1); o = np.argsort(P[:, 0]); Z = np.interp(X, P[o, 0], P[o, 1]); best = [(0.0, 0.0, None, None)]; done = []          # cost, how far along, the last length (name, x, z), link
        for _ in range(60):
            new = {}
            for c, s, last, link in best:
                for n in N:
                    if last and n in [q for q in names(link, 2)]: continue
                    e = s + D[n]['길이']
                    if e > x1 - x0 + 7: continue
                    z = Z[int(s):int(min(e, len(Z) - 1)) + 1]
                    if not len(z): continue
                    m = float(np.median(z)) - base[n]
                    if last: m = min(max(m, last[2] - step), last[2] + step)
                    q = (n, x0 + s, m); r = float(np.abs(z - m - base[n]).mean()); k = (n, round(e / 2), round(m)); v = (c + 0.6 * r * r + (0.5 * abs(m - last[2]) if last else 0), e, q, (link, q))
                    if r > 6: continue
                    if k not in new or v[0] < new[k][0]: new[k] = v
            if not new: break
            best = sorted(new.values(), key=lambda v: v[0] - v[1] * 0.4)[:80]; done += best
        if not done: left += x1 - x0; continue
        c, e, _, link = min(done, key=lambda v: v[0] - v[1] * 1.2); left += max(0, x1 - x0 - e); run = []
        while link: run.append(link[1]); link = link[0]
        run = run[::-1]; s = max(0, (x1 - x0 - e) / 2)
        out.append([dict(n=n, x=x + s, z=z, base=[[a + x + s, b + z] for a, b in D[n]['밑줄']], top=[[a + x + s, b + z] for a, b in D[n]['윗줄']], h=D[n]['높이'], rocks=[[[a + x + s, b + z] for a, b in q] for q in D[n]['그림 없이 막는 자리']]) for n, x, z in run if ok(x + s + D[n]['길이'] / 2, z + base[n])])
    return [r for r in out if len(r) > 1], D, left      # one length alone in a field looks like a stage set


def names(link, n):
    o = []
    while link and len(o) < n: o.append(link[1][0]); link = link[0]
    return o


KIND = {'성근 큰 나무': 'big', '죽은 큰 나무': 'dead', '잎 몇 장 남은 나무': 'dead', '작은 나무': 'small', '덤불': 'bush', '바위': 'rock', '쓰러진 나무': 'log'}


def cut(f, m=16):                            # was it cut off by the edge of the picture it was taken from? (its foot may be: that stands in the ground)
    a = np.asarray(Image.open(f).convert('RGBA'))[..., 3] > 60; return max(a[:2].any(0).sum(), a[:, :2].any(1).sum(), a[:, -2:].any(1).sum()) > m


def things(scene, PR, out):                  # the trees and rocks of the field scene: their names in props.json, and the shadow each throws, cut out as a piece of ground of its own
    with open(os.path.join(scene, '들 자료.json'), encoding='utf8') as h: D = json.load(h)
    K = D['점_한미터']; T = {}; own = {}
    for n, p in PR.items():
        if n.startswith('fd_test_') and p['c'] != 'floor': own.setdefault((p['s'][3], p['s'][4]), []).append(n)
    for p in D['조각']:
        k = KIND.get(p['이름']); L = own.get(tuple(p['크기']))
        if not k or not L: continue
        n = L.pop(0)
        if cut(os.path.join(scene, '조각', p['그림'])): continue
        e = dict(n=n, k=k, r=max([math.hypot(a, b) for q in PR[n].get('foot', []) for a, b in q] or [0]))
        if '그늘' in p:
            g = p['그늘']; im = Image.open(os.path.join(scene, '그늘', g['그림'])).convert('RGBA'); f = im.width / g['크기'][0]; b = im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
            if b:
                b = (max(0, b[0] - 9), max(0, b[1] - 9), min(im.width, b[2] + 9), min(im.height, b[3] + 9))
                nm = f'그늘_{n}'; im.crop(b).save(os.path.join(out, nm + '.webp'), quality=80, method=6); e['sh'] = nm; e['d'] = ((g['왼쪽 위(점)'][0] + b[0] / f) / K - p['x'], (g['왼쪽 위(점)'][1] + b[1] / f) / K / SP - p['z']); e['K'] = K * f; e['sz'] = (b[2] - b[0], b[3] - b[1])
        T.setdefault(k, []).append(e)
    return T


def woods(T, seed, w, h, at, shut, water, keep, near):
    """shut, water: a point a metre; keep: places that stay open (roads, clearings, towns); near(x, z) -> how dense the open land is grown (0..1). Returns [(thing, x, z)]"""
    r = np.random.default_rng(seed); from_ = lambda k: T[k][int(r.integers(len(T[k])))]; out = []; import groundplan
    see = groundplan.away(~shut & ~water, 34) < 33 if False else spread(~shut & ~water, 34); n1 = groundplan.noise(h, w, 42, 731, 3, at); G = {}
    def far(x, z, m):                        # nothing stands within m of another
        i, j = int(x // 4), int(z // 4)
        return all((x - a) ** 2 + (z - b) ** 2 >= max(m, c) ** 2 for u in range(-2, 3) for v in range(-2, 3) for a, b, c in G.get((i + u, j + v), ()))
    def put(k, x, z, m):
        if far(x, z, m): t = from_(k) if T.get(k) else dict(n=None, k=k); out.append((t, round(float(x + at[0]), 2), round(float(z + at[1]), 2))); G.setdefault((int(x // 4), int(z // 4)), []).append((x, z, m * 0.6))
    for j in range(0, h - 6, 5):
        for i in range(0, w - 6, 5):
            x, z = i + r.random() * 5, j + r.random() * 5; a, b = int(z), int(x)
            if water[a, b] or not see[a, b] or keep[a, b]: continue
            u = r.random()
            if shut[a, b]:                   # nobody walks here: a wood, with rocks where it ends
                edge = not shut[max(0, a - 4):a + 5, max(0, b - 4):b + 5].all()
                put(*(('rock', x, z, 2.2) if edge and u < 0.4 else ('big', x, z, 6.0) if u < 0.62 else ('dead', x, z, 5.0) if u < 0.68 else ('small', x, z, 3.2) if u < 0.92 else ('bush', x, z, 1.5)))
            else:
                g = near[a // 8, b // 8] * (0.25 + 2.2 * max(0, n1[a, b] - 0.42) * 2)
                if u < 0.05 * g: put('big', x, z, 7)
                elif u < 0.12 * g: put('small', x, z, 4)
                elif u < 0.14 * g: put('dead', x, z, 7)
                elif u < 0.32 * g: put('bush', x, z, 2)
                elif u < 0.38 * g: put('rock', x, z, 3)
    return out


def spread(on, r):                           # everything within r metres of what is on (a square is near enough)
    im = Image.fromarray((on * 255).astype(np.uint8)); s = im.resize((max(1, im.width // 4), max(1, im.height // 4)), Image.BOX).point(lambda v: 255 if v else 0); from PIL import ImageFilter
    k = r // 4 * 2 + 1; s = s.filter(ImageFilter.MaxFilter(k)); return np.asarray(s.resize(im.size, Image.NEAREST)) > 127


NPC = {'상인': 'merchant', '창고지기': 'keeper', '순간이동사': 'teleporter', '시장 안내인': 'mkguide', '촌장': 'elder', '카엘': 'kael', '지도 제작자': 'cartographer', '정령 신관': 'spiritpriest', '세리아': 'seria', '경비병': 'guard', '교관': 'instructor', '대장장이': 'smith', '가죽 장인': 'leatherworker', '사냥꾼': 'hunter', '떠돌이 상인': 'peddler', '보석상': 'jeweler', '재단사': 'tailor', '이레네': 'irene'}


def village(f, c, roads):
    """the plan of a village (its own metres, north up) set down round c: its roads and squares, where one starts and wakes, who stands where. The roads of the island end at its gates"""
    with open(f, encoding='utf8') as h: V = json.load(h)
    at = lambda p: [round(c[0] + p[0], 1), round(c[1] - p[1], 1)]; gate = [at(p) for p in V['문'].values()]; R = V['반지름'] + 4; out = []; far = lambda p: math.hypot(p[0] - c[0], p[1] - c[1])
    ways = []
    for o in V['길'][:4]:                      # from the middle to each gate (the plan goes a little further out)
        q = [at(p) for p in o['점']]; g = min(gate, key=lambda g: min(math.dist(g, p) for p in q)); k = min(range(len(q)), key=lambda i: math.dist(q[i], g)); ways.append(q[:k + 1])
    for o in roads:
        P = o['점']; run = []; L = []
        for p in P:
            if far(p) > R + 8: run.append(p)
            elif run: L.append(run); run = []
        if run: L.append(run)
        if len(L) == 1 and len(L[0]) == len(P): out.append(o); continue
        for q in L:
            if len(q) < 2: continue
            for end in (0, -1):
                if far(q[end]) < R + 40:       # it came from the village, or goes there
                    g = min(gate, key=lambda g: math.dist(g, q[end])); n = max(1, int(math.dist(g, q[end]) // 12)); add = [[q[end][0] + (g[0] - q[end][0]) * k / n, q[end][1] + (g[1] - q[end][1]) * k / n] for k in range(1, n + 1)]; own = [r for r in ways if math.dist(g, r[-1]) < 12]; add += [p for p in own[0][::-1]] if own else []; ways = [r for r in ways if r not in own]; q = add[::-1] + q if end == 0 else q + add
            out.append({**o, '점': q})
    out += [{'점': q, '폭': 10} for q in ways] + [{'점': [at(p) for p in o['점']], '폭': o['폭']} for o in V['길'][4:]]; P = {}
    for a in V['자리']: P.setdefault(a['이름'], []).append(at(a['자리']))
    return dict(roads=out, squares=[{'x': at(a['p'])[0], 'z': at(a['p'])[1], '반지름': a['r']} for a in V['광장']], s=P['시작 자리'][0], a=P['부활 자리'][0], npcs=[[NPC[n], *p] for n, L in P.items() if n in NPC for p in L], trees=[at(p) for p in V['큰나무']], houses=[at(q['문앞']) + [q['폭'], q['깊이']] for q in V['집']], R=V['반지름'])


def piece(im, ax, ay, K): return lambda x, z: (round(x - ax / K, 3), round(z - ay / K / SP, 3))
