#!/usr/bin/env python3
"""App icon candidates, self-made relief renders (Cycles, needs bpy + scipy + PIL):  python tools/icons/app_icon.py <outdir> d eye
d: the D of the game's own logo, redrawn and forged as chiselled steel over black dragon scales · eye: the black dragon's eye"""
import bpy, sys, math, os
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
from scipy.spatial import cKDTree
OUT = sys.argv[1]; WHAT = sys.argv[2:] or ['d', 'eye']; N = int(os.environ.get('N', '900')); SMP = int(os.environ.get('SMP', '96')); RES = int(os.environ.get('RES', '1024'))
g = np.linspace(-1, 1, N); X, Y = np.meshgrid(g, -g)      # row 0 is the top
def noise(seed, f, o=5):
    r = np.random.RandomState(seed); v = 0; a = .5; t = 0
    for i in range(o):
        n = max(2, int(f * 2 ** i)); G = r.rand(n + 3, n + 3); u = (X + 1) / 2 * n; w = (Y + 1) / 2 * n; xi = np.floor(u).astype(int); yi = np.floor(w).astype(int); p = u - xi; q = w - yi; p = p * p * (3 - 2 * p); q = q * q * (3 - 2 * q)
        v = v + a * (G[yi, xi] * (1 - p) * (1 - q) + G[yi, xi + 1] * p * (1 - q) + G[yi + 1, xi] * (1 - p) * q + G[yi + 1, xi + 1] * p * q); t += a; a *= .5
    return v / t
def st(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def scales(pts, axis, size, asp=1.35):
    """overlapping plates: every point owns the ground near it; each plate rises toward its free tip and has a keel. axis: unit vector (tip direction) per point"""
    P = np.stack([X.ravel(), Y.ravel()], 1); T = cKDTree(pts); d, i = T.query(P, k=7); H = np.full(len(P), -9.0); E = np.zeros(len(P)); I = np.zeros(len(P), int)
    for k in range(7):
        c = pts[i[:, k]]; ax = axis[i[:, k]]; s = size[i[:, k]]; r = P - c; a = (r * ax).sum(1) / s; b = (r[:, 0] * -ax[:, 1] + r[:, 1] * ax[:, 0]) / s
        w = np.where(a > 0, 1 - .55 * np.clip(a / asp, 0, 1) ** 1.6, 1.0); e = 1 - np.maximum(np.abs(b) / (w * .92), np.abs(a) / asp); h = (.55 * np.clip(e * 3, 0, 1) ** .5 + .42 * a / asp + .22 * np.clip(1 - np.abs(b) * 3.2, 0, 1)) * s
        h = np.where(e > 0, h, -9); m = h > H; H = np.where(m, h, H); E = np.where(m, e, E); I = np.where(m, i[:, k], I)
    H = np.where(H < -5, -.35 * size[i[:, 0]], H); return H.reshape(N, N), E.reshape(N, N), I.reshape(N, N)
def curve(pts, n=26):
    """closed outline through points; a third value 1 marks a sharp corner"""
    out = []; m = len(pts); P = [np.array(p[:2], float) for p in pts]; C = [len(p) > 2 for p in pts]
    def tan(i, side): return (P[(i + 1) % m] - P[i - 1]) / 2 if not C[i] else ((P[(i + 1) % m] - P[i]) * .8 if side else (P[i] - P[i - 1]) * .8)
    for i in range(m):
        a, b = P[i], P[(i + 1) % m]; ta, tb = tan(i, 1), tan((i + 1) % m, 0); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out += list((2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * ta + (-2 * t ** 3 + 3 * t ** 2) * b + (t ** 3 - t ** 2) * tb)
    return out
def mask(outer, holes, fx):
    k = 3; im = Image.new('L', (N * k, N * k), 0); d = ImageDraw.Draw(im); f = lambda L: [tuple((np.array(fx(p)) * [1, -1] + 1) / 2 * N * k) for p in curve(L)]; d.polygon(f(outer), fill=255)
    for h in holes: d.polygon(f(h), fill=0)
    return np.asarray(im.resize((N, N), Image.LANCZOS), float) / 255
def render(name, H, col, rough, metal, hot, lights, coat=0.0, world=.25, strength=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SMP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.view_settings.view_transform = 'Khronos PBR Neutral'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.55, .62, .8, 1); b.inputs[1].default_value = world
    v = np.stack([X.ravel(), Y.ravel(), H.ravel()], 1); idx = np.arange(N * N).reshape(N, N); F = np.stack([idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:], idx[:-1, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], F.tolist()); me.update(); me.polygons.foreach_set('use_smooth', [True] * len(F)); o = bpy.data.objects.new('m', me); sc.collection.objects.link(o)
    for k, a in (('col', col), ('hot', hot)): at = me.color_attributes.new(k, 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([a.reshape(-1, 3), np.ones((N * N, 1))], 1).astype(np.float32).ravel())
    for k, a in (('ro', rough), ('mt', metal)): at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.broadcast_to(a, (N, N)).astype(np.float32).ravel())
    m = bpy.data.materials.new('m'); m.use_nodes = True; me.materials.append(m); T = m.node_tree; p = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED')
    def at(n, out, sock): a = T.nodes.new('ShaderNodeAttribute'); a.attribute_name = n; T.links.new(a.outputs[out], p.inputs[sock])
    at('col', 'Color', 'Base Color'); at('hot', 'Color', 'Emission Color'); at('ro', 'Fac', 'Roughness'); at('mt', 'Fac', 'Metallic'); p.inputs['Emission Strength'].default_value = strength; p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = .08
    for loc, size, e, c in lights:
        l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.size = size; l.data.energy = e; l.data.color = c; l.location = loc; l.rotation_euler = Vector(loc).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(l)
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = 2; c.location = (0, 0, 6); sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
def mix(a, b, t): return a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]
def fire(I): I = np.clip(I, 0, 1.4); return np.stack([I * 1.6, np.clip(I - .25, 0, 9) ** 1.4 * .9, np.clip(I - .8, 0, 9) ** 2 * .6], -1)

