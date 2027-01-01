#!/usr/bin/env python3
"""어스퀘이크 (n_quake): the ground broken and driven up, self-made, rendered with Cycles. blender -b -P tools/fx/quake.py -- <outdir> <rock dir> <mud dir> <paving dir, from quake_paving.py> <picture of the grass> [n=a,b]
st_<v>_<f>: a piece of the paving, lifted step by step (v 0..5, f 0..6). It is the floor's own scan, broken off along its joints and through a stone or two; below the stones their bed of earth
so_<v>_<f>: a piece of bare earth · gr_<v>_<f>: what grows on that piece, turf and torn roots, to be laid over so_ where the ground is green
rs_, ro_: the upper edge alone, white on black, for the night · qs_0..5: single broken stones
The hole a piece leaves, its shadow and the crumbs at its foot are in the picture. Uses the helpers of earth.py beside it"""
import os, sys
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'earth.py'), encoding='utf-8').read().split('# ---- roots')[0], 'earth', 'exec'))
ROCK, MUDD = BARK, MUD; PAVE, GRASS = A[3:5]
TM = 25 / 4 / math.sqrt(2); PX = TM / 512   # the scan is as large here as on the floor itself, and lies as there, at 45 degrees
#        the piece in the scan (512 wide, y down); 1 after a point: from there to the next it is broken through the stone
STONE = (((152, 3), (333, 3), (334, 103), (392, 104), (391, 206, 1), (304, 199, 1), (262, 166, 1), (226, 171, 1), (196, 143, 1), (116, 158), (115, 104), (152, 103)),
         ((255, 210), (459, 210), (460, 262, 1), (424, 274, 1), (402, 309), (338, 312), (338, 356, 1), (303, 372, 1), (288, 410), (216, 410), (216, 313), (255, 309)),
         ((36, 210), (253, 210), (253, 310), (215, 313), (215, 392, 1), (170, 404, 1), (140, 380, 1), (90, 388), (90, 313), (36, 309)),
         ((216, 314), (338, 314), (338, 410), (378, 413), (378, 462, 1), (349, 480, 1), (331, 511), (239, 511), (239, 413, 1), (232, 372, 1), (216, 350)),
         ((334, 3), (437, 3), (505, 3, 1), (520, 40, 1), (497, 72, 1), (508, 103), (512, 104, 1), (500, 160, 1), (452, 172, 1), (440, 206, 1), (394, 198), (394, 104), (334, 103)),
         ((40, 210), (170, 210), (170, 262, 1), (143, 276, 1), (132, 306), (74, 306, 1), (66, 270, 1), (40, 252)))
#        long straight tears with hard corners, in metres
SOIL = (((-1.10, -.60), (-.30, -.85), (.70, -.70), (1.15, -.35), (1.04, .22), (1.12, .70), (.20, .62), (-.25, .85), (-1.00, .55)),
        ((-.90, -.35), (-.20, -.75), (.85, -.62), (.95, .10), (.72, .55), (-.10, .70), (-.75, .45)),
        ((-.60, -1.10), (.35, -1.20), (.62, -.40), (.54, .30), (.66, 1.00), (-.10, 1.15), (-.55, .60), (-.45, -.20)),
        ((-.80, -.50), (.10, -.72), (.80, -.50), (.74, .05), (.90, .40), (.20, .66), (-.50, .50)),
        ((-.70, -.35), (.10, -.60), (.72, -.30), (.60, .40), (-.20, .55), (-.75, .25)),
        ((-.50, -.25), (.20, -.45), (.52, -.10), (.42, .35), (-.20, .40)))   # x: toward the edge that rises
#        thick, lean (degrees), the way its raised edge looks (degrees; 270: at the viewer)
LIE = (((.30, 33, 135), (.28, 46, 45), (.26, 14, 225), (.27, 52, 142), (.25, 15, 315), (.22, 30, 52)),
       ((.44, 32, 168), (.42, 40, 12), (.40, 20, 236), (.40, 46, 196), (.36, 26, 322), (.32, 32, 60)))   # the paving, the earth
