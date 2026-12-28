#!/usr/bin/env python3
"""The mage's 프로스트 볼트, self-made: ice rendered with Cycles (helpers from bliz.py) wrapped in cold mist from our own gas simulation (ball.py).
python tools/fx/frost.py <dir> fly | burst | cling | pack     the first three may run side by side; pack -> rpg/fx/frost.webp (1024 x 896)
  y 0   : 16 frames of 256 x 96, four a row: the lance flying to the right, spinning, a seamless loop; 78 px a metre, its middle at (200, 48)
  y 384 : 16 frames of 128 x 128, eight a row: ice bursts up round the target, breaks and falls; 40 px a metre, the ground's middle at (64, 92)
  y 640 : two rings of ice for the feet of the chilled, 128 x 96 each at x 0 and 128 (91 px a metre, ground's middle at (64, 64))
  y 768 : 8 frames of 128 x 128: cold air falling off a chilled body with glints in it, a loop"""
import sys, os, math
D, PART = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True); FN, BN = 16, 16

if PART != 'pack':
    sys.argv = ['bliz.py', D, 'none']; os.environ.setdefault('SMP', '48'); exec(open(os.path.join(HERE, 'bliz.py'), encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'bliz.py'))))
    def shoot(sc, name): sc.render.filepath = f'{D}/{name}.png'; bpy.ops.render.render(write_still=True)

if PART == 'fly':
    sc = reset(); sc.cycles.max_bounces = 9; r = np.random.RandomState(5); mt = ice(.45); H = math.pi / 2
    def blade(L, w, x0, k=6, flat=1.0):                                                                                    # a long needle of ice along +x: a short butt, then one unbroken taper to the point
        lv = [(0, .10), (.05, .62), (.16, 1.0), (.42, .74), (.72, .36), (.92, .10)]; ph = r.uniform(0, 1); V = [(x0 + u * L, q * w * math.cos(ph + i / k * 6.283) * r.uniform(.90, 1.10), q * w * flat * math.sin(ph + i / k * 6.283) * r.uniform(.90, 1.10)) for u, q in lv for i in range(k)] + [(x0 + L, 0, 0), (x0 - .03, 0, 0)]
        n = len(lv) * k; F = [(a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i) for a in range(len(lv) - 1) for i in range(k)] + [(n - k + i, n - k + (i + 1) % k, n) for i in range(k)] + [((i + 1) % k, i, n + 1) for i in range(k)]
        u = (np.array([v[0] for v in V]) - x0) / L; t = np.clip((u - .55) * 2, 0, 1); b = np.clip(1 - u * 5, 0, 1); c = np.stack([.10 + .75 * t + .4 * b, .36 + .54 * t + .35 * b, .70 + .28 * t + .2 * b], 1).clip(0, 1); o = mesh(sc, 'b', V, F, {'col': c}, mt, False); md = o.modifiers.new('b', 'BEVEL'); md.width = w * .05; md.segments = 1; return o
    O = [blade(1.66, .125, -.98, 6)]
    for j in range(5):                                                                                                    # slim thorns lying along the shaft, points forward
        a = j * 2.51 + r.uniform(-.2, .2); q = r.uniform(.13, .24); x = r.uniform(-.92, -.55); o = blade(r.uniform(.42, .72), r.uniform(.036, .055), 0, 4); d = Vector((math.cos(q), math.sin(q) * math.cos(a), math.sin(q) * math.sin(a))); o.matrix_world = Matrix.Translation((x, .06 * math.cos(a), .06 * math.sin(a))) @ d.to_track_quat('X', 'Z').to_matrix().to_4x4(); O.append(o)
    B = [o.matrix_world.copy() for o in O]; lights(sc, True); camera(sc, 512 / 156, 512, 192, 0.0); sc.camera.location.x += (256 - 400) / 156
    for f in range(FN):
        for o, b in zip(O, B): o.matrix_world = Matrix.Rotation(f / FN * 2 * math.pi, 4, 'X') @ b
        shoot(sc, f'fly_{f:02d}')

