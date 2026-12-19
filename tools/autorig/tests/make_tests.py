"""Build unrigged test inputs (static mesh only, no armature, no animation) like a text-to-3D tool would export.
   python3 tools/autorig/tests/make_tests.py            -> tools/autorig/tests/in/*.glb
Humanoids come from the rigged Quaternius parts in tools/charsprite (baked in rest pose, then deliberately messed up:
wrong scale, A-pose arms, facing backwards). Quads come from the farm animals in zombie/assets and a crude primitive wolf.
"""
import bpy, os, math, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../../..')); OUT = os.path.join(HERE, 'in')
CS = os.path.join(REPO, 'tools/charsprite'); os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def imp(f):
    bpy.ops.import_scene.gltf(filepath=f)


def export(name):
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', use_selection=True, export_animations=False, export_skins=False, export_morph=False)
    print('wrote', name)


def bake_static(droop=0.0, rot=0.0, scale=1.0, drop=None):
    """apply each mesh's armature at the (optionally drooped) rest pose, unparent, delete armatures"""
    for o in list(bpy.context.scene.objects):
        if o.type == 'MESH' and (o.name.startswith('Icosphere') or (drop and drop.search(o.name))): bpy.data.objects.remove(o)
    for a in [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']:
        if droop:
            for s, sg in (('l', 1), ('r', -1)):
                pb = a.pose.bones.get('upperarm_' + s)
                if pb:
                    h = a.data.bones[pb.name].head_local
                    pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(sg * math.radians(droop), 4, 'Y') @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); mw = o.matrix_world.copy()
        o.modifiers.clear(); o.data = me; o.parent = None; o.matrix_world = mw
    for a in [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']: bpy.data.objects.remove(a)
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        o.matrix_world = Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4) @ o.matrix_world
    for o in list(bpy.context.scene.objects):
        if o.type not in ('MESH',): bpy.data.objects.remove(o)


def humanoids():
    import re
    reset(); imp(f'{CS}/assets/zv_male.glb'); imp(f'{CS}/c2/Male_Ranger.gltf'); bake_static(); export('h_ranger_m')
    # female peasant (dress) in an A-pose, 40x too big and turned around
    reset(); imp(f'{CS}/assets/zv_female.glb'); imp(f'{CS}/c2/Female_Peasant.gltf'); imp(f'{CS}/c2/Hair_Long.gltf'); bake_static(droop=35, rot=math.pi, scale=40); export('h_peasant_f_apose_back')
    reset(); imp(f'{CS}/assets/zv_male.glb'); bake_static(droop=12, scale=0.6); export('h_body_m_small')


def farm():
    for n in ('pig', 'cow', 'sheep'):
        reset(); imp(f'{REPO}/zombie/assets/zv_a_{n}.glb'); bake_static(); export('q_' + n)


def colour(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1); return m


def wolf():
    """crude wolf from primitives: body, chest, neck, head + snout, ears, 4 two-part legs, a 3-part tail. Faces -Y (glTF +Z)."""
    reset(); parts = []
    mat = colour('fur', (0.45, 0.42, 0.4))
    def add(kind, loc, scl, rot=(0, 0, 0)):
        if kind == 's': bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc, rotation=rot)
        elif kind == 'c': bpy.ops.mesh.primitive_cylinder_add(vertices=12, location=loc, rotation=rot)
        else: bpy.ops.mesh.primitive_cone_add(vertices=10, location=loc, rotation=rot)
        o = bpy.context.object; o.scale = scl; o.data.materials.append(mat); parts.append(o)
    add('s', (0, 0.05, 0.72), (0.2, 0.5, 0.2))               # body
    add('s', (0, -0.3, 0.76), (0.23, 0.25, 0.25))            # chest
    add('c', (0, -0.52, 0.92), (0.11, 0.11, 0.2), (math.radians(-40), 0, 0))  # neck
    add('s', (0, -0.66, 1.05), (0.14, 0.17, 0.13))           # head
    add('s', (0, -0.84, 1.0), (0.06, 0.14, 0.06))            # snout
    for sx in (-1, 1):
        add('o', (sx * 0.08, -0.62, 1.2), (0.045, 0.045, 0.09))  # ears
        for y, z0 in ((-0.33, 0.6), (0.33, 0.6)):
            add('c', (sx * 0.12, y, z0 - 0.14), (0.055, 0.055, 0.2))   # upper leg
            add('c', (sx * 0.12, y + (0.03 if y > 0 else 0), 0.17), (0.04, 0.04, 0.18))  # lower leg
            add('s', (sx * 0.12, y - 0.04, 0.03), (0.05, 0.08, 0.035))  # paw
    for i in range(3):
        add('s', (0, 0.58 + i * 0.16, 0.68 - i * 0.07), (0.06 - i * 0.008, 0.11, 0.06 - i * 0.008))  # tail
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    export('q_wolf')


def blob():
    reset()
    mat = colour('slime', (0.3, 0.85, 0.4))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, 0, 0.4)); b = bpy.context.object; b.scale = (0.5, 0.45, 0.4); b.data.materials.append(mat)
    eye = colour('eye', (0.05, 0.05, 0.05))
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=(sx * 0.15, -0.38, 0.5)); e = bpy.context.object; e.scale = (0.06, 0.04, 0.08); e.data.materials.append(eye)
    export('b_slime')


if __name__ == '__main__':
    which = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['humanoids', 'farm', 'wolf', 'blob']
    for w in which: globals()[w]()
