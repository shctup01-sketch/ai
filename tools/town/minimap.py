#!/usr/bin/env python3
"""The town's small map made again from what the game itself shows: python3 tools/town/minimap.py [out.webp]
pack.py laid quarter-size tiles of 173 px every 173.4 px, so a bare dark line stood between them in the map (and in the ground that stands in for a tile not here yet).
Here the tiles and the sprites of rpg/town are laid at full size, edges meeting on whole pixels, and the whole is made four times smaller at once."""
import json, os, sys
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'town', ''); J = json.load(open(D + 'town.json')); W, H, T = J['W'], J['H'], J['tiles']['T']; mk = J['mk']; r = round
B = Image.new('RGBA', (W, H), (26, 36, 16, 255)); PG = {}


def lay(im, x0, y0, x1, y1):   # x0..y1 whole pixels; may hang over the edge
    if x1 <= x0 or y1 <= y0: return
    im = im.convert('RGBa').resize((x1 - x0, y1 - y0), Image.BOX if im.width >= x1 - x0 else Image.BICUBIC).convert('RGBA'); a, b = max(0, -x0), max(0, -y0)
    if a or b: im = im.crop((a, b, im.width, im.height))
    if x0 < W and y0 < H and im.width and im.height: B.alpha_composite(im.crop((0, 0, min(im.width, W - max(x0, 0)), min(im.height, H - max(y0, 0)))), (max(x0, 0), max(y0, 0)))


for tx, ty in J['tiles']['list']: lay(Image.open(D + f't_{tx}_{ty}.webp').convert('RGBA'), r(tx * T), r(ty * T), r((tx + 1) * T), r((ty + 1) * T))
skip = {b[k] for b in J['blds'] for k in ('int', 'doorO') if b.get(k) is not None}
for i in sorted((i for i in range(len(J['spr'])) if i not in skip), key=lambda i: J['spr'][i][6] + J['spr'][i][4] / J['spr'][i][7]):
    p, ax, ay, w, h, x, y, sc = J['spr'][i][:8]
    if p not in PG: PG[p] = Image.open(D + f'a{p}.webp').convert('RGBA')
    lay(PG[p].crop((ax, ay, ax + w, ay + h)), r(x), r(y), r(x + w / sc), r(y + h / sc))
o = B.convert('RGB').resize((r(W * mk), r(H * mk)), Image.BOX); out = sys.argv[1] if len(sys.argv) > 1 else D + 'minimap.webp'; o.save(out, quality=85, method=6); print(o.size, os.path.getsize(out))
