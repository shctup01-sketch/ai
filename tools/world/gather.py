"""Round the fires of the hunting grounds (after fires.py). Every one: no bush or tall grass within two and a half metres, trodden scorched earth under it, a larger flame.
About one in three in 들길 and 비탈: one heap of things men left, touching each other (a tent, a cart, goods or a fallen wall with three or four barrels and crates against it). For each thing in
the way that is added a small lone stone or bush goes, so no more stands in the way than before; between the heap and all else 2.5 m stay free.
  python gather.py <rpg/world> [ground ...] [x,z ...]"""
import json, os, sys, numpy as np
from PIL import Image
import groundblock, groundplan

BIG = ['camp_020a', 'harben_58', 'camp_060a', 'harben_27', 'harben_62', 'camp_070a', 'harben_23', 'camp_010a', 'camp_090a', 'camp_050a']
SMALL = ['harben_66', 'harben_64', 'harben_76', 'harben_61', 'harben_90', 'harben_57', 'harben_74', 'harben_88', 'harben_80']
FLAT = ['harben_99', 'harben_71', 'harben_100', 'harben_60', 'harben_92', 'harben_101', 'fd_test_bones_31', 'harben_63']
MAN, FOR, WAY = ('harben_', 'camp_', 'farm_', 'field_', 'lamp_'), ('crag_', 'grove_', 'earth_', 'log', 'shore_'), 2.5
BARE, EACH, FLAME = 3.0, 78, 1.7       # metres of bare earth round a fire; metres between two heaps; how much larger the flame is than the village's
WHERE = ('하르벤 들길', '풀숲 비탈')


def cells(foot, x, z):                      # the half-metre cells a thing at (x, z) shuts: a quarter of the cell or more under it
    out = {}
    for R in foot or []:
        P = [(x + a, z + b) for a, b in R]; X = np.arange(np.floor(min(p[0] for p in P) * 2) * 4, np.ceil(max(p[0] for p in P) * 2) * 4) / 8 + 1 / 16; Z = np.arange(np.floor(min(p[1] for p in P) * 2) * 4, np.ceil(max(p[1] for p in P) * 2) * 4) / 8 + 1 / 16
        X, Z = np.meshgrid(X, Z); on = np.zeros(X.shape, bool)
        for (a, b), (c, d) in zip(P, P[1:] + P[:1]):
            if b != d: on ^= ((b > Z) != (d > Z)) & (X < (c - a) * (Z - b) / (d - b) + a)
        for u, v in zip(np.floor(X[on] * 2).astype(int), np.floor(Z[on] * 2).astype(int)): out[u, v] = out.get((u, v), 0) + 1
    return [k for k, n in out.items() if n >= 4]


