#!/usr/bin/env python3
"""The druid's attacks in wood and soil, self-made, rendered with Cycles. blender -b -P tools/fx/earth.py -- <outdir> <bark dir> <mud dir> [what ...]
rt_f_0..11, rt_b_0..11: roots breaking out of the ground round a body and closing on it (near and far half), as they grow · clod_0..13: soil thrown up by the blow · lnc_0..7: a spear of root wood turning about its length · brk_0..9: the spear bursting · chunk_0..7: single clods and splinters
bark dir, mud dir: a scanned tile each (base_color.jpg, height.jpg, roughness.jpg; Poly Haven, CC0)"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; OUT, BARK, MUD = A[:3]; W = [a for a in A[3:] if not a.startswith('n=')] or ['rt', 'clod', 'lnc', 'brk', 'chunk']; os.makedirs(OUT, exist_ok=True)
N3 = lambda v: np.asarray(v, float) / max(1e-9, float(np.linalg.norm(v))); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
def reset(samples=72):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_denoising = True
    try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in p.devices]; c.device = 'GPU'
    except Exception as e: print('no gpu', e)
    s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '8'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.60, .66, .74, 1); b.inputs[1].default_value = .42
    for d, e, col, an in (((-18.4, 1.4, 22), 3.6, (1, .95, .86), 2.5), ((9, 12, 7), 1.5, (.70, .80, 1), 9)):   # the sun of the world, and a cool edge from behind
        L = bpy.data.lights.new('l', 'SUN'); L.energy = e; L.color = col; L.angle = math.radians(an); o = bpy.data.objects.new('l', L); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
    return s
def camera(s, width, rx, ry, pitch, up=0.):
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = width * max(1, ry / rx); o = bpy.data.objects.new('c', c); d = Vector((0, -math.cos(pitch), math.sin(pitch))); o.location = d * 30 + Vector((0, 0, up)); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o); s.camera = o; s.render.resolution_x = rx; s.render.resolution_y = ry
ONLY = next((a[2:].split(',') for a in A if a.startswith('n=')), None)
def go(s, n):
    if ONLY and n not in ONLY: return
    s.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True)
def tile(name, d, scale, tint=(1, 1, 1), val=1., sat=1., bump=.02, rough=.0, dirt=0., pale=0.):
    """a scanned tile on the mesh's own UV; dirt: soil clings to it below this height; pale: bare wood toward UV v = 1"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); uv = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (*scale, 1); L.new(uv.outputs[0], mp.inputs[0])
    def im(d, f, col): t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(next(x for x in (f'{d}/{f}.jpg', f'{d}/{f}.png') if os.path.exists(x)), check_existing=True); t.image.colorspace_settings.name = 'sRGB' if col else 'Non-Color'; L.new(mp.outputs[0], t.inputs[0]); return t
    c, h, r = im(d, 'base_color', 1), im(d, 'height', 0), im(d, 'roughness', 0); q = N.new('ShaderNodeHueSaturation'); q.inputs['Saturation'].default_value = sat; q.inputs['Value'].default_value = val; L.new(c.outputs[0], q.inputs['Color']); x = N.new('ShaderNodeMixRGB'); x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[2].default_value = (*tint, 1); L.new(q.outputs[0], x.inputs[1]); out = x.outputs[0]
    def mix(fac, a, col): k = N.new('ShaderNodeMixRGB'); L.new(fac, k.inputs[0]); L.new(a, k.inputs[1]); k.inputs[2].default_value = (*col, 1); return k
    if dirt: g = N.new('ShaderNodeNewGeometry'); z = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], z.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 5; L.new(g.outputs['Position'], n.inputs['Vector']); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 1.5 * dirt; a.inputs[2].default_value = -.25 * dirt; L.new(n.outputs[0], a.inputs[0]); k = N.new('ShaderNodeMapRange'); L.new(z.outputs[2], k.inputs[0]); L.new(a.outputs[0], k.inputs[1]); k2 = N.new('ShaderNodeMath'); k2.operation = 'ADD'; k2.inputs[1].default_value = .28 * dirt; L.new(a.outputs[0], k2.inputs[0]); L.new(k2.outputs[0], k.inputs[2]); k.inputs[3].default_value = .88; k.inputs[4].default_value = 0; out = mix(k.outputs[0], out, (.045, .030, .019)).outputs[0]
    if pale: z = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], z.inputs[0]); k = N.new('ShaderNodeMapRange'); L.new(z.outputs[1], k.inputs[0]); k.inputs[1].default_value = pale; k.inputs[2].default_value = pale + .07; k.inputs[4].default_value = .82; out = mix(k.outputs[0], out, (.40, .30, .18)).outputs[0]
    L.new(out, b.inputs['Base Color']); L.new(r.outputs[0], b.inputs['Roughness']); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = 1.; u.inputs['Distance'].default_value = bump; L.new(h.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal']); return m
def mesh(s, V, F, UV, mt):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); l = me.uv_layers.new(name='UVMap'); idx = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); UV = np.asarray(UV, float)[idx]
    k = 0
    for p in me.polygons:   # the seam: no face runs back across the whole tile
        q = UV[p.loop_start:p.loop_start + p.loop_total]; 
        if q[:, 0].max() - q[:, 0].min() > .5: q[q[:, 0] < .5, 0] += 1
        p.use_smooth = True
    l.data.foreach_set('uv', UV.ravel()); me.materials.append(mt); o = bpy.data.objects.new('m', me); s.collection.objects.link(o); return o
