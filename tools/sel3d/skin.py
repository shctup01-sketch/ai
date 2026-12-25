# python tools/sel3d/skin.py <private characters dir> <out dir> [id ...]      (needs: pip install bpy==5.1.2 numpy pillow scipy)
# What each part of a figure is made of. The finished models carry one flat material; here Blender (Cycles) works out how deep every fold lies (ambient occlusion on the full model),
# and the painted colour tells steel, gilding, leather, cloth, fur and skin apart. Writes <id>_c.png (colour, folds deepened, whites held back) and <id>_orm.png (occlusion, roughness, metal).
# KEEP THE OUTPUT OUT OF THIS PUBLIC REPOSITORY (see hero.mjs, which packs it into the small models).
import bpy, sys, os, math, io, json, struct, numpy as np
from PIL import Image
from scipy import ndimage as ndi
SRC, OUT = sys.argv[1:3]; only = sys.argv[3:]; os.makedirs(OUT, exist_ok=True); N = 1024
IDS = [('knights', 'knight-m'), ('knights', 'knight-f'), ('archers', 'archer-m'), ('archers', 'archer-f'), ('mages', 'mage-m'), ('mages', 'mage-f'), ('druids', 'druid-m'), ('druids', 'druid-f')]
def images(f):
    b = open(f, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); o = 28 + L; m = j['materials'][0]
    def g(t): v = j['bufferViews'][j['images'][j['textures'][t['index']]['source']]['bufferView']]; s = o + v.get('byteOffset', 0); return np.asarray(Image.open(io.BytesIO(b[s:s + v['byteLength']])).convert('RGB').resize((N, N)), dtype=np.float32) / 255
    p = m['pbrMetallicRoughness']; return g(p['baseColorTexture']), g(m['normalTexture']), g(p['metallicRoughnessTexture']) if 'metallicRoughnessTexture' in p else None
