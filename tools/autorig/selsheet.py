"""High-resolution idle sheets for the character select / create screens (rpg/index.html gate): no pixel pass.
  python3 tools/autorig/selsheet.py [ids...]      (default: every character of rpg/chars/chars.json; REUSE=1 keeps finished renders)
Each character is rendered like its game sheets (knight_m: knight/kn.js, the rest: render.js with ?fist=1: the hands close round the
grip; archers in their own idle, the bow hanging in the left hand) but with CS px cells, 8 directions x FR idle frames: the bare body (wl=none) and one layer per item it can hold
(rpg/chars/weapons.json chars.<id>.items, cut out against the body), so the screen shows what the character really holds;
"ns" characters also get the arm-down body + two-hander layers (no shield). The ground shadow is dropped (the stage draws its own).
One crop box per character (the union over everything), downscaled by OUT_K; the foot point is the world origin's projection (GY).
Writes rpg/chars/sel/<id>_[n][<item>_]<dir>.webp (FR frames side by side) and rpg/chars/sel/sel.json
{id: {w, h, n, ln, ms, ax, ay, hh, items[, ns]}}: frame size, body / item-layer frame counts, ms per body frame, the foot point, the body height (px)."""
import json, os, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..')); CS_DIR = os.path.join(REPO, 'tools/charsprite')
OUT = os.path.join(REPO, 'rpg/chars/sel'); TMP = os.path.join(CS_DIR, 'c2out/sel'); CS = 896; FR = 24; MS = 70; OUT_K = 0.9; QB = 78; QW = 60; LSTEP = 1; JOBS = 4; REUSE = os.environ.get('REUSE') == '1'
# the ground point (world origin) in the frame: both renderers' world camera (fov 18, pitch 0.5, rad 1.42 x 1.05, looking at y 0.849): x = CS/2, y = GY at CS 896
GY = 660.96
TWO = {'ax_wood', 'gs_steel', 'ax_orc', 'sp_lizard', 'gs_oath', 'gs_giant', 'gs_obsid', 'sp_garg', 'mc_fire'}   # rpg/index.html iW(...) types ending in 2
CH = json.load(open(os.path.join(REPO, 'rpg/chars/chars.json')))
ENV = dict(os.environ, NODE_PATH=(os.environ.get('NODE_PATH', '') + ':/opt/node22/lib/node_modules').strip(':'))


KN_GRIP = {'back': 0.09, 'kn': 0.03}   # knight_m: the sword grip deeper in the gauntlet (through the middle of the fist, not the fingertips; crimson.js opt.grip); kn 0.03: the handle runs through the palm, not beside the fingers, in all 8 directions
SWK = {'mage_m': 0.35}   # share of the baked idle sway kept (hero2 ?swk): mage_m's robe flaps swung too far by the knees


def job(cid, d, wl, ns=False, fr=FR):
    out = f'{TMP}/{cid}_{d}_{"n" if ns else ""}{wl}' + ('' if fr == FR else f'_f{fr}') + '.png'
    q = urllib.parse.quote(wl, safe='')   # '+' would read as a space
    if cid == 'knight_m':   # shield items carry their own mount on this knight's forearm (as in wsheets.py)
        reg = json.load(open(os.path.join(HERE, 'weapons.json'))); sh = next((reg[i]['kn_shield'] for i in wl.split('+') if (reg.get(i) or {}).get('kn_shield')), None)
        sh = '&sh=' + urllib.parse.quote(json.dumps(sh)) if sh else ''
        cmd = ['node', os.path.join(HERE, 'knight/kn.js'), f'?world=1&raw=1&hd=1&pal=1&fr={fr}&dir={d}&rows=p_idle&cs={CS}&wl={q}{sh}&grip=' + urllib.parse.quote(json.dumps(KN_GRIP)), out]
    else: cmd = ['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir={d}&fr={fr}&rows=idle&cs={CS}&wl={q}&fist=1' + ('&ns=1' if ns else '') + (f'&swk={SWK[cid]}' if cid in SWK else ''), out]
    if os.path.exists(out) and REUSE: return out
    for _ in range(3):
        r = subprocess.run(cmd, cwd=CS_DIR, env=ENV, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out): return out
    raise SystemExit(f'render failed: {cid} {d} {wl}\n{r.stdout[-400:]}{r.stderr[-400:]}')


def load(p):   # the ground's caught shadow (ShadowMaterial: black, alpha <= ~0.32) goes: the stage draws its own soft shadow under the feet
    a = np.asarray(Image.open(p).convert('RGBA')).copy(); m = (a[..., 3] < 110) & (a[..., :3].astype(int).sum(-1) < 40); a[m] = 0; return a


def crisp(im):   # a light unsharp mask on the colour only (the alpha edge stays as rendered): the stage shows the figure about 1:1, a little crisper than the plain downscale
    r, g, b, al = im.split(); c = Image.merge('RGB', (r, g, b)).filter(ImageFilter.UnsharpMask(radius=1.1, percent=70, threshold=2)); c.putalpha(al); return c


