"""Armour and accessory icons: one painted image per item, generated with Meshy text-to-image.

  python3 tools/icons/gear.py gen  RAW [ids...]    # paid: 9 credits an image; skips items whose RAW/<id>.png exists
  python3 tools/icons/gear.py post RAW OUT [ids...] # free: key out the magenta background, trim, 128 px WebP as OUT/a_<id>.webp
  python3 tools/icons/gear.py sheet OUT SHEET.png   # contact sheet

`gen` needs a logged-in Meshy CLI (meshy auth login). Task ids are kept in RAW/tasks.json, so a rerun waits on a task it already
submitted and never pays twice for the same image. To redo one item, delete RAW/<id>.png and its entry in tasks.json."""
import sys, os, json, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
import importlib
G = importlib.import_module(os.environ.get('ICON_PROMPTS', 'gear_prompts'))   # cash shop: ICON_PROMPTS=cash_prompts

CLI = ['npm', 'exec', '--yes', '--package=meshy-cli@0.4.0', '--', 'meshy']
TAIL = ['--output-schema', 'v1', '--format', 'json', '--no-update-check']

def cli(*a):
    out = subprocess.run(CLI + list(a) + TAIL, capture_output=True, text=True).stdout
    return json.loads(out[out.index('{'):])

def gen(raw, ids):
    os.makedirs(raw, exist_ok=True); tf = os.path.join(raw, 'tasks.json'); tasks = json.load(open(tf)) if os.path.exists(tf) else {}
    def one(it):
        i, tier, desc = it; png = os.path.join(raw, i + '.png')
        if os.path.exists(png): return i, 'kept'
        if i not in tasks:
            r = cli('text-to-image', 'create', '--ai-model', 'gpt-image-2', '--prompt', G.prompt(i, tier, desc), '--async')
            if not r.get('ok'): return i, 'create failed: ' + json.dumps(r.get('error'))[:200]
            tasks[i] = r['result']['submission']['task_id']; json.dump(tasks, open(tf, 'w'), indent=1)
        r = cli('text-to-image', 'wait', tasks[i], '--timeout', '600')
        t = (r.get('result') or {}).get('task') or {}
        if t.get('status') != 'SUCCEEDED': return i, 'wait: ' + json.dumps(r.get('error') or t.get('status'))[:200]
        urllib.request.urlretrieve(t['image_urls'][0], png); return i, 'ok'
    with ThreadPoolExecutor(5) as ex:
        for i, st in ex.map(one, [it for it in G.ITEMS if not ids or it[0] in ids]): print(i, st, flush=True)

def post(raw, out, ids):
    import numpy as np
    from PIL import Image, ImageFilter
    os.makedirs(out, exist_ok=True)
    for i, _, _ in G.ITEMS:
        src = os.path.join(raw, i + '.png')
        if (ids and i not in ids) or not os.path.exists(src): continue
        a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
        # how magenta a pixel is: both red and blue far above green, and red close to blue
        m = np.minimum(r, b) - g - np.abs(r - b) * 0.5
        alpha = np.clip(1 - (m - 50) / 70, 0, 1)
        # take the magenta cast out of the soft edge
        spill = np.clip(m, 0, None) * (alpha > 0); lim = g + np.abs(r - b)
        r = np.where(spill > 0, np.minimum(r, np.maximum(lim, r - spill)), r); b = np.where(spill > 0, np.minimum(b, np.maximum(lim, b - spill)), b)
        im = Image.fromarray(np.dstack([r, g, b, alpha * 255]).clip(0, 255).astype(np.uint8), 'RGBA')
        al = im.getchannel('A').filter(ImageFilter.MinFilter(3)); im.putalpha(al)
        # drop specks that are not part of the item
        from scipy import ndimage
        lab, n = ndimage.label(np.asarray(al) > 40)
        if n > 1:
            sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); keep = np.isin(lab, [k + 1 for k, s in enumerate(sz) if s >= sz.max() * 0.004])
            im.putalpha(Image.fromarray((np.asarray(al) * keep).astype(np.uint8)))
        box = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox(); im = im.crop(box)
        s = 116 / max(im.size); im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(1.2, 60, 2))
        cv = Image.new('RGBA', (128, 128)); cv.alpha_composite(im, ((128 - im.width) // 2, (128 - im.height) // 2))
        # the same solid dark outline the other item icons carry
        al = cv.getchannel('A'); ol = al.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.6))
        bg = Image.new('RGBA', (128, 128), (14, 10, 8, 0)); bg.putalpha(ol); bg.alpha_composite(cv)
        bg.save(os.path.join(out, 'a_' + i + '.webp'), quality=88, method=6); print(i)

def sheet(out, dst):
    from PIL import Image
    ids = [i for i, _, _ in G.ITEMS if os.path.exists(os.path.join(out, 'a_' + i + '.webp'))]; W = 10
    im = Image.new('RGB', (W * 134, ((len(ids) + W - 1) // W) * 134), (34, 28, 23))
    for n, i in enumerate(ids):
        a = Image.open(os.path.join(out, 'a_' + i + '.webp')).convert('RGBA'); im.paste(a, ((n % W) * 134 + 3, (n // W) * 134 + 3), a)
    im.save(dst)

if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'gen': gen(sys.argv[2], sys.argv[3:])
    elif c == 'post': post(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif c == 'sheet': sheet(sys.argv[2], sys.argv[3])
