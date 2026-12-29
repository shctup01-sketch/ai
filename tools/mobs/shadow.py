"""The shadow baked under a figure, made as dark as those of the new map (about 160 of 255; the old sheets have 80 to 86).

    python -I -X utf8 tools/mobs/shadow.py <folder with the old sheets> <folder to write> <sheet.webp> [more sheets]

Only what is black and faint is changed (its alpha times 1.95); colours and the body stay as they are. It is for figures that
are not in the 3D team's toned set (the druid's two shapes, the pets). Always start from the OLD sheets: twice makes it too dark,
so a sheet whose shadow is dark already is refused. Nothing but standard Python, numpy and Pillow."""
import io, os, sys
import numpy as np
from PIL import Image

LOW, HIGH = 13., 40.     # brightest channel: up to LOW a point is shadow, from HIGH on it is body

def dark(im):
    p = np.asarray(im.convert('RGBA')).copy(); b = p[..., :3].max(-1).astype(np.float32); a = p[..., 3].astype(np.float32)
    s = np.clip((HIGH - b) / (HIGH - LOW), 0, 1)
    up = np.interp(a, [0, 84, 100, 255], [0, 164, 172, 255])
    p[..., 3] = np.clip(np.rint(a + (up - a) * s), 0, 255).astype(np.uint8); return Image.fromarray(p)

def level(im):
    p = np.asarray(im.convert('RGBA')); m = (p[..., :3].max(-1) < 8) & (p[..., 3] > 30) & (p[..., 3] < 200); return float(np.percentile(p[..., 3][m], 75)) if m.sum() > 200 else 0.

if __name__ == '__main__':
    src, dst, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    for n in names:
        im = Image.open(os.path.join(src, n)); was = level(im)
        if was > 110: sys.exit(f'{n}: its shadow is dark already ({was:.0f})')
        out = dark(im); os.makedirs(os.path.dirname(os.path.join(dst, n)), exist_ok=True); out.save(os.path.join(dst, n), 'WEBP', quality=90, method=6, alpha_quality=90, exact=False); print(n, f'{was:.0f} -> {level(out):.0f}', os.path.getsize(os.path.join(src, n)) // 1024, '->', os.path.getsize(os.path.join(dst, n)) // 1024, 'KB')
