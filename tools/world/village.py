# The village of Harben alone, on empty ground of its own (before the island is there): the same village as on the island, moved z metres south,
# with a wood all round it that nobody walks through and four roads that end in it. GROUND.md, "마을만 따로".
#   python village.py <work folder> --world <rpg/world> --띠 <the bundles> --창 <window.pkl: what island.py gave its window()> [--칸 -1,-2,1,0] [--z 10240]
# To move it back onto the island, take z off its blocks and its data again: nothing else is different within the wall.
import json, math, os, pickle, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import groundblock, groundplan, island, oldfield, repack

HERE = os.path.dirname(os.path.abspath(__file__)); OPEN, WAVE = 26, 14      # metres of open ground outside the wall, and how much that wavers
load = island.load; save = island.save


def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def alone(a, H, wall):
    """what the island's window is given, with everything taken away that is not the village: water, cliffs, camps, other roads. Outside the wall a strip of grass, then wood"""
    K, ART, out, W, sh, RD, CL, CD, VI, rock, water, pool, reg, RN, roads, clear, taken, town, sea, spots = a; at = K['자리']; c = VI['c']; h, w = rock.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += at[0] - c[0]; y += at[1] - c[1]; s = np.s_[max(0, int(c[1] - at[1]) - 460):int(c[1] - at[1]) + 460, max(0, int(c[0] - at[0]) - 460):int(c[0] - at[0]) + 460]
    im = Image.new('L', (s[1].stop - s[1].start, s[0].stop - s[0].start)); q = [(p[0] + c[0] - at[0] - s[1].start, p[1] + c[1] - at[1] - s[0].start) for p in wall]; ImageDraw.Draw(im).polygon(q, fill=1); inside = np.asarray(im) > 0
    n = groundplan.noise(*inside.shape, 23, 91, 3, (0, 0)); off = groundplan.away(inside, OPEN + WAVE + 4); ends = H['길 끝']; free = off < OPEN + WAVE * 2 * (n - 0.5)
    here = (at[0] + s[1].start - c[0], at[1] + s[0].start - c[1])
    for q in ends.values(): free |= groundplan.dist(*inside.shape, here, q, far=16) + 5 * (n - 0.5) < 6.5
    rock[:] = True; rock[s] = ~free; town = town.copy(); town[:] = False; town[s] = inside; reg[:] = reg[int(c[1] - at[1]), int(c[0] - at[0])]
    for m in (water, pool, sea): m[:] = False
    taken[:] = False; taken[s] = inside; G = K['밑그림']
    V = [r for r in VI['roads'] if all(math.hypot(p[0] - c[0], p[1] - c[1]) < 155 for p in r['점']) and '에서' not in r and '까지' not in r]
    E = [{'점': [[p[0] + c[0], p[1] + c[1]] for p in q], '폭': 7} for q in ends.values()]
    VI['roads'] = V + E; G['길'] = [dict(r) for r in VI['roads']]; G['건널 곳'] = []; clear = [o for o in clear if math.hypot(o['x'] - c[0], o['z'] - c[1]) < 150]; G['빈터'] = clear
    sh = {**sh, 'pieces': []}; line = [np.array(r['점']) for r in VI['roads']]; last = [E_['점'][-1] for E_ in E]
    def on(p):                               # a piece of road that lies along a road that is still there, and not past its end
        for L in line:
            for a_, b_ in zip(L, L[1:]):
                d = b_ - a_; t = np.clip((np.array(p) - a_) @ d / max(1e-6, d @ d), 0, 1)
                if np.hypot(*(np.array(p) - a_ - t * d)) < 6: return True
        return False
    RD = {**RD, 'pieces': [p for p in RD['pieces'] if on(p[6]) and min(math.dist(p[6], q) for q in last) > 2], 'free': [], 'part': [p for p in RD['part'] if math.hypot(p[0] - c[0], p[1] - c[1]) < 150]}
    island.CAMP = (9e6, 9e6); island.homes.FADE = [(*p, 2) for p in last]      # the ruts thin out where the wood takes the road
    for n_, m in (('물', water), ('얕은 물', pool), ('벼랑', rock)): Image.fromarray((m * 255).astype(np.uint8)).save(f'{out}/자리_{n_}.png')
    Image.fromarray(np.ones(rock.shape, np.uint8)).save(f'{out}/자리_구역.png'); K['구역'] = [{'n': H['이름'], 'k': 1, 'lv': 0, 't': 1, 'th': 'meadow', 'light': {'night': 1.25, 'cast': [0.5, -0.65, 0.35]}, 'c': [round(c[0]), round(c[1])]}]
    K['서는 자리'] = [VI['s']]
    return [K, ART, out, W, sh, RD, [], CD, VI, rock, water, pool, reg, RN, V, clear, taken, town, sea, []]


