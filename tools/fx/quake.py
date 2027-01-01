#!/usr/bin/env python3
"""어스퀘이크 (n_quake): the ground broken and driven up, self-made, rendered with Cycles. blender -b -P tools/fx/quake.py -- <outdir> <rock dir> <mud dir> [n=a,b]
qp_<v>_0..7 (v 0..2): a patch of ground that breaks into plates, which are heaved up, lean and sink back askew · qk_0..5: blocks of the bedrock driven up through the soil · qs_0..5: single broken stones
qm_<v>_0..7: the same patches, white where the old top of the ground is and black where it is broken: there the game lets the real ground show
In the light of the world and nearly without a colour: the game gives them that of the ground they come out of. Uses the helpers of earth.py beside it"""
import os, sys
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'earth.py'), encoding='utf-8').read().split('# ---- roots')[0], 'earth', 'exec'))
ROCK, MUDD = BARK, MUD
def clip(P, a, n):
    o = []
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]; u, v = (p - a) @ n, (q - a) @ n
        if u <= 0: o.append(p)
        if (u < 0) != (v < 0) and u != v: o.append(p + (q - p) * u / (u - v))
    return o
def patch(v):   # plates of very different size along a break that runs across the patch, none of them on a ring
    q = np.random.RandomState(40 + v); ang = q.uniform(-.5, .5) + v * .9; d = np.array([math.cos(ang), math.sin(ang)]); nn = np.array([-d[1], d[0]]); S = []
    while len(S) < 26:
        a, b = q.uniform(-1.75, 1.75), q.normal() * .62; p = d * a + nn * (b + .28 * math.sin(a * 2.1 + v))
        if all(np.linalg.norm(p - o) > .20 + .22 * abs(b) for o in S): S.append(p)
    edge = [np.array([math.cos(a), math.sin(a)]) * q.uniform(2.0, 2.5) for a in np.linspace(0, math.tau, 19)[:-1]]; A = S + edge; L = []
    for i, c in enumerate(S):
        P = [np.array(p) for p in ((-4., -4.), (4., -4.), (4., 4.), (-4., 4.))]
        for k, o in enumerate(A):
            if k != i and P: P = clip(P, (c + o) / 2, o - c)
        if len(P) < 3: continue
        m = np.mean(P, 0); P = [p for p in P]; E = []
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]; l = np.linalg.norm(b - a); n = max(1, int(l / .07)); t = np.array([-(b - a)[1], (b - a)[0]]) / max(1e-6, l); ph = q.uniform(0, 6)
            for j in range(n): E.append(a + (b - a) * j / n + t * (q.normal() * .016 + .03 * math.sin(j / n * 7 + ph)) * (j > 0))
        E = np.array(E); r = np.linalg.norm(E - m, axis=1).mean()
        if r > .62: E = m + (E - m) * .62 / r
        E = m + (E - m) * (1 - .03 / max(.1, r)); off = (m @ nn); w = math.exp(-(off / .75) ** 2) * (1 - .5 * sm(1.1, 1.9, abs(m @ d)))
        if w < .16 or q.rand() < .08: continue
        L.append(dict(m=m, E=E, th=q.uniform(.12, .26), up=w * q.uniform(.25, 1.), ax=nn * np.sign(off or 1) + q.normal(size=2) * .35, lean=w * q.uniform(.25, .85), late=q.uniform(0, .5), sd=q.randint(1 << 30), rk=q.rand() < .55))
    return L
