# 광장을 Blender Cycles 로 찍는다. 빛과 카메라는 마을을 찍을 때와 같다.
#   python3 render.py data   <field.npz> <data dir> [구역...]              바닥 자료를 미리 만든다 (따로 돌린다)
#   python3 render.py ground <data dir> <fill.json> <out dir> [구역...]     구역(50 m)마다 바닥을 찍는다: 새 물건은 그림자만 남긴다
#   python3 render.py props  -          <fill.json> <out dir>               새 물건을 하나씩 (게임이 캐릭터와 앞뒤를 가려 그리게)
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from region import *
MODE = sys.argv[1]; SECT = [tuple(map(int, a.split(','))) for a in sys.argv[4 if MODE == 'data' else 5:]] or [(i, j) for j in range(8) for i in range(8)]
SP, CP = math.sin(0.5), math.cos(0.5); SW, SH = 2042, 979; PPM = SW / SEC; OV = 14      # 구역 하나 = 2042 x 979 점 (40.84 점/m)
if MODE == 'data':
    from ground import Ground
    G = Ground(sys.argv[2]); os.makedirs(sys.argv[3], exist_ok=True)
    for i, j in SECT:
        f = f'{sys.argv[3]}/{i}_{j}'
        if os.path.exists(f + '.ok'): continue
        while len([q for q in os.listdir(sys.argv[3]) if q.endswith('.npy')]) > 12: time.sleep(1)
        r = G.section(i, j); nor = np.clip(r['nor'] * .5 + .5, 0, 1); d = {'h': r['h'], 'alb': r['alb'], 'nr': np.concatenate([nor[..., :2], r['rough'][..., None]], 2).astype(np.float16), 'al': (r['al'] * 255).astype(np.uint8), 'moss': r['moss'].astype(np.float32)}
        np.save(f + '.tmp.npy', np.array(d, dtype=object), allow_pickle=True); os.replace(f + '.tmp.npy', f + '.npy')
    sys.exit()
import bpy
from mathutils import Vector
import props as P
from props import *
import goods, fill
FILL, OUT = json.load(open(sys.argv[3])), os.path.abspath(sys.argv[4]); os.makedirs(OUT, exist_ok=True); SMP = int(os.environ.get('SMP', '96' if MODE == 'props' else '28'))
bpy.ops.wm.read_factory_settings(use_empty=True); P._TEX = textures(OUT + '/tex'); P.CENTER = (CX, CZ); sc = bpy.context.scene
wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.60, 0.70, 1); bg.inputs[1].default_value = 0.95
def sun(v, e, a, c): o = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(o); o.rotation_euler = Vector(v).normalized().to_track_quat('Z', 'Y').to_euler(); o.data.energy = e; o.data.angle = math.radians(a); o.data.color = c
sun((-18.4, 1.41, 22), 4.0, 2.5, (1.0, 0.90, 0.76)); sun((10, 4, 9), 0.4, 20, (0.66, 0.73, 0.86))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.rotation_euler = (math.pi / 2 - 0.5, 0, 0); cam.data.clip_end = 900; back = Vector((0, -CP, SP)); up = Vector((0, SP, CP))
sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SMP; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03 if MODE == 'props' else 0.04; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3 if MODE == 'props' else 2; c.glossy_bounces = 2; c.filter_width = 1.1; c.caustics_reflective = c.caustics_refractive = False; sc.render.use_persistent_data = MODE == 'props'      # 바닥에서 켜 두면 앞 구역의 그림이 남아 엉뚱한 바닥이 찍힐 때가 있다
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = -0.15 if MODE == 'ground' else 0.05; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 10; sc.render.film_transparent = True; sc.render.resolution_percentage = 100
def shoot(x0, y0, w, h, ppm, out):                       # x0: m, y0: 화면 m (z*SP - 높이*CP), w h: 점
    sc.render.resolution_x, sc.render.resolution_y = w, h; cam.data.ortho_scale = max(w, h) / ppm; cam.location = Vector((x0 + w / 2 / ppm - CX, 0, 0)) + up * -(y0 + h / 2 / ppm - CZ * SP) + back * 300; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
