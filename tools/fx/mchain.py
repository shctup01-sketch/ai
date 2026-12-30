#!/usr/bin/env python3
"""The iron 만티푸스 throws: the knight's chain (kchain.py) twice as heavy, black with old rust, and the four-clawed hook he carries. blender -b --python tools/fx/mchain.py -- <outdir> <hook.glb>
tile_0..3.png: one period (two links) of a taut chain, seamless end to end · hook.png: his hook pointing right, seen from the game's height (the model itself is not kept here)"""
import sys, os
A = sys.argv[sys.argv.index('--') + 1:]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x', A[0]]
src = open(os.path.join(HERE, 'kchain.py'), encoding='utf-8').read(); exec(src[:src.index('for k in range(4):')])
q = bpy.context.preferences.addons['cycles'].preferences
def fast(s): s.cycles.samples = 128; s.view_settings.view_transform = 'Standard'
def rust(seed):                                                               # worn black iron; brown crust in the hollows, a little bare metal on the edges
    m = iron(seed); N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = N.new('ShaderNodeNewGeometry'); w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 9; w.inputs['Detail'].default_value = 10; w.inputs['Roughness'].default_value = .7; w.noise_dimensions = '4D'; w.inputs['W'].default_value = seed * 3.1
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .34; e[0].color = (.016, .013, .012, 1); e[1].position = .74; e[1].color = (.17, .062, .024, 1); k = e.new(.52); k.color = (.050, .026, .016, 1); L.new(w.outputs[0], r.inputs[0])
    p = N.new('ShaderNodeMapRange'); p.inputs[1].default_value = .53; p.inputs[2].default_value = .64; L.new(g.outputs['Pointiness'], p.inputs[0]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[7].default_value = (.24, .22, .20, 1); L.new(p.outputs[0], x.inputs[0]); L.new(r.outputs[0], x.inputs[6]); L.new(x.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = .55; [L.remove(l) for l in list(b.inputs['Roughness'].links)]; b.inputs['Roughness'].default_value = .62; u = next(n for n in N if n.type == 'BUMP'); u.inputs['Strength'].default_value = .85; u.inputs['Distance'].default_value = .035; return m
for k in range(4):
    s = scene(496, 288, PITCH * 2, PITCH); fast(s); m = [rust(k * 2 + 2), rust(1)]
    for i in range(-3, 4): link(s, i * PITCH, math.radians(104 if i % 2 == 0 else 14), m[1 if i % 2 == 0 else 0], .118)
    go(s, f'tile_{k}')
s = scene(768, 576, 2.35); fast(s); bpy.ops.import_scene.gltf(filepath=A[1]); o = next(o for o in s.objects if o.type == 'MESH'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print('hook', o.dimensions[:], [min(v.co[k] for v in o.data.vertices) for k in range(3)])
o.matrix_world = Matrix.Rotation(math.radians(20), 4, 'X') @ Matrix.Rotation(math.radians(90), 4, 'Y') @ o.matrix_world      # the ring (up) to the left, the claws to the right
go(s, 'hook')
