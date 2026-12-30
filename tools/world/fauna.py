# The animals that live all over the land beside the monsters of the grounds: each kind where it would live, in the numbers it lives in. world.json "fauna": [[kind, x, z], ...], one line for one animal's place
# (server/src/wild.js and the page's sfCell add them to the places of the ground; the ground's own monsters are neither fewer nor elsewhere for it).
#   python fauna.py <rpg/world>        places them anew in a finished world; region.py does the same when it puts one together
import json, math, os, sys
import numpy as np
from PIL import Image
import groundblock, groundplan

HERE = os.path.dirname(os.path.abspath(__file__)); SCREEN, MOST, KINDS = (24, 28), 4, 2        # half a screen (m), the most animals on it, and the most kinds near one place (a phone holds the pictures of all of them)
#        kind: (how many together, how far apart they stand, how far to the next such group)
HERD = {'gull': ((2, 3), 5, 95), 'crab': ((1, 2), 3.5, 72), 'turtle': ((1, 1), 4, 110), 'sheep': ((3, 4), 6, 165), 'rat': ((1, 2), 3, 60), 'wpig': ((1, 2), 4, 150), 'fox': ((1, 1), 0, 165), 'snake': ((1, 1), 0, 130), 'hare': ((1, 1), 4, 120)}   # fewer since 2026-12-30: the owner found the land too full of them (502 before)
BARN, PEN, WRECK = ('건초', '수레', 'cart', '통 ', '짐 더미', '묘비', '돌관', '밀밭'), ('양 우리',), ('부서진 배',)


