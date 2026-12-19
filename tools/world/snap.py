# Portal arrival points are moved onto open ground: the nearest cell with 0.75 m of room that is on the same walkable area as the portal it belongs to and outside every portal's ring.
#   python3 snap.py <rpg/world>     (gen.py runs it too)
import sys, json, numpy as np
from scipy import ndimage as ndi
from PIL import Image
def run(d):
    W = json.load(open(d + '/world.json')); cache = {}
    def grid(gx, gz):                      # 3x3 blocks of cells around a point -> blocked grid and its origin
        bi, bj = int(gx // 256), int(gz // 256); k = (bi, bj)
        if k not in cache:
            g = np.ones((1536, 1536), bool)
            for dj in range(3):
                for di in range(3):
                    key = '%d_%d' % (bi - 1 + di, bj - 1 + dj)
                    if key in W['blocks']: g[dj * 512:dj * 512 + 512, di * 512:di * 512 + 512] = (np.asarray(Image.open('%s/d_%s.png' % (d, key)))[..., 0] & 1) > 0
            cache[k] = (g, ndi.distance_transform_edt(~g), ndi.label(~g, structure=np.ones((3, 3)))[0])
        return cache[k] + ((bi - 1) * 256, (bj - 1) * 256)
    moved = 0; bad = []
    for p in W['portals']:
        x, z = p['to']; g, dt, lab, ox, oz = grid(x, z); j, i = int((z - oz) * 2), int((x - ox) * 2)
        # the area this arrival belongs to: that of the way back (a portal within 14 m), else the largest one near by
        back = [q for q in W['portals'] if abs(q['p'][0] - x) < 14 and abs(q['p'][1] - z) < 14]; want = 0
        for q in back:
            qj, qi = int((q['p'][1] - oz) * 2), int((q['p'][0] - ox) * 2); s = lab[qj - 6:qj + 7, qi - 6:qi + 7]
            if (s > 0).any(): want = int(np.bincount(s[s > 0]).argmax())
        jj, ii = np.mgrid[max(0, j - 60):j + 61, max(0, i - 60):i + 61]; ok = dt[jj, ii] >= 1.5
        if want: ok &= lab[jj, ii] == want
        for q in W['portals']: ok &= np.hypot((ii + 0.5) / 2 + ox - q['p'][0], (jj + 0.5) / 2 + oz - q['p'][1]) > q['r'] + 1.2
        if not ok.any(): bad.append(p['n']); continue
        dd = np.hypot(ii - i, jj - j); dd[~ok] = 1e9; a = np.unravel_index(dd.argmin(), dd.shape); nx, nz = round((ii[a] + 0.5) / 2 + ox, 1), round((jj[a] + 0.5) / 2 + oz, 1)
        if abs(nx - x) > 0.3 or abs(nz - z) > 0.3: moved += 1; p['to'] = [float(nx), float(nz)]
    for T in W['towns']:                     # where a traveller sent to the town appears: open ground by its centre
        if T.get('old'): continue
        x, z = T['p']; g, dt, lab, ox, oz = grid(x, z); j, i = int((z - oz) * 2), int((x - ox) * 2); jj, ii = np.mgrid[j - 40:j + 41, i - 40:i + 41]; big = np.bincount(lab[jj, ii].ravel())[1:].argmax() + 1
        dd = np.hypot(ii - i, jj - j + 6); dd[(dt[jj, ii] < 2.4) | (lab[jj, ii] != big)] = 1e9; a = np.unravel_index(dd.argmin(), dd.shape); T['a'] = [float(round((ii[a] + 0.5) / 2 + ox, 1)), float(round((jj[a] + 0.5) / 2 + oz, 1))]
    json.dump(W, open(d + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('arrivals moved %d of %d, no room for: %s' % (moved, len(W['portals']), bad))
if __name__ == '__main__': run(sys.argv[1])
