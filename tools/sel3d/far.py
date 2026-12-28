# python tools/sel3d/far.py <out dir> <hills|keep|clouds> [scale] [samples]      (pip install bpy==5.1.2 numpy)
# The far world behind the wall of the character select, built as real relief in Blender and lit by the moon (Cycles). All of it our own: no outside model or picture.
#   hills : eroded ranges with old snow, seen round the horizon        az -77..77, el 0..26 degrees
#   keep  : the old keep on its crag                                   az -11..8,  el 4..23
#   clouds: torn banks of cloud with real depth                        az -100..100, el 6..46
# Each is written as <name>.exr with alpha plus <name>_d.npy (distance), haze is laid on in farpack.py.
import bpy, sys, math, random, numpy as np
from mathutils import Vector, noise as mn
OUT, WHAT = sys.argv[1:3]; K = float(sys.argv[3]) if len(sys.argv) > 3 else 1; SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 48
D = math.pi / 180; random.seed(7); rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 3; cy.sample_clamp_indirect = 3
sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '16'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .25, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .10 if WHAT != 'clouds' else .05
def sun(az, el, e, col, ang=1.0):
    l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = col; l.angle = ang * D; o = bpy.data.objects.new('s', l); d = Vector((math.sin(az * D) * math.cos(el * D), math.cos(az * D) * math.cos(el * D), math.sin(el * D))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); return o
def view(az0, az1, el0, el1, ppd):
    c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.longitude_min, c.longitude_max, c.latitude_min, c.latitude_max = az0 * D, az1 * D, el0 * D, el1 * D; c.clip_end = 60000
    o = bpy.data.objects.new('c', c); o.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(o); sc.camera = o; sc.render.resolution_x = round((az1 - az0) * ppd * K); sc.render.resolution_y = round((el1 - el0) * ppd * K)
class T:      # a small helper for node materials
    def __init__(s, n): s.m = bpy.data.materials.new(n); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, ty, inp=None, **a):
        q = s.t.nodes.new(ty)
        for k, v in a.items(): setattr(q, k, v)
        for k, v in (inp or {}).items(): s.set(q, k, v)
        return q
    def set(s, q, k, v):
        i = q.inputs[k]
        if hasattr(v, 'bl_idname') and hasattr(v, 'outputs'): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else: i.default_value = v
    def math(s, op, a, b=0., c=None): q = s.n('ShaderNodeMath', {0: a, 1: b}, operation=op); (c is not None) and s.set(q, 2, c); return q
    def ramp(s, f, *st):
        q = s.n('ShaderNodeValToRGB', {0: f}); e = q.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for i, (p, c) in enumerate(st): e[i].position = p; e[i].color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return q
def rock(name, snow, tone=(1, 1, 1), scale=1.):
    t = T(name); g = t.n('ShaderNodeNewGeometry'); P = g.outputs['Position']; mp = t.n('ShaderNodeMapping', {0: P}); mp.inputs['Scale'].default_value = (scale, scale, scale * 2.6)
    n1 = t.n('ShaderNodeTexNoise', {'Vector': mp, 'Scale': .012, 'Detail': 12, 'Roughness': .66}); n2 = t.n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .05 * scale, 'Detail': 10, 'Roughness': .7})
    col = t.ramp(n1, (.3, tuple(.05 * v for v in tone)), (.5, tuple(.13 * v for v in tone)), (.72, tuple(.25 * v for v in tone)))
    b = t.n('ShaderNodeBump', {'Height': n2, 'Strength': .9, 'Distance': 9 / scale})
    if snow:
        up = t.n('ShaderNodeSeparateXYZ', {0: g.outputs['Normal']}).outputs['Z']; z = t.n('ShaderNodeSeparateXYZ', {0: P}).outputs['Z']
        k = t.math('ADD', t.math('MULTIPLY', z, 1 / 3200), t.math('MULTIPLY', n1, .55)); k = t.math('ADD', k, t.math('MULTIPLY', up, .62)); s = t.ramp(k, (.98, 0.), (1.2, 1.)); s.color_ramp.interpolation = 'EASE'
        col = t.n('ShaderNodeMix', data_type='RGBA'); src = [x for x in t.t.nodes if x.bl_idname == 'ShaderNodeValToRGB'][0]; t.t.links.new(s.outputs[0], col.inputs[0]); t.t.links.new(src.outputs[0], col.inputs[6]); col.inputs[7].default_value = (.72, .76, .84, 1); col = col.outputs[2]
    p = t.n('ShaderNodeBsdfDiffuse', {'Color': col, 'Normal': b, 'Roughness': .8}); t.t.links.new(p.outputs[0], t.out.inputs[0]); return t.m
