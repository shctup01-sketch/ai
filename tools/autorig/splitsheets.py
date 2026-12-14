#!/usr/bin/env python3
"""Split a boss's trimmed sheets into one file per direction (run after trimsheets.py).

A boss with many long clips (the dragon: 9 sheets, up to 30 frames, 336 px cells) is far too much for a phone to hold unpacked at once
(about 550 MB as whole sheets). Split, the game fetches and unpacks only the directions it is facing: rpg/mobs/<id>/<sheet>_<dir>.webp.
mobs.json gets "split": 1 and the trim rows' Y becomes 0 (each file is one row: frame f at f * w). The whole-sheet files are removed.

  python3 tools/autorig/splitsheets.py [--q 74] id ...
"""
import json, os, re, sys
from PIL import Image
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); RPG = os.path.join(REPO, 'rpg'); JS = os.path.join(RPG, 'mobs', 'mobs.json')
A = sys.argv[1:]; QL = 74
if A[:1] == ['--q']: QL = int(A[1]); A = A[2:]
M = json.load(open(JS))
for cid in A:
    J = M[cid]; T = J.get('trim') or {}; tot = 0
    if J.get('split'): print(cid, 'already split'); continue
    for r, q in T.items():
        p = os.path.join(RPG, J['dir'], f'{r}.webp'); im = Image.open(p).convert('RGBA'); n = next(k['n'] for k in J['ka'].values() if str(k['r']) == r)
        for d in range(8):
            x, y, w, h, Y = q[d * 5:d * 5 + 5]; o = os.path.join(RPG, J['dir'], f'{r}_{d}.webp'); im.crop((0, Y, n * w, Y + h)).save(o, quality=QL, alpha_quality=min(90, QL + 10), method=6); tot += os.path.getsize(o); q[d * 5 + 4] = 0
        os.remove(p)
    J['split'] = 1; print(cid, f'split: {len(T) * 8} files, {tot / 1e6:.1f} MB')
txt = json.dumps(M, ensure_ascii=False, indent=1); txt = re.sub(r'\[\s+([\d\s,]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', txt); open(JS, 'w').write(txt + '\n')