STEP = (.14, .34, .56, .78, .95, 1.07, 1.)
def cutoff(o, z=-.004):   # what is under the ground goes: the ground itself only takes the shadows
    import bmesh
    bpy.context.view_layer.update(); b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True); b.to_mesh(o.data); b.free(); o.matrix_world.identity(); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o.scale = (1, 1, 1); return o
_pic = {}
def pic(f):   # rows from the top
    if f not in _pic: i = bpy.data.images.load(f); a = np.zeros(i.size[0] * i.size[1] * 4, 'f4'); i.pixels.foreach_get(a); _pic[f] = a.reshape(i.size[1], i.size[0], 4)[::-1].copy(); bpy.data.images.remove(i)
    return _pic[f]
def hgt(p): a = pic(f'{PAVE}/height.png'); h, w = a.shape[:2]; return a[(p[:, 1] / 512 * h).astype(int) % h, (p[:, 0] / 512 * w).astype(int) % w, 0]
def rim(q, poly, stone, st=.030):   # the outline, a point every 3 cm: along a joint nearly straight, through the stone in jags; 2nd value: 1 where it is a break
    C = np.array([p[:2] for p in poly], float); B = [len(p) > 2 or not stone for p in poly]; o = []; br = []
    if stone: C = C * PX
    for i in range(len(C)):
        a, b = C[i], C[(i + 1) % len(C)]; L = np.linalg.norm(b - a); m = max(2, int(L / st)); t = np.array([-(b - a)[1], (b - a)[0]]) / L; w = np.cumsum(q.normal(size=m)) * (.011 if B[i] else .002); w -= np.linspace(0, w[-1], m)
        for j in range(m): o.append(a + (b - a) * j / m + t * (w[j] + q.normal() * (.010 if B[i] else .003)) * (j > 0)); br.append(B[i])
    return np.array(o), np.array(br)
def inside(E, P):
    x, y = P[:, 0], P[:, 1]; r = np.zeros(len(P), int); F = np.roll(E, 1, 0)
    for a, b in zip(E, F): k = (a[1] > y) != (b[1] > y); r[k] += x[k] < (b[0] - a[0]) * (y[k] - a[1]) / (b[1] - a[1]) + a[0]
    return r % 2 == 1
def edge(E, P):   # how far from the outline
    F = np.roll(E, -1, 0); d = np.full(len(P), 9.)
    for a, b in zip(E, F): u = b - a; t = np.clip(((P - a) @ u) / max(1e-9, u @ u), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - t[:, None] * u, axis=1))
    return d
def attr(o, n, v): l = o.data.color_attributes.new(n, 'FLOAT_COLOR', 'POINT'); v = np.asarray(v, 'f4'); v = np.stack([v, v, v, np.ones_like(v)], 1) if v.ndim == 1 else v; l.data.foreach_set('color', v.ravel())
def plain(n, c, rough=1.): m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = 0.; return m
def glow(n): m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; a = N.new('ShaderNodeVertexColor'); a.layer_name = 'rim'; e = N.new('ShaderNodeEmission'); L.new(a.outputs[0], e.inputs[0]); L.new(e.outputs[0], next(x for x in N if x.type == 'OUTPUT_MATERIAL').inputs[0]); return m
def blades(n, trans=.35):   # each blade has its own colour
    m = bpy.data.materials.new(n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tint'; L.new(a.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; b.inputs['Specular IOR Level'].default_value = .2
    t = N.new('ShaderNodeBsdfTranslucent'); L.new(a.outputs[0], t.inputs[0]); x = N.new('ShaderNodeMixShader'); x.inputs[0].default_value = trans; L.new(b.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], next(y for y in N if y.type == 'OUTPUT_MATERIAL').inputs[0]); return m
