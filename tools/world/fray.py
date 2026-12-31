"""The edges of dry sand, of golden grass and of the darker turf, heather and ferns (after beach.py): they ran in smooth round curves, like a rug laid on the ground. Here the change is stretched over some metres and torn by noise of
one, two and five metres, so one thins out into the other in tongues and islands, and tufts of grass stand along the sand. Wet sand, water and three metres round them stay as they are.
  python fray.py <rpg/world> clump     before gather.py
  python fray.py <rpg/world>           after it"""
import json, os, sys, numpy as np
from PIL import Image
import groundplan


def blur(a, m):
    k = np.exp(-(np.arange(-int(3 * m), int(3 * m) + 1) / m) ** 2 / 2); k /= k.sum(); p = len(k) // 2
    for _ in 0, 1: a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, p, 'edge'), k, 'valid'), 0, a).T
    return a


def fray(W, seed=5):
    WJ = json.load(open(f'{W}/world.json', encoding='utf8')); r = np.random.default_rng(seed)
    for i, o in enumerate(WJ['floors']):
        k = dict(f_sand='sand', f_gold='gold', f_green='rest', f_heather='rest', f_bloom='rest', f_fern='rest', f_leaves='rest').get(o['im'][:-5])
        if k: one(W, WJ, i, r, k)
        if k == 'sand': o['e'] = next(n for n, q in enumerate(WJ['floors']) if q['im'] == 'f_bare.webp')      # the client: sand covers the light bare earth first, the dark patches of grass in it last
    dry(W, WJ, r)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))