def grid(X, Y, Z, m):
    h, w_ = Z.shape; V = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(h * w_).reshape(h, w_); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('g'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype=np.int32)); me.update(); me.shade_smooth(); me.materials.append(m); o = bpy.data.objects.new('g', me); sc.collection.objects.link(o); return o
Tb = rng.random((512, 512)) * 2 - 1
def nd(x, y):      # value noise with its slope
    i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - i, y - j; U, V = u**3 * (u * (u * 6 - 15) + 10), v**3 * (v * (v * 6 - 15) + 10); dU, dV = 30 * u * u * (u - 1)**2, 30 * v * v * (v - 1)**2; q = lambda a, b: Tb[b & 511, a & 511]
    a, b, c, d = q(i, j), q(i + 1, j), q(i, j + 1), q(i + 1, j + 1); k1, k2, k3 = b - a, c - a, a - b - c + d; return a + k1 * U + k2 * V + k3 * U * V, dU * (k1 + k3 * V), dV * (k2 + k3 * U)
def eroded(x, y, oc=10, ridge=.55):      # slopes already steep take less of the finer relief: gullies and clean ridges, as water leaves them
    s = 0; a = 1.; dx = dy = 0.; tot = 0
    for o in range(oc):
        n, gx, gy = nd(x, y); r = 1 - 2 * np.abs(n); n = r * ridge + n * (1 - ridge); sg = np.where(nd(x, y)[0] > 0, -2, 2) * ridge + (1 - ridge); dx = dx + gx * sg * a; dy = dy + gy * sg * a; s = s + a * n / (1 + (dx * dx + dy * dy) * .55); tot += a; a *= .5; x, y = 1.6 * x - 1.2 * y + 3.7, 1.2 * x + 1.6 * y + 1.3
    return s / tot
sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
if WHAT == 'hills':
    # ranges that rose from the ground and were cut by their own rivers (stream power law, solved downstream to upstream), then a skin of finer rock
    from numba import njit
    @njit(cache=False)
    def carve(Z, U, dx, dt, steps, Ks, Kd, base):
        h, w_ = Z.shape; n = h * w_; rec = np.zeros(n, np.int64); dist = np.ones(n); A = np.zeros(n); z = Z.ravel(); u = U.ravel(); bs = base.ravel(); st = np.zeros(n, np.int64); cnt = np.zeros(n + 1, np.int64); don = np.zeros(n, np.int64); 
        for _ in range(steps):
            for i in range(n):
                if not bs[i]: z[i] += u[i] * dt
            for i in range(n):
                rec[i] = i; dist[i] = 1.
                if bs[i]: continue
                y, x = i // w_, i % w_; best = 0.
                for a in range(-1, 2):
                    for b in range(-1, 2):
                        if (a or b) and 0 <= y + a < h and 0 <= x + b < w_:
                            j = (y + a) * w_ + x + b; d = dx * (1.41421 if a and b else 1.); s_ = (z[i] - z[j]) / d
                            if s_ > best: best = s_; rec[i] = j; dist[i] = d
            cnt[:] = 0
            for i in range(n):
                if rec[i] != i: cnt[rec[i] + 1] += 1
            for i in range(n): cnt[i + 1] += cnt[i]
            f = cnt[:-1].copy()
            for i in range(n):
                if rec[i] != i: don[f[rec[i]]] = i; f[rec[i]] += 1
            k = 0
            for i in range(n):
                if rec[i] == i:
                    q = k; st[k] = i; k += 1
                    while q < k:
                        c = st[q]; q += 1
                        for e in range(cnt[c], cnt[c + 1]): st[k] = don[e]; k += 1
            A[:] = dx * dx
            for q in range(n - 1, -1, -1):
                i = st[q]
                if rec[i] != i: A[rec[i]] += A[i]
            for q in range(n):
                i = st[q]; r = rec[i]
                if r != i: F = Ks * dt * A[i] ** .5 / dist[i]; z[i] = (z[i] + F * z[r]) / (1 + F)
            Zc = z.copy()
            for y in range(1, h - 1):
                for x in range(1, w_ - 1):
                    i = y * w_ + x
                    if not bs[i]: z[i] = Zc[i] + Kd * dt / (dx * dx) * (Zc[i - 1] + Zc[i + 1] + Zc[i - w_] + Zc[i + w_] - 4 * Zc[i])
        return z.reshape(h, w_)
    gx, gy = np.arange(-7200, 7201, 18.), np.arange(500, 7600, 18.); X, Y = np.meshgrid(gx, gy); RR = np.hypot(X, Y); AZ = np.degrees(np.arctan2(X, Y))
    rise = sm(1500, 3600, RR) * (.35 + .65 * sm(2600, 5000, RR)) * (.5 + .5 * sm(4, 24, np.abs(AZ + 1.5))) * np.clip(1.15 + .5 * nd(X / 2100 + 5.2, Y / 2100 + 9.4)[0] + .35 * nd(X / 800 + 1.2, Y / 800 + 3.4)[0], .15, 3)
    base = (RR < 1250) | (Y > 7560) | (np.abs(X) > 7170); Z = carve((20 * nd(X / 300, Y / 300)[0] + 8 * rng.random(X.shape)) * ~base, rise, 18., 1., 300, .02, 2.5, base); Z *= 2050 / np.percentile(Z, 99.5)
    from scipy import ndimage as ndi
    q = 3 if K >= 1 else 2; Z = ndi.zoom(Z, q, order=3); X, Y = ndi.zoom(X, q, order=1), ndi.zoom(Y, q, order=1); g1, g2 = np.gradient(Z, 18. / q); st = np.clip(np.hypot(g1, g2), 0, 1.6); Z += st * (34 * eroded(X / 210, Y / 210, 7, .8)) + 5 * nd(X / 45, Y / 45)[0]
    grid(X, Y, Z, rock('hills', 1)); sun(-68, 30, 2.6, (.62, .75, 1.)); sun(-16, 17, 1.8, (.75, .85, 1.)); view(-77, 77, 0, 26, 20)
