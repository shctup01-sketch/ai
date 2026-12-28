#!/usr/bin/env python3
"""Trim the empty margins out of the town NPC strips (rpg/npcs/<id>/s.webp: one row of 192 px cells), as trimsheets.py does for monsters.
npcs.json gets "trim": [x, y, w, h] — the box inside the cell that the frames use; frame f is at f * w in the new strip, and the game
(drawNpc) draws it back at its place in the cell. Trimmed strips are skipped, so it is safe to run again.

  python3 tools/autorig/trimnpcs.py
"""
import json, os, re
import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RPG = os.path.join(REPO, 'rpg'); JS = os.path.join(RPG, 'npcs', 'npcs.json'); C = 192
M = json.load(open(JS)); m0 = m1 = 0
for cid, J in M.items():
    if cid.startswith('_') or 'trim' in J: continue
    p = os.path.join(RPG, J['s']); im = Image.open(p).convert('RGBA'); W, H = im.size
    if H != C or W % C: print('skip', cid, W, H); continue
    n = W // C; a = np.array(im); u = a[:, :, 3].reshape(C, n, C).max(axis=1) > 0; ys = np.where(u.any(1))[0]; xs = np.where(u.any(0))[0]
    x0 = max(0, int(xs.min()) - 1); y0 = max(0, int(ys.min()) - 1); w = min(C, int(xs.max()) + 2) - x0; h = min(C, int(ys.max()) + 2) - y0
    out = np.zeros((h, w * n, 4), np.uint8)
    for f in range(n): out[:, f * w:(f + 1) * w] = a[y0:y0 + h, f * C + x0:f * C + x0 + w]
    Image.fromarray(out, 'RGBA').save(p, lossless=True, method=6, quality=100); J['trim'] = [x0, y0, w, h]; m0 += W * H * 4; m1 += w * n * h * 4; print(cid, w, h)
txt = json.dumps(M, ensure_ascii=False, indent=1); txt = re.sub(r'\[\s+([\d\s,]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', txt); open(JS, 'w').write(txt + '\n')
print(f'unpacked {m0 / 1e6:.0f} -> {m1 / 1e6:.0f} MB')
