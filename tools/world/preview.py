# Review tool: draw a piece of an exported block the way the game does (ground colour + shadows + props in depth order), no detail patterns.
#   python3 preview.py <world dir> <bi> <bj> <x0> <z0> <w m> <h m> <out.png>   (x0,z0 inside the block, metres)
import sys, json, numpy as np
from PIL import Image
d, bi, bj, x0, z0, w, h, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7]), sys.argv[8]
PW = '/home/user/ai/rpg/world/'; PJ = json.load(open(PW + 'props.json'))['props']; NAMES = list(PJ); PPM = 26.83; SP = 0.479; K = 39.6 / PPM; pages = {}
def page(i):
    if i not in pages: pages[i] = Image.open(PW + 'p%d.webp' % i).convert('RGBA')
    return pages[i]
g = Image.open('%s/g_%d_%d.webp' % (d, bi, bj)).convert('RGB'); W, H = int(w * PPM), int(h * SP * PPM)
im = g.crop((int(x0 * 4), int(z0 * 2), int((x0 + w) * 4), int((z0 + h) * 2))).resize((W, H), Image.BICUBIC).convert('RGBA')
o = np.fromfile('%s/o_%d_%d.bin' % (d, bi, bj), '<i2').reshape(-1, 3)
def blit(s, x, z, half):
    pg, u, v, sw, sh, ox, oy = s; t = page(pg).crop((u, v, u + sw, v + sh)); k = K / (2 if half else 1); t = t.resize((max(1, round(sw / k)), max(1, round(sh / k))), Image.BILINEAR)
    X, Y = int((x - x0) * PPM + ox / K), int((z - z0) * SP * PPM + oy / K)
    if X >= W or Y >= H or X + t.width <= 0 or Y + t.height <= 0: return
    cx, cy = max(0, -X), max(0, -Y); im.alpha_composite(t.crop((cx, cy, t.width, t.height)), (X + cx, Y + cy))
sel = [r for r in o if x0 - 14 < r[1] / 16 < x0 + w + 14 and z0 - 6 < r[2] / 16 < z0 + h + 40]
for r in sel:
    p = PJ[NAMES[r[0]]]
    if p.get('sh'): blit(p['sh'], r[1] / 16, r[2] / 16, True)
for r in sel: blit(PJ[NAMES[r[0]]]['s'], r[1] / 16, r[2] / 16, False)
sc = float(sys.argv[9]) if len(sys.argv) > 9 else 1
im = im.convert('RGB')
if sc != 1: im = im.resize((int(W * sc), int(H * sc)), Image.LANCZOS)
im.save(out); print(len(sel))