if 'd' in WHAT:
    fx = lambda p: ((p[0] - 250) / 262, (383 - p[1]) / 262)
    outer = [(26, 200, 1), (110, 224), (200, 220), (290, 216), (372, 236), (428, 282), (458, 340), (460, 392), (432, 444), (376, 486), (300, 505), (210, 512), (125, 528), (44, 564, 1), (112, 508), (158, 462), (176, 418, 1), (92, 446, 1), (150, 398), (182, 336), (186, 290), (166, 258), (110, 234)]
    hole = [(262, 268, 1), (318, 270), (356, 296), (374, 340), (372, 386), (346, 428), (304, 450), (258, 456, 1), (266, 400), (266, 330)]
    M = mask(outer, [hole], fx); Image.fromarray((M * 255).astype(np.uint8)).save(OUT + '/d_mask.png'); ins = M > .5; d = edt(ins) / N * 2; dout = edt(~ins) / N * 2; n1, n2, n3 = noise(1, 7), noise(2, 26, 4), noise(3, 60, 3)
    chis = np.minimum(d, .15); chis = gf(chis, 1.1); nick = np.clip(noise(8, 11, 4) - .60, 0, 1) * .16 * np.exp(-d / .03)                # facets meeting on a ridge, nicked edges
    gy = np.arange(-1.3, 1.3, .125); pts = np.array([(x + (.5 if r % 2 else 0) * .15, y) for r, y in enumerate(gy) for x in np.arange(-1.35, 1.35, .15)]); rs = np.random.RandomState(4); pts += rs.normal(0, .007, pts.shape); S, E, I = scales(pts, np.tile([0, -1.0], (len(pts), 1)), rs.uniform(.088, .102, len(pts)))
    bg = S * .9 - .16 - .10 * np.exp(-dout / .10) + n2 * .012; H = np.where(ins, .10 + chis * 1.15 - nick + (n2 - .5) * .008 + (n3 - .5) * .004, bg)
    steel = mix(np.full((N, N, 3), .66) * [1, .985, .955], (.26, .23, .21), st(.50, .78, n1)); steel = mix(steel, (.80, .80, .80), np.exp(-d / .012) * .55); scol = np.array([.020, .021, .025]) * (.6 + 1.1 * n2)[..., None]
    low = st(.15, -.95, Y); col = np.where(ins[..., None], steel, scol); under = np.exp(-dout / .05) * (.02 + .95 * low ** 1.5) * (~ins); crack = np.clip(1 - E * 6, 0, 1) * (~ins) * np.exp(-dout / .30) * low ** 1.6; heat = np.where(ins, np.exp(-d / .028) * low ** 2 * .34, under * .60 + crack * .62)
    render('d', H, col, np.where(ins, .20 + .20 * n1 + .08 * n3, .38), np.where(ins, 1.0, .25), fire(heat), [((-2.6, 2.8, 3.0), 1.9, 330, (1, .96, .90)), ((2.9, 1.4, 2.0), 1.3, 90, (.66, .78, 1)), ((.6, -3.2, 1.5), 1.6, 85, (1, .30, .09))], world=.42, strength=1.5)

