# great skeletons come in two halves (forge2_nature.js: the far half with spine and skull, the near half moved back by BDZ):
# every placed skeleton becomes its far half where it stood plus its near half BDZ metres further forward, so a monster
# between the ribs is drawn after the far ribs and before the near ones.   usage: bonesplit.py [write]   (once, on o_ files from before)
import json, glob, os, re, sys
import numpy as np
W = 'rpg/world'; N = list(json.load(open(f'{W}/props.json'))['props']); ID = {n: i for i, n in enumerate(N)}
BDZ = {'giantbones': 2.0, 'dragonbones': 3.2}
MAP = {}
for k in range(4): MAP[ID[f'giantbones_{k}']] = (ID[f'giantbones_{(k % 2) * 2}'], ID[f'giantbones_{(k % 2) * 2 + 1}'], BDZ['giantbones'])
for k in range(2): MAP[ID[f'dragonbones_{k}']] = (ID['dragonbones_0'], ID['dragonbones_1'], BDZ['dragonbones'])
n = 0; out = {}
for f in glob.glob(f'{W}/o_*.bin'):
    a = np.fromfile(f, dtype=np.int16).reshape(-1, 3); add = []
    for r in a:
        if int(r[0]) in MAP:
            b, fr, dz = MAP[int(r[0])]; r[0] = b; add.append([fr, r[1], min(32000, int(r[2]) + int(dz * 16))]); n += 1
    if add: out[f] = np.vstack([a, np.array(add, dtype=np.int16)])
print('skeletons split', n)
if len(sys.argv) > 1 and sys.argv[1] == 'write':
    for f, a in out.items(): a.astype(np.int16).tofile(f)
