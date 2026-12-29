"""The two mushroom folk in the colours of the new map's dead mushrooms: caps of dried blood and muddy purple, spots like old bone, bodies brown and ash grey.

    python -I -X utf8 tools/mobs/shroom.py <the toned set> <folder to write>

Only colour and lightness change: shape, opacity and shadow stay. Every point is told apart by its own colour (cap or not) and by how much cap is round it (a pale
point amid cap is a spot, any other is body), so nothing flickers from frame to frame. Afterwards: tools/mobs/apply.py <folder> rpg shroom_red shroom_violet."""
import json, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from importlib.util import spec_from_file_location, module_from_spec
_s = spec_from_file_location('coat', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coat.py')); coat = module_from_spec(_s); _s.loader.exec_module(coat)
LW = np.array([.299, .587, .114])
#        colour of the cap in light and in shade, how light it goes; spots; body in light and in shade
LOOK = {'shroom_red': dict(cap=((112, 56, 44), (54, 26, 24)), top=58, spot=(142, 122, 88), stop=92, body=((126, 102, 76), (74, 66, 60)), btop=92),
        'shroom_violet': dict(cap=((92, 70, 84), (46, 38, 50)), top=72, spot=(140, 124, 94), stop=98, body=((120, 104, 84), (70, 66, 66)), btop=98)}
def st(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def tone(y, light, shade, top):
    """a lightness (0..1 of what the part had) as colour: the shade's own tint below, the light's above"""
    k = st(y, .15, .75)[..., None]; c = np.array(shade, float) * (1 - k) + np.array(light, float) * k; return c / (c @ LW)[..., None] * (np.clip(y, 0, 1.15) * top)[..., None]
def frame(rgb, al, T, hc, hb, sz):
    v = rgb @ LW; mx, mn = rgb.max(-1), rgb.min(-1); cap = st((mx - mn) / np.maximum(mx, 1), .26, .46) * st(mx, 14, 30); w = (al > .5).astype(float) + 1e-4; r = max(2, round(sz * .055)); near = coat.blur(cap * w, r) / coat.blur(w, r); spot = st(near, .38, .60)
    # relief: the old paint is flat in the light, so the small folds are made stronger
    r2 = max(1, round(sz * .02)); m = coat.blur(v * w, r2) / coat.blur(w, r2); f = np.exp(np.clip((v - m) / np.maximum(m, 30), -.35, .3) * .7)
    a = tone(np.clip(v / hc, 0, 1.2) ** .95 * f, *T['cap'], T['top']); b = tone(np.clip(v / hb, 0, 1.1) ** 1.15 * f, *T['body'], T['btop']); s = tone(np.clip(v / hb, 0, 1.1) ** 1.1 * f, T['spot'], np.array(T['spot']) * (.8, .72, .66), T['stop'])
    o = b * (1 - spot)[..., None] + s * spot[..., None]; return np.clip(o * (1 - cap)[..., None] + a * cap[..., None], 0, 255)
def one(a):
    src, dst, k, F = a; T = LOOK[k]; os.makedirs(f'{dst}/full/{k}', exist_ok=True); N = sorted(n for n in os.listdir(f'{src}/full/{k}') if n.endswith('.webp')); im = {n: np.asarray(Image.open(f'{src}/full/{k}/{n}').convert('RGBA')).astype(np.float32) for n in N}
    P = np.concatenate([q[q[..., 3] > 240][::97, :3] for q in im.values()]); P = P[P.max(1) > 20]; s = (P.max(1) - P.min(1)) / P.max(1); hc = np.percentile((P @ LW)[s > .46], 96); hb = np.percentile((P @ LW)[s < .2], 95); sz = F['cell'] * .5
    for n, q in im.items():
        o = q.copy(); new = frame(q[..., :3], q[..., 3] / 255, T, hc, hb, sz); sh = (q[..., :3].max(-1) < 14)[..., None]; o[..., :3] = np.where(sh, q[..., :3], new); Image.fromarray(np.rint(o).astype(np.uint8)).save(f'{dst}/full/{k}/{n}', lossless=True, exact=False, method=2)
    return k, round(float(hc)), round(float(hb))
if __name__ == '__main__':
    src, dst = sys.argv[1:3]; M = json.load(open(src + '/manifest.json', encoding='utf8')); os.makedirs(dst, exist_ok=True); shutil.copyfile(src + '/manifest.json', dst + '/manifest.json')
    with ProcessPoolExecutor(2) as ex: print(list(ex.map(one, [(src, dst, k, M['sprites'][k]['full']) for k in LOOK])))
