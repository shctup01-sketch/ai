# sharpen every monster sheet in place (not portraits); the file never grows: lower WebP quality step by step until it fits
import os, sys, glob, io
from multiprocessing import Pool
from PIL import Image, ImageFilter
def one(p):
    s0 = os.path.getsize(p); im = Image.open(p).convert('RGBA'); r, g, b, a = im.split(); rgb = Image.merge('RGB', (r, g, b))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=2.2, percent=50, threshold=3)).filter(ImageFilter.UnsharpMask(radius=0.7, percent=80, threshold=2))
    out = Image.merge('RGBA', (*rgb.split(), a))
    for q in (84, 81, 78, 75):
        bf = io.BytesIO(); out.save(bf, 'WEBP', quality=q, alpha_quality=90, method=6)
        if bf.tell() <= s0 * 1.01: break
    open(p, 'wb').write(bf.getvalue()); return s0, bf.tell(), q
if __name__ == '__main__':
    fs = sorted(f for f in glob.glob('rpg/mobs/*/*.webp') if not f.endswith('port.webp'))
    a = b = 0; qs = {}
    with Pool(3) as pl:
        for i, (s0, s1, q) in enumerate(pl.imap_unordered(one, fs)):
            a += s0; b += s1; qs[q] = qs.get(q, 0) + 1
            if i % 50 == 0: print(i, len(fs), a >> 20, b >> 20, qs, flush=True)
    print('DONE', a >> 20, 'MB ->', b >> 20, 'MB', qs, flush=True)
