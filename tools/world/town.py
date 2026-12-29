# A village set up from baked houses (GROUND.md, "마을"): houses, yard things, the wall and its gates become things of the game on pages of their own at the end of props.json.
# island.py calls it. The bundles stay as they were handed over; what is known only here (where a door is, which house may stand where) is in HOUSE.
import json, math, os
import numpy as np
from PIL import Image, ImageFilter

SP = math.sin(0.5); K = 40.84; ID = 'harben'
SETS = ('하르벤 집과 마당 1', '하르벤 대장간 1', '하르벤 여느 집 셋 1', '하르벤 신전 2', '하르벤 여관 1', '하르벤 촌장 집 1', '하르벤 석상과 우물 1', '하르벤 망루 1')
HOUSE = {'집1': dict(door=(-7.4, 0.4)), '집2': dict(door=(4.9, 0.6)), '집3': dict(door=(-12.4, 0.8)), '집5': dict(door=(-0.4, -3.4)), '집4': dict(door=(13.6, 1.2), tall=1), '대장간': dict(door=(1.0, 1.4), d=0.5, fl=0.16, wide=[7, 255, 156, 74, 4.5, 0]),
         '신전': dict(door=(0.0, 5.0), tall=1, own=1), '여관': dict(door=(0.3, 1.4), tall=1, own=1), '촌장집': dict(door=(3.5, 0.9), own=1), '석상': dict(own=1), '망루': dict(own=1)}      # the place before the door, in the bundle's own metres
SHOP = {'신전': '신전', '여관': '여관', '촌장 집': '촌장집', '대장간': '대장간', '무기점': '집5', '창고': '집3'}      # the leather worker stands before the tanner's, the store is the long one


def crumbs(a):                               # points left over from another piece far off
    c = np.flatnonzero(np.diff(np.r_[0, (a[..., 3] > 0).any(0), 0])); g = []
    for s, e in zip(c[::2], c[1::2]):
        if g and s - g[-1][1] <= 40: g[-1][1] = e
        else: g.append([s, e])
    for s, e in g:
        if e - s < 9 and len(g) > 1: a[:, s:e] = 0
    return a


def groups(ART):
    """every building and yard thing of the bundles: name -> its strips (picture, corner in points, depth, feet), its shadow and its light"""
    out = {}
    for si, f in enumerate(SETS):
        d = os.path.join(ART, f); D = json.load(open(os.path.join(d, '집 자료.json'), encoding='utf8')); G = {}
        for p in D['조각']:
            if p.get('맨밑'): continue
            n = p['이름'].split('_')[0] + ('' if p['이름'] in HOUSE else f"|{si}|{p.get('묶음') or p['그림']}"); G.setdefault(n, []).append(p)
        if '집3' in G:                       # the lanterns of the other two houses came in the first one's bundle
            for p in [p for p in G['집3'] if p['왼쪽 위(점)'][0] > -100]: G['집3'].remove(p); n = '집5' if p['왼쪽 위(점)'][0] < 340 else '집4'; o = min(G[n], key=lambda o: abs(o['왼쪽 위(점)'][0] - p['왼쪽 위(점)'][0])); G[n].append({**p, 'z': o['z'] + 0.05, 'over': 1})
        for n, L in G.items():
            r = []
            for p in L:
                a = crumbs(np.array(Image.open(os.path.join(d, '조각', p['그림'])).convert('RGBA'))); X, Y = p['왼쪽 위(점)']
                if a[..., 3].any(): r.append(dict(a=a, X=X, Y=Y, x=p['x'], z=p['z'], over=p.get('over'), q=[q for q in p.get('막는자리들') or [p.get('막는자리')] if q]))
            g = dict(r=r, fd=bool(L[0].get('옅어짐')), folder=d)
            for k, m in (('그늘', 'sh'), ('빛', 'gl')):
                e = next((p[k] for p in L if k in p), None)
                if e: g[m] = [np.array(Image.open(os.path.join(d, k, e['그림'])).convert('RGBA')), *e['왼쪽 위(점)'], e['크기']]
            out[n] = g
        if '집3' in G:
            a, X, Y, s = out['집3']['gl']
            for n, u, v in (('집5', -100, 340), ('집4', 340, 9999)): out[n]['gl'] = [a[:, max(0, u - X):max(0, v - X)].copy(), max(X, u), Y, s]
            out['집3']['gl'][0] = a[:, :-100 - X].copy(); out['집3']['sh'][0][:, 380:] = 0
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


