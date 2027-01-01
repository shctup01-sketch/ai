# Pages of its own for a region (rpg/world/<key>.json), made after the region has been built (crypt.py calls it at its end; by hand: python tools/world/ownpages.py rpg/world crypt5 [--dry]).
# The graveyard stands on the land's trees and walls, which lie scattered over thirty pages, and a floor shows a twentieth of some of its own: for one screen a phone fetched eleven pages, 4.4 MB, and
# used a sixth of them. Here the pictures of such pages are laid once more, with what is seen beside them, on small pages that only this region reads.
#   - a part that the land runs on into (the graveyard) is reached with the land's own pages in hand: what it shows of them stays on them. Pages of its own made the way there longer
#     (2.8 MB became 6.5), on a computer always, on a phone when it came through the fields. So it is the floors that get pages
#   - nothing is packed with loss a second time: the points are copied and kept without loss. Every page is read back, and the tool stops if one point differs
#   - a point without loss weighs about twice as much. So a page is left alone unless moving its pictures makes a screen lighter (tried page by page, the places where people arrive count most)
#   - the old pages, the blocks and the order of the region's names stay as they are: a game that was open during the update goes on with its old table and finds what that names
#   - a prop of the land that moved becomes one of the region ("c5v_grove_132a", "v0": what it was called); a prop of the region keeps its name, and where it was ("s0", "sh0")
#   - a page number is not used again by the next build
import io, json, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repack import lay

FIRST, LAST, SIDE = 1000, 3900, 1024
VIEW, STEP = (25, 32), 9          # half a screen and what is painted beside it, in metres (as repack.py); how close together the places lie that are looked at
FILES = 0.05                       # what a megabyte of new files counts against a megabyte of a screen
pic = lambda s: tuple(s[:5])


def load(p):
    with open(p, encoding='utf8') as h: return json.load(h)


def undo(R):
    """the region as its own build left it. Returns the pages this tool had made"""
    was = {int(k) for k in R['ph'] if FIRST <= int(k) <= LAST}; R['ph'] = {k: v for k, v in R['ph'].items() if int(k) not in was}
    R['names'] = [R['props'][n].get('v0', n) if n in R['props'] else n for n in R['names']]; R['props'] = {n: p for n, p in R['props'].items() if 'v0' not in p}
    for p in R['props'].values():
        for k in ('s', 'sh'):
            if k + '0' in p: p[k] = [*p.pop(k + '0'), *p[k][5:]]
    return was


