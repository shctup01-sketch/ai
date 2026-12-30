# The game's world put together out of what island.py built: the open land of the island and the market, and nothing of the land that was there before.
#   python region.py <rpg/world to write> --땅 <the built world> --일 <its work folder> --장터 <the market's own files: d g o p m props.json world.json> [--쪽 <lossless pages>]
#   python region.py <a finished rpg/world> --목록만 [--땅 <the built world>]      only what island.json says of the grounds; with --땅 the empty strip of "갈라 삶" may become narrower too
# What no block shows and no line of the page names is left out: pictures, pages, kinds. The pages are numbered again from nought, and what stands on the blocks with them.
import glob, json, math, os, re, shutil, sys
import numpy as np
from PIL import Image
import groundblock, groundplan, island, repack, village

HERE = os.path.dirname(os.path.abspath(__file__)); load, save = island.load, island.save
NAMED = re.compile(r'(zz_(mk|ic)_vend\w*|harben_scare_\w+)$')       # kinds the page asks for by name


def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def parts(P, names):
    """the kinds, and those they are made of: the pictures of a moving thing, the glow of a lamp, the sails of a mill, the other side of a tree"""
    out, todo = set(), list(names)
    while todo:
        n = todo.pop()
        if n in out or n not in P: continue
        out.add(n); p = P[n]; todo += [m for m in list(p.get('an') or []) + [p.get('lo'), (p.get('gw') or {}).get('of'), (p.get('sl') or {}).get('of'), ((p.get('sl') or {}).get('sh') or {}).get('of')] if m]
    return out


def prune(W, kept, to_):
    """W: the built world. kept: its lossless pages; those still used go to to_ under their new numbers"""
    J = load(f'{W}/props.json'); P = J['props']; N = list(P); WJ = load(f'{W}/world.json'); O = {}
    for k in WJ['blocks']:
        f = f'{W}/o_{k}.bin'
        if os.path.exists(f): O[k] = np.fromfile(f, '<i2').reshape(-1, 3)
    on = parts(P, {N[i] for a in O.values() for i in np.unique(a[:, 0])} | {n for n in N if NAMED.match(n)}); keep = [n for n in N if n in on]; to = np.full(len(N), -1, int); to[[N.index(n) for n in keep]] = range(len(keep))
    for k, a in O.items(): a = a.copy(); a[:, 0] = to[a[:, 0]]; a.astype('<i2').tofile(f'{W}/o_{k}.bin')
    pages = sorted({P[n][s][0] for n in keep for s in ('s', 'sh') if 'im' not in P[n] and P[n].get(s)}); num = {q: i for i, q in enumerate(pages)}; there = {q: f'{W}/p{q}.webp' for q in pages}
    miss = [q for q, f in there.items() if not os.path.exists(f)]
    if miss: sys.exit(f'그림 쪽이 없습니다: {miss}')
    for q in pages: os.rename(there[q], f'{W}/_p{num[q]}.webp')
    for f in glob.glob(f'{W}/p[0-9]*.webp'): os.remove(f)
    for i in num.values(): os.rename(f'{W}/_p{i}.webp', f'{W}/p{i}.webp')
    shutil.rmtree(to_, ignore_errors=True); os.makedirs(to_)
    for q, i in num.items():
        if kept and os.path.exists(f'{kept}/p{q}.png'): shutil.copy(f'{kept}/p{q}.png', f'{to_}/p{i}.png')
    for n in keep:
        for s in ('s', 'sh'):
            if 'im' not in P[n] and P[n].get(s): P[n][s][0] = num[P[n][s][0]]
    J['props'] = {n: P[n] for n in keep}; J['ph'] = [J['ph'][q] for q in pages]; J['pages'] = len(pages); J.pop('mkp0', None)
    save(f'{W}/props.json', J); print(f'종류 {len(N)} -> {len(keep)}, 그림 쪽 {len(pages)}')


