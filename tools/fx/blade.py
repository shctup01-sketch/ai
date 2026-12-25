#!/usr/bin/env python3
"""The mage's 프로스트 블레이드, self-made: curved blades of ice whirling round a freezing wind. Ice: Cycles (helpers from bliz.py), wind: our own ray-marched mist.
python tools/fx/blade.py <dir> ice0 | ice1 | ice2 | pack     the ice parts may run side by side; pack -> rpg/fx/blade.webp (1280 x 864)
12 frames of 320 x 288, four a row: one whole turn, a loop; 53 px a metre, the ground's middle at (160, 212)"""
import sys, os, math
D, PART = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(D, exist_ok=True)
if PART != 'pack':
    sys.argv = ['bliz.py', D, 'none']; os.environ.setdefault('SMP', '40'); exec(open(os.path.join(HERE, 'bliz.py'), encoding='utf-8').read().replace('os.path.abspath(__file__)', repr(os.path.join(HERE, 'bliz.py'))))
N, W, H, PX, GY = 12, 320, 288, 53, 212
if PART != 'pack':
    sc = reset(); sc.cycles.max_bounces = 8; mt = ice(.4); r = np.random.RandomState(7); root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
    def sabre(R, z, L, w, th0, tilt, rise):                                        # a crescent of ice lying along its orbit: needle point ahead, broad belly, tapering heel; the edge looks outward
        n = 22; V = []; F = []; C = []
        for i in range(n):
            u = i / (n - 1); a = th0 + u * L / R; q = (u / .62) ** .75 if u < .62 else (1 - (u - .62) / .38) ** 1.25; q = max(q, .02) * w * (1 + .10 * math.sin(i * 2.3 + th0 * 5)); rr = R - .16 * L * (2 * u - 1) ** 2 + .1 * L; zz = z + rise * u; e = np.array([math.cos(a), math.sin(a), 0]); up = np.array([0, 0, 1.0]); o = e * math.cos(tilt) + up * math.sin(tilt); t = -e * math.sin(tilt) + up * math.cos(tilt); c = e * rr + up * zz
            for p in (c + o * q, c + t * q * .20, c - o * q * .42, c - t * q * .20): V.append(tuple(p))
            for k in (1.0, .45, .30, .45): C.append((.12 + .72 * k * k, .38 + .54 * k, .72 + .28 * k))
        for i in range(n - 1): F += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        F += [(3, 2, 1, 0), tuple((n - 1) * 4 + k for k in range(4))]; o = mesh(sc, 's', V, F, {'col': np.clip(np.array(C), 0, 1)}, mt, False); o.parent = root
    for j in range(4): sabre(r.uniform(2.10, 2.32), r.uniform(.16, .34), r.uniform(1.9, 2.4), r.uniform(.22, .30), j * 1.571 + r.uniform(-.25, .25), r.uniform(-.05, .25), r.uniform(0, .15))      # skimming the ground, as far as it cuts
    for j in range(4): sabre(r.uniform(.95, 1.15), r.uniform(.75, 1.15), r.uniform(1.1, 1.4), r.uniform(.17, .24), .5 + j * 1.571 + r.uniform(-.2, .2), r.uniform(-.5, 0), r.uniform(.1, .4))
    for j in range(5): sabre(r.uniform(1.35, 1.55), r.uniform(1.40, 1.75), r.uniform(1.4, 1.9), r.uniform(.21, .29), j * 1.257 + r.uniform(-.2, .2), r.uniform(-.7, -.2), r.uniform(.1, .4))
    for j in range(5): sabre(r.uniform(1.75, 1.98), r.uniform(2.15, 2.45), r.uniform(1.6, 2.1), r.uniform(.20, .30), .3 + j * 1.257 + r.uniform(-.2, .2), r.uniform(-.8, -.3), r.uniform(.05, .3))
    for j in range(26):                                                             # splinters carried round with them
        a = r.uniform(0, 6.283); z = r.uniform(.1, 2.5); R = (.95 + .36 * z) * r.uniform(.8, 1.2); o = spike(sc, mt, r, r.uniform(.14, .34), r.uniform(.02, .04), (0, 0, 0), 0, 0); o.parent = root; o.matrix_world = Matrix.Translation((R * math.cos(a), R * math.sin(a), z)) @ Vector((-math.sin(a), math.cos(a), r.uniform(-.3, .3))).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for f in range(-1, N + 2): root.rotation_euler = (0, 0, f / N * 2 * math.pi); root.keyframe_insert('rotation_euler', frame=f)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .32; lights(sc, True); camera(sc, W / PX, W * 2, H * 2); sc.camera.location = sc.camera.location + sc.camera.matrix_world.to_3x3() @ Vector((0, (GY - H / 2) / PX, 0)); K = int(PART[3:])
    for f in range(K * 4, K * 4 + 4): sc.frame_set(f); sc.render.filepath = f'{D}/ice_{f:02d}.png'; bpy.ops.render.render(write_still=True)
