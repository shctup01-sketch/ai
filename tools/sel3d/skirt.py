# the knights' leather, his red and hers blue: python3 skirt.py <skin dir> <out dir> <id>   (RANGER: folder of ranger/dump.mjs; hero.mjs lays the result on, SKIRT=<out dir>)
# Some dozens of small triangles of the red sheet had been given a dark, wrong place of the picture and lay on it like soot. Each group of them is shown a whole piece of the same leather (or hem) instead:
# the sheet is looked at straight on, and of all places near by, as they are or mirrored, the one is taken whose surroundings look most like the surroundings of the group. No picture is changed.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/ranger'); from ras import *
from scipy import ndimage as nd; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
SK, OUT, ID = sys.argv[1:4]; N = 1100; HALF, CY, HUE = dict([('knight-m', (.3, .8, 'r')), ('knight-f', (.3, float(os.environ.get('CY', .8)), 'b'))])[ID]; m = load(ID); P = m['P'].reshape(-1, 3); I = m['I'].reshape(-1, 3); U = m['U'].reshape(-1, 2); C = np.asarray(Image.open(f'{SK}/{ID}_c.png').convert('RGB'), float); m['img'] = C
_, v = np.unique(np.round(np.hstack([P * 1e5, U * 1e5])).astype(np.int64), axis=0, return_inverse=True); J = v.ravel()[I]; e = np.vstack([J[:, [0, 1]], J[:, [1, 2]]]); T = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(J.max() + 1,) * 2), directed=False)[1][J[:, 0]]   # the pieces the picture is cut into
size = np.bincount(T); lum = lambda c: c @ np.array([.3, .59, .11]); new = {}; shots = []
for sgn in (-1, 1):   # from behind, from the front
    a = dict(m); Q = P.copy(); Q[:, 0] *= sgn; Q[:, 2] *= sgn; a['P'] = Q; c, z, t = front(a, 0, CY, HALF, N); px = np.stack([(Q[:, 0] / HALF + 1) * N / 2, (CY - Q[:, 1]) / HALF * N / 2 + N / 2], 1); f = np.where(t >= 0, T[np.maximum(t, 0)], -1)
    b = dict(a); b['img'] = np.dstack([np.arange(1024 * 1024).reshape(1024, 1024) * 0.] * 3); uv = np.zeros((N, N, 2))
    # where on the picture every pixel looks: from its triangle
    q = t >= 0; tr = I[t[q]]; yy, xx = np.nonzero(q); A, B, D = px[tr[:, 0]], px[tr[:, 1]], px[tr[:, 2]]; d = (B[:, 1] - D[:, 1]) * (A[:, 0] - D[:, 0]) + (D[:, 0] - B[:, 0]) * (A[:, 1] - D[:, 1]); w0 = ((B[:, 1] - D[:, 1]) * (xx + .5 - D[:, 0]) + (D[:, 0] - B[:, 0]) * (yy + .5 - D[:, 1])) / d; w1 = ((D[:, 1] - A[:, 1]) * (xx + .5 - D[:, 0]) + (A[:, 0] - D[:, 0]) * (yy + .5 - D[:, 1])) / d
    uv[q] = w0[:, None] * U[tr[:, 0]] + w1[:, None] * U[tr[:, 1]] + (1 - w0 - w1)[:, None] * U[tr[:, 2]]
    col = np.array([nd.mean(c[..., k], f, np.arange(len(size))) for k in range(3)]).T; col = np.nan_to_num(col); isred = (col[:, 0] - col[:, 1] > 14) & (col[:, 0] > 1.5 * col[:, 1]) if HUE == 'r' else (col[:, 2] - col[:, 0] > 22) & (col[:, 2] > 1.5 * col[:, 0]); vis = np.bincount(f[f >= 0], minlength=len(size))
    main = isred & (size > 90) & (vis > 6000) & (col[:, 0 if HUE == 'r' else 2] > 76); good = np.isin(f, np.where(main)[0]); sheet = nd.distance_transform_edt(nd.distance_transform_edt(~np.pad(good, 40)) < 34)[40:-40, 40:-40] > 33; far = nd.gaussian_filter(np.where(good, z, 0), 8) / np.maximum(nd.gaussian_filter(good * 1., 8), 1e-4)
    grey = (np.ptp(col, axis=1) < 22) & (col.mean(1) > 42); odd = (size <= 60) & ~grey & (col.mean(1) < 75); bad = np.isin(f, np.where(odd)[0]) & sheet & (np.abs(z - far) < .012); bt = np.unique(t[bad]); bt = bt[[bad[t == k].mean() > .6 for k in bt]]; bad = np.isin(t, bt); dark = lum(c); L, n = nd.label(nd.binary_dilation(bad, iterations=1)); todo = []; print('from', 'behind' if sgn < 0 else 'the front', 'whole pieces', np.where(main)[0].tolist(), 'splinters', len(bt), 'in', n, 'groups,', int(bad.sum()), 'pixels')
    own = {k: L[t == k][0] for k in bt}; nice = good & ~bad; nice_in = nice
    def place(ts, reach):   # the best place for these triangles: (cost, uv per triangle)
        cl = np.isin(t, ts); y0, x0 = [max(0, k.min() - 9) for k in np.nonzero(cl)]; y1, x1 = [min(N, k.max() + 10) for k in np.nonzero(cl)]; cb = cl[y0:y1, x0:x1]; ring = nd.binary_dilation(cb, iterations=7) & ~nd.binary_dilation(cb, iterations=1) & nice[y0:y1, x0:x1]; ry, rx = np.nonzero(ring); ry += y0; rx += x0
        if len(ry) < 12: return None
        want = c[ry, rx]; wt = 1.; pts = np.stack([px[I[k]] for k in ts]); cen = pts.mean(1, keepdims=True); pin = cen + (pts - cen) * .96; iy, ix = np.nonzero(cl); best = (1e9, None)
        for mir in (0, 1):
            fx = lambda x: (N - x) if mir else x
            for dy in range(-reach, reach + 1, 3):
                for dx in range(-reach, reach + 1, 3):
                    X, Y = fx(rx + .5) + dx, ry + dy; Xi = X.astype(int)
                    if Xi.min() < 0 or Xi.max() >= N or Y.min() < 0 or Y.max() >= N: continue
                    n0 = nice[Y, Xi]
                    if n0.mean() < .85: continue
                    PX = np.floor(fx(pin[..., 0]) + dx).astype(int); PY = np.floor(pin[..., 1] + dy).astype(int)
                    if PX.min() < 0 or PX.max() >= N or PY.min() < 0 or PY.max() >= N or not nice[PY, PX].all(): continue
                    F = f[PY, PX]
                    if (F != F[:, :1]).any(): continue
                    cost = np.abs(c[Y, Xi] - want).mean(1)[n0].mean() + .012 * np.hypot(dx, dy) + (1.5 if mir else 0)
                    if cost < best[0]:
                        IX = np.floor(fx(ix + .5) + dx).astype(int); IY = iy + dy
                        if IX.min() < 0 or IX.max() >= N or IY.min() < 0 or IY.max() >= N or nice[IY, IX].mean() < .97: continue
                        uvw = uv[PY, PX]
                        if (np.abs(uvw - uvw.mean(1, keepdims=True)).max((1, 2)) > np.abs(pts - cen).max((1, 2)) / N * 1.6 + .01).any(): continue
                        best = (cost, uvw)
        return best if best[1] is not None else None
    left = []
    def solve(ts):
        r = place(ts, 90)
        if r and (r[0] < 16 or len(ts) == 1): [new.__setitem__(int(k), u) for k, u in zip(ts, r[1])]; return
        if len(ts) == 1: left.append(int(ts[0])); return
        cx = np.stack([px[I[k]].mean(0) for k in ts]); ax = np.ptp(cx, axis=0).argmax(); o = np.argsort(cx[:, ax]); h = len(ts) // 2; solve(ts[o[:h]]); solve(ts[o[h:]])
    for g in range(1, n + 1):
        ts = np.array([k for k in bt if own[k] == g])
        if len(ts): solve(ts)
    print('  no place found for', len(left)); shots.append((a, c, bad))
json.dump({'t': [[int(i) for i in I[k]] + np.round(u, 6).ravel().tolist() for k, u in new.items()], 'p': [P[I[k]].round(9).ravel().tolist() for k in new]}, open(f'{OUT}/{ID}_skirt.json', 'w')); print(len(new), 'triangles')
if os.environ.get('SHOT'):
    U2 = np.vstack([U] + [u for u in new.values()]); I2 = I.copy(); b0 = len(U)
    for i, k in enumerate(new): I2[k] = [b0 + i * 3, b0 + i * 3 + 1, b0 + i * 3 + 2]
    R = []
    for a, c, bad in shots: s = dict(a); s['P'] = np.vstack([a['P']] + [a['P'][I[k]] for k in new]); s['U'] = U2; s['I'] = I2; r = front(s, 0, CY, HALF, N)[0]; mk = c.copy(); mk[bad] = [0, 255, 0]; R.append(np.hstack([mk, c, r]))
    Image.fromarray(np.vstack(R).clip(0, 255).astype('uint8')).resize((2100, 1400), Image.LANCZOS).save(os.environ['SHOT'])