def build(s, v, f, stone):
    from mathutils.geometry import delaunay_2d_cdt
    T, lean, face = LIE[0 if stone else 1][v]; q = np.random.RandomState(700 + v + 50 * stone); E, br = rim(q, (STONE if stone else SOIL)[v], stone); n = len(E); mid = (E.min(0) + E.max(0)) / 2; k = STEP[f]; K = 9
    lo, hi = E.min(0), E.max(0); G = np.stack(np.meshgrid(np.arange(lo[0], hi[0], .030), np.arange(lo[1], hi[1], .030)), -1).reshape(-1, 2); G += q.uniform(-.009, .009, G.shape); G = G[inside(E, G)]; G = G[edge(E, G) > .018]
    co, _, fa, oc, _, _ = delaunay_2d_cdt([Vector(p) for p in np.vstack([E, G])], [], [list(range(n))], 1, 1e-6); fr = [0] * n
    for i, o in enumerate(oc):
        for j in o:
            if j < n: fr[j] = i
    C = np.array([tuple(c) for c in co]); de = edge(E, C); g = q.normal(size=(8, 2)) * np.repeat([1.6, 4, 9, 19], 2)[:, None]; ph = q.uniform(0, 6, 8); am = np.repeat([.030, .020, .011, .006], 2); wav = lambda P: (np.sin(P @ g.T + ph) * am).sum(1)
    if stone: z = (hgt(C / PX) - .80) * .060 - .020 * np.clip(1 - de / .03, 0, 1) * (q.uniform(.2, 1.2, len(C)))
    else: z = wav(C) + q.normal(size=len(C)) * .006 - .035 * np.clip(1 - de / .07, 0, 1) ** 2
    V = [np.column_stack([C, z])]; F = [tuple(t) for t in fa]; I = [0] * len(F); m0 = len(C); UV = [C / TM if stone else C * .5]; R = [np.clip(1 - de / .055, 0, 1)]
    c0 = E.mean(0); inw = (c0 - E) / np.linalg.norm(c0 - E, axis=1)[:, None]; joint = hgt((E + inw * .07) / PX) < .42 if stone else np.zeros(n, bool); s1 = np.cumsum(np.linalg.norm(E - np.roll(E, 1, 0), axis=1)); cut = .46   # the stones go down to here, the rest is their bed
    fold = lambda x, w: w - np.abs(x % (2 * w) - w); wob = np.cumsum(q.normal(size=(K + 1, n)), 1); wob -= np.linspace(0, 1, n)[None] * wob[:, -1:]; wob *= .0022; pl = q.uniform(0, 6, 9); clod = lambda l: .020 * np.sin(s1 * 11 + l * 1.3 + pl[0]) * np.sin(l * 1.7 + s1 * 4 + pl[1]) + .016 * np.sin(s1 * 23 - l * 2.1 + pl[2]) * np.sin(l * 2.9 + s1 * 9 + pl[3]) + .010 * np.sin(s1 * 41 + l * 3.7 + pl[4])   # lumps, as soil breaks
    for l in range(1, K + 1):
        t = l / K
        if stone: d = np.where(t <= cut, np.where(joint, .045, 0) + np.where(br, .020 * np.sin(s1 * 9 + l * 1.7) + q.normal(size=n) * .012 + .05 * t, .006 * q.normal(size=n)), .060 + .30 * (t - cut) ** 1.1 + clod(l) + q.normal(size=n) * .006)
        else: d = .015 + .24 * t ** 1.5 + clod(l) + q.normal(size=n) * .006
        V.append(np.column_stack([E + inw * (d + wob[l] * (t > cut if stone else 1))[:, None], -T * t * (1 + (0 if stone and t <= cut else .22 * np.sin(s1 * 5 + v) + .12 * np.sin(s1 * 14)) * t) + q.normal(size=n) * (.003 if stone and t <= cut else .006)])); R.append(np.full(n, .35 if l == 1 else 0))
        UV.append(np.column_stack([(228 + fold(s1 / PX, 150)) / 512, np.full(n, (120 + fold(t * T / PX, 74)) / 512)]) if stone and t <= cut else np.column_stack([s1 * .5, np.full(n, t * T * .5 + .3)]))
    V.append([(*(c0), -T * 1.15)]); UV.append([(0, 0)]); R.append([0]); V = np.vstack(V); UV = np.vstack(UV); R = np.concatenate(R); at = lambda l, i: fr[i % n] if l == 0 else m0 + (l - 1) * n + i % n
    for l in range(K):
        for i in range(n): F.append((at(l, i), at(l + 1, i), at(l + 1, i + 1), at(l, i + 1))); I.append((0 if (l + 1) / K <= cut and not joint[i] else 1) if stone else 1)
    for i in range(n): F.append((at(K, i + 1), at(K, i), len(V) - 1)); I.append(1)
    # where it lies, and how it turns about the edge away from the raised one
    a = math.radians(45 if stone else face); W = lambda P: np.stack([(P[:, 0] - mid[0]) * math.cos(a) + (P[:, 1] - mid[1]) * math.sin(a) * (1 if stone else -1), (P[:, 0] - mid[0]) * math.sin(a) - (P[:, 1] - mid[1]) * math.cos(a) * (1 if stone else -1)], 1)   # the scan's y runs down
    b = math.radians(face); u = np.array([math.cos(b), math.sin(b)]); w = np.array([-u[1], u[0]]); EW = W(E); piv = (EW @ u).min() + .10; an = math.radians(lean) * k; tw = math.sin(math.radians((-6, 7, 5, -8, 7, -5)[v])) * k
    def pose(P): h = W(P[:, :2]); x = h @ u - piv; y = h @ w; z = P[:, 2]; return np.column_stack([(piv + x * math.cos(an) - z * math.sin(an))[:, None] * u + y[:, None] * w, x * math.sin(an) + z * math.cos(an) - .05 + .08 * k + y * tw])
    return dict(an=an, E=E, EW=EW, br=br, V=V, F=F, I=I, UV=UV, R=R, pose=pose, q=q, u=u, piv=piv, k=k, n=n, T=T, inw=inw, C=C, z=z, de=de, span=(EW @ u).max() - piv)
