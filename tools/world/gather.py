"""Things to see gathered round the fires of a hunting ground (after fires.py): behind each fire basket one large thing men left (a tent, a broken cart, stolen goods, a fallen wall), beside it barrels or
crates, and a few flat things one walks over. For each thing in the way that is added a small lone stone or bush near by goes, so no more stands in the way than before; no gap under 2.5 m is made.
  python gather.py <rpg/world> [ground ...] [x,z ...]"""
import json, os, sys, numpy as np
from PIL import Image
import groundblock

BIG = ['camp_020a', 'harben_58', 'camp_060a', 'harben_27', 'harben_62', 'camp_070a', 'harben_23', 'camp_010a', 'camp_090a', 'camp_050a']
SMALL = ['harben_66', 'harben_64', 'harben_76', 'harben_61', 'harben_90', 'harben_57', 'harben_74', 'harben_88', 'harben_80']
FLAT = ['harben_99', 'harben_52', 'harben_71', 'harben_100', 'harben_60', 'harben_92', 'harben_101', 'fd_test_bones_31', 'harben_63']
MAN, FOR, WAY = ('harben_', 'camp_', 'farm_', 'field_', 'lamp_'), ('crag_', 'grove_', 'earth_', 'log', 'shore_'), 2.5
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


def put(W, where=WHERE, seed=31, shun=()):       # shun: places (x, z) mapcheck found a narrow gap at: nothing within 6 m of them
    P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); r = np.random.default_rng(seed); zone = [z['n'] for z in WJ['zones']]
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

    def fits(n, x, z, w):                    # its cells, if it stands free: open dry ground of the same hunting ground, two and a half metres from everything
        if any((x - a) ** 2 + (z - b) ** 2 < 36 for a, b in shun): return None
        C = np.array(cells(P[n].get('foot'), x, z) or [(int(x * 2), int(z * 2))]); u, v = C[:, 0] - i0 * 512, C[:, 1] - j0 * 512
        if (own[v, u] != w).any() or (red[v, u]).any() or (kind[v, u] == 7).any(): return None
        if P[n].get('foot') and shut[(v[:, None] + disk[:, 0]).clip(0, H - 1), (u[:, None] + disk[:, 1]).clip(0, L - 1)].any(): return None
        return v, u

    def free(n, x, z, far=45): return all((a - x) ** 2 + (b - z) ** 2 > far * far for a, b in seen.get(n, [])) and not ((name == n) & (np.hypot(*(XZ - (x, z)).T) < far)).any()
    for q in r.permutation(np.nonzero(name == 'harben_141')[0]):
        x, z = XZ[q]; w = own[int((z - j0 * 256) * 2), int((x - i0 * 256) * 2)]
        if not w or zone[w - 1] not in where: continue
        near = (np.hypot(*(XZ - (x, z)).T) < 7) & man; need = max(0, 2 - int(near.sum())); did = 0
        for L_, R0, R1, A0, A1 in ((BIG, 3.8, 7.0, 180, 360), (SMALL, 3.4, 6.5, 0, 360))[2 - need:] if need else ():
            stone = [s for s in lone if s not in gone and own[int((XZ[s][1] - j0 * 256) * 2), int((XZ[s][0] - i0 * 256) * 2)] == w and 9 < np.hypot(*(XZ[s] - (x, z))) < 300]
            if not stone: break
            ok = None
            for n in sorted(L_, key=lambda n: (len(seen.get(n, [])), r.random())):
                if not free(n, x, z): continue
                for _ in range(150):
                    a, d = np.radians(r.uniform(A0, A1)), r.uniform(R0, R1); X, Z = round((x + np.cos(a) * d) * 16) / 16, round((z + np.sin(a) * d) * 16) / 16; ok = fits(n, X, Z, w)
                    if ok: break
                if ok: break
            if not ok: continue
            s = min(stone, key=lambda s: np.hypot(*(XZ[s] - (x, z)))); gone.add(s); g = lab == lone[s]; red[g] &= 254; shut[g] = False; red[ok] |= 1; shut[ok] = True; put_.append((n, X, Z)); seen.setdefault(n, []).append((X, Z)); did += 1
        for n in sorted(FLAT, key=lambda n: (len(seen.get(n, [])), r.random()))[:3]:
            for _ in range(30):
                a, d = r.uniform(0, 6.283), r.uniform(1.3, 3.6); X, Z = x + np.cos(a) * d, z + np.sin(a) * d
                if fits(n, X, Z, w) and all(np.hypot(X - a_, Z - b_) > 1.1 for _, a_, b_ in put_[-6:]) and free(n, X, Z, 25): put_.append((n, X, Z)); seen.setdefault(n, []).append((X, Z)); break
        c = count.setdefault(zone[w - 1], [0, 0, 0]); c[0] += 1; c[1] += need; c[2] += did
    add, drop = {}, {}
    for n, x, z in put_: k = int(x // 256), int(z // 256); add.setdefault(k, []).append((N.index(n), round((x - k[0] * 256) * 16), round((z - k[1] * 256) * 16)))
    for s in gone: drop.setdefault(T[s][3], []).append(T[s][4])
    for k in set(add) | set(drop):
        o = O[k]; up = (np.diff(o[:, 2]) >= 0).all(); o = np.r_[np.delete(o, drop.get(k, []), 0), np.array(add.get(k, []), '<i2').reshape(-1, 3)]; o = o[np.argsort(o[:, 2], kind='stable')] if up else o; o.astype('<i2').tofile(f'{W}/o_{k[0]}_{k[1]}.bin'); WJ['blocks'][f'{k[0]}_{k[1]}'][0] = len(o)
    for k in B:
        f = f'{W}/d_{k[0]}_{k[1]}.png'; d = np.asarray(Image.open(f).convert('RGB')).copy()
        if (d[..., 0] != red[part(k)]).any(): d[..., 0] = red[part(k)]; Image.fromarray(d).save(f, optimize=True)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('불, 바란 것, 모은 것(막는 것)', count, '모두', len(put_), '뺀 돌', len(gone))


if __name__ == '__main__':
    A = sys.argv[2:]; put(sys.argv[1], tuple(a for a in A if ',' not in a) or WHERE, shun=[tuple(map(float, a.split(','))) for a in A if ',' in a])
