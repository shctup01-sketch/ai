"""Fires in the hunting grounds of a finished world: iron fire baskets beside what men have built or left lying there, so that by night every screen or so has one bright place the eye goes to
(Diablo II Resurrected, measured 2026-12-30: about one flame in 700 square metres; ours had one in 16,000). Each takes the place of one small stone or bush that stands
by itself: no more things in the way than before, and no narrow gap.
  python fires.py <rpg/world> ["ground=metres between two" ...]"""
import json, os, sys, numpy as np
from PIL import Image
import groundblock

BASKET, FLAME, UP = 'harben_141', 'harben_fire_at0', 0.58     # the basket, its moving flame and how far in front of it the flame is put
APART = {'하르벤 들길': 34, '풀숲 비탈': 38, '하르벤 앞들': 40, '풍차 들판': 40, '언덕 목초지': 42, '바람결 초원': 46}
MAN = ('harben_', 'camp_', 'farm_', 'field_', 'lamp_')     # what men have built or left: fires stand near it
FOR = ('crag_', 'grove_', 'earth_', 'log', 'shore_')       # what gives up its place


def put(W, apart=APART, seed=77):
    PJ = json.load(open(f'{W}/props.json', encoding='utf8')); P = PJ['props']; N = list(P); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); r = np.random.default_rng(seed); zone = [z['n'] for z in WJ['zones']]
    B = [tuple(map(int, k.split('_'))) for k in WJ['blocks'] if int(k.split('_')[0]) < 20]; i0, j0 = min(b[0] for b in B), min(b[1] for b in B); H, L = (max(b[1] for b in B) - j0 + 1) * 512, (max(b[0] for b in B) - i0 + 1) * 512; red = np.ones((H, L), np.uint8); own = np.zeros((H, L), np.uint8); wet = np.zeros((H, L), np.uint8); O = {}
    for i, j in B:
        d = np.asarray(Image.open(f'{W}/d_{i}_{j}.png').convert('RGB')); s = np.s_[(j - j0) * 512:(j - j0 + 1) * 512, (i - i0) * 512:(i - i0 + 1) * 512]; red[s], own[s], wet[s] = d[..., 0], d[..., 1], d[..., 2]
        f = f'{W}/o_{i}_{j}.bin'
        if os.path.exists(f): O[i, j] = np.fromfile(f, '<i2').reshape(-1, 3)
    at = lambda k, o: np.c_[k[0] * 256 + o[:, 1] / 16, k[1] * 256 + o[:, 2] / 16]; fire = [i for i, n in enumerate(N) if P[n].get('lts')]; lit = np.concatenate([at(k, o[np.isin(o[:, 0], fire)]) for k, o in O.items()]).tolist()
    man = np.concatenate([at(k, o[[N[i].startswith(MAN) and bool(P[N[i]].get('foot')) for i in o[:, 0]]]) for k, o in O.items()]); lab = groundblock.label((red & 1) == 1); size = np.bincount(lab.ravel()); A = []; stands = {}
    for k, o in O.items():                            # which lump of closed cells each thing stands on, and how many things share it
        for n, ((x, z), i) in enumerate(zip(at(k, o), o[:, 0])):
            if not P[N[i]].get('foot'): continue
            c, q = int((z + 0.1 - j0 * 256) * 2), int((x - i0 * 256) * 2); w = lab[max(0, c - 1):c + 2, max(0, q - 1):q + 2]; m = w[w > 0]
            if len(m): stands.setdefault(int(np.bincount(m).argmax()), []).append((k, n, x, z, N[i]))
    for l, S in stands.items():
        if len(S) == 1 and 3 <= size[l] <= 14 and S[0][4].startswith(FOR): k, n, x, z, _ = S[0]; A.append((round(float(np.hypot(*(man - (x, z)).T).min()) / 12), r.random(), x, z, l, k, n))
    new = {}; n = {}; drop = {}
    for _, _, x, z, l, k, i in sorted(A):             # nearest to what men have built first
        c, q = int((z - j0 * 256) * 2), int((x - i0 * 256) * 2); w = zone[own[c, q] - 1] if own[c, q] else ''
        if w not in apart or min(np.hypot(x - s, z - t) for s, t in lit) < apart[w]: continue
        lit.append((x, z)); n[w] = n.get(w, 0) + 1; new.setdefault(k, []).append((x, z)); drop.setdefault(k, []).append(i); g = lab == l; red[g] &= 254; red[c, q - 1:q + 1] |= 1; red[c - 1 if (z * 2) % 1 < 0.5 else c + 1, q - 1:q + 1] |= 1
    for k, Q in new.items():
        x0, z0 = k[0] * 256, k[1] * 256; d = np.asarray(Image.open(f'{W}/d_{k[0]}_{k[1]}.png').convert('RGB')).copy(); add = []
        for u, v in Q:
            for m, dz in ((BASKET, 0), (FLAME, UP)): add.append((N.index(m), round((u - x0) * 16), round((v - z0) * 16 + dz * 16)))
        s = np.s_[(k[1] - j0) * 512:(k[1] - j0 + 1) * 512, (k[0] - i0) * 512:(k[0] - i0 + 1) * 512]; d[..., 0] = red[s]
        Image.fromarray(d).save(f'{W}/d_{k[0]}_{k[1]}.png', optimize=True); o = np.r_[np.delete(O[k], drop[k], 0), np.array(add, '<i2')]; o = o[np.argsort(o[:, 2], kind='stable')] if (np.diff(O[k][:, 2]) >= 0).all() else o; o.astype('<i2').tofile(f'{W}/o_{k[0]}_{k[1]}.bin'); WJ['blocks'][f'{k[0]}_{k[1]}'][0] = len(o)
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print('새 불', n)


if __name__ == '__main__': put(sys.argv[1], {k: float(v) for k, v in (a.split('=') for a in sys.argv[2:])} or APART)
