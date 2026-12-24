#!/usr/bin/env python3
"""The mage's 아이스 프리즌, self-made. Ice: Cycles (helpers from bliz.py), frost and cold air: numpy.
python tools/fx/prison.py <dir> nova0 | nova1 | nova2 | shell | pack     the first four may run side by side; pack -> rpg/fx/prison.webp (1728 x 888)
y 0: ice breaking out of the ground from the middle to 5 m, 8 frames of 432 x 270, four a row; 36 px a metre, middle (216, 150)
y 540: three prisons of ice to stand round a body, 160 x 224, 64 px a metre, feet at (80, 204) · y 540, x 480: cold air rolling out, 8 frames of 304 x 170, four a row, 24 px a metre, middle (152, 100)"""
import sys, os, math
D, PART = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True)
if PART != 'pack': sys.argv = ['bliz.py', D, 'none']; os.environ.setdefault('SMP', '40'); exec(open(os.path.join(HERE, 'bliz.py'), encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'bliz.py'))))
W, H, PX, GY = 432, 270, 36, 150
if PART.startswith('nova'):
    sc = reset(); sc.cycles.max_bounces = 7; mt = ice(.35); r = np.random.RandomState(4); L = []
    for R0, n, h0 in ((1.15, 7, .75), (2.1, 11, .85), (3.1, 15, 1.0), (4.0, 19, 1.15), (4.75, 25, 1.45)):          # rings of spikes leaning away from the middle, the tallest at the rim
        for j in range(n):
            a = (j + r.uniform(-.32, .32)) / n * 6.283 + R0; d = R0 + r.uniform(-.25, .25); h = h0 * r.uniform(.6, 1.15)
            for q in range(3 if R0 > 3.8 else 2): b = a + (q and r.uniform(-.09, .09)); e = d + (q and r.uniform(-.18, .22)); k = h * (1 if q == 0 else r.uniform(.4, .7)); o = spike(sc, mt, r, k, k * r.uniform(.13, .19), (e * math.cos(b), e * math.sin(b), 0), r.uniform(.30, .62), b); L.append((o, o.matrix_world.copy(), d))
    lights(sc, True); camera(sc, W / PX, W * 2, H * 2); sc.camera.location = sc.camera.location + sc.camera.matrix_world.to_3x3() @ Vector((0, (GY - H / 2) / PX, 0))
    for f in range(int(PART[4:]), 8, 3):
        t = (f + .6) / 24
        for o, m, d in L: u = max(0, min(1, (t - (d - .9) * .048) / .085)); g = 1 - (1 - u) ** 2 + .12 * math.sin(u * math.pi); o.hide_render = u <= 0; o.matrix_world = m @ Matrix.Diagonal((.55 + .45 * g, .55 + .45 * g, max(g, .01), 1))
        sc.render.filepath = f'{D}/nova_{f}.png'; bpy.ops.render.render(write_still=True)
elif PART == 'shell':
    for i in range(3):
        sc = reset(); sc.cycles.max_bounces = 9; r = np.random.RandomState(60 + i); mt = ice(.6)
        for j in range(8): a = j / 8 * 6.283 + r.uniform(-.2, .2); h = r.uniform(1.4, 2.12) * (1 - .25 * (math.sin(a) < -.3)); spike(sc, mt, r, h, r.uniform(.20, .30), (.50 * math.cos(a), .42 * math.sin(a), 0), r.uniform(-.20, -.02), a)       # great crystals closing over the head
        for j in range(12): a = r.uniform(0, 6.283); spike(sc, mt, r, r.uniform(.35, .8), r.uniform(.08, .14), (.68 * math.cos(a), .56 * math.sin(a), 0), r.uniform(.25, .6), a)
        lights(sc, True); camera(sc, 2.5, 320, 448); c = sc.camera; c.location = c.location + c.matrix_world.to_3x3() @ Vector((0, (204 - 112) / 64, 0)); sc.render.filepath = f'{D}/shell_{i}.png'; bpy.ops.render.render(write_still=True)
