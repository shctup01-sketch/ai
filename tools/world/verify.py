# Check of an exported world: every town, field and portal can be walked to from the old town (cells of 0.5 m, as the game reads them).
#   python3 verify.py <rpg/world> <cache dir>
import sys, json, glob, os, numpy as np
from scipy import ndimage as ndi
from PIL import Image
import layout as L
from gen_c import togame
d = sys.argv[1]; W = json.load(open(d + '/world.json')); keys = [tuple(map(int, k.split('_'))) for k in W['blocks']]; cont = [k for k in keys if k[0] < 30]
i0 = min(k[0] for k in cont); j0 = min(k[1] for k in cont); nx = max(k[0] for k in cont) - i0 + 1; nz = max(k[1] for k in cont) - j0 + 1; G = np.ones((nz * 256, nx * 256), bool); ZN = np.zeros((nz * 256, nx * 256), np.uint8)
for bi, bj in cont:
    a = np.asarray(Image.open('%s/d_%d_%d.png' % (d, bi, bj))); G[(bj - j0) * 256:(bj - j0 + 1) * 256, (bi - i0) * 256:(bi - i0 + 1) * 256] = (a[::2, ::2, 0] & 1) > 0; ZN[(bj - j0) * 256:(bj - j0 + 1) * 256, (bi - i0) * 256:(bi - i0 + 1) * 256] = a[::2, ::2, 1]
# the old town's rectangle is walkable ground of its own
x, z = np.meshgrid(i0 * 256 + np.arange(nx * 256) + 0.5, j0 * 256 + np.arange(nz * 256) + 0.5); X = (x + z) * 0.7071; Z = (z - x) * 0.7071; old = (X > -150) & (X < 172) & (Z > -158) & (Z < 166); G[old] = False
lab, n = ndi.label(~G, structure=np.ones((3, 3))); cell = lambda gx, gz: (int(gz - j0 * 256), int(gx - i0 * 256)); main = lab[cell(0, 0)]
def reach(gx, gz, r):
    j, i = cell(gx, gz); r = int(r + 1); return (lab[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1] == main).any()
bad = [T['n'] for T in W['towns'] if not reach(T['p'][0], T['p'][1], 3)]; print('towns not reachable:', bad)
bad = [(p['n'], p['p']) for p in W['portals'] if p['p'][0] < 6000 and not reach(p['p'][0], p['p'][1], p['r'] - 0.6)]; print('portal mouths not reachable:', bad)
bad = [(p['n'], p['to']) for p in W['portals'] if p['to'][0] < 6000 and not reach(p['to'][0], p['to'][1], 1)]; print('arrivals not on the main land:', bad)
area = np.bincount(ZN[lab == main], minlength=256); miss = [(i, z['n']) for i, z in enumerate(W['zones']) if z['k'] in (0, 1, 2) and i < 100 and area[i + 1] < 3000 and z['n'] not in ('망각의 섬',)]; print('fields with < 3000 m2 reachable:', miss)
print('reachable km2 %.2f' % ((lab == main).sum() / 1e6), 'by zone min/median m2:', int(min(area[i + 1] for i, z in enumerate(W['zones']) if z['k'] == 0 and i < 100)), int(np.median([area[i + 1] for i, z in enumerate(W['zones']) if z['k'] == 0 and i < 100])))
# dungeon floors: each floor's portals are joined
for p in W['portals']:
    if p['p'][0] < 6000: continue
bl = {}
for k in keys:
    if k[0] >= 30: bl.setdefault((k[0] + 1) // 4, []).append(k)
ok = 0; badf = []
for f, ks in bl.items():
    a0 = min(k[0] for k in ks); b0 = min(k[1] for k in ks); g = np.ones((512 * 2, 512 * 2), bool)
    for bi, bj in ks: g[(bj - b0) * 512:(bj - b0 + 1) * 512, (bi - a0) * 512:(bi - a0 + 1) * 512] = (np.asarray(Image.open('%s/d_%d_%d.png' % (d, bi, bj)))[..., 0] & 1) > 0
    lb, n = ndi.label(~g, structure=np.ones((3, 3))); pts = [p['p'] for p in W['portals'] if a0 * 256 <= p['p'][0] < (a0 + 2) * 256 and p['p'][0] >= 6000] + [p['to'] for p in W['portals'] if a0 * 256 <= p['to'][0] < (a0 + 2) * 256 and p['to'][0] >= 6000]
    ids = set()
    for gx, gz in pts:
        j, i = int((gz - b0 * 256) * 2), int((gx - a0 * 256) * 2); s = lb[j - 5:j + 6, i - 5:i + 6]; ids.add(int(np.bincount(s[s > 0]).argmax()) if (s > 0).any() else -1)
    if len(ids) == 1 and -1 not in ids: ok += 1
    else: badf.append((f, ids))
print('dungeon floors joined: %d / %d' % (ok, len(bl)), badf)
