# Where the little ripples of the beach run up the sand: along the edge of the sea of a finished world, one place every nine metres or so, each with the way the shore runs there. world.json "rip" (index.html, drawRip)
#   python ripples.py <rpg/world> <folder of the pictures 물결_1.png ...> <물가 띠 5/바다>      along the strips of the shore themselves: their edge is the line the water rests at
#   python ripples.py <rpg/world> <folder of the pictures> <metres>                         along the edge of the closed sea, moved so far out
import json, math, os, shutil, sys
import numpy as np
from PIL import Image
import groundblock, groundplan

W12, STEP = 12.0, 9.0                         # how long one strip is; how far to the next (both ends run out to nothing over two and a half metres)


def shoreline(W, WJ):
    """the edge of the sea as lines of points half a metre apart, the sea on the right hand of who walks along them (x east, z south)"""
    B = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 20]; i0, j0 = min(b[0] for b in B), min(b[1] for b in B); H, L = (max(b[1] for b in B) - j0 + 1) * 512, (max(b[0] for b in B) - i0 + 1) * 512; blue = np.zeros((H, L), np.uint8); red = np.ones((H, L), np.uint8); got = np.zeros((H, L), bool)
    for i, j in B: d = np.asarray(Image.open(f'{W}/d_{i}_{j}.png').convert('RGB')); s = np.s_[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512]; blue[s] = d[..., 2]; red[s] = d[..., 0] & 1; got[s] = True
    lab = groundblock.label(blue == 7); n = np.bincount(lab.ravel()); n[0] = 0; sea = n[lab] > 40000; walk = groundplan.away((red == 0) & got, 60) / 2; E = {}
    for y, x in zip(*np.nonzero(sea)):        # the sides of the cells between sea and land, each going round with the sea on its right
        for dy, dx, a, b in ((-1, 0, (y, x), (y, x + 1)), (0, 1, (y, x + 1), (y + 1, x + 1)), (1, 0, (y + 1, x + 1), (y + 1, x)), (0, -1, (y + 1, x), (y, x))):
            v, u = y + dy, x + dx
            if 0 <= v < H and 0 <= u < L and got[v, u] and not sea[v, u] and walk[v, u] < 25: E.setdefault(a, []).append(b)
    lines = []; ends = {b for q in E.values() for b in q}
    while E:
        a = next((k for k in E if k not in ends), None) or next(iter(E)); p = [a]
        while a in E: b = E[a].pop(); (E.pop(a) if not E[a] else 0); p.append(b); a = b
        if len(p) > 40: lines.append(np.array([(x / 2 + i0 * 256, y / 2 + j0 * 256) for y, x in p]))
    return lines


def smooth(p, r):                             # the steps of the cells taken out of the line
    q = np.pad(p, ((r, r), (0, 0)), mode='edge'); c = np.cumsum(np.vstack([np.zeros((1, 2)), q]), 0); return (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)


def strong(im):                               # the white edge half as strong again, so that it is seen at a glance; the wet film under it as it was
    a = np.asarray(im, np.float32).copy(); w = ((a[..., :3].min(2) - 105) / 60).clip(0, 1); a[..., 3] *= 1 + 0.55 * w; return Image.fromarray(a.clip(0, 255).round().astype(np.uint8))


def along(W, WJ, folder):
    """the edge the strips of the shore have, where one can come near it, and where heaps of stones lie on it"""
    import beach
    N = list(json.load(open(f'{W}/props.json', encoding='utf8'))['props']); Q = beach.pieces(folder, '물가 자료.json'); L, S = [], []
    for c in beach.coast(W, WJ, N, Q): p, _ = beach.path(c, Q); L.append(p); S += [(x + Q[n]['d'][0] / 2, z + Q[n]['d'][1] / 2) for n, x, z in c if n.endswith('곧음2')]
    return L, S


def reach(W, WJ):
    """is there ground to walk on within so many metres?"""
    D = {}
    def f(x, z, r=20):
        for u in range(-r, r + 1, 4):
            for v in range(-r, r + 1, 4):
                if u * u + v * v > r * r: continue
                i, j = math.floor((x + u) / 256), math.floor((z + v) / 256); k = f'{i}_{j}'
                if k not in D: D[k] = np.asarray(Image.open(f'{W}/d_{k}.png').convert('RGB'))[..., 0] & 1 if k in WJ['blocks'] else None
                if D[k] is not None and not D[k][int((z + v - j * 256) * 2), int((x + u - i * 256) * 2)]: return True
        return False
    return f


def lay(W, art, off=0.0):
    WJ = json.load(open(f'{W}/world.json', encoding='utf8')); at = []; L, stones = (shoreline(W, WJ), []) if isinstance(off, float) else along(W, WJ, off); near = reach(W, WJ) if not isinstance(off, float) else lambda x, z: True; off = off if isinstance(off, float) else 0.0
    for p in L:
        q = smooth(smooth(p, 7), 5); n = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        for s in np.arange(W12 / 2, n[-1] - W12 / 2, STEP):
            g = lambda d: np.array([np.interp(s + d, n, q[:, k]) for k in (0, 1)]); a, b, c = g(-4.5), g(0), g(4.5); u, v = b - a, c - b; turn = abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], (u * v).sum())))
            if turn > 38: continue            # a sharp corner: the straight strip would lie across it
            t = (c - a) / np.hypot(*(c - a)); m = (a + 2 * b + c) / 4
            if near(*m): at.append([round(float(m[0] - t[1] * off), 2), round(float(m[1] + t[0] * off), 2), round(math.degrees(math.atan2(t[1], t[0])), 1), *([0.4] if any(math.hypot(m[0] - u, m[1] - v) < 6.5 for u, v in stones) else [])])      # over stones it only shimmers
    im = []
    for i in range(1, 9):
        f = f'{art}/물결_{i}.png'
        if os.path.exists(f): im.append(f'ripple_{i}.webp'); e = strong(Image.open(f).convert('RGBA')); e.save(f'{W}/ripple_{i}.webp', quality=86, method=6, alpha_quality=90)
    if not im: raise SystemExit('물결 그림이 없습니다')
    WJ['rip'] = dict(im=im, n=20, w=e.width, h=e.height // 20, y0=49, ppm=40.84, at=at)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print(f'잔물결 {len(at)}곳, 그림 {len(im)}장')


if __name__ == '__main__': lay(sys.argv[1], sys.argv[2], (sys.argv[3] if os.path.isdir(sys.argv[3]) else float(sys.argv[3])) if len(sys.argv) > 3 else 0.0)
