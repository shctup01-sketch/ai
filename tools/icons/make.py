# Item icons for rpg/index.html, rendered as procedural 3D models in Blender (Cycles, CPU).
#   python3 tools/icons/make.py                    -> all icons
#   python3 tools/icons/make.py pot_hp ring        -> just these
#   options: --raw DIR (256px PNG renders, default /tmp/icons_raw)  --out DIR (default rpg/icons)
#            --samples N (default 96)  --sheet PATH (contact sheet of everything in --out)
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TAU = math.tau


# ------------------------------------------------------------------ scene helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(7)


def link(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def mesh_obj(name, bm, mat=None, smooth=True, mats=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in (mats or ([mat] if mat else [])):
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
    return link(bpy.data.objects.new(name, me))


def mod(o, kind, **kw):
    m = o.modifiers.new(kind.lower(), kind)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def subsurf(o, lv=2):
    return mod(o, 'SUBSURF', levels=lv, render_levels=lv)


def solidify(o, t, off=-1.0, **kw):
    return mod(o, 'SOLIDIFY', thickness=t, offset=off, **kw)


def bevel(o, w, seg=2, limit='ANGLE'):
    return mod(o, 'BEVEL', width=w, segments=seg, limit_method=limit)


def lathe(name, prof, seg=48, mat=None, smooth=True, wob=None, phase=0.0):
    """Revolve (r, z) profile about Z.  r==0 points become poles.  wob(theta, z) -> radius multiplier."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            ring = []
            for i in range(seg):
                a = TAU * i / seg + phase
                rr = r * (wob(a, z) if wob else 1.0)
                ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    return mesh_obj(name, bm, mat, smooth)


def rect_sec(w, h, r=0.25, n=3):
    """Rounded rectangle cross-section, w along local N, h along local B. r = corner fraction of the smaller side."""
    pts = []
    rr = min(w, h) * r
    cs = [(w / 2 - rr, h / 2 - rr, 0), (-w / 2 + rr, h / 2 - rr, 1), (-w / 2 + rr, -h / 2 + rr, 2), (w / 2 - rr, -h / 2 + rr, 3)]
    for cx, cy, q in cs:
        for k in range(n + 1):
            a = (q + k / n) * TAU / 4
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def circ_sec(n=12):
    return [(math.cos(TAU * i / n), math.sin(TAU * i / n)) for i in range(n)]


def sweep(name, pts, rad=1.0, sec=None, closed=False, caps=True, mat=None, up=None, smooth=True, twist=0.0):
    """Sweep a 2D section along a polyline. rad: scalar or per-point scalar/(rx,ry) scaling of the section.
    up: fixed reference vector (section x follows it); otherwise parallel transport."""
    P = [Vector(p) for p in pts]
    n = len(P)
    if not isinstance(rad, (list, tuple)) or (isinstance(rad, tuple) and len(rad) == 2 and not isinstance(rad[0], (list, tuple))):
        rad = [rad] * n
    rad = [r if isinstance(r, (list, tuple)) else (r, r) for r in rad]
    sec = sec or circ_sec(12)
    T = []
    for i in range(n):
        if closed:
            a, b = P[(i - 1) % n], P[(i + 1) % n]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        T.append((b - a).normalized())
    Ns = []
    if up is not None:
        U = Vector(up)
        for t in T:
            v = U - t * U.dot(t)
            Ns.append(v.normalized() if v.length > 1e-6 else (Ns[-1] if Ns else Vector((1, 0, 0))))
    else:
        ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
        Ns.append((ref - T[0] * ref.dot(T[0])).normalized())
        for i in range(1, n):
            v = Ns[-1] - T[i] * Ns[-1].dot(T[i])
            Ns.append(v.normalized() if v.length > 1e-6 else Ns[-1])
    bm = bmesh.new()
    rings = []
    for i in range(n):
        N = Ns[i]
        B = T[i].cross(N)
        tw = twist * i
        c, s = math.cos(tw), math.sin(tw)
        ring = []
        for sx, sy in sec:
            x, y = sx * c - sy * s, sx * s + sy * c
            ring.append(bm.verts.new(P[i] + N * x * rad[i][0] + B * y * rad[i][1]))
        rings.append(ring)
    m = len(sec)
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if caps and not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, mat, smooth)


def uvsphere(name, r=1.0, loc=(0, 0, 0), scale=(1, 1, 1), mat=None, seg=24, rings=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    o = mesh_obj(name, bm, mat)
    o.location = loc
    o.scale = scale
    return o


def box(name, size, loc=(0, 0, 0), mat=None, bev=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = mesh_obj(name, bm, mat, smooth=False)
    o.location = loc
    o.rotation_euler = rot
    if bev:
        bevel(o, bev, 2)
        o.data.shade_smooth()
        mod(o, 'WEIGHTED_NORMAL') if hasattr(bpy.types, 'WeightedNormalModifier') else None
    return o


def torus(name, R, r, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, scale=(1, 1, 1), n=32, m=10):
    pts = [(R * math.cos(TAU * i / n), R * math.sin(TAU * i / n), 0) for i in range(n)]
    o = sweep(name, pts, r, circ_sec(m), closed=True, mat=mat)
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    return o


def rivet(name, loc, normal, r=0.02, mat=None):
    o = uvsphere(name, r, mat=mat, seg=12, rings=6, scale=(1, 1, 0.55))
    o.location = loc
    o.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    return o


def join(objs, name=None):
    objs = [o for o in objs if o]
    ctx = bpy.context
    for o in ctx.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    if name:
        objs[0].name = name
    return objs[0]


def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    return o


def parent(children, par):
    for c in children:
        c.parent = par


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None))
    e.location = loc
    e.rotation_euler = rot
    return e


# ------------------------------------------------------------------ materials
def _n(nt, kind, loc=(0, 0), **inp):
    n = nt.nodes.new(kind)
    n.location = loc
    for k, v in inp.items():
        n.inputs[k].default_value = v
    return n


def _mix(nt, fac, a, b):
    """Linear RGBA mix; fac/a/b are sockets or values."""
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    for idx, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, m.inputs[idx])
        else:
            m.inputs[idx].default_value = v
    return m.outputs[2]


def _ramp(nt, src, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(src, r.inputs[0])
    el = r.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (p, c) in zip(el, stops):
        e.position = p
        e.color = c if len(c) == 4 else (*c, 1)
    return r.outputs[0]


def rgba(c):
    return (*c, 1.0) if len(c) == 3 else c


def mat(name, base=(0.8, 0.8, 0.8), metal=0.0, rough=0.5, trans=0.0, ior=1.45, emit=None, estr=0.0,
        coat=0.0, coat_rough=0.05, sheen=0.0, sss=0.0, spec=0.5,
        var=None, bump=None, ao=None, grain=None, facing_emit=None, rough_var=None, coords='Object', alpha=1.0, scratch=None):
    """Principled material with optional procedural detail:
    var=(scale, color2, amount) noise colour variation; grain=(scale, color2, axis) wood/streak bands;
    bump=(scale, strength) noise bump; ao=(dist, dark) cavity darkening; rough_var=(scale, lo, hi);
    facing_emit=k -> emission strongest where surface faces the camera (glowing core)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord').outputs[coords]
    col = rgba(base)
    if var:
        sc, c2, amt = var
        nz = _n(nt, 'ShaderNodeTexNoise', Scale=sc, Detail=6.0, Roughness=0.6)
        nt.links.new(tc, nz.inputs['Vector'])
        f = _ramp(nt, nz.outputs['Fac'], [(0.35, (0, 0, 0)), (0.7, (amt, amt, amt))])
        col = _mix(nt, f, col, rgba(c2))
    if grain:
        sc, c2, axis = grain
        w = nt.nodes.new('ShaderNodeTexWave')
        w.bands_direction = axis
        w.inputs['Scale'].default_value = sc
        w.inputs['Distortion'].default_value = 6.0
        w.inputs['Detail'].default_value = 3.0
        nt.links.new(tc, w.inputs['Vector'])
        f = _ramp(nt, w.outputs['Fac'], [(0.0, (0, 0, 0)), (1.0, (0.7, 0.7, 0.7))])
        col = _mix(nt, f, col, rgba(c2))
    if ao:
        dist, dark = ao
        a = nt.nodes.new('ShaderNodeAmbientOcclusion')
        a.samples = 8
        a.inputs['Distance'].default_value = dist
        if isinstance(col, bpy.types.NodeSocket):
            nt.links.new(col, a.inputs['Color'])
        f = _ramp(nt, a.outputs['AO'], [(0.0, (0, 0, 0)), (1.0, (1, 1, 1))])
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type = 'RGBA'
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0 - dark
        if isinstance(col, bpy.types.NodeSocket):
            nt.links.new(col, mul.inputs[6])
        else:
            mul.inputs[6].default_value = col
        mul.inputs[7].default_value = (0, 0, 0, 1)
        col = _mix(nt, f, mul.outputs[2], col)
    if isinstance(col, bpy.types.NodeSocket):
        nt.links.new(col, b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = col
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    if rough_var:
        sc, lo, hi = rough_var
        nz = _n(nt, 'ShaderNodeTexNoise', Scale=sc, Detail=4.0)
        nt.links.new(tc, nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        mr.inputs['From Min'].default_value = 0.3
        mr.inputs['From Max'].default_value = 0.7
        mr.inputs['To Min'].default_value = lo
        mr.inputs['To Max'].default_value = hi
        nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_rough
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = rgba(emit)
        b.inputs['Emission Strength'].default_value = estr
        if facing_emit:
            lw = _n(nt, 'ShaderNodeLayerWeight', Blend=0.45)
            mr = nt.nodes.new('ShaderNodeMapRange')
            nt.links.new(lw.outputs['Facing'], mr.inputs['Value'])
            mr.inputs['To Min'].default_value = estr
            mr.inputs['To Max'].default_value = estr * facing_emit
            nt.links.new(mr.outputs['Result'], b.inputs['Emission Strength'])
    if bump:
        sc, st = bump
        nz = _n(nt, 'ShaderNodeTexNoise', Scale=sc, Detail=8.0, Roughness=0.65)
        nt.links.new(tc, nz.inputs['Vector'])
        bp = _n(nt, 'ShaderNodeBump', Strength=st, Distance=0.02)
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if scratch:  # fine stretched-noise grooves: scratches on metal, fibres on cloth
        sc, st = scratch
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (sc, sc * 0.6, sc * 22)
        mp.inputs['Rotation'].default_value = (0.4, 0.7, 0.2)
        nt.links.new(tc, mp.inputs['Vector'])
        nz = _n(nt, 'ShaderNodeTexNoise', Detail=3.0)
        nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        line = _ramp(nt, nz.outputs['Fac'], [(0.47, (0, 0, 0)), (0.5, (1, 1, 1)), (0.53, (0, 0, 0))])
        bp2 = _n(nt, 'ShaderNodeBump', Strength=st, Distance=0.01)
        nt.links.new(line, bp2.inputs['Height'])
        if b.inputs['Normal'].is_linked:
            nt.links.new(b.inputs['Normal'].links[0].from_socket, bp2.inputs['Normal'])
        nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])
    return m


def mats():
    """Shared material library (built fresh per scene)."""
    M = {}
    M['glass'] = mat('glass', (0.72, 0.76, 0.72), rough=0.04, trans=1.0, ior=1.45)
    M['steel'] = mat('steel', (0.6, 0.61, 0.63), metal=1.0, rough=0.34, rough_var=(9, 0.26, 0.5),
                     var=(14, (0.32, 0.3, 0.28), 0.6), ao=(0.06, 0.7), scratch=(6, 0.35))
    M['dsteel'] = mat('dsteel', (0.30, 0.31, 0.33), metal=1.0, rough=0.38, var=(12, (0.12, 0.11, 0.1), 0.8), ao=(0.06, 0.6))
    M['iron'] = mat('iron', (0.22, 0.21, 0.20), metal=1.0, rough=0.5, var=(18, (0.32, 0.18, 0.1), 0.8), scratch=(6, 0.3),
                    bump=(40, 0.25), ao=(0.05, 0.6))
    M['gold'] = mat('gold', (1.0, 0.70, 0.30), metal=1.0, rough=0.22, rough_var=(10, 0.15, 0.35), ao=(0.04, 0.55))
    M['brass'] = mat('brass', (0.80, 0.56, 0.24), metal=1.0, rough=0.35, var=(14, (0.35, 0.22, 0.08), 0.6), ao=(0.04, 0.6))
    M['silver'] = mat('silver', (0.85, 0.87, 0.92), metal=1.0, rough=0.18, ao=(0.04, 0.5))
    M['leather'] = mat('leather', (0.26, 0.14, 0.07), rough=0.55, var=(10, (0.1, 0.05, 0.025), 0.9), scratch=(5, 0.2),
                       bump=(60, 0.18), ao=(0.06, 0.6), coat=0.15, coat_rough=0.4)
    M['leather2'] = mat('leather2', (0.33, 0.2, 0.1), rough=0.6, var=(10, (0.16, 0.09, 0.04), 0.85), scratch=(5, 0.2),
                        bump=(60, 0.18), ao=(0.05, 0.55))
    M['dleather'] = mat('dleather', (0.08, 0.05, 0.035), rough=0.6, bump=(60, 0.15), ao=(0.05, 0.5))
    M['wood'] = mat('wood', (0.36, 0.19, 0.08), rough=0.5, grain=(5, (0.16, 0.07, 0.03), 'Z'),
                    bump=(30, 0.12), ao=(0.05, 0.5), coat=0.2, coat_rough=0.3)
    M['dwood'] = mat('dwood', (0.17, 0.08, 0.04), rough=0.45, grain=(5, (0.07, 0.03, 0.015), 'Z'),
                     bump=(30, 0.1), ao=(0.05, 0.5), coat=0.3, coat_rough=0.25)
    M['cork'] = mat('cork', (0.55, 0.38, 0.20), rough=0.85, var=(70, (0.30, 0.18, 0.08), 0.9), bump=(90, 0.45), ao=(0.03, 0.5))
    M['twine'] = mat('twine', (0.62, 0.50, 0.32), rough=0.9, var=(50, (0.38, 0.28, 0.15), 0.7), bump=(120, 0.4))
    M['paper'] = mat('paper', (0.86, 0.76, 0.56), rough=0.75, var=(4, (0.62, 0.45, 0.24), 0.75), bump=(45, 0.12),
                     ao=(0.04, 0.55), sss=0.1)
    M['bone'] = mat('bone', (0.86, 0.80, 0.66), rough=0.4, var=(8, (0.6, 0.52, 0.38), 0.6), ao=(0.04, 0.5), coat=0.3)
    return M


def wax(name, col):
    return mat(name, col, rough=0.28, sss=0.15, coat=0.5, coat_rough=0.15, bump=(14, 0.15), ao=(0.03, 0.4))


def liquid(name, col, glow, k=2.2):
    return mat(name, col, rough=0.35, spec=0.2, emit=glow, estr=0.35, facing_emit=k * 1.6,
               var=(3.5, tuple(c * 0.5 for c in col), 0.6))


def gem(name, col, glow=0.6):
    return mat(name, col, rough=0.02, trans=0.85, ior=1.9, emit=col, estr=glow, facing_emit=3.0)


# ------------------------------------------------------------------ potions
def interp_r(prof, z):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return r0 + (r1 - r0) * t
    return prof[-1][0]


def flask(M, prof, fill, liq, seg=48, faceted=False, thick=0.028):
    """Thick glass vessel from an outer profile + liquid filling it up to z=fill."""
    g = lathe('glass', prof, seg, M['glass'], smooth=not faceted)
    solidify(g, thick, -1.0)
    if not faceted:
        subsurf(g, 2)
    else:
        bevel(g, 0.008, 2)
    gap = thick + 0.006
    inner = [(max(r - gap, 0.0) if r > 0 else 0.0, z) for r, z in prof if z < fill]
    inner = [(0.0, prof[0][1] + gap)] + [(r, z + (gap if i == 0 else 0)) for i, (r, z) in enumerate(inner) if r > 0]
    rf = interp_r(prof, fill) - gap
    inner += [(rf, fill), (rf * 0.6, fill + 0.006), (0.0, fill + 0.008)]
    lq = lathe('liquid', inner, seg, liq, smooth=not faceted)
    if not faceted:
        subsurf(lq, 1)
    return g, lq


def cork_and_wax(M, z0, r, h=0.2, waxc=None, drips=4, seed=1):
    out = []
    c = lathe('cork', [(0, z0), (r * 0.9, z0), (r, z0 + h * 0.75), (r * 1.06, z0 + h), (r * 0.98, z0 + h * 1.08), (0, z0 + h * 1.1)], 32, M['cork'])
    subsurf(c, 1)
    out.append(c)
    if waxc:
        rnd = random.Random(seed)
        ph = [rnd.random() * TAU for _ in range(3)]
        wob = lambda a, z: 1 + 0.06 * math.sin(3 * a + ph[0]) + 0.04 * math.sin(5 * a + ph[1]) + 0.03 * math.sin(7 * a + ph[2])
        top = z0 + h * 1.1
        w = lathe('wax', [(0, top + 0.05), (r * 0.7, top + 0.045), (r * 1.15, top + 0.01), (r * 1.3, top - 0.05),
                          (r * 1.32, z0 + h * 0.45), (r * 1.22, z0 + h * 0.3), (r * 1.05, z0 + h * 0.28)], 40, waxc, wob=wob)
        subsurf(w, 2)
        out.append(w)
        for i in range(drips):
            a = rnd.random() * TAU
            L = 0.04 + rnd.random() * 0.07
            rr = r * 1.28
            d = uvsphere('drip', 0.035, (rr * math.cos(a), rr * math.sin(a), z0 + h * 0.32 - L / 2), (0.75, 0.75, (L + 0.05) / 0.07), waxc)
            out.append(d)
    return out


def twine(M, z, r, turns=3, mat_=None):
    out = []
    for i in range(turns):
        t = torus('twine', r, 0.011, (0, 0, z + i * 0.021), (0.04 * (i - 1), 0.03, 0), mat_ or M['twine'], n=40, m=8)
        out.append(t)
    # knot + two loose ends
    k = uvsphere('knot', 0.025, (0, -r - 0.005, z + 0.02), (1.2, 0.8, 1.0), mat_ or M['twine'])
    e1 = sweep('end', [(0.0, -r - 0.01, z + 0.01), (-0.02, -r - 0.03, z - 0.06), (-0.035, -r - 0.035, z - 0.14)], 0.009, circ_sec(6), mat=mat_ or M['twine'])
    e2 = sweep('end', [(0.01, -r - 0.01, z + 0.01), (0.035, -r - 0.03, z - 0.05), (0.06, -r - 0.03, z - 0.11)], 0.009, circ_sec(6), mat=mat_ or M['twine'])
    return out + [k, e1, e2]



def pot_hp(M):
    prof = [(0, 0.03), (0.16, 0.0), (0.30, 0.03), (0.42, 0.12), (0.49, 0.27), (0.49, 0.42), (0.43, 0.58), (0.30, 0.69),
            (0.17, 0.75), (0.135, 0.82), (0.125, 0.94), (0.135, 0.99), (0.175, 1.01), (0.18, 1.04), (0.16, 1.06), (0.14, 1.06)]
    liq = liquid('lq', (0.22, 0.0, 0.015), (1.0, 0.06, 0.08), 6.0)
    flask(M, prof, 0.6, liq)
    cork_and_wax(M, 0.92, 0.112, 0.18, wax('wax', (0.32, 0.015, 0.02)), 4, 2)
    twine(M, 0.86, 0.14)
    # tiny parchment tag hanging from the twine
    tag = box('tag', (0.15, 0.012, 0.11), (-0.06, -0.33, 0.66), M['paper'], 0.004, (0.15, 0, 0.35))
    sweep('tagstr', [(-0.01, -0.16, 0.86), (-0.03, -0.25, 0.78), (-0.045, -0.31, 0.72)], 0.005, circ_sec(6), mat=M['twine'])
    return dict(el=12, rz=0.0)


def pot_courage(M):
    prof = [(0, 0.03), (0.25, 0.0), (0.45, 0.04), (0.58, 0.14), (0.62, 0.26), (0.58, 0.40), (0.44, 0.51), (0.24, 0.57),
            (0.17, 0.61), (0.155, 0.70), (0.16, 0.75), (0.20, 0.77), (0.205, 0.80), (0.18, 0.82), (0.16, 0.82)]
    liq = liquid('lq', (0.75, 0.13, 0.01), (1.0, 0.35, 0.04), 2.6)
    flask(M, prof, 0.47, liq)
    for z, r in ((0.13, 0.585), (0.38, 0.598)):
        sweep('band', [(r * math.cos(TAU * i / 64), r * math.sin(TAU * i / 64), z) for i in range(64)], 1.0,
                  rect_sec(0.06, 0.022, 0.3), closed=True, up=(0, 0, 1), mat=M['iron'])
        for k in range(10):
            a = TAU * k / 10 + 0.2
            rivet('rv', (r * 1.035 * math.cos(a), r * 1.035 * math.sin(a), z), (math.cos(a), math.sin(a), 0), 0.017, M['brass'])
    # vertical iron straps joining the bands
    for a in (math.radians(-90), math.radians(30), math.radians(150)):
        pts = []
        for i in range(9):
            z = 0.13 + 0.25 * i / 8
            r = interp_r(prof, z) + 0.012
            pts.append((r * math.cos(a), r * math.sin(a), z))
        sweep('strap', pts, 1.0, rect_sec(0.018, 0.05, 0.3), up=(math.cos(a), math.sin(a), 0), mat=M['iron'])
    # iron neck collar with ring
    sweep('collar', [(0.172 * math.cos(TAU * i / 40), 0.172 * math.sin(TAU * i / 40), 0.64) for i in range(40)], 1.0,
          rect_sec(0.05, 0.025, 0.3), closed=True, up=(0, 0, 1), mat=M['iron'])
    torus('ring', 0.05, 0.011, (0.0, -0.205, 0.6), (math.radians(90), 0, 0), M['iron'])
    cork_and_wax(M, 0.70, 0.13, 0.16, wax('wax', (0.10, 0.06, 0.05)), 5, 4)
    return dict(el=16, rz=0.0)


def leaf(name, ang, z0, L, W, R, tilt, mat_, curl=0.0):
    """Leaf wrapped onto a cylinder of radius R, centred at angle ang, starting at z0, length L."""
    bm = bmesh.new()
    nu, nv = 9, 18
    grid = []
    for j in range(nv + 1):
        t = j / nv
        w = W * math.sin(math.pi * min(1, t * 1.02)) ** 0.75 * (1 - 0.25 * t)
        row = []
        for i in range(nu + 1):
            u = (i / nu - 0.5) * 2 * w
            vein = -0.006 * (1 - abs(i / nu - 0.5) * 2)
            th = ang + u / R + tilt * t
            rr = R + vein + curl * t * t
            row.append(bm.verts.new((rr * math.cos(th), rr * math.sin(th), z0 + L * t)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    o = mesh_obj(name, bm, mat_)
    solidify(o, 0.008, 0.0)
    subsurf(o, 1)
    return o


def pot_hunter(M):
    prof = [(0, 0.02), (0.1, 0.0), (0.17, 0.03), (0.2, 0.1), (0.205, 0.55), (0.19, 0.68), (0.13, 0.76), (0.1, 0.8),
            (0.095, 0.9), (0.105, 0.94), (0.13, 0.955), (0.132, 0.98), (0.11, 0.99), (0.1, 0.99)]
    liq = liquid('lq', (0.08, 0.40, 0.03), (0.35, 1.0, 0.15), 2.4)
    flask(M, prof, 0.66, liq)
    lm = mat('leaf', (0.12, 0.32, 0.06), rough=0.45, var=(9, (0.30, 0.42, 0.08), 0.7), sss=0.2, coat=0.3, coat_rough=0.2,
             bump=(40, 0.15), ao=(0.03, 0.5))
    lm2 = mat('leaf2', (0.22, 0.36, 0.07), rough=0.5, var=(9, (0.45, 0.40, 0.12), 0.6), sss=0.2, bump=(40, 0.15), ao=(0.03, 0.5))
    for k, (a, z0, L, W, tilt, m) in enumerate([(-100, 0.0, 0.52, 0.11, 0.5, lm), (-30, 0.02, 0.48, 0.10, -0.4, lm2),
                                                 (60, 0.0, 0.55, 0.11, 0.4, lm), (150, 0.03, 0.5, 0.1, -0.3, lm2),
                                                 (-150, 0.05, 0.42, 0.09, 0.2, lm2), (200, 0.0, 0.5, 0.1, 0.3, lm)]):
        leaf('leaf', math.radians(a), z0 - 0.02, L, W, 0.215 + 0.004 * k, tilt, m, curl=0.05)
    for z in (0.12, 0.33):
        for i in range(2):
            torus('twine', 0.228, 0.01, (0, 0, z + i * 0.02), (0.05 * (i - 0.5), 0.0, 0), M['twine'], n=48, m=8)
    cork_and_wax(M, 0.86, 0.085, 0.15, wax('wax', (0.10, 0.22, 0.05)), 3, 7)
    twine(M, 0.8, 0.105, 2)
    # a feather-tipped tag: small berries for a touch of colour
    bm_ = mat('berry', (0.45, 0.03, 0.05), rough=0.15, coat=1.0, sss=0.2)
    for p in ((-0.06, -0.245, 0.36), (-0.02, -0.255, 0.34), (-0.045, -0.25, 0.30)):
        uvsphere('berry', 0.028, p, mat=bm_)
    return dict(el=12, rz=0.0)


def pot_wisdom(M):
    prof = [(0, 0.0), (0.2, 0.0), (0.25, 0.04), (0.27, 0.12), (0.30, 0.62), (0.31, 0.70), (0.22, 0.86), (0.12, 0.93),
            (0.1, 0.96), (0.1, 1.04), (0.13, 1.06), (0.13, 1.09), (0.1, 1.09)]
    liq = liquid('lq', (0.03, 0.10, 0.65), (0.25, 0.55, 1.0), 2.8)
    flask(M, prof, 0.72, liq, seg=6, faceted=True, thick=0.03)
    # silver filigree: collar + shoulder rim + base rim
    for z, r, h in ((0.99, 0.115, 0.07), (0.05, 0.262, 0.05)):
        o = lathe('collar', [(r - 0.01, z - h / 2), (r + 0.012, z - h / 2), (r + 0.02, z), (r + 0.012, z + h / 2), (r - 0.01, z + h / 2)], 6, M['silver'], smooth=False)
        bevel(o, 0.006, 2)
    for k in range(6):  # silver corner straps
        a = TAU * k / 6
        pts = [(interp_r(prof, z) * 1.01 * math.cos(a), interp_r(prof, z) * 1.01 * math.sin(a), z) for z in [0.66 + 0.24 * i / 7 for i in range(8)]]
        sweep('fil', pts, 0.012, circ_sec(6), mat=M['silver'])
    # crystal stopper
    cm = gem('crys', (0.35, 0.6, 1.0), 1.5)
    st = lathe('stopper', [(0, 1.05), (0.06, 1.05), (0.09, 1.12), (0.12, 1.2), (0.07, 1.33), (0, 1.40)], 6, cm, smooth=False, phase=0.5)
    bevel(st, 0.004, 1)
    # floating rune sparkles inside the liquid
    return dict(el=12, rz=12)


def wing(name, side, mat_):
    """Small swept-back metal wing made of 4 feathers. side = +1/-1."""
    objs = []
    for i in range(4):
        L = 0.30 - 0.05 * i
        ang = math.radians(25 + 17 * i)
        pts, rads = [], []
        for k in range(12):
            t = k / 11
            x = side * (0.02 + t * L * math.cos(ang))
            z = t * L * math.sin(ang) + 0.06 * math.sin(math.pi * t) - 0.04 * i
            pts.append((x, 0.0, z))
            w = 0.035 * (math.sin(math.pi * min(1, 0.15 + t)) ** 0.6) * (1 - 0.6 * t) + 0.004
            rads.append((0.009, w))
        o = sweep(name, pts, rads, rect_sec(2, 2, 0.45), up=(0, 1, 0), mat=mat_)
        objs.append(o)
    return join(objs, name)


def pot_swift(M):
    prof = [(0, 0.03), (0.06, 0.0), (0.13, 0.04), (0.17, 0.14), (0.18, 0.28), (0.16, 0.48), (0.12, 0.64), (0.085, 0.74),
            (0.075, 0.86), (0.085, 0.89), (0.1, 0.9), (0.1, 0.93), (0.08, 0.93)]
    liq = liquid('lq', (0.80, 0.50, 0.02), (1.0, 0.82, 0.25), 2.6)
    flask(M, prof, 0.56, liq)
    # gold base cage + neck collar
    for z, r in ((0.06, 0.15), (0.7, 0.105)):
        sweep('gring', [(r * math.cos(TAU * i / 40), r * math.sin(TAU * i / 40), z) for i in range(40)], 1.0,
              rect_sec(0.045, 0.02, 0.35), closed=True, up=(0, 0, 1), mat=M['gold'])
    for k in range(4):
        a = TAU * k / 4 + TAU / 8
        pts = [((interp_r(prof, z) + 0.008) * math.cos(a), (interp_r(prof, z) + 0.008) * math.sin(a), z) for z in [0.06 + 0.64 * i / 14 for i in range(15)]]
        sweep('gstrap', pts, 0.01, circ_sec(6), mat=M['gold'])
    for s in (1, -1):
        w = wing('wing', s, M['gold'])
        w.location = (s * 0.1, 0, 0.66)
        w.rotation_euler = (0, 0, s * math.radians(-8))
    cap = lathe('cap', [(0, 0.86), (0.095, 0.86), (0.1, 0.95), (0.11, 0.98), (0.09, 1.02), (0.05, 1.05), (0.03, 1.1), (0, 1.13)], 32, M['gold'])
    subsurf(cap, 1)
    uvsphere('capgem', 0.035, (0, 0, 1.13), mat=gem('cg', (1.0, 0.75, 0.15), 2.0))
    return dict(el=12, rz=0.0)


def pot_mana(M):
    """마나 물약: a round moonstone flask, violet, held by a golden crescent (the wisdom potion is the blue six-sided one)"""
    prof = [(0, 0.03), (0.16, 0.0), (0.30, 0.05), (0.39, 0.16), (0.42, 0.30), (0.39, 0.45), (0.29, 0.58), (0.17, 0.67), (0.11, 0.74),
            (0.095, 0.82), (0.095, 0.92), (0.125, 0.94), (0.13, 0.97), (0.1, 0.98)]
    liq = liquid('lq', (0.16, 0.02, 0.60), (0.46, 0.18, 1.0), 2.6)
    flask(M, prof, 0.56, liq)
    # a golden crescent lying round the belly, its horns up either side of the neck
    pts, rads = [], []
    for i in range(41):
        t = i / 40
        a = math.radians(-90 + (t - 0.5) * 2 * 128)
        pts.append((0.455 * math.cos(a), -0.02, 0.31 + 0.455 * math.sin(a)))
        rads.append((0.05, 0.014 + 0.075 * math.sin(math.pi * t) ** 0.8))
    sweep('moon', pts, rads, rect_sec(2, 2, 0.4), up=(0, 1, 0), mat=M['gold'])
    # collar with one star stone
    sweep('collar', [(0.118 * math.cos(TAU * i / 40), 0.118 * math.sin(TAU * i / 40), 0.78) for i in range(40)], 1.0,
          rect_sec(0.06, 0.024, 0.35), closed=True, up=(0, 0, 1), mat=M['gold'])
    g = gem('star', (0.75, 0.55, 1.0), 2.2)
    uvsphere('stone', 0.05, (0, -0.095, 0.79), mat=g)
    # crystal stopper, a tall violet drop
    st = lathe('stopper', [(0, 0.95), (0.075, 0.95), (0.10, 1.01), (0.13, 1.09), (0.09, 1.2), (0.035, 1.31), (0, 1.36)], 8, g, smooth=False, phase=0.2)
    bevel(st, 0.004, 1)
    return dict(el=12, rz=0.0)


# ------------------------------------------------------------------ scrolls
SIGIL_COL = {'sword': (150, 22, 18), 'shield': (28, 62, 160), 'home': (40, 96, 36), 'tele': (104, 36, 150), 'eye': (22, 92, 112),
             'chain': (112, 30, 96), 'sun': (178, 118, 12), 'holy': (30, 84, 150), 'mark': (158, 26, 22)}


def _sig_home(d, cx, cy):   # the village you return to: a cottage with a pitched roof, chimney, door and window
    d.polygon([(cx - 230, cy - 20), (cx, cy - 230), (cx + 230, cy - 20), (cx + 190, cy - 20), (cx, cy - 175), (cx - 190, cy - 20)], fill=255)
    d.rectangle([cx + 95, cy - 200, cx + 140, cy - 110], fill=255)
    d.rectangle([cx - 165, cy - 20, cx + 165, cy + 200], fill=255)
    d.rectangle([cx - 135, cy + 5, cx + 135, cy + 175], fill=0)
    d.rectangle([cx - 45, cy + 40, cx + 45, cy + 200], fill=255)
    d.rectangle([cx - 115, cy + 35, cx - 65, cy + 85], fill=255)
    d.rectangle([cx + 65, cy + 35, cx + 115, cy + 85], fill=255)
    d.rectangle([cx - 260, cy + 200, cx + 260, cy + 226], fill=255)


def _sig_tele(d, cx, cy):   # random teleport: a vortex spiral with sparks flung out of it
    pts = []
    for k in range(260):
        t = k / 259 * 3.2 * TAU
        r = 18 + 230 * (k / 259)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t) * 0.92))
    for a, b in zip(pts[:-1], pts[1:]):
        w = int(14 + 26 * pts.index(a) / len(pts))
        d.line([a, b], fill=255, width=w)
    for k, (a, r) in enumerate(((0.6, 255), (2.3, 265), (4.1, 250), (5.4, 270))):
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.polygon([(x, y - 34), (x + 10, y - 10), (x + 34, y), (x + 10, y + 10), (x, y + 34), (x - 10, y + 10), (x - 34, y), (x - 10, y - 10)], fill=255)


def _sig_eye(d, cx, cy):   # identify: an all-seeing eye, rays above it
    W2, H2 = 250, 140
    top = [(cx + W2 * math.cos(t), cy - H2 * math.sin(t)) for t in [k / 30 * math.pi for k in range(31)]]
    bot = [(cx + W2 * math.cos(t), cy + H2 * math.sin(t)) for t in [math.pi - k / 30 * math.pi for k in range(31)]]
    d.polygon(top + bot, fill=255)
    top2 = [(cx + (W2 - 34) * math.cos(t), cy - (H2 - 30) * math.sin(t)) for t in [k / 30 * math.pi for k in range(31)]]
    bot2 = [(cx + (W2 - 34) * math.cos(t), cy + (H2 - 30) * math.sin(t)) for t in [math.pi - k / 30 * math.pi for k in range(31)]]
    d.polygon(top2 + bot2, fill=0)
    d.ellipse([cx - 95, cy - 95, cx + 95, cy + 95], fill=255)
    d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=0)
    d.ellipse([cx + 8, cy - 40, cx + 34, cy - 14], fill=255)
    for a in (-60, -30, 0, 30, 60):
        t = math.radians(a - 90)
        d.line([(cx + 190 * math.cos(t), cy - 30 + 190 * math.sin(t)), (cx + 245 * math.cos(t), cy - 30 + 245 * math.sin(t))], fill=255, width=22)