def tube(s, P, R, mt, ring=14, knob=.0, seed=0, v0=0., v1=1., cap=True):
    P = np.asarray(P, float); R = np.asarray(R, float); n = len(P); T = np.gradient(P, axis=0); T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]; q = np.random.RandomState(seed); ph = q.uniform(0, 6.3, 6)
    u = np.cross(T[0], (.31, .87, .38)); u /= np.linalg.norm(u); V, UV, F = [], [], []; a = np.arange(ring) / ring * math.tau
    for i in range(n):
        u = u - T[i] * (u @ T[i]); u /= max(1e-9, np.linalg.norm(u)); w = np.cross(T[i], u); t = i / max(1, n - 1)
        r = R[i] * (1 + knob * (.55 * np.sin(2 * a + ph[0] + t * 9) * math.sin(t * 17 + ph[1]) + .45 * np.sin(3 * a + ph[2] - t * 13) + .5 * math.sin(t * 23 + ph[3]) * math.sin(t * 41 + ph[4]))); V += list(P[i] + np.outer(np.cos(a) * r, u) + np.outer(np.sin(a) * r, w)); UV += [(k / ring, v0 + (v1 - v0) * t) for k in range(ring)]
    for i in range(n - 1):
        for k in range(ring): F.append((i * ring + k, i * ring + (k + 1) % ring, (i + 1) * ring + (k + 1) % ring, (i + 1) * ring + k))
    if cap: F += [tuple(range(ring))[::-1], tuple((n - 1) * ring + k for k in range(ring))]
    return mesh(s, V, F, UV, mt)
def rock(s, p, r, mt, seed, rot=(0, 0, 0), flat=1., kind=0):   # a clod: a ball of soil broken into planes and crumbs
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 0, 0)); o = bpy.context.object; q = np.random.RandomState(seed); n = len(o.data.vertices); V = np.zeros(n * 3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); D = V / np.linalg.norm(V, axis=1)[:, None]; k = np.ones(n)
    for _ in range(9): d = N3(q.normal(size=3)); k = np.minimum(k, q.uniform(.55, .92) / np.maximum(.05, D @ d))
    for f, a in ((3, .10), (7, .06), (15, .035)): e = q.normal(size=(3, 3)) * f; k = k * (1 + a * np.sin(D @ e.T + q.uniform(0, 6, 3)).sum(1) / 1.7)
    V = D * k[:, None] * np.array([1, q.uniform(.7, 1.), q.uniform(.6, .95) * flat]); o.data.vertices.foreach_set('co', (V * r).ravel()); l = o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); l.name = 'UVMap'; idx = np.zeros(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', (np.stack([V[:, 0] + V[:, 2] * .5, V[:, 1] + V[:, 2] * .5], 1) * .5 * max(.35, r * 4) + q.uniform(0, 1, 2))[idx].ravel()); o.data.materials.clear(); o.data.materials.append(mt); [setattr(f, 'use_smooth', True) for f in o.data.polygons]; o.rotation_euler = rot; o.location = tuple(p); return o
def ground(s):   # what is under the ground is not seen: the soil line cuts the picture, and the clods lie over the cut
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.015)); bpy.context.object.is_holdout = True
def half(P, R, near):   # the runs of a path on the near (y < 0) or far side of the body
    run = []; out = []
    for i, p in enumerate(P):
        if (p[1] < 0) == near: run.append(i)
        elif run: out.append(run + [i]); run = []
    if len(run) > 1: out.append(run)
    return [(P[r], R[r], r[0], r[-1]) for r in out if len(r) > 1]
