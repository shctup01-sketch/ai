#!/usr/bin/env python3
"""Packs nature2.py's renders. python tools/fx/nature2_pack.py <dir of the pictures> -> rpg/fx/nature2.webp, and the table N2A printed for the game (write it into rpg/index.html with --write)"""
import sys, os, re
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from nature_pack import tone
OUT = os.path.join(HERE, '../../rpg/fx/nature2.webp'); I = lambda n: Image.open(f'{sys.argv[1]}/{n}.png').convert('RGBA')
SETS = {'spkf': [tone(I(f'spk_f_{i}'), 1.0, .85, 1.02) for i in range(7)], 'spkb': [tone(I(f'spk_b_{i}'), 1.1, .8, .9) for i in range(7)], 'tree': [tone(I(f'tree_{i}'), 1.05, .95, 1.05) for i in range(6)], 'wreath': [tone(I('wreath_0'), 1.05, .95, 1.05)], 'lance': [tone(I(f'lance_{i}'), 1.1, .92, 1.04) for i in range(8)], 'gl': [tone(I(f'gl_{i}'), 1.35, .84, 1.0) for i in range(8)], 'clus': [tone(I(f'clus_{i}'), 1.1, .9, 1.05) for i in range(8)], 'shard': [I(f'shard_{i}') for i in range(4)]}
W = 2016; x = y = rh = 0; tab = {}; put = []
for k, fs in SETS.items():
    w, h = fs[0].size; n = len(fs)
    if x and x + w * min(n, 5) > W: x = 0; y += rh; rh = 0
    n0 = min(n, (W - x) // w); tab[k] = [x, y, w, h, n0]
    for i, f in enumerate(fs): put.append((f, x + i % n0 * w, y + i // n0 * h))
    H = h * -(-n // n0)
    if n > n0: x = 0; y += H; rh = 0
    else: x += w * n; rh = max(rh, H)
S = Image.new('RGBA', (W, max(b + f.height for f, a, b in put)), (0, 0, 0, 0)); [S.paste(f, (a, b)) for f, a, b in put]; S.save(OUT, quality=84, alpha_quality=88, method=6); t = 'const N2A = ' + str(tab).replace("'", '') + ';'; print(S.size, os.path.getsize(OUT) // 1024, 'KB', t)
if '--write' in sys.argv: p = os.path.join(HERE, '../../rpg/index.html'); s = open(p, encoding='utf8').read(); s, c = re.subn(r'/\*N2A\*/|const N2A = \{.*?\};', lambda m: t, s, count=1); assert c == 1; open(p, 'w', encoding='utf8').write(s)
