#!/usr/bin/env python3
"""The iron, cloth and blood of the knight's skills, self-made, modelled here and rendered with Cycles. python tools/fx/knight.py <outdir> [what ...]
shield.png: a tower shield from the front · slab_0..3.png: iron plates standing in the ground · helm.png: a horned helm with burning eyes
ban_0..7.png: a war banner in the wind (a loop) · bl_f_0..9.png, bl_b_0..9.png: blood whirling up, the near and the far half (a loop)"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meteor.py'), encoding='utf-8').read().split("\nif 'crater' in WHAT")[0]; WH = sys.argv[2:] or ['shield', 'slab', 'helm', 'ban', 'blood']; exec(src)
def studio(sc, k=1.):   # dark hall with bright windows: what makes metal read as metal
    T = sc.world.node_tree; b = T.nodes['Background']; c = T.nodes.new('ShaderNodeTexCoord'); v = T.nodes.new('ShaderNodeTexNoise'); v.inputs['Scale'].default_value = 2.1; v.inputs['Detail'].default_value = 1; r = T.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .43; e[0].color = (.02, .024, .035, 1); e[1].position = .62; e[1].color = (.95, .9, .82, 1)
    T.links.new(c.outputs['Generated'], v.inputs[0]); T.links.new(v.outputs[0], r.inputs[0]); T.links.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = .75 * k; light(sc, (-.6, -.7, .8), 3.6 * k, (1, .93, .82), 6); light(sc, (.9, -.2, .35), 2.0 * k, (.5, .68, 1), 8)
def metal(rust=.4, seed=0, emit=0., base=(.44, .45, .48)):
    m, b = material(emit, False, .35); N, L = m.node_tree.nodes, m.node_tree.links; b.inputs['Metallic'].default_value = .95; co = N.new('ShaderNodeTexCoord')
    def nz(s, d=8): n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['W'].default_value = seed * 3.7; n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = .62; L.new(co.outputs['Object'], n.inputs['Vector']); return n
    a = nz(3.2); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .30 + .12 * rust; e[0].color = (.10, .048, .026, 1); e[1].position = .46 + .12 * rust; e[1].color = (*base, 1); L.new(a.outputs[0], r.inputs[0]); q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; at = next(n for n in N if n.type == 'ATTRIBUTE' and n.attribute_name == 'col'); L.new(r.outputs[0], q.inputs[6]); L.new(at.outputs['Color'], q.inputs[7]); L.new(q.outputs[2], b.inputs['Base Color'])
    p = N.new('ShaderNodeMapRange'); p.inputs[1].default_value = .32; p.inputs[2].default_value = .6; p.inputs[3].default_value = .68; p.inputs[4].default_value = .24; L.new(a.outputs[0], p.inputs[0]); L.new(p.outputs[0], b.inputs['Roughness']); h = nz(17, 6); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .30; u.inputs['Distance'].default_value = .03; L.new(h.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal']); return m
def tube(sc, P, rad, mat, cyc=False):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 5; c.use_fill_caps = True; p = c.splines.new('POLY'); p.points.add(len(P) - 1)
    for i, q in enumerate(P): p.points[i].co = (*q, 1); p.points[i].radius = rad[i] if hasattr(rad, '__len__') else rad
    p.use_cyclic_u = cyc; p.use_smooth = True; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); c.materials.append(mat); return o
def ball(sc, p, r, mat): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=20, ring_count=12); o = bpy.context.active_object; o.data.materials.append(mat); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); return o
def white(n): return np.ones((n, 3), np.float32)
def go(sc, n): sc.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
def grid(nu, nv): i = np.arange(nu * nv).reshape(nv, nu); return np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
def plain(rough, col, met=1): m = bpy.data.materials.new('p'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough; return m
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def wide(v):   # half the shield's width at height v (-1 foot .. 1 top)
    v = np.asarray(v, float); return np.where(v > -.05, .62 + .035 * np.cos((v - .4) * 2.4), .655 * np.sqrt(np.clip(1 - ((-.05 - v) / .97) ** 1.75, 0, 1)))
if 'shield' in WH:
    sc = reset(); n = 420; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1.005, 1, n)); w = wide(V); top = .07 * (1 - U ** 2) * sm(.55, 1, V); x = U * w; z = V + top - .02; bow = .34 * (1 - (x / .7) ** 2) + .05 * (1 - V ** 2)
    d = np.minimum((1 - np.abs(U)) * w, np.minimum(1 - V, 9)); rim = sm(.115, .085, d) * .035; ridge = .05 * np.exp(-(x / .035) ** 2) * sm(-.95, -.7, V) * sm(.80, .70, V)
    e = np.zeros_like(x); ax = np.abs(x)   # the crest: a sword with dragon wings
    e = np.maximum(e, sm(.012, 0, ax - .05 * np.clip((z + .72) / .5, 0, 1)) * (z > -.72) * (z < .42)); e = np.maximum(e, sm(.01, 0, np.maximum(ax - .20, np.abs(z - .36) - .03))); e = np.maximum(e, sm(.01, 0, np.hypot(x, z - .56) - .062))
    for i in range(5): a = 1.12 - i * .30; L = .46 - .045 * i; t = (ax - .055) * math.cos(a) + (z + .02 - .02 * i) * math.sin(a); s = -(ax - .055) * math.sin(a) + (z + .02 - .02 * i) * math.cos(a) + .30 * (t / L) * (1 - t / L) * .5; e = np.maximum(e, sm(.012, 0, np.abs(s) - .036 * np.clip(1 - t / L, 0, 1) ** .55) * (t > 0) * (t < L))
    crest = e * .045; col = white(n * n) * .85; gold = np.maximum(e, sm(.115, .10, d)).ravel(); col = col * (1 - gold[:, None]) + gold[:, None] * np.array([1.9, 1.25, .55]); y = -(bow + rim + np.maximum(ridge * (1 - e), crest)); mt = metal(.25, 2); mesh(sc, 's', np.stack([x, y, z], -1).reshape(-1, 3).tolist(), grid(n, n).tolist(), {'col': col, 'hot': np.zeros((n * n, 3))}, mt)
    g = plain(.28, (.70, .55, .32))
    for i in range(26):
        v = -.93 + 1.86 * i / 25
        for s in (-1, 1):
            if wide(v) > .12: xx = s * (float(wide(v)) - .05); ball(sc, (xx, -(.34 * (1 - (xx / .7) ** 2) + .05 * (1 - v * v)) - .035, v - .02), .017, g)
    studio(sc, .8); camera(sc, 2.3, 288, 416, .10); sc.camera.location.z += .0; go(sc, 'shield')
if 'slab' in WH:
    for i in range(4):
        sc = reset(); r = np.random.RandomState(20 + i); mt = metal(.75, 5 + i, 0, (.40, .41, .44)); dk = plain(.45, (.10, .10, .115)); n = 200; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n)); q = noise2(60 + i); wd = .44; H = 1.95 + r.uniform(-.1, .12)
        tip = .30 * (1 - np.abs(U) ** 1.3); x = U * wd * (1 + .04 * np.sin(V * 9 + i)); z = V * (H + tip * 1.0) - .25; dent = (fbm(q, U * 1.6, V * 3.5, 4) - .5) * .12; edge = sm(.80, .87, np.abs(U)) * .045; bar = sum(np.exp(-((V - b) / .028) ** 6) for b in (.22, .52, .80)) * .055; y = -(.10 * (1 - U ** 2) + dent + np.maximum(edge, bar)); c = white(n * n) * (.75 + .4 * np.maximum(edge, bar).reshape(-1, 1) / .055)
        P = np.stack([x, y, z], -1).reshape(-1, 3); mesh(sc, 's', P.tolist(), grid(n, n).tolist(), {'col': c, 'hot': np.zeros((n * n, 3))}, mt); B = P.copy(); B[:, 1] = .13; mesh(sc, 'b', B.tolist(), grid(n, n)[:, ::-1].tolist(), {'col': c * .4, 'hot': np.zeros((n * n, 3))}, mt)
        for b in (.22, .52, .80):
            for u in (-.72, -.36, 0, .36, .72): j = int(b * (n - 1)) * n + int((u + 1) / 2 * (n - 1)); ball(sc, tuple(P[j] + np.array([0, -.012, 0])), .036, plain(.35, (.42, .40, .38)))
        for u in (-.86, -.43, 0, .43, .86): zz = H + .30 * (1 - abs(u) ** 1.3) - .28; tube(sc, [(u * wd, -.03, zz - .1), (u * wd, -.03, zz + .10), (u * wd, -.03, zz + .36)], [.05, .042, .002], dk)
        studio(sc, .85); camera(sc, 2.7, 160, 352); sc.camera.location += Vector((0, 0, .98)); go(sc, f'slab_{i}')
if 'helm' in WH:
    sc = reset(); n = 640; T, V = np.meshgrid(np.linspace(-math.pi, math.pi, n), np.linspace(-1, 1, n)); hgt = V * .98; prof = np.where(V > .05, np.sqrt(np.clip(1 - ((V - .05) / .95) ** 2.3, 0, 1)), 1 - .05 * sm(.05, -.55, V) + .13 * sm(-.62, -1, V)); x = np.sin(T); y = -np.cos(T); fr = np.clip(np.cos(T), 0, 1); R = .60 * prof; keel = .22 * np.exp(-(T / .34) ** 2) * sm(.75, .05, V) * sm(-1.05, -.35, V); sx = np.sin(T) * R; sz = hgt
    ey = np.abs(sx) ; slit = sm(.030, .012, np.abs(sz - .10 - .20 * (ey - .1)) - .012) * sm(.09, .13, ey) * sm(.47, .43, ey) * (np.cos(T) > .2); brow = .075 * np.exp(-((sz - .235 - .24 * (ey - .1)) / .040) ** 2) * (np.cos(T) > 0) * sm(.56, .46, ey); vent = sum(sm(.012, .004, np.abs(ey - .10 - .075 * k) - .010) * sm(-.72 + .05 * k, -.68 + .05 * k, sz) * sm(-.20, -.24, sz) for k in range(4)) * (np.cos(T) > .1)
    crest = .10 * np.exp(-(np.sin(T) / .10) ** 2) * sm(.15, .5, V) * (V < .995); band = .03 * (np.exp(-((V + .86) / .06) ** 4) + np.exp(-((V - .47) / .035) ** 4)); r = R + keel + brow + band + crest * prof - .10 * slit - .06 * vent; X, Y, Z = np.sin(T) * r, -np.cos(T) * r * 1.12, hgt
    hot = np.stack([slit * 1.0, slit * .55, slit * .22], -1).reshape(-1, 3); col = (white(n * n) * .62) * (1 - .9 * np.maximum(vent, slit)).reshape(-1, 1) * (1 + 1.2 * np.maximum(brow / .075, band / .03)).reshape(-1, 1); mt = metal(.55, 9, 14, (.34, .34, .37)); mesh(sc, 'h', np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), grid(n, n).tolist(), {'col': col, 'hot': hot}, mt)
    m, b = material(0, False, .42); N, L = m.node_tree.nodes, m.node_tree.links; b.inputs['Base Color'].default_value = (.12, .075, .05, 1); [L.remove(l) for l in list(L) if l.to_socket == b.inputs['Base Color']]; b.inputs['Coat Weight'].default_value = .5
    for s in (-1, 1):
        P = []; Rr = []
        for i in range(60): t = i / 59; a = -.25 + 2.35 * t; P.append((s * (.52 + .62 * math.sin(a * .9) + .10 * t), -.05 - .30 * t * t, .36 + .20 * (1 - math.cos(a * 1.0)) + 1.0 * t ** 1.4)); Rr.append(.165 * (1 - t) ** .72 * (1 + .07 * math.sin(i * 1.35)) + .003)
        tube(sc, P, Rr, m); ball(sc, (s * .56, -.03, .36), .19, plain(.35, (.5, .46, .42)))
    studio(sc, .9); camera(sc, 3.0, 384, 384, .10); sc.camera.location += Vector((0, 0, .42)); go(sc, 'helm')
if 'ban' in WH:
    q = noise2(91)
    for f in range(8):
        sc = reset(); ph = f / 8 * math.tau; nu, nv = 200, 260; U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); am = V ** .8; cx = (U - .5) * 1.12 * (1 - .06 * V) + .07 * am * np.sin(ph + V * 4.2); y = .22 * am * np.sin(U * 6.5 - ph + V * 2.6) + .09 * am * np.sin(U * 13 - 2 * ph + V * 6) - .12 * V; z = 1.45 - V * (1.75 + .30 * np.abs(2 * U - 1)) + .05 * am * np.cos(ph + U * 4)
        a = np.abs(U - .5) * 1.12; h = (V - .47) * 1.75; e = np.zeros_like(U); e = np.maximum(e, (a < .035 * np.clip((.62 - h) / .4, 0, 1)) * (h > -.30) * (h < .62)); e = np.maximum(e, (np.abs(h + .27) < .025) * (a < .15)); e = np.maximum(e, np.hypot(a, h + .43) < .05)
        for i in range(5): k = 1.12 - i * .30; Lw = .40 - .04 * i; t = (a - .045) * math.cos(k) - (h - .02 * i) * math.sin(k); s = -(a - .045) * math.sin(k) - (h - .02 * i) * math.cos(k) + .13 * (t / Lw) * (1 - t / Lw); e = np.maximum(e, (np.abs(s) < .032 * np.clip(1 - t / Lw, 0, 1) ** .55) * (t > 0) * (t < Lw))
        bd = ((U < .055) | (U > .945) | (V < .035) | (V > .955)) * 1.; g = np.maximum(e, bd)[..., None]; dirt = .55 + .6 * fbm(q, U * 5, V * 9, 5)[..., None]; col = (np.array([.20, .010, .012]) * (1 - g) + np.array([.46, .25, .06]) * g) * dirt; mt, b = material(1.0, False, .75); b.inputs['Sheen Weight'].default_value = .4
        mesh(sc, 'b', np.stack([cx, y, z], -1).reshape(-1, 3).tolist(), grid(nu, nv).tolist(), {'col': col.reshape(-1, 3), 'hot': (col * .10).reshape(-1, 3)}, mt); st = metal(.4, 3); w = plain(.6, (.10, .055, .03), 0); gd = plain(.3, (.75, .52, .22))
        tube(sc, [(0, .10, -1.5), (0, .10, 1.75)], .035, w); tube(sc, [(-.66, .03, 1.45), (.66, .03, 1.45)], .032, w); [ball(sc, (s * .68, .03, 1.45), .055, gd) for s in (-1, 1)]; tube(sc, [(0, .10, 1.68), (0, .10, 1.80), (0, .10, 1.92), (0, .10, 2.32)], [.05, .05, .10, .003], plain(.25, (.72, .72, .76))); ball(sc, (0, .1, 1.70), .06, gd)
        studio(sc, .85); light(sc, (1, -.6, .3), 1.5, (1, .75, .5), 8); camera(sc, 3.95, 176, 352, .10); sc.camera.location += Vector((0, 0, .42)); sc.cycles.samples = 48; go(sc, f'ban_{f}')
if 'blood' in WH:
    for half in 'fb':
        for f in range(10):
            sc = reset(); sc.cycles.samples = 40; rs = np.random.RandomState(5); mt = plain(.10, (.16, .002, .004), 0); b = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Coat Weight'].default_value = 1; b.inputs['Coat Roughness'].default_value = .04; b.inputs['Emission Color'].default_value = (.35, .004, .006, 1); b.inputs['Emission Strength'].default_value = .22
            mb = bpy.data.metaballs.new('m'); mb.resolution = .02; mb.render_resolution = .02; mb.threshold = .55; o = bpy.data.objects.new('m', mb); sc.collection.objects.link(o); mb.materials.append(mt); tm = f / 10; keep = lambda y: (y < .02) if half == 'f' else (y > -.02)
            def add(p, r):
                if keep(p[1]) and r > .008: e = mb.elements.new(); e.co = p; e.radius = r * 2
            for j in range(3):     # three streams winding up, each thinning to drops
                for i in range(150): u = i / 150; a = j * 2.094 + tm * 2.094 + u * 4.4; R = .62 + .16 * math.sin(u * 3 + j) + .03 * math.sin(i * .9 + j * 2); r = .046 * math.sin(math.pi * min(1, u * 1.02)) ** .7 * (1 + .30 * math.sin(i * .17 + j * 1.7) + .16 * math.sin(i * .41 + j) * u); add((R * math.cos(a), R * math.sin(a), .12 + u * 1.75), r * (1 if u < .66 or i % 9 < 5 else .4))
            for i in range(90): u = (rs.rand() + tm) % 1; k = i * 2.4 + tm * 2.094; R = rs.uniform(.55, .98); add((R * math.cos(k + u * 2), R * math.sin(k + u * 2), .1 + 2.0 * u), rs.uniform(.010, .032) * math.sin(math.pi * u) ** .5)
            studio(sc, 1.0); camera(sc, 2.5, 192, 224, .5); sc.camera.location += Vector((0, 0, .95)); go(sc, f'bl_{half}_{f}')
