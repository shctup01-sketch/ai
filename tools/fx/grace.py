#!/usr/bin/env python3
"""Glass and brass for the mage's quiet spells, self-made, rendered with Cycles. python tools/fx/grace.py <outdir> [what ...]
lot_f_0..7.png, lot_b_0..7.png: a lotus of light opening round someone's feet (near and far petals) · cry_0..7.png: a floating crystal, one turn · dial.png, hand_0..1.png: a great clock face seen from straight above, and its hands"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'knight.py'), encoding='utf-8').read().split("\nif 'shield' in WH")[0]; W2 = sys.argv[2:] or ['lot', 'cry', 'dial']; exec(src)
def glass(col, emit, clear=.75, rough=.12):
    m, b = material(emit, False, rough); b.inputs['Transmission Weight'].default_value = clear; b.inputs['IOR'].default_value = 1.35; b.inputs['Coat Weight'].default_value = .8; b.inputs['Coat Roughness'].default_value = .05; return m
if 'lot' in W2:
    for half in 'fb':
        for f in range(8):
            sc = reset(); sc.cycles.samples = 48; sc.cycles.max_bounces = 7; op = sm(-.12, 1, f / 7); mt = glass(None, .55, .25, .22); nu, nv = 26, 40
            for ring, (n, L, w, a0, a1, r0) in enumerate(((10, 1.02, .36, .10, 1.32, .34), (8, .84, .32, .06, .92, .26), (6, .62, .25, .02, .52, .18))):
                for i in range(n):
                    az = (i + .5 * (ring % 2)) / n * math.tau + .16; 
                    if (math.sin(az) < 0) != (half == 'f'): continue
                    U, V = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv)); lean = a0 + (a1 - a0) * op * (1 + .06 * math.sin(i * 2.7)); wd = w * np.sin(np.pi * np.clip(V, 0, 1) ** .62) ** .8 * (1 - .15 * V) * (.55 + .45 * op) + .002; x = U * wd; cur = lean * (.62 + .55 * V); dV = L / (nv - 1); r = r0 + np.cumsum(np.sin(cur), 0) * dV; z = np.cumsum(np.cos(cur), 0) * dV * 1.0 + .16 * U ** 2 * wd / w * (1 - .3 * op); z += .03 * np.exp(-((V - 1) / .08) ** 2)
                    vein = .5 + .5 * np.cos(U * 22 + 0 * V); tip = np.clip(V * 1.1, 0, 1); edge = sm(.72, 1, np.abs(U)); hot = np.stack([.62 + .38 * tip, .42 + .40 * tip, .14 + .34 * tip], -1) * (.10 + .10 * vein * (1 - V) + .55 * edge * (.4 + .6 * V) + .40 * np.exp(-(U / .06) ** 2) * (1 - .6 * V) + .25 * (1 - V) ** 2)[..., None]; col = np.stack([.95 + 0 * V, .40 + .36 * tip ** 1.5 + .12 * edge, .08 + .50 * tip ** 2 + .2 * edge], -1)
                    ca, sa = math.cos(az), math.sin(az); P = np.stack([r * ca - x * sa, r * sa + x * ca, z], -1); mesh(sc, 'p', P.reshape(-1, 3).tolist(), grid(nu, nv).tolist(), {'col': col.reshape(-1, 3), 'hot': hot.reshape(-1, 3)}, mt)
            world(sc, (.9, .7, .4), .22); light(sc, SUN, 2.8, (1, .95, .85)); light(sc, (.6, .8, .5), 1.0, (1, .85, .55), 10); camera(sc, 3.1, 288, 208, .5); sc.camera.location += Vector((0, 0, .36)); go(sc, f'lot_{half}_{f}')
if 'cry' in W2:
    for f in range(8):
        sc = reset(); sc.cycles.samples = 48; sc.cycles.max_bounces = 10; r = np.random.RandomState(3); mt = glass(None, .35, .25, .06); k = 6; an = [(i + r.uniform(-.2, .2)) / k * math.tau + f / 8 * math.tau / 1 for i in range(k)]; V = []; lv = ((-.55, .26), (-.10, .40), (.34, .36), (.60, .22)); [V.extend([(R * r.uniform(.9, 1.1) * math.cos(a), R * r.uniform(.9, 1.1) * math.sin(a), z) for a in an]) for z, R in lv]; V += [(0, 0, -1.25), (.03, 0, 1.05)]; F = []
        for j in range(3): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
        F += [(i, 4 * k, (i + 1) % k) for i in range(k)] + [(3 * k + i, 3 * k + (i + 1) % k, 4 * k + 1) for i in range(k)]; z = np.array([v[2] for v in V]); g = np.clip(1 - np.abs(z) * .9, 0, 1); o = mesh(sc, 'c', V, F, {'col': np.stack([.26 + .16 * g, .07 + .12 * g, .72 + .2 * g], 1), 'hot': np.stack([.30 + .25 * g, .10 + .2 * g, .75 + .2 * g], 1) * .40}, mt, False); md = o.modifiers.new('b', 'BEVEL'); md.width = .02; md.segments = 2
        T = sc.world.node_tree; studio(sc, 1.2); camera(sc, 2.6, 72, 120, .25); sc.camera.location += Vector((0, 0, -.10)); go(sc, f'cry_{f}')
if 'dial' in W2:
    def top(sc, n, s, ox=0, oy=0): c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = s; c.location = (ox, oy, 10); sc.render.resolution_x = n[0]; sc.render.resolution_y = n[1]
    pl = lambda: plain(.26, (.85, .58, .22)); gold = lambda s=1: metal(.10, 4 + s, 0, (.86, .58, .22)); W1 = lambda k: white(k) * 1.0
    def ringm(sc, r0, r1, h, mt): p = [(r0, 0), (r0, h), ((r0 + r1) / 2, h * 1.25), (r1, h), (r1, 0)]; n = 160; V = [(r * math.cos(i / n * math.tau), r * math.sin(i / n * math.tau), z) for r, z in p for i in range(n)]; F = [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(4) for i in range(n)]; mesh(sc, 'r', V, F, {'col': W1(len(V)), 'hot': np.zeros((len(V), 3))}, mt)
    def slab(sc, P, h, mt): n = len(P); V = [(x, y, 0) for x, y in P] + [(x, y, h) for x, y in P]; F = [tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; o = mesh(sc, 's', V, F, {'col': W1(2 * n), 'hot': np.zeros((2 * n, 3))}, mt, False); md = o.modifiers.new('b', 'BEVEL'); md.width = .012; md.segments = 2; return o
    def gear(sc, cx, cy, R, n, mt, rot=0, hole=.55):
        P = []
        for i in range(n):
            for u, r in ((-.32, .86), (-.18, 1), (.18, 1), (.32, .86)): a = (i + u) / n * math.tau + rot; P.append((cx + R * r * math.cos(a), cy + R * r * math.sin(a)))
        m = len(P); In = [(cx + R * hole * math.cos(math.atan2(y - cy, x - cx)), cy + R * hole * math.sin(math.atan2(y - cy, x - cx))) for x, y in P]; V = [(x, y, z) for z in (0, .07) for Q in (P, In) for x, y in Q]; F = [(2 * m + i, 2 * m + (i + 1) % m, 3 * m + (i + 1) % m, 3 * m + i) for i in range(m)] + [(i, (i + 1) % m, 2 * m + (i + 1) % m, 2 * m + i) for i in range(m)] + [(m + i, 3 * m + i, 3 * m + (i + 1) % m, m + (i + 1) % m) for i in range(m)]
        o = mesh(sc, 'g', V, F, {'col': W1(len(V)), 'hot': np.zeros((len(V), 3))}, mt, False); md = o.modifiers.new('b', 'BEVEL'); md.width = .008
        for i in range(5): a = i / 5 * math.tau + rot; tube(sc, [(cx, cy, .035), (cx + R * hole * 1.08 * math.cos(a), cy + R * hole * 1.08 * math.sin(a), .035)], .035 * R / .4, pl())
        ball(sc, (cx, cy, .04), .12 * R / .4, pl())
    sc = reset(); g, g2, dk = gold(1), gold(2), metal(.6, 8, 0, (.42, .28, .14)); pl0 = pl(); ringm(sc, 1.86, 1.99, .12, g); ringm(sc, 1.80, 1.83, .06, g2); ringm(sc, 1.30, 1.36, .10, g); ringm(sc, .60, .66, .08, g2)
    for i in range(60): a = i / 60 * math.tau; r = .10 if i % 5 == 0 else .05; tube(sc, [((1.80 - r) * math.cos(a), (1.80 - r) * math.sin(a), .04), (1.80 * math.cos(a), 1.80 * math.sin(a), .04)], .014 if i % 5 else .026, pl0)
    NUM = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']
    for i, t in enumerate(NUM):
        a = math.pi / 2 - (i + 1) / 12 * math.tau; wd = {'I': .06, 'V': .13, 'X': .13}; tot = sum(wd[c] for c in t); x = -tot / 2; ca, sa = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2); at = lambda px, py: ((1.55 + py) * math.cos(a) + px * ca, (1.55 + py) * math.sin(a) + px * sa, .05)
        for c in t:
            w = wd[c]; m0 = x + w / 2; L = {'I': [((m0, -.13), (m0, .13))], 'V': [((x + .02, .13), (m0, -.13)), ((m0, -.13), (x + w - .02, .13))], 'X': [((x + .02, -.13), (x + w - .02, .13)), ((x + .02, .13), (x + w - .02, -.13))]}[c]; [tube(sc, [at(*p), at(*q)], .021, pl0) for p, q in L]; x += w
    for i, (cx, cy, R, n) in enumerate(((.0, .0, .34, 16), (.72, .52, .40, 20), (-.66, .62, .34, 17), (-.70, -.55, .42, 21), (.62, -.70, .32, 16), (.0, 1.0, .22, 12), (.02, -1.02, .22, 12))): gear(sc, cx, cy, R, n, (g2, dk, g)[i % 3], i * .3)
    studio(sc, 1.05); light(sc, (-.5, .6, .9), 2.5, (1, .9, .7), 5); top(sc, (352, 352), 4.1); go(sc, 'dial')
    for i, (L, w) in enumerate(((1.55, .10), (1.02, .15))):
        sc = reset(); g = gold(6); slab(sc, [(-w * .55, -.28), (0, -.40), (w * .55, -.28), (w * .4, 0), (w, L * .62), (w * .3, L * .68), (0, L), (-w * .3, L * .68), (-w, L * .62), (-w * .4, 0)], .07, g); ball(sc, (0, 0, .05), .13, pl()); studio(sc, 1.05); light(sc, (-.5, .6, .9), 2.5, (1, .9, .7), 5); top(sc, (64, 352), 4.1); go(sc, f'hand_{i}')