def flip(F): return [t[::-1] for t in F]
def put(s, d, mats, stone, name='m'):
    uv = d['UV'].copy(); uv[:, 1] = 1 - uv[:, 1]; o = mesh(s, d['pose'](d['V']), flip(d['F']) if stone else d['F'], uv, mats[0]); [o.data.materials.append(m) for m in mats[1:]]
    l = o.data.uv_layers.active; ix = np.zeros(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', ix); l.data.foreach_set('uv', uv[ix].ravel())
    o.data.polygons.foreach_set('material_index', d['I']); o.data.polygons.foreach_set('use_smooth', [False] * len(d['F'])); attr(o, 'rim', d['R'] * np.clip((d['pose'](d['V'])[:, 2] - .05) / .25, 0, 1)); return cutoff(o)
def foot(s, d, stone, bits, soil):   # the hole, and what broke off: heaped along the edge it turns on
    q = np.random.RandomState(40 + d['n']); E, k, n = d['EW'], d['k'], d['n']; c = E.mean(0); h = c + (E - c) * (1.02 + .008 * q.normal(size=(n, 1)) + (0 if stone else .05 * np.sin(np.arange(n) * .7)[:, None])) * (.6 + .4 * min(1, k * 1.5)); H = [(*c, .003)] + [(*p, .003) for p in h]; mesh(s, H, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], np.array(H)[:, :2] * .5, soil[1])
    lo, hi = E.min(0), E.max(0)
    for j in range(620):   # earth driven up under it
        e = q.uniform(lo, hi); i = np.argmin(np.linalg.norm(E - e, axis=1)); x = (e @ d['u'] - d['piv']) / max(.1, d['span'])
        if not .05 < x < .84 or not inside(E, e[None])[0]: continue
        t = x * d['span'] * math.tan(d['an']) - d['T'] * .9; h = min(max(0, t), .34 * (1 - x * .35)) * q.uniform(0, .95); cutoff(rock(s, (*e, h), (.026 + .085 * q.rand() ** 2.6) * min(1, .4 + k * .7), soil[0], q.randint(1 << 30), q.uniform(0, 6, 3), .8))
    for j in range(150):
        i = q.randint(n); low = E[i] @ d['u'] < d['piv'] + .3 * d['span']; e = c + (E[i] - c) * q.uniform(.95, 1.22 if low else 1.10) + q.normal(size=2) * .06; r = q.uniform(.014, .045) * (1 if j % 9 else 2.) * (1.2 if low else .8); sd = q.randint(1 << 30); ro = q.uniform(0, 6, 3)
        if low or j % 5 == 0: cutoff(rock(s, (*e, r * .35 + (.05 * q.rand() if low else 0)), r * min(1, .5 + k * .6), bits if stone and j % 3 == 0 or j % 11 == 0 else soil[0], sd, ro, .8))