def _sig_chain(d, cx, cy):   # remove curse: a chain snapped in the middle, the two open links pulled apart, a burst of light where it broke
    def link(x, y, open_ang=None):
        R_, r_ = 92, 52
        pts = [(x + R_ * math.cos(t), y + r_ * math.sin(t)) for t in [k / 48 * TAU for k in range(49)]]
        for a, b in zip(pts[:-1], pts[1:]):
            if open_ang is not None:
                m = math.atan2((a[1] + b[1]) / 2 - y, ((a[0] + b[0]) / 2 - x) / 1.8)
                if abs((m - open_ang + math.pi) % TAU - math.pi) < 0.55:
                    continue
            d.line([a, b], fill=255, width=30)
    link(cx - 300 + 92, cy + 0, None)
    link(cx - 118, cy, 0.0)            # open toward the break
    link(cx + 118, cy, math.pi)
    link(cx + 300 - 92, cy, None)
    for a in range(0, 360, 40):        # the burst where it snapped
        t = math.radians(a + 20)
        d.line([(cx + 26 * math.cos(t), cy + 26 * math.sin(t) * 1.4), (cx + 62 * math.cos(t), cy + 62 * math.sin(t) * 1.6)], fill=255, width=12)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=255)


def _sig_sun(d, cx, cy):   # blessing: a radiant sun, long and short rays
    for k in range(16):
        t = k / 16 * TAU
        L = 260 if k % 2 == 0 else 200
        p0 = (cx + L * math.cos(t), cy + L * math.sin(t))
        a, b = t + 0.12, t - 0.12
        d.polygon([p0, (cx + 120 * math.cos(a), cy + 120 * math.sin(a)), (cx + 120 * math.cos(b), cy + 120 * math.sin(b))], fill=255)
    d.ellipse([cx - 125, cy - 125, cx + 125, cy + 125], fill=255)
    d.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], fill=0)
    d.ellipse([cx - 62, cy - 62, cx + 62, cy + 62], fill=255)


