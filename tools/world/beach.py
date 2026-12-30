# The shore of a finished world (after region.py), made to look like a beach. It may be run again and again; what it laid before it lays anew.
#   python beach.py <rpg/world> <folder of the 3D team: "새 맵/작업/넘길 것">
# 1. The water: its floor begins only four to five and a half metres out, so that the clear shallows baked into the strips of the shore show; under them and five metres up the land the sand is wet.
# 2. Where the wet sand ends a line of baked strips (해안 바닥 3/젖은 띠) follows the shore, with what the tide left in it.
# 3. Over the shallows the light of the sun on the bed wanders ("shoal", a kind of water of its own; index.html, drawFluid): a computer only.
import collections, json, math, os, shutil, sys
import numpy as np
from PIL import Image
import groundplan, island, strips

CODE = {'곧음': 's', '곧음2': 't', '곧음3': 'u', '물쪽': 'i', '뭍쪽': 'o'}; NAMES = {f'{w * 45:03d}{c}': f'{w * 45:03d}_{n}' for w in range(8) for n, c in CODE.items()}
BAND, REACH = 5.5, 16                         # where the wet sand ends (m from the water); how far from the water anything is touched
load, save = island.load, island.save


def pieces(folder, data): return {p['n']: p for p in strips.pieces(folder, data)[0]}


def coast(W, WJ, N, Q):
    """the strips of the sea as they lie in the world, linked end to start: [[(name, x, z of its start)]], the sea on the right of the way they run"""
    L = []
    for k in WJ['blocks']:
        i, j = map(int, k.split('_')); f = f'{W}/o_{k}.bin'
        if i > 20 or not os.path.exists(f): continue
        for m, a, b in np.fromfile(f, '<i2').reshape(-1, 3):
            if N[m].startswith('island_coast_'): p = Q[NAMES[N[m][13:]]]; L.append((p['n'], i * 256 + a / 16 + p['a'][0] / p['K'], j * 256 + b / 16 + p['a'][1] / p['K'] / strips.SP))
    S = np.array([q[1:] for q in L]); E = S + [Q[q[0]]['d'] for q in L]; D = np.hypot(*(E[:, None] - S[None]).transpose(2, 0, 1)); np.fill_diagonal(D, 99); nx = {}; pv = {}
    for a, b in zip(*np.unravel_index(np.argsort(D, None), D.shape)):
        if D[a, b] > 0.8: break
        if a not in nx and b not in pv: nx[a] = b; pv[b] = a
    out = []; left = set(range(len(L)))
    while left:
        a = next((i for i in sorted(left) if i not in pv), min(left)); c = []
        while a is not None and a in left: left.discard(a); c.append(L[a]); a = nx.get(a)
        out.append(c)
    return out


def path(c, Q, n=20):                         # the edge of the water along these strips, a point every half metre, and which strip each is of
    P = [(np.array(q[1:]) + strips.curve(Q[q[0]], n)[:-1], i) for i, q in enumerate(c)]; return np.vstack([p for p, _ in P]), np.concatenate([[i] * len(p) for p, i in P])


