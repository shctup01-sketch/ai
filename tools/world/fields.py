"""Wheat and field walls (after mend.py, before gather.py). Wheat stood on black teeth over bare ground, in rows as if ruled: now its feet take the colour of straw in shade, stubble and earth lie under it, and rows of
another picture stand between the rows. Walls that ended as if cut with a knife get the fallen piece that belongs at an end: harben_27 has fallen down on its left, harben_23 on its right.
  python fields.py <rpg/world>"""
import json, os, sys, numpy as np
from PIL import Image
import groundblock, groundplan
from fray import blur
from gather import cells

ROW = [f'harben_{i}' for i in range(102, 113)]
WHEAT = [f'harben_{i}' for i in range(102, 127)]
HALF = {'harben_21': 2.5, 'harben_22': 2.55, 'harben_23': 1.15, 'harben_26': 2.82, 'harben_27': 1.15}


def feet(W, P):                              # the feet of the stalks: from black to dry straw in shade, thinning out at the very bottom
    page = {}
    for n in WHEAT:
        g, x, y, w, h = P[n]['s'][:5]; a = page.setdefault(g, np.asarray(Image.open(f'{W}/p{g}.webp').convert('RGBA')).astype(np.float32).copy()); c = a[y:y + h, x:x + w]; l = c[..., :3] @ np.float32([.3, .59, .11]); k = np.clip(1 - l / 40, 0, 1)[..., None] * 0.8
        c[..., :3] = c[..., :3] * (1 - k) + (np.float32([47, 36, 19]) * (0.72 + 0.02 * l[..., None])) * k; on = c[..., 3] > 60; low = np.where(on.any(0), h - 1 - on[::-1].argmax(0), 0); up = low[None] - np.arange(h)[:, None]; c[..., 3] *= np.clip((up + 1) / 9, 0.12, 1)
    for g, a in page.items(): groundplan.keep(Image.fromarray(a.round().clip(0, 255).astype(np.uint8)), f'{W}/p{g}.webp', quality=93, alpha_quality=100, method=4)


def plates(W, P):                            # every barrel, crate and fence brought the same yellow moss and tufts along, whatever it stood on: they thin out and take the dark green of the meadow
    page = {}
    for n in P:
        if not n.startswith('harben_') or n.startswith(('harben_wall', 'harben_gate', 'harben_fire', 'harben_scare')) or n in WHEAT or P[n].get('im') or P[n]['c'] == 'leaf': continue
        g, x, y, w, h = P[n]['s'][:5]; a = page.setdefault(g, np.asarray(Image.open(f'{W}/p{g}.webp').convert('RGBA')).astype(np.float32).copy()); c = a[y:y + h, x:x + w]; R, G, B = c[..., 0], c[..., 1], c[..., 2]; l = c[..., :3] @ np.float32([.3, .59, .11])
        m = np.clip((G / np.maximum(R, 1) - 0.8) * 9, 0, 1) * np.clip((G / np.maximum(B, 1) - 1.25) * 4, 0, 1) * (c[..., 3] > 0); m = np.clip(blur(m, 1.0) * 1.5, 0, 1) * (G > B * 1.1)
        if P[n].get('h', 0) or h > 230: m = m * (np.arange(h) > h * 0.72)[:, None]          # moss on a roof stays
        q = np.random.default_rng(int(''.join(filter(str.isdigit, n)) or 0)); v = blur(q.standard_normal((h, w)).astype(np.float32), 1.6); v /= v.std(); t = np.float32([0.98, 1.0, 0.44]) * (l[..., None] * 0.62 + 4)
        c[..., :3] += (t - c[..., :3]) * (m * 0.75)[..., None]; c[..., 3] *= 1 - m * np.clip(0.42 + 0.3 * v, 0, 1)
    for g, a in page.items(): groundplan.keep(Image.fromarray(a.round().clip(0, 255).astype(np.uint8)), f'{W}/p{g}.webp', quality=93, alpha_quality=100, method=4)


