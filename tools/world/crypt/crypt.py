# The ruined graveyard and the floors under it, laid out from the table of rooms (방 배치표.json): everything about places and shapes is read from that table, so when it changes this is run again and
# ground, walls, doors, monsters and stairs follow.
#   python tools/world/crypt/crypt.py <방 배치표.json> --art <folder with the finished crypt's rpg/> --floor <folder with the crypt's repeating floors> [--list <file>: what has no picture yet]
#   python tools/world/crypt/crypt.py <방 배치표.json> ... --check          looks the table over and writes nothing
#   python tools/world/crypt/crypt.py <방 배치표.json> ... --break          spoils the table in several ways, one after the other: each has to be noticed
#   python tools/world/crypt/crypt.py <방 배치표.json> ... --check --at "x,z"   looks at the graveyard laid somewhere else than "놓는 자리" says
#   python tools/world/crypt/crypt.py <방 배치표.json> ... --out <folder> --place "x,z"   writes it there as well, into a folder of its own
# Where "놓는 자리" lies on blocks the world has, the graveyard becomes a part of that land (join.py): one road from "가는 길" > "땅" to its mouth instead of the two gates, a sign and a place on the teleporter's list. Set back to a
# place off the land and run again it is as it was. The world's own files are read, never written.
#   --bundles <folder>: where the folders named in crypt5.json "방 묶음" and "층 묶음" lie
#   --out <folder>: writes there instead of rpg/world. --floors "1층=<folder>:<settings>.json": "층 묶음" for this one time (both to try a bundle that is not to be kept)
#   python tools/world/crypt/crypt.py <방 배치표.json> --same               was the region built from this very table?
# Writes rpg/world/crypt5.json (everything the game adds when the region is opened: rpg/region.js), the blocks, pages and floors it names, and tools/world/crypt/crypt5_check.json (doors, rooms and stairs, for
# server/test/dungeon5.test.js). world.json is not touched. Nothing is written when the table does not hold together.
# Pieces that have no picture yet are left out, never drawn: they stand in the table, shut the way, and are listed. "조각 묶음" (single pieces) and "방 묶음" (one whole room) in crypt5.json bring the pictures in.
import copy, hashlib, itertools, json, math, os, random, shutil, sys, tempfile
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import join

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(os.path.join(HERE, '../../../rpg/world')); GD = os.path.normpath(os.path.join(HERE, '../../../server/shared/gamedata.json'))
K, SP = 40.84, math.sin(0.5); B, S = 256, 512; R2 = math.sqrt(0.5); FINE = 8          # a block, its cells; fine squares: an eighth of a metre
# the side of a room a wall stands on: the way along it from left to right on the screen, the way out of the room, and which way it rises there
SIDE = {'왼': ((R2, -R2), (-R2, -R2), 'l'), '오른': ((R2, R2), (R2, -R2), 'r'), '앞왼': ((R2, R2), (-R2, R2), 'r'), '앞오': ((R2, -R2), (R2, R2), 'l')}


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


O = arg('--out', W); os.makedirs(O, exist_ok=True)        # where it is all written


def h01(*a):                                    # a fixed number 0..1 for a place: the same picture is chosen there every time
    v = 2166136261
    for q in a:
        for c in str(q).encode(): v = ((v ^ c) * 16777619) & 0xffffffff
    v ^= v >> 13; v = (v * 0x5bd1e995) & 0xffffffff; v ^= v >> 15; return v / 4294967296


def pick(L, *a): return L[int(h01(*a) * len(L)) % len(L)]


def apart(P, L, same=None, few=()):
    """a picture of L for every place of P, so that no two stones near one another are the same: every second picture of the list is the same stone from another side, or `same` says which stone each picture is of. few: pictures only for one place in ten (stones that fell or broke)"""
    o, same = {}, same or {n: i % 2 for i, n in enumerate(L)}; odd = []
    for p in sorted(P, key=lambda p: h01(*p, 'few')) if few else []:
        if len(odd) < len(P) / 10 and all(math.dist(p, q) > 9 for q in odd): odd.append(p)
    for _ in range(4):                          # later rounds put right what the first could not know
        for x, z in P:
            w = [h01(x, z, i) * 1e-4 + 9 * ((n in few) != ((x, z) in odd)) for i, n in enumerate(L)]
            for (u, v), j in o.items():
                d = (u - x) ** 2 + (v - z) ** 2
                if 0 < d < 400:
                    for i in range(len(L)): w[i] += (1 if i == j else 0.35 if same[L[i]] == same[L[j]] else 0) / d
            o[x, z] = w.index(min(w))
    return {k: L[j] for k, j in o.items()}


def centre(P): return sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)


def grow(m, n): return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(n))) > 0


# ---------------------------------------------------------------- props
class Art:                                      # the finished crypt's props and their pictures
    def __init__(self, root):
        with open(os.path.join(root, 'world/props.json'), encoding='utf8') as f: self.P = json.load(f)['props']
        self.root, self.pg = root, {}

    def pic(self, n):
        s = self.P[n]['s']; i = s[0]
        if i in self.pg: self.pg[i] = self.pg.pop(i)
        else:
            if len(self.pg) > 7: del self.pg[next(iter(self.pg))]            # the eight pages used last are held
            self.pg[i] = np.array(Image.open(os.path.join(self.root, f'world/p{i}.webp')).convert('RGBA'))
        return self.pg[i][s[2]:s[2] + s[4], s[1]:s[1] + s[3]].copy()