class Land:
    """all blocks of the open land on one net, a point a metre: how much of each floor lies where"""
    def __init__(s, W, WJ):
        s.W, s.WJ = W, WJ; s.B = [tuple(map(int, k.split('_'))) for k, v in WJ['blocks'].items() if int(k.split('_')[0]) < 20 and len(v) > 2 and 'fl' in v[2]]; s.i0, s.j0 = min(b[0] for b in s.B), min(b[1] for b in s.B)
        s.w, s.h = [(max(b[k] for b in s.B) - (s.i0, s.j0)[k] + 1) * 256 + 1 for k in (0, 1)]; s.at = (s.i0 * 256, s.j0 * 256); s.got = {}
        for b in s.B:
            fl = WJ['blocks'][f'{b[0]}_{b[1]}'][2]['fl']; f = f'{W}/x_{b[0]}_{b[1]}.webp'; q = np.array(Image.open(f).convert('RGB')) if len(fl) > 1 else np.zeros((257, 257, 3), np.uint8); s.got[b] = [(n, q[(c // 3) * 257:(c // 3) * 257 + 257, :, c % 3].copy()) for c, n in enumerate(fl[1:])]
    def net(s, b): return np.s_[(b[1] - s.j0) * 256:(b[1] - s.j0) * 256 + 257, (b[0] - s.i0) * 256:(b[0] - s.i0) * 256 + 257]
    def floor(s, i):
        a = np.zeros((s.h, s.w), np.uint8)
        for b, L in s.got.items():
            for n, q in L:
                if n == i: v = a[s.net(b)]; np.maximum(v, q, out=v)
        return a
    def put(s, b, L):
        if len(L) > 9: raise SystemExit(f'{b}: 바닥이 열 벌을 넘습니다 ' + str({s.WJ["floors"][n]["im"]: [int((q > 50).sum()), int((q[[0, -1]] > 50).sum() + (q[:, [0, -1]] > 50).sum())] for n, q in L}))
        q = np.zeros((257 * max(1, -(-len(L) // 3)), 257, 3), np.uint8)
        for c, (_, p) in enumerate(L): q[c // 3 * 257:c // 3 * 257 + 257, :, c % 3] = p
        Image.fromarray(q).save(f'{s.W}/x_{b[0]}_{b[1]}.webp', lossless=True, quality=100, method=6); fl = s.WJ['blocks'][f'{b[0]}_{b[1]}'][2]; fl['fl'] = fl['fl'][:1] + [n for n, _ in L]; s.got[b] = L


def side(P, w, h, at):
    """metres to the edge of the water: more than nought on the land, less in the sea, REACH at most"""
    d = np.full((h, w), REACH, np.float32); C = collections.defaultdict(list)
    for p, t in P:
        for k in range(len(p)): C[int((p[k, 0] - at[0]) // 32), int((p[k, 1] - at[1]) // 32)].append((*p[k], *t[k]))
    for i, j in {(a + u, b + v) for a, b in C for u in (-1, 0, 1) for v in (-1, 0, 1)}:
        near = np.array([q for u in (-1, 0, 1) for v in (-1, 0, 1) for q in C.get((i + u, j + v), ())]); s = np.s_[max(0, j * 32):max(0, min(h, j * 32 + 32)), max(0, i * 32):max(0, min(w, i * 32 + 32))]
        if not d[s].size: continue
        y, x = np.mgrid[s]; X = np.stack([x + at[0], y + at[1]], -1).reshape(-1, 1, 2); e = X - near[None, :, :2]; r = np.hypot(e[..., 0], e[..., 1]); k = r.argmin(1); q = np.arange(len(k)); g = e[q, k]; t = near[k, 2:]; d[s] = (np.minimum(r[q, k], REACH) * np.where(g[:, 0] * -t[:, 1] + g[:, 1] * t[:, 0] > 0, -1, 1)).reshape(d[s].shape)
    return d


def wet_line(d, sand, at, Q):
    """the strips where the wet sand ends: along the line BAND metres from the water, wherever dry sand lies behind it"""
    dry = groundplan.away(sand > 150, 4) < 3; F = soft(d); on = island.rings(1 - np.clip((F - BAND) / 8 + 0.5, 0, 1)); out = []      # (rings: what is on lies to the left; the sea has to lie to the right, so it is the land that is on)
    for L in on:
        L = L[::-1]; ok = np.array([dry[min(dry.shape[0] - 1, max(0, int(z + 0.5))), min(dry.shape[1] - 1, max(0, int(x + 0.5)))] and abs(F[min(F.shape[0] - 1, max(0, int(z + 0.5))), min(F.shape[1] - 1, max(0, int(x + 0.5)))] - BAND) < 1 for x, z in L]); ok = np.convolve(np.pad(ok.astype(float), 6, mode='edge'), np.ones(13) / 13, 'valid') > 0.6; a = 0
        while a < len(L):
            if not ok[a]: a += 1; continue
            b = a
            while b < len(L) and ok[b]: b += 1
            M = strips.even(L[a:b], 1.0) if b - a > 12 else L[:0]; a = b
            if len(M) < 24: continue
            M = strips.calm(M, 5) + at; t = M[6] - M[0]; h0 = int(round(math.degrees(math.atan2(-t[1], t[0])) / 45)) % 8; ch, far, _ = strips.chain(M, [{**p, 'kind': 0} for p in Q.values()], False, near=0.22, start=h0)
            run = []
            for q in ch + [None]:            # in a sharp bend the chain runs off its line: there no strip lies, for it would cover the clear water, and the ragged floors alone part wet from dry
                if q and all(2.2 < F[min(F.shape[0] - 1, max(0, int(z - at[1] + 0.5))), min(F.shape[1] - 1, max(0, int(x - at[0] + 0.5)))] < 12.5 for x, z in np.array(q[1:]) + strips.curve(q[0], 8)): run.append(q); continue
                if len(run) > 1: out.append((run, far))
                run = []
    return out


def soft(d, n=3):
    for _ in range(n):
        for ax in (0, 1): d = (np.roll(d, 1, ax) + 2 * d + np.roll(d, -1, ax)) / 4
    return d


def main():
    W, ART = sys.argv[1:3]; WJ = load(f'{W}/world.json'); J = load(f'{W}/props.json'); PR = J['props']; N = list(PR); Q = pieces(f'{ART}/물가 띠 5/바다', '물가 자료.json'); R = pieces(f'{ART}/해안 바닥 3/젖은 띠', '띠 자료.json'); S = groundplan.S
    CH = coast(W, WJ, N, Q); LN = [path(c, Q) for c in CH]; print(f'물가 띠 {sum(map(len, CH))}장, 이어진 줄 {len(CH)}'); LD = Land(W, WJ); at, h, w = LD.at, LD.h, LD.w; T = [(p, (lambda g: g / np.maximum(1e-6, np.hypot(*g.T))[:, None])(np.gradient(p, axis=0))) for p, _ in LN if len(p) > 3]; d = side(T, w, h, at)
    num = lambda f: next(i for i, o in enumerate(WJ['floors']) if o['im'] == f and 'o' not in o); still, wet, dry, stone = (num(f) for f in ('f_still.webp', 'f_wetsand.webp', 'f_sand.webp', 'f_shingle.webp')); noise = lambda m, k: groundplan.noise(h, w, m, k, 2, at); n1, n2 = noise(7, 611), noise(3, 612); step = lambda a, s: ((a * 255).astype(int) + s // 2) // s * s
    # ---- the floors. How much sand there was before the first run is told by the dry one, which lies under the wet
    sand = LD.floor(dry); near = np.abs(d) < REACH - 0.5; water = step(S(3.9, 5.6, -d + 1.1 * (n1 - 0.5) + 0.5 * (n2 - 0.5)), 5).clip(0, 255).astype(np.uint8); back = groundplan.away(sand > 90, 12) < 11      # sand somewhere near: this shore is one of sand
    laid = wet_line(d, sand, np.array(at, float), R); LW = [path([(p["n"], x, z) for p, x, z in c], R)[0] for c, _ in laid]; e = side([(p, (lambda g: g / np.maximum(1e-6, np.hypot(*g.T))[:, None])(np.gradient(p, axis=0))) for p in LW], w, h, at)      # the strips turn in steps and cut corners: where one lies, its own line parts wet from dry
    tips = np.zeros((h, w), bool)
    for p in LW:
        for x, z in (p[0] - at, p[-1] - at): tips[min(h - 1, max(0, int(z + 0.5))), min(w - 1, max(0, int(x + 0.5)))] = True
    ends = groundplan.away(tips, 14); damp = step(np.where((np.abs(e) < 10) & (np.abs(e) < ends - 0.8), S(0.7, -0.7, e + 0.6 * (n2 - 0.5)), S(BAND + 2.6, BAND - 2.2, d + 2.6 * (n1 - 0.5) + 1.6 * (n2 - 0.5))) * S(-8.5, -7.0, d), 17).clip(0, 255).astype(np.uint8) * back; done = 0
    for b in LD.B:
        s = LD.net(b); m = near[s]
        if not m.any(): continue
        L = dict(LD.got[b]); order = [n for n, _ in LD.got[b]]; new = np.where(m, damp[s], L.get(wet, np.zeros((257, 257), np.uint8)))
        if wet not in L and len(L) > 8 and (new > 50).sum() < 200: new[:] = 0      # a block holds ten floors: a few points of a tenth on its edge lie under the strips anyway
        if wet not in L and new.any(): order.insert(order.index(still) if still in order else len(order), wet)
        if new.any() or wet in L: L[wet] = new.astype(np.uint8)
        if still in L: L[still] = np.where(m & (d[s] > -8), np.minimum(water[s], np.where(d[s] < 0, 255, L[still])), L[still]).astype(np.uint8)
        if stone in L: L[stone] = np.where(m & back[s] & (d[s] < BAND), 0, L[stone]).astype(np.uint8)
        LD.put(b, [(n, L[n]) for n in order if L[n].any()]); done += 1
    print(f'물 바닥과 젖은 모래를 다시 깐 칸 {done}')
    # ---- the strips where the wet sand ends
    gone = {i for i, n in enumerate(N) if n.startswith('island_wet_')}; see = collections.defaultdict(list); rnd = np.random.default_rng(29); put = collections.defaultdict(list); far = [f for _, f in laid]
    for ch, _ in laid:
        for p, x, z in ch:
            n = p['n']; L = [n + e for e in ('', '2', '3')] if n.endswith('곧음') else [n]; c = (int(x // 60), int(z // 60)); o = [q for u in (-1, 0, 1) for v in (-1, 0, 1) for q in see[c[0] + u, c[1] + v]]; n = min(L, key=lambda m: sum(2 - math.hypot(q[1] - x, q[2] - z) / 73 for q in o if q[0] == m) + rnd.random() * 0.1); see[c].append((n, x, z)); p = R[n]; k = f"island_wet_{n[:3]}{CODE[n[4:]]}"
            if k not in PR or PR[k].get('off', 1): im = Image.open(p['im']); shutil.copyfile(p['im'], f'{W}/q_{k}.webp'); PR[k] = dict(b=k, c='floor', s=[0, 0, 0, im.width, im.height, 0, 0], t=0, ppm=p['K'], jit=0, gr='island', im=f'q_{k}.webp', gl=1, fs='sand', off=0)
            X, Z = x - p['a'][0] / p['K'], z - p['a'][1] / p['K'] / strips.SP; put[f'{math.floor(X / 256)}_{math.floor(Z / 256)}'].append((k, X, Z))
    for k in PR: PR[k].pop('off', None) if k.startswith('island_wet_') else None
    idx = {n: i for i, n in enumerate(PR)}
    for k in WJ['blocks']:
        f = f'{W}/o_{k}.bin'
        if not os.path.exists(f): continue
        i, j = map(int, k.split('_')); O = np.fromfile(f, '<i2').reshape(-1, 3); m = np.isin(O[:, 0], list(gone)); E = [[idx[n], round((x - i * 256) * 16), round((z - j * 256) * 16)] for n, x, z in put.pop(k, [])]
        if m.any() or E: O = np.vstack([O[~m], np.array(E, '<i2').reshape(-1, 3)]); O.astype('<i2').tofile(f); WJ['blocks'][k][0] = len(O)
    print(f"젖은 띠 {sum(len(c) for c, _ in laid)}장, {len(laid)}줄, 줄에서 가장 멀어진 곳 {max(far or [0]):.1f} m, 놓을 칸이 없던 것 {sum(map(len, put.values()))}")
    # ---- the light on the bed of the shallows; none where a heap of stones lies at the edge
    shutil.copyfile(f'{ART}/해변 물결 1/얕은 물 빛무늬.webp', f'{W}/shoal.webp'); WT = WJ['water']; WT['kinds']['shoal'] = {'im': 'shoal.webp', 'pc': 1, 'a': 0.42, 'lay': [{'m': [12.5, 12.5], 'v': [0.11, 0.05], 'a': 1}, {'m': [9.1, 9.1], 'r': 31, 'v': [-0.08, 0.09], 'a': 0.5}]}; a = S(0.15, 0.9, -d) * S(5.2, 2.4, -d); kb = 0
    for c in CH:
        for n, x, z in c:
            if n.endswith('곧음2'): u, v = x + Q[n]['d'][0] / 2 - at[0], z + Q[n]['d'][1] / 2 - at[1]; s = np.s_[max(0, int(v) - 9):max(0, int(v) + 10), max(0, int(u) - 9):max(0, int(u) + 10)]; y_, x_ = np.mgrid[s]; a[s] = a[s] * (0.35 + 0.65 * S(4.5, 8, np.hypot(x_ - u, y_ - v)))
    for k in list(WT['blk']): WT['blk'][k] = [e for e in WT['blk'][k] if e[0] != 'shoal']
    for b in LD.B:
        s = LD.net(b); q = a[s][:256, :256]; jj, ii = np.nonzero(q > 0.03); f = f'wt_{b[0]}_{b[1]}_shoal.webp'
        if len(jj) < 30:
            if os.path.exists(f'{W}/{f}'): os.remove(f'{W}/{f}')
            continue
        x0, x1, z0, z1 = int(ii.min()), int(ii.max()) + 1, int(jj.min()), int(jj.max()) + 1; e = Image.new('RGBA', (x1 - x0, z1 - z0), (255, 255, 255, 0)); e.putalpha(Image.fromarray(((q[z0:z1, x0:x1] * 255).astype(int) // 6 * 6).clip(0, 255).astype(np.uint8))); e.save(f'{W}/{f}', 'WEBP', lossless=True, method=6); kb += os.path.getsize(f'{W}/{f}'); WT['blk'].setdefault(f'{b[0]}_{b[1]}', []).append(['shoal', b[0] * 256 + x0, b[1] * 256 + z0, x1 - x0, z1 - z0, f])
    print(f'얕은 물 빛무늬 자리 {kb // 1024} KB'); save(f'{W}/world.json', WJ); save(f'{W}/props.json', J)


if __name__ == '__main__': main()