def one(W, WJ, dry, r, kind):
    tuft = 0.3 if kind == 'sand' else 0; F = WJ['floors']; wets = [i for i, o in enumerate(F) if o['im'] in ('f_wetsand.webp', 'f_still.webp')]
    B = {tuple(map(int, k.split('_'))): v[2]['fl'] for k, v in WJ['blocks'].items() if len(v) > 2 and dry in v[2]['fl']}; i0, j0 = min(b[0] for b in B), min(b[1] for b in B); w, h = [(max(b[k] for b in B) - o + 1) * 256 + 1 for k, o in ((0, i0), (1, j0))]
    X = {b: np.asarray(Image.open(f'{W}/x_{b[0]}_{b[1]}.webp').convert('RGB')).copy() for b in B}; at = lambda b: np.s_[(b[1] - j0) * 256:(b[1] - j0) * 256 + 257, (b[0] - i0) * 256:(b[0] - i0) * 256 + 257]; lay = lambda b, n: X[b][257 * ((n - 1) // 3):257 * ((n - 1) // 3 + 1), :, (n - 1) % 3]
    S, Q, have = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32), np.zeros((h, w), bool)
    for b, fl in B.items():
        have[at(b)] = True; S[at(b)] = lay(b, fl.index(dry))
        for n in wets:
            if n in fl: Q[at(b)] = np.maximum(Q[at(b)], lay(b, fl.index(n)))
    def noise(m): a = np.asarray(Image.fromarray(r.standard_normal((int(h / m) + 3, int(w / m) + 3)).astype(np.float32)).resize((w, h), Image.BICUBIC)); return a / a.std()
    s = S / 255; s = np.where(blur(s, 7) > 0.62, 1, s) if kind == 'sand' else s; S = np.where(s == 1, 255, S)      # a green speck in the middle of the sand is no meadow
    k = np.clip((groundplan.away(Q >= 8, 9) - 3) / 4, 0, 1); inner = groundplan.away(~have, 5) > 2; inner[[0, -1]] = inner[:, [0, -1]] = False
    sand = kind != 'gold'; soft = blur(s, dict(sand=2.2, gold=4.5, rest=2.6)[kind]); rough = 0.17 * noise(6) + (0.02 * noise(1.3) + 0.06 * noise(2.6) if kind == 'sand' else 0.16 * noise(1.3) + 0.15 * noise(2.6))
    veil = np.clip(1.9 * blur(s, 3.5) - 0.3, 0, 0.74) if kind == 'sand' else 0          # a patch of earth left in the sand is half blown over, and no dark stain
    t = soft + 4 * soft * (1 - soft) * rough if sand else 0.68 * soft + 0.55 * np.sqrt(soft) * rough             # golden grass is thin all through: green shows between, more in some places than in others
    new = np.where((soft > 0.03) & ((soft < 0.97) | (not sand)) & inner, s * (1 - k) + np.clip(np.maximum(t, veil), 0, 1) * k, s); new = np.where(new == s, S, (new * 15).round() * 17); put = 0
    for b, fl in B.items(): lay(b, fl.index(dry))[:] = new[at(b)]; groundplan.keep(Image.fromarray(X[b]), f'{W}/x_{b[0]}_{b[1]}.webp', lossless=True, quality=100, method=4)
    if tuft:                                     # it is the number of tufts that thins out, not only the colour of the ground: thick where the turf ends, fewer and smaller the farther out on the sand, none after some five metres
        P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); of = lambda *n: [i for i, m in enumerate(N) if m.startswith(n) and not P[m].get('foot')]; far = blur(s, 4.2); clot = noise(3.2); many = np.interp(far, (0.04, 0.3, 0.45, 0.6, 0.8, 0.93), (0, 0.16, 0.34, 0.24, 0.06, 0)); many = np.maximum(many, 0.3 * np.clip((0.62 - blur(s, 1.6)) * 4, 0, 1) * (far > 0.3)) * np.clip(0.75 + 0.7 * clot, 0.08, 2.2) * (k > 0.5) * inner
        full, mid, thin = of('straw_01', 'straw_07', 'straw_08', 'dune_02'), of('straw_00', 'straw_06', 'dune_04', 'straw_041', 'straw_051'), of('straw_00', 'dune_042', 'straw_031'); smear = of('litter_grass', 'litter_dark'); gone = 0
        for b in B:
            f = f'{W}/o_{b[0]}_{b[1]}.bin'; o = np.fromfile(f, '<i2').reshape(-1, 3); q = far[at(b)]; g = q[(o[:, 2] >> 4).clip(0, 256), (o[:, 1] >> 4).clip(0, 256)]; off = np.isin(o[:, 0], smear) & (g > 0.22); gone += int(off.sum()); up = (np.diff(o[:, 2]) >= 0).all(); o = o[~off]      # the small dark smears of the meadow look like mould on sand
            d = np.asarray(Image.open(f'{W}/d_{b[0]}_{b[1]}.png').convert('RGB')); v, u = np.nonzero(r.random((256, 256)) < many[at(b)][:256, :256]); x, z = u + r.random(len(u)) * 0.99, v + r.random(len(u)) * 0.99; ok = (d[(z * 2).astype(int), (x * 2).astype(int), 0] & 1) == 0; g = q[v, u][ok] + r.normal(0, 0.07, ok.sum())
            a = np.c_[np.where(g < 0.42, r.choice(full, len(g)), np.where(g < 0.62, r.choice(mid, len(g)), r.choice(thin, len(g)))), (x[ok] * 16).astype(int), (z[ok] * 16).astype(int)].astype('<i2'); put += len(a)
            o = np.r_[o, a]; o = o[np.argsort(o[:, 2], kind='stable')] if up else o; o.astype('<i2').tofile(f); WJ['blocks'][f'{b[0]}_{b[1]}'][0] = len(o)
        print('모래 위에서 뺀 검은 얼룩', gone)
    print(F[dry]['im'], '바뀐 땅', int((np.abs(new - S) > 20).sum()), 'm2, 풀포기', put)