def strips(F, x0, w):                           # how near the front edge of its foot is under each 40 points of a picture's width: a fence that runs aslant hides who is behind it and not who is before it
    xs, o = [p[0] for f in F for p in f], []; E = [(a, b) if a[0] <= b[0] else (b, a) for f in F for a, b in zip(f, f[1:] + f[:1])]
    for a in range(0, w, 40):
        b = min(w, a + 40); L = [min(max(xs), max(min(xs), (x0 + a + (b - a) * t / 8) / K)) for t in range(9)]; o.append([a, b, round(max(p[1] + (q[1] - p[1]) * ((x - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 1) for x in L for p, q in E if p[0] - 1e-6 <= x <= q[0] + 1e-6), 2)])
    return dict(st=o) if w > 70 else {}


class Props:
    def __init__(self, C, art):
        self.bundle = Pieces(self, C['조각 묶음']) if C['조각 묶음'] else None; self.C, self.pre, self.p0 = C, C['앞이름'], C['그림 쪽']; self.P, self.pic, self.same, self.files = {}, [], {}, {}; self.A = Art(art); self.W = load(os.path.join(W, 'props.json'))['props']; self.world = set(); self.lit = []; self.late, self.said = set(), {}; self.none = Counter(); self.used = Counter(); self.bowls = {}

    def add(self, n, a, ox, oy, **o):           # ox, oy: the picture's corner from the place it stands on, points
        n = self.pre + n; self.P[n] = dict(b=n, c=o.pop('c', 'stone'), s=[0, 0, 0, a.shape[1], a.shape[0], round(ox, 2), round(oy, 2)], t=round(max(0, o.pop('t', -oy / (K * math.cos(0.5)))), 2), ppm=K, jit=0, **o); self.pic.append((n, a)); return n

    def old(self, n, new=None, **o):            # a piece of the finished crypt, as it is
        new = new or n[3:]; m = self.pre + new
        if m in self.P: return m
        q = self.A.P[n]; e = {k: v for k, v in q.items() if k in ('st', 'poly', 'foot', 'fd', 'lt')}; self.add(new, self.A.pic(n), q['s'][5], q['s'][6], c=q['c'], t=q['t'], **{**e, **o}); return m

    def game(self, n):
        if n in self.P: return n                # one of our own
        assert n in self.W, n; self.world.add(n); return n

    def lamp(self, A, x, z, lt, i, who, lit=None):        # one more of the lit bowls a floor bundle brought, at another place and with a light of its own; the shade at its foot is its own outline laid flat (the others have theirs in the floor's picture). x, z: in the world
        lit = lit or self.lit; n, fl, dx, dz = lit[int(h01(i, 'lamp') * len(lit)) % len(lit)]; m = f"{n}_{'_'.join(f'{v:g}' for v in lt)}"; s = self.P[n]['s']
        if m not in self.P:
            k = n + '_shade'
            if k not in self.P:
                a = Image.fromarray(next(a for q, a in self.pic if q == n)[..., 3]); w, h = round(s[3] * 1.1 / 2), round(s[3] * 0.62 / 2); c = Image.new('L', (w + 16, h + 16)); c.paste(a.resize((w, h), Image.LANCZOS), (8, 8)); c = c.filter(ImageFilter.GaussianBlur(2.6)); b = np.zeros((h + 16, w + 16, 4), np.uint8); b[..., :3] = (8, 7, 6); b[..., 3] = np.asarray(c) * 0.62
                self.add(k[len(self.pre):], b, 0, 0, t=0)
            q = self.P[k]['s']; self.P[m] = {**self.P[n], 'b': m, 'lt': lt, 's': [0, 0, 0, *s[3:]], 'of': n, 'shade': [k, round(s[5] + s[3] / 2 - q[3], 1), round(-q[4] * 1.05, 1)]}
        A.put.append((m, x, z, who)); A.put.append((fl, x + dx, z + dz, who)); return m

    def stones(self, d, tag='grave'):                        # more low headstones, handed over like the town's things (자료.json: 물건 [{이름, 같은 물건, 조각, 그늘}]): {picture: which stone it is}
        o = {}
        for i, q in enumerate(load(os.path.join(d, '자료.json'))['물건']):
            p, = q['조각']; g = q['그늘']; a, b = (Image.open(os.path.join(d, k, e['그림'])).convert('RGBA') for k, e in (('조각', p), ('그늘', g))); assert [*a.size] == p['크기'] and [*b.size] == g['크기'], q['이름']
            b = b.resize([round(v / 2) for v in b.size], Image.LANCZOS)                              # a shadow is kept half as large as it is drawn
            s = self.add(f'{tag}_{i}_shade', np.array(b), 0, 0, t=0); F = p['막는자리들']; more = {} if tag == 'grave' else dict(foot=F, **strips(F, p['밀기'][0], a.size[0])) if F else dict(flat=1, c='floor')
            n = self.add(f'{tag}_{i}', np.array(a), *p['밀기'], shade=[s, *g['밀기']], **(more or dict(foot=F))); o[n] = q['같은 물건']; self.said[q['이름']] = n; tag == 'grave' or self.late.update((s, n))
        return o

    def fire(self, col, L, green, i, day=()):           # a bowl with its flame: (bowl, flame)
        key = (tuple(col), tuple(L)); kinds = self.bowls.setdefault(key, len(self.bowls)); src = pick(['dg_myo_bowl_59', 'dg_myo_bowl_57'], 'bowl', i); b = self.old(src, f'bowl{kinds}_{src[-2:]}', lt=[L[0], L[1], *col, L[2], *day]); f = f"flame_{'g' if green else 'o'}{src[-2:]}"
        if self.pre + f not in self.P:
            fr = []
            for m, q in enumerate(self.A.P[src + '_f0']['an']):
                e = self.A.P[q]; name = f'{f}' + (f'_{m}' if m else ''); sheet = ('g' if green else 'o', tuple(e['s'][:5]))
                if sheet not in self.same:
                    a = self.A.pic(q)
                    if green: v = a[..., :3].astype(float); m3 = v.max(2); a = np.dstack([np.clip(m3 * 0.42 + v[..., 2] * 0.5, 0, 255), np.clip(m3 * 0.95, 0, 255), np.clip(m3 * 0.34 + v[..., 2] * 0.5, 0, 255), a[..., 3]]).astype(np.uint8)
                    self.same[sheet] = self.add(name, a, e['s'][5], e['s'][6], t=0)
                else: self.P[self.pre + name] = {**self.P[self.same[sheet]], 'b': self.pre + f, 's': [0, 0, 0, e['s'][3], e['s'][4], e['s'][5], e['s'][6]], 'of': self.same[sheet]}
                self.P[self.pre + name]['t'] = 0; fr.append(self.pre + name)
            self.P[self.pre + f].update(an=fr, ant=self.A.P[src + '_f0'].get('ant', 80))
        return b, self.pre + f

    def num(self, i):                           # the number of its page i. 1000 to 3900 are those of ownpages.py, and the game counts no further than 3999: after 999 comes 3901
        i += self.p0
        if i > 999: i += 2901
        if i > 3999: sys.exit('그림 쪽이 너무 많습니다')
        return i

    def pages(self, where={}):                  # everything on shelves 2048 points wide. where: the part of a floor a picture stands in, if it stands nowhere else: those of one part lie together, on pages half as high, so that a screen needs few of them. A page is written as soon as it is full
        PW, out, cur, was, ph, todo = 2048, [], None, 0, {}, sorted(self.pic, key=lambda q: (q[0] in self.late, where.get(q[0], -1), -q[1].shape[0]))[::-1]; self.pic = []; last = 0

        def full():
            if out and 'a' in out[-1]: i = self.num(len(out) - 1); a = out[-1].pop('a'); Image.fromarray(a[:out[-1]['e']]).save(os.path.join(O, f'p{i}.webp'), 'WEBP', quality=88, method=6, alpha_quality=95); ph[str(i)] = out[-1]['e']
        while todo:
            n, a = todo.pop()
            h, w = a.shape[:2]; far = where.get(n, -1) >= 0; PH = 1024 if far else 2048
            if far and not was: cur, was = None, 1
            if n in self.late and not last: cur, last = None, 1          # pictures added later stand on pages of their own behind all the others, which stay as they are
            if w > PW: full(); out.append(dict(a=a, e=h)); self.P[n]['s'][0:3] = [self.num(len(out) - 1), 0, 0]; cur = None; continue   # one wider than a page is a page of its own
            if cur is None or (cur['x'] + w > PW or cur['y'] + h > PH) and cur['y'] + cur['h'] + 2 + h > PH: full(); cur = dict(a=np.zeros((PH, PW, 4), np.uint8), x=0, y=0, h=0); out.append(cur)
            if cur['x'] + w > PW or cur['y'] + h > PH: cur['y'] += cur['h'] + 2; cur['x'] = cur['h'] = 0
            cur['a'][cur['y']:cur['y'] + h, cur['x']:cur['x'] + w] = a; self.P[n]['s'][0:3] = [self.num(len(out) - 1), cur['x'], cur['y']]; cur['x'] += w + 2; cur['h'] = max(cur['h'], h); cur['e'] = cur['y'] + cur['h']
        full()
        for n, e in self.P.items():
            if 'of' in e: q = self.P[e.pop('of')]['s']; e['s'][0] = q[0]; e['s'][1] += q[1]; e['s'][2] = q[2]
        under = set()
        for e in [e for e in self.P.values() if 'shade' in e]: s, x, y = e.pop('shade'); e['sh'] = [*self.P[s]['s'][:5], x, y]; under.add(s)
        for n in under: del self.P[n]
        for f, b in self.files.items():
            with open(os.path.join(O, f), 'wb') as h: h.write(b)
        return ph


# ---------------------------------------------------------------- one area: its cells, its things, its blocks
class Area:
    def __init__(self, name, bi, bj, box, at=None, edge=34):   # box: x0, z0, x1, z1 of the table's own metres. at: where the table's 0, 0 lies in the world (its blocks follow, with edge metres to spare round the box); without it the box lies in the middle of its blocks
        self.name = name; w, h = box[2] - box[0], box[3] - box[1]
        if at: self.ox, self.oz = at; bi, bj = (math.floor((at[m] + box[m] - edge) / B) for m in (0, 1)); self.nx, self.nz = math.floor((at[0] + box[2] + edge) / B) - bi + 1, math.floor((at[1] + box[3] + edge) / B) - bj + 1
        else: self.nx, self.nz = math.ceil((w + 24) / B), math.ceil((h + 24) / B); self.ox = bi * B + round((self.nx * B - w) / 2 - box[0]); self.oz = bj * B + round((self.nz * B - h) / 2 - box[1])
        self.bi, self.bj = bi, bj; self.gx, self.gz = self.nx * S, self.nz * S; self.put = []; self.rows = []; self.warn = []; self.bundled = []; self.walls = {}; self.end = None      # end: the middle of stairs that lie under fallen stones
        self.F = FINE // 2; self.fw, self.fh = self.gx * self.F, self.gz * self.F

    def at(self, p): return [round(self.ox + p[0], 2), round(self.oz + p[1], 2)]

    def mask(self): return Image.new('L', (self.fw, self.fh))

    def draw(self, im, poly, v=255):            # a shape in metres onto the fine squares
        f = FINE; ImageDraw.Draw(im).polygon([((x + self.ox - self.bi * B) * f - 0.5, (z + self.oz - self.bj * B) * f - 0.5) for x, z in poly], fill=v)

    def disc(self, im, x, z, r, v=255): self.draw(im, [(x + math.cos(a * math.pi / 12) * r, z + math.sin(a * math.pi / 12) * r) for a in range(24)], v)

    def cells(self, im, part=0.4): a = np.asarray(im, np.uint8).reshape(self.gz, self.F, self.gx, self.F).mean((1, 3)) / 255; return a >= part

    def cell(self, x, z): return int((z + self.oz - self.bj * B) * 2), int((x + self.ox - self.bi * B) * 2)

    def place(self, n, x, z, own=None): self.put.append((n, self.ox + x, self.oz + z, own))


def flood(op, seeds):
    seen = np.zeros_like(op); st = [s for s in seeds if op[s]]
    for s in st: seen[s] = True
    H, V = op.shape
    while st:
        j, i = st.pop()
        for q in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= q[0] < H and 0 <= q[1] < V and op[q] and not seen[q]: seen[q] = True; st.append(q)
    return seen


def free_at(A, seen, p, r=3):                   # the place nearest to p with r open cells all round it: where one can arrive
    j, i = A.cell(*p)
    for q in sorted(((a, b) for a in range(-24, 25) for b in range(-24, 25)), key=lambda q: q[0] ** 2 + q[1] ** 2):
        w = seen[max(0, j + q[0] - r):j + q[0] + r + 1, max(0, i + q[1] - r):i + q[1] + r + 1]
        if w.size == (2 * r + 1) ** 2 and w.all(): return p if q == (0, 0) else ((i + q[1]) / 2 + 0.25 + A.bi * B - A.ox, (j + q[0]) / 2 + 0.25 + A.bj * B - A.oz)
    return None


def reach(op, seeds):                           # cells the game's own way-finding can use have open neighbours on all four sides; what lies further than one step from those is shut (as dungeon.py)
    o = np.pad(op, 1); nav = o & np.roll(o, 1, 0) & np.roll(o, -1, 0) & np.roll(o, 1, 1) & np.roll(o, -1, 1); nav = flood(nav, [(j + 1, i + 1) for j, i in seeds]); s = nav | np.roll(nav, 1, 0) | np.roll(nav, -1, 0) | np.roll(nav, 1, 1) | np.roll(nav, -1, 1); return (s & o)[1:-1, 1:-1]


def quad(p, u, a, b, n, t0, t1): return [(p[0] + u[0] * q + n[0] * t, p[1] + u[1] * q + n[1] * t) for q, t in ((a, t0), (b, t0), (b, t1), (a, t1))]


# the walls of one list: what they shut, and the picture of each piece where there is one. T: how thick a high wall and a low one are; doors: how much of an opening lets one through; skip: rooms with pictures of their own
def lay_walls(A, PR, lines, shut, doors, T, skip=(), own=lambda p: False):      # own: places whose pictures come with a bundle of the whole floor
    for wi, w in enumerate(lines):
        u, out, _ = SIDE[w['변']]; t = T[0] if w['높이'].startswith('높은') else T[1]; who = w['임자']
        for qi, q in enumerate(w['조각들']):
            half = q['칸'] * T[2] / 2; c = q['가운데']; line = [*A.at(c), round(half * R2, 2), 1 if u[1] > 0 else -1]
            if who in skip: A.walls[wi, qi] = line                                               # the pieces that have a picture
            a = (c[0] - u[0] * half, c[1] - u[1] * half); d = min(doors, key=lambda d: math.dist(d['가운데'], c), default=None); d = d if d and math.dist(d['가운데'], c) < 1.5 else None
            if d and (who in skip or own(c) and not d.get('계단')):                                # what comes with pictures of its own says itself how wide its ways in are
                if own(c): A.walls[wi, qi] = line
                continue
            if d is None and ('여는것' not in q or A.end and math.dist(A.end, c) < 1.5): who in skip or A.draw(shut, quad(a, u, -0.2, 2 * half + 0.2, out, 0, t))
            elif d is None: A.warn.append(f"{A.name} {who} {q['조각']} {c}: 여는 자리에 맞는 문이나 계단이 표에 없음")
            else:
                j = max(0, half - d['폭'] / 2)
                if j > 0.05: A.draw(shut, quad(a, u, -0.1, j, out, 0, t)); A.draw(shut, quad(a, u, 2 * half - j, 2 * half + 0.1, out, 0, t))
            if own(c): A.walls[wi, qi] = line; continue
            if who in skip: continue
            put = PR.bundle.get(q['조각'], w['변'], q.get('그림')) if PR.bundle else None
            if put: put(A, c, who); A.walls[wi, qi] = line
            else: PR.none[A.name, '벽', q.get('그림') or q['조각'], w['변']] += q['칸']


def furnish(A, PR, L, shut, skip=(), own=lambda p: False):           # what stands along the walls: only what the finished crypt has a picture of (crypt5.json "세간")
    for s in L:
        c = centre(s['둘레']); who = s.get('방')
        if who in skip or own(c): continue
        if s.get('막음'): A.draw(shut, s['둘레'])
        put = PR.bundle.get(s['물건'], s.get('벽') or '') if PR.bundle else None
        if put: put(A, c, who); PR.used[A.name, s['물건'] + ' (받은 조각)'] += 1; continue
        names = PR.C['세간'].get(s['물건'])
        if names is None: PR.none[A.name, '세간', s['물건'], ''] += 1; continue
        if isinstance(names, dict): names = names['/' if s.get('벽') in ('왼', '앞오') else '\\']
        q = s['둘레']; long_ = max(math.dist(q[0], q[1]), math.dist(q[1], q[2])); go = 1 if math.dist(q[0], q[1]) >= math.dist(q[1], q[2]) else 0; d = ((q[1][0] - q[0][0]) if go else (q[2][0] - q[1][0]), (q[1][1] - q[0][1]) if go else (q[2][1] - q[1][1])); n = max(1, int(long_ / 2.4)) if s.get('막음') else 1
        for m in range(n):                      # a long place is filled along its length
            t = (m + 0.5) / n - 0.5; src = 'dg_myo_' + pick(names, c, m); f = PR.A.P[src].get('foot') or [[[0, 0]]]; fx, fz = centre([p for r in f for p in r]); A.place(PR.old(src), c[0] + d[0] * t - fx, c[1] + d[1] * t - fz, who); PR.used[A.name, s['물건']] += 1


def lift_maps(A, PR):                           # how far below each point its feet lie, 1024 x 512 to a block (h_*.webp, LIGHT.md), in points of 26.83 a metre: only where the thing's picture is, not in the empty corners round it, and along a wall that runs aslant without steps
    H = np.zeros((A.nz * 512, A.nx * 1024), np.float32); K0 = 26.83; pics = dict(PR.pic); at = (np.arange(4) + 0.5) / 4
    for n, x, z, _ in sorted(A.put, key=lambda q: q[2]):
        e = PR.P.get(n)
        if not e or any(e.get(q) for q in ('flat', 'gl', 'im', 'add', 'an')) or e['c'] not in ('wall', 'stone', 'gate'): continue
        px, py = x - A.bi * B, z - A.bj * B; s = e['s']; k = e.get('ppm', K); a = pics[e.get('of', n)][:s[4], s[1]:s[1] + s[3], 3] > 127
        i = np.arange(max(0, int((px + s[5] / k) * 4)), min(H.shape[1], int((px + (s[5] + s[3]) / k) * 4) + 1)); j = np.arange(max(0, int((py + s[6] / k / SP) * 2)), min(H.shape[0], int((py + (s[6] + s[4]) / k / SP) * 2) + 1))
        if not len(i) or not len(j): continue
        u = np.floor(((i[:, None] + at) / 4 - px) * k - s[5]).astype(int).ravel(); v = np.floor(((j[:, None] + at) / 2 - py) * k * SP - s[6]).astype(int).ravel(); ok = ((v >= 0) & (v < a.shape[0]))[:, None] & ((u >= 0) & (u < a.shape[1]))[None]
        on = (a[v.clip(0, a.shape[0] - 1)[:, None], u.clip(0, a.shape[1] - 1)[None]] & ok).reshape(len(j), 4, len(i), 4).mean((1, 3)) >= 0.5; st = e.get('st') or [[0, s[3], 0]]
        foot = py + np.interp(((i + 0.5) / 4 - px) * k - s[5], [(q[0] + q[1]) / 2 for q in st], [q[2] for q in st]); h = ((foot[None] - (j[:, None] + 0.5) / 2) * K0 * SP).clip(0); H[j[0]:j[-1] + 1, i[0]:i[-1] + 1][on] = h[on]
    return np.minimum(H, 255).astype(np.float16)


# writes the blocks of an area. zone: cells → number of the zone in this region (1..), kind: what the ground is
def write(A, PR, names, zone, seen, outside, kind, fl, amounts, dark, tone):
    out = {}; lift = A.lift
    for bj in range(A.nz):
        for bi in range(A.nx):
            k = f'{A.bi + bi}_{A.bj + bj}'; s = (slice(bj * S, bj * S + S), slice(bi * S, bi * S + S)); d = np.zeros((S, S, 3), np.uint8); d[..., 0] = np.where(seen[s], 0, np.where(outside[s], 3, 1)); d[..., 1] = zone[s]; d[..., 2] = np.where(outside[s], 15 if dark else 3, kind)
            Image.fromarray(d).save(os.path.join(O, f'd_{k}.png'), optimize=True)
            m = np.zeros((257 * math.ceil((len(fl) - 1) / 3), 257, 3), np.uint8)
            for i, a in enumerate(amounts): m[257 * (i // 3):257 * (i // 3) + 257, :, i % 3] = np.where(a > 250, 255, a // 12 * 12)[bj * B:bj * B + 257, bi * B:bi * B + 257]
            Image.fromarray(m).save(os.path.join(O, f'x_{k}.webp'), 'WEBP', lossless=True, method=6)
            h = lift[bj * 512:bj * 512 + 512, bi * 1024:bi * 1024 + 1024]; has = h.max() > 0
            if has: Image.fromarray(np.repeat((h / 4 + 0.5).astype(np.uint8)[..., None] * 4, 3, 2)).save(os.path.join(O, f'h_{k}.webp'), 'WEBP', lossless=True, method=6)
            elif os.path.exists(os.path.join(O, f'h_{k}.webp')): os.remove(os.path.join(O, f'h_{k}.webp'))
            g = tone(slice(bj * S, bj * S + S), slice(bi * S, bi * S + S)); Image.fromarray(g).resize((512, 256), Image.BOX).save(os.path.join(O, f'g_{k}.webp'), 'WEBP', quality=60, method=6)
            o = [(names.setdefault(n, len(names)), round((x - (A.bi + bi) * B) * 16), round((z - (A.bj + bj) * B) * 16)) for n, x, z, _ in A.put if math.floor(x / B) == A.bi + bi and math.floor(z / B) == A.bj + bj]
            np.array(o, '<i2').reshape(-1).tofile(os.path.join(O, f'o_{k}.bin')); out[k] = [len(o), [], {'fl': fl}, *([1] if has else [])]
    return out


def soft(A, cells, r):                          # cells of half a metre → amounts 0..255 a metre apart, with one row and column to spare
    im = Image.fromarray((cells * 255).astype(np.uint8)); im = im.resize((A.nx * B, A.nz * B), Image.BOX); a = np.asarray(im, np.float32)
    for _ in range(r): p = np.pad(a, 1, 'edge'); a = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 4 * p[1:-1, 1:-1]) / 8
    p = np.pad(a, ((1, 1), (1, 1)), 'edge'); return ((p[:-1, :-1] + p[1:, :-1] + p[:-1, 1:] + p[1:, 1:]) / 4 + 0.5).clip(0, 255)


def lumps(A, m, seed):                          # wide soft patches 0..1, about m metres across
    h, w = A.nz * B + 1, A.nx * B + 1; r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32)
    for q, k in ((m, 0.65), (m / 2.7, 0.35)): n = r.random((int(h / q) + 3, int(w / q) + 3), np.float32); o += k * np.asarray(Image.fromarray(n).resize((int((int(w / q) + 3) * q), int((int(h / q) + 3) * q)), Image.BICUBIC))[:h, :w]
    return o


# ---------------------------------------------------------------- who lives there
def numbers(C):                                 # HP, attack, experience and coin: the middle of the monsters of the same level the game has now (up to Lv25: those that stand in the world as it is)
    G = load(GD); MT = G['MT']; wd = load(os.path.join(W, 'world.json')); here = {k for z in wd['zones'] for k in z.get('m') or []}; mean = lambda d: d[0] * (d[1] + 1) / 2 + d[2]
    med = lambda v: (lambda s: (s[(len(s) - 1) // 2] + s[len(s) // 2]) / 2)(sorted(v)); table = {}

    def row(lv, el):
        def of(l): return [T for k, T in MT.items() if not T['boss'] and not T['ani'] and not T['dragon'] and T['exp'] > 0 and T['lv'] == l and bool(T.get('fst')) == el and (k in here if lv <= 25 else True) and k[0] in 'wxh']
        for r in range(5):
            L = [T for l in range(lv - r, lv + r + 1) if (l <= 25) == (lv <= 25) for T in of(l)]
            if len(L) >= (3 if r == 0 else 1): break                                              # fewer than three of that level: those one level up and down count too
        q = dict(lv=lv, hp=med([T['hp'] / (T['tank'] or 1) for T in L]), exp=med([T['exp'] for T in L]), gold=med([T['gold'] for T in L]), ac=med([T['ac'] for T in L]), hitB=med([T['hitB'] for T in L]), hit=med([mean(T['dmg']) for T in L]), of=[T['name'] for T in L])
        if lv >= 31: d = [2, 8, round(q['hit'] - 9)]
        else: d = [2, 6, round(q['hit'] - 7)]
        q['dmg'] = d; return q
    return G, lambda lv, el: table.setdefault((lv, el), row(lv, el)), table


def monsters(C, D):
    G, row, table = numbers(C); lv, star = {}, {}
    for F in D['층'] + [D['묘지']]:
        for m in F['몬스터']:
            n = m['이름'].rstrip('*'); star[n] = m['이름'].endswith('*'); assert lv.setdefault(n, m['레벨']) == m['레벨'], n
    mt = {}
    for n, q in C['몬스터'].items():
        if n not in lv: continue
        k, el, T = q['열쇠'], star[n], G['MT'].get(q['열쇠']); r = row(lv[n], el); tank = (T or {}).get('tank') or 0
        e = dict(name=n, lv=lv[n], hp=round(r['hp'] * (tank or 1)), exp=round(r['exp']), gold=round(r['gold']), dmg=r['dmg'], ac=round(r['ac']), hitB=round(r['hitB']), tank=tank, **({'fst': 1} if el else {}))
        e['aggro'] = 3.2 if el else 0 if T is None or T.get('fst') else T['aggro']; e['ag0'] = 3.2
        if T is None: e.update(q['새로'], new=1)
        else:
            if T['lv'] >= e['lv']: e.update(exp=min(e['exp'], T['exp']), gold=min(e['gold'], T['gold']))   # one that comes down to this level gives no more than it does now
            e['gc'] = 0 if T['gc'] == 4 else T['gc']                                              # 4: the small coin of the beasts up to Lv15
            if T['name'] != n: e['n0'] = T['name']
            if T.get('mr') is not None: e['mr'] = T['mr'] + math.floor(e['lv'] / 2 + 0.5) - math.floor(T['lv'] / 2 + 0.5)   # half the level, and what its kind has over that
        if '경험치 몫' in q: e['exp'] = round(e['exp'] * q['경험치 몫'])
        e.update(q.get('고침', {}))                                                              # its own numbers in place of the middle ones
        mt[k] = e
    U = C['층'].get('우두머리방')
    if U: mt[U['열쇠']] = dict(U['속성'])                                    # elt: 0 none, 1 fire, 2 water, 3 wind, 4 earth. sil: 1 - silver hurts it more. All its other numbers are the game's own
    return mt, table, {q['열쇠']: q['드랍'] for n, q in C['몬스터'].items() if '드랍' in q and n in lv}, G


def classes(rooms, kinds, want, human, least=0.4, sh=(70, 20, 10)):   # which kinds are 상 · 중 · 하: the sorting whose draw, room by room, comes nearest to the table's own shares, with `least` of them or more that carry coin (crypt5.json "루엔 몫")
    best = None; n = len(kinds)
    for code in range(3 ** n):
        c = [code // 3 ** i % 3 for i in range(n)]
        if len(set(c)) < min(3, n): continue
        got = dict.fromkeys(kinds, 0.0)
        for here, num in rooms:
            q = [[k for k, v in zip(kinds, c) if v == i and k in here] for i in range(3)]; s = sum(sh[i] for i in range(3) if q[i])
            for i in range(3):
                for k in q[i]: got[k] += num * sh[i] / s / len(q[i])
        t = sum(got.values()); got = {k: v / t for k, v in got.items()}; men = sum(v for k, v in got.items() if human[k]); e = sum((got[k] - want[k]) ** 2 for k in kinds) + (max(0, least - men) * 3) ** 2 + (men < least - 0.005)
        if best is None or e < best[0] - 1e-9: best = (e, c, got, men)
    return [[k for k, v in zip(kinds, best[1]) if v == i] for i in range(3)], best[2], best[3]


def clear(A, op, L):                            # the cells without those of some shapes
    if not L: return op
    im = A.mask()
    for P in L: A.draw(im, P)
    return op & ~grow(A.cells(im, 0.1), 5)


def inside(P, p): return sum((a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(P, P[1:] + P[:1])) % 2 == 1


def aside(A, seen, L, lost):                    # things set down later (set_down) move nobody, but who would stand in one or right at it: that one takes the nearest open place
    if getattr(A, 'late', None) is None or not A.late.any(): return L, lost
    o = ~grow(~seen, 5); near = grow(A.late, 5); o2 = []
    for x, z, k in L:
        p = x - A.ox, z - A.oz; j, i = A.cell(*p)
        if near[j, i] and not o[j, i]: a, b = min(((a, b) for a in range(-14, 15) for b in range(-14, 15) if o[j + a, i + b]), key=lambda q: q[0] ** 2 + q[1] ** 2); x, z = A.at((p[0] + b / 2, p[1] + a / 2))
        o2.append([x, z, k])
    return o2, lost


def spread(A, op, groups, calm, seed):          # a place for every monster of the table: inside its group's circle, clear of walls, a little apart from each other
    rnd = random.Random(seed); o = op.copy()
    for _ in range(2): p = np.pad(o, 1); o = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    L, lost = [], 0
    for g, kinds in groups:
        cx, cz, r = *g['가운데'], g['반지름_m']; mine = []
        for _ in range(g['마리']):
            for t in range(400):
                a, d = rnd.random() * 6.2832, r * (1 + t / 400) * math.sqrt(rnd.random()); x, z = cx + math.cos(a) * d, cz + math.sin(a) * d; j, i = A.cell(x, z)
                if not (0 <= j < o.shape[0] and 0 <= i < o.shape[1] and o[j, i]) or any(math.hypot(x - c[0], z - c[1]) < c[2] + 4 for c in calm): continue
                if any(math.hypot(x - q[0], z - q[1]) < 1.7 * (1 - t / 500) for q in mine): continue
                mine.append((x, z)); L.append([*A.at((x, z)), kinds]); break
            else: lost += 1
    return L, lost


# ---------------------------------------------------------------- the rooms' own pictures, when they come
def lit(C, q): L = C['층']; d = round(max(0.08, L['가장 어두운 곳'] * q['어둡기 비']), 2); return dict(amb=q.get('화면 바탕빛') or q.get('바탕빛') or [round(d * v / L['빛 고른 비'][1], 3) for v in L['빛 고른 비']], min=d, me=L['주인공 둘레'], hero=L['내 둘레 빛'], body=L['내 둘레 사람'] + ([q['몸의 빛깔 덜기']] if '몸의 빛깔 덜기' in q else []))      # one number for all of them: how dark the first floor is. The others go by it. 화면 바탕빛: what the page lays over the floor; 바탕빛: the light the wet places of a bundle were worked out for


def bring(PR, t, tag):                          # the props dungeon.py made in a folder of its own: (their names there, in order; what they are called here)
    J = load(os.path.join(t, 'props.json')); L = list(J['props']); pg = [np.array(Image.open(os.path.join(t, f'p{i}.webp')).convert('RGBA')) for i in range(J['pages'])]; ren = {n: f'{PR.pre}{tag}_{n.replace("둘째길", "way2")}' for n in L}; frames = {q for e in J['props'].values() for q in e.get('an', [])}; kinds = {}
    for n in L:
        e = J['props'][n]; s = e['s']; m = ren[n]
        if 'im' in e: f = f'q_{m}.webp'; PR.P[m] = {k: v for k, v in {**e, 'b': m, 'im': f}.items() if k != 'dg'}; PR.files[f] = open(os.path.join(t, e['im']), 'rb').read(); continue
        a = pg[s[0]][s[2]:s[2] + s[4], s[1]:s[1] + s[3]]; key = (tag, *s[:5])
        if n not in frames:                     # the same picture with the same foot in another place is the same thing (to a quarter of a point)
            kind = json.dumps([key, round(s[5] * 4), round(s[6] * 4), [[*q[:2], round(q[2], 1)] for q in e.get('st', [])], [[[round(v, 1) for v in p] for p in q] for q in e.get('foot', [])], *(e.get(k) for k in ('fd', 'lt', 'c', 'smk', 'flat', 'add', 'gw'))])
            if kind in kinds: ren[n] = kinds[kind]; continue
            kinds[kind] = m
        if key in PR.same: PR.P[m] = {**e, 's': [0, 0, 0, *s[3:]], 'of': PR.same[key]}
        else: PR.P[m] = {**e, 's': [0, 0, 0, *s[3:]]}; PR.pic.append((m, a)); PR.same[key] = m
        PR.P[m].pop('dg', None); PR.P[m]['b'] = ren.get(e['b'], m)
        if 'an' in e: PR.P[m]['an'] = [ren[q] for q in e['an']]
        if 'gw' in e: PR.P[m]['gw'] = {**e['gw'], 'of': ren[e['gw']['of']]}
    return L, ren


def read_bundle(cfg, C2):                       # what is below, kept from one building to the next (--cache <folder>) as long as the bundles, what is asked of them and the tool that reads them are the same
    if not arg('--cache'): return read_bundle_(baked_again(cfg), C2)
    h = hashlib.sha1(json.dumps([cfg, C2], ensure_ascii=False, sort_keys=True).encode()); h.update(open(os.path.join(HERE, '..', 'dungeon.py'), 'rb').read()); h.update(open(__file__, 'rb').read().split(b'\ndef read_bundle_(')[1].split(b'\ndef ')[0])
    for n in [cfg['묶음'], *([cfg['바닥만']] if cfg.get('바닥만') else []), *cfg.get('바꾼 그림', []), *cfg.get('다시 구운 조각', []), *cfg.get('얹는 묶음', [])]:
        for d, ds, fs in os.walk(os.path.join(arg('--bundles', ''), n)):
            ds.sort()
            for f in sorted(fs): q = os.stat(os.path.join(d, f)); h.update(f'{n}/{f} {q.st_size} {int(q.st_mtime)}'.encode())
    k = os.path.join(arg('--cache'), h.hexdigest()[:16])
    if not os.path.exists(k):
        t = read_bundle_(baked_again(cfg), C2); shutil.rmtree(k + '_', ignore_errors=True); shutil.copytree(t, k + '_', ignore=shutil.ignore_patterns('src')); shutil.rmtree(t); os.rename(k + '_', k); print('읽음', cfg['묶음'], flush=True)
    return shutil.copytree(k, os.path.join(tempfile.mkdtemp(prefix='room_', dir=cfg.get('임시') or arg('--tmp')), 'b'))


def baked_again(cfg):                           # '다시 구운 조각': a thing handed over again in another size ('바뀐 자료.json'), with the ground its old shade was baked into. That ground was made before '바꾼 그림': only what lies round the thing is taken from it
    if not cfg.get('다시 구운 조각'): return cfg
    from PIL import ImageChops, ImageFilter
    b = arg('--bundles', ''); src = os.path.join(tempfile.mkdtemp(prefix='room_', dir=cfg.get('임시') or arg('--tmp')), 'src'); base = os.path.join(b, cfg['묶음']); shutil.copytree(base, src); own = os.path.join(src, '던전 자료.json'); a = load(own)
    for n in cfg.get('바꾼 그림', []):
        for d in ('바닥', '조각'):
            for g in os.listdir(os.path.join(b, n, d)) if os.path.isdir(os.path.join(b, n, d)) else []:
                if not os.path.exists(os.path.join(src, d, g)): sys.exit(f'{n}: 이름이 없는 그림 {g}')
                shutil.copyfile(os.path.join(b, n, d, g), os.path.join(src, d, g))
    for n in cfg['다시 구운 조각']:
        E = load(os.path.join(b, n, '바뀐 자료.json')); box = []
        for e in E['바뀐 조각']:
            q = [o for o in a['조각'] if o['그림'] == e['그림'] and (o['x'], o['z']) == (e['x'], e['z'])]
            if len(q) != 1 or q[0]['막는자리'] != e['막는자리'] or list(Image.open(os.path.join(b, n, '조각', e['그림'])).size) != e['크기']: sys.exit(f"{n}: 맞지 않는 조각 {e['이름']}")
            o = q[0]; box.append([min(o['왼쪽 위(점)'][i], e['왼쪽 위(점)'][i]) - 40 for i in (0, 1)] + [max(k['왼쪽 위(점)'][i] + k['크기'][i] for k in (o, e)) + 40 for i in (0, 1)]); o.update({k: e[k] for k in ('왼쪽 위(점)', '밀기', '크기')}); shutil.copyfile(os.path.join(b, n, '조각', e['그림']), os.path.join(src, '조각', e['그림']))
        at = {os.path.basename(g['그림']): g['왼쪽 위(점)'] for g in a['바닥']}; done = 0
        for f in E['바뀐 바닥']:
            g = os.path.basename(f); X, Y = at[g]; was, new, now = (Image.open(os.path.join(r, '바닥', g)).convert('RGBA') for r in (base, os.path.join(b, n), src)); m = ImageChops.difference(was.convert('RGB'), new.convert('RGB')).convert('L').point(lambda v: 255 * (v > 7)); near = Image.new('L', m.size)
            for q in box: near.paste(255, (q[0] - X, q[1] - Y, q[2] - X, q[3] - Y))
            m = ImageChops.multiply(m, near).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(2.5)); done += bool(m.getbbox())
            out = Image.composite(new, now, m); out.putalpha(now.getchannel('A')); out.save(os.path.join(src, '바닥', g), lossless=True)
        if done != len(E['바뀐 바닥']): sys.exit(f'{n}: 둘레에 바뀐 데가 없는 바닥')
        print('다시 구운 조각', n, len(E['바뀐 조각']), '바닥', done, flush=True)
    with open(own, 'w', encoding='utf8') as q: json.dump(a, q, ensure_ascii=False)
    return {**cfg, '묶음': src, '바꾼 그림': []}


def read_bundle_(cfg, C2):                      # tools/world/dungeon.py reads a bundle into an empty world: the folder that holds it
    sys.path.insert(0, os.path.join(HERE, '..')); import dungeon
    t = tempfile.mkdtemp(prefix='room_', dir=cfg.get('임시') or arg('--tmp')); keep = dungeon.W, sys.argv; f = os.path.join(t, 'config.json')
    json.dump({'zones': [], 'blocks': {}, 'view': {'PPM': 26.83}}, open(os.path.join(t, 'world.json'), 'w')); json.dump({'props': {}, 'pages': 0, 'ph': []}, open(os.path.join(t, 'props.json'), 'w')); json.dump(C2, open(f, 'w', encoding='utf8'), ensure_ascii=False)
    src = os.path.join(arg('--bundles', ''), cfg['묶음'])
    if cfg.get('바닥만'):                       # a later hand-over that brings the ground alone: laid over the bundle, in a folder of our own. Its table has to say the same of everything else
        new = os.path.join(arg('--bundles', ''), cfg['바닥만']); a, b = load(os.path.join(src, '던전 자료.json')), load(os.path.join(new, '던전 자료.json')); off = [k for k in {*a, *b} - {'바닥', '젖은 자리의 비친 빛(더하기)'} if a.get(k) != b.get(k)]
        if off: sys.exit(f"{cfg['바닥만']}: 바닥 말고도 다른 칸 {off}")
        shutil.copytree(src, os.path.join(t, 'src')); src = shutil.copytree(new, os.path.join(t, 'src'), dirs_exist_ok=True)
    for n in cfg.get('바꾼 그림', []):          # pictures handed over again, of the ground and of things: in the place of those of the same name. Only that: the name has to be there, and the size the same
        new = os.path.join(arg('--bundles', ''), n); src == os.path.join(t, 'src') or shutil.copytree(src, os.path.join(t, 'src')); src = os.path.join(t, 'src'); got = [os.path.join(d, g) for d in ('바닥', '조각') if os.path.isdir(os.path.join(new, d)) for g in sorted(os.listdir(os.path.join(new, d)))]
        bad = [g for g in got if not os.path.exists(os.path.join(src, g)) or Image.open(os.path.join(src, g)).size != Image.open(os.path.join(new, g)).size]
        if bad or not got: sys.exit(f'{n}: 이름이 없거나 크기가 다른 그림 {len(bad)}/{len(got)} {bad[:5]}')
        for g in got: shutil.copyfile(os.path.join(new, g), os.path.join(src, g))
        print('바꾼 그림', n, len(got), flush=True)
    for i, n in enumerate(cfg.get('얹는 묶음', [])):       # things handed over apart, that are taken off again some day ('막음 자료.json'): pieces, what they shut, and a shade that goes into the ground
        new = os.path.join(arg('--bundles', ''), n); E = load(os.path.join(new, '막음 자료.json')) if os.path.exists(os.path.join(new, '막음 자료.json')) else {'조각': load(os.path.join(new, '더할 조각.json'))}; i or src == os.path.join(t, 'src') or shutil.copytree(src, os.path.join(t, 'src')); src = os.path.join(t, 'src'); shutil.copytree(os.path.join(new, '조각'), os.path.join(src, '조각'), dirs_exist_ok=True); own = os.path.join(src, '던전 자료.json'); a = load(own)
        a['조각'] += E['조각']; a['그림 없이 막는 자리'] += E.get('그림 없이 막는 자리', []); e = E.get('바닥 그늘')
        if not e:                           # pieces alone ('더할 조각.json')
            with open(own, 'w', encoding='utf8') as q: json.dump(a, q, ensure_ascii=False)
            continue
        G = Image.open(os.path.join(new, e['그림'])).convert('RGBA'); X, Y = e['왼쪽 위(점)']; w, h = G.size
        for q in a['바닥']:
            (x, y), (w1, h1) = q['왼쪽 위(점)'], q['크기']
            if x < X + w and x + w1 > X and y < Y + h and y + h1 > Y: g = os.path.join(src, q['그림']); im = Image.open(g).convert('RGBA'); al = im.getchannel('A'); im.paste(G, (X - x, Y - y), G); im.putalpha(al); im.save(g, 'WEBP', lossless=True, exact=True)
        with open(own, 'w', encoding='utf8') as q: json.dump(a, q, ensure_ascii=False)
    try: dungeon.W, sys.argv = t, ['dungeon.py', f, src, '--art', os.path.join(HERE, '../../../rpg')]; dungeon.main()
    finally: dungeon.W, sys.argv = keep
    return t


def room_bundle(A, PR, cfg, tag, shut, ground, room, more):
    """one room handed over whole (던전 자료.json): its middle on the room's"""
    C2 = load(os.path.join(HERE, '..', 'dungeons', cfg['설정'])); C2.update(블록=[40, 64], 가운데=[128, 128], **more); t = read_bundle(cfg, C2)
    P0 = 40 * B + 128, 64 * B + 128; cx, cz = cfg.get('자리') or centre(room['둘레']); w2 = load(os.path.join(t, 'world.json')); L, ren = bring(PR, t, tag)
    for k in w2['blocks']:
        bi, bj = map(int, k.split('_')); o = np.fromfile(os.path.join(t, f'o_{k}.bin'), '<i2').reshape(-1, 3); d = np.array(Image.open(os.path.join(t, f'd_{k}.png')))
        for i, x, z in o.tolist(): A.put.append((ren[L[i]], A.ox + cx + bi * B + x / 16 - P0[0], A.oz + cz + bj * B + z / 16 - P0[1], room['열쇠']))
        jj, ii = np.nonzero(d[..., 0] != 3)                                                       # its own cells: what is shut in it is shut here
        for v, im in ((0, ground), (1, shut)):
            q = d[jj, ii, 0] == v; px = np.array(im); X = ((ii[q] / 2 + bi * B - P0[0] + cx + A.ox - A.bi * B) * FINE).astype(int); Z = ((jj[q] / 2 + bj * B - P0[1] + cz + A.oz - A.bj * B) * FINE).astype(int)
            for a in range(FINE // 2):
                for b in range(FINE // 2): px[np.clip(Z + a, 0, px.shape[0] - 1), np.clip(X + b, 0, px.shape[1] - 1)] = 255
            im.paste(Image.fromarray(px))
    shutil.rmtree(t); A.bundled.append(room['열쇠'])


def floor_bundle(A, PR, cfg, tag, shut, more, F=None, Q_=None, whole=()):
    """a whole floor handed over (its floor in squares, its walls and things; in the table's own metres): their pictures take the place of all there is here, where it lies ("덮는 곳" [x0, z0, x1, z1]: only there). The walls of the table still shut the way, and so does what the bundle says. Returns: is a place inside it?
    F, Q_: the floor and its rules: of its bowls as many burn in a room as "방마다 화로" says, the others stand cold (`whole`: rooms that were judged as they are: all of theirs burn)"""
    C2 = load(os.path.join(HERE, '..', 'dungeons', cfg['설정'])); C2.update({'블록': [40, 64], '가운데': [128, 128], '조각만': 1, '번호 차례': 2}, **more); A.fires = []      # "불 모두": every fire of the bundle burns as it came
    if C2.get('불 자리로 짝') and F and not cfg.get('불 모두'):
        E = load(os.path.join(arg('--bundles', ''), cfg['묶음'], '던전 자료.json'))['화로']; room = [next((r['열쇠'] for r in F['방'] if inside(r['둘레'], e['자리'])), None) for e in E]; bowl = [j for j, e in enumerate(E) if room[j] and '횃불' not in e['이름']]
        on = alight({'빛': [{'임자': room[j], '자리': E[j]['자리'], '갈래': '돌화로'} for j in bowl]}, Q_, whole)
        for r, p in cfg.get('안쪽 화로', {}).items():        # one of the room's bowls stands farther in: where as many burn as may, the one nearest to it is cold
            m = [m for m in on if room[bowl[m]] == r]; len(m) >= Q_['방마다 화로'][1] and on.remove(min(m, key=lambda m: math.dist(E[bowl[m]]['자리'], p)))
        C2['꺼 둘 불'] = [j for m, j in enumerate(bowl) if m not in on]; A.fires = [[room[j], *A.at(E[j]['자리']), int(m in on)] for m, j in enumerate(bowl) if room[j] not in whole] + [[r, *A.at(p), 1] for r, p in cfg.get('안쪽 화로', {}).items()]
    t = read_bundle(cfg, C2); _, ren = bring(PR, t, tag); Q = load(os.path.join(t, 'place.json')); shutil.rmtree(t); x0, z0, x1, z1 = C2.get('덮는 곳') or [-1e4, -1e4, 1e4, 1e4]
    for n, x, z in Q['place']: A.place(ren[n], x, z, '층')
    at_ = {n: (x, z) for n, x, z in Q['place'] if n.endswith('_f0')}; own = {n for n, _ in PR.pic}
    lit = sorted({(ren[n], ren[n + '_f0'], round(at_[n + '_f0'][0] - x, 4), round(at_[n + '_f0'][1] - z, 4)) for n, x, z in Q['place'] if '_brazier_' in n and n + '_f0' in at_ and ren[n] in own and PR.P[ren[n]].get('lt')}); PR.lit = PR.lit or lit      # the graveyard's are those of the first floor
    for i, (r, p) in enumerate(cfg.get('안쪽 화로', {}).items()): PR.lamp(A, *A.at(p), cfg['안쪽 불빛'], i, '층', lit); A.disc(shut, *p, 0.75)
    for q in Q['shut']: A.draw(shut, q)
    for e in Q['lit']:                          # a fire whose bowl or bracket is not among the pieces: its light alone
        n = f"{tag}_light_{'_'.join(f'{v:g}' for v in e['lt'])}"
        if PR.pre + n not in PR.P: PR.add(n, np.zeros((2, 2, 4), np.uint8), 0, 0, t=0, lt=e['lt'])
        A.place(PR.pre + n, *e['자리'], '층'); PR.none[A.name, '불의 그림', e['이름'], ''] += 1
    Q.setdefault('still', []).extend({'자리': p, 'lt': l} for p, l in cfg.get('번지는 빛', []))      # what the bowls round a great room give to its middle
    for e in Q.get('still', []):                # light without a flame, from above: it does not flicker (the last number of its lt)
        n = f"{tag}_still_{'_'.join(f'{v:g}' for v in e['lt'])}"
        if PR.pre + n not in PR.P: PR.add(n, np.zeros((2, 2, 4), np.uint8), 0, 0, t=0, lt=[*e['lt'], 1, 1])
        A.place(PR.pre + n, *e['자리'], '층')
    own = lambda p: x0 <= p[0] <= x1 and z0 <= p[1] <= z1; own.box = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; return own


class Pieces:
    """single pieces handed over (자료.json: 물건 [{이름, 조각: [{그림, 밀기, 크기, x, z}]}]), named after the table's pieces and the side they stand on: "벽감 벽_왼" (or after the piece alone when it is the same on every side). A piece of which there are several makes is asked for by the name of its picture first: "아치 벽_왼 3" (그림). The middle of its wall line, or of its foot, is its 0, 0. '비쳐 보임': 1: it thins out while one's own character stands behind it"""
    def __init__(self, PR, cfg):
        self.PR, self.dir = PR, cfg.get('곳'); self.of = {q['이름']: q for q in load(os.path.join(self.dir, cfg.get('자료', '자료.json')))['물건']} if self.dir else {}; self.name = cfg.get('이름', {}); self.made = {}; self.used = set()

    def get(self, piece, side, pic=None):
        n = next((v for v in (self.name.get(pic), pic, self.name.get(f'{piece}_{side}'), f'{piece}_{side}', self.name.get(piece), piece) if v in self.of), None); q = self.of.get(n)
        if not q: return None

        def put(A, c, who):
            if n not in self.made:
                L = []
                for m, p in enumerate(q['조각']):
                    a = np.array(Image.open(os.path.join(self.dir, '조각', p['그림'])).convert('RGBA')); t = -p['밀기'][1] / (K * math.cos(0.5)); L.append((self.PR.add(f'p{len(self.made)}_{m}', a, *p['밀기'], c='wall' if t > 1.6 else 'stone', t=t, st=[[0, a.shape[1], 0]], **({'fd': 1} if q.get('비쳐 보임') or t > 3 and side in ('왼', '오른') else {})), p['x'], p['z']))
                self.made[n] = L
            for m, x, z in self.made[n]: A.place(m, c[0] + x, c[1] + z, who)
            self.used.add(n)
        return put


# ---------------------------------------------------------------- the floors under the ground
def alight(F, Q, own=()):                       # which of the table's lights are laid: in a room no more bowls than "방마다 화로" says [fewest, most, metres], those that stand farthest from each other, so that light and dark take turns. As many as still stand that many metres apart
    keep = set(); lo, hi, gap = Q.get('방마다 화로', [0, 99, 0])
    for r in dict.fromkeys(l['임자'] for l in F['빛']):
        mine = [j for j, l in enumerate(F['빛']) if l['임자'] == r]; fire = [j for j in mine if Q['불'].get(F['빛'][j]['갈래'], '화로' if F['빛'][j].get('막는반지름_m') != 0 else '작은 불') == '화로']; keep.update(set(mine) - set(fire)); best = fire
        if r not in own and len(fire) > lo:
            D2 = {(a, b): math.dist(F['빛'][a]['자리'], F['빛'][b]['자리']) for a, b in itertools.combinations(fire, 2)}
            for n in range(min(hi, len(fire)), lo - 1, -1):
                best = max(itertools.combinations(fire, n), key=lambda q: (round(min(D2[p] for p in itertools.combinations(q, 2)), 2), round(sum(D2[p] for p in itertools.combinations(q, 2)), 2)))
                if min(D2[p] for p in itertools.combinations(best, 2)) >= gap: break
        keep.update(best)
    return keep


def floor(C, D, PR, i, F, R):
    Q = C['층']; X = Q['층마다'][i]; T = (D['높은벽두께_m'], D['낮은벽두께_m'], D['한칸_m']); U = F.get('우두머리방'); FB = C.get('층 묶음', {}).get(f'{i + 1}층'); new = load(os.path.join(arg('--bundles', ''), FB['묶음'], '던전 자료.json')).get('방 둘레 (새 곳)', []) if FB else []      # new: ways and rooms the bundle of the floor adds to the table's
    every = [r['둘레'] for r in F['방']] + [g['둘레'] for g in F['길']] + [q['둘레'] for q in new] + ([U['둘레'], U['통로']['둘레']] if U else []); P = [p for q in every for p in q]; box = (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))
    A = Area(F['이름'], Q['블록'][0] + Q['사이'] * i, Q['블록'][1], box); ground, shut, over = A.mask(), A.mask(), A.mask()
    for q in every: A.draw(ground, q)
    ours = floor_bundle(A, PR, FB, f'f{i + 1}', shut, dict(바탕빛=X.get('바탕빛') or lit(C, X)['amb']), F, Q, {k.split('/')[1] for k in C['방 묶음'] if k.split('/')[0] == f'{i + 1}층'}) if FB else lambda p: False
    BN = {k.split('/')[1]: v for k, v in C['방 묶음'].items() if k.split('/')[0] == f'{i + 1}층' and not ours(centre(next(r['둘레'] for r in F['방'] if r['열쇠'] == k.split('/')[1])))}; doors = [dict(가운데=d['가운데'], 폭=d['지나는폭_m'], 변=d['변'], 곳=f"{d['방']}와 길{d['길']}") for d in F['문']] + [dict(가운데=s['가운데'], 폭=s['폭_m'], 변=s['변'], 곳=s['갈래'], 계단=1) for s in F['계단']]
    if U: a, b = U['문']['끝']; doors.append(dict(가운데=U['문']['가운데'], 폭=U['문']['지나는폭_m'], 변=None, 줄=(b[0] - a[0], b[1] - a[1]), 곳=U['이름']))
    given = shut.copy(); new and shut.paste(0, (0, 0, *shut.size))                                # what the bundle itself shuts stays shut in its new ways, the table's walls are open there
    A.end = F.get('막은 계단', {}).get('가운데'); lay_walls(A, PR, F['벽줄'], shut, doors, T, BN, ours); furnish(A, PR, F['세간자리'], shut, BN, ours)
    for s in F.get('돌더미', []): A.draw(shut, s['둘레']); ours(centre(s['둘레'])) or PR.none.update({(A.name, '돌더미', s['이름'], f"{s['크기_m'][0]:g} x {s['크기_m'][1]:g} m, 높이 {s['높이_m']:g} m"): s['낱개수']})      # a fallen ceiling: many small heaps on one place, no picture yet
    if U:                                       # the round hall: the wall runs along its outline, open where its passage comes in
        V, mid = U['둘레'], U['가운데']; own = A.mask()
        for p, q in zip(V, V[1:] + V[:1]):
            o = [(e[0] - mid[0], e[1] - mid[1]) for e in (p, q)]; o = [(e[0] / math.hypot(*e), e[1] / math.hypot(*e)) for e in o]; A.draw(own, [p, q, (q[0] + o[1][0] * T[0], q[1] + o[1][1] * T[0]), (p[0] + o[0][0] * T[0], p[1] + o[0][1] * T[0])])
        gate = U['통로']['둘레']; gc = centre(gate); A.draw(own, [((p[0] - gc[0]) * 1.2 + gc[0], (p[1] - gc[1]) * 1.2 + gc[1]) for p in gate], 0); shut.paste(255, mask=own)
        for w in U['벽']:
            if ours(w['가운데']): continue
            put = PR.bundle.get(w['조각'], f"{w['방향도']:g}") if PR.bundle else None
            if put: put(A, w['가운데'], '우두머리방')
            else: PR.none[A.name, '벽', w['조각'], ''] += w['칸']
        furnish(A, PR, [{**s, '방': '우두머리방'} for s in U['세간자리']], shut, own=ours)
    for q in new: A.draw(shut, q['둘레'], 0)
    if new: shut.paste(255, mask=given)
    lit_ = alight(F, Q, BN); A.fires = (A.fires if FB else []) + [[l['임자'], *A.at(l['자리']), int(j in lit_)] for j, l in enumerate(F['빛']) if l['임자'] not in BN and not ours(l['자리']) and Q['불'].get(l['갈래'], '화로' if l.get('막는반지름_m') != 0 else '작은 불') == '화로']
    for m, l in enumerate(F['빛']):
        x, z = l['자리']; r = l.get('막는반지름_m')
        if l['임자'] in BN or ours((x, z)) or m not in lit_: continue
        if r: A.disc(shut, x, z, r)
        how = Q['불'].get(l['갈래'], '화로' if r != 0 else '작은 불'); L = Q['작은 불'] if how == '작은 불' else Q['화로']
        if how == '화로': b, f = PR.fire(l['색'], L, l['색'][1] > l['색'][0], m); A.place(b, x, z, l['임자']); A.place(f, x, z + 0.1, l['임자'])
        elif how == '작은 불': src = pick(['dg_myo_candle_37', 'dg_myo_candle_38'], x, z); A.place(PR.old(src, f'{src[7:]}_w', lt=[*L[:2], *l['색'], L[2]]), x, z, l['임자'])
        else:                                   # light alone, from above
            n = 'light_' + '_'.join(map(str, l['색']))
            if PR.pre + n not in PR.P: PR.add(n, np.zeros((2, 2, 4), np.uint8), 0, 0, t=0, lt=[l['반지름_m'], 1.35, *l['색'], l['세기']])
            A.place(PR.pre + n, x, z, l['임자'])
        PR.used[A.name, f"{l['갈래']} → {how}"] += 1
    for r in F['방']:
        if r['열쇠'] in BN: room_bundle(A, PR, BN[r['열쇠']], f"f{i + 1}{r['열쇠']}", shut, ground, r, dict(바탕빛=X.get('바탕빛') or lit(C, X)['amb']))
    # the stairs: a way out of the wall that leads into the dark. The place one goes through lies just inside the line
    way = {}
    for s in F['계단']: u, out, _ = SIDE[s['변']]; c = s['가운데']; h = s['폭_m'] / 2; A.draw(ground, quad(c, u, -h, h, out, -0.5, 1.6)); A.draw(over, quad(c, u, -h - 1, h + 1, out, -0.5, 3.4)); way['위' if s['갈래'].startswith('올') else '아래'] = dict(p=A.at((c[0] - out[0] * 0.3, c[1] - out[1] * 0.3)), at=s['서는자리'])
    if '막은 계단' in F: s = F['막은 계단']; u, out, _ = SIDE[s['변']]; c = s['가운데']; h = s['폭_m'] / 2; A.draw(shut, quad(c, u, -h - 1, h + 1, out, -1, 3.4))
    g, sh = A.cells(ground, 0.5), A.cells(shut); op = g & ~sh; first = way.get('위') or next(iter(way.values()), None)
    if first is None: raise SystemExit(f"{F['이름']}: 계단이 하나도 없습니다")
    seen = reach(op, [A.cell(*first['at'])]); wide = grow(np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((A.gx, A.gz))) > 0, 7); outside = ~wide; look = look_over(A, F, U, op, seen, doors, Q['가장 좁은 문'], new); look['fires'] = A.fires
    for q in way.values():
        at = free_at(A, seen, q['at'])
        if at is None: A.warn.append(f"{F['이름']} 계단 {q['at']}: 닿지 않음"); at = q['at']
        q['at'] = A.at(at)
    zone = np.where(wide, R['zi'], 0).astype(np.uint8)
    if U: im = A.mask(); A.draw(im, U['둘레']); b = grow(A.cells(im, 0.5), 5); im = A.mask(); A.draw(im, U['통로']['둘레']); [A.draw(im, q['둘레']) for q in new]; b &= ~A.cells(im, 0.5); zone[b & wide] = R['zi'] + 1
    # its floor (crypt5.json "바닥"): the first kind everywhere, the others in wide soft patches
    im = Image.fromarray(np.maximum(np.asarray(ground), np.asarray(over)))
    if FB: A.bundled += [q['열쇠'] for q in F['방'] if ours(centre(q['둘레']))]
    if A.bundled:                               # a room with a floor of its own has none of this under it, but where the ways begin
        for r in F['방']: r['열쇠'] in A.bundled and A.draw(im, r['둘레'], 0)
        for g_ in F['길']: A.draw(im, g_['둘레'])
    if FB: A.draw(im, ours.box, 0)
    base = soft(A, grow(A.cells(im, 0.5), 5), 1); base = np.clip((base - 90) * 2.2, 0, 255); fl, am = ['흑', X['바닥'][0]], [base]
    for m, (n, wide_, a, b) in enumerate(X['바닥'][1:]): fl.append(n); am.append(np.minimum(base, np.clip((lumps(A, wide_, 11 + i + 60 * m) - a) / (b - a), 0, 1) * 255))
    tint = X['지도색']

    def tone(a, b): o = np.zeros((S, S, 3), np.uint8); o[wide[a, b]] = (30, 27, 24); o[g[a, b] & ~sh[a, b]] = tint; return o
    # where one stands behind a wall (문뒤가려지는곳): the pieces that thin out there, of those that have a picture
    see = [[[A.at(p) for p in s['둘레']], [A.walls[tuple(q)] for q in s['벽조각'] if tuple(q) in A.walls]] for s in F.get('문뒤가려지는곳', [])]; A.see = [s for s in see if s[1]]
    return A, dict(seen=seen, zone=zone, outside=outside, kind=16, fl=[R['fl'][n] for n in fl], amounts=am, dark=1, tone=tone, look=look), way, U


# does what the table says hold together? Every opening lets one through at the width it is said to have, every room can be walked to from the stairs, so can the way on. What does not is a line in A.warn
def look_over(A, F, U, op, seen, doors, least, new=()):
    out = dict(name=A.name, doors=[], rooms=[], gather=[r['방'] for r in F.get('몬스터없는방', [])])

    def near(p, r=6):                           # the walked place nearest to p
        j, i = A.cell(*p); n = int(r * 2)
        L = [(a * a + b * b, a, b) for a in range(-n, n + 1) for b in range(-n, n + 1) if 0 <= j + a < A.gz and 0 <= i + b < A.gx and seen[j + a, i + b]]
        return ((i + min(L)[2]) / 2 + 0.25 + A.bi * B - A.ox, (j + min(L)[1]) / 2 + 0.25 + A.bj * B - A.oz) if L else None
    for d in doors:
        c = d['가운데']
        if d['변']: u, o, _ = SIDE[d['변']]
        else: l = math.hypot(*d['줄']); u = (d['줄'][0] / l, d['줄'][1] / l); o = (-u[1], u[0])
        inside = 1.2 if not d.get('계단') else -0.6; n = 0                                       # how much of the line across it is open, in the middle of the wall's thickness
        for t in np.arange(-d['폭'] / 2 - 1.5, d['폭'] / 2 + 1.5, 0.125):
            j, i = A.cell(c[0] + u[0] * t + o[0] * inside * 0.5, c[1] + u[1] * t + o[1] * inside * 0.5); n += bool(op[j, i])
        width = n * 0.125
        if width < max(least, d['폭'] - 1): A.warn.append(f"{A.name} {d['곳']} {c}: 지나는 폭이 {width:.1f} m (표에는 {d['폭']} m)")
        sides = [near((c[0] + o[0] * v, c[1] + o[1] * v), 2) for v in ((2.6, -2.6) if not d.get('계단') else (-1.5, -4))]
        if None in sides: A.warn.append(f"{A.name} {d['곳']} {c}: 지나갈 수 없음"); continue
        out['doors'].append([d['곳'], *A.at(sides[0]), *A.at(sides[1]), round(width, 2)])
    for r in F['방'] + ([{'열쇠': '우두머리방', '이름': U['이름'], '둘레': U['둘레']}] if U else []):
        im = A.mask(); A.draw(im, r['둘레']); q = A.cells(im, 0.5); part = (seen & q).sum() / max(1, q.sum())
        if part < 0.6: A.warn.append(f"{A.name} {r['열쇠']} {r['이름']}: 계단에서 닿는 땅이 {part:.0%}"); continue
        jj, ii = np.nonzero(seen & q); c = centre(r['둘레']); m = np.argmin(((ii + 0.5) / 2 + A.bi * B - A.ox - c[0]) ** 2 + ((jj + 0.5) / 2 + A.bj * B - A.oz - c[1]) ** 2); out['rooms'].append([r['열쇠'], *A.at(((ii[m] + 0.5) / 2 + A.bi * B - A.ox, (jj[m] + 0.5) / 2 + A.bj * B - A.oz))])
    for r in new:
        im = A.mask(); A.draw(im, r['둘레']); q = A.cells(im, 0.5); part = (seen & q).sum() / max(1, q.sum()); part < 0.6 and A.warn.append(f"{A.name} {r['이름']}: 계단에서 닿는 땅이 {part:.0%}")
    own = {r['열쇠']: r['둘레'] for r in F['방']}
    room = {}
    for m in F['몬스터']:
        if m['방'] in own and m['방'] not in room: im = A.mask(); A.draw(im, own[m['방']]); room[m['방']] = A.cells(im, 0.5)
        j, i = A.cell(*m['가운데']); ok = m['방'] in own and 0 <= j < A.gz and 0 <= i < A.gx and seen[j, i] and room[m['방']][j, i]
        if not ok: A.warn.append(f"{A.name} 몬스터 {m['이름']} {m['방']} {m['가운데']}: 제 방 안에 있지 않음")
    for m in F['몬스터']: m['방'] in out['gather'] and A.warn.append(f"{A.name} {m['이름']} {m['가운데']}: 몬스터 없는 방 {m['방']}에 놓임")
    lost = (op & ~seen).sum() / 4
    if lost > max(60, op.sum() / 4 * 0.003): A.warn.append(f'{A.name}: 닿지 않는 땅 {lost:.0f} m²')
    out['area'] = int(seen.sum() / 4); return out


# ---------------------------------------------------------------- the graveyard
def way_down(A, PR, name, shut):                # the stairs that lead down, as handed over: the shadow of their walls, the shaft as one picture under everybody, then walls and posts among those who walk
    d = arg('--bundles', ''); d = os.path.join(d, name); q = load(os.path.join(d, '자료.json')); o = q['0,0 의 자리(묘지 배치도 3)']; pic = lambda f: np.array(Image.open(os.path.join(d, f)).convert('RGBA'))
    six = lambda v: round(v * 16) / 16

    def put(n, a, X, Y, x, z, **e): x0, z0 = six(o[0] + x), six(o[1] + z); A.place(PR.add(n, a, X - (x0 - o[0]) * K, Y - (z0 - o[1]) * K * SP, **e), x0, z0, '어귀'); return z0 - o[1]      # X, Y: its corner from 0, 0 in points. A place is kept to a sixteenth of a metre, the picture makes up for it
    s, h = q['그늘'], q['구덩이']; put('way_shade', pic('그늘/' + s['그림']), *s['밀기'], 0, -0.1, c='floor', t=0); put('way_shaft', pic('조각/' + h['그림']), *h['밀기'], 0, 0, c='floor', t=0)
    H, (hx, hy), low = pic('조각/' + h['그림']), h['밀기'], 34                                 # a wall takes the edge of the shaft under it along: so many points of the same picture once more, over the feet of one who stands behind the wall
    for m, n in enumerate(dict.fromkeys(p['이름'] for p in q['조각'])):                      # the slices of a wall side by side in one picture, each with the depth it stands at
        L = sorted((p for p in q['조각'] if p['이름'] == n), key=lambda p: p['왼쪽 위(점)'][0]); at = [p['왼쪽 위(점)'] for p in L]; X, Y = at[0][0], min(v[1] for v in at); P = [pic('조각/' + p['그림']) for p in L]; a = np.zeros((max(v[1] - Y + b.shape[0] for v, b in zip(at, P)) + low, at[-1][0] - X + P[-1].shape[1], 4), np.uint8); st = []
        for p, v, b in zip(L, at, P): a[v[1] - Y:v[1] - Y + b.shape[0], v[0] - X:v[0] - X + b.shape[1]] = b; st.append([v[0] - X, v[0] - X + b.shape[1], p['z']])
        for i in range(a.shape[1]) if n in ('난간 뒤', '난간 끝') else ():
            u = X + i - hx; j = np.nonzero(a[:, i, 3])[0]
            if not (0 <= u < H.shape[1] and len(j)): continue
            for y in range(max(j[0], j[-1] - 8), j[-1] + low + 1):
                v = Y + y - hy
                if not 0 <= v < H.shape[0] or not H[v, u, 3]: continue
                f, g = a[y, i].astype(float), H[v, u].astype(float); e = f[3] + g[3] * (1 - f[3] / 255)
                if f[3] < 255: a[y, i] = np.round([*((f[:3] * f[3] + g[:3] * g[3] * (1 - f[3] / 255)) / e), e])
        a = a[:np.nonzero(a[..., 3].any(1))[0][-1] + 1]; assert all(c[0] == b[1] for b, c in zip(st, st[1:])), n; z = L[0]['z']; z0 = six(o[1] + z) - o[1]; put(f'way_{m}', a, X, Y, L[0]['x'], z, st=[[b, e, round(v - z0, 3)] for b, e, v in st], t=max(-p['밀기'][1] for p in L) / (K * math.cos(0.5)))
    for r in q['막는 자리']: A.draw(shut, [(o[0] + x, o[1] + z) for x, z in r['막는자리']])
    return dict(width=q['들어서는 자리']['너비_m'])


def longer(a, before, after, patch=0, seed=5):    # a picture of the ground carried on past its sides (rows and columns to add before and after), with what lies elsewhere in it: its last row drawn out would lie there as straight stripes. The two run into each other over F metres: evenly, or (patch) in patches of so many metres, each of one of the two
    F = 26 if patch else 56
    for ax in (0, 1):
        for side, n in ((1, after[ax]), (0, before[ax])):
            if n <= 0: continue
            v = a if ax else a.T; v = v if side else v[:, ::-1]; h, w = v.shape; at = w // 5; m = w - F - at; q = np.arange(F + n) % (2 * m); src = v[:, at + np.minimum(q, 2 * m - 1 - q)]; t = np.repeat((((np.arange(F) + 0.5) / F)[None]), h, 0); t = t * t * (3 - 2 * t)
            if patch: r = np.random.default_rng(seed + ax * 2 + side).random((h // patch + 3, F // patch + 3), np.float32); r = np.asarray(Image.fromarray(r).resize((r.shape[1] * patch, r.shape[0] * patch), Image.BICUBIC))[:h, :F]; t = np.clip((t - (r - 0.5) * 1.1 - 0.5) * 9 + 0.5, 0, 1); t[:, 0] = 0; t[:, -1] = 1
            v = np.concatenate([v[:, :w - F], v[:, w - F:] * (1 - t) + src[:, :F] * t, src[:, F:]], 1); v = v if side else v[:, ::-1]; a = v if ax else v.T
    return a


def yard_floor(A, PR, name):                    # the graveyard's ground as handed over: the pieces of its broken road and of the chapel's paving, each a file of its own, laid flat; returns how much bare earth shows in the dry grass and how light the ground is, a metre apart on the area's own squares
    d = os.path.join(arg('--bundles', ''), name); q = load(os.path.join(d, '자료.json')); o = q['0,0 의 자리(묘지 배치도 3)']; m = q['바탕 섞기']; at = [round(v + w) for v, w in zip(o, m['왼쪽 위 (0,0 에서 m)'])]
    for i, p in enumerate(q['조각']):
        n = f'c5_road_{i}'; x, z = round((o[0] + p['x']) * 16) / 16, round((o[1] + p['z']) * 16) / 16; src = next(f for f in (os.path.join(d, '조각', p['그림']), os.path.join(d, p['그림'])) if os.path.exists(f)); assert list(Image.open(src).size) == list(p['크기']), p['그림']
        PR.files[f'q_{n}.webp'] = open(src, 'rb').read(); PR.P[n] = dict(b=n, c='floor', s=[0, 0, 0, *p['크기'], round(p['왼쪽 위(점)'][0] - (x - o[0]) * K, 2), round(p['왼쪽 위(점)'][1] - (z - o[1]) * K * SP, 2)], t=0, ppm=K, jit=0, im=f'q_{n}.webp', gl=1); A.place(n, x, z, '예배당')

    def lay(f, patch=0):
        a = np.asarray(Image.open(os.path.join(d, '바탕', f)).convert('L'), np.float32); j, i = np.arange(A.nz * B + 1) + A.bj * B - A.oz - at[1], np.arange(A.nx * B + 1) + A.bi * B - A.ox - at[0]; j, i = np.round(j).astype(int), np.round(i).astype(int); b, e = (max(0, -j[0]), max(0, -i[0])), (max(0, j[-1] + 1 - a.shape[0]), max(0, i[-1] + 1 - a.shape[1])); return longer(a, b, e, patch)[(j + b[0])[:, None], (i + b[1])[None]]
    return lay(m['그림'][0], 4), lay(m['그림'][1])


def chapel_walls(A, PR, name, shut):            # the walls of the ruined chapel, as handed over: their shadow in one picture under everybody (half the size it is shown at), then the walls, eight slices to a picture, each slice with the depth it stands at
    d = os.path.join(arg('--bundles', ''), name); q = load(os.path.join(d, '자료.json')); o = q['0,0 의 자리(묘지 배치도 3)']; pic = lambda f: np.array(Image.open(os.path.join(d, f)).convert('RGBA')); six = lambda v: round(v * 16) / 16

    def put(n, a, X, Y, x, z, **e): x0, z0 = six(o[0] + x), six(o[1] + z); m = PR.add(n, a, X - (x0 - o[0]) * K, Y - (z0 - o[1]) * K * SP, **e); A.place(m, x0, z0, '예배당'); return m, z0 - o[1]
    S_ = q['그늘']; X, Y = (min(s['왼쪽 위(점)'][i] for s in S_) for i in (0, 1)); w, h = (max(s['왼쪽 위(점)'][i] + s['크기'][i] for s in S_) - v for i, v in ((0, X), (1, Y))); a = np.zeros((h + h % 2, w + w % 2, 4), np.uint8)
    for s in S_: u, v = s['왼쪽 위(점)'][0] - X, s['왼쪽 위(점)'][1] - Y; a[v:v + s['크기'][1], u:u + s['크기'][0]] = pic('그늘/' + s['그림'])
    a = np.array(Image.fromarray(a).convert('RGBa').resize((a.shape[1] // 2, a.shape[0] // 2), Image.BOX).convert('RGBA')); x, z = (X + w / 2) / K, (Y + h / 2) / K / SP; m, _ = put('chapel_shade', a, X, Y, x, z, c='floor', t=0); e = PR.P[m]; e['ppm'] = K / 2; e['s'][5:7] = [round(v / 2, 2) for v in e['s'][5:7]]
    runs = []
    for n in dict.fromkeys(p['이름'] for p in q['조각']):
        for p in sorted((p for p in q['조각'] if p['이름'] == n), key=lambda p: p['왼쪽 위(점)'][0]):
            r = runs[-1] if runs else None; go = r and r[-1]['이름'] == n and r[-1]['왼쪽 위(점)'][0] + r[-1]['크기'][0] == p['왼쪽 위(점)'][0]
            if go and len(r) < 8: r.append(p)
            else: go and r.append({**p, '끝': 3}); runs.append([p])                             # three points of the next slice go under the next picture, so that no line shows between the two
    for m, r in enumerate(runs):
        at = [p['왼쪽 위(점)'] for p in r]; P = [pic('조각/' + p['그림'])[:, :p.get('끝')] for p in r]; X, Y = at[0][0], min(v[1] for v in at); a = np.zeros((max(v[1] - Y + b.shape[0] for v, b in zip(at, P)), at[-1][0] - X + P[-1].shape[1], 4), np.uint8); st = []
        for p, v, b in zip(r, at, P): a[v[1] - Y:v[1] - Y + b.shape[0], v[0] - X:v[0] - X + b.shape[1]] = b; st.append([v[0] - X, v[0] - X + b.shape[1], p['z']])
        z = r[0]['z']; z0 = six(o[1] + z) - o[1]; t = max(-p['밀기'][1] for p in r) / (K * math.cos(0.5)); put(f'chapel_{m}', a, X, Y, r[0]['x'], z, st=[[b, e, round(v - z0, 3)] for b, e, v in st], t=t, c='wall' if t > 1.6 else 'stone', **({'fd': 1} if r[0].get('비쳐 보임') else {}))
    for r in q['막는 자리']: A.draw(shut, [(o[0] + x, o[1] + z) for x, z in r['막는자리']])
    end = lambda p, m: ((p['왼쪽 위(점)'][0] + m * p['크기'][0]) / K, p['z']); gaps = []          # where one goes in: between two pictures of the same wall that do not touch
    for a, b in zip(runs, runs[1:]):
        if a[0]['이름'] == b[0]['이름'] and '끝' not in a[-1]: u, v = end(a[-1], 1), end(b[0], 0); gaps.append([*A.at((o[0] + (u[0] + v[0]) / 2, o[1] + (u[1] + v[1]) / 2)), round(math.dist(u, v), 2), round((v[0] - u[0]) / math.dist(u, v), 3), round((v[1] - u[1]) / math.dist(u, v), 3)])
    return dict(n=len(runs), gaps=gaps, walls=[A.at((o[0] + r[3]['x'], o[1] + r[3]['z'])) for r in runs if len(r) > 5])


def road_lamps(A, G, q, have, chapel, op):      # bowls of fire beside the roads, every so many metres, now on this side and now on that, and one on either side of the chapel's door: no more than q['한 화면'] of them and of the fires that burn there on any one screen
    W, H, most = 47, 55, q['한 화면']; out = []; stones = [tuple(p) for p in G['막지않는비석']]

    def few(p):
        near = [e for e in have + out if abs(e[0] - p[0]) <= W and abs(e[1] - p[1]) <= H]
        return not any(max(e[0] for e in c) - min(e[0] for e in c) <= W and max(e[1] for e in c) - min(e[1] for e in c) <= H for c in ((*k, p) for k in itertools.combinations(near, most)))

    def free(x, z, r=1.75): j, i = A.cell(x, z); n = int(r * S / B + 0.5); return op[j - n:j + n + 1, i - n:i + n + 1].all()
    if chapel:
        X, Z, w, u, v = max(chapel['gaps'], key=lambda e: e[2]); x, z = X - A.ox, Z - A.oz; c = centre(G['예배당']['둘레']); s = 1 if (x - c[0]) * -v + (z - c[1]) * u > 0 else -1
        for e in (-1, 1):
            p = next(p for d in np.arange(1.8, 9, 0.4) for a in (1.2, 1.8, 2.6, 3.4, 4.4) if free(*(p := (x + e * u * (w / 2 + a) - s * v * d, z + e * v * (w / 2 + a) + s * u * d)), 1.25)); assert few(p), p; out.append((round(float(p[0]), 2), round(float(p[1]), 2)))
    lo, hi = q['사이_m']; mid = (lo + hi) / 2
    for r in G['길']:
        if '막힘' in r['이름']: continue
        L = r['줄']; far = [0]
        for a, b in zip(L, L[1:]): far.append(far[-1] + math.dist(a, b))

        def on(d): i = max(1, min(len(L) - 1, int(np.searchsorted(far, d)))); a, b = L[i - 1], L[i]; t = (d - far[i - 1]) / (far[i] - far[i - 1]); n = math.dist(a, b); return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / n, (b[1] - a[1]) / n
        d, side = mid / 2, 1
        while d < far[-1]:
            best = None
            for e in np.arange(0, hi - lo + 0.1, 0.5):
                for sd in (side, -side):
                    for o in (0, 0.5, -0.5, 1):
                        if d + e > far[-1]: continue
                        x, z, u, v = on(d + e); w = q['길 가운데에서_m'] + o; p = (round(float(x - v * w * sd), 2), round(float(z + u * w * sd), 2))
                        if free(*p) and all(math.dist(p, s) > 1.9 for s in stones) and all(math.dist(p, s) > lo - 3 for s in have + out) and few(p): best = best or (p, d + e, sd)
            if best: out.append(best[0]); d = best[1] + lo; side = -best[2]
            else: d += 2
    return out


def set_down(A, PR, Q, E, shut, op, seen, low, best, look):
    """things handed over with a place for each (놓는 자리.json): what of them stands shuts the way, what lies is walked over, and nothing that was there before moves. A low headstone that has its like close by is the same stone from the other side. Returns the cells one can walk to"""
    d = lambda n: os.path.join(arg('--bundles', ''), n); [PR.stones(d(n), f'yard{i}') for i, n in enumerate(Q['놓은 물건'])]; im, have, say = A.mask(), [(x, z, n) for (x, z), n in low.items()] + [(x, z, n) for x, z, n in best], []
    for n in Q['놓은 물건']:
        J = load(os.path.join(d(n), '놓는 자리.json'))
        for e in [e for g in J.get('무리', [J]) for e in g['자리']]:
            (x, z), own = e['배치도'], e.get('꾸러미', n); m = PR.said[e['것']]
            if own not in Q['놓은 물건']: near = lambda m: min([math.dist((x, z), q[:2]) for q in have if q[2] == m], default=99); m = min((m, PR.said[e['것'][:-1] + ('나' if e['것'][-1] == '가' else '가')]), key=lambda q: -min(near(q), 20))
            else: [A.draw(im, [(x + a, z + b) for a, b in f]) for f in PR.P[m].get('foot') or []]
            have.append((x, z, m)); A.place(m, x, z, '놓은 물건'); say.append([*A.at((x, z)), m, len(PR.P[m].get('foot') or []) if own in Q['놓은 물건'] else 0])
    new = A.cells(im); shut.paste(255, mask=im); A.put = [q for q in A.put if q[3] not in ('풀', '마당 끝') or not grow(new, 3)[A.cell(q[1] - A.ox, q[2] - A.oz)]]; o = reach(op & ~new, [A.cell(*E['들어서는자리'])]); A.late = seen & ~o; look['things'] = say
    if (A.late & ~grow(new, 7)).any(): A.warn.append(f'{A.name}: 놓은 물건이 길을 막음')
    return o


def yard(C, D, PR, R):
    Q, G = C['묘지'], D['묘지']; xs, zs = [p[0] for p in G['둘레']], [p[1] for p in G['둘레']]; A = Area(G['이름'], 0, 0, (min(xs), min(zs), max(xs), max(zs)), at=Q['놓는 자리']); ground, shut = A.mask(), A.mask(); A.draw(ground, G['둘레']); rnd = random.Random(7)
    for e in G['어귀']: A.disc(ground, *e['자리'], e['폭_m'] / 2)                              # the mouths of its roads
    closed = [e['둘레'] for e in G.get('막은어귀', [])]
    for P in closed: A.draw(shut, P)                                                           # the old mouths under fallen walls and trees: all of their outline is shut, whatever gaps the pictures have
    T = (D['높은벽두께_m'], D['낮은벽두께_m'], D['한칸_m']); gaps = {(q['조각'], q['칸']): d['지나는폭_m'] for F in D['층'] for w in F['벽줄'] for q in w['조각들'] if '여는것' in q for d in F['문'] if math.dist(d['가운데'], q['가운데']) < 1.5}   # an opening of the chapel is as wide as the same piece is below
    Q.get('예배당 묶음') or lay_walls(A, PR, G['예배당']['벽줄'], shut, [dict(가운데=q['가운데'], 폭=gaps[q['조각'], q['칸']]) for w in G['예배당']['벽줄'] for q in w['조각들'] if (q['조각'], q['칸']) in gaps], T); chapel_ = chapel_walls(A, PR, Q['예배당 묶음'], shut) if Q.get('예배당 묶음') else None; E = G['던전어귀']; q = E['둘레']; front = ((q[2][0] + q[3][0]) / 2, (q[2][1] + q[3][1]) / 2); back = ((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2); l = math.dist(front, back); ins = ((back[0] - front[0]) / l, (back[1] - front[1]) / l)
    stairs = way_down(A, PR, Q['어귀 묶음'], shut) if Q.get('어귀 묶음') else None
    for r in [] if stairs else E['난간']: A.draw(shut, r)
    m3 = 2.6; stairs or A.draw(shut, [(q[3][0] + ins[0] * m3, q[3][1] + ins[1] * m3), (q[2][0] + ins[0] * m3, q[2][1] + ins[1] * m3), q[1], q[0]])
    put = PR.bundle.get(E['이름'], '') if PR.bundle else None
    if stairs: PR.used[A.name, E['이름']] += 1
    elif put: put(A, centre(q), E['이름'])
    else: PR.none[A.name, '물건', E['이름'], ''] += 1
    # what stands on it
    game = PR.game; SET = {k: [n for n in PR.W if any(n[:len(b)] == b for b in L)] for k, L in Q['그림'].items()}; TREE, BARE, ROCK, GRASS = (SET[k] for k in ('둘레 고목', '둘레 마른 나무', '둘레 바위', '풀'))
    own_ = PR.stones(os.path.join(arg('--bundles', ''), Q['묘비 묶음'])) if Q.get('묘비 묶음') else {}; LOW = [*SET['낮은 비석'], *own_]; twin = {**{n: i % 2 for i, n in enumerate(SET['낮은 비석'])}, **own_}; few = [n for n, k in own_.items() if k in Q.get('드문 묘비', [])]
    def mid(n): e = PR.P.get(n) or PR.W[n]; f = [p for r in e.get('foot') or [] for p in r]; return centre([(min(p[0] for p in f), min(p[1] for p in f)), (max(p[0] for p in f), max(p[1] for p in f))]) if f else (0, 0)
    def stand(n, x, z, who): a = mid(n); A.place(game(n), x - a[0], z - a[1], who)
    for m, s in enumerate(G['막는물건']):
        A.draw(shut, s['둘레']); c = s['가운데']; k = s['갈래']; P = s['둘레']
        put = PR.bundle.get(k, '') if PR.bundle else None
        if put: put(A, c, k); PR.used[A.name, k + ' (받은 조각)'] += 1; continue
        if k in SET: stand(pick(SET[k], k, c), *c, k); PR.used[A.name, k] += 1; continue
        a, b = max(((P[j], P[j - 1]) for j in range(len(P))), key=lambda e: math.dist(*e)); u = (abs(b[0] - a[0]) / math.dist(a, b), abs(b[1] - a[1]) / math.dist(a, b)); way = k + (' ―' if u[1] < 0.45 else ' |' if u[0] < 0.45 else ' /')
        if way not in SET: PR.none[A.name, '물건', way, ''] += 1; continue
        d = math.dist(a, b); n = max(1, round(d / 5.6)); l = ((b[0] - a[0]) / d, (b[1] - a[1]) / d); PR.used[A.name, way] += 1    # a low wall: laid along its long side
        for t in range(n): f = (t + 0.5) / n - 0.5; stand(pick(SET[way], c, t), c[0] + l[0] * d * f, c[1] + l[1] * d * f, k)
    for e in G.get('막은어귀', []):
        for q in e['조각들']:
            n = Q['어귀 막는 그림'].get(q['조각'])
            if n: A.place(game(n), *q['가운데'], '막은어귀'); PR.used[A.name, q['조각']] += 1
            else: PR.none[A.name, '물건', q['조각'], ''] += 1
    low_ = apart([tuple(q) for q in G['막지않는비석']], LOW, twin, few)
    for x, z in G['막지않는비석']: stand(low_[x, z], x, z, '비석')
    lights = []
    for l in G['빛']:
        x, z = l['자리']
        if [x, z] in Q.get('끌 불', []): continue
        if '화로' in l['갈래'] or '등불' in l['갈래']: b, f = PR.fire(l['색'], [l['반지름_m'], 1.35, l['세기']], False, int(x), Q.get('낮 몫', [])); lights.append((x, z)); A.place(b, x, z, '빛'); A.place(f, x, z + 0.1, '빛'); A.disc(shut, x, z, 0.5)
    A.lamps = road_lamps(A, G, Q['길가 화로'], lights, chapel_, A.cells(ground, 0.5) & ~A.cells(shut)) if Q.get('길가 화로') else []
    for x, z in A.lamps: A.disc(shut, x, z, 0.75)
    g, sh = A.cells(ground, 0.5), A.cells(shut); op = g & ~sh; seen = reach(op, [A.cell(*E['들어서는자리'])]); outside = ~g
    look = dict(name=A.name, doors=[], rooms=[], area=int(seen.sum() / 4), **({'chapel': chapel_} if chapel_ else {}), **({'lamps': [A.at(p) for p in A.lamps], 'lit': [A.at(p) for p in lights]} if A.lamps else {}))
    for e in [dict(이름=e['이름'], 가운데=e['자리']) for e in G['어귀']] + G['안전한곳'] + G['빈터']:
        at = free_at(A, seen, e['가운데'])
        if at is None: A.warn.append(f"{A.name} {e['이름']}: 던전 어귀에서 닿지 않음")
        else: look['rooms'].append([e['이름'], *A.at(at)])
    # its edge: a ring of rocks, then dead trees in rows, thicker towards the edge. Open where a road comes in
    P = G['둘레']; line = []; N = len(P); area = sum(P[j - 1][0] * P[j][1] - P[j][0] * P[j - 1][1] for j in range(N)); sg = 1 if area > 0 else -1; mouth = [(e['자리'], e['폭_m']) for e in G['어귀']]; heap = A.mask()
    for c in closed: A.draw(heap, c)
    heap = grow(A.cells(heap, 0.1), 5)                                                         # where the heaps lie nothing else of the edge stands
    for j in range(N): a, b = P[j - 1], P[j]; d = math.dist(a, b); line += [((a[0] + (b[0] - a[0]) * t / max(1, round(d)), a[1] + (b[1] - a[1]) * t / max(1, round(d))), ((b[1] - a[1]) / d * sg, -(b[0] - a[0]) / d * sg)) for t in range(max(1, round(d)))]
    for off, step, L, clear in ((1.9, 4.4, ROCK, 0.5), (7.5, 6.5, TREE + BARE, 1.5), (14, 8.5, BARE + TREE, 2), (22, 11, BARE, 2), (31, 15, BARE, 2)):
        have = []
        for (p, n) in line:
            x, z = p[0] + n[0] * off + rnd.uniform(-0.8, 0.8), p[1] + n[1] * off + rnd.uniform(-0.8, 0.8)
            if any(math.dist((x, z), q) < step for q in have) or any(math.dist((x, z), m[0]) < m[1] / 2 + clear + (off > 5) * 2 for m in mouth): continue
            j, i = A.cell(x, z)
            if not (0 <= j < A.gz and 0 <= i < A.gx) or g[j, i] or heap[j, i]: continue
            have.append((x, z)); stand(pick(L, x, z), x, z, '둘레')
    roads = A.mask()
    for w in G['길']:
        for a, b in zip(w['줄'], w['줄'][1:]):
            d = math.dist(a, b)
            if d > 0: n = (-(b[1] - a[1]) / d * w['폭_m'] / 2, (b[0] - a[0]) / d * w['폭_m'] / 2); A.draw(roads, [(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])]); A.disc(roads, *b, w['폭_m'] / 2)
    rd = A.cells(roads, 0.5); near = grow(rd, 3)
    for m in range(1500):                       # dry grass, more of it beside stones than on open ground
        if m % 3 and G['막지않는비석']: q0 = rnd.choice(G['막지않는비석']); x, z = q0[0] + rnd.gauss(0, 1.8), q0[1] + rnd.gauss(0, 1.5)
        else: x, z = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(zs), max(zs))
        j, i = A.cell(x, z)
        if 0 <= j < A.gz and 0 <= i < A.gx and seen[j, i] and not near[j, i]: A.place(game(pick(GRASS, x, z)), x, z, '풀')
    chapel = A.mask(); A.draw(chapel, G['예배당']['둘레']); l1, l2 = lumps(A, 21, 5), lumps(A, 33, 9); ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) * 255; path = np.minimum(soft(A, rd, 1), 60 + ramp(l1, 0.2, 0.5) * 0.76); rag = soft(A, A.cells(chapel, 0.5), 14) / 255; rag = rag + (lumps(A, 9, 31) * 1.1 + lumps(A, 3.6, 32) * 0.7 - 0.9) * np.minimum(1, 5 * rag * (1 - rag)); ch = ramp(rag, 0.3, 0.7); out = soft(A, outside, 4)
    own, have = random.Random(23), []                                                          # the paving of the chapel ends in broken stones and tufts, none of them in the way
    for m in range(4000):
        x, z = own.uniform(224, 299), own.uniform(200, 275); j, i = A.cell(x, z); v = ch[int(z + A.oz - A.bj * B + 0.5), int(x + A.ox - A.bi * B + 0.5)]; tuft = m % 5 > 2
        if not 40 < v < 215 or sh[j, i] or tuft and near[j, i] or any(math.dist((x, z), q[:2]) < (3.2 if q[2] == tuft else 1.6) for q in have): continue
        have.append((x, z, tuft)); 0 if Q.get('바닥 묶음') and not tuft else A.place(game(pick(GRASS if tuft else SET['깨진 돌'], x, z)), x, z, '마당 끝')
    r = Q['마당 둘레 비석']; edge = np.argwhere(ch > 110) + (A.bj * B - A.oz, A.bi * B - A.ox); own, low, tried = random.Random(r['씨']), [], 0      # low headstones in loose heaps of two and three round the paving; one walks through them
    free = lambda x, z, d: r['띠_m'][0] < np.hypot(edge[:, 0] - z, edge[:, 1] - x).min() < r['띠_m'][1] and all(math.dist((x, z), q[:2]) > 1.1 for q in have) and not sh[A.cell(x, z)[0] - 2:A.cell(x, z)[0] + 3, A.cell(x, z)[1] - 2:A.cell(x, z)[1] + 3].any() and all(to_line((x, z), w['줄']) > r['길 가운데에서_m'] for w in G['길']) and all(math.dist((x, z), q) > d for q in G['막지않는비석'])
    for m in r['무리']:
        for tried in range(9000):
            c = own.uniform(212, 310), own.uniform(190, 287); L = [(c[0] + own.gauss(0, 2.1), c[1] + own.gauss(0, 1.9)) for _ in range(m)]
            if any(math.dist(c, q[1]) < own.uniform(13, 21) for q in low) or any(not 1.7 < math.dist(L[i], L[j]) < 5 or abs(L[i][1] - L[j][1]) < 0.7 or abs(L[i][0] - L[j][0]) < 1.3 for i in range(m) for j in range(i)) or not all(free(*q, 5) for q in L): continue
            low.append((L, c)); break
        else: raise AssertionError('마당 둘레 비석: 자리가 없음')
    old = [(x, z, low_[x, z]) for x, z in G['막지않는비석']]; far = lambda S_: min(math.dist(a[:2], b[:2]) * (1 if a[2] == b[2] else 5) for i, a in enumerate(S_) for b in S_[:i] + old if twin[a[2]] == twin[b[2]])
    best = max(([(*q, n) for L, _ in low for q, n in zip(L, own.sample([n for n in LOW if n not in few], len(L)))] for _ in range(1500)), key=far); look['stones'] = dict(n=len(best), same=round(far(best), 1), road=round(min(to_line(q[:2], w['줄']) for q in best for w in G['길']), 1), at=[[*A.at(q[:2]), q[2]] for q in best])
    for x, z, n in best: stand(n, x, z, '마당 둘레 비석')
    if Q.get('놓은 물건'): seen = set_down(A, PR, Q, E, shut, op, seen, low_, best, look); sh = A.cells(shut)
    am = [ramp(l1, 0.48, 0.66), np.maximum(ramp(l2, 0.55, 0.72), out * 0.8), path, np.minimum(ch, 120 + ramp(l2, 0.3, 0.6) * 0.5)]; fl = Q['바닥']

    def tone(a, b): o = np.zeros((S, S, 3), np.uint8); o[:] = (34, 32, 24); o[g[a, b]] = (74, 68, 46); o[rd[a, b] & g[a, b]] = (104, 86, 60); o[sh[a, b]] = (52, 48, 42); return o
    into = dict(p=A.at((front[0] + ins[0] * 1.3, front[1] + ins[1] * 1.3)), at=A.at(free_at(A, seen, E['들어서는자리']) or E['들어서는자리']))
    if stairs:                                  # one goes down at the doorstep, wherever along its width: the ring is laid through both its ends, its middle in the shaft
        w = stairs['width'] / 2; into = dict(p=A.at((front[0] + ins[0] * 2.4, front[1] + ins[1] * 2.4)), r=round(math.hypot(w, 2.4), 2), at=A.at(free_at(A, seen, (front[0] - ins[0] * 5, front[1] - ins[1] * 5))))
    mouths = {e['이름']: dict(p=A.at(e['자리']), at=A.at(free_at(A, seen, min((s for s in G['안전한곳']), key=lambda s: math.dist(s['가운데'], e['자리']))['가운데']) or e['자리'])) for e in G['어귀']}
    zone = np.where(g | grow(g, 9), R['zi'], 0).astype(np.uint8)
    return A, dict(seen=seen, zone=zone, outside=outside, kind=16, fl=[R['fl'][n] for n in fl], amounts=am, dark=0, tone=tone, look=look, **(dict(yard=yard_floor(A, PR, Q['바닥 묶음'])) if Q.get('바닥 묶음') else {})), into, mouths, G


def to_line(p, L):                              # how far a place is from a line of places
    o = []
    for a, b in zip(L, L[1:]): u = (b[0] - a[0], b[1] - a[1]); f = max(0, min(1, ((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]) / max(1e-9, u[0] ** 2 + u[1] ** 2))); o.append(math.dist(p, (a[0] + u[0] * f, a[1] + u[1] * f)))
    return min(o)


def way_in(C, name):                            # where a ground of the present world ends, away from the town: open for three metres round, and one can walk there
    w = load(os.path.join(W, 'world.json')); zi = [i for i, z in enumerate(w['zones']) if z['n'] == name][0] + 1; town = next(z['c'] for z in w['zones'] if z['k'] == 1); best = None
    for k in w['blocks']:
        bi, bj = map(int, k.split('_'))
        if bi > 20: continue
        d = np.array(Image.open(os.path.join(W, f'd_{k}.png'))); op = d[..., 0] != 0; bad = grow((op | (d[..., 1] != zi)), 13)
        for j, i in np.argwhere(~bad)[::23]:
            if not (8 < j < 504 and 8 < i < 504): continue
            x, z = bi * B + i / 2 + 0.25, bj * B + j / 2 + 0.25; q = math.dist((x, z), town)
            if best is None or q > best[0]: best = (q, x, z, op[:], bi, bj)
    _, x, z, op, bi, bj = best; near = None
    for a in range(72):                         # and where one comes out again: six metres off, nothing between
        px, pz = x + math.cos(a * math.pi / 36) * 6, z + math.sin(a * math.pi / 36) * 6
        def shut(X, Z): j, i = int((Z - bj * B) * 2), int((X - bi * B) * 2); return not (2 <= j < 510 and 2 <= i < 510) or op[j - 2:j + 3, i - 2:i + 3].any()
        if not any(shut(x + (px - x) * t / 12, z + (pz - z) * t / 12) for t in range(13)) and (near is None or math.dist((px, pz), town) < near[0]): near = (math.dist((px, pz), town), px, pz)
    return (x, z), (round(near[1], 2), round(near[2], 2))


MEMO = None                                     # --break: an area whose part of the table is as it was is not laid again
def once(k, f):
    if MEMO is None: return f()
    k = json.dumps(k, ensure_ascii=False, sort_keys=True, default=str)
    if k not in MEMO: MEMO[k] = f()
    return MEMO[k]


def build(C, D, PR, fl):
    """everything out of one table: what the region file holds, the areas to be written, and what is wrong with the table"""
    key = {n: q['열쇠'] for n, q in C['몬스터'].items()}; bad = []; Q, L, Y = C['묘지'], C['층'], D['묘지']
    for F in [Y] + D['층']: bad += [f"{F['이름']}: '{n}'의 열쇠가 crypt5.json 몬스터에 없음" for n in sorted({m['이름'].rstrip('*') for m in F['몬스터']} - set(key))]
    if len(D['층']) > len(L['층마다']): bad.append(f"층이 {len(D['층'])}개인데 crypt5.json \"층마다\"는 {len(L['층마다'])}개")
    if bad: return None, None, bad, None
    mt, table, drop, G = monsters(C, D); nm = lambda s: key[s.rstrip('*')]; zones, portals, calm, rooms, note, made, doors = [], [], [], [], [], [], []

    def settle(A, seen, groups, cl, z, who, free=(), least=0.4, rooms=None, set3=None):    # the places of a ground's monsters, and who is 상 · 중 · 하 there. rooms: the kinds of each room of the table, for the sorting. set3: the three classes as crypt5.json "상중하" names them, instead of the sorting. Who stands on a place is drawn from all of the ground each time one is born there (server/src/wild.js born)
        kinds = sorted({k for _, r in groups for k in r}, key=lambda k: (mt[k]['lv'], k)); rk = sorted({r for _, r in groups}); at, lost = once([who, groups, cl], lambda: aside(A, seen, *spread(A, clear(A, seen | getattr(A, 'late', False), free), [(g, rk.index(r)) for g, r in groups], cl, len(zones) + 3))); tot = sum(g['마리'] for g, _ in groups); want = {k: sum(g['마리'] for g, _ in groups if nm(g['이름']) == k) / tot for k in kinds}; coin = {k: mt[k]['gc'] > 0 for k in kinds}; man = {nm(g['이름']): g['사람형'] for g, _ in groups}
        if set3:
            cs = [[key[n] for n in q] for q in set3]; s = sum(w for w, q in zip((70, 20, 10), cs) if q); got = {k: w / s / len(q) for w, q in zip((70, 20, 10), cs) for k in q}
            if sorted(got) != sorted(kinds) or sum(map(len, cs)) != len(kinds): bad.append(f'{who}: crypt5.json "상중하"의 몬스터가 표와 다름'); got = {k: got.get(k, 0) for k in kinds}
            men = sum(v for k, v in got.items() if coin[k])
        else: cs, got, men = classes(rooms or [(r, sum(g['마리'] for g, q in groups if q == r)) for r in rk], kinds, want, coin, least)
        if rooms and not set3: got = want; men = sum(v for k, v in want.items() if coin[k]); men < least - 0.005 and bad.append(f'{who}: 루엔 주는 몬스터의 몫 {men:.3f}, 정한 몫 {least}')
        if lost > tot * 0.03: bad.append(f'{who}: 몬스터 {tot}마리 가운데 {lost}마리가 설 자리를 찾지 못함')
        z.update(m=kinds, at=[[x, y] for x, y, _ in at]); note.append((who, tot, len(at), lost, cs, {mt[k]['name']: (round(want[k], 2), round(got[k], 2)) for k in kinds}, '루엔', round(men, 2), '사람형', round(sum(v for k, v in got.items() if man[k]), 2))); return cs
    # the graveyard
    A, o, into, mouths, _ = once(['yard', Y], lambda: yard(C, D, PR, dict(zi=1, fl=fl))); made.append((A, o)); own = load(os.path.join(W, 'world.json'))['blocks']; cl = [(*q['가운데'], q['반지름_m']) for q in Y['안전한곳']]
    if any(f'{A.bi + a}_{A.bj + b}' in own for a in range(A.nx) for b in range(A.nz)):              # it lies on the land: made a part of it
        yd = A; A, o, wrong = once(['join', Y, Q['놓는 자리'], Q.get('길 가리는 나무')], lambda: join.prepare(sys.modules[__name__], yd, o, Y, C['가는 길'][0]['땅'], C['묘지'].get('길 가리는 나무') == '치움')); bad += wrong; made[-1] = (A, o)
    joined = 'land' in o; calm += [[*A.at(q), q[2]] for q in cl]; lo, hi = map(int, Y['레벨'].split('~'))

    def near(m): e = min(Y['빈터'], key=lambda e: math.dist(e['가운데'], m['가운데'])); S_ = {nm(k) for k in e['몬스터']} if math.dist(e['가운데'], m['가운데']) < e['반지름_m'] + 8 else set(); S_ |= {nm(q['이름']) for q in sorted(Y['몬스터'], key=lambda q: math.dist(q['가운데'], m['가운데']))[:4]}; return tuple(sorted(S_))
    z = dict(n=Q['이름'], k=0, lv=lo, hi=hi, t=Q['t'], th=Q['th'], light=Q['빛'], c=A.at(centre(Y['둘레']))); rgn = {Q['이름']: settle(A, o['seen'], [(m, near(m)) for m in Y['몬스터']], cl, z, Q['이름'], set3=Q.get('상중하'))}; zones.append(z)
    bad += [f"묘지: 어귀 '{n}'가 어디로 이어지는지 crypt5.json 가는 길에 없음" for n in mouths if n not in {e['어귀'] for e in C['가는 길']}]
    for e in C['가는 길']:
        if e['어귀'] not in mouths: bad.append(f"묘지: 어귀 '{e['어귀']}'가 표에 없음"); continue
        if joined: continue                     # one walks in
        p, p2 = way_in(C, e['땅']); m = mouths[e['어귀']]; portals.append(dict(p=[*p], r=2, to=m['at'], n=Q['이름'], s=1, a=e['이름'])); portals.append(dict(p=m['p'], r=2.5, to=[*p2], n=e['땅'], s=1)); calm.append([*p, 24]); doors.append(p)
    more = {}
    if joined: e = C['가는 길'][0]; m = mouths[e['어귀']]; z['tp'] = [*e.get('순간이동 자리', m['at'])]; more = dict(signs=[dict(n=Q['이름'], p=o['say']['sign'])], land=join.stamp(sys.modules[__name__], o['land'].on))
    far = [[A.bi * B, A.bj * B, (A.bi + A.nx) * B, (A.bj + A.nz) * B, *[round(v, 1) for v in doors[0]]]] if doors else []; boss, last = [], dict(p=into['p'], at=into['at'], n=Q['이름'], r=into.get('r', 2))
    for i, F in enumerate(D['층']):
        A, o, way, U = once([i, F], lambda: floor(C, D, PR, i, F, dict(zi=len(zones) + 1, fl=fl))); made.append((A, o)); name = f"{L['이름']} {i + 1}층"; X = L['층마다'][i]; lo, hi = map(int, F['레벨'].split('~')); free = [s['둘레'] for s in F.get('몬스터없는방', [])]
        # calm ground round the stairs. A room without monsters (몬스터없는방) is no such ground: nobody is placed there, that is all, and no calm ground reaches into it
        cl = [(*centre(s['둘레']), max(math.dist(centre(s['둘레']), p) for p in s['둘레']) * 0.86) for s in F['안전한곳']] + [(*s['서는자리'], 20) for s in F['계단']]; calm += [[*A.at(q), round(q[2], 1)] for q in cl]; by, turn, put = {}, {}, []; man = {m['이름'].rstrip('*'): m['사람형'] for m in F['몬스터']}; own_ = X.get('방의 종류', {})
        for m in F['몬스터']:                    # "방의 종류": another kind for a group of a room, the groups in the order of the table
            q = m['방']; j = turn[q] = turn.get(q, -1) + 1; n = own_[q][j] if q in own_ else m['이름'].rstrip('*'); put.append({**m, '이름': n, '사람형': man[n]}); a = by.setdefault(q, [set(), 0]); a[0].add(nm(n)); a[1] += m['마리']
        bad += [f"{F['이름']} 방의 종류 {q}: 묶음 {turn.get(q, -1) + 1}개, 적힌 것 {len(v)}개" for q, v in own_.items() if len(v) != turn.get(q, -1) + 1]
        z = dict(n=name, k=4, lv=lo, hi=hi, t=0, th=L['th'], sn=F['이름'].split(' ', 1)[-1], light=lit(C, X), wait=1, rise=1, **({'rest': X['쉬는 시간 배']} if '쉬는 시간 배' in X else {})); rgn[name] = settle(A, o['seen'], [(m, (nm(m['이름']),)) for m in put], cl, z, F['이름'], free, X.get('루엔 몫', 0.4), [(tuple(sorted(a)), c) for a, c in by.values()], X.get('상중하')); bad += [f"{F['이름']} 몬스터 없는 방에 안전한 곳이 걸침: {q}" for P in free for q in cl if inside(P, q) or any(math.dist(p, q[:2]) < q[2] for p in P)]; zones.append(z); rooms.append([f"{i + 1}층/{r['열쇠']}" for r in F['방'] if r['열쇠'] not in A.bundled])
        if '위' in way and last: portals.append(dict(p=last['p'], r=last.get('r', 2), to=way['위']['at'], n=name, s=1)); portals.append(dict(p=way['위']['p'], r=2, to=last['at'], n=last['n'], s=1))
        else: bad.append(f"{F['이름']}: 위층과 이어지는 계단이 없음")
        last = dict(p=way['아래']['p'], at=way['아래']['at'], n=name) if '아래' in way else None
        if U: q = L['우두머리방']; zones.append(dict(n=q['이름'], k=4, lv=lo, hi=hi, t=0, th=L['th'], sn=U['이름'], light=lit(C, q))); boss.append([q['열쇠'], *A.at(U['보스자리'])])
    if last: bad.append(f"{D['층'][-1]['이름']}: 내려가는 계단이 갈 곳이 없음")
    q = D['층'][-1].get('막은 계단')          # as far as one goes for now: its stairs down lie under fallen stones, and whoever comes near is told
    if q: more['say'] = [[made[-1][0].at(q['서는자리']), 7, C['막은 계단 글']]]
    if not boss and '우두머리방' in L: bad.append('우두머리 방이 표에 없음')
    for A, _ in made: bad += A.warn
    for A, _ in made[1 if joined else 0:]:       # its blocks are files of their own: none may be one of the world's
        hit = [k for a in range(A.nx) for b in range(A.nz) if (k := f'{A.bi + a}_{A.bj + b}') in own]
        if hit: bad.append(f"{A.name}: 세계에 이미 있는 블록 {', '.join(hit)}에 걸침")
    for p in portals:                           # the levels of the ground a way leads to
        q = next((z for z in zones + load(os.path.join(W, 'world.json'))['zones'] if z['n'] == p['n']), None)
        if q and q.get('hi'): p.update(lv=q['lv'], hi=q['hi'])
    return dict(**more, v=1, table='', wait=C['기다림'], rooms=sum(rooms, []), far=far, zones=zones, portals=portals, calm=calm, bosses=boss, nomark=[[L['블록'][0] * B, L['블록'][1] * B, (L['블록'][0] + len(D['층']) * L['사이']) * B, (L['블록'][1] + 4) * B]], mt=mt, rgn=rgn, drop=drop, see=[s for A, _ in made for s in getattr(A, 'see', [])]), made, bad, (table, note, G)


def FL_OLD(C, fl): return [fl[n] for n in C['묘지'].get('바닥 두 벌') or C['묘지']['바닥'][-1:]]        # the floors of the graveyard the land has not: its own dry grass and bare earth (or, without a bundle, the worn stone under the chapel)


def yard_file(C, q): return os.path.join(arg('--bundles', ''), C['묘지']['바닥 묶음'], '바탕', q['그림'])


BREAKS = [('문 하나의 폭을 2 m로', lambda D: D['층'][0]['문'][3].update(지나는폭_m=2.0)),
          ('문을 벽에서 9 m 옮김', lambda D: D['층'][1]['문'][2].update(가운데=[v + 9 for v in D['층'][1]['문'][2]['가운데']])),
          ('길 하나를 없앰', lambda D: D['층'][2]['길'].pop(0)),
          ('세간으로 문을 막음', lambda D: D['층'][2]['세간자리'].append({'방': None, '둘레': [[D['층'][2]['문'][5]['가운데'][0] + a, D['층'][2]['문'][5]['가운데'][1] + b] for a, b in ((-6, -6), (6, -6), (6, 6), (-6, 6))], '물건': '-', '막음': True})),
          ('내려가는 계단을 없앰', lambda D: D['층'][0]['계단'].pop()),
          ('모르는 몬스터 이름', lambda D: D['층'][-1]['몬스터'][0].update(이름='없는 것')),
          ('몬스터 무리를 방 밖으로', lambda D: D['층'][-1]['몬스터'][3].update(가운데=[v + 120 for v in D['층'][-1]['몬스터'][3]['가운데']])),
          ('묘지 어귀를 묘지 밖으로', lambda D: D['묘지']['어귀'][0].update(자리=[D['묘지']['어귀'][0]['자리'][0] - 60, D['묘지']['어귀'][0]['자리'][1]])),
          ('막은 어귀 하나를 다시 엶', lambda D: D['묘지']['어귀'].append(dict(이름='동쪽 어귀', 자리=D['묘지']['막은어귀'][0]['자리'], 폭_m=12.0))),
          ('돌더미를 문 앞에 쌓음', lambda D: D['층'][0]['돌더미'][0].update(둘레=[[D['층'][0]['문'][7]['가운데'][0] + a, D['층'][0]['문'][7]['가운데'][1] + b] for a, b in ((-6, -6), (6, -6), (6, 6), (-6, 6))])),
          ('몬스터 없는 방에 몬스터', lambda D: D['층'][4]['몬스터'][0].update(방=D['층'][4]['몬스터없는방'][0]['방'], 가운데=centre(D['층'][4]['몬스터없는방'][0]['둘레']))),
          ('보스 문을 막음', lambda D: next(F for F in D['층'] if '우두머리방' in F)['우두머리방']['문'].update(지나는폭_m=0.5))]


def main():
    f = sys.argv[1]; raw = open(f, 'rb').read(); sha = hashlib.sha1(raw).hexdigest(); see = os.path.join(HERE if O == W else O, 'crypt5_check.json')
    if '--same' in sys.argv: ok = os.path.exists(see) and load(see)['table'] == sha == load(os.path.join(W, 'crypt5.json')).get('table'); print('지은 땅과 같은 표' if ok else '표가 바뀌었습니다: 다시 지으세요'); sys.exit(not ok)
    C, D = load(os.path.join(HERE, 'crypt5.json')), json.loads(raw); D['층'] = D['층'][:C.get('여는 층')]; F = D['층'][-1]     # "여는 층": the table goes on below, the game does not yet
    for s in [s for s in F['계단'] if C.get('여는 층') and not s['갈래'].startswith('올')]: F['계단'].remove(s); F['막은 계단'] = s
    at = arg('--at') or arg('--place'); C['묘지']['놓는 자리'] = [float(v) for v in at.split(',')] if at else C['묘지']['놓는 자리']
    if '--place' in sys.argv and O == W: sys.exit('--place는 --out 폴더와 함께만 씁니다. 진짜로 옮기려면 crypt5.json의 "놓는 자리"를 고치세요.')
    if '--floors' in sys.argv: C['층 묶음'] = {k: dict(zip(('묶음', '설정'), v.split(':'))) for k, v in (q.split('=') for q in arg('--floors').split(','))}
    new = lambda: Props(C, arg('--art')); PR = new(); fdir = arg('--floor'); wf = {q['im']: q for q in load(os.path.join(W, 'world.json'))['floors'] if 'o' not in q}; FL = {'흑': dict(im='f_c5_dark.webp', c=[0, 0, 0], foot='stone', cut=1)}
    for n, q in C['바닥 그림'].items():
        if isinstance(q, dict): c = np.asarray(Image.open(yard_file(C, q)).convert('RGB'), np.float32).mean((0, 1)); FL[n] = dict(m=q['m'], im=f'f_c5_{len(FL)}.webp', c=[round(float(v)) for v in c], foot=q['foot'])
        elif q in wf: FL[n] = {k: v for k, v in wf[q].items() if k != 'm'}
        else: c = np.asarray(Image.open(os.path.join(fdir, q + '.webp')).convert('RGB'), np.float32).mean((0, 1)); FL[n] = dict(im=f'f_c5_{len(FL)}.webp', c=[round(float(v)) for v in c], foot='stone')
    fl = {n: i for i, n in enumerate(FL)}
    if '--break' in sys.argv:
        global MEMO
        MEMO, miss = {}, 0; bad = build(C, D, PR, fl)[2]; print('성한 표:', len(bad), '가지 어긋남', flush=True); miss += len(bad) > 0
        for n, how in BREAKS:
            T = copy.deepcopy(D)
            try: how(T)
            except (IndexError, StopIteration): print('해당 없음', '|', n); continue     # it speaks of a floor that is not open
            try: bad = build(C, T, new(), fl)[2]
            except (SystemExit, KeyError, IndexError, ValueError, TypeError) as e: bad = [f'{type(e).__name__}: {e}']
            miss += not bad; print('알아챔' if bad else '놓침', '|', n, '|', len(bad), '|', bad[0] if bad else '', flush=True)
        sys.exit(miss)
    R, made, bad, more = build(C, D, PR, fl)
    for t in bad: print('어긋남:', t)
    if bad and not os.environ.get('TRIAL'): sys.exit('표를 고친 뒤 다시 돌리세요. 아무것도 쓰지 않았습니다.')
    table, note, G = more
    for n in note: print(*n)
    if 'land' in made[0][1]: print('땅에 이음', {k: v for k, v in made[0][1]['say'].items()})
    for A, o in made: print(A.name, '블록', A.bi, A.bj, f'{A.nx}x{A.nz}', '원점', A.ox, A.oz, '놓은 것', len(A.put), '걷는 땅', o['look']['area'], '문', len(o['look']['doors']), '가장 좁은 문', min((d[5] for d in o['look']['doors']), default=None), '방', len(o['look']['rooms']))
    if '--check' in sys.argv or '--at' in sys.argv: return
    stem = lambda bl: {b[2].get('n', k) for k, b in bl.items()}; keep = stem(load(os.path.join(O, 'crypt5.json')).get('blocks') or {}) if os.path.exists(os.path.join(O, 'crypt5.json')) else set(); names, blocks = {}, {}; at = {}
    for m, (A, _) in enumerate(made):           # the part of a floor each picture of a whole-floor bundle stands in: 72 x 80 m, row by row and back
        for n, x, z, *_ in A.put:
            if f'{m}층' in C.get('층 묶음', {}): i, j = int((x - A.bi * B) // 72), int((z - A.bj * B) // 80); at.setdefault(PR.P.get(n, {}).get('of', n), set()).add(m * 10000 + j * 100 + (99 - i if j % 2 else i))
    for i, (x, z) in enumerate(getattr(made[0][0], 'lamps', [])): PR.lamp(made[0][0], *made[0][0].at((x, z)), C['묘지']['길가 화로']['불빛'], i, '빛')     # on the land only: the bowls come with a floor's bundle
    for A, _ in made: A.lift = lift_maps(A, PR)                     # before the pages: they let the pictures go
    ph = PR.pages({n: min(v) for n, v in at.items() if len(v) == 1})
    Image.new('RGB', (1021, 489)).save(os.path.join(O, 'f_c5_dark.webp'), 'WEBP', quality=10)
    for n, q in C['바닥 그림'].items():
        if isinstance(q, dict): shutil.copyfile(yard_file(C, q), os.path.join(O, FL[n]['im']))
        elif q not in wf: shutil.copyfile(os.path.join(fdir, q + '.webp'), os.path.join(O, FL[n]['im']))
    for A, o in made: blocks.update(join.write(sys.modules[__name__], A, PR, names, o, FL_OLD(C, fl)) if 'land' in o else write(A, PR, names, o['zone'], o['seen'], o['outside'], o['kind'], o['fl'], o['amounts'], o['dark'], o['tone']))
    if 'map' in made[0][1]: R['maps'] = [made[0][1]['map']]
    elif os.path.exists(os.path.join(O, 'c5_map.webp')): os.remove(os.path.join(O, 'c5_map.webp'))
    for k in keep - stem(blocks) - set(load(os.path.join(W, 'world.json'))['blocks']):      # blocks this table no longer has
        for t, e in (('t', 'webp'), ('d', 'png'), ('x', 'webp'), ('h', 'webp'), ('g', 'webp'), ('o', 'bin')):
            if os.path.exists(q := os.path.join(O, f'{t}_{k}.{e}')): os.remove(q)
    use = {n for n in names if n in PR.P}
    for _ in range(3): use |= {q for n in use for q in PR.P[n].get('an', [])} | {PR.P[n]['b'] for n in use}
    for e in PR.P.values(): 'fd' in e and e.update(fm=1)                                        # its walls thin out for monsters and other players too
    was = list(load(os.path.join(O, 'crypt5.json')).get('ph') or {}) if os.path.exists(os.path.join(O, 'crypt5.json')) else []
    R.update(table=sha, floors=[{'m': [25, 25], **v} for v in FL.values()], blocks=blocks, names=list(names), size={n: PR.W[n]['s'][3:5] for n in names if n in PR.W}, ph=ph, props={n: e for n, e in PR.P.items() if n in use}); json.dump(R, open(os.path.join(O, 'crypt5.json'), 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))
    json.dump(dict(table=sha, areas=[o['look'] for _, o in made], yard=dict(mouths=[[e['이름'], *made[0][0].at(e['자리'])] for e in D['묘지']['어귀']], closed=[[e['이름'], [made[0][0].at(p) for p in e['둘레']]] for e in D['묘지'].get('막은어귀', [])], **({'on': made[0][1]['say'], 'land': made[0][1]['field']} if 'land' in made[0][1] else {}))), open(see, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
    sys.path.insert(0, os.path.join(HERE, '..')); import ownpages; ownpages.run(O, 'crypt5', was=was, land=W)                                                  # the land's and its own widely strewn pictures once more, on pages a screen uses whole
    if O == W: shutil.copyfile(os.path.join(O, 'crypt5.json'), os.path.join(W, '../../server/shared/crypt5.json'))   # the server's own copy
    for (lv, el), q in sorted(table.items()): print(f"Lv{lv}{'*' if el else ''} hp {q['hp']} exp {q['exp']} coin {q['gold']} dmg {q['dmg']} ac {q['ac']} hit {q['hitB']} <- {q['of'][:8]}")
    L = ['그림이 아직 없어 비워 둔 것 (곳 | 갈래 | 이름 | 변 | 수. 벽은 칸, 나머지는 개. 벽의 이름은 표의 그림 이름)', ''] + [f'{a} | {b} | {c} | {d} | {v:g}' for (a, b, c, d), v in sorted(PR.none.items())] + ['', '있는 그림으로 세워 둔 것 (곳 | 이름 | 수)', ''] + [f'{a} | {b} | {v}' for (a, b), v in sorted(PR.used.items())]
    if arg('--list'): open(arg('--list'), 'w', encoding='utf8').write('\n'.join(L) + '\n')
    print('비워 둔 것', len(PR.none), '가지: 벽', f"{sum(v for k, v in PR.none.items() if k[1] == '벽'):g}칸", '세간', sum(v for k, v in PR.none.items() if k[1] == '세간'), '묘지 물건', sum(v for k, v in PR.none.items() if k[1] == '물건'))
    fs = [f'{t}_{k}.{e}' for k in stem(blocks) for t, e in (('t', 'webp'), ('d', 'png'), ('x', 'webp'), ('h', 'webp'), ('g', 'webp'), ('o', 'bin'))] + [f'p{p}.webp' for p in ph] + ['crypt5.json'] + [v['im'] for v in FL.values() if v['im'].startswith('f_c5')] + list(PR.files); sz = {f: os.path.getsize(os.path.join(O, f)) for f in fs if os.path.exists(os.path.join(O, f))}
    print('파일', len(sz), '개', round(sum(sz.values()) / 1024), 'KB', {t: round(sum(v for f, v in sz.items() if f.startswith(t)) / 1024) for t in ('d_', 'x_', 'h_', 'g_', 'o_', 'p9', 'f_', 'q_', 'crypt')}, '물건', len(R['props']), '쪽', ph)


if __name__ == '__main__': main()