def south(K, z):                             # all of it z metres further south
    m = lambda p: [p[0], round(p[1] + z, 3)]; G = K['밑그림']; K['자리'] = m(K['자리']); K['서는 자리'] = m(K['서는 자리'])
    for r in G['길'] + G['건널 곳']: r['점'] = [m(p) for p in r['점']]
    for o in G['빈터'] + K['조각']: o['z'] = round(o['z'] + z, 3)
    for o in G['벼랑']: o['점'] = [m(p) for p in o['점']]; o['윗줄'] = [m(p) for p in o['윗줄']]
    for o in K['그림 없이 막는 자리']: o['막는자리'] = [m(p) for p in o['막는자리']]
    K['놓는 것'] = [[n, x, round(y + z, 3)] for n, x, y in K['놓는 것']]; K['구역'][0]['c'][1] += z


def old_land(W, H, c, z):
    """the land before the island, made ready: the town that stood there is gone and its ground is a hunting ground with the monsters it had (their places move from town.json to world.json),
    and four ways lead from there to the new one. Its zone keeps its number and gets another name, so no block is written again"""
    WJ = load(f'{W}/world.json'); O = H['옛 땅']; Z = next((v for v in WJ['zones'] if v['n'] == H['이름']), None)
    if 'old' not in WJ or not Z: sys.exit('이 땅에는 옛 마을이 없습니다 (world.json에 old가 없음)')
    Z.update(n=O['이름'], k=0, lv=O['레벨'][0], hi=O['레벨'][1]); S = load(os.path.join(HERE, '../../rpg/town/town.json'))['spawn']; WJ['was'] = {'n': H['이름'], 'rect': WJ.pop('old')['rect']}
    WJ['spawn'] = {k: S[k] for k in ('young', 'grey', 'wolves', 'coast', 'hills', 'mill', 'boss')}; WJ['mapv'] = WJ.get('mapv', 0) + 1; T = next(t for t in WJ['towns'] if t['n'] == H['이름']); T.pop('old', None); T['at'] = O['지도 위 자리']
    for g, r in O['길'].items():
        q = [(p[0] + c[0], p[1] + c[1] + z) for p in H['길 끝'][g]]; e, b = q[-1], q[-2]; k = 14 / math.dist(e, b); at = lambda p: [round(p[0], 1), round(p[1], 1)]
        if not any(v['n'] == r['곳'] and v['k'] == 0 for v in WJ['zones']): sys.exit(f"{r['곳']}: 그런 사냥터가 없습니다")
        WJ['portals'] += [{'p': at(e), 'r': 6.5, 'to': r['서는 곳'], 'n': r['곳'], 's': 1}, {'p': r['문'], 'r': 3.5, 'to': at((e[0] + (b[0] - e[0]) * k, e[1] + (b[1] - e[1]) * k)), 'n': H['이름'], 's': 1}]
    save(f'{W}/world.json', WJ); S = WJ['spawn']
    oldfield.grow(W, {'zone': O['이름'], 'meadow': O['풀 본'], 'ruins': O['폐허']}, [(*r['문'], 6) for r in O['길'].values()] + [(*r['서는 곳'], 4) for r in O['길'].values()] + [(*p, 2.5) for k in S if k != 'boss' for p in S[k]] + [(*S['boss'], 9)])