bark = lambda **k: tile('bark', BARK, k.pop('scale', (1, 1)), **k); mud = lambda **k: tile('mud', MUD, (1, 1), **k)

# ---- roots: seven great ones and a tangle of thin, each a path known from the start, seen as far as it has grown
def roots():
    q = np.random.RandomState(27); L = []
    for v in range(22):
        big = v < 9; a0 = (v / 9 * math.tau + .35 if big else q.uniform(0, math.tau)) + q.uniform(-.2, .2); H = q.uniform(1.75, 2.55) if big else q.uniform(.55, 1.45); R0 = q.uniform(1.02, 1.28) if big else q.uniform(.8, 1.5); w = (q.uniform(.125, .16) if v % 2 == 0 else q.uniform(.07, .105)) if big else q.uniform(.022, .05); sw = q.choice([-1, 1]) * q.uniform(.5, 1.5); ph = q.uniform(0, 6.3, 9); s = np.linspace(0, 1, 90)
        reach = (-.28 if v % 3 == 0 else .16) if big else q.uniform(.2, .7); rr = R0 + .30 * np.sin(np.pi * np.minimum(1, s * 1.7)) * (1 if big else .5) - (R0 - reach) * np.array([sm(.12, 1., x) for x in s]); z = H * np.sin(np.pi / 2 * np.minimum(1, s * 1.25)) ** .9 - (.55 * H * np.clip(s - .72, 0, 1) ** 1.5 * 3.2 if big else 0) - .16
        g = lambda f, k: np.sin(s * f + ph[k]); wob = (.055 * g(11, 0) + .032 * g(23, 1) + .014 * g(47, 2)) * (1 if big else .8); a = a0 + sw * s ** 1.3 + (.10 * g(9, 3) + .05 * g(21, 4)) * np.minimum(1, s * 4); P = np.stack([(rr + wob) * np.cos(a), (rr + wob) * np.sin(a), z + .05 * g(15, 5) * np.minimum(1, s * 4) + .022 * g(37, 6)], 1)
        L.append(dict(P=P, w=w, big=big, d=q.uniform(0, .22) if big else q.uniform(.15, .45), seed=v, thin=[(q.uniform(.12, .9), q.uniform(-1.6, 1.6), q.uniform(.18, .46), q.uniform(0, 6.3, 3)) for _ in range(9 if big else 2)], barb=[(q.uniform(.2, .93), q.uniform(0, 6.3), q.uniform(.7, 1.3)) for _ in range(7 if big else 0)]))
    return L