def deep(W, blocks, far=1.5, faint=0.2):
    """water farther than far metres in from its visible edge is shut: at the edge the feet get wet, beyond it one would stand on the water"""
    B = [tuple(map(int, k.split('_'))) for k in blocks]; i0, j0 = min(i for i, _ in B), min(j for _, j in B); H, L = (max(j for _, j in B) - j0 + 1) * 512, (max(i for i, _ in B) - i0 + 1) * 512; D = np.zeros((H, L), np.float32); n = 0
    for q in load(f'{W}/world.json')['water']['blk'].values():
        for e in q:
            x, z, w, h = e[1:5]
            if (x // 256, z // 256) not in B: continue
            a = np.asarray(Image.open(f'{W}/{e[5]}').convert('RGBA').getchannel('A').resize((w * 2, h * 2), Image.BILINEAR), np.float32) / 255; s = np.s_[(z - j0 * 256) * 2:(z - j0 * 256 + h) * 2, (x - i0 * 256) * 2:(x - i0 * 256 + w) * 2]; D[s] = np.maximum(D[s], a[:D[s].shape[0], :D[s].shape[1]])
    D = D > faint
    for _ in range(round(far * 2)): P = np.pad(D, 1); D = P[1:-1, 1:-1] & P[2:, 1:-1] & P[:-2, 1:-1] & P[1:-1, 2:] & P[1:-1, :-2]
    for i, j in B:
        a = np.array(Image.open(f'{W}/d_{i}_{j}.png')); m = D[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512] & ((a[..., 0] & 1) == 0)
        if m.any(): a[..., 0][m] |= 1; a[..., 2][m] = 7; Image.fromarray(a).save(f'{W}/d_{i}_{j}.png', optimize=True); n += int(m.sum())
    print(f'깊은 물 위를 막음: {n / 4:.0f} m2')


def named(W):
    """every picture the world itself names must lie beside it: the list of those that do not"""
    J, WJ = load(f'{W}/props.json'), load(f'{W}/world.json'); L = {f'p{i}.webp' for i in range(J['pages'])} | {f'd_{k}.png' for k in WJ['blocks']} | {f'{a}_{t[0]}_{t[1]}.webp' for a in 'k' for t in ((WJ.get('mkt') or {}).get('gt') or {}).get('t', [])}
    def walk(o):
        if isinstance(o, dict): [walk(v) for v in o.values()]
        elif isinstance(o, list): [walk(v) for v in o]
        elif isinstance(o, str) and re.search(r'\.(webp|png|bin)$', o) and '/' not in o: L.add(o)
    walk(WJ); walk(J); return sorted(f for f in L if not os.path.exists(f'{W}/{f}'))


def close(W, blocks, home):
    """ground nobody can walk to (a clearing inside the closed wood, the far bank of a river) is closed: a monster or a teleport must not land there"""
    B = [tuple(map(int, k.split('_'))) for k in blocks]; i0, j0 = min(i for i, _ in B), min(j for _, j in B); D = np.ones(((max(j for _, j in B) - j0 + 1) * 512, (max(i for i, _ in B) - i0 + 1) * 512), bool); A = {}
    for i, j in B: A[i, j] = np.array(Image.open(f'{W}/d_{i}_{j}.png')); D[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512] = (A[i, j][..., 0] & 1) > 0
    LB = groundblock.label(~D); own = LB[int((home[1] - j0 * 256) * 2), int((home[0] - i0 * 256) * 2)]; assert own, '도착 자리가 막혀 있습니다'; go = ~D & (LB != own)
    # and what only a body thinner than a walker's gets into (0.3 m to each side: the half metres above, below, left and right are free)
    O = np.pad(~D, 1); F = O[1:-1, 1:-1] & O[2:, 1:-1] & O[:-2, 1:-1] & O[1:-1, 2:] & O[1:-1, :-2]; FB = groundblock.label(F); y, x = int((home[1] - j0 * 256) * 2), int((home[0] - i0 * 256) * 2); assert FB[y, x], '도착 자리가 좁습니다'
    M = np.pad(FB == FB[y, x], 1); near = M[1:-1, 1:-1] | M[2:, 1:-1] | M[:-2, 1:-1] | M[1:-1, 2:] | M[1:-1, :-2]; RB = groundblock.label(~D & ~go & ~near); go |= np.isin(RB, np.setdiff1d(np.unique(RB[F]), [0]))
    n = int(go.sum())
    for (i, j), a in A.items():
        m = go[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512]
        if m.any(): a[..., 0][m] |= 1; Image.fromarray(a).save(f'{W}/d_{i}_{j}.png', optimize=True)
    print(f'걸어서 못 가는 빈 땅을 닫음: {n / 4:.0f} m2, 걷는 땅 {(LB == own).sum() / 4e4:.1f} ha')


def edge(E, x, z):
    """how far each point is from the outline of the foot"""
    F = np.roll(E, -1, 0) - E; D = np.stack([x, z], 1)[:, None] - E[None]; t = np.clip((D * F).sum(2) / np.maximum((F * F).sum(1), 1e-9), 0, 1); return np.hypot(*(D - t[..., None] * F).transpose(2, 0, 1)).min(1)


def solid(W, blocks):
    """a half metre of ground whose middle lies inside the foot of a thing is shut: nobody stands in what one sees"""
    with open(f'{W}/props.json', encoding='utf8') as f: P = json.load(f)['props']
    N = list(P); A = {}; get = lambda i, j: A.setdefault((i, j), np.array(Image.open(f'{W}/d_{i}_{j}.png'))) if f'{i}_{j}' in blocks else None; n = 0; new = set()
    for k in blocks:
        i, j = map(int, k.split('_'))
        for q, a, b in np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3) if os.path.exists(f'{W}/o_{k}.bin') else ():
            p = P[N[q]]
            if not p.get('foot') or p['c'] in ('deco', 'bush', 'floor'): continue
            x, z = i * 256 + a / 16, j * 256 + b / 16
            for e in p['foot']:
                E = np.array(e, float) + [x, z]; u0, v0 = np.floor(E.min(0) * 2).astype(int); u1, v1 = np.ceil(E.max(0) * 2).astype(int); m = np.zeros((v1 - v0 + 1, u1 - u0 + 1), bool)
                for fu in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):   # somewhere in the half metre one could stand 0.15 m deep in it
                    for fv in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
                        X, Z = (np.arange(u0, u1 + 1)[None] + fu) / 2, (np.arange(v0, v1 + 1)[:, None] + fv) / 2; q_ = groundblock.inside(E, X, Z) & ~m
                        if q_.any(): r_, c_ = np.nonzero(q_); m[r_, c_] = edge(E, X[0, c_], Z[r_, 0]) > 0.145
                mu, mv = np.floor(E.mean(0) * 2).astype(int) - (u0, v0); m[mv, mu] = True   # a stem thinner than that shuts the half metre it stands in
                for r, c in np.argwhere(m):
                    g, h = (u0 + c) // 512, (v0 + r) // 512; d = get(int(g), int(h))
                    if d is not None and not d[(v0 + r) % 512, (u0 + c) % 512, 0] & 1: d[(v0 + r) % 512, (u0 + c) % 512, 0] |= 1; n += 1; new.add((int(g), int(h)))
    for x, z in ((12358.25, 12612.31),):   # sacks of the market that have no feet of their own
        d = get(int(x // 256), int(z // 256))
        if d is not None: u, v = int(x % 256 * 2), int(z % 256 * 2); d[v:v + 1, u - 1:u + 2, 0] |= 1; new.add((int(x // 256), int(z // 256)))
    for i, j in new: Image.fromarray(A[i, j]).save(f'{W}/d_{i}_{j}.png', optimize=True)
    print(f'물건 속인데 열려 있던 칸을 막음: {n}칸')


def temper(WJ, I, at):
    """who attacks first in each ground, by the game's own table ("ag": wild.js sfMild), and the round by each gate where none of them is born ("calm")"""
    MT = load(f'{HERE}/../../server/shared/gamedata.json')['MT']; g = I.get('문 둘레 쉬는 땅') or {}; WJ['calm'] = [[*at(p), g['반지름']] for p in g.get('문', [])]
    for z in WJ['zones']:
        z.pop('ag', None); k = sorted(set(z.get('m') or [])) if z['k'] == 0 else []; m = [q for q in k if MT[q]['aggro']]
        if m and len(m) < len(k): z['ag'] = {'m': m, 'o': [q for q in k if q not in m]}


def signs(W, I, blocks):
    """the signposts that name a stronger ground: each by the post that stands nearest to the place told"""
    N = list(load(f'{W}/props.json')['props']); L = [(i * 256 + a / 16, j * 256 + b / 16) for i, j in (map(int, k.split('_')) for k in blocks) if os.path.exists(f'{W}/o_{i}_{j}.bin') for q, a, b in np.fromfile(f'{W}/o_{i}_{j}.bin', '<i2').reshape(-1, 3) if re.match(r'fd_test_signpost', N[q])]; out = []
    for n, x, z in I.get('경고 표지', []):
        p = min(L, key=lambda q: math.hypot(q[0] - x, q[1] - z)); assert math.hypot(p[0] - x, p[1] - z) < 24, f'{n}: 표지가 서지 않았습니다 {p}'; out.append({'n': n, 'p': [round(p[0], 2), round(p[1], 2)]})
    return out


def take(W, I, blocks):
    """what stands where the check of the map found a gap too narrow in the finished land goes without building it again ("빼기": x, z, how its name begins). The cells it shut are opened by the sweep that follows"""
    N = list(load(f'{W}/props.json')['props']); n = 0
    for x, z, k in I.get('빼기', []):
        b = f'{math.floor(x / 256)}_{math.floor(z / 256)}'; f = f'{W}/o_{b}.bin'; O = np.fromfile(f, '<i2').reshape(-1, 3); i, j = map(int, b.split('_')); L = [(math.hypot(i * 256 + a / 16 - x, j * 256 + c / 16 - z), q) for q, (m, a, c) in enumerate(O) if N[m].startswith(k)]
        if L and min(L)[0] < 0.6: np.delete(O, min(L)[1], 0).astype('<i2').tofile(f); n += 1
        else: print('빼기: 이미 없음', x, z, k)
    print(f'좁은 틈 때문에 뺀 물건 {n}개')


def aside(W, WJ, I):
    """the strong grounds keep their monsters away from the grounds of beginners ("물림" in island.json): in that strip the cells say that none is born there (d_ red bit 1), how far one strolls from its place counted in"""
    q = I.get('물림')
    if not q: return
    nm = [z['n'] for z in WJ['zones']]; hi, lo = ([nm.index(n) + 1 for n in q[k] if n in nm] for k in ('센 땅', '여린 땅')); L = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 40]; x0, z0 = min(i for i, _ in L), min(j for _, j in L); w, h = max(i for i, _ in L) - x0 + 1, max(j for _, j in L) - z0 + 1
    D = {k: np.array(Image.open(f'{W}/d_{k[0]}_{k[1]}.png').convert('RGB')) for k in L}; G = np.zeros((h * 128, w * 128), np.uint8)      # two metres a point
    for (i, j), d in D.items(): G[(j - z0) * 128:(j - z0 + 1) * 128, (i - x0) * 128:(i - x0 + 1) * 128] = d[::4, ::4, 1]
    n = int(math.ceil((q['거리'] + q['돌아다님']) / 2)) + 1; near = groundplan.away(np.isin(G, lo), n + 1) <= n; m = 0
    for (i, j), d in D.items():
        a = np.kron(near[(j - z0) * 128:(j - z0 + 1) * 128, (i - x0) * 128:(i - x0 + 1) * 128], np.ones((4, 4), bool)) & np.isin(d[..., 1], hi) & (d[..., 0] & 3 == 0)
        if a.any(): d[a, 0] |= 2; m += int(a.sum()); Image.fromarray(d).save(f'{W}/d_{i}_{j}.png', optimize=True)
    print(f"센 땅의 몬스터를 여린 땅에서 {q['거리']} m 물림: 비운 땅 {m / 4e4:.1f} ha")


def halves(W, WJ, I):
    """one ground, two peoples ("갈라 삶" in island.json): those of the inland half and those by the water live apart, with an empty strip between. The half by the water is a zone of its own with the same name, at the end of the list; the page and the server need to know nothing of it"""
    for n, q in I.get('갈라 삶', {}).items():
        if n[:1] == '설': continue
        zs = WJ['zones']; same = [i for i, z in enumerate(zs) if z['n'] == n]
        if not same: continue
        a = same[0]; L = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 40]; x0, z0 = min(i for i, _ in L), min(j for _, j in L); w, h = max(i for i, _ in L) - x0 + 1, max(j for _, j in L) - z0 + 1
        D = {k: np.array(Image.open(f'{W}/d_{k[0]}_{k[1]}.png').convert('RGB')) for k in L}; G = np.zeros((h * 128, w * 128), np.uint8)
        for d in D.values(): d[..., 1][np.isin(d[..., 1], [i + 1 for i in same[1:]])] = a + 1      # an earlier run is taken back first
        for (i, j), d in D.items() if arg('--땅') else ():      # and its empty strip: which cells were empty before (the roads) is known by the built world (--땅)
            f = f"{arg('--땅')}/d_{i}_{j}.png"; m = d[..., 1] == a + 1
            if m.any() and os.path.exists(f): r = np.asarray(Image.open(f).convert('RGB'))[..., 0] & 2; d[..., 0] = np.where(m, d[..., 0] & 253 | r, d[..., 0]); Image.fromarray(d).save(f'{W}/d_{i}_{j}.png', optimize=True)
        for (i, j), d in D.items(): G[(j - z0) * 128:(j - z0 + 1) * 128, (i - x0) * 128:(i - x0 + 1) * 128] = d[::4, ::4, 1]
        if len(same) == 1: zs.append(None); same.append(len(zs) - 1)
        b = same[1]
        if b > 254: raise SystemExit('구역 번호가 모자랍니다')
        zs[b] = {**{k: v for k, v in zs[a].items() if k not in ('c', 'mo')}, 'm': [m for m, c in q['물가'].items() for _ in range(c)]}; zs[a]['m'] = [m for m, c in q['안쪽'].items() for _ in range(c)]; zs[a].update({'mo': q['안쪽 수']} if '안쪽 수' in q else {})
        near = groundplan.away(np.isin(G, [i + 1 for i, z in enumerate(zs) if z and z['n'] in q['이웃']]), q['띠'][1] // 2 + 2) * 2; m = [0, 0, 0]
        if q.get('길목'):      # the straight way there from the village: those of the inland half live on both sides of it down to the water
            (p, r_, w_) = q['길목']; Y, X = np.mgrid[0:near.shape[0], 0:near.shape[1]] * 2.0 + 1; X += x0 * 256; Y += z0 * 256; u, v = r_[0] - p[0], r_[1] - p[1]; t = (((X - p[0]) * u + (Y - p[1]) * v) / (u * u + v * v)).clip(0, 1.15); near = np.minimum(near, q['띠'][0] + np.hypot(X - p[0] - t * u, Y - p[1] - t * v) - w_)
        for (i, j), d in D.items():
            e = np.kron(near[(j - z0) * 128:(j - z0 + 1) * 128, (i - x0) * 128:(i - x0 + 1) * 128], np.ones((4, 4), np.float32)); on = d[..., 1] == a + 1
            if not on.any() and not (d[..., 1] == b + 1).any(): continue
            s = on & (e >= q['띠'][0]) & (e < q['띠'][1]); d[s & (d[..., 0] & 1 == 0), 0] |= 2; far = on & (e >= sum(q['띠']) / 2); d[far, 1] = b + 1; m = [m[0] + int((on & (e < q['띠'][0])).sum()), m[1] + int(s.sum()), m[2] + int((on & (e >= q['띠'][1])).sum())]; Image.fromarray(d).save(f'{W}/d_{i}_{j}.png', optimize=True)
        print(f"{n} 갈라 삶: 안쪽 {m[0] / 4e4:.1f} ha, 사이 {m[1] / 4e4:.1f} ha, 물가 {m[2] / 4e4:.1f} ha")


def orphans(W):
    """files nothing in the world names any more"""
    gt = {f'k_{t[0]}_{t[1]}.webp' for t in ((load(f'{W}/world.json').get('mkt') or {}).get('gt') or {}).get('t', [])}      # the floor of the market, laid by the page itself
    J = open(f'{W}/props.json', encoding='utf8').read(); T = open(f'{W}/world.json', encoding='utf8').read(); B = set(load(f'{W}/world.json')['blocks']); out = []
    for f in sorted(os.listdir(W)):
        m = re.match(r'(?:[a-z]+)_(-?\d+_-?\d+)(?:_\w+)?\.(?:webp|png|bin)$', f)
        if f in ('props.json', 'world.json', 'map.webp') or f in gt or re.match(r'p\d+\.webp$', f) or f.startswith('m_') or f'"{f}"' in J or f'"{f}"' in T or f'"{f.rsplit(".", 1)[0]}"' in T: continue
        if m and m[1] in B and not f.startswith('q_'): continue
        out.append(f)
    return out


def lists(W):
    """only what island.json says of the grounds: who lives there, the levels, the first attackers, the signs, the light of the market. No picture and no cell is touched"""
    I = load(f'{HERE}/island/island.json'); WJ = load(f'{W}/world.json'); H = load(island.PLAN); t = next(q for q in WJ['towns'] if q['n'] == H['이름']); c = t['p']; G = {g['이름']: g for g in I['사냥터']}
    island.check(I, WJ); WJ['zones'] = [island.ground(G[z['n']], z.get('light'), z.get('c')) if z['n'] in G and z['k'] == 0 else z for z in WJ['zones']]
    finish(W, WJ, I, lambda p: [round(c[0] + p[0], 2), round(c[1] + p[1], 2)], list(WJ['blocks'])); aside(W, WJ, I); halves(W, WJ, I); save(f'{W}/world.json', WJ); print('사는 몬스터', len({m for z in WJ['zones'] for m in z.get('m') or []}), '가지, 표지', len(WJ['signs']))


def finish(W, WJ, I, at, blocks):
    for z in WJ['zones']: z.update({k: v for k, v in I.get('시장 빛', {}).items() if z['n'] == WJ['mkt']['n']})
    [WJ['mt'][m].update(tint=v) for m, v in I.get('몬스터 빛깔', {}).items()]; temper(WJ, I, at); WJ['signs'] = signs(W, I, blocks)


def main():
    if '--목록만' in sys.argv: return lists(os.path.abspath(sys.argv[1]))
    W, S, work, M = os.path.abspath(sys.argv[1]), arg('--땅'), arg('--일'), arg('--장터'); T = os.path.abspath(work) + '/지역'; shutil.rmtree(T, ignore_errors=True); shutil.copytree(S, T); H = load(island.PLAN); I = load(f'{HERE}/island/island.json')
    for f in os.listdir(M):
        if f not in ('props.json', 'world.json') and (not os.path.exists(f'{T}/{f}') or re.match(r'[od]_4[89]_4[89]\.', f)): shutil.copy(f'{M}/{f}', T)
    WJ = load(f'{T}/world.json'); V = load(f'{work}/마을 자리.json'); t = next(q for q in WJ['towns'] if q['n'] == H['이름']); c = t['p']; at = lambda p: [round(c[0] + p[0], 2), round(c[1] + p[1], 2)]
    mk = WJ['mkt']; own = {f'{i}_{j}' for i in range(mk['x0'] // 256, (mk['x0'] + mk['w']) // 256) for j in range(mk['z0'] // 256, (mk['z0'] + mk['w']) // 256)}
    new = [k for k, v in WJ['blocks'].items() if len(v) > 2 and v[2].get('gr') == 'island']; WJ['blocks'] = {k: v for k, v in WJ['blocks'].items() if k in own or k in new}
    for k in ('was', 'old', 'spawn', 'entrances'): WJ.pop(k, None)
    WJ['water']['blk'] = {k: v for k, v in WJ['water']['blk'].items() if k in WJ['blocks']}
    t.pop('old', None); t.update(scare=[[*at(p[:2]), 'abc'['가나다'.index(p[2])]] for p in V['허수아비']], duel=[at(p) for p in V['대련장']])
    WJ.update(mapv=1, bosses=[], region=I['여는 땅']['지역'][0])
    finish(T, WJ, I, at, new); live = {m for z in WJ['zones'] for m in z.get('m') or []}; print('사는 몬스터', len(live), '가지'); save(f'{T}/world.json', WJ)
    q = [tuple(map(int, k.split('_'))) for k in new]; mid = [128 * (min(v) + max(v) + 1) for v in zip(*q)]; take(T, I, new); village.sweep(T, mid, 128 * max(max(v) - min(v) + 1 for v in zip(*q)) + 16); solid(T, list(WJ['blocks'])); deep(T, new); close(T, new, t.get('s') or t.get('a') or c); aside(T, WJ, I); prune(T, arg('--쪽'), T + ' 쪽'); repack.repack(T, 0, list(WJ['blocks']), T + ' 쪽'); gone = orphans(T); [os.remove(f'{T}/{f}') for f in gone]; print('쓰지 않아 뺀 파일', len(gone), gone[:6])
    miss = named(T); assert not miss, f'없는 그림을 가리킵니다: {miss[:9]}'
    os.makedirs(W, exist_ok=True); keep = set(os.listdir(T)); old = [f for f in os.listdir(W) if f not in keep]
    for f in old: os.remove(f'{W}/{f}')
    for f in keep: shutil.copy(f'{T}/{f}', W)
    print(f'{W}: 파일 {len(keep)}개, {sum(os.path.getsize(f"{W}/{f}") for f in keep) / 1e6:.0f} MB, 없앤 옛 파일 {len(old)}개')


if __name__ == '__main__': main()
