#!/usr/bin/env python3
"""Puts the 3D team's remastered monster sheets (draen-assets monsters/final) into the game.

   python3 -I tools/mobs/apply.py <monsters/final> <rpg folder> [ids...]

Made from the team's "full" set, brought down to the size of its "light" one (at 1080p a monster is drawn 1 : 1 at that size), and split by frame:
     mobs/<id>/<sheet>.webp    frames 0, 2, 4 ...   every device (the same pictures as "light")
     mobs/<id>/<sheet>b.webp   frames 1, 3, 5 ...   standing, walking and attacking only; the game asks for them on a computer (index.html: mobHalf)
Both use the same boxes ("trim"). mobs.json gets the full set's frame counts and times and "ab": the sheets that have a b file.
What belongs to the game (names, size, ranged ...) stays as it is.

On the new map the 128 monsters wear toned colours (light parts pressed down, shadows darker): there <monsters/final> is a folder with the same manifest.json and the "full" sheets of the 3D team's toned set
("맞춘 색", kept outside the repository). Applying monsters/final itself on that branch would bring the old bright ones back."""
import json, math, os, sys, glob
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
SRC, RPG = sys.argv[1:3]; IDS = sys.argv[3:]
M = json.load(open(SRC + '/manifest.json'))['sprites']
NUM = ('scale', 'cell', 'ka', 'walk', 'trim', 'split', 'float', 'ab'); Q = 86   # edges kept to within 9 of 255 (alpha_quality 70): a quarter smaller, no difference to see

def one(k):
    F = M[k]['full']; Lt = M[k]['light']; s = F['scale'] / Lt['scale']; d = f'{RPG}/mobs/{k}'; os.makedirs(d, exist_ok=True)
    for f in glob.glob(d + '/*.webp'):
        if os.path.basename(f)[0].isdigit(): os.remove(f)
    fsp = F.get('split'); sp = Lt.get('split'); trim = {}; ka = json.loads(json.dumps(F['ka'])); ab = []
    for a, A in ka.items():
        r = str(A['r']); q = F['trim'][r]; n = A['n']; cols = A.pop('cols', n); nq = []; y0 = 0; half = a not in ('hit', 'death', 'skill'); rows = ([], [])
        for i in range(8):
            x, y, w, h, off = q[i * 5:i * 5 + 5]; X0, Y0, X1, Y1 = math.floor(x * s), math.floor(y * s), math.ceil((x + w) * s), math.ceil((y + h) * s); W, H = X1 - X0, Y1 - Y0
            im = Image.open(f'{SRC}/full/{k}/{r}_{i}.webp' if fsp else f'{SRC}/full/{k}/{r}.webp').convert('RGBA'); b = (X0 / s - x + 3, Y0 / s - y + 3, X1 / s - x + 3, Y1 / s - y + 3)
            for t in range(2 if half else 1):
                fr = range(t, n, 2); out = Image.new('RGBA', (W * len(fr), H))
                for c, j in enumerate(fr):   # colours weighted by their opacity while they are made smaller, so no dark or light rim
                    sx, sy = (j % cols) * w, (0 if fsp else off) + (j // cols) * h; P = Image.new('RGBa', (w + 6, h + 6)); P.paste(im.crop((sx, sy, sx + w, sy + h)).convert('RGBa'), (3, 3)); out.paste(P.resize((W, H), Image.LANCZOS, box=b).convert('RGBA'), (c * W, 0))
                if sp: out.save(f'{d}/{r}_{i}{"b" * t}.webp', quality=Q, alpha_quality=70, method=5)
                else: rows[t].append(out)
            nq += [X0, Y0, W, H, 0 if sp else y0]; y0 += H
        for t in (0, 1):
            if not rows[t]: continue
            S = Image.new('RGBA', (max(o.width for o in rows[t]), y0)); y = 0
            for o in rows[t]: S.paste(o, (0, y)); y += o.height
            S.save(f'{d}/{r}{"b" * t}.webp', quality=Q, alpha_quality=70, method=5)
        trim[r] = nq
        if half: ab.append(A['r'])
    N = {'scale': Lt['scale'], 'cell': Lt['cell'], 'ka': ka, 'walk': Lt['walk'], 'trim': trim, 'ab': ab}
    for a in ('split', 'float'):
        if Lt.get(a): N[a] = Lt[a]
    return k, N

if __name__ == '__main__':
    J = json.load(open(RPG + '/mobs/mobs.json'))
    with ProcessPoolExecutor(4) as ex:
        for k, n in ex.map(one, IDS or list(M)):
            for a, A in J[k]['ka'].items():   # a blow lands when it always did, to the nearest frame: the fight's timing is not the pictures' to change
                if 'hit' in A and a in n['ka']: n['ka'][a]['hit'] = round(A['hit'] * A['ms'] / n['ka'][a]['ms'])
            for a in NUM: J[k].pop(a, None)
            J[k].update({a: n[a] for a in NUM if a in n})
    if 'crow_field' in J: J['crow_field']['fly'] = J['gull_coast']['fly']   # both are painted up in the air; the game only needs to know how high the body is (name, hits)
    json.dump(J, open(RPG + '/mobs/mobs.json', 'w'), ensure_ascii=False, separators=(',', ':'))