def _sig_holy(d, cx, cy):   # holy armour: a small cuirass held between two spread angel wings, a star of light on its chest, a halo above
    for sg in (-1, 1):
        for k in range(5):
            a = math.radians(-28 + k * 22)                      # from up-and-out to down-and-out
            L = 230 - k * 26; w = 34 - k * 3
            bx, by = cx + sg * 70, cy - 40 + k * 22
            ux, uy = sg * math.cos(a), math.sin(a)
            nx, ny = -uy, ux
            d.polygon([(bx + nx * w, by + ny * w), (bx + ux * L * 0.85 + nx * w * 0.8, by + uy * L * 0.85 + ny * w * 0.8), (bx + ux * L, by + uy * L),
                       (bx + ux * L * 0.85 - nx * w * 0.6, by + uy * L * 0.85 - ny * w * 0.6), (bx - nx * w * 0.6, by - ny * w * 0.6)], fill=255)
    d.polygon([(cx - 95, cy - 120), (cx - 35, cy - 135), (cx, cy - 105), (cx + 35, cy - 135), (cx + 95, cy - 120), (cx + 85, cy + 60), (cx + 55, cy + 160),
               (cx - 55, cy + 160), (cx - 85, cy + 60)], fill=0)
    d.polygon([(cx - 80, cy - 105), (cx - 32, cy - 118), (cx, cy - 90), (cx + 32, cy - 118), (cx + 80, cy - 105), (cx + 70, cy + 55), (cx + 45, cy + 145),
               (cx - 45, cy + 145), (cx - 70, cy + 55)], fill=255)
    d.polygon([(cx, cy - 60), (cx + 14, cy - 10), (cx + 50, cy), (cx + 14, cy + 10), (cx, cy + 60), (cx - 14, cy + 10), (cx - 50, cy), (cx - 14, cy - 10)], fill=0)
    d.ellipse([cx - 80, cy - 225, cx + 80, cy - 180], outline=255, width=18)




def _sig_mark(d, cx, cy):   # blessed teleport: a place marked on the map - a compass rose inside a ring of dashes, a pin mark at its heart
    for k in range(20):
        t = k / 20 * TAU
        d.arc([cx - 238, cy - 238, cx + 238, cy + 238], math.degrees(t), math.degrees(t) + 10, fill=255, width=20)
    for k in range(8):
        t = k / 8 * TAU - TAU / 4
        L = 262 if k % 2 == 0 else 150
        P = lambda a, r: (cx + r * math.cos(a), cy + r * math.sin(a))
        d.polygon([P(t, L), P(t + 0.42, 70), (cx, cy)], fill=255)
        d.polygon([P(t, L - 22), P(t - 0.42, 70), (cx, cy)], outline=255, width=9)
    d.ellipse([cx - 66, cy - 66, cx + 66, cy + 66], fill=0)
    d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], outline=255, width=14)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=255)


SIGILS = {'home': _sig_home, 'tele': _sig_tele, 'eye': _sig_eye, 'chain': _sig_chain, 'sun': _sig_sun, 'holy': _sig_holy, 'mark': _sig_mark}


