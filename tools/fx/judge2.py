#!/usr/bin/env python3
"""하늘의 심판: what a blade as long as a house does to the ground, self-made, rendered with Cycles. blender -b -P tools/fx/judge2.py -- <outdir> <rock dir> <mud dir> [n=a,b]
jf_0..7, jb_0..7: the ground broken into plates that are driven up and outward round the blade, near and far half · jd_0..13: stone and soil flung high · js_0..7: single stones. Uses the helpers of earth.py beside it"""
import os, sys
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'earth.py'), encoding='utf-8').read().split('# ---- roots')[0], 'earth', 'exec'))
ROCK, MUDD = BARK, MUD
def clip(P, a, n):   # the part of the polygon P on the side of the line through a where (p - a)·n < 0
    o = []
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]; u, v = (p - a) @ n, (q - a) @ n
        if u <= 0: o.append(p)
        if (u < 0) != (v < 0) and u != v: o.append(p + (q - p) * u / (u - v))
    return o
def plates(R=3.05):
    q = np.random.RandomState(14); S = []
    for n, r0, j in ((7, .36, .13), (11, .88, .24), (14, 1.55, .32), (17, 2.35, .26), (22, 3.15, .2)):
        o = q.uniform(0, 6.28)
        for i in range(n): a = o + (i + q.uniform(-.34, .34)) / n * math.tau; r = r0 + q.uniform(-j, j); S.append(np.array([math.cos(a) * r, math.sin(a) * r]))
    L = []
    for i, c in enumerate(S[:-22]):
        P = [np.array(p) for p in ((-4., -4.), (4., -4.), (4., 4.), (-4., 4.))]
        for k, d in enumerate(S):
            if k != i and P: P = clip(P, (c + d) / 2, d - c)
        if len(P) < 3: continue
        m = np.mean(P, 0); E = []
        for k in range(len(P)):   # torn, not cut: every edge broken into short runs
            a, b = P[k], P[(k + 1) % len(P)]; l = np.linalg.norm(b - a); n = max(1, int(l / .10)); nn = np.array([-(b - a)[1], (b - a)[0]]) / max(1e-6, l)
            for j in range(n): E.append(a + (b - a) * j / n + nn * q.normal() * .022 * (j > 0))
        E = np.array(E); E = m + (E - m) * (1 - .035 / max(.12, np.linalg.norm(E - m, axis=1).mean())); L.append((m, E, q.uniform(.16, .34), q.uniform(-.26, .26, 3), q.uniform(.55, 1.35), q.randint(1 << 30))) if np.linalg.norm(m) < 1.75 or q.rand() < .62 else None
    return L