def beds(W, P):                              # what lies under a field: a black plate becomes the soft shade it was meant to be, and the edge of tilled earth breaks up clod by clod
    for n in [n for n in P if n.startswith('island_field')]:
        f = f"{W}/{P[n]['im']}"; a = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32).copy(); on = a[..., 3] > 20; A = a[..., 3] / 255
        if a[on][:, :3].mean() < 25: a[..., 3] = blur(A, 5) * 115; a[..., :3] = (14, 11, 7)
        else: l = a[..., :3] @ np.float32([.3, .59, .11]); v = l - blur(l, 4); a[..., 3] *= np.clip((blur(A, 6) - 0.62) * 3.2 + v / max(v[on].std(), 1) * 0.35 + 0.35, 0, 1)
        groundplan.keep(Image.fromarray(a.round().clip(0, 255).astype(np.uint8)), f, quality=92, alpha_quality=100, method=4)


def dunes(W, P):                             # the land's slow change of colour lies on the ground and not on the dunes, so they stood out: round a dune it fades to none
    N = list(P); n = 0
    for k in [k for k in json.load(open(f'{W}/world.json', encoding='utf8'))['blocks'] if os.path.exists(f'{W}/t_{k}.webp') and os.path.exists(f'{W}/o_{k}.bin')]:
        o = [(N[i], x / 16, z / 16) for i, x, z in np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3).astype(int) if N[i].startswith('island_hill')]
        if not o: continue
        t = np.asarray(Image.open(f'{W}/t_{k}.webp').convert('RGB')).astype(np.float32); h, w = t.shape[:2]; z, x = np.mgrid[0:h, 0:w]; x = x / (w - 1) * 256; z = z / (h - 1) * 256; m = np.zeros((h, w), np.float32)
        for q, a, b in o: s, g = P[q]['s'], P[q]['ppm']; rx, rz = s[3] / g / 2, s[4] / g; d = np.hypot((x - a - s[5] / g - rx) / (rx + 5), (z - b - s[6] / g * 2 - rz) / (rz + 5)); m = np.maximum(m, np.clip((1.15 - d) / 0.45, 0, 1)); n += 1
        groundplan.keep(Image.fromarray((t + (128 - t) * m[..., None]).round().astype(np.uint8)), f'{W}/t_{k}.webp', lossless=True, method=4)
    print('모래 언덕 둘레의 색', n)


