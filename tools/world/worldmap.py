# The whole-world map the game opens from the minimap: every continent block's ground at 128 px per block, the old town's own
# minimap laid over its rectangle, soft relief from the collision cells; also stores where each zone's name goes (world.json 'c').
#   python3 worldmap.py <rpg/world> <rpg/town>     (gen.py runs it too)
import sys, json, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFilter
PB = 128; SPc = 0.479425538604203; PPM = 26.83; X0 = -251.4472; TOP = 117.7026
def run(d, town):
    W = json.load(open(d + '/world.json')); keys = [tuple(map(int, k.split('_'))) for k in W['blocks']]; cont = [k for k in keys if k[0] < 30]
    i0 = min(k[0] for k in cont); i1 = max(k[0] for k in cont) + 1; j0 = min(k[1] for k in cont); j1 = max(k[1] for k in cont) + 1; bh = PB * SPc; w = (i1 - i0) * PB; h = int(round((j1 - j0) * bh))
    im = Image.new('RGB', (w, h), (30, 66, 88)); Zn = np.zeros(((j1 - j0) * 64, (i1 - i0) * 64), np.uint8); Bl = np.ones(Zn.shape, bool)
    for bi, bj in cont:
        g = Image.open('%s/g_%d_%d.webp' % (d, bi, bj)).convert('RGB'); y0 = int(round((bj - j0) * bh)); y1 = int(round((bj - j0 + 1) * bh)); im.paste(g.resize((PB, y1 - y0), Image.LANCZOS), ((bi - i0) * PB, y0))
        a = np.asarray(Image.open('%s/d_%d_%d.png' % (d, bi, bj))); Zn[(bj - j0) * 64:(bj - j0 + 1) * 64, (bi - i0) * 64:(bi - i0 + 1) * 64] = a[4::8, 4::8, 1]; Bl[(bj - j0) * 64:(bj - j0 + 1) * 64, (bi - i0) * 64:(bi - i0 + 1) * 64] = (a[..., 0] & 1).reshape(64, 8, 64, 8).mean((1, 3)) > 0.5
    # the old town: its own minimap, clipped to its rectangle with a feathered edge
    try:
        mm = Image.open(town + '/minimap.webp').convert('RGB'); T = json.load(open(town + '/town.json')); s = PB / 256.0 / PPM      # map px -> world-map px
        ow, oh = int(T['W'] * s), int(T['H'] * s); mm = mm.resize((ow, oh), Image.LANCZOS); px = lambda x, z: ((x - i0 * 256) * PB / 256, (z - j0 * 256) * bh / 256); c = 0.7071
        r = W['old']['rect']; m = 10; cor = [((X - Z) * c, (X + Z) * c) for X, Z in ((r[0] + m, r[2] + m), (r[1] - m, r[2] + m), (r[1] - m, r[3] - m), (r[0] + m, r[3] - m))]
        mk = Image.new('L', (w, h), 0); ImageDraw.Draw(mk).polygon([px(x, z) for x, z in cor], fill=255); mk = mk.filter(ImageFilter.GaussianBlur(2.5)); ox, oy = px(X0, -TOP / SPc)
        lay = Image.new('RGB', (w, h)); lay.paste(mm, (int(round(ox)), int(round(oy)))); im = Image.composite(lay, im, mk)
    except Exception as e: print('old town minimap not laid:', e)
    # relief: ridges, walls and water edges read a little darker, like ink on a chart
    e = ndi.gaussian_filter(Bl.astype(np.float32), 0.8); sh = np.asarray(Image.fromarray((e * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255
    a = np.asarray(im, np.float32); land = np.abs(a - np.array([30, 66, 88])).sum(2) > 24; a *= (1 - 0.16 * sh * land)[..., None]; a = np.clip((a - 128) * 1.06 + 131, 0, 255)
    Image.fromarray(a.astype(np.uint8)).save(d + '/map.webp', 'WEBP', quality=84, method=6)
    # where each zone's name sits: the middle of its widest part
    for i, z in enumerate(W['zones']):
        z.pop('c', None); m_ = Zn == i + 1
        if i >= 100 or z['k'] > 2 or m_.sum() < 40: continue
        lab, n = ndi.label(m_); big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1); dt = ndi.distance_transform_edt(big); jj, ii = np.unravel_index(dt.argmax(), dt.shape); z['c'] = [int((ii + 0.5) * 4 + i0 * 256), int((jj + 0.5) * 4 + j0 * 256)]
    W['map'] = dict(x=i0 * 256, z=j0 * 256, w=(i1 - i0) * 256, h=(j1 - j0) * 256, pw=w, ph=h)
    json.dump(W, open(d + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('map.webp %dx%d' % (w, h))
if __name__ == '__main__': run(sys.argv[1], sys.argv[2])
