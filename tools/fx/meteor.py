#!/usr/bin/env python3
"""Meteor art for the mage's 메테오: the hole it leaves, the burning rock, thrown stones. All self-made (procedural geometry and shading), rendered with Cycles
from the game's own camera angle and sun. Needs bpy:  python tools/fx/meteor.py <outdir> [what ...]   then   python tools/fx/meteor_pack.py <outdir>
crater.png (lit ground, alpha) · crater_hot.png (glow only, black) · rock_00..11.png (tumbling, own fire light) · stone_0..7.png (cold clods)"""
import bpy, sys, math, os, random
import numpy as np
from mathutils import Vector
OUT = sys.argv[1]; WHAT = sys.argv[2:] or ['crater', 'rock', 'stone']; os.makedirs(OUT, exist_ok=True)
PITCH = float(os.environ.get('PITCH', '0.5')); SMP = int(os.environ.get('SMP', '96'))
SUN = Vector((-18.4, 1.4, 22)).normalized(); W = 11.0   # metres across the crater picture

def noise2(seed, n=257):
    r = np.random.RandomState(seed); g = r.rand(n, n)
    def f(x, y):
        x = np.asarray(x, float) + 1000; y = np.asarray(y, float) + 1000; xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); u = x - xi; v = y - yi; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v)
        a, b, c, d = g[yi % n, xi % n], g[yi % n, (xi + 1) % n], g[(yi + 1) % n, xi % n], g[(yi + 1) % n, (xi + 1) % n]; return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v
    return f
def fbm(f, x, y, o=5, ridg=0):
    v = 0; a = .5; t = 0; k = 1.0
    for _ in range(o):
        n = f(x * k + 17.3 * k, y * k - 9.1 * k); v = v + a * ((1 - np.abs(2 * n - 1)) if ridg else n); t += a; a *= .5; k *= 2.03
    return v / t
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SMP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Khronos PBR Neutral'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; return sc
def world(sc, col, s): b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = s
def light(sc, d, e, col, ang=2.5):
    o = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); o.data.energy = e; o.data.color = col; o.data.angle = math.radians(ang); return o
