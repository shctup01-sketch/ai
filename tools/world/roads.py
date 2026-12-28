# The roads of the island laid with baked pieces (GROUND.md, "띠"): roads that go on into each other are one long line, the others leave it by a fork, and what leads nowhere further ends in the grass.
import hashlib, json, math, os, pickle
import numpy as np
import strips


def load(folder):                            # straight and bent pieces (they may be laid either way round), forks, ends
    with open(os.path.join(folder, '띠 자료.json'), encoding='utf8') as h: D = json.load(h)
    K = D['점_한미터']; two, fork, end = [], [], []; pt = lambda e: e['자리']; way = lambda e: int(e['밖으로']) % 360 // 45
    for n, p in D['띠'].items():
        E = p['끝들']; im = os.path.join(folder, '띠', p['그림']); d = lambda a, b: ((pt(b)[0] - pt(a)[0]) / K, (pt(b)[1] - pt(a)[1]) / K / strips.SP); one = lambda a, b: dict(n=n, i=(way(a) + 4) % 8, o=way(b), d=d(a, b), im=im, a=pt(a), K=K)
        if len(E) == 1: end.append(dict(n=n, i=(way(E[0]) + 4) % 8, im=im, a=pt(E[0]), K=K))
        elif len(E) == 2: two += [one(E[0], E[1]), one(E[1], E[0])]
        else: fork += [{**one(a, b), 'b': d(a, E[2]), 'bo': way(E[2])} for a, b in ((E[0], E[1]), (E[1], E[0]))]
    return two, fork, end


def strokes(R):                              # roads whose ends meet: the two that go straightest on become one
    R = [dict(점=[list(p) for p in r['점']], 폭=r['폭'], big=int(bool(r.get('큰길')))) for r in R if len(r['점']) > 1]; go = True
    while go:
        go = False; best = None
        for i, a in enumerate(R):
            for j in range(i):
                b = R[j]
                for ea in (0, -1):
                    for eb in (0, -1):
                        if math.dist(a['점'][ea], b['점'][eb]) > 6: continue
                        u, v = out(a['점'], ea), out(b['점'], eb); t = abs((math.degrees(math.atan2(*u) - math.atan2(-v[0], -v[1])) + 180) % 360 - 180); c = t + 40 * abs(a['big'] - b['big']) + 6 * abs(a['폭'] - b['폭'])
                        if t < 75 and (best is None or c < best[0]): best = (c, i, j, ea, eb)
        if best:
            _, i, j, ea, eb = best; a, b = R[i], R[j]; A = a['점'][::-1] if ea == 0 else a['점']; Bp = b['점'] if eb == 0 else b['점'][::-1]; n = dict(점=A + Bp[1:], 폭=max(a['폭'], b['폭']), big=max(a['big'], b['big'])); R = [r for k, r in enumerate(R) if k not in (i, j)] + [n]; go = True
    return R


def out(P, e):                               # the way a line leaves at that end
    Q = strips.even(P, 2); q = Q if e == -1 else Q[::-1]; k = min(8, len(q) - 1); return (q[-1] - q[-1 - k])


