# Photoreal ground for the town: masks (grass / cobble / dirt / sand / crop / sea) taken from the painted ground,
# full-detail procedural surfaces (domed cobbles with soil in the joints, earth with pebbles and grit, turf), and real grass blades
# (hair) over the part of the ground the camera sees.  All original procedural work, no outside assets.
import bpy, math, os
from mathutils import Vector, Matrix

D = os.environ.get('RG_DIR') or os.path.dirname(os.path.abspath(__file__))   # where the ground masks are (mask_gcd / mask_scw / mask_grass / shade.png)

def _img(path, noncolor=True):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = 'Non-Color'
    return im

class NB:
    """tiny node-building helper"""
    def __init__(self, nt): self.nt = nt; self.N = nt.nodes; self.L = nt.links
    def n(self, t, **kw):
        x = self.N.new(t)
        for k, v in kw.items():
            if k.startswith('i_'): x.inputs[k[2:].replace('_', ' ')].default_value = v
            else: setattr(x, k, v)
        return x
    def link(self, a, b): self.L.new(a, b); return b
    def math(self, op, a, b=None, clamp=False):
        m = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): m.inputs[i].default_value = v
            else: self.link(v, m.inputs[i])
        return m.outputs[0]
    def rng(self, v, a, b, c=0.0, d=1.0, smooth=False):
        m = self.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        self.link(v, m.inputs['Value']); m.inputs['From Min'].default_value = a; m.inputs['From Max'].default_value = b; m.inputs['To Min'].default_value = c; m.inputs['To Max'].default_value = d
        return m.outputs['Result']
    def mix(self, f, a, b, blend='MIX'):
        m = self.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for sock, v in ((m.inputs['Factor'], f), (m.inputs['A'], a), (m.inputs['B'], b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, tuple): sock.default_value = v
            else: self.link(v, sock)
        return m.outputs['Result']
    def mixf(self, f, a, b):
        m = self.n('ShaderNodeMix', data_type='FLOAT')
        for sock, v in ((m.inputs['Factor'], f), (m.inputs['A'], a), (m.inputs['B'], b)):
            if isinstance(v, (int, float)): sock.default_value = v
            else: self.link(v, sock)
        return m.outputs['Result']
    def noise(self, vec, scale, detail=6, rough=0.6, dim='3D'):
        x = self.n('ShaderNodeTexNoise', noise_dimensions=dim); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough
        self.link(vec, x.inputs['Vector']); return x
    def vor(self, vec, scale, feature='F1', rand=1.0, dim='3D'):
        x = self.n('ShaderNodeTexVoronoi', feature=feature, voronoi_dimensions=dim); x.inputs['Scale'].default_value = scale; x.inputs['Randomness'].default_value = rand
        self.link(vec, x.inputs['Vector']); return x
    def gray(self, f):
        c = self.n('ShaderNodeCombineColor')
        for i in range(3): self.link(f, c.inputs[i])
        return c.outputs[0]

def ground_material(base_img):
    m = bpy.data.materials.new('real_ground'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); B = NB(nt)
    out = B.n('ShaderNodeOutputMaterial'); bs = B.n('ShaderNodeBsdfPrincipled'); B.link(bs.outputs[0], out.inputs['Surface'])
    tc = B.n('ShaderNodeTexCoord'); uv = B.n('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    P = tc.outputs['Object']
    # slight domain warp so nothing looks gridded
    w = B.noise(P, 0.9, 3); wv = B.n('ShaderNodeVectorMath', operation='SCALE'); B.link(w.outputs['Color'], wv.inputs[0]); wv.inputs['Scale'].default_value = 0.18
    Pw = B.n('ShaderNodeVectorMath', operation='ADD'); B.link(P, Pw.inputs[0]); B.link(wv.outputs[0], Pw.inputs[1]); Pw = Pw.outputs[0]
    w2 = B.noise(P, 6.0, 2); wv2 = B.n('ShaderNodeVectorMath', operation='SCALE'); B.link(w2.outputs['Color'], wv2.inputs[0]); wv2.inputs['Scale'].default_value = 0.04
    Pw2 = B.n('ShaderNodeVectorMath', operation='ADD'); B.link(Pw, Pw2.inputs[0]); B.link(wv2.outputs[0], Pw2.inputs[1]); Pw = Pw2.outputs[0]
    def tex(img, ncol=True):
        t = B.n('ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND'); t.image = img; B.link(uv.outputs['UV'], t.inputs['Vector'])
        s = B.n('ShaderNodeSeparateColor'); B.link(t.outputs['Color'], s.inputs[0]); return t, s
    _, gcd = tex(_img(D + '/mask_gcd.png')); _, scw = tex(_img(D + '/mask_scw.png'))
    base, _ = tex(base_img)
    G, C, Dm = gcd.outputs[0], gcd.outputs[1], gcd.outputs[2]
    Sd, Cr, Sea = scw.outputs[0], scw.outputs[1], scw.outputs[2]
    # the painted ground's own light/dark (contact shade under props, ruts, damp hollows) kept as a multiplier
    shimg, _ = tex(_img(D + '/shade.png'))
    lum = B.n('ShaderNodeMath', operation='POWER'); B.link(shimg.outputs['Color'], lum.inputs[0]); lum.inputs[1].default_value = 2.2
    blur = B.noise(P, 0.05, 1)  # (dummy anchor so the graph stays tidy)
    shade = B.rng(lum.outputs[0], 0.0, 0.09, 0.5, 1.08)
    macro = B.noise(P, 0.12, 4, 0.55)          # metres-scale patches: drier / damper
    mac = B.rng(macro.outputs['Fac'], 0.3, 0.7, 0.0, 1.0, True)

    # ---------- cobbles ----------
    cv = B.vor(Pw, 4.2, 'DISTANCE_TO_EDGE', 1.0)
    cf = B.vor(Pw, 4.2, 'F1', 1.0)
    dome = B.rng(cv.outputs['Distance'], 0.03, 0.24, 0.0, 1.0, True)
    domeq = B.math('MULTIPLY', B.math('POWER', dome, 0.6), 0.0)  # placeholder, set below
    cr = B.n('ShaderNodeSeparateColor'); B.link(cf.outputs['Color'], cr.inputs[0])
    domeq = B.math('MULTIPLY', B.math('POWER', dome, 0.6), B.rng(cr.outputs[2], 0.0, 1.0, 0.45, 1.0))   # every stone sits at its own height
    dome = B.rng(cv.outputs['Distance'], 0.015, B_JOINT, 0.0, 1.0, True) if False else dome
    sA = B.mix(cr.outputs[0], (0.20, 0.19, 0.175, 1), (0.105, 0.10, 0.095, 1))
    sB = B.mix(B.rng(cr.outputs[1], 0.55, 1.0), sA, (0.22, 0.17, 0.125, 1))
    sB = B.mix(B.rng(cr.outputs[2], 0.85, 1.0), sB, (0.07, 0.068, 0.065, 1))
    sgrain = B.noise(P, 38, 8, 0.7); sg = B.gray(B.rng(sgrain.outputs['Fac'], 0.3, 0.7, 0.82, 1.12))
    stone = B.mix(1.0, sB, sg, 'MULTIPLY')
    stone = B.mix(B.math('MULTIPLY', domeq, 0.22), stone, (0.30, 0.28, 0.25, 1), 'SCREEN')
    dn = B.noise(P, 0.7, 6, 0.6); dusty = B.rng(dn.outputs['Fac'], 0.45, 0.7, 0.0, 0.55)
    stone = B.mix(B.math('MULTIPLY', dusty, B.math('SUBTRACT', 1.0, domeq)), stone, (0.16, 0.125, 0.09, 1))   # dirt settles on the low stones   # worn, lighter crowns
    jn = B.noise(P, 9, 6); moss = B.rng(jn.outputs['Fac'], 0.45, 0.7)
    joint = B.mix(moss, (0.035, 0.028, 0.02, 1), (0.03, 0.038, 0.014, 1))
    cob = B.mix(dome, joint, stone)
    cob = B.mix(B.math('MULTIPLY', mac, 0.35), cob, (0.20, 0.16, 0.11, 1), 'MULTIPLY')        # dusty, trodden patches
    cobH = B.math('ADD', B.math('MULTIPLY', domeq, 1.0), B.math('MULTIPLY', sgrain.outputs['Fac'], 0.12))
    cobR = B.mixf(dome, 0.95, 0.62)

    # ---------- earth ----------
    en = B.noise(P, 1.3, 8, 0.6); ed = B.rng(en.outputs['Fac'], 0.35, 0.68)
    # the painted earth keeps its own colour and pattern (furrows, ruts, the farmyard), the procedural layers only add the fine detail
    earth = B.mix(1.0, base.outputs['Color'], B.gray(B.rng(ed, 0.0, 1.0, 0.86, 1.12)), 'MULTIPLY')
    earth = B.mix(B.math('MULTIPLY', mac, 0.3), earth, B.mix(1.0, base.outputs['Color'], (1.25, 1.2, 1.15, 1), 'MULTIPLY'))   # dry, paler crusts
    grit = B.noise(P, 140, 4, 0.8); gg = B.gray(B.rng(grit.outputs['Fac'], 0.25, 0.75, 0.75, 1.2))
    earth = B.mix(1.0, earth, gg, 'MULTIPLY')
    # pebbles: two sizes, only some cells hold one
    pebH = None; pebC = None
    for sc_, thr, keep in ((26, 0.22, 0.55), (11, 0.16, 0.8)):
        pv = B.vor(Pw, sc_, 'F1', 1.0); pc = B.n('ShaderNodeSeparateColor'); B.link(pv.outputs['Color'], pc.inputs[0])
        on = B.math('GREATER_THAN', pc.outputs[0], keep)
        d = B.rng(pv.outputs['Distance'], thr, 0.0, 0.0, 1.0, True)
        h = B.math('MULTIPLY', B.math('POWER', d, 0.5), on)
        col = B.mix(pc.outputs[1], (0.13, 0.12, 0.105, 1), (0.24, 0.22, 0.19, 1))
        earth = B.mix(B.math('MULTIPLY', B.rng(d, 0.0, 0.15), on), earth, col)
        pebH = h if pebH is None else B.math('MAXIMUM', pebH, h)
    earthH = B.math('ADD', B.math('MULTIPLY', pebH, 0.8), B.math('MULTIPLY', grit.outputs['Fac'], 0.15))
    earthH = B.math('ADD', earthH, B.math('MULTIPLY', en.outputs['Fac'], 0.5))
    earthR = B.mixf(pebH, 0.92, 0.7)

    # ---------- turf under the blades ----------
    tn = B.noise(P, 3.0, 8, 0.65); tt = B.rng(tn.outputs['Fac'], 0.35, 0.7)
    turf = B.mix(tt, (0.055, 0.075, 0.02, 1), (0.12, 0.13, 0.04, 1))
    turf = B.mix(B.math('MULTIPLY', mac, 0.5), turf, (0.13, 0.115, 0.05, 1))
    tb = B.noise(P, 90, 6, 0.75); turf = B.mix(1.0, turf, B.gray(B.rng(tb.outputs['Fac'], 0.3, 0.7, 0.6, 1.3)), 'MULTIPLY')
    turfH = B.math('MULTIPLY', tb.outputs['Fac'], 0.3)

    # ---------- sand / crop / sea keep the painted colour with fine detail ----------
    sandc = B.mix(1.0, base.outputs['Color'], B.gray(B.rng(grit.outputs['Fac'], 0.3, 0.7, 0.85, 1.1)), 'MULTIPLY')

    # ---------- blend ----------
    col = sandc
    col = B.mix(Dm, col, earth); col = B.mix(C, col, cob); col = B.mix(G, col, turf)
    col = B.mix(1.0, col, B.gray(shade), 'MULTIPLY')
    H = B.mixf(Dm, 0.0, earthH); H = B.mixf(C, H, cobH); H = B.mixf(G, H, turfH)
    R = B.mixf(Dm, 0.85, earthR); R = B.mixf(C, R, cobR); R = B.mixf(G, R, 0.9); R = B.mixf(Sea, R, 0.08)
    if os.environ.get('DBGMASK'):
        cm = B.n('ShaderNodeCombineColor'); B.link(G, cm.inputs[0]); B.link(C, cm.inputs[1]); B.link(Dm, cm.inputs[2]); col = cm.outputs[0]
    B.link(col, bs.inputs['Base Color']); B.link(R, bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = 0.35
    bump = B.n('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = 0.035
    B.link(H, bump.inputs['Height']); B.link(bump.outputs['Normal'], bs.inputs['Normal'])
    return m

def blade_material(base_img):
    m = bpy.data.materials.new('real_blades'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); B = NB(nt)
    out = B.n('ShaderNodeOutputMaterial'); bs = B.n('ShaderNodeBsdfPrincipled'); B.link(bs.outputs[0], out.inputs['Surface'])
    hi = B.n('ShaderNodeObjectInfo'); tc = B.n('ShaderNodeTexCoord'); oz = B.n('ShaderNodeSeparateXYZ'); B.link(tc.outputs['Object'], oz.inputs[0])
    r = B.rng(hi.outputs['Random'], 0, 1)
    c = B.mix(r, (0.055, 0.095, 0.018, 1), (0.15, 0.17, 0.04, 1))
    dry = B.math('GREATER_THAN', hi.outputs['Random'], 0.82)
    c = B.mix(B.math('MULTIPLY', dry, 0.8), c, (0.22, 0.19, 0.08, 1))
    gp = B.n('ShaderNodeNewGeometry'); mac = B.noise(gp.outputs['Position'], 0.12, 4, 0.55); c = B.mix(B.math('MULTIPLY', B.rng(mac.outputs['Fac'], 0.3, 0.7, 0, 1, True), 0.45), c, (0.24, 0.21, 0.07, 1))
    root = B.rng(oz.outputs['Z'], 0.0, 0.05, 0.3, 1.0)
    c = B.mix(1.0, c, B.gray(root), 'MULTIPLY')
    B.link(c, bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.55
    bs.inputs['Specular IOR Level'].default_value = 0.3
    try:
        bs.inputs['Transmission Weight'].default_value = 0.0
        bs.inputs['Subsurface Weight'].default_value = 0.0
    except Exception: pass
    return m

def install(sc, ground_obj, view, SP, density=1400.0):
    """ground_obj: the imported ground quad; view: engine-frame x0,x1,v0,v1"""
    me = ground_obj.data; base_img = None
    for mt in me.materials:
        for n in mt.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image: base_img = n.image
    gm = ground_material(base_img)
    me.materials.clear(); me.materials.append(gm)
    # world -> ground UV (the quad is affine)
    W = [ground_obj.matrix_world @ v.co for v in me.vertices]; uvd = me.uv_layers[0].data
    loops = {}
    for p in me.polygons:
        for li in p.loop_indices: loops[me.loops[li].vertex_index] = Vector(uvd[li].uv)
    ids = list(loops.keys())[:3]
    p0, p1, p2 = [W[i] for i in ids]; u0, u1, u2 = [loops[i] for i in ids]
    A = Matrix(((p1.x - p0.x, p2.x - p0.x), (p1.y - p0.y, p2.y - p0.y))); Ai = A.inverted()
    def uvof(x, y):
        a, b = Ai @ Vector((x - p0.x, y - p0.y)); return u0 + (u1 - u0) * a + (u2 - u0) * b
    # the patch the camera sees (engine z = -v / SP at ground level), with a margin
    x0, x1 = view['x0'] - 2, view['x1'] + 2; z0, z1 = -view['v1'] / SP - 3, -view['v0'] / SP + 3
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=1)
    em = bpy.context.active_object; em.name = 'grass_emitter'
    em.scale = (x1 - x0, z1 - z0, 1); em.location = ((x0 + x1) / 2, -(z0 + z1) / 2, 0.002)
    bpy.ops.object.transform_apply(scale=True, location=True)
    uvl = em.data.uv_layers.active or em.data.uv_layers.new(); uvl.name = 'UVMap'
    for p in em.data.polygons:
        for li in p.loop_indices:
            v = em.data.vertices[em.data.loops[li].vertex_index].co; uvl.data[li].uv = uvof(v.x, v.y)
    area = (x1 - x0) * (z1 - z0)
    return scatter_grass(sc, em, base_img, density)

def make_tufts(n=5):
    import bmesh, random
    rnd = random.Random(7); col = bpy.data.collections.new('tufts'); objs = []
    for t in range(n):
        bm = bmesh.new()
        nb = rnd.randint(9, 16)
        for b in range(nb):
            a = rnd.uniform(0, 6.283); r = rnd.uniform(0, 0.03); h = rnd.uniform(0.035, 0.09) * (1.25 if t == n - 1 else 1.0)
            lean = rnd.uniform(0.15, 0.6); la = a + rnd.uniform(-0.8, 0.8); w = rnd.uniform(0.0025, 0.0045)
            bx, by = r * math.cos(a), r * math.sin(a); px, py = -math.sin(la), math.cos(la)
            seg = 3; prev = None
            for k in range(seg + 1):
                f = k / seg; ww = w * (1 - f) + 0.0003; off = lean * h * f * f
                cx, cy, cz = bx + math.cos(la) * off, by + math.sin(la) * off, h * f * (1 - 0.25 * lean * f)
                v1 = bm.verts.new((cx - px * ww, cy - py * ww, cz)); v2 = bm.verts.new((cx + px * ww, cy + py * ww, cz))
                if prev: bm.faces.new((prev[0], prev[1], v2, v1))
                prev = (v1, v2)
        me = bpy.data.meshes.new('tuft%d' % t); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        o = bpy.data.objects.new('tuft%d' % t, me); col.objects.link(o); objs.append(o)
    return col

def scatter_grass(sc, em, base_img, density):
    import numpy as np
    from PIL import Image
    mk = np.asarray(Image.open(D + '/mask_grass.png').convert('L'), dtype=np.float32) / 255.0; Hh, Ww = mk.shape
    me = em.data; uvd = me.uv_layers['UVMap'].data
    att = me.attributes.new('grass', 'FLOAT', 'POINT'); vals = [0.0] * len(me.vertices)
    for p in me.polygons:
        for li in p.loop_indices:
            u, v = uvd[li].uv; x = min(Ww - 1, max(0, int(u * Ww))); y = min(Hh - 1, max(0, int((1 - v) * Hh)))
            vals[me.loops[li].vertex_index] = float(mk[y, x])
    att.data.foreach_set('value', vals)
    col = make_tufts(); bl = blade_material(base_img)
    for o in col.objects: o.data.materials.append(bl)
    ng = bpy.data.node_groups.new('grass_gn', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'grass'
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; L.new(na.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.6
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(pw.outputs[0], mul.inputs[0]); mul.inputs[1].default_value = density
    dp = N.new('GeometryNodeDistributePointsOnFaces'); L.new(gi.outputs[0], dp.inputs['Mesh']); L.new(mul.outputs[0], dp.inputs['Density'])
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    def RV(dt, st, lo, hi):
        r = N.new('FunctionNodeRandomValue'); r.data_type = dt
        ins = [s for s in r.inputs if s.type == st]; ins[0].default_value = lo; ins[1].default_value = hi
        out = [s for s in r.outputs if s.type == st][0]; return out
    riO = RV('INT', 'INT', 0, 4); rrO = RV('FLOAT_VECTOR', 'VECTOR', (-0.15, -0.15, 0), (0.15, 0.15, 6.283)); rsO = RV('FLOAT', 'VALUE', 0.6, 1.35)
    # shorter where the turf thins out
    sm = N.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; L.new(rsO, sm.inputs[0]); L.new(na.outputs[0], sm.inputs[1])
    sm2 = N.new('ShaderNodeMath'); sm2.operation = 'MULTIPLY_ADD'; L.new(sm.outputs[0], sm2.inputs[0]); sm2.inputs[1].default_value = 0.7; sm2.inputs[2].default_value = 0.3
    io = N.new('GeometryNodeInstanceOnPoints'); L.new(dp.outputs['Points'], io.inputs['Points']); L.new(ci.outputs[0], io.inputs['Instance'])
    io.inputs['Pick Instance'].default_value = True; L.new(riO, io.inputs['Instance Index']); L.new(rrO, io.inputs['Rotation']); L.new(sm2.outputs[0], io.inputs['Scale'])
    L.new(io.outputs[0], go.inputs[0])
    mod = em.modifiers.new('grass', 'NODES'); mod.node_group = ng
    print('grass scatter ready', len(me.vertices))
    return em