def layout(V, G, roads, c, wall, fix=(), seed=11):
    """who stands where, in metres from the middle (z southward): [(group, x, z)] with x, z what is added to the bundle's own places. fix: what already has its place. Houses first, each on its plot and no kind twice among neighbours; then a yard for each, its things chosen anew every time"""
    r = np.random.default_rng(seed); f = lambda p: (p[0], -p[1]); P = Plot(); Q = Plot(); out = []; stand = []
    for o in roads:
        q = [(x - c[0], z - c[1]) for x, z in o['점']]
        if min(math.hypot(*p) for p in q) < 150: P.road(q, max(o['폭'], 6) / 2 + 1); o['폭'] >= 10 and Q.road(q, o['폭'] / 2)
    for a in V['광장']: P.disc(*f(a['p']), a['r'] + 1); Q.disc(*f(a['p']), a['r'])
    for a in V['자리']: P.disc(*f(a['자리']), 2.2); Q.disc(*f(a['자리']), 2)
    for t in V['큰나무']: P.disc(*f(t), 3)
    a, b, c, d = V['훈련장']; P.a[P.rect(a - 1, -d - 1, c + 1, -b + 1)] = True
    for n, u, v in fix: b = box(G[n]); P.a[P.rect(b[0] + u - 1.5, b[1] + v - 1.5, b[2] + u + 1.5, b[3] + v + 1.5)] = True; out.append((n, u, v))
    for x, z in wall: P.disc(x, z, 4)
    ring = np.array(V['둘레']) * (1, -1); a = np.arctan2(P.z, P.x); t = np.arctan2(ring[:, 1], ring[:, 0]); o = np.argsort(t); P.a |= np.hypot(P.x, P.z) > np.interp(a, t[o], np.hypot(*ring[o].T), period=2 * math.pi) - 3
    field = Plot()
    for a in V['막지않는밭']: from PIL import ImageDraw; im = Image.new('L', (P.n, P.n)); ImageDraw.Draw(im).polygon([((x + P.R) * 2, (z + P.R) * 2) for x, z in map(f, a['둘레'])], fill=1); field.a |= np.asarray(im) > 0
    plots = sorted(V['집'], key=lambda h: (h['이름'] not in SHOP, h['이름'] == '살림집', -h['문앞'][1])); lost = []; yard = []; has = []
    for h in plots:
        x, z = f(h['문앞']); best = None
        for n in [SHOP[h['이름']]] if h['이름'] in SHOP else [k for k in HOUSE if k != '대장간' and not HOUSE[k].get('own')]:
            b = box(G[n]); D = HOUSE[n]['door']; same = sum(max(0, 48 - math.hypot(x - u, z - v)) / 8 for m, u, v in stand if m == n) + 9 * any(m == n and math.hypot(x - u, z - v) < 26 for m, u, v in stand)
            for dz in (0, -1, -2, 1, -3, -4, 2, -5):
                for dx in (0, 1.5, -1.5, 3, -3, 4.5, -4.5):
                    u, v = x + dx - D[0], z + dz - D[1]; s = P.rect(b[0] + u - 0.8, b[1] + v - 0.8, b[2] + u + 0.8, b[3] + v + 0.6)
                    if (P.a | field.a)[s].any(): continue
                    if Q.a[Q.rect(b[0] + u, b[1] + v - (12 if HOUSE[n].get('tall') else 5), b[2] + u, b[1] + v)].any(): continue      # nobody stands right behind it
                    hide = lambda e, p, X, Z: e[0] - 0.5 < X < e[2] + 0.5 and e[1] - (12 if HOUSE[p].get('tall') else 7) < Z < e[3]; hid = sum(hide((b[0] + u, b[1] + v, b[2] + u, b[3] + v), n, X, Z) + hide(e, m, x + dx, z + dz) for (m, X, Z), e in zip(stand, has))      # doors no one could see
                    c = same + 12 * hid + 0.5 * abs(dx) + 0.6 * abs(dz) + r.random() * 2 + (3 if HOUSE[n].get('tall') and h['문앞'][1] < 60 else 0)
                    if best is None or c < best[0]: best = (c, n, u, v, x + dx, z + dz)
        if not best: lost.append((h['이름'], *h['문앞'])); continue
        _, n, u, v, x, z = best; b = box(G[n]); P.a[P.rect(b[0] + u, b[1] + v, b[2] + u, b[3] + v + 0.5)] = True; P.disc(x, z + 1, 1.8); out.append((n, u, v)); stand.append((n, x, z)); has.append((b[0] + u, b[1] + v, b[2] + u, b[3] + v)); yard.append((n, u, v, b))
    kinds = {}
    for n in G:
        if '|' in n: kinds.setdefault(n.split('|')[0], []).append(n)
    def put(n, x, z):                        # its feet (or, if it has none, the middle of its lower edge) come to lie at x, z
        g = G[n]; b = box(g)
        if b: u, v = x - (b[0] + b[2]) / 2, z - b[3]; s = P.rect(b[0] + u - 0.3, b[1] + v - 0.3, b[2] + u + 0.3, b[3] + v + 0.3)
        else: p = g['r'][0]; u, v = x - (p['X'] + p['a'].shape[1] / 2) / K, z - p['z']; s = P.rect(x - 0.5, z - 0.5, x + 0.5, z + 0.3)
        if P.a[s].any(): return False
        P.a[s] = True; out.append((n, u, v)); return True
    fence = {'왼': [([n for n in G if n.startswith('울타리|0|') and n[6:8] in ('03', '04', '05', '06')], (-11.8, -0.6)), ([n for n in G if n.startswith('울타리|2|') and n[6:8] in ('04', '05', '06')], (-20.0, 0.4))], '오': [([n for n in G if n.startswith('울타리|0|') and n[6:8] in ('07', '08')], (12.0, 0.0)), ([n for n in G if n.startswith('울타리|2|') and n[6:8] in ('07', '08')], (17.9, 0.7))]}
    for n, u, v, b in yard:
        L, R_, F = b[0] + u, b[2] + u, b[3] + v; pick = lambda k: kinds[k][int(r.integers(len(kinds[k])))]
        if HOUSE[n].get('own'):              # its own yard as it was baked with it
            i = next(k for k, s in enumerate(SETS) if n[:2] in s)
            for m in G:
                if f'|{i}|' in m:
                    e = box(G[m]); s = P.rect(e[0] + u, e[1] + v, e[2] + u, e[3] + v) if e else None
                    if e and P.a[s].any(): continue
                    if e: P.a[s] = True
                    out.append((m, u, v))
            continue
        for side in '왼오':
            if r.random() > 0.55: continue
            names, c = fence[side][int(r.integers(2))]; w, q = (L if side == '왼' else R_) - c[0], F - c[1]; fits = []
            for m in names: e = box(G[m]); fits.append(not P.a[P.rect(e[0] + w, e[1] + q, e[2] + w, e[3] + q)].any())
            if all(fits):
                for m in names: e = box(G[m]); P.a[P.rect(e[0] + w, e[1] + q, e[2] + w, e[3] + q)] = True; out.append((m, w, q))
        sides = [-1, 1]; r.shuffle(sides); X = lambda s, d: L - d if s < 0 else R_ + d
        if r.random() < 0.45: put(pick('빨랫줄'), X(sides[0], 3.4), F - 2.5 - 2 * r.random())
        if n == '대장간': put('석탄과 쇠|1|02_석탄과 쇠', u - 4.5, v + 4.7); put('숫돌|1|03_숫돌', u + 8.2, v - 1.1); put('물통|1|09_물통', u + 7.6, v + 0.2)
        if r.random() < 0.6 or n == '대장간': put(pick('장작터'), X(sides[1], 1.7), F - 1 - 3 * r.random())
        for k in range(int(r.integers(1, 4))): put(pick('통' if r.random() < 0.6 else '상자'), X(sides[k % 2], 0.9 + 0.3 * r.random()), F - 0.4 - 2.4 * r.random())
        for k in ('바구니', '두레박', '물통', '걸상', '삽', '도끼', '부서진 통'):
            if r.random() < 0.2: put(pick(k), L + (R_ - L) * r.random(), F + 0.7 + 0.5 * r.random())
    return out, lost, stand


