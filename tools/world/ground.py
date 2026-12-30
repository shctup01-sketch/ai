# The wide ground of a region (GROUND.md): baked floors that repeat, a small map of how much of each lies where, and pieces of ground laid on it -> blocks of the game's world.
#   python tools/world/ground.py <땅 자료.json> [--world rpg/world]      a rerun replaces what this region wrote before
# The map is cut into the game's 256 m blocks here, each with the points of its edge shared with the next: the floors meet without a seam.
import shutil, json, math, os, re, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
import groundblock, groundplan

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(sys.argv[sys.argv.index('--world') + 1] if '--world' in sys.argv else os.path.join(HERE, '../../rpg/world'))
B, SP = 256, math.sin(0.5)                   # a block; the slant every picture is made at (the page: PITCH)


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def save(f, j):
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(j, h, ensure_ascii=False, separators=(',', ':'))


def wet(C, G, w, h, at):                      # how much water lies on every metre
    if '물 바닥' not in C: return None
    a = np.zeros((h, w))
    if '보이는 물' in G['지형 그림']: return G['지형 그림']['보이는 물']      # drawn as thick as it is meant to be seen
    for n in ('물', '얕은 물'):
        if n in G['지형 그림']: a = np.maximum(a, G['지형 그림'][n])
    for o in G.get('물', []):
        if o.get('닫힘', 1): a = np.maximum(a, groundplan.S(0.8, -0.8, groundplan.dist(h, w, at, o['점'], 1)))
    return a


def feet(p, x, z, f):                        # a thing of the game: its foot as tools/mapcheck takes it
    P = p.get('foot') or ([p['poly']] if p.get('poly') else [[[math.cos(t) * p['rad'] * (0.72 if p['c'] == 'tree' else 1), math.sin(t) * p['rad'] * (0.72 if p['c'] == 'tree' else 1)] for t in np.arange(8) * math.pi / 4]] if p.get('rad') else [])
    return [[[x + u * f, z + v * f] for u, v in q] for q in P]


def size_of(p, a, b, bi, bj):                # every wild thing has its own size from where it stands (the page: wBuild)
    j = p.get('jit', 0.36 if p['c'] in ('tree', 'bush') else 0.42 if re.match('stone|boulder|outcrop|pebbles|tuft|tall|fern|reed|flowers|shroom|stump|log|lily|thorns|basalt|snowdrift|bones', p['b']) else 0)
    if not j: return 1
    M = 0xffffffff; h = ((a + bi * 4099) * 73856093 ^ (b + bj * 4099) * 19349663) & M; h = (h ^ h >> 15) * 0x2c1b3c6d & M; h ^= h >> 12; return 1 - j * 0.42 + h % 1000 / 1000 * j


