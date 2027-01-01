"""Brings a new figure, baked with its materials already right, to the light of the open lands: nothing of its shading, grain or outline is changed.

    python -X utf8 tools/mobs/field.py <folder with the sheets as baked> <out folder> [level] [colour]

The fields lie in green light and the figures on them stand at one brightness (stand.py LEVEL, CAST). The same two things are done here to every sheet with the same
numbers: the green is taken out beforehand, and the middle of the body on the standing sheet is brought to <level>. Lights are held by a soft ceiling, the shadow on
the ground stays black. Run cutsheets.py on the result."""
import os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stand import LUM, CAST

if __name__ == '__main__':
    src, out = sys.argv[1:3]; level = float(sys.argv[3]) if len(sys.argv) > 3 else 70; colour = float(sys.argv[4]) if len(sys.argv) > 4 else 1.2
    fs = sorted(f for f in os.listdir(src) if re.fullmatch(r'\db?\.webp', f)); os.makedirs(out, exist_ok=True)
    load = lambda f: np.asarray(Image.open(os.path.join(src, f)).convert('RGBA')).astype(np.float32)
    a = load('0.webp'); y = a[..., :3] @ LUM; gain = level / float(np.median(y[(a[..., 3] > 240) & (y > 6)])); top, kn = 214., 130.
    for f in fs:
        a = load(f); y = a[..., :3] @ LUM; v = y * gain; v = np.where(v > kn, kn + (top - kn) * np.tanh((v - kn) / (top - kn)), v)
        q = (v[..., None] + (a[..., :3] - y[..., None]) * (v / np.maximum(y, 1))[..., None] * colour) * CAST
        Image.fromarray(np.dstack([np.clip(q, 0, 255), a[..., 3]]).round().astype('uint8')).save(os.path.join(out, f), 'WEBP', lossless=True, exact=True, method=4)
    print(f'{len(fs)} sheets, x {gain:.2f}')
