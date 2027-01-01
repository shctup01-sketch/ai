# python3 tools/world/crypt/mixcheck.py    after crypt.py: is there a place on the graveyard's ground where the mixture of its floors (x_*.webp) goes on unchanged for more than MOST metres, side by side or up and down, while it does change across that?
# That is a stripe: the last row of a picture drawn out. What is found is written into crypt5_check.json "yard" > "mix": {file: [sha1, metres side by side, metres up and down]}; server/test/yard_place.test.js reads it. Ends with 1 if there is a stripe.
import hashlib, io, json, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, '../../../rpg/world')); MOST, WIDE = 8, 12
R = json.load(open(os.path.join(W, 'crypt5.json'), encoding='utf8')); yard = [i + 1 for i, z in enumerate(R['zones']) if z['k'] == 0]; out, bad = {}, 0


def run(m, on):                                 # m: rows, columns, values. The longest stretch of columns that are alike over WIDE rows in which something changes, all of it on the ground that is asked about
    h, w = on.shape; best = 0; same = (m[:, 1:] == m[:, :-1]).all(2) & on[:, 1:] & on[:, :-1]; turn = (m[1:] != m[:-1]).any(2)
    for r in range(0, h - WIDE, 2):
        s = same[r:r + WIDE].all(0) & turn[r:r + WIDE - 1, 1:].any(0); n = 0
        for v in s: n = n + 1 if v else 0; best = max(best, n)
    return best


for k, b in R['blocks'].items():
    q = b[2] or {}; f = q.get('n') or k; raw = open(os.path.join(W, f'x_{f}.webp'), 'rb').read(); g = np.asarray(Image.open(os.path.join(W, f'd_{f}.png')).convert('RGB')); z = g[..., 1].astype(int); z = np.where(z > 200, 256 - z, 0) if q.get('mix') else z
    on = (np.isin(z, yard) & ((g[..., 0] & 1) == 0))[::2, ::2]
    if on.sum() < 50: continue
    a = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB')); m = np.concatenate([a[i:i + 257] for i in range(0, a.shape[0], 257)], 2)[:256, :256]; x, y = run(m, on), run(m.transpose(1, 0, 2), on.T); out[f'x_{f}.webp'] = [hashlib.sha1(raw).hexdigest(), x, y]; bad += max(x, y) > MOST
print('섞음표', {k: v[1:] for k, v in out.items()}, '늘어난 곳', bad)
if len(sys.argv) < 2:
    p = os.path.join(HERE, 'crypt5_check.json'); C = json.load(open(p, encoding='utf8')); C['yard']['mix'] = out; json.dump(C, open(p, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
sys.exit(1 if bad else 0)
