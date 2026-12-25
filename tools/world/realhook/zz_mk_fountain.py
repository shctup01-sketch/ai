# forgereal hook for the market fountain: the generated model draws its falling water as dark rods and its pools as flat grey paint.
# Take the rods out and lay real water (dark, glossy, rippled) in the bowls.
import bmesh
def _fountain():
    ob = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
    bm = bmesh.new(); bm.from_mesh(ob.data)
    def rod(v):
        r = math.hypot(v.co.x, v.co.y); z = v.co.z
        return (2.45 < r < 3.2 and 1.64 < z < 2.98) or (2.66 < r < 3.3 and 2.9 < z < 3.47) or (1.3 < r < 1.9 and 3.37 < z < 4.38) or (0.95 < r < 1.3 and 5.15 < z < 6.15)
    # rod stubs left hanging from the bowl lips: loose slivers that are thin and upright
    seen = set(); thin = set()
    for v0 in bm.verts:
        if v0 in seen: continue
        st = [v0]; seen.add(v0); vs = []
        while st:
            a = st.pop(); vs.append(a)
            for e in a.link_edges:
                o = e.other_vert(a)
                if o not in seen: seen.add(o); st.append(o)
        xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]; hx = max(max(xs) - min(xs), max(ys) - min(ys)); hz = max(zs) - min(zs)
        r = math.hypot(sum(xs) / len(xs), sum(ys) / len(ys))
        if 0.9 < r < 3.3 and 1.6 < min(zs) and max(zs) < 6.3 and hx < 0.25 and hz > 1.2 * hx and hz > 0.12: thin.update(vs)
    print('fountain rods: thin verts', len(thin), flush=True)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(rod(v) or v in thin for v in f.verts)], context='FACES'); bm.to_mesh(ob.data); bm.free()
    m = bpy.data.materials.new('water'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; bs = N['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.035, 0.075, 0.08, 1); bs.inputs['Roughness'].default_value = 0.05; bs.inputs['IOR'].default_value = 1.33
    for k in ('Transmission Weight', 'Transmission'):
        if k in bs.inputs: bs.inputs[k].default_value = 0.45; break
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'SPHERICAL'; wv.inputs['Scale'].default_value = 2.6; wv.inputs['Distortion'].default_value = 3.0; wv.inputs['Detail'].default_value = 2.0; wv.inputs['Detail Scale'].default_value = 1.6
    ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 5.0; ns.inputs['Detail'].default_value = 3.0
    mx = N.new('ShaderNodeMath'); mx.operation = 'ADD'; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.22; bp.inputs['Distance'].default_value = 0.05
    L.new(tc.outputs['Object'], wv.inputs['Vector']); L.new(tc.outputs['Object'], ns.inputs['Vector']); L.new(wv.outputs['Fac'], mx.inputs[0]); L.new(ns.outputs['Fac'], mx.inputs[1]); L.new(mx.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], bs.inputs['Normal'])
    for z, r in ((1.635, 4.85), (3.36, float(os.environ.get('FW2', '2.62'))), (float(os.environ.get('FZ3', '5.14')), float(os.environ.get('FW3', '1.3'))), (6.35, 0.8)):
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=r, fill_type='NGON', location=(0, 0, z)); d = bpy.context.object; d.data.materials.append(m)
_fountain()
