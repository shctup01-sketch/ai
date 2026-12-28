#!/usr/bin/env python3
"""Ground art for the mage's 플레임 필라: the earth split open by the fire, and its glow. Self-made, with the tools of meteor.py (same camera, same sun). python tools/fx/pillar.py <outdir>"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meteor.py'), encoding='utf-8').read().split("\nif 'crater' in WHAT")[0]; exec(src.replace('W = 11.0', 'W = 5.6'))
from scipy.spatial import cKDTree
sc = reset(); N = 700; g = np.linspace(-W / 2, W / 2, N); X, Y = np.meshgrid(g, g); x, y = X.ravel(), Y.ravel(); r = np.hypot(x, y); th = np.arctan2(y, x); n1, n2, n3, n4 = noise2(3), noise2(18), noise2(27), noise2(41)
rs = np.random.RandomState(8); pt = []                                                       # plates of baked earth: small by the vent, larger outside
for k, (rr, m) in enumerate(((.42, 6), (.80, 9), (1.25, 11), (1.75, 13), (2.3, 15), (2.9, 17))):
    for i in range(m): a = (i + rs.uniform(-.3, .3)) / m * 6.283 + k; q = rr * rs.uniform(.88, 1.12); pt.append((q * np.cos(a), q * np.sin(a)))
pt = np.array(pt); wx = x + (fbm(n1, x * 1.6, y * 1.6, 5) - .5) * .55; wy = y + (fbm(n2, x * 1.6, y * 1.6, 5) - .5) * .55; d, i = cKDTree(pt).query(np.stack([wx, wy], 1), k=2); gap = d[:, 1] - d[:, 0]; pid = i[:, 0]
R0 = .50 + (fbm(n3, np.cos(th) * 2 + 7, np.sin(th) * 2 + 7, 3) - .5) * .3; vent = np.clip((R0 - r) / .22, 0, 1)
reach = np.clip((2.35 - r) / 1.5, 0, 1); w = .035 + .13 * reach ** 1.5; crack = np.clip(1 - gap / w, 0, 1) * (reach > 0) * np.clip(reach * 3 + (fbm(n4, x * 1.3, y * 1.3, 3) - .5) * 2.6, 0, 1); crack = np.maximum(crack, vent)
tilt = (pt[pid] / (np.linalg.norm(pt[pid], axis=1) + .2)[:, None]); lift = rs.uniform(.03, .15, len(pt))[pid] * np.clip(1.9 - np.linalg.norm(pt, axis=1), 0, 1.3)[pid]; loc = ((x - pt[pid, 0]) * tilt[:, 0] + (y - pt[pid, 1]) * tilt[:, 1])      # plates tipped up toward the vent
rough = fbm(n3, x * 3, y * 3, 6) - .5; fine = fbm(n4, x * 11, y * 11, 4) - .5
h = np.clip(lift * (.75 - loc * 1.1), 0, .6) * np.clip(gap / .06, 0, 1) ** .5 - crack * .20 - vent * .35 + rough * .10 * reach + fine * .035
edge = np.clip((2.45 - r + (fbm(n2, x * 2.6, y * 2.6, 5) - .5) * 2.0) * .85, 0, 1); al = edge * edge * (3 - 2 * edge); h = h * al ** .5
earth = np.array([.095, .066, .042]); pale = np.array([.155, .112, .072]); char = np.array([.017, .014, .013]); t = np.clip(fbm(n4, x * 3, y * 3, 5) * 1.5 - .3, 0, 1)[:, None]; col = (earth * (1 - t) + pale * t) * rs.uniform(.75, 1.2, len(pt))[pid][:, None]
bn = np.clip(1.45 - r / 1.75 + rough * 1.1, 0, .93)[:, None]; col = col * (1 - bn) + char * bn; hot = np.clip(crack ** .8 * (.35 + .75 * reach) * (.55 + .8 * fbm(n1, x * 2.5, y * 2.5, 4)) + vent * .7, 0, 1) * al
idx = np.arange(N * N).reshape(N, N); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); keep = al[F].max(1) > .003; m, b = material(0, True); mesh(sc, 'g', np.stack([x, y, h], 1).tolist(), F[keep].tolist(), {'col': col, 'hot': heat(hot), 'al': al}, m)
ms, bs = material(0); hf = h.reshape(N, N)
for i in range(38):                                                                          # broken bits
    a = rs.uniform(0, 6.283); rr = rs.uniform(.7, 2.3); s = rs.uniform(.03, .10); px, py = rr * math.cos(a), rr * math.sin(a); gi, gj = int((py / W + .5) * (N - 1)), int((px / W + .5) * (N - 1)); v, f, v0 = lump(500 + i, 3); c = np.repeat((np.array([.105, .076, .055]) * rs.uniform(.35, 1))[None], len(v), 0); o = mesh(sc, 'r', v.tolist(), f, {'col': c, 'hot': np.zeros((len(v), 3))}, ms, False); o.scale = (s,) * 3; o.rotation_euler = rs.uniform(0, 6.28, 3); o.location = (px, py, hf[gi, gj] + s * .4)
ry = round(760 * (math.sin(PITCH) + .12)); camera(sc, W, 760, ry); world(sc, (.50, .60, .78), 1.1); L = light(sc, SUN, 3.6, (1, .94, .84)); sc.render.filepath = OUT + '/ground.png'; bpy.ops.render.render(write_still=True)
L.hide_render = True; world(sc, (0, 0, 0), 0); b.inputs['Emission Strength'].default_value = 2.2; sc.render.filepath = OUT + '/ground_hot.png'; bpy.ops.render.render(write_still=True)
