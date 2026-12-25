# Realistic re-render, step 2 (Blender, bpy): render every job of one chunk exported by expreal.js.
#   python3 realrender.py <realout dir> <chunk id|all> [samples]
# Same camera and framing as exp.js (ortho, PITCH, world px -> metres), path traced, film transparent; writes <dir>/png/<job name>.png at
# texture scale (TQ px per world px, no supersampling). Ground: photoreal surfaces + grass (realground.py). Materials: the painted maps
# kept as the large picture, with relief from their painted bump maps, grime in the crevices, worn edges, moss/damp on stone, roughness breakup.
import bpy, sys, os, json, math, time
from mathutils import Vector, Matrix
DIR = sys.argv[1]; CH = sys.argv[2]; SMP = int(sys.argv[3]) if len(sys.argv) > 3 else 24
J = json.load(open(os.path.join(DIR, 'jobs.json'))); M = J['meta']; SP, CP = math.sin(M['PITCH']), math.cos(M['PITCH']); PPM = M['PPM']; TQ = M['TQ']
os.environ.setdefault('RG_DIR', DIR); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import realground
PNG = os.path.join(DIR, 'png'); os.makedirs(PNG, exist_ok=True)
import re
def kind_of(name):
    n = name.split('__')[0].lower()
    if re.search(r'cobble|flag|pav', n): return 'cobble'
    if re.search(r'shingle|slate|roof|thatch|tile', n): return 'roof'
    if re.search(r'stone|wall|brick|ashlar|rock|rubble', n): return 'stone'
    if re.search(r'plank|board|wood|bark|log|beam|timber', n): return 'wood'
    if re.search(r'plaster|daub|render|lime', n): return 'plaster'
    if re.search(r'straw|hay|reed', n): return 'straw'
    return None
KP = {'stone': (1.0, 0.045, 0.16), 'roof': (1.0, 0.06, 0.14), 'wood': (0.75, 0.02, 0.12), 'plaster': (0.35, 0.01, 0.10), 'ground': (0.5, 0.03, 0.10), 'cobble': (0.7, 0.03, 0.14), 'straw': (0.8, 0.03, 0.12), None: (0.55, 0.025, 0.08)}
def bump_image(m):
    """the occlusion-slot image (our painted bump map) as a height socket, or None"""
    N = m.node_tree.nodes
    for n in N:
        if n.type == 'TEX_IMAGE' and n.image:
            for l in n.outputs['Color'].links:
                t = l.to_node
                hops = [t] + ([ll.to_node for ll in t.outputs[0].links] if t.type == 'SEPARATE_COLOR' else [])
                if any(h.type == 'GROUP' and 'Occlusion' in h.inputs for h in hops):
                    n.image.colorspace_settings.name = 'Non-Color'; return n.outputs['Color']
    return None
def foliage(m):
    # leaf cards: the grime/relief pass is made for solid surfaces. On thin alpha-cut cards the luminance bump tips the normals away from
    # the light and the canopy renders black; leaves instead get no bump and pass some light through (backlit leaves glow)
    if not m.use_nodes: return
    nt = m.node_tree; N, L = nt.nodes, nt.links
    bs = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None)
    if bs is None or out is None: return
    for n in N:
        if n.type == 'TEX_IMAGE': n.interpolation = 'Cubic'
    bs.inputs['Roughness'].default_value = 0.7; bs.inputs['Specular IOR Level'].default_value = 0.3
    src = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].links else None
    tl = N.new('ShaderNodeBsdfTranslucent')
    if src is not None: L.new(src, tl.inputs['Color'])
    else: tl.inputs['Color'].default_value = bs.inputs['Base Color'].default_value
    mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.3
    surf = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else bs.outputs[0]
    # keep the alpha cut: the principled BSDF carries it, so mix the translucent part inside that cut
    tr = N.new('ShaderNodeBsdfTransparent'); amx = N.new('ShaderNodeMixShader')
    al = bs.inputs['Alpha'].links[0].from_socket if bs.inputs['Alpha'].links else None
    L.new(surf, mx.inputs[1]); L.new(tl.outputs[0], mx.inputs[2])
    if al is not None:
        L.new(al, amx.inputs[0]); L.new(tr.outputs[0], amx.inputs[1]); L.new(mx.outputs[0], amx.inputs[2]); L.new(amx.outputs[0], out.inputs['Surface'])
    else: L.new(mx.outputs[0], out.inputs['Surface'])
