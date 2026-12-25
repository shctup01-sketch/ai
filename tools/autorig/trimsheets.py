#!/usr/bin/env python3
"""Trim the empty margins out of the monster sheets (run after mobsheets.py; safe to run again, trimmed sheets are skipped).

A sheet is 8 direction rows of n square cells (192 px or mobs.json "cell"), and most of every cell is empty: a rat fills a tenth of it.
A phone has to hold every sheet in view fully unpacked (a 2304x1536 sheet is 14 MB, five sheets a monster, several kinds on screen),
so each direction row is cut down to the box its frames really use. mobs.json gets "trim": {sheet: [x, y, w, h, Y] * 8} —
per direction: where the box sits inside the cell (x, y), its size (w, h) and the row's top in the new sheet (Y); frame f is at f * w.
The game (drawMob) draws a trimmed frame back at its place in the cell, so nothing moves on screen.

  python3 tools/autorig/trimsheets.py [id ...]        # default: every monster in rpg/mobs/mobs.json
  python3 tools/autorig/trimsheets.py --shard 0/4 /tmp/t0.json   (… 1/4, 2/4, 3/4 side by side), then --merge /tmp/t*.json
"""
import json, os, re, sys
import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RPG = os.path.join(REPO, 'rpg'); JS = os.path.join(RPG, 'mobs', 'mobs.json')
A = sys.argv[1:]; M = json.load(open(JS)); QL = 90
if A[:1] == ['--q']: QL = int(A[1]); A = A[2:]   # --q N first: WebP quality of the rewritten sheets (a boss stored below the usual 90)
def dump(): txt = json.dumps(M, ensure_ascii=False, indent=1); txt = re.sub(r'\[\s+([\d\s,]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', txt); open(JS, 'w').write(txt + '\n')
if A[:1] == ['--merge']:   # --merge frag.json ...: collect the shards' results into mobs.json
    for fn in A[1:]:
        for k, t in json.load(open(fn)).items(): M[k].setdefault('trim', {}).update(t)
    dump(); sys.exit()
SH = None   # --shard i/n out.json: every n-th monster, results to out.json (several can run side by side; then --merge)
if A[:1] == ['--shard']: i, n = map(int, A[1].split('/')); SH = A[2]; A = A[3:]; FR = {}
ids = A or [k for k in M if not k.startswith('_')]
if SH: ids = ids[i::n]
b0 = b1 = m0 = m1 = 0
for cid in ids:
    J = M[cid]; C = J.get('cell', 192); trim = J.setdefault('trim', {}); nsheet = max(k['r'] for k in J['ka'].values()) + 1   # 5, 6 with a gallop, more for a boss with its own sheet list
    for r in range(nsheet):
        p = os.path.join(RPG, J['dir'], f'{r}.webp')
        if str(r) in trim or not os.path.exists(p): continue
        im = Image.open(p).convert('RGBA'); W, H = im.size
        if H != C * 8 or W % C: print(f'skip {cid}/{r}: {W}x{H} is not a grid of {C}px cells'); continue
        n = W // C; a = np.array(im); al = a[:, :, 3]; rows = []; Y = 0
        for d in range(8):
            u = al[d * C:(d + 1) * C].reshape(C, n, C).max(axis=1) > 0; ys = np.where(u.any(1))[0]; xs = np.where(u.any(0))[0]
            if len(xs) == 0: x0 = y0 = 0; w = h = 2
            else: x0 = max(0, int(xs.min()) - 1); y0 = max(0, int(ys.min()) - 1); w = min(C, int(xs.max()) + 2) - x0; h = min(C, int(ys.max()) + 2) - y0
            rows.append([x0, y0, w, h, Y]); Y += h
        out = np.zeros((Y, max(q[2] for q in rows) * n, 4), np.uint8)
        for d, (x0, y0, w, h, yy) in enumerate(rows):
            for f in range(n): out[yy:yy + h, f * w:(f + 1) * w] = a[d * C + y0:d * C + y0 + h, f * C + x0:f * C + x0 + w]
        s0 = os.path.getsize(p); Image.fromarray(out, 'RGBA').save(p, quality=QL, alpha_quality=min(90, QL + 10), method=6); s1 = os.path.getsize(p)
        trim[str(r)] = [v for q in rows for v in q]; b0 += s0; b1 += s1; m0 += W * H * 4; m1 += out.shape[0] * out.shape[1] * 4
    if not trim: J.pop('trim')
    if SH: FR[cid] = trim; json.dump(FR, open(SH, 'w'))
    else: dump()
    print(cid, 'ok', flush=True)
print(f'files {b0 / 1e6:.1f} -> {b1 / 1e6:.1f} MB, unpacked {m0 / 1e6:.0f} -> {m1 / 1e6:.0f} MB')
