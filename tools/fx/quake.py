#!/usr/bin/env python3
"""어스퀘이크 (n_quake): the ground broken and driven up, self-made, rendered with Cycles. blender -b -P tools/fx/quake.py -- <outdir> <rock dir> <mud dir> [n=a,b]
qb_<v>_0..6 (v 0..5): a slab of the ground, soil above and bedrock below, that tips up out of a crack, step by step; no two of a size or a lean. The hole it leaves, its shadow and the soil broken off at its foot are in the picture · qs_0..5: single broken stones
In the light of the world and nearly without a colour: the game gives them that of the ground they come out of. Uses the helpers of earth.py beside it"""
import os, sys
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'earth.py'), encoding='utf-8').read().split('# ---- roots')[0], 'earth', 'exec'))
ROCK, MUDD = BARK, MUD
def box_uv(o, k):   # the scan laid on from the side each face looks to, so that it is stretched nowhere
    S = o.scale; l = o.data.uv_layers.active
    for p in o.data.polygons:
        n = [abs(p.normal[i]) / S[i] for i in range(3)]; a = n.index(max(n)); i, j = ((1, 2), (0, 2), (0, 1))[a]
        for q in p.loop_indices: v = o.data.vertices[o.data.loops[q].vertex_index].co; l.data[q].uv = (v[i] * S[i] * k + a * .37, v[j] * S[j] * k)
mats = lambda: (tile('rk', ROCK, (1, 1), (1, .98, .95), 1.25, .34, .05), mud(val=1.15, sat=.45, tint=(1, .96, .90), bump=.05))
#          long, wide, thick, lean (degrees), the way its raised edge looks (degrees; 270: at the viewer)
SLAB = ((2.5, 2.1, .30, 35, 128), (2.0, 1.9, .26, 52, 52), (2.3, 1.5, .26, 24, 250), (1.5, 1.6, .24, 60, 160), (1.6, 1.3, .20, 42, 305), (1.1, 1.05, .18, 30, 80))
STEP = (.14, .34, .56, .78, .95, 1.07, 1.)
def cutoff(o, z=-.004):   # what is under the ground goes: the ground itself only takes the shadows
    import bmesh
    bpy.context.view_layer.update(); b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True); b.to_mesh(o.data); b.free(); o.matrix_world.identity(); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1)
def outline(q, L, W, n=72):   # broken, not cut: a few long straight breaks with hard corners, small bites along them
    k = q.randint(6, 9); A = np.sort((np.arange(k) + q.uniform(-.34, .34, k)) * math.tau / k); C = np.array([[math.cos(a) * L / 2, math.sin(a) * W / 2] for a in A]) * q.uniform(.82, 1.12, (k, 1)); d = np.linalg.norm(np.roll(C, -1, 0) - C, axis=1); o = []
    for i in range(k):
        m = max(3, int(round(n * d[i] / d.sum()))); a, b = C[i], C[(i + 1) % k]; t = np.array([-(b - a)[1], (b - a)[0]]) / d[i]; w = np.cumsum(q.normal(size=m)) * .022; w -= np.linspace(0, w[-1], m)
        o += [a + (b - a) * j / m + t * (w[j] + q.normal() * .012) * (j > 0) for j in range(m)]
    return np.array(o)
