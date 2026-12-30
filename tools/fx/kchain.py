#!/usr/bin/env python3
"""The iron of the knight's 체인 바인드, self-made, modelled and rendered with Cycles. python tools/fx/kchain.py <outdir>
tile_0..3.png: one period (two links) of a taut chain, seamless end to end · hook.png: a grapnel pointing right · pin.png: a ringed stake, point down
python tools/fx/kchain.py <outdir> gleam: the same iron with nothing but what it mirrors of a cold sky above it (g_*.png, for kgleam_pack.py)"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); GL = 'gleam' in sys.argv; PITCH = .62                      # distance between link centres (one link is 1 long)
def scene(w, h, scale, cx=0, cy=0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 64; s.cycles.use_denoising = True; s.render.film_transparent = True; s.render.resolution_x = w; s.render.resolution_y = h; s.view_settings.view_transform = 'Standard'; s.render.image_settings.color_mode = 'RGBA'; s.render.threads_mode = 'FIXED'; s.render.threads = 4
    W = bpy.data.worlds.new('w'); s.world = W; W.use_nodes = True; T = W.node_tree; b = T.nodes['Background']; c = T.nodes.new('ShaderNodeTexCoord'); v = T.nodes.new('ShaderNodeTexNoise'); v.inputs['Scale'].default_value = 2.4; r = T.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .42; r.color_ramp.elements[0].color = (.03, .032, .04, 1); r.color_ramp.elements[1].position = .62; r.color_ramp.elements[1].color = (.95, .88, .78, 1); T.links.new(c.outputs['Generated'], v.inputs[0]); T.links.new(v.outputs[0], r.inputs[0]); T.links.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = 0 if GL else .7
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale; cam.location = (cx, cy, 10); s.collection.objects.link(cam); s.camera = cam
    for d, e, col in (((-.15, .85, .75), 5.2, (.8, .9, 1)),) if GL else (((-.25, .9, .9), 4.6, (1, .93, .82)), ((.3, -.9, .35), 1.3, (.55, .7, 1))):
        l = bpy.data.lights.new('l', 'SUN'); l.energy = e; l.color = col; l.angle = .7 if GL else .12; o = bpy.data.objects.new('l', l); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
    return s
def iron(seed, shift=0):
    m = bpy.data.materials.new('i'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value = 1 if GL else .92; c = N.new('ShaderNodeTexCoord')
    def noise(sc, d=8, rough=.6):
        n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['W'].default_value = seed * 7.3; n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = rough; L.new(c.outputs['Object'], n.inputs['Vector']); return n
    a = noise(5); r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .36; r.color_ramp.elements[0].color = (.10, .045, .022, 1); r.color_ramp.elements[1].position = .56; r.color_ramp.elements[1].color = (.46, .44, .42, 1); L.new(a.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs['Base Color'])
    q = N.new('ShaderNodeMapRange'); q.inputs[1].default_value = .35; q.inputs[2].default_value = .6; q.inputs[3].default_value = .72; q.inputs[4].default_value = .27; L.new(a.outputs[0], q.inputs[0]); L.new(q.outputs[0], b.inputs['Roughness'])
    h = noise(11, 6); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .5; u.inputs['Distance'].default_value = .05; L.new(h.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal']); return m
def tube(s, pts, rad, mat, cyc=False, M=None):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = 1; c.bevel_resolution = 6; c.use_fill_caps = True; p = c.splines.new('POLY'); p.points.add(len(pts) - 1)
    for i, q in enumerate(pts): p.points[i].co = (*q, 1); p.points[i].radius = rad[i] if hasattr(rad, '__len__') else rad
    p.use_cyclic_u = cyc; p.use_smooth = True; o = bpy.data.objects.new('t', c); s.collection.objects.link(o); c.materials.append(mat)
    if M: o.matrix_world = M
    return o
def link(s, x, roll, mat, r=.078):                                          # a stadium: two straight sides, two round ends
    a, b = .26, .20; P = [(a + b * math.cos(t), b * math.sin(t), 0) for t in [(-.5 + i / 14) * math.pi for i in range(15)]] + [(-a + b * math.cos(t), b * math.sin(t), 0) for t in [(.5 + i / 14) * math.pi for i in range(15)]]
    return tube(s, P, r, mat, True, Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(roll, 4, 'X'))
def bez(a, b, c, d, n=22): return [tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * d[k] for k in range(3)) for t in [i / (n - 1) for i in range(n)]]
def go(s, n): s.render.filepath = f"{OUT}/{'g_' if GL else ''}{n}.png"; bpy.ops.render.render(write_still=True)
for k in range(4):
    s = scene(248, 144, PITCH * 2, PITCH / 2 + PITCH / 2); m = [iron(k * 2 + 2), iron(1)]     # cut through the middle of the edge-on link, which is the same in every tile
    for i in range(-3, 4): link(s, i * PITCH, math.radians(104 if i % 2 == 0 else 14), m[1 if i % 2 == 0 else 0])
    go(s, f'tile_{k}')
s = scene(384, 288, 3.0); m = iron(20); m2 = iron(21); tube(s, [(-1.0, 0, 0), (-.2, 0, 0), (.35, 0, 0)], [.10, .15, .17], m)
tube(s, [(-1.13 + .17 * math.cos(t), .17 * math.sin(t), 0) for t in [i / 20 * 6.283 for i in range(20)]], .06, m2, True)
for x, r in ((-.78, .16), (-.1, .21), (.12, .21)): tube(s, [(x - .05, 0, 0), (x + .05, 0, 0)], r, m2)
for an in (12, 102, 192, 282):                                                # four claws, their points curled back, each with a barb
    R = Matrix.Rotation(math.radians(an), 4, 'X'); P = bez((.25, .05, 0), (1.15, .10, 0), (1.45, .62, 0), (.72, .98, 0)); tube(s, P, [.13 * (1 - (i / 21) ** 2.2 * .93) for i in range(22)], m, False, R); q = P[15]; tube(s, [q, (q[0] - .10, q[1] - .13, 0), (q[0] - .25, q[1] - .17, 0)], [.07, .045, .004], m, False, R)
tube(s, [(.3, 0, 0), (.62, 0, 0), (1.12, 0, 0)], [.16, .12, .005], m); go(s, 'hook')
s = scene(144, 288, 3.0); m = iron(30); m2 = iron(31); tube(s, [(0, 1.05, 0), (0, .3, 0), (0, -1.35, 0)], [.16, .15, .01], m); tube(s, [(0, 1.14, 0), (0, .92, 0)], .27, m2); tube(s, [(.22 * math.cos(t), .62 + .22 * math.sin(t), .16) for t in [i / 20 * 6.283 for i in range(20)]], .055, m2, True); go(s, 'pin')
