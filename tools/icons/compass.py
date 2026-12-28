# The magic compasses of the eight dungeons (rpg/icons/cmp_<dungeon>.webp) and the broken pieces they are made of (cpt_<dungeon>.webp),
# modelled and rendered like make.py's items: a brass case, an enamelled dial with an engraved rose, a needle with a glowing half.
#   python3 tools/icons/compass.py [names] [--raw DIR --out DIR --samples N]
import sys, os, math, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make
from make import *

# enamel, glow (linear) : the colours of each dungeon
DG = {'gob': ((0.05, 0.16, 0.04), (0.35, 1.0, 0.15)), 'kob': ((0.20, 0.10, 0.02), (1.0, 0.55, 0.08)), 'crypt': ((0.46, 0.40, 0.27), (0.55, 1.0, 0.55)), 'tower': ((0.02, 0.09, 0.22), (0.15, 0.55, 1.0)),
      'ice': ((0.10, 0.26, 0.34), (0.45, 0.95, 1.0)), 'lava': ((0.22, 0.03, 0.01), (1.0, 0.22, 0.03)), 'prison': ((0.016, 0.018, 0.024), (1.0, 0.62, 0.2)), 'dragon': ((0.06, 0.015, 0.10), (0.75, 0.12, 1.0))}


def dial_tex(path, en):
    """the enamel face: degree ring, eight-pointed rose, fine rune ring, all in worn gold line"""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.ndimage import gaussian_filter
    N = 1024; c = N / 2; g = Image.new('L', (N, N), 0); d = ImageDraw.Draw(g)
    P = lambda a, r: (c + r * math.sin(a), c - r * math.cos(a))
    for r, w in ((486, 9), (412, 6), (300, 5), (288, 3)):
        d.ellipse([c - r, c - r, c + r, c + r], outline=255, width=w)
    for k in range(72):
        a = k / 72 * TAU; L = 62 if k % 9 == 0 else 40 if k % 3 == 0 else 22
        d.line([P(a, 482), P(a, 482 - L)], fill=255, width=12 if k % 9 == 0 else 6)
    rs = random.Random(5)
    for k in range(24):                       # runes between the two inner rings
        a = (k + 0.5) / 24 * TAU; q = [P(a + rs.uniform(-0.05, 0.05), rs.uniform(318, 396)) for _ in range(4)]
        d.line([P(a, 322), P(a, 392)], fill=235, width=7); d.line(q[:3], fill=235, width=6)
    for k in range(8):                        # the rose: long and short points, one half of each filled
        a = k / 8 * TAU; L = 284 if k % 2 == 0 else 190; w = 0.36
        d.polygon([P(a, L), P(a + w, 74), P(a, 0)], fill=255); d.polygon([P(a, L), P(a - w, 74), P(a, 0)], outline=255, width=5)
    m = np.asarray(g.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
    rn = np.random.RandomState(3); nz = lambda s: (lambda a: (a - a.mean()) / a.std())(gaussian_filter(rn.rand(N, N), s))
    y, x = np.mgrid[0:N, 0:N]; rr = np.hypot(x - c, y - c) / c
    e = np.array(en) ** (1 / 2.2) * 255; base = e * (1.35 - 0.6 * rr[..., None]) * (1 + 0.10 * nz(14)[..., None] + 0.05 * nz(2)[..., None])
    gold = np.array([232, 186, 96], np.float32) * (0.88 + 0.12 * nz(5)[..., None]); k = (m * np.clip(0.95 + 0.12 * nz(3), 0.55, 1))[..., None]
    out = np.clip(base * (1 - k) + gold * k, 0, 255).astype(np.uint8); Image.fromarray(out).save(path)


def tex_mat(name, path, half=1.0):
    m = mat(name, (1, 1, 1), rough=0.26, coat=0.5, coat_rough=0.12); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(path); co = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (0.5, 0.5, 0); mp.inputs['Scale'].default_value = (0.5 / half, 0.5 / half, 1)
    nt.links.new(co.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], im.inputs['Vector']); nt.links.new(im.outputs['Color'], b.inputs['Base Color'])
    return m


def poly(name, pts, z0, z1, m, bev=0.008):
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z1)) for x, y in pts]); r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): v.co.z = z0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = mesh_obj(name, bm, m, smooth=False)
    if bev: bevel(o, bev, 2)
    return o


def needle(glow, brass):
    for s, m in ((1, glow), (-1, brass)):     # a faceted diamond half: ridge along the middle
        bm = bmesh.new(); T = bm.verts.new((0, 0.50 * s, 0.125)); L = bm.verts.new((-0.085, 0, 0.115)); R = bm.verts.new((0.085, 0, 0.115)); H = bm.verts.new((0, 0.02 * s, 0.175)); B = bm.verts.new((0, 0.02 * s, 0.10))
        for f in ((T, L, H), (T, H, R), (T, B, L), (T, R, B), (L, B, H), (R, H, B)): bm.faces.new(f)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); mesh_obj('ndl', bm, m, smooth=False)


def tmp(k): return os.path.join(tempfile.gettempdir(), 'dial_%s.png' % k)