class Plan:
    """which pictures are seen from where, and what a screen weighs when some of them lie on new pages"""
    def __init__(self, W, R, P, land=None):
        self.W, self.P, self.land, self.img, self.size, self.pt = W, P, land or W, {}, {}, {}; at = {}
        for k, b in R['blocks'].items():
            i, j = map(int, k.split('_')); o = f"{W}/o_{(b[2] or {}).get('n') or k}.bin"
            if not os.path.exists(o): sys.exit(f'{o}: 블록의 물건 표가 없습니다')
            else:
                for q, x, z in np.fromfile(o, '<i2').reshape(-1, 3).tolist():
                    if R['names'][q] in P: at.setdefault(R['names'][q], set()).add((round((i * 256 + x / 16) / 3) * 3, round((j * 256 + z / 16) / 3) * 3))
        for n in list(at):                         # a moving picture is seen where the thing stands that moves, a light where its lamp is
            for m in list(P[n].get('an') or []) + ([P[n]['gw']['of']] if P[n].get('gw') else []):
                if m in P and m != n: at.setdefault(m, set()).update(at[n])
        self.props = at; parts = []                # parts that lie together: the land, each floor
        for k in sorted(R['blocks']):
            b = tuple(map(int, k.split('_'))); g = [g for g in parts if any(abs(b[0] - c[0]) < 2 and abs(b[1] - c[1]) < 2 for c in g)]; parts = [q for q in parts if q not in g] + [sum(g, [b])]
        self.parts = []; n = 0
        for g in parts:
            L = np.array([q for v in at.values() for q in v if (int(q[0] // 256), int(q[1] // 256)) in g])
            if len(L): a, b = L.min(0); w, h = [int(v // STEP) + 1 for v in L.max(0) - L.min(0)]; self.parts.append((set(g), a, b, w, h, n)); n += w * h
        self.n = n; pts, pc = {}, {}
        for m, L in at.items():
            p = P[m]; other = P.get(p.get('lo') or '')      # a phone draws a turned tree as the side it holds already: only a computer reads the other one
            for s in [p[k] for k in ('s', 'sh') if p.get(k) and not (k == 's' and 'im' in p)]: pts.setdefault(pic(s), set()).update(L); pc[pic(s)] = pc.get(pic(s), True) and other is not None
            for s in [other[k] for k in ('s', 'sh') if other.get(k)] if other else []: pts.setdefault(pic(s), set()).update(L); pc[pic(s)] = False
        self.K = sorted(pts); self.pc = [pc[c] for c in self.K]; self.V = np.array([self.seen(pts[c]) for c in self.K]); self.area = np.array([c[3] * c[4] for c in self.K], float); self.on = {}
        for i, c in enumerate(self.K): self.on.setdefault(c[0], []).append(i)
        for q in self.on: self.page(q)
        self.F = self.V.astype(np.float32); self.own = self.F.sum(1); self.w = self.area * [self.bare(c[0]) for c in self.K]      # bytes a picture takes without loss
        world = f'{self.land}/world.json'; out = set(load(world)['blocks']) if os.path.exists(world) else set(); by = np.zeros(n, bool)
        for g, *_, w, h, a in self.parts: by[a:a + w * h] = any(f'{i}_{j}' in out for i, j in g)
        self.held = {i for i, c in enumerate(self.K) if str(c[0]) not in R['ph'] and self.V[i][by].any()}      # the land's pictures where the land runs on
        self.any = self.V.any(0); self.come = np.zeros(n, bool)
        for x, z, *_ in R['calm']: self.come |= self.seen([(x, z)], (STEP / 2, STEP / 2))
        self.come &= self.any

    def page(self, q):
        if q not in self.img: f = next(f for d in (self.W, self.land) if os.path.exists(f := f'{d}/p{q}.webp')); self.size[q] = os.path.getsize(f); self.img[q] = Image.open(f).convert('RGBA')
        return self.img[q]

    def bare(self, q):
        """bytes a point of this page takes without loss: from a third of it, in strips (the pages differ: 1.5 to 4 times what they weigh now)"""
        if q not in self.pt: im = self.img[q]; a = np.asarray(im); a = np.concatenate([a[y:y + 48] for y in range(0, a.shape[0], 144)]); b = io.BytesIO(); Image.fromarray(a).save(b, 'WEBP', lossless=True, quality=60, method=2, exact=False); self.pt[q] = len(b.getvalue()) / (a.shape[0] * a.shape[1])
        return self.pt[q]

    def seen(self, L, view=VIEW):
        out = np.zeros(self.n, bool)
        for g, x0, z0, w, h, at in self.parts:
            v = np.zeros((h, w), bool)
            for a, b in L:
                if (int(a // 256), int(b // 256)) in g: v[max(0, math.ceil((b - z0 - view[1]) / STEP)):int((b - z0 + view[1]) // STEP) + 1, max(0, math.ceil((a - x0 - view[0]) / STEP)):int((a - x0 + view[0]) // STEP) + 1] = True
            out[at:at + w * h] = v.ravel()
        return out

    def lay(self, take, sure=True):
        """these pictures on new pages: what is seen most nearly at the same places lies together. sure=False: a guess of what fits, by the area alone"""
        K, area, F, own, V = self.K, self.area, self.F, self.own, self.V; out = []; big = np.array([max(c[3:5]) > SIDE for c in K]); pc = np.array(self.pc)
        for kind in range(4):                      # apart: what people see where they arrive, and what only a computer reads
            left = np.zeros(len(K), bool); left[[i for i in take if pc[i] * 2 + (not V[i][self.come].any()) == kind]] = True
            while left.any():
                a = int(np.where(left, area * (own + 1), -1).argmax()); m = [a]; left[a] = False; u = V[a].copy(); n = own[a]; full = area[a]; best = lay([K[a][3:5]], max(SIDE, *K[a][3:5])) if sure else None
                L = np.flatnonzero(left & ~big) if not big[a] else np.zeros(0, int); both = F[L][:, u].sum(1)
                while len(L):
                    ok = area[L] + full <= SIDE * SIDE * (1 if sure else 0.85); L, both = L[ok], both[ok]
                    if not len(L): break
                    one = own[L] + n - both; q = int((both / np.maximum(1, one) + 1e-9 * area[L]).argmax()); b = int(L[q])
                    if both[q] < 0.5 * max(1, one[q]) and full > 0.06 * SIDE * SIDE: break
                    t = lay([K[i][3:5] for i in m + [b]]) if sure else None; L, both = np.delete(L, q), np.delete(both, q)
                    if sure and t is None: continue
                    m.append(b); left[b] = False; full += area[b]; best = t; more = V[b] & ~u; u |= more; n += more.sum()
                    if more.any() and len(L): both = both + F[L][:, more].sum(1)
                out.append((m, best, u))
        return out

    def weigh(self, take, pages):
        """megabytes of pages for the screen at every place, when these pictures lie on these new pages"""
        v = np.zeros(self.n); b = np.zeros(len(self.K), bool); b[list(take)] = True
        for q, I in self.on.items():
            if I := [i for i in I if not b[i]]: v += self.V[I].any(0) * float(self.size[q])
        for m, _, u in pages: v += u * sum(self.w[i] for i in m)
        return v / 1e6

    def best(self, say):
        mean = lambda v: v[self.any].mean() + v[self.come].mean(); take = set(); told = []
        for q, I in self.on.items():               # each page for itself: all its pictures go, or those seen where people arrive, or none
            use = (self.V[I] * self.area[I][:, None]).sum(0)[self.V[I].any(0)].mean() / np.prod(self.img[q].size); got = (0, [])
            for go in ([i for i in I if i not in self.held], [i for i in I if i not in self.held and self.V[i][self.come].any()]):
                if use > 0.6 or not go: continue
                p = self.lay(go, False); stay = [i for i in I if i not in set(go)]; now = sum(u * sum(self.w[i] for i in m) for m, _, u in p) + (self.V[stay].any(0) * float(self.size[q]) if stay else 0)
                gain = mean(self.V[I].any(0) * float(self.size[q]) - now) - FILES * sum(self.w[i] for i in go); got = max(got, (gain, go), key=lambda g: g[0])
            if got[1]: take |= set(got[1]); told.append(f"p{q} {use * 100:.0f}%{'' if len(got[1]) == len(I) else ' 도착하는 곳만'}")
        say('옮길 쪽:', ', '.join(told)); return take


def same(W, land, A, B, names):
    """the last look before the table is written: what every name showed and what it shows now, cut out of the files by both tables, point by point. Stops at the first that differs"""
    img, done, n = {}, set(), 0
    def cut(s):
        if s[0] not in img: img[s[0]] = np.asarray(Image.open(next(f for d in (W, land or W) if os.path.exists(f := f'{d}/p{s[0]}.webp'))).convert('RGBA'))
        return img[s[0]][s[2]:s[2] + s[4], s[1]:s[1] + s[3]]
    todo = list(names)
    while todo:
        a, b = todo.pop()
        if (a, b) in done or a not in A: continue
        done.add((a, b)); p, q = A[a], B[b]; odd = [k for k in {*p, *q} - {'s', 'sh', 'an', 'gw', 'lo', 'v0', 's0', 'sh0'} if p.get(k) != q.get(k)]
        for k in ('s', 'sh'):
            if not p.get(k) or k == 's' and 'im' in p: odd += [k] * (p.get(k) != q.get(k)); continue
            u, v = cut(p[k]), cut(q[k]); n += 1
            if p[k][3:] != q[k][3:] or u.shape != v.shape or (u[..., 3] != v[..., 3]).any() or (u[u[..., 3] > 0] != v[u[..., 3] > 0]).any(): odd.append(k)
        if len(p.get('an') or []) != len(q.get('an') or []): odd.append('an')
        if odd: sys.exit(f'{a} -> {b}: 전과 다릅니다 ({", ".join(odd)}). 표를 쓰지 않았습니다')
        todo += [*zip(p.get('an') or [], q.get('an') or [])] + ([(p['gw']['of'], q['gw']['of'])] if p.get('gw') else []) + ([(p['lo'], q['lo'])] if p.get('lo') else [])
    return n


def run(W, key, say=print, dry=False, was=(), land=None):
    """W: the folder of the region's files, land: that of the world when it is another one. was: the pages this tool made for the build before, when the region's file has just been written anew"""
    f = f'{W}/{key}.json'; R = load(f); was = undo(R) | {int(q) for q in was if FIRST <= int(q) <= LAST}; J = load(f'{land or W}/props.json')['props']; P = {**J, **R['props']}; X = Plan(W, R, P, land); take = X.best(say); pages = X.lay(take)
    def told(now):
        old = X.weigh(set(), [])
        for g, *_, w, h, a in X.parts: s = slice(a, a + w * h); v, c = X.any[s], X.come[s]; say(f'{key} {min(g)}: 한 화면의 그림판 {old[s][v].mean():.2f} -> {now[s][v].mean():.2f} MB, 가장 무거운 곳 {old[s].max():.2f} -> {now[s].max():.2f}, 도착하는 곳 {old[s][c].mean():.2f} -> {now[s][c].mean():.2f}')
    if dry: told(X.weigh(take, pages)); return say(f'새 쪽 {len(pages)}장, {sum(X.w[i] for m, *_ in pages for i in m) / 1e6:.1f} MB쯤')
    for n in [n for n in os.listdir(W) if n[0] == 'p' and n[1:-5].isdigit() and FIRST <= int(n[1:-5]) <= LAST and int(n[1:-5]) not in was]: os.remove(f'{W}/{n}')      # those of the build before the last one
    num = max(was, default=FIRST - 1) + 1; num = FIRST if num + len(pages) > LAST else num; to = {}; now = X.weigh(take, []); new = 0
    for m, (at, w, h), u in pages:
        im = Image.new('RGBA', (w, h)); g = f'{W}/p{num}.webp'
        for k, i in enumerate(m): c = X.K[i]; im.paste(X.page(c[0]).crop((c[1], c[2], c[1] + c[3], c[2] + c[4])), at[k]); to[c] = [num, *at[k], c[3], c[4]]
        im.save(g, 'WEBP', lossless=True, quality=100, method=4, exact=False); a, b = np.asarray(im), np.asarray(Image.open(g).convert('RGBA')); s = a[..., 3] > 0
        if (a[..., 3] != b[..., 3]).any() or (a[s] != b[s]).any(): sys.exit(f'{g}: 점이 같지 않습니다')
        R['ph'][str(num)] = h; z = os.path.getsize(g); new += z; now += u * z / 1e6; num += 1
    told(now)
    # every prop whose pictures moved
    move = lambda p: any(p.get(k) and not (k == 's' and 'im' in p) and pic(p[k]) in to for k in ('s', 'sh')); pre = key.replace('rypt', '') + 'v_'; near = set(X.props) | {P[n]['lo'] for n in X.props if P[n].get('lo') in P}
    hit = {n for n in near if move(P[n])}; ref = lambda p: list(p.get('an') or []) + ([p['gw']['of']] if p.get('gw') else []) + ([p['lo']] if p.get('lo') else [])
    while more := {n for n in near - hit if n not in R['props'] and any(m in hit and m not in R['props'] for m in ref(P[n]))}: hit |= more      # what names one that has a new name needs one too
    name = {n: n if n in R['props'] else pre + n for n in hit}
    for n in sorted(hit):
        p = dict(P[n])
        for k in ('s', 'sh'):
            if p.get(k) and not (k == 's' and 'im' in p) and pic(p[k]) in to:
                if n in R['props']: p[k + '0'] = list(p[k][:5])
                p[k] = [*to[pic(p[k])], *p[k][5:]]
        if p.get('an'): p['an'] = [name.get(m, m) for m in p['an']]
        if p.get('gw'): p['gw'] = {**p['gw'], 'of': name.get(p['gw']['of'], p['gw']['of'])}
        if p.get('lo'): p['lo'] = name.get(p['lo'], p['lo'])
        if n not in R['props']: p['v0'] = n
        R['props'][name[n]] = p
    was_n, R['names'] = R['names'], [name.get(n, n) for n in R['names']]; n = same(W, land, P, {**J, **R['props']}, [*zip(was_n, R['names']), *name.items()])
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(R, h, ensure_ascii=False, separators=(',', ':'))
    say(f'{key}: 그림 {len(to)}장을 새 쪽 {len(pages)}장({new / 1e6:.1f} MB, p{num - len(pages)}~p{num - 1})에 점 그대로 베낌, 두 표로 잘라 견준 그림 {n}장 모두 같음, 이름을 바꾼 땅의 물건 {sum(n != m for n, m in name.items())}가지')


if __name__ == '__main__': run(sys.argv[1], sys.argv[2], dry='--dry' in sys.argv)