def place(W, WJ, seed=25):
    load = lambda f: json.load(open(f, encoding='utf8')); P = load(f'{W}/props.json')['props']; N = list(P); B = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 20]; i0, j0 = min(b[0] for b in B), min(b[1] for b in B)
    H, L = (max(b[1] for b in B) - j0 + 1) * 512, (max(b[0] for b in B) - i0 + 1) * 512; D = np.ones((H, L, 3), np.uint8); D[..., 1] = 0; X0, Z0 = i0 * 256, j0 * 256; O = {}
    for i, j in B:
        D[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512] = np.asarray(Image.open(f'{W}/d_{i}_{j}.png').convert('RGB')); f = f'{W}/o_{i}_{j}.bin'
        for m, a, c in np.fromfile(f, '<i2').reshape(-1, 3) if os.path.exists(f) else (): O.setdefault(N[m].split('_')[0], []).append((i * 256 + a / 16, j * 256 + c / 16))
    shut = (D[..., 0] & 1) > 0; grass = (D[..., 0] & 3) == 0; water = D[..., 2] == 7; lab = groundblock.label(water); size = np.bincount(lab.ravel()); size[0] = 0; sea = size[lab] > 40000; out = groundplan.away(shut | water, 14) / 2; dsea = groundplan.away(sea, 100) / 2; wood = groundplan.away(D[..., 2] == 3, 30) / 2
    zone = [{}] + WJ['zones']; name = [z.get('n', '') for z in zone]; kind = [z.get('k', 3) for z in zone]; T = WJ['towns'][0]; c = T['p']; R = np.random.default_rng(seed); A = []; G = {k: [] for k in HERD}
    at = lambda M, x, z: M[min(H - 1, max(0, int((z - Z0) * 2))), min(L - 1, max(0, int((x - X0) * 2)))]
    gate = [(a, b) for a, b, _ in WJ.get('calm', [])]
    HOME = {k: [i for i, q in enumerate(name) if q in v] for k, v in {'hare': ('하르벤 앞들', '언덕 목초지'), 'sheep': ('하르벤 앞들', '언덕 목초지'), 'wpig': ('하르벤 앞들', '바람결 초원', '언덕 목초지', '풀숲 비탈', '하르벤 들길'), 'fox': ('바람결 초원', '풀숲 비탈'), 'snake': ('바람결 초원', '풀숲 비탈'), 'rat': ('풍차 들판', '하르벤 마을'), 'gull': ('해안 모래밭',), 'crab': ('해안 모래밭',), 'turtle': ('해안 모래밭',)}.items()}      # each kind belongs to its own grounds
    def free(x, z, room=1.2): return all(math.hypot(x - a, z - b) > 34 for a, b in gate) and X0 < x < X0 + L / 2 and Z0 < z < Z0 + H / 2 and at(grass, x, z) and at(out, x, z) >= room and at(D[..., 1], x, z) > 0 and (kind[at(D[..., 1], x, z)] == 0 or kind[at(D[..., 1], x, z)] == 1 and math.hypot(x - c[0], z - c[1]) > 118)
    def crowd(x, z): near = [q for q in A if abs(q[1] - x) < 2 * SCREEN[0] and abs(q[2] - z) < 2 * SCREEN[1]]; return max([sum(abs(q[1] - u) < SCREEN[0] and abs(q[2] - v) < SCREEN[1] for q in near) for u in (x - 12, x, x + 12) for v in (z - 14, z, z + 14)] or [0]), {q[0] for q in near}
    def herd(k, x, z, r=5, gap=None):                       # a group round this place, if there is room for it
        (lo, hi), wide, apart = HERD[k]; want = int(R.integers(lo, hi + 1))
        if any(math.hypot(x - a, z - b) < (gap or apart) for a, b in G[k]): return False
        n, near = crowd(x, z)
        if n + want > MOST or k not in near and len(near) >= KINDS: return False
        S = []
        for _ in range(60):
            a, d = R.random() * 6.283, r * math.sqrt(R.random()) if not S else wide * (0.4 + 0.6 * R.random()); u, v = (x if not S else S[0][0]) + math.cos(a) * d, (z if not S else S[0][1]) + math.sin(a) * d
            if free(u, v, 0.9 if k in ('rat', 'snake', 'crab') else 1.6) and at(D[..., 1], u, v) in HOME[k] and OK[k](u, v) and all(math.hypot(u - p, v - q) > 1.5 for p, q in S): S.append((u, v))
            if len(S) == want: break
        if len(S) < lo: return False
        G[k].append(S[0]); A.extend([[k, round(u, 1), round(v, 1)] for u, v in S]); return True
    sand = lambda u, v: at(dsea, u, v); OK = {'gull': lambda u, v: sand(u, v) < 38, 'crab': lambda u, v: sand(u, v) < 14, 'turtle': lambda u, v: sand(u, v) < 18, 'sheep': lambda u, v: sand(u, v) > 40, 'rat': lambda u, v: True, 'wpig': lambda u, v: sand(u, v) > 30, 'fox': lambda u, v: sand(u, v) > 30, 'snake': lambda u, v: True, 'hare': lambda u, v: sand(u, v) > 30}
    def some(M, n): y, x = np.nonzero(M); q = R.permutation(len(y))[:n]; return [(X0 + x[i] / 2 + 0.25, Z0 + y[i] / 2 + 0.25) for i in q]
    pick = lambda *k: [(o[i][0], o[i][1]) for o in [[p for q in k for p in O.get(q, [])]] for i in R.permutation(len(o))]
    S = load(f'{HERE}/island/sites.json')['자리']; has = lambda q, K: any(k in o[0] for o in q['물건'] for k in K) or '밭' in q and '밀밭' in K
    for q in S:                                             # first what the things that stand there call for
        if has(q, WRECK): herd('gull', *q['터'], 22, 30)
    for q in S:
        x, z = (q['터'][0] + c[0], q['터'][1] + c[1]) if q['이름'].startswith('마을') else q['터']
        if has(q, PEN) : herd('sheep', x, z + 8, 9, 40)
        if has(q, BARN): herd('rat', x, z + 3, 9, 30)
    edge = grass & (dsea < 12); [herd(k, x, z, 6) for x, z in some(edge, 5000) for k in ('crab',)]; [herd('gull', x, z, 8) for x, z in some(grass & (dsea < 34), 5000)]; [herd('turtle', x, z, 6) for x, z in some(edge, 3000)]
    near = lambda *n: np.isin(D[..., 1], [i for i, q in enumerate(name) if q in n]); [herd('sheep', x, z, 6) for x, z in some(grass & (out > 5) & near('언덕 목초지', '하르벤 앞들'), 900)]
    [herd('wpig', x, z, 6) for x, z in some(grass & (wood > 1.5) & (wood < 9), 4000)]; [herd('fox', x, z, 5) for x, z in pick('grove', 'brush')[:3000]]; [herd('snake', x, z, 4) for x, z in pick('crag', 'earth', 'face', 'shore')[:4000]]; [herd('hare', x, z, 6) for x, z in some(grass & (out > 5), 4000)]
    return A


def main():
    W = sys.argv[1]; WJ = json.load(open(f'{W}/world.json', encoding='utf8')); WJ['fauna'] = A = place(W, WJ); json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('동물', len(A), {k: sum(q[0] == k for q in A) for k in HERD})


if __name__ == '__main__': main()
