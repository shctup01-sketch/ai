# The island dressed (GROUND.md, "띠"): shores of baked strips, cliffs of baked lengths, woods and rocks where nobody walks. island.py calls it, piece by piece, on its own pictures of the land.
import json, math, os, pickle, hashlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import strips

HERE = os.path.dirname(os.path.abspath(__file__)); SP = strips.SP


def one(a): L, Q, closed, kw = a; return strips.chain(L, Q, closed, **kw)


def shore(water, sea, at, lake_dir, sea_dir, cache, near=0.10, threads=4, tag='shore'):
    """water, sea: a point a metre (sea: near the open sea). Every shore is laid with strips; returns the pieces (name, picture, x, z) and the water as it lies now"""
    from island import rings
    h, w = water.shape; A, da = strips.pieces(lake_dir, '물가 자료.json'); B, db = strips.pieces(sea_dir, '물가 자료.json')
    Q = [{**p, 'kind': k} for k, q in enumerate((A, B)) for p in q if p['n'][4:] not in ('곧음2', '곧음3')]; bank = (da['기슭'], db['기슭']); F = 1 - water.astype(np.float32)
    for _ in range(6):
        for ax in (0, 1): F = (np.roll(F, 1, ax) + 2 * F + np.roll(F, -1, ax)) / 4
    F[:2] = F[-2:] = 0; F[:, :2] = F[:, -2:] = 0; jobs = []; small = []; area = lambda L: abs(np.dot(L[:, 0], np.roll(L[:, 1], 1)) - np.dot(L[:, 1], np.roll(L[:, 0], 1))) / 2
    for L in rings(F):
        if np.hypot(*(L[0] - L[-1])) > 3 or area(L) < 500: small.append(L); continue
        L = strips.calm(strips.even(L, 1.0), 6, True); g = lambda q: sea[np.clip(int(q[1]), 0, h - 1), np.clip(int(q[0]), 0, w - 1)]; on = np.mean([g(q) for q in L[::5]])
        k = np.array([g(q) for q in L], bool); m = 25; k = np.convolve(np.r_[k[-m:], k, k[:m]].astype(float), np.ones(2 * m + 1) / (2 * m + 1), 'valid') > 0.5      # the open sea has its own shore; it does not change with every bay
        jobs.append((L, Q, True, dict(want=k.astype(int), near=near)))
    key = hashlib.md5(pickle.dumps([(a[0], a[3]['want'], near) for a in jobs]) + open(strips.__file__, 'rb').read() + open(__file__, 'rb').read() + b''.join(open(os.path.join(d, '물가 자료.json'), 'rb').read() for d in (lake_dir, sea_dir))).hexdigest(); f = os.path.join(cache, tag + '.pkl')
    if os.path.exists(f):
        o = pickle.load(open(f, 'rb'))
        if o['key'] == key: return o
    with ProcessPoolExecutor(threads) as X: R = list(X.map(one, jobs))
    out = []; bad = []; poly = []
    for (L, _, _, kw), (ch, far, slip) in zip(jobs, R):
        if ch is None: bad.append([round(float(v)) for v in L[0] + at]); poly.append((L, kw['want'])); continue
        l = strips.line(ch); poly.append((l, np.array([ch[min(len(ch) - 1, i // 6)][0]['kind'] for i in range(len(l))]))); out += [(p['kind'], p['n'], float(x + at[0]), float(z + at[1])) for p, x, z in ch]
    # every straight piece has two others of the same length: the one least seen nearby lies there, so the line stays as it is and the screen shows more kinds
    alt = {(k, p['n']) for k, q in enumerate((A, B)) for p in q}; got = {}; rnd = np.random.default_rng(7); new = []; twice = 0
    for k, n, x, z in out:
        c = (int(x // 60), int(z // 60)); near_ = [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in got.get((c[0] + i, c[1] + j), ()) if abs(q[1] - x) < strips.SEE[0] and abs(q[2] - z) < strips.SEE[1]]
        N = [n + e for e in ('', '2', '3') if (k, n + e) in alt] if n.endswith('곧음') else [n]; cost = lambda m: sum(2 - math.hypot(q[1] - x, q[2] - z) / 73 + 9 * (math.hypot(q[1] - x, q[2] - z) < 12) for q in near_ if q[0] == (k, m)) + rnd.random() * 0.1
        n = min(N, key=cost); twice += sum(q[0] == (k, n) for q in near_); got.setdefault(c, []).append(((k, n), x, z)); new.append((k, n, x, z))
    out = new
    # the water as the strips lay it: land inside a ring that has the water outside, and the other way round, the widest first
    im = Image.new('L', (2 * w, 2 * h), 255); d = ImageDraw.Draw(im); q = Image.new('L', (2 * w, 2 * h), 255); e = ImageDraw.Draw(q); q2 = Image.new('L', (2 * w, 2 * h), 255); e2 = ImageDraw.Draw(q2); sg = lambda L: (np.dot(L[:, 0], np.roll(L[:, 1], -1)) - np.dot(L[:, 1], np.roll(L[:, 0], -1))) / 2
    for l, k in sorted(poly, key=lambda a: -abs(sg(a[0]))):
        wet = sg(l) > 0                        # clockwise on the screen: the water, on its right hand, is inside
        P = [(float(a * 2 + 1), float(b * 2 + 1)) for a, b in l]; d.polygon(P, fill=255 if wet else 0); e.polygon(P, fill=255 if wet else 0); e2.polygon(P, fill=255 if wet else 0)
    for l, k in poly:                          # shut from where it is half a metre deep
        for i in range(len(l) - 1): a, b = l[i] * 2 + 1, l[i + 1] * 2 + 1; r = 2 * bank[int(k[i])]; e.line([tuple(a), tuple(b)], fill=0, width=int(round(2 * r))); e.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=0)
        for i in range(len(l) - 1): a, b = l[i] * 2 + 1, l[i + 1] * 2 + 1; r = 2.6; e2.line([tuple(a), tuple(b)], fill=0, width=5); e2.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=0)      # and drawn from about 1.3 m in: the strips have the edge themselves
    small_ = lambda im: np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255; o = dict(key=key, pieces=out, water=small_(im), deep=small_(q), drawn=small_(q2), bad=bad, small=len(small), n=len(jobs), far=[None if c is None else round(f_, 1) for c, f_, _ in R], twice=twice, beside=sum(a[:2] == b[:2] and math.hypot(a[2] - b[2], a[3] - b[3]) < 14 for a, b in zip(out, out[1:]))); pickle.dump(o, open(f, 'wb')); return o


def cliffs(L, folder, at, bad, beam=160):
    """L: the lines of island.lines(). Those that face the screen are covered with whole lengths, from a left end to a right end: each begins just where the one before says ("다음"), so no seam shows; the slanting ones follow the line.
    bad: a point a metre where neither a face nor its foot may lie (roads, water, towns); what is placed is added to it"""
    with open(os.path.join(folder, '벼랑 자료.json'), encoding='utf8') as h: D = json.load(h)['띠']
    first = [n for n in D if D[n].get('끝') == '왼쪽']; last = [n for n in D if D[n].get('끝') == '오른쪽']; mid = [n for n in D if n not in first + last]; RISE = 1 / math.tan(0.5); out = []; left = 0.0; H, W = bad.shape; S = {}
    for n, d in D.items():                   # what a length covers, a point a metre: its foot, and the top of its face as it shows
        q, t, k = np.array(d['밑줄']), np.array(d['윗줄']), np.array(d['높이줄']); X = np.arange(math.ceil(q[0, 0]), int(q[-1, 0]) + 1); hh = np.interp(X, k[:, 0], k[:, 1]).clip(0.3); S[n] = dict(X=X, foot=np.interp(X, q[:, 0], q[:, 1]), top=np.interp(X, t[:, 0], t[:, 1]) - hh * RISE, dx=d['다음'][0] / 40.84, dz=d['다음'][1] / 40.84 / SP, tall=max(k[:, 1]) > 9)
    low = lambda n, x, z: (np.clip((x + S[n]['X'] - at[0]).astype(int), 0, W - 1), np.clip((z + S[n]['top'] - at[1]).astype(int), 0, H - 1), np.clip((z + S[n]['foot'] - at[1]).astype(int) + 2, 0, H - 1))
    for l in sorted((l for l in L if l['보임'] == '앞' and not l['물가']), key=lambda l: -l['길이']):
        P = np.array(l['점']); o = np.argsort(P[:, 0]); x0, x1 = P[o[0], 0], P[o[-1], 0]; zl = lambda x: np.interp(x, P[o, 0], P[o, 1]); deep = lambda x: np.interp(x, P[o, 0], np.array(l['깊이'], float)[o])
        if x1 - x0 < 45: left += x1 - x0; continue
        c0, c1 = max(0, int(x0 - at[0]) - 40), min(W, int(x1 - at[0]) + 42); r0, r1 = max(0, int(P[:, 1].min() - at[1]) - 60), min(H, int(P[:, 1].max() - at[1]) + 30); A = np.zeros((r1 - r0 + 1, c1 - c0), np.int32); A[1:] = np.cumsum(bad[r0:r1, c0:c1], 0)
        def fit(n, x, z):                    # how far from the line it lies; None: it may not lie there
            X, t, f = low(n, x, z); X = np.clip(X - c0, 0, A.shape[1] - 1)
            if (A[np.clip(f - r0, 0, len(A) - 1), X] - A[np.clip(t - r0, 0, len(A) - 1), X]).sum() > 3: return None
            q = x + S[n]['X']; on = (q >= x0) & (q <= x1); d = np.abs(zl(q) - z - S[n]['foot'])
            if S[n]['tall'] and (np.median(deep(q)) < 26 or on.mean() < 0.95): return None
            r = float(np.minimum(d, 14)[on].mean()) if on.any() else 9; return None if r > 8 else (0.35 * r * r + 14 * (1 - on.mean()), float(on.sum()))
        B = []
        for n in first:
            for x in np.arange(x0 - 14, x0 + 22, 4):
                for z in zl(x + 18) + np.arange(-9, 10, 3): v = fit(n, x, z); v and B.append((v[0], v[1], x + S[n]['dx'], z + S[n]['dz'], None, (None, (n, x, z))))
        done = []
        for _ in range(40):
            new = {}
            for c, e, x, z, tall, link in sorted(B, key=lambda v: v[0] - v[1])[:beam]:
                for n in mid + last:
                    if n in names(link, 2) or (S[n]['tall'] and tall is not None and x - tall < 60): continue
                    v = fit(n, x, z)
                    if not v: continue
                    q = (c + v[0], e + v[1], x + S[n]['dx'], z + S[n]['dz'], x if S[n]['tall'] else tall, (link, (n, x, z)))
                    if n in last: done.append(q); continue
                    k = (n, round(q[2] / 3), round(z / 2))
                    if k not in new or q[0] - q[1] < new[k][0] - new[k][1]: new[k] = q
            if not new: break
            B = list(new.values())
        if not done: left += x1 - x0; continue
        c, e, _, _, _, link = min(done, key=lambda v: v[0] - v[1])
        if c > e * 0.9: left += x1 - x0; continue
        run = []; left += max(0, x1 - x0 - e)
        while link: run.append(link[1]); link = link[0]
        for n, x, z in run: X, t, f = low(n, x, z); [bad.__setitem__((slice(max(0, b - 4), d + 3), a), True) for a, b, d in zip(X, t, f)]
        k = lambda n: np.array(D[n]['높이줄']); out.append([dict(n=n, x=x, z=z, base=[[a + x, b + z] for a, b in D[n]['밑줄']], top=[[a + x, b + z] for a, b in D[n]['윗줄']], h=[round(float(v), 2) for v in np.interp(np.array(D[n]['윗줄'])[:, 0], k(n)[:, 0], k(n)[:, 1]).clip(0.2)], rocks=[[[a + x, b + z] for a, b in q] for q in D[n]['그림 없이 막는 자리']]) for n, x, z in run[::-1]])
    return out, D, left


def names(link, n):
    o = []
    while link and len(o) < n: o.append(link[1][0]); link = link[0]
    return o


KIND = {'덤불': 'weed', '기운 이정표': 'sign', '돌탑': 'cairn', '부서진 수레': 'cart', '소 머리뼈': 'skull', '뼈 무더기': 'bones', '옛 무덤 돌': 'grave', '꺼진 모닥불': 'camp', '빈 새장 기둥': 'gibbet', '길가 사당': 'shrine'}      # what is taken from the field scene (its trees were cut off by the edge of the picture)
MARK = ('cairn', 'cart', 'skull', 'bones', 'grave', 'camp', 'gibbet', 'shrine')      # seen once, remembered: the same one not again within GAP metres
GAP = {'log': 62, 'bent': 58, 'stem': 58}
WOOD = {'넓은 나무 1': 'big', '넓은 나무 2': 'big', '나무 무리 2': 'big', '굽은 나무 1': 'big', '소나무 1': 'thin', '소나무 2': 'thin', '전나무 1': 'thin', '나무 무리 1': 'thin', '죽은 나무 1': 'dead', '죽은 나무 2': 'dead', '죽은 나무 3': 'dead', '덤불 1': 'bush', '덤불 2': 'bush', '통나무 1': 'none', '통나무 2': 'log',
        '작은 나무 1': 'small', '작은 나무 2': 'lean', '작은 나무 3': 'small', '통나무 3': 'log', '통나무 4': 'log', **{f'바위 {i}': 'stone' for i in range(1, 7)}}
RARE = {'굽은 나무 1': 'bent', '죽은 나무 1': 'stem', **{f'통나무 {i}': 'log' for i in range(1, 5)}}      # easily known again: one on a screen, and those of one stem count as one


def kit(folder, W, ID='wood', light=1.0):
    """trees, bushes and logs as things of the game: their pictures on pages of their own at the end, and each in up to four ways: with or without its shadow (a wood full of shadows would only be black), thinning out before the hero or not"""
    with open(os.path.join(folder, '자료.json'), encoding='utf8') as h: D = json.load(h)
    f = os.path.join(W, 'props.json')
    with open(f, encoding='utf8') as h: J = json.load(h)
    K = D['점_한미터']; PR = J['props']; old = [n for n, p in PR.items() if p.get('wd') == ID]; pics = []; new = {}; T = {}
    for i, o in enumerate(D['물건']):
        P = o['조각']; X = min(p['밀기'][0] for p in P); Y = min(p['밀기'][1] for p in P); w = max(p['밀기'][0] + p['크기'][0] for p in P) - X; h = max(p['밀기'][1] + p['크기'][1] for p in P) - Y; im = Image.new('RGBA', (w, h)); st = []
        for j, p in enumerate(P):
            g = Image.open(os.path.join(folder, '조각', p['그림'].replace('.webp', '.png'))).convert('RGBA'); im.alpha_composite(g, (p['밀기'][0] - X, p['밀기'][1] - Y)); im = im if light == 1 else Image.merge('RGBA', [c.point(lambda v: round(v * light)) for c in im.split()[:3]] + [im.getchannel('A')]); st.append([p['밀기'][0] - X if j else 0, P[j + 1]['밀기'][0] - X if j + 1 < len(P) else w, round(p['z'], 3)])
        g = o['그늘']; sh = Image.open(os.path.join(folder, '그늘', g['그림'])).convert('RGBA'); n = f'{ID}_{i:02d}'; k = WOOD[o['이름']]; pics += [(n, im), (n + 'sh', sh)]; feet = [q for p in P for q in p.get('막는자리들') or [p.get('막는자리')] if q]
        b = dict(b=n, c={'big': 'tree', 'thin': 'tree', 'dead': 'tree', 'small': 'tree', 'lean': 'tree'}.get(k, 'stone'), s=[n, 0, 0, w, h, X, Y], t=round(-Y / (K * math.cos(0.5)), 2), ppm=K, jit=0, wd=ID, foot=feet, **({'st': st} if len(P) > 1 else {})); s = [n + 'sh', 0, 0, sh.width, sh.height, g['밀기'][0], g['밀기'][1]]; fade = {'fd': 1} if o.get('옅어짐') else {}
        new[n + 'a'] = {**b, 'sh': s, **fade}; new[n + 'b'] = {**b, **fade}
        if fade: new[n + 'c'] = {**b, 'sh': s}; new[n + 'd'] = b
        for v in 'abcd':                     # and each a little smaller and a little larger: the same picture with other points a metre, so it costs no room
            e = new.get(n + v)
            for m, q in (('9', 0.9), ('1', 1.1)) if e else (): new[n + v + m] = {**e, 'ppm': round(K / q, 3), 't': round(e['t'] * q, 2), 'foot': [[[round(u * q, 3), round(w_ * q, 3)] for u, w_ in f_] for f_ in e['foot']], **({'st': [[s0, s1, round(z_ * q, 3)] for s0, s1, z_ in e['st']]} if 'st' in e else {})}
        T.setdefault(k, []).append(dict(n=n + 'a', of=n, bare=n + 'b', firm=n + ('c' if fade else 'a'), both=n + ('d' if fade else 'b'), k=k, rare=RARE.get(o['이름']), shade=[g['밀기'][0] / K, g['밀기'][1] / K / SP, g['크기'][0] / K, g['크기'][1] / K / SP], own=1))
    if old and old != list(new): raise SystemExit('나무 묶음의 이름이 달라졌습니다. 번호가 밀리지 않게 새 것은 뒤에 더하세요')
    p0 = min(PR[n]['s'][0] for n in old) if old else J['pages']; pages = []; at = {}; cur = None
    for n, im in sorted(pics, key=lambda q: -q[1].height):
        if cur is None or (cur[1] + im.width > 2048 and cur[2] + cur[3] + 2 + im.height > 2048): cur = [Image.new('RGBA', (2048, 2048)), 0, 0, 0]; pages.append(cur)
        if cur[1] + im.width > 2048: cur[2] += cur[3] + 2; cur[1] = cur[3] = 0
        cur[0].paste(im, (cur[1], cur[2])); at[n] = [p0 + len(pages) - 1, cur[1], cur[2]]; cur[1] += im.width + 2; cur[3] = max(cur[3], im.height)
    if old and p0 + len(pages) != max(PR[n]['s'][0] for n in old) + 1: raise SystemExit('나무 묶음의 쪽 수가 달라졌습니다')
    if not old: J['ph'] += [0] * len(pages); J['pages'] = p0 + len(pages)
    for i, c in enumerate(pages): im = c[0].crop((0, 0, 2048, c[2] + c[3])); im.save(os.path.join(W, f'p{p0 + i}.webp'), quality=88, method=6, alpha_quality=95); J['ph'][p0 + i] = im.height
    for e in new.values():
        e['s'] = at[e['s'][0]] + e['s'][3:]
        if 'sh' in e: e['sh'] = at[e['sh'][0]] + e['sh'][3:]
    PR.update(new)
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(J, h, ensure_ascii=False, separators=(',', ':'))
    return T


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
        if k == 'weed':                      # the dry stalks, not the black shrubs
            a = np.asarray(Image.open(os.path.join(scene, '조각', p['그림'])).convert('RGBA'), float); on = a[..., 3] > 120
            if on.sum() < 60 or a[on][:, 1].mean() < 38: continue
        e = dict(n=n, of=n, k=k, rare=k if k in MARK else None, r=max([math.hypot(a, b) for q in PR[n].get('foot', []) for a, b in q] or [0]))
        if '그늘' in p:
            g = p['그늘']; im = Image.open(os.path.join(scene, '그늘', g['그림'])).convert('RGBA'); f = im.width / g['크기'][0]; b = im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox()
            if b:
                b = (max(0, b[0] - 9), max(0, b[1] - 9), min(im.width, b[2] + 9), min(im.height, b[3] + 9))
                nm = f'그늘_{n}'; im.crop(b).save(os.path.join(out, nm + '.webp'), quality=80, method=6); e['sh'] = nm; e['d'] = ((g['왼쪽 위(점)'][0] + b[0] / f) / K - p['x'], (g['왼쪽 위(점)'][1] + b[1] / f) / K / SP - p['z']); e['K'] = K * f; e['sz'] = (b[2] - b[0], b[3] - b[1])
        T.setdefault(k, []).append(e)
    return T


class Same:                                  # where each picture stands already
    def __init__(o): o.g = {}
    def add(o, n, x, z): o.g.setdefault((n, int(x // 48), int(z // 56)), []).append((x, z))
    def off(o, n, x, z):                     # how far the nearest of its like is, a screen (48 x 56 m) being 1; 2: none near
        i, j = int(x // 48), int(z // 56); return min((max(abs(x - a) / 48, abs(z - b) / 56) for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b in o.g.get((n, i + u, j + v), ())), default=2.0)


def woods(T, seed, w, h, at, shut, water, keep, near, main, coast=None, ends=(), forks=(), road=None):
    """shut, water: a point a metre; keep: places that stay open (roads, clearings, towns); near(x, z) -> how dense the open land is grown (0..1); main: great roads, traders and bosses, before which no tree may stand. Returns [(name, thing, x, z)] and how thick the wood stands over every metre (0..1)
    coast: where the wind comes from the sea (a point every 8 m); ends: where a road ends in the open - something stands there; forks: a signpost each; road: metres to the edge of the nearest road
    What is shut shows it: along its edge bushes and logs stand shoulder to shoulder, trees and rocks behind them. A wood one may enter has none of that"""
    from island import rings
    import groundplan
    r = np.random.default_rng(seed); out = []; open_ = ~shut & ~water; see = spread(open_, 34); see |= np.roll(see, 16, 0); see[:16] = True; n1 = groundplan.noise(h, w, 42, 731, 3, at); G = {}; seen = {}; same = Same(); dark = np.zeros((h, w), bool); cover = np.zeros((h, w), np.float32)
    def north(on, side):                     # how many metres up the screen the nearest of it lies, side metres to the left and right counted in
        a = spread(on, side) if side > 3 else on; d = np.full((h, w), 99, np.int16); c = np.full(w, 99, np.int16)
        for j in range(h): c = np.where(a[j], 0, np.minimum(c + 1, 99)); d[j] = c
        return d
    behind, road = north(open_, 0), north(main, 6); tall = {'big': (11, 21), 'thin': (6, 19), 'dead': (8, 19), 'small': (4, 9), 'lean': (4, 9)}
    def far(x, z, m):                        # nothing stands within m of another (across the screen; up and down it half as much is enough)
        i, j = int(x // 8), int(z // 8); return all((x - a) ** 2 + (1.7 * (z - b)) ** 2 >= max(m, c) ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, c in G.get((i + u, j + v), ()))
    def put(k, x, z, m, hold=None):
        a, b = int(z), int(x)
        if not (0 <= a < h and 0 <= b < w) or keep[a, b] or water[a, b] or not far(x, z, m): return False
        if k in tall and (road[a, b] < tall[k][1] or (shut[a, b] and behind[a, b] < tall[k][0])): return False
        L = T.get(k)
        if not L: return False
        L = [t for t in L if not (t.get('rare') and any((x - u) ** 2 + (z - v) ** 2 < GAP.get(t['rare'], 170) ** 2 for u, v in seen.get(t['rare'], ())))]; L = sorted(((same.off(t['of'], x, z), i) for i, t in enumerate(L)), reverse=True)
        if not L or (not shut[a, b] and L[0][0] < (0.75 if k == 'bush' else 1)): return False      # on open land one picture is seen once on a screen; in a wood the one is taken whose like stands farthest away
        L = [i for d, i in L if d >= (1 if L[0][0] >= 1 else L[0][0] - 0.06)]; t = [t for t in T[k] if not (t.get('rare') and any((x - u) ** 2 + (z - v) ** 2 < GAP.get(t['rare'], 170) ** 2 for u, v in seen.get(t['rare'], ())))][L[int(r.integers(len(L)))]]; q = t.get('rare'); same.add(t['of'], x, z)
        if q: seen.setdefault(q, []).append((x, z))
        n = t['n']
        if t.get('own'):                     # its shadow, unless others lie there already
            u, v, c, d = t['shade']; s = np.s_[max(0, int(z + v + d * 0.25)):max(0, int(z + v + d * 0.85)), max(0, int(x + u + c * 0.2)):max(0, int(x + u + c * 0.85))]; on = dark[s].size and dark[s].mean() < 0.3
            if on: dark[s] = True
            fade = not shut[a, b] or behind[a, b] < 24; n = t['n'] if on and fade else t['bare'] if fade else t['firm'] if on else t['both']; n += ('', '9', '1')[int(r.integers(3))]
        if k in tall: cover[a, b] += {'big': 1, 'thin': 0.45, 'dead': 0.3}.get(k, 0.25)
        out.append((n, t, round(float(x + at[0]), 2), round(float(z + at[1]), 2))); G.setdefault((int(x // 8), int(z // 8)), []).append((x, z, (hold or m) * 0.8)); return True
    def group(k, x, z):                      # two or three together, none beside its like
        ok = put(k, x, z, 4.2 if k == 'stone' else 2.6)
        for _ in range(int(r.integers(1, 3)) if ok else 0):
            t = r.random() * 6.28; d = (4.4 if k == 'stone' else 2.7) + r.random() * 1.2; u, v = x + math.cos(t) * d, z + math.sin(t) * d * 0.75
            if 0 <= v < h and 0 <= u < w and not shut[int(v), int(u)]: put(k, u, v, 3.4 if k == 'stone' else 2.2)
        return ok
    # where a road ends in the open, and where roads part
    for x, z in ends:
        L_ = list(MARK); r.shuffle(L_); n = 0
        for q in L_:
            for _ in range(5):
                t = r.random() * 6.28; d = 4.5 + r.random() * 4
                if put(q, x - at[0] + math.cos(t) * d, z - at[1] + math.sin(t) * d * 0.8, 3): n += 1; break
            if n > 1: break
        for _ in range(3): t = r.random() * 6.28; group('stone' if r.random() < 0.5 else 'bush', x - at[0] + math.cos(t) * 10, z - at[1] + math.sin(t) * 9)
    for x, z in forks:
        for _ in range(24):
            t = r.random() * 6.28; u, v = x - at[0] + math.cos(t) * 9, z - at[1] + math.sin(t) * 8
            if 0 <= u < w and 0 <= v < h and road is not None and 0.8 < road[int(v), int(u)] < 3.5 and put('sign', u, v, 2): break
    # the edge of what is shut
    a = np.where(shut & ~keep & ~water, 1.0, 0.0); a[:1] = a[-1:] = 0; a[:, :1] = a[:, -1:] = 0; k = 0
    for L in rings(a):
        if np.hypot(*(L[0] - L[-1])) > 3 or len(L) < 16: continue
        q = np.vstack([L[-3:], L, L[:3]]); L = np.stack([q[i:len(q) - 6 + i] for i in range(7)]).mean(0); d = np.gradient(L, axis=0); nrm = np.c_[d[:, 1], -d[:, 0]]; nrm /= np.hypot(*nrm.T)[:, None] + 1e-9; run = np.cumsum(np.hypot(d[:, 0] / 4.7, d[:, 1] / 2.3)); go = 0.0
        ins = lambda p: a[min(h - 1, max(0, int(p[1]))), min(w - 1, max(0, int(p[0])))] > 0
        if np.mean([ins(p + 1.5 * v) for p, v in zip(L[::7], nrm[::7])]) < 0.5: nrm = -nrm
        for i in range(len(L)):
            if run[i] < go: continue
            x, z = L[i] + nrm[i] * 1.3; b = (min(h - 1, max(0, int(z))), min(w - 1, max(0, int(x))))
            if not see[b]: go = run[i] + 1; continue
            out_ = open_[max(0, b[0] - 4):b[0] + 5, max(0, b[1] - 4):b[1] + 5].any()      # an edge along water, or along a cliff: no hedge there
            if not out_: go = run[i] + 1; continue
            u = r.random(); k += 1; q = 'log' if k > 5 and u < 0.3 else 'big' if u > 0.88 else 'stone' if u > 0.74 else 'bush'; k = 0 if q == 'log' else k; put(q, x, z, 1.6, 2.6) or put('bush', x, z, 1.6, 2.6); go = run[i] + 0.92 + 0.16 * r.random()
            for deep, m in ((4.2, 3.4), (8.2, 4.2)): p = L[i] + nrm[i] * (deep + r.random()); p = p + (r.random(2) - 0.5) * 2; ins(p) and put('big' if r.random() < 0.42 else 'thin', *p, m)
    for j in range(0, h - 5, 4):
        for i in range(0, w - 5, 4):
            x, z = i + r.random() * 4, j + r.random() * 4; c = (int(z), int(x))
            if water[c] or keep[c] or not see[c]: continue
            u = r.random()
            if shut[c]: put('big', x, z, 7.4) if u < 0.42 else put('thin', x, z, 5) if u < 0.8 else put('dead', x, z, 7) if u < 0.88 else put('bush', x, z, 4.4)
            else:
                g = 0.64 * near[c[0] // 8, c[1] // 8] * (0.25 + 2.2 * max(0, n1[c] - 0.42) * 2)
                if u < 0.05 * g: put('big', x, z, 8)
                elif u < 0.10 * g: put('lean' if coast is not None and coast[c[0] // 8, c[1] // 8] and r.random() < 0.6 else 'small', x, z, 7)
                elif u < 0.115 * g: put('dead', x, z, 8)
                elif u < 0.19 * g: group('bush', x, z)
                elif u < 0.24 * g: (road is None or road[c] > 3) and group('stone', x, z)
                elif u < 0.25 * g: put('log', x, z, 8)
    big = [(x, z) for L_ in G.values() for x, z, _ in L_ if True]; tb = [(x - at[0], z - at[1]) for n, t, x, z in out if t['k'] == 'big' and not shut[int(z - at[1]), int(x - at[0])]]
    for x, z in tb:                          # a thin tree only beside a thick one, where the land is wooded
        if near[int(z) // 8, int(x) // 8] >= 1.8 and r.random() < 0.5: t = r.random() * 6.28; put('thin', x + math.cos(t) * 6, z + math.sin(t) * 5, 4)
    # no screen of open land without something to look at: a thick tree, or rocks, or bushes together
    eye = [(x - at[0], z - at[1]) for n, t, x, z in out if t['k'] in ('big', 'stone', 'small', 'lean', 'dead')]; E = {}
    for x, z in eye: E.setdefault((int(x // 30), int(z // 30)), []).append((x, z))
    for j in range(8, h - 9, 13):
        for i in range(8, w - 9, 13):
            x, z = i + r.random() * 8, j + r.random() * 8; c = (int(z), int(x))
            if shut[c] or water[c] or keep[c] or not see[c]: continue
            if any((x - a) ** 2 + (z - b) ** 2 < 17 ** 2 for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b in E.get((int(x // 30) + u, int(z // 30) + v), ())): continue
            u = r.random(); sea_ = coast is not None and coast[c[0] // 8, c[1] // 8]
            if u < 0.3: ok = put('big', x, z, 8) and (r.random() < 0.6 and group('bush', x + 4, z + 2.5) or True)
            elif u < 0.62: ok = put('lean' if sea_ else 'small', x, z, 5); ok and r.random() < 0.6 and put('lean' if sea_ else 'small', x + 5 + r.random() * 2, z + 2, 4)
            elif u < 0.84: ok = group('stone', x, z)
            else: ok = group('bush', x, z)
            for q in ('small', 'stone', 'dead', 'big', 'bush'): ok = ok or put(q, x, z, 6)
            if ok: E.setdefault((int(x // 30), int(z // 30)), []).append((x, z))
    for _ in range(5):
        for ax in (0, 1):
            for m in (1, 2, 3): cover = (np.roll(cover, m, ax) + 2 * cover + np.roll(cover, -m, ax)) / 4
    return out, np.clip(cover * 26, 0, 1)


def litter(ART, W, ID='litter'):
    """tufts, stones, sunken stones as pieces of the ground: thirty small beds of a few clumps each (litter.json), painted into the ground once, so they cost nothing while one walks. {kind: [names]}"""
    with open(os.path.join(HERE, 'island', 'litter.json'), encoding='utf8') as h: D = json.load(h)
    f = os.path.join(W, 'props.json')
    with open(f, encoding='utf8') as h: J = json.load(h)
    r = np.random.default_rng(11); pic = {}; C = {}; K = 40.84
    for k in ('풀', '어두운 풀', '돌'):
        for p, *b in D[k]: a = np.asarray((pic.get(p) or pic.setdefault(p, Image.open(os.path.join(ART, p)).convert('RGBA'))).crop(b), np.float32).copy(); m = a[..., 3] > 120; g = {'풀': 46, '어두운 풀': 0, '돌': 62}[k]; q = a[m][:, :3].mean() if m.any() else 1; a[..., :3] *= min(1, g / q) if g else 1; C.setdefault(k, []).append(a)
    kinds = {'grass': (10, 1.9, (('풀', 7), ('어두운 풀', 2), ('돌', 1))), 'dark': (6, 2.0, (('어두운 풀', 5), ('풀', 2))), 'stones': (9, 1.7, (('돌', 6), ('풀', 2))), 'sunk': (6, 1.9, (('돌', 6),))}; new = {}; ims = []; T = {}
    for kind, (n, R, what) in kinds.items():
        for i in range(n):
            w, h = int(2 * R * K + 70), int(2 * R * K * SP + 50); im = np.zeros((h, w, 4), np.float32); L = []
            for k, m in what:
                for _ in range(max(1, int(round(m * (0.6 + 0.8 * r.random()))))): t, d = r.random() * 6.28, R * r.random() ** 0.7; L.append((math.sin(t) * d * 0.8, math.cos(t) * d, C[k][int(r.integers(len(C[k])))]))
            for z, x, a in sorted(L, key=lambda q: q[0]):
                X, Y = int(w / 2 + x * K - a.shape[1] / 2), int(h / 2 + z * K * SP - a.shape[0] / 2)
                if X < 4 or Y < 4 or X + a.shape[1] + 6 > w or Y + a.shape[0] + 4 > h: continue
                al = a[..., 3:] / 255 * (0.8 if kind == 'sunk' else 1); c = a[..., :3] * ((0.74, 0.92, 0.90) if kind == 'sunk' else (1, 1, 1))
                for (dx, dy), s, col in (((4, 2), 0.20, 0), ((2, 1), 0.26, 0), ((0, 0), 1, c)): q = im[Y + dy:Y + dy + a.shape[0], X + dx:X + dx + a.shape[1]]; b = al * s; o = b + q[..., 3:] * (1 - b); q[..., :3] = np.where(o > 0, (col * b + q[..., :3] * q[..., 3:] * (1 - b)) / np.maximum(o, 1e-6), 0); q[..., 3:] = o
            im[..., 3] *= 255; ims.append((f'{ID}_{kind}{i}', Image.fromarray(im.clip(0, 255).round().astype(np.uint8)))); T.setdefault(kind, []).append(f'{ID}_{kind}{i}')
    old = [n for n, p in J['props'].items() if p.get('wd') == ID]; p0 = J['props'][old[0]]['s'][0] if old else J['pages']; P = Image.new('RGBA', (1024, 2048)); x = y = hh = 0
    for n, im in sorted(ims, key=lambda q: -q[1].height):
        if x + im.width > 1024: x, y, hh = 0, y + hh + 2, 0
        P.paste(im, (x, y)); new[n] = dict(b=n, c='floor', s=[p0, x, y, im.width, im.height, -im.width // 2, -im.height // 2], t=0, ppm=K, jit=0, gl=1, wd=ID); x += im.width + 2; hh = max(hh, im.height)
    if old and set(old) != set(new): raise SystemExit('흩는 묶음의 이름이 달라졌습니다')
    if not old: J['ph'] += [0]; J['pages'] = p0 + 1
    P = P.crop((0, 0, 1024, y + hh)); P.save(os.path.join(W, f'p{p0}.webp'), quality=86, method=6, alpha_quality=90); J['ph'][p0] = P.height; J['props'].update({n: new[n] for n, _ in ims})
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(J, h, ensure_ascii=False, separators=(',', ':'))
    return T


def scatter(T, weeds, L, seed, w, h, at, road, shut, water, wet, bare, thick, mud, town, ford):
    """what lies about: tufts, small stones and dry stalks, thick beside the roads, at the foot of trees and rocks and in beds of their own, hardly any between. road: metres to the edge of the nearest road (less than nothing: on it); wet: metres into the water; bare: where nothing may lie; mud: wet earth. [(name, x, z)]"""
    import groundplan
    r = np.random.default_rng(seed); N = lambda m, k: groundplan.noise(h, w, m, k, 2, at); bed, gap = N(13, 921), N(8, 922); by = np.zeros((h, w), bool); out = []; open_ = spread(~shut & ~water, 12)
    for n, t, x, z in L:
        a, b = int(z - at[1]), int(x - at[0])
        if t['k'] != 'thin' and 3 < a < h - 4 and 3 < b < w - 4: by[a - 2:a + 4, b - 3:b + 4] = True
    p = np.where(by, 0.75, 0.05 + 0.6 * groundplan.S(0.53, 0.68, bed)); side = (road > -0.2) & (road < 3.2); p = np.where(side, np.maximum(p, 0.22 + 0.55 * groundplan.S(0.42, 0.6, gap)), p); p = np.where(mud > 0.5, 0.35 * p + 0.1, p); p = np.where(town, p * 0.7, p); p[bare | (road < -0.4) | ~open_] = 0
    inn = (wet > 0.6) & (wet < 4); p = np.where(water, np.where(inn, 0.18, 0), p); p = np.where(ford > 0.35, 0.62, p); rock_ = side | (mud > 0.4); same = Same()
    def pick(L, x, z): q = [L[int(i)] for i in r.permutation(len(L))[:8]]; n = max(q, key=lambda n: min(1, same.off(n, x, z))); same.add(n, x, z); return n      # of eight the one whose like lies farthest away
    for j in range(0, h - 4, 3):
        for i in range(0, w - 4, 3):
            x, z = i + r.random() * 3, j + r.random() * 3; c = (int(z), int(x)); u = r.random()
            if u >= p[c]: continue
            v = r.random(); k = 'sunk' if water[c] and v < 0.8 else 'stones' if water[c] or ford[c] > 0.35 else 'stones' if v < (0.5 if rock_[c] else 0.16) else 'dark' if v > (0.35 if thick[c] > 0.3 else 0.8) else 'grass'
            if not water[c] and not town[c] and road[c] > 0.5 and r.random() < (0.10 if by[c] or bed[c] > 0.6 else 0.02) and weeds: out.append((pick(weeds, x, z), round(float(x + at[0]), 2), round(float(z + at[1]), 2)))
            n = pick(T[k], x, z); out.append((n, round(float(x + at[0]), 2), round(float(z + at[1]), 2)))
    return out


def span(R, bridges):
    """a road that crosses the water where a bridge is meant to lie runs on the bridge's own line, straight from 12 m before it to 12 m behind it"""
    for b in bridges:
        c = np.array(b['가운데'], float); t = math.radians(b['방향']); u = np.array([math.cos(t), -math.sin(t)]); H = b['길이'] / 2
        for o in R:
            P = np.array(strips.even(o['점'], 4.0)); d = np.hypot(*(P - c).T); i = np.nonzero(d < H + 22)[0]
            if d.min() > 40 or not len(i) or i[0] == 0 or i[-1] == len(P) - 1: continue
            s = 1 if (P[i[0]] - c) @ u < 0 else -1; L = [c + u * s * k for k in np.linspace(-H - 12, H + 12, int((2 * H + 24) // 8) + 1)]; o['점'] = [[float(v) for v in p] for p in np.vstack([P[:i[0]], L, P[i[-1] + 1:]])]; b['길'] = 1
    return [b.get('이름') for b in bridges if not b.get('길')]


def tie(R, ok, goals):
    """a road leads somewhere. R: the roads as they lie, 끝: which of their ends lie in the grass. An end that stops short of another road is led on to it where the ground lets it. Returns those pieces, the ends that stay in the open, and where roads meet"""
    more, free, forks = [], [], []
    for i, o in enumerate(R):
        for e in (0, -1):
            p = o['점'][e]
            if not o['끝'][e]: forks.append(tuple(p)); continue
            if any(math.dist(p, g[:2]) < g[2] + 30 for g in goals): continue
            q = o['점'][8 if e == 0 else -9] if len(o['점']) > 9 else o['점'][-1 if e == 0 else 0]; W = np.array(p) - q; W = W / max(1e-6, np.hypot(*W)); best = None
            for j, b in enumerate(R):
                if j == i: continue
                A = np.array(b['점'], float); d = np.hypot(*(A - p).T); k = int(d.argmin())
                if best is None or d[k] < best[0]: best = (float(d[k]), A[k])
            if best and best[0] < 110 and (best[1] - p) @ W > -0.5 * best[0]:
                n = max(2, int(best[0] // 8)); S = [[float(p[0] + (best[1][0] - p[0]) * k / n), float(p[1] + (best[1][1] - p[1]) * k / n)] for k in range(n + 1)]
                if all(ok(q) for q in S): more.append({'점': S, '폭': min(o['폭'], 7)}); continue
            free.append(tuple(p))
    return more, free, forks


def spread(on, r):                           # everything within r metres of what is on (a square is near enough)
    im = Image.fromarray((on * 255).astype(np.uint8)); s = im.resize((max(1, im.width // 4), max(1, im.height // 4)), Image.BOX).point(lambda v: 255 if v else 0); from PIL import ImageFilter
    k = r // 4 * 2 + 1; s = s.filter(ImageFilter.MaxFilter(k)); return np.asarray(s.resize(im.size, Image.NEAREST)) > 127


NPC = {'상인': 'merchant', '창고지기': 'keeper', '순간이동사': 'teleporter', '시장 안내인': 'mkguide', '촌장': 'elder', '카엘': 'kael', '지도 제작자': 'cartographer', '정령 신관': 'spiritpriest', '세리아': 'seria', '경비병': 'guard', '교관': 'instructor', '대장장이': 'smith', '가죽 장인': 'leatherworker', '사냥꾼': 'hunter', '떠돌이 상인': 'peddler', '보석상': 'jeweler', '재단사': 'tailor', '이레네': 'irene'}


def village(f, c, roads, wall, plan):
    """the plan of a village (its own metres, north up) set down round c: its roads and squares, where one starts and wakes, who stands where. wall: 담 자료.json, whose gates say which way one passes. A great road runs through every gate and ends 14 m outside; there the roads of the island take over. plan: island/harben.json, z southward; what it says goes before the plan of the bundle"""
    with open(f, encoding='utf8') as h: V = json.load(h)
    with open(wall, encoding='utf8') as h: D = json.load(h)
    with open(plan, encoding='utf8') as h: H = json.load(h)
    at = lambda p: [round(c[0] + p[0], 1), round(c[1] - p[1], 1)]; R = V['반지름'] + 4; out = []; far = lambda p: math.hypot(p[0] - c[0], p[1] - c[1]); ways = []; doors = []
    for g in D['문']:
        G = (c[0] + g['x'], c[1] + g['z']); t = math.radians(g['담 방향'] * 22.5); n = np.array([-math.sin(t), -math.cos(t)]); n = n if n @ (g['x'], g['z']) > 0 else -n; to = lambda d: [round(float(G[0] + n[0] * d), 1), round(float(G[1] + n[1] * d), 1)]
        q = [[c[0] + x, c[1] + z] for x, z in H['큰길'][g['이름']]]
        if not q: q = min(([at(p) for p in o['점']] for o in V['길'][:4]), key=lambda q: min(math.dist(G, p) for p in q)); q = q if far(q[0]) < far(q[-1]) else q[::-1]
        k = min(range(len(q)), key=lambda i: math.dist(q[i], G)); ways.append([p for p in q[:k] if math.dist(p, G) > 20] + [to(-14), to(-7), to(0), to(7), to(14)]); doors.append((*to(14), n))
    used = set(); ahead = lambda g, p: float(g[2] @ (p[0] - g[0], p[1] - g[1])) / max(1e-6, math.dist(p, g[:2]))
    for o in roads:
        P = o['점']; run = []; L = []
        for p in P:
            if far(p) > R + 22: run.append(p)
            elif run: L.append(run); run = []
        if run: L.append(run)
        if len(L) == 1 and len(L[0]) == len(P): out.append(o); continue
        for q in L:
            if len(q) < 2: continue
            for end in (0, -1):
                if far(q[end]) < R + 54:       # it came from the village, or goes there
                    g = min(doors, key=lambda g: math.dist(g[:2], q[end])); used.add(g[:2])
                    while len(q) > 3 and math.dist(g[:2], q[end]) < 100 and ahead(g, q[end]) < 0.5: q = q[1:] if end == 0 else q[:-1]      # one walks up to a gate from its front, not along the wall
                    n = max(1, int(math.dist(g[:2], q[end]) // 12)); add = [[q[end][0] + (g[0] - q[end][0]) * k / n, q[end][1] + (g[1] - q[end][1]) * k / n] for k in range(1, n + 1)]; q = add[::-1] + q if end == 0 else q + add
            out.append({**o, '점': q})
    for g in doors:                          # a gate no road of the island came to: a path to the nearest that lies before it
        if g[:2] in used: continue
        N = [p for o in out for p in o['점'] if math.dist(p, g[:2]) < 170 and ahead(g, p) > 0.6]
        if N: p = min(N, key=lambda p: math.dist(p, g[:2])); n = max(1, int(math.dist(p, g[:2]) // 12)); out.append({'점': [[g[0] + (p[0] - g[0]) * k / n, g[1] + (p[1] - g[1]) * k / n] for k in range(n + 1)], '폭': 4.5})
    out += [{'점': q, '폭': 10, '큰길': 1} for q in ways] + [{'점': [[c[0] + x, c[1] + z] for x, z in q], '폭': 6} for q in H['샛길']]; P = {}
    for a in V['자리']: P.setdefault(a['이름'], []).append(at(a['자리']))
    P.update({n: [[round(c[0] + x, 1), round(c[1] + z, 1)] for x, z in L] for n, L in H['사람'].items()})
    return dict(c=c, gates=[[c[0] + g['x'], c[1] + g['z']] for g in D['문']], roads=out, squares=[{'x': at(a['p'])[0], 'z': at(a['p'])[1], '반지름': a['r']} for a in V['광장']], s=P['시작 자리'][0], a=P['부활 자리'][0], npcs=[[NPC[n], *p] for n, L in P.items() if n in NPC for p in L], trees=[[round(c[0] + x, 1), round(c[1] + z, 1)] for x, z in H['큰나무']], houses=[at(q['문앞']) + [q['폭'], q['깊이']] for q in V['집']], R=V['반지름'])


def piece(im, ax, ay, K): return lambda x, z: (round(x - ax / K, 3), round(z - ay / K / SP, 3))
