# Big things put on the finished land (rpg/world) one by one, from a bundle of the 3D team: a picture each ("한 장"), its strips, its shade at half size, its feet, what lies round it ("둘레"), and where
# it goes ("놓을 자리.json": what is put there and what is taken away first).   python tools/world/bigthings.py "<bundle>" rpg/world [key of the region laid over the land, crypt5]
#   - the pictures go on new pages at the end, a small one for each place; nothing that is there already is packed again
#   - a block that a region draws over the land (names in <key>.json) is changed in both files: the region's own, which the game reads, and the land's, from which the region is built again
#   - d_*.png: the new feet are stamped as groundblock.py does; where something was taken away, what nobody else stands on is opened
import hashlib, json, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groundblock
from repack import lay

SRC, W = sys.argv[1:3]; KEY = sys.argv[3] if len(sys.argv) > 3 else 'crypt5'; PPM = 40.84; SIDE = 1024
load = lambda p: json.load(open(p, encoding='utf8'))
def keep(p, d):
    with open(p, 'w', encoding='utf8', newline='') as h: json.dump(d, h, ensure_ascii=False, separators=(',', ':'))
A = load(f'{SRC}/자료.json')['물건']; S = load(f'{SRC}/놓을 자리.json')['자리']; J = load(f'{W}/props.json'); R = load(f'{W}/{KEY}.json'); P = J['props']; old = set(P)
# the region keeps a stamp of the land it was laid on (its "land"; server/test/yard_place.test.js). Here both are changed alike, so it is stamped anew, but only if the stamp was right before
WB = load(f'{W}/world.json')['blocks']
def stamp(k):
    h = hashlib.sha1()
    for f in (f'd_{k}.png', f'o_{k}.bin', f'x_{k}.webp', f't_{k}.webp'): h.update(open(f'{W}/{f}', 'rb').read())
    h.update(json.dumps(WB[k][2]['fl'], ensure_ascii=False, separators=(',', ':')).encode()); return h.hexdigest()[:12]
LAID = [k for k in R.get('land', {}) if k != 'zones']
if bad := [k for k in LAID if stamp(k) != R['land'][k]]: sys.exit(f'땅이 {KEY}를 지은 뒤에 바뀌었습니다, 먼저 다시 지으세요: {bad}')
used = {n for q in S for n, *_ in q['놓을 것']}; A = [d for d in A if d['이름'] in used]
kind = sorted({d['같은 물건'] for d in load(f'{SRC}/자료.json')['물건']}); name = {d['이름']: f"big_{kind.index(d['같은 물건']):02d}{'abcdefgh'['가나다라마바사아'.index(d['방향'])]}" for d in A}
if any(n in P for n in name.values()): sys.exit('이미 넣은 묶음입니다')

# where things lie now: (file, is it the region's)
RN = R['names']; was = {R['props'][n]['v0']: n for n in RN if 'v0' in R['props'].get(n, {})}; RI = {n: i for i, n in reversed(list(enumerate(RN)))}; PN = list(P); PI = {n: i for i, n in enumerate(PN)}
def files(b):
    k = f'{b[0]}_{b[1]}'; L = [(k, 0)] if os.path.exists(f'{W}/o_{k}.bin') else []
    if k in R['blocks']: L.append(((R['blocks'][k][2] or {}).get('n') or k, 1))
    return [f for i, f in enumerate(L) if f[0] not in [q[0] for q in L[i + 1:]]]      # a block only the region has: in its names
def ix(n, reg):
    if not reg: return PI.get(n)
    n = was.get(n, n)
    if n not in RI: RI[n] = len(RN); RN.append(n)
    return RI[n]
O = {}
def obj(f): return O.setdefault(f, np.fromfile(f'{W}/o_{f}.bin', '<i2').reshape(-1, 3).tolist()) if f not in O else O[f]
def each(x, z): b = math.floor(x / 256), math.floor(z / 256); return b, [round((x - b[0] * 256) * 16), round((z - b[1] * 256) * 16)]

