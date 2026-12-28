# Crafting material icons (rpg/icons/mat_<id>.webp), rendered like make.py's items (Blender, Cycles, clean post).
#   python3 tools/icons/matitems.py                     -> every material
#   python3 tools/icons/matitems.py mat_m_iron ...      -> just these   (same --raw/--out/--samples options as make.py)
# Each in-game material (index.html iM(id, name, shape, colour)) gets one of 16 modelled shapes, tinted by its colour.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
from make import *
from mathutils import noise

# id, shape, colour  (the game's table: index.html, iM(...))
MATS = [('m_hide', 'hide', '#9a6a3a'), ('m_bone', 'bone', '#d8ceb0'), ('m_moss', 'moss', '#5a8a3a'), ('m_fang', 'fang', '#e8e0c8'), ('m_sap', 'sap', '#c89a2a'),
        ('m_wood', 'wood', '#7a5230'), ('m_thread', 'thread', '#e8e8e0'), ('m_iron', 'ore', '#7a7068'), ('m_tool', 'tool', '#8a9098'), ('m_feather', 'feather', '#b8a888'),
        ('m_fur', 'fur', '#8a8a92'), ('m_ash', 'dust', '#c8c4b8'), ('m_silver', 'ore', '#c8d0d8'), ('m_bear', 'fur', '#5a3a22'), ('m_orc', 'ingot', '#5a6a4a'),
        ('m_charm', 'charm', '#8a4a3a'), ('m_dew', 'dew', '#7ac4e8'), ('m_lizard', 'scale', '#4a8a6a'), ('m_crystal', 'gem', '#e8b86a'), ('m_wrap', 'cloth', '#d8c8a0'),
        ('m_yeti', 'fur', '#e0e8f0'), ('m_frost', 'gem', '#a8e0f8'), ('m_fsilver', 'ore', '#a8d8e8'), ('m_shadow', 'cloth', '#3a3048'), ('m_bark', 'bark', '#4a3a4a'),
        ('m_lava', 'lava', '#c8502a'), ('m_obsid', 'obsid', '#2a2630'), ('m_heart', 'core', '#e8502a'), ('m_asteel', 'ingot', '#8a8478'), ('m_abyss', 'gem', '#6a3a9a'),
        ('m_shard', 'shard', '#8a7ae8'), ('m_mstone', 'gem', '#6a5ae8'), ('m_hstone', 'gem', '#c85ae8'),
        ('i_iron', 'ingot', '#8a8a90'), ('i_steel', 'ingot', '#b0b8c0'), ('i_silver', 'ingot', '#e0e4e8'), ('i_fsilver', 'ingot', '#a8e0f0'), ('i_obsid', 'plate', '#2a2630'),
        ('t_hide', 'roll', '#b8824a'), ('t_fur', 'roll', '#a0a0aa'), ('t_bear', 'roll', '#6e4a2c'), ('t_yeti', 'roll', '#f0f4f8')]


def hx(h, k=1.0):
    return tuple(min(1.0, (int(h[i:i + 2], 16) / 255) ** 2.2 * k) for i in (1, 3, 5))


def mul(c, k):
    return tuple(min(1.0, v * k) for v in c)


def rootall(rot=(0, 0, 0)):
    r = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not r and o.type in ('MESH', 'EMPTY'):
            o.parent = r
    r.rotation_euler = tuple(math.radians(v) for v in rot)
    return r


