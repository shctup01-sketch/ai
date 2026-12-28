# market.blend 를 게임 카메라로 찍는다 (Blender Cycles, 마을을 찍은 방식과 같은 빛).  python3 shoot.py <dir> <out prefix> <all|ground|props> [samples] [x0 z0 x1 z1] [px/m]
import sys, os, json, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from region import *
D, PRE, MODE = sys.argv[1:4]; SMP = int(sys.argv[4]) if len(sys.argv) > 4 else 48; BOX = [float(v) for v in sys.argv[5:9]] if len(sys.argv) > 8 else [X0, Z0, X1, Z1]; PPM = float(sys.argv[9]) if len(sys.argv) > 9 else 26.83 * 1.5
bpy.ops.wm.open_mainfile(filepath=os.path.join(D, 'market.blend')); sc = bpy.context.scene; PITCH = 0.5; SP, CP = math.sin(PITCH), math.cos(PITCH); CX, CZ = (X0 + X1) / 2, (Z0 + Z1) / 2
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.60, 0.70, 1); bg.inputs[1].default_value = 0.95
def sun(v, e, a, c): o = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(o); o.rotation_euler = Vector(v).normalized().to_track_quat('Z', 'Y').to_euler(); o.data.energy = e; o.data.angle = math.radians(a); o.data.color = c
sun((-18.4, 1.41, 22), 4.0, 2.5, (1.0, 0.90, 0.76)); sun((10, 4, 9), 0.4, 20, (0.66, 0.73, 0.86))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0); cam.data.clip_end = 900; back = Vector((0, -CP, SP)); up = Vector((0, SP, CP))
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SMP; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.filter_width = 1.1; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = float(os.environ.get('EXPO', '0.0')); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
def shoot(x0, y0, x1, y1, out):                          # x: m, y: 화면 아래쪽 m (z*SP - h*CP)
    w, h = x1 - x0, y1 - y0; sc.render.resolution_x = round(w * PPM); sc.render.resolution_y = round(h * PPM); cam.data.ortho_scale = max(w, h); v = -((y0 + y1) / 2 - CZ * SP); cam.location = Vector(((x0 + x1) / 2 - CX, 0, 0)) + up * v + back * 300; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
obs = [o for o in sc.objects if o.type == 'MESH' and o.name != 'ground']
if MODE in ('all', 'ground'):
    if MODE == 'ground':
        for o in obs: o.visible_camera = o.name.startswith(('grass', 'planks', 'rug'))
    shoot(BOX[0], BOX[1] * SP, BOX[2], BOX[3] * SP, PRE + '.png')
else:                                                     # 물건마다 따로 (게임이 캐릭터와 앞뒤를 가려 그리게)
    PL = json.load(open(D + '/place.json')); meta = {}; bpy.data.objects.remove(bpy.data.objects['ground'])
    for o in obs: o.hide_render = True
    for p in PL:
        if not p['solid'] and not p.get('top'): continue
        o = bpy.data.objects[p['n']]; o.hide_render = False; B = [o.matrix_world @ v.co for v in o.data.vertices]; xs = [q.x + CX for q in B]; ys = [(CZ - q.y) * SP - q.z * CP for q in B]; m = 3 / PPM; b = [min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m]; b[0] = math.floor(b[0] * PPM) / PPM; b[1] = math.floor(b[1] * PPM) / PPM; b[2] = math.ceil(b[2] * PPM) / PPM; b[3] = math.ceil(b[3] * PPM) / PPM
        shoot(*b, PRE + p['n'] + '.png'); meta[p['n']] = b; o.hide_render = True
    json.dump(meta, open(PRE + 'meta.json', 'w'))