# the pages: a small one for each place, with all that is new there. What lies round a thing (barrels, fences, a lamp) is found on a dozen big pages of the town that are seen nowhere near: fetched for one barrel
# each, they made an arrival 1.5 s later on 12 Mbit/s. So those are copied beside the thing, point for point, unless their page is needed on that screen anyway. Places less than NEAR apart share a page
NEAR, HALF = 45, (13, 7); big = {d['이름']: d for d in A}
def seen(x, z):
    D = set()
    for i in range(math.floor((x - 40) / 256), math.floor((x + 40) / 256) + 1):
        for j in range(math.floor((z - 50) / 256), math.floor((z + 60) / 256) + 1):
            for f, reg in files((i, j)):
                if not reg and len(files((i, j))) > 1: continue
                for a, u, v in obj(f):
                    u, v = i * 256 + u / 16, j * 256 + v / 16
                    if abs(u - x) > 40 or not -50 < v - z < 60: continue
                    n = (RN if reg else PN)[a]; o = R['props'].get(n) if reg and n in R['props'] else P.get(n)
                    for t in [t for t in (o.get('s'), o.get('sh')) if t] if o and 'im' not in o else ():
                        m = o.get('ppm') or J['ppm']; l, h = u - x + t[5] / m, (v - z) * math.sin(0.5) + t[6] / m
                        if l < HALF[0] and l + t[3] / m > -HALF[0] and h < HALF[1] and h + t[4] / m > -HALF[1]: D.add(t[0])
    return D
SRCP = {}
def cut(t):
    if t[0] not in SRCP: SRCP[t[0]] = Image.open(f'{W}/p{t[0]}.webp').convert('RGBA')
    return SRCP[t[0]].crop((t[1], t[2], t[1] + t[3], t[2] + t[4]))
def want(q):           # the pictures that are new on this place's screen: {(name, which): picture}
    have = seen(q['x'], q['z']); L = {}
    for n in dict.fromkeys(n for n, *_ in q['놓을 것']):
        if n in big:
            d = big[n]; L[n, 's'] = Image.open(f"{SRC}/한 장/{d['한장']['그림']}").convert('RGBA'); L[n, 'sh'] = Image.open(f"{SRC}/그늘/{d['그늘']['그림']}").convert('RGBA')
    for n in dict.fromkeys([n for n, *_ in q['놓을 것'] if n not in big] + [e['이름'] for n, *_ in q['놓을 것'] for e in big.get(n, {}).get('둘레', [])]):
        o = P[n]; T = [('s', o.get('s')), ('sh', o.get('sh')), ('gw', P[o['gw']['of']]['s'] if 'gw' in o else None)]
        if 'im' in o or all(t[0] in have for _, t in T if t): continue
        L.update({(n, k): cut(t) for k, t in T if t})
    return L
groups = []
for q in S:
    L = want(q)
    if not L: q['쪽'] = None; continue
    best = None
    for g in sorted(groups, key=lambda g: min(math.hypot(q['x'] - o['x'], q['z'] - o['z']) for o in g[0])):
        if min(math.hypot(q['x'] - o['x'], q['z'] - o['z']) for o in g[0]) < NEAR and lay([i.size for i in {**g[1], **L}.values()]): best = g; break
    if best: best[0].append(q); best[1].update(L)
    else: groups.append(([q], L))
num = J['pages']; count = {}; KB = 0
for G, L in groups:
    K = list(L); pos, w, h = lay([L[k].size for k in K]); im = Image.new('RGBA', (w, h)); g = f'{W}/p{num}.webp'; assert not os.path.exists(g), g; to, call = {}, {}
    for i, k in enumerate(K): im.paste(L[k], pos[i]); to[k] = [num, *pos[i], *L[k].size]
    im.save(g, 'WEBP', lossless=True, quality=100, method=6, exact=False); b = Image.open(g).convert('RGBA'); KB += os.path.getsize(g) / 1000
    for k in K:
        t = to[k]; u, v = np.asarray(L[k]), np.asarray(b.crop((t[1], t[2], t[1] + t[3], t[2] + t[4]))); c = u[..., 3] > 0; assert (u[..., 3] == v[..., 3]).all() and (u[c] == v[c]).all(), (g, k)
    for n in dict.fromkeys(n for n, _ in K):
        if n in big:
            d = big[n]; o = d['한장']; count[n] = count.get(n, 0) + 1; call[n] = c = name[n] + (f'_{count[n]}' if count[n] > 1 else ''); assert list(L[n, 's'].size) == o['크기'], n
            P[c] = {'b': c, 'wd': 'big', 'c': 'wall' if d.get('옅어짐') else 'stone', 's': [*to[n, 's'], *o['밀기']], 't': round(-o['밀기'][1] / PPM / math.cos(0.5), 2), 'ppm': PPM, 'jit': 0, 'st': o['띠'], 'foot': o['막는자리들'], 'sh': [*to[n, 'sh'], *d['그늘']['밀기']]}
        else:
            call[n] = c = f'big_y{num}_{n}'; o = P[n]; P[c] = {**o, 'wd': 'big', 's': [*to[n, 's'], *o['s'][5:]]}
            if 'sh' in o: P[c]['sh'] = [*to[n, 'sh'], *o['sh'][5:]]
            if 'gw' in o: w_ = o['gw']['of']; P[c + '_glow'] = {**P[w_], 'wd': 'big', 's': [*to[n, 'gw'], *P[w_]['s'][5:]]}; P[c]['gw'] = {**o['gw'], 'of': c + '_glow'}
    for q in G: q['이름표'] = call
    J['ph'].append(h); num += 1
