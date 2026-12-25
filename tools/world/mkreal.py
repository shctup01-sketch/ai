# Swap path-traced renders of the appended zz_ props into their atlas pages in place (same rectangle, same anchor: props.json,
# shadows and collision stay as they are).   python3 tools/world/mkreal.py <dir with fix/ and a3/meta.json> <regex> [world dir]
# <dir>/fix/<name>.png = forgereal render after tonematch, same box as the forge png (2x the atlas scale).
import sys, os, re, json, numpy as np
from PIL import Image
D, RX = sys.argv[1], re.compile(sys.argv[2]); W = sys.argv[3] if len(sys.argv) > 3 else 'rpg/world'
J = json.load(open(f'{W}/props.json')); meta = json.load(open(f'{D}/a3/meta.json')); pages = {}; n = 0
for name, p in J['props'].items():
    if not RX.search(name) or name not in meta or not os.path.exists(f'{D}/fix/{name}.png'): continue
    pg, x, y, w, h, ox, oy = p['s']; m = meta[name]; a = Image.open(f'{D}/fix/{name}.png').convert('RGBA'); a = a.resize((a.width // 2, a.height // 2), Image.LANCZOS)
    cx, cy = round(ox - m['x0']), round(oy - m['y0']); c = a.crop((cx, cy, cx + w, cy + h)); arr = np.array(c); arr[arr[..., 3] <= 8] = 0
    out = np.array(a)[..., 3] > 40; out[cy:cy + h, cx:cx + w] = False
    if out.sum() > 30: print('WARN', name, 'render spills', int(out.sum()), 'px outside its atlas rectangle')
    if pg not in pages: pages[pg] = Image.open(f'{W}/p{pg}.webp').convert('RGBA')
    pages[pg].paste(Image.fromarray(arr), (x, y)); n += 1
for pg, im in pages.items(): im.save(f'{W}/p{pg}.webp', 'WEBP', quality=90, alpha_quality=92, method=6); print('page', pg, os.path.getsize(f'{W}/p{pg}.webp'))
print('swapped', n)
