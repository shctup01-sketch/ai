# A region of the world on a 1 m raster in the map frame (the continent, or one dungeon floor), with the things standing on it.
# Shared by the continent and dungeon builders: placing props, walls, natural scatter.
import os, json, math, numpy as np
from scipy import ndimage as ndi
from themes import THEMES
from wcore import fbm, ridged, vn, sstep

HERE = os.path.dirname(os.path.abspath(__file__))
PJ = json.load(open(os.path.join(HERE, '../../rpg/world/props.json')))['props']
NAMES = list(PJ); PID = {n: i for i, n in enumerate(NAMES)}; BASE = {}
for n in NAMES: BASE.setdefault(PJ[n]['b'], []).append(n)
def prad(name):
    p = PJ[name]
    if p.get('rad'): return p['rad']
    if p.get('poly'): return max(max(abs(q[0]), abs(q[1])) for q in p['poly']) * 0.8
    return 0.0
RAD = np.array([prad(n) for n in NAMES], np.float32)
SEG = 5.6          # one wall piece, metres
def hsh(*a):
    n = 2166136261
    for v in a: n = ((n ^ (int(v) & 0xffffffff)) * 16777619) & 0xffffffff
    n ^= n >> 15; n = (n * 2246822519) & 0xffffffff; n ^= n >> 13
    return (n & 0xffffff) / 16777216.0

