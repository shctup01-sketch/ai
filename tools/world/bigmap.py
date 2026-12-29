# The picture of the big map (rpg/world/map.webp): the open land as the game itself paints it, seen from far above, and the land that is not open yet under cloud, without a name.
#   python bigmap.py <rpg/world> <far.png of _시험/ground/far.js, two pictures' points to one of the map> <far.json> --일 <the island's work folder>
# world.json's "map" is written with it: where the picture lies (metres) and its size.
import json, math, os, sys
import numpy as np
from PIL import Image, ImageFilter
import groundplan, island

load, save = island.load, island.save; Image.MAX_IMAGE_PIXELS = None


def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def cloud(h, w, seed, sheet):
    """a bank of cloud: three sizes of the game's own mist sheets drawn over one another, thick and thin by a slow noise"""
    a = np.asarray(Image.open(sheet).convert('L'), np.float32) / 255; out = np.zeros((h, w), np.float32)
    for i, (s, k) in enumerate(((1100, .5), (520, .32), (260, .18))):
        t = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((s, s // 2), Image.LANCZOS), np.float32) / 255; t = np.roll(t, (37 * i + 11, 91 * i + 5), (0, 1)); out += k * np.tile(t, (h // t.shape[0] + 1, w // t.shape[1] + 1))[:h, :w]
    n = groundplan.noise(h, w, 230, seed, 4, (0, 0)); out = (out - out.min()) / max(1e-6, out.max() - out.min()); return np.clip(0.55 * out + 0.6 * n - 0.05, 0, 1)


def main():
    W, far, meta = sys.argv[1], Image.open(sys.argv[2]).convert('RGB'), load(sys.argv[3]); work = arg('--일'); K = load(f'{work}/땅 자료.json'); at = load(f'{island.DATA}/island.json')['자리']; WJ = load(f'{W}/world.json'); S = meta['S']; SP = meta['sp']
    G = np.asarray(Image.open(f'{work}/자리_구역.png')); sea = np.asarray(Image.open(f'{work}/자리_물.png')) > 127; rock = np.asarray(Image.open(f'{work}/자리_벼랑.png')) > 127
    named = [i + 1 for i, q in enumerate(K['구역']) if q.get('n')]; open_ = np.isin(G, named) & ~sea; y, x = np.nonzero(open_ & ~rock); m = 230
    x0, x1, z0, z1 = [float(v) for v in (x.min() + at[0] - m, x.max() + at[0] + m, y.min() + at[1] - m, y.max() + at[1] + m)]
    pw = 2304; k = pw / (x1 - x0); ph = round((z1 - z0) * SP * k); box = [(x0 - meta['x0']) * S, (z0 - meta['z0']) * S * SP, (x1 - meta['x0']) * S, (z1 - meta['z0']) * S * SP]
    im = far.crop([round(v) for v in box]).resize((pw, ph), Image.LANCZOS); a = np.asarray(im, np.float32)
    def field(b, r):                         # a yes or no of the island, soft over r metres, in the picture's points
        q = Image.fromarray((b * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)).crop([round(v) for v in (x0 - at[0], z0 - at[1], x1 - at[0], z1 - at[1])]); return np.asarray(q.resize((pw, ph), Image.BICUBIC), np.float32) / 255
    a = 255 * np.clip(a / 255, 0, 1) ** 0.74; g = a.mean(2, keepdims=True); a = np.clip(g + (a - g) * 1.08, 0, 255)                             # the game's light is dim: a map is read by day
    s = field(sea, 5)[..., None]; deep = field(sea, 60)[..., None]; a = a * (1 - s) + s * (np.array([[[30, 62, 78]]]) * (1 - deep) + deep * np.array([[[14, 34, 48]]])) ; e = np.clip(1 - abs(field(sea, 4) - 0.42) / 0.3, 0, 1)[..., None]; a = a * (1 - 0.45 * e) + e * 0.45 * np.array([[[150, 158, 140]]])
    known = np.maximum(field(open_, 26), field(sea, 40) * field(open_, 150) * 2.4); c = cloud(ph, pw, 7, arg('--안개', f'{W}/fog_1.webp')); f = np.clip((0.62 - known + 0.42 * (c - 0.5)) / 0.36, 0, 1)[..., None]; f = f * f * (3 - 2 * f)
    lit = np.clip(0.5 + 1.15 * (c - 0.45), 0.16, 1.05)[..., None]; fog = np.array([[[92, 97, 100]]]) * lit + np.array([[[10, 13, 16]]]); a = a * (1 - f) + fog * f
    v = np.mgrid[0:ph, 0:pw]; rim = np.minimum.reduce([v[1], pw - 1 - v[1], v[0] * 1.4, (ph - 1 - v[0]) * 1.4]) / 170; a *= (0.42 + 0.58 * np.clip(rim, 0, 1) ** 0.7)[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f'{W}/map.webp', 'WEBP', quality=84, method=6); WJ['map'] = {'x': round(x0), 'z': round(z0), 'w': round(x1 - x0), 'h': round(z1 - z0), 'pw': pw, 'ph': ph}; save(f'{W}/world.json', WJ); print('큰 지도', WJ['map'], os.path.getsize(f'{W}/map.webp') // 1024, 'KB')


if __name__ == '__main__': main()