def camera(sc, scale, rx, ry, pitch=PITCH):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = scale; c.rotation_euler = (math.pi / 2 - pitch, 0, 0); c.location = Vector((0, -math.cos(pitch), math.sin(pitch))) * 40; c.data.clip_end = 200; sc.render.resolution_x = rx; sc.render.resolution_y = ry
def mesh(sc, name, v, f, attrs, mat, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.update(); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); m.materials.append(mat)
    for k, a in attrs.items():
        a = np.asarray(a, np.float32)
        if a.ndim == 2: at = m.color_attributes.new(k, 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.hstack([a, np.ones((len(a), 1), np.float32)]).ravel())
        else: at = m.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', a)
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    return o
def material(emit=0.0, alpha=False, rough=.95):
    m = bpy.data.materials.new('m'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    c = N.new('ShaderNodeAttribute'); c.attribute_name = 'col'; L.new(c.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    h = N.new('ShaderNodeAttribute'); h.attribute_name = 'hot'; L.new(h.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if alpha: a = N.new('ShaderNodeAttribute'); a.attribute_name = 'al'; L.new(a.outputs['Fac'], b.inputs['Alpha'])
    return m, b
def heat(I):
    I = np.clip(I, 0, 1); return np.stack([np.clip(I * 2.2, 0, 1), np.clip((I - .28) * 1.25, 0, 1), np.clip((I - .7) * 1.6, 0, 1)], 1)
def lump(seed, sub=5, amp=.42, cuts=9):
    """a broken stone: a ball planed by random cuts, then roughened"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.active_object; me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = [tuple(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o)
    r = np.random.RandomState(seed); d = np.ones(len(v))
    for _ in range(cuts): n = r.normal(size=3); n /= np.linalg.norm(n); c = v @ n; k = r.uniform(.62, .9); d = np.where(c > 1e-3, np.minimum(d, k / np.maximum(c, 1e-3)), d)
    a, b = noise2(seed + 5), noise2(seed + 9); n = (fbm(a, v[:, 0] * 2 + v[:, 2] * 1.3, v[:, 1] * 2 - v[:, 2], 5) + fbm(b, v[:, 1] * 2.2 + 4, v[:, 2] * 2.2 + v[:, 0], 5)) / 2 - .5
    return v * (d * (1 + amp * n))[:, None] * (1, r.uniform(.78, .95), r.uniform(.72, .95)), f, v

if 'crater' in WHAT:
    sc = reset(); N = 760; g = np.linspace(-W / 2, W / 2, N); X, Y = np.meshgrid(g, g); x, y = X.ravel(), Y.ravel(); r = np.hypot(x, y); th = np.arctan2(y, x)
    n1, n2, n3, n4 = noise2(3), noise2(8), noise2(21), noise2(44); cx, sx = np.cos(th), np.sin(th)
    wob = (fbm(n1, cx * 1.6 + 5, sx * 1.6 + 5, 3) - .5) * .9; R0 = 2.55 + wob; q = r / R0                      # q = 1 on the crest of the rim, which is not a circle
    ray = fbm(n2, cx * 5 + 9, sx * 5 + 9, 3, 1)                                                              # streaks of thrown earth
    rough = fbm(n3, x * 1.7, y * 1.7, 6) - .5; fine = fbm(n4, x * 6, y * 6, 4) - .5; clod = np.clip(fbm(n2, x * 3.1, y * 3.1, 4, 1) - .55, 0, 1)
    bowl = np.where(q < 1, -.95 * (1 - q ** 2.2) , 0); rim = .24 * np.exp(-((q - 1.03) / .2) ** 2) * (.75 + .5 * ray); eject = .13 * np.clip(1.95 - q, 0, 1) ** 1.4 * (q > .9) * (.3 + 1.2 * ray)
    terr = .10 * np.sin(np.clip(q, 0, 1) * 15 + wob * 4) * (q < .95) * (q > .3)                               # slumped steps inside the wall
    h = bowl + rim + eject + terr + rough * (.40 * np.exp(-((q - .85) / .5) ** 2) + .05) + fine * .09 * np.clip(2.1 - q, 0, 1) + clod * .34 * np.exp(-((q - 1.1) / .35) ** 2)
    edge = np.clip((1.98 - q - (1 - ray) * .75 - (fbm(n1, x * 2.3, y * 2.3, 5) - .5) * .9) * 2.2, 0, 1); al = edge * edge * (3 - 2 * edge); h = h * al ** .5
    earth = np.array([.150, .098, .060]); pale = np.array([.27, .195, .125]); char = np.array([.018, .015, .014]); t = np.clip(fbm(n4, x * 2.2, y * 2.2, 5) * 1.5 - .3, 0, 1)[:, None]
    col = earth * (1 - t) + pale * t; bn = np.clip(1.2 - q + rough * .9, 0, 1)[:, None] ** .7; col = col * (1 - bn) + char * bn; soot = np.clip(.62 - .32 * np.abs(q - 1.35) + rough, 0, .75)[:, None]; col = col * (1 - soot * .55) + char * soot * .55
    vein = np.clip(1 - np.abs(fbm(n1, x * 1.25 + 3, y * 1.25, 5) - .5) * 26, 0, 1); vein2 = np.clip(1 - np.abs(fbm(n3, x * 2.4 + 30, y * 2.4, 4) - .5) * 20, 0, 1)
    core = np.clip(1 - q / .62, 0, 1); hot = np.clip(vein * np.clip((1.08 - q) * 1.5, 0, 1) * .95 + vein2 * np.clip(.9 - q, 0, 1) * .8 + core ** 1.3 * (.35 + .9 * fbm(n4, x * 1.8, y * 1.8, 4)), 0, 1)
    idx = np.arange(N * N).reshape(N, N); F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); keep = al[F].max(1) > .003
    m, b = material(0, True); mesh(sc, 'g', np.stack([x, y, h], 1).tolist(), F[keep].tolist(), {'col': col, 'hot': heat(hot), 'al': al}, m)
    rs = np.random.RandomState(12); ms, bs = material(0); hf = h.reshape(N, N)
    for i in range(64):                                                                                      # stones: big ones on the rim, small ones thrown wide
        a = rs.uniform(0, 6.283); big = i < 16; rr = rs.normal(2.75, .28) if big else rs.uniform(1.0, 4.4); s = rs.uniform(.12, .27) if big else rs.uniform(.05, .15); px, py = rr * math.cos(a), rr * math.sin(a); gi, gj = int((py / W + .5) * (N - 1)), int((px / W + .5) * (N - 1))
        if al.reshape(N, N)[gi, gj] < .55: continue
        v, f, v0 = lump(100 + i, 4 if big else 3); c = np.array([.125, .092, .068]) * rs.uniform(.45, 1.0); c = np.repeat(c[None], len(v), 0) * (.75 + .5 * fbm(n4, v0[:, 0] * 3 + 9, v0[:, 1] * 3 + v0[:, 2] * 3, 4))[:, None]
        o = mesh(sc, 'r', v.tolist(), f, {'col': c, 'hot': np.zeros((len(v), 3))}, ms, False); o.scale = (s,) * 3; o.rotation_euler = rs.uniform(0, 6.28, 3); o.location = (px, py, hf[gi, gj] + s * .28)
    ry = round(960 * (math.sin(PITCH) + .10)); camera(sc, W, 960, ry); world(sc, (.50, .60, .78), 1.1); L = light(sc, SUN, 3.6, (1, .94, .84))
    sc.render.filepath = OUT + '/crater.png'; bpy.ops.render.render(write_still=True)
    L.hide_render = True; world(sc, (0, 0, 0), 0); b.inputs['Emission Strength'].default_value = 2.2; sc.render.filepath = OUT + '/crater_hot.png'; bpy.ops.render.render(write_still=True)

if 'rock' in WHAT:
    sc = reset(); v, f, v0 = lump(7, 6, .5, 11); a, b2, c2 = noise2(31), noise2(32), noise2(33); u = lambda f_, k, o: (fbm(f_, v0[:, 0] * k + v0[:, 2] * k * .7 + 3, v0[:, 1] * k - v0[:, 2] * k * .6 + 8, o))
    vein = np.clip(1 - np.abs(u(a, 1.7, 5) - .5) * 24, 0, 1); v2 = np.clip(1 - np.abs(u(b2, 3.4, 4) - .5) * 15, 0, 1) * .55; hot = np.clip(np.maximum(vein, v2) + np.clip(u(c2, 1.4, 3) - .62, 0, 1) * 3, 0, 1); v = v * (1 - .07 * hot)[:, None]
    col = np.repeat(np.array([[.035, .028, .026]]), len(v), 0) * (.6 + 1.1 * u(c2, 5, 4))[:, None]; m, b = material(1.15, False, .8); o = mesh(sc, 'm', v.tolist(), f, {'col': col, 'hot': heat(hot * .95)}, m)
    camera(sc, 2.5, 176, 176); world(sc, (.9, .42, .16), .5); light(sc, (-.8, .3, .7), 5, (1, .62, .3), 10); light(sc, (.9, -.2, -.5), 7, (1, .36, .1), 20)
    ax = Vector((.75, .5, -.35)).normalized()
    from mathutils import Quaternion
    o.rotation_mode = 'QUATERNION'
    for i in range(12): o.rotation_quaternion = Quaternion(ax, i / 12 * 2 * math.pi); sc.render.filepath = f'{OUT}/rock_{i:02d}.png'; bpy.ops.render.render(write_still=True)

if 'stone' in WHAT:
    for i in range(8):
        sc = reset(); v, f, v0 = lump(300 + i, 4, .45, 10); n = noise2(60 + i); k = fbm(n, v0[:, 0] * 3 + 9 + v0[:, 2], v0[:, 1] * 3 + v0[:, 2] * 2, 5); base = np.array([.105, .088, .078]) if i < 5 else np.array([.13, .085, .05]); col = base * (.45 + 1.2 * k)[:, None]
        m, b = material(0); o = mesh(sc, 's', v.tolist(), f, {'col': col, 'hot': np.zeros((len(v), 3))}, m, False); camera(sc, 2.5, 72, 72); world(sc, (.62, .5, .45), .9); light(sc, SUN, 4, (1, .9, .78)); light(sc, (.4, -.3, -.8), 2.2, (1, .42, .14), 20)
        sc.render.filepath = f'{OUT}/stone_{i}.png'; bpy.ops.render.render(write_still=True)