J['pages'] = num; keep(f'{W}/props.json', J); PN = list(P); PI = {n: i for i, n in enumerate(PN)}; print(f'새 쪽 {len(groups)}장 {KB / 1000:.2f} MB')

# the blocks
gone, put, miss = [], [], 0
for q in S:
    for n, x, z in q['뺄 것']:
        b, c = each(x, z); hit = under = 0
        for f, reg in files(b):
            L = obj(f); t = None if reg and was.get(n, n) not in RI else [ix(n, reg), *c]
            if t in L: L.remove(t); hit = 1
            elif reg: under = 1      # the region does not draw it here: its table gets no name for it, and the ground keeps its shape (the region was laid on it)
        miss += not hit
        if not hit: print('못 찾음', q['번호'], n, x, z)
        if not under: gone.append((n, x, z))
    for n, x, z in q['놓을 것']:
        for e, u, v in [(q.get('이름표', {}).get(n, n), x, z)] + [(q.get('이름표', {}).get(e['이름'], e['이름']), x + e['x'], z + e['z']) for e in big.get(n, {}).get('둘레', [])]:
            b, c = each(u, v)
            for f, reg in files(b):
                if (i := ix(e, reg)) is None: print('땅의 표에 없는 이름', e); continue
                obj(f).append([i, *c])
            put.append((e, u, v))
for f, L in O.items(): np.array(L, '<i2').tofile(f'{W}/o_{f}.bin')
keep(f'{W}/{KEY}.json', R)

# blocked ground
foot = lambda n: (P.get(n) or R['props'].get(n) or {}).get('foot') or []; poly = lambda n, x, z: [[(x + a, z + c) for a, c in g] for g in foot(n)]
hot = {}
for L, t in ((gone, 0), (put, 1)):
    for n, x, z in L:
        for g in poly(n, x, z):
            p = np.array(g)
            for i in range(math.floor((p[:, 0].min() - 1) / 256), math.floor((p[:, 0].max() + 1) / 256) + 1):
                for j in range(math.floor((p[:, 1].min() - 1) / 256), math.floor((p[:, 1].max() + 1) / 256) + 1): hot.setdefault((i, j), ([], []))[t].append(g)
for (i, j), (a, b) in sorted(hot.items()):
    for f, reg in files((i, j)):
        d = np.array(Image.open(f'{W}/d_{f}.png').convert('RGB')); was_ = d.copy(); at0 = np.array([i * 256, j * 256]); G, N_ = groundblock.Cells(256, 256, at0), groundblock.Cells(256, 256, at0)
        for g in a: G.poly(g)
        if G.shut.any():                           # taken away: open what it shut, but for what somebody else there shuts
            K = groundblock.Cells(256, 256, at0); names = RN if reg else PN
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for h, r in files((i + di, j + dj)):
                        if r != reg and (i + di, j + dj) != (i, j) and len(files((i + di, j + dj))) > 1: continue
                        nn = RN if r else PN
                        for q, x, z in obj(h):
                            x, z = (i + di) * 256 + x / 16, (j + dj) * 256 + z / 16
                            if -12 < x - at0[0] < 268 and -12 < z - at0[1] < 268:
                                for g in poly(nn[q], x, z): K.poly(g)
            s = G.shut & ~K.shut & (d[..., 0] & 1 == 1); d[s, 0] &= 254; d[s, 2] = groundblock.FLOOR
        for g in b: N_.poly(g)
        s = N_.shut & (d[..., 0] & 1 == 0); d[s, 0] |= 1; d[s, 2] = groundblock.ROCK
        if (d != was_).any(): Image.fromarray(d).save(f'{W}/d_{f}.png', optimize=True); print(f'd_{f}.png 막음 {int(((d[..., 0] & 1) > (was_[..., 0] & 1)).sum())} 엶 {int(((d[..., 0] & 1) < (was_[..., 0] & 1)).sum())}')
