# The ground a town stood on, grown over (village.py calls it): what lies there is lifted from other places of the same old land, picture, kind of ground, things and what they block together,
# so that nothing new is drawn and nothing looks foreign. A few pieces of the ruined village where the houses were, and meadow all over the rest.
import json, math, os
import numpy as np
from PIL import Image
import groundblock, groundplan

B = 256


class Land:
    """blocks of the old land as one sheet: kinds of ground and walls at 2 cells a metre, the picture at 4 x 2 pixels a metre, and the things"""
    def __init__(s, W, i0, j0, i1, j1):
        s.W, s.at, s.w, s.h = W, (i0 * B, j0 * B), (i1 - i0) * B, (j1 - j0) * B; s.box = (i0, j0, i1, j1); s.d = np.zeros((s.h * 2, s.w * 2, 3), np.uint8); s.d[..., 0] = 1; s.g = np.zeros((s.h * 2, s.w * 4, 3), np.uint8); s.t = []
        with open(f'{W}/world.json', encoding='utf8') as h: s.J = json.load(h)
        with open(f'{W}/props.json', encoding='utf8') as h: s.P = json.load(h)['props']
        s.N = list(s.P); s.has = set()
        for j in range(j0, j1):
            for i in range(i0, i1):
                k = f'{i}_{j}'
                if k not in s.J['blocks']: continue
                s.has.add((i, j)); y, x = (j - j0) * 512, (i - i0) * 512; s.d[y:y + 512, x:x + 512] = np.asarray(Image.open(f'{W}/d_{k}.png').convert('RGB')); s.g[y:y + 512, x * 2:x * 2 + 1024] = np.asarray(Image.open(f'{W}/g_{k}.webp').convert('RGB'))
                if os.path.exists(f'{W}/o_{k}.bin'): s.t += [(int(n), i * B + a / 16, j * B + b / 16) for n, a, b in np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3)]
    def cell(s, x, z): return int((z - s.at[1]) * 2), int((x - s.at[0]) * 2)
    def save(s, touched):
        i0, j0, *_ = s.box
        for i, j in touched & s.has:
            k = f'{i}_{j}'; y, x = (j - j0) * 512, (i - i0) * 512; Image.fromarray(s.d[y:y + 512, x:x + 512]).save(f'{s.W}/d_{k}.png', optimize=True); Image.fromarray(s.g[y:y + 512, x * 2:x * 2 + 1024]).save(f'{s.W}/g_{k}.webp', 'WEBP', quality=86, method=6)
            q = [(n, round((a - i * B) * 16), round((b - j * B) * 16)) for n, a, b in s.t if math.floor(a / B) == i and math.floor(b / B) == j]; np.array(q, '<i2').tofile(f'{s.W}/o_{k}.bin'); s.J['blocks'][k] = [len(q), sorted(int(v) for v in np.unique(s.d[y:y + 512, x:x + 512, 2]))]
        with open(f'{s.W}/world.json', 'w', encoding='utf8', newline='') as h: json.dump(s.J, h, ensure_ascii=False, separators=(',', ':'))


