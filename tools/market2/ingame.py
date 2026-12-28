# 시험판 게임 폴더를 만든다: 지금 게임을 그대로 가리키고(심볼릭 링크) 시장 시험 자리만 새 그림으로 바꾼 사본. 게임 파일은 안 건드린다.
#   python3 ingame.py <그림 폴더(_ground.png, *.png, meta.json)> <place.json> <만들 폴더>
import sys, os, json, struct, math
import numpy as np
from PIL import Image
from region import *
SRC, PLF, OUT = [os.path.abspath(v) for v in sys.argv[1:4]]; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg')); Q = int(os.environ.get('Q', '82'))
os.makedirs(OUT + '/rpg/world', exist_ok=True)
for a, b, skip in ((ROOT, OUT + '/rpg', ('index.html', 'world')), (ROOT + '/world', OUT + '/rpg/world', ('props.json', 'o_48_48.bin', 'o_48_49.bin'))):
    for f in os.listdir(a):
        if f not in skip and not os.path.lexists(f'{b}/{f}'): os.symlink(f'{a}/{f}', f'{b}/{f}')
J = json.load(open(ROOT + '/world/props.json')); P = J['props']; PN = list(P); PL = json.load(open(PLF)); M = json.load(open(SRC + '/meta.json')); SP = math.sin(0.5)
# 물건 그림을 한 장에 모은다
ims = {p['n']: Image.open(f"{SRC}/{p['n']}.png").convert('RGBA') for p in PL if p['n'] in M}; W = 1200; x = y = rh = 0; at = {}
for n in sorted(ims, key=lambda n: -ims[n].height):
    im = ims[n]
    if x + im.width + 2 > W: x = 0; y += rh + 2; rh = 0
    at[n] = (x, y); x += im.width + 2; rh = max(rh, im.height)
A = Image.new('RGBA', (W, y + rh)); [A.paste(ims[n], at[n]) for n in ims]; pg = J['pages']; J['pages'] = pg + 1; J['ph'].append(A.height); A.save(f'{OUT}/rpg/world/p{pg}.webp', quality=88, method=6)
new = []
for p in PL:
    n = p['n']
    if n not in M: continue
    b = M[n]; k = 39.6; o = dict(P[p['old']]) if p['old'] else {'b': 'flags', 'c': 'stone', 't': 6}; o.pop('sh', None); o['b'] = o['b'] if 'lamp' in o['b'] else 'mk2_' + n; o['s'] = [pg, *at[n], ims[n].width, ims[n].height, round((b[0] - p['x']) * k, 1), round((b[1] - p['z'] * SP) * k, 1)]; P['mk2_' + n] = o; new.append((len(P) - 1, p['x'], p['z'] if p['solid'] else {'flags_0': 241.3, 'flags_1': 262.9}[n]))
    if not p['solid']: o['s'][6] = round((b[1] - new[-1][2] * SP) * k, 1)
json.dump(J, open(OUT + '/rpg/world/props.json', 'w'), separators=(',', ':'))
for j in (0, 1):                                         # 놓인 물건 목록: 시험 자리 안의 옛 물건을 빼고 새 물건을 넣는다
    v = np.frombuffer(open(f'{ROOT}/world/o_48_{48 + j}.bin', 'rb').read(), '<i2').reshape(-1, 3); gx, gz = v[:, 1] / 16, v[:, 2] / 16 + j * 256; v = v[~((gx > X0 + 1) & (gx < X1 - 1) & (gz > Z0 + 0.5) & (gz < Z1 - 0.5))]
    add = [(i, round(x * 16), round((z - j * 256) * 16)) for i, x, z in new if int(z // 256) == j]; v = np.concatenate([v, np.array(add, '<i2').reshape(-1, 3)]); v = v[np.argsort(v[:, 2], kind='stable')]; v.astype('<i2').tofile(f'{OUT}/rpg/world/o_48_{48 + j}.bin')
# 바닥: 가장자리를 부드럽게 지워 지금 바닥에 이어 붙인다
g = np.asarray(Image.open(SRC + '/_ground.png').convert('RGBA')).astype(np.float32); H, W = g.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; f = np.minimum(np.minimum(xx, W - 1 - xx) / (3.0 * 40.2), np.minimum(yy, H - 1 - yy) / (3.0 * 40.2 * SP)); f = np.clip(f - 0.05, 0, 1); f = f * f * (3 - 2 * f); g[..., 3] = f * 255
Image.fromarray(g.astype(np.uint8)).save(OUT + '/rpg/world/mk2.webp', quality=Q, method=6)
h = open(ROOT + '/index.html', encoding='utf8').read(); a = 'if (wx1 > 0 && wx0 < MAP.W && wy1 > 0 && wy0 < MAP.H) { if (!wOldTiles('; assert h.count(a) == 1
h = h.replace(a, f"{{ const mi = MK2IM || (MK2IM = getImg('world/mk2.webp', 1)), ax = sx({12288 + X0}), ay = sy({12288 + Z0}), bx = sx({12288 + X1}), by = sy({12288 + Z1}); if (wx1 > ax && wx0 < bx && wy1 > ay && wy0 < by) {{ const q = mi.rdy ? bmOf(mi) : null; if (q) {{ x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high'; x.drawImage(q, ax, ay, bx - ax, by - ay); }} else ok = false; }} }} " + a).replace('function* wGroundG(', 'let MK2IM = null;\nfunction* wGroundG(', 1)
open(OUT + '/rpg/index.html', 'w', encoding='utf8').write(h)
sz = {f: os.path.getsize(f'{OUT}/rpg/world/{f}') for f in ('mk2.webp', f'p{pg}.webp')}; print(sz, 'm2', (X1 - X0) * (Z1 - Z0))
