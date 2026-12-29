"""White monsters for the new map: their coat keeps its folds and takes a little of the land's colour, instead of looking like bare plaster.

    python -I -X utf8 tools/mobs/coat.py <monsters/final: the old bright set> <the toned set> <folder to write> [ids...]

Pressing down only the light parts puts a white coat into one narrow band. Here the whole range comes down along a curve (lightest 160 of 255), the fine
relief of fur and cloth is made stronger, shaded parts take a cold blue grey (snow, the tower) or an earthy brown (pasture, forest edge), and
earthy ones are dusty at the feet. Colours start from the old sheets, opacity (the darker shadow) comes from the toned ones: shapes do not change.
Every frame is worked on by itself; what depends on height is fixed to the ground line, so nothing flickers. Afterwards: tools/mobs/apply.py."""
import json, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image

# top: where the lightest 3 % go   g: how steeply the light part falls away   d: relief   s: colour of the shade   l: of the light   f: of the feet, and how much   lift: below 1 the middle tones come up, the lightest stay
COLD = dict(top=156, g=1.0, d=.55, s=(.80, .95, 1.15), l=(.985, 1.0, 1.02), k=.9, f=None)
EARTH = dict(top=152, g=1.1, d=.55, s=(1.09, .985, .83), l=(1.015, 1.0, .96), k=.8, f=((1.06, .965, .83), .34))
CURVE = ([0, .2, .4, .65, .82, .93, 1, 1.06], [0, .19, .31, .5, .69, .87, 1, 1.02])   # how light a point was (1: the lightest) and is
LOOK = {'wolf_frost': COLD, 'yeti': COLD, 'boss_tower': dict(COLD, d=.4), 'sheep_wild': dict(EARTH, g=1.6, d=.9), 'wolf_young': dict(EARTH, top=160, d=.8, lift=.55)}

def blur(a, r):
    for ax in (0, 1):
        for _ in range(2):
            p = np.pad(a, [(r + 1, r) if x == ax else (0, 0) for x in (0, 1)]); c = np.cumsum(p, ax); n = a.shape[ax]
            a = (np.take(c, range(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, range(0, n), ax)) / (2 * r + 1)
    return a

def frame(rgb, al, T, hi, up, sz):
    """rgb: colours (h, w, 3), al: opacity 0..1 of the old sheet; up: height above the ground line as a share of the body, per row"""
    v = rgb @ np.array([.299, .587, .114]); w = (al > .9).astype(float) + 1e-4; r = max(2, round(sz * .035)); b = blur(w, r); m = blur(v * w, r) / b; ed = np.clip((b - .45) / .4, 0, 1)   # less relief at the rim, where the old outline is rough
    x = np.clip(v / hi, 0, 1.06); y = T['top'] * np.interp(x ** T['g'], *CURVE)
    y *= np.exp(np.clip((v - m) / np.maximum(m, 40), -.4, .3) * T['d'] * ed)
    if T.get('lift'): q = np.maximum(y / T['top'], 0); y = T['top'] * (q + (q ** T['lift'] - q) * np.clip((q - .08) / .22, 0, 1))   # small and met first: as many folds, but seen in the grass at night
    y = np.where(y > T['top'], T['top'] + (y - T['top']) * .15, y); y = np.minimum(y, np.maximum(v, 1) * 1.0)
    sat = rgb.max(-1) - rgb.min(-1); own = np.clip((sat - 24) / 40, 0, 1)      # what has a colour of its own (horn, leather, eyes) keeps it
    dark = np.clip(1 - y / (T['top'] * .92), 0, 1) ** .8; t = np.array(T['l']) * (1 - dark[..., None]) + np.array(T['s']) * dark[..., None]; t = 1 + (t - 1) * (T['k'] * (1 - .8 * own))[..., None]
    if T['f']:
        z = (np.clip(1 - up / .42, 0, 1) ** 1.3)[:, None]; c, q = T['f']; t = t * (1 + (np.array(c) - 1) * (z * (1 - .7 * own))[..., None]); y = y * (1 - q * z)
    t /= (t @ np.array([.299, .587, .114]))[..., None]; return np.clip(rgb / np.maximum(v, 1)[..., None] * y[..., None] * t, 0, 255)

def one(a):
    src, ton, dst, k, F = a; T = LOOK[k]; os.makedirs(f'{dst}/full/{k}', exist_ok=True); im = {}; fsp = F.get('split'); idle = F['ka']['idle']; g = {}; V = []
    def sheets(r, i): return f'{r}_{i}.webp' if fsp else f'{r}.webp'
    def cells(A, i):
        x, y, w, h, off = F['trim'][str(A['r'])][i * 5:i * 5 + 5]; c = A.get('cols', A['n']); return [((j % c) * w, (0 if fsp else off) + (j // c) * h, w, h, y) for j in range(A['n'])]
    def load(n):
        if n not in im: im[n] = [np.asarray(Image.open(f'{d}/full/{k}/{n}').convert('RGBA')).astype(np.float32) for d in (src, ton)]; assert im[n][0].shape == im[n][1].shape
        return im[n]
    for i in range(8):   # the ground line and the height of the body, from standing still
        S = load(sheets(idle['r'], i))[0]; X, Y, w, h, y = cells(idle, i)[0]; c = S[Y:Y + h, X:X + w]; b = np.where((c[..., 3] > 235).sum(1) > 1)[0]; g[i] = (y + b[-1], b[-1] - b[0] + 1); V.append((c[..., :3] @ np.array([.299, .587, .114]))[c[..., 3] > 240])
    hi = np.percentile(np.concatenate(V), 97); sz = np.median([q[1] for q in g.values()]); out = {}
    for A in {v['r']: v for v in F['ka'].values()}.values():
        for i in range(8):
            n = sheets(A['r'], i); S, N = load(n); O = out.setdefault(n, N.copy())
            for X, Y, w, h, y in cells(A, i):
                c = S[Y:Y + h, X:X + w]; up = (g[i][0] - (y + np.arange(h))) / g[i][1]; new = frame(c[..., :3], c[..., 3] / 255, T, hi, up, sz)
                sh = c[..., :3].max(-1) < 14; O[Y:Y + h, X:X + w, :3] = np.where(sh[..., None], N[Y:Y + h, X:X + w, :3], new)
    for n, O in out.items(): Image.fromarray(np.rint(O).astype(np.uint8)).save(f'{dst}/full/{k}/{n}', lossless=True, exact=False, method=2)
    return k, round(float(hi))

if __name__ == '__main__':
    src, ton, dst = sys.argv[1:4]; ids = sys.argv[4:] or list(LOOK); M = json.load(open(src + '/manifest.json', encoding='utf8')); os.makedirs(dst, exist_ok=True); shutil.copyfile(src + '/manifest.json', dst + '/manifest.json')
    with ProcessPoolExecutor(5) as ex: print(list(ex.map(one, [(src, ton, dst, k, M['sprites'][k]['full']) for k in ids])))
