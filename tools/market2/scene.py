# 새 시장 장면을 짓고(같은 장면을 엔진용 glb 와 Blender 둘 다에 쓴다) 저장한다.
#   python3 scene.py <ground dir> <out dir>     -> market.blend, market.glb, place.json
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
import props as P
from props import *
from region import *
GD, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); P._TEX = textures(OUT + '/tex')
h = np.load(GD + '/height.npy'); H, W = h.shape; CX, CZ = (X0 + X1) / 2, (Z0 + Z1) / 2
def hat(x, z): return float(h[min(H - 1, max(0, int((z - Z0) / PX))), min(W - 1, max(0, int((x - X0) / PX)))])
def ground(st, name):                                     # st: 몇 점마다 꼭짓점 하나
    z = h[::st, ::st]; a, b = z.shape; X = (np.arange(b) * st + 0.5) * PX + X0 - CX; Y = -((np.arange(a) * st + 0.5) * PX + Z0 - CZ); V = np.empty((a, b, 3), np.float32); V[..., 0] = X[None]; V[..., 1] = Y[:, None]; V[..., 2] = z
    i = np.arange(a * b).reshape(a, b); F = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new(name); me.vertices.add(a * b); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * 4).astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update()
    u = V.reshape(-1, 3)[F.ravel()]; uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.stack([(u[:, 0] + CX - X0) / (X1 - X0), 1 - (CZ - Z0 - u[:, 1]) / (Z1 - Z0)], 1).astype(np.float32).ravel()); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if 'ground' not in bpy.data.materials:
        m = bpy.data.materials.new('ground'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; bs = N['Principled BSDF']
        def T(f, data): t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{GD}/{f}.png'); t.interpolation = 'Cubic' if not data else 'Linear'; t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; t.extension = 'EXTEND'; return t
        L.new(T('albedo', 0).outputs['Color'], bs.inputs['Base Color']); sp = N.new('ShaderNodeSeparateColor'); L.new(T('orm', 1).outputs['Color'], sp.inputs['Color']); L.new(sp.outputs['Green'], bs.inputs['Roughness']); nm = N.new('ShaderNodeNormalMap'); L.new(T('normal', 1).outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bs.inputs['Normal'])
    me.materials.append(bpy.data.materials['ground']); return ob
from PIL import Image
r = np.asarray(Image.open(GD + '/rough.png')); Image.fromarray(np.stack([np.full_like(r, 255), r, np.zeros_like(r)], 2)).save(GD + '/orm.png')
# ------------------------------------------------------------------ 물건 놓기: 지금 게임의 물건 자리 그대로 (place.json 에 옛 물건 이름을 적어 둔다)
PL = []
def put(b, x, z, rot=0.0, old=None, solid=True): ob = b.build(x, z, rot, 0.35); PL.append({'n': b.name, 'x': x, 'z': z, 'old': old, 'solid': solid}); return ob
R60 = math.radians(60)
put(stall('stall_veg', 11, (180, 164, 132), (150, 118, 84), 'patch', ['c:cabbage', 'apple', 'c:onion', 'c:apple', 'turnip', 'c:orange']), 74.6, 270.5, R60, 'zz_mk_stall_a_2')
put(stall('stall_cloth', 6, (128, 52, 44), (196, 178, 146), 'stripe', ['cloth', 'cloth', 'pots', 'cloth', 'pots'], (112, 80, 52)), 74.6, 207.5, R60, 'zz_mk_stall_c_2')
put(stall('stall_fish', 9, (84, 104, 112), (170, 166, 150), 'stripe', ['fish', 'bread', 'c:potato', 'fish', 'egg', 'cheese'], GREY), 74.6, 291.5, R60, 'zz_mk_stall_b_2')
put(wagon('wagon', 3), 74.6, 228.5, math.radians(30), 'zz_mk_cart_0')
b = B('goods_a', 21); [barrel(b, c, h_, r_, col, op) for c, h_, r_, col, op in (((-0.75, 0.55, 0), 1.0, 0.34, OAK, None), ((-0.05, 0.75, 0), 0.92, 0.31, (128, 92, 58), None), ((-0.42, -0.1, 0), 0.85, 0.30, OAK, 'apple'))]
crate(b, (0.72, 0.45, 0), (0.8, 0.6, 0.5), PINE, 0.2); crate(b, (0.70, 0.42, 0.53), (0.6, 0.45, 0.36), GREY, -0.25); sack(b, (0.45, -0.35, 0)); sack(b, (0.85, -0.3, 0), 0.25, 0.5, (150, 122, 86)); sack(b, (0.62, -0.72, 0), 0.24, 0.5, (184, 160, 122), lie=True); basket(b, (-0.05, -0.75, 0), 0.25, 0.22, 'onion'); put(b, 74.6, 218.0, math.radians(70) - math.pi / 2 + 0.3, 'zz_mk_crates_1')
b = B('goods_b', 22); crate(b, (-0.8, 0.35, 0), (0.85, 0.62, 0.5), GREY, 0.1); crate(b, (-0.05, 0.42, 0), (0.7, 0.55, 0.45), PINE, -0.12); crate(b, (-0.5, 0.36, 0.52), (0.7, 0.5, 0.34), PINE, 0.35, fill='cabbage'); [sack(b, (x, y, 0), 0.25, 0.52, c, open_=o) for x, y, c, o in ((0.62, 0.5, (176, 148, 106), None), (1.05, 0.25, (160, 132, 94), 'grain'), (0.62, -0.02, (188, 166, 128), 'flour'), (0.18, -0.35, (150, 122, 84), 'spice'))]; barrel(b, (-0.95, -0.45, 0), 0.72, 0.28, OAK, 'fish' if False else 'greenapple'); basket(b, (-0.38, -0.45, 0), 0.27, 0.24, 'egg', True); basket(b, (0.72, -0.62, 0), 0.24, 0.2, 'plum'); put(b, 74.6, 281.0, 0.0, 'zz_mk_crates_0')
# 화분 자리 (한 변 1.7 m 안): 화분 일곱 개가 똑같던 곳을 저마다 다른 짐으로
b = B('hay', 31); b.box((0, 0.05, 0.27), (1.25, 0.8, 0.54), (172, 146, 98), rotz(0.12), ('sack', 0.98), 0.09); b.box((0.1, 0.08, 0.76), (1.05, 0.68, 0.44), (182, 156, 106), rotz(-0.22), ('sack', 0.98), 0.09); [b.tube([(x + 0.02 * s, -0.36, 0.03), (x, -0.38, 0.3), (x, -0.36, 0.53), (x, 0.4, 0.56)], 0.012, ROPE, 4) for x, s in ((-0.3, 1), (0.3, -1))]; put(b, 85.0, 226.8, 0.25, 'zz_mk_planter')
b = B('trough', 32); [b.box((0, s * 0.33, 0.36), (1.5, 0.06, 0.42), GREY, rotx(s * 0.12)) for s in (-1, 1)]; b.box((0, 0, 0.18), (1.44, 0.56, 0.05), GREY); [b.box((s * 0.72, 0, 0.36), (0.06, 0.66, 0.42), GREY) for s in (-1, 1)]; [b.box((s * 0.5, 0, 0.08), (0.12, 0.7, 0.16), DARK) for s in (-1, 1)]; b.box((0, 0, 0.47), (1.38, 0.6, 0.01), (44, 58, 60), mat=('plain', 0.05), b=0.002, v=0); b.lathe((0.98 - 0.35, -0.6, 0), [(0.13, 0), (0.16, 0.24), (0.14, 0.24), (0.12, 0.06)], OAK, 12, stave=0.1); put(b, 85.0, 215.8, -0.15, 'zz_mk_planter')
b = B('sacks', 33); [sack(b, (x, y, z), 0.25, 0.52, c, lie=l) for x, y, z, c, l in ((-0.45, 0.25, 0, (176, 148, 106), False), (0.05, 0.35, 0, (158, 130, 92), False), (0.5, 0.2, 0, (186, 162, 122), False), (-0.2, -0.15, 0, (168, 140, 100), True), (0.3, -0.3, 0, (150, 124, 86), True), (0.0, 0.1, 0.36, (190, 166, 126), True))]; basket(b, (-0.62, -0.42, 0), 0.23, 0.2, 'potato'); put(b, 85.0, 270.3, 0.0, 'zz_mk_planter')
b = B('barrels', 34); barrel(b, (-0.35, 0.3, 0), 0.98, 0.33); barrel(b, (0.38, 0.22, 0), 0.9, 0.31, (120, 86, 54)); barrel(b, (0.05, -0.36, 0.29), 0.86, 0.29, OAK, lean=rotz(0.25) @ roty(math.pi / 2) ) if False else barrel(b, (0.05, -0.4, 0), 0.62, 0.25, OAK, 'apple'); b.box((0, 0.27, 1.02), (1.25, 0.5, 0.05), GREY, rotz(0.05)); pot(b, (-0.3, 0.3, 1.04), 0.32, 0.13); pot(b, (0.02, 0.22, 1.04), 0.24, 0.11, (150, 108, 72)); basket(b, (0.36, 0.28, 1.04), 0.2, 0.16, 'bread'); put(b, 85.0, 281.3, 0.1, 'zz_mk_planter')
b = B('coop', 35); 
for z in (0.06, 0.62): b.box((0, 0, z), (1.15, 0.8, 0.05), GREY)
for k in range(13): x = -0.54 + 0.09 * k; [b.beam((x, s * 0.38, 0.06), (x, s * 0.38, 0.62), 0.022, PINE) for s in (-1, 1)]
for k in range(8): y = -0.35 + 0.1 * k; [b.beam((s * 0.55, y, 0.06), (s * 0.55, y, 0.62), 0.022, PINE) for s in (-1, 1)]
for x, c in ((-0.25, (206, 192, 168)), (0.22, (142, 84, 48))): b.ball((x, 0, 0.24), 0.14, c, 0.8); b.ball((x + 0.12, -0.08, 0.36), 0.06, c); b.ball((x + 0.13, -0.09, 0.42), 0.025, (176, 40, 34))
crate(b, (-0.1, 0.05, 0.65), (0.6, 0.45, 0.26), PINE, 0.2, fill='egg'); put(b, 85.0, 292.3, -0.2, 'zz_mk_planter')
b = B('potted', 36); [ (b.lathe((x, y, 0), [(r_ * 0.7, 0), (r_, h_), (r_ * 1.08, h_ + 0.02), (r_ * 0.94, h_), (r_ * 0.9, h_ - 0.05)], c, 14, ('plain', 0.8), uv=(2, 2)), [tuft(b, (x + dx, y + dy, h_ - 0.05), 18, hh, gc) for dx in (-0.09, 0.09) for dy in (-0.08, 0.08)]) for x, y, r_, h_, c, hh, gc in ((-0.4, 0.25, 0.27, 0.42, (160, 94, 62), 0.42, (84, 110, 52)), (0.3, 0.32, 0.23, 0.34, (142, 112, 84), 0.32, (112, 118, 60)), (0.02, -0.32, 0.25, 0.3, (164, 104, 70), 0.26, (92, 124, 66)))]; [b.ball((0.02 + x, -0.32 + y, 0.5 + z), 0.03, c, 1, 6) for x, y, z, c in ((0.1, 0.05, 0, (196, 84, 74)), (-0.08, 0, 0.03, (214, 186, 88)), (0, -0.1, 0, (196, 84, 74)), (0.05, 0.1, 0.05, (214, 186, 88)))]; put(b, 103.0, 241.6, 0.0, 'zz_mk_planter')
b = B('handcart', 37); wheel(b, (-0.42, 0, 0.40), 0.40, roty(math.pi / 2), sp=8); wheel(b, (0.42, 0, 0.40), 0.40, roty(math.pi / 2), sp=8); [b.box((x, 0.05, 0.50), (0.135, 1.15, 0.03), OAK, v=0.15) for x in np.linspace(-0.26, 0.26, 5)]; [b.box((s * 0.33, 0.05, 0.60), (0.03, 1.15, 0.2), OAK) for s in (-1, 1)]; [b.beam((s * 0.3, 0.5, 0.48), (s * 0.27, -0.84, 0.36), 0.045, DARK) for s in (-1, 1)]; b.beam((-0.27, 0.45, 0.02), (-0.27, 0.45, 0.48), 0.05, DARK); b.beam((0.27, 0.45, 0.02), (0.27, 0.45, 0.48), 0.05, DARK); heap(b, (0, 0.28, 0.54), 0.27, 'turnip'); heap(b, (0, -0.2, 0.54), 0.27, 'cabbage'); put(b, 103.0, 262.4, 0.5, 'zz_mk_planter')
for i, (x, z) in enumerate(((90.0, 241.2), (116.0, 241.2), (90.0, 262.8), (116.0, 262.8))): put(lamp(f'lamp_{i}', 40 + i), x, z, float(np.random.default_rng(i).normal(0, 0.25)), 'zz_mk_lamp')
open05 = np.load(os.path.join(os.path.dirname(GD), 'traffic.npz'))['open05']; rg = np.random.default_rng(5)
# 밟고 지나갈 수 있는 납작한 것 (막히지 않는다): 진창 위 널빤지, 깔개
for i, (x, z, rot, n, L) in enumerate(((80.2, 262.6, 0.35, 5, 1.9), (81.0, 236.6, -0.5, 4, 1.8), (108.5, 252.6, 1.45, 5, 2.0), (80.6, 285.6, 0.2, 4, 1.7))): b = B(f'planks_{i}', 80 + i); planks(b, n, L); o = put(b, x, z, rot, None, False); o.location.z = hat(x, z) - 0.015
for i, (x, z, rot, L, D, c, c2) in enumerate(((78.0, 211.4, R60 - 1.45, 2.5, 1.5, (120, 52, 44), (176, 150, 104)), (77.9, 273.9, R60 - 1.5, 2.1, 1.3, (74, 84, 88), (160, 146, 116)))): b = B(f'rug_{i}', 90 + i); rug(b, L, D, c, c2); o = put(b, x, z, rot, None, False); o.location.z = hat(x, z) + 0.01
for i, (a, c_, s) in enumerate((('lamp_0', 'lamp_1', 0.75), ('lamp_2', 'lamp_3', 0.85))):      # 큰길을 따라 등대 사이에 걸친 깃발 줄 (머리 위 2.2 m 넘게)
    A, Cc = [bpy.data.objects[q] for q in (a, c_)]; tp = lambda o: max((v.co for v in o.data.vertices), key=lambda q: q.z); pa, pc = A.location + tp(A), Cc.location + tp(Cc); b = B(f'flags_{i}', 95 + i); pennants(b, (pa.x, pa.y, pa.z - 0.06), (pc.x, pc.y, pc.z - 0.06), s, i); put(b, CX, CZ, 0.0, None, False); PL[-1].update(top=True)
# 풀: 사람이 안 밟는 이음새와 물건 발치에만
ms = np.load(GD + '/moss.npy'); j, i = np.nonzero(ms > 0.45); q = rg.permutation(len(j)); b = B('grass', 70); n = 0
for a in q:
    x, z = X0 + i[a] * 5 * PX, Z0 + j[a] * 5 * PX
    if rg.random() > 0.035 or not (X0 + 1 < x < X1 - 1 and Z0 + 1 < z < Z1 - 1): continue
    tuft(b, (x - CX, CZ - z, hat(x, z) - 0.01), int(rg.integers(5, 13)), rg.uniform(0.07, 0.17), [(96, 104, 48), (118, 112, 58), (84, 98, 46)][rg.integers(3)]); n += 1
    if n >= 420: break
for p in [q for q in PL if q['solid']]:
    for _ in range(3):
        a = rg.random() * 6.28; d = 0.5 if 'lamp' in p['n'] else 1.35; x, z = p['x'] + math.cos(a) * d, p['z'] + math.sin(a) * d * 0.9; tuft(b, (x - CX, CZ - z, hat(x, z) - 0.01), 11, rg.uniform(0.10, 0.24), (104, 108, 52))
put(b, CX, CZ, 0.0, None, False); print('tufts', n, 'props', len(PL))
# 물건이 게임에서 걸을 수 있는 칸을 침범하는지 검사 (높이 0.3~1.8 m 부분만)
bad = 0
for p in PL:
    if not p['solid']: continue
    me = bpy.data.objects[p['n']]; V = np.array([me.matrix_world @ v.co for v in me.data.vertices]) if False else None
    ob = bpy.data.objects[p['n']]; co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); s = co[(co[:, 2] > 0.3) & (co[:, 2] < 1.8)]; x, z = s[:, 0] + p['x'], p['z'] - s[:, 1]; o = open05[(z * 2).astype(int), (x * 2).astype(int)].mean() if len(s) else 0; p['over'] = round(float(o), 3); 
print('걸을 수 있는 칸 위로 나온 비율', {p['n']: p['over'] for p in PL if p.get('over', 0) > 0.02})
json.dump(PL, open(OUT + '/place.json', 'w'), indent=0)
g = ground(4, 'ground_glb'); bpy.ops.export_scene.gltf(filepath=OUT + '/market.glb', export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92, export_yup=True, export_apply=False, export_vertex_color='MATERIAL', export_extras=True)
bpy.data.objects.remove(g); ground(2, 'ground'); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/market.blend', compress=False); print('glb MB', os.path.getsize(OUT + '/market.glb') / 1e6)
