"""The colour and the fine grain of the ground pictures, set beside Diablo II Resurrected (measured 2026-12-30: grass red/green 0.6..0.92, ours 1.05..1.19; local contrast
at 0.1..0.5 m 0.09, ours 0.17). Grass is a deep green, earth a greyish brown; what is finer than a metre is drawn softer, the wide patches stay.
  grade(picture, file name) -> picture        python grade.py <rpg/world> <folder of the painted floors>: the same on a packed world, from the painted originals"""
import sys, os, json, numpy as np
from PIL import Image
# file: (mean colour, how much of what is finer than a metre stays)
KEY = {'green': ((31, 38, 17), 0.6), 'thin': ((44, 46, 23), 0.6), 'bare': ((52, 44, 33), 0.75), 'fern': (None, 0.65), 'leaves': (None, 0.75), 'mud': (None, 0.8)}
SRC = {'green': '풀', 'thin': '성긴 풀', 'bare': '닳은 땅', 'leaves': '낙엽', 'mud': '젖은 흙', 'fern': '고사리 바닥'}


def _soft(a, rx, ry):
    """a round blur whose edges meet, as the picture's do"""
    h, w = a.shape[:2]; X, Y = np.fft.rfftfreq(w)[None, :], np.fft.fftfreq(h)[:, None]; k = np.exp(-2 * np.pi ** 2 * ((X * rx) ** 2 + (Y * ry) ** 2))
    return np.stack([np.fft.irfft2(np.fft.rfft2(a[..., c]) * k, (h, w)) for c in range(3)], -1)


def grade(im, name, m=(25, 25)):
    if name not in KEY: return im
    to, keep = KEY[name]; a = np.asarray(im.convert('RGB'), np.float64); h, w = a.shape[:2]; low = _soft(a, 0.45 * w / m[0], 0.45 * h / m[1]); a = low + (a - low) * keep
    if to: a *= np.array(to) / a.mean((0, 1))
    return Image.fromarray(a.clip(0, 255).round().astype(np.uint8))


if __name__ == '__main__':
    W, ART = sys.argv[1:3]; J = json.load(open(f'{W}/world.json', encoding='utf8')); raw = open(f'{W}/world.json', encoding='utf8').read()
    import glob
    for n in KEY:
        f = f'{W}/f_{n}.webp'
        if not os.path.exists(f): continue
        s = max(p for d in ('바닥 여섯 벌 1', '사냥터 바닥 *') for p in glob.glob(f'{ART}/{d}/{SRC[n]}.webp')); g = grade(Image.open(s), n); g.save(f, quality=90, method=6); c = [int(v) for v in np.asarray(g).mean((0, 1)).round()]
        for F in J['floors']:
            if F['im'] == f'f_{n}.webp': F['c'] = c
        print(n, c, os.path.getsize(f))
    I = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'island', 'island.json'), encoding='utf8'))
    for z in J['zones']:                              # and the light over the fields and the village (index.html, drawLight)
        if isinstance(z.get('light'), dict) and 'cast' in z['light'] and not z.get('dun'): z['light'] = I['마을 빛'] if z.get('k') == 1 else next((g['빛'] for g in I['사냥터'] if g['이름'] == z['n'] and '빛' in g), I['들의 빛'])
    json.dump(J, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':'))