def ghosts(P, O, D, spots):                  # where a thing was taken away, a cell or two it had shut could stay shut: small shut spots there with nothing in them open again
    N = list(P); n = 0
    for x, z in spots:
        u0, v0 = int(x * 2) - 16, int(z * 2) - 16; A = np.zeros((32, 32), bool); at = {}
        for v in range(32):
            for u in range(32):
                b = ((u0 + u) // 512, (v0 + v) // 512); at[v, u] = c = D[b][(v0 + v) % 512, (u0 + u) % 512] if b in D else None; A[v, u] = c is None or c[0] & 1
        full = {(v - v0, u - u0) for (i, j), o in O.items() if abs(i * 256 + 128 - x) < 150 and abs(j * 256 + 128 - z) < 150 for q, a, b in o if abs(a - x) < 22 and abs(b - z) < 22 and P[N[q]].get('foot') for u, v in cells(P[N[q]]['foot'], a, b)}; lab = groundblock.label(A)
        for k in range(1, lab.max() + 1):
            c = np.argwhere(lab == k)
            if 0 < len(c) <= 40 and c.min() > 0 and c.max() < 31 and not full & set(map(tuple, c.tolist())):
                for v, u in c: at[v, u][0] &= 254; n += 1
    print('다시 연 빈칸', n)


def ears(W, P):                              # a row of wheat was cut off straight at both ends and stood on a dark comb: the ends run out ear by ear, and the comb becomes one soft shade
    page = {}; wide = lambda b, m: np.stack([np.convolve(np.pad(q, 40, 'edge'), (k := np.exp(-(np.arange(-40, 41) / m) ** 2 / 2)) / k.sum(), 'valid') for q in b])
    for n in ROW:
        g, x, y, w, h = P[n]['s'][:5]; a = page.setdefault(g, np.asarray(Image.open(f'{W}/p{g}.webp').convert('RGBA')).astype(np.float32).copy()); c = a[y:y + h, x:x + w]; r = np.random.default_rng(int(n[7:])); A = c[..., 3] / 255; v = np.arange(h)[:, None] / h; u = np.minimum(np.arange(w), np.arange(w)[::-1])[None, :]
        if w > 150: z = blur(r.standard_normal((h, w)).astype(np.float32), 2.6); z /= z.std(); s = r.uniform(0.75, 1.3, 2); e = np.where(np.arange(w) < w / 2, 46 * s[0], 46 * s[1])[None, :]; A = A * np.where(u < 75, np.clip((wide(A, 4.5) - 0.3) * 5, 0, 1), 1) * np.clip((u / e - 0.55 * (1 - v) * (u < e) - 0.22 + 0.2 * z) * 5, 0, 1)
        k = np.clip((v - 0.5) / 0.14, 0, 1); dark = np.clip((58 - c[..., :3] @ np.float32([.3, .59, .11])) / 22, 0, 1); A = A * (1 - k * dark) + wide(A * dark, 14) * k * 0.7; A *= np.clip((0.95 - v) / 0.32, 0, 1); c[..., :3] = np.where((c[..., 3] < 60)[..., None], np.float32([34, 25, 13]), c[..., :3]); c[..., 3] = A * 255
    for g, a in page.items(): groundplan.keep(Image.fromarray(a.round().clip(0, 255).astype(np.uint8)), f'{W}/p{g}.webp', quality=93, alpha_quality=100, method=4)


def load(W):
    P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; WJ = json.load(open(f'{W}/world.json', encoding='utf8')); O, D = {}, {}
    for k in WJ['blocks']:
        b = tuple(map(int, k.split('_')))
        if b[0] > 20 or not os.path.exists(f'{W}/o_{k}.bin'): continue
        o = np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3).astype(int); O[b] = [[int(i), b[0] * 256 + x / 16, b[1] * 256 + z / 16] for i, x, z in o]; D[b] = np.asarray(Image.open(f'{W}/d_{k}.png').convert('RGB')).copy()
    return P, WJ, O, D


