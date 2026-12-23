# The rocks of the town map had no collision: exp.js counts everything from the nature kit under 2.4 m as a plant, and gives the bigger ones a tree's
# 0.6 m box. Here each rock's ground outline is taken from its own picture (the lower edge is where it meets the ground, the depth follows from
# its width and height) and stamped into rpg/town/grid.png; small rocks that stand inside a bigger one are taken off the map.
#   python3 tools/town/rockfix.py [write]        unit numbers are those of rpg/town/town.json (found by looking at the pictures)
import json, sys, os
import numpy as np
from PIL import Image, ImageDraw
D = 'rpg/town/'; t = json.load(open(D + 'town.json')); g = t['grid']; PPM = t['PPM']; SP = np.sin(t['PITCH']); WR = 'write' in sys.argv
ROCKS = [n for n in [*range(475, 488), *range(515, 533), 1293, 1294, 1295, 1296, 1297, 1298, *range(1302, 1308), 1313, 1314]]
pages = {}
def outline(n):
    s = t['spr'][t['units'][n]['s']]; a = pages.setdefault(s[0], np.array(Image.open(D + 'a%d.webp' % s[0]).convert('RGBA'))[..., 3]); m = a[s[2]:s[2] + s[4], s[1]:s[1] + s[3]] > 128
    xs = np.where(m.any(0))[0]; w = len(xs) / s[7] / PPM; bot = np.array([np.where(m[:, x])[0].max() for x in xs]); top = np.array([np.where(m[:, x])[0].min() for x in xs])
    X = (s[5] + xs / s[7]) / PPM + t['X0']; Zf = ((s[6] + bot / s[7]) / PPM - t['TOP']) / SP; hh = (bot - top) / s[7] / PPM          # metres on screen
    u = (X - X.mean()) / (w / 2); dep = np.minimum(hh / SP * 0.75, 0.8 * w * np.sqrt(np.clip(1 - u * u, 0, 1)) + 0.15); k = np.arange(0, len(xs), max(1, len(xs) // 24)); k = np.append(k, len(xs) - 1)
    return [(X[i], Zf[i] - 0.1) for i in k] + [(X[i], Zf[i] - max(0.2, dep[i])) for i in k[::-1]], w, float(hh.max())
F = {n: outline(n) for n in ROCKS if n < len(t['units'])}
def inside(p, q):
    x, y = p; r = False
    for (a, b), (c, d) in zip(q, q[1:] + q[:1]):
        if (b > y) != (d > y) and x < (c - a) * (y - b) / (d - b) + a: r = not r
    return r
def base(q): h = len(q) // 2; f, b = np.array(q[:h]), np.array(q[h:][::-1]); return ((f + b) / 2).mean(0)
out = [n for n in F for m in F if F[m][1] > F[n][1] * 1.25 and inside(base(F[n][0]), F[m][0])]; out = sorted(set(out) | {1306})          # 1306: a brown rock pushed into the big one at the meadow tor
# other things that stood without collision though the hero cannot step over them (market stalls, notice boards, fences, racks, benches, wood piles):
# outlines measured from the models by rockfoot.js
PROP = json.load(open('tools/town/propfoot.json'))
if __name__ == '__main__':
    G = Image.open(D + 'grid.png').convert('L'); A = np.array(G); N = Image.new('L', G.size, 0); dr = ImageDraw.Draw(N)
    for n in F:
        q = F[n]; c = base(q[0]); i, j = int((c[0] - g['Xmin']) / g['CELLM']), int((c[1] - g['Zmin']) / g['CELLM'])
        print(n, 'at %.1f %.1f' % tuple(c), 'w %.1f h %.1f' % q[1:], 'was', 'blocked' if A[j, i] > 127 else 'OPEN', '- taken off' if n in out else '')
        if n not in out: dr.polygon([((x - g['Xmin']) / g['CELLM'] - 0.5, (z - g['Zmin']) / g['CELLM'] - 0.5) for x, z in q[0]], fill=255)
    px = lambda q: [((x - g['Xmin']) / g['CELLM'] - 0.5, (z - g['Zmin']) / g['CELLM'] - 0.5) for x, z in q]
    for n, q in PROP.items(): dr.polygon(px(q), fill=255, outline=255)
    # barrels, crates and sacks (their places are drawn at random, so from the picture as well), and trunks that stand off their box
    for n in [m for m in range(312, 396) if str(m) not in PROP]:
        q, w, h = outline(n); c = base(q); i, j = int((c[0] - g['Xmin']) / g['CELLM']), int((c[1] - g['Zmin']) / g['CELLM'])
        if 0.5 < w < 4 and 0.5 < h < 3 and not (A[j - 1:j + 2, i - 1:i + 2] > 127).any(): print('small thing', n, 'at %.1f %.1f' % tuple(c), 'w %.1f h %.1f' % (w, h)); dr.polygon(px(q), fill=255, outline=255)
    from scipy import ndimage as ndi
    B0 = A > 127; NB = B0 | (np.array(N) > 0)
    def big(M): L, k = ndi.label(~M); s = np.bincount(L.ravel()); s[0] = 0; return L == s.argmax()
    cr = np.ones((3, 3), bool); b0 = big(ndi.binary_dilation(B0, cr)); b1 = big(ndi.binary_dilation(NB, cr)); L, k = ndi.label(b0 & ~b1 & ~ndi.binary_dilation(NB, cr)); s = np.bincount(L.ravel())
    for q in range(1, k + 1):
        if s[q] >= 16: jj, ii = np.where(L == q); print('closed in:', s[q], 'cells at %.1f %.1f' % (g['Xmin'] + ii.mean() * g['CELLM'], g['Zmin'] + jj.mean() * g['CELLM']), 'x', round(np.ptp(ii) / 4, 1), 'z', round(np.ptp(jj) / 4, 1))
    print('cells added', int(((np.array(N) > 0) & (A <= 127)).sum()), 'rocks', len(F), 'props', len(PROP), 'taken off', out)
    if WR: Image.fromarray(np.where((A > 127) | (np.array(N) > 0), 255, 0).astype(np.uint8)).save(D + 'grid.png', optimize=True)
    # what must stay reachable: the people of the town and every spawn point
    for k, v in [*t['spawn'].items(), ('npc', list(t['spawn']['npc'].values()))]:
        for p in (v if isinstance(v[0], list) else [v]) if isinstance(v, list) and v else []:
            if isinstance(p[0], (int, float)):
                i, j = int((p[0] - g['Xmin']) / g['CELLM']), int((p[1] - g['Zmin']) / g['CELLM'])
                if NB[j, i] and not B0[j, i]: print('NOW BLOCKED', k, p)
                if not b1[max(0, j - 7):j + 8, max(0, i - 7):i + 8].any() and b0[max(0, j - 7):j + 8, max(0, i - 7):i + 8].any(): print('OUT OF REACH', k, p)
    if WR and out: [t['units'][n].update(r=[]) for n in out]; json.dump(t, open(D + 'town.json', 'w'), separators=(',', ':'), ensure_ascii=False)