def old_map(W):
    """the old town leaves the picture of the world: its place is painted again from the ground of its blocks, toned like the picture round it, as tools/world/worldmap.py paints the rest"""
    WJ = load(f'{W}/world.json'); M = WJ['map']; r = WJ['was']['rect']; f = f'{W}/map.webp'; im = Image.open(f).convert('RGB'); kx, kz = im.width / M['w'], im.height / M['h']; C = math.sqrt(0.5)
    px = lambda x, z: ((x - M['x']) * kx, (z - M['z']) * kz); q = [px((X - Z) * C, (X + Z) * C) for X, Z in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]; lay = im.copy()
    for j in range(-2, 2):
        for i in range(-2, 2):
            if f'{i}_{j}' not in WJ['blocks']: continue
            (x0, y0), (x1, y1) = px(i * 256, j * 256), px(i * 256 + 256, j * 256 + 256); x0, y0, x1, y1 = round(x0), round(y0), round(x1), round(y1); g = Image.open(f'{W}/g_{i}_{j}.webp').convert('RGB').resize((x1 - x0, y1 - y0), Image.LANCZOS)
            wall = Image.fromarray(((np.asarray(Image.open(f'{W}/d_{i}_{j}.png'))[..., 0] & 1) * 255).astype(np.uint8)).resize(g.size, Image.BOX); a = np.asarray(g, np.float32) * (1 - 0.16 * np.asarray(wall, np.float32)[..., None] / 255)
            lay.paste(Image.fromarray(np.clip((a - 128) * 1.06 + 131, 0, 255).astype(np.uint8)), (x0, y0))
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).polygon(q, fill=255); m = m.filter(ImageFilter.GaussianBlur(2.5)); Image.composite(lay, im, m).save(f, 'WEBP', quality=84, method=6)


def sweep(W, c, R=190):
    """small closed places round the village where nothing stands to be seen (a seam between two woods, a bush that found no room) are opened again; the inside of a wood stays closed"""
    P = load(f'{W}/props.json')['props']; N = list(P); full = island.homes.Ground(R); i0, j0, i1, j1 = [math.floor(v / 256) for v in (c[0] - R, c[1] - R, c[0] + R, c[1] + R)]; B = {k: v for k, v in load(f'{W}/world.json')['blocks'].items()}
    x0, z0 = i0 * 256, j0 * 256; D = np.ones(((j1 - j0 + 1) * 512, (i1 - i0 + 1) * 512), bool); L = {}
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            if f'{i}_{j}' not in B: continue
            L[i, j] = np.array(Image.open(f'{W}/d_{i}_{j}.png')); y, x = (j - j0) * 512, (i - i0) * 512; D[y:y + 512, x:x + 512] = (L[i, j][..., 0] & 1) > 0
            for n, a, b in np.fromfile(f'{W}/o_{i}_{j}.bin', '<i2').reshape(-1, 3):
                a, b = i * 256 + a / 16 - c[0], j * 256 + b / 16 - c[1]; p = P[N[n]]
                if p.get('foot') and p['c'] not in ('deco', 'bush', 'floor') and max(abs(a), abs(b)) < R - 8: [full.put(q, a, b) for q in p['foot'] if len(q) > 2]
    near = groundplan.away(full.a, 6) < 5; h, w = D.shape; y, x = np.nonzero(D); u, v = ((x / 2 + x0 + 0.25 - c[0] + R) * 4).astype(int), ((y / 2 + z0 + 0.25 - c[1] + R) * 4).astype(int); ok = (u >= 40) & (v >= 40) & (u < R * 8 - 40) & (v < R * 8 - 40)
    bare = np.zeros_like(D); bare[y[ok], x[ok]] = ~near[v[ok], u[ok]]; LB = groundblock.label(bare); size = np.bincount(LB.ravel()); O = np.pad(~D, 1); side = O[2:, 1:-1] | O[:-2, 1:-1] | O[1:-1, 2:] | O[1:-1, :-2]
    out = set(np.unique(LB[side & bare])) - {0}; go = np.isin(LB, [k for k in out if size[k] < 140]); n = 0
    for (i, j), a in L.items():
        y, x = (j - j0) * 512, (i - i0) * 512; m = go[y:y + 512, x:x + 512]
        if m.any(): a[..., 0][m] &= 254; Image.fromarray(a).save(f'{W}/d_{i}_{j}.png', optimize=True); n += int(m.sum())
    print(f'아무것도 안 보이는데 막혀 있던 자리를 엶: {n / 4:.0f} m2')


