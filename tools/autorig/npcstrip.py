#!/usr/bin/env python3
"""Town NPC strips for the game: rpg/npcs/<id>/s.webp = one row of the front view (direction 0), idle frames then talk frames,
in 192 px cells (the 256 px render scaled down smoothly, no pixel-art pass), trimmed to the box the frames use (npcs.json "trim").
npcs.json keeps each id's name/port; idle and talk get the new frame counts with the same loop / talk length as before.

  python3 tools/autorig/npcstrip.py [id ...]        (no ids: every NPC in rpg/npcs/npcs.json)

The strips come out as bright as they are drawn: on the new map run tools/npcs/light.py on them afterwards. GPU=d3d11 (Windows) draws on the graphics card;
the software renderer now and then gives back an empty picture without an error, so an empty frame stops the run.
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..')); CS = os.path.join(REPO, 'tools/charsprite')
RAW = os.path.join(CS, 'c2out/raw'); NJ = os.path.join(REPO, 'rpg/npcs/npcs.json'); C, SRC = 192, 256
IDLE, TALK = 32, 12          # frames (was 16 idle / 6 talk)
IDLE_MS = 3360   # whole idle loop in ms (kept from the 16 x 210 strips); the talk keeps each NPC's own length
ENV = dict(os.environ, NODE_PATH=os.pathsep.join(filter(None, [os.environ.get('NODE_PATH', ''), '/opt/node22/lib/node_modules'])))


def render(cid, clip, n):
    out = f'{RAW}/npcs_{cid}_{clip}.png'
    for _ in range(2):
        p = subprocess.run(['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir=0&fr={n}&rows={clip}', out], cwd=CS, env=ENV, capture_output=True, text=True)
        if p.returncode == 0 and os.path.exists(out): return out
    raise SystemExit(f'render failed {cid} {clip}: {p.stderr[-300:]}')


def frames(path, n):
    im = Image.open(path).convert('RGBA'); assert im.size == (SRC * n, SRC), (path, im.size)
    L = []
    for f in range(n):
        c = im.crop((f * SRC, 0, (f + 1) * SRC, SRC)); assert c.getbbox(), f'empty frame {f} in {path}'
        a = np.array(c).astype(np.float32); a[..., :3] *= a[..., 3:4] / 255   # premultiply so edges don't pick up dark fringes
        s = np.array(Image.fromarray(a.astype(np.uint8), 'RGBA').resize((C, C), Image.LANCZOS)).astype(np.float32)
        al = s[..., 3:4]; s[..., :3] = np.where(al > 0, s[..., :3] * 255 / np.maximum(al, 1), 0)
        s[..., 3] = np.where(s[..., 3] < 8, 0, s[..., 3])   # drop the faint specks the filter leaves round the figure
        L.append(Image.fromarray(np.clip(s, 0, 255).astype(np.uint8), 'RGBA').filter(ImageFilter.UnsharpMask(radius=0.6, percent=40, threshold=2)))
    return L


def pack(cid):
    F = frames(render(cid, 'idle', IDLE), IDLE) + frames(render(cid, 'talk', TALK), TALK); n = len(F)
    a = np.concatenate([np.array(f) for f in F], axis=1); u = a[:, :, 3].reshape(C, n, C).max(axis=1) > 0
    ys = np.where(u.any(1))[0]; xs = np.where(u.any(0))[0]
    x0 = max(0, int(xs.min()) - 1); y0 = max(0, int(ys.min()) - 1); w = min(C, int(xs.max()) + 2) - x0; h = min(C, int(ys.max()) + 2) - y0
    out = np.zeros((h, w * n, 4), np.uint8)
    for f in range(n): out[:, f * w:(f + 1) * w] = a[y0:y0 + h, f * C + x0:f * C + x0 + w]
    p = os.path.join(REPO, 'rpg/npcs', cid, 's.webp'); Image.fromarray(out, 'RGBA').save(p, quality=90, alpha_quality=90, method=6)
    print(cid, w, h, f'{os.path.getsize(p) / 1024:.0f} KB', flush=True); return cid, [x0, y0, w, h]


def main():
    M = json.load(open(NJ, encoding='utf8')); ids = sys.argv[1:] or [k for k in M if not k.startswith('_') and not M[k].get('join')]
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(pack, ids))
    for cid, t in R:
        J = M[cid]; tl = J['talk']['n'] * J['talk']['ms']   # each NPC keeps its own talk length
        J['idle'] = {'n': IDLE, 'ms': round(IDLE_MS / IDLE)}; J['talk'] = {'n': TALK, 'ms': round(tl / TALK)}; J['trim'] = t
    txt = json.dumps(M, ensure_ascii=False, indent=1); txt = re.sub(r'\[\s+([\d\s,]+?)\s+\]', lambda m: '[' + re.sub(r'\s+', '', m.group(1)) + ']', txt); open(NJ, 'w', encoding='utf8', newline='\n').write(txt + '\n')


if __name__ == '__main__': main()