if PART == 'burst':
    r = np.random.RandomState(11); S = []; C = []
    for j in range(19): a = j * 2.4 + r.uniform(-.25, .25); d = .08 + .34 * (j % 4) / 3 + r.uniform(0, .06); S.append((r.uniform(.70, 1.25) * (1.2 - d), r.uniform(.040, .078), (d * math.cos(a), d * math.sin(a), 0), .18 + d * 1.75 + r.uniform(-.1, .1), a, r.uniform(0, .5)))
    for h, w, b, l, a, t in S:                                                                                            # each spike breaks into three or four pieces where it stood
        for k in range(4 if h > .7 else 3): u = (k + .5) / 4 * h; C.append((np.array([b[0] + u * math.sin(l) * math.cos(a), b[1] + u * math.sin(l) * math.sin(a), u * math.cos(l)]), np.array([math.cos(a) * r.uniform(.8, 2.6), math.sin(a) * r.uniform(.8, 2.6), r.uniform(.6, 3.4)]), r.uniform(.16, .38), w * r.uniform(.5, .95), r.normal(size=3), r.uniform(6, 16), r.uniform(0, 6)))
    for f in range(BN):
        sc = reset(); sc.cycles.max_bounces = 9; mt = ice(.45); q = np.random.RandomState(3); t = f / 30
        if f < 6:
            for h, w, b, l, a, t0 in S: g = 1 - (1 - min(1, (f + 1 - t0) / 2.6)) ** 2; spike(sc, mt, q, h * g, w * (.55 + .45 * g), b, l, a)
        else:
            for p, v, h, w, ax, sp, a0 in C:
                s = (f - 5) / 30; z = p + v * s + np.array([0, 0, -4.9 * 1.5 * s * s]); k = min(1, (BN + 1 - f) / 6)
                if z[2] < .02: z[2] = .02
                o = spike(sc, mt, q, h * k, w * k, (0, 0, 0), 0, 0); o.matrix_world = Matrix.Translation(z) @ Matrix.Rotation(a0 + sp * s, 4, Vector(ax).normalized()) @ Matrix.Translation((0, 0, -h * k / 2))
        lights(sc, True); camera(sc, 3.2, 256, 256); sc.camera.location = sc.camera.location + sc.camera.matrix_world.to_3x3() @ Vector((0, 0, 0)) + Vector((0, 0, .7 / math.cos(PITCH))); shoot(sc, f'burst_{f:02d}')

if PART == 'cling':                                                                                                       # small ice grown round the feet of one who is chilled: only the side towards the eye, so that the body stands behind it
    for i in range(2):
        sc = reset(); sc.cycles.max_bounces = 9; r = np.random.RandomState(60 + i); mt = ice(.45)
        for j in range(17): a = math.pi * (1.02 + .96 * (j + r.uniform(.2, .8)) / 17); d = r.uniform(.36, .50); e = abs(math.cos(a)); spike(sc, mt, r, r.uniform(.12, .24) + .30 * e * r.uniform(.4, 1), r.uniform(.022, .045), (d * math.cos(a), d * math.sin(a), 0), r.uniform(.15, .6), a)
        lights(sc, True); camera(sc, 1.4, 256, 192); sc.camera.location = sc.camera.location + Vector((0, 0, .20)); shoot(sc, f'cling_{i}')

