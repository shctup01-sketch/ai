# 시장 전체 좌표에서 정해지는 것들: 잡음(되풀이 없음), 발길과 수레길, 돌 자리. ground.py 가 구역마다 꺼내 쓴다.
#   python3 field.py <traffic.npz> <field.npz>
import sys, json, math, os
import numpy as np
from numba import njit, prange
from region import *
f32 = np.float32
@njit(cache=True)
def _h(ix, iz, s):
    h = (ix * 374761393 + iz * 668265263 + s * 974711) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) * 2246822519) & 0xffffffff; return ((h ^ (h >> 13)) & 0xffffff) / 16777216.0
@njit(parallel=True, cache=True)
def _fbm(x0, z0, nx, nz, px, sc, seed, octv, rough):
    out = np.zeros((nz, nx), np.float32)
    for j in prange(nz):
        z = z0 + (j + 0.5) * px; amp = 1.0; s = sc
        for o in range(octv):
            if s < px * 2: break
            v = z / s + 1000.0; iz = int(np.floor(v)); fz = v - iz; fz = fz * fz * fz * (fz * (fz * 6 - 15) + 10); last = -10**9; a = b = c = d = 0.0
            for i in range(nx):
                u = (x0 + (i + 0.5) * px) / s + 1000.0; ix = int(np.floor(u)); fx = u - ix
                if ix != last: sd = seed * 31 + o; a = _h(ix, iz, sd); b = _h(ix + 1, iz, sd); c = _h(ix, iz + 1, sd); d = _h(ix + 1, iz + 1, sd); last = ix
                fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); out[j, i] += amp * ((a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz)
            amp *= rough; s *= 0.5
    return out
@njit(cache=True)
def _pt(X, Z, sc, seed, octv, rough):
    out = np.zeros(len(X), np.float32)
    for k in range(len(X)):
        amp = 1.0; s = sc
        for o in range(octv):
            if s < 0.05: break
            u = X[k] / s + 1000.0; v = Z[k] / s + 1000.0; ix = int(np.floor(u)); iz = int(np.floor(v)); fx = u - ix; fz = v - iz; fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); fz = fz * fz * fz * (fz * (fz * 6 - 15) + 10); sd = seed * 31 + o
            a = _h(ix, iz, sd); b = _h(ix + 1, iz, sd); c = _h(ix, iz + 1, sd); d = _h(ix + 1, iz + 1, sd); out[k] += amp * ((a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz); amp *= rough; s *= 0.5
    return out
_LH = {}
def fbm(x0, z0, nx, nz, px, sc, seed, octv=4, rough=0.55):
    k = (octv, rough)
    if k not in _LH: _LH[k] = np.percentile(_fbm(0.0, 0.0, 1500, 1500, 0.17, 1.0 if octv < 6 else 1.0, 991, octv, rough) if octv == 1 else np.concatenate([_fbm(0.0, 0.0, 900, 900, 0.02 * 2 ** octv / 4, 0.02 * 2 ** octv * 1.01, q, octv, rough).ravel() for q in (991, 992)]), [0.5, 99.5])
    lo, hi = _LH[k]; o = _fbm(x0, z0, nx, nz, px, sc, seed, octv, rough); o -= f32(lo); o /= f32(hi - lo); return np.clip(o, 0, 1, o)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def rrect(x, z, g=0.0):                                   # 광장 테두리까지 거리 (안쪽이 음수), g: 바깥으로 넓힌 만큼
    x0, x1, z0, z1, r = PLZ; x0 -= g; x1 += g; z0 -= g; z1 += g; r += g
    ax, az = abs(x - (x0 + x1) / 2) - ((x1 - x0) / 2 - r), abs(z - (z0 + z1) / 2) - ((z1 - z0) / 2 - r); return np.hypot(np.maximum(ax, 0), np.maximum(az, 0)) + np.minimum(np.maximum(ax, az), 0) - r
def sizef(x, z):                                          # 돌 크기 m: 큰길은 판석, 구역마다 조금씩 다르고, 광장 밖 길은 잔돌
    q = np.where(x < 256, np.where(z < 252, 0.50, 0.46), np.where(z < 252, 0.57, 0.53)); ave = (np.abs(z - 252) < 12) | (np.abs(x - 256) < 15); s = np.where(ave, 0.86, q); R = np.hypot(x - CX, z - CZ); s = np.where(R < 31, 0.72 + 0.30 * np.clip((30 - R) / 18, 0, 1), s); return np.where(rrect(x, z) > 0.3, 0.37, s)
@njit(cache=True)
def _dart(px, pz, ps, n0, ox, oz, W, H, cell):
    gw, gh = int(W / cell) + 1, int(H / cell) + 1; head = -np.ones(gw * gh, np.int64); nxt = -np.ones(len(px), np.int64); keep = np.zeros(len(px), np.bool_)
    for k in range(len(px)):
        i, j = int((px[k] - ox) / cell), int((pz[k] - oz) / cell); good = True
        if i < 0 or j < 0 or i >= gw or j >= gh: continue
        if k >= n0:
            for a in range(max(0, i - 2), min(gw, i + 3)):
                for b in range(max(0, j - 2), min(gh, j + 3)):
                    q = head[b * gw + a]
                    while q >= 0:
                        r = min(ps[k], ps[q]) * 0.5 + max(ps[k], ps[q]) * 0.42
                        if (px[q] - px[k]) ** 2 + (pz[q] - pz[k]) ** 2 < r * r: good = False; break
                        q = nxt[q]
                    if not good: break
                if not good: break
        if good: keep[k] = True; nxt[k] = head[j * gw + i]; head[j * gw + i] = k
    return keep
def main():
    from PIL import Image, ImageDraw
    from scipy import ndimage
    TR = np.load(sys.argv[1]); rng = np.random.default_rng(2026); g1 = ndimage.gaussian_filter1d; W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'world', 'world.json')))
    def paths(k, l): o = np.concatenate([[0], np.cumsum(TR[l])]); a = TR[k]; return [a[o[i]:o[i + 1]] for i in range(len(o) - 1)]
    smooth = lambda P, s: np.stack([g1(P[:, 0], s, mode='nearest'), g1(P[:, 1], s, mode='nearest')], 1)
    def resample(P, st):
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        if s[-1] < st * 3: return None
        t = np.arange(0, s[-1], st); return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)
    def side(q): t = np.gradient(q, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-6)
    CL = ndimage.distance_transform_edt(TR['open05']).astype(f32) / 2; clear = lambda q: CL[np.clip((q[:, 1] * 2).astype(int), 0, 1023), np.clip((q[:, 0] * 2).astype(int), 0, 1023)]
    nx, nz = int((X1 - X0) * 5), int((Z1 - Z0) * 5); Tc = np.zeros((nz, nx), f32); keep = []
    for p in paths('walks', 'wl'):
        q = resample(smooth(p, 2.2), 0.2)
        if q is None: continue
        q = q + side(q) * (rng.normal(0, 1) * np.clip(g1(clear(q), 12) * 0.42, 0.25, 2.6) + g1(rng.normal(0, 1, len(q)), 14) * 2.2)[:, None]; keep.append(q)
        i, j = ((q[:, 0] - X0) * 5).astype(int), ((q[:, 1] - Z0) * 5).astype(int); v = (i >= 0) & (j >= 0) & (i < nx) & (j < nz); np.add.at(Tc, (j[v], i[v]), 1)
    T = ndimage.gaussian_filter(Tc, 1.6) * 0.6 + ndimage.gaussian_filter(Tc, 5) * 0.8; ref = T[int((206 - Z0) * 5):int((294 - Z0) * 5), int((58 - X0) * 5):int((126 - X0) * 5)]   # 시험 구역에서 정한 세기를 광장 전체에
    T = np.clip(np.log1p(T) / np.log1p(np.percentile(ref, 99.3)), 0, 1.12); print('walks', len(keep))
    # 발자국 자리
    st = []
    for k in rng.choice(len(keep), 950, replace=False):
        p = resample(keep[k], 0.74)
        if p is None: continue
        t = np.gradient(p, axis=0); L = rng.uniform(0.27, 0.32); dep = rng.uniform(0.43, 1); s = np.where(np.arange(len(p)) % 2, 1.0, -1.0); a = np.arctan2(t[:, 1], t[:, 0]) + s * 0.12 + rng.normal(0, 0.06, len(p)); st.append(np.stack([p[:, 0] - np.sin(a) * s * 0.11, p[:, 1] + np.cos(a) * s * 0.11, a, np.full(len(p), L), np.full(len(p), dep)], 1))
    st = np.concatenate(st); print('steps', len(st))
    # 수레
    C = paths('carts', 'cl'); cart, cw = [], []; bim = Image.new('L', (nx, nz), 0); bd = ImageDraw.Draw(bim)
    for i in rng.permutation(len(C))[:34]:
        q = resample(smooth(C[i], 5.5), 0.12)
        if q is None: continue
        q = q + side(q) * (rng.normal(0, 2.3) + g1(rng.normal(0, 1, len(q)), 40) * 3.2)[:, None]; bd.line([tuple(v) for v in (q - [X0, Z0]) * 5], fill=255, width=12); cart.append(q.astype(f32)); cw.append((rng.choice([0.22, 0.32, 0.45, 0.7, 1.05]), rng.integers(4, 8)))
    band = ndimage.gaussian_filter(np.asarray(bim, f32) / 255, 4.5)
    # 돌 자리: 손으로 줄 맞춰 놓은 테두리 돌(광장 가, 분수 둘레, 큰길 물길)을 먼저, 나머지는 흩뿌림
    L = []
    def ln(P, s): L.extend((x + rng.normal(0, 0.035), z + rng.normal(0, 0.035), s) for x, z in P)
    x0, x1, z0, z1, r = PLZ
    for d, sp in ((0.35, 0.74), (1.02, 0.66)):
        per = []; rr = r - d
        for ax, az, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)): per += [(ax + rr * math.cos(math.radians(a0 + q)), az + rr * math.sin(math.radians(a0 + q))) for q in np.linspace(0, 90, 60)]
        per.append(per[0]); ln(resample(np.array(per), sp), 0.62)
    for R, sp in ((5.75, 0.62), (6.45, 0.70), (12.9, 0.78), (13.55, 0.70), (30.4, 0.66)): ln([(CX + R * math.cos(a), CZ + R * math.sin(a)) for a in np.arange(0, 2 * math.pi, sp / R)], 0.60)
    ok = lambda x, z: math.hypot(x - CX, z - CZ) > 31.2
    for c in (-12.3, 12.3): ln([(x, 252 + c) for x in np.arange(x0 + 1.5, x1 - 1.5, 0.62) if ok(x, 252 + c) and abs(x - 256) > 15.8], 0.52)
    for c in (-15.3, 15.3): ln([(256 + c, z) for z in np.arange(z0 + 1.5, z1 - 1.5, 0.62) if ok(256 + c, z) and abs(z - 252) > 12.8], 0.52)
    L = np.array(L); L = L[(L[:, 0] > X0 - 4) & (L[:, 0] < X1 + 4) & (L[:, 1] > Z0 - 4) & (L[:, 1] < Z1 + 4)]; n = 11_000_000; ox, oz, WW, HH = X0 - 4, Z0 - 4, X1 - X0 + 8, Z1 - Z0 + 8
    x, z = rng.random(n) * WW + ox, rng.random(n) * HH + oz; s = sizef(x, z) * rng.uniform(0.72, 1.18, n); P = np.concatenate([L, np.stack([x, z, s], 1)]); k = _dart(P[:, 0], P[:, 1], P[:, 2], len(L), ox, oz, WW, HH, 0.6); P = P[k]; print('stones', len(P))
    # 가게와 자판대 앞
    J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'world', 'props.json'))); PN = list(J['props']); D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'world', ''); sh, old = [], []
    for i in range(2):
        for j in range(2):
            v = np.frombuffer(open(f'{D}o_{48 + i}_{48 + j}.bin', 'rb').read(), '<i2').reshape(-1, 3)
            for a, b, c in v.tolist(): old.append((PN[a], b / 16 + i * 256, c / 16 + j * 256))
    for nm, x, z in old:
        if nm.startswith(('zz_mk_stall', 'zz_mk_crates', 'zz_mk_cart', 'zz_mk_tent')):
            dx = 2.0 if x < 82 else -2.0 if x > 430 else 0; dz = 2.0 if z < 78 else 0; sh.append((x + dx, z + dz, rng.uniform(3.0, 3.9), 1.0))
    for x, z in TR['lots']:
        if rng.random() < 0.7: sh.append((x + rng.normal(0.3, 0.5), z + rng.uniform(1.0, 2.0), rng.uniform(1.5, 2.7), rng.uniform(0.35, 0.8)))
    lam = [(x, z) for nm, x, z in old if nm.startswith(('zz_mk_lamp', 'zz_mk_planter', 'zz_mk_banner', 'zz_mk_board', 'zz_mk_bench'))]
    np.savez(sys.argv[2], T=T.astype(f32), band=band.astype(f32), steps=st.astype(f32), cart=np.concatenate(cart), cl=[len(c) for c in cart], cw=np.array(cw, f32), pts=P, shops=np.array(sh, f32), feet=np.array(lam, f32))
if __name__ == '__main__': main()