def growth(g, near):
    s = reset(); ground(s); mt = bark(scale=(1, 3.2), val=.80, sat=.80, tint=(.80, .64, .50), bump=.045, dirt=.75); th = bark(scale=(.5, .6), val=1.5, sat=.5, tint=(.90, .78, .60), bump=.01); so = mud(val=.72, sat=.85, tint=(.85, .74, .62), bump=.03)
    for r in roots():
        k = min(1, max(0, (g - r['d']) / (1 - r['d']))); k = 1 - (1 - k) ** 2
        if k < .05: continue
        n = len(r['P']); m = max(4, int(n * k)); P = r['P'][:m]; t = np.linspace(0, 1, m); R = r['w'] * (.45 + .55 * k) * np.maximum(.0, 1 - t) ** .72 * (1 + .30 * np.exp(-(t / .10) ** 2)) + .0035
        for p, w, i, j in half(P, R, near): tube(s, p, w, mt, 18 if r['big'] else 9, .36, r['seed'], i / n, j / n, cap=False)
        for f, a, l, h in r['thin']:   # rootlets, hair-fine, still hanging with soil
            i = int(f * n)
            if i >= m - 4 or (P[i][1] < 0) != near: continue
            T = N3(P[i + 1] - P[i]); o = N3(np.cross(T, (math.cos(a), math.sin(a), .6))); e = min(1, (m - i) / (.2 * n)); u = np.linspace(0, 1, 16)[:, None]; l *= e; C = P[i] + o * l * u + T * l * .5 * u ** 2 + np.array([0, 0, -.55]) * l * u ** 2 + np.stack([.05 * np.sin(u[:, 0] * 9 + h[0]), .05 * np.sin(u[:, 0] * 8 + h[1]), .03 * np.sin(u[:, 0] * 11 + h[2])], 1) * u * (l / .3); tube(s, C, (.016 if r['big'] else .009) * (1 - u[:, 0]) + .0028, mt, 6, 0, 1, 0, .12)
        for f, a, h in r['barb']:
            i = int(f * n)
            if i >= m - 6 or (P[i][1] < 0) != near: continue
            T = N3(P[i + 1] - P[i]); o = N3(np.cross(T, (math.cos(a), math.sin(a), .3)) + T * .55); w = R[i]; u = np.linspace(0, 1, 8)[:, None]; l = (.10 + .9 * w) * h * min(1, (m - i) / (.15 * n)); tube(s, P[i] + o * (w * .5 + l * u) + np.array([0, 0, .10]) * l * u ** 2, .30 * w * (1 - u[:, 0]) ** .9 + .0012, th, 7, 0, 1, 0, .2)
    q = np.random.RandomState(5); k = 1 - (1 - min(1, g / .5)) ** 2   # the ground heaved up round the foot of each
    for v in range(230):
        a = q.uniform(0, math.tau); d = 1.10 + q.normal() * .22; e = q.uniform(.015, .10) * (1 if v % 6 else 1.45); sd = q.randint(1 << 30); ro = q.uniform(0, 6, 3); y = d * math.sin(a)
        if (y < 0) != near: continue
        rock(s, (d * math.cos(a) * (.8 + .2 * k), y * (.8 + .2 * k), e * .25 * k - .04), e * (.25 + .75 * k), so, sd, ro, .8)
    return s
if 'rt' in W:
    for nm, near in (('f', True), ('b', False)):
        for i in range(12): s = growth((i + 1) / 12, near); camera(s, 3.7, 288, 320, .5, 1.18); go(s, f'rt_{nm}_{i}')
# ---- the soil thrown up
if 'clod' in W:
    q = np.random.RandomState(9); C = []
    for v in range(190): a = q.uniform(0, math.tau); sp = abs(q.normal()) * 1.25 + .25; C.append((a, sp, q.uniform(2.4, 6.4) * (1 - .28 * min(1, sp / 2.4)), q.uniform(.012, .075) * (1 if v % 7 else 1.75), q.uniform(0, 6, 3), q.normal(size=3) * 7, q.randint(1 << 30), q.uniform(.1, .75)))
    for f in range(14):
        s = reset(); ground(s); so = mud(val=.70, sat=.85, tint=(.85, .74, .62), bump=.03); t = (f + .6) / 20
        for a, sp, up, r, ro, w, sd, d0 in C:
            z = .05 + up * t - 6.2 * t * t
            if z < -.05: continue
            d = d0 + sp * t; rock(s, (d * math.cos(a), d * math.sin(a), z), r * min(1, .5 + t * 5), so, sd, tuple(ro + w * t), .85)
        camera(s, 4.4, 320, 320, .5, 1.25); go(s, f'clod_{f}')