def rock(name, r, loc, m, seed, rough=0.35, sub=3, scale=(1, 1, 1), facet=True):
    """a lumpy stone: icosphere pushed by noise, flat-ish facets"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    off = Vector((seed * 7.3, seed * 3.1, seed * 5.7))
    for v in bm.verts:
        n = v.co.normalized()
        d = noise.noise(n * 1.6 + off) * rough + noise.noise(n * 4.5 + off) * rough * 0.35
        v.co = n * r * (1 + d)
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    o = mesh_obj(name, bm, m, smooth=not facet)
    o.location = loc
    return o


def prism(name, r, h, m, tip=0.35, sides=6):
    """a crystal: n-sided prism with a pointed cap, flat shaded"""
    prof = [(0, 0), (r, 0), (r, h), (r * 0.15, h + r * tip * 2.2), (0, h + r * tip * 2.4)]
    return lathe(name, prof, sides, m, smooth=False)


def aim(o, base, d, roll=0.0):
    o.location = base
    q = Vector(d).normalized().to_track_quat('Z', 'Y')
    o.rotation_euler = (q @ Quaternion((0, 0, 1), roll)).to_euler()
    return o


# ------------------------------------------------------------------ shapes
def s_ore(M, c, glow=False):
    stone = mat('stone', (0.16, 0.14, 0.13), rough=0.8, var=(6, (0.07, 0.06, 0.055), 0.9), bump=(22, 0.5), ao=(0.08, 0.7))
    rock('rock', 0.55, (0, 0, 0), stone, 1, scale=(1.15, 0.9, 0.8))
    if glow:
        vein = mat('vein', c, rough=0.4, emit=c, estr=6.0, facing_emit=1.6)
    else:
        vein = mat('vein', mul(c, 1.9), metal=1.0, rough=0.3, rough_var=(12, 0.15, 0.4), var=(10, mul(c, 0.55), 0.6), ao=(0.03, 0.5))
    random.seed(4)
    for i in range(9):
        x = (i % 3 - 1) * 0.55 + random.uniform(-0.15, 0.15); z = (i // 3 - 1) * 0.45 + random.uniform(-0.1, 0.1)
        n = Vector((x, -math.sqrt(max(0.05, 1 - x * x - z * z)), z)).normalized()
        p = Vector((n.x * 0.6, n.y * 0.5, n.z * 0.45))
        rock('nug', random.uniform(0.1, 0.19), p, vein, 10 + i, rough=0.45, sub=2)
    rootall((0, 0, 15))
    return dict(el=22, frame_rot=False)


def s_gem(M, c, glow=1.2, n=5, dark=False):
    stone = mat('stone', (0.14, 0.12, 0.11), rough=0.85, var=(6, (0.06, 0.05, 0.05), 0.9), bump=(22, 0.5), ao=(0.08, 0.7))
    rock('base', 0.42, (0, 0, -0.08), stone, 3, rough=0.3, scale=(1.4, 1.0, 0.45))
    g = mat('gemm', c, rough=0.05 if dark else 0.02, trans=0.0 if dark else 0.8, ior=1.8, metal=0.0, coat=1.0 if dark else 0.3, coat_rough=0.03,
            emit=c, estr=0.15 if dark else glow, facing_emit=3.0)
    spec = [((0, 0, 0.0), (0.05, -0.1, 1), 0.17, 0.75), ((-0.22, 0.05, 0.0), (-0.55, 0, 1), 0.12, 0.5), ((0.24, 0.02, 0.0), (0.6, 0.1, 1), 0.13, 0.55),
            ((0.1, -0.15, 0.0), (0.3, -0.7, 1), 0.09, 0.32), ((-0.12, -0.14, 0.0), (-0.35, -0.6, 1), 0.08, 0.28), ((0.05, 0.2, 0.0), (0.1, 0.6, 1), 0.1, 0.4)]
    for i, (p, d, r, h) in enumerate(spec[:n + 1]):
        aim(prism('cr', r, h, g), p, d, roll=i * 0.7)
    rootall((0, 0, 10))
    return dict(el=16, frame_rot=False)


def s_shard(M, c):
    g = mat('gemm', c, rough=0.02, trans=0.8, ior=1.8, emit=c, estr=1.4, facing_emit=3.0)
    for i, (p, d, r, h) in enumerate([((0, 0, 0), (0.25, 0, 1), 0.16, 0.6), ((0.25, 0.05, -0.15), (0.9, 0.2, 0.5), 0.1, 0.3), ((-0.2, 0.0, -0.18), (-0.9, 0.1, 0.3), 0.09, 0.25)]):
        aim(prism('cr', r, h, g, tip=0.5), p, d, roll=i)
    rootall((0, 0, 0))
    return dict(el=18, frame_rot=False)


def s_ingot(M, c, plate=False):
    if plate:
        m = mat('obs', c, rough=0.08, coat=1.0, coat_rough=0.02, var=(5, mul(c, 1.8), 0.5), ao=(0.04, 0.5))
        box('slab', (1.2, 0.7, 0.12), (0, 0, 0), m, bev=0.035)
        box('slab2', (1.05, 0.62, 0.11), (0.08, 0.06, 0.13), m, bev=0.03, rot=(0, 0, math.radians(-8)))
        rootall((0, 0, 25))
        return dict(el=38, frame_rot=False)
    m = mat('ingm', c, metal=1.0, rough=0.28, rough_var=(8, 0.18, 0.45), var=(9, mul(c, 0.55), 0.55), scratch=(6, 0.3), ao=(0.05, 0.7))
    def bar(name, loc, rz):
        bm = bmesh.new()
        top, bot = (0.62, 0.22), (0.78, 0.32)
        vs = [bm.verts.new((sx * w, sy * d, z)) for z, (w, d) in ((0, bot), (0.26, top)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([vs[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = mesh_obj(name, bm, m, smooth=False)
        bevel(o, 0.03, 3); o.data.shade_smooth(); o.location = loc; o.rotation_euler = (0, 0, math.radians(rz))
        return o
    bar('b1', (0.0, 0.08, 0.0), 0)
    bar('b2', (-0.12, -0.3, 0.0), 0)
    bar('b3', (0.0, -0.1, 0.27), 0)
    stamp = mat('stamp', mul(c, 0.5), metal=1.0, rough=0.5)
    box('mark', (0.22, 0.015, 0.09), (0.0, -0.33, 0.42), stamp, bev=0.01)
    rootall((0, 0, 18))
    return dict(el=26, frame_rot=False)


def pelt_shape(n=72, seed=2):
    """outline of a stretched hide: body with four legs and a neck"""
    pts = []
    for i in range(n):
        a = TAU * i / n
        r = 0.6 + 0.16 * max(0, math.cos(4 * a + 0.4)) ** 3 + 0.07 * noise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, seed)))
        r += 0.18 * max(0, math.cos(a - math.pi / 2)) ** 30   # the neck
        pts.append((r * math.cos(a) * 1.15, r * math.sin(a) * 0.85))
    return pts


def s_hide(M, c, fur=False):
    """a stack of three raw hides with ragged edges, tied with twine"""
    if fur:
        m = mat('fur', c, rough=0.9, sheen=0.6, var=(18, mul(c, 0.45), 0.9), scratch=(14, 0.9), bump=(70, 0.9), ao=(0.06, 0.7))
    else:
        m = mat('hidem', c, rough=0.6, var=(6, mul(c, 0.5), 0.85), bump=(45, 0.35), scratch=(5, 0.25), ao=(0.05, 0.6), coat=0.15, coat_rough=0.4)
    inner = mat('flesh', mul(c, 1.5) if not fur else (0.62, 0.48, 0.34), rough=0.75, var=(8, mul(c, 0.9), 0.7), bump=(30, 0.2), ao=(0.05, 0.6))
    for k in range(3):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=22, y_segments=16, size=0.5)
        sd = Vector((k * 3.3, 1.7, 0.4))
        for v in bm.verts:
            x, y = v.co.x * 2, v.co.y * 2   # -1..1
            edge = max(abs(x), abs(y)) ** 6
            r = 1 - 0.13 * edge * (0.6 + noise.noise(Vector((x * 3, y * 3, 0)) + sd))
            v.co.x = x * 0.62 * r; v.co.y = y * 0.42 * r
            v.co.z = 0.025 * noise.noise(Vector((x * 2, y * 2, 5)) + sd) - 0.06 * edge
        o = mesh_obj('hide%d' % k, bm, m, mats=[m, inner])
        solidify(o, 0.07 if fur else 0.045, material_offset=1); subsurf(o, 1)
        o.location = (0.03 * (k - 1), -0.02 * k, k * (0.085 if fur else 0.06)); o.rotation_euler = (0, 0, math.radians((-6, 5, -2)[k]))
    zt = 3 * (0.085 if fur else 0.06)
    for x0 in (-0.3, 0.3):
        sweep('tie', [(x0, 0.43 * math.cos(t), zt / 2 - 0.01 + (zt / 2 + 0.05) * math.sin(t)) for t in [TAU * i / 40 for i in range(40)]], 0.022, circ_sec(8), closed=True, mat=M['twine'])
    rootall((0, 0, 22))
    return dict(el=34, frame_rot=False)


def s_roll(M, c):
    m = mat('leath', c, rough=0.55, var=(6, mul(c, 0.55), 0.85), bump=(45, 0.3), scratch=(5, 0.25), ao=(0.05, 0.6), coat=0.25, coat_rough=0.35)
    pts = []
    for i in range(70):   # the hide rolled up: a spiral cross-section, swept along X
        t = i / 69 * 3.2 * TAU
        r = 0.08 + 0.035 * t
        pts.append((r * math.cos(t), r * math.sin(t)))
    bm = bmesh.new()
    rings = []
    for x in (-0.55, 0.55):
        rings.append([bm.verts.new((x, y, z)) for y, z in pts])
    for j in range(len(pts) - 1):
        bm.faces.new((rings[0][j], rings[0][j + 1], rings[1][j + 1], rings[1][j]))
    o = mesh_obj('roll', bm, m)
    solidify(o, 0.03); subsurf(o, 1)
    flap = box('flap', (1.1, 0.5, 0.03), (0, -0.42, -0.36), m, bev=0.012, rot=(math.radians(-18), 0, 0))
    for x in (-0.32, 0.32):
        torus('tie', 0.52, 0.03, (x, 0, 0), (0, math.radians(90), 0), M['twine'], n=40, m=8)
    rootall((0, 0, 20))
    return dict(el=22, frame_rot=False)


def s_bone(M, c):
    m = mat('bonem', c, rough=0.45, var=(7, mul(c, 0.62), 0.7), bump=(25, 0.25), ao=(0.05, 0.65), coat=0.2)
    pts = [(-0.55 + 1.1 * i / 20, 0, 0.03 * math.sin(i / 20 * math.pi)) for i in range(21)]
    sweep('shaft', pts, [0.11 - 0.02 * math.sin(i / 20 * math.pi) for i in range(21)], circ_sec(20), mat=m)
    for s in (-1, 1):
        for dy in (-0.1, 0.1):
            uvsphere('knob', 0.15, (s * 0.62, dy, 0.02), (1.0, 0.95, 0.9), m, 24, 12)
    rootall((0, 0, 30))
    return dict(el=24, frame_rot=False)


def s_fang(M, c):
    m = mat('fangm', c, rough=0.3, var=(6, mul(c, 0.7), 0.6), ao=(0.04, 0.6), coat=0.5, coat_rough=0.1)
    root = mat('root', mul(c, 0.45), rough=0.6, var=(10, mul(c, 0.25), 0.8), bump=(30, 0.3))
    pts = [(0.35 * math.sin(t * 1.4) , 0, 1.0 * t - 0.4 * t * t) for t in [i / 24 for i in range(25)]]
    sweep('fang', pts, [0.17 * (1 - i / 24) ** 0.8 + 0.004 for i in range(25)], circ_sec(18), mat=m)
    lathe('rootc', [(0, -0.25), (0.12, -0.22), (0.17, -0.05), (0.17, 0.02), (0, 0.03)], 24, root)
    rootall((0, 0, -15))
    return dict(el=14, frame_rot=False)


def s_sap(M, c, dew=False):
    if dew:
        g = mat('dew', c, rough=0.02, trans=0.95, ior=1.33, emit=c, estr=1.8, facing_emit=2.5)
    else:
        g = mat('amber', c, rough=0.08, trans=0.65, ior=1.55, sss=0.4, emit=mul(c, 0.8), estr=0.6, facing_emit=2.0, var=(4, mul(c, 0.45), 0.6), coat=0.8, coat_rough=0.05)
    prof = [(0, 0)] + [(0.42 * math.sin(t * math.pi) ** 0.8 * (1 - 0.55 * t), -0.1 + 1.1 * t) for t in [i / 24 for i in range(1, 24)]] + [(0, 1.0)]
    d = lathe('drop', prof, 40, g)
    if not dew:   # resin: a second drip, a twig stuck in it
        d2 = lathe('drop2', prof, 32, g); d2.scale = (0.5, 0.5, 0.5); d2.location = (0.42, -0.05, -0.08)
        tw = sweep('twig', [(-0.5, 0.05, 0.1), (-0.1, -0.02, 0.25), (0.25, 0.05, 0.35)], 0.03, circ_sec(8), mat=M['dwood'])
        rootall((0, 0, 0)); return dict(el=12, frame_rot=False)
    leaf_m = mat('leaf', (0.08, 0.3, 0.06), rough=0.4, var=(6, (0.04, 0.15, 0.02), 0.8), coat=0.6, coat_rough=0.1)
    bm = bmesh.new()
    vs = [bm.verts.new((0.9 * t - 0.45, 0.45 * math.sin(t * math.pi) ** 0.9 * s, -0.12 + 0.12 * (t - 0.5) ** 2)) for s in (-1, 1) for t in [i / 16 for i in range(17)]]
    for i in range(16):
        bm.faces.new((vs[i], vs[i + 1], vs[17 + i + 1], vs[17 + i]))
    lf = mesh_obj('leaf', bm, leaf_m); solidify(lf, 0.015)
    lf.scale = (1.5, 1.5, 1.5); lf.rotation_euler = (math.radians(12), 0, math.radians(25)); lf.location = (0.05, 0.1, -0.1)
    rootall((0, 0, 0))
    return dict(el=14, frame_rot=False)


def s_wood(M, c, bark=False):
    bk = mat('bark', mul(c, 0.55) if not bark else c, rough=0.85, var=(5, mul(c, 0.25), 0.9), grain=(3, mul(c, 0.2), 'Z'), bump=(18, 1.0), ao=(0.06, 0.7))
    end = mat('end', mul(c, 1.5), rough=0.6, var=(6, mul(c, 0.9), 0.6), bump=(40, 0.1))
    nt = end.node_tree   # growth rings on the cut face
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = 7; w.inputs['Distortion'].default_value = 3
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], w.inputs['Vector'])
    f = make._ramp(nt, w.outputs['Fac'], [(0.0, (0, 0, 0)), (1.0, (0.55, 0.55, 0.55))])
    col = make._mix(nt, f, b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else b.inputs['Base Color'].default_value, rgba(mul(c, 0.7)))
    nt.links.new(col, b.inputs['Base Color'])
    def log(name, loc, r, L, rz):
        wob = lambda a, z: 1 + 0.06 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 3))) + (0.04 * math.sin(a * 9) if bark else 0)
        o = lathe(name, [(0, -L / 2), (r * 0.98, -L / 2), (r, -L / 2 + 0.02)] + [(r, -L / 2 + L * i / 8) for i in range(1, 8)] + [(r, L / 2 - 0.02), (r * 0.98, L / 2), (0, L / 2)], 40, bk, wob=wob)
        for s in (-1, 1):
            e = lathe(name + 'e', [(0, 0), (r * 0.93, 0), (r * 0.93, 0.012), (0, 0.012)], 40, end)
            e.location = (0, 0, s * (L / 2 - 0.004)); e.rotation_euler = (0, 0 if s > 0 else math.pi, 0) if s > 0 else (math.pi, 0, 0)
            e.parent = o
        o.location = loc; o.rotation_euler = (0, math.radians(90), math.radians(rz))
        return o
    if bark:
        log('l1', (0, 0, 0), 0.3, 1.3, 20)
        for i in range(3):   # loose curled bark strips
            s = sweep('strip', [(-0.4 + 0.4 * i, -0.38, 0.3 - 0.1 * i), (-0.3 + 0.4 * i, -0.45, 0.1), (-0.2 + 0.4 * i, -0.38, -0.05)], (0.1, 0.02), rect_sec(1, 1, 0.3), mat=bk)
    else:
        log('l1', (0, 0.15, 0), 0.24, 1.25, 25)
        log('l2', (0.05, -0.25, -0.05), 0.2, 1.1, 30)
        log('l3', (0.02, -0.05, 0.36), 0.21, 1.15, 28)
    rootall((0, 0, 0))
    return dict(el=18, frame_rot=False)


def s_thread(M, c):
    th = mat('thr', c, rough=0.85, sheen=0.8, var=(20, mul(c, 0.65), 0.6), scratch=(30, 0.7), ao=(0.04, 0.7))
    sp = M['wood']
    lathe('spool', [(0, -0.5), (0.36, -0.5), (0.36, -0.42), (0.16, -0.4), (0.16, 0.4), (0.36, 0.42), (0.36, 0.5), (0, 0.5)], 40, sp)
    body = lathe('thread', [(0, -0.4), (0.3, -0.4)] + [(0.3 + 0.01 * math.sin(i), -0.4 + 0.8 * i / 12) for i in range(1, 12)] + [(0.3, 0.4), (0, 0.4)], 48, th)
    loose = sweep('loose', [(0.3, -0.05, 0.1), (0.45, -0.2, -0.05), (0.55, -0.3, -0.3), (0.42, -0.35, -0.55)], 0.018, circ_sec(8), mat=th)
    rootall((0, 0, 0))
    return dict(el=22, frame_rot=False)


def s_tool(M, c):
    head = mat('head', c, metal=1.0, rough=0.35, var=(8, mul(c, 0.45), 0.7), scratch=(6, 0.35), ao=(0.05, 0.7))
    pts = [(0, 0, -0.6 + 1.15 * i / 10) for i in range(11)]
    sweep('handle', pts, [0.06 - 0.01 * (i / 10) for i in range(11)], circ_sec(12), mat=M['wood'])
    for z in (-0.5, -0.35):
        torus('grip', 0.062, 0.014, (0, 0, z), mat=M['leather'], n=24, m=6)
    hp = [(-0.42, 0, 0.5 + 0.04), (-0.2, 0, 0.56), (0, 0, 0.58), (0.18, 0, 0.56), (0.32, 0, 0.55)]
    sweep('pick', hp, [0.015, 0.055, 0.08, 0.08, 0.08], rect_sec(1, 1, 0.3), mat=head)
    box('face', (0.08, 0.17, 0.17), (0.36, 0, 0.55), head, bev=0.02)
    rootall((0, 35, 30))
    return dict(el=14, frame_rot=False)


def s_feather(M, c):
    vane = mat('vane', c, rough=0.7, sheen=0.6, var=(5, mul(c, 0.45), 0.8), ao=(0.03, 0.5))
    nt = vane.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 6; w.inputs['Distortion'].default_value = 1.5; w.bands_direction = 'X'
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'], w.inputs['Vector'])
    f = make._ramp(nt, w.outputs['Fac'], [(0.3, (0, 0, 0)), (0.7, (0.6, 0.6, 0.6))])   # barred bands like a hawk's
    col = make._mix(nt, f, b.inputs['Base Color'].links[0].from_socket, rgba(mul(c, 0.35)))
    nt.links.new(col, b.inputs['Base Color'])
    bm = bmesh.new(); N = 30
    L = []
    for i in range(N + 1):
        t = i / N; x = -0.7 + 1.45 * t; y0 = 0.08 * math.sin(t * math.pi)
        wdt = 0.24 * math.sin(min(1, t * 1.15) * math.pi) ** 0.7 * (1 if t > 0.12 else 0.3)
        notch = 0.65 if 0.48 < t < 0.53 else 1.0
        L.append([bm.verts.new((x, y0 + s * wdt * (notch if s > 0 else 1), 0.05 * math.sin(t * math.pi) - 0.04 * abs(s))) for s in (-1, -0.5, 0, 0.5, 1)])
    for i in range(N):
        for j in range(4):
            bm.faces.new((L[i][j], L[i + 1][j], L[i + 1][j + 1], L[i][j + 1]))
    o = mesh_obj('vane', bm, vane); solidify(o, 0.008); subsurf(o, 1)
    sweep('rachis', [(-0.85, 0, 0.0)] + [(-0.7 + 1.45 * i / 10, 0.08 * math.sin(i / 10 * math.pi), 0.05 * math.sin(i / 10 * math.pi) + 0.006) for i in range(11)],
          [0.022] + [0.02 * (1 - i / 12) for i in range(11)], circ_sec(8), mat=mat('quill', (0.85, 0.8, 0.68), rough=0.3, coat=0.5))
    rootall((60, 0, 35))
    return dict(el=26, frame_rot=False)


def s_dust(M, c):
    sack = mat('sack', (0.4, 0.3, 0.18), rough=0.9, var=(20, (0.2, 0.14, 0.08), 0.8), scratch=(25, 0.6), bump=(50, 0.3), ao=(0.06, 0.7))
    pw = mat('powder', c, rough=0.95, var=(30, mul(c, 0.6), 0.7), bump=(120, 0.6), ao=(0.04, 0.6))
    bag = lathe('bag', [(0, 0), (0.3, 0.02), (0.42, 0.18), (0.4, 0.4), (0.24, 0.6), (0.14, 0.66), (0.2, 0.78), (0.24, 0.84), (0.17, 0.86)], 40, sack,
                wob=lambda a, z: 1 + 0.08 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 4))))
    solidify(bag, 0.02)
    torus('tie', 0.15, 0.025, (0, 0, 0.66), mat=M['twine'], n=28, m=8)
    lathe('in', [(0, 0.8), (0.18, 0.8), (0, 0.84)], 32, pw)
    pile = lathe('pile', [(0, 0.16), (0.12, 0.13), (0.3, 0.05), (0.42, 0.0), (0, 0.0)], 40, pw, wob=lambda a, z: 1 + 0.15 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 1))))
    pile.location = (0.4, -0.35, 0)
    rootall((0, 0, -20))
    return dict(el=22, frame_rot=False)


def s_moss(M, c):
    stone = mat('stone', (0.2, 0.19, 0.17), rough=0.8, var=(6, (0.09, 0.08, 0.07), 0.9), bump=(22, 0.5), ao=(0.08, 0.7))
    rock('rock', 0.5, (0, 0, 0), stone, 5, rough=0.3, scale=(1.3, 1, 0.55))
    moss = mat('moss', c, rough=0.95, sheen=0.7, var=(14, mul(c, 0.4), 0.9), bump=(90, 1.0), ao=(0.05, 0.8))
    random.seed(7)
    el = [('BALL', Vector((random.uniform(-0.45, 0.45), random.uniform(-0.3, 0.3), 0.18 + random.uniform(0, 0.08))), random.uniform(0.16, 0.26), {}) for _ in range(14)]
    metaball_mesh('moss', el, 0.03, 0.6, moss)
    for i in range(6):   # tiny sprouts
        x, y = random.uniform(-0.3, 0.3), random.uniform(-0.25, 0.1)
        sweep('spr', [(x, y, 0.35), (x + 0.02, y - 0.02, 0.5)], 0.008, circ_sec(6), mat=moss)
        uvsphere('cap', 0.022, (x + 0.02, y - 0.02, 0.51), mat=mat('capm', (0.5, 0.25, 0.08), rough=0.4))
    rootall((0, 0, 0))
    return dict(el=26, frame_rot=False)


def s_charm(M, c):
    disk = mat('disk', c, rough=0.6, var=(6, mul(c, 0.5), 0.8), grain=(4, mul(c, 0.45), 'X'), bump=(30, 0.3), ao=(0.05, 0.7))
    o = lathe('disk', [(0, -0.05), (0.36, -0.05), (0.4, 0), (0.36, 0.05), (0, 0.05)], 40, disk)
    o.rotation_euler = (math.radians(90), 0, 0)
    rune = mat('rune', (1.0, 0.35, 0.08), rough=0.5, emit=(1.0, 0.3, 0.05), estr=4.0)
    for a, b in (((-0.15, 0.2), (0.0, -0.22)), ((0.15, 0.2), (0.0, -0.22)), ((-0.18, 0.02), (0.18, 0.02))):
        sweep('r', [(a[0], -0.06, a[1]), (b[0], -0.06, b[1])], 0.025, circ_sec(6), mat=rune)
    for s in (-1, 1):   # fangs tied below
        f = sweep('fg', [(s * 0.18, -0.02, -0.38 - 0.25 * t + s * 0.0) for t in [0, 0.5, 1]], [0.06, 0.045, 0.008], circ_sec(10), mat=mat('fangc', (0.85, 0.8, 0.66), rough=0.35, coat=0.4))
        sweep('cord', [(s * 0.1, 0, -0.32), (s * 0.18, -0.02, -0.38)], 0.012, circ_sec(6), mat=M['twine'])
    sweep('loop', [(0.22 * math.cos(a), 0.0, 0.3 + 0.28 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]], 0.015, circ_sec(6), mat=M['twine'])
    rootall((0, 0, 8))
    return dict(el=8, frame_rot=False)


def s_scale(M, c):
    m = mat('scl', c, rough=0.2, metal=0.25, var=(5, mul(c, 0.5), 0.8), coat=1.0, coat_rough=0.08, ao=(0.04, 0.6), emit=mul(c, 0.3), estr=0.0)
    def one(name, loc, rot, s):
        bm = bmesh.new(); N = 16; rings = []
        for i in range(N + 1):
            t = i / N; row = []
            for j in range(13):
                u = j / 12 * 2 - 1
                w = 0.5 * math.sin(math.acos(max(-1, min(1, t * 2 - 1)))) * (1.05 - 0.3 * t)
                row.append(bm.verts.new((u * w, -0.08 * (1 - u * u) - 0.05 * t, t - 0.5)))
            rings.append(row)
        for i in range(N):
            for j in range(12):
                bm.faces.new((rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]))
        o = mesh_obj(name, bm, m); solidify(o, 0.04); subsurf(o, 1)
        sweep(name + 'k', [(0, -0.09, -0.45), (0, -0.1, 0.35)], 0.025, circ_sec(8), mat=m).parent = o   # the keel ridge
        o.location = loc; o.rotation_euler = tuple(math.radians(v) for v in rot); o.scale = (s, s, s)
        return o
    one('s1', (-0.25, 0.1, 0.05), (20, 0, 25), 0.9)
    one('s2', (0.25, 0.05, 0.0), (15, 0, -20), 0.85)
    one('s3', (0, -0.15, -0.1), (30, 0, 0), 1.0)
    rootall((0, 0, 0))
    return dict(el=20, frame_rot=False)


def s_cloth(M, c, dark=False):
    m = mat('cl', c, rough=0.85, sheen=0.0 if dark else 0.5, var=(10, mul(c, 0.55 if not dark else 1.4), 0.7), scratch=(28, 0.6), bump=(60, 0.25), ao=(0.06, 0.7))
    roll = lathe('roll', [(0, -0.42), (0.28, -0.42)] + [(0.3 + 0.012 * (i % 2), -0.42 + 0.84 * i / 14) for i in range(1, 14)] + [(0.28, 0.42), (0, 0.42)], 48, m)
    roll.rotation_euler = (0, math.radians(90), 0)
    pts = [(0.3, -0.25, -0.05)] + [(0.3 - 0.9 * t, -0.33 - 0.18 * t, -0.3 + 0.04 * math.sin(t * 9)) for t in [i / 12 for i in range(1, 13)]]
    tail = sweep('tail', pts, (0.36, 0.012), rect_sec(1, 1, 0.3), mat=m, up=(0, 0, 1))
    if dark:
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (0.35, 0.1, 0.9, 1); b.inputs['Emission Strength'].default_value = 0.06
    rootall((0, 0, 15))
    return dict(el=22, frame_rot=False)


def s_core(M, c):
    hot = mat('hot', (1.0, 0.75, 0.3), rough=0.4, emit=(1.0, 0.45, 0.1), estr=28.0, facing_emit=1.3)
    crust = mat('crust', (0.07, 0.05, 0.045), rough=0.75, var=(9, (0.2, 0.05, 0.02), 0.8), bump=(25, 0.8), ao=(0.05, 0.6))
    uvsphere('core', 0.42, (0, 0, 0), (1, 1, 1.1), hot, 40, 20)
    random.seed(11)
    for i in range(36):   # crust plates with glowing gaps between them
        zz = 1 - 2 * (i + 0.5) / 36; rr = math.sqrt(1 - zz * zz); a = i * 2.39996   # spread evenly (golden spiral)
        n = Vector((rr * math.cos(a), rr * math.sin(a), zz))
        rk = rock('pl', 0.13, n * 0.43, crust, 20 + i, rough=0.3, sub=2, scale=(1, 1, 0.5))
        rk.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    rootall((0, 0, 0))
    return dict(el=12, frame_rot=False)


SHAPES = {'ore': s_ore, 'lava': lambda M, c: s_ore(M, c, glow=True), 'gem': s_gem, 'obsid': lambda M, c: s_gem(M, c, dark=True), 'shard': s_shard,
          'ingot': s_ingot, 'plate': lambda M, c: s_ingot(M, c, plate=True), 'hide': s_hide, 'fur': lambda M, c: s_hide(M, c, fur=True), 'roll': s_roll,
          'bone': s_bone, 'fang': s_fang, 'sap': s_sap, 'dew': lambda M, c: s_sap(M, c, dew=True), 'wood': s_wood, 'bark': lambda M, c: s_wood(M, c, bark=True),
          'thread': s_thread, 'tool': s_tool, 'feather': s_feather, 'dust': s_dust, 'moss': s_moss, 'charm': s_charm, 'scale': s_scale,
          'cloth': s_cloth, 'core': s_core}
SHADOWY = {'m_shadow'}

make.ICONS.clear()
for mid, sh, col in MATS:
    make.ICONS['mat_' + mid] = (lambda sh, col, dark: (lambda M: (s_cloth(M, hx(col), dark=True) if dark else SHAPES[sh](M, hx(col)))))(sh, col, mid in SHADOWY)

if __name__ == '__main__':
    make.main()
