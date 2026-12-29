# Strips along a line (GROUND.md, "띠"): a shore or a road is laid from baked pieces, each with a way it comes in and a way it goes out (eight ways, 45 degrees apart).
# chain() finds the pieces that follow a line best: one piece's end is the next one's start, in and out agree, and the same picture is not seen twice on one screen.
# The line gives way to the pieces, never the pieces to the line: what comes back is the line as it lies now, and the water, the road and the shut ground are made from that.
import json, math, os
import numpy as np

STOP = []; SP = math.sin(0.5); SEE = (47, 55)           # the slant; a PC's screen in metres


EASE = (0.4, 7.0)          # along the open sea: how much of the pull towards the line is left, and what each straight piece after the second costs


def pieces(folder, data):                    # name -> way in, way out, the step it makes (x, z in metres) and its picture
    with open(os.path.join(folder, data), encoding='utf8') as h: D = json.load(h)
    K = D['점_한미터']; out = []
    for n, p in D['띠'].items():
        a, b = p['시작점'], p['끝점']; out.append(dict(n=n, i=int(p['들어옴']) % 360 // 45, o=int(p['나감']) % 360 // 45, d=((b[0] - a[0]) / K, (b[1] - a[1]) / K / SP), im=os.path.join(folder, p['그림']), a=a, s=p['크기'], K=K))
    return out, D


def curve(p, n=6):                           # the line inside a piece: straight, or one even bend from the way in to the way out
    dx, dz = p['d']; t = np.linspace(0, 1, n + 1)
    if p['i'] == p['o']: return np.c_[t * dx, t * dz]
    a, b = math.radians(p['i'] * 45), math.radians(p['o'] * 45); L = math.hypot(dx, dz) * 1.05; u, v = np.array([math.cos(a), -math.sin(a)]) * L, np.array([math.cos(b), -math.sin(b)]) * L
    t = t[:, None]; return (t ** 3 - 2 * t ** 2 + t) * u + (3 * t ** 2 - 2 * t ** 3) * np.array([dx, dz]) + (t ** 3 - t ** 2) * v


def even(L, step=1.0, closed=False):         # the same line with a point every step
    L = np.asarray(L, float); L = np.vstack([L, L[:1]]) if closed else L; s = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; n = max(2, int(round(s[-1] / step)) + 1); t = np.linspace(0, s[-1], n); return np.c_[np.interp(t, s, L[:, 0]), np.interp(t, s, L[:, 1])]


def calm(L, m, closed=False):                # bends tighter than about m metres are ironed out: no piece could follow them
    n = max(1, int(m)); k = np.hanning(2 * n + 3)[1:-1]; k /= k.sum(); P = np.vstack([L[-n - 1:-1], L, L[1:n + 1]]) if closed else np.vstack([2 * L[:1] - L[n:0:-1], L, 2 * L[-1:] - L[-2:-n - 2:-1]])
    q = np.c_[np.convolve(P[:, 0], k, 'valid'), np.convolve(P[:, 1], k, 'valid')]; return q


def chain(L, Q, closed=False, width=500, slip=0.25, seed=0, near=0.10, start=None, goal=None, want=None, calmly=0):
    """L: a point a metre (want: the kind of piece each of them takes); start: the way it sets out; goal: x, z and way it must end with; calmly: what a bend costs that takes back the one before it (pieces of the second kind only: left, right, left, right along the open sea looks like the teeth of a saw; there the line may stray further instead); Q: the pieces. Returns [(piece, x, z of its start)], how far the laid line strays from L, and the slip shared out over the joints"""
    if not closed and len(L) < 8: return [], 0, 0
    r = np.random.default_rng(seed); by = {}; C = [curve(p) for p in Q]; LEN = [np.hypot(*np.diff(c, axis=0).T).sum() for c in C]
    for k, p in enumerate(Q): by.setdefault(p['i'], []).append(k)
    N = len(L); P = np.vstack([L, L[1:60]]) if closed else L; T = np.gradient(P, axis=0); way = np.degrees(np.arctan2(-T[:, 1], T[:, 0])) % 360
    h0 = [start] if start is not None else [i for i in range(8) if abs((way[0] - i * 45 + 180) % 360 - 180) < 46]; best = None; ends = []
    beam = [(0.0, 0, 0.0, 0.0, h, None, h) for h in h0]        # cost, place on the line, x and z off its first point, way, link, first way
    for step in range(int(N / 5) + 30):
        new = {}
        for c, s, x, z, h, link, f in beam:
            for k in by.get(h, ()):
                nx, nz = x + Q[k]['d'][0], z + Q[k]['d'][1]; a = max(0, s + int(LEN[k] * 0.4)); b = min(len(P), s + int(LEN[k] * 1.7) + 2)
                if a >= b: continue
                X = np.array([nx + L[0][0], nz + L[0][1]]); d = np.hypot(*(P[a:b] - X).T); j = int(d.argmin()); e = float(d[j]); j += a
                loose = calmly and Q[k].get('kind') == 1
                if e > (24 if loose else 12) or (want is not None and Q[k]['kind'] != want[(s + j) // 2 % N]): continue
                mid = C[k][3] + (x + L[0][0], z + L[0][1]); em = float(np.hypot(*(P[s:j + 1] - mid).T).min()) if j > s else 9
                t = abs((way[min(j, len(way) - 1)] - Q[k]['o'] * 45 + 180) % 360 - 180); cost = c + (near * EASE[0] * (e * e + em * em + 0.004 * (e ** 4 + em ** 4)) + (t / 45) ** 2 * 0.5 if loose else near * (e * e + em * em + 0.02 * (e ** 4 + em ** 4)) + (t / 45) ** 2 * 0.6) + r.random() * 0.2
                if loose and Q[k]['i'] != Q[k]['o']:
                    q, back, mine = link, 0, (Q[k]['o'] - Q[k]['i'] + 4) % 8 - 4
                    while q and back < 7:
                        a_ = (Q[q[1]]['o'] - Q[q[1]]['i'] + 4) % 8 - 4
                        if a_: cost += calmly * (1 - back / 7) * (1.0 if a_ != mine else 0.25); break
                        q = q[0]; back += 1
                even_ = loose and Q[k]['i'] == Q[k]['o']      # straight ones have three pictures (dress.shore chooses among them): up to four may follow one another
                if even_:
                    q, back = link, 0
                    while q and back < 6 and Q[q[1]]['im'] == Q[k]['im']: q = q[0]; back += 1
                    cost += EASE[1] * max(0, back - 1)
                if link and not even_ and Q[link[1]]['im'] == Q[k]['im']: cost += 90          # never one beside itself if there is any other way
                q, back = link, 0          # the same picture again on one screen
                while q and back < 9 and not even_:
                    if Q[q[1]]['im'] == Q[k]['im'] and abs(q[2] - x) < SEE[0] and abs(q[3] - z) < SEE[1]: cost += 16 * (1.25 - math.hypot((q[2] - x) / SEE[0], (q[3] - z) / SEE[1]))
                    q = q[0]; back += 1
                l2 = (link, k, x, z); o = Q[k]['o']
                if closed and j >= N - 12 and o == f:
                    g = math.hypot(nx, nz); n = depth(l2)
                    if g <= slip * n: ends.append((cost + 6 * g / n / slip, l2, (nx, nz)))
                if goal and j >= len(P) - 7 and o == goal[2]:      # it must end there and that way: what little is wrong is shared out over the joints
                    v = (nx + L[0][0] - goal[0], nz + L[0][1] - goal[1]); g = math.hypot(*v); n = depth(l2)
                    if g <= slip * n + 0.15: ends.append((cost + 6 * g / n / slip, l2, v))
                if not closed and not goal and j >= len(P) - 7: ends.append((cost + 1.2 * float(np.hypot(*(L[-1] - X))), l2, (0, 0)))
                if j >= (N + 8 if closed else len(P) - 1): continue
                key = (round(nx * 1.5), round(nz * 1.5), o, f, k); v = new.get(key)
                if v is None or cost < v[0]: new[key] = (cost, j, nx, nz, o, l2, f)
        if not new: STOP.append((max(q[1] for q in beam), N)); break
        beam = sorted(new.values(), key=lambda q: q[0] - 0.9 * q[1] / 8)[:width]
        if ends and min(e[0] for e in ends) < beam[0][0] - 40: break
    if not ends: return None, None, None
    c, link, gap = min(ends, key=lambda e: e[0]); out = []
    while link: out.append((link[1], link[2] + L[0][0], link[3] + L[0][1])); link = link[0]
    out = out[::-1]; n = len(out); out = [(Q[k], x - gap[0] * i / n, z - gap[1] * i / n) for i, (k, x, z) in enumerate(out)]
    lay = line(out); far = max(float(np.hypot(*(P - q).T).min()) for q in lay); return out, far, math.hypot(*gap) / max(1, n)


def depth(l):
    n = 0
    while l: n += 1; l = l[0]
    return n


def line(ch):                                # the laid line, a point every metre and a half or so
    return np.vstack([curve(p)[:-1] + (x, z) for p, x, z in ch] + [np.array([[ch[-1][1] + ch[-1][0]['d'][0], ch[-1][2] + ch[-1][0]['d'][1]]])])


def twice(ch):                               # pairs of the same picture that fit on one screen
    M = [(p['im'], x + p['d'][0] / 2, z + p['d'][1] / 2) for p, x, z in ch]; return sum(a[0] == b[0] and abs(a[1] - b[1]) < SEE[0] and abs(a[2] - b[2]) < SEE[1] for i, a in enumerate(M) for b in M[:i])


def beside(ch): return sum(a[0]['im'] == b[0]['im'] for a, b in zip(ch, ch[1:]))      # how often a picture lies next to itself


def sheet(ch, lift=0, box=None, K=20.42, under=None):      # a picture of a chain, for a look
    from PIL import Image
    x0, z0, x1, z1 = box; W, H = int((x1 - x0) * K), int((z1 - z0) * K * SP); o = under or Image.new('RGBA', (W, H), (60, 58, 40, 255)); f = K / 40.84
    for p, x, z in ch:
        im = Image.open(p['im']).convert('RGBA'); im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS); o.alpha_composite(im, (0, 0)) if 0 else paste(o, im, round((x - x0) * K - p['a'][0] * f), round((z - z0) * K * SP - p['a'][1] * f))
    return o


def paste(o, im, x, y):
    a, b = max(0, -x), max(0, -y)
    if a < im.width and b < im.height and x < o.width and y < o.height: o.alpha_composite(im.crop((a, b, im.width, im.height)), (x + a, y + b))
