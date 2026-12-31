"""The last word on narrow gaps: where the map check (tools/mapcheck, field_spots.csv) still finds one beside a cart that sense.py stood at a fence, the cart goes and its ground opens again.

    python tools/world/ungap.py <rpg/world> <field_spots.csv>"""
import csv, json, os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gather import cells
from sense import CART

W, f = sys.argv[1:3]; P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); n = 0
for q in [q for q in csv.reader(open(f, encoding='utf-8-sig')) if q[1].startswith('좁은 틈')]:
    x, z = float(q[2]), float(q[3]); b = int(x // 256), int(z // 256); g = f'{W}/o_{b[0]}_{b[1]}.bin'; o = np.fromfile(g, '<i2').reshape(-1, 3); X, Z = o[:, 1] / 16 + b[0] * 256, o[:, 2] / 16 + b[1] * 256
    k = [i for i in np.nonzero(np.hypot(X - x, Z - z) < 4)[0] if N[o[i, 0]] in CART]
    if not k: print('곁에 수레가 없는 틈', q); continue
    k = min(k, key=lambda i: np.hypot(X[i] - x, Z[i] - z)); p = f'{W}/d_{b[0]}_{b[1]}.png'; d = np.asarray(Image.open(p)).copy(); mine = set(cells(P[N[o[k, 0]]]['foot'], X[k], Z[k])); rest = set()
    for i in np.nonzero(np.hypot(X - X[k], Z - Z[k]) < 12)[0]:
        if i != k and P[N[o[i, 0]]].get('foot'): rest |= set(cells(P[N[o[i, 0]]]['foot'], X[i], Z[i]))
    for u, v in mine - rest: d[v - b[1] * 512, u - b[0] * 512, 0] &= 254
    Image.fromarray(d).save(p, optimize=True); o = np.delete(o, k, 0); o.tofile(g); WJ['blocks'][f'{b[0]}_{b[1]}'][0] = len(o); n += 1
json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('틈 곁에서 치운 수레', n)