def parchment_tex(path, sigil):
    """Aged parchment with torn alpha edges, faux script and a painted sigil (sword: crossed red blades, shield: blue shield)."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.ndimage import gaussian_filter
    Wt, Ht = 512, 640
    rs = np.random.RandomState({'sword': 4, 'shield': 5}.get(sigil, 6 + sum(map(ord, sigil)) % 50))
    nz = lambda s: (lambda a: (a - a.mean()) / (a.std() + 1e-6))(gaussian_filter(rs.rand(Ht, Wt), s))
    y, x = np.mgrid[0:Ht, 0:Wt].astype(np.float32)
    u, v = x / Wt, y / Ht
    base = np.array([214, 190, 140], np.float32)
    img = base * (1 + 0.07 * nz(30)[..., None] + 0.04 * nz(6)[..., None] + 0.03 * nz(1)[..., None])
    for _ in range(5):  # stains
        cx, cy, r = rs.rand() * Wt, rs.rand() * Ht, 30 + rs.rand() * 70
        d = np.hypot(x - cx, y - cy) / r
        ring = np.exp(-((d - 1) / 0.12) ** 2) * 0.12 + np.clip(1 - d, 0, 1) * 0.06
        img *= (1 - ring)[..., None]
    edge = np.minimum.reduce([u, v, 1 - u, 1 - v]) + 0.02 * nz(8)
    burn = np.clip(1 - edge / 0.12, 0, 1) ** 1.5
    img = img * (1 - burn[..., None] * 0.55) + np.array([70, 40, 15], np.float32) * burn[..., None] * 0.35
    alpha = np.clip((edge - 0.012) * 400, 0, 1)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB')
    ink = Image.new('L', (Wt * 2, Ht * 2), 0)
    dr = ImageDraw.Draw(ink)
    for row in list(range(0, 5)) + list(range(13, 17)):
        yy = 2 * (70 + row * 30)
        xx = 2 * 70 + rs.randint(0, 40)
        while xx < 2 * (Wt - 70 - rs.randint(0, 60)):
            wlen = rs.randint(18, 70)
            pts = [(xx + k * 6, yy + 5 * math.sin(k * 1.3 + rs.rand())) for k in range(wlen // 6)]
            if len(pts) > 1:
                dr.line(pts, fill=150, width=5)
            xx += wlen + rs.randint(14, 28)
    ink = ink.resize((Wt, Ht), Image.LANCZOS)
    im = Image.composite(Image.new('RGB', (Wt, Ht), (60, 35, 15)), im, ink)
    # sigil
    col = SIGIL_COL.get(sigil, (28, 62, 160))
    sg = Image.new('L', (Wt * 2, Ht * 2), 0)
    d2 = ImageDraw.Draw(sg)
    cx, cy, R = Wt, int(Ht * 0.95), 300
    d2.ellipse([cx - R, cy - R, cx + R, cy + R], outline=255, width=26)
    if sigil == 'sword':
        for sgn in (-1, 1):
            a = math.radians(45 * sgn)
            ca, sa = math.sin(a), -math.cos(a)  # blade direction (towards the top)
            L, w = 520, 74
            P = lambda t, s_: (cx + ca * t + (-sa) * s_, cy + sa * t + ca * s_)
            d2.polygon([P(-L * 0.45, -w / 2), P(L * 0.42, -w / 2), P(L * 0.55, 0), P(L * 0.42, w / 2), P(-L * 0.45, w / 2)], fill=255)
            d2.polygon([P(-L * 0.46, -120), P(-L * 0.39, -120), P(-L * 0.39, 120), P(-L * 0.46, 120)], fill=255)
            d2.polygon([P(-L * 0.62, -24), P(-L * 0.45, -24), P(-L * 0.45, 24), P(-L * 0.62, 24)], fill=255)
            px, py = P(-L * 0.66, 0)
            d2.ellipse([px - 34, py - 34, px + 34, py + 34], fill=255)
    elif sigil in SIGILS:
        SIGILS[sigil](d2, cx, cy)
    else:
        top, bot, hw = cy - 230, cy + 250, 190
        pts = [(cx - hw, top), (cx + hw, top)]
        for k in range(21):
            t = k / 20
            pts.append((cx + hw * (1 - t) ** 0.9 if t < 1 else cx, top + 200 + (bot - top - 200) * math.sin(t * math.pi / 2)))
        for k in range(20, -1, -1):
            t = k / 20
            pts.append((cx - hw * (1 - t) ** 0.9, top + 200 + (bot - top - 200) * math.sin(t * math.pi / 2)))
        d2.polygon(pts, fill=255)
        inner = [(cx + (px - cx) * 0.72, top + 40 + (py - top) * 0.78) for px, py in pts]
        d2.polygon(inner, fill=0)
        d2.rectangle([cx - 22, top + 70, cx + 22, bot - 90], fill=255)
        d2.rectangle([cx - 110, top + 160, cx + 110, top + 204], fill=255)
    sg = sg.resize((Wt, Ht), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
    sga = np.asarray(sg).astype(np.float32) / 255 * (0.85 + 0.15 * np.clip(nz(2), -1, 1))
    cimg = np.asarray(im).astype(np.float32)
    cimg = cimg * (1 - sga[..., None]) + np.array(col, np.float32) * (0.8 + 0.2 * nz(4)[..., None]) * sga[..., None]
    out = np.dstack([np.clip(cimg, 0, 255), alpha * 255]).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(path)


def scroll(M, sigil, wax_col, ribbon_col):
    tex = os.path.join(bpy.app.tempdir or '/tmp', f'parch_{sigil}.png')
    parchment_tex(tex, sigil)
    m = bpy.data.materials.new('parch')
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    it = nt.nodes.new('ShaderNodeTexImage')
    it.image = bpy.data.images.load(tex)
    it.extension = 'CLIP'
    nt.links.new(it.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(it.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.8
    nz = _n(nt, 'ShaderNodeTexNoise', Scale=60.0, Detail=8.0)
    bp = _n(nt, 'ShaderNodeBump', Strength=0.25, Distance=0.02)
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # sheet: 0.8 x 1.0, curling backwards at top and bottom
    Wd, Hd = 0.8, 1.0
    nu, nv = 24, 60
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    grid = []
    for j in range(nv + 1):
        s_ = j / nv
        z = (s_ - 0.5) * Hd
        row = []
        for i in range(nu + 1):
            u = i / nu
            x = (u - 0.5) * Wd
            yy = 0.012 * math.sin(u * 7 + 1) + 0.03 * (u - 0.5) ** 2
            zz = z
            for s0, R_, sgn in ((0.86, 0.055, 1), (0.1, 0.04, -1)):
                over = (s_ - s0) * Hd if sgn > 0 else (s0 - s_) * Hd
                if over > 0:
                    th = over / R_
                    yy += R_ * (1 - math.cos(th))
                    zz = (s0 - 0.5) * Hd + sgn * R_ * math.sin(th)
            row.append(bm.verts.new((x, yy, zz)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uvl].uv = ((i + di) / nu, (j + dj) / nv)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    sh = mesh_obj('sheet', bm, m)
    solidify(sh, 0.006, 0.0)
    # wax seal + ribbon tails at the bottom
    wm = wax('seal', wax_col)
    rnd = random.Random(5)
    ph = [rnd.random() * TAU for _ in range(3)]
    wob = lambda a, z: 1 + 0.07 * math.sin(5 * a + ph[0]) + 0.05 * math.sin(9 * a + ph[1]) + 0.04 * math.sin(3 * a + ph[2])
    rm = mat('ribbon', ribbon_col, rough=0.4, sheen=0.5, var=(30, tuple(c * 0.5 for c in ribbon_col), 0.6), ao=(0.03, 0.5))
    sp = Vector((0.18, -0.02, -0.33))
    for dx, ang in ((-0.03, -0.25), (0.04, 0.3)):
        pts = [sp + Vector((dx * 0.3, -0.005, 0)), sp + Vector((dx + ang * 0.1, -0.03, -0.14)), sp + Vector((dx * 1.5 + ang * 0.25, -0.035, -0.28))]
        sweep('tail', pts, [(1, 1), (1, 1), (1, 0.8)], rect_sec(0.008, 0.07, 0.3), up=(0, -1, 0), mat=rm)
    seal = lathe('seal', [(0, 0.0), (0.11, 0.0), (0.125, 0.015), (0.12, 0.03), (0.095, 0.04), (0.085, 0.035), (0.0, 0.032)], 48, wm, wob=wob)
    subsurf(seal, 2)
    seal.location = sp + Vector((0, -0.03, 0))
    seal.rotation_euler = (math.radians(90), 0, 0)
    ring = torus('sealring', 0.07, 0.008, sp + Vector((0, -0.068, 0)), (math.radians(90), 0, 0), wm)
    root_all((math.radians(4), math.radians(6), math.radians(-14)))
    return dict(el=8, frame_rot=False)


def scroll_wpn(M):
    return scroll(M, 'sword', (0.42, 0.02, 0.025), (0.5, 0.03, 0.03))


def scroll_arm(M):
    return scroll(M, 'shield', (0.05, 0.1, 0.4), (0.06, 0.12, 0.42))


def scroll_home(M): return scroll(M, 'home', (0.05, 0.22, 0.06), (0.07, 0.25, 0.08))
def scroll_tele(M): return scroll(M, 'tele', (0.2, 0.04, 0.3), (0.24, 0.06, 0.34))
def scroll_ident(M): return scroll(M, 'eye', (0.03, 0.16, 0.2), (0.04, 0.2, 0.24))
def scroll_uncurse(M): return scroll(M, 'chain', (0.22, 0.04, 0.18), (0.26, 0.05, 0.2))
def scroll_bless(M): return scroll(M, 'sun', (0.45, 0.28, 0.02), (0.5, 0.32, 0.04))
def scroll_mark(M): return scroll(M, 'mark', (0.42, 0.03, 0.02), (0.62, 0.42, 0.08))
def scroll_holy(M): return scroll(M, 'holy', (0.04, 0.12, 0.32), (0.85, 0.85, 0.88))


def book(M, cover, metal, emblem, gem_col):
    """Closed leather tome (front cover faces the camera, -Y), metal corners, clasp strap, raised class emblem and a glowing gem."""
    lc = mat('bcover', cover, rough=0.55, var=(9, tuple(c * 0.45 for c in cover), 0.9), scratch=(5, 0.25), bump=(70, 0.2), ao=(0.06, 0.65), coat=0.15, coat_rough=0.4)
    mt = M[metal]
    pg = mat('pages', (0.82, 0.72, 0.52), rough=0.8, grain=(60, (0.55, 0.45, 0.3), 'Y'), ao=(0.04, 0.6))
    W_, H_, T_ = 0.74, 0.96, 0.3
    front = box('front', (W_, 0.045, H_), (0, -T_ / 2, 0), lc, bev=0.012)
    backc = box('back', (W_, 0.045, H_), (0, T_ / 2, 0), lc, bev=0.012)
    pages = box('pages', (W_ - 0.05, T_ - 0.04, H_ - 0.05), (0.02, 0, 0), pg, bev=0.006)
    spine = box('spine', (0.07, T_ + 0.04, H_ + 0.005), (-W_ / 2 - 0.005, 0, 0), lc, bev=0.03)
    for z in (-0.3, -0.1, 0.1, 0.3):  # spine ribs
        box('rib', (0.085, T_ + 0.05, 0.035), (-W_ / 2 - 0.006, 0, z), lc, bev=0.012)
    y0 = -T_ / 2 - 0.026
    # raised border frame on the front cover
    for (sx, sz, x, z) in ((W_ - 0.12, 0.022, 0.02, H_ / 2 - 0.09), (W_ - 0.12, 0.022, 0.02, -H_ / 2 + 0.09), (0.022, H_ - 0.18, -W_ / 2 + 0.09, 0), (0.022, H_ - 0.18, W_ / 2 - 0.05, 0)):
        box('frame', (sx, 0.012, sz), (x, y0, z), mt, bev=0.004)
    # metal corner caps
    for sx in (-1, 1):
        for sz in (-1, 1):
            cx, cz = sx * (W_ / 2 - 0.05), sz * (H_ / 2 - 0.05)
            box('corner', (0.13, 0.02, 0.025), (cx - sx * 0.015, y0 - 0.002, cz), mt, bev=0.006)
            box('corner', (0.025, 0.02, 0.13), (cx, y0 - 0.002, cz - sz * 0.015), mt, bev=0.006)
            rivet('rv', (cx, y0 - 0.014, cz), (0, -1, 0), 0.016, mt)
    # clasp strap over the right edge
    sl = mat('bstrap', (0.05, 0.03, 0.02), rough=0.65, bump=(60, 0.15), ao=(0.05, 0.5))
    box('strap', (0.12, T_ + 0.07, 0.11), (W_ / 2 + 0.02, 0, 0), sl, bev=0.015)
    box('strapf', (0.2, 0.015, 0.11), (W_ / 2 - 0.06, y0 - 0.006, 0), sl, bev=0.005)
    box('buckle', (0.1, 0.03, 0.15), (W_ / 2 - 0.1, y0 - 0.016, 0), mt, bev=0.01)
    box('buckleh', (0.05, 0.035, 0.08), (W_ / 2 - 0.1, y0 - 0.018, 0), lc, bev=0.006)
    yE = y0 - 0.02
    cz = 0.06
    if emblem == 'sword':
        box('blade', (0.07, 0.025, 0.5), (-0.03, yE, cz + 0.02), mt, bev=0.012)
        box('tip', (0.05, 0.025, 0.05), (-0.03, yE, cz + 0.29), mt, bev=0.02, rot=(0, math.radians(45), 0))
        box('guard', (0.3, 0.03, 0.05), (-0.03, yE - 0.004, cz - 0.2), mt, bev=0.012)
        box('grip', (0.045, 0.03, 0.13), (-0.03, yE, cz - 0.29), M['dleather'], bev=0.01)
        uvsphere('pommel', 0.04, (-0.03, yE, cz - 0.37), mat=mt)
        torus('wreath', 0.24, 0.016, (-0.03, yE + 0.004, cz - 0.02), (math.radians(90), 0, 0), mt)
    elif emblem == 'bow':
        pts = [Vector((-0.12 + 0.16 * math.cos(math.radians(a)), yE, cz + 0.32 * math.sin(math.radians(a)))) for a in range(-80, 81, 10)]
        sweep('bowarc', pts, 0.022, mat=mt)
        sweep('string', [Vector((-0.12 + 0.16 * math.cos(math.radians(-80)), yE, cz + 0.32 * math.sin(math.radians(-80)))), Vector((-0.12 + 0.16 * math.cos(math.radians(80)), yE, cz + 0.32 * math.sin(math.radians(80))))], 0.006, mat=M['twine'])
        box('shaft', (0.42, 0.02, 0.022), (-0.04, yE - 0.006, cz), mt, bev=0.006)
        box('head', (0.07, 0.022, 0.07), (0.17, yE - 0.006, cz), mt, bev=0.01, rot=(0, math.radians(45), 0))
        for dz in (-0.03, 0.03):
            box('fl', (0.09, 0.016, 0.03), (-0.21, yE - 0.006, cz + dz), M['leather2'], bev=0.006, rot=(0, math.radians(-25 if dz > 0 else 25), 0))
        for k in range(3):
            box('leaf', (0.09, 0.015, 0.035), (-0.03 + 0.08 * (k - 1), yE, cz - 0.32), mt, bev=0.01, rot=(0, math.radians(30 * (k - 1)), 0))
    else:  # star rune
        bm = bmesh.new()
        n = 8
        vs = []
        for k in range(2 * n):
            r = 0.26 if k % 2 == 0 else 0.1
            a = math.pi / 2 + math.pi * k / n
            vs.append(bm.verts.new((-0.03 + r * math.cos(a), 0, cz + r * math.sin(a))))
        f = bm.faces.new(vs)
        ext = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
            v.co.y -= 0.02
        star = mesh_obj('star', bm, mt, smooth=False)
        star.location = (0, yE + 0.01, 0)
        torus('ring1', 0.3, 0.014, (-0.03, yE + 0.004, cz), (math.radians(90), 0, 0), mt)
        torus('ring2', 0.34, 0.008, (-0.03, yE + 0.006, cz), (math.radians(90), 0, 0), mt)
    g = gem('bgem', gem_col, 1.2)
    uvsphere('gem', 0.065, (-0.03, yE - 0.03, cz if emblem != 'sword' else cz + 0.0), scale=(1, 0.6, 1), mat=g)
    root_all((math.radians(4), math.radians(-24), math.radians(-18)))
    return dict(el=10, frame_rot=False)


def book_knight(M):
    return book(M, (0.17, 0.018, 0.014), 'iron', 'sword', (0.9, 0.15, 0.1))


def book_archer(M):
    return book(M, (0.035, 0.09, 0.03), 'brass', 'bow', (0.25, 0.95, 0.3))


def book_mage(M):
    return book(M, (0.05, 0.03, 0.14), 'silver', 'star', (0.35, 0.6, 1.0))


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, path))
    return [o for o in bpy.data.objects if o not in before]


def glb_item(path, el=12, rz=0.0, val=1.5, sat=1.1, rot=None):
    """an uploaded model (.glb, Y up, standing upright) as the icon subject, textures as they are"""
    objs = import_glb(path)
    for o in objs:
        if o.type == 'MESH':   # the 2D pass darkens: lift the texture so the icon reads at 40 px
            for m in o.data.materials:
                nt = m.node_tree
                b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b and b.inputs['Base Color'].is_linked:
                    src = b.inputs['Base Color'].links[0].from_socket
                    hsv = nt.nodes.new('ShaderNodeHueSaturation')
                    hsv.inputs['Value'].default_value = val
                    hsv.inputs['Saturation'].default_value = sat
                    nt.links.new(src, hsv.inputs['Color'])
                    nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    root = empty('root')
    for o in objs:
        if o.parent is None:
            o.parent = root
    if rot:   # weapons normalised by add_weapon.py (head along +Z of the file): stood up and laid on the diagonal, like eq_sword
        root.rotation_euler = tuple(math.radians(v) for v in rot)
        return dict(el=el, rz=0, ry=0, frame_rot=False)
    return dict(el=el, rz=rz)


def wpn_knight(M):
    objs = import_glb('tools/autorig/weapons/sword_basic.glb')
    for o in objs:
        if o.type == 'MESH':
            # brighten the texture-driven blade a bit for small-size readability
            for m in o.data.materials:
                nt = m.node_tree
                b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if b and b.inputs['Base Color'].is_linked:
                    src = b.inputs['Base Color'].links[0].from_socket
                    hsv = nt.nodes.new('ShaderNodeHueSaturation')
                    hsv.inputs['Value'].default_value = 2.6
                    hsv.inputs['Saturation'].default_value = 1.2
                    nt.links.new(src, hsv.inputs['Color'])
                    nt.links.new(hsv.outputs['Color'], b.inputs['Base Color'])
    root = empty('root')
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.scale = (2.1, 1, 2.1)
    root.rotation_euler = (math.radians(90), math.radians(-45), 0)  # blade along Y -> lift into view plane, diagonal
    return dict(el=10, rz=0, ry=0, frame_rot=False)


def shield(M):
    objs = import_glb('tools/autorig/weapons/shield_wood_round.glb')
    root = empty('root')
    for o in objs:
        if o.parent is None:
            o.parent = root
    root.rotation_euler = (0, 0, math.radians(180 + 28))
    return dict(el=12, rz=0, frame_rot=False)


def helm(M):
    st = M['steel']
    dome = lathe('dome', [(0, 1.02), (0.12, 1.01), (0.26, 0.96), (0.37, 0.87), (0.45, 0.74), (0.485, 0.6), (0.49, 0.45), (0.49, 0.38)], 64, st)
    solidify(dome, 0.025, -1)
    subsurf(dome, 2)
    # crest ridge front->back
    rp = []
    for i in range(31):
        a = math.radians(-75 + 150 * i / 30)  # angle from top towards -Y/+Y
        # find point on dome surface along this meridian (y-z plane)
        best = None
        for k in range(200):
            z = 0.38 + 0.64 * k / 199
            r = None
            dp = [(0.49, 0.38), (0.49, 0.45), (0.485, 0.6), (0.45, 0.74), (0.37, 0.87), (0.26, 0.96), (0.12, 1.01), (0.0, 1.02)]
            for (r0, z0), (r1, z1) in zip(dp, dp[1:]):
                if min(z0, z1) <= z <= max(z0, z1) and z1 != z0:
                    r = r0 + (r1 - r0) * (z - z0) / (z1 - z0)
            if r is None:
                continue
            ang = math.atan2(r, z - 0.45)
            if best is None or abs(ang - abs(a)) < best[0]:
                best = (abs(ang - abs(a)), r, z)
        _, r, z = best
        rp.append((0, -r * math.copysign(1, a) - math.copysign(0.004, a) if a != 0 else 0, z + 0.004))
    sweep('crest', rp, (0.016, 0.03), circ_sec(10), up=(1, 0, 0), mat=M['dsteel'])
    # brow band with rivets
    R = 0.505
    band = [(R * math.cos(TAU * i / 72), R * math.sin(TAU * i / 72), 0.43) for i in range(72)]
    sweep('brow', band, 1.0, rect_sec(0.1, 0.02, 0.3), closed=True, up=(0, 0, 1), mat=M['brass'])
    for k in range(16):
        a = TAU * k / 16
        rivet('rv', (R * 1.025 * math.cos(a), R * 1.025 * math.sin(a), 0.43), (math.cos(a), math.sin(a), 0), 0.018, M['steel'])
    # nasal guard
    a0 = -math.pi / 2
    np_ = [(0, -(0.515 + 0.008 * (1 - t)), 0.47 - 0.33 * t) for t in [i / 8 for i in range(9)]]
    sweep('nasal', np_, [(0.045 - 0.012 * (i / 8), 0.012) for i in range(9)], rect_sec(2, 2, 0.35), up=(1, 0, 0), mat=st)
    # cheek guards
    for s in (-1, 1):
        bm = bmesh.new()
        nu, nv = 12, 10
        grid = []
        for j in range(nv + 1):
            v = j / nv
            row = []
            for i in range(nu + 1):
                u = i / nu
                a = math.radians(-90 + s * (22 + 60 * u))
                zt = 0.40 - 0.36 * v * (1 - 0.35 * u ** 2) - 0.08 * v * math.sin(math.pi * u)
                r = 0.5 - 0.06 * v
                row.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zt)))
            grid.append(row)
        for j in range(nv):
            for i in range(nu):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        cg = mesh_obj('cheek', bm, st)
        solidify(cg, 0.022, 0.0)
        subsurf(cg, 2)
        for u, v in ((0.25, 0.2), (0.75, 0.2), (0.5, 0.65)):
            a = math.radians(-90 + s * (22 + 60 * u))
            r = 0.5 - 0.06 * v + 0.012
            rivet('rv', (r * math.cos(a), r * math.sin(a), 0.40 - 0.36 * v * (1 - 0.35 * u * u) - 0.08 * v * math.sin(math.pi * u)), (math.cos(a), math.sin(a), 0), 0.016, M['brass'])
    # back neck guard (aventail of plates)
    for k in range(3):
        z = 0.36 - 0.07 * k
        r = 0.5 + 0.02 * k
        pts = [(r * math.cos(a), r * math.sin(a), z) for a in [math.radians(20 + 140 * i / 30) for i in range(31)]]
        sweep('lame', pts, 1.0, rect_sec(0.075, 0.016, 0.3), up=(0, 0, 1), mat=st)
    # red plume for colour
    pm = mat('plume', (0.5, 0.03, 0.03), rough=0.6, sheen=1.0, var=(20, (0.25, 0.01, 0.01), 0.8), ao=(0.05, 0.6))
    ppts = [(0, 0.12, 1.02), (0, 0.32, 1.1), (0, 0.55, 1.0), (0, 0.7, 0.8), (0, 0.76, 0.6)]
    sm = []
    for i in range(21):
        t = i / 20
        k = min(int(t * 4), 3)
        f = t * 4 - k
        sm.append(Vector(ppts[k]).lerp(Vector(ppts[k + 1]), f))
    plume = sweep('plume', sm, [(0.03 + 0.07 * math.sin(math.pi * min(1, i / 20 * 1.2)), 0.06 + 0.05 * math.sin(math.pi * i / 20)) for i in range(21)], circ_sec(12), up=(1, 0, 0), mat=pm)
    subsurf(plume, 1)
    mod(plume, 'DISPLACE', strength=0.02, texture=_tex_clouds())
    sock = lathe('sock', [(0, 0.0), (0.035, 0.0), (0.03, 0.08), (0, 0.09)], 16, M['brass'])
    sock.location = (0, 0.1, 0.99)
    sock.rotation_euler = (math.radians(-40), 0, 0)
    root = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            o.parent = root
    root.rotation_euler = (0, 0, math.radians(-35))
    return dict(el=14, frame_rot=False)


def _tex_clouds():
    t = bpy.data.textures.new('clouds', 'CLOUDS')
    t.noise_scale = 0.08
    return t



def root_all(rot):
    root = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            o.parent = root
    root.rotation_euler = rot
    return root


def bow(M):
    # self longbow in the XZ plane, belly facing -X
    pts, rads = [], []
    n = 61
    for i in range(n):
        t = (i / (n - 1)) * 2 - 1
        a = abs(t)
        pts.append((0.17 * (1 - a ** 2) - 0.03 * max(0.0, (a - 0.85) / 0.15) ** 2, 0, t * 1.1))
        w = 0.08 if a < 0.12 else 0.08 - 0.044 * ((a - 0.12) / 0.88) ** 0.8
        rads.append((w * 0.8, w * 1.15))
    bw = sweep('bow', pts, rads, circ_sec(12), up=(1, 0, 0), mat=mat('bowwood', (0.42, 0.18, 0.06), rough=0.4,
               grain=(3, (0.2, 0.07, 0.02), 'Z'), bump=(40, 0.1), ao=(0.04, 0.5), coat=0.5, coat_rough=0.2))
    subsurf(bw, 1)
    xg = lambda z: 0.17 * (1 - abs(z / 1.1) ** 2)
    sweep('grip', [(xg(z) + 0.002, 0, z) for z in [-0.13 + 0.26 * i / 10 for i in range(11)]], (0.075, 0.1), circ_sec(14), up=(1, 0, 0), mat=M['leather'])
    for i in range(10):
        z = -0.12 + 0.24 * i / 9
        torus('wrap', 1.0, 0.09, (xg(z) + 0.002, 0, z), (0, math.radians(14), 0), M['dleather'], scale=(0.078, 0.104, 0.078))
    gm = mat('gband', (0.15, 0.32, 0.08), rough=0.5, sheen=0.5)
    for s in (-1, 1):
        p, q = Vector(pts[0 if s < 0 else -1]), Vector(pts[1 if s < 0 else -2])
        d = (p - q).normalized()
        tip = lathe('tip', [(0, 0), (0.02, 0.0), (0.024, 0.03), (0.012, 0.08), (0, 0.09)], 16, M['bone'])
        tip.location = p - d * 0.02
        tip.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        z = s * 0.2
        for k in range(3):  # green twine wraps above/below the grip
            torus('band', 1.0, 0.1, (xg(z + s * 0.02 * k), 0, z + s * 0.02 * k), (0, math.radians(10 * s), 0), gm, scale=(0.048, 0.066, 0.048))
    sweep('string', [Vector(pts[2]), Vector(pts[-3])], 0.014, circ_sec(6), mat=mat('string', (0.9, 0.85, 0.7), rough=0.7))
    root_all((0, math.radians(-45), math.radians(-18)))
    return dict(el=10, frame_rot=False)


def staff(M):
    pts, rads = [], []
    for i in range(41):
        t = i / 40
        pts.append((0.015 * math.sin(t * 9), 0.015 * math.cos(t * 7), -1.1 + 1.85 * t))
        rads.append(0.075 - 0.015 * t + 0.005 * math.sin(t * 40))
    sw = mat('staffwood', (0.3, 0.15, 0.07), rough=0.5, grain=(7, (0.11, 0.05, 0.02), 'Z'), bump=(25, 0.25), ao=(0.05, 0.6), coat=0.2)
    sweep('shaft', pts, rads, circ_sec(10), mat=sw, twist=0.12)
    top = Vector(pts[-1])
    cc = top + Vector((0, 0, 0.3))
    for k in range(4):
        a = TAU * k / 4 + 0.4
        cp, cr = [], []
        for i in range(16):
            t = i / 15
            rr = 0.04 + 0.13 * math.sin(min(math.pi, -0.3 + 2.6 * t + 0.3)) ** 0.8
            spin = a + 0.5 * t
            cp.append((top.x + rr * math.cos(spin), top.y + rr * math.sin(spin), top.z - 0.05 + 0.36 * t))
            cr.append(0.045 * (1 - 0.8 * t) + 0.01)
        sweep('claw', cp, cr, circ_sec(8), mat=sw)
    cm = mat('crystal', (0.05, 0.45, 1.0), rough=0.05, trans=0.3, ior=1.8, emit=(0.1, 0.55, 1.0), estr=1.0, facing_emit=3.0)
    cr = lathe('crystal', [(0, -0.2), (0.15, -0.05), (0.16, 0.2), (0, 0.55)], 6, cm, smooth=False, phase=0.3)
    cr.location = cc + Vector((0, 0, -0.04))
    bevel(cr, 0.004, 1)
    for k, (dx, dz, sc_) in enumerate(((-0.17, 0.12, 0.45), (0.16, 0.2, 0.35))):
        sh = lathe('shard', [(0, -0.06), (0.03, 0.0), (0, 0.08)], 5, cm, smooth=False)
        sh.location = cc + Vector((dx, -0.03, dz))
        sh.rotation_euler = (0.3, dx * 2, 0)
    for z in (top.z - 0.07, top.z - 0.15):
        torus('collar', 0.08, 0.024, (pts[-4][0], pts[-4][1], z), mat=M['silver'], n=24)
    for i in range(8):
        torus('wrap', 0.078, 0.012, (pts[20][0], pts[20][1], pts[17][2] + 0.035 * i), (0.25, 0, 0), M['dleather'], n=20, m=6)
    ft = lathe('foot', [(0, -0.12), (0.03, -0.08), (0.038, 0.0), (0.0, 0.0)], 16, M['silver'])
    ft.location = pts[0]
    root = root_all((0, math.radians(45), 0))
    l = bpy.data.lights.new('glow', 'POINT')
    l.energy = 10
    l.color = (0.4, 0.8, 1.0)
    l.shadow_soft_size = 0.05
    lo = link(bpy.data.objects.new('glow', l))
    lo.parent = root
    lo.location = cc + Vector((0, -0.18, 0.05))
    return dict(el=10, frame_rot=False)


def ell_shell(name, prof, seg, mat_, front=1.15, fold=None):
    """Closed-around shell with elliptical sections. prof: (z, a, b). fold(z, phi) -> radial multiplier."""
    bm = bmesh.new()
    rings = []
    for z, a, b in prof:
        ring = []
        for i in range(seg):
            ph = TAU * i / seg
            f = fold(z, ph) if fold else 1.0
            x, y = a * f * math.cos(ph), b * f * math.sin(ph)
            if y < 0:
                y *= front
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    return mesh_obj(name, bm, mat_)


def ell_surf(prof, front=1.15):
    def surf(z, ph, off=0.0):
        for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
            if z0 <= z <= z1:
                t = (z - z0) / (z1 - z0)
                a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
                break
        else:
            _, a, b = prof[-1]
        x, y = a * math.cos(ph), b * math.sin(ph)
        if y < 0:
            y *= front
        n = Vector((x / a / a, y / b / b, 0)).normalized()
        return Vector((x, y, z)) + n * off, n
    return surf


TORSO = [(0.00, 0.34, 0.24), (0.12, 0.32, 0.22), (0.35, 0.35, 0.25), (0.6, 0.41, 0.28), (0.8, 0.44, 0.27), (0.92, 0.42, 0.22),
         (0.99, 0.30, 0.16), (1.02, 0.19, 0.13), (1.06, 0.185, 0.125)]


def armor(M, kind='plate'):
    plate = kind == 'plate'
    body = M['steel'] if plate else M['leather']
    trim = M['brass'] if plate else M['dleather']
    torso = ell_shell('torso', TORSO, 64, body)
    solidify(torso, 0.025, -1)
    subsurf(torso, 2)
    surf = ell_surf(TORSO)
    for z, w in ((1.03, 0.05), (0.03, 0.05)):
        sweep('trim', [surf(z, TAU * i / 64, 0.012)[0] for i in range(64)], 1.0, rect_sec(w, 0.03, 0.4), closed=True, up=(0, 0, 1), mat=trim)
    for k in range(14):
        p, n = surf(0.075, TAU * k / 14, 0.012)
        rivet('rv', p, n, 0.016, M['brass'])
    if plate:
        kp = [surf(z, -math.pi / 2, 0.006)[0] for z in [0.12 + 0.82 * i / 20 for i in range(21)]]
        sweep('keel', kp, [(0.012, 0.03 - 0.01 * abs(i - 12) / 12) for i in range(21)], circ_sec(10), up=(0, -1, 0), mat=M['steel'])
        for s in (-1, 1):
            vp = [surf(0.9 - 0.3 * t, -math.pi / 2 + s * (0.9 - 0.85 * t), 0.008)[0] for t in [i / 12 for i in range(13)]]
            sweep('vtrim', vp, 0.013, circ_sec(8), mat=M['gold'])
    else:
        # front lacing: eyelets + criss-cross cord, plus a darker green cloth undershirt V
        cord = mat('cord', (0.75, 0.62, 0.38), rough=0.8)
        rows = 7
        L, R = [], []
        for i in range(rows):
            z = 0.25 + 0.6 * i / (rows - 1)
            L.append(surf(z, -math.pi / 2 - 0.12, 0.01)[0])
            R.append(surf(z, -math.pi / 2 + 0.12, 0.01)[0])
            for p in (L[-1], R[-1]):
                rivet('eye', p, (0, -1, 0), 0.014, M['brass'])
        for i in range(rows - 1):
            sweep('lace', [L[i], R[i + 1]], 0.008, circ_sec(6), mat=cord)
            sweep('lace', [R[i], L[i + 1]], 0.008, circ_sec(6), mat=cord)
        # stitched panels: vertical seams
        for ph in (-2.1, -1.05, 1.05 - math.pi * 0, -0.5 - math.pi):
            sweep('seam', [surf(z, ph, 0.006)[0] for z in [0.08 + 0.85 * i / 12 for i in range(13)]], 0.007, circ_sec(6), mat=M['dleather'])
        for k in range(18):
            p, n = surf(0.5, -math.pi + math.pi * k / 17, 0.01)
            if abs(k - 8.5) > 1.5:
                rivet('stud', p, n, 0.014, M['brass'])
    # shoulders
    for s in (-1, 1):
        for k in range(3 if plate else 1):
            sc = 1 - 0.1 * k
            pd = lathe('paul', [(0, 0.2), (0.1, 0.19), (0.18, 0.15), (0.23, 0.08), (0.25, 0.0)], 40, body if plate else M['leather2'])
            solidify(pd, 0.022, -1)
            subsurf(pd, 2)
            pd.scale = (sc, sc * 1.05, sc)
            pd.location = (s * (0.40 + 0.06 * k), 0.0, 0.92 - 0.1 * k)
            pd.rotation_euler = (0, s * math.radians(55 + 12 * k), 0)
            torus('paulrim', 0.25, 0.014, (0, 0, 0.0), mat=trim, n=40).parent = pd
            if not plate:
                for a in range(5):
                    ang = TAU * a / 5
                    r_ = rivet('pst', (0.2 * math.cos(ang), 0.2 * math.sin(ang), 0.09), (math.cos(ang), math.sin(ang), 1.2), 0.016, M['brass'])
                    r_.parent = pd
        rivet('rv', (s * 0.55, -0.0, 1.07), (s * 0.6, 0, 1), 0.02, M['brass'])
    if plate:
        for k in range(3):
            z = -0.02 - 0.085 * k
            a, b = 0.35 + 0.025 * k, 0.25 + 0.02 * k
            rp = [(a * math.cos(ph), b * math.sin(ph) * 1.15, z) for ph in [math.radians(-180 + 180 * i / 47) for i in range(48)]]
            sweep('fauld', rp, 1.0, rect_sec(0.095, 0.022, 0.3), up=(0, 0, 1), mat=M['steel'])
            for i in (8, 24, 40):
                ph = math.radians(-180 + 180 * i / 47)
                rivet('rv', ((a + 0.012) * math.cos(ph), (b * 1.15 + 0.012) * math.sin(ph), z), (math.cos(ph), math.sin(ph), 0), 0.013, M['brass'])
    else:
        for k, ph in enumerate((-2.3, -1.85, -1.3, -0.85)):  # leather tassets
            p, n = surf(0.02, ph, 0.02)
            t = box('tasset', (0.15, 0.03, 0.22), p + Vector((0, 0, -0.1)), M['leather2'], 0.025)
            t.rotation_euler = (math.radians(-6), 0, math.atan2(n.y, n.x) + math.pi / 2)
            rivet('ts', p + n * 0.02 + Vector((0, 0, -0.04)), n, 0.014, M['brass'])
    rp = [surf(0.17, TAU * i / 64, 0.01)[0] for i in range(64)]
    sweep('belt', rp, 1.0, rect_sec(0.06, 0.02, 0.3), closed=True, up=(0, 0, 1), mat=M['dleather'] if plate else M['leather2'])
    box('buckle', (0.09, 0.025, 0.08), surf(0.17, -math.pi / 2, 0.02)[0], M['brass'], 0.01)
    root_all((0, 0, math.radians(-25)))
    return dict(el=12, frame_rot=False)


def robe(M):
    cloth = mat('robe', (0.085, 0.045, 0.15), rough=0.7, sheen=0.8, var=(6, (0.035, 0.018, 0.06), 0.7), bump=(150, 0.12), ao=(0.08, 0.7))
    prof = [(-1.0, 0.56, 0.42), (-0.6, 0.46, 0.34), (-0.2, 0.37, 0.26), (0.1, 0.32, 0.22), (0.45, 0.38, 0.25), (0.7, 0.42, 0.26),
            (0.85, 0.41, 0.22), (0.95, 0.3, 0.16), (1.0, 0.19, 0.13), (1.04, 0.18, 0.12)]
    fine = []
    for (z0, a0, b0), (z1, a1, b1) in zip(prof, prof[1:]):
        for k in range(4):
            t = k / 4
            fine.append((z0 + (z1 - z0) * t, a0 + (a1 - a0) * t, b0 + (b1 - b0) * t))
    fine.append(prof[-1])
    fold = lambda z, ph: 1 + 0.06 * max(0, (0.1 - z) / 1.1) * math.sin(7 * ph + 0.5)
    r = ell_shell('robe', fine, 96, cloth, fold=fold)
    solidify(r, 0.02, -1)
    subsurf(r, 1)
    surf = ell_surf(prof)
    g = M['gold']
    sweep('hem', [Vector((surf(-0.99, TAU * i / 96)[0].x * fold(-1, TAU * i / 96) * 1.02, surf(-0.99, TAU * i / 96)[0].y * fold(-1, TAU * i / 96) * 1.02, -0.97)) for i in range(96)],
          1.0, rect_sec(0.07, 0.02, 0.4), closed=True, up=(0, 0, 1), mat=g)
    sweep('collar', [surf(1.02, TAU * i / 48, 0.015)[0] for i in range(48)], 1.0, rect_sec(0.07, 0.035, 0.4), closed=True, up=(0, 0, 1), mat=g)
    fz = [1.0 - 1.95 * i / 30 for i in range(31)]
    sweep('front', [Vector((0, surf(z, -math.pi / 2)[0].y * fold(z, -math.pi / 2) - 0.012, z)) for z in fz], (0.05, 0.012), rect_sec(2, 2, 0.4), up=(1, 0, 0), mat=g)
    # sash
    sash = mat('sash', (0.55, 0.42, 0.12), rough=0.5, sheen=0.6)
    sweep('sash', [surf(0.1, TAU * i / 48, 0.02)[0] for i in range(48)], 1.0, rect_sec(0.09, 0.03, 0.4), closed=True, up=(0, 0, 1), mat=sash)
    for s in (-1, 1):
        p0 = surf(0.1, -math.pi / 2 + 0.35, 0.03)[0]
        sweep('sashend', [p0, p0 + Vector((s * 0.04, -0.03, -0.2)), p0 + Vector((s * 0.06, -0.04, -0.42))], (0.012, 0.05), rect_sec(2, 2, 0.3), up=(0, -1, 0), mat=sash)
    # bell sleeves
    for s in (-1, 1):
        sp = [Vector((s * (0.36 + 0.3 * t), -0.02 * t, 0.86 - 0.62 * t)) for t in [i / 10 for i in range(11)]]
        sl = sweep('sleeve', sp, [0.13 + 0.11 * (i / 10) ** 1.5 for i in range(11)], circ_sec(24), caps=False, mat=cloth)
        solidify(sl, 0.018, -1)
        subsurf(sl, 1)
        d = (sp[-1] - sp[-2]).normalized()
        cuff = torus('cuff', 0.24, 0.02, sp[-1], mat=g, n=40)
        cuff.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    # gold rune star on the chest
    p, n = surf(0.68, -math.pi / 2, 0.02)
    st = lathe('star', [(0, 0), (0.07, 0.0), (0, 0.02)], 8, g, smooth=False)
    st.location = p
    st.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    uvsphere('stargem', 0.03, p + n * 0.02, (1, 1, 0.7), gem('sg', (0.3, 0.7, 1.0), 2.0))
    root_all((0, 0, math.radians(-25)))
    return dict(el=12, frame_rot=False)


def hood(M, kind='leather'):
    cfg = {'leather': ((0.32, 0.18, 0.08), (0.14, 0.08, 0.03), 'leather'),
           'mage': ((0.085, 0.045, 0.15), (0.035, 0.018, 0.06), 'cloth')}[kind]
    if cfg[2] == 'leather':
        m_ = mat('hoodm', cfg[0], rough=0.6, var=(8, cfg[1], 0.7), bump=(60, 0.2), ao=(0.08, 0.7), coat=0.1)
    else:
        m_ = mat('hoodm', cfg[0], rough=0.75, sheen=0.25, var=(6, cfg[1], 0.7), bump=(150, 0.1), ao=(0.08, 0.7))
    c = Vector((0, 0, 0.62))
    tipd = Vector((0, 0.55, 0.85)).normalized() if kind == 'leather' else Vector((0, 0.35, 0.94)).normalized()
    front = Vector((0, -1, 0.12)).normalized()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.33)
    for v in bm.verts:
        d = v.co.normalized()
        k = max(0.0, d.dot(tipd) - 0.55) / 0.45
        ext = (0.28 if kind == 'leather' else 0.75) * k ** 2.2
        v.co = c + Vector((d.x * 1.0, d.y * 1.1, d.z * 1.12)) * 0.33 + tipd * ext
    kill = [f for f in bm.faces if (f.calc_center_median() - c).normalized().dot(front) > 0.42 or f.calc_center_median().z < c.z - 0.22]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    edge_v = [v for v in bm.verts if v.is_boundary and (v.co - c).normalized().dot(front) > 0.2]
    loop = sorted(edge_v, key=lambda v: math.atan2((v.co - c).z, (v.co - c).x))
    loop_pts = [v.co.copy() for v in loop]
    for f in bm.faces:
        f.normal_update()
    h = mesh_obj('hood', bm, m_)
    solidify(h, 0.025, -1)
    subsurf(h, 2)
    uvsphere('void', 0.27, c + Vector((0, 0.04, -0.04)), (1, 1, 1.1), mat('void', (0.01, 0.008, 0.006), rough=1.0))
    trim_m = M['gold'] if kind == 'mage' else M['dleather']
    sweep('rim', loop_pts, 0.022, circ_sec(8), closed=True, mat=trim_m)
    # short mantle over the shoulders
    nu, nv = 72, 12
    bm = bmesh.new()
    grid = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu):
            ph = TAU * i / nu
            fold = 1 + 0.08 * v * math.sin(ph * 8)
            ax, by = (0.3 + 0.38 * v) * fold, (0.24 + 0.24 * v) * fold
            row.append(bm.verts.new((ax * math.cos(ph), by * math.sin(ph), 0.36 - 0.42 * v - 0.05 * math.cos(ph) ** 2 * v)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % nu
            bm.faces.new((grid[j][i], grid[j][k], grid[j + 1][k], grid[j + 1][i]))
    mt = mesh_obj('mantle', bm, m_)
    solidify(mt, 0.02, -1)
    subsurf(mt, 1)
    hem = [Vector((0.68 * (1 + 0.08 * math.sin(TAU * i / nu * 8)) * math.cos(TAU * i / nu), 0.48 * (1 + 0.08 * math.sin(TAU * i / nu * 8)) * math.sin(TAU * i / nu), -0.06 - 0.05 * math.cos(TAU * i / nu) ** 2)) for i in range(nu)]
    sweep('hem', hem, 1.0, rect_sec(0.04, 0.02, 0.4), closed=True, up=(0, 0, 1), mat=trim_m)
    if kind == 'mage':
        for i in range(5):  # little gold stars on the mantle
            ph = -math.pi / 2 + (i - 2) * 0.45
            p = Vector((0.55 * math.cos(ph), 0.4 * math.sin(ph) * 1.0 - 0.01, 0.06))
            st = lathe('star', [(0, 0), (0.04, 0.0), (0, 0.012)], 8, M['gold'], smooth=False)
            st.location = p
            st.rotation_euler = Vector((math.cos(ph), math.sin(ph), 0.6)).to_track_quat('Z', 'Y').to_euler()
        uvsphere('tassel', 0.04, c + tipd * 0.33 * 1.1 + tipd * 0.73, mat=M['gold'])
    else:
        # leather toggle clasp
        for s in (-1, 1):
            rivet('cl', (s * 0.08, -0.33, 0.33), (0, -1, 0), 0.03, M['brass'])
        sweep('cord', [(-0.08, -0.34, 0.33), (0.0, -0.35, 0.31), (0.08, -0.34, 0.33)], 0.01, circ_sec(6), mat=M['twine'])
    root_all((0, 0, math.radians(-28)))
    return dict(el=10, frame_rot=False)


def cloak(M, outer_c=(0.36, 0.035, 0.03), lining_c=(0.32, 0.22, 0.1), collar='fur', clasp=(0.8, 0.05, 0.05), trim=None, runes=None):
    outer = mat('cloth', outer_c, rough=0.75, sheen=0.3, var=(6, tuple(c * 0.45 for c in outer_c), 0.7), bump=(150, 0.15), ao=(0.08, 0.7))
    lining = mat('lining', lining_c, rough=0.7, sheen=0.6, var=(8, tuple(c * 0.5 for c in lining_c), 0.6), ao=(0.08, 0.7))
    nu, nv = 96, 40

    def P(u, v):
        z = -1.6 * v
        sh = min(1.0, v / 0.14)
        ax = 0.2 + 0.24 * math.sin(sh * math.pi / 2) + 0.12 * v
        by = 0.14 + 0.08 * math.sin(sh * math.pi / 2) + 0.12 * v
        gap = math.radians(12 + 46 * v ** 1.3)
        ph = -math.pi / 2 + gap + (TAU - 2 * gap) * u
        fold = (0.01 + 0.075 * v ** 0.9) * math.sin(u * 9 * TAU / 2 + 0.6) * (0.2 + 0.8 * math.sin(math.pi * u) ** 0.3)
        x, y = (ax + fold) * math.cos(ph), (by + fold) * math.sin(ph)
        zz = z + (0.04 * math.sin(u * 9 * TAU / 2 + 0.6) * v ** 3) - 0.05 * math.cos(ph) ** 2 * v
        return Vector((x, y, zz))
    bm = bmesh.new()
    grid = [[bm.verts.new(P(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f0 = bm.faces[len(bm.faces) // 2]
    cc = f0.calc_center_median()
    if f0.normal.dot(Vector((cc.x, cc.y, 0))) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    cl = mesh_obj('cloak', bm, mats=[outer, lining])
    sol = solidify(cl, 0.022, -1)
    sol.material_offset = 1
    sol.material_offset_rim = 1
    subsurf(cl, 1)
    if trim:
        for u in (0.0, 1.0):
            sweep('etrim', [P(u, j / 30) for j in range(31)], 0.022, circ_sec(8), mat=trim)
        sweep('htrim', [P(i / 120, 1.0) + Vector((0, 0, 0.01)) for i in range(121)], 0.022, circ_sec(8), mat=trim)
    if runes:
        rm = mat('rune', runes, emit=runes, estr=6.0)
        for i in range(9):
            u = 0.06 + 0.88 * i / 8
            p = P(u, 0.93)
            d = Vector((p.x, p.y, 0)).normalized()
            rn = lathe('rune', [(0, 0), (0.035, 0.0), (0, 0.01)], 4, rm, smooth=False)
            rn.location = p + d * 0.015
            rn.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    cp = [(0.23 * math.cos(ph), 0.165 * math.sin(ph), 0.0) for ph in [-math.pi / 2 + math.radians(16) + (TAU - math.radians(32)) * i / 40 for i in range(41)]]
    if collar == 'fur':
        fur = mat('fur', (0.16, 0.12, 0.09), rough=0.9, sheen=1.0, var=(25, (0.32, 0.26, 0.2), 0.8), bump=(200, 0.6), ao=(0.06, 0.7))
        fc = sweep('fur', cp, (0.07, 0.09), circ_sec(12), up=(0, 0, 1), mat=fur)
        subsurf(fc, 1)
        mod(fc, 'DISPLACE', strength=0.035, texture=_tex_clouds())
    elif collar == 'hood':  # hood folded down on the back
        hp = [Vector((0.25 * math.cos(ph), 0.18 * math.sin(ph), -0.02 - 0.12 * max(0, math.sin(ph)) ** 2)) for ph in [-math.pi / 2 + math.radians(20) + (TAU - math.radians(40)) * i / 40 for i in range(41)]]
        hc = sweep('hoodfold', hp, [(0.06 + 0.1 * max(0, math.sin(-math.pi / 2 + math.radians(20) + (TAU - math.radians(40)) * i / 40)) ** 2, 0.08) for i in range(41)], circ_sec(12), up=(0, 0, 1), mat=outer)
        subsurf(hc, 1)
    else:
        sweep('collar', cp, (0.06, 0.035), circ_sec(10), up=(0, 0, 1), mat=trim or M['gold'])
    for s in (-1, 1):
        p = Vector((s * 0.1, -0.235, -0.02))
        cl_ = lathe('clasp', [(0, 0), (0.05, 0), (0.055, 0.012), (0.045, 0.022), (0, 0.026)], 32, M['gold'])
        cl_.location = p
        cl_.rotation_euler = (math.radians(90), 0, 0)
        uvsphere('cgem', 0.024, p + Vector((0, -0.02, 0)), (1, 0.6, 1), gem('cgem', clasp, 1.2))
    for i in range(8):
        a = Vector((-0.1 + 0.2 * i / 8, -0.25, -0.02 - 0.06 * math.sin(math.pi * i / 8)))
        b = Vector((-0.1 + 0.2 * (i + 1) / 8, -0.25, -0.02 - 0.06 * math.sin(math.pi * (i + 1) / 8)))
        lk = torus('link', 0.016, 0.005, (a + b) / 2, mat=M['gold'], scale=(1.4, 1, 1), n=16, m=6)
        d = (b - a).normalized()
        lk.rotation_euler = (math.radians(90) * (i % 2), math.atan2(-d.z, d.x), 0)
    root_all((0, 0, math.radians(-25)))
    return dict(el=16, frame_rot=False)


def metaball_mesh(name, elems, res=0.02, thresh=0.6, mat_=None):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = thresh
    for kind, co, rad, extra in elems:
        e = mb.elements.new()
        e.type = kind
        e.co = co
        e.radius = rad
        for k, v in extra.items():
            setattr(e, k, v)
    o = link(bpy.data.objects.new(name, mb))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    mo = link(bpy.data.objects.new(name, me))
    if mat_:
        me.materials.append(mat_)
    me.shade_smooth()
    return mo


def capsule(a, b, r):
    a, b = Vector(a), Vector(b)
    d = b - a
    return ('CAPSULE', (a + b) / 2, r, dict(size_x=d.length / 2, rotation=d.to_track_quat('X', 'Z')))


def gloves(M, kind='leather'):
    """kind: 'leather' = knight's leather gauntlet with steel plates, 'archer' = bracer glove with finger tabs,
    'cloth' = mage glove with embroidered cuff. Back of the hand faces the camera, fingers together and slightly curled."""
    if kind == 'cloth':
        hm = mat('glovecloth', (0.085, 0.045, 0.15), rough=0.75, sheen=0.25, var=(8, (0.035, 0.018, 0.06), 0.7), bump=(150, 0.12), ao=(0.06, 0.7), scratch=(8, 0.15))
    elif kind == 'archer':
        hm = M['leather']
    else:
        hm = M['dleather']
    curl = lambda z: 0.0 if z < 0.2 else 0.26 * ((z - 0.2) / 0.4) ** 1.8   # fingers bend away from the camera (+Y)
    E = [('ELLIPSOID', (0, 0, 0.02), 0.36, dict(size_x=0.82, size_y=0.36, size_z=0.85))]
    for x, L in ((-0.125, 0.3), (-0.042, 0.35), (0.042, 0.34), (0.123, 0.28)):
        zs = [0.18 + L * t for t in (0, 0.5, 1.0)]
        p = [Vector((x * (1 - 0.1 * t), curl(z), z)) for t, z in zip((0, 0.5, 1), zs)]
        E.append(capsule(p[0], p[1], 0.088))
        E.append(capsule(p[1], p[2], 0.08))
    E.append(capsule((0.14, 0.0, -0.06), (0.23, -0.07, 0.03), 0.085))
    E.append(capsule((0.23, -0.07, 0.03), (0.2, -0.15, 0.11), 0.075))
    E.append(capsule((0, 0, -0.1), (0, 0, -0.32), 0.16))
    hand = metaball_mesh('hand', E, 0.016, 0.5, hm)
    HV = [v.co.copy() for v in hand.data.vertices]

    def fy(x, z, r=0.03):
        """y of the hand surface facing the camera at (x, z)."""
        ys = [v.y for v in HV if abs(v.x - x) < r and abs(v.z - z) < r]
        return min(ys) if ys else 0.0
    front = lambda z: fy(-0.07, z)
    if kind == 'leather':
        st = M['steel']
        # articulated finger lames spanning all four fingers
        for k in range(6):
            z = 0.25 + 0.065 * k
            pts = [(x, fy(x, z) - 0.008, z) for x in [-0.17 + 0.34 * i / 12 for i in range(13)]]
            sweep('lame', pts, 1.0, rect_sec(0.07, 0.02, 0.35), up=(0, 0.3 * k / 5, 1), mat=st)
            if k % 2 == 0:
                for x in (-0.13, 0.13):
                    rivet('rv', (x, fy(x, z) - 0.025, z), (0, -1, 0), 0.012, M['brass'])
        # back plate + knuckle ridge
        bm = bmesh.new()
        grid = []
        for j in range(9):
            v = j / 8
            row = []
            for i in range(11):
                x, z = (i / 10 - 0.5) * 0.36 * (1 - 0.1 * v), -0.14 + 0.34 * v
                row.append(bm.verts.new((x, fy(x, z, 0.04) - 0.01, z)))
            grid.append(row)
        for j in range(8):
            for i in range(10):
                bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        pl = mesh_obj('plate', bm, st)
        solidify(pl, 0.02, 0)
        subsurf(pl, 2)
        sweep('knuckle', [(x, fy(x, 0.21, 0.04) - 0.03, 0.21) for x in [-0.17 + 0.34 * i / 12 for i in range(13)]], (0.026, 0.03), circ_sec(10), up=(0, 0, 1), mat=M['brass'])
        for x in (-0.11, 0.0, 0.11):
            rivet('rv', (x, fy(x, 0.02, 0.04) - 0.03, 0.02), (0, -1, 0), 0.016, M['brass'])
        cuff = lathe('cuff', [(0.16, -0.2), (0.18, -0.3), (0.23, -0.48), (0.26, -0.58), (0.262, -0.6)], 48, st)
        solidify(cuff, 0.02, 1)
        subsurf(cuff, 2)
        cuff.scale = (1.0, 0.75, 1)
        for z, r in ((-0.21, 0.162), (-0.59, 0.262)):
            torus('cuffrim', r, 0.017, (0, 0, z), mat=M['brass'], n=48, scale=(1.0, 0.75, 1))
        for k in range(7):
            a = math.radians(-160 + 140 * k / 6)
            rivet('rv', (0.235 * math.cos(a), 0.235 * 0.75 * math.sin(a) - 0.006, -0.5), (math.cos(a), math.sin(a), 0.3), 0.016, M['brass'])
    elif kind == 'archer':
        bm_ = mat('bracer', (0.12, 0.15, 0.06), rough=0.55, var=(10, (0.05, 0.06, 0.02), 0.8), bump=(60, 0.2), ao=(0.06, 0.6), coat=0.2, scratch=(5, 0.2))
        br = lathe('bracer', [(0.15, -0.2), (0.165, -0.24), (0.18, -0.5), (0.19, -0.78), (0.18, -0.82)], 48, bm_)
        br.scale = (1.0, 0.8, 1)
        subsurf(br, 2)
        for z, r in ((-0.22, 0.17), (-0.8, 0.2)):
            torus('brim', r, 0.016, (0, 0, z), mat=M['dleather'], n=48, scale=(1, 0.8, 1))
        for z in (-0.36, -0.62):
            sweep('strap', [(0.2 * math.cos(TAU * i / 48), 0.8 * 0.2 * math.sin(TAU * i / 48), z) for i in range(48)], 1.0, rect_sec(0.05, 0.014, 0.3), closed=True, up=(0, 0, 1), mat=M['leather2'])
            box('bk', (0.06, 0.02, 0.06), (0.0, -0.165, z), M['brass'], 0.008)
        for i in range(5):
            z = -0.28 - 0.1 * i
            sweep('lace', [(-0.06, -0.155, z), (0.06, -0.155, z - 0.1)], 0.008, circ_sec(6), mat=M['twine'])
            sweep('lace', [(0.06, -0.155, z), (-0.06, -0.155, z - 0.1)], 0.008, circ_sec(6), mat=M['twine'])
        # stitched finger tabs on index + middle finger, strap across the back
        for x in (-0.105, -0.035):
            for z in (0.33, 0.43):
                t = box('tab', (0.065, 0.02, 0.09), (x, fy(x, z, 0.025) - 0.004, z), M['leather2'], 0.012)
                t.rotation_euler = (math.radians(-20 - 60 * (z - 0.3)), 0, 0)
        sweep('bstrap', [(x, fy(x, 0.05, 0.04) - 0.006, 0.05) for x in [-0.19 + 0.38 * i / 12 for i in range(13)]], 1.0, rect_sec(0.05, 0.016, 0.3), up=(0, 0, 1), mat=bm_)
        rivet('rv', (0.0, fy(0, 0.05, 0.04) - 0.02, 0.05), (0, -1, 0), 0.02, M['brass'])
    else:
        cuff = lathe('cuff', [(0.16, -0.2), (0.18, -0.3), (0.23, -0.48), (0.26, -0.58), (0.262, -0.6)], 48, hm)
        solidify(cuff, 0.02, 1)
        subsurf(cuff, 2)
        cuff.scale = (1.0, 0.75, 1)
        for z, r in ((-0.59, 0.262), (-0.42, 0.215)):
            torus('cuffrim', r, 0.016, (0, 0, z), mat=M['gold'], n=48, scale=(1.0, 0.75, 1))
        for k in range(9):  # embroidered gold dots + diamonds between the rims
            a = math.radians(-170 + 160 * k / 8)
            r = 0.243
            p = Vector((r * math.cos(a), r * 0.75 * math.sin(a), -0.505))
            d = lathe('emb', [(0, 0), (0.022, 0.0), (0, 0.008)], 4, M['gold'], smooth=False)
            d.location = p
            d.rotation_euler = Vector((math.cos(a), math.sin(a) * 0.75, 0)).to_track_quat('Z', 'Y').to_euler()
        uvsphere('cgem', 0.034, (0, -0.2, -0.33), (1, 0.6, 1), gem('cgem', (0.3, 0.6, 1.0), 1.2))
        for s in (-1, 1):
            sweep('emb', [(s * 0.035, -0.18, -0.33), (s * 0.1, -0.165, -0.37), (s * 0.15, -0.13, -0.31)], 0.009, circ_sec(6), mat=M['gold'])
        sweep('vine', [(x, fy(x, 0.06, 0.04) - 0.004, 0.06 + 0.03 * math.sin(x * 25)) for x in [-0.15 + 0.3 * i / 16 for i in range(17)]], 0.009, circ_sec(6), mat=M['gold'])
    r = root_all((math.radians(-4), math.radians(-30), math.radians(-8)))
    r.scale = (1.35, 1.2, 1.0)  # stockier silhouette so it fills the slot
    return dict(el=8, frame_rot=False)


def boots(M, kind='steel'):
    H = {'steel': 1.0, 'leather': 0.9, 'cloth': 0.42}[kind]
    if kind == 'cloth':
        bm_ = mat('shoecloth', (0.085, 0.045, 0.15), rough=0.75, sheen=0.25, var=(8, (0.035, 0.018, 0.06), 0.7), bump=(150, 0.12), ao=(0.06, 0.7))
    elif kind == 'steel':
        bm_ = M['steel']
    else:
        bm_ = M['leather']
    toe_x = -0.6 if kind == 'cloth' else -0.5
    path = [Vector((0.0, 0.0, H - (H - 0.32) * i / 6)) for i in range(7)]
    for i in range(1, 7):
        a = math.pi / 2 * i / 6
        path.append(Vector((-0.2 + 0.2 * math.cos(a), 0, 0.32 - 0.2 * math.sin(a))))
    for i in range(1, 9):
        t = i / 8
        z = 0.12 - 0.01 * t + (0.08 * t ** 3 if kind == 'cloth' else 0.0)
        path.append(Vector((-0.2 + (toe_x + 0.2) * t, 0, z)))
    rads = []
    nS = 7
    for i, p in enumerate(path):
        if i < nS:
            t = i / (nS - 1)
            r = 0.17 + 0.015 * math.sin(math.pi * t)
            rads.append((r, r))
        elif i < nS + 6:
            rads.append((0.16, 0.19))
        else:
            t = (i - nS - 6 + 1) / 8
            rads.append((0.155 * (1 - 0.75 * t ** 2.5), 0.12 * (1 - 0.7 * t ** 2.2)))
    b = sweep('boot', path, rads, circ_sec(20), caps=False, up=(0, 1, 0), mat=bm_)
    heel = uvsphere('heelb', 0.17, (0.02, 0, 0.15), (1.0, 0.95, 0.85), bm_)
    for o in (b, heel):
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            if w.z < 0.03:
                v.co.z = (0.03 - o.location.z) / (o.scale.z or 1)
    solidify(b, 0.02, -1)
    subsurf(b, 2)
    # sole from convex hull of the footprint
    pts2 = []
    for o in (b, heel):
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            if w.z < 0.06:
                pts2.append((w.x, w.y))
    pts2 = sorted(set((round(x, 4), round(y, 4)) for x, y in pts2))

    def cross(o, a, b_):
        return (a[0] - o[0]) * (b_[1] - o[1]) - (a[1] - o[1]) * (b_[0] - o[0])
    lower, upper = [], []
    for p in pts2:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts2):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    cx = sum(p[0] for p in hull) / len(hull)
    cy = sum(p[1] for p in hull) / len(hull)
    bm = bmesh.new()
    top = [bm.verts.new((cx + (x - cx) * 1.05, cy + (y - cy) * 1.1, 0.045)) for x, y in hull]
    bot = [bm.verts.new((cx + (x - cx) * 1.05, cy + (y - cy) * 1.1, -0.01)) for x, y in hull]
    n = len(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(top)
    bm.faces.new(bot[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    so = mesh_obj('sole', bm, M['dleather'], smooth=False)
    bevel(so, 0.01, 2)
    if kind != 'cloth':
        box('heel', (0.2, 0.24, 0.07), (0.04, 0.0, -0.04), M['dleather'], 0.012)
    if kind == 'leather':
        cf = lathe('cuff', [(0.175, H - 0.2), (0.21, H - 0.2), (0.225, H - 0.1), (0.215, H + 0.02), (0.18, H + 0.03), (0.175, H)], 48, M['leather2'],
                   wob=lambda a, z: 1 + 0.03 * math.sin(5 * a))
        subsurf(cf, 2)
        for z in (0.42, 0.6):
            r = 0.182
            sweep('strap', [(r * math.cos(TAU * i / 48), r * math.sin(TAU * i / 48), z) for i in range(48)], 1.0, rect_sec(0.055, 0.014, 0.3), closed=True, up=(0, 0, 1), mat=M['dleather'])
            a = math.radians(-120)
            bp = Vector((r * math.cos(a), r * math.sin(a), z))
            sweep('buckle', [bp + Vector(v) for v in ((-0.035, 0, -0.04), (0.035, 0, -0.04), (0.035, 0, 0.04), (-0.035, 0, 0.04))], 0.011, circ_sec(8), closed=True, mat=M['brass'])
        # laces on the instep
        for i in range(4):
            x = -0.22 - 0.06 * i
            sweep('lace', [(x, -0.1, 0.24 - 0.025 * i), (x - 0.05, 0.1, 0.24 - 0.025 * i)], 0.009, circ_sec(6), mat=M['twine'])
    elif kind == 'steel':
        # all-steel boot: leather cuff on top, brass-trimmed bands, articulated lames over the foot
        cf = lathe('cuff', [(0.175, H - 0.16), (0.205, H - 0.16), (0.215, H - 0.06), (0.205, H + 0.03), (0.18, H + 0.04), (0.175, H)], 48, M['dleather'],
                   wob=lambda a, z: 1 + 0.03 * math.sin(5 * a))
        subsurf(cf, 2)
        for z in (H - 0.18, 0.62, 0.36):
            sweep('band', [(0.188 * math.cos(TAU * i / 48), 0.188 * math.sin(TAU * i / 48), z) for i in range(48)], 1.0, rect_sec(0.04, 0.02, 0.35), closed=True, up=(0, 0, 1), mat=M['brass'])
        for z in (0.5, 0.75):
            for a in (-150, -110, -70, -30):
                r = math.radians(a)
                rivet('rv', (0.19 * math.cos(r), 0.19 * math.sin(r), z), (math.cos(r), math.sin(r), 0), 0.017, M['brass'])
        # shin ridge
        sweep('ridge', [(-0.19 * math.cos(math.radians(55)), -0.19 * math.sin(math.radians(55)), z) for z in [0.38 + (H - 0.58) * i / 8 for i in range(9)]], 0.018, circ_sec(8), mat=M['steel'])
        for k in range(3):  # sabaton lames over the foot
            t = 0.25 + 0.22 * k
            i = nS + 6 + int(t * 8)
            p = path[min(i, len(path) - 1)]
            ln = torus('lame', 1.0, 0.13, p, (0, math.radians(90), 0), M['brass'] if k == 0 else M['steel'], scale=(0.17, 0.2, 0.17), n=32)
            ln.rotation_euler = (0, math.radians(90 + 10), 0)
            ln.scale = (0.14 * (1 - 0.2 * k), 0.2 * (1 - 0.15 * k), 0.25)
        toe = uvsphere('toe', 0.15, (toe_x + 0.07, 0.0, 0.1), (1.0, 0.95, 0.62), M['steel'])
        for z in (0.55, 0.78):
            rivet('rv', (-0.19 * math.cos(math.radians(60)), -0.19 * math.sin(math.radians(60)), z), (-0.5, -0.86, 0), 0.02, M['brass'])
    else:
        # cloth slipper: gold trim, curled toe tassel
        sweep('trim', [(0.175 * math.cos(TAU * i / 48), 0.175 * math.sin(TAU * i / 48), H - 0.01) for i in range(48)], 1.0, rect_sec(0.05, 0.02, 0.4), closed=True, up=(0, 0, 1), mat=M['gold'])
        uvsphere('toeball', 0.035, path[-1] + Vector((-0.01, 0, 0.02)), mat=M['gold'])
        for i in range(3):
            st = lathe('star', [(0, 0), (0.035, 0.0), (0, 0.01)], 8, M['gold'], smooth=False)
            p = path[nS + 6 + 2 + 2 * i]
            st.location = p + Vector((0, -0.12 + 0.01 * i, 0.04))
            st.rotation_euler = (math.radians(90), 0, 0)
    root_all((0, 0, math.radians(-30)))
    return dict(el=12, frame_rot=False)


def amulet(M):
    g = M['gold']
    # pendant frame: pointed oval
    pts = []
    for i in range(64):
        a = TAU * i / 64
        x = 0.24 * math.cos(a)
        z = 0.3 * math.sin(a) * (1 + 0.15 * max(0, -math.sin(a)) ** 2)
        if math.sin(a) < 0:
            z *= 1.12
        pts.append((x, 0, z))
    sweep('frame', pts, 1.0, rect_sec(0.07, 0.05, 0.45), closed=True, up=(0, -1, 0), mat=g)
    back = lathe('back', [(0, 0), (0.22, 0), (0.22, 0.02), (0, 0.025)], 48, M['dsteel'])
    back.rotation_euler = (math.radians(-90), 0, 0)
    back.scale = (1, 1.27, 1)
    back.location = (0, 0.01, 0)
    # filigree swirls on the frame
    for s in (-1, 1):
        sp = [(s * (0.27 + 0.04 * math.cos(t * 3)), -0.005, 0.0 + 0.2 * (t - 0.5) * 1.0 + 0.03 * math.sin(t * 6)) for t in [i / 16 for i in range(17)]]
        sweep('fil', sp, 0.014, circ_sec(8), mat=g)
        for z in (0.17, -0.17):
            uvsphere('dot', 0.025, (s * 0.25, -0.02, z), mat=g)
    uvsphere('dotb', 0.03, (0, -0.02, -0.39), mat=g)
    # big cabochon gem
    gm = gem('amgem', (0.05, 0.75, 0.62), 1.6)
    gp = uvsphere('gem', 0.2, (0, -0.02, -0.01), (1.0, 0.6, 1.3), gm, 48, 24)
    # prongs
    for a in (45, 135, 225, 315):
        r = math.radians(a)
        p = Vector((0.21 * math.cos(r), -0.05, 0.27 * math.sin(r)))
        uvsphere('prong', 0.026, p, (1, 0.7, 1), g)
    # bail + chain
    torus('bail', 0.06, 0.02, (0, 0, 0.4), (0, math.radians(90), 0), g)
    links = []
    for s in (-1, 1):
        cp = []
        for i in range(40):
            t = i / 39
            x = s * (0.02 + 0.55 * math.sin(t * math.pi * 0.62))
            z = 0.45 + 0.9 * t ** 1.1
            cp.append(Vector((x, 0.05 * t, z)))
        for i in range(39):
            a, b = cp[i], cp[i + 1]
            d = (b - a).normalized()
            lk = torus('link', 0.022, 0.0075, (a + b) / 2, mat=g, scale=(1.5, 1, 1), n=16, m=6)
            q = d.to_track_quat('X', 'Z')
            if i % 2:
                q = q @ Quaternion((1, 0, 0), math.radians(90))
            lk.rotation_euler = q.to_euler()
    root = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            o.parent = root
    root.rotation_euler = (math.radians(8), 0, math.radians(-15))
    return dict(el=8, frame_rot=False)


def belt(M):
    lt = M['leather']
    a, b = 0.55, 0.36
    pts = []
    for i in range(90):
        t = i / 89
        ph = -math.pi / 2 + 0.1 + (TAU + 0.55) * t
        r = 1 + 0.06 * t
        pts.append((a * r * math.cos(ph), b * r * math.sin(ph), 0.02 * t))
    sweep('band', pts, 1.0, rect_sec(0.13, 0.025, 0.25), up=(0, 0, 1), mat=lt)
    # stitching lines (tiny raised dashes)
    sm = mat('stitch', (0.75, 0.62, 0.4), rough=0.8)
    for i in range(2, 86, 3):
        for dz in (-0.05, 0.05):
            p = Vector(pts[i])
            q = Vector(pts[i + 1])
            n = Vector((p.x / a / a, p.y / b / b, 0)).normalized()
            s = box('st', (0.012, 0.005, 0.03), p + n * 0.014 + Vector((0, 0, dz)), sm)
            s.rotation_euler = (0, math.radians(90), math.atan2(n.y, n.x))
    # studs along the band
    for i in range(4, 70, 7):
        p = Vector(pts[i])
        n = Vector((p.x / a / a, p.y / b / b, 0)).normalized()
        rivet('stud', p + n * 0.012, n, 0.026, M['brass'])
    # holes near the tail
    for i in (78, 81, 84):
        p = Vector(pts[i])
        n = Vector((p.x / a / a, p.y / b / b, 0)).normalized()
        h = uvsphere('hole', 0.016, p + n * 0.012, (1, 1, 0.4), M['dleather'])
        h.rotation_euler = n.to_track_quat('Z', 'Y').to_euler()
    # buckle at the front (ph = -pi/2)
    bc = Vector((0.0, -b - 0.03, 0.0))
    fr = [(-0.1, 0, -0.1), (0.1, 0, -0.1), (0.12, 0, 0.0), (0.1, 0, 0.1), (-0.1, 0, 0.1), (-0.12, 0, 0.0)]
    fr = [bc + Vector(v) for v in fr]
    sm2 = []
    for i in range(6):
        p0, p1 = Vector(fr[i]), Vector(fr[(i + 1) % 6])
        for k in range(4):
            sm2.append(p0.lerp(p1, k / 4))
    sweep('buckle', sm2, (0.022, 0.016), circ_sec(10), closed=True, mat=M['gold'])
    sweep('prong', [bc + Vector((-0.1, -0.005, 0)), bc + Vector((0.11, -0.02, 0.0))], 0.012, circ_sec(8), mat=M['gold'])
    # belt pouch hanging on the right side
    pc = Vector((a * 0.92, -b * 0.42, -0.15))
    pouch = box('pouch', (0.22, 0.12, 0.24), pc, M['leather2'], 0.05)
    subsurf(pouch, 1)
    pouch.rotation_euler = (0, 0, math.radians(-32))
    flap = box('flap', (0.235, 0.135, 0.1), pc + Vector((0, 0, 0.085)), M['leather'], 0.03)
    flap.rotation_euler = (0, 0, math.radians(-32))
    uvsphere('pbtn', 0.022, pc + Vector((-0.04, -0.06, 0.04)), mat=M['brass'])
    root = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            o.parent = root
    root.rotation_euler = (0, 0, math.radians(12))
    return dict(el=38, frame_rot=False)


def ring(M):
    g = M['gold']
    pts = [(0.36 * math.cos(TAU * i / 64), 0, 0.36 * math.sin(TAU * i / 64)) for i in range(64)]
    rads = []
    for i in range(64):
        a = TAU * i / 64
        top = max(0, math.sin(a)) ** 4
        rads.append((0.085 + 0.05 * top, 1.0))
    band = sweep('band', pts, [(r, r * 0.55) for r, _ in rads], circ_sec(16), closed=True, up=(0, 1, 0), mat=g)
    subsurf(band, 1)
    # engraved groove lines
    for s in (-1, 1):
        sweep('groove', [(0.385 * math.cos(TAU * i / 64), s * 0.06, 0.385 * math.sin(TAU * i / 64)) for i in range(64)], 0.009,
              circ_sec(6), closed=True, mat=M['brass'])
    # bezel cup + faceted gem
    bz = lathe('bezel', [(0, 0.0), (0.07, 0.0), (0.12, 0.06), (0.135, 0.11), (0.12, 0.12), (0.0, 0.12)], 32, g)
    bz.location = (0, 0, 0.4)
    for k in range(6):
        a = TAU * k / 6
        pr = sweep('prong', [(0.12 * math.cos(a), 0.12 * math.sin(a), 0.5), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.56), (0.105 * math.cos(a), 0.105 * math.sin(a), 0.6)], 0.016, circ_sec(8), mat=g)
    gm = gem('ruby', (0.85, 0.03, 0.08), 1.2)
    gg = lathe('gem', [(0, 0.47), (0.13, 0.555), (0.135, 0.565), (0.09, 0.63), (0, 0.635)], 10, gm, smooth=False)
    root = empty('root')
    for o in bpy.data.objects:
        if o.parent is None and o is not root:
            o.parent = root
    root.rotation_euler = (math.radians(-12), 0, math.radians(-38))
    return dict(el=16, frame_rot=False)


ICONS = dict(
    # uploaded models (tools/icons/models, textures reduced to 1024 px)
    pot_hp1=lambda M: glb_item('tools/icons/models/pot_hp1.glb'), pot_hp2=lambda M: glb_item('tools/icons/models/pot_hp2.glb'),
    pot_hp3=lambda M: glb_item('tools/icons/models/pot_hp3.glb'), gold=lambda M: glb_item('tools/icons/models/gold.glb', el=28, val=1.35),
    w_ax_wood=lambda M: glb_item('tools/autorig/weapons/ax_wood.glb', el=10, val=1.3, rot=(90, 135, 0)), w_ax_orc=lambda M: glb_item('tools/autorig/weapons/ax_orc.glb', el=10, val=1.3, rot=(90, 135, 0)),
    w_mc_troll=lambda M: glb_item('tools/autorig/weapons/mc_troll.glb', el=10, val=1.3, rot=(90, 135, 0)), w_mc_fire=lambda M: glb_item('tools/autorig/weapons/mc_fire.glb', el=10, val=1.3, rot=(90, 135, 0)),
    w_sp_lizard=lambda M: glb_item('tools/autorig/weapons/sp_lizard.glb', el=10, val=1.3, rot=(90, 135, 0)), w_sp_garg=lambda M: glb_item('tools/autorig/weapons/sp_garg.glb', el=10, val=1.3, rot=(90, 135, 0)),
    
    w_gs_obsid=lambda M: glb_item('tools/autorig/weapons/gs_obsid.glb', el=10, val=1.3, rot=(90, 135, 0)), w_gs_oath=lambda M: glb_item('tools/autorig/weapons/gs_oath.glb', el=10, val=1.3, rot=(90, 135, 0)),
    w_bw_bone=lambda M: glb_item('tools/autorig/weapons/bw_bone.glb', el=10, val=1.3, rot=(0, -45, 0)), w_st_dark=lambda M: glb_item('tools/autorig/weapons/st_dark.glb', el=10, val=1.3, rot=(0, -45, 0)), w_st_skull=lambda M: glb_item('tools/autorig/weapons/st_skull.glb', el=10, val=1.3, rot=(0, -45, 0)), w_st_orc=lambda M: glb_item('tools/autorig/weapons/st_orc.glb', el=10, val=1.3, rot=(0, -45, 0)),
    w_dg_app=lambda M: glb_item('tools/autorig/weapons/dg_app.glb', el=10, val=1.3, rot=(90, 135, 0)), w_dg_gob=lambda M: glb_item('tools/autorig/weapons/dg_gob.glb', el=10, val=1.3, rot=(90, 135, 0)), w_dg_steel=lambda M: glb_item('tools/autorig/weapons/dg_steel.glb', el=10, val=1.3, rot=(90, 135, 0)), w_dg_frost=lambda M: glb_item('tools/autorig/weapons/dg_frost.glb', el=10, val=1.3, rot=(90, 135, 0)), w_dg_shadow=lambda M: glb_item('tools/autorig/weapons/dg_shadow.glb', el=10, val=1.3, rot=(90, 135, 0)),
    pot_hp=pot_hp, pot_courage=pot_courage, pot_hunter=pot_hunter, pot_wisdom=pot_wisdom, pot_swift=pot_swift, pot_mana=pot_mana,
    scroll_wpn=scroll_wpn, scroll_arm=scroll_arm, scroll_home=scroll_home, scroll_tele=scroll_tele, scroll_ident=scroll_ident, scroll_uncurse=scroll_uncurse, scroll_bless=scroll_bless, scroll_mark=scroll_mark, scroll_holy=scroll_holy, book_knight=book_knight, book_archer=book_archer, book_mage=book_mage,
    # knight
    eq_steel_helm=helm, eq_plate_armor=lambda M: armor(M, 'plate'), eq_steel_boots=lambda M: boots(M, 'steel'),
    eq_travel_cloak=lambda M: cloak(M, (0.30, 0.17, 0.08), (0.45, 0.10, 0.06), 'fur', (0.8, 0.05, 0.05)),
    eq_leather_gloves=lambda M: gloves(M, 'leather'), eq_wood_shield=shield, eq_sword=wpn_knight,
    # archer
    eq_leather_hood=lambda M: hood(M, 'leather'), eq_ranger_armor=lambda M: armor(M, 'leather'),
    eq_archer_gloves=lambda M: gloves(M, 'archer'), eq_leather_boots=lambda M: boots(M, 'leather'),
    eq_forest_cloak=lambda M: cloak(M, (0.07, 0.24, 0.06), (0.30, 0.22, 0.10), 'hood', (0.2, 0.8, 0.2)),
    eq_longbow=bow,
    # mage
    eq_mage_hood=lambda M: hood(M, 'mage'), eq_mage_robe=robe, eq_cloth_gloves=lambda M: gloves(M, 'cloth'),
    eq_cloth_shoes=lambda M: boots(M, 'cloth'),
    eq_mana_cloak=lambda M: cloak(M, (0.04, 0.06, 0.2), (0.1, 0.05, 0.16), 'gold', (0.3, 0.7, 1.0), M['gold'], (0.4, 0.8, 1.0)),
    eq_crystal_staff=staff,
    amulet=amulet, belt=belt, ring=ring)


# ------------------------------------------------------------------ render
def world_env():
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    col = _ramp(nt, mr.outputs['Result'], [(0.0, (0.12, 0.1, 0.08)), (0.35, (0.2, 0.18, 0.16)), (0.75, (0.36, 0.35, 0.34)), (1.0, (0.4, 0.44, 0.5))])
    nt.links.new(col, bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.75


def area(name, loc, target, energy, color, size):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy = energy
    l.color = color
    l.shape = 'DISK'
    l.size = size
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def scene_bbox(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        if o.type not in ('MESH', 'CURVE', 'META') or o.hide_render:
            continue
        oe = o.evaluated_get(dg)
        me = oe.to_mesh()
        mw = o.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        oe.to_mesh_clear()
    return pts


def render_icon(name, out_png, samples=96, res=256):
    reset()
    M = mats()
    opt = ICONS[name](M) or {}
    sc = bpy.context.scene
    # global orientation for objects not handled by the builder: rotate around Z (yaw) and the view axis (roll)
    if opt.get('frame_rot', True) and (opt.get('rz') or opt.get('ry')):
        root = empty('root_g')
        for o in bpy.data.objects:
            if o.parent is None and o is not root:
                o.parent = root
        root.rotation_euler = Euler((0, math.radians(opt.get('ry', 0)), 0)) .to_matrix().to_euler()
        root.rotation_euler = (Euler((0, math.radians(opt.get('ry', 0)), 0)).to_matrix() @ Euler((0, 0, math.radians(opt.get('rz', 0)))).to_matrix()).to_euler()
    bpy.context.view_layer.update()
    pts = scene_bbox(bpy.data.objects)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (lo + hi) / 2
    s = (hi - lo).length
    el = math.radians(opt.get('el', 14))
    d = Vector((0, math.cos(el), -math.sin(el)))  # camera looks along d
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    co = link(bpy.data.objects.new('cam', cam))
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    co.location = c - d * s * 4
    cam.clip_end = s * 10
    sc.camera = co
    bpy.context.view_layer.update()
    inv = co.matrix_world.inverted()
    lp = [inv @ p for p in pts]
    x0, x1 = min(p.x for p in lp), max(p.x for p in lp)
    y0, y1 = min(p.y for p in lp), max(p.y for p in lp)
    R = co.matrix_world.to_3x3()
    co.location = co.location + R @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    cam.ortho_scale = max(x1 - x0, y1 - y0) * opt.get('margin', 1.03)
    # lights, scaled to the object
    k = s / 2
    area('key', c + Vector((-1.6, -2.2, 2.4)) * k * 1.5, c, 560 * k * k, (1.0, 0.84, 0.64), 0.8 * k)
    area('rim', c + Vector((2.4, 1.8, 1.2)) * k * 1.5, c, 900 * k * k, (0.55, 0.72, 1.0), 0.5 * k)
    area('rim2', c + Vector((-2.4, 1.6, 0.4)) * k * 1.5, c, 380 * k * k, (0.75, 0.82, 1.0), 1.0 * k)
    area('fill', c + Vector((0.8, -2.6, -0.4)) * k * 1.5, c, 110 * k * k, (1.0, 0.95, 0.9), 3.0 * k)
    for n in ('fill', 'rim2'):  # keep glass/metal highlights to the key + main rim only
        bpy.data.objects[n].visible_glossy = False
    world_env()
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 16
    sc.cycles.transmission_bounces = 16
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.glossy_bounces = 8
    sc.render.film_transparent = True
    sc.cycles.film_transparent_glass = True
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = opt.get('exposure', -0.4)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def kuwahara(rgb, r=2):
    """Edge-preserving painterly smoothing: each pixel takes the mean of its least-varied quadrant."""
    import numpy as np
    from scipy.ndimage import uniform_filter
    k = r + 1
    lum = rgb.mean(axis=2)
    means = [uniform_filter(rgb[..., c], k) for c in range(3)]
    lm = uniform_filter(lum, k)
    var = uniform_filter(lum * lum, k) - lm * lm
    best = None
    out = np.zeros_like(rgb)
    o = r // 2 + 1
    for dy in (-o, o):
        for dx in (-o, o):
            v = np.roll(var, (dy, dx), (0, 1))
            m = np.stack([np.roll(mc, (dy, dx), (0, 1)) for mc in means], -1)
            if best is None:
                best, out = v, m
            else:
                sel = v < best
                best = np.where(sel, v, best)
                out = np.where(sel[..., None], m, out)
    return out


def paint(im, size=128, sat=0.72, contrast=1.15, gamma=1.18, kr=2, ink=0.5, outline=(16, 9, 4)):
    """Turn a soft 3D render into a crisp painted sprite: painterly flattening, punchier colour,
    LANCZOS downscale + sharpening, hardened alpha and a solid dark contour."""
    import numpy as np
    from PIL import Image, ImageFilter
    from scipy.ndimage import grey_dilation
    a = np.asarray(im.convert('RGBA')).astype(np.float32) / 255.0
    al = a[..., 3:4]
    rgb = np.where(al > 1e-3, a[..., :3] / np.maximum(al, 1e-3), 0)
    rgb = kuwahara(rgb, kr)
    # ink: darken along strong luminance edges and the inner silhouette, like painted contour lines
    from scipy.ndimage import sobel, gaussian_filter
    L0 = (rgb * [0.3, 0.59, 0.11]).sum(-1)
    g = np.hypot(sobel(gaussian_filter(L0, 1.0), 0), sobel(gaussian_filter(L0, 1.0), 1))
    ga = np.hypot(sobel(gaussian_filter(al[..., 0], 1.2), 0), sobel(gaussian_filter(al[..., 0], 1.2), 1))
    e = np.clip((g - 0.06) * 2.5 + ga * 0.5, 0, 1) * ink
    rgb = rgb * (1 - e[..., None])
    rgb = np.clip(rgb, 0, 1) ** gamma
    lum = (rgb * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
    rgb = lum + (rgb - lum) * sat
    rgb = (rgb - 0.35) * contrast + 0.35
    rgb = np.clip(rgb, 0, 1)
    # warm, dirty midtones + painterly grain (fine speckle and soft mottling)
    lum = (rgb * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
    mid = 4 * lum * (1 - lum)
    rgb = rgb * (1 - 0.35 * mid) + rgb * np.array([1.06, 0.97, 0.82]) * 0.35 * mid
    rs = np.random.RandomState(1)
    n1 = gaussian_filter(rs.randn(*lum.shape[:2]), 0.7)
    n2 = gaussian_filter(rs.randn(*lum.shape[:2]), 5)
    rgb = rgb * (1 + 0.06 * n1 / (n1.std() + 1e-6) + 0.05 * n2 / (n2.std() + 1e-6))[..., None]
    rgb = np.clip(rgb, 0, 1)
    pm = np.concatenate([rgb * al, al], -1)
    big = Image.fromarray((pm * 255 + 0.5).astype(np.uint8), 'RGBa')
    sm = big.resize((size, size), Image.LANCZOS).convert('RGBA')
    sm = sm.filter(ImageFilter.UnsharpMask(radius=1.0, percent=110, threshold=2))
    b = np.asarray(sm).astype(np.float32) / 255.0
    al = np.clip((b[..., 3] - 0.12) / 0.55, 0, 1)
    ol = grey_dilation(al, size=(3, 3))
    ol = np.maximum(ol, 0.6 * grey_dilation(al, footprint=np.array([[0, 1, 0, 1, 0], [1, 1, 1, 1, 1], [0, 1, 1, 1, 0], [1, 1, 1, 1, 1], [0, 1, 0, 1, 0]], bool)))
    oc = np.array(outline, np.float32) / 255.0
    rgb = b[..., :3] * al[..., None] + oc * (1 - al[..., None])
    out = np.concatenate([rgb, np.maximum(al, ol)[..., None]], -1)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


PLAIN = {'pot_hp1', 'pot_hp2', 'pot_hp3', 'gold', 'w_ax_wood', 'w_ax_orc', 'w_mc_troll', 'w_mc_fire', 'w_sp_lizard', 'w_sp_garg', 'w_gs_obsid', 'w_gs_oath', 'w_bw_bone', 'w_st_dark', 'w_st_skull', 'w_st_orc', 'w_dg_app', 'w_dg_gob', 'w_dg_steel', 'w_dg_frost', 'w_dg_shadow'}   # uploaded models: keep the render as it is (their own textures carry the look)


def plain(im, size=128, pad=5, outline=(16, 9, 4)):
    """the render cropped to the object, fitted into the tile, a little crisper, with the same dark outline as the painted icons"""
    from PIL import Image, ImageFilter, ImageEnhance, ImageChops
    im = im.convert('RGBA'); im = im.crop(im.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox())
    k = (size - 2 * pad) / max(im.size); im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    rgb = ImageEnhance.Contrast(ImageEnhance.Color(im.convert('RGB')).enhance(1.08)).enhance(1.1).filter(ImageFilter.UnsharpMask(1.2, 70, 2))
    a = im.split()[3].point(lambda v: 0 if v < 90 else min(255, int((v - 90) * 2.2)))
    tile = Image.new('RGBA', (size, size), (0, 0, 0, 0)); ox, oy = (size - im.width) // 2, (size - im.height) // 2
    body = Image.new('RGBA', (size, size), (0, 0, 0, 0)); body.paste(Image.merge('RGBA', (*rgb.split(), a)), (ox, oy))
    ring = body.split()[3].filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(0.6))
    tile.paste(Image.new('RGBA', (size, size), outline + (255,)), (0, 0), ring); tile.alpha_composite(body)
    return tile


def post(png, webp, size=128, quality=85):
    from PIL import Image
    name = os.path.splitext(os.path.basename(png))[0]
    plain(Image.open(png)).save(webp, 'WEBP', quality=quality + 5, alpha_quality=90, method=6)   # every item: the clean render (the painted pass muddied metal and leather)


def sheet(icon_dir, path, names, ref=None):
    """Contact sheet: every icon at 48 px and 96 px on a dark slot, optional reference image crops on top."""
    from PIL import Image, ImageDraw
    cols, cw, ch = 6, 48 + 96 + 30, 96 + 24
    top = 0
    R = None
    if ref and os.path.exists(ref):
        R = Image.open(ref).convert('RGB')
        R = R.resize((R.width * 2, R.height * 2), Image.LANCZOS)
        top = R.height + 10
    rows = (len(names) + cols - 1) // cols
    S = Image.new('RGB', (max(cols * cw + 10, (R.width + 20) if R else 0), top + rows * ch + 10), (40, 34, 28))
    if R:
        S.paste(R, (10, 6))
    dr = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        x, y = 10 + (i % cols) * cw, top + 10 + (i // cols) * ch
        p = os.path.join(icon_dir, n + '.webp')
        if not os.path.exists(p):
            continue
        ic = Image.open(p).convert('RGBA')
        for sz, ox in ((48, 0), (96, 56)):
            dr.rectangle([x + ox - 2, y - 2, x + ox + sz + 1, y + sz + 1], fill=(26, 20, 14), outline=(96, 76, 50))
            r_ = ic.resize((sz, sz), Image.LANCZOS)
            S.paste(r_, (x + ox, y), r_)
        dr.text((x, y + 99), f'{n} {os.path.getsize(p) / 1000:.1f}K', fill=(220, 200, 160))
    S.save(path)

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    raw, out, samples, sheet_p, ref = '/tmp/icons_raw', os.path.join(ROOT, 'rpg', 'icons'), 96, None, None
    names = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--raw':
            raw = argv[i + 1]; i += 2
        elif a == '--out':
            out = argv[i + 1]; i += 2
        elif a == '--samples':
            samples = int(argv[i + 1]); i += 2
        elif a == '--sheet':
            sheet_p = argv[i + 1]; i += 2
        elif a == '--ref':
            ref = argv[i + 1]; i += 2
        else:
            if a != '--post-only':
                names.append(a)
            i += 1
    if not names and not sheet_p:
        names = list(ICONS)
    os.makedirs(raw, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    for n in names:
        png = os.path.join(raw, n + '.png')
        if '--post-only' not in argv:
            render_icon(n, png, samples)
        post(png, os.path.join(out, n + '.webp'))
        print('ICON', n, os.path.getsize(os.path.join(out, n + '.webp')))
    if sheet_p:
        extra = sorted(f[:-5] for f in os.listdir(out) if f.endswith('.webp') and f[:-5] not in ICONS)
        sheet(out, sheet_p, list(ICONS) + extra, ref)


if __name__ == '__main__':
    main()