def lay(R, folder, cache, near=0.35, width=160):
    """[(piece, x, z)], and the roads as they lie: {점, 폭, 끝: [it ends in the grass here, and here]}"""
    f = os.path.join(cache, 'roads.pkl'); key = hashlib.md5(pickle.dumps([(r['점'], r['폭']) for r in R] + [near, width]) + open(__file__, 'rb').read() + open(strips.__file__, 'rb').read() + open(os.path.join(folder, '띠 자료.json'), 'rb').read()).hexdigest()
    if os.path.exists(f):
        o = pickle.load(open(f, 'rb'))
        if o['key'] == key: return o
    two, fork, end = load(folder); S = strokes(R); ln = lambda P: float(np.hypot(*np.diff(np.array(P), axis=0).T).sum()); S.sort(key=lambda r: (-r['big'], -r['폭'], -ln(r['점']))); done = []; bad = []; roads = []; J = [0, 0]

    def join(p, away):                       # a straight piece of a road that lies near p, changed for a fork whose arm goes the way we want
        best = None
        for a, ch in enumerate(done):
            for b, (q, x, z) in enumerate(ch):
                if not q['n'].startswith('곧음') or abs(x - p[0]) > 40 or abs(z - p[1]) > 40: continue
                for k in fork:
                    if k['i'] != q['i'] or k['o'] != q['o'] or abs(k['d'][0] - q['d'][0]) > 0.15 or abs(k['d'][1] - q['d'][1]) > 0.15: continue
                    e = (x + k['b'][0], z + k['b'][1]); t = abs((math.degrees(math.atan2(-away[1], away[0])) - k['bo'] * 45 + 180) % 360 - 180); c = math.dist(e, p) + t * 0.25
                    if t < 100 and (best is None or c < best[0]): best = (c, a, b, k, e)
        if best is None or best[0] > 45: return None
        return best

    for r in S:
        L = strips.even(r['점'], 1.0); ends = [None, None]
        if len(L) < 9: continue
        for e in (0, 1):
            p = L[0] if e == 0 else L[-1]; d = [min(np.hypot(*(strips.line(c) - p).T)) for c in done]
            if d and min(d) < 16: ends[e] = join(p, -out(r['점'], 0) if e == 0 else -out(r['점'], -1))
        if ends[0] and ends[1] and ends[0][1:3] == ends[1][1:3]: ends[1] = None
        kw = {}
        if ends[0]: e = np.array(ends[0][4]); k = int(np.hypot(*(L - e).T)[:60].argmin()); L = np.vstack([np.linspace(e, L[min(k + 8, len(L) - 1)], 9)[:-1], L[min(k + 8, len(L) - 1):]]); kw['start'] = ends[0][3]['bo']
        if ends[1]: e = np.array(ends[1][4]); k = len(L) - 1 - int(np.hypot(*(L[::-1] - e).T)[:60].argmin()); m = max(1, k - 8); L = np.vstack([L[:m], np.linspace(L[m], e, 9)]); kw['goal'] = (float(e[0]), float(e[1]), (ends[1][3]['bo'] + 4) % 8)
        L = strips.even(L, 1.0); C = strips.calm(L, 4); C[0], C[-1] = L[0], L[-1]; ch = None
        for w in (width, width * 5):
            if len(C) >= 9: ch, far, slip = strips.chain(C, two, False, width=w, near=near, **kw)
            if ch: break
        if not ch and 'goal' in kw: kw.pop('goal'); ends[1] = None; ch, far, slip = strips.chain(C, two, False, width=width * 3, near=near, **kw)
        if not ch: bad.append((np.round(L[0]).tolist(), len(L))); roads.append(dict(점=[[float(a), float(b)] for a, b in L[::4]], 폭=r['폭'], 끝=[0, 0])); continue
        for e in ends:
            if e: _, a, b, k, _ = e; q, x, z = done[a][b]; done[a][b] = (k, x, z); J[0] += 1
        stop = []
        for e in (0, 1):                     # does another road begin here? then it goes on; if not, it ends in the grass
            p = r['점'][0 if e == 0 else -1]; on = ends[e] or any(math.dist(p, q) < 16 for o in S if o is not r for q in o['점']); stop.append(0 if on else 1)
        l = strips.line(ch); tail = []
        for e in (0, 1):
            if stop[e]:
                q, x, z = ch[0] if e == 0 else ch[-1]; h = (q['i'] + 4) % 8 if e == 0 else q['o']; p = (x, z) if e == 0 else (x + q['d'][0], z + q['d'][1]); t = next(t for t in end if t['i'] == h); tail.append((dict(t, d=(0, 0), o=h), *p)); a = math.radians(h * 45); v = np.array([[p[0] + math.cos(a) * 7, p[1] - math.sin(a) * 7]]); l = np.vstack([v, l]) if e == 0 else np.vstack([l, v]); J[1] += 1
        done.append(ch); done.append(tail) if tail else None; roads.append(dict(점=np.round(l, 2).tolist(), 폭=r['폭'], 끝=stop, far=far))
    o = dict(key=key, pieces=[(q['n'], float(x), float(z), q['a'], q['im'], q['K']) for c in done for q, x, z in c], roads=roads, bad=bad, forks=J[0], ends=J[1], strokes=len(S), twice=sum(strips.twice(c) for c in done)); pickle.dump(o, open(f, 'wb')); return o
