# The market plaza's paving, path traced (rpg/world/m_plaza.webp): the slab layout and height field of mkplaza.py become real geometry
# (worn arrises, slabs a few millimetres out of level, chipped corners, pits, sunken joints packed with grit) under the game's light, seen
# by the game's camera, so the lips catch light and the joints hold shadow the way cut stone does. Everything is periodic over the tile
# (512 x 256 px = 19.08 m across, 19.9 m deep), so it still repeats seamlessly. Grey 128 = no change, like every m_*.webp.
#   python3 tools/world/realplaza.py [out.webp] [samples]
import sys, os, math
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else 'rpg/world/m_plaza.webp'; SMP = int(sys.argv[2]) if len(sys.argv) > 2 else 96
src = open(os.path.join(HERE, 'mkplaza.py')).read(); G = {}
exec(src[:src.index('# fine stone surface')], G)          # the layout: slabs, hm (0 joint .. 1 slab top), joint (1 in the joint), img (per-slab grey)
W, H, SS, vnoise, hm, joint, img, slabs, cw, ch, xx, yy = (G[k] for k in ('W', 'H', 'SS', 'vnoise', 'hm', 'joint', 'img', 'slabs', 'cw', 'ch', 'xx', 'yy'))
rng = np.random.default_rng(77); TW, TD = 19.08, 19.9      # the tile on the ground, metres
from scipy.ndimage import gaussian_filter
def blur(a, r): return gaussian_filter(a.astype(np.float32), r, mode='wrap')   # periodic
# ---- height (metres)
top = np.clip(hm, 0, 1.1); z = top * 0.032                                             # arris falls 2 cm into the joint
lvl = np.zeros((H, W), np.float32); tone = np.zeros((H, W), np.float32)
for (i, j, w, h) in slabs:
    dz = rng.normal(0, 0.009); tx, ty = rng.normal(0, 0.012, 2); tn = rng.normal(0, 1); 
    for ox in (0, -W):
        for oy in (0, -H):
            X0, X1 = max(0, int(i * cw + ox)), min(W, int((i + w) * cw + ox)); Y0, Y1 = max(0, int(j * ch + oy)), min(H, int((j + h) * ch + oy))
            if X1 <= X0 or Y1 <= Y0: continue
            u = (xx[Y0:Y1, X0:X1] - (i * cw + ox)) / (w * cw) - 0.5; v = (yy[Y0:Y1, X0:X1] - (j * ch + oy)) / (h * ch) - 0.5
            lvl[Y0:Y1, X0:X1] = dz + tx * u + ty * v; tone[Y0:Y1, X0:X1] = tn
z += lvl * (top > 0.05)
grain = vnoise(0.18, 8) * 0.5 + vnoise(0.09, 9) * 0.3 + vnoise(0.4, 3) * 0.2; undul = vnoise(2.5, 7) * 0.6 + vnoise(6, 6) * 0.4
z += (grain - 0.5) * 0.003 + (undul - 0.5) * 0.014                                     # tooled, weathered face
pit = np.zeros((H, W), np.float32)
for _ in range(2200):                                                                   # pits, and chips knocked off the arrises
    cx, cy = int(rng.integers(0, W)), int(rng.integers(0, H)); r = int(rng.integers(2, 7)) * (2 if joint[cy, cx] > 0.2 or top[cy, cx] < 0.8 else 1)
    ys = np.arange(cy - r, cy + r) % H; xs = np.arange(cx - r, cx + r) % W; dy = (np.arange(-r, r)[:, None]) * 1.9; dx = np.arange(-r, r)[None, :]
    k = np.clip(1 - np.hypot(dx, dy) / r, 0, 1) ** 1.5 * rng.uniform(0.3, 1.0); pit[np.ix_(ys, xs)] = np.maximum(pit[np.ix_(ys, xs)], k)
z -= pit * 0.006
crack = np.zeros((H, W), np.float32)                                                     # a few slabs cracked across
for (i, j, w, h) in slabs:
    if w * h < 3 or rng.random() > 0.1: continue
    x, y = (i + rng.uniform(0.2, w - 0.2)) * cw, j * ch; a = rng.normal(0, 0.25)
    for s in range(int(h * ch / 2) + 1):
        a = a * 0.9 + rng.normal(0, 0.45); x += math.sin(a) * 2; y += 2 * 0.52
        for q in range(-1, 2): crack[int(y) % H, int(x + q) % W] = 1