UP = (.22, .62, 1.0, 1.10, .96, .74, .55, .46)
def plates(s, L, f, mt, so):
    for e in L:
        k = np.interp(f - e['late'], range(8), UP, left=.05); m, E, n = e['m'], e['E'], len(e['E']); u = e['ax'] / np.linalg.norm(e['ax']); q = np.random.RandomState(e['sd']); piv = ((E - m) @ u).max(); an = e['lean'] * k * (1.0 if f < 4 else 1.15); V = []
        for lv in range(4): V += [np.array([*(m + (E - m) * (1 - .24 * lv / 3 + (q.normal(size=(n, 1)) * .035 * min(1, lv))))[i], -e['th'] * lv / 3 * (1 + .3 * math.sin(i * 1.3 + e['sd'] % 7))]) for i in range(n)]
        V += [np.array([*m, .012]), np.array([*m, -e['th'] * 1.2])]; V = np.array(V); V[:n, 2] += q.normal(size=n) * .010; ca, sa = math.cos(an), math.sin(an); O = []
        for v in V: p = v[:2] - m; x = p @ u - piv; t = np.array([-u[1], u[0]]) @ p; O.append([*(m + u * (piv + x * ca + v[2] * sa * .9) + np.array([-u[1], u[0]]) * t), -x * sa + v[2] * ca + .16 * e['up'] * k])
        F = []; c0, c1 = 4 * n, 4 * n + 1
        for i in range(n):
            j = (i + 1) % n; F += [(i, j, c0)] + [((l + 1) * n + i, (l + 1) * n + j, l * n + j, l * n + i) for l in range(3)] + [(3 * n + j, 3 * n + i, c1)]
        uv = np.stack([V[:, 0] * .36 + V[:, 2] * 1.1, V[:, 1] * .36 + V[:, 2] * .8], 1); o = mesh(s, O, F, uv, mt if e['rk'] or MASK else so); o.data.materials.append(so if e['rk'] or MASK else mt); o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
        for p in o.data.polygons: p.material_index = (p.index % 5 > 0) if MASK else (1 if p.index % 5 > 2 else 0)
    q = np.random.RandomState(7); k = min(1, f / 2)
    for v in range(150):   # crumbs along the break
        e = L[q.randint(len(L))]; p = e['m'] + q.normal(size=2) * .30; r = q.uniform(.012, .05) * (1 if v % 9 else 1.9); sd = q.randint(1 << 30); ro = q.uniform(0, 6, 3); rock(s, (*p, r * .3 + .10 * e['up'] * k * q.rand()), r * (.3 + .7 * k), so if v % 3 or MASK else mt, sd, ro, .8)
MASK = 0
def flat(n, v): m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (v, v, v, 1); L.new(e.outputs[0], next(x for x in N if x.type == 'OUTPUT_MATERIAL').inputs[0]); return m
def box_uv(o, k):   # the scan laid on from the side each face looks to, so that it is stretched nowhere
    S = o.scale; l = o.data.uv_layers.active
    for p in o.data.polygons:
        n = [abs(p.normal[i]) / S[i] for i in range(3)]; a = n.index(max(n)); i, j = ((1, 2), (0, 2), (0, 1))[a]
        for q in p.loop_indices: v = o.data.vertices[o.data.loops[q].vertex_index].co; l.data[q].uv = (v[i] * S[i] * k + a * .37, v[j] * S[j] * k)
mats = lambda: (tile('rk', ROCK, (1, 1), (1, .98, .95), 1.25, .34, .05), mud(val=1.15, sat=.45, tint=(1, .96, .90), bump=.05))
for v in range(3):
    L = patch(v)
    for f in range(8):
        s = reset(48); ground(s); mt, so = mats(); plates(s, L, f, mt, so); camera(s, 4.4, 304, 208, .5, .12); go(s, f'qp_{v}_{f}')
        MASK = 1; s = reset(12); s.cycles.use_denoising = False; ground(s); plates(s, L, f, flat('a', 1.), flat('b', 0.)); camera(s, 4.4, 304, 208, .5, .12); go(s, f'qm_{v}_{f}'); MASK = 0
for v in range(6):
    s = reset(64); ground(s); mt, so = mats(); q = np.random.RandomState(90 + v); H = (1.9, 1.35, 2.3, 1.0, 1.6, 1.2)[v]
    for b in range(q.randint(2, 4)):   # two or three blocks that broke from one another, the first the tallest
        h = H * (1 if b == 0 else q.uniform(.35, .65)); w = h * q.uniform(.24, .34) + .10; o = rock(s, (0 if b == 0 else q.uniform(.30, .55) * (1 if b % 2 else -1), q.uniform(-.12, .12) - .10 * b, h * .28), 1., mt, 200 + v * 9 + b, (0, 0, 0), 1.); o.scale = (w * 1.15, w * .85, h * .62); box_uv(o, .55); o.rotation_euler = (q.normal() * .12, (.20 + .22 * q.rand()) * (1 if (v + b) % 2 else -1), q.uniform(0, 6)); o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    for c in range(70): a = q.uniform(0, math.tau); d = .28 + abs(q.normal()) * .34; r = q.uniform(.015, .085) * (1 if c % 7 else 1.6); rock(s, (d * math.cos(a), d * math.sin(a) * .9, r * .35), r, so if c % 3 else mt, q.randint(1 << 30), q.uniform(0, 6, 3), .8)
    camera(s, 2.5, 208, 256, .5, .95); go(s, f'qk_{v}')
for f in range(6): s = reset(48); mt, so = mats(); rock(s, (0, 0, 0), .40, mt if f < 4 else so, 300 + f, (f, f * 2, 1), 1 if f % 2 else .7); camera(s, 1.05, 72, 72, .5); go(s, f'qs_{f}')
print('QUAKE DONE')
