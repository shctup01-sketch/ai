# after adding the dungeon masonry props: move every o_ block onto the new prop order, and in the built dungeons
# spread the wall variants (plain most of the time, a feature now and then) and swap in each dungeon's own stairs, columns and rubble
# usage: dunremap.py <old props.json> [write]
import sys, json, glob, re, os
import numpy as np
old = list(json.load(open(sys.argv[1]))['props']); new = list(json.load(open('rpg/world/props.json'))['props']); ni = {k: i for i, k in enumerate(new)}; W = len(sys.argv) > 2
KIND = {'crypt': 'crypt', 'dungeon': 'prison', 'tower': 'tower'}
def h(x, z, s): return ((x * 73856093) ^ (z * 19349663) ^ (s * 83492791)) % 1000 / 1000
stat = {}
for f in sorted(glob.glob('rpg/world/o_*.bin')):
    a = np.fromfile(f, dtype='<i2').reshape(-1, 3).copy(); names = [old[i] for i in a[:, 0]]; kinds = set(m.group(1) for n in names for m in [re.match(r'wall_(crypt|dungeon|tower)_', n)] if m); kind = KIND[kinds.pop()] if len(kinds) == 1 else None
    for r, n in enumerate(names):
        x, z = int(a[r, 1]), int(a[r, 2]); m = re.match(r'wall_(crypt|dungeon|tower)_([xz])_[01]$', n)
        if m:
            u = h(x, z, 1); v = (0 if h(x, z, 2) < 0.5 else 1) if u < 0.56 else 2 + int(h(x, z, 3) * 4); n = f'wall_{m.group(1)}_{m.group(2)}_{v}'
        elif kind:
            if re.match(r'stairs_(up|down)(_dark|_white)?$', n): n = f'{n[:11].rstrip("_") if n.startswith("stairs_down") else "stairs_up"}_{kind}'
            elif kind == 'tower' and re.match(r'column_\d$', n): n = 'column_marble_' + n[-1]
            elif re.match(r'rubble(_dark)?_\d$', n): n = f'rubble_{kind}_{n[-1]}'
        if n != names[r]: stat[n.rstrip('0123456789')] = stat.get(n.rstrip('0123456789'), 0) + 1
        a[r, 0] = ni[n]
    if W: a.astype('<i2').tofile(f)
print(len(old), '->', len(new), stat, 'written' if W else 'dry')
