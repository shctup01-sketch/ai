#!/usr/bin/env python3
"""Which layer is in front: the main-hand weapon or the shield, per sheet / direction / frame.

The game draws a character as body -> off (shield) -> main (weapon) layers. Each layer is cut out only against the body, so where
the shield is nearer the camera than the weapon (walking left / up-left: the shield arm is toward the viewer) the weapon was drawn
over the shield. This renders the default sword and shield together in one pass (weapons.js ?wl=a+b), compares it with the two
single-item passes wsheets.py left in c2out/raw, and writes rpg/chars/weapons.json chars.<id>.under: {sheet: [8 strings, one char
per frame, '1' = draw the weapon under the shield]}. The order is the same for every sword/shield pair (they mount the same way).

  python3 tools/autorig/layerorder.py            # knight_m, knight_f (after wsheets.py of sword_basic and shield_wood_round)
"""
import json, os, sys, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
import wsheets as W
from wsheets import HERE, RAW

SW, SH = 'sword_basic', 'shield_wood_round'
# sheet -> raw job tag of the single passes (wsheets.py naming) and the render query
KN = {r: (f'k{r}', q) for r, q in list(W.KNJOBS.items()) + [W.PICK['kn']]}
H2 = {0: ('a', 0, 12), 1: ('w', 0, 16), 2: ('a', 1, 12), 3: ('a', 2, 12), 4: ('h', 0, 8), 5: ('h', 1, 8), 6: ('p', 0, 8)}
H2Q = dict(W.H2JOBS, p=W.PICK['h2'][1])
C = 256


def main():
    reg = W.items_reg(); out = {}; jobs = []
    for cid in ('knight_m', 'knight_f'):
        if cid == 'knight_m':
            sh = '&sh=' + urllib.parse.quote(json.dumps(reg[SH]['kn_shield'])) if reg[SH].get('kn_shield') else ''
            for r, (tag, q) in KN.items():
                for d in range(8): jobs.append(['node', os.path.join(HERE, 'knight/kn.js'), f'{W.KNQ}&dir={d}&{q}&wl={SW}+{SH}{sh}', f'{RAW}/{cid}@both_{tag}_{d}.png'])
        else:
            for j, q in H2Q.items():
                for d in range(8): jobs.append(['node', os.path.join(HERE, 'render.js'), f'?ch={cid}&dir={d}&{q}&wl={SW}+{SH}', f'{RAW}/{cid}@both_{j}_{d}.png'])
    t = time.time()
    with ThreadPoolExecutor(4) as ex: ok = all(ex.map(lambda c: W.run(c), jobs))
    print(f'rendered {len(jobs)} strips in {time.time() - t:.0f}s'); assert ok
    for cid in ('knight_m', 'knight_f'):
        U = {}
        for r in range(7):
            if cid == 'knight_m': tag, row, n = KN[r][0], 0, None
            else: tag, row, n = H2[r]
            rows = []
            for d in range(8):
                A = [np.asarray(Image.open(f'{RAW}/{cid}@{x}_{tag}_{d}.png').convert('RGBA')).astype(np.float32)[row * C:(row + 1) * C] for x in ('both', SW, SH)]
                nf = n or A[0].shape[1] // C; s = ''
                for f in range(nf):
                    b, w, h = (a[:, f * C:(f + 1) * C] for a in A)
                    m = (w[..., 3] > 200) & (h[..., 3] > 200)   # both opaque here: one hides the other
                    if m.sum() < 12: s += '0'; continue
                    dw = np.abs(b[m][:, :3] - w[m][:, :3]).sum(1); dh = np.abs(b[m][:, :3] - h[m][:, :3]).sum(1)
                    s += '1' if (dh < dw).mean() > 0.5 else '0'
                rows.append(s)
            if any('1' in x for x in rows): U[str(r)] = rows
            print(cid, r, ' '.join(rows))
        out[cid] = U
    json.dump(out, open(os.path.join(HERE, 'layerorder.json'), 'w'), indent=1); print('wrote tools/autorig/layerorder.json'); W.manifest()


if __name__ == '__main__':
    main()
