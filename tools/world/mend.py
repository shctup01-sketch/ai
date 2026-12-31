"""Small faults in the finished pictures (first of finish.sh): driftwood that carries its shadow in its own picture and had a second, coarse one laid under it; a black chip with a ruler-straight top
that seven pictures of litter share; the white jug that seemed to float.        python mend.py <rpg/world>"""
import glob, json, os, sys, numpy as np
from PIL import Image
import groundplan


def chips(a):                                    # black, solid, flat on top: the cells of every such scrap
    on = (a[..., 3] > 170) & (a[..., :3].max(2) < 26); seen = np.zeros(on.shape, bool); out = []
    for y, x in np.argwhere(on):
        if seen[y, x]: continue
        S = [(y, x)]; seen[y, x] = True; C = []
        while S:
            v, u = S.pop(); C.append((v, u))
            for q, p in ((v + 1, u), (v - 1, u), (v, u + 1), (v, u - 1)):
                if 0 <= q < on.shape[0] and 0 <= p < on.shape[1] and on[q, p] and not seen[q, p]: seen[q, p] = True; S.append((q, p))
        C = np.array(C); top = C[:, 0].min(); w = (C[:, 0] == top).sum(); r = np.bincount(C[:, 0] - top)
        if 6 <= len(C) <= 60 and w >= 4 and w == r.max() and top > 0 and (a[top - 1, C[C[:, 0] == top, 1], 3] < 90).mean() > 0.7: out.append(C)
    return out


def mend(W):
    J = json.load(open(f'{W}/props.json', encoding='utf8')); P = J['props']; N = list(P); page = {}; n = 0
    for m, p in P.items():
        if m.startswith(('shore_01', 'shore_02', 'shore_03')): p.pop('sh', None)
        if m.startswith('litter_') and not p.get('im'):
            g, x, y, w, h = p['s'][:5]; a = page.setdefault(g, [np.asarray(Image.open(f'{W}/p{g}.webp').convert('RGBA')).copy(), 0]); c = a[0][y:y + h, x:x + w]
            for C in chips(c):
                n += 1; a[1] = 1; print('  ', m, C.mean(0).round().tolist(), len(C))
                for v, u in C: q = c[max(0, v - 1):v + 2, max(0, u - 1):u + 2]; q[(q[..., :3].max(2) < 60), 3] = 0
    for g, (a, k) in page.items():
        if k: groundplan.keep(Image.fromarray(a), f'{W}/p{g}.webp', quality=93, alpha_quality=100, method=4, exact=False)
    json.dump(J, open(f'{W}/props.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); jug = N.index('harben_52'); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); k = 0
    for f in glob.glob(f'{W}/o_*.bin'):
        o = np.fromfile(f, '<i2').reshape(-1, 3); q = o[o[:, 0] != jug]
        if len(q) < len(o): q.tofile(f); k += len(o) - len(q); WJ['blocks'][os.path.basename(f)[2:-4]][0] = len(q)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('지운 검은 조각', n, '뺀 주전자', k)


if __name__ == '__main__': mend(sys.argv[1])
