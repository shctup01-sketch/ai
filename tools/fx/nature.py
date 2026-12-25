#!/usr/bin/env python3
"""Leaf, vine, root and blossom for the druid's skills, self-made, rendered with Cycles. python tools/fx/nature.py <outdir> [what ...]
leaf_0..1_0..7.png: two leaves turning over · vin_f_0..7, vin_b_0..7.png: vines in leaf and flower climbing round a body (near and far half) · root_f_0..5, root_b_0..5.png: gnarled roots closing round a body · sap_0..5.png: a sapling of light springing up · spr_0..4.png: fern, flowers, mushrooms, grass, ivy"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ranger.py'), encoding='utf-8').read().split("\nif 'arr' in W3")[0]; W4 = sys.argv[2:] or ['leaf', 'vin', 'root', 'sap', 'spr']; exec(src)
N3 = lambda v: v / max(1e-6, float(np.linalg.norm(v)))
class Leaves:   # many leaves in one mesh
    def __init__(s): s.V, s.F, s.C, s.H, s.n = [], [], [], [], 0
    def add(s, p, d, up, L, kind=0, ca=(.05, .20, .03), cb=(.30, .62, .12), glow=.10, curl=.25, nu=17, nv=9, wide=1.):
        U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv)); w = .34 * wide * np.clip(np.sin(np.pi * U ** (.75 if kind == 0 else .62)), 0, 1) ** .8 * (1 if kind == 0 else .74 + .30 * np.cos(U * 2 * math.pi * 3.5)) + .004; x = U; y = V * w; z = curl * (-(U ** 2) * .55 + .30 * U) + .22 * np.abs(V) * w; d = N3(np.array(d, float)); up = np.array(up, float); sd = N3(np.cross(up, d)); u = np.cross(d, sd); P = np.array(p)[None, None] + L * (x[..., None] * d + y[..., None] * sd + z[..., None] * u)
        vein = np.maximum(np.exp(-(V / .09) ** 2), .6 * np.exp(-((((U * 6 - np.abs(V) * 1.4) % 1) - .5) / .10) ** 2)); t = np.clip(.25 + .5 * np.abs(V) + .3 * U, 0, 1)[..., None]; c = np.array(ca) * (1 - t) + np.array(cb) * t; c = c * (1 - .0 * vein[..., None]) + vein[..., None] * np.array(cb) * .55; F = grid(nu, nv) + s.n; s.V.append(P.reshape(-1, 3)); s.F.append(F); s.C.append(c.reshape(-1, 3)); s.H.append((c * glow * (1 + 1.5 * vein[..., None])).reshape(-1, 3)); s.n += nu * nv
    def flower(s, p, d, R, col=(.95, .95, 1.), n=5, glow=.3):
        d = N3(np.array(d, float)); a = N3(np.cross(d, (.3, .5, .81))); b = np.cross(d, a)
        for i in range(n): q = i / n * math.tau; e = a * math.cos(q) + b * math.sin(q); s.add(p, N3(e + d * .55), d, R, 0, tuple(np.array(col) * .8), col, glow, .5, 9, 7, 1.5)
        for i in range(4): q = i / 4 * math.tau + .4; e = a * math.cos(q) + b * math.sin(q); s.add(p, N3(e * .5 + d), d, R * .35, 0, (.9, .55, .05), (1, .8, .2), .5, 0, 5, 5)
    def put(s, sc, mt): return mesh(sc, 'lv', np.concatenate(s.V).tolist(), np.concatenate(s.F).tolist(), {'col': np.concatenate(s.C), 'hot': np.concatenate(s.H)}, mt) if s.V else None
def bark(seed, dark=(.045, .026, .014), lite=(.30, .19, .10), moss=.5):   # deep furrows along the grain, moss where the light falls
    m = bpy.data.materials.new('bk'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .85; co = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .30); mp.inputs['Location'].default_value = (seed, seed * .7, 0); L.new(co.outputs['Object'], mp.inputs[0])
    def nz(s, d, v): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; L.new(v, n.inputs['Vector']); return n
    a = nz(17, 7, mp.outputs[0]); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .38; e[0].color = (*dark, 1); e[1].position = .66; e[1].color = (*lite, 1); L.new(a.outputs[0], r.inputs[0]); g = nz(4, 4, co.outputs['Object']); q = N.new('ShaderNodeValToRGB'); e = q.color_ramp.elements; e[0].position = .60 - .2 * moss; e[0].color = (0, 0, 0, 1); e[1].position = .72 - .2 * moss; e[1].color = (1, 1, 1, 1); L.new(g.outputs[0], q.inputs[0]); mx = N.new('ShaderNodeMixRGB'); mx.inputs[2].default_value = (.10, .20, .035, 1); L.new(q.outputs[0], mx.inputs[0]); L.new(r.outputs[0], mx.inputs[1]); L.new(mx.outputs[0], b.inputs['Base Color']); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .9; u.inputs['Distance'].default_value = .035; L.new(a.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal']); return m
def halves(P, R, half):   # the runs of a path on the near (y < 0) or far side of the body
    run = []
    for p, r in zip(P, R):
        if (p[1] < 0) == (half == 'f'): run.append((p, r))
        else:
            if run: run.append((p, r)); yield run
            run = []
    if len(run) > 1: yield run
def day(sc, k=1.): world(sc, (.62, .78, .60), .55 * k); light(sc, SUN, 3.3 * k, (1, .96, .86), 4); light(sc, (.7, .3, .5), 1.5 * k, (.75, 1, .6), 14)
if 'leaf' in W4:
    from mathutils import Matrix
    for k in range(2):
        for f in range(8):
            sc = reset(); L = Leaves(); L.add((-.5, 0, 0), (1, 0, 0), (0, 0, 1), 1.0, k, *(((.04, .22, .02), (.34, .74, .12)), ((.30, .28, .02), (.86, .80, .20)))[k], .22, .5, 41, 25, 1.25); fm, _ = material(1, False, .5); o = L.put(sc, fm); tube(sc, [(-.72, 0, .02), (-.6, 0, .0), (-.45, 0, 0)], .014, plain(.6, (.20, .34, .08), 0)).matrix_world = (M_ := Matrix.Rotation(.45 * math.sin(f / 8 * math.tau) + .3, 4, 'Y') @ Matrix.Rotation(f / 8 * math.tau + .6, 4, 'X')); o.matrix_world = M_; day(sc, 1.15); camera(sc, 1.5, 80, 80, .3); go(sc, f'leaf_{k}_{f}')
if 'vin' in W4:
    for half in 'fb':
        for f in range(8):
            sc = reset(); g = .16 + .92 * (f / 7) ** .85; r = np.random.RandomState(4); bk = plain(.6, (.12, .25, .05), 0); L = Leaves(); fm, _ = material(1, False, .5)
            for v in range(4):
                a0 = v / 4 * math.tau + .5; n = 90; top = min(1, g) * (1 if v % 2 else .84); sg = 1 if v % 2 else -1; at = lambda s: (lambda a, rr: (rr * math.cos(a), rr * math.sin(a), 2.15 * s + .05 * math.sin(s * 22 + v)))(a0 + sg * s * 4.3, .70 - .16 * s + .035 * math.sin(s * 17 + v * 2)); S_ = np.linspace(0, top, n); P = [at(s) for s in S_]; R = [.050 * (1 - s / top) ** .6 * (1 - .4 * s) + .007 for s in S_]
                for run in halves(P, R, half): tube(sc, [q[0] for q in run], [q[1] for q in run], bk)
                for j in range(26):
                    s = (j + .6) / 26; gr = min(1, (top - s) * 5)
                    if gr <= .05: continue
                    p, q = np.array(at(s)), np.array(at(s + .01)); tg = N3(q - p); out_ = N3(np.array([p[0], p[1], .15])); sd = np.cross(tg, out_) * (1 if j % 2 else -1); a_, b_ = r.uniform(.4, 1), r.uniform(.2, .8)
                    if (p[1] < 0) != (half == 'f'): continue
                    if j % 7 == 3 and s > .2: L.flower(p + out_ * .04, N3(out_ + np.array([0, -.2, .4])), .125 * gr, ((1, .97, .92), (.98, .72, .86))[v % 2])
                    else: L.add(p, N3(sd * a_ + out_ * .8 + tg * .5 + np.array([0, 0, b_ * .4])), N3(out_ * .4 + np.array([0, 0, 1])), .27 * gr * (1.1 - .3 * s), 0, (.05, .24, .03), (.36, .72, .14), .18, .5, 13, 7)
            L.put(sc, fm); day(sc); camera(sc, 3.1, 192, 256, .5); sc.camera.location += Vector((0, 0, 1.12)); go(sc, f'vin_{half}_{f}')
if 'root' in W4:
    for half in 'fb':
        for f in range(6):
            sc = reset(); g = (.18, .45, .74, .93, 1., 1.)[f]; r = np.random.RandomState(12); L = Leaves(); fm, _ = material(1, False, .6)
            for v in range(9):
                bk = bark(v * 1.7, moss=.35 + .3 * (v % 3 == 0)); a0 = v / 9 * math.tau + r.uniform(-.2, .2); H = r.uniform(1.15, 1.95); w = r.uniform(.085, .14); sw = r.uniform(.7, 1.7) * (1 if v % 2 else -1); ph = r.uniform(0, 6, 4); at = lambda s: (lambda a, rr, z: (rr * math.cos(a), rr * math.sin(a), z))(a0 + sw * s ** 1.3 + .10 * math.sin(s * 13 + ph[0]), 1.02 - .56 * math.sin(min(1, s * 1.35) * math.pi / 2) + .05 * math.sin(s * 15 + ph[1]), H * s ** 1.25 - .12 + .05 * math.sin(s * 11 + ph[2])); S_ = np.linspace(0, g, 70); P = [at(s) for s in S_]; R = [w * (1 - s / g) ** .55 * (1 - .35 * s) * (1 + .16 * math.sin(s * 34 + ph[3]) + .08 * math.sin(s * 71)) * (.25 + .75 * sm(0, .10, s)) + .006 for s in S_]
                for run in halves(P, R, half): tube(sc, [q[0] for q in run], [q[1] for q in run], bk)
                for j in range(3):   # side roots that grip the ones beside them
                    s0 = .28 + .22 * j; 
                    if s0 > g - .12: continue
                    p = np.array(at(s0)); a1 = math.atan2(p[1], p[0]); rr = math.hypot(p[0], p[1]); sg = 1 if (j + v) % 2 else -1; T_ = np.linspace(0, min(1, (g - s0) * 3), 24); Q = [(lambda a: (math.cos(a) * (rr + .03 * math.sin(t * 9)), math.sin(a) * (rr + .03 * math.sin(t * 9)), p[2] + .30 * t + .05 * math.sin(t * 7 + j)))(a1 + sg * .85 * t) for t in T_]; R2 = [w * .5 * (1 - t) ** .6 + .005 for t in T_]
                    for run in halves(Q, R2, half): tube(sc, [q[0] for q in run], [q[1] for q in run], bk)
                    if (p[1] < 0) == (half == 'f') and f > 2: o_ = N3(np.array([p[0], p[1], .3])); [L.add(p + o_ * w * .8, N3(o_ + np.array([r.uniform(-.8, .8), 0, r.uniform(0, .9)])), (0, 0, 1), .19 * min(1, (f - 2) / 2), 0, (.05, .22, .03), (.38, .70, .14), .15, .5, 13, 7) for _ in range(2)]
            L.put(sc, fm); day(sc, 1.15); camera(sc, 3.15, 224, 240, .5); sc.camera.location += Vector((0, 0, .84)); go(sc, f'root_{half}_{f}')
if 'sap' in W4:
    for f in range(6):
        sc = reset(); g = (.14, .36, .62, .84, .97, 1.)[f]; r = np.random.RandomState(6); bk = bark(3, (.10, .07, .04), (.52, .40, .26), .25); L = Leaves(); fm, _ = material(1, False, .5)
        def br(p, d, ln, w, dep, t0):
            if t0 >= g: return
            gr = min(1, (g - t0) / .42); n = 16; P = [np.array(p, float)]; d = N3(np.array(d, float)); sway = r.uniform(-1, 1, 3); 
            for i in range(n): d = N3(d + sway * (.02 if dep == 0 else .045) + np.array([0, 0, .035])); P.append(P[-1] + d * ln * gr / n)
            tube(sc, [tuple(q) for q in P], [w * (1 - .62 * i / n) * (.35 + .65 * gr) * (1 if i < n else .2) for i in range(n + 1)], bk); m = (8, 4, 0)[dep] if dep < 3 else 0
            for i in range(m): k = int(n * (.46 + .54 * (i + .5) / m)); a = i * 2.4 + dep * 1.3 + r.uniform(-.4, .4); s_ = N3(np.cross(d, (math.cos(a), math.sin(a), .2))); br(P[k], N3(d * .55 + s_ * 1.15 + np.array([0, 0, .10])), ln * (.52 if dep == 0 else .62) * r.uniform(.8, 1.15), w * .46, dep + 1, t0 + .20 + .10 * i / m)
            if dep >= 1:
                for i in range(9 if dep == 2 else 9):
                    q = P[int(n * (.35 + .65 * (i + .5) / 9))]; e = N3(r.normal(size=3) + d * .5 + np.array([0, 0, .25])); lf = gr ** 2
                    if i % 4 == 1: L.flower(q, N3(e + np.array([0, -.5, .2])), .105 * lf, ((1, .96, .90), (1., .80, .88))[i % 2], 5, .55)
                    else: L.add(q, e, (0, 0, 1), .22 * lf * r.uniform(.8, 1.2), 0, (.06, .30, .05), (.46, .86, .24), .30, .5, 9, 5)
        br((0, 0, -.05), (.04, 0, 1), 1.35, .135, 0, 0)
        for i in range(7): a = i / 7 * math.tau + .3; tube(sc, [(math.cos(a) * .55 * t * g ** .5, math.sin(a) * .55 * t * g ** .5, .10 * (1 - t) ** 2 - .02) for t in np.linspace(0, 1, 9)], [.07 * (1 - t) * g ** .5 + .004 for t in np.linspace(0, 1, 9)], bk)
        L.put(sc, fm); day(sc, 1.1); camera(sc, 3.0, 256, 272, .5); sc.camera.location += Vector((0, 0, 1.18)); go(sc, f'sap_{f}')
if 'spr' in W4:
    for i in range(5):
        sc = reset(); r = np.random.RandomState(30 + i); L = Leaves(); fm, _ = material(1, False, .5); gs = plain(.6, (.10, .26, .05), 0)
        if i == 0:   # a fern
            for j in range(9):
                a = j / 9 * math.tau + r.uniform(-.2, .2); D = np.array([math.cos(a), math.sin(a), 0]); n = 13; P = [D * (.62 * t) + np.array([0, 0, .62 * math.sin(t * 2.2)]) for t in np.linspace(0, 1, n)]; tube(sc, [tuple(q) for q in P], [.014 * (1 - k / n) + .002 for k in range(n)], gs)
                for k in range(2, n): t = N3(P[k] - P[k - 1]); s_ = N3(np.cross(t, (0, 0, 1))); [L.add(P[k], N3(s_ * z + t * .45), (0, 0, 1), .23 * math.sin(math.pi * (k / n) ** .7) + .03, 0, (.05, .24, .03), (.30, .66, .12), .16, .4, 9, 5, .8) for z in (1, -1)]
        elif i in (1, 3):
            for j in range(26 if i == 1 else 40): a = r.uniform(0, math.tau); q = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(0, .38); L.add(q, N3(q * 1.6 + np.array([r.uniform(-.3, .3), r.uniform(-.3, .3), 1.1])), N3(q + np.array([0, .3, .01])), r.uniform(.25, .55), 0, (.05, .24, .03), (.34, .68, .12), .12, -.6, 11, 5, .26)
            for j in range(7 if i == 1 else 3): a = j * 2.4; q = np.array([math.cos(a), math.sin(a), 0]) * (.10 + .045 * j); h = r.uniform(.45, .85); e = q * 1.5 + np.array([0, 0, h]); tube(sc, [tuple(q), tuple((q + e) / 2 + q * .1), tuple(e)], .010, gs); L.flower(e, N3(q + np.array([0, -.7, .7])), r.uniform(.12, .17), ((.62, .74, 1.), (.98, .95, 1.), (1., .72, .86))[j % 3], 5 + j % 2, .5)
        elif i == 2:
            for j in range(6):
                a = j * 2.3; q = np.array([math.cos(a), math.sin(a), 0]) * (.07 + .06 * j); h = r.uniform(.28, .62) * (1.2 - .1 * j); R = h * .46; tube(sc, [(q[0], q[1], 0), (q[0] * 1.1, q[1] * 1.1, h * .6), (q[0] * 1.15, q[1] * 1.15, h)], [.035, .024, .022], plain(.6, (.80, .78, .66), 0)); nu, nv = 40, 14; T_, V_ = np.meshgrid(np.linspace(0, math.tau, nu), np.linspace(0, 1, nv)); rr = R * np.sin(V_ * 1.62); z = h - .06 * R + R * .82 * np.cos(V_ * 1.62) - .12 * R * V_ ** 6; sp = np.clip(np.sin(T_ * 5 + V_ * 9) * np.sin(V_ * 14 + j) * 3 - 1.5, 0, 1)[..., None]; c = np.array([.10, .42, .55]) * (1 - sp) + sp * np.array([.85, 1, .95]); mesh(sc, 'cap', np.stack([q[0] * 1.15 + rr * np.cos(T_), q[1] * 1.15 + rr * np.sin(T_), z], -1).reshape(-1, 3).tolist(), grid(nu, nv).tolist(), {'col': c.reshape(-1, 3), 'hot': (np.array([.10, .75, .80]) * (.30 + .9 * sp + .5 * (V_[..., None] ** 4))).reshape(-1, 3)}, fm)
        else:
            for v in range(5):
                a = v / 5 * math.tau; P = [np.array([math.cos(a + .9 * t) * .62 * t, math.sin(a + .9 * t) * .62 * t, .06 + .14 * math.sin(t * 5 + v)]) for t in np.linspace(0, 1, 16)]; tube(sc, [tuple(q) for q in P], [.02 * (1 - k / 16) + .004 for k in range(16)], gs); [L.add(P[k], N3(np.array([r.uniform(-1, 1), r.uniform(-1, 1), .5])), (0, 0, 1), r.uniform(.15, .25), 1, (.04, .20, .04), (.24, .60, .16), .16, .4, 13, 7, 1.3) for k in range(1, 16)]
        L.put(sc, fm); day(sc, 1.1); camera(sc, 1.6, 112, 112, .5); sc.camera.location += Vector((0, 0, .32)); go(sc, f'spr_{i}')