def upgrade(m):
    if not m.use_nodes: return
    nt = m.node_tree; N, L = nt.nodes, nt.links
    bs = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is None: return
    kind = kind_of(m.name); kp = KP.get(kind, KP[None])
    for n in N:
        if n.type == 'TEX_IMAGE': n.interpolation = 'Cubic'
    # the existing colour feed (texture / vertex colour / flat colour)
    src = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].links else None
    if src is None:
        rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = bs.inputs['Base Color'].default_value; src = rgb.outputs[0]
    tc = N.new('ShaderNodeTexCoord')
    # world-space noise fields (object coords == world here: meshes are baked in place)
    def noise(scale, detail=6, rough=0.6):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
        L.new(tc.outputs['Object'], n.inputs['Vector']); return n
    n_big, n_mid, n_fine = noise(0.35, 4), noise(2.2, 8), noise(14.0, 10, 0.7)
    vor = N.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 9.0; L.new(tc.outputs['Object'], vor.inputs['Vector'])
    # grime: ambient occlusion (crevices, corners, contact) darkens and browns the albedo
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.35; ao.samples = 8
    aor = N.new('ShaderNodeMapRange'); L.new(ao.outputs['AO'], aor.inputs['Value']); aor.inputs['From Min'].default_value = 0.15; aor.inputs['From Max'].default_value = 0.95
    geo = N.new('ShaderNodeNewGeometry')
    # dirt colour mixed in by AO and the large noise
    dirt = N.new('ShaderNodeMix'); dirt.data_type = 'RGBA'; dirt.blend_type = 'MULTIPLY'
    dirt.inputs['B'].default_value = (0.42, 0.34, 0.25, 1)
    fac = N.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(aor.outputs['Result'], inv.inputs[1])
    L.new(inv.outputs[0], fac.inputs[0]); fac.inputs[1].default_value = 0.85
    big = N.new('ShaderNodeMapRange'); L.new(n_big.outputs['Fac'], big.inputs['Value']); big.inputs['From Min'].default_value = 0.35; big.inputs['From Max'].default_value = 0.7; big.inputs['To Min'].default_value = 0.0; big.inputs['To Max'].default_value = 0.45
    fsum = N.new('ShaderNodeMath'); fsum.operation = 'ADD'; fsum.use_clamp = True; L.new(fac.outputs[0], fsum.inputs[0]); L.new(big.outputs['Result'], fsum.inputs[1])
    L.new(fsum.outputs[0], dirt.inputs['Factor']); L.new(src, dirt.inputs['A'])
    # tonal breakup: mid noise varies value a little (no two stones/planks identical)
    var = N.new('ShaderNodeMix'); var.data_type = 'RGBA'; var.blend_type = 'MULTIPLY'; L.new(dirt.outputs['Result'], var.inputs['A'])
    vr = N.new('ShaderNodeMapRange'); L.new(n_mid.outputs['Fac'], vr.inputs['Value']); vr.inputs['To Min'].default_value = 0.78; vr.inputs['To Max'].default_value = 1.12
    cmb = N.new('ShaderNodeCombineColor'); [L.new(vr.outputs['Result'], cmb.inputs[i]) for i in range(3)]
    L.new(cmb.outputs[0], var.inputs['B']); var.inputs['Factor'].default_value = 1.0
    col = var.outputs['Result']
    n_grit = noise(48.0, 4, 0.8)
    gr = N.new('ShaderNodeMapRange'); L.new(n_grit.outputs['Fac'], gr.inputs['Value']); gr.inputs['To Min'].default_value = 1.0 - kp[2]; gr.inputs['To Max'].default_value = 1.0 + kp[2] * 0.6
    gc = N.new('ShaderNodeCombineColor'); [L.new(gr.outputs['Result'], gc.inputs[i]) for i in range(3)]
    gm = N.new('ShaderNodeMix'); gm.data_type = 'RGBA'; gm.blend_type = 'MULTIPLY'; gm.inputs['Factor'].default_value = 1.0; L.new(col, gm.inputs['A']); L.new(gc.outputs[0], gm.inputs['B']); col = gm.outputs['Result']
    if kind == 'plaster':
        # rain streaks and damp stains running down the wall, darker near the ground
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 3.0, 0.25); L.new(tc.outputs['Object'], mp.inputs['Vector'])
        st = N.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 4.0; st.inputs['Detail'].default_value = 8; L.new(mp.outputs[0], st.inputs['Vector'])
        sr = N.new('ShaderNodeMapRange'); L.new(st.outputs['Fac'], sr.inputs['Value']); sr.inputs['From Min'].default_value = 0.5; sr.inputs['From Max'].default_value = 0.75; sr.inputs['To Min'].default_value = 0.0; sr.inputs['To Max'].default_value = 0.45
        sm = N.new('ShaderNodeMix'); sm.data_type = 'RGBA'; sm.blend_type = 'MULTIPLY'; L.new(sr.outputs['Result'], sm.inputs['Factor']); L.new(col, sm.inputs['A']); sm.inputs['B'].default_value = (0.45, 0.40, 0.32, 1); col = sm.outputs['Result']
    if kind == 'ground':
        # the ground art is coarse (about 8 px per metre): keep its colour as the large picture, add dirt, pebbles and ruts at full detail
        pv = N.new('ShaderNodeTexVoronoi'); pv.inputs['Scale'].default_value = 22.0; L.new(tc.outputs['Object'], pv.inputs['Vector'])
        pr = N.new('ShaderNodeMapRange'); L.new(pv.outputs['Distance'], pr.inputs['Value']); pr.inputs['From Min'].default_value = 0.0; pr.inputs['From Max'].default_value = 0.35; pr.inputs['To Min'].default_value = 0.55; pr.inputs['To Max'].default_value = 1.0
        pc = N.new('ShaderNodeCombineColor'); [L.new(pr.outputs['Result'], pc.inputs[i]) for i in range(3)]
        pm = N.new('ShaderNodeMix'); pm.data_type = 'RGBA'; pm.blend_type = 'MULTIPLY'; pm.inputs['Factor'].default_value = 0.6; L.new(col, pm.inputs['A']); L.new(pc.outputs[0], pm.inputs['B']); col = pm.outputs['Result']
        gn = noise(7.0, 10, 0.75); gnr = N.new('ShaderNodeMapRange'); L.new(gn.outputs['Fac'], gnr.inputs['Value']); gnr.inputs['To Min'].default_value = 0.7; gnr.inputs['To Max'].default_value = 1.2
        gnc = N.new('ShaderNodeCombineColor'); [L.new(gnr.outputs['Result'], gnc.inputs[i]) for i in range(3)]
        gnm = N.new('ShaderNodeMix'); gnm.data_type = 'RGBA'; gnm.blend_type = 'MULTIPLY'; gnm.inputs['Factor'].default_value = 1.0; L.new(col, gnm.inputs['A']); L.new(gnc.outputs[0], gnm.inputs['B']); col = gnm.outputs['Result']
    # moss / damp on upward-facing stone and ground, in the hollows
    if kind in ('stone', 'roof', 'cobble', 'ground'):
        up = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], up.inputs[0])
        upm = N.new('ShaderNodeMapRange'); L.new(up.outputs['Z'], upm.inputs['Value']); upm.inputs['From Min'].default_value = 0.55; upm.inputs['From Max'].default_value = 0.95
        mz = N.new('ShaderNodeMapRange'); L.new(n_mid.outputs['Fac'], mz.inputs['Value']); mz.inputs['From Min'].default_value = 0.52; mz.inputs['From Max'].default_value = 0.66
        mf = N.new('ShaderNodeMath'); mf.operation = 'MULTIPLY'; L.new(upm.outputs['Result'], mf.inputs[0]); L.new(mz.outputs['Result'], mf.inputs[1])
        mf2 = N.new('ShaderNodeMath'); mf2.operation = 'MULTIPLY'; L.new(mf.outputs[0], mf2.inputs[0]); L.new(inv.outputs[0], mf2.inputs[1])
        mf3 = N.new('ShaderNodeMath'); mf3.operation = 'MULTIPLY_ADD'; L.new(mf2.outputs[0], mf3.inputs[0]); mf3.inputs[1].default_value = 0.9; L.new(mf.outputs[0], mf3.inputs[2])
        mf4 = N.new('ShaderNodeMath'); mf4.operation = 'MULTIPLY'; mf4.use_clamp = True; L.new(mf3.outputs[0], mf4.inputs[0]); mf4.inputs[1].default_value = 0.55
        moss = N.new('ShaderNodeMix'); moss.data_type = 'RGBA'; moss.blend_type = 'MIX'; L.new(col, moss.inputs['A']); moss.inputs['B'].default_value = (0.10, 0.12, 0.05, 1); L.new(mf4.outputs[0], moss.inputs['Factor']); col = moss.outputs['Result']
    # worn edges: convex edges (pointiness) catch a lighter, dusty tone
    pe = N.new('ShaderNodeMapRange'); L.new(geo.outputs['Pointiness'], pe.inputs['Value']); pe.inputs['From Min'].default_value = 0.52; pe.inputs['From Max'].default_value = 0.62
    pf = N.new('ShaderNodeMath'); pf.operation = 'MULTIPLY'; L.new(pe.outputs['Result'], pf.inputs[0]); L.new(n_fine.outputs['Fac'], pf.inputs[1])
    edge = N.new('ShaderNodeMix'); edge.data_type = 'RGBA'; edge.blend_type = 'SCREEN'; L.new(col, edge.inputs['A']); edge.inputs['B'].default_value = (0.30, 0.27, 0.22, 1); L.new(pf.outputs[0], edge.inputs['Factor'])
    L.new(edge.outputs['Result'], bs.inputs['Base Color'])
    # roughness breakup; damp hollows a bit glossier
    rr = N.new('ShaderNodeMapRange'); L.new(n_mid.outputs['Fac'], rr.inputs['Value']); rr.inputs['To Min'].default_value = 0.62; rr.inputs['To Max'].default_value = 0.95
    rd = N.new('ShaderNodeMath'); rd.operation = 'MULTIPLY_ADD'; L.new(aor.outputs['Result'], rd.inputs[0]); rd.inputs[1].default_value = 0.25; L.new(rr.outputs['Result'], rd.inputs[2])
    rdm = N.new('ShaderNodeMath'); rdm.operation = 'SUBTRACT'; rdm.use_clamp = True; L.new(rd.outputs[0], rdm.inputs[0]); rdm.inputs[1].default_value = 0.2
    if not bs.inputs['Roughness'].links: L.new(rdm.outputs[0], bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = 0.4
    # surface relief: the art's own luminance as height (stones, tiles, planks pop), plus fine pitting
    lum = N.new('ShaderNodeRGBToBW'); L.new(src, lum.inputs[0])
    hb = bump_image(m)   # the painted bump map (exported in the occlusion slot) is the better height
    hsock = hb if hb is not None else lum.outputs[0]
    b1 = N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value = kp[0]; b1.inputs['Distance'].default_value = kp[1]; L.new(hsock, b1.inputs['Height'])
    hf = N.new('ShaderNodeMath'); hf.operation = 'MULTIPLY_ADD'; L.new(vor.outputs['Distance'], hf.inputs[0]); hf.inputs[1].default_value = 0.4; L.new(n_fine.outputs['Fac'], hf.inputs[2])
    b2 = N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value = 0.22; b2.inputs['Distance'].default_value = 0.01; L.new(hf.outputs[0], b2.inputs['Height']); L.new(b1.outputs['Normal'], b2.inputs['Normal'])
    if bs.inputs['Normal'].links: L.new(bs.inputs['Normal'].links[0].from_socket, b1.inputs['Normal'])
    if kind == 'ground':
        b3 = N.new('ShaderNodeBump'); b3.inputs['Strength'].default_value = 0.8; b3.inputs['Distance'].default_value = 0.03; L.new(pr.outputs['Result'], b3.inputs['Height']); L.new(b2.outputs['Normal'], b3.inputs['Normal']); L.new(b3.outputs['Normal'], bs.inputs['Normal'])
    else:
        L.new(b2.outputs['Normal'], bs.inputs['Normal'])
    # glowing bits stay glowing
    em = bs.inputs['Emission Color'].default_value
    if bs.inputs['Emission Strength'].default_value > 0 and (sum(em[:3]) > 0.05 or bs.inputs['Emission Color'].links): bs.inputs['Emission Strength'].default_value *= 1.5



# ---------------- scene ----------------
# ---- sculpted props: a vill2 prop group (tagged with the function that built it) is swapped for a scanned-quality model ----
PROPDIR = os.environ.get('PROPDIR') or (os.path.join(DIR, 'props') if os.path.isdir(os.path.join(DIR, 'props')) else '')
def _lib(fn):
    """name -> list of model files (PROPDIR/<fn>*.glb)"""
    if not PROPDIR: return []
    return sorted(os.path.join(PROPDIR, f) for f in os.listdir(PROPDIR) if f.endswith('.glb') and (f[:-4] == fn or f.startswith(fn + '_')))
_LIBC = {}
def lib_objs(path):
    if path in _LIBC: return _LIBC[path]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH']
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
    gain = PROP_GAIN.get(os.path.basename(path)[:-4], 1.0)
    if gain != 1.0:   # very dark bark/iron reads as a black hole at sprite size: lift the albedo a little
        for o in ms:
            for sl in o.material_slots:
                m = sl.material
                if not m or not m.use_nodes or m.get('gain'): continue
                bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if not bs or not bs.inputs['Base Color'].links: continue
                src = bs.inputs['Base Color'].links[0].from_socket; hs = m.node_tree.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = gain
                m.node_tree.links.new(src, hs.inputs['Color']); m.node_tree.links.new(hs.outputs['Color'], bs.inputs['Base Color']); m['gain'] = gain
    _LIBC[path] = (ms, lo, hi); return _LIBC[path]
PROP_GAIN = {'woodpile': 1.25}
def swap_props(sc, ch, obj):
    _LIBC.clear(); n = 0; seen = set()
    # every unit's props, not just this chunk's: a tile in another chunk still gets the prop's shadow, and it must be the new model's
    for j in [j for c in J['chunks'] for j in c['jobs']]:
        for pr in j.get('props') or []:
            files = _lib(pr['fn'])
            if not files or not pr['ids'] or pr['ids'][0] in seen or not any(obj.get(g) for g in pr['ids']): continue
            seen.add(pr['ids'][0])
            ms, lo, hi = lib_objs(files[sum(map(ord, j['name'])) % len(files)])
            ex, ey, ez = hi - lo
            (l0, l1), gs = pr['local'], pr['scale']
            sx, sy, sz = (l1[0] - l0[0]) * gs[0], (l1[1] - l0[1]) * gs[1], (l1[2] - l0[2]) * gs[2]   # three local: x, y up, z
            if sy <= 0.01 or ex <= 0 or ez <= 0: continue
            rot90 = (sx > 1.15 * sz and ey > 1.15 * ex) or (sz > 1.15 * sx and ex > 1.15 * ey)
            fx, fy = (ey, ex) if rot90 else (ex, ey)
            k = sy / ez; k = min(k, 1.3 * sx / fx, 1.3 * sz / fy) if sx > 0.05 and sz > 0.05 else k   # uniform: never stretched
            th = pr['ry']; c, s_ = math.cos(th), math.sin(th)
            lcx, lcz = (l0[0] + l1[0]) / 2 * gs[0], (l0[2] + l1[2]) / 2 * gs[2]
            px, py, pz = pr['pos']; X = px + c * lcx + s_ * lcz; Zt = pz - s_ * lcx + c * lcz   # three frame, rotation about Y
            base = Vector((X, -Zt, py + l0[1] * gs[1]))
            R = Matrix.Rotation(th + (math.pi / 2 if rot90 else 0), 4, 'Z'); S = Matrix.Scale(k, 4)
            T0 = Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
            W = Matrix.Translation(base) @ R @ S @ T0
            copies = []
            for o in ms:
                cpy = o.copy(); cpy.matrix_world = W @ o.matrix_world; sc.collection.objects.link(cpy); copies.append(cpy)
            if pr['fn'] == 'brazier':
                bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.36 * k * max(ex, ey), fill_type='NGON', location=W @ Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + 0.86 * ez)))
                coal = bpy.context.active_object; cm = bpy.data.materials.get('coals') or _coal_mat(); coal.data.materials.append(cm); copies.append(coal)
                bpy.ops.object.light_add(type='POINT', location=coal.location + Vector((0, 0, 0.25))); L = bpy.context.active_object; L.data.energy = 60; L.data.color = (1.0, 0.55, 0.22); L.data.shadow_soft_size = 0.15
            for gid in pr['ids']:
                for o in obj.get(gid, []): o.hide_render = True
                obj[gid] = []
            obj[pr['ids'][0]] = copies; n += 1
    if n: print('swapped props', n, flush=True)