def turf(s, d, root):
    q = np.random.RandomState(90 + d['n']); E, n = d['E'], d['n']; lo, hi = E.min(0), E.max(0); N = int((hi - lo).prod() * 5200); P = q.uniform(lo, hi, (N, 2)); P = P[inside(E, P)]; i = q.randint(n, size=int(n * 9)); P = np.vstack([P, E[i] + d['inw'][i] * q.uniform(-.01, .05, (len(i), 1))]); m = len(P)
    from mathutils.kdtree import KDTree
    t = KDTree(len(d['C'])); [t.insert((*c, 0), j) for j, c in enumerate(d['C'])]; t.balance(); near = np.array([t.find((*p, 0))[1] for p in P]); z = d['z'][near] - .006; de = d['de'][near]
    cl = np.sin(P @ np.array([[5.1, 3.3], [-4.2, 6.1], [9.7, -7.9]]).T + 1.3).sum(1) / 3; keep = q.rand(m) < .95 + .20 * cl; P, z, de, cl = P[keep], z[keep], de[keep], cl[keep]; m = len(P)   # thinner here and there
    L = q.uniform(.045, .105, m) * (1 + .35 * cl); a = q.uniform(0, math.tau, m); be = q.uniform(.25, 1.05, m); rm_ = de < .05; kk = np.argmin(np.linalg.norm(P[rm_][:, None] - E[None], axis=2), 1); o_ = -d['inw'][kk]; a[rm_] = np.arctan2(o_[:, 1], o_[:, 0]) + q.normal(size=rm_.sum()) * .7; L[rm_] *= 1.15; be[rm_] = q.uniform(.9, 1.7, rm_.sum()); g = pic(GRASS)[..., :3]; gh, gw = g.shape[:2]; lin = np.where(g <= .04045, g / 12.92, ((g + .055) / 1.055) ** 2.4); col = lin[q.randint(gh, size=m), q.randint(gw, size=m)]; col = (col + lin.mean((0, 1)) * .6) / 1.6 * 2.3 * q.uniform(.7, 1.35, (m, 1)); dry = q.rand(m) < .05; col[dry] = col[dry] * np.array([1.9, 1.35, 1.2])
    wd = q.uniform(.0045, .0080, m); dx = np.stack([np.cos(a), np.sin(a)], 1); nx = np.stack([-dx[:, 1], dx[:, 0]], 1); V = []; Cc = []
    for h, wf in ((0, 1.), (.45, .9), (.8, .55), (1., .08)):
        out = np.sin(be * h) * h * L; up = np.cos(be * h * .8) * h * L; c = P + dx * out[:, None]
        for sg in (-1, 1): V.append(np.column_stack([c + nx * (sg * wd * wf)[:, None], z + up])); Cc.append(col * (.45 + .75 * h))
    V = np.stack(V, 1).reshape(-1, 3); Cc = np.stack(Cc, 1).reshape(-1, 3); F = [(8 * j + 2 * l, 8 * j + 2 * l + 1, 8 * j + 2 * l + 3, 8 * j + 2 * l + 2) for j in range(m) for l in range(3)]
    o = mesh(s, d['pose'](V), F, np.zeros((len(V), 2)), blades('bl')); attr(o, 'tint', np.column_stack([Cc, np.ones(len(Cc))])); cutoff(o)
    for j in range(70):   # roots torn off, out of the side just under the turf; they hang
        i = q.randint(n); L0 = .07 + .36 * q.rand() ** 2.2; a0 = np.array([[*(E[i] + d['inw'][i] * .03), -q.uniform(.03, .5) * d['T']], [*(E[i] - d['inw'][i] * .97), -.3 * d['T']]]); p0, p1 = d['pose'](a0); o_ = (p1 - p0) * q.uniform(.15, .6) + np.append(q.normal(size=2) * .25, 0); h = np.linspace(0, 1, 9)[:, None]; w = np.cumsum(q.normal(size=(9, 3)) * .013, 0) * h; cutoff(tube(s, p0 + o_ * h ** .7 * L0 + np.array([0, 0, -1.]) * h ** 1.6 * L0 + w, np.linspace(1, .35, 9) * q.uniform(.0035, .0095), root, 6, .1, j))
