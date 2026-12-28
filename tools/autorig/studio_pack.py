#!/usr/bin/env python3
"""Packs the sheets baked by studio_bake.js into the game: rpg/<dir>/<sheet>.webp + w_<item>_<sheet>.webp, and the character's frame
counts, times, stride and hand point in rpg/chars/chars.json.
   python3 tools/autorig/studio_pack.py mage_m <folder with the baked PNGs> [sheet]     (only that sheet, the others stay as they are)"""
import sys, os, json; from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '../..'); sys.path.insert(0, os.path.join(HERE, '../charsprite'))
from PIL import Image; import numpy as np
from pix2 import pixelate
# the plain default weapon of a class is drawn with this item's model
ALIAS = {'st_app': ['staff'], 'bw_hunter': ['bow']}
# the archers' bows carry the names of the workshop
BOWS = dict(wood_bow='bw_app', moonwood_bow='bw_hunter', shadow_thorn_bow='bw_orc', dragon_fang_bow='bw_harpy', frost_fang_bow='bw_frost', sky_dragon_bow='bw_silver', void_crystal_bow='bw_obsid', jade_crescent_bow='bw_siren')


def fade(im, C=192, N=9):   # a long shadow that would end in a straight line at the edge of its cell runs out softly instead
    a = np.asarray(im.convert('RGBA')).copy(); r = np.minimum(np.arange(C), np.arange(C)[::-1]).clip(0, N) / N; m = np.minimum.outer(r, r); m = np.tile(m, (a.shape[0] // C, a.shape[1] // C)); s = (a[..., 3] < 120) & (a[..., :3].max(-1) < 40)
    a[..., 3] = np.where(s, a[..., 3] * m, a[..., 3]).astype('uint8'); return Image.fromarray(a)


def one(a):
    src, dst = a; fade(pixelate(Image.open(src), cell=192)).save(dst, quality=90, alpha_quality=90, method=6); return os.path.getsize(dst)


def single(cid, src, n):   # one motion drawn anew: its body, its weapons and how much larger it is drawn
    p = os.path.join(REPO, 'rpg/chars/chars.json'); cj = json.load(open(p)); c = cj[cid]; dst = os.path.join(REPO, 'rpg', c['dir']); i = json.load(open(f'{src}/{n}.json')); work = []
    for f in sorted(os.listdir(src)):
        if f.startswith(n + '_') and f.endswith('.png'): k = f[len(n) + 1:-4].replace('-', '_'); work.append((f'{src}/{f}', f'{dst}{n}.webp' if k == 'body' else f'{dst}w_{BOWS.get(k, k)}_{n}.webp'))
    for _, d in work: assert os.path.exists(d), d
    with ProcessPoolExecutor(4) as ex: tot = sum(ex.map(one, work))
    for a in c['ka'].values():
        if a.get('r') == int(n): a.pop('s', None); a.update({'s': i['rk']} if i.get('rk', 1) != 1 else {})
    open(p, 'w').write(json.dumps(cj, ensure_ascii=False, indent=1)); print(cid, 'sheet', n, len(work), 'files', round(tot / 1e6, 2), 'MB', i['rk'])


def main(cid, src):   # cid = druid_m; <cid>:<st> = a second set of sheets for some of its weapons (<sheet><st>.webp; nobody has one now)
    cid, _, st = cid.partition(':'); p = os.path.join(REPO, 'rpg/chars/chars.json'); wp = os.path.join(REPO, 'rpg/chars/weapons.json')
    cj = json.load(open(p)); wj = json.load(open(wp)); c = cj[cid]; w = wj['chars'][cid]; dst = os.path.join(REPO, 'rpg', c['dir']); work = []; items = []
    for f in sorted(os.listdir(src)):
        if not f.endswith('.png'): continue
        s, k = f[:-4].split('_', 1); k = k.replace('-', '_'); k = BOWS.get(k, k)
        for s in [s] + (['3'] if c['cls'] == 'archer' and s == '2' and not os.path.exists(f'{src}/3_body.png') else []):   # the archers' skills are the shot itself
            if k == 'body': work.append((f'{src}/{f}', f'{dst}{s}{st}.webp'))
            else:
                for n in ALIAS.get(k, []) + [k]:
                    work.append((f'{src}/{f}', f'{dst}w_{n}_{s}.webp'))
                    if n not in items: items.append(n)
    with ProcessPoolExecutor(4) as ex: tot = sum(ex.map(one, work))
    info = {int(f[:-5]): json.load(open(f'{src}/{f}')) for f in os.listdir(src) if f.endswith('.json')}
    if 3 not in info: info[3] = info[2]
    if st: w.setdefault('mo', {})[st] = {str(r): i['rk'] for r, i in sorted(info.items())}; wj['mo'][st] = sorted(info); w['items'] = [i for i in w['items'] if i not in items] + items
    else:
        n = len(info[0]['u']); c['ka']['idle'].update(n=n, ms=300 if c.get('job') == 'd' or c['cls'] == 'mage' else round(min(300, info[0]['dur'] * 1000 / n))); c.pop('ns', None); w.pop('mo', None); w.pop('under', None); w['items'] = items
        c['walk'] = [[round(v * info[1].get('rk', 1), 1) for v in d] for d in info[1]['drift']]; c['ka']['walk']['n'] = len(info[1]['u'])
        U = {str(r): i['under'] for r, i in sorted(info.items()) if i.get('under')}
        if U: w['under'] = U
        for r, i in info.items():   # a sheet baked with a wider camera (rk) is drawn that much larger
            for a in c['ka'].values():
                if a.get('r') == r:
                    a.pop('s', None)
                    if i.get('rk', 1) != 1: a['s'] = i['rk']
        if info[2].get('shot'): c['shot'] = [[round(v * info[2].get('rk', 1), 1) for v in d] for d in info[2]['shot']]
        else: c.pop('shot', None)
    keep = {d for _, d in work}
    if not st:   # sheets of weapons this character no longer has
        for f in os.listdir(dst):
            if f.endswith('.webp') and f != 'port.webp' and dst + f not in keep: os.remove(dst + f)
    open(p, 'w').write(json.dumps(cj, ensure_ascii=False, indent=1)); open(wp, 'w').write(json.dumps(wj, ensure_ascii=False, indent=WI))
    print(cid + st, len(work), 'files', round(tot / 1e6, 1), 'MB', {k: v['rk'] for k, v in sorted(info.items())})


WI = 1
if __name__ == '__main__': single(*sys.argv[1:4]) if len(sys.argv) > 3 else main(*sys.argv[1:3])