elif WHAT == 'keep':
    # the crag
    cx, cy0 = math.sin(-1.5 * D) * 640, math.cos(-1.5 * D) * 640; g = np.linspace(-1, 1, 900 if K >= 1 else 400); U, V = np.meshgrid(g, g); X, Y = U * 260, V * 260; r = np.hypot(X * .85, Y) + 14 * nd(X / 60 + 3, Y / 60)[0] + 9 * nd(X / 19 + 7, Y / 19)[0]
    top = 92; Z = top * (1 - sm(60, 104, r)) + 74 * (1 - sm(80, 260, r)) - 30; steep = sm(54, 66, r) * (1 - sm(150, 260, r)); Z += steep * (62 * eroded(X / 70 + 5, Y / 70 + 2, 10, .85) - 16 + 16 * nd(X / 14, Y / 14)[0]) + (1 - steep) * 2.5 * nd(X / 9, Y / 9)[0]
    q = steep * 7; X = X + q * (nd(Z / 7 + X / 40, Y / 16)[0] + .6 * nd(Z / 3, X / 9 + 5)[0]); Y = Y + q * (nd(X / 13, Z / 9 + Y / 40)[0] + .6 * nd(Y / 8, Z / 3.5 + 9)[0])      # ledges and cracks: the face steps in and out
    grid(X + cx, Y + cy0, Z, rock('crag', 0, (1., .98, .95), 6.))
    BZ = top + 74 - 34
    st = T('stone'); P = st.n('ShaderNodeTexCoord').outputs['Object']; br = st.n('ShaderNodeTexBrick', {'Scale': .55, 'Mortar Size': .03, 'Color1': (.2, .19, .175, 1), 'Color2': (.115, .112, .108, 1), 'Mortar': (.045, .045, .045, 1)}); 
    # stones run round a tower: angle by height
    sp = st.n('ShaderNodeSeparateXYZ', {0: P}); an = st.math('MULTIPLY', st.math('ARCTAN2', sp.outputs[0], sp.outputs[1]), 7.); cb = st.n('ShaderNodeCombineXYZ', {0: an, 1: sp.outputs[2]}); st.set(br, 'Vector', cb)
    n = st.n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .16, 'Detail': 10, 'Roughness': .7}); stk = st.n('ShaderNodeMapping', {0: P}); stk.inputs['Scale'].default_value = (1, 1, .07); n3 = st.n('ShaderNodeTexNoise', {'Vector': stk, 'Scale': .8, 'Detail': 6}); f = st.math('MULTIPLY', st.ramp(n, (.3, .45), (.7, 1.25)), st.ramp(n3, (.35, .5), (.6, 1.1)))
    mx = st.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1; st.t.links.new(br.outputs[0], mx.inputs[6]); st.t.links.new(f.outputs[0], mx.inputs[7]); bp = st.n('ShaderNodeBump', {'Height': n, 'Strength': .7, 'Distance': 1.2}); bs = st.n('ShaderNodeBsdfDiffuse', {'Color': mx.outputs[2], 'Normal': bp}); st.t.links.new(bs.outputs[0], st.out.inputs[0]); ST = st.m
    sl = T('slate'); w2 = sl.n('ShaderNodeTexNoise', {'Scale': .5, 'Detail': 8}); c = sl.ramp(w2, (.35, (.022, .026, .035)), (.7, (.075, .085, .105))); wv = sl.n('ShaderNodeTexWave', {'Scale': .9, 'Distortion': 2.5}, bands_direction='Z'); bp = sl.n('ShaderNodeBump', {'Height': wv, 'Strength': .5, 'Distance': .5}); bs = sl.n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': .42, 'Normal': bp}); sl.t.links.new(bs.outputs[0], sl.out.inputs[0]); SL = sl.m
    gl = T('lamp'); em = gl.n('ShaderNodeEmission', {'Color': (1, .52, .17, 1), 'Strength': 5.}); gl.t.links.new(em.outputs[0], gl.out.inputs[0]); LM = gl.m
    def lathe(x, y, z, prof, m, seg=40, jag=0.):
        A = np.linspace(0, 2 * math.pi, seg + 1); P = np.array(prof, float); Rr = np.tile(P[:, :1], (1, seg + 1)); Zz = np.tile(P[:, 1:], (1, seg + 1)); o = grid(Rr * np.cos(A), Rr * np.sin(A), Zz, m); o.location = (cx + x, cy0 + y, z); return o
    def box(x, y, z, sx, sy, sz, m, rz=0., piv=None):
        me = bpy.data.meshes.new('b'); v = [(a * sx / 2, b * sy / 2, c * sz) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(m); o = bpy.data.objects.new('b', me); o.location = (cx + x, cy0 + y, z); o.rotation_euler[2] = rz; sc.collection.objects.link(o); return o
    def window(x, y, r, z, a, s=1.):      # deep, narrow, a few with a lamp burning inside
        X_, Y_ = x + math.sin(a) * (r + .02), y - math.cos(a) * (r + .02); box(X_, Y_, z, 1.25 * s, .5, 3.1 * s, LM, a)
        box(X_, Y_, z + 1.4 * s, 1.3 * s, .7, .22, ST, a); box(X_, Y_, z - .5, 2.1 * s, 1.1, .5, ST, a); box(X_, Y_, z + 3.1 * s, 2.1 * s, 1.1, .6, ST, a)
    def tower(x, y, r, h, roof=0., z=BZ, win=(), broke=False):
        z0 = z - 26; lathe(x, y, z0, [(r * 1.22, 0), (r * 1.1, 14), (r * 1.0, 27), (r * .97, 26 + h * .55), (r * .97, 26 + h * .56), (r * 1.03, 26 + h * .565), (r * 1.03, 26 + h * .575), (r * .96, 26 + h * .58), (r * .95, 26 + h - 4), (r * 1.2, 26 + h - 1.4), (r * 1.2, 26 + h), (0, 26 + h)], ST)
        n = max(8, int(r * 1.5)); R1 = r * 1.2
        for i in range(n * 2):      # corbels under the walk
            a = i * math.pi / n; box(x + math.sin(a) * r * 1.06, y + math.cos(a) * r * 1.06, z + h - 4.4, .7, r * .24, 2.6, ST, -a)
        for i in range(n):
            a = (i + .5) * 2 * math.pi / n
            if broke and math.sin(a) > .1: continue
            box(x + math.sin(a) * (R1 - .5), y + math.cos(a) * (R1 - .5), z + h, 2 * math.pi * R1 / n * .55, 1.1, 2.6 - random.random() * .7, ST, -a)
        if roof: lathe(x, y, z + h + .6, [(r * .98, 0), (r * .98, 2.2), (r * 1.13, 1.9), (r * .82, roof * .22), (r * .5, roof * .5), (r * .22, roof * .78), (.16, roof), (.10, roof + 5.5), (0, roof + 5.6)], SL)
        for a, dz, s in win: window(x, y, r * .965, z + h * dz, a, s)
    def wall(x0, y0, x1, y1, h, t=5., z=BZ):
        L = math.hypot(x1 - x0, y1 - y0); a = math.atan2(y1 - y0, x1 - x0); box((x0 + x1) / 2, (y0 + y1) / 2, z - 26, L, t, h + 26, ST, a); n = int(L / 4.2)
        for i in range(n): k = (i + .5) / n - .5; [box((x0 + x1) / 2 + math.cos(a) * L * k - math.sin(a) * q, (y0 + y1) / 2 + math.sin(a) * L * k + math.cos(a) * q, z + h, 2.3, .9, 2.5 - random.random() * .5, ST, a) for q in (-t / 2 + .5, t / 2 - .5)]
        for i in range(int(L / 11)): k = (i + 1) / (int(L / 11) + 1) - .5; box((x0 + x1) / 2 + math.cos(a) * L * k + math.sin(a) * t * .5, (y0 + y1) / 2 + math.sin(a) * L * k - math.cos(a) * t * .5, z - 26, 2.4, 2.6, h + 17, ST, a)
    # the walls step up the rock to the great tower
    wall(-46, -20, -17, -36, 15); wall(-17, -36, 24, -32, 13); wall(24, -32, 45, -10, 16); wall(-46, -20, -36, 24, 17); wall(45, -10, 33, 26, 15); wall(-28, 4, 20, 2, 33, 14); wall(-14, 10, 16, 12, 45, 16)
    tower(-46, -20, 7.5, 27, 17, win=[(-.1, .62, .8)]); tower(-17, -36, 5.6, 22, 0, win=[(.2, .5, .7)]); tower(24, -32, 6.4, 25, 14, win=[(-.35, .55, .8)]); tower(45, -10, 8, 31, 0, broke=True); tower(-36, 24, 7, 42, 21, win=[(.1, .7, .8)]); tower(33, 26, 6.6, 46, 22, win=[(-.1, .76, .8)])
    tower(-24, 2, 7.6, 55, 24, win=[(.12, .66, .9), (-.3, .4, .8)]); tower(19, 0, 6.8, 48, 0, win=[(-.12, .7, .9)]); tower(1, 14, 12.5, 74, 34, win=[(.16, .84, 1.1), (-.3, .66, 1), (.1, .5, 1)]); tower(13.5, 9, 4., 86, 16, win=[(-.1, .9, .8)]); tower(-9.5, 5, 3.4, 62, 13)
    # the hall between, under a steep roof
    me = bpy.data.meshes.new('r'); me.from_pydata([(-25, -8, 0), (19, -8, 0), (19, 8, 0), (-25, 8, 0), (-22, 0, 15), (16, 0, 15)], [], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)]); me.materials.append(SL); o = bpy.data.objects.new('r', me); o.location = (cx, cy0 + 3, BZ + 33.2); sc.collection.objects.link(o)
    for k in (-14, -4, 7): window(k, 3, 7.1, BZ + 19, 0, 1.15)
    sun(-66, 34, 3.4, (.62, .75, 1.), .6); sun(-16, 17, 2.4, (.75, .85, 1.)); sun(35, 12, .12, (1, .6, .35)); view(-11, 8, 4, 23, 42)
