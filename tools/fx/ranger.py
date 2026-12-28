#!/usr/bin/env python3
"""Wood, feather, iron and ice for the ranger's skills, self-made, rendered with Cycles. python tools/fx/ranger.py <outdir> [what ...]
arr_0..2.png: a hunting arrow, a blue-fletched war arrow, an arrow headed with ice (point to the right) · trap_0..5.png: iron jaws, open to shut · crown_0..5.png: ice bursting out of the ground · ward.png: the frost trap lying in wait · fea_0..7.png: a feather turning over"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grace.py'), encoding='utf-8').read().split("\nif 'lot' in W2")[0]; W3 = sys.argv[2:] or ['arr', 'trap', 'crown', 'ward', 'fea']; exec(src)
def crystal(sc, p, d, L, r, seed, mt, k=6):   # one ice crystal from p along d
    R = np.random.RandomState(seed); d = np.array(d, float); d /= np.linalg.norm(d); u = np.cross(d, (.31, .2, .93) if abs(d[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); V = []; tl = R.uniform(.66, .8)
    for h, q in ((0, .72), (.30, 1.0), (tl, .74)): V += [tuple(np.array(p) + d * L * (h + R.uniform(-.03, .03)) + (u * math.cos(a) + w * math.sin(a)) * r * q * R.uniform(.85, 1.12)) for a in [(i + R.uniform(-.2, .2)) / k * math.tau for i in range(k)]]
    V.append(tuple(np.array(p) + d * L + u * r * .2)); F = [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(2) for i in range(k)] + [(2 * k + i, 2 * k + (i + 1) % k, 3 * k) for i in range(k)]; t = np.array([0] * k + [.3] * k + [tl] * k + [1.]); c = np.stack([.20 + .55 * t, .46 + .42 * t, .78 + .2 * t], 1); o = mesh(sc, 'i', V, F, {'col': c, 'hot': np.stack([.10 + .4 * t ** 3, .28 + .4 * t ** 3, .55 + .4 * t ** 2], 1) * .34}, mt, False); m = o.modifiers.new('b', 'BEVEL'); m.width = r * .07; m.segments = 1; return o
def iron(rust, seed, base):   # metal() for tubes, which carry no colour of their own
    m = metal(rust, seed, 0, base); L = m.node_tree.links
    for l in [l for l in L if l.from_node.type == 'ATTRIBUTE' and l.to_node.type == 'MIX']: k = l.to_socket; L.remove(l); k.default_value = (1, 1, 1, 1)
    return m
def vane(sc, L, w, at, rot, ca, cb, mt, curl=.0):   # half a feather: barbs swept back, split here and there; ca the root colour, cb the tip, dark bars across
    n, m = 90, 14; U, V = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); r = np.random.RandomState(int(rot * 100) % 97); sp = 1 - .10 * (r.rand(n) > .9)[None, :] * V; wd = w * np.sin(np.pi * np.clip(U * .93 + .06, 0, 1) ** .7) ** .6 * sp; x = at + U * L - V * w * .75; y = V * wd; z = .10 * w * V ** 2 + curl * V ** 2; bar = np.clip(np.sin(U * 30 + V * 2.4) * 1.6, 0, 1) * .55; fine = .86 + .14 * np.sin((U * n) * 2.1); c = ((np.array(ca) * (1 - V[..., None]) + np.array(cb) * V[..., None]) * (1 - bar)[..., None] * fine[..., None]).reshape(-1, 3); Y = y * math.cos(rot) - z * math.sin(rot); Z = y * math.sin(rot) + z * math.cos(rot); return mesh(sc, 'v', np.stack([x, Y, Z], -1).reshape(-1, 3).tolist(), grid(n, m).tolist(), {'col': c, 'hot': np.zeros((n * m, 3))}, mt)
if 'arr' in W3:
    for i in range(3):
        sc = reset(); wd = plain(.42, ((.34, .19, .09), (.20, .12, .07), (.30, .40, .52))[i], 0); sn = plain(.7, (.72, .62, .42), 0); st = metal(.12, 3 + i, 0, (.62, .66, .72)); sk = iron(.12, 3 + i, (.62, .66, .72)); dk = plain(.5, (.05, .035, .02), 0); n = 40; tube(sc, [(-.60 + 1.02 * j / n, 0, .001 * math.sin(j * .4)) for j in range(n + 1)], .0155, wd); tube(sc, [(-.622, 0, 0), (-.585, 0, 0)], .021, dk)
        for x0 in (-.565, -.300, .385): [tube(sc, [(x0 + j * .008, .017 * math.cos(a), .017 * math.sin(a)) for a in np.linspace(0, math.tau, 14)], .0045, sn) for j in range(6)]
        fm, _ = material(0, False, .8); A = (((.62, .55, .44), (.93, .90, .82)), ((.10, .26, .52), (.55, .80, 1.0)), ((.42, .66, .86), (.95, .99, 1.0)))[i]; [vane(sc, .25, .082, -.545, a, A[0], A[1], fm, .01) for a in (math.pi / 2 - .5, math.pi + .35, -.25 - math.pi / 2 + .2)]
        if i < 2:   # a leaf broadhead with a ridge
            m_ = 60; U, V = np.meshgrid(np.linspace(0, 1, m_), np.linspace(-1, 1, 21)); w = (.066 + .012 * i) * np.where(U < .22, sm(-.06, .22, U), np.clip((1 - U) / .78, 0, 1) ** .72); x = .42 + U * .235 - (np.abs(V) ** 2) * .05 * (1 - U) ** 2; z = V * w
            for s in (-1, 1): mesh(sc, 'h', np.stack([x, s * .017 * (1 - np.abs(V)) * (1 - U) ** .5, z], -1).reshape(-1, 3).tolist(), (grid(m_, 21) if s < 0 else grid(m_, 21)[:, ::-1]).tolist(), {'col': white(m_ * 21) * (.8 + .5 * np.abs(V.reshape(-1, 1)) ** 4), 'hot': np.zeros((m_ * 21, 3))}, st)
            tube(sc, [(.36, 0, 0), (.45, 0, 0)], [.026, .016], sk)
        else:
            mt = glass(None, 1.0, .30, .08); crystal(sc, (.37, 0, 0), (1, 0, 0), .30, .062, 5, mt); [crystal(sc, (.36 - .02 * abs(a), 0, 0), (math.cos(a), -.25, math.sin(a)), .15, .030, int(a * 10) + 40, mt) for a in (.75, -.75, 1.9, -1.9)]; [crystal(sc, (.25 - .11 * j, 0, .0), (.5, -.3, s), .05, .014, 60 + j, mt) for j in range(4) for s in (1, -1)]
        studio(sc, 1.1); light(sc, (-.2, -.7, .7), 1.6, (1, .97, .9), 4); camera(sc, 1.34, 320, 56, 0); sc.camera.location += Vector((.02, 0, 0)); go(sc, f'arr_{i}')
if 'trap' in W3:
    for f in range(6):
        sc = reset(); r = np.random.RandomState(1); a0 = (.10, .28, .72, 1.18, 1.42, 1.46)[f]; mt = iron(.62, 11, (.50, .50, .53)); br = iron(.25, 12, (.74, .75, .80)); pt = metal(.35, 12, 0, (.7, .7, .75)); R = .62; O = mathutils_ = None
        for s in (-1, 1):
            P = [(R * math.cos(t), R * math.sin(t) * math.cos(a0) * s, .05 + R * math.sin(t) * math.sin(a0)) for t in np.linspace(.03, math.pi - .03, 40)]; tube(sc, P, .036, mt)
            for t in np.linspace(.26, math.pi - .26, 11):   # teeth stand up from the jaw when it lies open, and mesh when it is shut
                b = np.array([R * math.cos(t), R * math.sin(t) * math.cos(a0) * s, .05 + R * math.sin(t) * math.sin(a0)]); n_ = np.array([-.22 * math.cos(t), -math.sin(a0) * s, math.cos(a0)]); w = .16 + .03 * r.uniform(-1, 1); tube(sc, [tuple(b), tuple(b + n_ * w * .55), tuple(b + n_ * w)], [.034, .022, .001], br)
            tube(sc, [(s * (R + .02), 0, .04), (s * (R + .17), 0, .10 - .05 * a0), (s * (R + .40), 0, .03)], [.05, .065, .05], mt); tube(sc, [(s * (R + .16), -.13, .04), (s * (R + .16), .13, .04)], .03, mt)
        tube(sc, [(-R - .06, 0, .02), (R + .06, 0, .02)], .045, mt); tube(sc, [(0, -.42, .015), (0, .42, .015)], .035, mt)
        c = np.linspace(0, math.tau, 33)[:-1]; pz = .11 - .05 * min(1, f); V = [(.17 * math.cos(a), .17 * math.sin(a), z) for z in (pz - .03, pz) for a in c]; mesh(sc, 'pl', V, [tuple(range(32, 64))] + [(i, (i + 1) % 32, 32 + (i + 1) % 32, 32 + i) for i in range(32)], {'col': white(64) * .9, 'hot': np.zeros((64, 3))}, pt, False)
        for j in range(9):   # its chain, run out to one side
            x, y, ang = -.62 - .085 * j, -.10 - .055 * j + .05 * math.sin(j * 1.3), .55 + .3 * math.sin(j); L = [(x + .062 * math.cos(q) * math.cos(ang) - .032 * math.sin(q) * math.sin(ang), y + .062 * math.cos(q) * math.sin(ang) + .032 * math.sin(q) * math.cos(ang) * (.4 if j % 2 else 1), .03 + (.03 * math.sin(q) if j % 2 else 0)) for q in np.linspace(0, math.tau, 13)[:-1]]; tube(sc, L, .013, mt, True)
        studio(sc, .95); light(sc, (-.4, -.5, .9), 2.0, (1, .95, .85), 5); camera(sc, 2.5, 192, 128, .5); sc.camera.location += Vector((-.10, 0, .20)); go(sc, f'trap_{f}')
if 'crown' in W3 or 'ward' in W3:
    def stand(sc, k=1.): world(sc, (.45, .62, .85), .45 * k); light(sc, SUN, 3.2, (1, .98, .95)); light(sc, (.7, -.3, .4), 1.6, (.5, .75, 1), 12)
    if 'crown' in W3:
        for f in range(6):
            sc = reset(); sc.cycles.samples = 56; sc.cycles.max_bounces = 9; r = np.random.RandomState(7); g = (.30, .72, 1.02, 1.06, 1.05, 1.04)[f]; mt = glass(None, 1.0, .35, .07)
            for i in range(34):
                az = i * 2.39996; rad = .10 + .95 * math.sqrt(i / 34); L = (1.45 - .62 * rad) * r.uniform(.72, 1.15) * min(1.1, g * (1.25 - .35 * rad)); tilt = .22 + .78 * rad; crystal(sc, (rad * .82 * math.cos(az), rad * .82 * math.sin(az), -.08), (math.sin(tilt) * math.cos(az), math.sin(tilt) * math.sin(az), math.cos(tilt)), max(.12, L), .115 * (1.15 - .4 * rad) * r.uniform(.8, 1.2), i, mt)
            stand(sc); camera(sc, 3.5, 288, 224, .5); sc.camera.location += Vector((0, 0, .42)); go(sc, f'crown_{f}')
    if 'ward' in W3:
        sc = reset(); sc.cycles.samples = 56; sc.cycles.max_bounces = 9; r = np.random.RandomState(9); mt = glass(None, 1.0, .35, .08); n = 300; q = noise2(31); X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); D = np.hypot(X, Y); A = np.arctan2(Y, X); six = np.abs(((A / math.tau * 6) % 1) - .5) / 6 * math.tau; edge = .86 + .07 * np.sin(A * 6 + 1) + .05 * np.sin(A * 13); z = .05 * (1 - sm(edge - .10, edge, D)) + .02 * fbm(q, X * 3, Y * 3, 4)
        arm = np.exp(-(((math.pi / 6 - six) * D) / .018) ** 2) * (D < .74) ; br_ = sum(np.exp(-((np.abs((math.pi / 6 - six) * D) - (D - d0) * .62) / .016) ** 2) * (D > d0) * (D < d0 + .16) for d0 in (.24, .42, .58)); rg = np.exp(-((D - .76) / .014) ** 2) + np.exp(-((D - .20) / .012) ** 2); ln = np.clip(arm + br_ + rg, 0, 1); col = np.stack([.34 + .4 * ln, .58 + .35 * ln, .84 + .15 * ln], -1); hot = ln[..., None] * np.array([.45, .8, 1.]) * .9; F = grid(n, n); k = D.ravel()[F].max(1) < .99; keep = (D < edge).ravel()[F].all(1); mesh(sc, 'd', np.stack([X, Y, z], -1).reshape(-1, 3).tolist(), F[k & keep].tolist(), {'col': col.reshape(-1, 3), 'hot': hot.reshape(-1, 3)}, mt)
        for i in range(18): a = (i + r.uniform(-.25, .25)) / 18 * math.tau; crystal(sc, (.86 * math.cos(a), .86 * math.sin(a), -.03), (.55 * math.cos(a), .55 * math.sin(a), 1), r.uniform(.16, .36) * (1.25 if i % 3 == 0 else 1), r.uniform(.045, .07), 80 + i, mt)
        stand(sc, 1.2); camera(sc, 2.5, 224, 136, .5); sc.camera.location += Vector((0, 0, .08)); go(sc, 'ward')
if 'fea' in W3:
    for f in range(8):
        sc = reset(); fm, _ = material(0, False, .75); t = f / 8 * math.tau; q = plain(.5, (.80, .74, .62), 0); V = [vane(sc, 1.0, w, -.42, a, (.62, .54, .42), (1.0, .99, .94), fm, .02) for w, a in ((.17, 0), (.12, math.pi))]; O = V + [tube(sc, [(-.72 + 1.3 * j / 30, 0, 0) for j in range(31)], [.016 * (1 - j / 34) for j in range(31)], q)]
        from mathutils import Matrix
        M_ = Matrix.Rotation(.5 + .5 * math.sin(t), 4, 'Y') @ Matrix.Rotation(1.57 + t, 4, 'X')
        for o in O:
            if o.type == 'MESH':
                for v in o.data.vertices: v.co.z += .22 * (v.co.x ** 2)
            o.matrix_world = M_
        world(sc, (.8, .85, .9), 1.5); light(sc, SUN, 3.6, (1, .97, .9)); light(sc, (.5, -.8, .3), 2.0, (1, 1, 1), 20); camera(sc, 1.6, 104, 104, .2); go(sc, f'fea_{f}')