def slab(s, v, f, mt, so, dk):
    L, W, T, lean, face = SLAB[v]; q = np.random.RandomState(500 + v); E = outline(q, L, W); n = len(E); R, K = 7, 9; k = STEP[f]; V, M = [], []
    g = q.normal(size=(6, 3)) * np.array([[2, 2, 0]] * 2 + [[5, 5, 0]] * 2 + [[11, 11, 0]] * 2); ph = q.uniform(0, 6, 6); am = np.array([.030, .030, .018, .018, .009, .009]); top = lambda x, y: float((np.sin(g[:, 0] * x + g[:, 1] * y + ph) * am).sum())
    from mathutils.geometry import delaunay_2d_cdt
    inside = lambda p: sum((E[i][1] > p[1]) != (E[i - 1][1] > p[1]) and p[0] < (E[i - 1][0] - E[i][0]) * (p[1] - E[i][1]) / (E[i - 1][1] - E[i][1]) + E[i][0] for i in range(n)) % 2
    X0 = [q.uniform(-1, 1, 2) * (L * .62, W * .62) for _ in range(900)]; G = [p for p in X0 if inside(p) and np.linalg.norm(E - p, axis=1).min() > .045][:380]; rim = [tuple(e) for e in E]
    co, _, fa, oc, _, _ = delaunay_2d_cdt([Vector(p) for p in rim + [tuple(p) for p in G]], [], [list(range(n))], 1, 1e-5); fr = [None] * n
    for k0, o0 in enumerate(oc):
        for i in o0:
            if i < n: fr[i] = k0
    V = [(p[0], p[1], top(*p) + q.normal() * .012 - (.03 if any(o < n for o in oc[k0]) else 0)) for k0, p in enumerate(co)]; F = [tuple(t) for t in fa]; I = [0] * len(F); m0 = len(V)   # the old top of the ground, uneven
    st = np.cumsum(q.normal(size=K + 1)) * .030; rough1 = q.normal(size=(K + 1, n)) * .020   # the side: beds of the rock, one standing out, the next drawn in
    for l in range(1, K + 1):
        t = l / K; V += [(*(E[i] * (1 - .16 * t ** 1.5 + st[l] + rough1[l, i] + .018 * math.sin(i * .9 + l * 2.1))), -T * t * (1 + .16 * math.sin(i * .37 + v) + .10 * math.sin(i * 1.1 + v * 2)) + q.normal() * .008) for i in range(n)]
    V.append((0, 0, -T * 1.08)); V = np.array(V); at = lambda l, i: fr[i % n] if l == 0 else m0 + (l - 1) * n + i % n
    for l in range(K):
        for i in range(n): F.append((at(l, i), at(l + 1, i), at(l + 1, i + 1), at(l, i + 1))); I.append(0 if l < 2 + (1.4 * math.sin(i * .31 + v) + q.uniform(-.8, .8)) else 1 if q.rand() > .10 else 0)
    for i in range(n): F.append((at(K, i + 1), at(K, i), len(V) - 1)); I.append(1)
    a = math.radians(face); u = np.array([math.cos(a), math.sin(a)]); w = np.array([-u[1], u[0]]); P = V[:, 0:2] @ np.stack([u, w], 1)   # it turns about the edge away from the raised one
    ro = q.uniform(0, 6); c, d = math.cos(ro), math.sin(ro); piv = P[:, 0].min() + .18 * L * .5; an = math.radians(lean) * k; x = P[:, 0] - piv; z = V[:, 2]; X = x * math.cos(an) - z * math.sin(an); Z = x * math.sin(an) + z * math.cos(an) - .05 + .10 * k; twist = (P[:, 1]) * math.sin(math.radians((-7, 9, 6, -10, 8, -6)[v])) * k; O = np.stack([(piv + X) * u[0] + P[:, 1] * w[0], (piv + X) * u[1] + P[:, 1] * w[1], Z + twist], 1)
    uv = np.stack([V[:, 0] * .42 + V[:, 2] * .9, V[:, 1] * .42 + V[:, 2] * .9], 1); o = mesh(s, O, F, uv, so); o.data.materials.append(mt); o.data.polygons.foreach_set('material_index', I); o.data.polygons.foreach_set('use_smooth', [False] * len(F)); cutoff(o)
    h = E * (.90 + .16 * np.sin(np.arange(n) * .55 + ph[0])[:, None] * np.sin(np.arange(n) * .23 + ph[1])[:, None] + .035 * q.normal(size=(n, 1))) * (.55 + .45 * min(1, k * 1.4)) + .05 * u; H = [(0, 0, .004)] + [(*p, .004) for p in h]; mesh(s, H, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], np.array(H)[:, :2], dk)   # the hole it came out of
    for c0 in range(170):   # soil and stones broken off: heaped along the edge it turns on, some of it on the slab's lower half, a little strewn about
        i = q.randint(n); e = E[i] * q.uniform(.86, 1.26) + q.normal(size=2) * .10; low = (e @ u) < piv + .45 * L * .5; r = q.uniform(.016, .060) * (1 if c0 % 8 else 2.1) * (1.25 if low else .8); sd = q.randint(1 << 30); rr = q.uniform(0, 6, 3)
        if low or c0 % 7 == 0: cutoff(rock(s, (*e, r * .35 + (.07 * q.rand() if low else 0)), r * min(1, .5 + k * .6), so if c0 % 5 else mt, sd, rr, .8))
for v in range(6):
    for f in range(7):
        if ONLY and f'qb_{v}_{f}' not in ONLY: continue
        s = reset(56); mt, so = mats(); dk = bpy.data.materials.new('dk'); dk.use_nodes = True; b = next(x for x in dk.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.0015, .001, .0008, 1); b.inputs['Roughness'].default_value = 1.; b.inputs['Specular IOR Level'].default_value = 0.
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True; min((o for o in s.collection.all_objects if o.type == 'LIGHT'), key=lambda o: o.data.energy).data.use_shadow = False; slab(s, v, f, mt, so, dk); camera(s, 4.2, 288, 232, .5, .35); go(s, f'qb_{v}_{f}')
for f in range(6): s = reset(48); mt, so = mats(); rock(s, (0, 0, 0), .40, mt if f < 4 else so, 300 + f, (f, f * 2, 1), 1 if f % 2 else .7); camera(s, 1.05, 72, 72, .5); go(s, f'qs_{f}')
print('QUAKE DONE')