# no nook between the new things that one gets into and not out of (a jump may set one down there): from every quarter metre round them where a hero (0.3 m) has room one must be able to walk 12 m away, or the
# cells there are shut. By the page's own rule (blocked), on the land and on what the region draws over it
PROBE = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7)]; AWAY, HERO = 12, 0.3; D_ = {}; nooks = 0
def ground(i, j, reg):
    f = next((f for f, r in files((i, j)) if r == reg), None) or next((f for f, _ in files((i, j))), None)
    if f and f not in D_: D_[f] = [np.array(Image.open(f'{W}/d_{f}.png').convert('RGB')), 0]
    return f
def nook(x0, z0, x1, z1, reg):          # the corners of what lies there: shuts what is found, returns how many cells
    a, b = math.floor(x0) - AWAY - 2, math.floor(z0) - AWAY - 2; w, h = math.ceil(x1) + AWAY + 2 - a, math.ceil(z1) + AWAY + 2 - b; shut = np.ones((h * 2, w * 2), bool)
    for i in range(math.floor(a / 256), math.floor((a + w) / 256) + 1):
        for j in range(math.floor(b / 256), math.floor((b + h) / 256) + 1):
            if f := ground(i, j, reg):
                u0, u1, v0, v1 = max(a, i * 256), min(a + w, i * 256 + 256), max(b, j * 256), min(b + h, j * 256 + 256)
                if u1 > u0 and v1 > v0: shut[(v0 - b) * 2:(v1 - b) * 2, (u0 - a) * 2:(u1 - a) * 2] = D_[f][0][(v0 - j * 256) * 2:(v1 - j * 256) * 2, (u0 - i * 256) * 2:(u1 - i * 256) * 2, 0] & 1
    n = 0
    while True:
        X, Z = np.arange(w * 4) / 4, np.arange(h * 4) / 4; free = np.ones((h * 4, w * 4), bool)
        for u, v in PROBE:
            p, q = np.floor((X + u * HERO) * 2 + 1e-9).astype(int), np.floor((Z + v * HERO) * 2 + 1e-9).astype(int); k = (p >= 0) & (p < w * 2); l = (q >= 0) & (q < h * 2)
            g = shut[np.ix_(q.clip(0, h * 2 - 1), p.clip(0, w * 2 - 1))]; free &= ~g | ~k[None] | ~l[:, None]
        out = np.zeros_like(free); out[[0, -1]] = free[[0, -1]]; out[:, [0, -1]] = free[:, [0, -1]]
        while True:                     # whoever has a neighbour that gets away gets away
            p = np.pad(out, 1); q = free & (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:] | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:])
            if (q == out).all(): break
            out = q
        L = [(y, x) for y, x in np.argwhere(free & ~out) if x0 - 2 <= a + x / 4 <= x1 + 2 and z0 - 2 <= b + y / 4 <= z1 + 2]
        if not L: return n
        for y, x in {(y // 2, x // 2) for y, x in L}:
            shut[y, x] = True; n += 1; i, j = (a * 2 + x) // 512, (b * 2 + y) // 512; d = D_[ground(i, j, reg)]; c = d[0][b * 2 + y - j * 512, a * 2 + x - i * 512]; c[0] |= 1; c[2] = groundblock.ROCK; d[1] = 1
for q in S:
    F_ = np.array([p for n, x, z in q['놓을 것'] for g in poly(n, x, z) for p in g])
    if len(F_):
        for reg in (0, 1): nooks += (k := nook(*F_.min(0), *F_.max(0), reg)); k and print('나올 수 없는 틈을 막음', q['번호'], q['이름'], '묘지' if reg else '땅', k, '칸')
for f, (d, new) in D_.items():
    if new: Image.fromarray(d).save(f'{W}/d_{f}.png', optimize=True)
for k in LAID: R['land'][k] = stamp(k)
keep(f'{W}/{KEY}.json', R)
print(f'물건 {len(A)}가지, 놓은 것 {len(put)}, 뺀 것 {sum(len(q['뺄 것']) for q in S) - miss}, 못 찾은 것 {miss}, 새 쪽 {len(groups)}, 바뀐 블록 {len(O)}')