if PART == 'pack':
    import numpy as np
    from PIL import Image
    sys.argv = ['ball.py']; src = open(os.path.join(HERE, 'ball.py'), encoding='utf-8').read().split("\ndef fly():")[0].replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'ball.py'))); exec(src); OUT = os.path.join(HERE, '../../rpg/fx/frost.webp')
    def grade(names):                                                              # one scale for the whole run of frames, else the ice flickers
        A = [np.asarray(Image.open(f'{D}/{n}.png').convert('RGBA'), float) / 255 for n in names]; L = [a[..., :3] @ [.35, .45, .20] for a in A]; lo, hi = np.percentile(np.concatenate([l[a[..., 3] > .5] for a, l in zip(A, L)]), [3, 88]); R = []
        for a, l in zip(A, L):
            m = a[..., 3]; q = np.clip((l - lo) / (hi - lo), 0, 1.3); b = gf(q * m, 3) / np.maximum(gf(m, 3), 1e-3); e = np.hypot(*np.gradient(gf(l, .6))); q = np.clip(np.clip(q + (q - b) * 1.6, 0, 1.25) + np.clip(e * 6, 0, .45), 0, 1.2)
            K = np.array([[.05, .20, .40], [.16, .46, .74], [.44, .76, .96], [.80, .94, 1.0], [1, 1, 1]]); c = np.stack([np.interp(q, [0, .3, .62, .9, 1.15], K[:, j]) for j in range(3)], -1); R.append(np.dstack([c * m[..., None], m]))
        return R                                                                  # colour multiplied by its cover
    def mist(G, part, gain):                                                       # cold air lit from above; part: the half behind the ice or the half before it
        s = np.clip(G.S, 0, 3); up = np.cumsum(s[:, ::-1], 1)[:, ::-1] * G.dx; n = s.shape[2] // 2; s, up = (s[:, :, :n], up[:, :, :n]) if part == 'back' else (s[:, :, n:], up[:, :, n:]); d = s * G.dx * gain; w = d.sum(2) + 1e-6; a = 1 - np.exp(-w); lit = (d * np.exp(-up * 2.2)).sum(2) / w
        c = np.array([.56, .75, .94]) + lit[..., None] * np.array([.42, .25, .06]); return (np.dstack([c * a[..., None], a])).transpose(1, 0, 2)[::-1]
    size = lambda a, w, h: np.clip(np.dstack([np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for k in range(4)]), 0, 1)
    over = lambda u, a: a + u * (1 - a[..., 3:])
    def flyair():
        n = (164, 62, 62); dx = 256 / 78 / 164; G = Gas(n, dx, 21); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((200 / 78, 96 / 78 / 2, 96 / 78 / 2))]; y = np.hypot(Y, Z); V0 = 8.0; G.U[0] = -V0; dt = 1 / 84; fr = []; src = np.exp(-(y / .17) ** 2) * np.exp(-((X + .55) / .28) ** 2) + .5 * np.exp(-((y - .17) / .05) ** 2) * np.clip((X + .6) / .3, 0, 1) * np.clip((.35 - X) / .3, 0, 1)
        for f in range(20 + 28):
            for q in range(3):
                t = (f * 3 + q) * dt; G.adv(dt); k = int(t * V0 * .6 / dx); w = np.clip((-.1 - X) / .8, 0, 1); G.U += dt * w * (9 * np.roll(G.W[0], -k, 1) + 17 * np.roll(G.W[1], -int(k * 1.3), 1)); G.S = np.maximum(G.S, src * (1.0 + .5 * np.roll(G.W[1][0], -k, 0)).clip(.2, 2)); G.S *= 1 - dt * (1.6 + 3.5 * np.clip(-X - 1.0, 0, 2)); G.swirl(dt, .32); G.project((-V0, 0, 0)); G.S *= 1 - np.clip((y - .52) / .08, 0, 1)
            if f >= 20: fr.append([mist(G, 'back', 3.4), mist(G, 'front', 2.4)])
        return [[seam(fr[FN + i][j], fr[i][j], (i + 1) / 7) if i < 6 else fr[i][j] for j in (0, 1)] for i in range(FN)]
    def burstair():
        n = (104, 104, 80); dx = 3.2 / 104; G = Gas(n, dx, 31); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((1.6, .9, 80 * dx / 2))]; R = np.sqrt(X * X + (Y - .3) ** 2 + Z * Z) + 1e-3; m = np.clip((.40 + .05 * G.W[0][0] - R) / .14, 0, 1); G.S = m * 1.5; G.U = np.stack([X, (Y - .3) * .6, Z]) / R * m * 15 * (1 + .16 * G.W[0][1] + .16 * G.W[1][1]); dt = 1 / 90; fr = []
        for f in range(BN):
            for q in range(3): t = (f * 3 + q) * dt; G.adv(dt); G.U += dt * np.clip(G.S, 0, 1) * (24 * G.W[0] + 46 * G.W[1]); G.U[1] -= dt * 5 * np.clip(G.S, 0, 1); G.U[1] *= np.where(Y < 0, .8, 1); G.swirl(dt, .5); G.U *= 1 - dt * 4; G.S *= 1 - dt * (1.5 + 9 * t); G.project(push=np.clip(G.S - .3, 0, 1) * dx * 9 * math.exp(-t * 18))
            k = min(1, (BN - f) / 5); fr.append([mist(G, 'back', 1.7) * k, mist(G, 'front', .7) * k])
        return fr
    r = np.random.RandomState(8); P = [(r.uniform(0, 1), r.uniform(-1, 1), r.uniform(.7, 1.5), r.uniform(.5, 1), r.uniform(0, 6)) for _ in range(26)]
    def glints(a, f):                                                              # splinters of ice left behind, each crossing the picture once a loop
        H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
        for u, v, s, b, ph in P:
            p = (u + f / FN) % 1; x = 170 - 165 * p; y = 48 + v * (7 + 26 * p) + 3 * math.sin(ph + p * 6); g = b * min(1, p * 8) * (1 - p) ** .7 * (.45 + .55 * abs(math.sin(ph + f / FN * math.pi * 2))); d = np.exp(-(((xx - x) / (1.7 * s)) ** 2 + ((yy - y) / (.75 * s)) ** 2)) * g; a = over(a, np.dstack([d * .88, d * .97, d, d]))
        return a
    def put(S, a, x, y): h, w = a.shape[:2]; k = np.maximum(a[..., 3:], 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([a[..., :3] / k, a[..., 3]]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (x, y))
    def chill():
        n = (84, 84, 60); dx = 1.7 / 84; G = Gas(n, dx, 41); X, Y, Z = [(G.I[a] + .5) * dx - o for a, o in enumerate((.85, .42, 60 * dx / 2))]; r = np.hypot(X, Z); src = np.exp(-((r - .24) / .09) ** 2) * np.clip(Y / .1, 0, 1) * np.clip((.95 - Y) / .3, 0, 1); dt = 1 / 40; fr = []
        for f in range(16 + 14):
            for q in range(4): t = (f * 4 + q) * dt; G.adv(dt); k = int(t * 14); G.S = np.maximum(G.S, src * np.clip(.35 + .55 * np.roll(G.W[0][0], -k, 1), 0, 1.4)); G.U += dt * (3.0 * np.roll(G.W[0], -k, 1) + 2.2 * np.roll(G.W[1], k, 0)); G.U[1] -= dt * 3.4 * np.clip(G.S, 0, 1); G.U[1] = np.where(Y < 0, G.U[1] * .4, G.U[1]); G.U[0] += dt * 3 * X * (Y < .15); G.swirl(dt, .25); G.U *= 1 - dt * 1.6; G.S *= 1 - dt * (1.1 + 5 * np.clip(r - .5, 0, 1)); G.project()
            if f >= 16: fr.append(over(mist(G, 'back', 2.2) * .8, mist(G, 'front', 1.6)))
        return [seam(fr[8 + i], fr[i], (i + 1) / 6) if i < 5 else fr[i] for i in range(8)]
    def flakes(a, f):                                  # glints sinking round the body
        H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
        for u, x, s, ph in F8: p = (u + f / 8) % 1; g = math.sin(p * math.pi) ** .8 * (.5 + .5 * math.sin(ph + p * 14) ** 2); x = x + 3 * math.sin(ph + p * 5); y = 22 + 80 * p; d = np.clip(np.exp(-(((xx - x) / s) ** 2 + ((yy - y) / s) ** 2)) + .3 * np.exp(-(np.abs(xx - x) / (s * 1.6) + ((yy - y) / .6) ** 2)) + .3 * np.exp(-(np.abs(yy - y) / (s * 1.6) + ((xx - x) / .6) ** 2)), 0, 1) * g; a = over(a, np.dstack([d * .92, d * .98, d, d]))
        return a
    F8 = [(q.uniform(0, 1), q.uniform(26, 102), q.uniform(.9, 1.5), q.uniform(0, 6)) for q in [np.random.RandomState(4)] for _ in range(11)]
    def rim(a, e):
        h, w = a.shape[:2]; u = np.minimum(np.arange(w) + .5, w - .5 - np.arange(w)) / e; v = np.minimum(np.arange(h) + .5, h - .5 - np.arange(h)) / e; return a * (np.clip(u, 0, 1)[None, :] * np.clip(v, 0, 1)[:, None])[..., None]
    S = Image.new('RGBA', (1024, 896), (0, 0, 0, 0)); I = grade([f'fly_{f:02d}' for f in range(FN)]); M = flyair()
    for f in range(FN): a = over(size(M[f][0], 256, 96), size(I[f], 256, 96)); a = over(a, size(M[f][1], 256, 96) * .75); put(S, rim(glints(a, f), 7), f % 4 * 256, f // 4 * 96)
    I = grade([f'burst_{f:02d}' for f in range(BN)]); M = burstair()
    for f in range(BN): a = over(size(M[f][0], 128, 128), size(I[f], 128, 128) * min(1, (BN - f) / 4)); a = over(a, size(M[f][1], 128, 128)); put(S, rim(a, 6), f % 8 * 128, 384 + f // 8 * 128)
    for i, a in enumerate(grade(['cling_0', 'cling_1'])): put(S, rim(size(a, 128, 96), 4), 128 * i, 640)
    for f, a in enumerate(chill()): put(S, rim(flakes(size(a, 128, 128), f), 8), 128 * f, 768)
    S.save(OUT, quality=84, alpha_quality=86, method=6); print(S.size, os.path.getsize(OUT)); bg = Image.new('RGBA', S.size, (52, 58, 40, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