def dots(foot, x, z):                       # the foot as points an eighth of a metre apart: two things in one heap touch but do not stand in each other
    out = set()
    for R in foot or []:
        Q = [(x + a, z + b) for a, b in R]; X, Z = np.meshgrid(np.arange(np.floor(min(p[0] for p in Q) * 8), max(p[0] for p in Q) * 8 + 1), np.arange(np.floor(min(p[1] for p in Q) * 8), max(p[1] for p in Q) * 8 + 1)); on = np.zeros(X.shape, bool)
        for (a, b), (c, d) in zip(Q, Q[1:] + Q[:1]):
            if b != d: on ^= ((b * 8 > Z) != (d * 8 > Z)) & (X < ((c - a) * (Z / 8 - b) / (d - b) + a) * 8)
        out |= {(int(u) + i, int(v) + j) for u, v in zip(X[on], Z[on]) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    return out


def flames(W):                               # the village's flame FLAME times as large on the same basket, drawn a second time as light ('glo'); its number among the props
    J = json.load(open(f'{W}/props.json', encoding='utf8')); P = J['props']; old = P['harben_fire_at0']
    if 'field_fire_at0' not in P:
        for n in [f'harben_fire_{i}' for i in range(14)] + ['harben_fire_at0']:
            q = json.loads(json.dumps(P[n])); s = q['s']; s[5], s[6] = round(-36.5, 2), round(-60 - 56 / FLAME, 2); q['b'] = 'field_fire'; q['ppm'] = round(q['ppm'] / FLAME, 2); P[n.replace('harben', 'field')] = q
        P['field_fire_at0'].update(an=[n.replace('harben', 'field') for n in old['an']], glo=0.8); json.dump(J, open(f'{W}/props.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))
    return list(P).index('field_fire_at0')


def scorch(W, WJ, at, r):                   # trodden bare earth round each fire, mud-dark at the middle; the game itself frays its edge along the blades of the grass
    mud = [f['im'] for f in WJ['floors']].index('f_mud.webp'); B = {}
    for x, z, big, dark in at:
        for i in range(int((x - 6) // 256), int((x + 6) // 256) + 1):
            for j in range(int((z - 6) // 256), int((z + 6) // 256) + 1):
                if f'{i}_{j}' in WJ['blocks']: B.setdefault((i, j), []).append((x - i * 256, z - j * 256, x, z, big, dark))
    for (i, j), Q in B.items():
        fl = WJ['blocks'][f'{i}_{j}'][2]['fl']; f = f'{W}/x_{i}_{j}.webp'; A = np.asarray(Image.open(f).convert('RGB')).astype(float); yy, xx = np.mgrid[0:257, 0:257]     # each floor lies on the ones before it; the first, bare earth, is under all
        for u, v, x, z, big, dark in Q:
            R = np.random.default_rng(int(x * 16) * 7919 + int(z * 16) & 0x7fffffff); p, h = R.uniform(0, 6.283, 2), big * R.uniform(0.8, 1.2); a = np.arctan2(yy - v, xx - u); d = np.hypot((xx - u) * 0.92, yy - v) / (1 + 0.16 * np.sin(2 * a + p[0]) + 0.13 * np.sin(3 * a + p[1])) / h
            w, m = np.clip((4.0 - d) / 2.2, 0, 1), dark * 0.7 * np.clip((2.4 - d) / 1.6, 0, 1)
            for k in range(1, len(fl)): e = A[257 * ((k - 1) // 3):257 * ((k - 1) // 3 + 1), :, (k - 1) % 3]; e *= 1 - w; e += 255 * m * (fl[k] == mud)
        groundplan.keep(Image.fromarray(A.round().clip(0, 255).astype(np.uint8)), f, lossless=True, method=4)


def put(W, where=WHERE, seed=31, shun=()):       # shun: places (x, z) mapcheck found a narrow gap at: nothing within 6 m of them
    flames(W); P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); r = np.random.default_rng(seed); zone = [z['n'] for z in WJ['zones']]
    B = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 20]; i0, j0 = min(b[0] for b in B), min(b[1] for b in B); H, L = (max(b[1] for b in B) - j0 + 1) * 512, (max(b[0] for b in B) - i0 + 1) * 512; red = np.ones((H, L), np.uint8); own, kind = np.zeros((2, H, L), np.uint8); O = {}
    part = lambda k: np.s_[(k[1] - j0) * 512:(k[1] - j0 + 1) * 512, (k[0] - i0) * 512:(k[0] - i0 + 1) * 512]
    for k in B:
        d = np.asarray(Image.open(f'{W}/d_{k[0]}_{k[1]}.png').convert('RGB')); s = part(k); red[s], own[s], kind[s] = d[..., 0], d[..., 1], d[..., 2]; f = f'{W}/o_{k[0]}_{k[1]}.bin'
        if os.path.exists(f): O[k] = np.fromfile(f, '<i2').reshape(-1, 3)
    at = lambda k, o: np.c_[k[0] * 256 + o[:, 1] / 16, k[1] * 256 + o[:, 2] / 16]; T = [(x, z, N[i], k, n) for k, o in O.items() for n, ((x, z), i) in enumerate(zip(at(k, o), o[:, 0]))]; XZ = np.array([t[:2] for t in T])
    name = np.array([t[2] for t in T]); foot = np.array([bool(P[n].get('foot')) for n in name]); man = np.array([n.startswith(MAN) and 'fire' not in n and n != 'harben_141' for n in name]) & foot; shut = (red & 1) == 1; lab = groundblock.label(shut); size = np.bincount(lab.ravel()); stands = {}
    for q in np.nonzero(foot)[0]:
        x, z = XZ[q]; c, e = int((z + 0.1 - j0 * 256) * 2), int((x - i0 * 256) * 2); w = lab[max(0, c - 1):c + 2, max(0, e - 1):e + 2]; m = w[w > 0]
        if len(m): stands.setdefault(int(np.bincount(m).argmax()), []).append(q)
    lone = {S[0]: l for l, S in stands.items() if len(S) == 1 and 1 <= size[l] <= 40 and name[S[0]].startswith(FOR)}; W8 = int(WAY * 2); yy, xx = np.mgrid[-W8:W8 + 1, -W8:W8 + 1]; disk = np.argwhere(yy * yy + xx * xx <= W8 * W8) - W8
    put_, gone, seen, count = [], set(), {}, {}
    ring = lambda m, k: np.argwhere(sum(np.mgrid[-m:m + 1, -m:m + 1] ** 2) <= k * k) - m; near1 = ring(1, 1.5); fires = np.nonzero(name == 'harben_141')[0]

    def fits(n, x, z, w, mine=None):         # its cells, if it stands free: open dry ground of the same hunting ground, 2.5 m from everything but its own heap (mine), which it must touch
        if any((x - a) ** 2 + (z - b) ** 2 < 36 for a, b in shun): return None
        C = np.array(cells(P[n].get('foot'), x, z) or [(int(x * 2), int(z * 2))]); u, v = C[:, 0] - i0 * 512, C[:, 1] - j0 * 512
        if (own[v, u] != w).any() or (red[v, u]).any() or (kind[v, u] == 7).any(): return None
        if P[n].get('foot'):
            r_, c_ = v[:, None] + disk[:, 0], u[:, None] + disk[:, 1]; hit = shut[r_, c_]
            if mine: hit &= ~np.isin(r_ * L + c_, list(mine))
            if hit.any(): return None
            if mine and not np.isin((v[:, None] + near1[:, 0]) * L + u[:, None] + near1[:, 1], list(mine)).any(): return None
        return v, u

    def free(n, x, z, far=45): return all((a - x) ** 2 + (b - z) ** 2 > far * far for a, b in seen.get(n, [])) and not ((name == n) & (np.hypot(*(XZ - (x, z)).T) < far)).any()
    land = lambda s: zone[w - 1] if (w := int(own[int((XZ[s][1] - j0 * 256) * 2), int((XZ[s][0] - i0 * 256) * 2)])) else ''
    cut = 0; alone = []
    for q in fires:                          # a basket in the middle of a path, with nothing of men's beside it, has no reason to stand there
        x, z = XZ[q]; k = int(x // 256), int(z // 256); fl = WJ['blocks'][f'{k[0]}_{k[1]}'][2]['fl']; A = np.asarray(Image.open(f'{W}/x_{k[0]}_{k[1]}.webp').convert('RGB')); u, v = int(x - k[0] * 256), int(z - k[1] * 256); m = np.prod([1 - A[257 * ((n - 1) // 3) + v, u, (n - 1) % 3] / 255 for n in range(1, len(fl))])
        if m > 0.45 and not ((np.hypot(*(XZ - (x, z)).T) < 7) & man).any(): alone.append(q)
    for q in alone:
        c, e = int((XZ[q][1] - j0 * 256) * 2), int((XZ[q][0] - i0 * 256) * 2); g = lab == lab[c, e - 1] if lab[c, e - 1] else np.zeros_like(shut); red[g] &= 254; shut[g] = False; gone.add(q); gone.update(np.nonzero((name == 'harben_fire_at0') & (np.hypot(*(XZ - XZ[q]).T) < 1.2))[0].tolist())
    fires = np.array([q for q in fires if q not in set(alone)]); print('길 가운데서 뺀 불', len(alone))
    for q in fires:                          # what grows at the fire goes: bushes and stones that stand alone, tufts, ferns
        x, z = XZ[q]
        for s in np.nonzero(np.hypot(*(XZ - (x, z)).T) < BARE)[0]:
            n = name[s]
            if s == q or s in gone or n.startswith(MAN) or P[n].get('gl') or P[n].get('flat') or P[n].get('lts') or 'fire' in n: continue
            if P[n].get('foot'):
                if s not in lone: continue
                g = lab == lone[s]; red[g] &= 254; shut[g] = False
            gone.add(s); cut += 1
    heaps = []; more = 0
    for q in r.permutation(fires):
        x, z = XZ[q]; w = own[int((z - j0 * 256) * 2), int((x - i0 * 256) * 2)]
        if not w or zone[w - 1] not in where: continue
        c = count.setdefault(zone[w - 1], [0, 0, 0]); c[0] += 1
        if any(np.hypot(x - a, z - b) < EACH for a, b in heaps) or ((np.hypot(*(XZ - (x, z)).T) < 9) & man).sum() > 1: continue
        best = None
        for n in sorted(BIG, key=lambda n: (len(seen.get(n, [])), r.random())):
            if not free(n, x, z): continue
            for _ in range(60):              # the large one behind the fire, then the small ones against it, on the side the fire lights first
                a, d = np.radians(r.uniform(190, 350)), r.uniform(3.4, 5.6); X, Z = round((x + np.cos(a) * d) * 16) / 16, round((z + np.sin(a) * d) * 16) / 16; ok = fits(n, X, Z, w)
                if not ok: continue
                mine = set((ok[0] * L + ok[1]).tolist()); G = [(n, X, Z, ok)]; full = dots(P[n]['foot'], X, Z)
                for m in sorted(SMALL, key=lambda m: (len(seen.get(m, [])), r.random())):
                    if len(G) > 4: break
                    if not free(m, x, z, 30): continue
                    T_ = []
                    for _ in range(160):
                        a, d = r.uniform(0, 6.283), r.uniform(0.6, 3.2); X2, Z2 = round((X + np.cos(a) * d) * 16) / 16, round((Z + np.sin(a) * d * 0.9) * 16) / 16
                        if np.hypot(X2 - x, Z2 - z) < 2.2: continue
                        k = fits(m, X2, Z2, w, mine)
                        if k and not full & dots(P[m]['foot'], X2, Z2): T_.append((np.hypot(X2 - x, Z2 - z) + 0.8 * np.hypot(X2 - X, Z2 - Z), X2, Z2, k))
                    if T_: _, X2, Z2, k = min(T_, key=lambda t: t[0]); mine |= set((k[0] * L + k[1]).tolist()); full |= dots(P[m]['foot'], X2, Z2); G.append((m, X2, Z2, k))
                if best is None or len(G) > len(best): best = G
                break
            if best and len(best) > 3: break
        if not best or len(best) < 3: continue
        heaps.append((x, z)); c[1] += 1; c[2] += len(best)
        for n, X, Z, ok in best:
            red[ok] |= 1; shut[ok] = True; put_.append((n, X, Z)); seen.setdefault(n, []).append((X, Z)); more += 1
        for n in sorted(FLAT, key=lambda n: (len(seen.get(n, [])), r.random()))[:4]:
            for _ in range(40):
                a, d = r.uniform(0, 6.283), r.uniform(1.7, 2.7); X, Z = x + np.cos(a) * d, z + np.sin(a) * d
                if fits(n, X, Z, w) and all(np.hypot(X - a_, Z - b_) > 1.1 for _, a_, b_ in put_[-9:]) and free(n, X, Z, 25): put_.append((n, X, Z)); seen.setdefault(n, []).append((X, Z)); break
    stone = sorted((s for s in lone if s not in gone and land(s) in where), key=lambda s: min(np.hypot(*(XZ[s] - h)) for h in heaps)); more -= sum(1 for s in gone if s in lone)
    for s in stone[:max(0, more)]: gone.add(s); g = lab == lone[s]; red[g] &= 254; shut[g] = False
    big = flames(W); swap = {(T[s][3], T[s][4]) for s in np.nonzero(name == 'harben_fire_at0')[0] if s not in gone and land(s) != '하르벤 마을'}
    for k, n in swap: O[k][n, 0] = big
    for q in fires: put_.append(('island_shd_ashes_32', *(XZ[q] + r.uniform(-0.3, 0.3, 2)) - (1.05, 0.35)))
    # nothing grows within a metre and a half of a tent, a crate or a barrel; spits with meat and no fire under them go; the ground under a camp is trodden too
    for n, X, Z in put_:
        if not n.startswith(('camp_', 'harben_')) or not P[n].get('foot'): continue
        ring_ = max(np.abs(np.array(P[n]['foot'][0])).max(), 0.3) + 1.2
        for s in np.nonzero(np.hypot(*(XZ - (X, Z)).T) < ring_)[0]:
            if s not in gone and not P[name[s]].get('foot') and name[s].startswith(('straw_', 'fd_test_bush', 'island_shd_bush', 'litter_grass', 'litter_dark', 'fern', 'tuft')): gone.add(s); cut += 1
    for s in np.nonzero(np.isin(name, ['fd_test_ashes_32', 'island_shd_ashes_32']))[0]: gone.add(s)
    scorch(W, WJ, [(*XZ[q], 1, 1) for q in fires if q not in gone] + [(X, Z, 0.72, 0) for n, X, Z in put_ if n in BIG], r)
    add, drop = {}, {}
    for n, x, z in put_: k = int(x // 256), int(z // 256); add.setdefault(k, []).append((N.index(n), round((x - k[0] * 256) * 16), round((z - k[1] * 256) * 16)))
    for s in gone: drop.setdefault(T[s][3], []).append(T[s][4])
    for k in set(add) | set(drop):
        o = O[k]; up = (np.diff(o[:, 2]) >= 0).all(); o = np.r_[np.delete(o, drop.get(k, []), 0), np.array(add.get(k, []), '<i2').reshape(-1, 3)]; o = o[np.argsort(o[:, 2], kind='stable')] if up else o; o.astype('<i2').tofile(f'{W}/o_{k[0]}_{k[1]}.bin'); WJ['blocks'][f'{k[0]}_{k[1]}'][0] = len(o)
    for k in B:
        f = f'{W}/d_{k[0]}_{k[1]}.png'; d = np.asarray(Image.open(f).convert('RGB')).copy()
        if (d[..., 0] != red[part(k)]).any(): d[..., 0] = red[part(k)]; groundplan.keep(Image.fromarray(d), f, optimize=True)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('불, 무리, 무리의 물건', count, '모두 놓은 것', len(put_), '뺀 것', len(gone), '(불 둘레', cut, ')')


if __name__ == '__main__':
    A = sys.argv[2:]; put(sys.argv[1], tuple(a for a in A if ',' not in a) or WHERE, shun=[tuple(map(float, a.split(','))) for a in A if ',' in a])