def folds(f):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'ARMATURE': o.data.pose_position = 'REST'
    M = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature()]
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o not in M]: bpy.data.objects.remove(o)
    # every point looks out in 56 directions on either side of its cloth (these models have doubled and turned-about sheets: what lies closer than a centimetre is the sheet itself), the open side counts
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    bpy.ops.object.select_all(action='DESELECT')
    for o in M: o.select_set(True)
    bpy.context.view_layer.objects.active = M[0]
    if len(M) > 1: bpy.ops.object.join()
    o = M[0]; me = o.data; W = o.matrix_world; P = [W @ v.co for v in me.vertices]; tr = BVHTree.FromPolygons(P, [p.vertices[:] for p in me.polygons]); h = max(p.z for p in P) - min(p.z for p in P); far, near = .17 * h, .006 * h
    q = np.arange(56) + .5; th, ph = np.arccos(np.sqrt(1 - q / 56)), q * 2.39996; dirs = [Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) for a, b in zip(th, ph)]; seen = {}; val = np.ones(len(P), np.float32)
    for i, v in enumerate(me.vertices):
        k = tuple(round(c * 2000) for c in P[i])
        if k in seen: val[i] = seen[k]; continue
        n = (W.to_3x3() @ v.normal).normalized(); best = 0
        for sg in (1, -1):
            R = (n * sg).to_track_quat('Z', 'Y').to_matrix(); s_ = 0.
            for d in dirs: w_ = R @ d; hit = tr.ray_cast(P[i] + w_ * near, w_, far); s_ += 1 if hit[3] is None else min(1, hit[3] / far)
            best = max(best, s_ / len(dirs))
        val[i] = seen[k] = best
    e = np.array([x.vertices[:] for x in me.edges]); 
    for _ in range(2): acc = np.zeros(len(P)); c = np.zeros(len(P)); np.add.at(acc, e[:, 0], val[e[:, 1]]); np.add.at(acc, e[:, 1], val[e[:, 0]]); np.add.at(c, e[:, 0], 1); np.add.at(c, e[:, 1], 1); val = np.where(c > 0, .5 * val + .5 * acc / np.maximum(c, 1), val)
    at = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.repeat(val, 4).astype(np.float32))
    im = bpy.data.images.new('ao', N, N, float_buffer=True); mt = bpy.data.materials.new('b'); mt.use_nodes = True; t = mt.node_tree; n = t.nodes.new('ShaderNodeTexImage'); n.image = im; t.nodes.active = n; ca = t.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'ao'; em = t.nodes.new('ShaderNodeEmission'); t.links.new(ca.outputs[0], em.inputs[0]); t.links.new(em.outputs[0], [x for x in t.nodes if x.bl_idname == 'ShaderNodeOutputMaterial'][0].inputs[0])
    me.materials.clear(); me.materials.append(mt); sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.render.bake.margin = 8; bpy.ops.object.bake(type='EMIT', use_clear=True); return np.array(im.pixels[:], dtype=np.float32).reshape(N, N, 4)[::-1, :, 0].copy()
ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1))
for d, i in IDS:
    if only and i not in only: continue
    f = f'{SRC}/{d}/{i}.glb'; C, NM, MR = images(f); AO = np.clip(folds(f), 0, 1)
    mx, mn = C.max(2), C.min(2); L = C @ np.array([.3, .59, .11], np.float32); sat = (mx - mn) / np.maximum(mx, .02); r, g, b = C[..., 0], C[..., 1], C[..., 2]
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360; warm = (hue > 8) & (hue < 62)
    skin = ss(.74, .84, r) * ss(.10, .16, r - b) * ss(.05, .09, r - g) * (hue < 32) * warm; AO = AO + (np.clip(AO + .3, .72, 1) - AO) * np.clip(ndi.gaussian_filter(skin, 1.5) * 1.6, 0, 1)      # a face keeps only a soft shade
    gilt = warm * ss(.12, .2, sat) * ss(.3, .42, L) * (1 - skin)                    # the gold-silver edgings, hems and buckles
    grey = 1 - ss(.10, .2, sat); vivid = ss(.42, .6, sat) * (1 - warm * ss(.0, .1, .75 - sat))
    dark = warm * ss(.12, .2, sat) * (1 - ss(.26, .36, L))                          # leather
    grain = ndi.gaussian_filter(L, .6) - ndi.gaussian_filter(L, 5)                    # worn high spots are smoother, dirty hollows rougher
    R = np.full((N, N), .84, np.float32); M = np.zeros((N, N), np.float32); mix = lambda A, v, k: A * (1 - k) + v * k
    kn, dr = d == 'knights', d == 'druids'
    R = mix(R, .52, dark); R = mix(R, .50, skin)
    if kn: k = grey * ss(.16, .3, L); R = mix(R, .40, k); M = mix(M, .9, k); k2 = grey * (1 - ss(.16, .3, L)); R = mix(R, .56, k2); M = mix(M, .35, k2)
    elif d == 'archers': k = grey * (1 - ss(.3, .42, L)); R = mix(R, .54, k)       # dark waxed leather
    if not dr: R = mix(R, .36, gilt * .9); M = mix(M, .85, gilt * .9)
    else: k = warm * ss(.45, .6, sat) * ss(.5, .62, L); R = mix(R, .4, k); M = mix(M, .7, k)      # only the few bright ornaments: the rest that is tan is fur and rope
    if MR is not None: M = MR[..., 2] * .92; R = np.clip(MR[..., 1] * .9, .3, .95)
    R = np.clip(R - grain * 1.1 * (.4 + M) + (1 - AO) * .16, .24, .97)
    cav = ndi.gaussian_filter(NM[..., 2], .5); dz = np.clip((cav - ndi.gaussian_filter(NM[..., 2], 4)) * 1.6, -.22, .1)
    k = (.42 + .58 * ss(.12, .72, AO)) * (1 + dz); D = C * k[..., None]
    lum = D @ np.array([.3, .59, .11], np.float32); D = D * (np.where(lum > .62, .62 + (lum - .62) * .5, lum) / np.maximum(lum, 1e-3))[..., None]     # white cloth is never as bright as paper in the sun
    warm2 = skin[..., None] * ss(.25, .8, 1 - AO)[..., None]; D = D * (1 + warm2 * np.array([.10, -.10, -.14], np.float32))           # blood under the skin colours its shaded places
    im = lambda A, n: Image.fromarray((np.clip(A, 0, 1) * 255 + .5).astype('uint8')).save(f'{OUT}/{i}_{n}.png'); im(D, 'c'); im(np.stack([.25 + .75 * AO, R, M], 2), 'orm'); print(i, 'metal %.2f rough %.2f ao %.2f' % (M.mean(), R.mean(), AO.mean()), flush=True)