def grow(W, plan, keep, seed=7):
    """plan: {'zone': name of the ground, 'meadow': name of the ground its grass is lifted from, 'ruins': [[from x, z, to x, z, radius], ...]}; keep: [(x, z, r)] where nothing may stand in the way"""
    L = Land(W, -2, -2, 5, 5); R = np.random.default_rng(seed); Z = {z['n']: i + 1 for i, z in enumerate(L.J['zones'])}; me, src = Z[plan['zone']], Z[plan['meadow']]; H, WW = L.d.shape[:2]; old = L.d.copy(); pic = L.g.astype(np.float32); G0 = pic.copy(); T0 = list(L.t)
    rect = L.J['was']['rect']; yy, xx = np.mgrid[0:H, 0:WW].astype(np.float32); xx = xx / 2 + L.at[0] + 0.25; yy = yy / 2 + L.at[1] + 0.25; C = math.sqrt(0.5); X, Y = (xx + yy) * C, (yy - xx) * C
    here = (X > rect[0] + 4) & (X < rect[1] - 4) & (Y > rect[2] + 4) & (Y < rect[3] - 4) & (old[..., 1] == me) & ((old[..., 0] & 1) == 0)
    near = np.zeros((H, WW), bool)                     # where things lie already: the edge of the land round it, that is good as it is
    for n, a, b in T0:
        q, p = L.cell(a, b)
        if 0 <= q < H and 0 <= p < WW: near[q, p] = True
    here &= (groundplan.away(near, 7) > 3.5) & (groundplan.away(old[..., 2] != np.bincount(old[..., 2][here]).argmax(), 6) > 3);      # and the beach, the roads: only plain grass is grown over
    done = np.zeros((H, WW), bool); new = []; tone = lambda m, A: np.array([np.median(A[:, ::2][m][:, c]) for c in range(3)]); mine = tone(here, G0)
    solid = lambda n: L.P[L.N[n]]['c'] not in ('deco', 'bush', 'floor')
    # what is closed belongs to the things on it: lumps of closed cells, and for each thing with a foot the lump it stands on
    LB = groundblock.label((old[..., 0] & 1) > 0); size = np.bincount(LB.ravel()); on = {}; of = {}
    for i, (n, a, b) in enumerate(T0):
        if not solid(n): continue
        q, p = L.cell(a, b); r = 9 if L.P[L.N[n]]['c'] in ('bld', 'wall') else 4; y0, x0 = max(0, q - r), max(0, p - r); A = LB[y0:q + r + 1, x0:p + r + 1]; k, l = np.nonzero(A)
        if not len(k): continue
        m = ((k + y0 - q) ** 2 + (l + x0 - p) ** 2).argmin(); v = int(A[k[m], l[m]]); on[i] = v; of.setdefault(v, []).append(i)
    def lift(x0, z0, x1, z1, mask, want, soft):
        """what lies round (x0, z0) comes to (x1, z1), where mask (0..1 on the whole sheet) says; soft: how much its picture is lightened. A thing that is in the way comes with all it closes, or not at all"""
        dx, dz = round((x1 - x0) * 2), round((z1 - z0) * 2); q, p = np.nonzero(mask > 0); a, b = q - dz, p - dx; ok = (a >= 0) & (a < H) & (b >= 0) & (b < WW); q, p, a, b = q[ok], p[ok], a[ok], b[ok]; m = mask[q, p]; hard = m > 0.5
        L.d[q[hard], p[hard], 2] = old[a[hard], b[hard], 2]
        for e in (0, 1): pic[q, p * 2 + e] = pic[q, p * 2 + e] * (1 - m[:, None]) + (G0[a, b * 2 + e] + soft) * m[:, None]
        v = LB[a, b] * hard * open_[q, p]; c = np.bincount(v.ravel(), minlength=1); whole = [int(k) for k in np.nonzero(c)[0] if k and c[k] == size[k] and k in of and all(want(T0[i][0]) for i in of[k])]
        for k in whole: s = v == k; L.d[q[s], p[s], 0] |= 1
        T = {i for k in whole for i in of[k]}
        for i, (n, u, w) in enumerate(T0):
            t, s_ = u + dx / 2, w + dz / 2; e, f = L.cell(t, s_)
            if not (0 <= e < H and 0 <= f < WW): continue
            if i in T or (not solid(n) and mask[e, f] > 0.5 and here[e, f]): new.append((n, t, s_))
    open_ = here.copy()
    for a, b, q in keep: open_ &= np.hypot(xx - a, yy - b) > q + 0.5
    ns = groundplan.noise(H, WW, 9, seed, 3, (0, 0))
    for x0, z0, x1, z1, r in plan['ruins']:
        d = np.hypot(xx - x1, yy - z1) + (ns - 0.5) * r * 0.9; m = np.clip((r - d) / 5 + 0.5, 0, 1) * here * ~done; lift(x0, z0, x1, z1, m, lambda n: L.P[L.N[n]]['c'] != 'tree', 0); done |= m > 0.5
    # the meadow: spots of it where there is neither wood nor road, each lifted to the nearest cells of its own patch
    good = (old[..., 1] == src) & (old[..., 0] == 0); wood = np.zeros((H, WW), np.float32)
    for n, a, b in T0:
        if solid(n):
            q, p = L.cell(a, b)
            if 0 <= q < H and 0 <= p < WW: wood[q, p] += 1
    S = lambda A: np.pad(A.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); r = 30; g, w = S(good), S(wood); box = lambda I, q, p: I[q + r, p + r] - I[q - r, p + r] - I[q + r, p - r] + I[q - r, p - r]
    q, p = np.mgrid[r:H - r:6, r:WW - r:6]; full = box(g, q, p) / (4 * r * r); trees = box(w, q, p); pick = np.stack([q, p], -1)[(full > 0.93) & (trees <= 3)]; print('초원 본:', len(pick), '곳'); step = 25; seeds = []
    for j, z in enumerate(np.arange(L.at[1], L.at[1] + L.h, step * 0.87)):
        for x in np.arange(L.at[0] + (j % 2) * step / 2, L.at[0] + L.w, step):
            a, b = x + R.uniform(-5, 5), z + R.uniform(-5, 5); e, f = L.cell(a, b)
            if 0 <= e < H and 0 <= f < WW and here[max(0, e - 28):e + 28, max(0, f - 28):f + 28].any(): seeds.append((a, b))
    best = np.full((H, WW), 1e9, np.float32); who = np.full((H, WW), -1); n2 = groundplan.noise(H, WW, 7, seed + 1, 2, (0, 0)) * 7; n3 = groundplan.noise(H, WW, 7, seed + 2, 2, (0, 0)) * 7
    for k, (a, b) in enumerate(seeds):
        e, f = L.cell(a, b); s = np.s_[max(0, e - 50):e + 50, max(0, f - 50):f + 50]; d = np.hypot(xx[s] + n2[s] - 3.5 - a, yy[s] + n3[s] - 3.5 - b); t = d < best[s]; best[s][t] = d[t]; who[s][t] = k
    order = R.permutation(len(pick)); last = {}
    for k, (a, b) in enumerate(seeds):
        m = (who == k) & here & ~done
        if not m.any(): continue
        near_ = [last[o] for o in last if math.dist(seeds[o], (a, b)) < 90]; c = next((v for v in R.permutation(order)[:200] if all(np.abs(pick[v] - pick[o]).max() > 24 for o in near_)), order[k % len(order)]); last[k] = c; q0, p0 = pick[c]; x0, z0 = p0 / 2 + L.at[0], q0 / 2 + L.at[1]
        cut = np.s_[max(0, q0 - 40):q0 + 40, max(0, p0 - 40):p0 + 40]; lift(x0, z0, a, b, m.astype(np.float32), lambda n: L.P[L.N[n]]['c'] != 'tree' or R.random() < 0.7, mine - np.median(G0[:, ::2][cut].reshape(-1, 3), 0))
    # the seams between the patches: the picture alone is smoothed over them, and the land round it stays untouched
    edge = np.zeros((H, WW), bool); edge[:, 1:] |= who[:, 1:] != who[:, :-1]; edge[1:] |= who[1:] != who[:-1]; near_ = np.clip(1 - groundplan.away(edge, 4) / 2.5, 0, 1) * here * ~done; soft = pic.copy()
    for _ in range(3):
        for ax, n in ((0, 5), (1, 9)):
            c = np.cumsum(np.pad(soft, [(n // 2 + 1, n // 2) if i == ax else (0, 0) for i in range(3)], 'edge'), ax, dtype=np.float64); soft = ((np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n).astype(np.float32)
    m = np.repeat(near_, 2, 1)[..., None]; pic = pic * (1 - m) + soft * m; ch = np.repeat(here, 2, 1); L.g = np.where(ch[..., None], np.clip(pic, 0, 255), G0).astype(np.uint8); L.d[..., 2][~here] = old[..., 2][~here]
    L.t = T0 + new; L.save({(math.floor(a / B), math.floor(b / B)) for a, b in ((xx[here].min(), yy[here].min()), (xx[here].max(), yy[here].min()), (xx[here].min(), yy[here].max()), (xx[here].max(), yy[here].max()))} | {(math.floor(a / B), math.floor(b / B)) for _, a, b in new})
    print(f"옛터: {here.sum() / 4e4:.1f} ha, 옮겨 심은 것 {len(new)}개 (막는 것 {sum(solid(n) for n, *_ in new)}), 본 {len(seeds)}곳, 막힌 땅 {((L.d[..., 0] & 1) > (old[..., 0] & 1)).sum() / 4:.0f} m2")
