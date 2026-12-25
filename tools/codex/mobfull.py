# Full-body pictures of every monster for the in-game encyclopedia: rpg/mobs/<id>/full.webp.
# Each model is rendered whole (weapon in hand) in a three-quarter view by hero2.html ?full=1 (tools/autorig/render.js),
# then trimmed to the body and fitted into 300 px. Run from the repository root:
#   python3 tools/codex/mobfull.py [ids...]        (raw renders are kept in /tmp/mobfull)
import json, sys, os, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
M = json.load(open('rpg/mobs/mobs.json')); M.pop('_readme', None)
ids = sys.argv[1:] or list(M); RAW = '/tmp/mobfull'; os.makedirs(RAW, exist_ok=True); BOX = 300
def one(k):
    raw = f'{RAW}/{k}.png'
    if not os.path.exists(raw): subprocess.run(['node', 'tools/autorig/render.js', f'?ch={k}&full=1&cs=600', raw], capture_output=True, timeout=300)
    if not os.path.exists(raw): return k + ' FAILED'
    im = Image.open(raw).convert('RGBA'); bb = im.split()[3].point(lambda v: 255 if v > 16 else 0).getbbox()
    if not bb: return k + ' EMPTY'
    edge = bb[0] <= 1 or bb[1] <= 1 or bb[2] >= im.size[0] - 1 or bb[3] >= im.size[1] - 1
    im = im.crop(bb); s = BOX / max(im.size); im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    im.save(f'rpg/mobs/{k}/full.webp', 'WEBP', quality=80, method=6)
    return f'{k} {im.size} {os.path.getsize(f"rpg/mobs/{k}/full.webp") // 1024}KB' + (' CLIPPED' if edge else '')
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(one, ids): print(r, flush=True)