def pack(G, W, things, walls, gates, c):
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
        pics[name + '_glow'] = a; new[name + '_glow'] = dict(b=ID + '_glow', c='stone', s=[name + '_glow', 0, 0, a.shape[1], a.shape[0], 0, 0], t=0, ppm=K, jit=0, wd=ID); e['gw'] = dict(of=name + '_glow', at=[r2(X - x * K), r2(Y - z0 * K * SP)], st=[[u, v, round(z - z0, 3)] for u, v, z in P2], d=H.get('d', 0.12), nt=1.35)
        if H.get('fl'): e['gw']['fl'] = H['fl']
        v = a[..., :3].max(2) / 255 * (a[..., 3] / 255); spots = []
        for j, i in np.argwhere(v > 0.72):
            for q in spots:
                if abs(q[0] / q[2] - i) < K and abs(q[1] / q[2] - j) < K: q[0] += i; q[1] += j; q[2] += 1; break
            else: spots.append([float(i), float(j), 1])
        LT, WD = [3.4, 255, 190, 112, 1.6, 0], H.get('wide', [3, 255, 176, 92, 1.3, 0]); spots = [(*q, LT) for q in spots if q[2] >= 12 and np.count_nonzero(v[max(0, int(q[1] / q[2]) - 5):int(q[1] / q[2]) + 6, max(0, int(q[0] / q[2]) - 4):int(q[0] / q[2]) + 5] > 0.72) > 40]
        left = np.asarray(Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(K * 0.3))) / 255.0; left = left.copy(); yy, xx = np.mgrid[:v.shape[0], :v.shape[1]]
        for q in spots: left[np.hypot(xx - q[0] / q[2], yy - q[1] / q[2]) < K * 0.9] = 0
        while left.max() > 0.2: j, i = np.unravel_index(left.argmax(), left.shape); spots.append((float(i), float(j), 1, WD)); left[np.hypot(xx - i, yy - j) < K * 1.6] = 0
        e['lts'] = []
        for q0, q1, k, T in spots: u, w = X + q0 / k, Y + q1 / k; p = min(S, key=lambda p: abs(p['X'] + p['a'].shape[1] / 2 - u)); up = max(0.2, (p['z'] * K * SP - w) / (K * math.cos(0.5))); e['lts'].append([r2(u / K - x), r2(p['z'] + 0.3 - z0), [T[0], r2(up), *T[1:]]])
    seen = {}
    for n, u, v in things:
        if n not in seen: G[n]['set'] = HOUSE.get(n, {}); k = f'{ID}_{len(seen):02d}'; seen[n] = (k, *thing(k, G[n]))
        k, x, z = seen[n]; place.append((k, round(c[0] + u + x, 3), round(c[1] + v + z, 3)))
    for i, g in enumerate(gates): k = f'{ID}_gate_{i:02d}'; wx, wz = thing(k, g, g['at']); place.append((k, wx, wz))
    for i, (n, a, push, feet, x, z) in enumerate(walls):
        k = f'{ID}_wall_{i:03d}'; wx, wz = round(x * 16) / 16, round(z * 16) / 16; X, Y = round(x * K) + push[0], round(z * K * SP) + push[1]; pics['w' + n] = a      # on whole points of the island, as the baked pieces want it
        new[k] = dict(b=ID + '_wall', c='wall', s=['w' + n, 0, 0, a.shape[1], a.shape[0], r2(X - wx * K), r2(Y - wz * K * SP)], t=4.5, ppm=K, jit=0, wd=ID, fd=1, foot=[[[r2(u + x - wx), r2(v + z - wz)] for u, v in feet]]); place.append((k, wx, wz))
    pages = []; cur = None; at = {}; p0 = J['pages']
    for n, a in sorted(pics.items(), key=lambda q: -q[1].shape[0]):
        h, w = a.shape[:2]
        if cur is None or (cur[1] + w > 2048 and cur[2] + cur[3] + 2 + h > 2048): cur = [np.zeros((2048, 2048, 4), np.uint8), 0, 0, 0]; pages.append(cur)
        if cur[1] + w > 2048: cur[2] += cur[3] + 2; cur[1] = cur[3] = 0
        cur[0][cur[2]:cur[2] + h, cur[1]:cur[1] + w] = a; at[n] = [p0 + len(pages) - 1, cur[1], cur[2]]; cur[1] += w + 2; cur[3] = max(cur[3], h)
    for i, q in enumerate(pages): im = Image.fromarray(q[0][:q[2] + q[3]]); im.save(os.path.join(W, f'p{p0 + i}.webp'), quality=90, method=6, alpha_quality=100); J['ph'].append(im.height)
    J['pages'] = p0 + len(pages)
    for e in new.values():
        for m in ('s', 'sh'):
            if m in e: e[m] = at[e[m][0]] + e[m][3:]
    PR.update(new); json.dump(J, open(f, 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); return place, len(pages)


def fort(folder, c):
    """the wall and the gates as told in 담 자료.json, set down round c: wall pieces, gates by their parts, and their shadows as one picture (the darkest counts, never the sum), cut into tiles: [(picture, x, z of its corner)] at half the points"""
    D = json.load(open(os.path.join(folder, '담 자료.json'), encoding='utf8')); pic = lambda k, n: np.array(Image.open(next(q for q in (os.path.join(folder, k, n.replace('.webp', '.png')), os.path.join(folder, k, n)) if os.path.exists(q))).convert('RGBA')); T = D['토막']; T = T if isinstance(T, dict) else {t['이름']: t for t in T}; W = []; gates = []; sh = []; got = {}
    for o in D['하르벤 담']:
        t = T[o['토막']]; n = o['토막']; got.setdefault(n, (pic('조각', t['그림']), pic('그늘', t['그늘']['그림']) if '그늘' in t else None)); x, z = c[0] + o['x'], c[1] + o['z']; W.append((n, got[n][0], t['밀기'], t['막는자리'], x, z))
        if got[n][1] is not None: sh.append((got[n][1], round(x * K) + t['그늘']['밀기'][0], round(z * K * SP) + t['그늘']['밀기'][1]))
    for d in D['문']:
        P = {}; at = (round((c[0] + d['x']) * K) / K, round((c[1] + d['z']) * K * SP) / K / SP)
        for p in d['조각']: P.setdefault(p.get('묶음') or p['그림'], []).append(p)
        for L in P.values():
            gates.append(dict(at=at, fd=bool(L[0].get('옅어짐')), r=[dict(a=pic('조각', p['그림']), X=p['밀기'][0], Y=p['밀기'][1], x=p['x'], z=p['z'], q=[p['막는자리']] if p.get('막는자리') else []) for p in L]))
            for p in L:
                if '그늘' in p: e = p['그늘']; sh.append((pic('그늘', e['그림']), round(at[0] * K) + e['밀기'][0], round(at[1] * K * SP) + e['밀기'][1]))
    tiles = {}; TW, TH = 512, 256
    for a, X, Y in sh:
        a = a[..., 3]; X, Y = X // 2, Y // 2
        for j in range(Y // TH, (Y + a.shape[0] - 1) // TH + 1):
            for i in range(X // TW, (X + a.shape[1] - 1) // TW + 1):
                t = tiles.setdefault((i, j), np.zeros((TH, TW), np.uint8)); y0, y1, x0, x1 = max(Y, j * TH), min(Y + a.shape[0], j * TH + TH), max(X, i * TW), min(X + a.shape[1], i * TW + TW); s = np.s_[y0 - j * TH:y1 - j * TH, x0 - i * TW:x1 - i * TW]; t[s] = np.maximum(t[s], a[y0 - Y:y1 - Y, x0 - X:x1 - X])
    return W, gates, [(t, i * TW * 2 / K, j * TH * 2 / K / SP) for (i, j), t in sorted(tiles.items()) if t.max() > 5], D