def _coal_mat():
    m = bpy.data.materials.new('coals'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; bs = N['Principled BSDF']
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14; nz.inputs['Detail'].default_value = 8
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.02, 0.012, 0.01, 1); ramp.color_ramp.elements[1].position = 0.7; ramp.color_ramp.elements[1].color = (1.0, 0.22, 0.025, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 3.5
    bs.inputs['Base Color'].default_value = (0.03, 0.025, 0.02, 1); bs.inputs['Roughness'].default_value = 0.9; return m

def setup(ch):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=os.path.join(DIR, 'c%d.glb' % ch['id']))
    obj = {}
    for o in sc.objects:
        if o.type == 'MESH':
            k = o.name.split('.')[0]
            if k.startswith('o') and k[1:].isdigit(): obj.setdefault(int(k[1:]), []).append(o)
    for m in list(bpy.data.materials):
        if m.node_tree and m.users: (foliage if m.blend_method == 'CLIP' or m.name.startswith(('Leaves', 'Flowers')) else upgrade)(m)
    swap_props(sc, ch, obj)
    # flat decals (rugs, path patches) sit exactly on the floor in the source and win there by polygon offset: lift them a hair
    for os_ in obj.values():
        for o in os_:
            if o.dimensions.z < 0.012 and max(o.dimensions.x, o.dimensions.y) > 0.05: o.location.z += 0.004
    # ground quad (engine X, y, Z, u, v) -> blender (X, -Z, y)
    G = J['ground']; me = bpy.data.meshes.new('ground'); vs = [(g[0], -g[2], g[1]) for g in G]
    tris = [(0, 2, 1), (2, 3, 1)] if len(vs) == 4 else [(i, i + 1, i + 2) for i in range(0, len(vs), 3)]
    me.from_pydata(vs, [], tris)
    if me.polygons[0].normal.z < 0: me.flip_normals()
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices: uv.data[li].uv = (G[me.loops[li].vertex_index][3], G[me.loops[li].vertex_index][4])
    gimg = bpy.data.images.load(os.path.join(DIR, 'ground_base.png'))
    gmat = bpy.data.materials.new('groundbase'); gmat.use_nodes = True; t = gmat.node_tree.nodes.new('ShaderNodeTexImage'); t.image = gimg
    me.materials.append(gmat); gobj = bpy.data.objects.new('ground', me); sc.collection.objects.link(gobj)
    # grass over this chunk's ground (world px rect -> engine metres at y = 0)
    x0, y0, x1, y1 = ch['rect']; X0, TOP = M['X0'], M['TOP']
    view = {'x0': X0 + x0 / PPM, 'x1': X0 + x1 / PPM, 'v1': TOP - y0 / PPM, 'v0': TOP - y1 / PPM}
    em = realground.install(sc, gobj, view, SP, float(os.environ.get('GDENS', '220')))
    # sun (three scene frame -> engine frame: rotate by -YAW about y) -> blender
    s = Vector(J['sun']); c, sn = math.cos(-M['YAW']), math.sin(-M['YAW']); e = Vector((s.x * c + s.z * sn, s.y, -s.x * sn + s.z * c))
    sdir = Vector((e.x, -e.z, e.y)).normalized()
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.50, 0.60, 0.78, 1); bg.inputs[1].default_value = float(os.environ.get('SKY', '2.4'))
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = sdir.to_track_quat('Z', 'Y').to_euler()
    sun.data.energy = float(os.environ.get('SUN', '4.2')); sun.data.angle = math.radians(2.5); sun.data.color = (1.0, 0.94, 0.84)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
    cam.rotation_euler = (math.pi / 2 - M['PITCH'], 0, 0); cam.data.clip_start = 1; cam.data.clip_end = 1500
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SMP; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.04
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.transparent_max_bounces = int(os.environ.get('TRB', '96')); sc.render.use_persistent_data = True
    try: sc.view_settings.view_transform = os.environ.get('VT', 'Khronos PBR Neutral'); sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0'))
    except Exception: sc.view_settings.view_transform = 'Filmic'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
    return sc, obj, gobj, em, cam

