# cryptweb.py [write] : the free-standing orb webs (made for the spider forest) that extradeco2 scattered over the crypt floors read as flat
# white discs standing in the middle of a room. Inside the crypt zones each one becomes a small bone pile instead; the crypt's webs are
# now part of the wall pieces (hung under the coping). Deterministic.
import json, os, sys, glob, random
import numpy as np
from PIL import Image
D = 'rpg/world'; WRITE = 'write' in sys.argv
NAMES = list(json.load(open(D + '/props.json'))['props'].keys()); ZN = [z['n'] for z in json.load(open(D + '/world.json'))['zones']]
zs = [i + 1 for i, n in enumerate(ZN) if n.startswith('망자의 지하 묘실')]
web = {i for i, n in enumerate(NAMES) if n.startswith('web_')}; bones = [i for i, n in enumerate(NAMES) if n.startswith('bones_') and n[6:].isdigit()]
tot = 0
for f in sorted(glob.glob(D + '/d_*.png')):
    k = os.path.basename(f)[2:-4]; of = '%s/o_%s.bin' % (D, k)
    if not os.path.exists(of): continue
    g = np.asarray(Image.open(f).convert('RGB'))[..., 1]
    if not np.isin(g, zs).any(): continue
    o = np.fromfile(of, dtype='<i2').reshape(-1, 3).copy(); rnd = random.Random(k); c = 0
    for r in o:
        if int(r[0]) in web:
            i = min(511, max(0, int(r[1] / 16 * 2))); j = min(511, max(0, int(r[2] / 16 * 2)))
            if g[j, i] in zs: r[0] = rnd.choice(bones); c += 1
    if c: tot += c; print(k, c)
    if c and WRITE: o.astype('<i2').tofile(of)
print('total', tot, '(written)' if WRITE else '(dry run)')
