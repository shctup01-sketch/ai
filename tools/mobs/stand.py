"""Monsters that stand out from the ground (the owner, 2026-12-30: made too yellow and too close to the ground, they could not be told from it).

    python -I -X utf8 tools/mobs/stand.py <out folder> <sprite name> [more names]        run at the root of the repository

The colours are taken anew from the sheets as they were before they were darkened for the new map (version 390, BASE), the outline and the
shadow under the feet from the ones of now. Then, on the body alone:
  yellow  brown, straw and olive are made paler, each keeping its hue; red cloth and leaf green stay as they are
  light   a figure that is pale by nature is brought down towards MEAN, the brightest places are held down, the shades made deeper
          (the owner, the same day, on the first try: less white)
  rim     a thin cool light along the upper edge, as the light of the sky would give
Nothing but standard Python, numpy, Pillow and git."""
import io, os, subprocess, sys
import numpy as np
from PIL import Image

BASE, LIVE = '4e186f19', '147f12db'      # LIVE: version 391, for figures that came with the new map
GAIN, YEL, SAT, RIM, KNEE, MEAN, PULL, DEEP, FINE, BROAD = .95, .32, 1.12, .06, 160, 88, .72, 1.04, .45, .30
# brightness against BASE, share of the yellow cast taken out, colour, edge light, where the bright places start to be held down,
# the brightness figures are brought to, how strongly, depth of the shades, grain of the surface, and light against shade over a hand's width
if os.environ.get('STAND'): GAIN, YEL, SAT, RIM, KNEE, MEAN, PULL, DEEP, FINE, BROAD = map(float, os.environ['STAND'].split(','))

def old(path, rev=BASE):
    r = subprocess.run(['git', 'show', f'{rev}:{path}'], capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert('RGBA') if r.returncode == 0 else None

def level(n):          # one figure for all sheets of a monster: how bright its body is on the first sheet
    im = old(f'rpg/mobs/{n}/0.webp') or old(f'rpg/mobs/{n}/0.webp', LIVE); a = np.asarray(im).astype(np.float32)
    y = a[..., :3] @ np.array([.299, .587, .114], np.float32); return float(y[(a[..., 3] > 200) & (y > 24)].mean())

def blur(y, w, rad):          # inside the figure only: nothing of the empty ground is mixed in
    def one(a):
        for ax in (0, 1):
            q = np.cumsum(np.concatenate([np.zeros_like(a.take([0], ax)), np.pad(a, [(rad, rad) if k == ax else (0, 0) for k in (0, 1)])], ax), ax, dtype=np.float64); n = a.shape[ax]
            a = ((q.take(range(2 * rad + 1, 2 * rad + 1 + n), ax) - q.take(range(n), ax)) / (2 * rad + 1)).astype(np.float32)
        return a
    f = lambda a: one(one(a))
    return f(y * w) / np.maximum(f(w), 1e-3)

def stand(im, alpha, gain):
    p = np.asarray(im).astype(np.float32); c = p[..., :3]; b = c.max(-1); body = np.clip((b - 13) / 27, 0, 1)[..., None]
    y = c @ np.array([.299, .587, .114], np.float32); lo = c.min(-1); d = np.maximum(b - lo, 1)
    hue = np.where(c[..., 0] >= c[..., 1], (c[..., 1] - lo) / d, 2 - (c[..., 0] - lo) / d)      # 0 red, 1 yellow, 2 green
    warm = np.clip((hue - .12) / .3, 0, 1) * np.clip((1.75 - hue) / .4, 0, 1)                    # brown, straw and olive; red cloth and leaf green stay
    k = (SAT * (1 - YEL * warm))[..., None]; o = y[..., None] + (c - y[..., None]) * k
    t = np.clip(y * gain, 0, 255); t = np.where(t > KNEE, KNEE + (t - KNEE) * .35, t); t = np.where(t < KNEE, KNEE * (t / KNEE) ** DEEP, t); o = o * (t / np.maximum(y, 1))[..., None]
    w = (alpha > 150) * body[..., 0] + 1e-4; v = np.clip(o @ np.array([.299, .587, .114], np.float32), 0, 255); a, b2 = blur(v, w, 1), blur(v, w, 5)
    n = np.clip(v + FINE * (v - a) + BROAD * (a - b2), 0, 255); o = o * np.clip(n / np.maximum(v, 4), .35, 1.8)[..., None]          # leather, stone, fur and steel are told apart by this
    solid = (alpha > 150).astype(np.float32) * body[..., 0]; up = np.zeros_like(solid)
    for d, k in ((1, 1.), (2, .55)): up = np.maximum(up, k * np.clip(solid - np.pad(solid, ((d, 0), (0, 0)))[:-d], 0, 1))
    up = up[..., None] * RIM; o = o + (np.array([196, 208, 224], np.float32) - o) * up * (o < 190)
    o = c + (o - c) * body; return Image.fromarray(np.dstack([np.clip(np.rint(o), 0, 255), alpha]).astype(np.uint8))

def one(job):
    out, n, f, gain = job; path = f'rpg/mobs/{n}/{f}'; now = Image.open(path).convert('RGBA'); was = old(path)
    if was is None or was.size != now.size: was = old(path, LIVE)
    if was is None or was.size != now.size: return f'{n}/{f}: no older sheet of this size, left alone'
    im = stand(was, np.asarray(now)[..., 3], gain); os.makedirs(f'{out}/{n}', exist_ok=True)
    im.save(f'{out}/{n}/{f}', 'WEBP', quality=90, method=4 if os.environ.get('FAST') else 6, alpha_quality=90, exact=False); return ''

if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
    lev = {n: level(n) for n in sys.argv[2:]}; g = {n: GAIN * float(np.clip((MEAN / v) ** PULL, .6, 1.25)) for n, v in lev.items()}
    print(' '.join(f'{n}:{lev[n]:.0f}x{g[n]:.2f}' for n in lev))
    jobs = [(sys.argv[1], n, f, g[n]) for n in sys.argv[2:] for f in sorted(os.listdir(f'rpg/mobs/{n}')) if f.endswith('.webp') and f not in ('port.webp', 'full.webp') and (not only or f in only)]
    with ProcessPoolExecutor(int(os.environ.get('CPUS', 5))) as ex: bad = [r for r in ex.map(one, jobs) if r]
    print(len(jobs) - len(bad), 'sheets;', *bad, sep='\n')