_HM = []
def holdmat():
    # depth-only like three's DEPTH material (front faces only): front faces cut a hole, back faces let what's behind through
    try:
        if _HM and _HM[0].name in bpy.data.materials: return _HM[0]
    except ReferenceError: pass   # the previous chunk's file reset freed it
    m = bpy.data.materials.new('HOLD'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); hd = nt.nodes.new('ShaderNodeHoldout'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); geo = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(geo.outputs['Backfacing'], mx.inputs[0]); nt.links.new(hd.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    _HM[:] = [m]; return m
SWAP = []
_BB = {}
def intruders(obj, camset):
    # a neighbour that pokes into the sprite (a bush through a barrel, a shed post through a cart) seals part of it off from all light and it
    # renders pure black. Those neighbours keep out of this sprite's lighting; everything else still shades it (tree shade, walls)
    import numpy as np
    if _BB.get('obj') is not obj:
        ids, lo, hi = [], [], []
        for i, os_ in obj.items():
            for o in os_:
                if o.type != 'MESH': continue
                cs = np.array([tuple(o.matrix_world @ Vector(c)) for c in o.bound_box]); ids.append(i); lo.append(cs.min(0)); hi.append(cs.max(0))
        _BB.clear(); _BB.update(obj=obj, ids=np.array(ids), lo=np.array(lo), hi=np.array(hi))
    I, LO, HI = _BB['ids'], _BB['lo'], _BB['hi']
    if not len(I): return set()
    sub = np.isin(I, list(camset))
    if not sub.any(): return set()
    SL, SH = LO[sub] + 0.02, HI[sub] - 0.02
    out = set()
    oth = np.nonzero(~sub)[0]
    for k in range(0, len(oth), 4096):
        o = oth[k:k + 4096]
        hit = ((LO[o][:, None, :] < SH[None]) & (HI[o][:, None, :] > SL[None])).all(-1).any(1)
        out.update(I[o][hit].tolist())
    return out
def fill_black(path):
    # the ground sealed inside a closed footprint (a house, a well, a mill) gets no light at all and renders pure black; the sprite covers it
    # in the game, but any edge that peeks out must read as deep contact shade, not a hole: refill from the nearest lit ground, darkened
    import numpy as np
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    im = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32); rgb = im[..., :3]
    blk = (rgb.max(-1) < 14) & (im[..., 3] > 0)
    if not blk.any() or blk.all(): return
    _, (iy, ix) = distance_transform_edt(blk, return_indices=True)
    fill = gaussian_filter(rgb[iy, ix], (6, 6, 0)) * 0.42
    k = gaussian_filter(blk.astype(np.float32), 1.5)[..., None]
    rgb[:] = rgb * (1 - k) + fill * k
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(path)
def black_frac(path):
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGBA')); m = a[..., 3] > 128
    return float(((a[..., :3].max(-1) < 14) & m).sum()) / max(1, int(m.sum()))
