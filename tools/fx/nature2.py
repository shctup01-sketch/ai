#!/usr/bin/env python3
"""The druid of the staff: a lance of thorn, roots that burst up and pierce, the world tree, its great leaves, a wreath laid on the ground, self-made, rendered with Cycles. python tools/fx/nature2.py <outdir> [what ...]
lance_0..7: a lance of plaited thorn turning about its length · spk_f_0..6, spk_b_0..6: roots bursting up round a body and closing over it (near and far half) · tree_0..5: the world tree rising · gl_0..7: one great leaf turning · wreath_0: vines, leaves and runes in a ring, seen from above · shard_0..3: splinters of thorn"""
import sys, os
src2 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nature.py'), encoding='utf-8').read().split("\nif 'leaf' in W4")[0]; W5 = sys.argv[2:] or ['lance', 'spk', 'tree', 'gl', 'wreath', 'shard', 'clus']; exec(src2)
from mathutils import Matrix
def thorn(sc, p, d, L, w, mt): tube(sc, [tuple(np.array(p) + np.array(d) * L * t + np.array([0, 0, .12 * L * t * t])) for t in np.linspace(0, 1, 6)], [w * (1 - t) ** .8 + .001 for t in np.linspace(0, 1, 6)], mt)
def sap(col, k): m = bpy.data.materials.new('sap'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = k; return m
if 'lance' in W5:
    for f in range(8):
        sc = reset(); r = np.random.RandomState(3); bk = bark(2.2, (.05, .03, .016), (.40, .27, .14), .25); th = plain(.45, (.62, .50, .30), 0); gl = sap((.30, 1., .12), 1.6); L = Leaves(); fm, _ = material(1, False, .5); tw = f / 8 * math.tau
        rad = lambda t: .125 * sm(-.02, .14, t) * (1 - sm(.62, 1.0, t)) ** .9 + .010
        for v in range(4):
            S_ = np.linspace(0, 1, 90); q0 = v / 4 * math.tau + tw; at = lambda t: (-1.45 + 2.9 * t, rad(t) * math.cos(q0 + t * 11), rad(t) * math.sin(q0 + t * 11)); tube(sc, [at(t) for t in S_], [(.062 * (1 - .55 * t) * (1 - sm(.80, 1., t)) + .004) * (1 + .14 * math.sin(t * 50 + v)) for t in S_], bk)
            for j in range(9): t = .10 + .84 * (j + .3 * v / 4) / 9; a = q0 + t * 11; D = N3(np.array([.75, math.cos(a), math.sin(a)])); p = np.array(at(t)); p2 = np.array(D); P = [tuple(p + p2 * (.17 - .08 * t) * s + np.array([.05 * s * s, 0, 0])) for s in np.linspace(0, 1, 5)]; tube(sc, P, [.020 * (1 - s) + .001 for s in np.linspace(0, 1, 5)], th)
        tube(sc, [(-1.3 + 2.6 * t, 0, 0) for t in np.linspace(0, 1, 40)], [.60 * rad(t) for t in np.linspace(0, 1, 40)], gl)
        for j in range(26): t = .02 + .42 * (j / 26) ** 1.3; a = j * 2.4 + tw; D = np.array([-.85, .75 * math.cos(a), .75 * math.sin(a)]); L.add((-1.45 + 2.9 * t, rad(t) * math.cos(a), rad(t) * math.sin(a)), N3(D), (.2, -math.sin(a), math.cos(a)), .34 - .3 * t, 0, (.04, .19, .02), (.28, .58, .10), .12, .4, 11, 7)
        L.put(sc, fm); day(sc, 1.2); camera(sc, 3.2, 352, 110, .25); go(sc, f'lance_{f}')
if 'spk' in W5:
    G_ = (.16, .42, .74, .95, 1., 1., 1.)
    for half in 'fb':
        for f in range(7):
            sc = reset(); g = G_[f]; r = np.random.RandomState(21); L = Leaves(); fm, _ = material(1, False, .6); gl = sap((.55, 1., .30), 5 if f < 4 else 2.2)
            for v in range(11):
                big = v % 2 == 0; bk = bark(v * 1.3, (.050, .030, .016), (.36, .23, .12), .30 + .2 * (v % 3 == 0)); th = plain(.5, (.60, .47, .28), 0); a0 = v / 11 * math.tau + r.uniform(-.15, .15); H = r.uniform(2.15, 2.75) if big else r.uniform(1.0, 1.7); w = r.uniform(.15, .20) if big else r.uniform(.07, .11); ph = r.uniform(0, 6, 3); R0 = 1.12 if big else 1.30; lean = r.uniform(.72, .98) if big else r.uniform(.1, .5); sw = r.uniform(-.7, .7)
                at = lambda s: (lambda a, rr: (rr * math.cos(a), rr * math.sin(a), H * s ** .92 - .12))(a0 + sw * s + .07 * math.sin(s * 12 + ph[0]), R0 - lean * R0 * sm(.05, 1., s) * .92 + .05 * math.sin(s * 14 + ph[1]) + .22 * math.sin(min(1, s * 2) * math.pi) * (1 if big else .4)); S_ = np.linspace(0, g, 70); P = [at(s) for s in S_]; R = [w * (1 - s / g) ** .75 * (1 + .14 * math.sin(s * 31 + ph[2])) + .003 for s in S_]
                for run in halves(P, R, half): tube(sc, [q[0] for q in run], [q[1] for q in run], bk)
                c1 = [((p[0] * 1.0, p[1] - w * .0, p[2]), .30 * q) for p, q in zip(P, R)]
                for j in range(9 if big else 5):
                    s = (j + .8) / (10 if big else 6)
                    if s > g - .06: continue
                    p, q = np.array(at(s)), np.array(at(s + .01)); tg = N3(q - p); out_ = N3(np.array([p[0], p[1], .05])); sd = N3(np.cross(tg, out_)); a_ = r.uniform(-1.6, 1.6); D = N3(out_ * math.cos(a_) + sd * math.sin(a_) + tg * .55)
                    if (p[1] < 0) != (half == 'f'): continue
                    tube(sc, [tuple(p + D * (w * .5 + .26 * w / .17 * t) + tg * .08 * t * t) for t in np.linspace(0, 1, 5)], [.26 * w * (1 - t) + .001 for t in np.linspace(0, 1, 5)], th)
                    if j % 2 and f > 1: L.add(p + out_ * w * .6, N3(out_ + sd * r.uniform(-1, 1) + np.array([0, 0, .5])), (0, 0, 1), .26, 0, (.05, .24, .03), (.38, .74, .14), .18, .5, 13, 7)
            for j in range(26):   # clods thrown up round the foot
                a = r.uniform(0, math.tau); q = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(.95, 1.45); 
                if (q[1] < 0) != (half == 'f'): continue
                b = ball(sc, (q[0], q[1], .02), r.uniform(.05, .14), bark(j * .9, (.03, .02, .012), (.16, .11, .07), .1))
            L.put(sc, fm); day(sc, 1.2); camera(sc, 3.7, 288, 320, .5); sc.camera.location += Vector((0, 0, 1.18)); go(sc, f'spk_{half}_{f}')
if 'tree' in W5:
    for f in range(6):
        sc = reset(); g = (.20, .42, .66, .86, .97, 1.)[f]; r = np.random.RandomState(14); bk = bark(4, (.09, .06, .035), (.60, .45, .28), .35); L = Leaves(); fm, _ = material(1, False, .5); gd = sap((1., .86, .40), 3)
        def br(p, d, ln, w, dep, t0):
            if t0 >= g: return
            gr = min(1, (g - t0) / .36); n = 14; P = [np.array(p, float)]; d = N3(np.array(d, float)); sway = r.uniform(-1, 1, 3)
            for i in range(n): d = N3(d + sway * (.015 if dep == 0 else .06) + np.array([0, 0, .03 if dep < 2 else -.01])); P.append(P[-1] + d * ln * gr / n)
            tube(sc, [tuple(q) for q in P], [w * (1 - .55 * i / n) * (.35 + .65 * gr) * (1 if i < n else .3) for i in range(n + 1)], bk); m = (9, 5, 0)[dep] if dep < 3 else 0
            for i in range(m): k = int(n * ((.52 if dep == 0 else .35) + (.48 if dep == 0 else .65) * (i + .5) / m)); a = i * 2.4 + dep * 1.3 + r.uniform(-.4, .4); s_ = N3(np.cross(d, (math.cos(a), math.sin(a), .2))); br(P[k], N3(d * .40 + s_ * 1.25 + np.array([0, 0, .16])), ln * (.62 if dep == 0 else .55) * r.uniform(.8, 1.2), w * .42, dep + 1, t0 + .20 + .10 * i / m)
            if dep >= 1:
                for i in range(52 if dep == 2 else 24):
                    q = P[int(n * (.25 + .75 * (i + .5) / (52 if dep == 2 else 24)))]; e = N3(r.normal(size=3) + np.array([0, 0, .3])); lf = gr ** 2; q = q + r.normal(size=3) * .13 * gr
                    c = ((.03, .13, .02), (.20, .46, .07)) if r.rand() < .74 else ((.26, .17, .02), (.82, .62, .14)); L.add(q, e, (0, 0, 1), .165 * lf * r.uniform(.8, 1.3), 0, c[0], c[1], .10, .5, 7, 5, 1.2)
        for a in range(3): q = a * 2.1; br((.10 * math.cos(q), .10 * math.sin(q), -.05), (.10 * math.cos(q), .10 * math.sin(q), 1), 2.15, .24, 0, 0)
        for i in range(10): a = i / 10 * math.tau + .3; tube(sc, [(math.cos(a + .5 * t) * 1.05 * t * g ** .5, math.sin(a + .5 * t) * 1.05 * t * g ** .5, .26 * (1 - t) ** 2.2 - .02) for t in np.linspace(0, 1, 14)], [.12 * (1 - t) * g ** .5 + .004 for t in np.linspace(0, 1, 14)], bk)
        L.put(sc, fm); day(sc, 1.15); camera(sc, 4.9, 400, 480, .42); sc.camera.location += Vector((0, 0, 1.95)); go(sc, f'tree_{f}')
if 'gl' in W5:
    for f in range(8):
        sc = reset(); L = Leaves(); M_ = Matrix.Rotation(f / 8 * math.tau, 4, 'Z'); L.add((0, 0, -.62), (0, 0, 1), (0, -1, 0), 1.35, 1, (.06, .30, .04), (.50, .84, .18), .16, .22, 61, 41, 1.35); fm, _ = material(1, False, .5); o = L.put(sc, fm); t = tube(sc, [(0, .02, -.86), (.02, .0, -.72), (0, 0, -.55)], .020, plain(.6, (.30, .42, .10), 0)); o.matrix_world = M_; t.matrix_world = M_; day(sc, 1.1); camera(sc, 1.80, 144, 176, .30); go(sc, f'gl_{f}')
if 'wreath' in W5:
    sc = reset(); r = np.random.RandomState(8); L = Leaves(); fm, _ = material(1, False, .5); gs = bark(1.5, (.06, .04, .02), (.36, .26, .13), .5)
    for v in range(5): R0 = 1.; P = [(R0 + .055 * math.sin(a * 7 + v * 1.26)) for a in np.linspace(0, math.tau, 220)]; A_ = np.linspace(0, math.tau, 220); tube(sc, [(p * math.cos(a), p * math.sin(a), .05 * math.cos(a * 7 + v * 1.26)) for p, a in zip(P, A_)], [.017 + .006 * math.sin(a * 23 + v) for a in A_], gs)
    for j in range(150):
        a = j / 150 * math.tau; o_ = np.array([math.cos(a), math.sin(a), 0]); tg = np.array([-math.sin(a), math.cos(a), 0]); s = 1 if j % 2 else -1; c = ((.03, .15, .02), (.24, .52, .08)) if j % 5 else ((.28, .19, .02), (.85, .66, .16)); L.add(o_ * (1 + s * .05), N3(tg * .9 + o_ * s * r.uniform(.4, 1.) + np.array([0, 0, .25])), (0, 0, 1), r.uniform(.17, .27), 0, c[0], c[1], .10, .4, 11, 7)
    for j in range(10): a = j / 10 * math.tau; L.flower((1.0 * math.cos(a), 1.0 * math.sin(a), .10), (0, 0, 1), .115, ((1, .97, .90), (1, .84, .60))[j % 2], 5, .6)
    L.put(sc, fm); day(sc, 1.1); light(sc, (0, .2, 1), 1.6, (1, 1, .9), 8); camera(sc, 2.75, 512, 512, 1.5705); go(sc, 'wreath_0')
if 'shard' in W5:
    for f in range(4):
        sc = reset(); r = np.random.RandomState(50 + f); bk = bark(f * 2.2, (.06, .035, .02), (.46, .32, .17), .1); th = plain(.45, (.66, .54, .33), 0); tube(sc, [(-.5 + t, .06 * math.sin(t * 4 + f), .05 * math.sin(t * 5 + f)) for t in np.linspace(0, 1, 14)], [.085 * math.sin(math.pi * (t * .86 + .06)) ** .8 * (1 - .6 * t) + .002 for t in np.linspace(0, 1, 14)], bk)
        for j in range(3): t = .2 + .22 * j; a = j * 2.2 + f; tube(sc, [(-.5 + t + .10 * s, .17 * s * math.cos(a), .17 * s * math.sin(a)) for s in np.linspace(0, 1, 5)], [.030 * (1 - s) + .001 for s in np.linspace(0, 1, 5)], th)
        day(sc, 1.2); camera(sc, 1.15, 96, 48, .3); go(sc, f'shard_{f}')
if 'clus' in W5:   # a flurry of leaves on the wind, tumbling as it goes by
    for f in range(8):
        sc = reset(); r = np.random.RandomState(77); L = Leaves(); fm, _ = material(1, False, .5)
        for j in range(30):
            x, y, z = r.normal() * .62, r.normal() * .34, r.normal() * .30; a0, b0, w1, w2 = r.uniform(0, 6.28, 2).tolist() + r.choice([-1, 1], 2).tolist(); t = f / 8 * math.tau; a, b = a0 + w1 * t, b0 + w2 * t; D = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]); u = np.array([-math.sin(a), math.cos(a), .4]); c = ((.03, .16, .02), (.26, .56, .09)) if j % 4 else ((.34, .24, .03), (.95, .76, .20)); x += .10 * math.sin(t + a0); z += .10 * math.cos(t + b0)
            L.add((x, y, z), D, u, r.uniform(.17, .30), 0 if j % 3 else 1, c[0], c[1], .16, .5, 11, 7, 1.2)
        L.put(sc, fm); day(sc, 1.15); camera(sc, 3.4, 240, 128, .3); go(sc, f'clus_{f}')
