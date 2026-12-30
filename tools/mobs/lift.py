"""A bird whose picture can be drawn higher than its shadow: the shadow baked under it is taken off its body and put into a second half of the
same sheet, below (mobs.json "air": how many metres more it flies when it is left in peace; the page's drawMob0 lifts the body alone).

    python -I -X utf8 tools/mobs/lift.py <sprite name>          at the root of the repository, once: a sheet that has its second half already is refused"""
import json, os, sys
import numpy as np
from PIL import Image

def grow(m, r):
    for _ in range(r):
        q = np.pad(m, 1); m = q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]
    return m

def biggest(m):
    """the largest piece that hangs together"""
    L = np.where(m, np.arange(1, m.size + 1).reshape(m.shape), 0)
    while True:
        q = np.pad(L, 1); n = np.where(m, np.maximum.reduce([q[1 + y:q.shape[0] - 1 + y, 1 + x:q.shape[1] - 1 + x] for y in (-1, 0, 1) for x in (-1, 0, 1)]), 0)
        for ax, flip in ((0, 0), (0, 1), (1, 0), (1, 1)):                       # and along whole runs at once, so that it is soon done
            v = np.flip(n, ax) if flip else n; v = np.moveaxis(v, ax, 0); k = np.zeros(v.shape[1], v.dtype)
            for r in range(v.shape[0]): k = np.where(v[r] > 0, np.maximum(k, v[r]), 0); v[r] = k
        if (n == L).all(): break
        L = n
    c = np.bincount(L.ravel()); c[0] = 0; return L == c.argmax()

def split(p):
    """one frame: (the body, the shadow)"""
    a, b = p[..., 3], p[..., :3].max(-1); dark = (a > 20) & (b < 14) & (a < 200)
    if dark.sum() < 60: return p, np.zeros_like(p)
    core = biggest(dark & (a > 120)); lit = b > 40; low = np.nonzero(lit.any(1))[0].max() if lit.any() else 0; rest = dark & (a > 120) & ~grow(core, 2)
    for _ in range(3):                                                          # a shadow cut in two by a wing: its other half, under the bird
        if rest.sum() < core.sum() * .2: break
        c = biggest(rest); rest &= ~c
        if c.sum() > core.sum() * .2 and np.nonzero(c)[0].mean() > low - 6: core |= c
    s = grow(core, 3) & dark; s |= dark & ~s & ~grow(lit & ~grow(core, 1), 7); B = p.copy(); B[s] = 0        # and the crumbs that hang on no feather
    fill = ~grow(~grow(core, 5), 5); S = np.where(s, a, np.where(fill & (a > 20), 165, 0)).astype(np.float32)      # where a wing hid the shadow it is closed again
    for ax in (0, 1): S = (np.roll(S, 1, ax) + 2 * S + np.roll(S, -1, ax)) / 4                                       # softer: it is farther from the ground
    T = np.zeros_like(p); T[..., 3] = S.astype(np.uint8); return B, T

def sheet(n, f, q):
    P = np.asarray(Image.open(f'rpg/mobs/{n}/{f}').convert('RGBA'))
    if P.shape[0] != q[38] + q[39]: return f'{f}: not a sheet as it was baked'
    O = np.zeros((P.shape[0] * 2,) + P.shape[1:], np.uint8); H = P.shape[0]
    for i in range(8):
        w, h, y = q[i * 5 + 2:i * 5 + 5]
        for x in range(0, P.shape[1] - w + 1, w): O[y:y + h, x:x + w], O[H + y:H + y + h, x:x + w] = split(P[y:y + h, x:x + w].copy())
    Image.fromarray(O).save(f'rpg/mobs/{n}/{f}', 'WEBP', quality=90, method=6, alpha_quality=90); return f'{f} {os.path.getsize(f"rpg/mobs/{n}/{f}") // 1024} KB'

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    n = sys.argv[1]; J = json.load(open('rpg/mobs/mobs.json', encoding='utf-8')); J = J.get('mobs', J)[n]; F = sorted(x for x in os.listdir(f'rpg/mobs/{n}') if x[0].isdigit())
    with ProcessPoolExecutor(8) as ex: print(*ex.map(sheet, [n] * len(F), F, [J['trim'][f[0]] for f in F]), sep='\n')