else:
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter as gf, map_coordinates
    r = np.random.RandomState(3); S = Image.new('RGBA', (1728, 888), (0, 0, 0, 0)); im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA'); sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); sa = math.sin(.5); ca = math.cos(.5)
    def fbm(q, N, ks):
        a = 0
        for s, k in ks: b = gf(q.normal(size=N), s, mode='wrap'); a = a + b / b.std() * k
        return a / a.std()
    # the frost on the ground: feathers of rime growing outward (ridges of a noise stretched along the radius), crisp, the grass showing between them
    yy, xx = np.mgrid[0:H * 2, 0:W * 2]; X = (xx + .5) / 2 / PX - 6; Y = (GY - (yy + .5) / 2) / PX / sa; R = np.hypot(X, Y); th = np.arctan2(Y, X)
    n1 = fbm(r, (1024, 256), ((3.2, 1), (1.4, .6))); n2 = fbm(r, (1024, 256), ((9, 1), (4, .6))); q = lambda n, a, b: map_coordinates(n, [(th / 6.2832 * 1024 + a * 1024) % 1024, (R * 14 + b) % 256], order=1, mode='wrap')
    st = map_coordinates(gf(r.normal(size=(1024, 256)), (1.3, 9), mode='wrap'), [(th / 6.2832 * 1024) % 1024, (R * 40) % 256], order=1, mode='wrap'); st /= st.std(); vein = np.clip(1 - np.abs(q(n1, 0, 0) + .3 * st) * 2.6, 0, 1); cov = q(n2, 0, 0); fl = np.clip(st * .5 + cov * .35, 0, 1)
    def frost(rad): e = np.clip((rad + .35 * cov - R) / .5, 0, 1); a = e * np.clip(.16 + .60 * vein ** 1.5 + .46 * fl, 0, .92); c = np.array([.60, .80, .98]) + (vein ** 2 * .7 + fl * .3)[..., None] * np.array([.38, .19, .02]); return np.dstack([np.clip(c, 0, 1), a])
    dn = lambda a, w, h: Image.fromarray((np.clip(np.dstack([a[..., :3] * a[..., 3:], a[..., 3:]]), 0, 1) * 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)
    def load(p): a = np.asarray(Image.open(p).convert('RGBA'), float) / 255; c = np.clip(a[..., :3], 0, 1); c = np.clip((c - .02) * 1.18, 0, 1) ** .88; return np.dstack([c, a[..., 3]])
    for f in range(8):
        t = (f + .6) / 24; a = load(f'{D}/nova_{f}.png'); l = a[..., :3].mean(-1, keepdims=True); a[..., :3] = np.clip((l + (a[..., :3] - l) * .58) * 1.05 + np.clip(l - .45, 0, 1) * .75, 0, 1); b = frost(.6 + 5.0 * min(1, t / .27) ** .8); k = a[..., 3:]; sh = gf(np.roll(a[..., 3], (6, 10), (0, 1)), 5) * .45; pb = b[..., :3] * b[..., 3:] * (1 - sh[..., None] * .8); al = b[..., 3] + sh * (1 - b[..., 3]); C = a[..., :3] * k + pb * (1 - k); al = k[..., 0] + al * (1 - k[..., 0]); g = dn(np.dstack([C / np.maximum(al, 1e-3)[..., None], al]), W, H); g = np.asarray(g, float) / 255; S.paste(im(np.dstack([g[..., :3] / np.maximum(g[..., 3:], 1e-3), g[..., 3]])), (f % 4 * W, f // 4 * H))
    for i in range(3):
        a = load(f'{D}/shell_{i}.png'); l = a[..., :3].mean(-1); a[..., :3] = np.clip(l[..., None] * 1.55 * np.array([.80, .97, 1.16]) + (a[..., :3] - l[..., None]) * .45 + np.array([.03, .08, .16]) + np.clip(l[..., None] - .5, 0, 1) * .8, 0, 1); rim = np.clip(a[..., 3] - gf(a[..., 3], 5), 0, 1); a[..., 3] *= np.clip(.40 + .62 * np.clip(l - .30, 0, 1) ** .8 + rim * 1.2, 0, .97); g = np.asarray(dn(a, 160, 224), float) / 255; S.paste(im(np.dstack([g[..., :3] / np.maximum(g[..., 3:], 1e-3), g[..., 3]])), (i * 160, 540))
    # cold air rolling out along the ground
    w, h, Z = 304, 170, 56; n = fbm(r, (128, 64, 64), ((7, 1), (3.4, .8), (1.7, .5), (.8, .3)))
    for f in range(8):
        t = (f + .5) / 14; T, V, X = np.meshgrid((np.arange(Z) + .5) / Z * 13 - 6.5, (100 - np.arange(h) - .5) / 24, (np.arange(w) + .5) / 24 - w / 48, indexing='ij'); T = T + (np.random.RandomState(f).rand(1, h, w) - .5) * 13 / Z; y = V * sa + T * ca; z = V * ca - T * sa; G = z > 0; z = np.maximum(z, 0); R = np.hypot(X, y); th = np.arctan2(y, X); q = map_coordinates(n, [(th / 6.2832 * 128) % 128, (R * 9 - t * 60) % 64, (z * 22 - t * 22) % 64], order=1, mode='wrap')
        fr = .8 + 4.7 * (1 - math.exp(-t * 7)); d = np.clip(1.0 - ((R - fr + .5) / (.75 + t)) ** 2 - (np.clip(z - .1, 0, 9) / (.45 + 1.1 * t)) ** 2 + q * .62, 0, 1.2) * G * 1.9 * (1 - t / .62) ** 1.2 * min(1, t / .07); dt = 13 / Z; a = 1 - np.exp(-d * dt); tr = np.cumprod(np.concatenate([np.ones((1, h, w)), 1 - a[:-1]]), 0); k = a * tr; lit = np.clip(.55 + .4 * z + q * .15, 0, 1)[..., None]; L = ((np.array([.50, .70, .92]) + lit * np.array([.42, .27, .08])) * k[..., None]).sum(0); al = k.sum(0); u = np.minimum(np.arange(w) + .5, w - .5 - np.arange(w)) / 10; v = np.minimum(np.arange(h) + .5, h - .5 - np.arange(h)) / 10; S.paste(im(np.dstack([L / np.maximum(al, 1e-3)[..., None], al * np.clip(u, 0, 1)[None] * np.clip(v, 0, 1)[:, None]])), (480 + f % 4 * w, 540 + f // 4 * h))
    OUT = os.path.join(HERE, '../../rpg/fx/prison.webp'); S.save(OUT, quality=80, alpha_quality=80, method=6); print(S.size, os.path.getsize(OUT)); bg = Image.new('RGBA', S.size, (66, 72, 48, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
