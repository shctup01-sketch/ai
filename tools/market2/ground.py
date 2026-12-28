# 시험 자리의 바닥: 되풀이 없는 돌길을 한 장으로 만들고, traffic.py 가 셈한 발길과 수레길을 따라 닳게 한다.
#   python3 ground.py <traffic.npz> <out dir>
# 나오는 것: height.npy (m), albedo.png, rough.png, normal.png (2 cm/점, 위가 북쪽), ground.json
# 돌 높이와 흙 높이를 따로 두고 높은 쪽이 보이게 한다: 많이 밟힌 곳은 돌이 가라앉고 흙이 올라와 저절로 파묻힌다.
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from region import *
TR = np.load(sys.argv[1]); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(2026)
pts = None
W, H = int(round((X1 - X0) / PX)), int(round((Z1 - Z0) / PX)); f32 = np.float32
xs = (np.arange(W, dtype=f32) + 0.5) * PX + X0; zs = (np.arange(H, dtype=f32) + 0.5) * PX + Z0
def G(a, s): return ndimage.gaussian_filter(a, s / PX, mode='nearest', truncate=3)
def noise(sc, seed, oct=4, rough=0.55):                 # 부드러운 잡음 0..1 (sc: 가장 큰 무늬 m)
    out = np.zeros((H, W), f32); amp = 1; r = np.random.default_rng(seed)
    for o in range(oct):
        s = sc / 2 ** o
        if s < PX * 2: break
        g = ndimage.zoom(r.random((int((Z1 - Z0) / s) + 4, int((X1 - X0) / s) + 4)).astype(f32), 1); k = min(8, max(1, int(s / PX / 6)))
        zz = ((np.arange(H // k + 2) * k * PX) / s + 1).astype(f32); xx_ = ((np.arange(W // k + 2) * k * PX) / s + 1).astype(f32)
        def ax(t, n): i = np.clip(np.floor(t).astype(int), 0, n - 2); f = t - i; f = f * f * f * (f * (f * 6 - 15) + 10); return i, f.astype(f32)
        i, f = ax(xx_, g.shape[1]); t = g[:, i] * (1 - f) + g[:, i + 1] * f; j, f = ax(zz, g.shape[0]); u = t[j] * (1 - f[:, None]) + t[j + 1] * f[:, None]
        if k > 1: u = np.asarray(Image.fromarray(u, 'F').resize((u.shape[1] * k, u.shape[0] * k), Image.BICUBIC))
        out += amp * u[:H, :W]; amp *= rough
    lo, hi = np.percentile(out[::8, ::8], [0.5, 99.5]); out -= lo; out /= hi - lo; return np.clip(out, 0, 1, out)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
xs = xs.astype(f32); zs = zs.astype(f32); XX = np.broadcast_to(xs[None, :], (H, W)); ZZ = np.broadcast_to(zs[:, None], (H, W))
n_big, n_mid, n_sm, n_fine = noise(14, 1), noise(4.5, 2), noise(1.3, 3), noise(0.22, 4, 3, 0.7)
# ------------------------------------------------------------------ 발길
def paths(k, l): o = np.concatenate([[0], np.cumsum(TR[l])]); a = TR[k]; return [a[o[i]:o[i + 1]] for i in range(len(o) - 1)]
def smooth(P, s): return np.stack([ndimage.gaussian_filter1d(P[:, 0], s, mode='nearest'), ndimage.gaussian_filter1d(P[:, 1], s, mode='nearest')], 1)
def resample(P, st):
    d = np.hypot(*np.diff(P, axis=0).T); s = np.concatenate([[0], np.cumsum(d)]); 
    if s[-1] < st * 2: return None
    t = np.arange(0, s[-1], st); return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)
inside = lambda P, m=2: ((P[:, 0] > X0 - m) & (P[:, 0] < X1 + m) & (P[:, 1] > Z0 - m) & (P[:, 1] < Z1 + m))
walks = [p for p in paths('walks', 'wl') if inside(p).sum() > 5]; print('walks here', len(walks))
CL = ndimage.distance_transform_edt(TR['open05']).astype(f32) / 2      # 트인 정도 m: 넓은 길에서는 넓게 흩어져 걷는다
def clear(q): return CL[np.clip((q[:, 1] * 2).astype(int), 0, 1023), np.clip((q[:, 0] * 2).astype(int), 0, 1023)]
Tc = np.zeros((int((Z1 - Z0) * 5), int((X1 - X0) * 5)), f32); keep = []
for p in walks:
    q = resample(smooth(p, 2.2), 0.2)
    if q is None: continue
    off = rng.normal(0, 1) * np.clip(ndimage.gaussian_filter1d(clear(q), 12) * 0.42, 0.25, 2.6); t = np.gradient(q, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6
    wob = ndimage.gaussian_filter1d(rng.normal(0, 1, len(q)), 14) * 2.2; q = q + n * (off + wob)[:, None]; keep.append(q)
    i, j = ((q[:, 0] - X0) * 5).astype(int), ((q[:, 1] - Z0) * 5).astype(int); v = (i >= 0) & (j >= 0) & (i < Tc.shape[1]) & (j < Tc.shape[0]); np.add.at(Tc, (j[v], i[v]), 1)
T = ndimage.zoom((ndimage.gaussian_filter(Tc, 1.6) * 0.6 + ndimage.gaussian_filter(Tc, 5) * 0.8), 5 / (1 / PX) and (H / Tc.shape[0], W / Tc.shape[1]), order=1).astype(f32)[:H, :W]
T = np.clip(np.log1p(T) / np.log1p(np.percentile(T, 99.3)), 0, 1)
# ------------------------------------------------------------------ 수레바퀴 자국 (바퀴 사이 1.36 m)
rutI = Image.new('F', (W, H), 0); band = Image.new('L', (W // 4, H // 4), 0); bd = ImageDraw.Draw(band)
CP = [p for p in paths('carts', 'cl') if inside(p).sum() > 4]; pick = rng.permutation(len(CP))[:15]
for k, p in enumerate([CP[i] for i in pick]):
    if inside(p).sum() < 5: continue
    q = resample(smooth(p, 5.5), 0.12); t = np.gradient(q, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6
    wob = ndimage.gaussian_filter1d(rng.normal(0, 1, len(q)), 40) * 3.2; q = q + n * (rng.normal(0, 1.0) + wob)[:, None]
    bd.line([tuple(v) for v in ((q - [X0, Z0]) / PX / 4)], fill=255, width=int(2.4 / PX / 4))
    im = Image.new('F', (W, H), 0); d = ImageDraw.Draw(im); wgt = rng.choice([0.5, 0.9, 1.7, 2.3])
    for s in (-0.68, 0.68): d.line([tuple(v) for v in ((q + n * s - [X0, Z0]) / PX)], fill=float(wgt), width=int(rng.integers(4, 6)))
    fade = np.clip(0.45 + 0.9 * noise(7, 100 + k, 2), 0, 1); rutI = Image.fromarray(np.asarray(rutI) + np.asarray(im) * fade, 'F')
rut = np.asarray(rutI, f32); rut = np.clip(G(rut, 0.025) / 1.8, 0, 1); band = np.asarray(band.resize((W, H), Image.BILINEAR), f32) / 255; band = G(band, 0.9)
rut_wide = np.clip(G(rut, 0.09) * 1.6, 0, 1)
# ------------------------------------------------------------------ 발자국 (무른 흙에만 남는다)
soleI = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(soleI)
for q in [keep[i] for i in rng.choice(len(keep), min(len(keep), 230), replace=False)]:
    p = resample(q, 0.74); 
    if p is None: continue
    t = np.gradient(p, axis=0); L = rng.uniform(0.27, 0.32); dep = int(rng.integers(110, 256)); s = 1
    for (x, z), (tx, tz) in zip(p, t):
        s = -s
        if not (X0 < x < X1 and Z0 < z < Z1): continue
        a = math.atan2(tz, tx) + s * 0.12 + rng.normal(0, 0.06); c, sn = math.cos(a), math.sin(a); x += -sn * s * 0.11; z += c * s * 0.11
        for u, v, ru, rv in ((0.06, 0, 0.36, 0.17), (-0.36, 0, 0.13, 0.13)):
            pts = [((x + (u * L + math.cos(b) * ru * L) * c - math.sin(b) * rv * L * sn - X0) / PX, (z + (u * L + math.cos(b) * ru * L) * sn + math.sin(b) * rv * L * c - Z0) / PX) for b in np.arange(0, 6.28, 0.7)]
            sd.polygon(pts, fill=dep)
sole = np.asarray(soleI, f32) / 255
# ------------------------------------------------------------------ 돌: 자리마다 크기가 다른 보로노이 돌길
ave = ss(12.8, 11.2, np.abs(ZZ - 252 + (n_mid - 0.5) * 1.6))                              # 동서 큰길: 큰 판석
street = ss(71.2, 68.8, XX + (n_mid - 0.5) * 2.4)                                        # 가장자리 밖 길: 잔돌
def sizef(x, z):                                          # 이웃 돌 사이 거리 m
    s = np.full(len(x), 0.50); s = np.where(np.abs(z - 252) < 12, 0.86, s); s = np.where(x < 70, 0.36, s); s = np.where((np.abs(np.abs(z - 252) - 12.3) < 0.35) & (x > 71), 0.46, s); return s
pts = []; cell = 0.6; grid = {}
cand = rng.random((420000, 2)) * [X1 - X0 + 2, Z1 - Z0 + 2] + [X0 - 1, Z0 - 1]; sz = sizef(cand[:, 0], cand[:, 1]) * rng.uniform(0.72, 1.18, len(cand))
for (x, z), s in zip(cand.tolist(), sz.tolist()):         # 푸아송 뿌리기
    i, j = int(x // cell), int(z // cell); good = True
    for a in range(i - 2, i + 3):
        for b in range(j - 2, j + 3):
            for (px, pz, ps) in grid.get((a, b), ()):
                if (px - x) ** 2 + (pz - z) ** 2 < (min(s, ps) * 0.5 + max(s, ps) * 0.42) ** 2: good = False; break
            if not good: break
        if not good: break
    if good: grid.setdefault((i, j), []).append((x, z, s)); pts.append((x, z, s))
pts = np.array(pts); print('stones', len(pts))
wx = (noise(0.8, 21, 3) - 0.5) * 0.10; wz = (noise(0.8, 22, 3) - 0.5) * 0.10                # 돌 둘레를 조금 우툴두툴하게
edge = np.empty((H, W), f32); sid = np.empty((H, W), np.int32); u = np.empty((H, W, 2), f32); tree = cKDTree(pts[:, :2])
for y0 in range(0, H, 400):
    sl = slice(y0, min(H, y0 + 400)); Q = np.stack([(XX[sl] + wx[sl]).ravel(), (ZZ[sl] + wz[sl]).ravel()], 1); dd, ii = tree.query(Q, k=3, workers=-1); P1 = pts[ii[:, 0], :2]; e = np.full(len(Q), 9.0)
    for k in (1, 2): e = np.minimum(e, (dd[:, k] ** 2 - dd[:, 0] ** 2) / (2 * np.linalg.norm(pts[ii[:, k], :2] - P1, axis=1)))
    edge[sl] = e.reshape(-1, W); sid[sl] = ii[:, 0].reshape(-1, W); u[sl] = (Q - P1).reshape(-1, W, 2)
size = pts[sid, 2].astype(f32); del wx, wz, Q, dd, ii, P1, e
NS = len(pts); st = rng.normal(0, 1, (NS, 6)).astype(f32); pts = pts.astype(f32); pj, pi = np.clip(((pts[:, 1] - Z0) / PX).astype(int), 0, H - 1), np.clip(((pts[:, 0] - X0) / PX).astype(int), 0, W - 1)
Ts, Rs, nb, nm = T[pj, pi], rut_wide[pj, pi], n_big[pj, pi], n_mid[pj, pi]
gone = rng.random(NS) < np.clip(0.015 + 0.34 * ss(0.62, 1, Ts) * ss(0.35, 0.75, nm) + 0.35 * Rs * ss(0.4, 0.8, nm) + 0.30 * ss(0.74, 0.92, nb), 0, 0.85)   # 빠져나간 돌
sink = (0.012 * st[:, 0] - 0.016 * Ts - 0.018 * Rs).astype(f32); sink[gone] = -0.09
bev = 0.055 + 0.035 * np.clip(size, 0.3, 0.9); joint = 0.012 + 0.010 * n_sm; q = np.clip((edge - joint) / bev, 0, 1)
dome = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)); stone = 0.062 * dome + sink[sid] + (u[..., 0] * st[sid, 1] + u[..., 1] * st[sid, 2]) * 0.022
wornT = ss(0.45, 0.95, T); stone += (n_fine - 0.5) * 0.007 * (1 - 0.6 * wornT) + (n_sm - 0.5) * 0.010
crk = np.abs(noise(0.7, 31, 3) - 0.5); crack = ss(0.012, 0.0, crk) * (st[sid, 3] > 1.0) * (dome > 0.7); stone -= crack * 0.012
# ------------------------------------------------------------------ 흙: 이음새의 흙 + 밟혀 드러난 흙 + 가게 앞 진흙
shop = np.zeros((H, W), f32)
for (x, z, r) in SHOPS: shop = np.maximum(shop, ss(r, r * 0.35, np.hypot(XX - x, (ZZ - z)) + (n_mid - 0.5) * 2.2))
bare = np.clip(1.05 * ss(0.47, 1.06, T * 0.66 + n_mid * 0.34 + n_sm * 0.14) + 0.60 * band * ss(0.32, 0.85, n_mid * 0.55 + n_big * 0.35 + n_sm * 0.15) + 0.85 * shop * ss(0.25, 0.85, n_mid * 0.8 + n_sm * 0.25) + ss(0.78, 1.02, n_big * 0.85 + n_sm * 0.2) * 0.55, 0, 1)
bare *= 1 - 0.55 * street
dirt = 0.012 + bare * 0.062 + (n_mid - 0.5) * 0.022 + (n_sm - 0.5) * 0.016 + (n_fine - 0.5) * 0.0025
soft = ss(0.35, 0.8, bare); dirt -= rut * 0.040 * (0.35 + 0.65 * soft); berm = np.clip(rut_wide - rut * 1.3, 0, 1); dirt += berm * 0.022 * soft
soleS = G(sole, 0.012); dirt -= soleS * 0.024 * soft; dirt += np.clip(G(sole, 0.045) - soleS, 0, 1) * 0.012 * soft
pebI = Image.new('F', (W, H), 0); pd = ImageDraw.Draw(pebI); toneI = Image.new('F', (W, H), 0); td = ImageDraw.Draw(toneI)
for _ in range(52000):                                                                    # 잔자갈
    x, y = rng.random() * W, rng.random() * H; r = rng.gamma(2.0, 0.55) + 0.4
    if r > 5: r = 5
    b = (x - r, y - r * rng.uniform(0.6, 1), x + r, y + r * 0.8); pd.ellipse(b, fill=float(r * PX * 0.7)); td.ellipse(b, fill=float(rng.normal(0, 1)))
peb = G(np.asarray(pebI, f32), 0.008); dirt += peb * (0.35 + 0.65 * (1 - 0.7 * rut_wide)) * (0.5 + 0.5 * n_mid)
h = np.maximum(stone, dirt); m = ss(-0.006, 0.006, stone - dirt); h = np.where(np.abs(stone - dirt) < 0.006, (stone + dirt) / 2 + 0.002, h)   # m: 1 돌, 0 흙
# ------------------------------------------------------------------ 물웅덩이: 바퀴 자국 깊은 곳과 우묵한 흙
low = G(dirt, 0.35); wl = low - 0.024 - 0.03 * ss(0.5, 0.2, n_big); pud = ss(0.0, 0.006, wl - h) * soft * ss(0.52, 0.66, n_big * 0.6 + n_sm * 0.2 + rut_wide * 0.25); h = np.where(pud > 0.5, wl, h)
damp = np.clip(G(pud, 0.18) * 2.2 + rut * 0.5 * soft + ss(0.55, 0.9, n_big) * 0.25, 0, 1)
# ------------------------------------------------------------------ 빛깔 (선형 계산 없이 sRGB 0..1 로)
C = lambda *c: np.array(c, f32) / 255
base = np.stack([C(134, 126, 112), C(124, 119, 109), C(137, 126, 107), C(117, 110, 99), C(129, 120, 109)])[rng.integers(0, 5, NS)] * (1 + 0.065 * st[:, 4:5]) * (1 - 0.10 * (pts[:, 0] < 70))[:, None]
S = base[sid].astype(f32); S *= (0.86 + 0.28 * n_fine)[..., None]; S *= (0.90 + 0.20 * n_sm)[..., None]
S = S * (1 + 0.15 * wornT * dome)[..., None] + (wornT * dome * 0.02)[..., None]                                                   # 발에 닳아 반들반들
S *= (1 - 0.38 * (1 - q) ** 2 - 0.45 * crack)[..., None]
lich = ss(0.66, 0.8, noise(0.5, 41, 3)) * (1 - ss(0.1, 0.4, T)); S = S * (1 - 0.35 * lich[..., None]) + C(150, 150, 128) * 0.35 * lich[..., None]
E = C(106, 92, 74) * (0.80 + 0.40 * n_mid)[..., None] * (0.84 + 0.32 * n_fine)[..., None] + (n_big - 0.5)[..., None] * C(14, 11, 6)
tone = np.asarray(toneI, f32); pm = ss(0.004, 0.012, peb) * 0.8; E = E * (1 - pm[..., None]) + (C(136, 126, 110) * (1 + 0.16 * tone[..., None])) * pm[..., None]
E *= (1 - 0.30 * soleS * soft - 0.20 * rut * soft)[..., None]
dust = (ss(0.03, 0.0, stone - dirt) * 0.55 + 0.30 * bare * (0.4 + 0.6 * n_sm)) * m; A = S * m[..., None] + E * (1 - m[..., None]); A = A * (1 - dust[..., None]) + C(119, 106, 87) * (0.9 + 0.2 * n_fine[..., None]) * dust[..., None]
moss = ss(0.55, 0.8, n_mid * 0.5 + noise(0.6, 51, 3) * 0.5) * (1 - ss(0.04, 0.26, T)) * (1 - band) * ss(0.75, 0.2, q) * (1 - 0.7 * shop); A = A * (1 - 0.75 * moss[..., None]) + C(78, 84, 44) * (0.7 + 0.5 * n_fine[..., None]) * 0.75 * moss[..., None]
A *= (1 - 0.17 * rut * m * (0.5 + 0.5 * n_sm))[..., None]                                   # 돌 위에 남은 바퀴 때
A *= (1 - 0.42 * damp * (1 - 0.35 * m))[..., None]; A = np.where(pud[..., None] > 0.5, C(52, 46, 38), A)
rough = 0.93 - 0.30 * wornT * m * dome - 0.35 * damp; rough = np.where(pud > 0.5, 0.06, rough)
# ------------------------------------------------------------------ 짚·나뭇잎·부스러기: 가게 앞과 수레길에
lit = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)); ld = ImageDraw.Draw(lit); lh = Image.new('L', (W, H), 0); lhd = ImageDraw.Draw(lh)
def drop(n, cx, cz, r, kind):
    for _ in range(n):
        a, d = rng.random() * 6.28, r * 1.7 * rng.random() ** 0.62; x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
        if not (X0 + 1 < x < X1 - 1 and Z0 + 1 < z < Z1 - 1): continue
        x, z = (x - X0) / PX, (z - Z0) / PX
        if kind == 'straw':
            L = rng.uniform(4, 13); b = rng.random() * 6.28; k = rng.uniform(0.75, 1.15); c = tuple(int(v * k) for v in (158, 138, 92)); p = (x, z, x + math.cos(b) * L, z + math.sin(b) * L); ld.line(p, fill=c, width=1); lhd.line(p, fill=150, width=1)
        else:
            r_ = rng.uniform(1.2, 2.6); c = [(122, 104, 40), (92, 96, 42), (128, 76, 38), (150, 140, 118)][rng.integers(4)]; ld.ellipse((x - r_, z - r_ * 0.6, x + r_, z + r_ * 0.6), fill=c); lhd.ellipse((x - r_, z - r_ * 0.6, x + r_, z + r_ * 0.6), fill=120)
for (x, z, r) in SHOPS: drop(int(150 * r), x, z, r * 0.55, 'straw'); drop(int(16 * r), x, z, r * 0.7, 'leaf')
for (x, z, r, n) in STRAW: drop(n, x, z, r, 'straw')
for k in rng.choice(len(keep), 260): 
    p = keep[k][rng.integers(len(keep[k]))]; drop(int(rng.integers(1, 4)), p[0], p[1], 0.5, 'leaf' if rng.random() < 0.6 else 'straw')
h += np.asarray(lh, f32) / 255 * 0.010
# 멀리 보이는 큰 무늬: 고르지 않은 땅
h += (n_big - 0.5) * 0.05
gy, gx = np.gradient(h, PX); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); N = np.stack([-gx * nz, gy * nz, nz], 2)      # +Y 북쪽 (OpenGL)
lit.save(OUT + '/albedo.png'); Image.fromarray((np.clip(rough, 0, 1) * 255).astype(np.uint8)).save(OUT + '/rough.png'); Image.fromarray(((N * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8)).save(OUT + '/normal.png')
np.save(OUT + '/height.npy', h.astype(f32)); np.save(OUT + '/traffic.npy', T[::5, ::5]); np.save(OUT + '/moss.npy', (moss * (1 - ss(0.02, 0.15, T)))[::5, ::5])
json.dump({'x0': X0, 'x1': X1, 'z0': Z0, 'z1': Z1, 'px': PX}, open(OUT + '/ground.json', 'w')); print('ok', W, H, 'mean', np.asarray(lit).mean((0, 1)), 'bare', float(bare.mean()), 'puddle', float((pud > .5).mean()))
