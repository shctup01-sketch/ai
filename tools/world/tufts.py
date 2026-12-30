# Tufts nobody bumps into (long grass, heather, fern) are drawn one by one every frame: where they stand too close, the ones nearest to others go, so that no patch of CELL x CELL m holds more than MOST. The floor below keeps the look of the land.
#   python tufts.py <rpg/world> [most]
import json, os, sys
import numpy as np

CELL, NAMES = 8.0, ('straw_', 'heath_', 'fern_')


def thin(W, most=4):
    P = json.load(open(f'{W}/props.json', encoding='utf8'))['props']; N = list(P); WJ = json.load(open(f'{W}/world.json', encoding='utf8')); soft = np.array([n.startswith(NAMES) and not P[n].get('foot') for n in N]); gone = kept = 0
    for k, b in WJ['blocks'].items():
        f = f'{W}/o_{k}.bin'
        if int(k.split('_')[0]) > 20 or not os.path.exists(f): continue
        O = np.fromfile(f, '<i2').reshape(-1, 3); out = np.zeros(len(O), bool); I = np.nonzero(soft[O[:, 0]])[0]; C = {}
        for q in I: C.setdefault((int(O[q, 1] / 16 // CELL), int(O[q, 2] / 16 // CELL)), []).append(q)
        for L in C.values():
            while len(L) > most:                       # of the two that stand nearest to each other the later one goes
                p = O[L][:, 1:].astype(float); d = np.hypot(*(p[:, None] - p[None]).transpose(2, 0, 1)); np.fill_diagonal(d, 1e9); a, c = np.unravel_index(d.argmin(), d.shape); out[L.pop(max(a, c))] = True
        if not out.any(): kept += len(I); continue
        O[~out].astype('<i2').tofile(f); gone += int(out.sum()); kept += len(I) - int(out.sum())
        if b[0] == len(O): b[0] = int((~out).sum())
    json.dump(WJ, open(f'{W}/world.json', 'w', encoding='utf8', newline=''), ensure_ascii=False, separators=(',', ':')); print(f'풀 포기 솎음: {gone}개 뺌, {kept}개 남음')


if __name__ == '__main__': thin(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