def compass(M, k):
    en, gl = DG[k]; dial_tex(tmp(k), en); br = M['brass']; gd = M['gold']
    lathe('case', [(0, -0.12), (0.60, -0.12), (0.70, -0.07), (0.75, 0.0), (0.76, 0.07), (0.74, 0.12), (0.70, 0.145), (0.655, 0.14), (0.63, 0.10), (0.62, 0.06), (0, 0.06)], 96, br)
    torus('rim', 0.715, 0.022, (0, 0, 0.14), mat=gd, n=96, m=12); torus('rope', 0.765, 0.018, (0, 0, 0.03), mat=gd, n=96, m=10)
    lathe('dial', [(0, 0.075), (0.63, 0.075)], 96, tex_mat('face', tmp(k), 0.63), smooth=False)
    for i in range(24):
        a = i / 24 * TAU; rivet('stud', (0.765 * math.cos(a), 0.765 * math.sin(a), 0.075), (math.cos(a), math.sin(a), 0.5), 0.02, gd)
    for i in range(4):                        # four claws holding the glass, each with a small stone
        a = (i + 0.5) / 4 * TAU; o = box('claw', (0.13, 0.075, 0.06), (0.70 * math.cos(a), 0.70 * math.sin(a), 0.155), gd, 0.02); o.rotation_euler = (0, 0, a)
        s = uvsphere('st', 0.032, (0.71 * math.cos(a), 0.71 * math.sin(a), 0.19), (1, 1, 0.7), gem('gs', gl, 0.5))
    needle(mat('glow', gl, rough=0.25, emit=gl, estr=1.6), M['dsteel']); lathe('hub', [(0, 0.10), (0.075, 0.10), (0.075, 0.17), (0.05, 0.195), (0, 0.20)], 32, gd); uvsphere('hubg', 0.042, (0, 0, 0.2), (1, 1, 0.7), gem('hg', gl, 0.8))
    lathe('neck', [(0, 0), (0.07, 0), (0.075, 0.03), (0.05, 0.06), (0.05, 0.11), (0.085, 0.13), (0.085, 0.17), (0, 0.18)], 32, gd).matrix_world = Matrix.Translation((0, 0.75, 0.03)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')
    torus('bow', 0.13, 0.024, (0, 1.05, 0.03), mat=br, n=48, m=12)
    r = root_all((0, 0, math.radians(-24))) if False else empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not r and o.type in ('MESH', 'EMPTY'): o.parent = r
    r.rotation_euler = (0, 0, math.radians(-26)); return dict(el=56, frame_rot=False)


def part(M, k):
    en, gl = DG[k]; dial_tex(tmp(k), en); br = M['brass']; gd = M['gold']; rn = random.Random(7); A0, A1 = math.radians(18), math.radians(150); n = 40
    arc = [(math.cos(A0 + (A1 - A0) * i / n), math.sin(A0 + (A1 - A0) * i / n)) for i in range(n + 1)]
    jag = [(0.40, 0.04), (0.33, 0.13), (0.21, 0.08), (0.12, 0.17), (0.02, 0.10), (-0.08, 0.19), (-0.21, 0.13), (-0.30, 0.24), (-0.42, 0.20)]
    poly('back', [(0.70 * x, 0.70 * y) for x, y in arc] + [(x * 1.06, y - 0.02) for x, y in jag[::-1]], -0.10, 0.045, br, 0.012)
    poly('face', [(0.63 * x, 0.63 * y) for x, y in arc] + [(x, y + 0.03) for x, y in jag[::-1]], 0.04, 0.075, tex_mat('face', tmp(k), 0.63), 0.004)
    sweep('rim', [(0.70 * x, 0.70 * y, 0.03) for x, y in arc], (0.055, 0.105), rect_sec(1, 1, 0.35), mat=br, up=(0, 0, 1)); sweep('rim2', [(0.705 * x, 0.705 * y, 0.135) for x, y in arc], 0.02, circ_sec(10), mat=gd)
    for i in range(2, n, 5): rivet('stud', (0.762 * arc[i][0], 0.762 * arc[i][1], 0.05), (arc[i][0], arc[i][1], 0.4), 0.02, gd)
    a = math.radians(84); o = box('claw', (0.13, 0.08, 0.06), (0.69 * math.cos(a), 0.69 * math.sin(a), 0.15), gd, 0.02); o.rotation_euler = (0, 0, a); uvsphere('st', 0.036, (0.70 * math.cos(a), 0.70 * math.sin(a), 0.19), (1, 1, 0.7), gem('gs', gl, 0.7))
    T = 14; G = []                            # a gear of the works and the glowing half of the needle, fallen out
    for i in range(T):
        for da, r in ((-0.30, 0.17), (-0.18, 0.222), (0.18, 0.222), (0.30, 0.17)): t = (i + da) / T * TAU; G.append((r * math.cos(t), r * math.sin(t)))
    g = poly('gear', G, -0.03, 0.03, gd, 0.007); g.location = (0.34, -0.17, -0.05); g.rotation_euler = (math.radians(12), math.radians(-10), 0.2)
    h = lathe('ghub', [(0, -0.05), (0.06, -0.05), (0.06, 0.05), (0.03, 0.055), (0.03, 0.03), (0, 0.03)], 24, br); h.location = (0.34, -0.17, -0.05); h.rotation_euler = g.rotation_euler
    needle(mat('glow', gl, rough=0.25, emit=gl, estr=1.6), M['dsteel']); L = [o for o in bpy.data.objects if o.name.startswith('ndl')]
    for o in L: o.location = (-0.16, -0.14, -0.13); o.rotation_euler = (0, 0, math.radians(64)); o.scale = (0.9, 0.62, 0.9)
    r = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not r and o.type in ('MESH', 'EMPTY'): o.parent = r
    r.rotation_euler = (0, 0, math.radians(-14)); return dict(el=56, frame_rot=False)


make.ICONS.clear()
for k in DG:
    make.ICONS['cmp_' + k] = (lambda k: lambda M: compass(M, k))(k); make.ICONS['cpt_' + k] = (lambda k: lambda M: part(M, k))(k)
if __name__ == '__main__': make.main()