def wheat(W, P, WJ, O, r):
    N = list(P); at = [(N[i], x, z, b, n) for b, o in O.items() for n, (i, x, z) in enumerate(o) if N[i] in ROW]; mid = [(x, z) for n, x, z, *_ in at if n == 'harben_106']; st = [i for i, f in enumerate(WJ['floors']) if f['im'] == 'f_stubble.webp']; X = {}
    for cx, cz in mid:
        G = [t for t in at if abs(t[1] - cx) < 7 and abs(t[2] - cz) < 7]; rows = {t[0]: t for t in G}
        for n, x, z, b, q in G: O[b][q][1] = x + r.uniform(-0.8, 0.8)
        for a in range(103, 110):            # between two rows, one of the rows from the far side of the field
            n = f'harben_{a}'; m = f'harben_{103 + (a - 103 + 4) % 7}'
            if n in rows and m in rows: _, x, z, b, _ = rows[n]; O[b].append([N.index(m), x + r.uniform(-1.6, 1.6), z + 0.5])
        for i in range(int((cx - 12) // 256), int((cx + 12) // 256) + 1):
            for j in range(int((cz - 12) // 256), int((cz + 12) // 256) + 1):
                if f'{i}_{j}' not in WJ['blocks']: continue
                fl = WJ['blocks'][f'{i}_{j}'][2]['fl']; A = X.setdefault((i, j), np.asarray(Image.open(f'{W}/x_{i}_{j}.webp').convert('RGB')).astype(float)); yy, xx = np.mgrid[0:257, 0:257]; x, z = xx + i * 256 - cx, yy + j * 256 - cz; p = np.random.default_rng(int(cx * 16) & 0xffff).uniform(0, 6.28, 3); a = np.arctan2(z, x)
                d = ((np.abs(x) / 7.6) ** 3 + (np.abs(z) / 6.2) ** 3) ** (1 / 3) * (1 + 0.09 * np.sin(3 * a + p[0]) + 0.08 * np.sin(5 * a + p[1]) + 0.05 * np.sin(9 * a + p[2])); w = np.clip((1.25 - d) / 0.4, 0, 1); s = next((q for q, f in enumerate(fl) if f in st), 0)
                for q in range(1, len(fl)): e = A[257 * ((q - 1) // 3):257 * ((q - 1) // 3 + 1), :, (q - 1) % 3]; e *= 1 - w; e += 255 * w * 0.72 * (q == s)
    for (i, j), A in X.items(): groundplan.keep(Image.fromarray(A.round().clip(0, 255).astype(np.uint8)), f'{W}/x_{i}_{j}.webp', lossless=True, method=6)
    print('밀밭', len(mid))


def walls(P, O, D):
    N = list(P); id_ = {n: N.index(n) for n in HALF}; S = [[N[i], x, z, b, n] for b, o in O.items() for n, (i, x, z) in enumerate(o) if N[i] in HALF or N[i] in ('harben_24', 'harben_25', 'harben_28')]; gone, new, heap = set(), [], []; no = joined = rocks = 0
    solid = [(N[i], x, z, b, n) for b, o in O.items() for n, (i, x, z) in enumerate(o) if P[N[i]].get('foot')]; XZ = np.array([t[1:3] for t in solid])

    def cell(u, v): b = (u // 512, v // 512); return D[b][v - b[1] * 512, u - b[0] * 512] if b in D else None

    def clear(t):                            # its cells open again, but for those another thing stands on
        C = set(cells(P[t[0]]['foot'], t[1], t[2]))
        for q in np.nonzero(np.hypot(*(XZ - t[1:3]).T) < 9)[0]:
            s = solid[q]
            if (s[3], s[4]) != (t[3], t[4]) and (s[3], s[4]) not in gone: C -= set(cells(P[s[0]]['foot'], s[1], s[2]))
        for u, v in C: cell(u, v)[0] &= 254
        return C

    def fits(n, x, z, own):                  # free ground, and 2 m to anything but its own wall
        C = cells(P[n]['foot'], x, z); z0 = {tuple(cell(u, v)[1:2]) for u, v in C if cell(u, v) is not None}
        if len(z0) != 1 or any(cell(u, v) is None or cell(u, v)[0] & 1 and (u, v) not in own or cell(u, v)[2] == 7 for u, v in C): return None
        for u, v in C:
            for a in range(-4, 5):
                for b in range(-4, 5):
                    if a * a + b * b > 17 or (u + a, v + b) in own: continue
                    c = cell(u + a, v + b)
                    if c is not None and c[0] & 1: return None
        return C

    def lay(n, x, z, own):
        C = fits(n, x, z, own)
        if not C: return False
        for u, v in C: cell(u, v)[0] |= 1
        own |= set(C); new.append((n, x, z)); return True
    odd = [t for t in solid if t[0] in ('farm_020a', 'farm_021a')]          # a harrow: seen from above nobody can tell what it is
    for t in odd: clear(t); gone.add((t[3], t[4]))
    twin = 0
    for t in [t for t in solid if t[0] == 'harben_130']:                      # one picture of two lengths of wall set on each other: the whole wall instead
        own = clear(t)
        for n in ('harben_24', 'harben_25') if twin % 2 else ('harben_25', 'harben_24'):
            hit = next((d for d in (-1.05, -0.6, -1.5, 0) if lay(n, t[1], t[2] + d, set())), None)
            if hit is not None: gone.add((t[3], t[4])); S.append([n, t[1], t[2] + hit, (9999, 0), 0]); twin += 1; break
        else:
            for u, v in own: cell(u, v)[0] |= 1
            S.append([t[0], t[1], t[2] - 0.8, t[3], t[4]])
    near = lambda x, z, t: any(s is not t and (s[3], s[4]) not in gone and (abs(s[1] - x) < HALF.get(s[0], 0.5) + 0.9 and abs(s[2] - z) < (3.2 if s[0] not in HALF else 1.2)) for s in S)
    for t in [t for t in S if t[0] == 'harben_26']:      # its other half stood two metres off, with an end cut straight: it joins
        for s in S:
            if s[0] == 'harben_23' and (s[3], s[4]) not in gone and 5 < s[1] - t[1] < 7.6 and abs(s[2] - t[2]) < 1.5:
                old = clear(s); own = set(cells(P[t[0]]['foot'], *t[1:3]))
                if lay('harben_23', t[1] + 3.92, t[2], own): gone.add((s[3], s[4])); S.append(['harben_23', t[1] + 3.92, t[2], (9999, 0), 0]); joined += 1
                else:
                    for u, v in old: cell(u, v)[0] |= 1
                break
    for t in S:
        n, x, z, b, q = t
        if n not in HALF or b[0] == 9999: continue
        if (b, q) in gone: continue
        h = HALF[n]; left, right = near(x - h - 0.2, z, t), near(x + h + 0.2, z, t); dz = lambda m: (0.0 if n in ('harben_21', 'harben_27') else -0.3 if n == 'harben_26' else 0.0)
        if n in ('harben_21', 'harben_22') and not left and not right:      # a short wall alone: two halves, fallen down at both ends
            own = clear(t); a, c = fits('harben_27', x - 1.12, z, set()), fits('harben_23', x + 1.12, z, set())
            if a and c: gone.add((b, q)); own = set(); lay('harben_27', x - 1.12, z, own); lay('harben_23', x + 1.12, z, own); continue
            for u, v in own: cell(u, v)[0] |= 1
        own = set(cells(P[n]['foot'], x, z))
        if n != 'harben_27' and not left and not lay('harben_27', x - h - 1.1, z, own): no += 1; heap.append((x - h, z))
        if n != 'harben_23' and not right and not lay('harben_23', x + h + 1.1, z, own): no += 1; heap.append((x + h, z))
    heap += [(t[1], t[2] + 2.5) for t in S if t[0] in ('harben_24', 'harben_25', 'harben_130') and ((t[3], t[4]) not in gone or t[3][0] == 9999)]; r = np.random.default_rng(31); low = [n for n in P if n.startswith('island_drill_') and n[13:15] in ('05', '06', '07', '08', '09')]
    for x, z in heap:                        # an end that has no room to fall down has a few of its stones lying at its foot
        for n, a in zip(r.permutation(low)[:3], r.permutation(3)):
            X, Z = x + (a - 1) * 0.55 + r.uniform(-0.15, 0.15), z + r.uniform(0.15, 0.65); c = cell(int(X // 0.5), int(Z // 0.5))
            if c is not None and c[2] != 7: new.append((str(n), X, Z)); rocks += 1
    was = set(gone)
    for b, q in sorted(gone, key=lambda t: -t[1]): O[b].pop(q)
    for n, x, z in new: O[int(x // 256), int(z // 256)].append([N.index(n), x, z])
    ghosts(P, O, D, [t[1:3] for t in solid if (t[3], t[4]) in was]); print('담: 뺀 것', len(gone), '그 가운데 써레', len(odd), '두 토막 담', twin, '이은 것', joined, '새로 놓은 담', len(new) - rocks, '자리가 없던 끝', no, '발치의 돌', rocks)


if __name__ == '__main__':
    W = sys.argv[1]; r = np.random.default_rng(12); P, WJ, O, D = load(W); was = {b: d.copy() for b, d in D.items()}; walls(P, O, D); feet(W, P); plates(W, P); beds(W, P); dunes(W, P); wheat(W, P, WJ, O, r); ears(W, P)
    for b, o in O.items():
        for q in [q for q in o if (int(q[1] // 256), int(q[2] // 256)) != b]:
            c = (int(q[1] // 256), int(q[2] // 256))
            if c in O: o.remove(q); O[c].append(q)
    for b, o in O.items():
        k = f'{b[0]}_{b[1]}'; a = np.array([[i, round((x - b[0] * 256) * 16), round((z - b[1] * 256) * 16)] for i, x, z in o]).reshape(-1, 3); a[:, 1:] = a[:, 1:].clip(0, 4095); a[np.argsort(a[:, 2], kind='stable')].astype('<i2').tofile(f'{W}/o_{k}.bin'); WJ['blocks'][k][0] = len(a)
        if (D[b] != was[b]).any(): groundplan.keep(Image.fromarray(D[b]), f'{W}/d_{k}.png', optimize=True)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))
