#!/usr/bin/env python3
"""Packs the sheets baked by studio_bake.js into the game: rpg/<dir>/<sheet>.webp + w_<item>_<sheet>.webp, and the character's frame
counts, times, stride and hand point in rpg/chars/chars.json.
   python3 tools/autorig/studio_pack.py mage_m <folder with the baked PNGs>"""
import sys, os, json; from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '../..'); sys.path.insert(0, os.path.join(HERE, '../charsprite'))
from PIL import Image
from pix2 import pixelate
IDLE_MS = {'mage': 300, 'archer': 260, 'knight': 125}
# the plain default weapon of a class is drawn with this item's model
ALIAS = {'st_app': ['staff'], 'sword_basic': ['sword'], 'shield_wood_round': ['shield']}


def one(a):
    src, dst = a; pixelate(Image.open(src), cell=192).save(dst, quality=90, alpha_quality=90, method=6); return os.path.getsize(dst)


def main(cid, src):
    p = os.path.join(REPO, 'rpg/chars/chars.json'); cj = json.load(open(p)); c = cj[cid]; dst = os.path.join(REPO, 'rpg', c['dir']); work = []
    for f in sorted(os.listdir(src)):
        if not f.endswith('.png'): continue
        s, k = f[:-4].split('_', 1); k = k.replace('-', '_')
        if k == 'body': work.append((f'{src}/{f}', f'{dst}{s}.webp'))
        else:
            for n in [k] + ALIAS.get(k, []): work.append((f'{src}/{f}', f'{dst}w_{n}_{s}.webp'))
    with ProcessPoolExecutor(4) as ex: tot = sum(ex.map(one, work))
    info = {int(f[:-5]): json.load(open(f'{src}/{f}')) for f in os.listdir(src) if f.endswith('.json')}
    c['ka']['idle'].update(n=len(info[0]['u']), ms=IDLE_MS[c['cls']])
    if 1 in info: c['walk'] = info[1]['drift']; c['ka']['walk']['n'] = len(info[1]['u'])
    for r, i in info.items():   # a sheet baked with a wider camera (rk) is drawn that much larger
        for a in c['ka'].values():
            if a.get('r') == r:
                a.pop('s', None)
                if i.get('rk', 1) != 1: a['s'] = i['rk']
    if info.get(2, {}).get('shot'): c['shot'] = info[2]['shot']
    open(p, 'w').write(json.dumps(cj, ensure_ascii=False, indent=1))
    print(cid, len(work), 'files', round(tot / 1e6, 1), 'MB')


if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
