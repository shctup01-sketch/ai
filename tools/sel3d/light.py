# light of the yard, worked out in Blender (Cycles): what the open sky reaches, what the fires reach directly and by bouncing. Two maps: the ground from above, the wall from the front.
# python light.py <yard.json> <out dir> [samples] [res]
import bpy, json, sys, base64, math, os, numpy as np
from mathutils import Matrix, Vector
J = json.load(open(sys.argv[1])); OUT = sys.argv[2]; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 64; RES = int(sys.argv[4]) if len(sys.argv) > 4 else 1024
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
C = Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))   # three.js y-up to Blender z-up
def mat(n, alb, em=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); b = t.nodes.new('ShaderNodeBsdfDiffuse'); b.inputs[0].default_value = (*alb, 1); t.links.new(b.outputs[0], o.inputs[0]); return m
MW, MG, MP, ML = mat('wall', (.23,.19,.155)), mat('ground', (.17,.14,.115)), mat('prop', (.16,.12,.09)), mat('leaf', (.08,.10,.04))
arr = lambda s, t: np.frombuffer(base64.b64decode(s), dtype=t)
me = {}
for k, g in J['geo'].items():
    P = arr(g['p'], np.float32).reshape(-1, 3); I = arr(g['i'], np.uint32).reshape(-1, 3) if g['i'] else np.arange(len(P), dtype=np.uint32).reshape(-1, 3)
    m = bpy.data.meshes.new(k); m.vertices.add(len(P)); m.vertices.foreach_set('co', P.ravel()); m.loops.add(I.size); m.loops.foreach_set('vertex_index', I.ravel().astype(np.int32)); m.polygons.add(len(I)); m.polygons.foreach_set('loop_start', np.arange(0, I.size, 3, dtype=np.int32)); m.update(); me[k] = (m, P)
obs = {'wall': [], 'ground': [], 'prop': []}
for o in J['out']:
    m, P = me[o['g']]; nm = o['mat']
    for i in range(0, len(o['m']), 16):
        M = Matrix(np.array(o['m'][i:i+16]).reshape(4, 4).T.tolist()); W = P @ np.array(M)[:3, :3].T + np.array(M)[:3, 3]; lo, hi = W.min(0), W.max(0)
        if o['basic'] or 'glass' in nm: continue
        # the cards of leaves would throw square shadows here: only solid things count
        if o['a'] or o['tr']: continue
        flat = hi[1] - lo[1] < 0.02 and (hi[0] - lo[0]) > 20
        kind = 'ground' if flat else 'wall' if 'modular_fort' in nm or 'castle_door' in nm else 'prop'
        ob = bpy.data.objects.new(nm or 'x', m.copy()); ob.data.materials.clear(); ob.data.materials.append({'wall': MW, 'ground': MG, 'prop': MP}[kind]); ob.matrix_world = C @ M; sc.collection.objects.link(ob); obs[kind].append(ob)
print({k: len(v) for k, v in obs.items()})
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = False; cy.max_bounces = 5; cy.diffuse_bounces = 5; cy.use_adaptive_sampling = False; cy.sample_clamp_indirect = 4
sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.film_transparent = False
V = sc.view_layers[0]; V.use_pass_diffuse_direct = V.use_pass_diffuse_indirect = V.use_pass_diffuse_color = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
lamps = []
FI = [(p, k) for p, k in [((-4.9,3.95,-18.25),7),((4.9,3.95,-18.25),7),((-4.4,1.62,-2.6),15),((2.7,1.62,-3.6),15),((-6.6,1.62,-9.0),11),((5.8,1.62,-9.5),11),((-2.25,.8,-18.3),5),((2.25,.8,-18.3),5)]]
for (x, y, z), k in FI:
    l = bpy.data.lights.new('f', 'POINT'); l.shadow_soft_size = 0.17 if k > 6 else 0.05; l.energy = k * 40; l.color = (1, .40, .125); ob = bpy.data.objects.new('f', l); ob.location = (x, -z, y); sc.collection.objects.link(ob); lamps.append(ob)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
def view(which):
    for k, L in obs.items():
        for o in L: o.visible_camera = k == which
    if which == 'ground': co.location = (0, 4, 60); co.rotation_euler = (0, 0, 0); cam.ortho_scale = 32; sc.render.resolution_x = sc.render.resolution_y = RES    # x -16..16, three z +12..-20
    else: co.location = (0, 0, 4); co.rotation_euler = (math.pi / 2, 0, 0); cam.ortho_scale = 32; sc.render.resolution_x = RES; sc.render.resolution_y = RES // 4   # x -16..16, y 0..8
    cam.clip_end = 100
def shoot(f):
    sc.render.filepath = f; sc.use_nodes = False
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f + ('' if f.endswith('.exr') else '.exr')); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy(); bpy.data.images.remove(im); return a
for which in ('ground', 'wall'):
    view(which)
    for l in lamps: l.hide_render = True
    bg.inputs[1].default_value = 1; bg.inputs[0].default_value = (1, 1, 1, 1); cy.max_bounces = 0
    sky = shoot(f'{OUT}/{which}_sky.exr')
    bg.inputs[1].default_value = 0
    for l in lamps: l.hide_render = False
    cy.max_bounces = 0; d = shoot(f'{OUT}/{which}_dir.exr'); cy.max_bounces = 5; a = shoot(f'{OUT}/{which}_all.exr')
    for k, L in obs.items():
        if k != which:
            for o in L: o.visible_shadow = False
    cy.max_bounces = 0; u = shoot(f'{OUT}/{which}_un.exr')
    for L in obs.values():
        for o in L: o.visible_shadow = True
    np.savez_compressed(f'{OUT}/{which}.npz', sky=sky, dir=d, all=a, un=u); print(which, 'done', flush=True)