def make(p):
    b = B(p['n'], p['seed']); k = p['k']
    if k == 'bunting': goods.g_bunting(b, p['L'], *p['h'], p['seed'])
    elif k == 'foot': goods.g_foot(b)
    elif k == 'rug': r = b.r; rug(b, r.uniform(1.9, 2.6), r.uniform(1.1, 1.5), [(112, 52, 44), (74, 84, 88), (120, 98, 60), (84, 60, 78)][r.integers(4)], [(166, 146, 106), (150, 138, 112), (120, 60, 48)][r.integers(3)])
    elif k == 'planks': planks(b, int(b.r.integers(4, 7)), b.r.uniform(1.6, 2.1))
    else: goods.KIND[k](b)
    o = b.build(p['x'], p['z'], p['rot'], 0.35 if k not in ('rug', 'planks', 'bunting') else 0); o.scale = [fill.SC.get(k, 1.35)] * 3; return o
S = [(p, make(p)) for p in FILL['solid']]
if MODE == 'props':
    meta = {}; K = 39.6
    for p, o in S: o.hide_render = True
    for p, o in S:
        o.hide_render = False; bpy.context.view_layer.update(); V = [o.matrix_world @ v.co for v in o.data.vertices]; xs = [q.x + CX for q in V]; ys = [(CZ - q.y) * SP - q.z * CP for q in V]; x0, y0 = math.floor(min(xs) * K) - 2, math.floor(min(ys) * K) - 2; w, h = math.ceil(max(xs) * K) + 2 - x0, math.ceil(max(ys) * K) + 2 - y0
        shoot(x0 / K, y0 / K, w, h, K, f"{OUT}/{p['n']}.png"); meta[p['n']] = [x0 / K, y0 / K, w, h]; o.hide_render = True
        co = np.array([(q.x + CX, CZ - q.y) for q in V if 0.3 < q.z < 1.8]); p['foot'] = co.min(0).tolist() + co.max(0).tolist() if len(co) else None
    json.dump({'at': meta, 'foot': {p['n']: p['foot'] for p, _ in S}}, open(OUT + '/meta.json', 'w')); sys.exit()