def cells(C, w, h, at, PR):                  # what is shut (groundblock.py)
    G = C.get('밑그림', {}); s = groundblock.Cells(w, h, at); s.found = []; kind = {'벼랑': groundblock.ROCK, '깊은 물': groundblock.WATER, **C.get('지형', {})}
    for n, m in (('벼랑', groundblock.ROCK), ('물', groundblock.WATER)):
        if n in G.get('지형 그림', {}): s.picture(G['지형 그림'][n], m)
    for o in G.get('물', []):
        if o.get('닫힘', 1): s.water(o)
    for o in G.get('벼랑', []):
        if '높이' in o: s.cliff(o)
    s.road = np.zeros_like(s.shut)            # the trodden middle of a road: nothing lives on it (the game: red, bit 1)
    for o in G.get('길', []): '빈길' in o or s.pave(o)      # 빈길: trodden ground, no road: things live on it
    for q in C.get('그림 없이 막는 자리', []): s.poly(q['막는자리'], kind.get(q['이름'], 0))
    for o in G.get('건널 곳', []): s.open(o)
    for p in C.get('조각', []):
        for q in ([p['막는자리']] if p.get('막는자리') and not isinstance(p['막는자리'][0][0], list) else p.get('막는자리', [])): s.poly(q, groundblock.ROCK)
    for n, x, z in C.get('놓는 것', []):
        p = PR[n]
        if p['c'] in ('floor', 'deco', 'bush'): continue
        bi, bj = math.floor(x / B), math.floor(z / B); f = size_of(p, round((x - bi * B) * 16), round((z - bj * B) * 16), bi, bj)
        for q in feet(p, x, z, f): s.poly(q)
    s.found += groundblock.check(s, G); go = C.get('서는 자리') or (C['구역'].get('c') if isinstance(C.get('구역'), dict) else None)
    if go:
        _, lost, side = s.close(go)
        for on, name, t in ((lost, '갇힌 땅', '걸어서 못 가는 {} m2를 막았습니다'), (side, '옆 지역에서만 가는 땅', '{} m2는 열어 두었습니다. 옆 지역에서도 못 가는지는 tools/mapcheck가 봅니다')):
            L = groundblock.label(on); n, i, c = np.unique(L, return_index=True, return_counts=True)
            for v, k, a in sorted(zip(n, i, c), key=lambda q: -q[2]):
                if v and a >= 40: s.found.append((name, float(k % L.shape[1] / 2 + at[0]), float(k // L.shape[1] / 2 + at[1]), t.format(round(a / 4))))
    return s


def main():
    cf = sys.argv[1]; C = load(cf); src = os.path.dirname(os.path.abspath(cf)); ID = C['이름표']; WJ = load(os.path.join(W, 'world.json')); PJ = load(os.path.join(W, 'props.json')); bad = []
    # ---- floors: a file once, shared by every region that names it
    FL = WJ.setdefault('floors', []); num = {}
    for n, f in C['바닥'].items():
        im = Image.open(os.path.join(src, f['그림'])).convert('RGB'); m = f.get('m', [25, 25]); a = np.asarray(im, float)
        if abs(im.width / m[0] - im.height / m[1] / SP) > 0.2: bad.append(f'{n}: 그림의 가로세로가 {m[0]} x {m[1]} m와 맞지 않습니다')
        for ax, w in ((1, '좌우'), (0, '위아래')):        # does it repeat? the step over the edge beside the steps inside it
            q = a if ax else a.transpose(1, 0, 2); e, i = np.abs(q[:, 0] - q[:, -1]).mean(), np.abs(q[:, 1:] - q[:, :-1]).mean()
            if e > i * 1.6 + 1: bad.append(f'{n}: {w}가 이어지지 않습니다 (이음새 {e:.1f}, 안쪽 {i:.1f})')
        to = f'f_{f["파일"]}.webp'; k = next((k for k, o in enumerate(FL) if o['im'] == to and o.get('o') == f.get('밀기')), None); e = dict(im=to, m=m, c=[int(v) for v in a.mean((0, 1)).round()], **({'o': f['밀기']} if '밀기' in f else {}), **({'v': 1} if f.get('비침') else {}), **({'foot': f['재질']} if '재질' in f else {}))
        if k is None: k = len(FL); FL.append(e)
        else: FL[k] = e
        num[n] = k; s = os.path.join(src, f['그림'])
        if s.endswith('.webp'): open(os.path.join(W, to), 'wb').write(open(s, 'rb').read())
        else: im.save(os.path.join(W, to), quality=86, method=6)
    # ---- the map: a point a metre; its first point lies at "자리". Drawn by hand ("섞는 자료") or told from what lies there ("밑그림")
    x0, z0 = C['자리']; ord_ = C['차례']; tint = None
    if '밑그림' in C:
        G = C['밑그림']; w_, h_ = G['크기']; G['지형 그림'] = {n: np.asarray(Image.open(os.path.join(src, f)).convert('L'), float) / 255 for n, f in G.get('지형 그림', {}).items()}
        for n, q in G['지형 그림'].items():
            if q.shape != (h_ + 1, w_ + 1): sys.exit(f'{n} 그림은 {w_ + 1} x {h_ + 1}점이어야 합니다')
        v, tint = groundplan.plan(G, w_ + 1, h_ + 1, (x0, z0)); tint = tint if '숲 그늘' not in G else tint * (1 - 0.55 * np.asarray(Image.open(os.path.join(src, G['숲 그늘'])).convert('L'), np.float32) / 255)[..., None]; lake = wet(C, G, w_ + 1, h_ + 1, (x0, z0))
        v = v * (len(ord_) - 1) / 3            # (the plan speaks of four)
        if lake is not None and len(ord_) > 3 and '덧바닥' not in C:                  # a block holds four floors. Where there is water it is the fourth, and the barest is left out: the ground wears no further than the next one there, and up to that as it nears such a block
            cap = np.full(v.shape, 9.0, np.float32)
            for bj in range(z0 // B, (z0 + h_ - 1) // B + 1):
                for bi in range(x0 // B, (x0 + w_ - 1) // B + 1):
                    X, Z = bi * B - x0, bj * B - z0
                    if lake[max(0, Z):Z + 257, max(0, X):X + 257].any():
                        q = np.s_[max(0, Z - 20):Z + B + 21, max(0, X - 20):X + B + 21]; c = cap[q]; y, x = np.mgrid[0:c.shape[0], 0:c.shape[1]]; x += q[1].start; y += q[0].start
                        d = np.hypot(np.maximum(0, np.maximum(X - x, x - X - B)), np.maximum(0, np.maximum(Z - y, y - Z - B))); cap[q] = np.minimum(c, len(ord_) - 2.15 + 1.6 * groundplan.S(0, 20, d))
            v = np.minimum(v, np.where(cap < len(ord_) - 0.551, cap, 9))
        a = (groundplan.chain(v, len(ord_)) * 255).round().astype(np.uint8)
    else: a = np.asarray(Image.open(os.path.join(src, C['섞는 자료'])).convert('RGB')); lake = None
    more = {n: np.asarray(Image.open(os.path.join(src, f)).convert('L')) for n, f in C.get('덧바닥', {}).items()}      # floors that lie over the chain here and there
    if '무늬 둘' in C:                       # the greenest floor a second time, its picture shifted: here one, there the other, so that nowhere a whole picture repeats
        n = groundplan.noise(a.shape[0], a.shape[1], 17, 811, 2, (x0, z0)); more = {C['무늬 둘']: (a[..., len(ord_) - 2] * groundplan.S(0.47, 0.53, n)).astype(np.uint8), **more}
    if not 1 <= len(ord_) <= 4: bad.append('바닥은 한 자리에 네 벌까지입니다')
    if any(v != int(v) for v in (x0, z0)): bad.append('자리는 1 m에 맞아야 합니다')
    if bad: sys.exit('\n'.join(bad))
    step = lambda q, s=17: ((q.astype(int) + s // 2) // s * s).clip(0, 255).astype(np.uint8); a = step(a); more = {n: step(q) for n, q in more.items()}; lake = lake if lake is None else step(np.asarray(lake) * 255, 5)        # sixteen steps are more than the eye tells apart once the heights have broken the edge, and pack to a third
    bi0, bj0, bi1, bj1 = x0 // B, z0 // B, (x0 + a.shape[1] - 2) // B, (z0 + a.shape[0] - 2) // B; old = {k for k, v in WJ['blocks'].items() if len(v) > 2 and isinstance(v[2], dict) and v[2].get('gr') == ID}   # (dungeon.py writes its own name there)
    for k in (f'{i}_{j}' for j in range(bj0, bj1 + 1) for i in range(bi0, bi1 + 1)):
        if k in WJ['blocks'] and k not in old: sys.exit(f'{k}: 다른 땅이 있는 칸입니다')
    zone = np.zeros(1, np.uint8); many = isinstance(C.get('구역'), list); lie = None
    if C.get('구역'):                         # one for all of it, or a list with a picture: a point a metre, its number is the place in the list (0 = none)
        for Z in C['구역'] if many else [C['구역']]:
            n = next((i for i, z in enumerate(WJ['zones']) if z['n'] == Z['n']), None)
            if n is None: n = len(WJ['zones']); WJ['zones'].append(Z)
            else: WJ['zones'][n] = Z
            zone = np.append(zone, n + 1)
        if len(WJ['zones']) > 255: sys.exit(f"구역이 {len(WJ['zones'])}개입니다. 255개까지입니다")
        zone = zone.astype(np.uint8)
        if many:
            lie = np.asarray(Image.open(os.path.join(src, C['구역 그림'])).convert('L'))
            if lie.shape != a.shape[:2]: sys.exit(f'구역 그림은 {a.shape[1]} x {a.shape[0]}점이어야 합니다')
            lie = zone[lie]
    # ---- pieces: a picture of its own for a large one; a place is kept to a sixteenth of a metre, and what that loses goes into the picture's own offset
    PR = PJ['props']
    for k in [k for k, v in PR.items() if v.get('gr') == ID]: PR[k]['off'] = 1
    put = {}
    for p in C.get('조각', []):
        K = p.get('점_한미터', 40.84); n = f'{ID}_{p["이름"]}'
        if n not in PR or PR[n].get('off'):
            g = os.path.join(src, p['그림']); im = Image.open(g); f = f'q_{ID}_{p["이름"]}.webp'
            if g.endswith('.webp') and '화질' not in p: shutil.copyfile(g, os.path.join(W, f))      # packed already: once is enough
            else: im.convert('RGBA').save(os.path.join(W, f), quality=p.get('화질', 86), method=6)
            PR[n] = dict(b=n, c='floor', s=[0, 0, 0, im.width, im.height, 0, 0], t=0, ppm=K, jit=0, gr=ID, im=f, **({'flat': 1} if p.get('겹') == 4 else {'gl': 1}), **({'fs': p['재질']} if '재질' in p else {}))      # fs: what a step on it sounds like ("foot" of a thing is where it stands)
        put.setdefault((math.floor(p['x'] / B), math.floor(p['z'] / B)), []).append((n, p['x'], p['z']))
    for k in [k for k, v in PR.items() if v.get('off')]: sys.exit(f'{k}: 앞서 넣은 조각이 빠졌습니다. 번호가 밀리지 않게 자료에 남겨 두세요')
    for n, px, pz in C.get('놓는 것', []):          # things the game already has, by their names in props.json
        if n not in PR: sys.exit(f'{n}: props.json에 없는 물건입니다')
        put.setdefault((math.floor(px / B), math.floor(pz / B)), []).append((n, px, pz))
    idx = {n: i for i, n in enumerate(PR)}; size = 0; made = []; CE = cells(C, a.shape[1] - 1, a.shape[0] - 1, (x0, z0), PR); rim = C.get('빈 바다'); pool = ThreadPoolExecutor(min(12, os.cpu_count() or 4)); jobs = []
    put_ = lambda a, f, **o: jobs.append((f, pool.submit(lambda: Image.fromarray(a).save(f, **o))))      # packing takes far longer than all the rest: many at once
    # an amount under a fifth never shows (index.html, flLut: 0.36 less a quarter for the highest points), and of the leaves on open ground only a speck: nothing instead, or the game paints a whole floor there to show none of it
    faint = lambda b, lim: np.where(np.asarray(Image.fromarray(b).filter(ImageFilter.MaxFilter(5))) < lim, 0, b).astype(np.uint8)
    a = np.dstack([faint(np.ascontiguousarray(a[..., i]), 52) for i in range(a.shape[2])]); more = {n: faint(np.ascontiguousarray(b), 92 if n == '낙엽' else 52) for n, b in more.items()}
    # ten floors a block at most. One left out would end in a straight line at the edge of the block: it runs out raggedly in the blocks beside it instead
    if more:
        H_, W_ = a.shape[:2]; n1, n2 = groundplan.noise(H_, W_, 9, 391, 2, (x0, z0)), groundplan.noise(H_, W_, 3, 392, 2, (x0, z0)); gone = {}
        for again in range(3):
            new_ = 0
            for bj in range(bj0, bj1 + 1):
                for bi in range(bi0, bi1 + 1):
                    x, z = bi * B - x0, bj * B - z0; s = np.s_[max(0, z):max(0, z + 257), max(0, x):max(0, x + 257)]; fix = int(sum(a[s][..., i].any() for i in range(a.shape[2]))) + int(lake is not None and lake[s].any()); on = sorted((int(b[s].astype(int).sum()), n) for n, b in more.items() if b[s].any())
                    for _, n in on[:max(0, fix + len(on) - 9)]:
                        new_ += 1; print(f'{bi}_{bj}: 바닥은 한 칸에 열 벌까지라 가장 적게 깔린 {n}을(를) 뺌'); q = np.s_[max(0, z - 16):min(H_, z + 273), max(0, x - 16):min(W_, x + 273)]; v, u = np.mgrid[q]
                        d = np.hypot(np.maximum(0, np.maximum(x - u, u - x - 256)), np.maximum(0, np.maximum(z - v, v - z - 256))); f_ = groundplan.S(1.0, 8.0, d + 7 * (n1[q] - 0.5) + 4 * (n2[q] - 0.5)) * (d > 0.5); more[n] = more[n].copy(); more[n][q] = faint((more[n][q] * f_).astype(np.uint8), 92 if n == '낙엽' else 52)
            if not new_: break
    for bj in range(bj0, bj1 + 1):
        for bi in range(bi0, bi1 + 1):
            k = f'{bi}_{bj}'
            x, z = bi * B - x0, bj * B - z0
            if rim is not None:              # nothing but closed ground, and so far from any one can stand on that nobody sees it: no block at all
                q = CE.shut[max(0, (z - rim) * 2):(z + B + rim) * 2, max(0, (x - rim) * 2):(x + B + rim) * 2]
                if q.all():
                    for f in (f'x_{k}.webp', f't_{k}.webp', f'd_{k}.png', f'o_{k}.bin'):
                        if k in old and os.path.exists(os.path.join(W, f)): os.remove(os.path.join(W, f))
                    continue
            m = np.zeros((257, 257, 3), np.uint8); u0, v0 = max(0, -x), max(0, -z); s = a[max(0, z):z + 257, max(0, x):x + 257]; m[v0:v0 + s.shape[0], u0:u0 + s.shape[1]] = s
            lay = [(ord_[0], None)] + [(ord_[i], m[..., i - 1]) for i in range(1, len(ord_))]
            for n, b in more.items(): q = np.zeros((257, 257), np.uint8); s = b[max(0, z):z + 257, max(0, x):x + 257]; q[v0:v0 + s.shape[0], u0:u0 + s.shape[1]] = s; lay.append((n, q))
            if lake is not None:
                q = np.zeros((257, 257), np.uint8); s = lake[max(0, z):z + 257, max(0, x):x + 257]; q[v0:v0 + s.shape[0], u0:u0 + s.shape[1]] = s
                if q.any(): lay = (lay[1:] if len(lay) > 3 and not more else lay) + [(C['물 바닥'], q)]
            use = [(n, q) for n, q in lay[1:] if q.any()]
            while len(use) > 9: i = min((i for i in range(len(use)) if use[i][0] in more), key=lambda i: use[i][1].astype(int).sum()); print(f'{k}: 바닥은 한 칸에 열 벌까지라 가장 적게 깔린 {use[i][0]}을(를) 뺌'); use.pop(i)
            q = np.zeros((257 * max(1, -(-len(use) // 3)), 257, 3), np.uint8)      # three to a picture, the pictures one under the other
            for c, (_, p) in enumerate(use): q[c // 3 * 257:c // 3 * 257 + 257, :, c % 3] = p
            f = os.path.join(W, f'x_{k}.webp'); L = [num[lay[0][0]]] + [num[n] for n, _ in use]
            if use: put_(q, f, lossless=True, quality=100, method=6)
            elif os.path.exists(f): os.remove(f)
            tf = os.path.join(W, f't_{k}.webp'); has = tint is not None
            if has:                          # the wide light and dark: a point every 2 x 4 m, 128 = as it is; the edge points shared as well
                r, c = np.clip(np.arange(65) * 4 + z, 0, a.shape[0] - 1), np.clip(np.arange(129) * 2 + x, 0, a.shape[1] - 1); put_(np.clip(tint[r][:, c] * 128, 0, 255).round().astype(np.uint8), tf, lossless=True, quality=100, method=6)
            elif os.path.exists(tf): os.remove(tf)
            o = b''.join(np.array([idx[n], round((px - bi * B) * 16), round((pz - bj * B) * 16)], '<i2').tobytes() for n, px, pz in put.get((bi, bj), []))
            open(os.path.join(W, f'o_{k}.bin'), 'wb').write(o)
            d = np.zeros((514, 514, 3), np.uint8); d[..., 0] = 1; i_, j_ = max(0, -x) * 2, max(0, -z) * 2; s = np.s_[max(0, z) * 2:z * 2 + 512, max(0, x) * 2:x * 2 + 512]; t = CE.shut[s]; p = np.s_[j_:j_ + t.shape[0], i_:i_ + t.shape[1]]; d[..., 0][p] = t | CE.road[s].astype(np.uint8) << 1; d[..., 1][p] = zone[-1] if lie is None else np.repeat(np.repeat(lie[max(0, z):z + 256, max(0, x):x + 256], 2, 0), 2, 1); d[..., 2][p] = CE.mat[s]; d = d[:512, :512]; put_(d, os.path.join(W, f'd_{k}.png'), optimize=True)
            WJ['blocks'][k] = [len(o) // 6, [], dict(fl=L, gr=ID, **({'t': 1} if has else {}))]; made.append(k); old.discard(k)
    for f, j in jobs: j.result(); size += os.path.getsize(f) * (not f.endswith('.png'))
    for k in old: del WJ['blocks'][k]
    save(os.path.join(W, 'world.json'), WJ); save(os.path.join(W, 'props.json'), PJ)
    print(f'{ID}: 칸 {len(made)}개, 섞는 자료 {size / 1024:.0f} KB (한 칸 {size / 1024 / max(1, len(made)):.0f}), 조각 {sum(map(len, put.values()))}곳, 바닥 {len(num)}벌')
    ha = (~CE.shut).sum() / 4e4; print(f'걷는 땅 {ha:.1f} ha, 막은 땅 {CE.shut.sum() / 4e4:.1f} ha')
    for n, x, z, t in CE.found: print(f'  {n} ({x}, {z}) {t}')
    if any(n not in ('갇힌 땅', '옆 지역에서만 가는 땅') for n, *_ in CE.found): sys.exit(1)


main()