UNIT = lambda j: j['kind'] not in ('tile', 'walls', 'roof', 'int', 'doorC', 'doorO')
def render_job(sc, obj, gobj, em, cam, j, solo=False):
    out = os.path.join(PNG, j['name'] + '.png')
    if os.path.exists(out) and not os.environ.get('FORCE') and not solo: return False
    camset = set(j['cam']) | (set(j['hold']) if os.environ.get('NOHOLD') else set()); hold = set() if os.environ.get('NOHOLD') else set(j['hold']) - camset;
    if os.environ.get('PLUS'): camset |= set(J2[os.environ['PLUS']]['cam'])
    noshadow = (set(j.get('shell', [])) | set(J2.get(j['name'][:-4] + '_doorC', {}).get('cam', []))) if j['kind'] == 'int' else set()
    if os.environ.get('SOLO') or solo: noshadow = set(obj) - camset
    if os.environ.get('NOSELF'): noshadow = set(obj)
    if j['kind'] not in ('tile', 'walls', 'roof', 'int', 'doorC', 'doorO'):
        itr = intruders(obj, camset); noshadow = noshadow | itr
        if os.environ.get('DBG'):
            import numpy as np
            sub = np.isin(_BB['ids'], list(camset)); c = (_BB['lo'][sub].min(0) + _BB['hi'][sub].max(0)) / 2; ext = (_BB['hi'][sub].max(0) - _BB['lo'][sub].min(0))
            d = np.maximum(0, np.maximum(_BB['lo'] - c, c - _BB['hi'])).max(1); near = np.argsort(d)[:15]
            print('DBG intruders', len(itr), 'centre', c.round(2), 'ext', ext.round(2))
            for k in near: print('  near', _BB['ids'][k], [o.name for o in obj[_BB['ids'][k]]][:1], 'dist', round(float(d[k]), 3), (_BB['hi'][k] - _BB['lo'][k]).round(2), 'in' if _BB['ids'][k] in itr else '', 'cam' if _BB['ids'][k] in camset else '')
    for i, os_ in obj.items():
        for o in os_:
            vc, vs = i in camset or i in hold, i not in noshadow   # only touch what changes: every write re-syncs the object in Cycles
            if o.visible_camera != vc: o.visible_camera = vc
            if o.visible_shadow != vs: o.visible_shadow = vs
            if i in hold: SWAP.append((o, [sl.material for sl in o.material_slots])); [setattr(sl, 'material', holdmat()) for sl in o.material_slots]
    if os.environ.get('DBG'): print('DBG', j['name'], 'cam found', sum(len(obj.get(i, [])) for i in camset), 'of', len(camset), 'hold found', sum(len(obj.get(i, [])) for i in hold), flush=True)
    g_ = bool(j.get('ground'))
    try: em.name
    except (ReferenceError, AttributeError): em = None
    if not g_ and em is not None:   # sprites never see the turf: drop the scatter once the chunk's tiles are done (it is re-synced on every render otherwise)
        bpy.data.objects.remove(em); em = None
    for o_, a_ in ((gobj, 'visible_camera'), (em, 'visible_camera'), (em, 'visible_shadow')):
        if o_ is None: continue
        if getattr(o_, a_) != g_: setattr(o_, a_, g_)  # the turf only shades the ground; sprites standing on it would get blotched at the base
    w, h = j['w'], j['h']; X0, TOP = M['X0'], M['TOP']
    xc = X0 + (j['x'] + w / 2) / PPM; vc = TOP - (j['y'] + h / 2) / PPM
    up = Vector((0, SP, CP)); back = Vector((0, -CP, SP)); cam.location = Vector((xc, 0, 0)) + up * vc + back * 600
    cam.data.ortho_scale = max(w, h) / PPM; sc.render.resolution_x = max(1, round(w * TQ)); sc.render.resolution_y = max(1, round(h * TQ))
    small = w * h * TQ * TQ < 400 * 400
    # small sprites: 2x supersampled, no denoiser (it smears thin blades), then a clean Lanczos downsample
    sc.cycles.use_denoising = not small; sc.cycles.samples = SMP * 2 if small else SMP; sc.cycles.filter_width = 1.0
    sc.render.resolution_percentage = 200 if small else 100
    sc.render.filepath = out
    try: bpy.ops.render.render(write_still=True)
    finally:
        for o, ms in SWAP:
            for sl, m in zip(o.material_slots, ms): sl.material = m
        SWAP.clear()
    if g_: fill_black(out)
    if small:
        from PIL import Image
        im = Image.open(out); im.resize((max(1, round(w * TQ)), max(1, round(h * TQ))), Image.LANCZOS).save(out)
    if not solo and UNIT(j) and not os.environ.get('NOFALL'):
        bf = black_frac(out)
        if bf > (0.5 if j['kind'] in ('tree', 'plant') else 0.12):   # foliage is naturally dark inside the canopy   # sealed off by some neighbour: render it lit on its own (it is drawn over its neighbours anyway)
            print('BLACK', j['name'], round(bf, 2), '-> solo', flush=True); return render_job(sc, obj, gobj, em, cam, j, solo=True)
    return True

