# drop things that stand in open water / lava (trees, grass, ferns growing out of the sea): python3 physfix.py [write]
import json, os, sys
import numpy as np
from PIL import Image
P = json.load(open('rpg/world/props.json'))['props']; vals = list(P.values())
W = json.load(open('rpg/world/world.json'))
OK = ('lily', 'reed', 'pier', 'boat', 'bridge', 'shipwreck', 'stilthut', 'lighthouse')
n = 0; files = 0
for k in W['blocks']:
    f = 'rpg/world/o_%s.bin' % k
    if not os.path.exists(f): continue
    o = np.fromfile(f, dtype='<i2'); M = np.array(Image.open('rpg/world/d_%s.png' % k).convert('RGB'))[:, :, 2]
    keep = []
    for i in range(0, len(o) - 2, 3):
        p = vals[o[i]]; x = o[i + 1] / 16; z = o[i + 2] / 16; ci = min(511, max(0, int(x * 2))); cj = min(511, max(0, int(z * 2))); m = M[cj, ci]; drop = False
        if m in (7, 8) and p['b'] not in OK:
            r = 3 if p['c'] == 'tree' else 2
            fr = float((M[max(0, cj - r):cj + r + 1, max(0, ci - r):ci + r + 1] == m).mean())
            drop = fr >= (0.8 if p['c'] == 'tree' else 0.9)
        if drop: n += 1
        else: keep.append(i)
    if len(keep) * 3 != len(o) // 3 * 3:
        files += 1
        if len(sys.argv) > 1:
            idx = np.array(keep, dtype=np.int64); out = np.stack([o[idx], o[idx + 1], o[idx + 2]], 1).astype('<i2').ravel() if len(keep) else np.zeros(0, '<i2')
            out.tofile(f)
print('dropped', n, 'in', files, 'blocks')
