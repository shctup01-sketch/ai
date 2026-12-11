# python3 groundpost.py <render dir> <rpg/world> [mat ...] — the ground renders (groundrun.js) as overlay tiles: mid grey changes nothing, the
# render's light and colour around its own mean lift or darken and tint the ground colour under it. Relief strength is set per material.
import sys, numpy as np
from PIL import Image
STD = {'grass': 30, 'soil': 22, 'farm': 40, 'litter': 30}   # luminance spread of the tile (0..255 scale); the old flat tiles were 16-22, farm 44
src, dst = sys.argv[1:3]
for m in (sys.argv[3:] or STD):
    a = np.asarray(Image.open(f'{src}/{m}.png').convert('RGB')).astype(np.float32); d = a - a.reshape(-1, 3).mean(0)
    l = d @ np.array([0.3, 0.59, 0.11], np.float32); k = STD[m] / (l.std() + 1e-6)
    o = 128 + k * (l[..., None] + 0.6 * (d - l[..., None]))          # light and shade in full, the colour shifts a little softer
    Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(f'{dst}/m_{m}.webp', quality=92, method=6); print(m, a.shape[1::-1], 'gain %.2f' % k)
