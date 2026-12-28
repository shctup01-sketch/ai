# 바닥 한 구역(50 m)을 만든다: 높이(m), 빛깔, 거칠기, 결. 돌 높이와 흙 높이를 따로 두고 높은 쪽이 보이게 해서, 많이 밟힌 곳은 돌이 가라앉고
# 흙이 올라와 저절로 파묻힌다. 바퀴 자국, 발자국, 물기, 이끼, 짚은 field.py 가 셈한 발길을 따른다.
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from region import *
from field import fbm, ss, rrect, f32
C = lambda *c: np.array(c, f32) / 255
class Ground:
    def __init__(s, path):
        s.F = dict(np.load(path)); s.tree = cKDTree(s.F['pts'][:, :2]); s.NS = len(s.F['pts']); r = np.random.default_rng(5); s.st = r.normal(0, 1, (s.NS, 6)).astype(f32); s.ru = r.random(s.NS).astype(f32); s.kind = r.integers(0, 5, s.NS); s.cart = np.split(s.F['cart'], np.cumsum(s.F['cl'])[:-1]); s.rk = np.random.default_rng(6)
    def low(s, k, x, z): a = s.F[k]; return ndimage.map_coordinates(a, [(z - Z0) * 5 - 0.5, (x - X0) * 5 - 0.5], order=1, mode='nearest').astype(f32)
    def section(s, si, sj):
        ox, oz = X0 + si * SEC - MARG, Z0 + sj * SEC - MARG; n = int(round((SEC + 2 * MARG) / PX)); s.ox, s.oz, s.n = ox, oz, n; F = s.F
        xs = ((np.arange(n) + 0.5) * PX + ox).astype(f32); zs = ((np.arange(n) + 0.5) * PX + oz).astype(f32); XX = np.broadcast_to(xs[None], (n, n)); ZZ = np.broadcast_to(zs[:, None], (n, n)); G = lambda a, q: ndimage.gaussian_filter(a, q / PX, mode='nearest', truncate=3)
        N = lambda sc, seed, o=4, r=0.55: fbm(ox, oz, n, n, PX, sc, seed, o, r); near = lambda x, z, m: (x > ox - m) & (x < ox + n * PX + m) & (z > oz - m) & (z < oz + n * PX + m)
        n_big, n_mid, n_sm, n_fine, n_hug = N(14, 1), N(4.5, 2), N(1.3, 3), N(0.22, 4, 3, 0.7), N(46, 5, 3)
        g = np.linspace(0, n * PX, 270); up = lambda k: np.asarray(Image.fromarray(s.low(k, *np.meshgrid(g + ox, g + oz)), 'F').resize((n, n), Image.BICUBIC)); T, band = np.clip(up('T'), 0, 1.12), np.clip(up('band'), 0, 1)
        dr = rrect(XX, ZZ); street = ss(-0.1, 0.6, dr + (n_mid - 0.5) * 0.5); T = T * (1 - 0.8 * street)
        # 바퀴 자국
        rut = np.zeros((n, n), f32)
        for k, q in enumerate(s.cart):
            m = near(q[:, 0], q[:, 1], 2)
            if m.sum() < 3: continue
            i0, i1 = np.nonzero(m)[0][[0, -1]]; q = q[max(0, i0 - 2):i1 + 3]
            if len(q) < 3: continue
            t = np.gradient(q, axis=0); nn = np.stack([-t[:, 1], t[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-6; im = Image.new('F', (n, n), 0); d = ImageDraw.Draw(im)
            for e in (-0.68, 0.68): d.line([tuple(v) for v in ((q + nn * e - [ox, oz]) / PX).tolist()], fill=float(F['cw'][k][0]), width=int(F['cw'][k][1]))
            rut += np.asarray(im) * np.clip(0.45 + 0.9 * N(7, 100 + k, 2), 0, 1)
        rut = np.clip(G(rut, 0.035) / 1.6, 0, 1); rut_wide = np.clip(G(rut, 0.09) * 1.6, 0, 1)
        # 발자국
        S = F['steps']; S = S[near(S[:, 0], S[:, 1], 0.4)]; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); b = np.arange(0, 6.28, 0.7); cb, sb = np.cos(b), np.sin(b)
        for u, ru, rv in ((0.06, 0.36, 0.17), (-0.36, 0.13, 0.13)):
            L = S[:, 3:4]; A = (u + cb * ru) * L; B = sb * rv * L; c, sn = np.cos(S[:, 2:3]), np.sin(S[:, 2:3]); px = (S[:, 0:1] + A * c - B * sn - ox) / PX; pz = (S[:, 1:2] + A * sn + B * c - oz) / PX; P = np.stack([px, pz], 2)
            for q, dep in zip(P.reshape(len(S), -1).tolist(), S[:, 4].tolist()): d.polygon(q, fill=int(dep * 255))
        sole = np.asarray(im, f32) / 255
        # 돌
        wx, wz = (N(0.8, 21, 3) - 0.5) * 0.10, (N(0.8, 22, 3) - 0.5) * 0.10; edge = np.empty((n, n), f32); sid = np.empty((n, n), np.int32); uu = np.empty((n, n, 2), f32); pts = F['pts']
        for y0 in range(0, n, 400):
            sl = slice(y0, min(n, y0 + 400)); Q = np.stack([(XX[sl] + wx[sl]).ravel(), (ZZ[sl] + wz[sl]).ravel()], 1); dd, ii = s.tree.query(Q, k=3, workers=-1); P1 = pts[ii[:, 0], :2]; e = np.full(len(Q), 9.0)
            for k in (1, 2): e = np.minimum(e, (dd[:, k] ** 2 - dd[:, 0] ** 2) / (2 * np.linalg.norm(pts[ii[:, k], :2] - P1, axis=1)))
            edge[sl] = e.reshape(-1, n); sid[sl] = ii[:, 0].reshape(-1, n); uu[sl] = (Q - P1).reshape(-1, n, 2)
        # 돌마다의 값은 돌 가운데에서 읽는다 (구역이 달라도 같은 돌은 같게)
        ids, inv = np.unique(sid, return_inverse=True); inv = inv.reshape(n, n); pp = pts[ids]; stt = s.st[ids]; pt = lambda sc, seed: s.pt(pp, sc, seed); Ts = s.low('T', pp[:, 0], pp[:, 1]) * (1 - 0.8 * ss(0, .5, rrect(pp[:, 0], pp[:, 1]))); nb, nm = pt(14, 1), pt(4.5, 2); bi = s.low('band', pp[:, 0], pp[:, 1]); size = pp[:, 2].astype(f32)
        pi, pj = np.clip(((pp[:, 0] - ox) / PX).astype(int), 0, n - 1), np.clip(((pp[:, 1] - oz) / PX).astype(int), 0, n - 1); inb = near(pp[:, 0], pp[:, 1], 0); Rs = np.where(inb, rut_wide[pj, pi], 0)
        gone = s.ru[ids] < np.clip(0.015 + 0.34 * ss(0.62, 1, Ts) * ss(0.35, 0.75, nm) + 0.35 * Rs * ss(0.4, 0.8, nm) + 0.30 * ss(0.74, 0.92, nb), 0, 0.85); laid = ids < 0; sink = (0.012 * stt[:, 0] - 0.016 * Ts - 0.018 * Rs).astype(f32); sink[gone] = -0.09
        bev = (0.055 + 0.035 * np.clip(size, 0.3, 0.9))[inv]; q = np.clip((edge - (0.012 + 0.010 * n_sm)) / bev, 0, 1); dome = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)); stone = 0.062 * dome + sink[inv] + (uu[..., 0] * stt[:, 1][inv] + uu[..., 1] * stt[:, 2][inv]) * 0.022; wornT = ss(0.45, 0.95, T); stone += (n_fine - 0.5) * 0.007 * (1 - 0.6 * wornT) + (n_sm - 0.5) * 0.010
        crack = ss(0.012, 0.0, np.abs(N(0.7, 31, 3) - 0.5)) * (stt[:, 3][inv] > 1.0) * (dome > 0.7); stone -= crack * 0.012
        # 흙
        shop = np.zeros((n, n), f32)
        for x, z, r, w in F['shops']:
            if near(x, z, r + 1.5): shop = np.maximum(shop, w * ss(r, r * 0.35, np.hypot(XX - x, ZZ - z) + (n_mid - 0.5) * 2.2))
        bare = np.clip(1.05 * ss(0.47, 1.06, T * 0.66 + n_mid * 0.34 + n_sm * 0.14) + 0.46 * band * ss(0.38, 0.92, n_mid * 0.55 + n_big * 0.35 + n_sm * 0.15) + 0.85 * shop * ss(0.25, 0.85, n_mid * 0.8 + n_sm * 0.25) + ss(0.78, 1.02, n_big * 0.85 + n_sm * 0.2) * 0.55, 0, 1) * (1 - 0.45 * street) * ss(5.6, 9, np.hypot(XX - CX, ZZ - CZ))
        grass = ss(6.6, 8.6, dr + (n_mid - 0.5) * 4.5 + (n_sm - 0.5) * 1.2); bare = np.maximum(bare, grass)
        dirt = 0.012 + bare * 0.062 + (n_mid - 0.5) * 0.022 + (n_sm - 0.5) * 0.016 + (n_fine - 0.5) * 0.0025; soft = ss(0.35, 0.8, bare) * (1 - grass); dirt -= rut * 0.040 * (0.35 + 0.65 * soft); dirt += np.clip(rut_wide - rut * 1.3, 0, 1) * 0.022 * soft; soleS = G(sole, 0.012); dirt -= soleS * 0.024 * soft; dirt += np.clip(G(sole, 0.045) - soleS, 0, 1) * 0.012 * soft
        pebI, toneI = Image.new('F', (n, n), 0), Image.new('F', (n, n), 0); pd, td = ImageDraw.Draw(pebI), ImageDraw.Draw(toneI)
        for a in range(int(ox // 10), int((ox + n * PX) // 10) + 1):
            for c in range(int(oz // 10), int((oz + n * PX) // 10) + 1):
                r = np.random.default_rng((a + 50) * 1000 + c + 50); v = r.random((870, 2)) * 10 + [a * 10, c * 10]; rad = np.minimum(r.gamma(2.0, 0.55, 870) + 0.4, 5); sq = r.uniform(0.6, 1, 870); tn = r.normal(0, 1, 870); m = near(v[:, 0], v[:, 1], 0.2)
                for x, y, r_, q_, t_ in zip(*(k[m].tolist() for k in ((v[:, 0] - ox) / PX, (v[:, 1] - oz) / PX, rad, sq, tn))): bx = (x - r_, y - r_ * q_, x + r_, y + r_ * 0.8 * q_ + .2); pd.ellipse(bx, fill=r_ * PX * 0.7); td.ellipse(bx, fill=t_)
        peb = G(np.asarray(pebI, f32), 0.008); dirt += peb * (0.35 + 0.65 * (1 - 0.7 * rut_wide)) * (0.5 + 0.5 * n_mid)
        h = np.where(np.abs(stone - dirt) < 0.006, (stone + dirt) / 2 + 0.002, np.maximum(stone, dirt)); m = ss(-0.006, 0.006, stone - dirt)
        low = G(dirt, 0.35); wl = low - 0.024 - 0.03 * ss(0.5, 0.2, n_big); pud = ss(0.0, 0.006, wl - h) * soft * ss(0.52, 0.66, n_big * 0.6 + n_sm * 0.2 + rut_wide * 0.25); h = np.where(pud > 0.5, wl, h); wet = ss(8.5, 5.6, np.hypot(XX - CX, ZZ - CZ) + (n_mid - .5) * 2.5); damp = np.clip(G(pud, 0.18) * 2.2 + rut * 0.22 * soft + ss(0.55, 0.9, n_big) * 0.25 + wet * 0.6, 0, 1)
        # 빛깔
        base = np.stack([C(134, 126, 112), C(124, 119, 109), C(137, 126, 107), C(117, 110, 99), C(129, 120, 109)])[s.kind[ids]] * (1 + 0.065 * stt[:, 4:5]) * (1 + (pt(46, 5) - 0.5)[:, None] * C(40, 26, 4) * 0.9) * (1 - 0.10 * ss(0, 1, rrect(pp[:, 0], pp[:, 1])))[:, None]
        S_ = base[inv].astype(f32); S_ *= (0.86 + 0.28 * n_fine)[..., None]; S_ *= (0.90 + 0.20 * n_sm)[..., None]; S_ = S_ * (1 + 0.15 * wornT * dome)[..., None] + (wornT * dome * 0.02)[..., None]; S_ *= (1 - 0.38 * (1 - q) ** 2 - 0.45 * crack)[..., None]
        lich = (ss(0.66, 0.8, N(0.5, 41, 3)) * (1 - ss(0.1, 0.4, T)) * 0.35)[..., None]; S_ = S_ * (1 - lich) + C(150, 150, 128) * lich
        E = C(106, 92, 74) * (0.80 + 0.40 * n_mid)[..., None] * (0.84 + 0.32 * n_fine)[..., None] + (n_big - 0.5)[..., None] * C(14, 11, 6) + (n_hug - 0.5)[..., None] * C(16, 8, 0); pm = (ss(0.004, 0.012, peb) * 0.8)[..., None]; E = E * (1 - pm) + C(136, 126, 110) * (1 + 0.16 * np.asarray(toneI, f32)[..., None]) * pm; E *= (1 - 0.30 * soleS * soft - 0.16 * rut * soft)[..., None]
        gm = (grass * ss(0.30, 0.55, n_mid * 0.6 + n_sm * 0.4))[..., None]; E = E * (1 - gm) + C(90, 94, 60) * (0.72 + 0.5 * n_fine[..., None]) * (0.85 + 0.3 * n_sm[..., None]) * gm
        m1 = m[..., None]; dust = ((ss(0.03, 0.0, stone - dirt) * 0.55 + 0.30 * bare * (0.4 + 0.6 * n_sm)) * m)[..., None]; A = S_ * m1 + E * (1 - m1); A = A * (1 - dust) + C(119, 106, 87) * (0.9 + 0.2 * n_fine[..., None]) * dust
        moss = ss(0.55, 0.8, n_mid * 0.5 + N(0.6, 51, 3) * 0.5) * (1 - ss(0.04, 0.26, T)) * (1 - band) * ss(0.75, 0.2, q) * (1 - 0.7 * shop); A = A * (1 - 0.75 * moss[..., None]) + C(78, 84, 44) * (0.7 + 0.5 * n_fine[..., None]) * 0.75 * moss[..., None]
        A *= (1 - 0.17 * rut * m * (0.5 + 0.5 * n_sm))[..., None]; A *= (1 - 0.42 * damp * (1 - 0.35 * m))[..., None]; A = np.where(pud[..., None] > 0.5, C(52, 46, 38), A); rough = np.where(pud > 0.5, 0.06, 0.93 - 0.30 * wornT * m * dome - 0.35 * damp)
        # 짚, 잎, 채소 부스러기
        lit = Image.fromarray((np.clip(A, 0, 1) * 255).astype(np.uint8)); ld = ImageDraw.Draw(lit); lh = Image.new('L', (n, n), 0); lhd = ImageDraw.Draw(lh)
        def drop(r, num, cx, cz, rad, kind):
            for _ in range(num):
                a, d = r.random() * 6.28, rad * 1.7 * r.random() ** 0.62; x, z = (cx + math.cos(a) * d - ox) / PX, (cz + math.sin(a) * d - oz) / PX; v = r.random(5)
                if kind == 'straw': L = 4 + 9 * v[0]; b = v[1] * 6.28; k = 0.75 + 0.4 * v[2]; c = tuple(int(t * k) for t in (158, 138, 92)); p = (x, z, x + math.cos(b) * L, z + math.sin(b) * L); ld.line(p, fill=c, width=1); lhd.line(p, fill=150, width=1)
                else: r_ = 1.2 + 1.4 * v[0]; c = [(122, 104, 40), (92, 96, 42), (128, 76, 38), (150, 140, 118), (104, 122, 60)][int(v[1] * 5)]; p = (x - r_, z - r_ * 0.6, x + r_, z + r_ * 0.6); ld.ellipse(p, fill=c); lhd.ellipse(p, fill=120)
        for k, (x, z, r, w) in enumerate(F['shops']):
            if near(x, z, r * 1.8): R = np.random.default_rng(9000 + k); drop(R, int(110 * r * w * R.uniform(0.2, 1.5)), x, z, r * 0.55, 'straw'); drop(R, int(16 * r), x, z, r * 0.7, 'leaf')
        for k, (x, z) in enumerate(F['feet']):
            if near(x, z, 3): R = np.random.default_rng(19000 + k); drop(R, int(R.integers(2, 14)), x, z, 0.9, 'leaf'); drop(R, int(R.integers(0, 50)), x, z, 0.8, 'straw')
        h = h + np.asarray(lh, f32) / 255 * 0.010 + (n_big - 0.5) * 0.05; gy, gx = np.gradient(h, PX); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nor = np.stack([-gx * nz, gy * nz, nz], 2)
        gate = np.abs(XX - 256) + (n_mid - 0.5) * 2.4; edge_ = np.minimum(dr - np.where(ZZ > 430, -1.5, 0), np.where(ZZ > 430, gate + 5.2, 99)); al = ss(12.4, 9.2, edge_ + (n_mid - 0.5) * 3 + (n_sm - 0.5) * 1.2)
        return {'h': h.astype(f32), 'alb': np.asarray(lit), 'rough': np.clip(rough, 0, 1).astype(f32), 'nor': nor.astype(f32), 'al': al.astype(f32), 'moss': (np.maximum(moss * (1 - ss(0.02, 0.15, T)), grass * 0.62 * ss(0.4, 0.7, n_mid)))[::5, ::5], 'ox': ox, 'oz': oz}
    def pt(s, pp, sc, seed):                              # 잡음을 돌 가운데 한 점에서
        from field import _LH, _fbm, _pt
        k = (4, 0.55); lo, hi = _LH[k]; return np.clip((_pt(pp[:, 0].astype(float), pp[:, 1].astype(float), sc, seed, 4, 0.55) - lo) / (hi - lo), 0, 1).astype(f32)