for p, o in S: o.visible_camera = False
FL = [(p, make(p)) for p in FILL['flat']]
m = bpy.data.materials.new('ground'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; bs = N['Principled BSDF']; t1, t2 = N.new('ShaderNodeTexImage'), N.new('ShaderNodeTexImage'); t1.interpolation = 'Cubic'; t1.extension = t2.extension = 'EXTEND'; L.new(t1.outputs['Color'], bs.inputs['Base Color']); sp = N.new('ShaderNodeSeparateColor'); L.new(t2.outputs['Color'], sp.inputs['Color']); L.new(sp.outputs['Blue'], bs.inputs['Roughness'])
# 결은 두 값만 싣고 셋째는 셈한다
cm = N.new('ShaderNodeCombineColor'); L.new(sp.outputs['Red'], cm.inputs['Red']); L.new(sp.outputs['Green'], cm.inputs['Green']); f = lambda op, a, b=None, v=None: (lambda q: (setattr(q, 'operation', op), L.new(a, q.inputs[0]), L.new(b, q.inputs[1]) if b else (q.inputs[1].__setattr__('default_value', v) if v is not None else None), q.outputs[0])[-1])(N.new('ShaderNodeMath'))
u, v = f('SUBTRACT', f('MULTIPLY', sp.outputs['Red'], v=2.0), v=1.0), f('SUBTRACT', f('MULTIPLY', sp.outputs['Green'], v=2.0), v=1.0); z = f('SQRT', f('MAXIMUM', f('SUBTRACT', f('SUBTRACT', f('ADD', f('MULTIPLY', u, v=0.0), v=1.0), f('MULTIPLY', u, u)), f('MULTIPLY', v, v)), v=0.02)); L.new(f('ADD', f('MULTIPLY', z, v=0.5), v=0.5), cm.inputs['Blue']); nm = N.new('ShaderNodeNormalMap'); L.new(cm.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bs.inputs['Normal'])
def image(name, a, data):
    n = a.shape[0]; im = bpy.data.images.new(name, n, n, alpha=False, float_buffer=False, is_data=data); q = np.ones((n, n, 4), np.float32); q[..., :3] = a[::-1]; im.pixels.foreach_set(q.ravel()); im.update(); return im
from PIL import Image
for i, j in SECT:
    out = f'{OUT}/s_{i}_{j}.png'
    if os.path.exists(out): continue
    f0 = f'{sys.argv[2]}/{i}_{j}.npy'
    while not os.path.exists(f0): time.sleep(.5)
    t0 = time.time(); D = np.load(f0, allow_pickle=True).item(); h = D['h']; n = h.shape[0]; ox, oz = X0 + i * SEC - MARG, Z0 + j * SEC - MARG
    z = h[::2, ::2]; a = z.shape[0]; X = (np.arange(a) * 2 + 0.5) * PX + ox - CX; Y = -((np.arange(a) * 2 + 0.5) * PX + oz - CZ); V = np.empty((a, a, 3), np.float32); V[..., 0] = X[None]; V[..., 1] = Y[:, None]; V[..., 2] = z; ix = np.arange(a * a).reshape(a, a); F = np.stack([ix[1:, :-1], ix[1:, 1:], ix[:-1, 1:], ix[:-1, :-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new('ground'); me.vertices.add(a * a); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * 4).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update()
    uv = me.uv_layers.new(name='UVMap'); q = F.ravel(); uv.data.foreach_set('uv', np.stack([((q % a) * 2 + 0.5) / n, 1 - ((q // a) * 2 + 0.5) / n], 1).astype(np.float32).ravel()); ob = bpy.data.objects.new('ground', me); sc.collection.objects.link(ob); me.materials.append(m)
    t1.image = image('alb', D['alb'].astype(np.float32) / 255, False); t2.image = image('nr', D['nr'].astype(np.float32), True); hat = lambda x, zz: float(h[min(n - 1, max(0, int((zz - oz) / PX))), min(n - 1, max(0, int((x - ox) / PX)))])
    for p, o in FL:
        inn = ox - 2 < p['x'] < ox + n * PX + 2 and oz - 2 < p['z'] < oz + n * PX + 2; o.hide_render = not inn
        if inn: o.location.z = hat(p['x'], p['z']) + (0.012 if p['k'] == 'rug' else -0.012)
    # 풀: 사람이 안 밟는 이음새에만. 구역 끝 0.5 m 안에는 안 심어서 잘리지 않는다
    rg = np.random.default_rng(700 + i * 8 + j); jj, ii = np.nonzero(D['moss'] > 0.45); g = B('grass', 70 + i * 8 + j); k = 0
    for s in rg.permutation(len(jj)):
        x, zz = ox + ii[s] * 5 * PX, oz + jj[s] * 5 * PX
        if rg.random() > 0.05 or not (ox + MARG + .5 < x < ox + MARG + SEC - .5 and oz + MARG + .5 < zz < oz + MARG + SEC - .5): continue
        tuft(g, (x - CX, CZ - zz, hat(x, zz) - 0.01), int(rg.integers(5, 13)), rg.uniform(0.07, 0.17), [(96, 104, 48), (118, 112, 58), (84, 98, 46)][rg.integers(3)]); k += 1
        if k >= 260: break
    go = g.build(CX, CZ, 0.0, 0) if k else None; t = time.time()
    shoot(X0 + i * SEC - OV / PPM, (Z0 + j * SEC) * SP - OV / PPM, SW + 2 * OV, SH + 2 * OV, PPM, OUT + '/_t.png'); im = np.asarray(Image.open(OUT + '/_t.png').convert('RGB'))[OV:-OV, OV:-OV]
    q = int(round(MARG / PX)); al = Image.fromarray(D['al'][q:-q, q:-q]).resize((SW, SH), Image.BILINEAR); 
    w = np.asarray(Image.fromarray(D['alb'][q:-q, q:-q]).resize((SW, SH), Image.BOX), np.float32)[3:]; v = im[:-3].astype(np.float32); w, v = (w - w.mean((0, 1))).ravel(), (v - v.mean((0, 1))).ravel(); same = float((w * v).sum() / np.sqrt((w * w).sum() * (v * v).sum())); assert same > 0.5, ('자료와 다른 그림이 찍혔다', i, j, same)
    Image.fromarray(np.dstack([im, np.asarray(al)])).save(out, compress_level=1)
    for o in (ob, go):
        if o: d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d)
    for t_ in (t1, t2): q = t_.image; t_.image = None; bpy.data.images.remove(q)
    os.remove(f0); open(f0[:-4] + '.ok', 'w').close(); print(i, j, 'prep', round(t - t0, 1), 'render', round(time.time() - t, 1), 'same', round(same, 3), flush=True)
