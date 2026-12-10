"""High-resolution idle sheets for the character select / create screens (rpg/index.html gate): no pixel pass.
  python3 tools/autorig/selsheet.py [ids...]      (default: every character of rpg/chars/chars.json)
Each character is rendered like its game sheets (knight_m: knight/kn.js, the rest: render.js) but with CS px cells: the bare body
(wl=none) and its default kit (rpg/chars/weapons.json chars.<id>.default, one wl=a+b pass) composited, 8 directions x 12 idle frames.
One crop box per character (the union over every frame and direction, so the feet stay put while it turns), downscaled by OUT_K.
Writes rpg/chars/sel/<id>_<dir>.webp (12 frames side by side) and rpg/chars/sel/sel.json {id: {w, h, n, ax, ay, hh}}:
frame size, frame count, the foot point in the frame and the body height (px)."""
import json, os, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..')); CS_DIR = os.path.join(REPO, 'tools/charsprite')
OUT = os.path.join(REPO, 'rpg/chars/sel'); TMP = os.path.join(CS_DIR, 'c2out/sel'); CS = 896; FR = 12; OUT_K = 0.76
ENV = dict(os.environ, NODE_PATH=(os.environ.get('NODE_PATH', '') + ':/opt/node22/lib/node_modules').strip(':'))


def job(cid, d, wl):
    out = f'{TMP}/{cid}_{d}_{"body" if wl == "none" else "kit"}.png'
    q = urllib.parse.quote(wl, safe='')   # '+' would read as a space
    if cid == 'knight_m':   # shield items carry their own mount on this knight's forearm (as in wsheets.py)
        reg = json.load(open(os.path.join(HERE, 'weapons.json'))); sh = next((reg[i]['kn_shield'] for i in wl.split('+') if (reg.get(i) or {}).get('kn_shield')), None)
        sh = '&sh=' + urllib.parse.quote(json.dumps(sh)) if sh else ''
        cmd = ['node', os.path.join(HERE, 'knight/kn.js'), f'?world=1&raw=1&hd=1&pal=1&fr={FR}&dir={d}&rows=p_idle&cs={CS}&wl={q}{sh}', out]
    else: cmd = ['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir={d}&fr={FR}&rows=idle&cs={CS}&wl={q}', out]
    for _ in range(2):
        r = subprocess.run(cmd, cwd=CS_DIR, env=ENV, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out): return out
    raise SystemExit(f'render failed: {cid} {d} {wl}\n{r.stdout[-400:]}{r.stderr[-400:]}')


def main(ids):
    os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    W = json.load(open(os.path.join(REPO, 'rpg/chars/weapons.json'))); order = W.get('order', ['off', 'main'])
    mp = os.path.join(OUT, 'sel.json'); man = json.load(open(mp)) if os.path.exists(mp) else {}
    for cid in ids:
        dd = W['chars'].get(cid, {}).get('default', {}); kit = '+'.join(dd[s] for s in order if dd.get(s))
        work = [(cid, d, wl) for d in range(8) for wl in (['none', kit] if kit else ['none'])]
        with ThreadPoolExecutor(6) as ex: list(ex.map(lambda w: job(*w), work))
        rows = []
        for d in range(8):
            a = Image.open(f'{TMP}/{cid}_{d}_body.png').convert('RGBA')
            if kit: a.alpha_composite(Image.open(f'{TMP}/{cid}_{d}_kit.png').convert('RGBA'))
            rows.append(a)
        A = [np.asarray(r)[..., 3] for r in rows]
        # one box for all frames and directions; the foot point: lowest solid body pixel of each direction's first frame (median)
        x0 = y0 = 10 ** 9; x1 = y1 = 0
        for al in A:
            for f in range(FR):
                c = al[:, f * CS:(f + 1) * CS]; ys, xs = np.nonzero(c > 6)
                if len(ys): x0, x1, y0, y1 = min(x0, xs.min()), max(x1, xs.max()), min(y0, ys.min()), max(y1, ys.max())
        feet, hs = [], []
        for d in range(8):
            c = np.asarray(Image.open(f'{TMP}/{cid}_{d}_body.png'))[..., 3][:, :CS]; ys, xs = np.nonzero(c > 220)
            yb = ys.max(); feet.append((np.median(xs[ys > yb - CS * 0.03]), yb)); hs.append(yb - ys.min())
        ax, ay = float(np.median([f[0] for f in feet])), float(np.median([f[1] for f in feet])); hh = float(np.median(hs))
        m = 6; x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(CS, x1 + m), min(CS, y1 + m); w, h = x1 - x0, y1 - y0
        ow, oh = round(w * OUT_K), round(h * OUT_K)
        for d, r in enumerate(rows):
            sh = Image.new('RGBA', (ow * FR, oh), (0, 0, 0, 0))
            for f in range(FR): sh.paste(r.crop((f * CS + x0, y0, f * CS + x1, y1)).resize((ow, oh), Image.LANCZOS), (f * ow, 0))
            sh.save(f'{OUT}/{cid}_{d}.webp', quality=80, method=6, alpha_quality=85)
        man[cid] = {'w': ow, 'h': oh, 'n': FR, 'ax': round(float(ax - x0) * OUT_K, 1), 'ay': round(float(ay - y0) * OUT_K, 1), 'hh': round(float(hh) * OUT_K, 1)}
        kb = sum(os.path.getsize(f'{OUT}/{cid}_{d}.webp') for d in range(8)) // 1024
        print(cid, man[cid], f'{kb} KB', flush=True)
    json.dump(man, open(mp, 'w'), indent=1)


if __name__ == '__main__':
    ids = sys.argv[1:] or [k for k in json.load(open(os.path.join(REPO, 'rpg/chars/chars.json'))) if not k.startswith('_')]
    main(ids)