class Reg:
    def __init__(s, ox, oz, W, H, zones, **arr):
        s.ox, s.oz, s.W, s.H, s.Z = ox, oz, W, H, zones; s.__dict__.update(arr)
        s.occ = np.zeros((H, W), bool); s.pave = np.zeros((H, W), np.uint8); s.O = []; s.OA = []; s.BX = []; s.rng = np.random.default_rng(abs(int(ox * 7 + oz * 13 + 5))); s.portals = []; s.towns = []; s.npcs = []
        s.blk = s.ridge | s.wood | (s.wat > 0)
    # ---- placing single props (map-frame metres, global coordinates)
    def ok(s, X, Z, r=1.0, water=False):
        i, j = int(X - s.ox), int(Z - s.oz); r = int(math.ceil(r))
        if i - r < 0 or j - r < 0 or i + r >= s.W or j + r >= s.H: return False
        if s.occ[j - r:j + r + 1, i - r:i + r + 1].any(): return False
        return water or not s.blk[j - r:j + r + 1, i - r:i + r + 1].any()
    def mark(s, X, Z, r):
        i, j = int(X - s.ox), int(Z - s.oz); r = int(math.ceil(r)); s.occ[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1] = True
    def put(s, base, X, Z, v=None, force=False, r=None, water=False, pad=0.6):
        names = BASE[base]; name = names[int((s.rng.random() if v is None else v % len(names) / len(names) + 1e-6) * len(names)) % len(names)]; rr = prad(name) if r is None else r
        if not force and not s.ok(X, Z, rr + pad, water): return False
        s.O.append((PID[name], X, Z)); s.mark(X, Z, rr); return True
    def area(s, x0, z0, x1, z1, code=None, occ=True):
        a, b, c, d = int(x0 - s.ox), int(z0 - s.oz), int(x1 - s.ox), int(z1 - s.oz)
        if code is not None: s.pave[b:d, a:c] = code
        if occ: s.occ[b:d, a:c] = True
    def disc(s, X, Z, r, code=None, occ=False, rough=0.25):
        a, b = int(X - s.ox - r - 2), int(Z - s.oz - r - 2); n = int(2 * r + 5); zz, xx = np.mgrid[b:b + n, a:a + n]
        m = np.hypot(xx + 0.5 + s.ox - X, zz + 0.5 + s.oz - Z) < r * (1 - rough + 2 * rough * fbm((xx + s.ox) / (r * 0.5 + 3), (zz + s.oz) / (r * 0.5 + 3), 3, 7)); m &= ~s.blk[b:b + n, a:a + n]
        if code is not None: s.pave[b:b + n, a:a + n][m] = code
        if occ: s.occ[b:b + n, a:a + n] |= m
    def clearing(s, X, Z, r):
        """open ground: no ridge / forest here (used under camps, ruins, entrances)"""
        a, b = int(X - s.ox - r), int(Z - s.oz - r); n = int(2 * r) + 1; zz, xx = np.mgrid[b:b + n, a:a + n]; m = np.hypot(xx + s.ox - X, zz + s.oz - Z) < r
        m &= s.wat[b:b + n, a:a + n] == 0
        for k in ('ridge', 'wood', 'blk'): getattr(s, k)[b:b + n, a:a + n][m] = False
    def scatter(s, bases, X, Z, r, n, pad=0.8, tries=12, water=False, v=None):
        k = 0
        for q in range(n * tries):
            if k >= n: break
            a = s.rng.random() * 6.283; d = math.sqrt(s.rng.random()) * r; b = bases[int(s.rng.random() * len(bases))] if isinstance(bases, (list, tuple)) else bases
            if s.put(b, X + math.cos(a) * d, Z + math.sin(a) * d, pad=pad, water=water, v=v): k += 1
        return k
    def near(s, X, Z, r=60, need=3.0, road=8, tries=400):
        """a free walkable spot near a point, off the road"""
        for q in range(tries):
            a = s.rng.random() * 6.283; d = (0.25 + 0.75 * s.rng.random()) * r * min(1, 0.4 + q / 150); x, z = X + math.cos(a) * d, Z + math.sin(a) * d; i, j = int(x - s.ox), int(z - s.oz)
            if 0 <= i < s.W and 0 <= j < s.H and s.ok(x, z, need) and s.road_d[j, i] > road + need: return x, z
        return None
    # ---- walls: pieces 5.6 m long on the map's axes
    def wall(s, kind, x0, z0, x1, z1, skip=0.0, v=None):
        if abs(x1 - x0) >= abs(z1 - z0):
            n = max(1, round(abs(x1 - x0) / SEG)); e = 1 if x1 > x0 else -1
            for i in range(n):
                if s.rng.random() >= skip: s.put(kind + '_x', x0 + e * (i + 0.5) * SEG, z0, force=True, v=v)
        else:
            n = max(1, round(abs(z1 - z0) / SEG)); e = 1 if z1 > z0 else -1
            for i in range(n):
                if s.rng.random() >= skip: s.put(kind + '_z', x0, z0 + e * (i + 0.5) * SEG, force=True, v=v)
    def ring(s, cx, cz, hx, hz, wall, tower=None, gate=None, sides='', skip=0.0, gap=1):
        """a walled rectangle; sides: letters of the sides that get a gate (N E S W). Returns the true half sizes."""
        nx = max(3, int(round(2 * hx / SEG)) | 1); nz = max(3, int(round(2 * hz / SEG)) | 1); hx = nx * SEG / 2; hz = nz * SEG / 2
        for side, z in (('N', cz - hz), ('S', cz + hz)):
            for i in range(nx):
                x = cx - hx + (i + 0.5) * SEG
                if side in sides and abs(i - nx // 2) <= gap:
                    if i == nx // 2 and gate: s.put(gate + '_x', x, z, force=True); s.gatebox(x, z, 1)
                    continue
                if s.rng.random() >= skip: s.put(wall + '_x', x, z, force=True)
        for side, x in (('W', cx - hx), ('E', cx + hx)):
            for i in range(nz):
                z = cz - hz + (i + 0.5) * SEG
                if side in sides and abs(i - nz // 2) <= gap:
                    if i == nz // 2 and gate: s.put(gate + '_z', x, z, force=True); s.gatebox(x, z, 0)
                    continue
                if s.rng.random() >= skip: s.put(wall + '_z', x, z, force=True)
        if tower:
            for ex in (-1, 1):
                for ez in (-1, 1):
                    if s.rng.random() >= skip * 0.6: s.put(tower, cx + ex * (hx - 2.7), cz + ez * (hz - 2.7), force=True)   # inside the corner: the open-legged tower must not straddle the wall
        return hx, hz
    def gatebox(s, x, z, alongx):
        for e in (-1, 1):
            c = (x + e * 6.16, z) if alongx else (x, z + e * 6.16); s.BX.append([[c[0] - 2.3, c[1] - 2.3], [c[0] + 2.3, c[1] - 2.3], [c[0] + 2.3, c[1] + 2.3], [c[0] - 2.3, c[1] + 2.3]])
    # ---- natural scatter over the whole region
    def cand(s, cell, seed):
        nx, nz = int(s.W / cell), int(s.H / cell); r = np.random.default_rng(abs(seed + int(s.ox) * 3 + int(s.oz))); jx = r.random((nz, nx), np.float32); jz = r.random((nz, nx), np.float32)
        I, J = np.meshgrid(np.arange(nx, dtype=np.float32), np.arange(nz, dtype=np.float32))
        return ((I + 0.12 + 0.76 * jx) * cell).ravel(), ((J + 0.12 + 0.76 * jz) * cell).ravel(), r.random(nz * nx, np.float32), r.random(nz * nx, np.float32)
    def add(s, pid, X, Z):
        if len(pid): s.OA.append((np.asarray(pid, np.int32), np.asarray(X, np.float32) + s.ox, np.asarray(Z, np.float32) + s.oz))
    def choose(s, lst, u, v):
        """weighted pick of a base name per candidate, then a variant"""
        w = np.array([x[1] for x in lst], np.float64); cw = np.cumsum(w) / w.sum(); k = np.searchsorted(cw, u.astype(np.float64)).clip(0, len(lst) - 1); out = np.zeros(len(u), np.int32)
        for q, (b, _) in enumerate(lst):
            m = k == q
            if m.any(): ids = np.array([PID[n] for n in BASE[b]], np.int32); out[m] = ids[(v[m] * len(ids)).astype(int) % len(ids)]
        return out
    def behind_map(s):
        b = np.where(s.blk, np.float32(30), np.float32(0))
        for k in range(22): b[1:, 1:] = np.minimum(b[1:, 1:], b[:-1, :-1] + 1.4142)
        return b
    def nature(s, dense=1.0, rocks=True):
        zth = [z['theme'] for z in s.Z]; used = sorted(set(zth[i] for i in np.unique(s.sid))); tix = np.array([used.index(t) if t in used else 0 for t in zth], np.int16)
        par = lambda k, d=0: np.array([THEMES[t].get(k, d) or 0 for t in used], np.float32)
        behind = s.behind_map(); walk_d = ndi.distance_transform_edt(s.blk).astype(np.float32); land_d = ndi.distance_transform_edt(~s.blk).astype(np.float32)
        def base(cell, seed):
            X, Z, u, v = s.cand(cell, seed); i = X.astype(np.int32); j = Z.astype(np.int32); return X, Z, u, v, i, j, tix[s.sid[j, i]]
        def emit(X, Z, m, th, kind, u, v):
            for q, t in enumerate(used):
                lst = kind(THEMES[t]) if callable(kind) else kind; mm = m & (th == q)
                if lst and mm.any(): s.add(s.choose(lst, u[mm], v[mm]), X[mm], Z[mm])
        rk = lambda cls, key='rk': (lambda T: [('%s_%s' % (cls, T.get(key) or T['rk']), 1)] if ('%s_%s' % (cls, T.get(key) or T['rk'])) in BASE else [('%s_%s' % (cls, T['rk']), 1)])
        # rock of the ridges: low stones at the foot, outcrops, then crags and cliffs deeper in; nothing tall where it would hide the ground behind it
        if rocks:
            X, Z, u, v, i, j, th = base(4.0, 1); wd = walk_d[j, i]; m = s.ridge[j, i] & ~s.occ[j, i] & (wd < 3.6)
            emit(X, Z, m & (u < 0.38), th, rk('stone'), u / 0.38, v); emit(X, Z, m & (u >= 0.38) & (u < 0.7), th, rk('boulder'), (u - 0.38) / 0.32, v); emit(X, Z, m & (u >= 0.7) & (u < 0.85), th, lambda T: T['bush'], (u - 0.7) / 0.15, v)
            X, Z, u, v, i, j, th = base(6.5, 2); wd = walk_d[j, i]; m = s.ridge[j, i] & ~s.occ[j, i] & (wd > 3.4) & (wd < 34) & (behind[j, i] > 3.6) & (u < 0.5); emit(X, Z, m, th, rk('outcrop'), u * 2, v)
            X, Z, u, v, i, j, th = base(9.0, 3); wd = walk_d[j, i]; m = s.ridge[j, i] & ~s.occ[j, i] & (wd > 7) & (wd < 34) & (u < 0.62); tall = behind[j, i] > 12
            emit(X, Z, m & tall, th, rk('crag', 'crag'), u / 0.62, v); emit(X, Z, m & ~tall & (behind[j, i] > 3.6), th, rk('outcrop'), u / 0.62, v)
            X, Z, u, v, i, j, th = base(15.0, 4); wd = walk_d[j, i]; m = s.ridge[j, i] & ~s.occ[j, i] & (wd > 11) & (wd < 34) & (behind[j, i] > 13) & (u < 0.5)
            emit(X, Z, m, th, lambda T: [('mesa', 1)] if T.get('mesa') else rk('cliff', 'crag')(T), u * 2, v)
            X, Z, u, v, i, j, th = base(4.5, 5); wd = walk_d[j, i]; m = s.ridge[j, i] & ~s.occ[j, i] & (wd > 2) & (wd < 34) & (u < 0.2) & (par('wg')[th] + par('tsp')[th] * 0 > -1)
            emit(X, Z, m, th, lambda T: T['ftrees'], u / 0.2, v)
        # belts of forest between fields: bushes at the edge, then trunk after trunk
        X, Z, u, v, i, j, th = base(2.7, 6); wd = walk_d[j, i]; m = s.wood[j, i] & ~s.occ[j, i]
        emit(X, Z, m & (wd < 2.2) & (u < 0.5), th, lambda T: T['bush'], u * 2, v); emit(X, Z, m & (wd >= 2.2) & (u < 0.82), th, lambda T: T['ftrees'], u / 0.82, v)
        # the fields themselves
        fx = lambda X, Z: (X + s.ox, Z + s.oz)
        X, Z, u, v, i, j, th = base(3.2, 7); gx, gz = fx(X, Z); gn = fbm(gx / 46, gz / 46, 3, 201); tsp = par('tsp')[th]; gr = par('grove')[th]; G = (1 - gr) + gr * 3.4 * sstep(0.5, 0.66, gn)
        pool = s.pool[j, i] > 150; free = ~s.blk[j, i] & ~s.occ[j, i] & (s.road_d[j, i] > 5) & (s.pave[j, i] == 0) & (land_d[j, i] > 1.2)
        m = free & (tsp > 0) & (u < (3.2 / np.maximum(tsp, 1)) ** 2 * G * dense) & (~pool | (par('swamp')[th] > 0) & (v < 0.5))
        emit(X, Z, m & (gn > 0.56), th, lambda T: T.get('gtrees') or T['trees'], (u * 977) % 1, v); emit(X, Z, m & (gn <= 0.56), th, lambda T: T['trees'], (u * 977) % 1, v)
        st = free & ~m & ~pool & (u > 1 - par('stump')[th] * G * 0.5); emit(X, Z, st & (v < 0.6), th, lambda T: [('stump_burnt' if T['rk'] in ('volc', 'lava') else 'stump', 1)], u, (v * 31) % 1); emit(X, Z, st & (v >= 0.6), th, lambda T: [(T['logs'], 1)] if T.get('logs') else None, u, (v * 31) % 1)
        X, Z, u, v, i, j, th = base(3.0, 8); free = ~s.blk[j, i] & ~s.occ[j, i] & (s.road_d[j, i] > 4) & (s.pave[j, i] == 0) & (s.pool[j, i] < 150); bsp = par('bsp', 24)[th]
        emit(X, Z, free & (u < (3.0 / bsp) ** 2 * dense), th, lambda T: T['bush'], (u * 613) % 1, v)
        # rock in the fields does not lie about singly: it breaks the surface in stony patches, the big ones shedding smaller ones and gravel around them, with grass grown up against their feet
        X, Z, u, v, i, j, th = base(4.0, 9); gx, gz = fx(X, Z); rn = fbm(gx / 38, gz / 38, 3, 207); free = ~s.blk[j, i] & ~s.occ[j, i] & (s.pave[j, i] == 0) & (land_d[j, i] > 2.5); rsp = par('rsp', 38)[th]
        m = free & (u < (4.0 / rsp) ** 2 * dense * (0.22 + 3.0 * sstep(0.5, 0.68, rn))); w = (u * 733) % 1; rd = s.road_d[j, i]
        ms = m & (w < 0.5) & (rd > 3.5); mb = m & (w >= 0.5) & (w < 0.8) & (rd > 6); mo = m & (w >= 0.8) & (w < 0.97) & (rd > 11) & (land_d[j, i] > 6); mc = m & (w >= 0.97) & (rd > 26) & (land_d[j, i] > 12)
        emit(X, Z, ms, th, rk('stone'), w * 2, v); emit(X, Z, mb, th, rk('boulder'), (w - 0.5) / 0.3, v); emit(X, Z, mo, th, rk('outcrop'), (w - 0.8) / 0.17, v); emit(X, Z, mc, th, rk('crag', 'crag'), (w - 0.97) / 0.03, v)
        sr = np.random.default_rng(abs(int(s.ox * 3 + s.oz * 5 + 77))); stamp = [np.zeros((s.H, s.W), bool) for q in range(3)]
        def sat(mm, n, p, d0, d1, kind, mark=None, road=2.6):
            X0, Z0 = X[mm], Z[mm]
            for q in range(n):
                k = len(X0); a = sr.random(k) * 6.283; d = d0 + (d1 - d0) * sr.random(k) ** 1.6; x2 = X0 + np.cos(a) * d; z2 = Z0 + np.sin(a) * d; i2 = x2.astype(np.int32); j2 = z2.astype(np.int32)
                ok = (sr.random(k) < p) & (i2 >= 1) & (j2 >= 1) & (i2 < s.W - 1) & (j2 < s.H - 1); i2 = i2.clip(0, s.W - 1); j2 = j2.clip(0, s.H - 1); ok &= ~s.blk[j2, i2] & ~s.occ[j2, i2] & (s.pave[j2, i2] == 0) & (s.road_d[j2, i2] > road)
                emit(x2, z2, ok, tix[s.sid[j2, i2]], kind, sr.random(k), sr.random(k))
                if mark is not None: stamp[mark][j2[ok], i2[ok]] = True
        peb = rk('pebbles'); grass = lambda T: [d_ for d_ in T['deco'] if d_[0].startswith(('tuft', 'tall', 'fern'))] or None
        for mm, q in ((ms, 0), (mb, 1), (mo, 2), (mc, 2)): stamp[q][j[mm], i[mm]] = True
        sat(ms, 3, 0.75, 0.5, 2.0, peb); sat(ms, 2, 0.7, 0.4, 1.1, grass)
        sat(mb, 2, 0.6, 1.6, 3.6, rk('stone'), 0, 3.5); sat(mb, 5, 0.8, 1.2, 4.5, peb); sat(mb, 4, 0.75, 1.2, 2.2, grass)
        sat(mo | mc, 1, 0.6, 3.2, 5.5, rk('boulder'), 1, 6); sat(mo | mc, 3, 0.7, 2.8, 6.5, rk('stone'), 0, 3.5); sat(mo | mc, 8, 0.8, 2.4, 8.0, peb); sat(mo | mc, 7, 0.75, 2.4, 4.2, grass)
        s.scree = np.maximum.reduce([np.clip(1 - ndi.distance_transform_edt(~stamp[q]) / R_, 0, 1) if stamp[q].any() else np.zeros((s.H, s.W)) for q, R_ in ((0, 3.4), (1, 5.6), (2, 9.5))]).astype(np.float32)
        # gravel fallen from the ridges onto the open ground at their foot
        X, Z, u, v, i, j, th = base(1.7, 11); m = ~s.blk[j, i] & ~s.occ[j, i] & (s.pave[j, i] == 0) & (s.road_d[j, i] > 2.4) & ndi.binary_dilation(s.ridge, iterations=3)[j, i] & (u < 0.3) & rocks; emit(X, Z, m, th, peb, u / 0.3, v)
        # small things on the ground
        X, Z, u, v, i, j, th = base(1.5, 10); gx, gz = fx(X, Z); pn = fbm(gx / 17, gz / 17, 2, 203); free = ~s.blk[j, i] & ~s.occ[j, i] & (s.pave[j, i] == 0); dp = par('dp', 0.5)[th] * (1.5 / par('dsp', 2.8)[th]) ** 2 * (0.35 + 1.3 * pn) * dense
        pool = s.pool[j, i] > 150; m = free & ~pool & (s.road_d[j, i] > 2.4) & (u < dp); emit(X, Z, m, th, lambda T: T['deco'], (u * 419) % 1, v)
        m = s.ridge[j, i] & ~s.occ[j, i] & (walk_d[j, i] < 5) & (u < dp * 0.6) & rocks; emit(X, Z, m, th, lambda T: T['deco'], (u * 419) % 1, v)
        m = s.wood[j, i] & (u < 0.12); emit(X, Z, m, th, lambda T: T['deco'], (u * 419) % 1, v)
        m = free & pool & (u < 0.22) & (s.road_d[j, i] > 3); emit(X, Z, m, th, lambda T: [(T['reeds'], 1)] if T.get('reeds') else None, u, v)
        m = free & (s.wsd[j, i] > 0) & (s.wsd[j, i] < 2.6) & (u < 0.45) & (s.road_d[j, i] > 4); emit(X, Z, m, th, lambda T: [(T['reeds'], 1)] if T.get('reeds') else None, u, v)
        m = (s.wat[j, i] == 2) & (s.wsd[j, i] > -7) & (s.wsd[j, i] < -1.2) & (u < 0.035) & (par('wtype', 2)[th] != 6) & (par('wsand')[th] < 0.5); s.add(s.choose([('lily', 1)], u[m], v[m]), X[m], Z[m])
    def objects(s):
        A = [np.array([o[0] for o in s.O], np.int32), np.array([o[1] for o in s.O], np.float32), np.array([o[2] for o in s.O], np.float32)] if s.O else [np.zeros(0, np.int32), np.zeros(0, np.float32), np.zeros(0, np.float32)]
        return [np.concatenate([A[k]] + [o[k] for o in s.OA]) for k in range(3)]