if 'eye' in WHAT:
    an = -.20; U = X * math.cos(an) + Y * math.sin(an); V = -X * math.sin(an) + Y * math.cos(an); U = U + .02; V = V + .03
    top = lambda u: .43 * np.clip(1 - (np.abs(u + .06) / .86) ** 2.1, 0, 1) ** .85; bot = lambda u: -.40 * np.clip(1 - (np.abs(u - .04) / .86) ** 2.0, 0, 1) ** .9
    op = (V < top(U)) & (V > bot(U)) & (np.abs(U) < .84); d = edt(op) / N * 2; dout = edt(~op) / N * 2; n1, n2, n3 = noise(11, 6), noise(12, 24, 4), noise(13, 70, 3)
    r = np.hypot(U, V * 1.0); th = np.arctan2(V, U); ball = np.sqrt(np.clip(1.05 ** 2 - r ** 2, 0, 9)) - .78                              # the ball
    rs = np.random.RandomState(9); P = []; R = 0.0; k = 0                                                                              # plates ringed round the lids, growing outward
    base = lambda t: np.stack([.86 * np.cos(t), np.where(np.sin(t) > 0, .50, .43) * np.abs(np.sin(t)) ** 1.15 * np.sign(np.sin(t))], -1)
    off = .06
    while off < 1.25:
        sz = .062 + .085 * off; L = 2 * math.pi * (.62 + off * .95); m = max(16, int(L / (sz * 1.62))); t = (np.arange(m) + (.5 if k % 2 else 0)) / m * 2 * math.pi; tt = np.linspace(0, 2 * math.pi, 2000); c = base(tt); s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; t = np.interp(t / (2 * math.pi) * s[-1], s, tt); q = base(t); n = np.stack([np.cos(t) * .72, np.sin(t) * 1.0], -1); n /= np.linalg.norm(n, axis=1)[:, None]; q = q + n * off + rs.normal(0, .005, q.shape); back = n + np.array([.45, .12]); back /= np.linalg.norm(back, axis=1)[:, None]
        P += [(a[0], a[1], b[0], b[1], sz * rs.uniform(.92, 1.12)) for a, b in zip(q, back)]; off += sz * 1.35; k += 1
    P = np.array(P); ca, sa = math.cos(-an), math.sin(-an); rot = lambda a: np.stack([a[:, 0] * ca + a[:, 1] * sa, -a[:, 0] * sa + a[:, 1] * ca], 1); S, E, I = scales(rot(P[:, :2]) - [.02, .03], rot(P[:, 2:4]), P[:, 4], 1.25)
    brow = .34 * np.exp(-((V - top(U) - .16) / .13) ** 2) * st(-1.0, -.1, U) * (V > 0) + .10 * np.exp(-((V - bot(U) + .13) / .10) ** 2) * (V < 0); lid = .085 * np.exp(-((dout - .035) / .028) ** 2)
    skin = .22 + S * 1.0 * st(.02, .10, dout) + brow + lid - .10 * dout + (n2 - .5) * .014 + (n3 - .5) * .006; H = np.where(op, np.minimum(ball, .30) - .10, skin); H = np.where(op, H, H); H = gf(H, .8)
    fib = noise(21, 4, 3); a2 = th * 34 / math.pi; rsn = np.random.RandomState(5); G = rsn.rand(400); f1 = np.interp((a2 + fib * 1.6 + 60) % 200, np.arange(400), G); f2 = np.interp((a2 * 2.7 + fib * 3 + 200) % 398, np.arange(400), G); ir = .52
    slit = .078 * np.clip(1 - (np.abs(V) / .43) ** 2, 0, 1) ** .75 + .004; pu = st(slit + .012, slit - .006, np.abs(U)) ; q = np.clip(r / ir, 0, 2)
    ring = np.exp(-((np.abs(U) - slit) / .075) ** 2); I0 = (.16 + .62 * f1 ** 1.5 * (.35 + .9 * f2)) * (1.12 - .62 * q) + .72 * ring * (.40 + .75 * f1) + .22 * np.exp(-((q - .80) / .10) ** 2) * f2; I0 *= st(1.06, .86, q); I0 = I0 * (1 - pu); sh = st(0, .17, d) * (1 - .55 * st(.05, .40, V))                    # upper lid throws shade on the ball
    sclera = np.array([.055, .012, .008]) * (.5 + f2 * .9)[..., None] * (1 - pu * .97)[..., None]; lava = fire(I0 * 1.12) * sh[..., None]; hot = np.where(op[..., None], lava, 0); veins = np.clip(1 - E * 7, 0, 1) * np.exp(-dout / .16) * .30; hot = hot + fire(veins * st(.03, .09, dout) + .10 * np.exp(-dout / .012)) * (~op)[..., None] * .8
    black = np.array([.017, .017, .020]) * (.5 + 1.2 * n2)[..., None]; black = mix(black, (.055, .050, .050), st(.55, 1.0, S / (np.abs(S).max() + 1e-6) * 1.6)); black = mix(black, np.array([.085, .022, .016]), .85 * np.exp(-(dout / .055) ** 2)); col = np.where(op[..., None], sclera, black)
    render('eye', H, col, np.where(op, .06, .34 + .15 * n2), np.where(op, 0, .35), hot, [((-2.4, 3.0, 2.6), 1.7, 300, (.94, .95, 1)), ((3.0, .8, 1.6), 1.2, 80, (.55, .68, 1)), ((-.4, -3.2, 1.3), 1.6, 105, (1, .22, .06))], coat=0, world=.35, strength=1.35)
