# The pages of pictures of one place, put together again by where the pictures are seen (village.py calls it): what stands on one screen lies on the same few small pages, so that a phone
# need not open sixteen megabytes for one bush. The pages come from the lossless copies the build kept (keep), so nothing is packed with loss twice.
import json, math, os
import numpy as np
from PIL import Image

SIDE, GAP = 1024, 2


def keep(folder, W):
    """from now on every page written to W is kept in folder too, without loss"""
    os.makedirs(folder, exist_ok=True); own = Image.Image.save; W = os.path.normpath(os.path.abspath(W))
    def save(im, f, *a, **k):
        own(im, f, *a, **k); f = os.fspath(f) if isinstance(f, (str, os.PathLike)) else ''; n = os.path.basename(f)
        if n[:1] == 'p' and n[1:-5].isdigit() and n.endswith('.webp') and os.path.normpath(os.path.dirname(os.path.abspath(f))) == W: own(im, f'{folder}/{n[:-5]}.png', compress_level=1)
    Image.Image.save = save


def lay(items, side=SIDE):
    """a page for these (w, h): each as low as it goes, the tall ones first. Returns {index: (x, y)}, width, height, or None if they do not fit"""
    top = np.zeros(side + GAP, int); at = {}
    if len(items) == 1: return {0: (0, 0)}, items[0][0], items[0][1]
    for i in sorted(range(len(items)), key=lambda i: (-items[i][1], -items[i][0])):
        w, h = items[i]
        if w > side: return None
        s = np.lib.stride_tricks.sliding_window_view(top[:side], w).max(1); x = int(s.argmin()); y = int(s[x])
        if y + h > side: return None
        at[i] = (x, y); top[x:x + w + GAP] = y + h + GAP
    return at, max(at[i][0] + items[i][0] for i in at), max(at[i][1] + items[i][1] for i in at)


def repack(W, first, blocks, folder, view=(25, 32), step=9):
    """first: the number of the first page to be made anew; blocks: where the place is; view: half a screen and what is painted beside it, in metres"""
    with open(f'{W}/props.json', encoding='utf8') as h: J = json.load(h)
    P = J['props']; N = list(P); R = {}; pts = {}
    for n, p in P.items():
        for k in ('s', 'sh'):
            if 'im' not in p and p.get(k) and p[k][0] >= first: R.setdefault(tuple(p[k][:5]), []).append((n, k))
    for k in blocks:
        i, j = map(int, k.split('_')); far = 11000 if i > 40 else 0      # the market lies far off: it is thought of as near, so that the map of who sees what stays small
        if os.path.exists(f'{W}/o_{k}.bin'):
            for n, a, b in np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3): pts.setdefault(N[n], []).append((i * 256 + a / 16 - far, j * 256 + b / 16 - far))
    for n, p in P.items():                   # a moving picture is seen where the thing stands that moves, a light where its lamp is
        for m in list(p.get('an') or []) + ([p['gw']['of']] if p.get('gw') else []) + ([p['sl']['of'], p['sl']['sh']['of']] if p.get('sl') else []): pts.setdefault(m, []).extend(pts.get(n, []))
    A = np.array([q for v in pts.values() for q in v]); x0, z0 = A.min(0); nx, nz = [int(v // step) + 1 for v in A.max(0) - A.min(0)]
    def seen(L):
        v = np.zeros((nz, nx), bool)
        for a, b in {(round(a / 3) * 3, round(b / 3) * 3) for a, b in L}: v[max(0, math.ceil((b - z0 - view[1]) / step)):int((b - z0 + view[1]) // step) + 1, max(0, math.ceil((a - x0 - view[0]) / step)):int((a - x0 + view[0]) // step) + 1] = True
        return v.ravel()
    K = list(R); V = np.array([seen([q for n in {n for n, _ in R[k]} for q in pts.get(n, [])]) for k in K]); area = np.array([k[3] * k[4] for k in K], float); f = V.mean(1); left = set(range(len(K))); pages = []
    cost0 = {q: V[[i for i in range(len(K)) if K[i][0] == q]].any(0).mean() * J['ph'][q] * 2048 * 4 / 1e6 for q in {k[0] for k in K}}
    F = V.astype(np.float32); own = F.sum(1)      # (sums by one product: whole coasts have thousands of pictures)
    while left:
        L = np.array(sorted(left)); a = L[(area[L] * (f[L] + 1e-4)).argmax()]; mine = [int(a)]; left.discard(int(a)); u = V[a].copy(); best = lay([K[a][3:5]], max(SIDE, K[a][3], K[a][4])); sort = np.zeros(len(K), bool)
        while left and max(K[a][3:5]) <= SIDE:      # what is seen most nearly at the same places joins, as long as there is room; what did not fit once is not tried on this page again
            L = np.array([i for i in left if not sort[i] and K[i][3] <= SIDE and K[i][4] <= SIDE])
            if not len(L): break
            both = F[L] @ u.astype(np.float32); one = own[L] + u.sum() - both; got = None; full = sum(area[i] for i in mine)
            for q in np.argsort(-(both / np.maximum(1, one) + 1e-9 * area[L]), kind='stable'):
                b = int(L[q]); t = lay([K[i][3:5] for i in mine + [b]]) if full + area[b] <= SIDE * SIDE else None
                if t is None: sort[b] = True; continue
                if both[q] < 0.12 * max(1, one[q]) and f[b] > 0 and len(mine) > 3 and full > 0.45 * SIDE * SIDE: break
                got = b; break
            if got is None: break
            mine.append(got); left.discard(got); best = t; u |= V[got]
        pages.append((mine, best, u))
    src = {}; new = {}
    def page(n):
        if n not in src: g = f'{folder}/p{n}.png'; src[n] = Image.open(g if os.path.exists(g) else f'{W}/p{n}.webp').convert('RGBA'); src[n].load()
        return src[n]
    for q in range(first, len(J['ph'])): page(q)
    J['ph'] = J['ph'][:first]; cost = 0
    for i, (mine, (at, w, h), u) in enumerate(pages):
        im = Image.new('RGBA', (w, h))
        for k, m in enumerate(mine): c = K[m]; im.paste(page(c[0]).crop((c[1], c[2], c[1] + c[3], c[2] + c[4])), at[k]); new[c] = [first + i, *at[k], c[3], c[4]]
        im.save(f'{W}/p{first + i}.webp', quality=90 if all(os.path.exists(f'{folder}/p{K[m][0]}.png') for m in mine) else 95, method=6, alpha_quality=100, exact=False); J['ph'].append(h); cost += u.mean() * w * h * 4 / 1e6
    for q in src:
        if q >= first + len(pages): os.remove(f'{W}/p{q}.webp')
    for k, L in R.items():
        for n, s in L: P[n][s] = new[k] + list(P[n][s][5:])
    J['pages'] = first + len(pages)
    with open(f'{W}/props.json', 'w', encoding='utf8', newline='') as h: json.dump(J, h, ensure_ascii=False, separators=(',', ':'))
    print(f'그림 쪽을 다시 담음: {len(cost0)}쪽 -> {len(pages)}쪽, 한 화면에서 여는 크기 {sum(cost0.values()):.0f} -> {cost:.0f} MB')