else:
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter as gf, map_coordinates
    src = open(os.path.join(HERE, 'frost.py'), encoding='utf-8').read(); i = src.index('    def grade('); j = src.index('    def mist('); exec('\n'.join(l[4:] for l in src[i:j].split('\n')))
    P = .5; ca, sa = math.cos(P), math.sin(P); r = np.random.RandomState(5); NT, NR, NZ = 192, 48, 56
    def field(s): a = gf(r.normal(size=(NT, NR, NZ)), s, mode=('wrap', 'nearest', 'nearest')); return a / a.std()
    n = field((12, 1.6, 1.8)) * 1.0 + field((7, .9, 1.0)) * .75 + field((3, .6, .6)) * .35                                     # long threads drawn out by the turning
    def wind(f):                                                                    # -> (behind the axis, before it), colour multiplied by its cover
        S = 64; x = (np.arange(W // 2) + .5) * 2 / PX - W / PX / 2; v = (GY - (np.arange(H // 2) + .5) * 2) / PX; t = (np.arange(S) + .5) / S * 6.4 - 3.2; X, V, T = np.meshgrid(x, v, t, indexing='ij'); y = V * sa + T * ca; z = V * ca - T * sa; R = np.hypot(X, y) + 1e-4; th = np.arctan2(y, X) - 2 * math.pi * f / N + z * 1.1 - np.log(R + .3) * 1.5
        q = map_coordinates(n, [(th / 6.2832 * NT) % NT, np.clip(R / 3.2 * NR, 0, NR - 1), np.clip(z / 3.6 * NZ, 0, NZ - 1)], order=1, mode='wrap'); wall = .72 + .12 * z + .125 * z * z
        env = np.exp(-((R - wall) / (.20 + .13 * wall)) ** 2) * np.clip(z / .15, 0, 1) * np.clip((2.9 - z) / .8, 0, 1) + .55 * np.exp(-((z - .12) / .16) ** 2) * np.clip((2.75 - R) / .8, 0, 1) * (z > 0); d = np.clip(q * .85 - .10, 0, 2.4) * env * 1.15
        dt = 6.4 / S; lit = np.clip(.55 + .22 * z + .25 * np.clip(q * .4, -1, 1), 0, 1); c = np.array([.42, .70, 1.0]) + lit[..., None] * np.array([.42, .26, 0]); out = []
        for sl in (slice(S // 2, S), slice(0, S // 2)):                              # T grows away from the eye
            a = 1 - np.exp(-d[:, :, sl] * dt); tr = np.cumprod(np.concatenate([np.ones(a.shape[:2] + (1,)), 1 - a[:, :, :-1]], 2), 2); w = a * tr; A = w.sum(2); L = (c[:, :, sl] * w[..., None]).sum(2); out.append(np.dstack([L, A]).transpose(1, 0, 2))
        return out
    size = lambda a, w, h: np.clip(np.dstack([np.asarray(Image.fromarray(a[..., k].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for k in range(4)]), 0, 1)
    over = lambda u, a: a + u * (1 - a[..., 3:])
    S = Image.new('RGBA', (W * 4, H * 3), (0, 0, 0, 0)); I = grade([f'ice_{f:02d}' for f in range(N)])
    for f in range(N):
        b, q = wind(f); a = over(over(size(b, W, H), size(I[f], W, H)), size(q, W, H) * .62); u = np.minimum(np.arange(W) + .5, W - .5 - np.arange(W)) / 10; v = np.minimum(np.arange(H) + .5, H - .5 - np.arange(H)) / 10; a = a * (np.clip(u, 0, 1)[None, :] * np.clip(v, 0, 1)[:, None])[..., None]
        k = np.maximum(a[..., 3:], 1e-3); S.paste(Image.fromarray((np.clip(np.dstack([a[..., :3] / k, a[..., 3]]), 0, 1) * 255).astype(np.uint8), 'RGBA'), (f % 4 * W, f // 4 * H))
    OUT = os.path.join(HERE, '../../rpg/fx/blade.webp'); S.save(OUT, quality=80, alpha_quality=80, method=6); print(S.size, os.path.getsize(OUT)); bg = Image.new('RGBA', S.size, (52, 58, 40, 255)); bg.alpha_composite(S); bg.convert('RGB').save(f'{D}/look.png')
