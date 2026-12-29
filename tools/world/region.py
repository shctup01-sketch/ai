# The game's world put together out of what island.py built: the open land of the island and the market, and nothing of the land that was there before.
#   python region.py <rpg/world to write> --땅 <the built world> --일 <its work folder> --장터 <the market's own files: d g o p m props.json world.json> [--쪽 <lossless pages>]
# What no block shows and no line of the page names is left out: pictures, pages, kinds. The pages are numbered again from nought, and what stands on the blocks with them.
import glob, json, math, os, re, shutil, sys
import numpy as np
from PIL import Image
import groundblock, island, repack, village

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


def close(W, blocks, home):
    """ground nobody can walk to (a clearing inside the closed wood, the far bank of a river) is closed: a monster or a teleport must not land there"""
    B = [tuple(map(int, k.split('_'))) for k in blocks]; i0, j0 = min(i for i, _ in B), min(j for _, j in B); D = np.ones(((max(j for _, j in B) - j0 + 1) * 512, (max(i for i, _ in B) - i0 + 1) * 512), bool); A = {}
    for i, j in B: A[i, j] = np.array(Image.open(f'{W}/d_{i}_{j}.png')); D[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512] = (A[i, j][..., 0] & 1) > 0
    LB = groundblock.label(~D); own = LB[int((home[1] - j0 * 256) * 2), int((home[0] - i0 * 256) * 2)]; assert own, '도착 자리가 막혀 있습니다'; go = ~D & (LB != own); n = int(go.sum())
    for (i, j), a in A.items():
        m = go[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512]
        if m.any(): a[..., 0][m] |= 1; Image.fromarray(a).save(f'{W}/d_{i}_{j}.png', optimize=True)
    print(f'걸어서 못 가는 빈 땅을 닫음: {n / 4:.0f} m2, 걷는 땅 {(LB == own).sum() / 4e4:.1f} ha')


def orphans(W):
    """files nothing in the world names any more"""
    J = open(f'{W}/props.json', encoding='utf8').read(); T = open(f'{W}/world.json', encoding='utf8').read(); B = set(load(f'{W}/world.json')['blocks']); out = []
    for f in sorted(os.listdir(W)):
        m = re.match(r'(?:[a-z]+)_(-?\d+_-?\d+)(?:_\w+)?\.(?:webp|png|bin)$', f)
        if f in ('props.json', 'world.json', 'map.webp') or re.match(r'p\d+\.webp$', f) or f.startswith('m_') or f'"{f}"' in J or f'"{f}"' in T or f'"{f.rsplit(".", 1)[0]}"' in T: continue
        if m and m[1] in B and not f.startswith('q_'): continue
        out.append(f)
    return out


def main():
    W, S, work, M = os.path.abspath(sys.argv[1]), arg('--땅'), arg('--일'), arg('--장터'); T = os.path.abspath(work) + '/지역'; shutil.rmtree(T, ignore_errors=True); shutil.copytree(S, T); H = load(island.PLAN); I = load(f'{HERE}/island/island.json')
    for f in os.listdir(M):
        if f not in ('props.json', 'world.json') and not os.path.exists(f'{T}/{f}'): shutil.copy(f'{M}/{f}', T)
    WJ = load(f'{T}/world.json'); V = load(f'{work}/마을 자리.json'); t = next(q for q in WJ['towns'] if q['n'] == H['이름']); c = t['p']; at = lambda p: [round(c[0] + p[0], 2), round(c[1] + p[1], 2)]
    mk = WJ['mkt']; own = {f'{i}_{j}' for i in range(mk['x0'] // 256, (mk['x0'] + mk['w']) // 256) for j in range(mk['z0'] // 256, (mk['z0'] + mk['w']) // 256)}
    new = [k for k, v in WJ['blocks'].items() if len(v) > 2 and v[2].get('gr') == 'island']; WJ['blocks'] = {k: v for k, v in WJ['blocks'].items() if k in own or k in new}
    for k in ('was', 'old', 'spawn', 'entrances'): WJ.pop(k, None)
    t.pop('old', None); t.update(scare=[[*at(p[:2]), 'abc'['가나다'.index(p[2])]] for p in V['허수아비']], duel=[at(p) for p in V['대련장']])
    WJ.update(mapv=1, bosses=[], region=I['여는 땅']['지역'][0])
    live = {m for z in WJ['zones'] for m in z.get('m') or []}; print('사는 몬스터', len(live), '가지'); save(f'{T}/world.json', WJ)
    q = [tuple(map(int, k.split('_'))) for k in new]; mid = [128 * (min(v) + max(v) + 1) for v in zip(*q)]; village.sweep(T, mid, 128 * max(max(v) - min(v) + 1 for v in zip(*q)) + 16); close(T, new, t.get('s') or t.get('a') or c); prune(T, arg('--쪽'), T + ' 쪽'); repack.repack(T, 0, list(WJ['blocks']), T + ' 쪽'); gone = orphans(T); [os.remove(f'{T}/{f}') for f in gone]; print('쓰지 않아 뺀 파일', len(gone), gone[:6])
    os.makedirs(W, exist_ok=True); keep = set(os.listdir(T)); old = [f for f in os.listdir(W) if f not in keep]
    for f in old: os.remove(f'{W}/{f}')
    for f in keep: shutil.copy(f'{T}/{f}', W)
    print(f'{W}: 파일 {len(keep)}개, {sum(os.path.getsize(f"{W}/{f}") for f in keep) / 1e6:.0f} MB, 없앤 옛 파일 {len(old)}개')


if __name__ == '__main__': main()