# ---- the spear: three roots wrung together to a hard, bare point
def spear(s, tw, mt, pt, cut=None):
    q = np.random.RandomState(4); S = np.linspace(0, 1, 120)
    for v in range(4):
        a = v / 4 * math.tau + tw; rad = np.array([.088 * sm(-.05, .22, t) * (1 - sm(.55, .99, t)) ** .8 + .006 for t in S]); ph = q.uniform(0, 6.3, 3); P = np.stack([-1.45 + 2.9 * S, rad * np.cos(a + S * 9.5 + .25 * np.sin(S * 17 + ph[0])), rad * np.sin(a + S * 9.5 + .25 * np.sin(S * 15 + ph[1]))], 1); w = np.array([(.060 * (1 - .45 * t) * (1 - sm(.74, 1., t)) + .0035) * (.55 + .45 * sm(0, .10, t)) for t in S]) * (1 + .12 * np.sin(S * 37 + ph[2])); tube(s, P, w, mt, 12, .22, v, 0, 1)
        for j in range(8):   # thorns as long as a finger, swept back
            t = .12 + .72 * (j + q.uniform(.1, .9)) / 8; i = int(t * 119); o = N3((-.85, math.cos(a + t * 9.5), math.sin(a + t * 9.5))); u = np.linspace(0, 1, 8)[:, None]; l = q.uniform(.16, .34); tube(s, P[i] + o * l * u - np.array([.10, 0, 0]) * u ** 2, .032 * (1 - u[:, 0]) ** .9 + .001, pt, 7, 0, 1, 0, .1)
        C = P[2] + np.stack([-.34 * S[:40] * 3, .07 * np.sin(S[:40] * 21 + ph[0]) * S[:40] * 3, .07 * np.sin(S[:40] * 19 + ph[1]) * S[:40] * 3], 1); tube(s, C, .020 * (1 - S[:40] * 3).clip(0) + .002, mt, 7, 0, 1, 0, .1)   # the frayed butt
    c = np.linspace(.60, 1.02, 50); tube(s, np.stack([-1.45 + 2.9 * c, .006 * np.sin(c * 30), 0 * c], 1), .062 * (1 - (c - .60) / .42) ** .85 + .0012, pt, 12, .10, 3, 0, .6)
if 'lnc' in W:
    for f in range(8): s = reset(); spear(s, f / 8 * math.tau, bark(scale=(1, 4), val=1.05, sat=.72, tint=(.80, .66, .52), bump=.03), bark(scale=(.6, 1.6), val=1.75, sat=.55, tint=(.92, .80, .60), bump=.012)); camera(s, 3.5, 384, 96, .25); go(s, f'lnc_{f}')
# ---- and bursting where it struck: it came from the left (x < 0), the splinters go on and up
if 'brk' in W:
    q = np.random.RandomState(12); C = []
    for v in range(64): a = q.normal(0, .75); sp = q.uniform(1.2, 6.); C.append((np.array([math.cos(a) * sp, math.sin(a) * sp * .8, q.uniform(-.4, 3.6)]), q.uniform(.10, .46) * (1 if v % 4 else 1.6), q.uniform(0, 6, 3), q.normal(size=3) * 9, v, q.normal(size=3) * .10))
    for f in range(10):
        s = reset(); mt = bark(scale=(.7, 1.2), val=1.05, sat=.72, tint=(.80, .66, .52), bump=.02); pt = bark(scale=(.5, .8), val=1.9, sat=.5, tint=(.92, .80, .60), bump=.01); so = mud(val=.72, sat=.85, tint=(.85, .74, .62), bump=.03); t = (f + .5) / 20; dr = (1 - math.exp(-4.5 * t)) / 4.5
        for vel, l, ro, w, v, p0 in C:
            p = p0 + vel * dr + np.array([0, 0, -4.2 * t * t]); u = np.linspace(-.5, .5, 12); r_ = l * .085
            if v % 9 == 8: rock(s, p, .05, so, v, tuple(ro + w * t)); continue
            o = tube(s, np.stack([u * l, .05 * l * np.sin(u * 7 + v), .04 * l * np.sin(u * 9 + v * 2)], 1), np.array([r_ * (1 - abs(x) * 1.9) ** .8 + .0015 if abs(x) < .5 else .0015 for x in u]), pt if v % 3 == 0 else mt, 7, .25, v, 0, .3); o.rotation_euler = tuple(ro + w * t); o.location = tuple(p)
        camera(s, 4.0, 320, 256, .5, .25); go(s, f'brk_{f}')
if 'chunk' in W:
    for f in range(8):
        s = reset(); so = mud(val=.74, sat=.85, tint=(.85, .74, .62), bump=.03); mt = bark(scale=(.7, 1.2), val=1.05, sat=.72, tint=(.80, .66, .52), bump=.02)
        if f < 5: rock(s, (0, 0, 0), .42, so, 70 + f, (f, f * 2, 1))
        else: u = np.linspace(-.5, .5, 24); tube(s, np.stack([u * .95, .06 * np.sin(u * 7 + f), .05 * np.sin(u * 9 + f)], 1), .075 * np.clip(1 - np.abs(u) * 1.95, 0, 1) ** .7 + .003, mt, 10, .3, f, 0, .5)
        camera(s, 1.05, 72, 72, .5); go(s, f'chunk_{f}')
print('EARTH DONE')
