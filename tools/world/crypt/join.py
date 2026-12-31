# The graveyard laid where the world already has land (crypt5.json "묘지" > "놓는 자리" on blocks of world.json): its outline and one road are cut into the land that is there, and everything else of that land stays as
# it is, to the cell. crypt.py calls this by itself. The world's own files are not touched: a block that both have is written once more under a name of the region's (world/?_c5_<i>_<j>), and region.js names
# that one while the region is open. With "놓는 자리" off the land again crypt.py writes the graveyard of its own, as before, and takes these files away.
import copy, hashlib, json, math, os
from collections import Counter
import numpy as np
from PIL import Image, ImageFilter

LAYERS = ['f_thin.webp', 'f_heather.webp', 'f_leaves.webp', 'f_bare.webp']   # the graveyard's own floors as the land has them: the bottom one, heath, leaves, bare earth
FADE = 5.0           # over so many metres inside its outline the land's ground turns into the graveyard's
RIM = 30.0           # and in the blocks the land does not have: so far the ground at the land's edge runs on


def smooth(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def away(m, n, step):                           # how far every cell of m is from the nearest one that is not, up to n steps
    a = np.zeros(m.shape, np.float32); q = np.pad(m, 1, constant_values=True)
    for k in range(n):
        a += q[1:-1, 1:-1]; p = q
        q = p & np.roll(p, 1, 0) & np.roll(p, -1, 0) & np.roll(p, 1, 1) & np.roll(p, -1, 1) if k % 2 else p & np.logical_and.reduce([np.roll(p, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        q[0], q[-1], q[:, 0], q[:, -1] = True, True, True, True
    return a * step


class Land:                                     # what the world has under the area
    def __init__(self, X, A):
        self.X, self.A = X, A; self.W = X.load(os.path.join(X.W, 'world.json')); self.P = X.load(os.path.join(X.W, 'props.json'))['props']; self.N = list(self.P); S, B = X.S, X.B
        self.on = [k for j in range(A.nz) for i in range(A.nx) if (k := f'{A.bi + i}_{A.bj + j}') in self.W['blocks']]; self.d = np.zeros((A.gz, A.gx, 3), np.uint8); self.has = np.zeros((A.gz, A.gx), bool); self.put = []
        for k in self.on:
            s = self.cut(k); self.d[s] = np.array(Image.open(os.path.join(X.W, f'd_{k}.png')).convert('RGB')); self.has[s] = True; bi, bj = map(int, k.split('_'))
            self.put += [(k, n, self.N[q], bi * B + x / 16, bj * B + z / 16) for n, (q, x, z) in enumerate(np.fromfile(os.path.join(X.W, f'o_{k}.bin'), '<i2').reshape(-1, 3).tolist())]
        self.open = self.has & ((self.d[..., 0] & 1) == 0)

    def cut(self, k): bi, bj = map(int, k.split('_')); S = self.X.S; j, i = (bj - self.A.bj) * S, (bi - self.A.bi) * S; return slice(j, j + S), slice(i, i + S)

    def cell(self, x, z): return int((z - self.A.bj * 256) * 2), int((x - self.A.bi * 256) * 2)

    def feet(self, n, x, z):                    # the cells a thing stands on
        m = self.A.mask(); hit = False
        for f in self.P[n].get('foot') or []:
            if len(f) > 2: self.A.draw(m, [(x + a - self.A.ox, z + b - self.A.oz) for a, b in f]); hit = True
        return m if hit else None


def stamp(X, on):                               # what of the world was under it when it was joined: when that changes this has to be run again
    W = X.load(os.path.join(X.W, 'world.json')); h = lambda *b: hashlib.sha1(b''.join(b)).hexdigest()[:12]
    return {'zones': h(json.dumps([z['n'] for z in W['zones']], ensure_ascii=False, separators=(',', ':')).encode()), **{k: h(*[open(os.path.join(X.W, f), 'rb').read().replace(b'\r\n', b'\n') if f.endswith('.json') else open(os.path.join(X.W, f), 'rb').read() for f in (f'd_{k}.png', f'o_{k}.bin', f'x_{k}.webp', f't_{k}.webp')], json.dumps(W['blocks'][k][2]['fl'], separators=(',', ':')).encode()) for k in on}}


def prepare(X, A, o, G, land, clear_way=False):
    """the graveyard A on the land: (the area as it stands there, its cells, the road that leads to it, what is wrong)"""
    L = Land(X, A); bad = []; g = ~o['outside']; E = G['어귀'][0]; w, far = E['폭_m'], E.get('잇는길_길이_m', 24); m = E['자리']; way = next(q['줄'] for q in G['길'] if math.dist(q['줄'][0], m) < 1.5); d = math.dist(way[0], way[3]); u = ((way[0][0] - way[3][0]) / d, (way[0][1] - way[3][1]) / d); v = (-u[1], u[0])
    if len(G['어귀']) != 1: bad.append(f"묘지: 열린 어귀가 {len(G['어귀'])}개. 땅에 이을 때는 하나여야 함")
    over = int((L.open & g).sum())
    if over: bad.append(f"묘지: 지금 걸을 수 있는 땅 {over}칸과 겹침")
    zi = next((i for i, z in enumerate(L.W['zones']) if z['n'] == land), -1) + 1; ends = []
    for t in np.arange(-w / 2 + 0.25, w / 2, 0.5):   # the road runs on straight from the mouth to where one can walk, each half metre of its breadth for itself
        hit = None
        for s in np.arange(0, far + 12, 0.25):
            j, i = A.cell(m[0] + u[0] * s + v[0] * t, m[1] + u[1] * s + v[1] * t)
            if 0 <= j < A.gz and 0 <= i < A.gx and L.open[j, i] and L.d[j, i, 1] == zi: hit = s; break
        ends.append(hit)
    if any(e is None for e in ends): bad.append(f"묘지: 어귀에서 {far + 12} m 안에 '{land}'의 걷는 땅이 폭 {w:g} m로 닿지 않음 ({sum(e is None for e in ends)}/{len(ends)})"); ends = [e or far for e in ends]
    lane = A.mask(); [A.draw(lane, [(m[0] + u[0] * a + v[0] * b, m[1] + u[1] * a + v[1] * b) for a, b in ((-4, t - 0.3), (e + 0.6, t - 0.3), (e + 0.6, t + 0.3), (-4, t + 0.3))]) for t, e in zip(np.arange(-w / 2 + 0.25, w / 2, 0.5), ends)]
    lane = A.cells(lane, 0.45) & ~g & ~L.open; ins = g | lane; keep, gone, shut = [], [], A.mask()
    for q in L.put:
        k, n, name, x, z = q; j, i = L.cell(x, z); hit = 'in' if g[j, i] else 'lane' if lane[j, i] else None
        keep.append([q, hit])
    ring = X.grow(ins, 13)
    for e in keep:                              # a trunk just outside: on the road it goes, along the outline its foot stays shut
        (k, n, name, x, z), hit = e; j, i = L.cell(x, z)
        if hit or not ring[j, i] or not L.P[name].get('foot'): continue
        f = L.feet(name, x, z)
        if f is None: continue
        c = A.cells(f, 0.3)
        if (c & lane).any(): e[1] = 'lane'
        elif (c & g).any(): shut.paste(255, (0, 0), f)
    # a thing and its shadow (island_shd_*, a piece of its own) go together
    offs, by = {}, {}
    for e in keep:
        if e[0][2].startswith('fd_test_'): by.setdefault(e[0][2][8:], []).append(e)
    for e in keep:                              # a shadow lies at the same distance from every thing of its kind: the one found most often
        if e[0][2].startswith('island_shd_'): offs.setdefault(e[0][2][11:], []).append(e)
    for n, H in offs.items():
        own = by.get(n, []); c = Counter((round(h[0][3] - q[0][3], 1), round(h[0][4] - q[0][4], 1)) for h in H for q in own if math.dist(h[0][3:], q[0][3:]) < 14)
        if not c: continue
        dx, dz = c.most_common(1)[0][0]
        for h in H: h[1] = next((q[1] for q in own if abs(h[0][3] - q[0][3] - dx) + abs(h[0][4] - q[0][4] - dz) < 0.3), h[1])
    at = lambda a, b: A.at((m[0] + u[0] * a + v[0] * b, m[1] + u[1] * a + v[1] * b)); see = A.mask(); A.draw(see, [(m[0] + u[0] * a + v[0] * b, m[1] + u[1] * a + v[1] * b) for a, b in ((-12, 1.5 - w / 2), (max(ends), 1.5 - w / 2), (max(ends), w / 2 - 1.5), (-12, w / 2 - 1.5))]); see = A.cells(see)

    def over_way(n, x, z):                      # does its picture lie over the road? A tree south of it would
        e = L.P[n]; q, p = e['s'], e.get('ppm', X.K); a, b = x + (q[5] + q[3] * 0.12) / p, x + (q[5] + q[3] * 0.88) / p; t = z + (q[6] + q[4] * 0.1) / p / X.SP; j0, i0 = L.cell(a, t); j1, i1 = L.cell(b, z); return bool(see[max(0, j0):max(0, j1 + 1), max(0, i0):max(0, i1 + 1)].any())
    hide = [e for e in keep if not e[1] and L.P[e[0][2]]['t'] > 2 and L.P[e[0][2]]['c'] != 'floor' and over_way(*e[0][2:])]
    if clear_way:                               # the land's own trees that stand before the road: its foot stays shut, the picture goes
        for e in hide: e[1] = 'hide'
    stay, gone = [e[0] for e in keep if not e[1]], [(*e[0], e[1]) for e in keep if e[1]]
    op = o['seen'] & ~A.cells(shut, 0.4); seed = A.cell(*G['던전어귀']['들어서는자리']); al = X.reach(op | lane | L.open, [seed]); seen = al & ins
    if not (al & L.open).any(): bad.append('묘지: 비탈에서 던전 어귀까지 이어지지 않음')
    if (X.reach(op | L.open, [seed]) & L.open).any(): bad.append('묘지: 길 말고도 새는 곳이 있음')
    lost = int((o['seen'] & ~seen).sum())
    zone = np.where(ins | (X.grow(g, 9) & ~L.has), o['zone'].max(), 0).astype(np.uint8)
    # its rocks and dead trees stand outside the outline: on the land only where nobody walks, clear of the road and of what grows there
    tall = np.array([(x, z) for k, n, name, x, z in stay if L.P[name]['t'] > 1.5 and not name.startswith('island_shd_')] or [(1e9, 1e9)]); apart = X.grow(L.open, 11); clear = X.grow(lane, 9); put, off = [], 0; C = copy.copy(A)
    for q in A.put:
        n, x, z, who = q
        if who == '둘레':
            j, i = L.cell(x, z)
            if clear[j, i] or over_way(n, x, z) or L.has[j, i] and (apart[j, i] or np.hypot(tall[:, 0] - x, tall[:, 1] - z).min() < 2.6): off += 1; continue
        put.append(q)
    C.put = put; end = sorted(ends)[len(ends) // 2]
    for a, b, n in ((end - 1.6, w / 2 - 1.1, 'fd_test_signpost_17'),): C.put = C.put + [('island_shd_signpost_17', at(a, b)[0] - 0.69, at(a, b)[1] - 3, '길가'), (n, *at(a, b), '길가')]; j, i = L.cell(*at(a, b)); seen[j - 1:j + 1, i - 1:i + 1] = False
    q = dict(o, seen=seen, outside=~ins, zone=zone, land=L, lane=lane, stay=stay, gone=gone, g=g, u=u, v=v, m=m, w=w, end=end)
    field = X.free_at(A, al & L.open, (m[0] + u[0] * (end + 6), m[1] + u[1] * (end + 6)))
    if field is None: bad.append('묘지: 길 끝에 설 자리가 없음'); field = m
    q['field'] = A.at(field); q['say'] = dict(blocks=L.on, over=over, lane=int(lane.sum()), ends=[min(ends), max(ends)], gone={h: sum(e[-1] == h for e in gone) for h in ('in', 'lane', 'hide')}, ring=[sum(e[3] == '둘레' for e in put), sum(e[3] == '둘레' and bool(L.has[L.cell(e[1], e[2])]) for e in put), off], lost=lost, near=sum(not ins[L.cell(e[3], e[4])] for e in gone), hide=len(hide), sign=at(end - 1.6, w / 2 - 1.1))
    return C, q, bad


def ground(X, A, o):
    """the amounts of every floor, a metre apart: (names of the floors in the world's list, from the bottom up; amounts; the wide tint)"""
    L = o['land']; W, B = L.W, X.B; FL = W['floors']; H, V = A.nz * B + 1, A.nx * B + 1; order = []
    for k in L.on:                              # one list for all of it, in the order each block has them
        at = 0
        for f in W['blocks'][k][2]['fl']:
            if f in order: at = order.index(f) + 1
            else: order.insert(at, f); at += 1
    for k in L.on: q = [order.index(f) for f in W['blocks'][k][2]['fl']]; assert q == sorted(q), k
    own = 2 if 'yard' in o else 1; F = np.zeros((len(order) + own, H, V), np.float32); T = np.full((A.nz * 64 + 1, A.nx * 128 + 1, 3), 128, np.float32); has = np.zeros((H, V), bool); ht = np.zeros(T.shape[:2], bool)
    for k in L.on:
        bi, bj = map(int, k.split('_')); i, j = bi - A.bi, bj - A.bj; s = (slice(j * B, j * B + 257), slice(i * B, i * B + 257)); x = np.asarray(Image.open(os.path.join(X.W, f'x_{k}.webp')).convert('RGB'))
        for n, f in enumerate(W['blocks'][k][2]['fl'][1:]): F[order.index(f)][s] = x[n // 3 * 257:n // 3 * 257 + 257, :, n % 3]
        t = (slice(j * 64, j * 64 + 65), slice(i * 128, i * 128 + 129)); T[t] = np.asarray(Image.open(os.path.join(X.W, f't_{k}.webp')).convert('RGB')); has[s] = True; ht[t] = True
    def on(Q, has, step):                       # the land's edge runs on into the blocks it does not have: what lies nearest, less and less of it
        r = np.argwhere(has & ~(np.roll(has, 1, 0) & np.roll(has, -1, 0) & np.roll(has, 1, 1) & np.roll(has, -1, 1))); d = np.full(has.shape, 1e9, np.float32); y, x = np.nonzero(~has)
        for a in range(0, len(y), 4096):
            e = np.hypot((y[a:a + 4096, None] - r[None, :, 0]) * step[0], (x[a:a + 4096, None] - r[None, :, 1]) * step[1]); b = e.argmin(1); d[y[a:a + 4096], x[a:a + 4096]] = e.min(1); near = e.min(1) < 80
            c = r[b[near]]; Q[..., y[a:a + 4096][near], x[a:a + 4096][near]] = Q[..., c[:, 0], c[:, 1]]
        d[has] = 0; return d
    d = on(F, has, (1, 1)); T2 = np.moveaxis(T, 2, 0); dt = on(T2, ht, (4, 2))
    name = lambda im: next(i for i in order if FL[i]['im'] == im and i != 0) if im != 'f_bare.webp' else next((i for i in order if FL[i]['im'] == im and i != 0), None)
    ix = {n: order.index(name(n)) for n in LAYERS if name(n) is not None}; am = [a.astype(np.float32) for a in o['amounts']]; Y = np.zeros_like(F); path = am[2]; Y[ix['f_thin.webp']] = 255; Y[ix['f_heather.webp']] = am[0]; Y[ix['f_leaves.webp']] = am[1] * (1 - path / 255); Y[ix['f_bare.webp']] = path; Y[-1] = am[3]
    if own == 2: Y[:] = 0; Y[-2] = 255; Y[-1] = o['yard'][0]          # its own dry grass and, over it, its own bare earth
    for k in L.on:                              # ten floors to a block at most: where the land's own leave no room the graveyard does without its heath, less and less of it over the 24 m before
        if len({order.index(f) for f in W['blocks'][k][2]['fl']} | set(ix.values())) > 10:
            bi, bj = map(int, k.split('_')); z, x = np.mgrid[0:H, 0:V]; z, x = z - (bj - A.bj) * B, x - (bi - A.bi) * B; Y[ix['f_heather.webp']] *= smooth(np.hypot(np.maximum(np.maximum(-x, x - B), 0), np.maximum(np.maximum(-z, z - B), 0)), 1, 24)
    n8 = X.lumps(A, 7, 3); half = lambda c: X.soft(A, c, 0) / 255                                 # cells → a metre apart
    inn = away(o['g'], int(FADE * 2) + 4, 0.5); inn = np.pad(np.asarray(Image.fromarray(inn).resize((A.nx * B, A.nz * B), Image.BOX)), ((0, 1), (0, 1)), 'edge'); M = smooth(inn + (n8 - 0.5) * 2.4 * (inn > 0.4), 0.4, FADE); M[half(o['g']) < 0.999] = 0
    rest = np.where(has, 0, smooth(d + (n8 - 0.5) * 12 * smooth(d, 0, 8), 0, RIM)); M = np.maximum(M, rest)[None]; out = F * (1 - M) + Y * M
    # the road from the mouth to the land: the same bare earth as inside, worn thin at its sides and where the grass of the land begins
    x, z = np.meshgrid(np.arange(V) + A.bi * B - A.ox - o['m'][0], np.arange(H) + A.bj * B - A.oz - o['m'][1]); s, t = x * o['u'][0] + z * o['u'][1], x * o['v'][0] + z * o['v'][1]; lane = half(o['lane'] | o['g']) > 0.999
    r = np.clip((o['w'] / 2 - 0.4 - np.abs(t)) / 2.6, 0, 1) * smooth(o['end'] + 0.5 - s, 0, 5) * (s > -6) * lane; r = np.minimum(r * (0.8 + 0.4 * n8), 1); b = len(out) - 1 if own == 2 else ix['f_bare.webp']
    out[b] = np.maximum(out[b], 255 * r)
    for q in range(b + 1, len(out)): out[q] *= 1 - r
    ch = (M[0] > 0) | (r > 0); out = np.where(ch[None], np.where(out > 250, 255, out // 6 * 6), F); out[:, has & ~ch] = F[:, has & ~ch]
    e = np.asarray(Image.fromarray(M[0].astype(np.float32)).resize((V, H)))[::4, ::2]; e = np.where(ht, np.where(half(o['g'])[::4, ::2] > 0, M[0][::4, ::2], 0), np.maximum(e, smooth(dt, 0, RIM * 1.3)))[..., None]; T = np.moveaxis(T2, 0, 2); l = o['yard'][1][::4, ::2, None] if own == 2 else 128; T = np.where(e > 0, T * (1 - e) + l * e, T)
    return order, out, (T + 0.5).clip(0, 255).astype(np.uint8)


def write(X, A, PR, names, o, old):
    """the blocks: those the land has under names of their own, the others as they are called. old: the region's numbers of the floors that are the graveyard's own"""
    L = o['land']; S, B, O = X.S, X.B, X.O; order, F, T = ground(X, A, o); lift = A.lift; out = {}; f = lambda t, n, e: os.path.join(O, f'{t}_{n}.{e}'); ins = ~o['outside']; say = {}
    D = L.d.copy(); new = ~L.has; D[new] = (3, 0, 3); D[new & (o['zone'] > 0), 1] = 256 - int(o['zone'].max()); D[ins, 0] = np.where(o['seen'][ins], 0, 1); D[ins, 1] = 256 - int(o['zone'].max()); D[ins, 2] = o['kind']; assert L.d[..., 1].max() < 200
    gone = {e[:2] for e in o['gone']}
    for bj in range(A.nz):
        for bi in range(A.nx):
            k = f'{A.bi + bi}_{A.bj + bj}'; s = (slice(bj * S, bj * S + S), slice(bi * S, bi * S + S)); on = k in L.on; n = 'c5_' + k if on else k; m = (slice(bj * B, bj * B + 257), slice(bi * B, bi * B + 257)); mine = [(q, x, z) for q, x, z, _ in A.put if math.floor(x / B) == A.bi + bi and math.floor(z / B) == A.bj + bj]
            if on and not mine and not any(e[0] == k for e in gone) and (D[s] == L.d[s]).all(): continue                     # nothing of it is touched
            Image.fromarray(D[s]).save(f('d', n, 'png'), optimize=True); have = L.W['blocks'][k][2]['fl'] if on else [0]; fl = [q for q in range(len(F)) if q < len(order) and order[q] in have or F[q][m].max() > 0]; fl = fl if len(fl) <= 10 else [q for q in fl if q == 0 or F[q][m].max() > 47]; am = [F[q][m] for q in fl[1:]]; assert fl[0] == 0 and len(fl) <= 13, (k, fl)
            x = np.zeros((257 * math.ceil(len(am) / 3), 257, 3), np.uint8)
            for i, a in enumerate(am): x[257 * (i // 3):257 * (i // 3) + 257, :, i % 3] = a
            Image.fromarray(x).save(f('x', n, 'webp'), 'WEBP', lossless=True, method=6); Image.fromarray(T[bj * 64:bj * 64 + 65, bi * 128:bi * 128 + 129]).save(f('t', n, 'webp'), 'WEBP', lossless=True, method=6)
            h = lift[bj * 512:bj * 512 + 512, bi * 1024:bi * 1024 + 1024]; hh = h.max() > 0
            if hh: Image.fromarray(np.repeat((h / 4 + 0.5).astype(np.uint8)[..., None] * 4, 3, 2)).save(f('h', n, 'webp'), 'WEBP', lossless=True, method=6)
            ob = [(q[2], q[3], q[4]) for q in o['stay'] if q[0] == k] + mine; np.array([(names.setdefault(q, len(names)), round((x - (A.bi + bi) * B) * 16), round((z - (A.bj + bj) * B) * 16)) for q, x, z in ob], '<i2').reshape(-1).tofile(f('o', n, 'bin'))
            out[k] = [len(ob), [], {'fl': [old[q - len(order)] if q >= len(order) else -1 - order[q] for q in fl], 't': 1, 'mix': 1, **({'n': n} if on else {})}, *([1] if hh else [])]; say[k] = [len(mine), len(fl)]
    o['say']['wrote'] = say; o['map'] = chart(X, A, PR, o, F, order, old, 'c5_map.webp'); return out


def chart(X, A, PR, o, F, order, old, f):
    """the graveyard for the big map (world.json "map", bigmap.py): its floors and things from their own pictures, seen from above as the map shows the land, in the map's colours. What is not the graveyard fades out. Returns where it lies"""
    L = o['land']; W, SP, B = L.W, X.SP, X.B; M = W['map']; base = np.asarray(Image.open(os.path.join(X.W, 'map.webp')).convert('RGB'), np.float32); k = base.shape[1] / M['w']; q = 3 * k     # painted three times as fine as the map
    x0, z0 = A.bi * B, A.bj * B; w, h = round(A.nx * B * q), round(A.nz * B * q * SP); im = None
    for a, n in zip(F, [W['floors'][i] for i in order] + [dict(im='f_c5_%d.webp' % i, m=[50, 60] if len(old) > 1 else [25, 25], ours=1) for i in old]):
        p = Image.open(os.path.join(X.O if 'ours' in n else X.W, n['im'])).convert('RGB'); m = n['m']; p = p.resize((max(1, round(m[0] * q)), max(1, round(m[1] * q * SP))), Image.LANCZOS); t = Image.new('RGB', (w, h))
        for y in range(0, h, p.height):
            for x in range(0, w, p.width): t.paste(p, (x, y))
        if im is None: im = t; continue
        im.paste(t, (0, 0), Image.fromarray((smooth(a[:-1, :-1] / 255, 0.25, 0.6) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR))
    pages, cut = {}, {}; P = {**L.P, **PR.P}
    def pic(n):
        if n not in cut:
            e = P[n]; s = e['s']; g = e.get('im') or f'p{s[0]}.webp'
            if g not in pages: d = X.O if n in PR.P else X.W; pages[g] = Image.open(os.path.join(d, g)).convert('RGBA')
            c = q / e.get('ppm', X.K); a = pages[g].crop((s[1], s[2], s[1] + s[3], s[2] + s[4])); cut[n] = a.resize((max(1, round(s[3] * c)), max(1, round(s[4] * c))), Image.BOX), s[5] * c, s[6] * c
        return cut[n]
    for n, x, z in sorted([e[2:] for e in o['stay']] + [e[:3] for e in A.put], key=lambda e: (not (P[e[0]].get('gl') or P[e[0]].get('flat')), e[2])):
        if P[n].get('add') or P[n].get('smk') or 'an' in P[n]: continue
        a, u, v = pic(n); im.paste(a, (round((x - x0) * q + u), round((z - z0) * q * SP + v)), a)
    lo = im.resize((round(A.nx * B * k), round(A.nz * B * k * SP)), Image.LANCZOS); a = np.asarray(lo, np.float32); hh, ww = a.shape[:2]
    # the map's light and colour, taken from the land both pictures show
    fit = lambda m, r: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)).resize((ww, hh), Image.BOX), np.float32) / 255
    y, x = np.mgrid[0:hh, 0:ww]; u, v = np.round(x + (x0 - M['x']) * k).astype(int), np.round(y + (z0 - M['z']) * k * SP).astype(int); on = (u >= 0) & (v >= 130) & (u < base.shape[1]) & (v < base.shape[0]); land = on & (fit(L.open & ~X.grow(~L.open, 41), 1) > 0.99)
    m, n = a[land].mean(0), base[v[land], u[land]].mean(0); a *= n / m; l = a.mean(2, keepdims=True); a = (l + (a - l) * 0.8 - n.mean()) * 0.85 + n.mean()
    rim = np.minimum(1, np.maximum(0, v * 1.4 / 170)); a *= (0.42 + 0.58 * rim ** 0.7)[..., None]; n = np.asarray(Image.fromarray((X.lumps(A, 60, 11) * 255).astype(np.uint8)).resize((ww, hh)), np.float32) / 255
    al = np.clip((fit(~o['outside'], 46) + 0.5 * (n - 0.5) - 0.3) / 0.36, 0, 1) * (1 - np.clip(fit(L.open, 10) * 3, 0, 1)); j, i = np.nonzero(al > 0.02); s = (slice(max(j.min(), int(-v[0, 0]) if v[0, 0] < 0 else 0), j.max() + 1), slice(i.min(), i.max() + 1))
    Image.fromarray(np.dstack([a, al * 255])[s].clip(0, 255).astype(np.uint8), 'RGBA').save(os.path.join(X.O, f), 'WEBP', quality=84, method=6)
    return dict(f=f, x=round(float(x0 + s[1].start / k), 2), z=round(z0 + s[0].start / k / SP, 2), w=round(float(s[1].stop - s[1].start) / k, 2), h=round(float(s[0].stop - s[0].start) / k / SP, 2))
