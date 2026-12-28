#!/usr/bin/env python3
"""The photographs of a figure (tools/sel2d/bake.js) packed for the game: python3 tools/sel2d/heropack.py <id> <folder of bake.js> <weapon,shield the body was taken with> [quality]
-> rpg/chars/m2/<id>/<layer>_<clip>.pic (4 bytes: length of the list; the list [length, x, y, w, h] of every picture; the pictures, webp) and m.json (what the game has to know of each picture)."""
import sys, os, json, io, struct, glob, numpy as np
from PIL import Image, ImageFilter
from concurrent.futures import ProcessPoolExecutor
cid, D, rep = sys.argv[1], sys.argv[2], sys.argv[3].split(','); Q = int(sys.argv[4]) if len(sys.argv) > 4 else 70; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/chars/m2', cid); CL = ['idle', 'walk', 'skill', 'show', 'leave', 'turn']


def read(l, c):
    j = json.load(open(f'{D}/{l}_{c}.json')); b = np.memmap(f'{D}/{l}_{c}.raw', np.uint8, 'r'); i = 0; R = []
    for x, y, w, h in j['r']: R.append((x, y, np.asarray(b[i:i + w * h * 4]).reshape(h, w, 4))); i += w * h * 4
    return j, R


def pack(a):
    l, c = a; j, R = read(l, c); L = []; B = []
    for x, y, p in R:
        if not p.size: L.append([0, 0, 0, 0, 0]); B.append(b''); continue
        ys, xs = np.nonzero(p[..., 3] > 6)
        if not len(ys): L.append([0, 0, 0, 0, 0]); B.append(b''); continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; q = p[y0:y1, x0:x1].astype(np.float32); al = q[..., 3:]; im = Image.fromarray(np.where(al > 0, q[..., :3] * 255 / np.maximum(al, 1), 0).clip(0, 255).astype(np.uint8)); im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=35, threshold=2)); im.putalpha(Image.fromarray(al[..., 0].astype(np.uint8)))
        o = io.BytesIO(); im.save(o, format='WEBP', quality=Q, method=6, alpha_quality=60); B.append(o.getvalue()); L.append([len(B[-1]), int(x + x0), int(y + y0), int(x1 - x0), int(y1 - y0)])
    h = json.dumps(L, separators=(',', ':')).encode(); f = f'{OUT}/{l}_{c}.pic'; open(f, 'wb').write(struct.pack('<I', len(h)) + h + b''.join(B)); return l, c, os.path.getsize(f)


def near(c):   # which of the two held things lies in front, picture by picture: both ways laid together, compared with the photograph of everything at once
    J, ref = read('ref', c); body, sh, wp = [read(l, c)[1] for l in ('body', [k for k in rep if k[:2] in ('sd', 'sh')][0], [k for k in rep if k[:2] not in ('sd', 'sh')][0])]; s = ''
    for i in range(len(ref)):
        E = []
        for o in ((body, sh, wp), (body, wp, sh)):
            a = np.zeros((J['h'], J['w'], 4), np.float32)
            for L in o:
                x, y, p = L[i]
                if p.size: h, w = p.shape[:2]; t = a[y:y + h, x:x + w]; t *= 1 - p[..., 3:] / 255.; t += p
            r = np.zeros_like(a); x, y, p = ref[i]; r[y:y + p.shape[0], x:x + p.shape[1]] = p; E.append(float(np.abs(a - r).sum()))
        s += '1' if E[1] < E[0] * .98 else '0'; worst = min(E)
    return c, s


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); LA = sorted({os.path.basename(f)[:-len('_idle.raw')] for f in glob.glob(D + '/*_idle.raw')} - {'ref', 'm'}); CL = [c for c in CL if os.path.exists(f'{D}/m_{c}.json')]; j0 = json.load(open(f'{D}/body_idle.json')); C = {}; dur = {}
    for c in CL:
        m = json.load(open(f'{D}/m_{c}.json')); C[c] = dict(f=m['f']); 
        if 'to' in m['f'][0]: C[c]['to'] = m['f'][0].pop('to')
    with ProcessPoolExecutor(4) as X:
        S = list(X.map(pack, [(l, c) for l in LA for c in CL]))
        if len(rep) == 2:
            for c, s in X.map(near, CL): C[c]['near'] = s
    J = dict(px=j0['px'], w=j0['w'], h=j0['h'], ax=j0['ax'], ay=j0['ay'], fps=24, items=[l for l in LA if l != 'body'], dur=json.load(open(f'{D}/dur.json')), clips=C); json.dump(J, open(f'{OUT}/m.json', 'w'), separators=(',', ':'))
    T = {}
    for l, c, n in S: T.setdefault(l, {})[c] = n
    for l in T: print(l.ljust(20), {c: round(n / 1024) for c, n in T[l].items()}, 'KB')
    print('body %.1f MB, %d held things %.1f MB' % (sum(T['body'].values()) / 1e6, len(T) - 1, sum(sum(v.values()) for k, v in T.items() if k != 'body') / 1e6))
