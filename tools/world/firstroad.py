# The first road (from the village square through the north gate to the mouth of the field): low lamps that never go out along its edge, a cart lying on its side with what fell out of it by the
# roadside outside the gate, and the slot beside the tent at (-415, -285.5) shut.   python tools/world/firstroad.py "<bundle>" rpg/world
#   - the bundle: 자료.json (each thing: picture, shade at half size, glow, feet, light) and firstroad.json beside this file (what goes where)
#   - the pictures go on one new page at the end, without loss; nothing that is there already is packed again
#   - d_*.png: feet are stamped as groundblock.py does. Only the lamps' posts, the cart's body and the barrel by the tent have any
import json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import groundblock
from repack import lay

SRC, W = sys.argv[1:3]; PPM = 40.84
load = lambda p: json.load(open(p, encoding='utf8'))
def keep(p, d):
    with open(p, 'w', encoding='utf8', newline='') as h: json.dump(d, h, ensure_ascii=False, separators=(',', ':'))
A = load(f'{SRC}/자료.json')['물건']; S = load(f'{HERE}/firstroad.json'); J = load(f'{W}/props.json'); P = J['props']; WB = load(f'{W}/world.json')['blocks']; R = load(f'{W}/crypt5.json')
if any(d['id'] in P for d in A): sys.exit('이미 넣은 묶음입니다')

# one page for all of them
L = {}
for d in A:
    for k, f in (('s', '조각'), ('sh', '그늘'), ('gw', '빛')):
        if f in d: L[d['id'], k] = Image.open(f"{SRC}/{f}/{d[f]['그림']}").convert('RGBA')
K = list(L); pos, w, h = lay([L[k].size for k in K]); num = J['pages']; im = Image.new('RGBA', (w, h)); g = f'{W}/p{num}.webp'; assert not os.path.exists(g), g; to = {}
for i, k in enumerate(K): im.paste(L[k], pos[i]); to[k] = [num, *pos[i], *L[k].size]
im.save(g, 'WEBP', lossless=True, quality=100, method=6, exact=False); b = Image.open(g).convert('RGBA')
for k in K:
    t = to[k]; u, v = np.asarray(L[k]), np.asarray(b.crop((t[1], t[2], t[1] + t[3], t[2] + t[4]))); c = u[..., 3] > 0; assert (u[..., 3] == v[..., 3]).all() and (u[c] == v[c]).all(), k
for d in A:
    n = d['id']; P[n] = {'b': n, 'wd': 'first', 'c': d['갈래'], 's': [*to[n, 's'], *d['조각']['밀기']], 't': d['높이'], 'ppm': PPM, 'jit': 0, 'foot': d['막는자리들'], 'sh': [*to[n, 'sh'], *d['그늘']['밀기']]}
    if '빛' in d:
        P[n + '_glow'] = {'b': 'first_glow', 'c': 'stone', 's': [*to[n, 'gw'], 0, 0], 't': 0, 'ppm': PPM, 'jit': 0, 'wd': 'first'}
        P[n] |= {'gw': {'of': n + '_glow', 'at': d['빛']['밀기'], 'st': [[0, to[n, 'gw'][3], 0]], 'd': 0.12, 'nt': 1.35}, 'lts': [[*d['불'], S['빛']]]}
J['ph'].append(h); J['pages'] = num + 1; keep(f'{W}/props.json', J); PI = {n: i for i, n in enumerate(P)}; print(f'새 쪽 p{num} {w}x{h} {os.path.getsize(g) / 1000:.0f} kB')

# the blocks and the ground that is shut. None of them may be one the graveyard was laid on: that keeps a stamp of its land (crypt5.json, "land")
O, D = {}, {}
def block(x, z):
    b = math.floor(x / 256), math.floor(z / 256); k = f'{b[0]}_{b[1]}'; assert k in WB and k not in R['land'] and k not in R['blocks'], k
    if k not in O: O[k] = np.fromfile(f'{W}/o_{k}.bin', '<i2').reshape(-1, 3).tolist(); D[k] = np.array(Image.open(f'{W}/d_{k}.png').convert('RGB'))
    return b, k
for n, x, z in S['뺄 것']:
    b, k = block(x, z); t = [PI[n], round((x - b[0] * 256) * 16), round((z - b[1] * 256) * 16)]; i = next((i for i, q in enumerate(O[k]) if q[0] == t[0] and abs(q[1] - t[1]) < 3 and abs(q[2] - t[2]) < 3), None); assert i is not None, (n, x, z); O[k].pop(i)
for n, x, z in S['놓을 것']:
    b, k = block(x, z); O[k].append([PI[n], round((x - b[0] * 256) * 16), round((z - b[1] * 256) * 16)]); at = np.array([b[0] * 256, b[1] * 256]); G = groundblock.Cells(256, 256, at)
    for q in P[n].get('foot') or []: G.poly([(x + u, z + v) for u, v in q])
    d = D[k]; s = G.shut & (d[..., 0] & 1 == 0); d[s, 0] |= 1; d[s, 2] = groundblock.ROCK; print(n, x, z, '막음', int(s.sum()))
for x, z in S['막을 칸']:
    b, k = block(x, z); c = D[k][int((z - b[1] * 256) * 2), int((x - b[0] * 256) * 2)]; c[0] |= 1; c[2] = groundblock.ROCK
for k in O: np.array(O[k], '<i2').tofile(f'{W}/o_{k}.bin'); Image.fromarray(D[k]).save(f'{W}/d_{k}.png', optimize=True)
print('조각', list(O))
