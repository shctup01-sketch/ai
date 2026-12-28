# Solid things that the hero walked through on the open map: python3 solidfix.py [write]
# footfix.py leaves everything lower than 1 m without collision; that let one walk over boulders 3 m wide, stone coffins, rubble heaps and
# tree stumps. Their ground outline is stamped into the block data (d_i_j.png, R bit 0) here. Small stones, plants and bones stay open.
# Prints, per kind, how many stood without collision before and after, and how much open ground got cut off from the rest (should be ~0).
import json, os, re, sys, collections
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
D = 'rpg/world'; P = json.load(open(D + '/props.json'))['props']; N = list(P); W = json.load(open(D + '/world.json')); WR = 'write' in sys.argv
def circ(r): a = np.linspace(0, 2 * np.pi, 20, False); return np.c_[np.cos(a) * r, np.sin(a) * r]
def foot(n):
    p = P[n]; b = p['b']; q = np.array(p['poly'], float) if p.get('poly') and len(p['poly']) > 2 else None; t = p.get('t') or 0
    if re.match(r'^boulder', b) and q is not None: c = q.mean(0); return c + (q - c) * 0.88
    if re.match(r'^coffin', b): return circ(0.85)
    if re.match(r'^rubble', b): return circ(1.05)
    if re.match(r'^vent', b): return circ(1.2)
    if re.match(r'^stump', b): return circ(p['rad'] * 0.75)
    if re.match(r'^(cart|boat)', b) and q is not None: c = q.mean(0); return c + (q - c) * 0.8
    if re.match(r'^stone_', b) and q is not None and t >= 0.6 and np.ptp(q, 0).min() >= 1.1: c = q.mean(0); return c + (q - c) * 0.8
    return None
F = {i: f for i, n in enumerate(N) if (f := foot(n)) is not None}; bare = collections.Counter(); left = collections.Counter(); tot = collections.Counter()
blk = {}; new = {}
for k in W['blocks']:
    f = '%s/d_%s.png' % (D, k)
    if os.path.exists(f): blk[k] = (np.array(Image.open(f).convert('RGB'))[..., 0] & 1) == 1; new[k] = Image.new('L', (512, 512), 0)
for k in blk:
    f = '%s/o_%s.bin' % (D, k)
    if not os.path.exists(f): continue
    bi, bj = map(int, k.split('_')); dr = {}
    for p, x, z in np.fromfile(f, '<i2').reshape(-1, 3):
        if p not in F: continue
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                q = [((x / 16 + u) - di * 256, (z / 16 + v) - dj * 256) for u, v in F[p]]; xs = [a for a, _ in q]; zs = [b for _, b in q]
                if max(xs) < 0 or max(zs) < 0 or min(xs) >= 256 or min(zs) >= 256: continue
                K = '%d_%d' % (bi + di, bj + dj)
                if K in new: ImageDraw.Draw(new[K]).polygon([(a * 2 - 0.5, b * 2 - 0.5) for a, b in q], fill=255)
        b = P[N[p]]['b']; b = b.split('_')[0]; i = min(511, max(0, int((x / 16 + F[p][:, 0].mean()) * 2))); j = min(511, max(0, int((z / 16 + F[p][:, 1].mean()) * 2)))
        tot[b] += 1; bare[b] += not blk[k][j, i]
ch = 0; add = 0; out = {}
for k in blk:
    m = np.asarray(new[k]) > 0; nb = blk[k] | m
    # ground cut off from the rest of its block by the new footprints: a little pocket is closed as well (nobody can get stuck in it)
    L1, n1 = ndi.label(~nb)
    if n1:
        ar = np.bincount(L1.ravel())
        for q in range(1, n1 + 1):
            if ar[q] < 24 and ((L1 == q) & ndi.binary_dilation(m, iterations=2)).any(): nb |= L1 == q
    out[k] = nb; add += int((nb & ~blk[k]).sum()); ch += bool((nb != blk[k]).any())
# the way through must stay: each connected piece of the map is looked at as a body 1.5 m wide sees it, and where the new footprints cut ground
# off from the rest, those that did it are taken out again
ks = [tuple(map(int, k.split('_'))) for k in blk]; grp = [[k for k in ks if k[0] < 23 and k[1] < 23]]; rest = {k for k in ks if k not in set(grp[0])}
while rest:
    g = [rest.pop()]
    for q in g:
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (q[0] + d[0], q[1] + d[1])
            if n in rest: rest.discard(n); g.append(n)
    grp.append(g)
cross = np.ones((3, 3), bool); undone = 0
for g in grp:
    i0 = min(a for a, _ in g); j0 = min(b for _, b in g); sh = ((max(b for _, b in g) - j0 + 1) * 512, (max(a for a, _ in g) - i0 + 1) * 512)
    A = np.ones(sh, bool); B = A.copy(); at = lambda k: np.s_[(k[1] - j0) * 512:(k[1] - j0 + 1) * 512, (k[0] - i0) * 512:(k[0] - i0 + 1) * 512]
    for k in g: A[at(k)] = blk['%d_%d' % k]; B[at(k)] = out['%d_%d' % k]
    if not (A != B).any(): continue
    for it in range(4):
        a = ~ndi.binary_dilation(A, cross); b = ~ndi.binary_dilation(B, cross); La, _ = ndi.label(a); Lb, _ = ndi.label(b); sa = np.bincount(La.ravel()); sa[0] = 0; sb = np.bincount(Lb.ravel()); sb[0] = 0
        # every sizeable region of before: its biggest remaining piece stays the way; other pieces of 60+ cells were cut off
        bad = np.zeros(len(sb), bool); best = {}
        o = np.where(sb >= 60)[0]; pos = ndi.maximum_position(b, Lb, o) if len(o) else []
        for q, p in zip(o, pos): best.setdefault(La[p], []).append(q)
        for r, l in best.items():
            if len(l) > 1: l.sort(key=lambda q: -sb[q]); bad[l[1:]] = True
        if not bad.any(): break
        near = ndi.binary_dilation(bad[Lb], cross, iterations=3); N2, _ = ndi.label(B & ~A, cross); hit = np.unique(N2[near]); hit = hit[hit > 0]
        if not len(hit): break
        undone += len(hit); B &= ~(np.isin(N2, hit) & ~A)
        print('piece at', i0, j0, 'round', it, ': cut-off pieces', int(bad.sum()), '- footprints taken out', len(hit))
    for k in g: out['%d_%d' % k] = B[at(k)].copy()
print('footprints taken out to keep ways open:', undone); ch = sum((out[k] != blk[k]).any() for k in blk); add = sum(int((out[k] & ~blk[k]).sum()) for k in blk)
for k in blk:
    f = '%s/o_%s.bin' % (D, k)
    if os.path.exists(f):
        for p, x, z in np.fromfile(f, '<i2').reshape(-1, 3):
            if p in F: i = min(511, max(0, int((x / 16 + F[p][:, 0].mean()) * 2))); j = min(511, max(0, int((z / 16 + F[p][:, 1].mean()) * 2))); left[P[N[p]]['b'].split('_')[0]] += not out[k][j, i]
print('blocks changed', ch, 'cells added', add); print('kind: total, open before, open after'); [print('  ', b, tot[b], bare[b], left[b]) for b in sorted(tot)]
if WR:
    for k in blk:
        if (out[k] != blk[k]).any(): a = np.array(Image.open('%s/d_%s.png' % (D, k)).convert('RGB')); a[..., 0] = (a[..., 0] & 0xFE) | out[k]; Image.fromarray(a).save('%s/d_%s.png' % (D, k), optimize=True)
