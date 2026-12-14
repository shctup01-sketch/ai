# give the built dungeons their own floor materials: in every block walled with wall_crypt / wall_tower / wall_dungeon the flagstone (5) or
# dark paving (6) cells become dcrypt (16) / dtower (17) / dprison (18); the block's material list in world.json follows.  [write]
import sys, json, glob, re, numpy as np
from PIL import Image
W = len(sys.argv) > 1; names = list(json.load(open('rpg/world/props.json'))['props']); raw = open('rpg/world/world.json').read(); wj = json.loads(raw); NEW = {'crypt': 16, 'tower': 17, 'dungeon': 18}; n = {}
for f in sorted(glob.glob('rpg/world/o_*.bin')):
    a = np.fromfile(f, dtype='<i2').reshape(-1, 3); ks = set(m.group(1) for i in set(a[:, 0].tolist()) for m in [re.match(r'wall_(crypt|dungeon|tower)_', names[i])] if m)
    if len(ks) != 1: continue
    k = ks.pop(); key = re.search(r'o_(.+)\.bin', f).group(1); p = f'rpg/world/d_{key}.png'; im = np.asarray(Image.open(p)).copy(); m = (im[..., 2] == 5) | (im[..., 2] == 6)
    if not m.any(): continue
    im[..., 2][m] = NEW[k]; mats = wj['blocks'][key][1]; wj['blocks'][key][1] = sorted(set(NEW[k] if x in (5, 6) else x for x in mats)); n[k] = n.get(k, 0) + 1
    if W: Image.fromarray(im).save(p, optimize=True)
if W: open('rpg/world/world.json', 'w').write(json.dumps(wj, ensure_ascii=False, separators=(',', ':')))
print(n, 'written' if W else 'dry', 'json same style' if json.dumps(json.loads(raw), ensure_ascii=False, separators=(',', ':')) == raw else 'JSON STYLE DIFFERS')