else:
    t = T('cloud'); t.m.node_tree.nodes.clear(); t.out = t.n('ShaderNodeOutputMaterial'); P = t.n('ShaderNodeNewGeometry').outputs['Position']; wn = t.n('ShaderNodeTexNoise', {'Vector': P, 'Scale': .00022, 'Detail': 3}); dv = t.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); t.t.links.new(wn.outputs[1], dv.inputs[0]); dv.inputs[1].default_value = (2600, 2600, 500); t.t.links.new(P, dv.inputs[2]); mp = t.n('ShaderNodeMapping', {0: dv}); mp.inputs['Scale'].default_value = (.62, 1.25, 2.2)
    n = t.n('ShaderNodeTexNoise', {'Vector': mp, 'Scale': .00040, 'Detail': 11, 'Roughness': .67, 'Lacunarity': 2.15}); z = t.n('ShaderNodeSeparateXYZ', {0: P}).outputs['Z']; u = t.math('DIVIDE', t.math('SUBTRACT', z, 1500.), 900.); lid = t.math('MULTIPLY', t.math('SUBTRACT', u, .3), .32); cov = t.math('SUBTRACT', t.math('SUBTRACT', n, t.math('ABSOLUTE', lid)), .50)
    d = t.math('MULTIPLY', t.math('MAXIMUM', cov, 0.), .016); d = t.math('MINIMUM', d, .0016); vs = t.n('ShaderNodeVolumePrincipled', {'Density': d, 'Color': (.95, .96, 1, 1), 'Anisotropy': .55}); t.t.links.new(vs.outputs[0], t.out.inputs['Volume'])
    me = bpy.data.meshes.new('v'); s = 15000; v = [(a * s, b * s, 1500 + c * 900) for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(t.m); o = bpy.data.objects.new('v', me); sc.collection.objects.link(o)
    cy.volume_bounces = 3; cy.max_bounces = 4; cy.volume_step_rate = 1.6; cy.volume_max_steps = 220; sun(-16, 17, 5.5, (.78, .86, 1.), 1.5); sun(-60, 50, .35, (.6, .72, 1.)); view(-100, 100, 6, 46, 10)
V = sc.view_layers[0]; V.use_pass_z = True; sc.render.filepath = f'{OUT}/{WHAT}.exr'; bpy.ops.render.render(write_still=True)
