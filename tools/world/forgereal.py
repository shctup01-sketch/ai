# Realistic prop pass, step 2 (Blender, bpy): path trace each forge prop exported by forgeexp.js.
#   python3 forgereal.py <exp dir> <out dir> [regex] [samples]
# Same camera as the forge (ortho, yaw 45, pitch 0.5) and the same box (<name>.json frame, metres), at 2x the game's
# 39.6 px/m like run.js, so pack scripts treat <out>/<name>.png exactly like a forge render. Materials get the town pass's
# upgrade (grime in crevices, worn edges, relief from the painted bump maps, damp on stone); lit by a low warm key and a cool
# sky like the forge lights; film transparent; the prop's own contact shadows on itself, none on a floor.
import bpy, sys, os, re, json, math, ast, time
from mathutils import Vector
EXP, OUT = sys.argv[1], sys.argv[2]; RX = re.compile(sys.argv[3] if len(sys.argv) > 3 else '.'); SMP = int(sys.argv[4]) if len(sys.argv) > 4 else 48
FPX, FSS, PITCH, YAW = 39.6, 2, 0.5, 0.7854; SP, CP = math.sin(PITCH), math.cos(PITCH)
os.makedirs(OUT, exist_ok=True)
# borrow the town pass's material upgrade (functions only: realrender.py runs a render when imported)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'town', 'realrender.py')).read(); tree = ast.parse(src)
keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in ('kind_of', 'bump_image', 'foliage', 'upgrade')) or (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'KP' for t in n.targets))]
exec(compile(ast.Module(body=keep, type_ignores=[]), 'realrender_defs', 'exec'), globals())
KP['rock'] = (1.0, float(os.environ.get('RKB', '0.09')), 0.22)
_kind0 = kind_of
def kind_of(name):   # forge material keys (T.<key>): stone blocks, rock, iron, wood, bone
    n = name.split('__')[0].lower()
    if n in ('rock', 'lava'): return 'rock'
    if re.search(r'rock|crag|cliff|boulder|cave|obsid|basalt|lava|salt|ice|marble|granite', n): return 'stone'
    if re.search(r'iron|metal|steel|bronze|gold|chain', n): return None
    if re.search(r'bone|skull', n): return 'plaster'
    return _kind0(name)
def split_bump(m):
    # three often shares one canvas between map and bumpMap: the bump copy must be its own image (it is switched to Non-Color)
    N = m.node_tree.nodes; col = {n.image.name for n in N if n.type == 'TEX_IMAGE' and n.image and any(l.to_socket.node.type in ('MIX', 'BSDF_PRINCIPLED') for l in n.outputs['Color'].links)}
    for n in N:
        if n.type == 'TEX_IMAGE' and n.image and n.image.name in col and any(l.to_node.type == 'SEPARATE_COLOR' for l in n.outputs['Color'].links): n.image = n.image.copy()
def tuned_upgrade(m):
    split_bump(m); upgrade(m)
    # metals keep their sheen: the upgrade's roughness feed is for stone and wood
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bs is not None and bs.inputs['Metallic'].default_value > 0.3:
        for l in list(bs.inputs['Roughness'].links): m.node_tree.links.remove(l)
        bs.inputs['Roughness'].default_value = 0.42
def rotsun(v):   # three scene frame -> engine frame (rotate by -yaw about y) -> blender (x, -z, y)
    c, s = math.cos(-YAW), math.sin(-YAW); e = Vector((v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)); return Vector((e.x, -e.z, e.y)).normalized()
def scene_for(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=path)
    for m in list(bpy.data.materials):
        if m.node_tree and m.users: (foliage if m.blend_method == 'CLIP' or re.match(r'(leaf|leaves|grass|fern|moss)', m.name.lower()) else tuned_upgrade)(m)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.55, 0.60, 0.70, 1); bg.inputs[1].default_value = float(os.environ.get('SKY', '1.1'))
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.rotation_euler = rotsun((-14, 22, 12)).to_track_quat('Z', 'Y').to_euler(); sun.data.energy = float(os.environ.get('SUN', '3.6')); sun.data.angle = math.radians(3); sun.data.color = (1.0, 0.90, 0.76)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN')); sc.collection.objects.link(fill)
    fill.rotation_euler = rotsun((10, 8, -6)).to_track_quat('Z', 'Y').to_euler(); fill.data.energy = float(os.environ.get('FILL', '0.5')); fill.data.angle = math.radians(20); fill.data.color = (0.66, 0.73, 0.86)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
    cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0); cam.data.clip_start = 0.1; cam.data.clip_end = 3000
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SMP; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 32
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.filter_width = 1.0
    try: sc.view_settings.view_transform = os.environ.get('VT', 'Khronos PBR Neutral'); sc.view_settings.look = 'None'; sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0'))
    except Exception: sc.view_settings.view_transform = 'Filmic'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
    return sc, cam
names = sorted(f[:-4] for f in os.listdir(EXP) if f.endswith('.glb') and RX.search(f[:-4]))
for n in names:
    out = os.path.join(OUT, n + '.png')
    if os.path.exists(out) and not os.environ.get('FORCE'): continue
    t0 = time.time(); fr = json.load(open(os.path.join(EXP, n + '.json')))['frame']; sc, cam = scene_for(os.path.join(EXP, n + '.glb'))
    hk = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'realhook', n + '.py')   # per-prop model fix-ups
    if os.path.exists(hk): exec(open(hk).read())
    x0, y0, x1, y1 = fr; w, h = x1 - x0, y1 - y0; xc = (x0 + x1) / 2; vc = -(y0 + y1) / 2
    up = Vector((0, SP, CP)); back = Vector((0, -CP, SP)); cam.location = Vector((xc, 0, 0)) + up * vc + back * 400
    cam.data.ortho_scale = max(w, h); sc.render.resolution_x = max(2, round(w * FPX * FSS)); sc.render.resolution_y = max(2, round(h * FPX * FSS))
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    print('PROP', n, sc.render.resolution_x, 'x', sc.render.resolution_y, round(time.time() - t0, 1), 's', flush=True)
    if os.environ.get('DELGLB'): os.remove(os.path.join(EXP, n + '.glb'))   # disk is tight: a rendered model is not needed again