crack = np.clip(blur(crack, 0.8) * 1.6, 0, 1); z -= crack * 0.005 * (top > 0.3)
grit = vnoise(0.12, 21); z += np.clip(joint, 0, 1) * (grit - 0.3) * 0.006                # grit and gravel in the joints
# ---- albedo (grey): each slab its own tone, mineral blotches, damp dirt creeping out of the joints, darker cracks and pits, foot-polished lanes
near = np.clip(blur(np.clip(joint, 0, 1), 4.0) * 1.3, 0, 1); stain = vnoise(48, 4); mott = vnoise(5, 12); poli = np.clip((vnoise(10, 10) - 0.5) * 3, 0, 1)
alb = 0.46 + tone * 0.05 + (stain - 0.5) * 0.14 + (mott - 0.5) * 0.10 + (grain - 0.5) * 0.07 + poli * 0.03
alb *= 1 - near * 0.20 * (0.4 + vnoise(3, 31) * 1.2); alb *= 1 - np.clip(joint, 0, 1) * 0.30; alb *= 1 - crack * 0.3 - pit * 0.15
moss = np.clip((vnoise(14, 41) - 0.62) * 6, 0, 1) * np.clip(near * 2.2, 0, 1); alb *= 1 - moss * 0.25
alb = np.clip(alb, 0.05, 0.9); rough = np.clip(0.78 - poli * 0.22 + near * 0.15, 0.4, 1)
T = os.environ.get('RP_TMP') or '/tmp'; np.save(T + '/rp_z.npy', z.astype(np.float32)); np.save(T + '/rp_alb.npy', alb.astype(np.float32)); np.save(T + '/rp_rough.npy', rough.astype(np.float32))
# ---- Blender: 3 x 3 tiles of real geometry, the game's camera (ortho, 0.5 rad above the ground), a low warm sun from the left, cool sky
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
GW, GH = W // 2, H // 2; zz = np.array(Image.fromarray(z, 'F').resize((GW, GH), Image.BILINEAR)); NX, NY = 3 * GW + 1, 3 * GH + 1
ix = np.arange(NX); iy = np.arange(NY); X = (ix / GW - 1.5) * TW; Y = (1.5 - iy / GH) * TD; Z = zz[np.ix_(iy % GH, ix % GW)]
V = np.empty((NY, NX, 3), np.float32); V[..., 0] = X[None, :]; V[..., 1] = Y[:, None]; V[..., 2] = Z
idx = np.arange(NX * NY).reshape(NY, NX); F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
me = bpy.data.meshes.new('plaza'); me.vertices.add(NX * NY); me.vertices.foreach_set('co', V.reshape(-1)); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.reshape(-1))
me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F)) * 4); me.polygons.foreach_set('loop_total', np.full(len(F), 4)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.update()
uv = me.uv_layers.new(name='uv'); co = V.reshape(-1, 3)[F.reshape(-1)]; UV = np.stack([co[:, 0] / TW + 1.5, co[:, 1] / TD + 1.5], 1); uv.data.foreach_set('uv', UV.reshape(-1).astype(np.float32))
ob = bpy.data.objects.new('plaza', me); sc.collection.objects.link(ob)
def tex(name, a):
    im = bpy.data.images.new(name, W, H, float_buffer=True, is_data=True); px = np.empty((H, W, 4), np.float32); px[..., :3] = a[::-1, :, None]; px[..., 3] = 1; im.pixels.foreach_set(px.reshape(-1)); return im
mat = bpy.data.materials.new('stone'); mat.use_nodes = True; N, L = mat.node_tree.nodes, mat.node_tree.links; bs = N['Principled BSDF']
ta = N.new('ShaderNodeTexImage'); ta.image = tex('alb', alb); tr = N.new('ShaderNodeTexImage'); tr.image = tex('rough', rough); th = N.new('ShaderNodeTexImage'); th.image = tex('h', z)
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 1.0; L.new(th.outputs['Color'], bp.inputs['Height'])
L.new(ta.outputs['Color'], bs.inputs['Base Color']); L.new(tr.outputs['Color'], bs.inputs['Roughness']); L.new(bp.outputs['Normal'], bs.inputs['Normal']); me.materials.append(mat)
PITCH = math.asin(256 * TW / (512 * TD)); cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = TW; co_ = bpy.data.objects.new('c', cam); sc.collection.objects.link(co_); sc.camera = co_
co_.location = (0, -60 * math.cos(PITCH), 60 * math.sin(PITCH)); co_.rotation_euler = (math.pi / 2 - PITCH, 0, 0); cam.clip_end = 200
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3.4; sun.angle = math.radians(3); sun.color = (1.0, 0.94, 0.84); so = bpy.data.objects.new('s', sun); sc.collection.objects.link(so)
from mathutils import Vector
el = math.radians(30); d = Vector((math.cos(el) * 0.94, math.cos(el) * -0.34, -math.sin(el))); so.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()                             # from the upper left, as the props' shadows fall
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.72, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.75
sc.render.engine = 'CYCLES'; sc.cycles.samples = SMP; sc.cycles.use_denoising = True; sc.render.resolution_x = 1024; sc.render.resolution_y = 512; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.filepath = T + '/rp.exr'; bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(T + '/rp.exr'); a = np.array(im.pixels[:], np.float32).reshape(512, 1024, 4)[::-1, :, :3]; lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
lum = np.clip(lum, 1e-4, None) ** (1 / 2.2); r = lum / lum.mean(); o = 118 + (r - 1) * 128 * (33 / (r.std() * 128)); o = np.clip(o, 8, 250)
RPW = int(os.environ.get('RP_W', '512'))   # 1024: the game draws a double-detail tile over the same ground
o = np.array(Image.fromarray(o.astype(np.float32), 'F').resize((RPW, RPW // 2), Image.LANCZOS)); print('tile mean %.1f std %.1f' % (o.mean(), o.std()))
g = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), 'L').convert('RGB'); g.save(OUT, 'WEBP', quality=92, method=6) if OUT.endswith('.webp') else g.save(OUT); print('wrote', OUT)
