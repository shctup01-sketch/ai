#!/usr/bin/env python3
"""Ice for the mage's 블리자드, self-made, rendered with Cycles from the game's camera and sun (helpers from meteor.py). python tools/fx/bliz.py <outdir>
cl_0..4.png: clusters of ice standing out of the ground · sh_0..3.png: falling ice lances (point down) · fr_0..2.png: frost and drifted snow on the ground"""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meteor.py'), encoding='utf-8').read().split("\nif 'crater' in WHAT")[0]; WH = sys.argv[2:] or ['cl', 'sh', 'fr']; exec(src)
from mathutils import Matrix
def ice(clear=.5):
    m = bpy.data.materials.new('ice'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'col'; L.new(a.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .16; b.inputs['IOR'].default_value = 1.31; b.inputs['Transmission Weight'].default_value = clear; b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.12, .28, .5); b.inputs['Coat Weight'].default_value = .6; b.inputs['Coat Roughness'].default_value = .05
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 6; u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .22; u.inputs['Distance'].default_value = .06; L.new(n.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal'])
    b.inputs['Emission Color'].default_value = (.18, .5, 1, 1); b.inputs['Emission Strength'].default_value = .03; return m
def spike(sc, mat, rs, h, r, base, lean, az, snow=.25):
    k = rs.randint(5, 8); th = np.sort((np.arange(k) + rs.uniform(-.3, .3, k)) / k * 6.283); lv = [(-.15, 1), (.35, rs.uniform(.86, .98)), (.70, rs.uniform(.62, .78)), (.88, rs.uniform(.30, .42))]; V = []; F = []
    for z, q in lv: V += [(q * r * math.cos(t) * rs.uniform(.94, 1.06), q * r * math.sin(t) * rs.uniform(.94, 1.06), z * h) for t in th]
    V.append((r * rs.uniform(-.2, .2), r * rs.uniform(-.2, .2), h)); n = len(V) - 1
    for j in range(3): F += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    F += [(3 * k + i, 3 * k + (i + 1) % k, n) for i in range(k)]; z = np.array([v[2] for v in V]) / h; w = np.clip(1 - z * 1.5, 0, 1) ** 1.5; tip = np.clip((z - .7) * 2.2, 0, 1); c = np.stack([.10 + .72 * w + .5 * tip, .34 + .54 * w + .4 * tip, .66 + .32 * w + .25 * tip], 1).clip(0, 1); o = mesh(sc, 'i', V, F, {'col': c}, mat, False)
    o.matrix_world = Matrix.Translation(base) @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(lean, 4, 'Y'); md = o.modifiers.new('b', 'BEVEL'); md.width = r * .05; md.segments = 2; return o
def snowmat():
    m, b = material(0, False, .9); b.inputs['Subsurface Weight'].default_value = .4; b.inputs['Subsurface Radius'].default_value = (.05, .08, .12); return m
def lights(sc, dim=False):
    if not dim: world(sc, (.55, .70, 1.0), 1.0); light(sc, SUN, 3.4, (1, .97, .92)); light(sc, (.7, .8, .35), 2.6, (.55, .78, 1), 12); return
    T = sc.world.node_tree; b = T.nodes['Background']; c = T.nodes.new('ShaderNodeTexCoord'); v = T.nodes.new('ShaderNodeTexNoise'); v.inputs['Scale'].default_value = 2.2; v.inputs['Detail'].default_value = 1; q = T.nodes.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = .44; q.color_ramp.elements[0].color = (.004, .02, .07, 1); q.color_ramp.elements[1].position = .60; q.color_ramp.elements[1].color = (.55, .85, 1.3, 1)      # dark sky with bright patches: that is what ice shows in its faces
    T.links.new(c.outputs['Generated'], v.inputs['Vector']); T.links.new(v.outputs[0], q.inputs[0]); T.links.new(q.outputs[0], b.inputs[0]); b.inputs[1].default_value = .75; light(sc, SUN, 3.2, (1, .97, .92), 4); light(sc, (.8, .7, .3), 3.0, (.45, .75, 1), 8)
if 'cl' in WH:
    for i in range(5):
        sc = reset(); sc.cycles.max_bounces = 9; rs = np.random.RandomState(40 + i); mt = ice(); big = [1.0, .8, 1.15, .7, .9][i]; spike(sc, mt, rs, 1.75 * big, .25, (0, 0, 0), rs.uniform(-.12, .12), 0)
        for j in range(rs.randint(8, 11)): a = j * 2.4 + rs.uniform(-.3, .3); d = rs.uniform(.16, .46); spike(sc, mt, rs, rs.uniform(.45, 1.25) * big * (1.15 - d), rs.uniform(.09, .18), (d * math.cos(a), d * math.sin(a) * .9, 0), rs.uniform(.25, .75) * (d + .55), a)
        sn = snowmat(); n = noise2(70 + i); g = np.linspace(-1.1, 1.1, 120); X, Y = np.meshgrid(g, g); x, y = X.ravel(), Y.ravel(); r = np.hypot(x, y * 1.1); h = .26 * np.exp(-(r / .5) ** 2) + (fbm(n, x * 3, y * 3, 5) - .5) * .20 - .05 - .10 * r ** 2; idx = np.arange(14400).reshape(120, 120); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); keep = h[F].max(1) > 0; h2 = np.maximum(h, -.02)
        mesh(sc, 's', np.stack([x, y, h2], 1).tolist(), F[keep].tolist(), {'col': np.repeat([[.80, .87, .95]], 14400, 0), 'hot': np.zeros((14400, 3))}, sn); lights(sc, True)
        camera(sc, 2.6, 256, 256); c = sc.camera; c.location = c.location + c.matrix_world.to_3x3() @ Vector((0, 0, 0)) + Vector((0, 0, .75)); sc.render.filepath = f'{OUT}/cl_{i}.png'; bpy.ops.render.render(write_still=True)
if 'sh' in WH:
    for i in range(4):
        sc = reset(); sc.cycles.max_bounces = 9; rs = np.random.RandomState(80 + i); mt = ice(.45); o = spike(sc, mt, rs, 1.55, .19, (0, 0, .72), math.pi, rs.uniform(0, 6)); spike(sc, mt, rs, .55, .17, (0, 0, .70), .1, 1); spike(sc, mt, rs, .8, .09, (.12, 0, .55), math.pi - .12, 0); spike(sc, mt, rs, .7, .08, (-.10, .05, .6), math.pi + .14, 0); lights(sc, True); camera(sc, 2.6, 96, 256, 0.0); sc.render.filepath = f'{OUT}/sh_{i}.png'; bpy.ops.render.render(write_still=True)
if 'fr' in WH:
    for i in range(3):
        sc = reset(); n1, n2, n3 = noise2(200 + i), noise2(210 + i), noise2(220 + i); M = 420; g = np.linspace(-3.2, 3.2, M); X, Y = np.meshgrid(g, g); x, y = X.ravel(), Y.ravel(); r = np.hypot(x, y) / 3.1
        dr = fbm(n1, x * .55 + y * .25, y * 1.1, 5); f = fbm(n2, x * 2.2, y * 2.6, 6); vein = np.clip(1 - np.abs(fbm(n3, x * 2.0, y * 2.0, 5) - .5) * 16, 0, 1); cov = np.clip((dr - .40) * 4 + (f - .5) * 2.2, 0, 1) * np.clip((1 - r + (f - .5) * .5) * 3, 0, 1); al = np.clip(cov * .98 + vein * .5 * np.clip((1 - r) * 3, 0, 1) + .16 * np.clip((1 - r) * 2.5, 0, 1), 0, 1); h = cov * (.10 + .20 * np.clip(dr - .4, 0, 1)) + (f - .5) * .07 * cov
        col = np.array([.78, .86, .95]) * (.9 + .2 * f)[:, None]; idx = np.arange(M * M).reshape(M, M); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); keep = al[F].max(1) > .01; m, b = material(0, True, .7); mesh(sc, 'g', np.stack([x, y, h], 1).tolist(), F[keep].tolist(), {'col': col, 'hot': np.zeros((M * M, 3)), 'al': al}, m); lights(sc); camera(sc, 6.4, 384, round(384 * (math.sin(PITCH) + .02))); sc.render.filepath = f'{OUT}/fr_{i}.png'; bpy.ops.render.render(write_still=True)
