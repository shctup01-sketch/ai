# recolour forged landmark sprites whose Meshy texture came out in the wrong colours (the shared texture prompt leans to brown wood):
#   python3 tools/world/lmcolor.py <forge dir>
# Each listed sprite keeps its own light and shade (the brightness of every pixel, stretched over the sprite's own range) and takes
# a colour ramp from dark to light; k is how much of the ramp replaces the original colour. 'glow' paints the darkest creases of a
# lava spire ember-orange. Shadows (_s.png) are untouched. Run after run.js and before mkpack.py.
import sys, glob, re
import numpy as np
from PIL import Image
RAMP = {   # base: (dark, mid, light, k, glow)
    'crystal':      ((22, 18, 60), (70, 90, 190), (200, 235, 255), 0.92, None),
    'frozenknight': ((40, 62, 88), (120, 165, 200), (235, 248, 255), 0.85, None),
    'iceshrine':    ((46, 52, 62), (120, 132, 146), (232, 242, 250), 0.8, None),
    'lavaspire':    ((10, 8, 10), (38, 32, 34), (96, 86, 84), 0.95, (255, 110, 20)),
    'obelisk':      ((70, 30, 20), (160, 86, 56), (232, 172, 120), 0.85, None),
    'saltpillar':   ((120, 108, 110), (214, 200, 200), (255, 250, 248), 0.9, None),
    'sandribs':     ((84, 74, 64), (186, 174, 152), (246, 238, 222), 0.9, None),
    'anchor':       ((28, 20, 16), (98, 62, 40), (168, 112, 70), 0.8, None),
    'burnthouse':   ((12, 10, 10), (48, 40, 36), (110, 96, 86), 0.75, None),
    'dragonskull':  ((60, 52, 44), (150, 138, 118), (226, 216, 194), 0.8, None),
    'arcane':       ((20, 22, 34), (78, 84, 108), (196, 228, 255), 0.78, None),
    'bonepile':     ((60, 54, 46), (164, 152, 132), (236, 228, 210), 0.6, None),
    'darkaltar':    ((8, 6, 12), (40, 32, 54), (120, 92, 160), 0.8, None),
    'dragonegg':    ((18, 10, 10), (86, 34, 26), (186, 112, 84), 0.8, None),
}
def ramp(t, c0, c1, c2):
    t = t[..., None]; a = np.array(c0, float) / 255; b = np.array(c1, float) / 255; c = np.array(c2, float) / 255
    return np.where(t < 0.5, a + (b - a) * (t * 2), b + (c - b) * (t * 2 - 1))
n = 0
for f in sorted(glob.glob(sys.argv[1] + '/zz_lm_*.png')):
    m = re.fullmatch(r'.*/zz_lm_(\w+?)_\d+\.png', f)
    if not m or m.group(1) not in RAMP: continue
    c0, c1, c2, k, glow = RAMP[m.group(1)]
    a = np.asarray(Image.open(f).convert('RGBA')).astype(float) / 255; rgb = a[..., :3]; al = a[..., 3]
    lum = rgb @ np.array([0.3, 0.59, 0.11]); on = al > 0.5
    lo, hi = np.percentile(lum[on], 2), np.percentile(lum[on], 98); t = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1)
    out = rgb * (1 - k) + ramp(t, c0, c1, c2) * k
    if glow:   # cracks: the darkest tenth glows, brightest at the very bottom of the crease
        g = np.clip((0.16 - t) / 0.16, 0, 1) ** 1.5
        out = out * (1 - g[..., None]) + np.array(glow, float)[None, None] / 255 * g[..., None]
    a[..., :3] = np.clip(out, 0, 1); Image.fromarray((a * 255).astype('uint8')).save(f); n += 1
print('recoloured', n)