def only(n): return ONLY is None or n in ONLY
def shoot(s, n): camera(s, 4.2, 288, 232, .5, .35); go(s, n)
def floor(s): bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); bpy.context.object.is_shadow_catcher = True; min((o for o in s.collection.all_objects if o.type == 'LIGHT'), key=lambda o: o.data.energy).data.use_shadow = False
for v in range(6):
    for f in range(7):
        for stone, a, r in ((1, 'st', 'rs'), (0, 'so', 'ro')):
            if only(f'{a}_{v}_{f}'):
                s = reset(64); wet = mud(val=.50, sat=1.35, tint=(1, .84, .64), bump=.07); hole = mud(val=.045, sat=1.3, tint=(1, .66, .40), bump=.05); hole.name = 'hole'; d = build(s, v, f, stone); top = tile('pv', PAVE, (1, 1), (1, 1, 1), 1., 1., .030) if stone else mud(val=.80, sat=1.15, tint=(1, .90, .76), bump=.06); bits = tile('rk', ROCK, (1, 1), (1, .96, .90), .9, .45, .05)
                floor(s); put(s, d, (top, wet), stone); foot(s, d, stone, bits, (wet, hole)); shoot(s, f'{a}_{v}_{f}')
            if only(f'{r}_{v}_{f}'):
                s = reset(16); s.world.node_tree.nodes['Background'].inputs[1].default_value = 0; d = build(s, v, f, stone); put(s, d, (glow('gl'), glow('g2')), stone); shoot(s, f'{r}_{v}_{f}')
        if only(f'gr_{v}_{f}'): s = reset(64); d = build(s, v, f, 0); o = put(s, d, (plain('p', (0, 0, 0)), plain('p2', (0, 0, 0))), 0); o.is_holdout = True; turf(s, d, tile('rt', ROCK, (1, 3), (1, .74, .50), .70, .6, .01)); shoot(s, f'gr_{v}_{f}')
for f in range(6): s = reset(48); mt, so = tile('rk', ROCK, (1, 1), (1, .98, .95), 1.25, .34, .05), mud(val=1.15, sat=.45, tint=(1, .96, .90), bump=.05); rock(s, (0, 0, 0), .40, mt if f < 4 else so, 300 + f, (f, f * 2, 1), 1 if f % 2 else .7); only(f'qs_{f}') and camera(s, 1.05, 72, 72, .5); go(s, f'qs_{f}')
print('QUAKE DONE')
