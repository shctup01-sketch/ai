"""Things of men's that stood alone in open country for no reason (after fields.py, before gather.py). A cart, a plough, a harrow by itself in a meadow, a fence of two pieces that keeps nothing in: the cart now stands
against the fence, the tools lie at a shed, a stack or a wall, and what finds no such place is taken away. Crates and barrels alone go too, but for the wreckage on the beach.
  python sense.py <rpg/world>"""
import json, sys, numpy as np
from PIL import Image
import groundplan
from fields import ghosts, load
from gather import cells, dots, scorch

h = lambda *k: {f'harben_{i:02d}' for i in k}
FENCE, SMALL = h(*range(9, 18), 72), h(*range(5, 9), *range(50, 72), *range(73, 102)); CART = {'farm_010a', 'farm_011a', 'harben_58', 'camp_070a'}; TOOL = {'farm_020a', 'farm_021a', 'farm_030a', 'farm_031a'}
HOME = ('field_04', 'field_010', 'field_00', 'field_02', 'farm_00', 'camp_0', 'house_') ; WALL = h(21, 22, 23, 27); TOWN, BEACH = '하르벤 마을', '해안 모래밭'


def main(W, r):
    P, WJ, O, D = load(W); N = list(P); zone = [z['n'] for z in WJ['zones']]; T = [[N[i], x, z, b] for b, o in O.items() for i, x, z in o]; keep = [t for t in T if not (P[t[0]].get('foot') or t[0] in FENCE | SMALL | CART | TOOL)]; S = [t for t in T if P[t[0]].get('foot') or t[0] in FENCE | SMALL | CART | TOOL]
    cell = lambda u, v: D[b][v - b[1] * 512, u - b[0] * 512] if (b := (u // 512, v // 512)) in D else None
    ORG = np.array([min(b[0] for b in D), min(b[1] for b in D)]) * 512 - 8; SHUT = np.zeros(((max(b[1] for b in D) + 1) * 512 + 8 - ORG[1], (max(b[0] for b in D) + 1) * 512 + 8 - ORG[0]), bool); RING = np.argwhere(np.add(*np.mgrid[-5:6, -5:6] ** 2) <= 25) - 5; CLOSE = (RING ** 2).sum(1) <= 2
    for b, d in D.items(): SHUT[b[1] * 512 - ORG[1]:(b[1] + 1) * 512 - ORG[1], b[0] * 512 - ORG[0]:(b[0] + 1) * 512 - ORG[0]] = d[..., 0] & 1
    XZ = np.array([t[1:3] for t in S]); name = np.array([t[0] for t in S]); gone = np.zeros(len(S), bool); man = np.array([n.startswith(('harben_', 'camp_', 'farm_', 'field_', 'house_', 'zz_mk')) and 'fire' not in n and n != 'harben_141' for n in name]); new = []
    land = lambda q: zone[c[1] - 1] if (c := cell(int(XZ[q][0] * 2), int(XZ[q][1] * 2))) is not None and c[1] else ''
    where = [land(q) for q in range(len(S))]
    def far(q, but=()): d = np.hypot(*(XZ - XZ[q]).T); d[~man | gone] = 99; d[[q, *but]] = 99; return d.min()

    def lift(q):
        gone[q] = True; C = set(cells(P[name[q]].get('foot'), *XZ[q]))
        for s in np.nonzero((np.hypot(*(XZ - XZ[q]).T) < 9) & ~gone)[0]: C -= set(cells(P[name[s]].get('foot'), *XZ[s]))
        for u, v in C:
            if cell(u, v) is not None: cell(u, v)[0] &= 254; SHUT[v - ORG[1], u - ORG[0]] = False

    def fits(n, x, z, own, full):            # open dry ground of one land, against its own heap and 2.5 m from everything else
        C = cells(P[n].get('foot'), x, z) or [(int(x * 2), int(z * 2))]; c = [cell(u, v) for u, v in C]
        if any(k is None or k[0] & 1 or k[2] == 7 or k[1] != c[0][1] or not k[1] for k in c): return None
        if P[n].get('foot'):
            if full & dots(P[n]['foot'], x, z): return None
            q = (np.array(C)[:, None] + RING).reshape(-1, 2) - ORG; i = q[:, 1] * SHUT.shape[1] + q[:, 0]; mine = np.isin(i, own)
            if (SHUT.ravel()[i] & ~mine).any() or not mine.reshape(len(C), -1)[:, CLOSE].any(): return None
        return C

    def beside(n, G, lo, hi, north=False):   # near the things G: the place where it stands closest
        own = np.array([(u - ORG[0]) + (v - ORG[1]) * SHUT.shape[1] for a, x, z in G for u, v in cells(P[a].get('foot'), x, z)]); full = set().union(*(dots(P[a].get('foot'), x, z) for a, x, z in G)); best = None
        for _ in range(260):
            a, x, z = G[r.integers(len(G))]; w, d = r.uniform(3.3, 6.1) if north else r.uniform(0, 6.283), r.uniform(lo, hi); X, Z = round((x + np.cos(w) * d) * 16) / 16, round((z + np.sin(w) * d) * 16) / 16
            if (C := fits(n, X, Z, own, full)) and (best is None or d < best[0]): best = d, X, Z, C
        if best:
            for u, v in best[3]:
                if P[n].get('foot'): cell(u, v)[0] |= 1; SHUT[v - ORG[1], u - ORG[0]] = True
            new.append((n, best[1], best[2]))
        return best is not None

    out = [q for q in range(len(S)) if where[q] != TOWN]; loneC = [q for q in out if name[q] in CART and far(q) > 7]; loneT = [q for q in out if name[q] in TOOL and far(q) > 4]; pairs = []; seen = set(); groups = []
    for q in out:
        if name[q] not in FENCE or q in seen: continue
        g = [q]
        for a in g: g += [int(b) for b in np.nonzero((np.hypot(*(XZ - XZ[a]).T) < 5.2) & np.isin(name, list(FENCE)))[0] if b not in g]
        seen |= set(g)
        if min(far(a, g) for a in g) > 5: pairs.append(g)
    print('홀로 선 수레', len(loneC), '연장', len(loneT), '울타리', len(pairs)); used = 0
    for q in loneC + loneT: lift(q)
    carts = [name[q] for q in loneC]; tools = [name[q] for q in loneT]; at = {}; r.shuffle(tools)
    clear = lambda n, x, z: all(np.hypot(a - x, b - z) > 45 for a, b in at.get(n, []))
    for g in sorted(pairs, key=lambda g: -len(g)):
        x, z = XZ[g].mean(0); G = [(name[a], *XZ[a]) for a in g]; ok = False
        for n in sorted(set(carts), key=lambda n: (len(at.get(n, [])), n)):
            if len(g) > 1 and clear(n, x, z) and beside(n, G, 1.2, 4.5, True):
                at.setdefault(n, []).append((x, z)); carts.remove(n); ok = True; G.append(new[-1]); groups.append(G); used += 1; more = [m for m in ('harben_90', 'harben_08', 'harben_76', 'harben_64', 'harben_66') if clear(m, x, z)]
                for m in list(r.permutation(more))[:2]:
                    if beside(m, G, 0.8, 3.4): G.append(new[-1]); at.setdefault(m, []).append((x, z))
                break
        if not ok:
            for a in g: lift(a)
    laid = 0; homes = [q for q in out if not gone[q] and (name[q].startswith(HOME) or name[q] in WALL)]; r.shuffle(homes)
    for q in homes:
        for n in sorted(set(tools), key=lambda n: (len(at.get(n, [])), n)):
            if clear(n, *XZ[q]) and beside(n, [(name[q], *XZ[q])], 1.5, 5.5): at.setdefault(n, []).append(tuple(XZ[q])); tools.remove(n); laid += 1; break
    bare = [q for q in out if name[q] in SMALL and not gone[q] and where[q] != BEACH and far(q) > 7]
    for q in bare: lift(q)
    print('울타리에 붙인 수레', used, '농막 곁 연장', laid, '뺀 작은 것', len(bare), '모두 뺀 것', int(gone.sum()), '놓은 것', len(new))
    for b in O: O[b] = []
    for n, x, z in [t[:3] for t in keep] + [(name[q], *XZ[q]) for q in range(len(S)) if not gone[q]] + new: O[int(x // 256), int(z // 256)].append((N.index(n), x, z))
    ghosts(P, O, D, [tuple(XZ[q]) for q in np.nonzero(gone)[0]])
    for b, o in O.items():
        k = f'{b[0]}_{b[1]}'; a = np.array([[i, round((x - b[0] * 256) * 16), round((z - b[1] * 256) * 16)] for i, x, z in o]).reshape(-1, 3); a[np.argsort(a[:, 2], kind='stable')].astype('<i2').tofile(f'{W}/o_{k}.bin'); WJ['blocks'][k][0] = len(a)
        groundplan.keep(Image.fromarray(D[b]), f'{W}/d_{k}.png', optimize=True)
    tread = [(*np.mean([t[1:3] for t in G], 0), 1.5, 0) for G in groups] + [(x, z + 1.2, 1.6 if n.startswith(('field_04', 'field_010')) else 1.1, 0) for n, x, z in [(name[q], *XZ[q]) for q in out if not gone[q] and name[q].startswith(('field_04', 'field_010', 'house_'))]]; scorch(W, WJ, tread, r)     # where things stand and are used the grass is worn off to the earth, as round the carts and stores of the camp in D2R
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__': main(sys.argv[1], np.random.default_rng(5))