def main(ids):
    os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    W = json.load(open(os.path.join(REPO, 'rpg/chars/weapons.json'))); reg = W['items']
    mp = os.path.join(OUT, 'sel.json'); man = json.load(open(mp)) if os.path.exists(mp) else {}
    for cid in ids:
        items = W['chars'].get(cid, {}).get('items', []); NS = bool(CH[cid].get('ns'))
        mains = [i for i in items if i in TWO]   # ns: only the two-handers (no shield possible); a one-hander with the off hand empty keeps the guard body
        work = [(cid, d, w, False) for d in range(8) for w in ['none'] + items] + ([(cid, d, w, True) for d in range(8) for w in ['none'] + mains] if NS else [])
        with ThreadPoolExecutor(JOBS) as ex: list(ex.map(lambda w: job(*w), work))
        keys = sorted({(w, ns) for (_, _, w, ns) in work}, key=lambda k: (k[1], k[0] != 'none', k[0]))
        fp = lambda w, ns, d: f'{TMP}/{cid}_{d}_{"n" if ns else ""}{w}.png'
        # one box for the body, every item and both bodies, all frames and directions (so nothing jumps when the weapon changes)
        x0 = y0 = 10 ** 9; x1 = y1 = 0; hs = []
        for (w, ns) in keys:
            for d in range(8):
                a = load(fp(w, ns, d)); ys, xs = np.nonzero(a[..., 3] > 6)
                if len(ys): x0, x1, y0, y1 = min(x0, (xs % CS).min()), max(x1, (xs % CS).max()), min(y0, ys.min()), max(y1, ys.max())
                if (w, ns) == ('none', False):   # body height (median over directions)
                    ys, xs = np.nonzero(a[:, :CS, 3] > 220); hs.append(ys.max() - ys.min())
        ax, ay, hh = CS / 2, GY * CS / 896, float(np.median(hs))
        m = 6; x0, y0, x1, y1 = max(0, x0 - m), max(0, y0 - m), min(CS, x1 + m), min(CS, y1 + m); w, h = x1 - x0, y1 - y0
        ow, oh = round(w * OUT_K), round(h * OUT_K); kb = 0
        for (wl, ns) in keys:
            for d in range(8):
                im = Image.fromarray(load(fp(wl, ns, d))); fs = range(0, FR, 1 if wl == 'none' else LSTEP); sh = Image.new('RGBA', (ow * len(fs), oh), (0, 0, 0, 0))   # item layers: every LSTEP-th frame (1: every frame, so the weapon moves exactly with the hands)
                for i, f in enumerate(fs): sh.paste(crisp(im.crop((f * CS + x0, y0, f * CS + x1, y1)).resize((ow, oh), Image.LANCZOS)), (i * ow, 0))
                fn = f'{OUT}/{cid}_{"n" if ns else ""}{"" if wl == "none" else wl + "_"}{d}.webp'
                sh.save(fn, quality=QB if wl == 'none' else QW, method=6, alpha_quality=85); kb += os.path.getsize(fn)
        man[cid] = {'w': ow, 'h': oh, 'n': FR, 'ln': FR // LSTEP, 'ms': 210 if cid.startswith('archer') else MS, 'ax': round(float(ax - x0) * OUT_K, 1), 'ay': round(float(ay - y0) * OUT_K, 1), 'hh': round(float(hh) * OUT_K, 1), 'items': items}
        if NS: man[cid]['ns'] = 1
        # mu[dir]: is the shield nearer the camera than the weapon? (the item layers are only cut against the body, so the page draws them
        # off-hand first by default; where the shield is in front, the weapon goes under it). Judged on a two-item render: in the pixels both
        # single-item layers cover, whose colour the pair render shows
        pairs = [(m_, o_) for (m_, o_) in [('sw_dk', 'sd_garg'), ('sword_basic', 'shield_wood_round'), ('sw_oath', 'sd_big')] if m_ in items and o_ in items]
        if pairs:
            with ThreadPoolExecutor(JOBS) as ex: list(ex.map(lambda w: job(cid, w[0], w[1], False, 1), [(d, f'{a_}+{b_}') for d in range(8) for (a_, b_) in pairs]))
            mu = []
            for d in range(8):
                vo = vm = 0
                for (mi, oi) in pairs:
                    A = load(fp(mi, False, d))[:, :CS].astype(int); O = load(fp(oi, False, d))[:, :CS].astype(int); P = load(f'{TMP}/{cid}_{d}_{mi}+{oi}_f1.png')[:, :CS].astype(int)
                    ov = (A[..., 3] > 200) & (O[..., 3] > 200) & (P[..., 3] > 200)
                    if ov.sum() < 30: continue
                    da = np.abs(P[..., :3] - A[..., :3]).sum(-1)[ov]; do = np.abs(P[..., :3] - O[..., :3]).sum(-1)[ov]
                    vm += int((da + 6 < do).sum()); vo += int((do + 6 < da).sum())
                mu.append(1 if vo > vm else 0)
            man[cid]['mu'] = mu
        print(cid, {k: v for k, v in man[cid].items() if k != 'items'}, f'{kb // 1024} KB', flush=True)
        json.dump(man, open(mp, 'w'), indent=1)


if __name__ == '__main__':
    ids = sys.argv[1:] or [k for k in CH if not k.startswith('_')]
    main(ids)