chs = J['chunks'] if CH == 'all' else [c for c in J['chunks'] if str(c['id']) in CH.split(',')]
J2 = {j['name']: j for c in J['chunks'] for j in c['jobs']}
only = set(os.environ['JOBS'].split(',')) if os.environ.get('JOBS') else None
for ch in chs:
    todo = [j for j in sorted(ch['jobs'], key=lambda j: (not j.get('ground'), j['kind'])) if (only is None or j['name'] in only) and (os.environ.get('FORCE') or not os.path.exists(os.path.join(PNG, j['name'] + '.png')))]
    if not todo and os.environ.get('DELGLB') and os.path.exists(os.path.join(DIR, 'c%d.glb' % ch['id'])):
        os.makedirs(os.path.join(DIR, 'done'), exist_ok=True); open(os.path.join(DIR, 'done', 'c%d' % ch['id']), 'w').close(); os.remove(os.path.join(DIR, 'c%d.glb' % ch['id']))
    if not todo or not os.path.exists(os.path.join(DIR, 'c%d.glb' % ch['id'])): continue
    t0 = time.time(); sc, obj, gobj, em, cam = setup(ch); print('CHUNK', ch['id'], 'setup', round(time.time() - t0), 's', len(todo), 'jobs', flush=True)
    for k, j in enumerate(todo):
        t1 = time.time(); render_job(sc, obj, gobj, em, cam, j); print('JOB', ch['id'], k, j['name'], j['kind'], round(time.time() - t1, 1), 's', flush=True)
    if os.environ.get('DELGLB') and all(os.path.exists(os.path.join(PNG, j['name'] + '.png')) for j in ch['jobs']):
        os.makedirs(os.path.join(DIR, 'done'), exist_ok=True); open(os.path.join(DIR, 'done', 'c%d' % ch['id']), 'w').close(); os.remove(os.path.join(DIR, 'c%d.glb' % ch['id']))