PL = plates(); GR = (.34, .78, 1.06, 1.12, 1.07, 1.01, .99, .98)
def ground_up(s, k, near, mt, so):
    for m, E, th, j, w, sd in PL:
        r = np.linalg.norm(m); u = m / max(1e-6, r)
        if (m[1] < .0) != near: continue
        lift = math.radians(64) * (1 - sm(.15, 2.75, r)) * w * k; out = .30 * k * (1 - sm(.2, 2.4, r)); piv = (E @ u).max(); q = np.random.RandomState(sd); n = len(E); top = []
        for lvl in range(3): top += [np.array([*(m + (E - m) * (1 - .30 * lvl / 2 + q.normal(size=(n, 1)) * .03 * lvl))[i], -th * lvl / 2 * (1 + .25 * math.sin(i * 1.7 + sd % 7))]) for i in range(n)]
        V = top + [np.array([*m, .005]), np.array([*m, -th * 1.25])]; V = np.array(V); V[:n, 2] += q.normal(size=n) * .003
        ax = np.array([-u[1], u[0], 0.]); ca, sa = math.cos(lift), math.sin(lift); W_ = []
        for v in V:   # hinged at its outer edge, the side toward the blade thrown up
            p = v - np.array([*(u * piv), 0]); x = p[:2] @ u; t = p[:2] @ ax[:2]; z = p[2]; x2 = x * ca + z * sa; z2 = -x * sa + z * ca; z2 += j[0] * t * k * (1 - sm(.3, 2.8, r)) * 1.6; W_.append(np.array([*(u * (piv + x2 + out) + ax[:2] * t), z2 + .02 * k]))
        F = []; c0, c1 = 3 * n, 3 * n + 1
        for i in range(n): i2 = (i + 1) % n; F += [(i, i2, c0), (n + i, n + i2, i2, i), (2 * n + i, 2 * n + i2, n + i2, n + i), (2 * n + i2, 2 * n + i, c1)]
        uv = np.stack([V[:, 0] * .42 + V[:, 2] * .9, V[:, 1] * .42 + V[:, 2] * .6], 1); o = mesh(s, W_, F, uv, mt); o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons)); o.data.materials.append(so)
        for p in o.data.polygons: p.material_index = 0 if p.index % 4 == 0 else 1
    q = np.random.RandomState(33)
    for v in range(210):   # crumbs and broken stone lying between
        a = q.uniform(0, math.tau); d = .35 + abs(q.normal()) * 1.15; e = q.uniform(.02, .085) * (1 if v % 8 else 1.9); sd = q.randint(1 << 30); ro = q.uniform(0, 6, 3); y = d * math.sin(a); z = q.uniform(0, .22) * (1 - sm(.3, 2., d))
        if (y < 0) != near or d > 2.9: continue
        rock(s, (d * math.cos(a) * (.6 + .4 * min(1, k)), y * (.6 + .4 * min(1, k)), z * k), e * min(1, .3 + .7 * k), mt if v % 3 else so, sd, ro, .85)
def lamp(s, z, e, col=(1, .70, .30), r=.25):
    if e <= 0: return
    L = bpy.data.lights.new('p', 'POINT'); L.energy = e; L.color = col; L.shadow_soft_size = r; o = bpy.data.objects.new('p', L); o.location = (0, 0, z); s.collection.objects.link(o)
mats = lambda: (tile('rk', ROCK, (1, 1), (.80, .76, .70), .62, .55, .05), mud(val=.50, sat=.80, tint=(.82, .70, .58), bump=.05))
for nm, near in (('jf', True), ('jb', False)):
    for i in range(8):
        s = reset(64); ground(s); mt, so = mats(); ground_up(s, GR[i], near, mt, so); lamp(s, .35, (1100, 1300, 900, 560, 360, 240, 170, 120)[i]); camera(s, 6.4, 384, 272, .5, .55); go(s, f'{nm}_{i}')
q = np.random.RandomState(71); C = []
for v in range(230): a = q.uniform(0, math.tau); up = q.uniform(3.5, 12.5); sp = abs(q.normal()) * 1.5 * (1.25 - up / 14) + .2; C.append((a, sp, up, q.uniform(.02, .10) * (1 if v % 9 else 2.1), q.uniform(0, 6, 3), q.normal(size=3) * 8, q.randint(1 << 30), q.uniform(.1, .6), v % 3))
for f in range(14):
    s = reset(56); ground(s); mt, so = mats(); t = (f + .7) / 20; lamp(s, .5, 2600 * math.exp(-t * 7))
    for a, sp, up, r, ro, w, sd, d0, kd in C:
        z = .05 + up * t - 9.0 * t * t
        if z < -.05: continue
        d = d0 + sp * t; rock(s, (d * math.cos(a), d * math.sin(a), z), r * min(1, .5 + t * 6), so if kd else mt, sd, tuple(ro + w * t), .85)
    camera(s, 5.4, 304, 400, .5, 2.55); go(s, f'jd_{f}')
for f in range(8): s = reset(56); mt, so = mats(); rock(s, (0, 0, 0), .40, mt if f < 5 else so, 170 + f, (f, f * 2, 1), 1 if f % 2 else .7); camera(s, 1.05, 72, 72, .5); go(s, f'js_{f}')
print('JUDGE DONE')