def dry(W, WJ, r):
    """Dark turf never stands right at the sand: over some metres it gives way to the thin dry grass under it, and that to bare earth."""
    F = WJ['floors']; sand = {i for i, o in enumerate(F) if o['im'] == 'f_sand.webp'}; dark = {i for i, o in enumerate(F) if o['im'] in ('f_green.webp', 'f_fern.webp', 'f_bloom.webp', 'f_leaves.webp')}; B = {tuple(map(int, k.split('_'))): v[2]['fl'] for k, v in WJ['blocks'].items() if len(v) > 2 and v[2].get('fl') and int(k.split('_')[0]) < 20}
    i0, j0 = min(b[0] for b in B), min(b[1] for b in B); w, h = [(max(b[k] for b in B) - o + 1) * 256 + 1 for k, o in ((0, i0), (1, j0))]; at = lambda b: np.s_[(b[1] - j0) * 256:(b[1] - j0) * 256 + 257, (b[0] - i0) * 256:(b[0] - i0) * 256 + 257]; S = np.zeros((h, w), np.float32)
    X = {b: np.asarray(Image.open(f'{W}/x_{b[0]}_{b[1]}.webp').convert('RGB')).copy() for b in B}
    for b, fl in B.items():
        for n in sand & set(fl[1:]): q = fl.index(n); S[at(b)] = np.maximum(S[at(b)], X[b][257 * ((q - 1) // 3):257 * ((q - 1) // 3 + 1), :, (q - 1) % 3])
    thin = next(i for i, o in enumerate(F) if o['im'] == 'f_thin.webp'); a = r.standard_normal((h // 3 + 3, w // 3 + 3)).astype(np.float32); a = np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC)); near = blur((S > 110).astype(np.float32), 3.2); keep = np.clip(1.15 - 2.6 * near + 0.22 * a / a.std() * np.sqrt(near.clip(0, 1)), 0, 1); close = blur((S > 90).astype(np.float32), 1.5); earth = np.clip(1.2 - 2.4 * close + 0.3 * a / a.std() * np.sqrt(close.clip(0, 1)), 0, 1); hit = 0
    for b, fl in B.items():
        k = keep[at(b)]
        if k.min() > 0.99: continue
        for n in (dark | {thin}) & set(fl[1:]):
            k = (earth if n == thin else keep)[at(b)]; q = fl.index(n); v = X[b][257 * ((q - 1) // 3):257 * ((q - 1) // 3 + 1), :, (q - 1) % 3]; t = (v * k / 17).round().astype(np.uint8) * 17; hit += int((v.astype(int) - t > 40).sum()); v[:] = t
        groundplan.keep(Image.fromarray(X[b]), f'{W}/x_{b[0]}_{b[1]}.webp', lossless=True, quality=100, method=4)
    print('모래 곁에서 옅어진 짙은 풀', hit, 'm2')


def clump(W, seed=9, less=0.55):
    """Tufts and low bushes stood as evenly as if sown by a machine. More than half of them move beside another of their own ground, so there are thickets and there is open turf; as many as before."""
    WJ = json.load(open(f'{W}/world.json', encoding='utf8')); P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); r = np.random.default_rng(seed); low = {i for i, n in enumerate(N) if n.startswith(('straw_', 'fd_test_bush_')) and not P[n].get('foot')}; shade = {i: N.index(m) for i in low if (m := 'island_shd_bush_' + N[i].rsplit('_', 1)[1]) in P and 'bush' in N[i]}
    G = {}; tot = 0
    for k in WJ['blocks']:
        i, j = map(int, k.split('_')); f = f'{W}/o_{i}_{j}.bin'
        if i > 20 or not os.path.exists(f): continue
        o = np.fromfile(f, '<i2').reshape(-1, 3).copy(); d = np.asarray(Image.open(f'{W}/d_{i}_{j}.png').convert('RGB')); x, z = (o[:, 1] / 16).clip(0, 255.9), (o[:, 2] / 16).clip(0, 255.9); g = np.nonzero(np.isin(o[:, 0], list(low)))[0]
        if len(g) < 30: continue
        A = r.standard_normal((40, 40)).astype(np.float32); A = np.asarray(Image.fromarray(A).resize((257, 257), Image.BICUBIC)); a = A[z[g].astype(int).clip(0, 256), x[g].astype(int).clip(0, 256)]; keep = a > np.quantile(a, less); K = g[keep]; fires = o[o[:, 0] == N.index('harben_141'), 1:] / 16
        for q in g[~keep]:
            c = K[np.hypot(x[K] - x[q], z[K] - z[q]) < 26]
            if not len(c): continue
            for t in r.choice(c, 6):
                v, e = r.uniform(0, 6.283), r.uniform(0.5, 1.9); X, Z = x[t] + np.cos(v) * e, z[t] + np.sin(v) * e
                if not (0.5 < X < 255.4 and 0.5 < Z < 255.4): continue
                m, n = d[int(Z * 2), int(X * 2)], d[int(z[q] * 2), int(x[q] * 2)]
                if m[0] & 1 or m[1] != n[1] or m[2] != d[int(z[t] * 2), int(x[t] * 2)][2] or len(fires) and np.hypot(*(fires - (X, Z)).T).min() < 3: continue
                dx, dz = int(X * 16) - o[q, 1], int(Z * 16) - o[q, 2]; s = shade.get(o[q, 0])
                if s is not None: h = np.nonzero((o[:, 0] == s) & (np.abs(o[:, 1] - o[q, 1]) < 48) & (np.abs(o[:, 2] - o[q, 2]) < 48))[0]; o[h[:1], 1:] += np.array([dx, dz], '<i2')
                o[q, 1:] += np.array([dx, dz], '<i2'); tot += 1; break
        o[:, 1:] = o[:, 1:].clip(0, 4095); o = o[np.argsort(o[:, 2], kind='stable')]; o.tofile(f)
    print('무리로 옮긴 풀포기와 덤불', tot)


if __name__ == '__main__': (clump if sys.argv[2:] == ['clump'] else fray)(sys.argv[1])
