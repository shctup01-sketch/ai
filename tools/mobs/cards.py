#!/usr/bin/env python3
"""The still pictures of the remastered monsters for the encyclopedia and the cards: rpg/mobs/<id>/full.webp (whole body, longest side 300) and port.webp (256 square).
Cut from the team's "full" set (first standing frame, turned three quarters), shadow taken off.

   python3 -I tools/mobs/cards.py <monsters/final> <rpg folder>"""
import json, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageFilter
from scipy import ndimage as N
SRC, RPG = sys.argv[1:3]; M = json.load(open(SRC + '/manifest.json'))['sprites']
def one(k):
    F = M[k]['full']; A = F['ka']['idle']; r = A['r']; x, y, w, h, off = F['trim'][str(r)][5:10]
    im = Image.open(f'{SRC}/full/{k}/{r}_1.webp').convert('RGBA').crop((0, 0, w, h)) if F.get('split') else Image.open(f'{SRC}/full/{k}/{r}.webp').convert('RGBA').crop((0, off, w, off + h))
    a = np.asarray(im).astype(float); lum = a[..., :3].max(2); al = a[..., 3]
    sh = np.median(al[(lum < 12) & (al > 20) & (al < 200)]) if ((lum < 12) & (al > 20) & (al < 200)).sum() > 50 else 0
    if sh:   # the shadow: black at one opacity. Keep what is near something solid or coloured, and take the shadow's share out of soft edges
        solid = (al > sh + 40) | ((lum >= 12) & (al > 30)); keep = N.binary_dilation(solid); al = np.where(keep & ~((lum < 12) & (al <= sh + 12)), al, 0)
    a[..., 3] = al; im = Image.fromarray(a.astype('uint8'), 'RGBA'); b = Image.fromarray(((al > 24) * 255).astype('uint8')).getbbox(); im = im.crop(b).convert('RGBa'); d = f'{RPG}/mobs/{k}/'
    def fit(n): s = n / max(im.size); q = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS).convert('RGBA'); return q.filter(ImageFilter.UnsharpMask(1.2, 60, 2)) if s > 1 else q
    fit(300).save(d + 'full.webp', quality=84, method=6); p = fit(244); P = Image.new('RGBA', (256, 256)); P.paste(p, ((256 - p.width) // 2, (256 - p.height) // 2)); P.save(d + 'port.webp', quality=84, method=6); return k
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as x: print(len(list(x.map(one, M))), 'cards')