def main():
    out, W, ART, z = os.path.abspath(sys.argv[1]), os.path.abspath(arg('--world')), arg('--띠'), int(arg('--z', 10240)); os.makedirs(out, exist_ok=True); H = load(island.PLAN)
    with open(arg('--창'), 'rb') as f: a, _ = pickle.load(f)
    if '--칸' not in sys.argv: sys.argv += ['--칸', '-1,-2,1,0']
    a = list(a); a[1], a[2], a[3] = ART, out, W; K, VI = a[0], a[8]; c = VI['c']; VI['trees'] = [[c[0] + p, c[1] + q] for p, q in H['큰나무']]
    names = {'상인': 'merchant', '시장 안내인': 'mkguide', '순간이동사': 'teleporter', '대장장이': 'smith', '세리아': 'seria', '재단사': 'tailor', '보석상': 'jeweler'}
    VI['npcs'] = [[names[n], round(c[0] + p[0], 1), round(c[1] + p[1], 1)] for n, L in H['사람'].items() for p in L]
    import glob; wall = [(o['x'], o['z']) for o in load(max(glob.glob(f'{ART}/하르벤 담과 문 *')) + '/담 자료.json')['하르벤 담']]; wall.sort(key=lambda p: math.atan2(p[1], p[0]))
    first = load(f'{W}/props.json')['pages']; repack.keep(f'{out}/쪽', W)
    a = alone(a, H, wall); island.window(*a); south(K, z)
    save(f'{out}/땅 자료.json', K); src = arg('--바닥')
    for f in K['바닥'].values():
        if os.path.normpath(src) != os.path.normpath(out): shutil.copy(os.path.join(src, f['그림']), out)
    old_land(W, H, c, z)
    r = subprocess.run([sys.executable, '-B', os.path.join(HERE, 'ground.py'), f'{out}/땅 자료.json', '--world', W]).returncode
    if r and not any(len(v) > 2 and v[2].get('gr') == K['이름표'] for v in load(f'{W}/world.json')['blocks'].values()): sys.exit(r)      # 1 also when it only has something to tell (the statue stands where the great roads meet)
    # ---- the village's own data: where one stands, who trades, the straw men and the corners of the duelling ground
    P = json.load(open(f'{out}/마을 자리.json', encoding='utf8')); WJ = load(f'{W}/world.json'); T = next(t for t in WJ['towns'] if t['n'] == H['이름']); at = lambda p: [round(c[0] + p[0], 2), round(c[1] + p[1] + z, 2)]; T.pop('old', None); M = WJ['mkt']
    for q in WJ['portals']:                 # the market's way home leads to where one arrives
        if M['x0'] <= q['p'][0] < M['x0'] + M.get('w', 256) and M['z0'] <= q['p'][1] < M['z0'] + M.get('w', 256): q['to'], q['n'] = [VI['a'][0], round(VI['a'][1] + z, 2)], H['이름']
    for o in WJ['towns']:                   # one kind of trader everywhere: the pedlar of the other villages is the merchant now, at the same place
        for q in o['npcs']: q[0] = 'merchant' if q[0] == 'peddler' else q[0]
    T.update(p=at([0, 0]), s=[VI['s'][0], round(VI['s'][1] + z, 2)], a=[VI['a'][0], round(VI['a'][1] + z, 2)], npcs=[[n, x, round(y + z, 1)] for n, x, y in VI['npcs']], scare=[[*at(p[:2]), 'abc'['가나다'.index(p[2])]] for p in P['허수아비']], duel=[at(p) for p in P['대련장']])
    save(f'{W}/world.json', WJ); sweep(W, at([0, 0])); old_map(W); repack.repack(W, first, [k for k, v in WJ['blocks'].items() if int(k.split('_')[1]) * 256 > z - 1024 and abs(int(k.split('_')[0])) < 8 and int(k.split('_')[1]) * 256 < z + 1024], f'{out}/쪽'); print('마을 자료:', {k: T[k] for k in ('p', 's', 'a', 'duel')}, '허수아비', len(T['scare']))


if __name__ == '__main__': main()
