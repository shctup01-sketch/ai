#!/usr/bin/env python3
"""autorig: unrigged text-to-3D mesh (.glb from Meshy/Tripo) -> rigged + animated .glb for tools/charsprite/hero2.html.

  python3 tools/autorig/autorig.py in.glb out.glb --kind auto|humanoid|quad|blob [--height 1.8] [--name id]

Every output has the 6 clips idle, walk, atk, skill, hit, death embedded under those exact names, and bones named so
hero2.html works (Head for the portrait, ball_l/ball_r for the walk-stride measurement; humanoids use the full
Quaternius/UE mannequin names, so they also play the shared clips of hero2 with weapon bow/staff).
With --name the model is also registered in tools/autorig/models.json, which tools/autorig/render.js adds to hero2.
See tools/autorig/README.md.
"""
import argparse, json, math, os, struct, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, '../..'))
UAL = os.path.join(REPO, 'tools/charsprite/c2/ual.glb'); REG = os.path.join(HERE, 'models.json')
FPS = 30
T0 = time.time()


def log(*a):
    print('[autorig %5.1fs]' % (time.time() - T0), *a, flush=True)


import bpy  # noqa: E402
sys.path.insert(0, HERE); import secondary  # noqa: E402  (slow import, after argparse would be nicer but bpy must exist anyway)
from mathutils import Matrix, Vector, Quaternion  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy import ndimage  # noqa: E402

CB = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))   # Blender world -> glTF world (glTF = CB @ blender); bone frames export as CB @ R_bone
CBI = CB.transposed()


# =====================================================================================================================
# small helpers
# =====================================================================================================================
def smooth(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)


def smooth_arr(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)


def rot(axis, ang):
    return Matrix.Rotation(ang, 3, axis)


def swing(a, b):
    a = Vector(a).normalized(); b = Vector(b).normalized(); return a.rotation_difference(b).to_matrix()


def intervals(vals, gap):
    """1-D clusters of values separated by more than gap -> [(lo, hi, count)]"""
    if len(vals) == 0: return []
    v = np.sort(vals); cut = np.where(np.diff(v) > gap)[0]; out = []; s = 0
    for c in list(cut) + [len(v) - 1]:
        out.append((v[s], v[c], c - s + 1)); s = c + 1
    return out


# =====================================================================================================================
# 1. load + normalise
# =====================================================================================================================
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS


def load_mesh(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=path)
    elif ext == '.obj': bpy.ops.wm.obj_import(filepath=path)
    else: raise SystemExit('unsupported input ' + ext)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes: raise SystemExit('no mesh in ' + path)
    keep = []
    for o in meshes:   # bake modifiers (an existing armature, shape keys) and the world transform into the vertices
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        n = bpy.data.objects.new(o.name, me); bpy.context.scene.collection.objects.link(n); keep.append(n)
    for o in list(bpy.context.scene.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    bpy.ops.object.select_all(action='DESELECT')
    for o in keep: o.select_set(True)
    bpy.context.view_layer.objects.active = keep[0]
    if len(keep) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = 'Body'; ob.data.name = 'Body'
    log('loaded %d part(s), %d verts, %d faces' % (len(keep), len(ob.data.vertices), len(ob.data.polygons))); attach_textures(ob, path)
    return ob


TEX_SUFFIX = {'normal': ('_normal', '_nrm', '_norm'), 'roughness': ('_roughness', '_rough'), 'metallic': ('_metallic', '_metalness', '_metal'),
              'base': ('_basecolor', '_base_color', '_albedo', '_diffuse', '_color', '')}


def has_image(ob):
    return any(n.type == 'TEX_IMAGE' and n.image for m in ob.data.materials if m and m.use_nodes for n in m.node_tree.nodes)


def attach_textures(ob, path):
    """FBX/OBJ exports from Meshy/Tripo often come with loose PNG/JPG maps next to the model (name_texture.png,
    _normal, _roughness, _metallic). If the model has no image texture of its own, build one material from them."""
    if has_image(ob): return
    d = os.path.dirname(os.path.abspath(path)); stem = os.path.splitext(os.path.basename(path))[0].lower()
    files = [f for f in os.listdir(d) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    if not files: return
    found = {}
    for f in sorted(files, key=lambda f: (not f.lower().startswith(stem), len(f))):
        b = os.path.splitext(f)[0].lower()
        for kind, suf in TEX_SUFFIX.items():
            if kind in found: continue
            if any(b.endswith(x) for x in suf if x) or (kind == 'base' and not any(b.endswith(x) for k2 in ('normal', 'roughness', 'metallic') for x in TEX_SUFFIX[k2])):
                found[kind] = os.path.join(d, f); break
    if 'base' not in found: return
    m = bpy.data.materials.new('Body'); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    def tex(kind, colour):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(found[kind])
        if not colour: n.image.colorspace_settings.name = 'Non-Color'
        return n
    nt.links.new(tex('base', True).outputs['Color'], bsdf.inputs['Base Color'])
    if 'roughness' in found: nt.links.new(tex('roughness', False).outputs['Color'], bsdf.inputs['Roughness'])
    if 'metallic' in found: nt.links.new(tex('metallic', False).outputs['Color'], bsdf.inputs['Metallic'])
    if 'normal' in found:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('normal', False).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    ob.data.materials.clear(); ob.data.materials.append(m)
    log('loose textures: ' + ', '.join('%s=%s' % (k, os.path.basename(v)) for k, v in found.items()))


def verts(ob):
    a = np.empty(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def surface_points(ob, n=250000, seed=1):
    """points spread evenly over the surface (vertex positions alone leave holes in slices of long, low-poly faces)"""
    me = ob.data; me.calc_loop_triangles(); nt = len(me.loop_triangles)
    tv = np.empty(nt * 3, np.int64); me.loop_triangles.foreach_get('vertices', tv); T = verts(ob)[tv.reshape(-1, 3)]
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    rng = np.random.default_rng(seed); k = rng.choice(nt, n, p=area / area.sum()); r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
    P = T[k, 0] * (1 - r1)[:, None] + T[k, 1] * (r1 * (1 - r2))[:, None] + T[k, 2] * (r1 * r2)[:, None]
    return np.vstack([P, verts(ob)])


def set_verts(ob, V):
    ob.data.vertices.foreach_set('co', V.astype(np.float64).ravel()); ob.data.update()


def components2d(P, cell):
    """connected blobs of 2-D points on an occupancy grid -> list of index arrays (largest first)"""
    if len(P) == 0: return []
    lo = P.min(0); ij = np.floor((P - lo) / cell).astype(int); g = np.zeros(ij.max(0) + 1, bool); g[ij[:, 0], ij[:, 1]] = True
    g = ndimage.binary_dilation(g, iterations=1); lab, n = ndimage.label(g); l = lab[ij[:, 0], ij[:, 1]]
    out = [np.where(l == k)[0] for k in range(1, n + 1)]; return sorted([c for c in out if len(c)], key=len, reverse=True)


def guess_kind(V):
    d = V.max(0) - V.min(0); wx, dy, hz = d; z0 = V[:, 2].min(); mx = max(d)
    low = V[V[:, 2] < z0 + 0.1 * hz][:, :2]; comps = [c for c in components2d(low, 0.025 * mx) if len(c) > 0.04 * len(low)]
    nb = len(comps); why = 'size %.2f x %.2f x %.2f (w x d x h), %d ground contact(s)' % (wx, dy, hz, nb)
    if dy < 0.5 * hz and wx > 0.65 * hz: return 'humanoid', why + ' -> wide T/A-pose silhouette'
    if hz > 1.4 * max(wx, dy) and nb <= 2: return 'humanoid', why + ' -> tall and narrow'
    if nb >= 3 and max(wx, dy) > 0.8 * hz: return 'quad', why + ' -> long and low on several legs'
    if max(wx, dy) > 1.3 * hz and nb >= 2: return 'quad', why + ' -> long and low'
    return 'blob', why + ' -> roundish'


def torso_yaw(S):
    """the same from the trunk alone: the long axis (PCA) of the surface between 45% and 85% of the height, when it is clearly long"""
    z0 = S[:, 2].min(); H = S[:, 2].max() - z0; T = S[(S[:, 2] > z0 + 0.45 * H) & (S[:, 2] < z0 + 0.85 * H)][:, :2]
    if len(T) < 200: return 0.0
    w, U = np.linalg.eigh(np.cov((T - T.mean(0)).T)); v = U[:, 1]
    th = math.atan2(v[0], v[1]); th = (th + math.pi / 2) % math.pi - math.pi / 2; log('trunk axis: %.1f deg off Y, length/width %.2f' % (math.degrees(th), math.sqrt(w[1] / max(w[0], 1e-9))))
    if w[1] < w[0] * 2.2: return 0.0
    return th if math.radians(5) < abs(th) < math.radians(40) else 0.0


def quad_axis_yaw(S):
    """the yaw (rad, about Z) that lays a quad's body axis on Y: the long axis through its four feet (the lowest surface, clustered).
    0 when the feet are not four clear groups, the stance is wider than long, or the angle is under 3 or over 40 degrees."""
    z0 = S[:, 2].min(); H = S[:, 2].max() - z0; low = S[S[:, 2] < z0 + 0.07 * H][:, :2]
    if len(low) < 80: return 0.0
    C = [low[np.argmax(low[:, 1])]]
    for _ in range(3): C.append(low[np.argmax(np.min([np.linalg.norm(low - c, axis=1) for c in C], axis=0))])
    C = np.array(C)
    for _ in range(25):
        lab = np.argmin(((low[:, None, :] - C[None]) ** 2).sum(2), axis=1)
        C = np.array([low[lab == k].mean(0) if (lab == k).any() else C[k] for k in range(4)])
    n = np.bincount(lab, minlength=4)
    if n.min() < 0.04 * len(low): return torso_yaw(S)
    # front pair / hind pair: the two-and-two split with the widest gap; the axis runs between the pair midpoints
    best = None
    for a, b in ((0, 1), (0, 2), (0, 3)):
        o = [k for k in range(4) if k not in (a, b)]; m1 = (C[a] + C[b]) / 2; m2 = (C[o[0]] + C[o[1]]) / 2; gap = np.linalg.norm(m1 - m2); wid = max(np.linalg.norm(C[a] - C[b]), np.linalg.norm(C[o[0]] - C[o[1]]))
        if best is None or gap > best[0]: best = (gap, wid, m1 - m2)
    gap, wid, v = best
    log('feet axis: %.1f deg off Y, pair gap %.2f, pair width %.2f' % (math.degrees((math.atan2(v[0], v[1]) + math.pi / 2) % math.pi - math.pi / 2), gap, wid))
    if gap < wid * 1.1: return torso_yaw(S)
    th = math.atan2(v[0], v[1]); th = (th + math.pi / 2) % math.pi - math.pi / 2
    if abs(th) <= math.radians(3): return torso_yaw(S)   # feet in line, but the trunk itself may still be turned (a twisted stance)
    return th if abs(th) < math.radians(40) else 0.0


def normalise(ob, kind, height, flip, turn=True):
    V = verts(ob); S = surface_points(ob, 120000)
    if kind == 'quad':   # long axis must run front-back (Y); a model standing sideways is turned 90 degrees
        d = V.max(0) - V.min(0)
        if turn and d[0] > d[1] * 1.15:
            R = np.array(rot('Z', math.pi / 2)).T; V = V @ R; S = S @ R; log('quad stood along X: turned 90 deg')
        th = quad_axis_yaw(S) if turn else 0.0   # a model standing askew walks crab-wise: its spine is laid on the Y axis
        if th: R = np.array(rot('Z', th)).T; V = V @ R; S = S @ R; log('quad stood %.1f deg askew (line through its feet): turned straight' % math.degrees(th))
    lo, hi = V.min(0), V.max(0); f = height / (hi[2] - lo[2]); V = (V - [0, 0, lo[2]]) * f; S = (S - [0, 0, lo[2]]) * f
    lo, hi = V.min(0), V.max(0); c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0]); V -= c; S -= c
    back = facing_backwards(S, kind)
    if flip: back = not back
    if back:
        V[:, :2] *= -1; S[:, :2] *= -1; log('model faced backwards: turned 180 deg' + (' (forced by --flip)' if flip else ''))
    if kind == 'quad':   # centre x on the body, not on a tail curled off to one side
        hi_ = S[:, 2] > 0.35 * height; cx = (np.percentile(S[hi_, 0], 5) + np.percentile(S[hi_, 0], 95)) / 2; V[:, 0] -= cx; S[:, 0] -= cx
        if abs(cx) > 0.02 * height: log('quad: body centre was %.3f x height off the bounding-box centre: re-centred on the body' % (cx / height))
    if kind == 'humanoid':   # centre on the feet, not on a weapon or a cape
        ft = S[S[:, 2] < 0.06 * height]
        if len(ft): V[:, 1] -= (ft[:, 1].min() + ft[:, 1].max()) / 2
    set_verts(ob, V); return V


def facing_backwards(V, kind):
    """front is -Y (glTF +Z). humanoid: toes stick out further than heels; quad: the head end is higher and heavier."""
    H = V[:, 2].max()
    if kind == 'humanoid':
        sc = 0.0
        for s in (-1, 1):
            side = V[(V[:, 0] * s > 0.01 * H) & (np.abs(V[:, 0]) < 0.2 * H)]
            foot = side[side[:, 2] < 0.035 * H]; shin = side[(side[:, 2] > 0.12 * H) & (side[:, 2] < 0.2 * H)]
            if len(foot) < 5 or len(shin) < 5: continue
            c = np.median(shin[:, 1]); sc += (c - foot[:, 1].min()) - (foot[:, 1].max() - c)
        log('facing test (toe reach front minus back): %.3f m' % sc); return sc < -0.01 * H
    if kind == 'quad':   # head + neck hang out past the front legs much more than rump + tail past the hind legs
        low = V[V[:, 2] < 0.1 * H]; ys = np.sort(low[:, 1]); g = np.diff(ys); ym = ys[np.argmax(g)]
        yf = ys[0]; yb = ys[-1]; hi = V[:, 2] > 0.4 * H; nf = (hi & (V[:, 1] < yf)).sum(); nb = (hi & (V[:, 1] > yb)).sum()   # high surface only: a long tail hangs low
        log('facing test (surface ahead of front legs / behind hind legs): %d / %d' % (nf, nb)); return nb > nf
    return False


# =====================================================================================================================
# 2. the UAL clip library (read straight from the .glb, so clips act exactly as in three.js)
# =====================================================================================================================
class GLB:
    def __init__(s, path):
        d = open(path, 'rb').read(); off = 12; s.bin = b''
        while off < len(d):
            L, T = struct.unpack('<II', d[off:off + 8]); ch = d[off + 8:off + 8 + L]
            if T == 0x4E4F534A: s.j = json.loads(ch)
            elif T == 0x004E4942: s.bin = ch
            off += 8 + L

    def acc(s, i):
        a = s.j['accessors'][i]; bv = s.j['bufferViews'][a['bufferView']]
        dt = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        assert bv.get('byteStride', 0) in (0, np.dtype(dt).itemsize * n)
        return np.frombuffer(s.bin, dt, a['count'] * n, bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], n).astype(np.float64)


def trs(t, r, s):
    m = Quaternion((r[3], r[0], r[1], r[2])).to_matrix().to_4x4()
    for i in range(3):
        for k in range(3): m[k][i] *= s[i]
    m.translation = Vector(t); return m


class Library:
    def __init__(s, path=UAL):
        g = GLB(path); J = g.j; N = J['nodes']; s.names = [n.get('name', '') for n in N]; s.idx = {n: i for i, n in enumerate(s.names)}
        s.parent = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
        s.rest = [(n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]), n.get('scale', [1, 1, 1])) for n in N]
        sk = J['skins'][0]; s.joints = sk['joints']; ibm = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4)
        mesh_node = [i for i, n in enumerate(N) if 'skin' in n][0]; Mm = s.world_of(mesh_node, {})
        s.bind = {s.names[j]: Mm @ Matrix(np.linalg.inv(ibm[k].T).tolist()) for k, j in enumerate(s.joints)}   # glTF world bind pose (T-pose)
        s.clips = {}
        for a in J['animations']:
            ch = {}
            for c in a['channels']:
                sm = a['samplers'][c['sampler']]; t = g.acc(sm['input'])[:, 0]; v = g.acc(sm['output'])
                if sm.get('interpolation') == 'CUBICSPLINE': v = v[1::3]
                ch.setdefault(c['target']['node'], {})[c['target']['path']] = (t, v, sm.get('interpolation', 'LINEAR'))
            s.clips[a['name']] = (ch, max(x[0][-1] for d in ch.values() for x in d.values()))

    def add(s, path):
        """clips of another GLB made on this skeleton (mixamo2ual.py), matched by node name"""
        g = GLB(path); N = g.j['nodes']; got = []
        for a in g.j.get('animations', []):
            ch = {}
            for c in a['channels']:
                i = s.idx.get(N[c['target']['node']].get('name', ''))
                if i is None: continue
                sm = a['samplers'][c['sampler']]; t = g.acc(sm['input'])[:, 0]; v = g.acc(sm['output'])
                if sm.get('interpolation') == 'CUBICSPLINE': v = v[1::3]
                ch.setdefault(i, {})[c['target']['path']] = (t, v, sm.get('interpolation', 'LINEAR'))
            if ch: s.clips[a['name']] = (ch, max(x[0][-1] for d in ch.values() for x in d.values())); got.append(a['name'])
        return got

    def world_of(s, i, loc, memo=None):
        memo = {} if memo is None else memo
        if i in memo: return memo[i]
        t, r, sc = loc.get(i, s.rest[i]); m = trs(t, r, sc)
        if i in s.parent: m = s.world_of(s.parent[i], loc, memo) @ m
        memo[i] = m; return m

    def local(s, clip, tt):
        ch, dur = s.clips[clip]; out = {}
        for i, d in ch.items():
            t0, r0, s0 = s.rest[i]; vals = {}
            for p, (t, v, interp) in d.items():
                x = min(max(tt, t[0]), t[-1]); k = int(np.searchsorted(t, x, 'right') - 1); k = min(max(k, 0), len(t) - 1)
                if k >= len(t) - 1 or interp == 'STEP': vals[p] = v[k]; continue
                f = (x - t[k]) / max(t[k + 1] - t[k], 1e-9)
                if p == 'rotation':
                    qa = Quaternion((v[k][3], *v[k][:3])); qb = Quaternion((v[k + 1][3], *v[k + 1][:3])); q = qa.slerp(qb, f); vals[p] = [q.x, q.y, q.z, q.w]
                else: vals[p] = v[k] * (1 - f) + v[k + 1] * f
            out[i] = (vals.get('translation', t0), vals.get('rotation', r0), vals.get('scale', s0))
        return out

    def pose(s, clip, tt, blend=None):
        """world rotation (Blender frame, as a bone matrix) per joint name + pelvis position (Blender world)"""
        loc = s.local(clip, tt)
        if blend:   # blend=(clip2, time2, weight): local-space slerp
            c2, t2, w = blend; l2 = s.local(c2, t2)
            for i in set(loc) | set(l2):
                a = loc.get(i, s.rest[i]); b = l2.get(i, s.rest[i])
                qa = Quaternion((a[1][3], *a[1][:3])); qb = Quaternion((b[1][3], *b[1][:3])); q = qa.slerp(qb, w)
                loc[i] = (np.array(a[0]) * (1 - w) + np.array(b[0]) * w, [q.x, q.y, q.z, q.w], a[2])
        memo = {}; R = {}
        for n in BONES_H:
            m = s.world_of(s.idx[n], loc, memo); R[n] = CBI @ m.to_3x3().normalized()
        p = CBI @ s.world_of(s.idx['pelvis'], loc, memo).translation
        return R, p

    def bind_frames(s):
        return {n: CBI @ s.bind[n].to_3x3().normalized() for n in s.bind}, {n: CBI @ s.bind[n].translation for n in s.bind}

    def parent_name(s, n):
        i = s.parent.get(s.idx[n]); return s.names[i] if i is not None and s.names[i] in s.bind else None


# humanoid bones (parent) — the Quaternius/UE mannequin names hero2.html expects; fingers left out (mitten hands)
HUM = [('root', None), ('pelvis', 'root'), ('spine_01', 'pelvis'), ('spine_02', 'spine_01'), ('spine_03', 'spine_02'),
       ('neck_01', 'spine_03'), ('Head', 'neck_01')]
for _s in 'lr':
    HUM += [('clavicle_' + _s, 'spine_03'), ('upperarm_' + _s, 'clavicle_' + _s), ('lowerarm_' + _s, 'upperarm_' + _s), ('hand_' + _s, 'lowerarm_' + _s),
            ('thigh_' + _s, 'pelvis'), ('calf_' + _s, 'thigh_' + _s), ('foot_' + _s, 'calf_' + _s), ('ball_' + _s, 'foot_' + _s)]
BONES_H = [b for b, _ in HUM]
# which point each bone aims at (to swing the library's bone frame onto this mesh's limb)
AIM = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'Head', 'Head': '@up'}
for _s in 'lr':
    AIM.update({'clavicle_' + _s: 'upperarm_' + _s, 'upperarm_' + _s: 'lowerarm_' + _s, 'lowerarm_' + _s: 'hand_' + _s, 'hand_' + _s: 'middle_01_' + _s,
                'thigh_' + _s: 'calf_' + _s, 'calf_' + _s: 'foot_' + _s, 'foot_' + _s: 'ball_' + _s, 'ball_' + _s: 'ball_leaf_' + _s})


# =====================================================================================================================
# 3. humanoid: find the joints by slicing the T-pose mesh
# =====================================================================================================================
LEGOPT = {}   # --hip-x / --knee (x height): hand-set hip joint offset from the centre line and knee height
def human_joints(V, hip=None, arm_z=None, straight=False):
    H = V[:, 2].max(); x, y, z = V[:, 0], V[:, 1], V[:, 2]; J = {}; info = {}

    def band(zz, h=0.008):
        return np.abs(z - zz) < h * H
    # crotch: the legs are two pieces low down; the crotch is where they join for good (boot cuffs or knee pads may touch briefly)
    zs = np.arange(0.12 * H, 0.66 * H, 0.01 * H); merged = []
    for zz in zs:
        m = band(zz) & (np.abs(x) < 0.22 * H); iv = intervals(x[m], 0.008 * H)
        merged.append(any(a < -0.004 * H and b_ > 0.004 * H for a, b_, _ in iv))
    merged = np.array(merged); crotch = None; seen_legs = (~merged[zs < 0.3 * H]).sum() >= 3
    if seen_legs:
        for i, zz in enumerate(zs):
            if zz > 0.3 * H and merged[i:i + 7].all(): crotch = zz; break
    skirt = crotch is None or crotch < 0.36 * H
    if skirt: crotch = 0.47 * H
    sep = [zz for zz, mg in zip(zs, merged) if not mg and zz < crotch]   # hem of a dress/robe: highest height where the legs show apart
    info['hem'] = round((max(sep) if sep else 0.12 * H) / H, 3) if skirt else None
    info['crotch'] = round(crotch / H, 3); info['skirt'] = bool(skirt)
    # arms: going out from the middle, the lowest point above the waist jumps up where the arm leaves the torso (armpit)
    waist = crotch + 0.16 * H; up = z > waist; arms = {}
    for s, side in (('l', 1), ('r', -1)):
        sx = x * side; m = up & (sx > 0); tip = sx[m].max()
        fr = m & (y < np.median(y[m & (sx < 0.08 * H)]))   # front half only: capes and quivers hang behind/over the shoulders
        bins = np.arange(0.0, tip, 0.01 * H); zmin = []
        for b in bins:
            k = fr & (sx >= b) & (sx < b + 0.01 * H); zmin.append(z[k].min() if k.any() else np.nan)
        zmin = np.array(zmin); base = np.nanmin(zmin[:5]); armpit = None
        wide = [np.ptp(x[band(zz) & (x * side > 0)]) if (band(zz) & (x * side > 0)).any() else 0 for zz in np.arange(waist, H, 0.01 * H)]
        zarm = waist + 0.01 * H * int(np.argmax(wide)); thr = max(zarm - 0.05 * H, base + 0.06 * H)
        for i, b in enumerate(bins):
            if b > 0.04 * H and zmin[i] > thr: armpit = b; break
        if armpit is None or armpit > 0.145 * H or armpit < 0.07 * H:
            log('armpit (%s) looks wrong (cape or sleeves?): using 0.11 x height' % (None if armpit is None else round(armpit / H, 3))); armpit = 0.11 * H
        # centre line of the arm, bin by bin, following the piece nearest to the previous centre
        line = []; low = H; prev = arm_z * H if arm_z else None   # --arm-z: follow the piece at that height (big ears or horns would be taken for the arms)
        for b in np.arange(armpit, tip, 0.01 * H):
            k = m & (sx >= b) & (sx < b + 0.012 * H) & (z > base + 0.01 * H)
            if not k.any(): continue
            iv = intervals(z[k], 0.02 * H)
            pick = max(iv, key=lambda t: t[2]) if prev is None else min(iv, key=lambda t: abs((t[0] + t[1]) / 2 - prev))
            zc = (pick[0] + pick[1]) / 2; kk = k & (z >= pick[0]) & (z <= pick[1]); prev = zc
            line.append((side * (b + 0.006 * H), y[kk].mean(), zc)); low = pick[0]
        # long arms in a steep A-pose run on below the waist cut (orc_archer: forearm and hand under it): when the traced arm piece
        # still touches the cut at the end, follow it on downwards, slice by slice, staying on the piece nearest the last centre
        log('arm %s trace end %s low %.3f waist %.3f tip %.3f' % (s, np.round(np.array(line[-1]) / H, 3) if line else None, low / H, waist / H, tip / H))
        if line and low < waist + 0.03 * H:
            # the arm lies against the torso there, so a slice is one piece with the body: follow the arm's OUTER edge instead
            # (centre = edge - half an arm), down to where the outer edge falls back inward (fingertips) or nothing is left
            px = abs(line[-1][0]); last = line[-1][2]; ext = []; hw = 0.022 * H; ox = px + hw
            for zz in np.arange(line[-1][2] - 0.01 * H, crotch - 0.25 * H, -0.01 * H):
                k = band(zz, 0.006) & (x * side > ox - 0.08 * H) & (x * side < ox + 0.05 * H)
                if not k.any():
                    if last - zz > 0.03 * H: break
                    continue
                o = np.percentile(x[k] * side, 98)
                if o < ox - 0.035 * H: break   # the edge fell back inward: past the fingertips, onto the thigh/skirt
                ox = o; last = zz; kk = k & (x * side > ox - 2 * hw); ext.append((side * (ox - hw), y[kk].mean(), zz))
            if len(ext) > 3: line += ext; log('arm %s runs on below the waist: followed its outer edge down to %.2f (x height)' % (s, ext[-1][2] / H))
        line = np.array(line); arms[s] = (armpit, tip, line)
    info['armpit'] = round(float(np.mean([arms[s][0] for s in 'lr'])) / H, 3)
    for s, side in (('l', 1), ('r', -1)):
        armpit, tip, line = arms[s]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        if seg[-1] < 0.2 * H or tip < 0.27 * H:   # arms modelled hanging down (A-pose close to the body, thin skeleton arms): the sideways trace stops at the shoulder; follow the arm down instead
            dn = []; px = line[0, 0] * side; last = line[0, 2]
            for zz in np.arange(line[0, 2], crotch - 0.2 * H, -0.01 * H):
                k = band(zz, 0.006) & (x * side > 0.6 * armpit)
                if not k.any(): continue
                iv = [t for t in intervals(x[k] * side, 0.012 * H) if -0.012 * H < (t[0] + t[1]) / 2 - px < 0.04 * H]   # a hanging arm goes straight down or out, never in towards the hips
                if not iv:
                    if last - zz > 0.04 * H: break
                    continue
                t = min(iv, key=lambda t: abs((t[0] + t[1]) / 2 - px)); kk = k & (x * side >= t[0]) & (x * side <= t[1]); px = (t[0] + t[1]) / 2; last = zz
                dn.append((side * px, y[kk].mean(), zz))
            if len(dn) > 10 and dn[0][2] - dn[-1][2] > 0.25 * H:
                line = np.array(dn); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
                log('arm %s hangs down: traced from the shoulder to %.2f (x height), %.2f long' % (s, line[-1, 2] / H, seg[-1] / H))
            else: log('arm %s: short sideways trace (%.2f) but no hanging arm found (%d slices, %.2f down)' % (s, seg[-1] / H, len(dn), (dn[0][2] - dn[-1][2]) / H if dn else 0))
        at = lambda d: np.array([np.interp(d, seg, line[:, i]) for i in range(3)])
        sh = at(0.0) + [side * 0.006 * H, 0, 0]; Lr = seg[-1] + 0.006 * H
        J['upperarm_' + s] = sh; J['lowerarm_' + s] = at(0.35 * Lr); J['hand_' + s] = at(0.69 * Lr); J['middle_01_' + s] = at(0.86 * Lr); J['tip_' + s] = at(Lr)
    zsh = (J['upperarm_l'][2] + J['upperarm_r'][2]) / 2; info['shoulder_z'] = round(zsh / H, 3)
    chest = band(zsh - 0.08 * H, 0.02) & (np.abs(x) < info['armpit'] * H); ych = y[chest].mean() if chest.any() else 0
    for s, side in (('l', 1), ('r', -1)):
        J['clavicle_' + s] = np.array([side * 0.017 * H, ych - 0.02 * H, zsh + 0.021 * H])
    # legs
    hipz = hip * H if hip else crotch + 0.06 * H; ank = 0.047 * H   # --hip: the hip joint height given (x height): a long coat or tassets hide where the legs really join
    for s, side in (('l', 1), ('r', -1)):
        def cen(zz, h=0.012):
            k = band(zz, h) & (x * side > 0.004 * H) & (x * side < 0.2 * H)
            if not k.any(): return np.array([side * 0.06 * H, 0, zz])
            if np.ptp(y[k]) > 0.14 * H:   # a tail (kobold, lizardman) crossing the slice behind the leg: keep the cluster in front, nearest the body's centre line in depth
                ym = np.median(y[k & (np.abs(y) < 0.1 * H)]) if (k & (np.abs(y) < 0.1 * H)).any() else np.median(y[k]); k = k & (np.abs(y - ym) < 0.08 * H)
            return np.array([x[k].mean(), y[k].mean(), zz])
        th = cen(crotch - 0.08 * H) if not skirt else cen(0.15 * H)
        kz = LEGOPT['knee'] * H if LEGOPT.get('knee') else ank + 0.5 * (hipz - ank); kn = cen(kz) if not skirt else cen(min(kz, 0.2 * H)) * [1, 1, 0] + [0, 0, kz]
        an = cen(ank, 0.01)
        f = (x * side > 0.004 * H) & (x * side < 0.2 * H) & (z < 0.03 * H); toe = y[f].min() if f.any() else an[1] - 0.07 * H; heel = y[f].max() if f.any() else an[1] + 0.03 * H
        J['thigh_' + s] = np.array([side * LEGOPT['hip_x'] * H if LEGOPT.get('hip_x') else th[0], 0, hipz]); J['calf_' + s] = kn; J['foot_' + s] = np.array([an[0], max(an[1], heel - 0.035 * H), ank])
        J['ball_' + s] = np.array([an[0], toe + 0.3 * (heel - toe), 0.008 * H]); J['ball_leaf_' + s] = np.array([an[0], toe, 0.008 * H])
    if skirt and straight and info['hem'] and info['hem'] * H > ank + 0.04 * H:   # --legs-straight: under a robe the thigh/knee slices measure the cloth, not the leg
        # (knee pushed out past the ankle = bowed shins): take the leg line from the shin that shows below the hem and run hip -> knee -> ankle on it
        zl = np.arange(ank + 0.012 * H, info['hem'] * H - 0.008 * H, 0.006 * H)
        for s, side in (('l', 1), ('r', -1)):
            C = []
            for zz in zl:
                k = band(zz, 0.004) & (x * side > 0.004 * H) & (x * side < 0.14 * H)
                if k.sum() > 8: C.append([x[k].mean(), y[k].mean()])
            if len(C) < 3: continue
            C = np.array(C); lx = float(np.median(C[:, 0])); ly = float(np.median(C[:, 1])); hx = side * min(max(abs(lx) * 1.04, 0.044 * H), 0.062 * H)
            old = (J['thigh_' + s][0] / H, J['calf_' + s][0] / H, J['foot_' + s][0] / H)
            kz = J['calf_' + s][2]; t = (hipz - kz) / (hipz - ank); kx = hx + (lx - hx) * (1 - t) if False else lx + (hx - lx) * ((kz - ank) / (hipz - ank))
            J['thigh_' + s][0] = hx; J['calf_' + s] = np.array([kx, ly - 0.004 * H, kz]); J['foot_' + s][0] = lx; J['ball_' + s][0] = lx; J['ball_leaf_' + s][0] = lx
            log('legs straight %s: hip/knee/ankle x %.3f/%.3f/%.3f -> %.3f/%.3f/%.3f (x height)' % ((s,) + old + (hx / H, kx / H, lx / H)))
    def ctr(zz, h=0.012):
        k = band(zz, h) & (np.abs(x) < 0.1 * H); return y[k].mean() if k.any() else 0.0
    pz = hipz - 0.013 * H; nz = zsh + 0.176 * (H - zsh); hz = zsh + 0.40 * (H - zsh)
    for n, zz in (('pelvis', pz), ('spine_01', pz + 0.235 * (nz - pz)), ('spine_02', pz + 0.45 * (nz - pz)), ('spine_03', pz + 0.70 * (nz - pz)), ('neck_01', nz), ('Head', hz)):
        J[n] = np.array([0.0, ctr(zz), zz])
    if LEGOPT.get('spine_line'):   # --spine-line: the spine joints on one straight line from the hips to the neck (side view). The surface centre zigzags with a fur
        p_, n_ = J['pelvis'], J['neck_01']   # collar, a pack or pouches, and a spine bone aimed along a zigzag pitches its part of the body in every clip (seat pushed out behind)
        for n in ('spine_01', 'spine_02', 'spine_03'): y0 = J[n][1]; J[n][1] = p_[1] + (n_[1] - p_[1]) * (J[n][2] - p_[2]) / (n_[2] - p_[2]); log('spine line: %s y %.3f -> %.3f (x height)' % (n, y0 / H, J[n][1] / H))
    for s in 'lr': J['thigh_' + s][1] = J['pelvis'][1] - 0.005 * H
    if skirt and straight:   # --legs-straight, side view: knee on the hip -> ankle line, a touch forward (no backward-kinked shins)
        for s in 'lr':
            a_, k_, f_ = J['thigh_' + s], J['calf_' + s], J['foot_' + s]; t = (a_[2] - k_[2]) / (a_[2] - f_[2])
            y0 = k_[1]; k_[1] = a_[1] + t * (f_[1] - a_[1]) - 0.006 * H; log('legs straight %s: knee y %.3f -> %.3f (x height)' % (s, y0 / H, k_[1] / H))
    J['@up'] = J['Head'] + [0, 0, 0.1 * H]; J['root'] = np.zeros(3); J['headtop'] = np.array([0, J['Head'][1], H])
    log('humanoid landmarks (x height): ' + ', '.join('%s %s' % kv for kv in info.items() if kv[1] is not None))
    return J, info


def build_armature(name, bones, heads, tails):
    ad = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, ad); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for b, p in bones:
        e = ad.edit_bones.new(b); e.head = Vector(heads[b]); t = Vector(tails[b])
        if (t - e.head).length < 1e-4: t = e.head + Vector((0, 0, 0.02))
        e.tail = t; e.roll = 0
        if p: e.parent = ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return ob


def set_frames(arm, frames):
    """give each bone a given rest frame (3x3, Blender bone matrix) keeping its head"""
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for n, R in frames.items():
        e = arm.data.edit_bones[n]; L = max(e.length, 0.02); M = R.to_4x4(); M.translation = e.head.copy(); e.matrix = M; e.length = L
    bpy.ops.object.mode_set(mode='OBJECT')


# =====================================================================================================================
# 4. skin weights: heat (bone glow) on a watertight voxel copy, copied back by nearest points; distance fallback
# =====================================================================================================================
def proxy_of(ob, H, res=110, thick=False):
    p = bpy.data.objects.new('Proxy', ob.data.copy()); bpy.context.scene.collection.objects.link(p)
    if thick:   # open single-sided surfaces (a torso modelled as a bare shell) vanish in the voxel remesh and, thickened, stay a hollow
        # shell the spine's heat never reaches (the arms took the whole chest): build a SOLID proxy instead - surface samples into a voxel
        # grid, closed by 2 voxels (small gaps), the outside flood-filled, every enclosed voxel solid, eroded back, marching cubes
        from skimage import measure
        me0 = ob.data; me0.calc_loop_triangles(); co = verts(ob); tri = np.array([lt.vertices[:] for lt in me0.loop_triangles])
        vs = H / res; A, B, C = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]; L = np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - A, axis=1))
        n = np.clip(np.ceil(L / (0.5 * vs)).astype(int), 1, 40); pts = [co]
        for k in np.unique(n):
            sel = n == k; u, v = np.meshgrid(np.arange(k + 1), np.arange(k + 1)); m_ = (u + v) <= k; u = u[m_] / k; v = v[m_] / k
            pts.append((A[sel][:, None] + (B[sel] - A[sel])[:, None] * u[None, :, None] + (C[sel] - A[sel])[:, None] * v[None, :, None]).reshape(-1, 3))
        pts = np.concatenate(pts); lo = pts.min(0) - 4 * vs; ix = np.floor((pts - lo) / vs).astype(int); G = np.zeros(ix.max(0) + 5, bool); G[ix[:, 0], ix[:, 1], ix[:, 2]] = True
        G = ndimage.binary_dilation(G, iterations=2); G = ndimage.binary_fill_holes(G); G = ndimage.binary_erosion(G, iterations=2)
        vv, ff, _, _ = measure.marching_cubes(np.pad(G, 1).astype(np.float32), 0.5); vv = (vv - 1) * vs + lo
        me = bpy.data.meshes.new('ProxySolid'); me.from_pydata(vv.tolist(), [], ff.tolist()); me.update(); p.data = me
        log('proxy: solid voxel fill (%d voxels inside)' % int(G.sum()))
    else:
        m = p.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = H / res
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get())); p.modifiers.clear(); p.data = me
    # keep the outer shell only (voxel remesh of layered clothes leaves inner cavity shells, which break heat weighting)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(p.data); bm.verts.ensure_lookup_table(); seen = set(); comps = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        comp = []; st = [v0]; seen.add(v0.index)
        while st:
            v = st.pop(); comp.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen: seen.add(o.index); st.append(o)
        comps.append(comp)
    # the outer shell is the largest component; a body whose top and bottom are separate shells (open torso over open trousers: orc_archer)
    # voxelises into two big pieces, so every other big piece whose box is not inside a kept one is kept too (inner cavity shells are)
    comps.sort(key=len, reverse=True); best = list(comps[0]); boxes = []
    bb = lambda c: (np.min([v.co for v in c], 0), np.max([v.co for v in c], 0))
    if not thick and bb(comps[0])[1][2] - bb(comps[0])[0][2] < 0.75 * H:   # the outer shell lost the upper (or lower) body
        bm.free(); bpy.data.objects.remove(p); log('proxy: the largest shell spans only part of the height: remeshing with thickness'); return proxy_of(ob, H, res, True)
    boxes.append(bb(comps[0]))
    for c in comps[1:]:
        if len(c) < 0.02 * len(comps[0]): break
        lo, hi = bb(c); tol = 2 * H / res
        if any((lo >= L - tol).all() and (hi <= U + tol).all() for L, U in boxes): continue
        boxes.append((lo, hi)); best += c; log('proxy: kept a second shell of %d verts' % len(c))
    keep = set(v.index for v in best); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context='VERTS'); bm.to_mesh(p.data); bm.free(); me = p.data
    if len(me.polygons) > 40000:
        d = p.modifiers.new('d', 'DECIMATE'); d.ratio = 40000 / len(me.polygons); bpy.context.view_layer.update()
        me2 = bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get())); p.modifiers.clear(); p.data = me2
    return p


def group_matrix(ob, names):
    W = np.zeros((len(ob.data.vertices), len(names))); gi = {g.index: names.index(g.name) for g in ob.vertex_groups if g.name in names}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in gi: W[v.index, gi[g.group]] = g.weight
    return W


def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def distance_weights(P, segs, H):
    D = np.stack([seg_dist(P, a, b) for a, b in segs], 1); dmin = D.min(1, keepdims=True)
    W = np.where(D < dmin * 1.35 + 0.015 * H, 1.0 / (D + 0.01 * H) ** 4, 0); return W


def skin(ob, arm, deform, H, method='heat', allow=None, post=None, need=()):
    """allow: optional (P, names) -> mask of allowed bones per vertex, to stop weights jumping between body parts.
    need: bones that must get some heat weight (a grid that leaves one of them empty counts as failed)"""
    names = list(deform); P = verts(ob); segs = [(np.array(arm.data.bones[n].head_local), np.array(arm.data.bones[n].tail_local)) for n in names]
    W = None
    if method == 'heat':
        for b in arm.data.bones: b.use_deform = b.name in deform
        for res in (110, 80, 95, 130, 65):   # Blender's heat solver fails now and then on a given voxel grid; another grid usually works
            t = time.time(); px = proxy_of(ob, H, res)
            bpy.ops.object.select_all(action='DESELECT'); px.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active = arm
            try: bpy.ops.object.parent_set(type='ARMATURE_AUTO')
            except Exception as e: log('heat weights failed:', e)
            Wp = group_matrix(px, names); Pp = verts(px); bad = (Wp.sum(1) < 1e-4).mean()
            # a grid can also "succeed" while whole limbs get no weight at all (seen on furry wolves: every leg bone 0, the legs
            # rode on the spine and slid along under the body); treat many dead bones as a failed grid too
            dead = [n for n, x in zip(names, Wp.sum(0)) if x < 1e-3]
            log('heat weights on %d-vert proxy (grid %d): %.1f%% unreached, %d/%d bones without weight (%.1fs)' % (len(Pp), res, bad * 100, len(dead), len(names), time.time() - t))
            if dead: log('  no weight on', ','.join(dead))
            if dead and need and set(dead) & set(need): log('  grid rejected, no weight on', sorted(set(dead) & set(need)))
            if bad < 0.08 and len(dead) <= 0.3 * len(names) and not set(dead) & set(need):
                good = Wp.sum(1) > 1e-4; tree = cKDTree(Pp[good]); d, i = tree.query(P, k=4); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True)
                W = (Wp[good][i] * w[:, :, None]).sum(1); bpy.data.objects.remove(px); break
            bpy.data.objects.remove(px)
        if W is None: log('heat weighting kept failing: falling back to distance weights')
    if W is None: W = distance_weights(P, segs, H); log('distance (envelope) weights')
    if allow is not None:
        A = allow(P, names); W2 = W * A; fb = distance_weights(P, segs, H) * A
        W = np.where(W2.sum(1, keepdims=True) > 1e-4, W2, fb)
    empty = W.sum(1) < 1e-6
    if empty.any(): W[empty] = distance_weights(P[empty], segs, H)[:]
    if post is not None: W = post(P, names, W / np.maximum(W.sum(1, keepdims=True), 1e-9))
    # 4 strongest influences, normalised
    idx = np.argsort(-W, 1)[:, :4]; keep = np.zeros_like(W, bool); np.put_along_axis(keep, idx, True, 1); W = np.where(keep, W, 0); W[W < 0.01] = 0
    none = W.sum(1) < 1e-6   # nothing left (every allowed bone too far): ride with the nearest skinned vertex instead of staying behind at the origin
    if none.any() and not none.all(): W[none] = W[~none][cKDTree(P[~none]).query(P[none])[1]]; log('%d vertices without any weight: copied from their nearest skinned neighbour' % none.sum())
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear(); G = [ob.vertex_groups.new(name=n) for n in names]
    for j, g in enumerate(G):
        nz = np.nonzero(W[:, j])[0]
        for v in nz: g.add([int(v)], float(W[v, j]), 'REPLACE')
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    return W


# =====================================================================================================================
# 5. baking clips: armature-space rotation per bone (+ root/pelvis position) per frame -> pose keys -> NLA track
# =====================================================================================================================
def order(arm):
    out = []; todo = [b for b in arm.data.bones if b.parent is None]
    while todo:
        b = todo.pop(0); out.append(b); todo += list(b.children)
    return out


def bake(arm, name, n, posefn):
    """posefn(i) -> (R: {bone: 3x3 armature-space rotation}, T: {bone: head position}, S: {bone: local scale})"""
    arm.animation_data_create(); act = bpy.data.actions.new(name); arm.animation_data.action = act; bones = order(arm); prevq = {}
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    for i in range(n + 1):
        R, T, S = posefn(i); P = {}
        for b in bones:
            rest = b.matrix_local; base = P[b.parent.name] @ (b.parent.matrix_local.inverted() @ rest) if b.parent else rest.copy()
            head = Vector(T[b.name]) if b.name in T else base.translation
            r = R.get(b.name, base.to_3x3().normalized()); Pd = Matrix.Translation(head) @ r.to_4x4(); P[b.name] = Pd
            basis = base.inverted() @ Pd; q = basis.to_quaternion()
            if b.name in prevq and q.dot(prevq[b.name]) < 0: q.negate()
            prevq[b.name] = q; pb = arm.pose.bones[b.name]; pb.rotation_quaternion = q; pb.location = basis.translation
            pb.scale = S.get(b.name, (1, 1, 1))
            pb.keyframe_insert('rotation_quaternion', frame=i); pb.keyframe_insert('location', frame=i)
            if b.name in S or i == 0: pb.keyframe_insert('scale', frame=i)
    tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 0, act); arm.animation_data.action = None
    for pb in arm.pose.bones: pb.matrix_basis = Matrix()
    return act


# =====================================================================================================================
# 6. humanoid
# =====================================================================================================================
def rig_humanoid(ob, H, args):
    V = surface_points(ob)
    held_c = []   # --held: a weapon modelled in the right fist (boss meshes): capsules "x0,y0,z0;x1,y1,z1;r" (x height, butt -> head), '|' between capsules
    for c in (getattr(args, 'held', None) or '').split('|'):
        if c.strip():
            q = [tuple(map(float, t.split(','))) for t in c.split(';')]; held_c.append((np.array(q[0]) * H, np.array(q[1]) * H, q[2][0] * H))
    if held_c:   # the joint search must not see the weapon (the arm trace ran on up the club to its head)
        mk = np.zeros(len(V), bool)
        for p0, p1, r in held_c: mk |= seg_dist(V, p0, p1) < r
        V = V[~mk]; log('held weapon: %d surface points hidden from the joint search' % int(mk.sum()))
    bw = None   # --back-wings "y0,x0": wings / tail modelled behind the back (deeper than y0 x height; hair between +-x0 is left alone)
    if getattr(args, 'back_wings', None):   # the joint search must not see them (they pulled the pelvis and spine back out of the body)
        bw = [float(t) * H for t in args.back_wings.split(',')]; mk = (V[:, 1] > bw[0]) & ((V[:, 2] < bw[4]) if len(bw) > 4 else True); V = V[~mk]; log('back wings: %d surface points hidden from the joint search' % int(mk.sum()))
    LEGOPT.update(hip_x=getattr(args, 'hip_x', None), knee=getattr(args, 'knee', None), spine_line=getattr(args, 'spine_line', False))
    J, info = human_joints(V, args.hip, args.arm_z, args.legs_straight); lib = Library(); BF, BP = lib.bind_frames()
    if getattr(args, 'arm_joints', None):   # --arm-joints: shoulder, elbow, wrist, fingertip given by hand (side x, height z in m; mirrored to the right arm)
        pts = [tuple(map(float, q.split(','))) for q in args.arm_joints.split(';')]
        for s, side in (('l', 1), ('r', -1)):
            for nm, q in zip(('upperarm_', 'lowerarm_', 'hand_', 'tip_'), pts):   # "x,z" or "x,z,y": y (depth) given, or the mean depth of the surface there
                px_, pz_ = q[0], q[1]   # (with wings or a cape right behind the arm that mean lands behind it: give y)
                k = (np.abs(V[:, 0] * side - px_) < 0.04) & (np.abs(V[:, 2] - pz_) < 0.04); py_ = q[2] if len(q) > 2 else V[k, 1].mean() if k.any() else J['upperarm_' + s][1]
                J[nm + s] = np.array([side * px_, py_, pz_])
            J['middle_01_' + s] = J['hand_' + s] + (J['tip_' + s] - J['hand_' + s]) * 0.55
        log('arm joints given by --arm-joints:', args.arm_joints)
    if getattr(args, 'arm_joints_r', None):   # --arm-joints-r: right arm only, full 3D (x height): shoulder; elbow; wrist; fingertip (a weapon in the fist misleads the trace)
        q = [np.array(tuple(map(float, t.split(',')))) * H for t in args.arm_joints_r.split(';')]
        for nm, p in zip(('upperarm_r', 'lowerarm_r', 'hand_r', 'tip_r'), q): J[nm] = p
        J['middle_01_r'] = J['hand_r'] + (J['tip_r'] - J['hand_r']) * 0.55
    log('arm joints (x height): ' + '; '.join('%s %.2f,%.2f,%.2f' % ((n,) + tuple(np.array(J[n]) / H)) for n in ('upperarm_r', 'lowerarm_r', 'hand_r', 'tip_r', 'upperarm_l', 'lowerarm_l', 'hand_l', 'tip_l')))
    mob = args.style in ('brute', 'brawler', 'sneak', 'puppet', 'caster') or bool(getattr(args, 'item', None)) or bool(getattr(args, 'held', None))   # monster (not player/NPC)
    if args.style == 'brute' and getattr(args, 'cap', False):   # a cap much wider than the shoulders (mushroom giant) fools the shoulder/arm search: joints from the body below it
        zz = np.arange(V[:, 2].max() - 0.01 * H, 0.35 * H, -0.01 * H); hw = np.array([np.percentile(np.abs(V[np.abs(V[:, 2] - q) < 0.006 * H, 0]), 95) if (np.abs(V[:, 2] - q) < 0.006 * H).sum() > 10 else 0 for q in zz])
        rm = np.maximum.accumulate(hw); cut = np.nonzero((rm > 0.2 * H) & (hw < 0.75 * rm))[0]
        if len(cut) and zz[cut[0]] < 0.9 * H:
            zc = zz[cut[0]]; log('cap: joints found on the body below the cap (%.2f x height)' % (zc / H))
            J, info = human_joints(V[V[:, 2] < zc - 0.01 * H], args.hip, args.arm_z, args.legs_straight); J['headtop'] = np.array([0, J['Head'][1], H])
    for s in 'lr' if mob else ():   # roots / claws splayed far behind the heel pull the ankle back: keep it under the knee
        if abs(J['foot_' + s][1] - J['calf_' + s][1]) > 0.05 * H:
            log('foot_%s: ankle %.2f m behind the knee (heel roots/claws?): moved under it' % (s, J['foot_' + s][1] - J['calf_' + s][1]))
            J['foot_' + s] = np.array([J['foot_' + s][0], J['calf_' + s][1] + 0.01 * H, J['foot_' + s][2]])
    heads = {b: J[b] for b in BONES_H}; tails = {b: J[AIM[b]] if b in AIM else J[b] + [0, 0, 0.1 * H] for b in BONES_H}
    tails['Head'] = J['headtop']; tails['hand_l'] = J['tip_l']; tails['hand_r'] = J['tip_r']; tails['root'] = [0, 0.1 * H, 0]
    arm = build_armature('Armature', HUM, heads, tails)
    deform = [b for b in BONES_H if b != 'root']

    capz = J['Head'][2] + 0.03 * H
    if getattr(args, 'cap', False):   # the cap's underside: going down from the top, where the slices stop being cap-wide
        zz = np.arange(V[:, 2].max() - 0.01 * H, J['neck_01'][2] - 0.35 * H, -0.01 * H); hw = np.array([np.percentile(np.abs(V[np.abs(V[:, 2] - q) < 0.006 * H, 0]), 95) if (np.abs(V[:, 2] - q) < 0.006 * H).sum() > 10 else 0 for q in zz])
        rm = np.maximum.accumulate(hw); cut = np.nonzero((rm > 0.2 * H) & (hw < 0.75 * rm))[0]   # walking down: the first slice much narrower than the cap above it
        if len(cut): capz = zz[cut[0]] + 0.01 * H; log('cap: %.2f wide, underside at %.2f (x height): everything above rides on the Head' % (2 * rm[cut[0]] / H, capz / H))

    def allow(P, names):   # keep legs off the arms/torso top and arms off the legs (heat sometimes bridges touching parts)
        A = np.ones((len(P), len(names))); z = P[:, 2]; ax = np.abs(P[:, 0]); cz = info['crotch'] * H; ap = info['armpit'] * H
        for j, n in enumerate(names):
            if n.startswith(('thigh', 'calf', 'foot', 'ball')): A[(z > cz + 0.12 * H) | ((ax > ap + 0.03 * H) & (z > cz + 0.05 * H)), j] = 0
            if n.startswith(('upperarm', 'lowerarm', 'hand')): A[z < cz - 0.02 * H, j] = 0
            if n.startswith(('lowerarm', 'hand')): A[ax < ap, j] = 0
            if n.startswith(('upperarm', 'lowerarm', 'hand')): A[z > J['Head'][2], j] = 0   # antlers, horns, tall hats are never on the arms
            if n.startswith(('spine', 'pelvis', 'neck', 'Head', 'clavicle')): A[(ax > ap + 0.03 * H) & (z > cz + args.sleeve_low * H) & (z < J['Head'][2]), j] = 0   # wide sleeves stay on the arm (a hat brim wider than the shoulders stays on the head)
            if n.startswith('upperarm'): A[ax < 0.85 * ap, j] = 0   # a braid or hood down the back is not on the arms
            # the clavicle is the shoulder only: not the chest/back below it nor gear worn on the back (a hollow rib cage or a bare torso shell let
            # heat put the whole chest and the quiver on the clavicles: every bow draw then dragged them along; skel_archer, orc_archer)
            if n.startswith('clavicle'): A[(z < J['upperarm_l'][2] - 0.09 * H) | (ax < 0.45 * ap) | (P[:, 1] > J['spine_03'][1] + 0.07 * H), j] = 0
            if n.startswith(('upperarm', 'lowerarm', 'hand')): A[(P[:, 1] > J['spine_03'][1] + 0.09 * H) & (ax < ap + 0.04 * H), j] = 0   # quiver/pack behind the shoulders
            if n in ('pelvis', 'spine_01', 'spine_02'): A[z > J['neck_01'][2] + 0.02 * H, j] = 0   # hair on the head is never on the lower spine
            if n == 'spine_03': A[z > J['Head'][2] + 0.02 * H, j] = 0
            # head/neck never below the neck nor out on the shoulders beside it (a solid voxel proxy let heat spread the head over the whole
            # chest, belt buckle and pauldrons of orc_archer; every head turn then tore the torso)
            if n.startswith(('Head', 'neck')): A[(z < J['neck_01'][2] - 0.03 * H) | ((z < J['Head'][2]) & (ax > 0.09 * H)), j] = 0
            if (args.style == 'puppet' or args.cap) and n != 'Head': A[z > capz, j] = 0   # a wide hat brim / mushroom cap rides rigidly on the head only
            if n.endswith('_l'): A[P[:, 0] < -0.01 * H, j] = 0
            if n.endswith('_r'): A[P[:, 0] > 0.01 * H, j] = 0
        # --sleeve-x: bell sleeves hanging down beside a floor-length robe (dark_mage): everything farther out than this (x height) between
        # the robe's lower third and the shoulders is sleeve, held by the arm of its side only (the robe/legs pulled it into a banner)
        if args.sleeve_x:
            sl = (ax > args.sleeve_x * H) & (z > (getattr(args, 'sleeve_z', None) or 0.3) * H) & (z < J['upperarm_l'][2])
            for j, n in enumerate(names):
                if not n.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')): A[sl, j] = 0
        if getattr(args, 'arm_r', None):   # --arm-r: a heavy cloak/pelt over the shoulders: only what lies close round the arm bones follows the arm
            for s in 'lr':
                da_ = np.min([seg_dist(P, J[p + s], J[q + s]) for p, q in (('upperarm_', 'lowerarm_'), ('lowerarm_', 'hand_'), ('hand_', 'tip_'))], 0)
                for j, n in enumerate(names):
                    if n in ('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s): A[da_ > args.arm_r * H, j] = 0
        # hands resting against the thighs/belt in the bind pose (long A-pose arms: orc_archer): the fingertips took thigh/pelvis weight and
        # were pulled into long strands down to the hip whenever the arm came up. Close round the forearm and hand only the arm may hold them
        for s in 'lr':
            dh = np.minimum(seg_dist(P, J['hand_' + s], J['tip_' + s]), seg_dist(P, J['lowerarm_' + s], J['hand_' + s]))
            near = dh < (getattr(args, 'hand_r', None) or 0.04) * H   # curled finger tips sit a little off the hand-tip line (--hand-r: a boss's huge fists)
            for j, n in enumerate(names):
                if not n.startswith(('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s)): A[near, j] = 0
        return A
    def robe(P, names, W):
        """long dress/robe: between hem and hips the cloth follows the pelvis near the waist and the legs near the hem, blended
        smoothly from the left leg to the right one across the middle (no tearing or a hard seam between the legs)"""
        if not info['skirt'] or info['hem'] > 0.33 or args.no_robe: return W   # --no-robe: a split coat over armoured legs (shadow_assassin): the pelvis-calf blend fanned it out in a lunge
        z = P[:, 2]; x = P[:, 0]; zlo = info['hem'] * H; ztop = info['crotch'] * H + 0.03 * H; kz = Vector(J['calf_l']).z
        t = np.clip((z - zlo) / (ztop - zlo), 0, 1); p = 0.8 - 0.55 * t; c = np.clip((kz + 0.04 * H - z) / (0.14 * H), 0, 1) * 0.7
        sL = np.clip((x + 0.07 * H) / (0.14 * H), 0, 1); sL = sL * sL * (3 - 2 * sL); Wr = np.zeros_like(W); ix = {n: i for i, n in enumerate(names)}
        Wr[:, ix['pelvis']] = 1 - p
        for sd, w in (('l', sL), ('r', 1 - sL)):
            Wr[:, ix['thigh_' + sd]] = p * w * (1 - c); Wr[:, ix['calf_' + sd]] = p * w * c
        up = np.clip((ztop + 0.04 * H - z) / (0.06 * H), 0, 1); lo = np.clip((z - (zlo - 0.03 * H)) / (0.04 * H), 0, 1)
        da = np.min([np.minimum(seg_dist(P, J['lowerarm_' + s], J['hand_' + s]), seg_dist(P, J['hand_' + s], J['tip_' + s])) for s in 'lr'], 0)
        m = (up * lo * (np.abs(x) < 0.3 * H) * np.clip((da - 0.03 * H) / (0.02 * H), 0, 1))[:, None]   # hands hanging at hip height stay on the arm
        if args.sleeve_x: m = m * ~((np.abs(x) > args.sleeve_x * H) & (z > (getattr(args, 'sleeve_z', None) or 0.3) * H))[:, None]   # bell sleeves are not robe
        if getattr(args, 'robe_phys', False):   # --robe-phys: the leg itself (trousers, boots under the robe) keeps its own leg weights; the left/right blend
            # across the middle smeared each straightened leg over both and the shins stretched between them. The robe is the cloth chains' (secondary.py)
            dl = np.min([np.minimum(seg_dist(P, J['thigh_' + s], J['calf_' + s]), seg_dist(P, J['calf_' + s], J['foot_' + s])) for s in 'lr'], 0)
            if getattr(args, 'cloth_split', False):   # --cloth-split: cloth = every piece hanging from the belt (leg_mask), all of it on the pelvis (its chains carry it); the legs get no robe blend at all
                LEG, BELOW = leg_mask(ob, J, H); m = ((~LEG) & BELOW & (np.abs(x) < 0.3 * H) & (z > 0.035 * H))[:, None] * np.clip((da - 0.03 * H) / (0.02 * H), 0, 1)[:, None]; Wr[:] = 0; Wr[:, ix['pelvis']] = 1
                log('cloth split: %d leg vertices, %d cloth vertices below the hips' % (int(LEG.sum()), int((BELOW & ~LEG).sum())))
            else: m = m * np.clip((dl - 0.04 * H) / (0.03 * H), 0, 1)[:, None]
        log('robe weights: hem %.2f, hips %.2f (x height), %d vertices blended' % (info['hem'], ztop / H, int((m[:, 0] > 0).sum())))
        W = W * (1 - m) + Wr * m
        if getattr(args, 'robe_phys', False):
            # the legs under the robe, skinned by hand: heat weights in a skirt put calf weight up at the hips and skirt/arm weight on the shins,
            # so every bent knee dragged the thigh skin (stretched legs, a kink above the knee). Nearest leg only: thigh above the knee, calf below,
            # a short blend over the knee, pelvis shared at the hip joint; the feet keep their own weights
            ds = [np.minimum(seg_dist(P, J['thigh_' + s], J['calf_' + s]), seg_dist(P, J['calf_' + s], J['foot_' + s])) for s in 'lr']
            dl = np.minimum(ds[0], ds[1]); left = ds[0] <= ds[1]; WL = np.zeros_like(W); hipz = J['thigh_l'][2]; ankz = J['foot_l'][2]
            pel = np.clip((z - (hipz - 0.07 * H)) / (0.09 * H), 0, 1) * 0.5
            for sd, sel in (('l', left), ('r', ~left)):
                u = np.clip((z - (J['calf_' + sd][2] - 0.03 * H)) / (0.06 * H), 0, 1); u = u * u * (3 - 2 * u)
                WL[sel, ix['thigh_' + sd]] = (u * (1 - pel))[sel]; WL[sel, ix['calf_' + sd]] = (1 - u)[sel]; WL[sel, ix['pelvis']] = pel[sel]
            ml = (LEG.astype(float) if getattr(args, 'cloth_split', False) else np.clip((0.036 * H - dl) / (0.012 * H), 0, 1)) * np.clip((z - (ankz + 0.01 * H)) / (0.02 * H), 0, 1) * (z < hipz + 0.02 * H) * np.clip((da - 0.05 * H) / (0.02 * H), 0, 1)
            W = W * (1 - ml[:, None]) + WL * ml[:, None]; log('robe-phys: %d leg vertices re-skinned to their own leg' % int((ml > 0.5).sum()))
        return W
    def backgear(P, names, W):
        """gear worn on the back (quiver, arrows, pack, rolled blanket): separate parts lying wholly behind the back above the
        waist ride rigidly on the chest; heat weighting otherwise ties them to the nearest shoulder/arm and they stretch with it"""
        lab = mesh_islands(ob); ids, cnt = np.unique(lab, return_counts=True); ix = {n: i for i, n in enumerate(names)}
        ys = J['spine_03'][1]; zw = info['crotch'] * H + 0.1 * H; seeds = []
        for i, c in zip(ids, cnt):   # wholly behind the spine, mostly well behind it, above the waist
            if c > 0.2 * len(P): continue
            Q = P[lab == i]
            if Q[:, 1].min() > ys and Q[:, 1].mean() > ys + 0.06 * H and Q[:, 2].min() > zw: seeds.append(i)
        gear = set(seeds)
        if seeds:   # + small loose pieces sticking out of the top of it (arrow fletchings), touching it
            from scipy.spatial import cKDTree
            zmid = P[np.isin(lab, seeds)][:, 2].mean()
            for _ in range(2):
                G = np.isin(lab, list(gear)); T = cKDTree(P[G])
                for i, c in zip(ids, cnt):
                    if i in gear or c > 0.03 * len(P): continue
                    Q = P[lab == i]
                    if Q[:, 2].mean() > zmid + 0.04 * H and Q[:, 1].max() > ys and T.query(Q, k=1)[0].min() < 0.02 * H: gear.add(i)
        m = np.isin(lab, list(gear)); n = int(m.sum())
        if n: W[m] = 0; W[m, ix['spine_03']] = 1
        if n: log('back gear: %d vertices (quiver/pack behind the back) rigid on the chest' % n)
        return W
    def waist(P, names, W):
        """--robe-phys heroes: belt gear (pouches, buckles at the back of the waist) took chest weight (spine_03) from the heat solve
        and flew off the belt whenever the upper body bent. Below the middle of the back no upper-spine/shoulder bone may hold a
        vertex: that weight goes to spine_01 (lower back) or the pelvis"""
        if not getattr(args, 'robe_phys', False): return W
        ix = {n: i for i, n in enumerate(names)}; z = P[:, 2]; zc = (J['spine_02'][2] + J['spine_01'][2]) / 2
        up = [ix[n] for n in names if n.startswith(('spine_02', 'spine_03', 'neck', 'Head', 'clavicle'))]
        da = np.min([np.minimum(seg_dist(P, J['upperarm_' + s], J['lowerarm_' + s]), np.minimum(seg_dist(P, J['lowerarm_' + s], J['hand_' + s]), seg_dist(P, J['hand_' + s], J['tip_' + s]))) for s in 'lr'], 0)
        k = np.clip((zc - z) / (0.03 * H), 0, 1) * (da > 0.05 * H); mv = W[:, up].sum(1) * k
        if (mv > 0.01).any():
            lo = np.clip((z - J['pelvis'][2]) / (J['spine_01'][2] - J['pelvis'][2] + 1e-6), 0, 1)
            W = W.copy(); W[:, up] = W[:, up] * (1 - k)[:, None]; W[:, ix['spine_01']] += mv * lo; W[:, ix['pelvis']] += mv * (1 - lo)
            log('waist: %d belt vertices moved off the chest bones' % int((mv > 0.3).sum()))
        # coat panels at the back/sides of the waist that took upper-arm weight (the A-pose arm hangs close): far from the arm itself they
        # were dragged out as long spikes when the arm swung. Arm bones keep only vertices near their own arm
        for sd in 'lr':
            dS = np.minimum(seg_dist(P, J['upperarm_' + sd], J['lowerarm_' + sd]), np.minimum(seg_dist(P, J['lowerarm_' + sd], J['hand_' + sd]), seg_dist(P, J['hand_' + sd], J['tip_' + sd])))
            far = np.clip((dS - 0.07 * H) / (0.03 * H), 0, 1) * (z < J['upperarm_' + sd][2] - 0.04 * H)
            cols = [ix[n] for n in names if n.startswith(('upperarm_' + sd, 'lowerarm_' + sd, 'hand_' + sd))]
            mv = W[:, cols].sum(1) * far
            if (mv > 0.01).any():
                lo = np.clip((z - J['pelvis'][2]) / (J['spine_02'][2] - J['pelvis'][2] + 1e-6), 0, 1)
                W = W.copy(); W[:, cols] *= (1 - far)[:, None]; W[:, ix['spine_01']] += mv * lo; W[:, ix['pelvis']] += mv * (1 - lo)
                log('waist: %d vertices far from the %s arm taken off it' % (int((mv > 0.3).sum()), sd))
        # coat tails hanging behind/beside the legs that took calf/thigh weight: each step flung the tail tip forward with the shin.
        # Leg bones keep only vertices near their own leg; what they let go of goes to the cloth chains already on the vertex, else the pelvis
        for sd in 'lr':
            dS = np.minimum(seg_dist(P, J['thigh_' + sd], J['calf_' + sd]), np.minimum(seg_dist(P, J['calf_' + sd], J['foot_' + sd]), seg_dist(P, J['foot_' + sd], J['ball_' + sd])))
            far = np.clip((dS - 0.065 * H) / (0.025 * H), 0, 1) * (z < J['thigh_' + sd][2])
            cols = [ix[n] for n in names if n.startswith(('thigh_' + sd, 'calf_' + sd, 'foot_' + sd, 'ball_' + sd))]
            mv = W[:, cols].sum(1) * far
            if (mv > 0.01).any():
                ch_ = [ix[n] for n in names if n.startswith('sway_')]; W = W.copy(); W[:, cols] *= (1 - far)[:, None]
                cw = W[:, ch_].sum(1) if ch_ else np.zeros(len(W)); has = cw > 0.05
                if ch_: W[np.ix_(has, ch_)] += W[np.ix_(has, ch_)] / cw[has, None] * mv[has, None]
                W[~has, ix['pelvis']] += mv[~has]
                log('waist: %d vertices far from the %s leg taken off it' % (int((mv > 0.3).sum()), sd))
        # the hip band: heat weights flip between pelvis and thigh on neighbouring vertices of a coat, and the seam tore open as the leg
        # lifted. Smooth the weights there over close neighbours (arms excluded)
        from scipy.spatial import cKDTree
        hz = J['thigh_l'][2]; band = np.where((z > hz - 0.1 * H) & (z < hz + 0.07 * H) & (da > 0.05 * H))[0]
        if len(band):
            T = cKDTree(P[band]); nb = T.query_ball_point(P[band], 0.025 * H)
            for _ in range(4):
                Wb = W[band].copy(); W = W.copy()
                for a, L in enumerate(nb): W[band[a]] = Wb[L].mean(0)
            log('waist: hip band weights smoothed over %d vertices' % len(band))
        return W
    def wingw(P, names, W):
        """--upper-damp (harpy): wing feathers hang down beside the legs and took leg/foot weight next to their arm weight; once the
        arms move they were pulled out as long streaks between the hand and the foot. A vertex holding arm weight that is not on the
        leg itself gives its leg weight to the arm bones it already has"""
        if not getattr(args, 'upper_damp', None): return W
        ix = {n: i for i, n in enumerate(names)}; W = W.copy(); tot = 0
        for sd in 'lr':
            dL = np.minimum(seg_dist(P, J['thigh_' + sd], J['calf_' + sd]), np.minimum(seg_dist(P, J['calf_' + sd], J['foot_' + sd]), seg_dist(P, J['foot_' + sd], J['ball_' + sd])))
            lc = [ix[n] for n in names if n.startswith(('thigh_' + sd, 'calf_' + sd, 'foot_' + sd, 'ball_' + sd))]
            ac = [ix[n] for n in names if n.startswith(('clavicle_', 'upperarm_', 'lowerarm_', 'hand_', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
            aw = W[:, ac].sum(1); far = np.clip((dL - 0.035 * H) / (0.02 * H), 0, 1) * (aw > 0.03)
            mv = W[:, lc].sum(1) * far; m = mv > 1e-4
            if m.any(): W[:, lc] *= (1 - far)[:, None]; W[np.ix_(m, ac)] += W[np.ix_(m, ac)] / aw[m, None] * mv[m, None]; tot += int((mv > 0.2).sum())
        # the reverse: arm weight on vertices of the legs / lower body far from any arm goes to the pelvis
        da = np.min([np.minimum(seg_dist(P, J['upperarm_' + s], J['lowerarm_' + s]), np.minimum(seg_dist(P, J['lowerarm_' + s], J['hand_' + s]), seg_dist(P, J['hand_' + s], J['tip_' + s]))) for s in 'lr'], 0)
        lw = W[:, [ix[n] for n in names if n.startswith(('thigh_', 'calf_', 'foot_', 'ball_'))]].sum(1)
        ac = [ix[n] for n in names if n.startswith(('upperarm_', 'lowerarm_', 'hand_', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
        far = np.clip((da - 0.08 * H) / (0.03 * H), 0, 1) * (lw > 0.3); mv = W[:, ac].sum(1) * far
        W[:, ac] *= (1 - far)[:, None]; W[:, ix['pelvis']] += mv
        # talons of the two feet touch in the middle: a vertex weighted to both legs stretched into a bar between the feet. It keeps its own side only
        Lb = ['thigh_', 'calf_', 'foot_', 'ball_']; nsp = 0
        for sd, ot, sg in (('l', 'r', 1), ('r', 'l', -1)):
            cl = [ix[b_ + sd] for b_ in Lb if b_ + sd in ix]; co = [ix[b_ + ot] for b_ in Lb if b_ + ot in ix]
            m = (W[:, cl].sum(1) > 0.05) & (W[:, co].sum(1) > 0.05) & (np.sign(P[:, 0]) == sg)
            if m.any(): W[np.ix_(m, cl)] += W[np.ix_(m, co)]; W[np.ix_(m, co)] = 0; nsp += int(m.sum())
        log('wing weights: %d talon vertices kept on one leg' % nsp)
        log('wing weights: %d feather vertices taken off the legs, %d leg vertices off the arms' % (tot, int((mv > 0.2).sum()))); return W
    def backw(P, names, W):
        """--back-wings: everything behind the back plane rides rigidly on the chest (wings) or, below the hips, on the pelvis (tail).
        Heat weights tied wing tips to the hands and legs they hang beside: the wings tore as soon as an arm moved"""
        if not bw: return W
        ix = {n: i for i, n in enumerate(names)}; x, y, z = P[:, 0], P[:, 1], P[:, 2]; low = (z < J['pelvis'][2]) & (np.abs(x) < (bw[2] if len(bw) > 2 else 0.23 * H))   # lower wing tips out at the sides stay with the wing
        dl = np.min([np.minimum(seg_dist(P, J['thigh_' + s], J['calf_' + s]), np.minimum(seg_dist(P, J['calf_' + s], J['foot_' + s]), seg_dist(P, J['foot_' + s], J['ball_leaf_' + s]))) for s in 'lr'], 0)
        da = np.min([np.minimum(seg_dist(P, J['lowerarm_' + s], J['hand_' + s]), seg_dist(P, J['hand_' + s], J['tip_' + s])) for s in 'lr'], 0)
        # below the hips: whatever is clear of the legs and hands is tail (it curls forward past the back plane too)
        f = np.where(low, np.clip((dl - 0.06 * H) / (0.02 * H), 0, 1) * np.clip((da - 0.05 * H) / (0.02 * H), 0, 1), np.clip((y - bw[0]) / (0.012 * H) + 1, 0, 1) * np.clip((np.abs(x) - bw[1]) / (0.02 * H) + 1, 0, 1))
        ctop = bw[4] if len(bw) > 4 else J['spine_03'][2]   # 5th value: top of the cape / train (x height); above it nothing is touched (a robe's train: the back of the torso and the hair stay as they are)
        if len(bw) > 4: f = f * (z < ctop)
        red = None
        if getattr(args, 'cape_red', False) and len(P) == len(ob.data.vertices):
            # --cape-red: only cloth that is red in the texture is cape. Pauldrons, back plates and hair reach behind the back plane too,
            # and as "cape" they stayed on the chest while the arms under them moved: smeared armour
            try:
                img = next(n.image for m in ob.data.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and not any(k in n.image.name.lower() for k in ('normal', 'rough', 'metal')))
                iw, ih = img.size; px = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, -1); uvl = ob.data.uv_layers.active.data
                nl = len(ob.data.loops); uv = np.empty(nl * 2, np.float32); uvl.foreach_get('uv', uv); uv = uv.reshape(-1, 2); vi = np.empty(nl, np.int32); ob.data.loops.foreach_get('vertex_index', vi)
                c = px[np.clip((uv[:, 1] % 1 * ih).astype(int), 0, ih - 1), np.clip((uv[:, 0] % 1 * iw).astype(int), 0, iw - 1), :3]
                acc = np.zeros((len(P), 3)); cnt = np.zeros(len(P)); np.add.at(acc, vi, c); np.add.at(cnt, vi, 1); acc /= np.maximum(cnt, 1)[:, None]
                red = ((acc[:, 0] > 0.12) & (acc[:, 0] > 1.7 * acc[:, 1]) & (acc[:, 0] > 1.7 * acc[:, 2])).astype(float)
                log('cape-red: %d of %d vertices are red cloth' % (int(red.sum()), len(P)))
            except Exception as e: log('cape-red: no texture colour (%s)' % e); red = None
        if red is not None: f = np.clip((y - bw[0] * 0.3) / (0.012 * H) + 1, 0, 1) * (z < ctop) * red   # the colour is the test: the cape's edges wrap forward of the back plane beside the arms
        if len(bw) > 3 and bw[3] > 0:   # 4th value: a cape, not wings: it hangs from the chest and its lower half rides on the pelvis (a ramp between the two, so no hinge line)
            f = np.maximum(f, np.clip((y - bw[0] * (0.3 if red is not None else 1)) / (0.012 * H) + 1, 0, 1) * np.clip((dl - 0.06 * H) / (0.02 * H), 0, 1) * (z < ctop) * (red if red is not None else 1))   # hands hang in front of the plane: no hand guard here (cape strips beside a fist stretched after it)
            t = np.clip((z - J['pelvis'][2]) / (J['spine_03'][2] - J['pelvis'][2]), 0, 1); W = W * (1 - f)[:, None]; W[:, ix['spine_03']] += f * t; W[:, ix['pelvis']] += f * (1 - t)
            if getattr(args, 'cape_sway', False): info['cape_src'] = (P.copy(), f.copy())   # --cape-sway: sway_setup hangs these vertices on cloth chains
            log('back cape: %d vertices on the chest/pelvis' % int((f > 0.99).sum())); return W
        W = W * (1 - f)[:, None]; W[:, ix['spine_03']] += f * ~low; W[:, ix['pelvis']] += f * low
        log('back wings: %d vertices rigid on the chest, %d (tail) on the pelvis' % (int(((f > 0.99) & ~low).sum()), int(((f > 0.99) & low).sum()))); return W
    def heldw(P, names, W):   # everything inside the capsules rides rigidly on the right hand (heat weights tie a weapon to whatever it hangs beside)
        if not held_c: return W
        m = np.zeros(len(P), bool)
        for p0, p1, r in held_c: m |= seg_dist(P, p0, p1) < r
        W[m] = 0; W[m, names.index('hand_r')] = 1; info['held_mask'] = m; log('held weapon: %d vertices rigid on hand_r' % int(m.sum())); return W
    skin(ob, arm, deform, H, args.weights, allow, lambda P, names, W: heldw(P, names, backw(P, names, wingw(P, names, waist(P, names, backgear(P, names, robe(P, names, W)))))))
    if held_c and getattr(args, 'held_cut', False) and info.get('held_mask') is not None:
        # --held-cut: a club modelled against the hip or the cloak is fused to it; the faces joining the weapon to anything but the right forearm and hand
        # are removed (they stretched into planks between the swinging club and the body)
        import bmesh
        hm = info['held_mask']; me = ob.data; gi = {g.index: g.name for g in ob.vertex_groups}; armv = np.zeros(len(me.vertices), bool); legv = np.zeros(len(me.vertices), bool)
        for v in me.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None); nm = gi[best.group] if best is not None else ''; armv[v.index] = nm in ('hand_r', 'lowerarm_r'); legv[v.index] = nm in ('pelvis', 'thigh_r', 'thigh_l', 'calf_r', 'calf_l')
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        kill = [f for f in bm.faces if (any(hm[v.index] for v in f.verts) and any(not hm[v.index] and not armv[v.index] for v in f.verts))
                or (any(armv[v.index] for v in f.verts) and any(legv[v.index] and not hm[v.index] for v in f.verts))]   # and the forearm resting on the hip, fused to the belt
        log('held weapon: %d faces joining it to the body cut' % len(kill)); bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
    if getattr(args, 'arm_cut', False):
        # --arm-cut: forearms modelled against the hips / cloak are fused to them by web faces, which stretch into dark planks as soon as the arm lifts.
        # The faces joining a forearm vertex to a body vertex are removed, and each side loses the other's weights (half-blended slivers lagged behind the arm)
        import bmesh
        me = ob.data; gi = {g.index: g.name for g in ob.vertex_groups}; A_ = ('hand', 'lowerarm'); B_ = ('pelvis', 'thigh_r', 'thigh_l', 'calf_r', 'calf_l', 'spine_01', 'spine_02', 'spine_03')
        isA = lambda n: n[:-2] in A_ or n.startswith(('thumb', 'index', 'middle', 'ring', 'pinky')); armv = np.zeros(len(me.vertices), bool); legv = np.zeros(len(me.vertices), bool)
        for v in me.vertices:
            wa = sum(g.weight for g in v.groups if isA(gi[g.group])); wb = sum(g.weight for g in v.groups if gi[g.group] in B_)
            if wa <= 0 or wb <= 0: armv[v.index] = wa > 0.5; legv[v.index] = wb > 0.5; continue
            armv[v.index] = wa >= wb; legv[v.index] = wb > wa; drop = [g.group for g in v.groups if (gi[g.group] in B_ if wa >= wb else isA(gi[g.group]))]; keep = sum(g.weight for g in v.groups if g.group not in drop)
            for g in list(v.groups):
                if g.group in drop: ob.vertex_groups[g.group].remove([v.index])
                else: g.weight = g.weight / keep
        bm = bmesh.new(); bm.from_mesh(me); kill = [f for f in bm.faces if any(armv[v.index] for v in f.verts) and any(legv[v.index] for v in f.verts)]
        edge = {v for f in kill for v in f.verts}; nk = len(kill); bmesh.ops.delete(bm, geom=kill, context='FACES'); edge = {v for v in edge if v.is_valid}; seen = set(); crumbs = []
        for v0 in edge:   # crumbs the cut left floating beside the arm: small loose islands that touched it
            if v0 in seen: continue
            isl = {v0}; st = [v0]
            while st and len(isl) < 400:
                for e in st.pop().link_edges:
                    for w_ in e.verts:
                        if w_ not in isl: isl.add(w_); st.append(w_)
            seen |= isl
            if len(isl) < 60: crumbs += list(isl)
        bmesh.ops.delete(bm, geom=list(set(crumbs)), context='VERTS')
        log('arm cut: %d faces joining a forearm to the hips / cloak removed, %d crumb vertices' % (nk, len(set(crumbs)))); bm.to_mesh(me); bm.free(); me.update()
    # swing the library's bind frames onto this mesh's limbs: then world rotations of the library clips carry over 1:1
    srcdir = {}; pos = dict(BP); pos['@up'] = BP['Head'] + Vector((0, 0, 0.1))
    frames = {'root': BF['root']}
    for b in BONES_H:
        if b == 'root': continue
        sd = pos[AIM[b]] - pos[b]; td = Vector(J[AIM[b]]) - Vector(J[b]); frames[b] = swing(sd, td) @ BF[b]
    props = [p for p in (args.props or '').split(',') if p]; guard = None
    if 'shield' in props:   # shield arm: upper arm down, forearm across the front of the body (like the knight's guard)
        GD = {'upperarm_l': Vector((0.2, -0.3, -1.0)), 'lowerarm_l': Vector((-0.6, -0.78, 0.1)), 'hand_l': Vector((-0.6, -0.78, 0.1))}
        GS = {b: swing(pos[AIM[b]] - pos[b], GD[b]) for b in GD}           # library T-pose bone direction -> guard direction
        Dm = lambda b: GS[b] @ (frames[b] @ BF[b].inverted()).inverted()   # this mesh's rest -> guard, per bone (droop undone first)
        Jv = lambda n: Vector(J[n]); Dc = (frames['clavicle_l'] @ BF['clavicle_l'].inverted()).inverted()
        U = Jv('clavicle_l') + Dc @ (Jv('upperarm_l') - Jv('clavicle_l')); E = U + Dm('upperarm_l') @ (Jv('lowerarm_l') - Jv('upperarm_l')); W = E + Dm('lowerarm_l') @ (Jv('hand_l') - Jv('lowerarm_l'))
        guard = (Dm('lowerarm_l'), E, W)
    mounts = add_props(J, H, props, guard, getattr(args, 'item', None)) if props else {}
    Jv = lambda n: Vector(J[n])
    armdirs = lambda dirs: {b: swing(pos[AIM[b]] - pos[b], Vector(v)) for b, v in dirs.items()}   # library T-pose bone dir -> wanted dir

    def set_arm(R, side, GSx, w=1.0, world_hand=False):   # arm bones along GSx (character space), carried by the chest; w < 1 blends from the clip
        Cc = R['spine_03'] @ BF['spine_03'].inverted(); tgt = {'clavicle_' + side: Cc @ BF['clavicle_' + side]}
        tgt.update({b: (g if world_hand and b.startswith('hand') else Cc @ g) @ BF[b] for b, g in GSx.items()})   # world_hand: a held pole stays upright
        for b, m in tgt.items(): R[b] = m if w >= 1 or b not in R else R[b].to_quaternion().slerp(m.to_quaternion(), w).to_matrix()
    hold = getattr(args, 'hold', None); HOLD = {}   # HOLD[clip] = {side: {bone: rotation}}: arm targets an NPC keeps while holding its prop
    k = H / 1.8

    def shoulder(sd):
        Dc = (frames['clavicle_' + sd] @ BF['clavicle_' + sd].inverted()).inverted(); return Jv('clavicle_' + sd) + Dc @ (Jv('upperarm_' + sd) - Jv('clavicle_' + sd))

    def ik(sd, fist, hd, pole):
        """2-bone arm reaching so that the fist centre lands on `fist` (rest chest), hand bone along hd; -> {bone: rotation}, wrist"""
        hd = Vector(hd).normalized(); Wt = Vector(fist) - hd * (Jv('tip_' + sd) - Jv('hand_' + sd)).length * 0.42; U = shoulder(sd)
        l1 = (Jv('lowerarm_' + sd) - Jv('upperarm_' + sd)).length; l2 = (Jv('hand_' + sd) - Jv('lowerarm_' + sd)).length
        d = Wt - U; dist = min(d.length, (l1 + l2) * 0.995); dn = d.normalized(); ca = max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
        pl = Vector(pole) - dn * Vector(pole).dot(dn); pl.normalize(); E = U + dn * l1 * ca + pl * l1 * math.sqrt(1 - ca * ca); Wr = U + dn * dist
        if d.length > (l1 + l2) * 0.995: log('ik %s: target %.2f m out of reach (shoulder %s, arm %.2f + %.2f)' % (sd, d.length - l1 - l2, tuple(round(x, 2) for x in U), l1, l2))
        return armdirs({'upperarm_' + sd: E - U, 'lowerarm_' + sd: Wr - E, 'hand_' + sd: hd}), Wr
    if hold:
        regs = [json.load(open(os.path.join(HERE, f))) for f in ('props.json', 'weapons.json')]; pr = next(r[hold] for r in regs if hold in r)
        kind = pr.get('kind') or pr['type']; zr = prop_zrange(os.path.join(REPO, pr['model'][len('/repo/'):])) if pr.get('model') else (0, 0)
        sd = 'r'; HOLD['_world'] = True; npc = getattr(args, 'npc', None)
        if kind in ('spear', 'pole'):   # upright in the right fist, butt on the ground (sentry spear; an elder's walking staff, held lower)
            lo = -0.45 if kind == 'pole' else -0.25
            HOLD['idle'] = {'r': armdirs({'upperarm_r': (-0.25, -0.12, -1.0), 'lowerarm_r': (-0.1, -0.95, lo), 'hand_r': (-0.1, -0.95, lo)})}
            HOLD['walk'] = {'r': armdirs({'upperarm_r': (-0.25, -0.18, -1.0), 'lowerarm_r': (-0.1, -0.98, lo + 0.25), 'hand_r': (-0.1, -0.95, lo)})}   # lifted a little, same hand angle
            HOLD['talk'] = HOLD['idle']; Sr = Matrix.Identity(3); place = lambda f: Vector((f.x, f.y, -zr[0] + 0.005))   # item +Z up; grip height = butt offset
        elif kind == 'sword':   # the instructor leans on it: point down on the ground at his right side, right fist on the pommel
            Sr = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, -1))).transposed(); place = lambda f: Vector((f.x, f.y, f.z + zr[0] + 0.02))   # item +Z down, pommel in the fist
            hd = Vector((0.1, -0.35, -0.93)); gr, _ = ik('r', (-0.27 * k, -0.1 * k, 0.86 * k), hd, (-1, 0.5, 0))   # arm down: the lowest reach
            HOLD['idle'] = {'r': gr}
            gw, _ = ik('r', (-0.26 * k, -0.14 * k, 1.0 * k), hd, (-1, 0.6, 0)); HOLD['walk'] = {'r': gw}   # carried at the side, point down, just clear of the ground
            pd = Vector((-0.35, -0.9, 0.12)).normalized(); gp, _ = ik('r', (-0.3 * k, -0.25 * k, 1.2 * k), hd, (-1, 0.3, -0.6))
            gp['hand_r'] = swing(Vector((0, 0, -1)), pd) @ gr['hand_r']; HOLD['talk'] = {'r': gp}   # points the blade toward the yard
        elif kind in ('club', 'axe'):   # resting on the right shoulder (the smith's hammer): fist in front of the chest, head behind the shoulder
            hz = Vector((-0.08, 0.5, 0.86)).normalized(); hx = Vector((1, 0, 0)) - hz * hz.x; hx.normalize(); Sr = Matrix((hx, hz.cross(hx), hz)).transposed()
            g, _ = ik('r', (-0.14 * k, -0.2 * k, 1.2 * k), (0.15, -0.35, 0.92), (-0.7, 0.3, -1)); HOLD['idle'] = HOLD['walk'] = HOLD['talk'] = {'r': g}
            HOLD['_world'] = False; place = lambda f: f   # rides with the chest
        elif kind == 'bow':   # hanging in the left hand at the side, limbs upright, string toward the body (the hunter)
            sd = 'l'; Sr = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))).transposed(); place = lambda f: f - Sr @ Vector((0.11, 0, 0))   # bow plane faces front/back: the curve reads from the front
            g, _ = ik('l', (0.33 * k, -0.08 * k, 0.9 * k), (0.1, -0.3, -1), (0.6, 0.5, 0)); HOLD['idle'] = HOLD['talk'] = {'l': g}
            gw, _ = ik('l', (0.33 * k, -0.14 * k, 0.93 * k), (0.1, -0.3, -1), (0.6, 0.5, 0)); HOLD['walk'] = {'l': gw}
        elif kind == 'glow':   # hovering between the hands, palms up in front of the waist (the teleporter)
            for sd2, x in (('r', -1), ('l', 1)):
                HOLD.setdefault('idle', {})[sd2] = armdirs({f'upperarm_{sd2}': (0.3 * x, -0.4, -1.0), f'lowerarm_{sd2}': (-0.4 * x, -0.9, 0.12), f'hand_{sd2}': (-0.4 * x, -0.9, 0.05)})
            HOLD['walk'] = HOLD['talk'] = HOLD['idle']; HOLD['_world'] = False; Sr = Matrix.Identity(3); place = lambda f: f + Vector((0.03 * k, -0.02 * k, 0.06 * k))   # just above the right palm
        else: raise SystemExit('--hold: no hold pose for kind ' + kind)
        Dh = HOLD['idle'][sd]['hand_' + sd] @ (frames['hand_' + sd] @ BF['hand_' + sd].inverted()).inverted()
        Dm2 = lambda b: HOLD['idle'][sd][b] @ (frames[b] @ BF[b].inverted()).inverted()
        U = shoulder(sd); E = U + Dm2('upperarm_' + sd) @ (Jv('lowerarm_' + sd) - Jv('upperarm_' + sd)); W = E + Dm2('lowerarm_' + sd) @ (Jv('hand_' + sd) - Jv('lowerarm_' + sd))
        fist = W + Dh @ (Jv('tip_' + sd) - Jv('hand_' + sd)) * 0.42; S = Sr.to_4x4(); S.translation = place(fist)
        mounts[kind] = ('hand_' + sd, Matrix.Translation(Jv('hand_' + sd)) @ Dh.inverted().to_4x4() @ Matrix.Translation(-W) @ S)
        log('hold %s (%s) in the %s hand: fist at %.2f m, item origin at %.2f m' % (hold, kind, sd, fist.z, S.translation.z))
    set_frames(arm, frames); info['mounts'] = mounts_of(arm, mounts)
    if hold: info['mounts'][kind]['item'] = hold
    if getattr(args, 'item', None) and 'sword' in info['mounts']: info['mounts']['sword']['item'] = args.item   # monster weapon: a props.json item in the sword mount (dagger, axe)
    # every other bone of the library rig (fingers, leaf bones) as a non-deforming bone: hero2's shared clips carry tracks
    # for them, and three.js binds a track whose bone is missing to the model root (which would undo the facing rotation)
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones; Sw = {b: frames[b] @ BF[b].inverted() for b in frames}
    for n in sorted(set(BF) - set(BONES_H), key=lambda n: len(n)):
        chain = []; a = n
        while a not in BONES_H: chain.append(a); a = lib.parent_name(a)
        if a is None: continue
        hl = (Vector(J['tip_' + a[-1]]) - Vector(J['hand_' + a[-1]])).length / max((BP['middle_04_leaf_' + a[-1]] - BP['hand_' + a[-1]]).length, 1e-6) if a.startswith('hand') else 1.0
        for c in reversed(chain):
            if c in eb: continue
            p = lib.parent_name(c); e = eb.new(c); pe = eb[p]; M = (Sw[a] @ BF[c]).to_4x4()
            M.translation = Vector(J[a]) + Sw[a] @ (BP[c] - BP[a]) * hl; e.head = M.translation; e.tail = e.head + Vector((0, 0, 0.02)); e.matrix = M; e.length = 0.02; e.parent = pe
    bpy.ops.object.mode_set(mode='OBJECT')
    for b in arm.data.bones: b.use_deform = b.name in deform
    # staff casters play the shared mage cast, a deep lunge with the arm thrust out: simulated skirt and bell-sleeve chains swung up into flat
    # shelves and banners (flame_mage, dark_mage); their robe and sleeves ride the robe/arm weights instead, only hair keeps its chains
    sw_ = 'hair' if args.style == 'staff' and args.sway == 'auto' else args.sway
    if args.robe_phys and info.get('skirt'):   # --robe-phys: the robe is cloth on its own chains, pushed by the legs
        info['robe_phys'] = True; info['cloth_split'] = bool(getattr(args, 'cloth_split', False)); sw_ = ','.join(sorted(set(w for w in sw_.split(',') if w not in ('', 'none', 'auto')) | {'skirt'}))
    chains = sway_setup(ob, arm, V, J, info, H, deform, sw_)
    k = J['pelvis'][2] / BP['pelvis'].z; prest = Vector(J['pelvis'])

    def hold_guard(R):   # the shield arm keeps its guard, carried by the chest
        Cc = R['spine_03'] @ BF['spine_03'].inverted(); R['clavicle_l'] = Cc @ BF['clavicle_l']
        for b in GS: R[b] = Cc @ GS[b] @ BF[b]
    keep = guard is not None

    def clip(src, n, fn=None, blend=None, spin=None, lift=None, keep_left=keep, post=None):
        ch, dur = lib.clips[src]

        def pf(i):
            u = i / n; R, p = lib.pose(src, (fn(u) if fn else u) * dur, blend(u) if blend else None)
            if keep_left: hold_guard(R)
            T = {'pelvis': prest + (p - BP['pelvis']) * k}
            if spin is not None:
                W = rot('Z', spin(u)); R = {b: W @ r for b, r in R.items()}; T['pelvis'] = W @ T['pelvis']
            if lift is not None: T['pelvis'] = T['pelvis'] + Vector((0, 0, lift(u) * H))
            if post: post(R, T, u)
            return R, T, {}
        return n, pf
    style = args.style
    plan = {'idle': clip('Idle_Loop', 60), 'walk': clip('Walk_Loop', 32), 'hit': clip('Hit_Chest', 10), 'death': clip('Death01', 58, keep_left=False)}
    if style == 'caster':
        e, s_, x_ = (lib.clips[c][1] for c in ('Spell_Simple_Enter', 'Spell_Simple_Shoot', 'Spell_Simple_Exit'))
        def seq(u):   # enter -> shoot -> exit as one clip
            t = u * (e + s_ + x_)
            return ('Spell_Simple_Enter', t) if t < e else ('Spell_Simple_Shoot', t - e) if t < e + s_ else ('Spell_Simple_Exit', t - e - s_)
        def cast(n, spin=None, lift=None):
            def pf(i):
                c, t = seq(i / n); R, p = lib.pose(c, t); T = {'pelvis': prest + (p - BP['pelvis']) * k}
                if spin: W = rot('Z', spin(i / n)); R = {b: W @ r for b, r in R.items()}; T['pelvis'] = W @ T['pelvis']
                if lift: T['pelvis'] += Vector((0, 0, lift(i / n) * H))
                return R, T, {}
            return n, pf
        plan['atk'] = cast(36); plan['skill'] = cast(48, spin=lambda u: 2 * math.pi * smooth(0.15, 0.55, u), lift=lambda u: 0.05 * math.sin(math.pi * smooth(0.1, 0.6, u)))
    else:
        plan['atk'] = clip('Sword_Attack', 37)
        # spin slash: the same swing, stretched, with a full turn and a small hop while the blade goes round
        plan['skill'] = clip('Sword_Attack', 48, fn=lambda u: u, spin=lambda u: -2 * math.pi * smooth(0.22, 0.62, u), lift=lambda u: 0.045 * math.sin(math.pi * smooth(0.2, 0.62, u)))
    names = ['idle', 'walk', 'atk', 'skill', 'hit', 'death']
    if style == 'puppet': plan = puppet_plan(arm, clip, set_arm, armdirs, H)
    held_blade = None
    if held_c:   # the modelled weapon's long axis (first capsule) is the "blade" grip() aims; its flat: across the body
        ax_ = Vector(held_c[0][1] - held_c[0][0]).normalized(); fl = Vector((1, 0, 0)); fl = (fl - ax_ * fl.dot(ax_)).normalized(); held_blade = (ax_, fl)
    if mob:   # procedural monster clips on the mesh's own rest pose (mob_kit)
        sw = mounts.get('sword'); kit = mob_kit(arm, J, frames, BF, prest, set_arm, armdirs, H, (sw[1].col[2].xyz.copy(), sw[1].col[0].xyz.copy()) if sw else held_blade)
        kit.cap = bool(getattr(args, 'cap', False))
    if style in ('brute', 'brawler', 'sneak'): plan = brute_plan(arm, clip, set_arm, armdirs, H, style, kit)
    if style == 'melee' and (getattr(args, 'item', None) or held_c): plan = thug_plan(clip, kit, args.item or 'club', plan)   # monster with a weapon: dagger stab / axe chop
    if getattr(args, 'cap', False) and style == 'caster':   # mushroom man: the cap sways on the head while idle, stiff waddle walk
        sub = {b.name: [b.name] + [c.name for c in b.children_recursive] for b in arm.data.bones}
        def capsway(R, T, u):
            w = 2 * math.pi * u
            for b in sub['Head']:
                if b in R: R[b] = rot('Y', 0.1 * math.sin(w)) @ rot('X', 0.05 * math.sin(2 * w + 1)) @ R[b]
        def waddle(R, T, u):
            w = 2 * math.pi * u
            for b in sub['pelvis']:
                if b in R and not b.startswith(('thigh', 'calf', 'foot', 'ball')): R[b] = rot('Y', 0.09 * math.sin(w)) @ R[b]
            for b in sub['Head']:
                if b in R: R[b] = rot('Y', -0.06 * math.sin(w - 0.6)) @ R[b]
        plan['idle'] = clip('Idle_Loop', 60, post=capsway, keep_left=False); plan['walk'] = clip('Walk_Loop', 40, post=waddle, keep_left=False)
    if style == 'npc':
        plan, names = npc_plan(args.npc or 'plain', clip, lib, set_arm, armdirs, HOLD, H), ['idle', 'walk', 'talk']
    if style in ('bow', 'staff'):
        # hero2 plays its shared archer/mage clips on this rig; it lets a model's own clips replace library clips of the same
        # name, so ship those clips retargeted (pelvis height scaled to this body: no floating or sinking feet)
        for c in ('Idle_Loop', 'Walk_Loop', 'Hit_Chest', 'Death01', 'Pistol_Aim_Neutral', 'Pistol_Shoot', 'Spell_Simple_Shoot'):
            plan[c] = clip(c, max(2, round(lib.clips[c][1] * FPS)), keep_left=False); names.append(c)
        if getattr(args, 'mocap', None):   # --mocap: the character's own mocap clips (mixamo2ual.py), shipped the same way so the cloth chains are simulated on them too
            for c in [c for mp in args.mocap.split(',') for c in lib.add(mp)]: plan[c] = clip(c, max(2, round(lib.clips[c][1] * FPS)), keep_left=False); names.append(c)
        WSRC = 'Walk_Loop' if getattr(args, 'walk_src', 'formal') == 'knight' else 'Walk_Formal_Loop'
        if getattr(args, 'walk', '') and WSRC in lib.clips:
            # --walk: the shipped Walk_Loop is the library's formal walk (upright, measured), styled per character
            sub = {b.name: [b.name] + [c_.name for c_ in b.children_recursive] for b in arm.data.bones}
            WS = args.walk
            def styled(R, T, u):
                def turn(root, W):
                    for b_ in sub.get(root, []):
                        if b_ in R: R[b_] = W @ R[b_]
                dx = T['pelvis'].x - prest.x
                if WS == 'elegant':   # a graceful line: more hip sway over the standing leg, tall and level chest, chin up, soft shoulders
                    KS = getattr(args, 'walk_sway', 1.0)   # --walk-sway: scale of the side-to-side hip sway (1 = the full elegant sway, 1.9x the clip's)
                    T['pelvis'] = T['pelvis'] + Vector((dx * (1.9 * KS - 1), 0, 0.004 * H))
                    turn('spine_02', rot('X', -0.035) @ rot('Y', -dx / H * 1.6 * KS)); turn('neck_01', rot('X', -0.03))
                    for sd, sg in (('l', 1), ('r', -1)): turn('clavicle_' + sd, rot('Y', sg * 0.05)); turn('upperarm_' + sd, rot('Y', sg * 0.14))   # shoulders dropped and relaxed, arms close to the body (no elbows out)
                else:   # sturdy: chest out and shoulders square, a firm grounded gait (pelvis a little lower, little side bob)
                    T['pelvis'] = T['pelvis'] + Vector((-dx * 0.3, 0, -0.006 * H))
                    turn('spine_01', rot('X', -0.05)); turn('spine_03', rot('X', -0.06)); turn('neck_01', rot('X', 0.02))
                    for sd, sg in (('l', 1), ('r', -1)): turn('clavicle_' + sd, rot('X', -0.05))   # shoulders drawn back
            nf = max(2, round(lib.clips[WSRC][1] * FPS))
            plan['Walk_Loop'] = clip(WSRC, nf, keep_left=False, post=styled); plan['walk'] = plan['Walk_Loop']
            log('walk style %s: %s, %d frames' % (WS, WSRC, nf))
    bones = order(arm)
    STIFF = bool(getattr(args, 'stiff_upper', False))
    if getattr(args, 'ghost', False) or STIFF:   # legless floating spirit: the legs ride rigidly on the pelvis (the robe never strides), idle/walk hover with a slow bob
        LEGS = [b_ for b_ in BF if b_.startswith(('thigh_', 'calf_', 'foot_', 'ball_'))]
        UPK = [float(v) for v in args.upper_damp.split(',')] if getattr(args, 'upper_damp', None) else None; ROOTED = bool(getattr(args, 'rooted', False)); RIGID_ARMS = bool(getattr(args, 'ghost_arms', False)) or STIFF; ARMB = [b_ for b_ in BF if b_.startswith(('clavicle_', 'upperarm_', 'lowerarm_', 'hand_', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
        DRIFT = bool(getattr(args, 'ghost_drift', False)); IDLE0 = plan.get('idle')
        def ghostly(nm, n, pf):
            def g(i):
                R, T, X = pf(i)
                if DRIFT and nm == 'walk' and IDLE0:   # a spirit does not stride or swing its arms: it travels in its idle pose and only drifts
                    R, T, X = IDLE0[1](int(i * IDLE0[0] / n) % IDLE0[0]); R = dict(R); T = dict(T)
                    for sd, ph in (('l', 0.0), ('r', 2.1)):   # both arms held out ahead, reaching, each wavering on its own
                        Wa = rot('X', -(float(getattr(args, 'ghost_reach', 1.1)) + 0.07 * math.sin(2 * math.pi * i / n + ph)))
                        for b_ in ARMB:
                            if b_.endswith('_' + sd) and not b_.startswith('clavicle') and b_ in R: R[b_] = Wa @ R[b_]
                if not STIFF:
                    for b_ in LEGS: R.pop(b_, None)   # bake(): a bone without a rotation keeps its rest pose relative to its parent
                if RIGID_ARMS:   # arms hung with long wisps: they ride on the chest (no reach that would drag the wisps off the body)
                    for b_ in ARMB + ['spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head']: R.pop(b_, None)   # torso and head too: wisps of hair and sleeve fuse them, so the spirit moves as one body (hover, lean, surge)
                if STIFF and UPK:   # --upper-damp (harpy): the wing-arms stay whole (no clip arm motion, which tore the wings) but beat on their own: each arm turns as one piece at the shoulder, forearm bending a little
                    u = i / n; A = UPK[0]; sn = math.sin; tp = 2 * math.pi
                    if nm == 'idle': fl, fw, el = 0.06 * sn(tp * u), 0.03 * sn(tp * u + 1), 0.05 * (0.5 + 0.5 * sn(tp * u))
                    elif nm == 'walk': fl, fw, el = 0.07 * abs(sn(tp * u)), 0.11 * sn(tp * u), 0.08 * (0.5 + 0.5 * sn(2 * tp * u))
                    elif nm in ('atk', 'skill'): fl = kf(u, [(0, 0.0), (0.28, 0.42), (0.45, -0.05), (0.7, 0.05), (1, 0.0)]); fw = kf(u, [(0, 0.0), (0.28, 0.3), (0.45, -0.55), (0.7, -0.15), (1, 0.0)]); el = kf(u, [(0, 0.0), (0.28, 0.25), (0.45, -0.1), (1, 0.0)])
                    elif nm == 'hit': fl, fw, el = 0.2 * sn(math.pi * min(1, u * 2)), 0.1 * sn(math.pi * min(1, u * 2)), 0.1 * sn(math.pi * min(1, u * 2))
                    else: fl = fw = el = 0.0
                    EX = {}
                    for sd, sg in (('l', -1), ('r', 1)):
                        EX['upperarm_' + sd] = rot('Y', sg * fl * A) @ rot('X', (-fw if sd == 'l' or nm not in ('walk',) else fw) * A)
                        EX['lowerarm_' + sd] = rot('X', -el * A)
                    eff = {}
                    for bo in bones:
                        bn = bo.name; par = bo.parent
                        fol = (eff[par.name] @ (par.matrix_local.to_3x3().normalized().inverted() @ bo.matrix_local.to_3x3().normalized())) if par else bo.matrix_local.to_3x3().normalized()
                        if bn in EX: R[bn] = EX[bn] @ fol
                        eff[bn] = R.get(bn, fol)
                if RIGID_ARMS and nm == 'atk':   # surge: the whole spirit rears back, then lunges forward and down through the target
                    u = i / n; ph = -0.12 * math.sin(math.pi * min(u / 0.3, 1)) if u < 0.3 else 0.42 * math.sin(math.pi * min((u - 0.3) / 0.55, 1))
                    W = rot('X', ph); R2 = {b_: W @ r for b_, r in R.items()}; R.clear(); R.update(R2)
                    T['pelvis'] = (T['pelvis'] if STIFF else prest) + Vector((0, -0.22 * H * max(ph, 0) / 0.42, ((0 if STIFF else 0.03) + 0.04 * max(ph, 0) / 0.42) * H))
                if ROOTED and nm in ('idle', 'walk'):   # a tree on its roots: no hover; walk = heavy side-to-side rock and forward lean (it drags itself)
                    u = i / n; wk = nm == 'walk'; s1 = math.sin(2 * math.pi * u); s2 = math.sin(4 * math.pi * u)
                    # walk: it heaves itself along root by root: the trunk rocks from side to side (one side per step), twists into the step, pitches forward as the weight lands and lifts a little between steps
                    W = rot('Y', (0.13 * s1 if wk else 0.02 * s1)) @ rot('Z', 0.12 * s1 if wk else 0.0) @ rot('X', (0.07 + 0.06 * s2 if wk else 0.02 * s1))
                    R2 = {b_: W @ r for b_, r in R.items()}; R.clear(); R.update(R2); T['pelvis'] = W @ (T['pelvis'] - prest) + prest + (Vector((0.035 * H * s1, 0, 0.022 * H * abs(s1))) if wk else Vector((0, 0, 0)))
                elif nm in ('idle', 'walk') and not STIFF:
                    u = i / n; T['pelvis'] = prest + Vector((0, 0, (0.03 + 0.025 * math.sin(2 * math.pi * u * (1 if nm == 'idle' else 2))) * H))
                    W = rot('X', (0.12 if nm == 'walk' else 0.0) + 0.03 * math.sin(2 * math.pi * u)); R2 = {}
                    if DRIFT:   # one long rise and fall a cycle, a slow roll from side to side a quarter turn behind it, a steady lean into the glide
                        s1 = math.sin(2 * math.pi * u); c1 = math.sin(2 * math.pi * u - 1.3)
                        T['pelvis'] = prest + Vector((0.012 * H * c1 if nm == 'walk' else 0, 0, (0.05 + 0.04 * s1) * H))
                        W = rot('Y', (0.045 if nm == 'walk' else 0.02) * c1) @ rot('X', (0.1 if nm == 'walk' else 0.0) + 0.025 * c1)
                    for b_, r in R.items(): R2[b_] = W @ r   # walk: lean into the glide
                    R.clear(); R.update(R2); T['pelvis'] = W @ (T['pelvis'] - prest) + prest
                return R, T, X
            return n, g
        for nm in names: plan[nm] = ghostly(nm, *plan[nm])
        log('ghost: legs rigid on the pelvis, hovering idle/walk')
    upr = {k_: float(v_) for k_, v_ in (e.split(':') for e in (getattr(args, 'upright', None) or '').split(',') if e)}
    def upright(pf, k_):
        """--upright: the spine, neck and head keep only the fraction k_ of their turn away from the rest pose (a library hunch folds a
        top-heavy body in half); arms, cape and everything else on them keep their local pose and come along"""
        CH = ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'); rl = {b.name: b.matrix_local.copy() for b in bones}
        def g(i):
            R, T, X = pf(i); Pm = secondary.pose_mats(arm, bones, R, T); N = {}; R2 = dict(R); T2 = dict(T)
            for b in bones:
                if not b.parent or (b.name not in CH and b.parent.name not in N): continue
                pn = b.parent.name; loc = Pm[pn].inverted() @ Pm[b.name]; Pn = N.get(pn, Pm[pn])
                if b.name in CH:
                    q0 = (rl[pn].inverted() @ rl[b.name]).to_quaternion(); q = q0.slerp(loc.to_quaternion(), k_)
                    loc = Matrix.Translation(loc.translation) @ q.to_matrix().to_4x4()
                N[b.name] = Pn @ loc; R2[b.name] = N[b.name].to_3x3().normalized(); T2[b.name] = N[b.name].translation.copy()
            return R2, T2, X
        return g
    for nm in names:
        n, pf = plan[nm]
        if upr.get(nm) is not None: pf = upright(pf, upr[nm])
        if chains: pf = secondary.simulate(arm, chains, deform, n, pf, nm in ('idle', 'walk', 'Idle_Loop', 'Walk_Loop') or nm.endswith('_Idle') or '_Walk' in nm, FPS, H, J, bones)
        bake(arm, nm, n, pf); info.setdefault('frames', {})[nm] = n
    return arm, info


def kf(u, K):
    """keyframes [(t, value), ...] (t ascending; value: float, tuple or {key: tuple}) -> value at u, eased (smoothstep) per segment"""
    if u <= K[0][0]: return K[0][1]
    for (t0, a), (t1, b) in zip(K, K[1:]):
        if u <= t1:
            f = smooth(t0, t1, u)
            mix = lambda x, y: x * (1 - f) + y * f if isinstance(x, (int, float)) else tuple(p * (1 - f) + q * f for p, q in zip(x, y))
            return {k: mix(a[k], b[k]) for k in a} if isinstance(a, dict) else mix(a, b)
    return K[-1][1]


def mob_kit(arm, J, frames, BF, prest, set_arm, armdirs, H, blade=None):
    """procedural posing for humanoid monsters, on the mesh's own rest pose (no library clip): body() = pelvis offset/rotation and
    per-bone spine bends, leg() = 2-bone leg IK onto a planted foot (heel/toe roll), gait() = a walk cycle with the stance feet
    sliding back at constant speed (hero2's stride measurement), arms() = mirrored arm directions (chest space), reach() = arm IK
    onto a world point, grip() = the held weapon's blade along a world direction. Forward is -Y, left +X (Blender)."""
    from types import SimpleNamespace
    Bn = arm.data.bones; Jv = lambda n: Vector(J[n]); I3 = Matrix.Identity(3); FW = Vector((0, -1, 0))
    par = {n: (Bn[n].parent.name if Bn[n].parent else None) for n in BONES_H}
    OFF = {n: (Bn[p].matrix_local.inverted() @ Bn[n].matrix_local).translation.copy() for n, p in par.items() if p}
    LL = {sd: ((Jv('calf_' + sd) - Jv('thigh_' + sd)).length, (Jv('foot_' + sd) - Jv('calf_' + sd)).length) for sd in 'lr'}
    LA = {sd: ((Jv('lowerarm_' + sd) - Jv('upperarm_' + sd)).length, (Jv('hand_' + sd) - Jv('lowerarm_' + sd)).length) for sd in 'lr'}
    leg_len = sum(LL['l']); hip_h = Jv('thigh_l').z - Jv('foot_l').z

    def fk(R, T):   # world matrix of every bone as bake() places it
        P = {}
        for n in BONES_H:
            p = par[n]; head = Vector(T[n]) if n in T else (P[p] @ OFF[n] if p else Bn[n].matrix_local.translation.copy())
            M = R[n].to_4x4(); M.translation = head; P[n] = M
        return P

    def aim(d0, f0, d, f):   # rotation taking direction d0 (twist reference f0) onto d (twist reference f)
        def basis(d, f):
            d = Vector(d).normalized(); f = Vector(f) - d * Vector(f).dot(d); f.normalize(); return Matrix((d, f, d.cross(f))).transposed()
        return basis(d, f) @ basis(d0, f0).transposed()

    def body(pel=(0, 0, 0), Wp=None, bend=None):
        """rest pose; pelvis moved by pel (m) and turned by Wp (world); bend = {spine_01..Head: rotation relative to the parent}"""
        R = {n: frames[n].copy() for n in BONES_H}; T = {'pelvis': prest + Vector(pel)}; acc = Wp if Wp is not None else I3
        R['pelvis'] = acc @ frames['pelvis']
        for n in ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'):
            acc = acc @ (bend or {}).get(n, I3); R[n] = acc @ frames[n]
        return R, T

    def leg(R, T, sd, ball, pitch=0.0, yaw=0.0, knee=None, P=None):
        """foot planted with its ball joint at `ball` (world; flat foot), heel lifted by pitch > 0 (rolls over the ball) or toes raised by
        pitch < 0 (rolls on the heel); knee: pole direction (default forward)"""
        P = P or fk(R, T); hip = P['thigh_' + sd].translation; l1, l2 = LL[sd]; Wy = rot('Z', yaw); Wf = Wy @ rot('X', pitch)
        fo, ba = Jv('foot_' + sd), Jv('ball_' + sd); ball = Vector(ball)
        if pitch >= 0: ank = ball + Wf @ (fo - ba)
        else: hl = Vector((fo.x, fo.y, ba.z)); h = ball + Wy @ (hl - ba); ank = h + Wf @ (fo - hl)
        d = ank - hip; dist = min(d.length, (l1 + l2) * 0.999); dn = d.normalized()
        ca = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
        pole = Vector(knee) if knee is not None else Wy @ FW; pl = pole - dn * pole.dot(dn); pl.normalize()
        K = hip + dn * l1 * ca + pl * l1 * math.sqrt(max(0.0, 1 - ca * ca)); A = hip + dn * dist
        R['thigh_' + sd] = aim(Jv('calf_' + sd) - Jv('thigh_' + sd), FW, K - hip, pl) @ frames['thigh_' + sd]
        R['calf_' + sd] = aim(fo - Jv('calf_' + sd), FW, A - K, pl) @ frames['calf_' + sd]
        R['foot_' + sd] = Wf @ frames['foot_' + sd]; R['ball_' + sd] = (Wy if pitch >= 0 else Wf) @ frames['ball_' + sd]

    def stand(R, T, feet=None):   # both feet planted where they stand at rest (feet = {side: (dx, dy, dz, pitch, yaw)} offsets)
        P = fk(R, T)
        for sd in 'lr':
            f = (feet or {}).get(sd, (0, 0, 0, 0, 0)); leg(R, T, sd, Jv('ball_' + sd) + Vector(f[:3]), f[3], f[4], P=P)

    def drop_for(stride, margin=0.97):   # how far the pelvis must sink so the legs reach a foot stride/2 ahead and behind
        hip = Jv('thigh_l'); dz = 0.0
        for y in (-stride / 2, stride / 2):
            a = Jv('foot_l') + Vector((0, y, 0)); dxy = math.hypot(a.x - hip.x, a.y - hip.y); L = margin * leg_len
            need = math.sqrt(max(L * L - dxy * dxy, 0.0)); dz = max(dz, (hip.z - a.z) - need)
        return dz

    def gait(R, T, u, stride, lift, duty=0.6, toe=0.35, heel=0.2, slam=1.0):
        """walk cycle: left foot strikes at u = 0, right at 0.5; stance feet slide back by `stride` at constant speed; swing arcs
        forward lifting `lift` (slam > 1: the foot comes down late and fast, a heavy stomp)"""
        P = fk(R, T)
        for sd, ph in (('l', 0.0), ('r', 0.5)):
            p = (u + ph) % 1.0
            if p < duty:
                q = p / duty; y = -stride / 2 + stride * q; z = 0.0; pitch = toe * smooth(0.7, 1.0, q) - heel * (1 - smooth(0.0, 0.12, q))
            else:
                q = (p - duty) / (1 - duty); y = stride / 2 - stride * smooth(0.0, 1.0, q ** (1.0 / slam))
                z = lift * math.sin(math.pi * min(1.0, q ** slam)) ** 0.8; pitch = toe * (1 - smooth(0.0, 0.45, q)) - heel * smooth(0.55, 1.0, q)
            leg(R, T, sd, Jv('ball_' + sd) + Vector((0, y, z)), pitch, P=P)

    def arms(R, dl, dr=None, w=1.0, world=False):   # {'upperarm_': dir, 'lowerarm_': dir, 'hand_': dir} in chest space (world=True: world space),
        Ci = (R['spine_03'] @ BF['spine_03'].inverted()).inverted() if world else I3   # written for the left arm (+X = out); the right arm
        for sd, sg, d in (('l', 1, dl), ('r', -1, dr if dr is not None else dl)):     # mirrors dl, or dr (also written left-handed); None skips
            if d is None: continue
            set_arm(R, sd, armdirs({b + sd: Ci @ Vector((v[0] * sg, v[1], v[2])) for b, v in d.items()}), w)

    def solve(R, T, sd, fist, pole, hand=None):   # arm IK as world directions, written left-handed (x mirrored for the right arm, like arms())
        set_arm(R, sd, {}); P = fk(R, T); U = P['upperarm_' + sd].translation; l1, l2 = LA[sd]; fl = (Jv('tip_' + sd) - Jv('hand_' + sd)).length * 0.42
        hd = Vector(hand).normalized() if hand is not None else (Vector(fist) - U).normalized(); Wt = Vector(fist) - hd * fl
        d = Wt - U; dist = min(d.length, (l1 + l2) * 0.999); dn = d.normalized(); ca = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
        pl = Vector(pole) - dn * Vector(pole).dot(dn); pl.normalize(); E = U + dn * l1 * ca + pl * l1 * math.sqrt(max(0.0, 1 - ca * ca)); Wr = U + dn * dist
        m = Vector((1, 1, 1)) if sd == 'l' else Vector((-1, 1, 1))
        return {'upperarm_': tuple((E - U).normalized() * m), 'lowerarm_': tuple((Wr - E).normalized() * m), 'hand_': tuple((hd if hand is not None else (Wr - E).normalized()) * m)}

    def reach(R, T, sd, fist, pole, hand=None):
        """arm IK: fist centre onto the world point `fist`, elbow toward `pole` (world), hand bone along `hand` (world; default the forearm)"""
        set_arm(R, sd, {}); P = fk(R, T); U = P['upperarm_' + sd].translation; l1, l2 = LA[sd]; fl = (Jv('tip_' + sd) - Jv('hand_' + sd)).length * 0.42
        hd = Vector(hand).normalized() if hand is not None else None
        Wt = Vector(fist) - (hd if hd is not None else (Vector(fist) - U).normalized()) * fl
        d = Wt - U; dist = min(d.length, (l1 + l2) * 0.999); dn = d.normalized(); ca = max(-1.0, min(1.0, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)))
        pl = Vector(pole) - dn * Vector(pole).dot(dn); pl.normalize(); E = U + dn * l1 * ca + pl * l1 * math.sqrt(max(0.0, 1 - ca * ca)); Wr = U + dn * dist
        Ci = (R['spine_03'] @ BF['spine_03'].inverted()).inverted()
        set_arm(R, sd, armdirs({'upperarm_' + sd: Ci @ (E - U), 'lowerarm_' + sd: Ci @ (Wr - E), 'hand_' + sd: Ci @ (hd if hd is not None else Wr - E)}))

    def grip(R, b, x):   # right hand turned so the held item's blade points along world b, its flat facing x
        if blade: R['hand_r'] = aim(blade[0], blade[1], b, x) @ frames['hand_r']

    def chest(R):   # chest rotation (world) the arms are carried by
        return R['spine_03'] @ BF['spine_03'].inverted()
    return SimpleNamespace(fk=fk, aim=aim, body=body, leg=leg, stand=stand, gait=gait, arms=arms, reach=reach, solve=solve, grip=grip, chest=chest,
                           drop_for=drop_for, leg_len=leg_len, hip_h=hip_h, H=H, Jv=Jv, LA=LA)


def puppet_plan(arm, clip, set_arm, armdirs, H):
    """--style puppet (scarecrow golem): stiff, creepy, puppet-like monster clips on the library clips. Arms held out stiffly
    (drooping T), head lolling; idle sways; walk lurches in jerky steps; atk = both arms flung up and slammed down in front
    (lands on sampled frame 5 of 12); hit = straw-puff recoil, arms flung out; death = collapses into a heap (hold)."""
    sub = {b.name: [b.name] + [c.name for c in b.children_recursive] for b in arm.data.bones}

    def turn(R, bone, W):   # rotate a bone and everything it carries (world rotation about the bone's head)
        for b in sub[bone]:
            if b in R: R[b] = W @ R[b]
    def arms(R, dl, w=1.0):   # dl: {bone: dir} for the left arm (+X); the right arm mirrors it
        for sd, sg in (('l', 1), ('r', -1)):
            set_arm(R, sd, armdirs({b + sd: Vector((v[0] * sg, v[1], v[2])) for b, v in dl.items()}), w)
    OUT = {'upperarm_': (1, 0, -0.5), 'lowerarm_': (1, -0.1, -0.62), 'hand_': (1, -0.15, -0.75)}   # stiff drooping T
    lerp = lambda a, b, t: {k: tuple(a[k][i] * (1 - t) + b[k][i] * t for i in range(3)) for k in a}

    def idle_post(R, T, u):
        w = 2 * math.pi * u; arms(R, lerp(OUT, {'upperarm_': (1, 0, -0.35), 'lowerarm_': (1, -0.1, -0.5), 'hand_': (1, -0.2, -0.7)}, 0.5 + 0.5 * math.sin(w)))
        turn(R, 'pelvis', rot('Z', 0.06 * math.sin(w)) @ rot('Y', 0.05 * math.sin(w + 1)))
        turn(R, 'Head', rot('Y', 0.22 + 0.1 * math.sin(w + 0.5)) @ rot('X', 0.12 + 0.08 * math.sin(2 * w)))   # lolling to one side
        T['pelvis'] = rot('Z', 0.06 * math.sin(w)) @ T['pelvis']

    def walk_post(R, T, u):
        w = 2 * math.pi * u; arms(R, lerp(OUT, {'upperarm_': (1, -0.3, -0.45), 'lowerarm_': (1, -0.4, -0.55), 'hand_': (1, -0.4, -0.7)}, 0.5 + 0.5 * math.sin(w)))
        ro = rot('Y', 0.1 * math.sin(w)) @ rot('X', 0.08); turn(R, 'spine_01', ro)
        turn(R, 'Head', rot('Y', 0.2 - 0.2 * math.sin(w)) @ rot('X', 0.15))
    step = lambda u: (math.floor(u * 4) + smooth(0.0, 0.55, (u * 4) % 1.0)) / 4   # 4 jerky lurches per loop (each step snaps, then hangs)
    RAISE = {'upperarm_': (0.45, 0.1, 1.0), 'lowerarm_': (0.3, 0.0, 1.0), 'hand_': (0.25, -0.1, 1.0)}
    SLAM = {'upperarm_': (0.2, -1.0, -0.15), 'lowerarm_': (0.1, -1.0, -0.6), 'hand_': (0.05, -0.8, -1.0)}

    def atk_post(R, T, u):
        up = smooth(0.0, 0.32, u); sl = smooth(0.34, 0.45, u); bk = smooth(0.62, 1.0, u)
        a = lerp(OUT, RAISE, up) if sl <= 0 else lerp(RAISE, SLAM, sl); a = lerp(a, OUT, bk); arms(R, a)
        turn(R, 'spine_01', rot('X', (-0.22 * up + 0.7 * sl) * (1 - bk)))
        turn(R, 'Head', rot('Y', 0.3 * (1 - sl) + 0.1) @ rot('X', 0.25 * sl * (1 - bk)))
        T['pelvis'] = T['pelvis'] + Vector((0, -0.06 * H * sl * (1 - bk), -0.04 * H * sl * (1 - bk)))

    def hit_post(R, T, u):
        k = math.sin(math.pi * smooth(0, 0.35, u)) if u < 0.35 else 1 - smooth(0.35, 1, u)
        arms(R, lerp(OUT, {'upperarm_': (1, 0.3, 0.4), 'lowerarm_': (1, 0.3, 0.6), 'hand_': (0.8, 0.3, 0.8)}, k))
        turn(R, 'Head', rot('Y', 0.35 - 0.6 * k) @ rot('X', -0.3 * k))

    def death_post(R, T, u):
        f = smooth(0.15, 0.7, u); j = math.sin(math.pi * smooth(0.0, 0.25, u))
        arms(R, lerp(lerp(OUT, {'upperarm_': (1, 0.2, 0.5), 'lowerarm_': (1, 0.2, 0.6), 'hand_': (1, 0.2, 0.7)}, j), {'upperarm_': (0.5, -0.5, -1.0), 'lowerarm_': (0.6, -0.8, -0.3), 'hand_': (0.6, -0.8, 0.0)}, f))
        turn(R, 'spine_01', rot('X', 0.75 * f) @ rot('Y', 0.2 * f)); turn(R, 'Head', rot('Y', 0.6 * f + 0.3 * (1 - f)) @ rot('X', 0.5 * f))
        T['pelvis'] = T['pelvis'] + Vector((0, 0.03 * H * f, -0.12 * H * f))   # sinks lower than the crouch: the clothes and straw pile up
    # crouch blend for the heap: the legs fold under it
    plan = {'idle': clip('Idle_Loop', 60, post=idle_post, keep_left=False), 'walk': clip('Walk_Loop', 40, fn=step, post=walk_post, keep_left=False),
            'atk': clip('Idle_Loop', 30, fn=lambda u: 0.1, post=atk_post, keep_left=False), 'hit': clip('Hit_Chest', 12, post=hit_post, keep_left=False),
            'death': clip('Crouch_Idle_Loop', 48, fn=lambda u: 0.0, blend=lambda u: ('Idle_Loop', 0.0, 1 - smooth(0.15, 0.7, u)), post=death_post, keep_left=False)}
    plan['skill'] = plan['atk']; return plan


def heavy_plan(K, clip):
    """--style brute (treant, mushroom giant), procedural on mob_kit: a heavy, slow giant. idle: deep breathing, the weight rocking
    from foot to foot, long arms hanging and swinging behind the body. walk (48 frames): short heavy stomps (knee lifted, foot comes
    down late and hard), the whole trunk rolls over the stance leg and dips on each impact, arms swing with lag. atk (36): steps in,
    rears back with both arms raised overhead, holds, then hammers both fists down onto the ground in front with a stomp (lands on
    sampled frame 5 of 12), follow-through bent over, slow recovery. hit (12): rocked back, arms flung forward, settles with a
    wobble. death: Death01 (a fat body and a big cap lie higher)."""
    L = K.leg_len; H = K.H; V = Vector; I3 = Matrix.Identity(3)
    def W(yaw=0.0, roll=0.0, pitch=0.0): return rot('Z', yaw) @ rot('Y', roll) @ rot('X', pitch)
    def sw(d, a, b=0.0):   # arm direction swung forward (a > 0) about the shoulder's X axis, and out (b > 0)
        return tuple(rot('Y', b) @ rot('X', -a) @ V(d))
    DOWN = {'upperarm_': (0.62, -0.1, -0.78), 'lowerarm_': (0.3, -0.4, -0.87), 'hand_': (0.2, -0.45, -0.87)}   # arms hang away from the trunk (foliage on the shoulders)
    def hang(a, lag=0.0, out=0.0):
        return {'upperarm_': sw(DOWN['upperarm_'], a, out), 'lowerarm_': sw(DOWN['lowerarm_'], a + lag, out), 'hand_': sw(DOWN['hand_'], a + 1.6 * lag, out)}

    def idle(u):
        w = 2 * math.pi * u; br = 0.5 - 0.5 * math.cos(2 * w)   # breath twice per loop; weight shifts once
        R, T = K.body((0.035 * L * math.sin(w), 0, -0.03 * L - 0.012 * L * br), W(0.04 * math.sin(w - 0.5), -0.025 * math.sin(w), 0.03),
                      {'spine_01': W(0, 0.05 * math.sin(w - 0.4), 0.04), 'spine_02': W(0, 0.02 * math.sin(w - 0.8), 0.05 - 0.03 * br), 'spine_03': W(0, 0, -0.03 * br),
                       'neck_01': W(0.05 * math.sin(w - 1.0), -0.03 * math.sin(w - 1.2), 0.03), 'Head': W(0.12 * math.sin(w - 1.4), -0.03 * math.sin(w - 1.6), 0.03 * br)})
        K.stand(R, T); K.arms(R, hang(0.05 * math.sin(w - 1.3) - 0.03 * br, 0.06 * math.sin(w - 2.0), 0.03 * br)); return R, T, {}
    stride, lift = 0.85 * L, 0.2 * L; drop = K.drop_for(stride, 0.99) + 0.01 * L   # long, slow strides: about 0.7 of a cycle per body height

    def walk(u):
        w = 2 * math.pi * u; s2 = math.sin(2 * math.pi * (u - 0.1)); dip = 0.5 + 0.5 * math.cos(4 * math.pi * (u - 0.06))   # lowest just after each strike
        jolt = math.exp(-((((u - 0.03) % 0.5) / 0.05) ** 2))   # a short jolt on the impact
        R, T = K.body((0.05 * L * s2, 0, -drop * (0.55 + 0.45 * math.cos(4 * math.pi * (u - 0.03))) - 0.03 * L * dip - 0.02 * L * jolt), W(-0.12 * math.cos(w), -0.04 * s2, 0.14),   # hips ride over the stance leg
                      {'spine_01': W(0.04 * math.cos(w), 0.08 * s2, 0.06 + 0.03 * dip), 'spine_02': W(0.06 * math.cos(w - 0.3), 0.04 * math.sin(2 * math.pi * (u - 0.17)), 0.03),
                       'spine_03': W(0.08 * math.cos(w - 0.5), 0.02 * math.sin(2 * math.pi * (u - 0.22)), -0.02 * dip),
                       'neck_01': W(0, -0.05 * math.sin(2 * math.pi * (u - 0.25)), 0.02 + 0.05 * jolt), 'Head': W(0.04 * math.cos(w - 1.2), -0.06 * math.sin(2 * math.pi * (u - 0.3)), 0.04 * jolt)})
        K.gait(R, T, u, stride, lift, duty=0.62, toe=0.3, heel=0.18, slam=1.7)
        a = -0.32 * math.cos(2 * math.pi * (u - 0.08))   # left arm forward while the right foot is forward (u = 0.5)
        K.arms(R, hang(a, -0.12 * math.sin(2 * math.pi * (u - 0.08)), 0.04 + 0.04 * jolt), hang(-a, 0.12 * math.sin(2 * math.pi * (u - 0.08)), 0.04 + 0.04 * jolt))
        return R, T, {}
    # attack keys (u of 36 frames; sampled frame f of 12 = u f/12): crouch, rear back arms up, hold, hammer down (u 5/12), follow-through, recover
    hit = 5 / 12
    UP = {'upperarm_': (0.3, 0.2, 0.93), 'lowerarm_': (0.12, 0.45, 0.88), 'hand_': (0.08, 0.6, 0.8)}   # world directions (left arm)
    if getattr(K, 'cap', False):   # a big mushroom cap: the arms rear up wide and out to the sides, clear of the cap rim
        UP = {'upperarm_': (0.88, 0.2, 0.45), 'lowerarm_': (0.6, 0.15, 0.78), 'hand_': (0.45, 0.1, 0.88)}
    OVER = {'upperarm_': (0.25, -0.6, 0.75), 'lowerarm_': (0.1, -0.9, 0.4), 'hand_': (0.05, -0.95, 0.2)}
    SLAM = {'upperarm_': (0.15, -0.85, -0.5), 'lowerarm_': (-0.06, -0.7, -0.7), 'hand_': (-0.06, -0.55, -0.83)}
    THRU = {'upperarm_': (0.17, -0.75, -0.64), 'lowerarm_': (-0.04, -0.5, -0.86), 'hand_': (0.0, -0.35, -0.94)}
    REST = hang(0.0)
    AK = [(0.0, dict(p=0.0, z=0.0, y=0.0, f=0.0, arm=REST)), (0.1, dict(p=0.12, z=-0.05, y=0.0, f=0.0, arm=hang(-0.25, 0.1))),
          (0.3, dict(p=-0.2, z=0.0, y=0.05, f=0.6, arm=UP)), (0.36, dict(p=-0.24, z=0.01, y=0.06, f=1.0, arm=UP)),
          (0.39, dict(p=0.2, z=-0.03, y=0.0, f=0.9, arm=OVER)), (hit, dict(p=0.42, z=-0.08, y=-0.12, f=0.0, arm=SLAM)),
          (0.5, dict(p=0.62, z=-0.12, y=-0.14, f=0.0, arm=THRU)), (0.62, dict(p=0.58, z=-0.1, y=-0.13, f=0.0, arm=THRU)), (1.0, dict(p=0.0, z=0.0, y=0.0, f=0.0, arm=REST))]

    def atk(u):
        k = kf(u, [(t, {'v': (d['p'], d['z'], d['y'], d['f'])}) for t, d in AK])['v']; p, z, y, f = k; arm = kf(u, [(t, d['arm']) for t, d in AK])
        shake = 0.012 * math.sin(2 * math.pi * 14 * u) * (smooth(0.28, 0.32, u) - smooth(0.36, 0.38, u))   # strains at the top
        thud = math.exp(-(((u - hit - 0.02) / 0.03) ** 2))   # the ground shakes the body on impact
        R, T = K.body((0, y * L, (z - 0.04 * thud - 0.03) * L), W(0, 0, 0.3 * p),
                      {'spine_01': W(0, shake, 0.3 * p), 'spine_02': W(0, 0, 0.25 * p), 'spine_03': W(0, 0, 0.15 * p + 0.05 * thud),
                       'neck_01': W(0, 0, -0.1 * p), 'Head': W(0, 0, -0.15 * p + 0.15 * thud)})
        st = smooth(0.12, 0.3, u) * (1 - smooth(0.62, 0.95, u))   # the left foot steps in (lands with the blow) and back in the recovery
        lift = 0.18 * L * f + 0.06 * L * math.sin(math.pi * smooth(0.62, 0.95, u))
        K.stand(R, T, {'l': (0, -0.32 * L * st, lift, 0.25 * f, 0), 'r': (0, 0.05 * L * st, 0, 0.15 * smooth(0.15, 0.36, u) * (1 - smooth(0.4, 0.5, u)), 0)})
        g = smooth(0.39, hit, u) * (1 - smooth(0.62, 0.85, u))   # fists hammer onto the ground in front (IK), held through the follow-through
        if g > 0:
            yk = -(0.95 - 0.15 * smooth(hit, 0.52, u)) * L; zk = (0.95 - 0.4 * smooth(hit, 0.52, u)) * L   # onto the target's head, then on down
            ik = {sd: K.solve(R, T, sd, (0.17 * L * (1 if sd == 'l' else -1), yk, zk), (0.6 if sd == 'l' else -0.6, 0.3, 0.5)) for sd in 'lr'}
            K.arms(R, {b: tuple(a * (1 - g) + c * g for a, c in zip(arm[b], ik['l'][b])) for b in arm}, {b: tuple(a * (1 - g) + c * g for a, c in zip(arm[b], ik['r'][b])) for b in arm}, world=True)
        else: K.arms(R, arm, world=True)
        return R, T, {}

    def hitr(u):
        a = math.sin(math.pi * smooth(0.0, 0.3, u)) if u < 0.3 else 1 - smooth(0.3, 1.0, u); wob = 0.25 * math.sin(math.pi * smooth(0.45, 1.0, u)) * (1 - smooth(0.8, 1.0, u))
        R, T = K.body((0, 0.06 * L * a, -0.03 * L - 0.04 * L * a), W(0.08 * a, 0.03 * a, -0.1 * a + 0.05 * wob),
                      {'spine_01': W(0.05 * a, 0, -0.15 * a + 0.06 * wob), 'spine_02': W(0.05 * a, 0, -0.12 * a), 'spine_03': W(0, 0, -0.05 * a),
                       'neck_01': W(0, 0, -0.15 * a), 'Head': W(-0.1 * a, 0.05 * a, -0.25 * a + 0.1 * wob)})
        K.stand(R, T); b = math.sin(math.pi * smooth(0.05, 0.55, u))   # arms lag: flung forward and out after the body is hit
        K.arms(R, hang(0.55 * b, 0.25 * b, 0.25 * b)); return R, T, {}
    def death(u):   # staggers, knees buckle deep, then topples forward stiffly like a felled tree (gravity: accelerating), bounces once, lies
                    # still; the body slides back a little as it falls so the fallen trunk stays inside the cell
        st = smooth(0.0, 0.25, u); wob = math.sin(math.pi * smooth(0.0, 0.3, u))
        R, T = K.body((0.03 * L * wob, 0.04 * L * wob, -0.28 * L * st), W(0.1 * wob, 0.06 * wob, -0.12 * wob + 0.1 * st),
                      {'spine_01': W(0.05 * wob, 0.04 * wob, -0.1 * wob + 0.08 * st), 'spine_02': W(0, 0, 0.06 * st), 'neck_01': W(0, 0, -0.2 * wob + 0.1 * st), 'Head': W(-0.1 * wob, 0.1 * wob, 0.15 * st)})
        K.stand(R, T); f = smooth(0.28, 0.72, u) ** 2 if u < 0.72 else 1.0   # fall angle: slow start, fast end
        b = 0.06 * math.sin(math.pi * smooth(0.72, 0.84, u)); th = 1.3 * f - b; sp = smooth(0.55, 0.8, u)
        fl = math.sin(math.pi * smooth(0.0, 0.3, u)) * (1 - smooth(0.3, 0.5, u))
        K.arms(R, {kk: tuple(DOWN[kk][j] * (1 - sp) + v[j] * sp for j in range(3)) for kk, v in {'upperarm_': (0.85, 0.05, 0.5), 'lowerarm_': (0.8, -0.15, 0.55), 'hand_': (0.7, -0.25, 0.6)}.items()} if fl <= 0 else hang(0.4 * fl, 0.3 * fl, 0.3 * fl))
        if th > 0:
            Rt = rot('X', th); pv = Vector((0, K.Jv('ball_l').y - 0.05 * L, 0))
            R = {n: Rt @ r for n, r in R.items()}; T['pelvis'] = pv + Rt @ (Vector(T["pelvis"]) - pv) + Vector((0, 0.6 * L * f, 0))
        return R, T, {}
    pf = lambda fn, n: (n, lambda i: fn(i / n))
    plan = {'idle': pf(idle, 72), 'walk': pf(walk, 48), 'atk': pf(atk, 36), 'hit': pf(hitr, 12),
            'death': pf(death, 58) if not getattr(K, 'cap', False) else clip('Death01', 58, keep_left=False, lift=lambda u: 0.2 * smooth(0.25, 0.55, u))}   # a big cap: Death01, lying higher
    plan['skill'] = plan['atk']; return plan


def thug_plan(clip, K, item, plan):
    """--style melee with a monster weapon (--item): idle/walk/hit/death stay the library clips; atk (37 frames) is procedural on
    mob_kit, compact and readable instead of the knight's wide spinning Sword_Attack.
    dagger (dagger_crimson; bandit grunt, canyon rogue): guard with the blade low and forward, a short draw back to the hip, then a
    quick step-in stab, arm fully out at chest height, point forward (lands on sampled frame 3 of 12), twist out and back to guard.
    axe (axe_rusted; bandit guard): the axe swings up over the right shoulder (weight back, chest open), a short hold, then a
    diagonal overhead chop with a step in, the body folding over it (lands on sampled frame 5 of 12), follow-through low, recover."""
    L = K.leg_len; Hh = K.H; k = Hh / 1.75; V = Vector
    def W(yaw=0.0, roll=0.0, pitch=0.0): return rot('Z', yaw) @ rot('Y', roll) @ rot('X', pitch)
    axe = 'axe' in item or item.startswith('ax_') or 'hammer' in item or 'club' in item
    sh = K.Jv('upperarm_r'); chz = sh.z   # shoulder height: the stab goes in at chest height
    LH = {'upperarm_': (0.45, 0.05, -0.9), 'lowerarm_': (0.3, -0.55, -0.78), 'hand_': (0.25, -0.6, -0.75)}   # free left arm: low, forearm forward
    def pose(u, K_, arm_r, blade, feet, larm, n):
        k_ = kf(u, K_); R, T = K.body((k_['x'] * L, k_['y'] * L, k_['z'] * L), W(k_['yaw'], 0, k_['pit'] * 0.4),
                                      {'spine_01': W(k_['tw'] * 0.4, 0, k_['pit'] * 0.3), 'spine_02': W(k_['tw'] * 0.35, 0, k_['pit'] * 0.2),
                                       'spine_03': W(k_['tw'] * 0.25, 0, k_['pit'] * 0.1), 'neck_01': W(-k_['tw'] * 0.4 - k_['yaw'] * 0.5, 0, -k_['pit'] * 0.3), 'Head': W(-k_['tw'] * 0.3, 0, -k_['pit'] * 0.2)})
        K.stand(R, T, feet(u)); fist, pole, hand = arm_r(u)
        K.reach(R, T, "r", fist, pole, hand); K.grip(R, *blade(u))
        K.arms(R, larm(u), {})   # left arm only (an empty dict leaves the right arm as reach() set it)
        return R, T, {}
    if not axe:
        hit = 3 / 12
        BK = [(0.0, dict(x=0.0, y=0.0, z=-0.07, yaw=-0.3, tw=0.0, pit=0.15)), (0.12, dict(x=0.0, y=0.05, z=-0.1, yaw=-0.45, tw=-0.25, pit=0.1)),
              (hit, dict(x=0.0, y=-0.2, z=-0.11, yaw=0.15, tw=0.35, pit=0.4)), (0.34, dict(x=0.0, y=-0.21, z=-0.11, yaw=0.18, tw=0.38, pit=0.42)),
              (0.6, dict(x=0.0, y=-0.06, z=-0.08, yaw=-0.2, tw=0.05, pit=0.2)), (1.0, dict(x=0.0, y=0.0, z=-0.07, yaw=-0.3, tw=0.0, pit=0.15))]
        FK_ = [(0.0, (-0.2, -0.42, 0.62)), (0.12, (-0.24, -0.08, 0.55)), (0.2, (-0.12, -0.62, 0.74)), (hit, (-0.02, -0.95, 0.78)), (0.34, (-0.02, -0.97, 0.77)),
               (0.6, (-0.15, -0.55, 0.66)), (1.0, (-0.2, -0.42, 0.62))]   # right fist (x height, character space before the hips move)
        def arm_r(u):
            f = kf(u, FK_); return V((f[0] * Hh, f[1] * Hh * 0.62, f[2] * Hh)), V((-0.9, 0.3, -0.5)), None
        def blade(u):   # point forward, edge down; tips up a little in the draw
            up = 0.35 * smooth(0.0, 0.12, u) * (1 - smooth(0.12, hit, u)); return V((0.1, -1, up)), V((0, 0, -1))
        def feet(u):   # left foot forward in the guard, slides in for the stab and back
            st = smooth(0.12, hit, u) * (1 - smooth(0.5, 0.9, u)); lf = math.sin(math.pi * smooth(0.12, hit, u)) * (1 - smooth(0.2, 0.3, u)) + math.sin(math.pi * smooth(0.5, 0.9, u))
            return {'l': (0.02 * L, -0.18 * L - 0.25 * L * st, 0.05 * L * lf, 0.0, 0.15), 'r': (-0.02 * L, 0.18 * L - 0.05 * L * st, 0.0, 0.25 * st, 0.5)}
        def larm(u):
            b = smooth(0.12, hit, u) * (1 - smooth(0.45, 0.95, u))   # flung back for balance as the knife goes in
            return {key: tuple(a * (1 - b) + c * b for a, c in zip(LH[key], v)) for key, v in {'upperarm_': (0.5, 0.25, -0.83), 'lowerarm_': (0.45, 0.35, -0.82), 'hand_': (0.35, 0.4, -0.85)}.items()}
    else:
        hit = 5 / 12
        BK = [(0.0, dict(x=0.0, y=0.0, z=-0.06, yaw=-0.2, tw=0.0, pit=0.1)), (0.28, dict(x=0.0, y=0.08, z=-0.04, yaw=-0.45, tw=-0.35, pit=-0.25)),
              (0.34, dict(x=0.0, y=0.09, z=-0.04, yaw=-0.48, tw=-0.38, pit=-0.28)), (hit, dict(x=0.0, y=-0.16, z=-0.12, yaw=0.25, tw=0.4, pit=0.6)),
              (0.52, dict(x=0.0, y=-0.18, z=-0.13, yaw=0.3, tw=0.45, pit=0.68)), (0.7, dict(x=0.0, y=-0.1, z=-0.1, yaw=0.1, tw=0.2, pit=0.4)),
              (1.0, dict(x=0.0, y=0.0, z=-0.06, yaw=-0.2, tw=0.0, pit=0.1))]
        TH = [(0.0, 115.0), (0.28, -20.0), (0.34, -28.0), (0.38, 30.0), (hit, 105.0), (0.52, 135.0), (0.7, 125.0), (1.0, 115.0)]   # haft angle from up, forward
        RAD = [(0.0, 0.3), (0.28, 0.33), (0.34, 0.33), (hit, 0.5), (0.52, 0.46), (0.7, 0.36), (1.0, 0.3)]
        def arm_r(u):   # fist on an arc about a point above the right shoulder, the haft along the arc's radius
            th = math.radians(kf(u, TH)); r = kf(u, RAD) * Hh; c = V((-0.12 * Hh, -0.02 * Hh, chz + 0.04 * Hh))
            return c + V((0.04 * Hh * math.sin(th), -math.sin(th), math.cos(th) * 0.8)) * r, V((-0.7, 0.4, -0.6)), None
        def blade(u):
            th = math.radians(kf(u, TH)); return V((0.08 * math.sin(th), -math.sin(th), math.cos(th))), V((0, -math.cos(th), -math.sin(th)))
        def feet(u):
            st = smooth(0.34, hit, u) * (1 - smooth(0.7, 0.95, u)); lf = math.sin(math.pi * smooth(0.3, hit, u)) + math.sin(math.pi * smooth(0.7, 0.95, u))
            return {'l': (0.03 * L, -0.15 * L - 0.25 * L * st, 0.07 * L * lf, 0.0, 0.1), 'r': (-0.02 * L, 0.15 * L, 0.0, 0.3 * st, 0.45)}
        def larm(u):   # left arm: forward guard, pulled in on the swing
            b = smooth(0.0, 0.3, u) * (1 - smooth(0.38, hit, u)); c = smooth(0.38, hit, u) * (1 - smooth(0.7, 1.0, u))
            UPL = {'upperarm_': (0.7, -0.5, -0.1), 'lowerarm_': (0.2, -0.95, 0.2), 'hand_': (0.1, -0.95, 0.2)}   # reaching out in front (aiming the chop)
            BKL = {'upperarm_': (0.5, 0.5, -0.6), 'lowerarm_': (0.45, 0.55, -0.7), 'hand_': (0.4, 0.5, -0.75)}
            return {key: tuple(LH[key][i] * (1 - b - c) + UPL[key][i] * b + BKL[key][i] * c for i in range(3)) for key in LH}
    atk = (37, lambda i: pose(i / 37, BK, arm_r, blade, feet, larm, 37))
    out = dict(plan); out['atk'] = atk; out['skill'] = atk; return out


def claw_atk(K, variant):
    """goblin attacks on mob_kit (both land on sampled frame 3 of 12). brawler (30 frames): hunched; the right claw cocks up beside
    the head as the body twists away, then rakes down and across in a diagonal swipe with a step in, the left arm flung back.
    sneak (26): low crouch, a quick darting lunge with the right hand stabbing/snatching forward low, then a hop back."""
    L = K.leg_len; Hh = K.H; V = Vector; hit = 3 / 12; sh = K.Jv('upperarm_r')
    def W(yaw=0.0, roll=0.0, pitch=0.0): return rot('Z', yaw) @ rot('Y', roll) @ rot('X', pitch)
    LH = {'upperarm_': (0.5, -0.2, -0.85), 'lowerarm_': (0.3, -0.7, -0.6), 'hand_': (0.25, -0.75, -0.6)}
    LB = {'upperarm_': (0.45, 0.3, -0.84), 'lowerarm_': (0.35, 0.45, -0.82), 'hand_': (0.3, 0.45, -0.84)}
    if variant == 'sneak':
        n = 26
        BK = [(0.0, dict(y=0.0, z=-0.2, yaw=-0.15, tw=0.0, pit=0.45)), (0.12, dict(y=0.08, z=-0.26, yaw=-0.3, tw=-0.2, pit=0.5)),
              (hit, dict(y=-0.35, z=-0.16, yaw=0.2, tw=0.3, pit=0.6)), (0.36, dict(y=-0.36, z=-0.17, yaw=0.22, tw=0.32, pit=0.62)),
              (0.62, dict(y=-0.05, z=-0.22, yaw=-0.1, tw=0.0, pit=0.48)), (1.0, dict(y=0.0, z=-0.2, yaw=-0.15, tw=0.0, pit=0.45))]
        FK_ = [(0.0, (-0.22, -0.25, 0.45)), (0.12, (-0.25, 0.0, 0.4)), (hit, (-0.05, -0.75, 0.42)), (0.36, (-0.05, -0.76, 0.41)), (0.62, (-0.2, -0.3, 0.44)), (1.0, (-0.22, -0.25, 0.45))]
        def feet(u):
            st = smooth(0.1, hit, u) * (1 - smooth(0.45, 0.85, u)); lf = math.sin(math.pi * smooth(0.08, hit, u)) + math.sin(math.pi * smooth(0.45, 0.85, u))
            return {'l': (0.03 * L, -0.15 * L - 0.35 * L * st, 0.1 * L * lf, 0.0, 0.1), 'r': (-0.03 * L, 0.15 * L - 0.1 * L * st, 0.04 * L * lf, 0.35 * st, 0.4)}
    else:
        n = 30
        BK = [(0.0, dict(y=0.0, z=-0.14, yaw=-0.1, tw=0.0, pit=0.35)), (0.15, dict(y=0.06, z=-0.12, yaw=-0.4, tw=-0.4, pit=0.15)),
              (hit, dict(y=-0.2, z=-0.2, yaw=0.3, tw=0.45, pit=0.85)), (0.36, dict(y=-0.22, z=-0.21, yaw=0.35, tw=0.5, pit=0.9)),
              (0.62, dict(y=-0.08, z=-0.16, yaw=0.0, tw=0.1, pit=0.45)), (1.0, dict(y=0.0, z=-0.14, yaw=-0.1, tw=0.0, pit=0.35))]
        FK_ = [(0.0, (-0.25, -0.2, 0.5)), (0.15, (-0.28, 0.06, 1.08)), (0.2, (-0.15, -0.42, 0.85)), (hit, (0.08, -0.5, 0.42)), (0.36, (0.16, -0.36, 0.3)),
               (0.62, (-0.15, -0.3, 0.45)), (1.0, (-0.25, -0.2, 0.5))]   # claw: cocked beside the head, raked down and across
        def feet(u):
            st = smooth(0.15, hit, u) * (1 - smooth(0.5, 0.9, u)); lf = math.sin(math.pi * smooth(0.12, hit, u)) + math.sin(math.pi * smooth(0.5, 0.9, u))
            return {'l': (0.03 * L, -0.12 * L - 0.25 * L * st, 0.08 * L * lf, 0.0, 0.1), 'r': (-0.03 * L, 0.12 * L, 0.0, 0.25 * st, 0.4)}

    def pf(i):
        u = i / n; k_ = kf(u, BK)
        R, T = K.body((0, k_['y'] * L, k_['z'] * L), W(k_['yaw'], 0, k_['pit'] * 0.35),
                      {'spine_01': W(k_['tw'] * 0.4, 0, k_['pit'] * 0.3), 'spine_02': W(k_['tw'] * 0.35, 0, k_['pit'] * 0.25), 'spine_03': W(k_['tw'] * 0.25, 0, k_['pit'] * 0.1),
                       'neck_01': W(-k_['tw'] * 0.4 - k_['yaw'] * 0.5, 0, -k_['pit'] * 0.4), 'Head': W(-k_['tw'] * 0.3, 0, -k_['pit'] * 0.3)})
        K.stand(R, T, feet(u)); f = kf(u, FK_)
        K.reach(R, T, 'r', V((f[0] * Hh, f[1] * Hh, f[2] * Hh)), V((-0.9, 0.4, -0.3)))
        b = smooth(0.1, hit, u) * (1 - smooth(0.45, 0.95, u)); K.arms(R, {key: tuple(LH[key][j] * (1 - b) + LB[key][j] * b for j in range(3)) for key in LH}, {}, world=True)
        return R, T, {}
    return n, pf


def brute_plan(arm, clip, set_arm, armdirs, H, variant, kit=None):
    """monster humanoids. brute (treant, mushroom giant): heavy_plan (procedural). brawler (goblin): hunched half-crouch, claw swipe /
    punch (Punch_Cross, lands on sampled frame 5). sneak (thief goblin): hunched and shifty, sneaking crouch walk, quick jab (Punch_Jab)."""
    if variant == 'brute' and kit: return heavy_plan(kit, clip)
    sub = {b.name: [b.name] + [c.name for c in b.children_recursive] for b in arm.data.bones}

    def turn(R, bone, W):
        for b in sub[bone]:
            if b in R: R[b] = W @ R[b]

    def arms(R, dl, w=1.0):
        for sd, sg in (('l', 1), ('r', -1)):
            set_arm(R, sd, armdirs({b + sd: Vector((v[0] * sg, v[1], v[2])) for b, v in dl.items()}), w)
    lerp = lambda a, b, t: {k: tuple(a[k][i] * (1 - t) + b[k][i] * t for i in range(3)) for k in a}
    DOWN = {'upperarm_': (0.35, -0.1, -1.0), 'lowerarm_': (0.25, -0.5, -0.8), 'hand_': (0.2, -0.5, -0.8)}
    RAISE = {'upperarm_': (0.35, 0.1, 1.0), 'lowerarm_': (0.2, 0.15, 1.0), 'hand_': (0.15, 0.1, 1.0)}
    SLAM = {'upperarm_': (0.2, -1.0, -0.2), 'lowerarm_': (0.08, -1.0, -0.7), 'hand_': (0.05, -0.7, -1.0)}
    hunch = {'brute': 0.12, 'brawler': 0.3, 'sneak': 0.4}[variant]; crouch = {'brute': 0.0, 'brawler': 0.35, 'sneak': 0.45}[variant]

    def idle_post(R, T, u):
        w = 2 * math.pi * u; turn(R, 'spine_01', rot('X', hunch + 0.03 * math.sin(2 * w)) @ rot('Y', (0.06 if variant == 'brute' else 0.03) * math.sin(w)))
        if variant == 'sneak': turn(R, 'Head', rot('Z', 0.45 * (smooth(0.2, 0.3, u) - smooth(0.45, 0.55, u)) - 0.45 * (smooth(0.6, 0.7, u) - smooth(0.85, 0.95, u))))   # shifty glances
        else: turn(R, 'Head', rot('Z', 0.12 * math.sin(w)) @ rot('X', -0.5 * hunch))

    def walk_post(R, T, u):
        w = 2 * math.pi * u; turn(R, 'spine_01', rot('X', hunch * (0.8 if variant != 'brute' else 1)) @ rot('Y', (0.07 if variant == 'brute' else 0.03) * math.sin(w)))
        turn(R, 'Head', rot('X', -0.5 * hunch) @ rot('Z', (0.25 * math.sin(w) if variant == 'sneak' else 0)))
        if variant == 'brute': T['pelvis'] = T['pelvis'] + Vector((0, 0, -0.015 * H * abs(math.cos(w))))

    def slam_post(R, T, u):
        up = smooth(0.0, 0.32, u); sl = smooth(0.34, 0.45, u); bk = smooth(0.65, 1.0, u)
        a = lerp(DOWN, RAISE, up) if sl <= 0 else lerp(RAISE, SLAM, sl); a = lerp(a, DOWN, bk); arms(R, a)
        turn(R, 'spine_01', rot('X', (-0.2 * up + 0.6 * sl) * (1 - bk)))
        T['pelvis'] = T['pelvis'] + Vector((0, -0.04 * H * sl * (1 - bk), -0.05 * H * sl * (1 - bk)))

    def hunched(post):   # keep the hunch in a library clip (hit)
        def f(R, T, u):
            turn(R, 'spine_01', rot('X', hunch * 0.7))
            if post: post(R, T, u)
        return f
    cb = lambda u: ('Crouch_Idle_Loop', 0.0, crouch)   # half-crouch: blend toward the crouch pose
    if variant == 'brute':
        plan = {'idle': clip('Idle_Loop', 72, post=idle_post, keep_left=False), 'walk': clip('Walk_Loop', 48, post=walk_post, keep_left=False),
                'atk': clip('Idle_Loop', 36, fn=lambda u: 0.1, post=slam_post, keep_left=False), 'hit': clip('Hit_Chest', 12, keep_left=False),
                'death': clip('Death01', 58, keep_left=False, lift=lambda u: 0.2 * smooth(0.25, 0.55, u))}   # a fat body (and a big cap) lies higher than the library's
    else:
        jab = 'Punch_Jab' if variant == 'sneak' else 'Punch_Cross'
        plan = {'idle': clip('Idle_Loop', 60, post=idle_post, blend=cb, keep_left=False),
                'walk': clip('Crouch_Fwd_Loop', 40, post=hunched(None), keep_left=False) if variant == 'sneak' else clip('Walk_Loop', 36, post=walk_post, blend=lambda u: ('Crouch_Fwd_Loop', u * 2.0, 0.3), keep_left=False),
                'atk': claw_atk(kit, variant) if kit else clip(jab, 26 if variant == 'sneak' else 30, post=hunched(None), keep_left=False), 'hit': clip('Hit_Chest', 10, post=hunched(None), keep_left=False),
                'death': clip('Death01', 58, keep_left=False)}
    plan['skill'] = plan['atk']; return plan


def sway_setup(ob, arm, V, J, info, H, deform, sway):
    """secondary motion chains (secondary.py): bones, weights blended onto them, anchors for the follow-through"""
    want = [] if sway in ('none', '') else ['skirt', 'hair', 'sleeve'] if sway == 'auto' else sway.split(',')
    if sway == 'auto' and info.get('skirt') and info.get('hem', 1) < 0.2:   # floor-length robe (orc_shaman): the robe weights alone hang it well;
        want.remove('skirt'); log('secondary: floor-length robe (hem %.2f): no skirt chains' % info['hem'])   # skirt chains swung its back up into a flat shelf in a lunge
    chains = secondary.detect(V, J, info, H, want, log) if want else []
    if info.get('cape_src') is not None:   # --cape-sway (the mask by position: the arm cut removes vertices after the skinning)
        from scipy.spatial import cKDTree
        Pc = verts(ob); info['cape_f'] = info['cape_src'][1][cKDTree(info['cape_src'][0]).query(Pc)[1]]; chains += secondary.cape_chains(Pc, info, H, log)
    if not chains: return []
    secondary.add_bones(arm, chains, bpy); P = verts(ob); W = group_matrix(ob, deform); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    if info.get('cloth_split'): info['cloth_leg'] = leg_mask(ob, J, H)[0]
    W2, names2 = secondary.weights(P, J, info, H, chains, list(deform), W)
    idx = np.argsort(-W2, 1)[:, :4]; keep = np.zeros_like(W2, bool); np.put_along_axis(keep, idx, True, 1); W2 = np.where(keep, W2, 0); W2[W2 < 0.01] = 0
    W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear(); G = [ob.vertex_groups.new(name=n) for n in names2]
    for j, g in enumerate(G):
        for v in np.nonzero(W2[:, j])[0]: g.add([int(v)], float(W2[v, j]), 'REPLACE')
    nb = len(names2) - len(deform); moved = (W2[:, len(deform):].sum(1) > 0.05).sum()
    log('secondary: %d chain bones, %d vertices (%.0f%%) partly on them' % (nb, moved, 100 * moved / len(P)))
    if info.get('robe_phys'):
        for c in chains:
            if c['kind'] == 'skirt': c['phys'] = True
    secondary.anchors(P, W, list(deform), chains); return chains


# ---------- props: a one-handed sword in the right fist and a kite shield on the left forearm (knight kit) ----------
def mat(name, rgb, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; return m


def part(kind, M, size, material, verts2d=None):
    """a primitive placed by matrix M (local box/cylinder of the given size), or an extruded 2-D outline"""
    import bmesh
    me = bpy.data.meshes.new(kind); bm = bmesh.new()
    if kind == 'box': bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=size[0], radius2=size[1], depth=size[2])
    elif kind == 'ball': bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=size[0])
    elif kind == 'outline':   # outline in local XY, thickness size[2] along Z
        vs = [bm.verts.new((u, v, -size[2] / 2)) for u, v in verts2d]; f = bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, size[2]), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts); bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(kind, me); bpy.context.scene.collection.objects.link(o); return o


def prop_zrange(path):
    """(lowest, highest) point of a normalised prop along its +Z (glTF axes): butt / pommel end and head / tip end, from the grip"""
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    acc = [j['accessors'][p['attributes']['POSITION']] for m in j['meshes'] for p in m['primitives']]
    return min(a['min'][2] for a in acc), max(a['max'][2] for a in acc)


UPPER = ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r')


def npc_plan(npc, clip, lib, set_arm, armdirs, HOLD, H):
    """town NPC clips: idle (loop), walk (loop), talk (once: played when the player opens dialogue).
    Character space: faces -Y, left = +X, up = +Z. Presets: guard (sentry with an upright spear: --hold), merchant, plain."""
    look = lambda u: 0.55 * (smooth(0.12, 0.24, u) - smooth(0.36, 0.48, u)) - 0.55 * (smooth(0.58, 0.7, u) - smooth(0.82, 0.94, u))   # left, then right

    def turn_head(R, a, nod=0.0):
        for b, k in (('neck_01', 0.4), ('Head', 0.6)):
            if b in R: R[b] = rot('Z', a * k) @ rot('X', nod * k) @ R[b]
    nods = lambda u, at: sum(0.32 * math.sin(math.pi * min(1, max(0, (u - a) / 0.16))) for a in at)   # quick nods (rad)
    il, wl, tl = (round(lib.clips[c][1] * FPS) for c in ('Idle_Loop', 'Walk_Loop', 'Idle_Talking_Loop'))
    def held(R, key, w=1.0):
        for sd, g in HOLD.get(key, {}).items():
            if not sd.startswith('_'): set_arm(R, sd, g, w, world_hand=HOLD.get('_world', True))
    if npc == 'guard':
        def idle(R, T, u):
            held(R, 'idle'); turn_head(R, look(u))
        def walk(R, T, u):
            held(R, 'walk')
        def talk(R, T, u):
            held(R, 'talk'); turn_head(R, 0, nods(u, (0.15, 0.55)))
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 32, keep_left=False, post=walk),
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    if npc == 'merchant':
        def idle(R, T, u):   # rubbing hands in front of the belly, a cheerful bob of the head
            for sd, x, ph in (('l', 1, 0.0), ('r', -1, math.pi)):
                r = 0.16 * math.sin(4 * math.pi * u + ph); d = (-0.55 * x, -0.85, 0.12 + r)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.32 * x, -0.42, -1.0), f'lowerarm_{sd}': d, f'hand_{sd}': d}))
            turn_head(R, 0.18 * look(u), 0.06 * math.sin(4 * math.pi * u))
        def walk(R, T, u):   # waddle: the upper body rocks over the stance leg, arms held a little away from the belly
            a = 0.11 * math.sin(2 * math.pi * u + 0.5 * math.pi); W = rot('Y', a)
            for b in UPPER:
                if b in R: R[b] = W @ R[b]
            T['pelvis'] = T['pelvis'] + Vector((0.012 * H * math.sin(2 * math.pi * u + 0.5 * math.pi), 0, 0))
            for sd, x in (('l', 1), ('r', -1)):
                if f'upperarm_{sd}' in R: R[f'upperarm_{sd}'] = rot('Y', -0.22 * x) @ R[f'upperarm_{sd}']
        def talk(R, T, u):   # welcoming: arms open wide, palms forward, a nod in the middle
            w = smooth(0.05, 0.3, u) - smooth(0.72, 0.95, u)
            for sd, x in (('l', 1), ('r', -1)):
                d = (0.62 * x, -0.72, 0.32)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.78 * x, -0.35, -0.5), f'lowerarm_{sd}': d, f'hand_{sd}': d}), w)
            turn_head(R, 0, nods(u, (0.42,)))
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 32, keep_left=False, post=walk),
                'talk': clip('Idle_Loop', 48, fn=lambda u: u * 48 / il % 1, keep_left=False, post=talk)}
    if npc == 'instructor':   # veteran: leans on the planted sword (right fist on the pommel); measured walk carrying it; talk = points with it
        def idle(R, T, u):
            held(R, 'idle'); turn_head(R, 0.35 * look(u), nods(u, (0.45,)) * 0.6)
        def walk(R, T, u):
            held(R, 'walk')
        def talk(R, T, u):
            w = smooth(0.08, 0.32, u) - smooth(0.75, 0.97, u); held(R, 'idle', 1 - w); held(R, 'talk', w)   # the left hand gestures (talking clip)
            turn_head(R, -0.25 * w, nods(u, (0.55,)) * 0.5)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 36, keep_left=False, post=walk),   # measured: a little slower than the players' walk
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    stoop = lambda R, a: [R.__setitem__(b, rot('X', a) @ R[b]) for b in UPPER if b in R]   # lean the upper body forward (+X rot = forward)
    if npc == 'elder':   # old sage: stooped, slow, leaning on the staff; talk = the free (left) hand makes a gentle gesture
        def idle(R, T, u):
            stoop(R, 0.16); held(R, 'idle'); turn_head(R, 0.3 * look(u), 0.1)
        def walk(R, T, u):
            stoop(R, 0.22); held(R, 'walk'); turn_head(R, 0, 0.12)
        def talk(R, T, u):
            stoop(R, 0.14); held(R, 'talk'); turn_head(R, 0, nods(u, (0.5,)) * 0.5)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 46, keep_left=False, post=walk),   # slow
                'talk': clip('Idle_Talking_Loop', round(tl * 1.25), keep_left=False, post=talk)}
    if npc == 'peddler':   # travelling merchant under a big pack: leans forward a little, heavy bouncy walk, cheerful open-arm talk
        def idle(R, T, u):
            stoop(R, 0.08); turn_head(R, 0.45 * look(u), -0.05)
        def walk(R, T, u):
            stoop(R, 0.12); T['pelvis'] = T['pelvis'] + Vector((0, 0, 0.012 * H * (abs(math.sin(2 * math.pi * u)) - 0.6)))   # bounces on every step
            for b in ('spine_03', 'neck_01'):
                if b in R: R[b] = rot('X', 0.05 * math.cos(4 * math.pi * u)) @ R[b]   # the pack's weight nods the chest after each step
        def talk(R, T, u):
            stoop(R, 0.06); w = smooth(0.05, 0.3, u) - smooth(0.72, 0.95, u)
            for sd, x in (('l', 1), ('r', -1)):
                d = (0.62 * x, -0.72, 0.32)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.78 * x, -0.35, -0.5), f'lowerarm_{sd}': d, f'hand_{sd}': d}), w)
            turn_head(R, 0, nods(u, (0.35, 0.6)) * 0.7)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 34, keep_left=False, post=walk),
                'talk': clip('Idle_Loop', 48, fn=lambda u: u * 48 / il % 1, keep_left=False, post=talk)}
    if npc == 'keeper':   # plain idle (an occasional glance) and walk; talk = welcoming open arms
        def talk(R, T, u):
            w = 0.85 * (smooth(0.05, 0.3, u) - smooth(0.72, 0.95, u))
            for sd, x in (('l', 1), ('r', -1)):
                d = (0.62 * x, -0.72, 0.3)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.7 * x, -0.4, -0.6), f'lowerarm_{sd}': d, f'hand_{sd}': d}), w)
            turn_head(R, 0, nods(u, (0.42,)) * 0.6)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.35 * look(u))),
                'walk': clip('Walk_Loop', 33, keep_left=False),
                'talk': clip('Idle_Loop', 48, fn=lambda u: u * 48 / il % 1, keep_left=False, post=talk)}
    if npc == 'carto':   # cartographer: looks about; talk = points out a direction with the right arm, then explains
        def talk(R, T, u):
            w = smooth(0.06, 0.28, u) - smooth(0.62, 0.9, u)
            set_arm(R, 'r', armdirs({'upperarm_r': (-0.5, -0.82, 0.2), 'lowerarm_r': (-0.42, -0.9, 0.22), 'hand_r': (-0.42, -0.9, 0.2)}), w)
            turn_head(R, -0.35 * w, nods(u, (0.7,)) * 0.5)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.6 * look(u))),
                'walk': clip('Walk_Loop', 32, keep_left=False),
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    if npc == 'jeweler':   # gem artificer: idle glances; talk = raises the right hand to eye level as if holding up a gem to appraise it
        def talk(R, T, u):
            w = smooth(0.06, 0.3, u) - smooth(0.7, 0.95, u); tw = 0.25 * math.sin(4 * math.pi * u) * w   # turns the 'gem' in the light
            set_arm(R, 'r', armdirs({'upperarm_r': (-0.35, -0.75, -0.45), 'lowerarm_r': (0.18, -0.5, 0.85), 'hand_r': (0.1 + tw, -0.45, 0.88)}), w)
            turn_head(R, -0.15 * w, -0.1 * w + nods(u, (0.78,)) * 0.5)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.35 * look(u))),
                'walk': clip('Walk_Loop', 33, keep_left=False),
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    if npc == 'leather':   # leatherworker: plain idle; talk = presents his work with both hands held out at chest height, a firm nod
        def talk(R, T, u):
            w = smooth(0.06, 0.3, u) - smooth(0.72, 0.95, u)
            for sd, x in (('l', 1), ('r', -1)):
                d = (-0.12 * x, -0.9, 0.38)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.3 * x, -0.55, -0.75), f'lowerarm_{sd}': d, f'hand_{sd}': d}), w)
            turn_head(R, 0, 0.12 * w + nods(u, (0.55,)) * 0.7)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.3 * look(u))),
                'walk': clip('Walk_Loop', 33, keep_left=False),
                'talk': clip('Idle_Loop', 48, fn=lambda u: u * 48 / il % 1, keep_left=False, post=talk)}
    if npc == 'tailor':   # seamstress: light idle; talk = holds a length of tape between her hands, spreading them gracefully, a tilt of the head
        def talk(R, T, u):
            w = smooth(0.06, 0.3, u) - smooth(0.72, 0.95, u); sp = 0.25 + 0.3 * smooth(0.3, 0.55, u)
            for sd, x in (('l', 1), ('r', -1)):
                d = (sp * x, -0.92, 0.3)
                set_arm(R, sd, armdirs({f'upperarm_{sd}': (0.35 * x, -0.5, -0.8), f'lowerarm_{sd}': d, f'hand_{sd}': d}), w)
            turn_head(R, 0.12 * w * math.sin(2 * math.pi * u), nods(u, (0.6,)) * 0.4)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.3 * look(u))),
                'walk': clip('Walk_Loop', 32, keep_left=False),
                'talk': clip('Idle_Loop', 48, fn=lambda u: u * 48 / il % 1, keep_left=False, post=talk)}
    if npc == 'priest':   # spirit priest: serene idle, slow walk; talk = a calm palm-up blessing with the right hand raised forward
        def talk(R, T, u):
            w = smooth(0.08, 0.35, u) - smooth(0.72, 0.95, u)
            set_arm(R, 'r', armdirs({'upperarm_r': (-0.3, -0.8, -0.35), 'lowerarm_r': (-0.05, -0.85, 0.5), 'hand_r': (-0.05, -0.95, 0.2)}), w)
            turn_head(R, 0, 0.1 * w + nods(u, (0.5,)) * 0.35)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=lambda R, T, u: turn_head(R, 0.2 * look(u), 0.06)),
                'walk': clip('Walk_Loop', 40, keep_left=False),
                'talk': clip('Idle_Loop', 54, fn=lambda u: u * 54 / il % 1, keep_left=False, post=talk)}
    if npc == 'chief':   # chieftain: upright, dignified (the library idle's slouch taken out); talk = a slow sweeping welcome of the right arm
        def up(R, T, u): stoop(R, -0.09)
        def idle(R, T, u): up(R, T, u); turn_head(R, 0.25 * look(u), -0.05)
        def walk(R, T, u): up(R, T, u)
        def talk(R, T, u):
            up(R, T, u); w = smooth(0.08, 0.4, u) - smooth(0.75, 0.97, u); sw = smooth(0.25, 0.6, u)
            d = (-0.25 - 0.45 * sw, -0.85 + 0.25 * sw, 0.15)
            set_arm(R, 'r', armdirs({'upperarm_r': (-0.45 - 0.2 * sw, -0.6, -0.55), 'lowerarm_r': d, 'hand_r': d}), w)
            turn_head(R, 0.15 * w * sw, -0.06 + nods(u, (0.35,)) * 0.35)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 36, keep_left=False, post=walk),
                'talk': clip('Idle_Loop', 54, fn=lambda u: u * 54 / il % 1, keep_left=False, post=talk)}
    if npc in ('seria', 'arcane'):   # tower master / Kael (arcane regent): upright and regal; gliding walk (slow, the hip bob damped: the gown hides the feet);
        # talk = the right palm rises and traces a slow arcane circle in front of the chest, the left hand open low at the side
        def up(R, T, u): stoop(R, -0.08)
        def idle(R, T, u): up(R, T, u); turn_head(R, 0.22 * look(u), -0.04)
        def walk(R, T, u):
            up(R, T, u); T['pelvis'] = T['pelvis'] - Vector((0, 0, 0.006 * H * math.cos(4 * math.pi * u)))
        def talk(R, T, u):
            up(R, T, u); w = smooth(0.06, 0.32, u) - smooth(0.78, 0.98, u); a = 2 * math.pi * smooth(0.3, 0.75, u)
            d = (-0.12 + 0.18 * math.sin(a), -0.9, 0.42 + 0.18 * (1 - math.cos(a)) * 0.5)
            set_arm(R, 'r', armdirs({'upperarm_r': (-0.35, -0.55, -0.6), 'lowerarm_r': d, 'hand_r': (d[0], d[1], d[2] + 0.35)}), w)
            set_arm(R, 'l', armdirs({'upperarm_l': (0.45, -0.25, -0.85), 'lowerarm_l': (0.5, -0.6, -0.45), 'hand_l': (0.5, -0.7, -0.2)}), 0.8 * w)
            turn_head(R, -0.08 * w, -0.04 + nods(u, (0.5,)) * 0.3)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 40, keep_left=False, post=walk),
                'talk': clip('Idle_Loop', 60, fn=lambda u: u * 60 / il % 1, keep_left=False, post=talk)}
    if npc == 'tele':   # teleport guide: hands hover palms-up around a soft light, a slow float; walk keeps the hands half up; talk = gentle gesture
        def idle(R, T, u):
            held(R, 'idle'); turn_head(R, 0.2 * look(u), 0.08); T['pelvis'] = T['pelvis'] + Vector((0, 0, 0.006 * H * math.sin(2 * math.pi * u)))
        def walk(R, T, u):
            held(R, 'walk', 0.6)
        def talk(R, T, u):
            held(R, 'talk', 0.55); turn_head(R, 0, nods(u, (0.4,)) * 0.5)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 34, keep_left=False, post=walk),
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    if npc in ('hunter', 'smith'):   # hunter: bow in the left hand, scanning the distance; smith: hammer on the shoulder
        def idle(R, T, u):
            held(R, 'idle'); turn_head(R, (0.8 if npc == 'hunter' else 0.35) * look(u))
        def walk(R, T, u):
            held(R, 'walk')
        def talk(R, T, u):
            held(R, 'talk'); turn_head(R, 0, nods(u, (0.3,)) * 0.6)
        return {'idle': clip('Idle_Loop', 120, fn=lambda u: (2 * u) % 1, keep_left=False, post=idle),
                'walk': clip('Walk_Loop', 32 if npc == 'hunter' else 34, keep_left=False, post=walk),
                'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=talk)}
    return {'idle': clip('Idle_Loop', il, keep_left=False), 'walk': clip('Walk_Loop', 32, keep_left=False),
            'talk': clip('Idle_Talking_Loop', tl, keep_left=False, post=lambda R, T, u: turn_head(R, 0, nods(u, (0.2, 0.6))))}


def add_props(J, H, props, guard=None, item=None):
    """where the knight's weapon items sit at rest, as Blender-space matrices of their canonical frames (tools/autorig/weapons.js):
    sword: grip centre, blade along +Z, flat facing +-Y;  shield: centre, face out along +Z, point down (-Y).
    The meshes are not merged into the body any more: the renderer mounts the equipped item on the bone (layer sheets)."""
    k = H / 1.8; M = {}
    if 'sword' in props:   # grip through the fist; blade between forward and the fingers, so it hangs forward-down at rest like the knight's
        w, t = Vector(J['hand_r']), Vector(J['tip_r']); f = w + (t - w) * 0.42 - Vector((0, 0, 0.012 * k))
        fing = (t - w).normalized(); d = (Vector((0, -1, 0)) + 1.1 * fing).normalized()
        x = (fing - d * fing.dot(d)).normalized(); y = d.cross(x)
        if str(item or '').startswith('axe'):   # an axe is gripped across the fist, haft rising up and forward from the thumb side (not along the fingers like a sword)
            a = math.radians(75); d, x = (math.cos(a) * d - math.sin(a) * x).normalized(), (math.sin(a) * d + math.cos(a) * x).normalized()
        S = Matrix((x, y, d)).transposed().to_4x4(); S.translation = f; M['sword'] = ('hand_r', S)
    if 'shield' in props and guard:   # strapped to the left forearm, placed where it sits in the guard pose (forearm across the front of
        D, Eg, Wg = guard                     # the body, upright, facing forward), then mapped back onto the T-pose forearm
        c = (Eg + Wg) / 2 + Vector((0, -0.11 * k, -0.06 * k))
        G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1))); G.translation = c   # item frame (X across, +Y up, +Z out of the face) as the renderer mounts it on lowerarm_l (checked in renders)
        M['shield'] = ('lowerarm_l', Matrix.Translation(Vector(J['lowerarm_l'])) @ D.inverted().to_4x4() @ Matrix.Translation(-Eg) @ G)
    log('weapon mounts: ' + ', '.join(M)); return M


def mounts_of(arm, M):
    """item frame relative to its bone (= the glTF node's local frame), column-major for three.js Matrix4.fromArray"""
    out = {}
    for name, (b, W) in M.items():
        L = arm.data.bones[b].matrix_local.inverted() @ W
        out[name] = {'bone': b, 'm': [round(L[r][c], 5) for c in range(4) for r in range(4)]}
    return out


# =====================================================================================================================
# 7. quadruped
# =====================================================================================================================
def quad_joints(V):
    H = V[:, 2].max(); x, y, z = V[:, 0], V[:, 1], V[:, 2]; y0, y1 = y.min(), y.max(); L = y1 - y0; J = {}; info = {}
    low = V[z < 0.1 * H]
    keep = np.zeros(len(low), bool); up = V[z > 0.4 * H]; bw = np.percentile(np.abs(up[:, 0]), 97) if len(up) else H
    comps = components2d(low[:, :2], 0.02 * max(L, H))
    for wide, lng in ((1.1, 0.25), (1.8, 0.25), (1.8, 0.36)):   # paws: compact and under the body; a tail on the ground is long, or off to the side (a narrow-bodied hyena stands wider: retry looser; a crouching wolf's forearms lie flat: longer)
        keep[:] = False; nk = 0; kc = []
        for c in comps:
            if np.ptp(low[c, 1]) < lng * H and abs(low[c, 0].mean()) < wide * bw and low[c, 1].min() > up[:, 1].min() - 0.05 * H and low[c, 1].max() < up[:, 1].max() + 0.05 * H: keep[c] = True; nk += 1; kc.append(c)
        if nk >= 4 and lng > 0.25:   # a tail lying on the ground on the centre line is no paw (paws stand off the centre line)
            for c in sorted(kc, key=lambda c: abs(low[c, 0].mean())):
                if nk > 4 and abs(low[c, 0].mean()) < 0.06 * H: keep[c] = False; nk -= 1; log('quad: low piece on the centre line (tail on the ground) is not a paw')
        if nk > 4:   # a tail tip touching the ground: a speck next to the real paws
            big = np.median([len(c) for c in kc])
            for c in kc:
                if nk > 4 and len(c) < 0.1 * big: keep[c] = False; nk -= 1; log('quad: tiny ground contact (%d pts, tail tip) is not a paw' % len(c))
        if nk >= 4: break
    if os.environ.get('QDBG'):
        for c in comps: log('low comp n=%d x %.3f y %.3f..%.3f kept %s' % (len(c), low[c,0].mean()/H, low[c,1].min()/H, low[c,1].max()/H, keep[c].any()))
    if keep.sum() > 20: low = low[keep]
    ys = np.sort(low[:, 1]); gaps = np.diff(ys); ymid = ys[np.argmax(gaps)] + gaps.max() / 2 if len(ys) > 1 else (y0 + y1) / 2
    paws = {}
    for nm, fm, side in (('fl', True, 1), ('fr', True, -1), ('hl', False, 1), ('hr', False, -1)):
        k = ((low[:, 1] < ymid) == fm) & (low[:, 0] * side > 0)
        p = low[k] if k.sum() > 3 else np.array([[side * 0.1 * H, ymid + (-0.25 if fm else 0.25) * L, 0]])
        paws[nm] = np.array([p[:, 0].mean(), p[:, 1].mean(), 0.0, p[:, 1].min(), p[:, 1].max()])
    yf = (paws['fl'][1] + paws['fr'][1]) / 2; yh = (paws['hl'][1] + paws['hr'][1]) / 2
    # belly: lowest height where one piece spans from front legs to hind legs
    belly = 0.5 * H
    for zz in np.arange(0.1 * H, 0.8 * H, 0.01 * H):
        k = np.abs(z - zz) < 0.012 * H
        for c in components2d(V[k][:, :2], 0.02 * max(L, H)):
            yy = V[k][c][:, 1]
            if yy.min() < yf + 0.02 * L and yy.max() > yh - 0.02 * L: belly = zz; break
        else: continue
        break
    info['belly'] = round(belly / H, 3)
    torso = z > belly

    def body_c(yy, h=0.04):
        k = torso & (np.abs(y - yy) < h * L)
        return (np.array([0, yy, (np.percentile(z[k], 15) + np.percentile(z[k], 95)) / 2]), z[k].max()) if k.any() else (np.array([0, yy, belly + 0.15 * H]), belly + 0.3 * H)
    cf, topf = body_c(yf); ch, toph = body_c(yh)
    # tail: thin piece sticking out behind the rump
    wid = np.ptp(x[torso & (np.abs(y - (yf + yh) / 2) < 0.1 * L)]) if (torso & (np.abs(y - (yf + yh) / 2) < 0.1 * L)).any() else 0.3 * H
    tail = None; ytail = None
    for yy in np.arange(yh, y1, 0.01 * L):
        k = np.abs(y - yy) < 0.01 * L
        if k.any() and np.ptp(x[k]) < 0.4 * wid and y1 - yy > 0.06 * L: ytail = yy; break
    hpaw = max(paws['hl'][4], paws['hr'][4]); clear = torso | (y > hpaw + 0.01 * L)   # leave the hind legs out of tail slices
    if ytail is None:   # bushy tail: as wide as the legs are apart, so measure the body part only (above the belly)
        for yy in np.arange(yh, y1, 0.01 * L):
            k = (np.abs(y - yy) < 0.01 * L) & torso
            if k.sum() > 5 and np.ptp(x[k]) < 0.4 * wid and y1 - yy > 0.15 * L: ytail = yy; break
    if ytail is not None:
        pts = []
        for yy in np.linspace(ytail, y1 - 0.01 * L, 5):
            k = (np.abs(y - yy) < 0.02 * L) & clear; k = k if k.sum() > 5 else np.abs(y - yy) < 0.02 * L; pts.append([x[k].mean(), yy, z[k].mean()])
        tail = np.array(pts)
    info['tail'] = tail is not None
    # neck + head: the part in front of the front legs, the head pivot ~45% of the way from the snout back to the shoulders
    front = torso & (y < yf - 0.03 * L)
    snout = V[np.argmin(y)] if front.any() else cf + [0, -0.2 * L, 0.1 * H]
    yhd = snout[1] + 0.42 * (yf - snout[1])
    k = np.abs(y - yhd) < 0.05 * L
    hd = np.array([0, yhd, (z[k & (z > belly)].mean() if (k & (z > belly)).any() else cf[2] + 0.2 * H)])
    nk = cf + 0.45 * (hd - cf); nk[2] = max(nk[2], cf[2] + 0.3 * (hd[2] - cf[2]))
    J['root'] = np.zeros(3); J['pelvis'] = ch + [0, 0.04 * L, 0]; J['spine_01'] = ch + (cf - ch) * 0.3; J['spine_02'] = ch + (cf - ch) * 0.65; J['spine_03'] = cf.copy()
    J['neck_01'] = nk; J['Head'] = hd; J['snout'] = np.array([0, snout[1], hd[2] - 0.2 * (hd[2] - snout[2])])
    if tail is not None:
        for i in range(3): J['tail_%02d' % (i + 1)] = tail[i] if i else tail[0] + [0, -0.02 * L, 0]
        J['tail_end'] = tail[-1]
    for nm, (a, b, c, d) in (('fl', ('upperarm_l', 'lowerarm_l', 'hand_l', 'finger_l')), ('fr', ('upperarm_r', 'lowerarm_r', 'hand_r', 'finger_r')),
                             ('hl', ('thigh_l', 'calf_l', 'foot_l', 'ball_l')), ('hr', ('thigh_r', 'calf_r', 'foot_r', 'ball_r'))):
        px, py = paws[nm][:2]; line = []
        cx, cy = px, py
        for zz in np.arange(0.02 * H, belly, 0.01 * H):   # trace the leg upwards
            k = (np.abs(z - zz) < 0.012 * H) & (np.hypot(x - cx, y - cy) < 0.1 * max(L, H))
            if k.any(): cx, cy = x[k].mean(), y[k].mean()
            line.append((cx, cy, zz))
        line = np.array(line) if line else np.array([[px, py, 0.02 * H], [px, py, belly]])
        at = lambda zz: np.array([np.interp(zz, line[:, 2], line[:, 0]), np.interp(zz, line[:, 2], line[:, 1]), zz])
        hind = nm[0] == 'h'; topz = belly + 0.45 * ((ch if hind else cf)[2] - belly) if (ch if hind else cf)[2] > belly else belly + 0.08 * H
        top = at(belly); top[2] = topz; top[0] *= 0.85
        J[a] = top; J[b] = at(0.55 * belly) + [0, (-0.015 if hind else 0.015) * L, 0]; J[c] = at(0.2 * belly if hind else 0.14 * belly) + [0, (0.01 if hind else 0) * L, 0]
        J[d] = np.array([J[c][0], paws[nm][1] + 0.25 * (paws[nm][3] - paws[nm][1]), 0.02 * H]); J[d + '_end'] = np.array([J[c][0], paws[nm][3], 0.02 * H])
        J['paw_' + nm] = J[d].copy()
    log('quad landmarks (x height): belly %.2f, tail %s, legs at y %.2f / %.2f, snout y %.2f' % (belly / H, info['tail'], yf, yh, snout[1]))
    return J, info


QUAD_LEGS = {'fl': ('upperarm_l', 'lowerarm_l', 'hand_l', 'finger_l'), 'fr': ('upperarm_r', 'lowerarm_r', 'hand_r', 'finger_r'),
             'hl': ('thigh_l', 'calf_l', 'foot_l', 'ball_l'), 'hr': ('thigh_r', 'calf_r', 'foot_r', 'ball_r')}


class FK:
    """forward kinematics on rest joints with per-bone rotations in world axes (local deltas) or world overrides"""
    def __init__(s, arm):
        s.arm = arm; s.bones = order(arm); s.rest = {b.name: b.matrix_local.copy() for b in s.bones}

    def run(s, local, world=None, root_t=None, root_r=None, off=None):
        """off: {bone: world vector} added to that bone's head and carried by everything below it"""
        world = world or {}; W = {}; P = {}; off = off or {}
        for b in s.bones:
            n = b.name; h = s.rest[n].translation
            if b.parent is None:
                W[n] = root_r if root_r is not None else Matrix.Identity(3); P[n] = h + (root_t if root_t is not None else Vector())
            else:
                p = b.parent.name; P[n] = P[p] + W[p] @ (h - s.rest[p].translation)
                W[n] = world[n] if n in world else W[p] @ local.get(n, Matrix.Identity(3))
            if n in off: P[n] = P[n] + off[n]
        return W, P

    def out(s, W, P, extraT=None):
        R = {n: W[n] @ s.rest[n].to_3x3().normalized() for n in W}; return R, dict(P), {}


def ik2(Hp, A, B, C, T, bend, axis=None):
    """two-bone IK: hip Hp, rest knee B, rest ankle C (only lengths used); target T for the ankle. returns new knee, ankle.
    axis (optional): the joint's hinge axis (world, signed). The knee then always sits on axis x (hip->ankle), so it turns with the
    limb: projecting a fixed bend vector instead flips the knee to the other side whenever the leg swings past that vector (knee pop)"""
    l1 = (B - A).length; l2 = (C - B).length; d = T - Hp; dl = min(d.length, (l1 + l2) * 0.999); d = d.normalized() * dl if d.length > 1e-6 else Vector((0, 0, -dl))
    a = (l1 * l1 - l2 * l2 + dl * dl) / (2 * dl); h = math.sqrt(max(l1 * l1 - a * a, 0)); dn = d.normalized()
    perp = axis.cross(dn) if axis is not None else Vector()
    if perp.length > 1e-3: perp = perp.normalized()
    else: perp = (bend - bend.dot(dn) * dn); perp = perp.normalized() if perp.length > 1e-6 else Vector((0, -1, 0))
    K = Hp + dn * a + perp * h; return K, Hp + d


TAIL_STRAIGHTEN = False   # --tail-straighten (experimental)
NO_MANE = False   # --no-mane (rider on the back)


def trace_tail(ob, H, J, info):
    """centre line (root first) of a tail lying low / curled to one side: geodesic path over the low surface from behind the rump"""
    S = surface_points(ob, 150000); belly = info['belly'] * H
    step = 0.025 * H; R = 0.05 * H
    legs = [(np.array(J[a]), np.array(J[b])) for a, b in (('thigh_l', 'foot_l'), ('thigh_r', 'foot_r'), ('foot_l', 'ball_l_end'), ('foot_r', 'ball_r_end'),
                                                         ('upperarm_l', 'hand_l'), ('upperarm_r', 'hand_r'), ('hand_l', 'finger_l_end'), ('hand_r', 'finger_r_end'))]
    legd = np.min([seg_dist(S, a, b) for a, b in legs], 0); zt = min(0.45 * H, belly + 0.05 * H); S = S[(legd > 0.07 * H) & (S[:, 2] < zt)]   # legs are not tail; only the low (curled) part is unrolled
    from scipy.sparse.csgraph import dijkstra
    body = surface_points(ob, 60000); body = body[body[:, 2] > max(belly, zt)]
    if len(S) < 50 or not len(body): log('straighten: no low tail found'); return
    S = S[np.random.default_rng(0).permutation(len(S))[:8000]]
    seed = np.argmin(np.linalg.norm(S - np.array([0, body[:, 1].max(), zt]), axis=1))   # where the tail comes down behind the rump
    G = cKDTree(S).sparse_distance_matrix(cKDTree(S), 0.03 * H).tocsr(); dist, pred = dijkstra(G, indices=seed, return_predecessors=True)
    ok = np.isfinite(dist); tip = int(np.argmax(np.where(ok, dist, -1))); path = [tip]
    while path[-1] != seed and pred[path[-1]] >= 0: path.append(int(pred[path[-1]]))
    tree = cKDTree(S); raw = S[path[::-1]]; pts = [S[tree.query_ball_point(q, R)].mean(0) for q in raw]   # smooth: local centroids
    pts = list(secondary._resample(np.array(pts), max(4, int(dist[tip] / step))))
    return np.array(pts) if len(pts) >= 4 else None


def straighten_tail(ob, H, J, info):
    """a tail curled off to one side: trace its centre line from the root (marching through the surface samples), then unroll it
    in the top view so it trails straight back on the centre line (+Y), keeping its height profile and thickness."""
    P = trace_tail(ob, H, J, info); zt = min(0.45 * H, info['belly'] * H + 0.05 * H)
    if P is None: log('straighten: tail not traced'); return
    legs = [(np.array(J[a]), np.array(J[b])) for a, b in (('thigh_l', 'foot_l'), ('thigh_r', 'foot_r'), ('foot_l', 'ball_l_end'), ('foot_r', 'ball_r_end'))]
    dev = np.abs(P[:, 0]).max()
    if dev < 0.04 * H: log('straighten: tail already centred (%.3f x height off)' % (dev / H)); return
    seg = np.diff(P[:, :2], axis=0); ln = np.linalg.norm(seg, axis=1); T = seg / np.maximum(ln, 1e-9)[:, None]; s0 = np.r_[0, np.cumsum(ln)]
    V = verts(ob); best = np.full(len(V), np.inf); bs = np.zeros(len(V)); bo = np.zeros((len(V), 2)); bi = np.zeros(len(V), int)
    for i in range(len(seg)):
        a = P[i]; b = P[i + 1]; ab = b - a; t = np.clip(((V - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); q = a + t[:, None] * ab; dd = np.linalg.norm(V - q, axis=1)
        m = dd < best; best[m] = dd[m]; bs[m] = s0[i] + t[m] * ln[i]; bo[m] = (V[m, :2] - q[m, :2]); bi[m] = i
    Vl = np.array(V); legv = np.min([seg_dist(Vl, a, b) for a, b in legs], 0)
    on = (best < 0.045 * H) & (legv > best + 0.02 * H) & (bs > 0.05 * H) & (V[:, 2] < zt + 0.02 * H)
    if on.mean() > 0.12: log('straighten: tail trace looks wrong (%.0f%% of the mesh would move): tail left as modelled' % (100 * on.mean())); return
    tt = T[bi]; nx = np.stack([tt[:, 1], -tt[:, 0]], 1); lat = (bo * nx).sum(1); alo = (bo * tt).sum(1)
    w = np.clip((bs - 0.05 * H) / (0.1 * H), 0, 1)[:, None] * on[:, None]
    x0 = P[0, 0] * (1 - np.clip(bs / (0.15 * H), 0, 1))   # ease the root onto the centre line
    new = np.stack([x0 + lat, P[0, 1] + bs + alo], 1)
    V[:, :2] = V[:, :2] * (1 - w) + new * w; set_verts(ob, V)
    log('straighten: tail traced (%d steps, %.2f x height long, %.2f x height off centre) and unrolled straight back, %d vertices' % (len(P), s0[-1] / H, dev / H, int(on.sum())))


def straighten_quad(ob, H):
    """a quadruped modelled with the head/neck turned to one side: yaw the neck (about the neck base) and then the head (about the
    head pivot) back onto the body's centre line, the same as rotating the neck/head bones and applying that pose as the rest pose
    (done on the mesh before the skeleton is built, so every clip starts from the straight animal). Front legs (below the belly)
    are left alone. Logs the angles and the torso's own sideways bend (not corrected: report only)."""
    S = surface_points(ob, 120000); J, info = quad_joints(S); belly = info['belly'] * H; L = np.ptp(S[:, 1])

    def midx(P, yc, zmin):
        k = (np.abs(P[:, 1] - yc) < 0.02 * L) & (P[:, 2] > zmin)
        return (np.percentile(P[k, 0], 5) + np.percentile(P[k, 0], 95)) / 2 if k.sum() > 30 else 0.0
    V = verts(ob); out = []; zh = min(belly + 0.05 * H, 0.25 * H)   # head/neck slices: above the paws (a hunched head hangs below the belly line)
    tip_y = J['snout'][1] + 0.05 * L
    for piv, tgt, band in ((J['spine_03'], J['Head'], 0.05 * L), (J['Head'], np.array([0, tip_y, 0]), 0.03 * L)):
        S = surface_points(ob, 120000); px = midx(S, piv[1], zh)
        ys = np.linspace(piv[1], tgt[1], 7)[1:]; xs = np.array([midx(S, yy, zh) for yy in ys]) - px; dys = ys - piv[1]
        m = float((xs @ dys) / max(dys @ dys, 1e-9))   # least-squares slope of the centre line through the pivot (several slices: one slice is noisy)
        a = float(np.clip(math.atan(m), -math.radians(25), math.radians(25)))
        V = verts(ob); wy = np.clip((piv[1] + band - V[:, 1]) / (2 * band), 0, 1); wy = wy * wy * (3 - 2 * wy)
        wz = np.clip((V[:, 2] - zh + 0.04 * H) / (0.08 * H), 0, 1); w = wy * wz * a
        dx = V[:, 0] - px; dy = V[:, 1] - piv[1]; c, sn = np.cos(w), np.sin(w)
        V[:, 0] = px + dx * c - dy * sn; V[:, 1] = piv[1] + dx * sn + dy * c; set_verts(ob, V); out.append(math.degrees(a))
    S = surface_points(ob, 120000); tw = midx(S, J['spine_03'][1], belly + 0.05 * H) - midx(S, J['pelvis'][1], belly + 0.05 * H)
    log('straighten: neck yaw %.1f deg, head yaw %.1f deg; snout now %.3f off the centre line; shoulders vs hips sideways %.3f (x height, left as is)'
        % (out[0], out[1], midx(S, tip_y, zh) / H, tw / H))
    if TAIL_STRAIGHTEN: straighten_tail(ob, H, J, info)   # also a low tail the slice test missed (it is traced over the low surface)


def quad_sway(ob, arm, S, J, info, H, deform, ears=False):
    """spring chains for a quadruped (secondary.py): mane (along the dorsal ridge from behind the ears back over the withers,
    plates above the neck/spine centre line) and the tail (its vertices moved from the tail bones to a chain that follows them)"""
    P = verts(ob); W = group_matrix(ob, deform); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); L = np.ptp(S[:, 1]); chains = []
    cl = [J[b] for b in ('Head', 'neck_01', 'spine_03', 'spine_02', 'spine_01')]; cy = np.array([c[1] for c in cl]); cz = np.array([c[2] for c in cl])
    czf = lambda y: np.interp(y, cy, cz)
    y0 = J['Head'][1] + 0.35 * (J['neck_01'][1] - J['Head'][1]); y1 = J['spine_02'][1]; pts = []
    for yy in np.linspace(y0, y1, 4):
        k = (np.abs(S[:, 1] - yy) < 0.015 * L) & (np.abs(S[:, 0]) < 0.05 * H); top = S[k, 2].max() if k.any() else czf(yy) + 0.15 * H
        pts.append([0, yy, czf(yy) + 0.55 * (top - czf(yy))])
    pts = np.array(pts); topf = lambda y: np.interp(y, pts[:, 1], (pts[:, 2] - czf(pts[:, 1])) / 0.55 + czf(pts[:, 1]))
    rel = (P[:, 2] - czf(P[:, 1])) / np.maximum(topf(P[:, 1]) - czf(P[:, 1]), 0.02 * H)
    m = secondary._smooth((rel - 0.35) / 0.25) * secondary._smooth((P[:, 1] - (y0 - 0.02 * L)) / (0.03 * L)) * secondary._smooth((y1 + 0.08 * L - P[:, 1]) / (0.04 * L))
    if not ears:
        if not NO_MANE: chains.append({'name': 'sway_mane', 'kind': 'mane', 'parent': 'neck_01', 'pts': pts, 'mask': m})
        if not NO_MANE: log('sway: mane chain, 3 bones along the ridge y %.2f -> %.2f, %d vertices' % (y0, y1, int((m > 0.05).sum())))
    else:   # tall ears (hare): one 2-bone chain per ear, from where it leaves the head to the tip
        hz = J['Head'][2]; near = np.abs(S[:, 1] - J['Head'][1]) < 0.2 * L
        for sd, sg in (('l', 1), ('r', -1)):
            E = S[near & (S[:, 2] > hz + 0.1 * H) & (S[:, 0] * sg > 0.005 * H)]
            if len(E) < 50: log('sway: no %s ear found' % sd); continue
            lo_ = E[E[:, 2] < np.percentile(E[:, 2], 10)].mean(0); hi_ = E[E[:, 2] > np.percentile(E[:, 2], 95)].mean(0)
            ep = np.array([lo_, (lo_ + hi_) / 2, hi_]); Pv = P
            me = ((Pv[:, 2] > lo_[2] - 0.01 * H) & (np.abs(Pv[:, 1] - J['Head'][1]) < 0.2 * L) & (Pv[:, 0] * sg > 0.005 * H)).astype(float)
            chains.append({'name': 'sway_ear_' + sd, 'kind': 'ear', 'parent': 'Head', 'pts': ep, 'mask': me})
            log('sway: %s ear chain, 2 bones %.2f -> %.2f (x height), %d vertices' % (sd, lo_[2] / H, hi_[2] / H, int(me.sum())))
    if info['tail']:   # heat weights tend to leave a bushy tail on the pelvis/thighs: weight it along its joints, legs left out
        tp = np.array([J['tail_01'], J['tail_02'], J['tail_03'], J['tail_end']]); sv, dv = secondary._along(P, tp)
        # low vertices go to the tail only when they are nearer the tail than either hind leg (the old 'behind the hind toes' test
        # also took the back of the hocks, so every tail swing dragged a sheet of leg skin along the ground)
        dt_ = np.min([secondary._seg_dist(P, tp[i], tp[i + 1]) for i in range(3)], 0)
        dl_ = np.min([secondary._seg_dist(P, np.array(J[a_]), np.array(J[b_])) for s_ in 'lr' for a_, b_ in (('thigh_' + s_, 'calf_' + s_), ('calf_' + s_, 'foot_' + s_), ('foot_' + s_, 'ball_' + s_), ('ball_' + s_, 'ball_' + s_ + '_end'))], 0)
        clear = (P[:, 2] > info['belly'] * H) | (dt_ < 0.7 * dl_)
        mt = secondary._smooth((P[:, 1] - (J['tail_01'][1] - 0.01 * L)) / (0.04 * L)) * clear
        hat = secondary._hats(sv, 3); cols = [deform.index(b) for b in ('pelvis', 'tail_01', 'tail_02', 'tail_03')]
        Wt = np.zeros_like(W); Wt[:, cols] = hat; W = W * (1 - mt[:, None]) + Wt * mt[:, None]
        tw = sum(W[:, deform.index(t)] for t in ('tail_01', 'tail_02', 'tail_03'))
        chains.append({'name': 'sway_tail', 'kind': 'tail', 'parent': 'pelvis', 'pts': np.array([J['tail_01'], J['tail_02'], J['tail_03'], J['tail_end']]), 'mask': np.clip(tw * 1.2, 0, 1)})
        log('sway: tail chain, 3 bones, %d vertices' % int((tw > 0.05).sum()))
    secondary.add_bones(arm, chains, bpy)
    if info.get('cloth_split'): info['cloth_leg'] = leg_mask(ob, J, H)[0]
    W2, names2 = secondary.weights(P, J, info, H, chains, list(deform), W)
    idx = np.argsort(-W2, 1)[:, :4]; keep = np.zeros_like(W2, bool); np.put_along_axis(keep, idx, True, 1); W2 = np.where(keep, W2, 0); W2[W2 < 0.01] = 0
    W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear(); G = [ob.vertex_groups.new(name=n) for n in names2]
    for j, g in enumerate(G):
        for v in np.nonzero(W2[:, j])[0]: g.add([int(v)], float(W2[v, j]), 'REPLACE')
    secondary.anchors(P, W, list(deform), chains); return chains


def rig_quad(ob, H, args):
    global TAIL_STRAIGHTEN, NO_MANE
    TAIL_STRAIGHTEN = getattr(args, 'tail_straighten', False); NO_MANE = getattr(args, 'no_mane', False)
    if not getattr(args, 'no_straighten', False): straighten_quad(ob, H)
    V = surface_points(ob, 120000); J, info = quad_joints(V); L = np.ptp(V[:, 1])   # same density as the straighten pass (the slice/cluster tests depend on it)
    if getattr(args, 'motion', '') in ('turtle', 'toad'): info['tail'] = False   # turtle: a stub under the shell rim (a chain would bend the shell); toad/frog: no tail (the trace grabs a hind leg)
    elif not info['tail']:   # a thick tail curled low to one side escapes the slice test: trace it over the low surface instead
        tp = trace_tail(ob, H, J, info)
        if tp is not None and np.linalg.norm(np.diff(tp, axis=0), axis=1).sum() > 0.25 * H:
            q = secondary._resample(tp, 3); J['tail_01'], J['tail_02'], J['tail_03'], J['tail_end'] = q[0], q[1], q[2], q[3]; info['tail'] = True
            log('tail traced over the low surface: %.2f x height long' % (np.linalg.norm(np.diff(tp, axis=0), axis=1).sum() / H))
    # --joints file.json (dragon and other bodies the landmark search cannot read): hand-placed joints in metres after --height
    # scaling (front = -Y, up = +Z). "J": {bone: [x, y, z]} replaces detected joints (a *_l entry is mirrored to *_r);
    # "tail": [[x, y, z] x N] = a tail chain of N-1 bones along a curve; "wing": [[x, y, z] x 5] = the LEFT (+x) wing: root, mid arm,
    # wrist, mid finger, tip (4 bones wing_0k_l, mirrored); "wing_mask": a numpy expression in ax (= |x|), y, z that is true on wing
    # surface; "death": "drop" = sinks straight down instead of rolling onto a flank (wide wings would go through the ground).
    DR = json.load(open(args.joints)) if getattr(args, 'joints', None) else {}
    for k, v in DR.get('J', {}).items():
        J[k] = np.array(v, float)
        if k.endswith('_l') and k[:-2] + '_r' not in DR['J']: J[k[:-2] + '_r'] = np.array(v, float) * [-1, 1, 1]
    TAILB = ['tail_01', 'tail_02', 'tail_03']
    if DR.get('tail'):
        tp = np.array(DR['tail'], float); TAILB = ['tail_%02d' % (i + 1) for i in range(len(tp) - 1)]; info['tail'] = True
        for i, n in enumerate(TAILB): J[n] = tp[i]
        J['tail_end'] = tp[-1]
    WINGB = []
    if DR.get('wing'):
        wp = np.array(DR['wing'], float)
        for sd, sg in (('l', 1), ('r', -1)):
            for i in range(4): J['wing_%02d_%s' % (i + 1, sd)] = wp[i] * [sg, 1, 1]
            J['wing_end_' + sd] = wp[4] * [sg, 1, 1]; WINGB.append(['wing_%02d_%s' % (i + 1, sd) for i in range(4)])
    bones = [('root', None), ('pelvis', 'root'), ('spine_01', 'pelvis'), ('spine_02', 'spine_01'), ('spine_03', 'spine_02'), ('neck_01', 'spine_03'), ('Head', 'neck_01')]
    tails = {'root': [0, 0.1 * H, 0], 'pelvis': J['spine_01'], 'spine_01': J['spine_02'], 'spine_02': J['spine_03'], 'spine_03': J['neck_01'], 'neck_01': J['Head'], 'Head': J['snout']}
    for leg, (a, b, c, d) in QUAD_LEGS.items():
        bones += [(a, 'spine_03' if leg[0] == 'f' else 'pelvis'), (b, a), (c, b), (d, c)]; tails.update({a: J[b], b: J[c], c: J[d], d: J[d + '_end']})
    if info['tail']:
        bones += [(n, TAILB[i - 1] if i else 'pelvis') for i, n in enumerate(TAILB)]; tails.update({n: J[TAILB[i + 1]] if i + 1 < len(TAILB) else J['tail_end'] for i, n in enumerate(TAILB)})
    for wb in WINGB:
        bones += [(n, wb[i - 1] if i else 'spine_03') for i, n in enumerate(wb)]; tails.update({n: J[wb[i + 1]] if i < 3 else J['wing_end_' + n[-1]] for i, n in enumerate(wb)})
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b != 'root']

    RH = getattr(args, 'rigid_head', 0); SHELL = getattr(args, 'motion', '') == 'turtle'
    SPRAWL = float(DR.get('sprawl', 0))   # --joints "sprawl": r (m): legs held out to the side (lizard): elbows/knees bend outward, leg skin by distance r from the leg bones

    def allow(P, names):   # legs only below the body; left legs not on the right side; tail only behind the hips
        A = np.ones((len(P), len(names))); z = P[:, 2]; bz = info['belly'] * H
        if WINGB:   # wing skin belongs to the wing bones (and, close to the root, to the chest); nothing else may pull at the membrane
            wm = eval(DR['wing_mask'], {'np': np}, {'ax': np.abs(P[:, 0]), 'y': P[:, 1], 'z': P[:, 2]})
            near = np.minimum(np.linalg.norm(P - J['wing_01_l'], axis=1), np.linalg.norm(P - J['wing_01_r'], axis=1)) < 0.09 * H
            for j, n in enumerate(names):
                if n.startswith('wing'): A[~wm & ~near, j] = 0
                elif n == 'spine_03': A[wm & ~near, j] = 0
                else: A[wm, j] = 0
        for j, n in enumerate(names):
            if SPRAWL: pass   # sprawled legs (lizard) leave the flank at body height: no height rule, the distance rule below keeps them off the trunk
            elif n in ('upperarm_l', 'upperarm_r', 'thigh_l', 'thigh_r'): A[z > (bz + 0.03 * H if SHELL else bz + 0.5 * (J['spine_02'][2] - bz) + 0.05 * H), j] = 0   # shell: the rim stays on the body
            elif any(n in v for v in QUAD_LEGS.values()): A[z > bz + 0.04 * H, j] = 0
            if SPRAWL and any(n in v for v in QUAD_LEGS.values()):   # a leg bone takes only skin within SPRAWL (m) of its own leg's bone line
                lg = next(v for v in QUAD_LEGS.values() if n in v); dl = np.min([seg_dist(P, J[x_], J[y_]) for x_, y_ in zip(lg, lg[1:] + (lg[-1] + '_end',))], 0)
                A[dl > SPRAWL, j] = 0
            if SHELL and any(n in v for v in QUAD_LEGS.values()):   # shell: a leg bone only takes the flipper/leg skin close around it, never the shell rim
                lg = next(v for v in QUAD_LEGS.values() if n in v); dl = np.min([seg_dist(P, J[x_], J[y_]) for x_, y_ in zip(lg, lg[1:] + (lg[-1] + '_end',))], 0)
                A[dl > 0.11 * H, j] = 0
            if n.endswith('_l'): A[P[:, 0] < -0.005 * H, j] = 0
            if n.endswith('_r'): A[P[:, 0] > 0.005 * H, j] = 0
            if n.startswith('tail'): A[P[:, 1] < J['pelvis'][1], j] = 0
            if RH and n != 'Head': A[np.linalg.norm(P - J['Head'], axis=1) < RH * H, j] = 0   # horns ride rigidly on the head
        return A
    skin(ob, arm, deform, H, args.weights, allow, need=[b for v in QUAD_LEGS.values() for b in v[:2]])   # every upper/lower leg bone must move skin
    chains = quad_sway(ob, arm, V, J, info, H, deform, getattr(args, 'ears', False)) if args.sway != 'none' else []
    fk = FK(arm); rest = fk.rest; Vh = lambda n: rest[n].translation.copy()
    paws0 = {leg: Vh(QUAD_LEGS[leg][2]) for leg in QUAD_LEGS}   # ankle/wrist rest positions = IK targets
    X = 'X'; leglen = np.mean([(Vh(QUAD_LEGS[l][0]) - paws0[l]).length for l in QUAD_LEGS])
    has_tail = info['tail']

    def pose(spine=0.0, spine_yaw=0.0, roll=0.0, head_p=0.0, head_y=0.0, neck_p=0.0, tail_y=0.0, tail_p=0.0, body_t=Vector(), body_pitch=0.0, pivot='hips',
             feet=None, fk_legs=None, root_r=None, root_t=None, retract=0.0, paw=None):
        """retract: neck + head slide back along the body by this much (m; < 0 = stretch out), for a turtle pulling its head into the shell.
        body_pitch rotates the whole torso about the hips (+ = nose up). feet: {leg: world ankle target} for IK legs."""
        loc = {}; PX = lambda v: rot(X, -v)   # + = nose/tail up (the model faces -Y)
        if MO['shell']: spine = spine_yaw = 0.0   # rigid shell: the torso does not bend
        pv = Vh('pelvis') if pivot == 'hips' else Vh('spine_03')
        Rb = PX(body_pitch) @ rot('Y', roll); loc['pelvis'] = Rb
        loc['spine_01'] = PX(spine * 0.3) @ rot('Z', spine_yaw * 0.3); loc['spine_02'] = PX(spine * 0.3) @ rot('Z', spine_yaw * 0.3); loc['spine_03'] = PX(spine * 0.4) @ rot('Z', spine_yaw * 0.4)
        loc['neck_01'] = PX(neck_p) @ rot('Z', head_y * 0.4); loc['Head'] = PX(head_p) @ rot('Z', head_y * 0.6)
        if has_tail:
            tk = 3.0 / len(TAILB)   # a longer chain shares the same total bend
            for i, t in enumerate(TAILB): loc[t] = rot('Z', tk * tail_y * (0.6 + 0.3 * i * tk)) @ PX(tk * tail_p * (0.6 + 0.2 * i * tk))
        for wb in WINGB:   # WG: flap (+ = tips up), fold (+ = outer wing swings down and in), sweep (+ = back)
            sg = 1 if wb[0].endswith('_l') else -1
            loc[wb[0]] = rot('Z', sg * WG['sweep']) @ rot('Y', -sg * WG['flap'] * 0.7); loc[wb[1]] = rot('Y', -sg * WG['flap'] * 0.3)
            loc[wb[2]] = rot('Y', sg * WG['fold'] * 0.6); loc[wb[3]] = rot('Y', sg * WG['fold'] * 0.4)
        # translate so that a pitch about the pelvis head turns around the chosen pivot
        shift = (pv - Vh('pelvis')) - Rb @ (pv - Vh('pelvis'))
        rt = (root_t or Vector()) ; ptrans = body_t + shift
        world = {}
        for leg, (a, b, c, d) in QUAD_LEGS.items():
            if fk_legs and leg in fk_legs:
                for bn, r in zip((a, b, c, d), fk_legs[leg]): loc[bn] = r
        if retract:
            for n in ('neck_01', 'Head'): rest[n].translation = rest[n].translation + Vector((0, retract, 0))
        try: Wd, Pd = run_with_pelvis(loc, rt, root_r, ptrans)
        finally:
            if retract:
                for n in ('neck_01', 'Head'): rest[n].translation = rest[n].translation - Vector((0, retract, 0))
        if feet:
            for leg, tgt in feet.items():
                a, b, c, d = QUAD_LEGS[leg]; hip = Pd[a]; bend = (Vh(b) - (Vh(a) + Vh(c)) / 2)
                if not SPRAWL: bend.x = 0
                if bend.length < 0.01 * H: bend = Vector((0, -1 if leg[0] == 'h' else 1, 0))
                hx = Vector((1, 0, 0)); hx = hx if hx.cross(Vh(c) - Vh(a)).dot(bend) >= 0 else -hx   # hinge axis, signed so the rest knee side is kept
                if SPRAWL: hx = (Vh(c) - Vh(a)).cross(bend).normalized()   # the elbow/knee stays out to the side: the hinge is the normal of the rest leg plane
                R0 = root_r or Matrix.Identity(3); bend = R0 @ bend   # a rolled/tipped body (death) carries the knee plane and the leg twist with it
                K, A = ik2(hip, Vh(a), Vh(b), Vh(c), tgt, bend.normalized(), R0 @ hx)
                world[a] = swing(R0 @ (Vh(b) - Vh(a)), K - hip) @ R0; world[b] = swing(R0 @ (Vh(c) - Vh(b)), A - K) @ R0
                world[c] = (root_r or Matrix.Identity(3)) @ loc.get(c, Matrix.Identity(3))
                if paw and leg in paw: world[c] = (root_r or Matrix.Identity(3)) @ PX(paw[leg])   # paw/hoof pitch in world (+ = tip swings forward)
            if retract:
                for n in ('neck_01', 'Head'): rest[n].translation = rest[n].translation + Vector((0, retract, 0))
            try: Wd, Pd = run_with_pelvis(loc, rt, root_r, ptrans, world)
            finally:
                if retract:
                    for n in ('neck_01', 'Head'): rest[n].translation = rest[n].translation - Vector((0, retract, 0))
        return fk.out(Wd, Pd)

    def run_with_pelvis(loc, rt, root_r, ptrans, world=None):
        # FK where the pelvis head (and so the whole body above the root: spine, neck, head, legs, tail) is offset by ptrans (world).
        # (This used to shift only the pelvis' rest head, which left its children in place: a lunge or bob moved the hips alone.)
        return fk.run(loc, world, root_t=rt, root_r=root_r, off={'pelvis': ptrans})

    WG = {'flap': 0.0, 'fold': 0.0, 'sweep': 0.0}
    clips = {}
    stride = 1.08 * leglen; lift = 0.42 * leglen   # readable at sprite size: legs swing ~30 deg each way, the paw tucks up under the body
    wdrop = 0.07 * leglen   # the body rides a little lower while walking so the stance legs still reach the ground at the stride ends

    def feet_at(off):
        return {leg: paws0[leg] + off.get(leg, Vector()) for leg in QUAD_LEGS}

    # idle: breathing, a slow look around, tail sway (2 s loop)
    # motion style (--motion): light = young animal (smaller bobs, head and tail carried higher), fierce = hunting/starving
    # (head and neck held low, a deeper crouch and a longer, harder lunge)
    # small = rodent/hare/otter (sniff bursts, head twitches); heavy = ram (head bob + chewing, headbutt); graze = sheep (head down to
    # the grass and back, small headbutt)
    base = dict(nk=0.0, hd=0.0, tl=0.0, bob=1.0, lunge=1.0, crouch=1.0, sniff=0, chew=0, graze=0, butt=0, rear=0, stamp=0, shell=0, breath=0, wig=0)
    MO = dict(base, **{'normal': {}, 'light': dict(nk=0.06, hd=0.04, tl=0.2, bob=0.65, lunge=0.9, crouch=0.8),
                       'fierce': dict(nk=-0.3, hd=0.12, tl=-0.15, lunge=1.45, crouch=1.4),
                       'small': dict(nk=0.03, hd=0.02, tl=0.1, bob=0.7, lunge=1.1, sniff=1),
                       'heavy': dict(nk=-0.05, bob=1.4, lunge=1.2, crouch=1.2, chew=1, butt=1),
                       'graze': dict(nk=0.03, hd=0.02, bob=0.8, lunge=0.8, crouch=0.8, graze=1, butt=0.6),
                       'rear': dict(bob=1.1, lunge=0.6, butt=1, rear=1, stamp=1),   # goat: alert, hoof stamp, rears up and slams down
                       'lizard': dict(nk=0.05, hd=0.05, bob=0.6, lunge=1.2, crouch=0.6, wig=1),   # lizard: S-wave spine wiggle walk + tail counter-sway, head bobs
                       'toad': dict(nk=0.05, hd=0.05, bob=1.0, lunge=1.3, crouch=0.6, breath=1),   # toad/frog: throat + body breathing pulse, hops (--gait hop), lunge snap
                       'turtle': dict(nk=-0.05, bob=0.5, lunge=0.35, crouch=0.4, shell=1),   # rigid shell, neck snaps out, head pulls in when hit
                       'bison': dict(nk=-0.2, hd=0.05, bob=1.5, lunge=1.1, crouch=1.3, butt=1, chew=0.5, stamp=1)}[getattr(args, 'motion', 'normal')])
    GAIT = getattr(args, 'gait', 'trot')
    tw = lambda u, c, w=0.05: math.exp(-((u - c) / w) ** 2)

    def idle(i):
        u = i / 60; w = 2 * math.pi * u
        sn = MO['sniff'] * (0.05 * math.sin(2 * math.pi * 10 * u) * (tw(u, 0.25, 0.08) + tw(u, 0.7, 0.08)))   # sniff bursts
        hy = 0.12 * math.sin(w) + MO['sniff'] * (0.25 * tw(u, 0.45, 0.04) - 0.2 * tw(u, 0.88, 0.04))   # quick head turns
        g = MO['graze'] * (smooth(0.12, 0.3, u) - smooth(0.68, 0.86, u)); ch = MO['chew'] * 0.035 * math.sin(2 * math.pi * 6 * u) + g * 0.04 * math.sin(2 * math.pi * 5 * u)
        if MO['wig']:   # lizard: two quick push-up head bobs, slow look around, lazy tail sweep
            bb = 0.12 * (tw(u, 0.3, 0.035) + tw(u, 0.38, 0.035) + tw(u, 0.75, 0.035))
            return pose(spine_yaw=0.06 * math.sin(w), head_y=0.15 * math.sin(w + 1), head_p=MO['hd'] + bb, neck_p=MO['nk'] + 0.6 * bb, tail_y=0.3 * math.sin(w + 0.5), tail_p=MO['tl'],
                        body_t=Vector((0, 0, 0.04 * H * bb / 0.12)), feet=feet_at({}))
        return pose(spine=0.02 * math.sin(w * 2) - 0.1 * g, head_y=hy * (1 - g), head_p=MO['hd'] + 0.06 * math.sin(w * 2 + 1) + sn + ch - 0.35 * g + MO['chew'] * 0.05 * math.sin(2 * w),
                    neck_p=MO['nk'] + 0.04 * math.sin(w) - 0.85 * g, tail_y=0.25 * math.sin(w * 1 + 0.5), tail_p=MO['tl'],
                    body_t=Vector((0, 0, 0.006 * H * MO['bob'] * math.sin(w * 2) + 0.025 * H * MO['breath'] * max(0.0, math.sin(w * 3)))),
                    feet=feet_at({'fr': Vector((0, -0.03 * H * MO['stamp'] * (tw(u, 0.55, 0.05) + tw(u, 0.7, 0.05)), 0.07 * H * MO['stamp'] * (tw(u, 0.55, 0.04) + tw(u, 0.7, 0.04))))}))
    clips['idle'] = (60, idle)
    # walk: diagonal (trot-like) gait, one loop; stance feet slide back at constant speed on the ground, swing feet arc forward
    PH = {'fl': 0.0, 'hr': 0.0, 'fr': 0.5, 'hl': 0.5}; duty = 0.6

    if GAIT == 'bound': PH = {'fl': 0.0, 'fr': 0.08, 'hl': 0.5, 'hr': 0.58}; duty = 0.45   # otter: pairs together, the spine flexes
    if GAIT == 'hop': PH = {'fl': 0.0, 'fr': 0.0, 'hl': 0.3, 'hr': 0.3}; duty = 0.45   # hare: hind feet land past the front feet

    def walk(i):
        u = i / 32; off = {}; paw = {}
        for leg, ph in PH.items():
            p = (u + ph) % 1.0; fr_ = leg[0] == 'f'
            if p < duty:   # stance: planted, slides back at constant speed; the heel/wrist peels off the ground at the end (push-off)
                q = p / duty; off[leg] = Vector((0, -stride / 2 + stride * q, 0)); po = smooth(0.7, 1.0, q)
                paw[leg] = -0.55 * po if fr_ else -0.35 * po
            else:   # swing: lift fast (paw folds up under the wrist / hock), reach forward, set down heel first
                q = (p - duty) / (1 - duty); h = math.sin(math.pi * min(1.0, q / 0.92) ** 0.7)
                off[leg] = Vector((0, stride / 2 - stride * smooth(0.05, 0.95, q), lift * h))
                fold = math.sin(math.pi * min(1.0, q / 0.75)) if q < 0.75 else 0.0; reach = tw(q, 0.85, 0.12)
                paw[leg] = (-1.25 * args.paw_fold * fold + 0.25 * reach) if fr_ else (-0.6 * fold + 0.35 * reach)   # --paw-fold: a heavy-pawed cat folds less
        w = 2 * math.pi * u
        if GAIT in ('bound', 'hop'):   # spine undulation + a leap between the front and hind landings
            fl = 0.15 if GAIT == 'bound' else 0.1; up = max(0.0, math.sin(w + 0.6)) * (0.03 if GAIT == 'bound' else 0.07) * H
            return pose(spine=fl * math.sin(w), body_pitch=0.06 * math.sin(w + 0.8), head_p=MO['hd'] * 0.6 - 0.6 * fl * math.sin(w), neck_p=MO['nk'] * 0.6,
                        tail_p=MO['tl'] - 0.25 * math.sin(w), tail_y=0.1 * math.sin(w), body_t=Vector((0, 0, up)), feet=feet_at(off), paw=paw)
        if MO['wig']:   # lizard: the spine bends side to side with the diagonal pairs, the head stays on line, the tail swings the other way
            return pose(spine_yaw=0.35 * math.sin(w), roll=0.02 * math.sin(w), head_y=-0.25 * math.sin(w), head_p=MO['hd'] * 0.6, neck_p=MO['nk'] * 0.6, tail_y=-0.45 * math.sin(w + 0.6), tail_p=MO['tl'],
                        body_t=Vector((0, 0, 0.006 * H * math.cos(4 * math.pi * u))), feet=feet_at(off), paw=paw)
        bob = math.cos(4 * math.pi * u)   # lowest at mid-stance of each diagonal pair
        return pose(spine_yaw=0.08 * math.sin(w), roll=0.05 * math.sin(w), spine=0.03 * bob, body_pitch=0.025 * math.sin(w + 1.2),
                    head_p=MO['hd'] * 0.6 - 0.06 * bob, neck_p=MO['nk'] * 0.6 + 0.05 * bob, head_y=-0.06 * math.sin(w),
                    tail_y=0.35 * math.sin(w - 0.8), tail_p=MO['tl'] + 0.08 * bob,
                    body_t=Vector((0, 0.015 * L * math.sin(2 * w), 0.022 * H * MO['bob'] * bob - wdrop)), feet=feet_at(off), paw=paw)
    clips['walk'] = (32, walk)

    # run (chasing): rotary gallop, one stride per loop. Hind pair then front pair land, each pair a little apart; short stance
    # (duty 0.3), long reach, a flight phase with the legs gathered under the body; the spine flexes (gathered) and extends
    # (stretched) with the pairs, head low and forward, tail streaming. Sheet 5 of the monster sheets; the game plays it when a
    # monster moves faster than a walk. Hop/bound animals use their own gait at a longer stride; shell/toad/lizard have none.
    RPH = {'hl': 0.0, 'hr': 0.1, 'fl': 0.42, 'fr': 0.52}; rduty = 0.3; rstride = 1.4 * leglen; rlift = 0.5 * leglen
    if GAIT == 'hop': RPH = {'fl': 0.0, 'fr': 0.04, 'hl': 0.42, 'hr': 0.46}; rduty = 0.3
    if GAIT == 'bound': RPH = {'fl': 0.0, 'fr': 0.06, 'hl': 0.48, 'hr': 0.54}; rduty = 0.32

    def run(i):
        u = i / 24; off = {}; paw = {}
        for leg, ph in RPH.items():
            p = (u - ph) % 1.0; fr_ = leg[0] == 'f'
            if p < rduty: q = p / rduty; off[leg] = Vector((0, -rstride / 2 + rstride * q, 0)); paw[leg] = (-0.7 if fr_ else -0.5) * smooth(0.55, 1.0, q)
            else:
                q = (p - rduty) / (1 - rduty); h = math.sin(math.pi * min(1.0, q / 0.9) ** 0.65)
                off[leg] = Vector((0, rstride / 2 - rstride * smooth(0.0, 0.92, q), rlift * h))
                fold = math.sin(math.pi * min(1.0, q / 0.7)) if q < 0.7 else 0.0; reach = tw(q, 0.86, 0.1)
                paw[leg] = (-1.4 * args.paw_fold * fold + 0.35 * reach) if fr_ else (-0.8 * fold + 0.45 * reach)
        w = 2 * math.pi * u
        # spine: gathered (flexed, back up) while the hind legs reach under, stretched while the front legs reach out
        flex = math.sin(w - 0.6); fly = max(0.0, math.sin(w + 2.3)) ** 1.5
        return pose(spine=0.12 * flex, body_pitch=0.07 * math.sin(w + 0.4), roll=0.03 * math.sin(w),
                    neck_p=MO['nk'] * 0.6 - 0.18 - 0.08 * flex, head_p=MO['hd'] * 0.5 + 0.05 - 0.06 * math.sin(w + 1.0), head_y=0.0,
                    tail_p=MO['tl'] + 0.15 - 0.15 * flex, tail_y=0.08 * math.sin(w),
                    body_t=Vector((0, 0.03 * L * math.sin(w + 0.8), 0.05 * H * fly - 0.025 * H - 0.09 * leglen)), feet=feet_at(off), paw=paw)
    if getattr(args, 'run', False) and not (MO['shell'] or MO['breath'] or MO['wig']): clips['run'] = (24, run)   # opt-in (--run): the game's monsters walk, they never gallop

    # atk: crouch back, lunge forward with the head snapping into a bite, recover (0.9 s)
    def atk_rear(i):   # rears up on the hind legs (horns high), then slams down head-first into a horn butt (lands on sampled frame 6 of 12)
        u = i / 27; up = smooth(0.0, 0.38, u) * (1 - smooth(0.4, 0.52, u)); sl = smooth(0.4, 0.52, u) * (1 - smooth(0.7, 1.0, u))
        fl = {}; Rb = rot(X, -0.5 * up); hip = Vh('pelvis')
        for leg in ('fl', 'fr'):
            t = hip + Rb @ (paws0[leg] - hip); t.z = max(t.z, paws0[leg].z); fl[leg] = t - paws0[leg] + Vector((0, -0.08 * L * sl, 0))
        return pose(body_pitch=0.5 * up - 0.1 * sl, neck_p=0.2 * up - 0.5 * sl, head_p=0.25 * up - 0.45 * sl, tail_p=0.2 * up,
                    body_t=Vector((0, 0.04 * L * up - 0.12 * L * sl, -0.03 * H * sl)), feet=feet_at(fl))

    def atk_shell(i):   # turtle: neck draws back, then snaps out low and forward into a bite (sampled frame 5 of 12), body rocks after it
        u = i / 27; back = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.44, u)); st = smooth(0.3, 0.44, u) * (1 - smooth(0.62, 1.0, u))
        bite = math.sin(math.pi * smooth(0.36, 0.56, u))
        return pose(body_t=Vector((0, 0.03 * L * back - 0.06 * L * st, -0.01 * H * st)), body_pitch=0.03 * back - 0.04 * st, neck_p=0.25 * back - 0.25 * st,
                    head_p=0.3 * back - 0.1 * st - 0.25 * bite, retract=0.07 * L * back - 0.09 * L * st, feet=feet_at({}))

    def atk(i):
        if MO['rear']: return atk_rear(i)
        if MO['shell']: return atk_shell(i)
        # anticipation: weight back onto the hind legs, head drops and pulls back, tail up -> spring: the front paws leave the ground
        # and land a stride ahead, the hind feet hop after them (no stretched legs) -> bite on sampled frame 5 of 12 (u ~ 0.42) with a
        # head shake -> steps back to the stance with lifted feet
        u = i / 27; a = smooth(0.0, 0.28, u) * (1 - smooth(0.3, 0.4, u)); sp = smooth(0.3, 0.42, u) * (1 - smooth(0.62, 0.95, u))
        LG, CR, b_ = MO['lunge'], MO['crouch'], MO['butt']; arc = lambda t0, t1: math.sin(math.pi * smooth(t0, t1, u))
        land = tw(u, 0.5, 0.045) + 0.35 * tw(u, 0.56, 0.035)   # the weight lands on the front legs: the chest compresses, then rebounds
        bt = Vector((0, 0.08 * L * a * CR - 0.2 * L * sp * LG, -0.07 * H * a * CR + 0.04 * H * arc(0.3, 0.46) * LG - 0.04 * H * land * LG))
        ff = Vector((0, -0.24 * L * sp * LG, 0.2 * H * LG * arc(0.3, 0.46) + 0.07 * H * arc(0.64, 0.9)))
        fh = Vector((0, -0.19 * L * sp * LG, 0.08 * H * arc(0.34, 0.48) + 0.06 * H * arc(0.7, 0.95)))
        fl = {'fl': ff, 'fr': ff + Vector((0, 0.03 * L * sp, 0)), 'hl': fh, 'hr': fh + Vector((0, 0.02 * L * sp, 0))}
        paw = {k_: -0.9 * arc(0.3, 0.46) for k_ in ('fl', 'fr')}
        bite = tw(u, 0.44, 0.05); shake = math.sin(2 * math.pi * 3.5 * (u - 0.44)) * smooth(0.44, 0.48, u) * (1 - smooth(0.58, 0.68, u))
        nk0 = MO['nk'] * (1 - sp)
        return pose(body_t=bt, body_pitch=0.08 * a * CR - 0.1 * sp - 0.05 * land, spine=0.08 * a - 0.06 * sp,
                    neck_p=nk0 - 0.15 * a - 0.3 * sp - 0.35 * b_ * sp,
                    head_p=(0.3 * a - 0.45 * bite * LG) * (1 - b_) + b_ * (-0.2 * a - 0.5 * sp),
                    head_y=0.22 * shake * (1 - b_), roll=0.06 * shake,
                    tail_p=0.35 * a - 0.1 * sp, tail_y=0.25 * math.sin(2 * math.pi * 2 * u) * sp, feet=feet_at(fl), paw=paw)
    clips['atk'] = (27, atk)

    # skill: rear up on the hind legs and howl (1.5 s)
    def skill(i):
        u = i / 45; up = smooth(0.0, 0.3, u) * (1 - smooth(0.75, 1.0, u)); howl = smooth(0.25, 0.4, u) * (1 - smooth(0.7, 0.85, u))
        fl = {}
        Rb = rot(X, -0.55 * up); hip = Vh('pelvis')
        for leg in ('fl', 'fr'):
            t = hip + Rb @ (paws0[leg] - hip); t.z = max(t.z, paws0[leg].z); fl[leg] = t - paws0[leg] + Vector((0, 0.05 * L * up * math.sin(6 * math.pi * u), 0))
        return pose(body_pitch=0.55 * up * DR.get('rear', 1.0), neck_p=0.3 * howl, head_p=0.55 * howl, tail_p=-0.3 * up, body_t=Vector((0, 0.05 * L * up, 0)), feet=feet_at(fl))
    clips['skill'] = (45, skill)

    # hit: recoil back, head jerks up, a sideways flinch (0.35 s)
    def hit(i):
        # impulse then a damped spring back (overshoots past the stance once, like a body absorbing a blow)
        u = i / 10; k = math.sin(0.5 * math.pi * smooth(0, 0.25, u)) if u < 0.25 else math.exp(-(u - 0.25) * 4.5) * math.cos((u - 0.25) * 6.0) * (1 - smooth(0.85, 1.0, u))
        if MO['shell']:   # head pulls back into the shell, the shell jolts
            return pose(body_t=Vector((0, 0.03 * L * k, 0.01 * H * k)), body_pitch=0.05 * k, head_p=0.25 * k, neck_p=0.15 * k, retract=0.13 * L * k, roll=0.04 * k, feet=feet_at({}))
        hop = Vector((0, 0.04 * L * max(k, 0.0), 0.07 * H * math.sin(math.pi * smooth(0.0, 0.55, u))))   # the front paws come off the ground
        dip = tw(u, 0.62, 0.07)   # ... and land again: the chest sinks onto them
        return pose(body_t=Vector((0, 0.11 * L * k, 0.02 * H * k - 0.025 * H * dip)), body_pitch=0.14 * k, head_p=0.45 * k, head_y=0.25 * k, neck_p=0.15 * k, roll=0.1 * k, spine=-0.1 * k,
                    tail_p=0.12 * k, tail_y=0.2 * k, feet=feet_at({'fl': hop, 'fr': hop}), paw={'fl': -0.6 * k, 'fr': -0.6 * k})
    clips['hit'] = (10, hit)

    # death: legs buckle, the body rolls onto its side and settles; head and tail go limp (1.6 s)
    half = float(np.percentile(np.abs(V[:, 0]), 98))

    def death_shell(i):   # turtle: flippers splay out limp, the shell drops onto the sand and tips a little, head and neck flop down
        u = i / 54; f = smooth(0.1, 0.6, u); j = math.sin(math.pi * smooth(0.0, 0.2, u))
        limp = {leg: (rot('Y', (-1 if leg[1] == 'l' else 1) * (0.7 if leg[0] == 'f' else 0.2) * f) @ rot(X, (-0.25 if leg[0] == 'f' else 0.5) * f), rot(X, 0.3 * f), rot(X, 0.2 * f), Matrix.Identity(3)) for leg in QUAD_LEGS}
        return pose(body_t=Vector((0, 0, 0.02 * H * j - 0.75 * belly_h * f)), roll=0.1 * f, body_pitch=-0.05 * f, neck_p=0.2 * j - 0.45 * f, head_p=0.3 * j - 0.4 * f, head_y=0.35 * f,
                    retract=-0.03 * L * f, fk_legs=limp)

    def death(i):
        if MO['shell']: return death_shell(i)
        u = i / 54; f = smooth(0.15, 0.7, u); sag = smooth(0.0, 0.3, u)
        if MO['breath']:   # toad/frog: a short hop up, flips over onto its back, legs splayed up limp (hold)
            Rr = rot('Y', -math.radians(172) * f); pivot = Vector((-0.55 * half, 0, 0.45 * H)); jump = 0.25 * H * math.sin(math.pi * smooth(0.1, 0.6, u))
            rt = pivot - Rr @ pivot + Vector((0, 0, jump - 0.08 * H * f))
            limp = {leg: (rot(X, (0.3 if leg[0] == 'f' else -0.15) * f), rot(X, (-0.3 if leg[0] == 'f' else 0.15) * f), rot(X, 0.2 * f), Matrix.Identity(3)) for leg in QUAD_LEGS}
            return pose(root_r=Rr, root_t=rt, head_p=-0.3 * f, neck_p=-0.2 * f, spine=-0.05 * f, fk_legs=limp)
        return death_fall(i)

    def death_fall(i):
        # physically staged collapse (1.8 s, 54 frames; the sheet samples 12):
        #   blow    0.00-0.08  the killing hit throws the head up and the weight back, front paws come off the ground
        #   buckle  0.08-0.30  the front legs give first (chest drops, nose down), the body wobbles toward the falling side
        #   fall    0.28-0.54  the hind legs go; the body tips onto its -X flank under gravity: roll and drop accelerate (~ t^2)
        #   impact  0.54       the flank hits the ground: a small damped bounce; head and tail are a beat late (they whip down
        #                      after the body) and bounce once themselves
        #   settle  0.70-1.00  a last breath (ribcage heave), one hind-leg twitch, everything sags still (held)
        # Legs stay IK'd the whole way: planted paws while standing, then carried by the falling body (folded, limp) but never
        # through the ground; the legs on the upper side droop toward the ground under their own weight.
        u = i / 54; legh = leglen
        blow = math.sin(math.pi * smooth(0.0, 0.12, u)) * (1 - smooth(0.08, 0.18, u))
        bk = smooth(0.08, 0.3, u)   # front legs buckle
        s_ = min(1.0, max(0.0, (u - 0.28) / 0.26)); fall = s_ * s_   # accelerating fall (gravity) up to the impact at u = 0.54
        imp = u - 0.54; bounce = math.exp(-imp * 22) * abs(math.sin(imp * 30)) if imp > 0 else 0.0   # damped rebound off the ground
        late = u - 0.59; whip = math.exp(-late * 18) * abs(math.sin(late * 28)) if late > 0 else 0.0   # head/tail land a beat later
        limp = smooth(0.34, 0.66, u)
        breath = 0.5 * (1 - math.cos(2 * math.pi * smooth(0.72, 0.9, u)))   # one last heave
        twitch = math.sin(math.pi * smooth(0.8, 0.88, u))
        wob = 0.07 * bk * (1 - fall) + 0.05 * math.sin(2 * math.pi * 1.5 * smooth(0.08, 0.3, u)) * (1 - fall)
        ang = -(wob + (math.radians(86) - wob) * fall) + math.radians(5) * bounce
        Rr = rot('Y', ang); pivot = Vector((-half, 0, 0))
        drop = 0.2 * legh * bk * (1 - fall)   # buckled legs: the body sinks before it tips; once it lies, the flank sets the height
        rt = pivot - Rr @ pivot + Vector((0, 0.05 * L * blow - 0.04 * L * bk, 0.04 * H * blow - drop + 0.03 * H * bounce))
        pitch = 0.1 * blow - 0.2 * bk * (1 - fall) + 0.05 * fall   # nose up from the blow, nose down as the front legs fold, level lying
        feet = {}; paw = {}
        for leg in QUAD_LEGS:
            fr_ = leg[0] == 'f'; up_side = leg[1] == 'l'   # rolling onto -X: the left legs end up on top
            stand = paws0[leg] + (Vector((0, 0.03 * L, 0.06 * H * blow)) if fr_ else Vector())
            # limp target in the body frame: folded (paw drawn toward the belly), front legs a little forward, hind legs back
            fold = Vector((0, (-0.1 if fr_ else 0.25) * legh, (0.55 if fr_ else 0.5) * legh))   # (shorter reach -> the knees bend)
            if up_side: fold += Vector((0, 0, -0.05 * legh))
            if leg == 'hl': fold += Vector((0, 0.22 * legh * twitch, 0.1 * legh * twitch))   # the last kick
            body = Rr @ (paws0[leg] + fold) + rt
            if up_side: body.z -= 0.3 * legh * limp   # gravity: the upper legs droop toward the ground
            w = smooth(0.24, 0.54, u) if fr_ else smooth(0.3, 0.56, u)   # front legs leave their planted spot first
            t = stand.lerp(body, w)
            if fr_: t = t + Vector((0, -0.08 * legh * bk * (1 - w), 0))   # buckling wrists slide a little forward
            t.z = max(t.z, paws0[leg].z * 0.8)   # never through the ground
            feet[leg] = t; paw[leg] = (-0.9 if fr_ else -0.6) * limp + (-0.5 * bk * (1 - limp) if fr_ else 0.0)
        hd = -0.55 * limp + 0.25 * blow + 0.12 * whip; nk = -0.25 * bk - 0.35 * limp + 0.1 * blow + 0.08 * whip
        return pose(root_r=Rr @ rot(X, -pitch), root_t=rt, head_p=hd + 0.04 * breath, neck_p=nk, head_y=0.15 * limp,
                    tail_p=0.25 * blow - 0.45 * limp + 0.1 * whip, tail_y=0.2 * limp, spine=-0.06 * limp + 0.035 * breath + 0.05 * blow,
                    feet=feet, paw=paw)
    belly_h = info['belly'] * H
    clips['death'] = (54, death)

    def death_drop(i):
        # a huge winged body does not roll over: the killing blow throws the head back, the front legs give and the chest comes down,
        # then the hindquarters; the neck falls forward after the body and the head hits the ground last, bounces once; wings sag.
        u = i / 54; blow = math.sin(math.pi * smooth(0.0, 0.14, u)) * (1 - smooth(0.1, 0.22, u))
        s_ = min(1.0, max(0.0, (u - 0.16) / 0.34)); fall = s_ * s_; imp = u - 0.5; bounce = math.exp(-imp * 20) * abs(math.sin(imp * 26)) if imp > 0 else 0.0
        s2 = min(1.0, max(0.0, (u - 0.3) / 0.36)); nfall = s2 * s2; late = u - 0.66; whip = math.exp(-late * 16) * abs(math.sin(late * 24)) if late > 0 else 0.0
        breath = 0.5 * (1 - math.cos(2 * math.pi * smooth(0.78, 0.94, u)))
        DD = DR.get('drop', {}); drop = DD.get('body', 0.7) * belly_h * fall
        feet = {}; paw = {}
        for leg in QUAD_LEGS:
            fr_ = leg[0] == 'f'; sx = 1 if leg[1] == 'l' else -1
            feet[leg] = paws0[leg] + Vector((sx * 0.12 * leglen * fall, (-0.25 if fr_ else 0.12) * leglen * fall, 0)); paw[leg] = (-0.5 if fr_ else -0.2) * fall
        return pose(body_pitch=0.14 * blow - DD.get('pitch', 0.5) * fall + 0.03 * bounce, body_t=Vector((0, -0.04 * L * fall, 0.05 * H * blow - drop + 0.03 * H * bounce)),
                    neck_p=0.25 * blow - DD.get('neck', 0.75) * nfall + 0.1 * whip, head_p=0.3 * blow - DD.get('head', 0.2) * nfall + 0.12 * whip + 0.03 * breath, head_y=0.25 * nfall,
                    spine=0.06 * blow - 0.12 * fall + 0.03 * breath, tail_p=0.2 * blow - DD.get('tail', 0.25) * fall, tail_y=0.1 * fall, roll=0.05 * fall, feet=feet, paw=paw)
    if DR.get('death') == 'drop': clips['death'] = (54, death_drop)

    def death_ash(i):
        # it does not fall: the killing blow staggers it, then it gathers itself, rears with its head to the sky and roars, and
        # stands like that, shaking less and less, sinking a little: the game burns the standing body away to ash over this pose
        u = i / 72; blow = math.sin(math.pi * smooth(0.0, 0.16, u)) * (1 - smooth(0.1, 0.2, u)); up = smooth(0.14, 0.46, u); sag = smooth(0.6, 1.0, u)
        tr = math.sin(2 * math.pi * 11 * u) * up * (1 - 0.8 * smooth(0.5, 1.0, u)); sway = math.sin(2 * math.pi * 1.5 * u) * up * (1 - sag)
        return pose(body_pitch=-0.08 * blow + 0.26 * up - 0.05 * sag, body_t=Vector((0.02 * H * blow, 0.03 * L * blow + 0.03 * L * up, -0.03 * H * blow + 0.02 * H * up - 0.02 * H * sag)),
                    spine=-0.05 * blow + 0.1 * up + 0.01 * tr, spine_yaw=0.1 * blow + 0.03 * sway, roll=0.05 * blow + 0.015 * sway,
                    neck_p=-0.25 * blow + 0.38 * up - 0.08 * sag + 0.015 * tr, head_p=-0.2 * blow + 0.55 * up - 0.1 * sag + 0.02 * tr, head_y=0.25 * blow + 0.06 * sway,
                    tail_p=-0.1 * blow + 0.3 * up - 0.12 * sag, tail_y=0.2 * blow + 0.12 * sway, feet=feet_at({}))
    if DR.get('death') == 'ash': clips['death'] = (72, death_ash)

    if DR.get('attacks'):   # dragon: three more attacks beside the lunging bite (atk) and the roar (skill)
        def claw(i):
            # right forepaw: the weight rolls onto the left side as the paw is drawn up and back beside the chest (0-0.3), then it rakes
            # forward, down and across the body (lands at u ~ 0.43), the chest dropping behind it; the paw stays dug in a moment, steps home
            u = i / 30; a = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.42, u)); st = smooth(0.3, 0.44, u) * (1 - smooth(0.62, 0.95, u))
            lift = 0.3 * H * a + 0.07 * H * math.sin(math.pi * smooth(0.3, 0.44, u)) + 0.09 * H * math.sin(math.pi * smooth(0.64, 0.95, u))
            land = tw(u, 0.45, 0.04)
            off = {'fr': Vector((0.02 * H * a + 0.15 * H * st, 0.1 * L * a - 0.2 * L * st, lift))}
            return pose(roll=0.07 * a - 0.05 * st, body_t=Vector((0.03 * H * a - 0.02 * H * st, 0.03 * L * a - 0.06 * L * st, 0.02 * H * a - 0.03 * H * st - 0.02 * H * land)),
                        spine_yaw=0.15 * a - 0.2 * st, body_pitch=0.07 * a - 0.07 * st - 0.03 * land, spine=0.05 * a - 0.05 * st,
                        neck_p=0.12 * a - 0.18 * st, head_p=0.1 * a - 0.12 * st, head_y=-0.22 * a + 0.28 * st,
                        tail_y=0.3 * a - 0.35 * st, tail_p=0.15 * a, feet=feet_at(off), paw={'fr': -0.85 * a + 0.3 * st})
        clips['claw'] = (30, claw)

        def tail(i):
            # tail sweep: coils against the turn, then the whole body whips round once on hopping feet, the tail trailing wide and
            # low behind the turn (the sweep passes the front at u ~ 0.5) and overshooting as the body stops
            u = i / 36; s_ = smooth(0.2, 0.8, u); coil = math.sin(math.pi * smooth(0.0, 0.26, u)) * (1 - s_)
            ang = -0.4 * coil + 2 * math.pi * s_; Rz = rot('Z', ang); spin = math.sin(math.pi * s_); over = math.exp(-(u - 0.8) * 9) * math.sin((u - 0.8) * 20) if u > 0.8 else 0.0
            feet = {}
            for k_, leg in enumerate(QUAD_LEGS):
                hop = abs(math.sin(math.pi * (4 * s_ + (0.5 if k_ in (1, 2) else 0.0)))) * spin
                p = Rz @ paws0[leg]; p.z = paws0[leg].z + 0.06 * H * hop; feet[leg] = p
            return pose(root_r=Rz, body_t=Vector((0, 0, -0.05 * H * spin - 0.02 * H * coil)), roll=0.1 * spin, spine_yaw=0.25 * coil - 0.3 * spin + 0.15 * over,
                        neck_p=-0.12 * spin, head_p=-0.08 * spin, head_y=0.3 * coil - 0.35 * spin, tail_y=0.5 * coil - 1.1 * spin + 0.5 * over, tail_p=0.12 * spin, feet=feet)
        clips['tail'] = (36, tail)

        def breath(i):
            # fire breath: rears back and fills its chest (0-0.3), throws the neck forward and low and holds the stream (0.4-0.85),
            # sweeping the head from side to side with a tremor in the neck, then lets the head rise again
            u = i / 48; inh = smooth(0.0, 0.28, u) * (1 - smooth(0.3, 0.4, u)); fire = smooth(0.32, 0.42, u) * (1 - smooth(0.84, 0.97, u))
            sw = math.sin(2 * math.pi * 1.25 * (u - 0.42)) * fire; tr = 0.02 * math.sin(2 * math.pi * 9 * u) * fire
            return pose(body_pitch=0.12 * inh - 0.1 * fire, body_t=Vector((0, 0.05 * L * inh - 0.07 * L * fire, 0.03 * H * inh - 0.06 * H * fire)),
                        spine=0.09 * inh - 0.06 * fire + 0.5 * tr, spine_yaw=0.08 * sw, neck_p=0.3 * inh - 0.5 * fire + tr, head_p=0.35 * inh - 0.22 * fire + tr,
                        head_y=0.32 * sw, roll=0.03 * sw, tail_p=0.2 * inh + 0.1 * fire, tail_y=-0.25 * sw, feet=feet_at({}))
        clips['breath'] = (48, breath)

    def wing_anim(nm, u):
        w = 2 * math.pi * u
        if nm == 'claw': a = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.42, u)); st = smooth(0.3, 0.44, u) * (1 - smooth(0.62, 0.95, u)); return dict(flap=0.2 * a - 0.1 * st, fold=0.15 * st, sweep=0.15 * st - 0.08 * a)
        if nm == 'tail': s_ = math.sin(math.pi * smooth(0.2, 0.8, u)); return dict(flap=-0.12 * s_, fold=0.4 * s_, sweep=0.3 * s_)
        if nm == 'breath':
            inh = smooth(0.0, 0.28, u) * (1 - smooth(0.3, 0.4, u)); fire = smooth(0.32, 0.42, u) * (1 - smooth(0.84, 0.97, u))
            return dict(flap=0.32 * inh + 0.12 * fire + 0.03 * math.sin(2 * math.pi * 6 * u) * fire, fold=-0.12 * inh + 0.1 * fire, sweep=-0.12 * inh + 0.18 * fire)
        if nm == 'idle': return dict(flap=0.05 * math.sin(w - 0.6), fold=0.04 * math.sin(w - 1.4), sweep=0.02 * math.sin(w))
        if nm in ('walk', 'run'): return dict(flap=0.07 * math.sin(2 * w + 0.5), fold=0.06 * math.sin(2 * w - 0.4), sweep=0.03 * math.sin(w))
        if nm == 'atk':   # wings gather as the body coils, snap up and open on the lunge, settle
            return dict(flap=-0.16 * tw(u, 0.2, 0.13) + 0.34 * tw(u, 0.45, 0.12) + 0.08 * tw(u, 0.75, 0.12), fold=0.3 * tw(u, 0.2, 0.13) - 0.12 * tw(u, 0.45, 0.12), sweep=0.2 * tw(u, 0.45, 0.14))
        if nm == 'skill': k = math.sin(math.pi * smooth(0.05, 0.95, u)); return dict(flap=0.4 * k + 0.05 * math.sin(6 * w) * k, fold=-0.15 * k, sweep=-0.1 * k)
        if nm == 'hit': k = math.sin(math.pi * u) ** 0.7; return dict(flap=-0.14 * k, fold=0.25 * k, sweep=0.12 * k)
        if nm == 'death' and DR.get('death') == 'ash':
            blow = math.sin(math.pi * smooth(0.0, 0.16, u)) * (1 - smooth(0.1, 0.2, u)); up = smooth(0.16, 0.5, u); sag = smooth(0.6, 1.0, u)
            return dict(flap=-0.15 * blow + 0.42 * up - 0.1 * sag + 0.025 * math.sin(2 * math.pi * 9 * u) * up * (1 - sag), fold=0.25 * blow - 0.2 * up + 0.06 * sag, sweep=0.12 * blow - 0.12 * up)
        if nm == 'death':
            blow = math.sin(math.pi * smooth(0.0, 0.14, u)); sag = smooth(0.2, 0.72, u) ** 2; late = u - 0.7; fl = math.exp(-late * 12) * math.sin(late * 20) if late > 0 else 0.0
            return dict(flap=0.25 * blow * (1 - sag) - DR.get('drop', {}).get('wing', 0.8) * sag + 0.05 * fl, fold=DR.get('drop', {}).get('fold', 0.5) * sag, sweep=0.25 * sag)
        return dict(flap=0.0, fold=0.0, sweep=0.0)
    if WINGB:
        def with_wings(nm, n, pf):
            def f(i): WG.update(wing_anim(nm, (i % n) / n if nm in ('idle', 'walk', 'run') else min(1.0, i / n))); return pf(i)
            return f
        clips = {nm: (n, with_wings(nm, n, pf)) for nm, (n, pf) in clips.items()}
    bones = order(arm)
    for nm in [c for c in ('idle', 'walk', 'run', 'atk', 'skill', 'hit', 'death', 'claw', 'tail', 'breath') if c in clips]:
        n, pf = clips[nm]
        if chains: pf = secondary.simulate(arm, chains, deform, n, pf, nm in ('idle', 'walk', 'run'), FPS, H, J, bones)
        bake(arm, nm, n, pf); info.setdefault('frames', {})[nm] = n
    if DR.get('sheets'): info['sheets'] = DR['sheets']
    return arm, info


# =====================================================================================================================
# 7b. crab: shell + 2 claws (arm, forearm, pincer, movable finger) + 8 two-segment legs + 2 eye stalks, rigid per part
# =====================================================================================================================
def leg_mask(ob, J, H):
    """--cloth-split: which vertices are the legs themselves (trousers, boots, knee guards, straps worn on the leg) as opposed to cloth hanging
    over them (coat tails, tabard, skirt panels). By connectivity, not distance: cut the mesh at hip-joint height; what runs from a foot up the
    leg is leg, small parts lying on it are leg, every other piece below the cut hangs from the belt = cloth."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    V = verts(ob); E = np.array([e.vertices[:] for e in ob.data.edges]); _, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); inv = inv.ravel()
    z = V[:, 2]; cut = J['thigh_l'][2]; ok = z < cut; e = E[ok[E[:, 0]] & ok[E[:, 1]]]; n = inv.max() + 1
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (inv[e[:, 0]], inv[e[:, 1]])), shape=(n, n)), directed=False); lab = lab[inv]
    leg = np.zeros(len(V), bool); ids = np.unique(lab[ok])
    for i in ids:
        k = (lab == i) & ok
        if z[k].min() < 0.06 * H and z[k].max() > 0.3 * H: leg |= k
    if leg.any():
        T = cKDTree(V[leg])
        for i in ids:
            k = (lab == i) & ok
            if not leg[k].any() and np.percentile(T.query(V[k])[0], 90) < 0.025 * H: leg |= k
    return leg, ok


def mesh_islands(ob):
    """connected parts (UV-seam duplicates merged by position): label per vertex"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    me = ob.data; E = np.array([e.vertices[:] for e in me.edges]); V = verts(ob)
    _, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); inv = inv.ravel()
    g = coo_matrix((np.ones(len(E)), (inv[E[:, 0]], inv[E[:, 1]])), shape=(inv.max() + 1,) * 2)
    _, lab = connected_components(g, directed=False); return lab[inv]


def rig_crab(ob, H, args):
    V = verts(ob); lab = mesh_islands(ob); x, y, z = V.T; ids = np.unique(lab); part = np.full(len(V), '', object)
    cnt = {i: (lab == i).sum() for i in ids}; body = max(ids, key=lambda i: cnt[i]); part[lab == body] = 'body'
    for i in ids:
        if i == body: continue
        k = lab == i; P = V[k]; sd = 'l' if P[:, 0].mean() > 0 else 'r'
        if P[:, 2].min() > 0.45 * H and cnt[i] < 0.1 * len(V): part[k] = 'eye_' + sd
        elif P[:, 1].max() < -0.02 * H and P[:, 2].min() < 0.12 * H: part[k] = 'claw_' + sd
        else: part[k] = 'legisl_%s_%d' % (sd, i)
    # legs: separate islands, plus legs grown out of the body island (outside the shell's side wall)
    shell_x = np.percentile(np.abs(x[(part == 'body') & (z > 0.6 * H)]), 98)
    legs = {'l': [], 'r': []}
    for sd, sg in (('l', 1), ('r', -1)):
        k = (part == 'body') & (x * sg > shell_x) & (z < 0.6 * H)
        if k.sum() > 20:   # split by y into legs: gaps first, else two halves
            ys = np.sort(y[k]); g = np.diff(ys); cuts = [ys[i] + g[i] / 2 for i in np.argsort(-g)[:3] if g[i] > 0.03 * H]
            if not cuts and np.ptp(ys) > 0.2 * H: cuts = [np.median(ys)]
            edges = [-np.inf] + sorted(cuts) + [np.inf]
            for a, b in zip(edges, edges[1:]):
                kk = k & (y > a) & (y <= b)
                if kk.sum() > 10: legs[sd].append(kk)
        for p in sorted(set(part[(part != '') & np.array([str(q).startswith('legisl_' + sd) for q in part])])): legs[sd].append(part == p)
        legs[sd].sort(key=lambda kk: y[kk].mean())   # front (-Y) first
    J = {}; bones = [('root', None), ('pelvis', 'root'), ('Head', 'pelvis')]; tails = {}; allowed = {}
    cb = V[part == 'body']; J['root'] = np.zeros(3); J['pelvis'] = np.array([0, np.median(cb[:, 1]), np.percentile(cb[:, 2], 60)]); tails['root'] = [0, 0.1 * H, 0]
    tails['pelvis'] = J['pelvis'] + [0, 0, 0.15 * H]
    ey = V[np.char.startswith(part.astype(str), 'eye')]; J['Head'] = np.array([0, ey[:, 1].mean() if len(ey) else cb[:, 1].min(), ey[:, 2].min() if len(ey) else J['pelvis'][2]])
    tails['Head'] = J['Head'] + [0, -0.1 * H, 0]
    names_leg = []
    for sd in 'lr':
        e = part == 'eye_' + sd
        if e.any():
            P = V[e]; J['eye_' + sd] = P[np.argsort(P[:, 2])[:5]].mean(0); tails['eye_' + sd] = P[np.argsort(-P[:, 2])[:5]].mean(0)
            bones.append(('eye_' + sd, 'Head')); allowed['eye_' + sd] = ['eye_' + sd]
        c = part == 'claw_' + sd
        if c.any():
            P = V[c]; ymax = P[:, 1].max(); ymin = P[:, 1].min()
            root = P[P[:, 1] > ymax - 0.06 * H].mean(0); elbow = P[np.argsort(-P[:, 2])[:8]].mean(0)
            pin = P[:, 1] < ymin + 0.45 * (elbow[1] - ymin); tip = P[np.argsort(P[:, 1])[:8]].mean(0)
            wrist = P[pin & (P[:, 1] > np.percentile(P[pin, 1], 85))].mean(0)
            pz = np.median(P[pin, 2]); fing = pin & (P[:, 2] > pz) & (P[:, 1] < wrist[1] - 0.45 * (wrist[1] - tip[1]))
            fhead = P[pin & (P[:, 2] > pz) & (np.abs(P[:, 1] - (wrist[1] - 0.45 * (wrist[1] - tip[1]))) < 0.03 * H)]
            fhead = fhead.mean(0) if len(fhead) else wrist
            for b, h, t, p in (('claw_%s_a' % sd, root, elbow, 'pelvis'), ('claw_%s_b' % sd, elbow, wrist, 'claw_%s_a' % sd), ('claw_%s_c' % sd, wrist, tip, 'claw_%s_b' % sd), ('finger_' + sd, fhead, tip + [0, 0, 0.02 * H], 'claw_%s_c' % sd)):
                J[b] = h; tails[b] = t; bones.append((b, p))
            allowed['claw_' + sd] = ['claw_%s_a' % sd, 'claw_%s_b' % sd, 'claw_%s_c' % sd]
            fi = np.nonzero(c)[0][fing]; part[fi] = 'finger_' + sd; allowed['finger_' + sd] = ['finger_' + sd, 'claw_%s_c' % sd]
        for i, kk in enumerate(legs[sd][:4]):
            P = V[kk]; inner = P[np.argsort(np.abs(P[:, 0]))[:8]].mean(0); tip = P[np.argsort(P[:, 2] - 0.3 * np.abs(P[:, 0]))[:6]].mean(0)
            knee = P[np.argsort(-P[:, 2] + 0.5 * np.abs(P[:, 0] - (inner[0] + tip[0]) / 2))[:8]].mean(0)
            a, b = 'leg_%s%d_a' % (sd, i + 1), 'leg_%s%d_b' % (sd, i + 1); J[a] = inner; tails[a] = knee; J[b] = knee; tails[b] = tip
            bones += [(a, 'pelvis'), (b, a)]; part[kk] = 'leg_%s%d' % (sd, i + 1); allowed['leg_%s%d' % (sd, i + 1)] = [a, b]; names_leg.append((sd, i + 1))
    allowed['body'] = ['pelvis']
    part[part == ''] = 'body'; part = np.array([('body' if str(p).startswith('legisl') else p) for p in part], object)
    # ground-contact leaf bones for the walk-drift measurement (hero2 reads ball_l / ball_r): the lowest leg tip per side
    for sd in 'lr':
        lg = [n for n in names_leg if n[0] == sd]
        if lg:
            best = min(lg, key=lambda n: tails['leg_%s%d_b' % n][2]); b = 'leg_%s%d_b' % best; J['ball_' + sd] = np.array(tails[b]); tails['ball_' + sd] = J['ball_' + sd] + [0, -0.03 * H, 0]; bones.append(('ball_' + sd, b))
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b not in ('root', 'Head', 'ball_l', 'ball_r')]
    log('crab: %d legs (l %d, r %d), claws %s, eyes %s, shell half-width %.2f' % (len(names_leg), len(legs['l']), len(legs['r']), [s for s in 'lr' if 'claw_%s_a' % s in J], [s for s in 'lr' if 'eye_' + s in J], shell_x / H))
    labels = part

    def allow(P, names):
        A = np.zeros((len(P), len(names)))
        for j, n in enumerate(names):
            for p, bl in allowed.items():
                if n in bl: A[labels == p, j] = 1
        return A
    skin(ob, arm, deform, H, 'envelope', allow)
    fk = FK(arm); rest = fk.rest; Vh = lambda n: rest[n].translation.copy()
    LEGS = [(sd, i) for sd, i in names_leg]; tip0 = {n: Vector(tails['leg_%s%d_b' % n]) for n in LEGS}

    def pose(body_t=Vector(), roll=0.0, pitch=0.0, yaw=0.0, claw=None, eyes=None, feet=None, fk_legs=None, root_r=None):
        """claw: {side: (arm pitch, arm yaw, forearm pitch, pincer pitch, finger open)} (+ pitch = down); feet: {leg: world tip offset}"""
        loc = {'pelvis': rot('Z', yaw) @ rot('Y', roll) @ rot('X', pitch)}
        for sd, (a1, ay, a2, a3, fo) in (claw or {}).items():
            sg = 1 if sd == 'l' else -1
            loc['claw_%s_a' % sd] = rot('Z', ay * sg) @ rot('X', a1); loc['claw_%s_b' % sd] = rot('X', a2); loc['claw_%s_c' % sd] = rot('X', a3); loc['finger_' + sd] = rot('X', -fo)
        for sd, (ex, ez) in (eyes or {}).items(): loc['eye_' + sd] = rot('Z', ez) @ rot('X', ex)
        if fk_legs:
            for n, (r1, r2) in fk_legs.items(): loc['leg_%s%d_a' % n] = r1; loc['leg_%s%d_b' % n] = r2
        Wd, Pd = fk.run(loc, None, root_t=body_t, root_r=root_r)
        if feet is not None:
            world = {}
            for n in LEGS:
                a, b = 'leg_%s%d_a' % n, 'leg_%s%d_b' % n; hip = Pd[a]; tgt = tip0[n] + feet.get(n, Vector())
                bend = Vh(b) - (Vh(a) + tip0[n]) / 2
                if bend.length < 1e-4: bend = Vector((0, 0, 1))
                K, A = ik2(hip, Vh(a), Vh(b), tip0[n], tgt, bend.normalized())
                world[a] = swing(Vh(b) - Vh(a), K - hip); world[b] = swing(tip0[n] - Vh(b), A - K)
            Wd, Pd = fk.run(loc, world, root_t=body_t, root_r=root_r)
        return fk.out(Wd, Pd)
    tw = lambda u, c, w=0.04: math.exp(-((u - c) / w) ** 2)   # a quick twitch around time c
    clips = {}

    def idle(i):   # breathing bob; claws flex and the pincers open/close a little; eye stalks twitch
        u = i / 60; w = 2 * math.pi * u
        cl = {sd: (-0.06 + 0.07 * math.sin(w + ph), 0.05 * math.sin(w + ph), 0.05 * math.sin(w + ph), -0.08 + 0.1 * math.sin(2 * w + ph), 0.25 * max(0, math.sin(2 * w + ph)))
              for sd, ph in (('l', 0), ('r', 1.7))}
        ey = {'l': (0.3 * tw(u, 0.3) - 0.2 * tw(u, 0.78), 0.35 * tw(u, 0.31)), 'r': (0.3 * tw(u, 0.55), -0.35 * tw(u, 0.56) + 0.3 * tw(u, 0.8))}
        return pose(body_t=Vector((0, 0, 0.012 * H * math.sin(w * 2))), claw=cl, eyes=ey, feet={})
    clips['idle'] = (60, idle)
    stride = 0.16 * H; lift = 0.1 * H; PH = {n: (0.0 if (n[1] + (n[0] == 'r')) % 2 else 0.5) for n in LEGS}

    def walk(i):   # forward scuttle: alternating tetrapod gait (L1 R2 L3 R4 / R1 L2 R3 L4), stance feet slide back, body sways
        u = i / 20; off = {}
        for n, ph in PH.items():
            p = (u + ph) % 1.0
            if p < 0.5: q = p / 0.5; off[n] = Vector((0, -stride / 2 + stride * q, 0))
            else: q = (p - 0.5) / 0.5; off[n] = Vector((0, stride / 2 - stride * smooth(0, 1, q), lift * math.sin(math.pi * q)))
        w = 2 * math.pi * u
        cl = {sd: (-0.15 + 0.05 * math.sin(2 * w), 0.0, 0.05, -0.05, 0.1) for sd in 'lr'}
        return pose(body_t=Vector((0.01 * H * math.sin(w), 0, 0.012 * H * math.cos(4 * math.pi * u))), roll=0.04 * math.sin(w), yaw=0.03 * math.sin(w), claw=cl, feet=off)
    clips['walk'] = (20, walk)

    def atk(i):   # both claws rear up and open, then snap forward and shut (sampled frame 5 of 12), recover
        u = i / 24; up = smooth(0.0, 0.32, u) * (1 - smooth(0.36, 0.46, u)); hit = smooth(0.36, 0.46, u) * (1 - smooth(0.62, 1.0, u))
        op = smooth(0.05, 0.3, u) * (1 - smooth(0.4, 0.47, u))
        cl = {sd: (-0.7 * up + 0.35 * hit, 0.15 * up - 0.2 * hit, -0.3 * up + 0.2 * hit, -0.3 * up + 0.1 * hit, 0.6 * op) for sd in 'lr'}
        return pose(body_t=Vector((0, 0.05 * H * up - 0.1 * H * hit, 0.03 * H * up)), pitch=-0.1 * up + 0.08 * hit, claw=cl, eyes={'l': (-0.2 * up, 0), 'r': (-0.2 * up, 0)}, feet={})
    clips['atk'] = (24, atk); clips['skill'] = (24, atk)

    def hit(i):   # recoil: knocked back and up, claws fling up, eyes pull back
        u = i / 10; k = math.sin(math.pi * smooth(0, 0.35, u)) if u < 0.35 else 1 - smooth(0.35, 1, u)
        cl = {sd: (-0.4 * k, 0.2 * k, -0.2 * k, -0.2 * k, 0.4 * k) for sd in 'lr'}
        return pose(body_t=Vector((0, 0.06 * H * k, 0.03 * H * k)), pitch=-0.15 * k, roll=0.05 * k, claw=cl, eyes={'l': (0.4 * k, 0.2 * k), 'r': (0.4 * k, -0.2 * k)}, feet={})
    clips['hit'] = (10, hit)
    bz = float(np.percentile(V[labels == 'body', 2], 3))

    def death(i):   # shell drops to the sand, legs curl in under it, claws and eyes droop (hold the last frame)
        u = i / 36; f = smooth(0.1, 0.6, u); j = math.sin(math.pi * smooth(0.0, 0.25, u)) * (1 - f)
        legs = {}
        for n in LEGS:
            sg = 1 if n[0] == 'l' else -1
            legs[n] = (rot('Y', 0.45 * f * sg), rot('Y', 1.3 * f * sg))   # tips fold in under the shell
        cl = {sd: (0.5 * f - 0.3 * j, 0.25 * f, 0.4 * f, 0.3 * f, 0.5 * f) for sd in 'lr'}
        return pose(body_t=Vector((0, 0, 0.04 * H * j - 0.85 * max(bz, 0.12 * H) * f)), roll=0.12 * f, pitch=0.08 * f, claw=cl, eyes={'l': (0.8 * f, 0.3 * f), 'r': (0.8 * f, -0.3 * f)}, fk_legs=legs)
    clips['death'] = (36, death)
    info = {'frames': {}}
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        n, pf = clips[nm]; bake(arm, nm, n, pf); info['frames'][nm] = n
    return arm, info


# =====================================================================================================================
# 7c. spider: body (cephalothorax on pelvis, abdomen on its own bone) + 8 two-bone legs traced over the mesh, procedural clips
# =====================================================================================================================
def rig_spider(ob, H, args):
    """8 legs found as the low ground contacts (feet), each traced back to the body by the shortest path over the mesh; vertices near a
    path (beyond where it leaves the body) ride on that leg (hip -> knee = the path point farthest from the foot-body chord -> tip). The body splits at the waist
    into the cephalothorax (pelvis bone, fangs and eyes ride on it) and the abdomen (its own bone, bobs). Base rig for every spider."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    V = verts(ob); x, y, z = V.T; me = ob.data
    from scipy.spatial import cKDTree
    E = np.array([e.vertices[:] for e in me.edges]); n = len(V)
    Q = cKDTree(V).query_pairs(0.025 * H, output_type='ndarray')   # plus proximity links: a Meshy mesh can be hundreds of loose islands
    E = np.r_[E, Q] if len(Q) else E; Ew = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1) + 1e-6
    G = coo_matrix((np.r_[Ew, Ew], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
    # feet: low vertex clusters, the 8 farthest from the body axis (raise the cut until 8 are found: front legs can be held up a little)
    # --joints file.json: {"legs": {"l1": [hip, knee, tip], ... "r4": ...}, "stub": ["l1", "r1"], "rad": {"l1": 0.12}, "waist": y, "tail_z": z,
    #   "rear": 0.4, "death": "drop"}: legs placed by hand (a scorpion: its claws are "legs" l1/r1 that barely step and strike in the attack, the
    #   tail rides on the abdomen bone: body skin behind "waist" or above "tail_z"). m, after --height scaling, left = +x, front = -y
    DRS = json.load(open(args.joints)) if getattr(args, 'joints', None) else {}; HAND = bool(DRS.get('legs'))
    if HAND:
        legs = [dict(sd=k[0], name=(k[0], int(k[1])), hip=np.array(v[0], float), knee=np.array(v[1], float), tip=np.array(v[2], float), fy=v[2][1], path=np.array(v, float), ok=True) for k, v in sorted(DRS['legs'].items())]
    else:
        span = max(np.ptp(x), np.ptp(y))
        for zc in (0.06, 0.09, 0.12, 0.16, 0.2):
            low = np.nonzero(z < zc * H)[0]; feet = []
            for c in components2d(V[low][:, :2], 0.03 * H):
                P = V[low[c]]; r = np.hypot(P[:, 0].mean(), P[:, 1].mean())
                if r > 0.22 * span: feet.append((r, low[c][np.argmin(P[:, 2])], P[:, 0].mean(), P[:, 1].mean()))
            if len(feet) >= 8: break
        feet = sorted(feet, reverse=True)[:8]
        if len(feet) < 8: raise SystemExit('spider: found %d feet, need 8' % len(feet))
        # leg path foot -> body top: it climbs to the knee (farthest from the chord), then dips along the femur to the hip where it meets the
        # cephalothorax and climbs the carapace. Traced twice: to the body top first, then to the carapace top above the hips found (so the
        # rear legs are not routed over the abdomen)
        def trace(top):
            D, pred = dijkstra(G, indices=top, return_predecessors=True); legs = []
            for _, f, fx, fy in feet:
                path = [f]
                while pred[path[-1]] >= 0 and path[-1] != top: path.append(pred[path[-1]])
                P = V[path]; ax_ = np.abs(P[:, 0])   # foot -> top
                c_ = np.nonzero(ax_ < 0.04 * H)[0]; cend = max(int(c_.min()) if len(c_) else len(P), 2)
                ln = P[cend - 1] - P[0]; ln = ln / max(np.linalg.norm(ln), 1e-9); r = P[:cend] - P[0]; t = r @ ln
                k = int(np.argmax(np.linalg.norm(r - t[:, None] * ln, axis=1)))   # knee: the path point farthest from the foot -> centre line chord
                jj = np.nonzero(ax_[k + 1:cend] < 0.45 * ax_[k])[0]; j = k + 1 + int(jj[0]) if len(jj) else cend - 1
                seg = P[k + 1:j + 1, 2]; h = k + 1 + int(np.nonzero(seg <= seg.min() + 0.03 * H)[0][-1]) if len(seg) else k   # hip: end of the low femur run
                legs.append(dict(sd='l' if fx > 0 else 'r', fy=fy, hip=P[h].copy(), knee=P[k].copy(), tip=V[f], path=P[:h + 1][::-1], P=P, ok=np.linalg.norm(P[h] - P[k]) > 0.1 * H))
            return legs
        legs = trace(int(np.argmax(z - 0.5 * np.abs(x))))
        good = [l['hip'][1] for l in legs if l['ok']]
        if good:
            cy = float(np.median(good)); sel = np.nonzero((np.abs(x) < 0.08 * H) & (np.abs(y - cy) < 0.12 * H))[0]
            if len(sel): legs = trace(int(sel[np.argmax(z[sel])]))
        # a leg whose path never dips into the body (the rear pair, routed over the abdomen): hip set behind the last good hip of that side
        # (one hip spacing back), knee = the path point farthest from the hip-foot line
        for l in legs:
            G_ = sorted([g for g in legs if g['ok'] and g['sd'] == l['sd']], key=lambda g: g['fy'])
            if l['ok'] or not G_ or l['fy'] < G_[-1]['fy']: continue
            hl = G_[-1]['hip']; dy = max(hl[1] - G_[-2]['hip'][1], 0.06 * H) if len(G_) > 1 else 0.1 * H
            hp = hl + np.array([0, dy if l['fy'] > G_[-1]['fy'] else -dy, 0]); P = l['P']; ln = l['tip'] - hp; L_ = np.linalg.norm(ln); ln = ln / L_
            r = P - hp; t = r @ ln; dperp = np.linalg.norm(r - t[:, None] * ln, axis=1); dperp[(t < 0.15 * L_) | (t > 0.85 * L_) | (P[:, 2] > hp[2] + 0.15 * H)] = -1
            k = int(np.argmax(dperp)); l.update(hip=hp, knee=P[k].copy(), path=np.r_[[hp], P[:k + 1][::-1]])
    bodyw = float(np.median([abs(l['hip'][0]) for l in legs]))   # cephalothorax half-width at the hips
    for l in legs: l['len'] = np.linalg.norm(l['knee'] - l['hip']) + np.linalg.norm(l['tip'] - l['knee'])
    for l in legs: l['stub'] = l['len'] < 0.6 * np.median([g['len'] for g in legs])   # a short ground contact (fang, pedipalp) taken for a foot: barely steps
    for sd in 'lr':
        L = sorted([l for l in legs if l['sd'] == sd], key=lambda l: l['fy'])
        for i, l in enumerate(L): l['name'] = l['name'] if HAND else (sd, i + 1)
    if HAND:
        for l in legs: l['stub'] = '%s%d' % l['name'] in DRS.get('stub', [])
    if sorted(l['name'] for l in legs if 'name' in l) != sorted([(s, i) for s in 'lr' for i in range(1, 5)]): raise SystemExit('spider: legs per side %s' % [l['sd'] for l in legs])
    # vertex -> leg: near the leg's polyline, outside the body
    def seg_dist(P, A, B):
        ab = B - A; t = np.clip(((P - A) @ ab) / max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(P - (A + t[:, None] * ab), axis=1), t
    dl = np.full((n, 8), np.inf)
    for j, l in enumerate(legs):
        pl = l['path']
        for a, b in zip(pl[:-1], pl[1:]): dl[:, j] = np.minimum(dl[:, j], seg_dist(V, a, b)[0])
    rad = np.array([DRS.get('rad', {}).get('%s%d' % l['name'], 0.07 * H) for l in legs]); best = np.argmin(dl / rad, 1); near = dl[np.arange(n), best] < rad[best]
    hipd = np.array([np.linalg.norm(V - l['hip'], axis=1) for l in legs]).T
    part = np.full(n, 'body', object)
    for j, l in enumerate(legs):
        k = near & (best == j) if HAND else near & (best == j) & ((np.abs(x) > 0.85 * abs(l['hip'][0])) | (hipd[:, j] > 0.08 * H)) & (z < l['knee'][2] + 0.05 * H)
        part[k] = 'leg_%s%d' % l['name']
    # waist: narrowest body slice between the front and back thirds
    B = V[part == 'body']; ys = np.linspace(np.percentile(B[:, 1], 25), np.percentile(B[:, 1], 80), 30)
    wid = [np.ptp(B[np.abs(B[:, 1] - yy) < 0.02 * H, 0]) if (np.abs(B[:, 1] - yy) < 0.02 * H).sum() > 3 else 9 for yy in ys]; yw = ys[int(np.argmin(wid))]
    if HAND and 'waist' in DRS:
        yw = float(DRS['waist']); tz = float(DRS.get('tail_z', 9)); bi = np.nonzero(part == 'body')[0]; part[bi[(V[bi, 1] > yw + 0.08 * H) | (V[bi, 2] > tz)]] = 'abd'   # the tail curls forward over the back: by height too
    ceph = B[B[:, 1] < yw]; abd = B[B[:, 1] >= yw]
    J = {'root': np.zeros(3), 'pelvis': np.array([0, np.median(ceph[:, 1]), np.percentile(ceph[:, 2], 50)])}
    J['abdomen'] = np.array([0, yw, np.percentile(abd[:, 2], 40)]); J['Head'] = np.array([0, ceph[:, 1].min() + 0.05 * H, J['pelvis'][2]])
    tails = {'root': [0, 0.1 * H, 0], 'pelvis': J['pelvis'] + [0, 0, 0.15 * H], 'abdomen': np.array([0, abd[:, 1].max(), J['abdomen'][2] + 0.05 * H]), 'Head': J['Head'] + [0, -0.1 * H, 0]}
    bones = [('root', None), ('pelvis', 'root'), ('abdomen', 'pelvis'), ('Head', 'pelvis')]
    allowed = {'body': ['pelvis', 'abdomen'], 'abd': ['abdomen']}; names_leg = []
    for l in legs:
        a, b = 'leg_%s%d_a' % l['name'], 'leg_%s%d_b' % l['name']; J[a] = l['hip']; tails[a] = l['knee']; J[b] = l['knee']; tails[b] = l['tip']
        bones += [(a, 'pelvis'), (b, a)]; allowed['leg_%s%d' % l['name']] = [a, b]; names_leg.append(l['name'])
    STUB = {l['name'] for l in legs if l['stub']}; BL = {}
    for sd in 'lr':   # the leg whose foot marks the ground contact: the 2nd leg, or the next real one when the 2nd is a stub
        BL[sd] = next((sd, i) for i in (2, 3, 1, 4) if (sd, i) not in STUB or i == 4)
    for sd in 'lr':   # ground-contact leaf bones for the walk-drift measurement (hero2 reads ball_l / ball_r)
        b = 'leg_%s%d_b' % BL[sd]; J['ball_' + sd] = np.array(tails[b]); tails['ball_' + sd] = J['ball_' + sd] + [0, -0.03 * H, 0]; bones.append(('ball_' + sd, 'root'))   # markers under the root: placed on the 2nd legs' IK targets (a foot the IK cannot quite reach still counts as planted)
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b not in ('root', 'Head', 'ball_l', 'ball_r')]
    log('spider: 8 legs (feet at %s), waist at y %.2f, body half-width %.2f (x height), %d leg vertices%s'
        % (' '.join('%s%d' % l['name'] for l in sorted(legs, key=lambda l: l['name'])), yw / H, bodyw / H, int((part != 'body').sum()),
           ', short (fang/pedipalp, barely step): ' + ' '.join('%s%d' % nm for nm in sorted(STUB)) if STUB else ''))
    labels = part

    def allow(P, names):
        A = np.zeros((len(P), len(names)))
        for j, nm in enumerate(names):
            for p, bl in allowed.items():
                if nm in bl: A[labels == p, j] = 1
        return A
    skin(ob, arm, deform, H, 'envelope', allow)
    fk = FK(arm); rest = fk.rest; Vh = lambda nm: rest[nm].translation.copy()
    LEGS = names_leg; tip0 = {nm: Vector(tails['leg_%s%d_b' % nm]) for nm in LEGS}
    MO = {'spider': dict(sp=1.0, tw=0.0, pounce=0), 'twitchy': dict(sp=1.25, tw=1.0, pounce=0), 'pounce': dict(sp=1.0, tw=0.0, pounce=1), 'heavy': dict(sp=0.75, tw=0.0, pounce=0, stab=1)}[getattr(args, 'motion', 'spider') if getattr(args, 'motion', '') in ('spider', 'twitchy', 'pounce', 'heavy') else 'spider']; MO.setdefault('stab', 0)

    def pose(body_t=Vector(), roll=0.0, pitch=0.0, yaw=0.0, abd=0.0, feet=None, fk_legs=None, root_r=None, puff=0.0, abd_roll=0.0, aim=None):
        """pitch + = nose down; abd = abdomen pitch (+ = down), abd_roll its sideways tilt; feet: {leg: world tip offset} (IK);
        fk_legs: {leg: (r1, r2)} local; puff: abdomen breathing (scale - 1); aim: {leg: (world dir, w)} blends the foot target toward
        a point almost a full leg's reach from the hip along dir (a leg raised high in the air, which a ground offset cannot reach)"""
        loc = {'pelvis': rot('Z', yaw) @ rot('Y', roll) @ rot('X', pitch), 'abdomen': rot('X', abd) @ rot('Y', abd_roll)}
        if fk_legs:
            for nm, (r1, r2) in fk_legs.items(): loc['leg_%s%d_a' % nm] = r1; loc['leg_%s%d_b' % nm] = r2
        Wd, Pd = fk.run(loc, None, root_t=body_t, root_r=root_r)
        if feet is not None:
            world = {}
            for nm in LEGS:
                a, b = 'leg_%s%d_a' % nm, 'leg_%s%d_b' % nm; hip = Pd[a]; tgt = tip0[nm] + feet.get(nm, Vector())
                if aim and nm in aim: dv, wa = aim[nm]; tgt = tgt.lerp(hip + Vector(dv).normalized() * 0.9 * reach[nm], wa)
                bend = Vh(b) - (Vh(a) + tip0[nm]) / 2
                if bend.length < 1e-4: bend = Vector((0, 0, 1))
                K, A = ik2(hip, Vh(a), Vh(b), tip0[nm], tgt, bend.normalized())
                world[a] = swing(Vh(b) - Vh(a), K - hip); world[b] = swing(tip0[nm] - Vh(b), A - K)
            Wd, Pd = fk.run(loc, world, root_t=body_t, root_r=root_r)
            for sd in 'lr': f2 = feet.get(BL[sd], Vector()); Pd['ball_' + sd] = Vector((tip0[BL[sd]].x + f2.x, tip0[BL[sd]].y + f2.y, f2.z))   # on the ground while planted
        R, T, S = fk.out(Wd, Pd)
        if puff: S['abdomen'] = (1 + puff, 1 + 0.6 * puff, 1 + puff)
        return R, T, S
    tw = lambda u, c, w=0.04: math.exp(-((u - c) / w) ** 2)
    bump = lambda u, a, b: math.sin(math.pi * min(1.0, max(0.0, (u - a) / (b - a)))) ** 2   # 0 -> 1 -> 0 between a and b
    sgn = lambda nm: 1 if nm[0] == 'l' else -1
    reach = {nm: (Vh('leg_%s%d_b' % nm) - Vh('leg_%s%d_a' % nm)).length + (tip0[nm] - Vh('leg_%s%d_b' % nm)).length for nm in LEGS}
    log('spider: rest leg extension (hip-foot / leg length) %s' % ' '.join('%s%d %.2f' % (nm + ((tip0[nm] - Vh('leg_%s%d_a' % nm)).length / reach[nm],)) for nm in sorted(LEGS)))
    clips = {}

    LOWK = 0.25 if DRS.get('rear', 1.0) != 1.0 else 1.0   # a long raised tail (scorpion) magnifies every tip of the body: keep twitches and recoils small
    def idle(i):   # breathing (body bob, abdomen swells), a front leg lifts and feels the air, other legs shuffle; twitchy: quick jerks
        u = i / 60; w = 2 * math.pi * u; ft = {}; feel = 0.0; am = {}
        for nm, a, kind in ((('l', 1), 0.04, 1), (('r', 3), 0.3, 0), (('r', 1), 0.52, 1), (('l', 3), 0.76, 0)):
            q = bump(u, a, a + 0.2); sg = sgn(nm)
            if kind: ft[nm] = Vector((0.08 * H * sg * q, -0.16 * H * q, 0.3 * H * q)); am[nm] = ((0.5 * sg, -0.8, 0.75), 0.7 * q); feel += q   # front leg raised and reaching forward
            else: ft[nm] = Vector((0.05 * H * sg * q, -0.04 * H * q, 0.18 * H * q))   # lifted and set down again
        twc = MO['tw'] * (0.12 * tw(u, 0.25, 0.02) - 0.1 * tw(u, 0.68, 0.02))
        return pose(body_t=Vector((0, 0, 0.018 * H * math.sin(2 * w) + 0.02 * H * feel)), abd=0.07 * math.sin(2 * w + 0.8), puff=0.05 * math.sin(2 * w),
                    yaw=0.05 * math.sin(w) + twc * LOWK, pitch=0.03 * math.sin(w) - 0.1 * feel * LOWK, roll=0.03 * math.sin(w + 1), feet=ft, aim=am)
    clips['idle'] = (60, idle)
    stride = 0.36 * H; lift = 0.24 * H; PH = {}   # tetrapod groups L1 R2 L3 R4 / R1 L2 R3 L4 (counting real legs only)
    for sd in 'lr':
        for k, nm in enumerate(sorted(n for n in LEGS if n[0] == sd and n not in STUB)): PH[nm] = 0.0 if (k + 1 + (sd == 'r')) % 2 else 0.5
    for nm in STUB: PH[nm] = 0.25 if nm[0] == 'l' else 0.75
    nW = max(12, int(round(20 / MO['sp'])))

    def foot(p, sg):   # one foot over the gait cycle (phase p): stance (first half) slides straight back at the body speed (planted on the
        if p < 0.5: return Vector((0, -stride / 2 + stride * p / 0.5, 0))   # ground), swing lifts it high (knee up) and arcs it forward and a little out
        q = (p - 0.5) / 0.5; s = math.sin(math.pi * q)
        return Vector((0.05 * H * sg * s, stride / 2 - stride * smooth(0, 1, q), lift * s ** 0.7))

    def walk(i):   # alternating tetrapod gait; body bobs twice a cycle, sways and yaws toward the stepping side, abdomen swings behind
        u = i / nW; w = 2 * math.pi * u
        off = {nm: foot((u + ph) % 1.0, sgn(nm)) * (0.25 if nm in STUB else 1.0) for nm, ph in PH.items()}
        return pose(body_t=Vector((0.02 * H * math.sin(w), 0, -0.025 * H * math.cos(4 * math.pi * u))), roll=0.06 * math.sin(w), yaw=0.08 * math.sin(w),
                    pitch=0.03 * math.cos(4 * math.pi * u), abd=0.08 * math.sin(2 * w + 1.0), abd_roll=-0.08 * math.sin(w - 0.6), feet=off)
    clips['walk'] = (nW, walk)
    # attacks: 27 frames sampled at 12 -> sample k is u = k / 12; the strike lands on sample 5 (u 0.417), sample 4 (u 0.333) is the peak of the wind-up

    def atk_pounce(i):   # hunter: crouches, leaps forward with the front legs reaching, lands on the prey with the fang strike (sample 5), steps back
        u = i / 27; cr = smooth(0.0, 0.15, u) * (1 - smooth(0.17, 0.24, u)); go = smooth(0.17, 0.415, u); air = math.sin(math.pi * go)
        rec = smooth(0.55, 0.95, u); fw = go * (1 - rec); st = smooth(0.38, 0.415, u) * (1 - rec); d = -0.55 * H * fw; ft = {}; am = {}
        for nm in LEGS:
            sg = sgn(nm); reach_ = (0.3 if nm[1] == 1 else 0.14 if nm[1] == 2 else 0.0) * H * air
            ft[nm] = Vector((0.05 * H * sg * (air + 0.6 * cr), d - reach_ - (0.12 * H * st if nm[1] == 1 else 0), (0.2 if nm[1] <= 2 else 0.12) * H * air))
            if nm[1] <= 2: am[nm] = (Vector((0.4 * sg, -1.0, 0.45)) if nm[1] == 1 else Vector((0.8 * sg, -0.6, 0.3)), (0.85 if nm[1] == 1 else 0.5) * air)   # front legs reach for the prey
        return pose(body_t=Vector((0, d, -0.12 * H * cr + 0.32 * H * air - 0.05 * H * st)), pitch=0.3 * cr - 0.35 * air + 0.4 * st, abd=0.25 * cr - 0.2 * air + 0.1 * st, feet=ft, aim=am)

    def atk(i):   # rears up (front legs raised high and spread, fangs bared), holds, then snaps forward and down into the fang strike (sample 5), recovers
        if MO['pounce']: return atk_pounce(i)
        u = i / 27; up = smooth(0.0, 0.3, u); st = smooth(0.34, 0.415, u); rec = smooth(0.52, 0.95, u)
        if DRS.get('rear', 1.0) != 1.0: st = smooth(0.34, 0.5, u); rec = smooth(0.6, 0.97, u)   # scorpion: the strike is seen (claws thrust out over two frames and held), not a one-frame snap back to rest
        upn = up * (1 - st); e = st * (1 - rec)
        shk = 0.04 * math.sin(2 * math.pi * 30 * u) * smooth(0.2, 0.3, u) * (1 - st)   # quivering at the top of the wind-up
        ft = {}; am = {}
        for nm in LEGS:
            sg = sgn(nm)
            if nm[1] <= 2: am[nm] = (Vector((0.55 * sg, -0.55, 1.0)) if nm[1] == 1 else Vector((0.9 * sg, -0.2, 0.6)), (1.0 if nm[1] == 1 else 0.6) * upn)   # threat pose
            if nm[1] == 1 and MO['stab']: ft[nm] = Vector((0.06 * H * sg * upn - 0.04 * H * sg * e, -0.1 * H * upn - 0.42 * H * e, 0.6 * H * upn))   # both front legs high, then driven down in front
            elif nm[1] == 1: ft[nm] = Vector((0.24 * H * sg * upn + 0.04 * H * sg * e, -0.1 * H * upn - 0.44 * H * e, 0.8 * H * upn))
            elif nm[1] == 2: ft[nm] = Vector((0.14 * H * sg * upn, -0.05 * H * upn - 0.3 * H * e, 0.36 * H * upn))
            elif nm[1] == 3: ft[nm] = Vector((0, -0.16 * H * e, 0.06 * H * bump(u, 0.34, 0.45)))
            else: ft[nm] = Vector((0, -0.1 * H * e, 0.04 * H * bump(u, 0.36, 0.47)))
        RS = DRS.get('rear', 1.0)   # a scorpion keeps low: it lifts its claws and snaps them shut in front while the tail whips forward
        if RS != 1.0:
            for nm in ft: ft[nm] = Vector((ft[nm].x, ft[nm].y, ft[nm].z * (0.45 if nm[1] <= 2 else 1)))
            for nm in ft:
                if nm[1] == 1: ft[nm] = ft[nm] + Vector((-0.05 * H * sgn(nm) * e, -0.12 * H * e, 0.16 * H * e)); am[nm] = (Vector((0.15 * sgn(nm), -1.0, 0.25)), max(am[nm][1], 0.9 * e))   # claws thrust straight out at chest height and close in
            return pose(body_t=Vector((0, 0.1 * H * upn - 0.3 * H * e, 0.15 * H * upn * RS - 0.03 * H * e)), pitch=-0.75 * RS * upn + 0.2 * e + shk * 0.5, roll=shk * 0.5,
                        abd=-0.18 * upn + 0.7 * e, feet=ft, aim=am)
        return pose(body_t=Vector((0, 0.1 * H * upn - 0.28 * H * e, 0.15 * H * upn - 0.04 * H * e)), pitch=-0.75 * upn + 0.38 * e + shk, roll=shk,
                    abd=-0.45 * upn - 0.2 * e, puff=0.04 * upn, feet=ft, aim=am)
    clips['atk'] = (27, atk); clips['skill'] = (27, atk)

    def hit(i):   # sharp recoil (peak on sample 1 of 8): knocked back and up, nose up, front legs fling up, legs splay, then a shaky settle
        PK = 0.12 if LOWK == 1 else 0.28   # a scorpion's big claws: the rise takes two frames of the eight and is lower, or they flick up in one
        u = i / 10; k = smooth(0, PK, u) if u < PK else 1 - smooth(PK, 1.0, u); sh = math.sin(2 * math.pi * 3 * u) * (1 - smooth(0.2, 1.0, u))
        ft = {}; am = {nm: (Vector((0.6 * sgn(nm), -0.3, 1.0)), 0.75 * k * (1 if LOWK == 1 else 0.5)) for nm in LEGS if nm[1] == 1}
        for nm in LEGS:
            o = (tip0[nm] - Vh('pelvis')); o = Vector((o.x, o.y, 0)).normalized() * 0.12 * H * k; up_ = ((0.45 if LOWK == 1 else 0.22) if nm[1] == 1 else 0.2 if nm[1] == 2 else 0.03) * H * k
            ft[nm] = o + Vector((0, (0.06 if nm[1] <= 2 else 0.16) * H * k, up_))
        return pose(body_t=Vector((0, 0.22 * H * k, 0.08 * H * k)), pitch=-0.3 * k * LOWK, roll=0.14 * sh, yaw=0.14 * k * LOWK, abd=-0.45 * k * LOWK, puff=-0.04 * k, feet=ft, aim=am)
    clips['hit'] = (10, hit)
    pz = Vh('pelvis').z; ztop = float(V[:, 2].max())

    def death(i):   # convulses (jerks up, legs thrash), flips onto its back, legs curl up over the belly, one last twitch (hold the last frame)
        u = i / 48; j = math.sin(math.pi * smooth(0.0, 0.22, u)); sh = 1 - smooth(0.1, 0.45, u); f = smooth(0.2, 0.55, u); c = smooth(0.42, 0.8, u)
        lt = math.sin(math.pi * smooth(0.82, 0.92, u))
        legs = {}
        for k, nm in enumerate(LEGS):
            hp = Vh('leg_%s%d_a' % nm); d = Vector((hp.x, hp.y - Vh('pelvis').y, 0)).normalized(); ax = d.cross(Vector((0, 0, 1)))   # horizontal, across the leg
            fl = 1.6 * sh * math.sin(2 * math.pi * (4 * u + 0.37 * k))
            legs[nm] = (Matrix.Rotation(-0.35 * fl - 0.45 * j - 1.3 * c + 0.2 * lt * (k % 2), 3, ax), Matrix.Rotation(0.4 * fl - 0.6 * c - 0.3 * lt * (k % 2), 3, ax))   # femur up toward the belly, tibia folds in
        rr = rot('Y', math.pi * 0.97 * f + 0.14 * sh * math.sin(2 * math.pi * 6 * u)); pv = Vector((0, Vh('pelvis').y, pz))
        rt = pv - rr @ pv + Vector((0, 0, 0.14 * H * j * (1 - f) + (ztop - 2 * pz) * f + 0.04 * H * math.sin(math.pi * smooth(0.55, 0.7, u))))
        return pose(body_t=rt, root_r=rr, abd=0.25 * c, fk_legs=legs)
    clips['death'] = (48, death)

    def death_drop(i):   # no flip (a scorpion's tail and claws would end up under it): it shudders, the legs give way outward, the body sinks to the ground, the tail tips over to one side
        u = i / 48; sh = (1 - smooth(0.1, 0.5, u)) * math.sin(2 * math.pi * 7 * u); fall = smooth(0.12, 0.5, u); lie = smooth(0.4, 0.85, u); lt = math.sin(math.pi * smooth(0.82, 0.92, u))
        gz = max(pz - 0.15 * H, 0.0); ft = {}
        for k, nm in enumerate(LEGS):
            o = tip0[nm] - Vh('pelvis'); o = Vector((o.x, o.y, 0)).normalized(); up_ = sgn(nm) > 0   # it keels over to its right: the left legs come off the ground and curl
            ft[nm] = o * ((0.16 if not up_ else -0.05) * H * fall + 0.02 * H * sh * (1 - fall)) + Vector((0, 0, 0.06 * H * abs(sh) * (1 - fall) * (k % 2) + (0.16 * H * lie if up_ else 0) + 0.015 * H * lt * (k % 3 == 0)))
        return pose(body_t=Vector((-0.06 * H * lie, 0, -gz * fall + 0.03 * H * sh * (1 - fall))), roll=0.12 * sh * (1 - fall) - 0.5 * lie, pitch=0.08 * fall,
                    abd=0.12 * fall - 0.3 * lie, abd_roll=-0.95 * lie - 0.06 * lt, feet=ft)
    if DRS.get('death') == 'drop': clips['death'] = (48, death_drop)
    info = {'frames': {}}
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        k, pf = clips[nm]; bake(arm, nm, k, pf); info['frames'][nm] = k
    return arm, info


# =====================================================================================================================
# 7b. snake / leech / worm: a spine chain traced along the body, unrolled straight at rig time
# =====================================================================================================================
def ptframes(D):
    """twist-minimal frames (columns side, dir, up) along a chain of directions, starting with up = world Z"""
    d = Vector(D[0]).normalized(); u = Vector((0, 0, 1)) - d * d.z
    u = u.normalized() if u.length > 1e-6 else Vector((0, 1, 0)); F = [Matrix((d.cross(u), d, u)).transposed()]
    for a, b in zip(D, D[1:]): F.append(swing(a, b) @ F[-1])
    return F


def upframe(d):
    d = Vector(d).normalized(); u = Vector((0, 0, 1)) - d * d.z; u = u.normalized() if u.length > 1e-6 else Vector((0, 1, 0)); return Matrix((d.cross(u), d, u)).transposed()


def rig_snake(ob, H, args):
    """legless body: spine bones sp00 (tail tip) .. spNN by geodesic distance from the tail tip, Head, and a jaw when the mouth is modelled
    open. Standard straightening: the coils of the part lying on the ground are unrolled straight back along +Y and the raised front keeps
    its side profile (facing -Y); this is applied as the rest pose. The clips draw the S (snake clips anchor the neck so the head stays steady)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    V = verts(ob); lab = mesh_islands(ob); ids, cnt = np.unique(lab, return_counts=True); main = lab == ids[np.argmax(cnt)]
    me = ob.data; E = np.array([e.vertices[:] for e in me.edges]); _, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max() + 1
    G = coo_matrix((np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1), (inv[E[:, 0]], inv[E[:, 1]])), shape=(n, n))
    top = np.argmax(np.where(main, V[:, 2], -9)); dt = dijkstra(G, directed=False, indices=inv[top])[inv]
    tip = np.argmax(np.where(main & np.isfinite(dt), dt, -1)); s = dijkstra(G, directed=False, indices=inv[tip])[inv]
    mi = np.nonzero(main & np.isfinite(s))[0]; other = np.setdiff1d(np.arange(len(V)), mi)
    if len(other): _, nn = cKDTree(V[mi]).query(V[other]); s[other] = s[mi][nn]
    L = float(s[mi].max()); NB = args.bones; sh = L * (1 - args.head_frac); Sk = np.linspace(0, sh, NB + 1); w = sh / NB * 0.6
    J = []
    for k, sk in enumerate(Sk):
        sel = mi[np.abs(s[mi] - sk) < w] if k else mi[s[mi] < w]
        J.append(V[sel].mean(0) if len(sel) else (J[-1] if J else V[tip]))
    J = np.array(J); hd = mi[s[mi] >= sh]; Ph = V[hd]
    dh = Ph.mean(0) - J[NB]; dh[2] = 0; dh = dh / max(np.linalg.norm(dh), 1e-9)
    up_ = Ph[Ph[:, 2] >= np.median(Ph[:, 2])]; snout = up_[np.argmax((up_ - J[NB]) @ dh)]
    # ground part vs raised front
    zc = (J[:-1, 2] + J[1:, 2]) / 2; zg = np.median(zc[:NB // 2]) * 1.6 + 0.02 * H; ground = zc < zg
    g0 = int(np.argmin(ground)) if not ground.all() else NB   # first raised bone
    D = list(J[1:] - J[:-1]); hb = D[max(g0 - 1, 0)].copy(); hb[2] = 0; hb /= max(np.linalg.norm(hb), 1e-9)
    Dc = []
    for i, d in enumerate(D + [snout - J[NB]]):
        hz = np.array([d[0], d[1], 0.0]); f = np.linalg.norm(hz) * (1.0 if (i < g0 or hz @ hb >= 0) else -1.0)   # raised part: side swing folded into the forward reach, height kept
        c = np.array([0.0, -f, d[2]]); c *= np.linalg.norm(d) / max(np.linalg.norm(c), 1e-9); Dc.append(c)
    Jc = [np.array([0.0, 0.0, J[0][2]])]
    for c in Dc: Jc.append(Jc[-1] + c)
    Jc = np.array(Jc); snout_c = Jc[-1]; Jc = Jc[:-1]
    Fr = ptframes(D); Fc = ptframes(Dc[:-1]); Fr.append(upframe(snout - J[NB])); Fc.append(upframe(Dc[-1]))
    Rb = [Fc[i] @ Fr[i].transposed() for i in range(NB + 1)]   # rest -> unrolled rotation per bone (NB = Head)
    # jaw: an open mouth = a gap between upper and lower jaw in the front slices of the head
    S_ = surface_points(ob, 120000); _, nn = cKDTree(V).query(S_); Sh = S_[s[nn] >= sh - 0.02 * L]
    fa = (Sh - J[NB]) @ dh; va = Sh[:, 2]; amax = fa.max(); Lh = max(amax, 1e-6); mouth = []
    for ac in np.arange(amax - 0.03 * Lh, 0.25 * Lh, -0.04 * Lh):
        v = np.sort(va[np.abs(fa - ac) < 0.03 * Lh])
        if len(v) < 10: break
        g = np.diff(v); k = np.argmax(g)
        if g[k] < 0.07 * Lh: break
        mouth.append((ac, (v[k] + v[k + 1]) / 2))
    jaw = np.zeros(len(V), bool); hinge = None
    if len(mouth) >= 3 and not args.no_jaw:
        M_ = np.array(mouth); m_, b_ = np.polyfit(M_[:, 0], M_[:, 1], 1) if len(M_) > 2 else (0, M_[0, 1]); ah = M_[:, 0].min() - 0.05 * Lh
        a_v = (V - J[NB]) @ dh; jaw = (s >= sh - 0.02 * L) & (a_v > ah) & (V[:, 2] < m_ * a_v + b_)
        hinge = J[NB] + dh * ah; hinge[2] = m_ * ah + b_; jt = V[jaw][np.argmax(a_v[jaw])]
        log('snake: open mouth found (%d slices), jaw hinge %.2f of the head length back from the snout, %d jaw vertices' % (len(mouth), (amax - ah) / Lh, jaw.sum()))
    else: log('snake: no open mouth (no jaw bone)')
    # weights: by arc position (no bleeding between coils lying side by side), head rigid, jaw rigid
    nbn = NB + 1 + (hinge is not None); Wt = np.zeros((len(V), nbn)); cen = np.append((Sk[:-1] + Sk[1:]) / 2, sh + 0.02 * L)
    x = np.clip(np.interp(s, cen, np.arange(NB + 1)), 0, NB); i0 = np.floor(x).astype(int); fr = x - i0; i1 = np.minimum(i0 + 1, NB)
    Wt[np.arange(len(V)), i0] += 1 - fr; Wt[np.arange(len(V)), i1] += fr
    if hinge is not None: Wt[jaw] = 0; Wt[jaw, NB + 1] = 1
    Jr_all = list(J) ; Jc_all = list(Jc); R_all = list(Rb)
    if hinge is not None: Jr_all.append(hinge); Jc_all.append(Jc[NB] + np.array(Rb[NB] @ Vector(hinge - J[NB]))); R_all.append(Rb[NB])
    Vn = np.zeros_like(V)
    for b in range(nbn):
        k = Wt[:, b] > 0
        if k.any(): Vn[k] += Wt[k, b, None] * ((V[k] - Jr_all[b]) @ np.array(R_all[b]).T + Jc_all[b])
    shift = np.array([-np.median(Vn[:, 0]), -(Vn[:, 1].min() + Vn[:, 1].max()) / 2, -Vn[:, 2].min()])
    Vn += shift; Jc = Jc + shift; snout_c = snout_c + shift; Jc_all = [p + shift for p in Jc_all]; set_verts(ob, Vn)
    lg = float(np.ptp(Vn[:, 1])); hz_ = float(Vn[:, 2].max())
    log('snake: arc %.2f m, %d spine bones (%d on the ground, %d raised), unrolled: %.2f m long, front raised %.2f m' % (L, NB, g0, NB - g0, lg, hz_))
    names = ['sp%02d' % i for i in range(NB)] + ['Head'] + (['jaw'] if hinge is not None else [])
    bones = [('root', None)] + [(names[i], 'root' if i == 0 else names[i - 1]) for i in range(NB)] + [('Head', names[NB - 1])]
    heads = {'root': [0, 0, 0]}; tails = {'root': [0, 0.1 * H, 0]}
    for i in range(NB): heads[names[i]] = Jc[i]; tails[names[i]] = Jc[i + 1] if i + 1 < NB else Jc[NB]
    heads['Head'] = Jc[NB]; tails['Head'] = snout_c
    if hinge is not None:
        bones.append(('jaw', 'Head')); heads['jaw'] = Jc_all[NB + 1]; tails['jaw'] = Jc[NB] + np.array(Rb[NB] @ Vector(jt - J[NB])) + shift
    for sd, sg in (('l', 1), ('r', -1)): bones.append(('ball_' + sd, 'root')); heads['ball_' + sd] = [0.06 * H * sg, 0, 0]; tails['ball_' + sd] = [0.06 * H * sg, -0.05 * H, 0]
    arm = build_armature('Armature', bones, heads, tails); deform = names
    Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-9); ob.vertex_groups.clear(); Gs = [ob.vertex_groups.new(name=nm) for nm in deform]
    for j, g in enumerate(Gs):
        for v in np.nonzero(Wt[:, j] > 1e-3)[0]: g.add([int(v)], float(Wt[v, j]), 'REPLACE')
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    # ---- clips
    fk = FK(arm); rest = fk.rest; sp = names[:NB]; sc = (Sk[:-1] + Sk[1:]) / 2 / sh   # bone position along the body 0 tail .. 1 neck top
    el = [math.atan2(Jc[i + 1][2] - Jc[i][2], -(Jc[i + 1][1] - Jc[i][1])) for i in range(NB)] + [math.atan2(snout_c[2] - Jc[NB][2], -(snout_c[1] - Jc[NB][1]))]
    nr = NB - g0; gl = max(g0, 1); r0 = np.array([rest[n].translation for n in sp[:gl]]); c0 = r0.mean(0); z0 = r0[:, 2].min()
    hd0 = math.atan2(*(lambda v: (v[0], -v[1]))(rest[sp[gl - 1]].translation - rest[sp[0]].translation))
    mo = args.motion if args.motion in ('snake', 'leech') else 'snake'; leech = mo == 'leech'

    def lean_w(lean):   # forward lean of the raised front, most of it at the bottom of the neck
        if nr <= 0: return [0.0] * NB
        wts = np.arange(nr, 0, -1, dtype=float); wts /= wts.sum(); return [0.0] * g0 + list(lean * wts)

    def flat(t=0.05):   # pitch per raised bone that lays the front down (elevation t)
        p = [0.0] * NB; prev = 0.0
        for i in range(g0, NB): p[i] = (el[i] - t) - prev; prev = el[i] - t
        return p, (el[NB] - t) - prev

    def pose(theta=None, pitch=None, neck_yaw=0.0, head_y=0.0, head_p=0.0, head_r=0.0, jaw=0.0, body_t=Vector(), mouth=1.0, balls=None, roll=0.0, anchor=False):
        """theta: heading per ground bone; the raised bones all take neck_yaw. anchor: the neck (front-most ground joint) stays on its rest
        spot and the front keeps facing forward, so the head is steady while the S runs down the body; otherwise the ground part keeps its
        centre and mean heading"""
        theta = list(theta if theta is not None else [0.0] * g0) + [neck_yaw] * nr; pitch = pitch or [0.0] * NB; loc = {}; prev = 0.0
        for i, n in enumerate(sp):
            loc[n] = rot('Z', theta[i] - prev) @ rot('X', pitch[i]); prev = theta[i]
        loc['Head'] = rot('Z', head_y) @ rot('X', head_p) @ rot('Y', head_r)
        if hinge is not None: loc['jaw'] = rot('X', jaw)
        W, P = fk.run(loc)
        if anchor:
            na = sp[min(g0, NB - 1)]; Rr = rot('Y', roll); t = Vector(rest[na].translation) + body_t - Rr @ Vector(P[na])
        else:
            q = np.array([P[n] for n in sp[:gl]]); hd1 = math.atan2(*(lambda v: (v[0], -v[1]))(P[sp[gl - 1]] - P[sp[0]]))
            Rr = rot('Z', hd0 - hd1) @ rot('Y', roll); t = Vector(c0) + body_t - Rr @ Vector(q.mean(0))
        W, P = fk.run(loc, root_r=Rr, root_t=t); dz = z0 - min(P[n].z for n in sp[:gl])
        if abs(dz) > 1e-6: W, P = fk.run(loc, root_r=Rr, root_t=t + Vector((0, 0, dz)))
        R, T, Sc = fk.out(W, P)
        if balls: T.update(balls)
        if leech and mouth != 1.0: Sc['Head'] = (mouth, 1.0, mouth)
        return R, T, Sc
    tw = lambda u, c, w_=0.04: math.exp(-((u - c) / w_) ** 2)
    S0 = 0.32 if not leech else 0.18   # heading swing of the gentle S
    gS = lambda ph, amp=S0, lam=0.75: [amp * math.sin(2 * math.pi * (sc[i] / lam + ph)) * (0.35 + 0.65 * (1 - sc[i] / max(sc[gl - 1], 1e-6))) for i in range(g0)]
    scg = sc[gl - 1] if g0 else 1.0
    env = [0.3 + 0.7 * smooth(0.0, 0.3, (scg - sc[i]) / max(scg, 1e-6)) for i in range(g0)]   # snake S: small at the neck, full from a third of the way back
    sS = lambda ph, amp, lam=0.5: [amp * env[i] * math.sin(2 * math.pi * (sc[i] / lam + ph)) for i in range(g0)]   # S wave (heading per ground bone); ph + = runs to the tail

    def neck_s(a, b):   # raised front bent into an S: the lower half pitched by a (- = back), the upper half by b (+ = forward)
        p = [0.0] * NB; h = max(nr // 2, 1)
        for k in range(nr): p[g0 + k] = (a / h) if k < h else (b / max(nr - h, 1))
        return p
    clips = {}

    def idle(i):   # snake: lies in a loose S that drifts slowly, the raised neck sways in a slow figure eight, tongue-flick gapes
        u = i / 60; w_ = 2 * math.pi * u
        if leech:
            return pose(gS(0.1 * math.sin(w_)), pitch=lean_w(0.15 * math.sin(w_)), neck_yaw=0.28 * math.sin(w_), head_p=-0.1 * math.sin(w_), mouth=1 + 0.12 * math.sin(4 * w_))
        p = [a + b for a, b in zip(lean_w(0.15 * math.sin(2 * w_)), neck_s(-0.25 * math.sin(w_ + 0.6), 0.25 * math.sin(w_ + 0.6)))]
        return pose(sS(0.1 * math.sin(w_), 0.6), pitch=p, neck_yaw=0.35 * math.sin(w_), head_y=-0.28 * math.sin(w_), head_p=-0.1 * math.sin(2 * w_),
                    jaw=-0.15 + 0.3 * (tw(u, 0.3, 0.04) + tw(u, 0.75, 0.04)), anchor=True)
    clips['idle'] = (60, idle)
    lam = 0.75; travel = lam * sh * (0.55 if leech else 0.8)

    def walk(i):   # snake: serpentine slither, a strong S wave runs down the body to the tail while the raised head glides steady; leech: a hump
        u = i / 32; balls = {}   # wave runs to the tail (inchworm), body drifts forward
        for sd, ph in (('l', 0.0), ('r', 0.5)):
            p = (u + ph) % 1.0; sg = 1 if sd == 'l' else -1
            balls['ball_' + sd] = Vector((0.06 * H * sg, -travel / 2 + travel * p / 0.5, 0)) if p < 0.5 else Vector((0.06 * H * sg, travel / 2 - travel * smooth(0, 1, (p - 0.5) / 0.5), 0.3))
        if leech:
            e = [0.35 * max(0.0, math.sin(2 * math.pi * (sc[k] / 0.5 + u))) * (1 - 0.5 * sc[k]) for k in range(g0)]
            pit = [-(e[k] - (e[k - 1] if k else 0.0)) for k in range(g0)] + lean_w(0.12 * math.sin(4 * math.pi * u))[g0:]
            return pose(gS(0, 0.08), pitch=pit, neck_yaw=0.1 * math.sin(2 * math.pi * u), head_p=0.1 * math.sin(4 * math.pi * u), mouth=1 + 0.08 * math.sin(4 * math.pi * u), balls=balls)
        th = sS(u, 0.95); fs = getattr(args, 'front_sway', 0.0) or 0.0; w1 = 2 * math.pi * u   # --front-sway: the raised front rides the wave (sway, bob, roll)
        p = [x + y for x, y in zip(lean_w(0.22 + 0.1 * fs * math.sin(2 * w1 + 0.8)), neck_s(-0.18 * fs * math.sin(w1 + 0.5), 0.22 * fs * math.sin(w1 + 0.5)))]
        return pose(th, pitch=p, neck_yaw=(0.05 + 0.3 * fs) * math.sin(w1), head_y=-(0.05 + 0.22 * fs) * math.sin(w1 - 0.4), head_p=-0.15 + 0.1 * fs * math.sin(2 * w1 + 1.6),
                    head_r=0.12 * fs * math.sin(w1 - 0.8), roll=0.07 * fs * math.sin(w1 + 0.3), jaw=-0.2, body_t=Vector((0, 0, 0.03 * H * fs * max(0.0, math.sin(2 * w1 + 0.8)))), balls=balls, anchor=True)
    clips['walk'] = (32, walk)
    # attack: 27 frames sampled at 12 -> sample k is u = k / 12; the bite lands on sample 5 (u 0.417), sample 4 (u 0.333) is the full coil

    def atk(i):   # snake: coils back (body bunches into a deep S, neck drawn back into an S, mouth gaping), then snaps forward and down into the bite
        u = i / 27; back = smooth(0.0, 0.3, u) * (1 - smooth(0.33, 0.415, u)); st = smooth(0.33, 0.415, u) * (1 - smooth(0.55, 0.95, u))   # (sample 5), recovers
        if leech:
            back = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.44, u)); st = smooth(0.3, 0.44, u) * (1 - smooth(0.62, 1.0, u)); lean = -0.45 * back + 1.05 * st
            return pose(gS(0), pitch=lean_w(lean), head_p=0.2 * back - 0.55 * st, body_t=Vector((0, 0.04 * H * back - 0.25 * H * st, 0)), mouth=1 + 0.3 * smooth(0.25, 0.42, u) * (1 - smooth(0.5, 0.8, u)) - 0.1 * back)
        op = smooth(0.12, 0.33, u) * (1 - smooth(0.42, 0.47, u)); shut = smooth(0.41, 0.46, u) * (1 - smooth(0.6, 0.9, u))
        p = [a + b for a, b in zip(neck_s(-0.7 * back, 0.6 * back), lean_w(-0.3 * back + 1.15 * st))]
        shiv = 0.03 * math.sin(2 * math.pi * 24 * u) * smooth(0.2, 0.3, u) * (1 - smooth(0.33, 0.36, u))   # rattle of tension before the snap
        return pose(sS(0.25, 0.55 + 0.6 * back - 0.35 * st), pitch=p, head_p=0.2 * back - 0.55 * st + shiv, head_y=shiv, jaw=0.55 * op - 0.25 * shut,
                    body_t=Vector((0, 0.12 * H * back - 0.5 * H * st, 0)), anchor=True)
    clips['atk'] = (27, atk); clips['skill'] = (27, atk)

    def hit(i):   # recoil (peak on sample 1 of 8): the front jerks back and up, head thrown back and twisted, body kinks, shaky settle
        u = i / 10
        if leech:
            k = math.sin(math.pi * smooth(0, 0.35, u)) if u < 0.35 else 1 - smooth(0.35, 1, u)
            return pose(gS(0, S0 * (1 + 0.6 * k)), pitch=lean_w(-0.6 * k), neck_yaw=0.3 * k, head_p=0.35 * k, head_y=0.2 * k, body_t=Vector((0, 0.08 * H * k, 0)), mouth=1 - 0.15 * k)
        k = smooth(0, 0.12, u) if u < 0.12 else 1 - smooth(0.12, 1.0, u); sh_ = math.sin(2 * math.pi * 3 * u) * (1 - smooth(0.2, 1.0, u))
        return pose(sS(0.0, 0.55 + 0.5 * k), pitch=[a + b for a, b in zip(lean_w(-0.45 * k), neck_s(-0.2 * k, 0.1 * k))], neck_yaw=0.4 * k + 0.1 * sh_, head_p=0.35 * k, head_y=0.3 * k,
                    head_r=0.3 * k, jaw=0.35 * k, roll=0.12 * sh_, body_t=Vector((0, 0.16 * H * k, 0.02 * H * k)), anchor=True)
    clips['hit'] = (10, hit)
    pf, hf = flat()

    def death(i):   # snake: rears in a spasm, writhes (big fast S waves, body twisting), the front flops to the ground, lies limp half rolled over,
        u = i / 48   # head on its side, mouth open (hold the last frame); leech: the old slump
        if leech:
            j = math.sin(math.pi * smooth(0.0, 0.2, u)); f = smooth(0.15, 0.6, u); b = math.sin(math.pi * smooth(0.55, 0.75, u)) * 0.08
            pit = [pf[k] * f - (0.3 * j if k >= g0 and k == g0 else 0) - b * (k >= g0) for k in range(NB)]
            return pose(gS(0, S0 * (1 + 0.5 * f)), pitch=pit, neck_yaw=0.45 * f, head_p=hf * f - 0.3 * j, head_r=0.9 * f, jaw=0.25 * f, mouth=1 - 0.1 * f, roll=0.0)
        j = math.sin(math.pi * smooth(0.0, 0.18, u)); wr = math.sin(math.pi * smooth(0.0, 0.6, u)); f = smooth(0.25, 0.6, u); b = math.sin(math.pi * smooth(0.6, 0.72, u)) * 0.1
        ph = 1.6 * smooth(0.0, 0.7, u)   # the writhe waves run down the body and stop
        th = [a * (1 - f) + c * f for a, c in zip(sS(ph, 0.55 + 0.9 * wr), sS(0.3, 0.7))]
        pit = [pf[k] * f - (0.35 * j if k == g0 else 0) - b * (k >= g0) for k in range(NB)]
        return pose(th, pitch=pit, neck_yaw=0.35 * wr * math.sin(2 * math.pi * 2 * u) * (1 - f) + 0.5 * f, head_p=hf * f - 0.4 * j, head_r=1.1 * f + 0.4 * wr * (1 - f) * math.sin(2 * math.pi * 3 * u),
                    jaw=0.45 * f + 0.3 * j, roll=0.3 * wr * math.sin(2 * math.pi * 2.5 * u) * (1 - f), anchor=True)
    clips['death'] = (48, death)
    info = {'frames': {}}
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        n_, f_ = clips[nm]; bake(arm, nm, n_, f_); info['frames'][nm] = n_
    return arm, info


# =====================================================================================================================
# 7c. bird: body chain, neck, head, tail fan, 2 legs, 3-segment wings (spread like a T-pose, or folded against the body)
# =====================================================================================================================
def rig_bird(ob, H, args):
    """Spread wings (gull/eagle: the bird T-pose) or folded wings (crow). --fly M: a flying monster hovering M metres up
    (hover flaps, flying walk, dive strike, air tumble, fall + lie with wings splayed); without --fly it stays on the ground
    (head tilts, hops, lunge peck with a half wing flap). The wing hands (primaries) and the tail lag behind the
    wingbeat/body (spring follow-through). ball_l/ball_r are ground markers under the root (walk drift), the feet end in toe_l/toe_r."""
    V = verts(ob); S = surface_points(ob, 120000)
    top = S[S[:, 2] > np.percentile(S[:, 2], 97)]
    if top[:, 1].mean() > np.median(S[:, 1]):   # head end must face -Y
        V[:, :2] *= -1; S[:, :2] *= -1; set_verts(ob, V); log('bird faced backwards: turned 180 deg')
    x, y, z = S.T; ax = np.abs(x); zmax = z.max()
    # body half-width: where the side profile stops being tall (wings are thin)
    bins = np.linspace(0, ax.max(), 41); ext = []
    for a, b in zip(bins, bins[1:]):
        k = (ax >= a) & (ax < b); ext.append(np.ptp(z[k]) if k.sum() > 20 else 0)
    ext = np.array(ext); i0 = int(np.argmax(ext < 0.5 * ext[:3].max())) if (ext < 0.5 * ext[:3].max()).any() else len(ext)
    wb = bins[i0] if i0 < len(ext) else ax.max(); spread = ax.max() > 1.7 * wb
    if getattr(args, 'body_w', None): wb = args.body_w * H; spread = True   # --body-w: wings with long drooping primaries are as tall as the body in profile, so the test above takes them for folded
    if not spread: wb = ax.max()
    B = S[ax < wb]
    # legs: two narrow clusters at the bottom
    zl = 0.08 * H; seen = False; Bf = B[B[:, 1] < np.median(S[:, 1])]   # front half: a long tail hangs down behind the legs
    for zc in np.arange(0.08 * H, 0.6 * H, 0.015 * H):
        sl = Bf[np.abs(Bf[:, 2] - zc) < 0.008 * H]; cl = intervals(sl[:, 0], 0.03 * H) if len(sl) else []
        big = [c for c in cl if c[2] > 3]
        if len(big) == 2 and max(c[1] - c[0] for c in big) < 0.12 * H: zl = zc; seen = True
        elif seen or zc > 0.2 * H: break
    up = B[B[:, 2] > zl + 0.02 * H]
    hz = zmax; head_c = up[up[:, 2] > hz - 0.1 * H].mean(0); hreg = up[up[:, 2] > hz - 0.25 * H]
    beak = hreg[np.argsort(hreg[:, 1])[:10]].mean(0)
    tail_t = up[np.argsort(-up[:, 1])[:10]].mean(0)
    pel = up[up[:, 2] < zl + 0.15 * H].mean(0); pel[0] = 0
    sz = lambda zc, w=0.03: (lambda q: q.mean(0) if len(q) else None)(up[(np.abs(up[:, 2] - zc) < w * H) & (np.abs(up[:, 0]) < 0.6 * wb)])
    if spread:
        Wp = S[ax > wb * 1.05]; zw = np.median(Wp[np.abs(Wp[:, 0]) < wb * 1.4, 2]) if (np.abs(Wp[:, 0]) < wb * 1.4).any() else np.median(Wp[:, 2])
        chest = sz(zw)
    else:
        zw = zl + 0.62 * (hz - zl); chest = sz(zw)
    chest[0] = 0; zh = hz - 0.17 * H; hj = sz(zh, 0.02); hj[0] = 0; nk = sz((chest[2] + zh) / 2, 0.02); nk[0] = 0
    sp1 = (pel + chest) / 2
    J = {'root': np.zeros(3), 'pelvis': pel, 'spine_01': sp1, 'spine_02': chest, 'neck_01': nk, 'Head': hj}
    bones = [('root', None), ('pelvis', 'root'), ('spine_01', 'pelvis'), ('spine_02', 'spine_01'), ('neck_01', 'spine_02'), ('Head', 'neck_01')]
    tails = {'root': [0, 0.1 * H, 0], 'pelvis': sp1, 'spine_01': chest, 'spine_02': nk, 'neck_01': hj, 'Head': beak}
    td = tail_t - pel
    J['tail_01'] = pel + 0.45 * td; J['tail_02'] = pel + 0.75 * td; tails['tail_01'] = J['tail_02']; tails['tail_02'] = tail_t
    bones += [('tail_01', 'pelvis'), ('tail_02', 'tail_01')]
    legs = {}
    for sd, sg in (('l', 1), ('r', -1)):
        P = B[(B[:, 2] < zl + 0.01 * H) & (B[:, 0] * sg > 0)]
        if len(P) < 20: continue
        ft = P[P[:, 2] < 0.04 * H]; toe = ft[np.argsort(ft[:, 1])[:8]].mean(0) if len(ft) else P[np.argmin(P[:, 2])]
        an = P[(P[:, 2] > 0.04 * H) & (P[:, 2] < 0.09 * H)]; an = an.mean(0) if len(an) else toe + [0, 0.03 * H, 0.05 * H]
        kn = P[P[:, 2] > zl - 0.03 * H]; kn = kn.mean(0) if len(kn) else an + [0, 0, 0.1 * H]
        hip = np.array([kn[0] * 0.8, (kn[1] + pel[1]) / 2, zl + 0.08 * H])
        n = {'thigh': 'thigh_' + sd, 'calf': 'calf_' + sd, 'foot': 'foot_' + sd, 'toe': 'toe_' + sd}
        J[n['thigh']] = hip; J[n['calf']] = kn; J[n['foot']] = an; J[n['toe']] = toe
        tails[n['thigh']] = kn; tails[n['calf']] = an; tails[n['foot']] = toe; tails[n['toe']] = toe + [0, -0.03 * H, 0]
        bones += [(n['thigh'], 'pelvis'), (n['calf'], n['thigh']), (n['foot'], n['calf']), (n['toe'], n['foot'])]; legs[sd] = n
    wingmask = {}
    for sd, sg in (('l', 1), ('r', -1)):
        if spread:
            Wq = S[x * sg > wb]; xm = (Wq[:, 0] * sg).max(); span = xm - wb
            def at(f, w=0.03):
                xc = wb + f * span; q = Wq[np.abs(Wq[:, 0] * sg - xc) < w * span]; c = q.mean(0); c[0] = xc * sg; return c
            pts = [at(0.0) * [0.8, 1, 1], at(0.32), at(0.62), Wq[np.argsort(-Wq[:, 0] * sg)[:10]].mean(0)]
            pts[0][1] = at(0.0)[1]; pts[0][2] = at(0.0)[2]
            wingmask[sd] = lambda P, sg=sg: P[:, 0] * sg > 0.85 * wb
        else:   # folded: shoulder high on the side, tip low behind
            hw = lambda zz: np.percentile(np.abs(S[np.abs(S[:, 2] - zz) < 0.03 * H, 0]), 95)
            sh = np.array([0.7 * hw(zw) * sg, chest[1], zw + 0.03 * H])
            side = S[(S[:, 0] * sg > 0.45 * hw(zw)) & (S[:, 1] > chest[1])]; tip = side[np.argsort(side[:, 2] - 0.5 * side[:, 1])[:10]].mean(0)
            pts = [sh, sh + 0.3 * (tip - sh), sh + 0.62 * (tip - sh), tip]
            zr = (min(tip[2], sh[2]) - 0.03 * H, sh[2] + 0.06 * H)

            def wm(P, sg=sg, sh=sh, zr=zr):
                out = np.zeros(len(P), bool)
                for zz in np.arange(zr[0], zr[1], 0.03 * H):
                    k = np.abs(P[:, 2] - zz) < 0.015 * H
                    if k.any(): out |= k & (P[:, 0] * sg > 0.62 * np.percentile(np.abs(P[k, 0]), 95)) & (P[:, 1] > sh[1] - 0.06 * H)
                return out
            wingmask[sd] = wm
        names = ['wing_%s_%d' % (sd, i) for i in (1, 2, 3)]
        for i, nm in enumerate(names):
            J[nm] = pts[i]; tails[nm] = pts[i + 1]; bones.append((nm, 'spine_02' if i == 0 else names[i - 1]))
    for sd, sg in (('l', 1), ('r', -1)): bones.append(('ball_' + sd, 'root')); J['ball_' + sd] = np.array([0.05 * H * sg, 0, 0]); tails['ball_' + sd] = [0.05 * H * sg, -0.05 * H, 0]
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b not in ('root', 'ball_l', 'ball_r')]
    log('bird: %s wings, body half-width %.2f, legs below %.2f, chest %.2f, head %.2f (x height), wingspan %.2f m' % ('spread' if spread else 'folded', wb / H, zl / H, chest[2] / H, hz / H, np.ptp(S[:, 0])))
    tdn = td / np.linalg.norm(td)

    def allow(P, names):
        A = np.ones((len(P), len(names))); z_ = P[:, 2]; wmk = {sd: f(P) for sd, f in wingmask.items()}; anyw = wmk.get('l', 0) | wmk.get('r', 0)
        for j, n in enumerate(names):
            if n.startswith('wing_'): A[~wmk[n[5]], j] = 0
            elif n.startswith(('thigh', 'calf', 'foot', 'toe')):
                A[z_ > zl + (0.06 if n.startswith('thigh') else 0.02) * H, j] = 0; A[P[:, 0] * (1 if n.endswith('_l') else -1) < -0.01 * H, j] = 0
            else:
                if spread: A[np.abs(P[:, 0]) > 1.15 * wb, j] = 0
                else: A[anyw & (np.abs(P[:, 0]) > 0.8 * wb), j] = 0
                if n.startswith('tail'): A[((P - pel) @ tdn) < 0.35 * np.linalg.norm(td), j] = 0
        return A
    skin(ob, arm, deform, H, 'envelope', allow)
    fk = FK(arm); rest = fk.rest; Vh = lambda n: rest[n].translation.copy()
    bax = Vector(chest - pel).normalized(); e0 = math.atan2(bax.z, -bax.y)   # rest body elevation (90 deg = upright)
    log('bird: rest body elevation %.0f deg (hips -> chest)' % math.degrees(e0))
    mo = args.motion; FLY = args.fly; slow = mo == 'eagle'; jerky = mo == 'undead'
    # flap axis: spread wings beat about the body axis; a folded wing (lying back along the side) opens about the axis across it
    fax = {sd: (bax if spread else Vector(np.cross(J['wing_%s_3' % sd] - J['wing_%s_1' % sd], [1, 0, 0])).normalized()) for sd in 'lr'}

    def pose(pitch=0.0, roll=0.0, yaw=0.0, lift=0.0, fwd=0.0, flap=(0.0, 0.0, 0.0), fold=(0.0, 0.0), neck=0.0, head=0.0, head_r=0.0, head_y=0.0, tail=0.0, tail_y=0.0, legs=0.0, side=None):
        """pitch + = nose down about the hips; flap = (shoulder, forearm, hand) angles about the body axis (+ = up); fold = (forearm, hand) sweep back"""
        loc = {'pelvis': rot('Y', roll) @ rot('Z', yaw) @ rot('X', pitch), 'neck_01': rot('X', -neck * 0.6), 'Head': rot('Z', head_y) @ rot('Y', head_r) @ rot('X', -head),
               'spine_02': rot('X', -neck * 0.4), 'tail_01': rot('Z', tail_y * 0.5) @ rot('X', tail * 0.5), 'tail_02': rot('Z', tail_y * 0.5) @ rot('X', tail * 0.5)}
        for sd, sg in (('l', 1), ('r', -1)):
            f = side[sd] if side else flap; fo = fold
            upv = Vector((0, 0, 1)); bx = fax[sd]
            loc['wing_%s_1' % sd] = Matrix.Rotation(f[0] * sg, 3, bx)
            loc['wing_%s_2' % sd] = Matrix.Rotation(-fo[0] * sg, 3, upv) @ Matrix.Rotation(f[1] * sg, 3, bx)
            loc['wing_%s_3' % sd] = Matrix.Rotation(-fo[1] * sg, 3, upv) @ Matrix.Rotation(f[2] * sg, 3, bx)
        for sd, n in legs_n.items(): loc[n['thigh']] = rot('X', legs); loc[n['calf']] = rot('X', 0.4 * legs)   # + = legs swept back (tucked in flight)
        W, P = fk.run(loc, root_t=Vector((0, -fwd, lift)))
        return fk.out(W, P)
    legs_n = legs
    tw = lambda u, c, w_=0.04: math.exp(-((u - c) / w_) ** 2)
    jk = (lambda u, n=8: (math.floor(u * n) + smooth(0, 0.35, (u * n) % 1)) / n) if jerky else (lambda u: u)

    def wing(ph, amp, lag=0.12):   # flap with the forearm and the primaries lagging behind (follow-through)
        c = lambda p: math.cos(2 * math.pi * p)
        return (amp * c(ph), amp * 0.35 * c(ph - lag), amp * 0.45 * c(ph - 2 * lag)), (0.25 * max(0, math.sin(2 * math.pi * ph)), 0.35 * max(0, math.sin(2 * math.pi * (ph - lag))))
    clips = {}; balls = lambda u, d: {('ball_' + sd): Vector((0.05 * H * sg, -d / 2 + d * ((u + ph) % 1.0) / 0.5, 0)) if (u + ph) % 1.0 < 0.5 else Vector((0.05 * H * sg, d / 2 - d * smooth(0, 1, ((u + ph) % 1.0 - 0.5) / 0.5), 0.3)) for sd, sg, ph in (('l', 1, 0), ('r', -1, 0.5))}
    if FLY:
        flat = e0 - math.radians(25)   # hover: body 25 deg up; flying: 5 deg
        nI = 48 if slow else 36; nW = 40 if slow else 32

        def idle(i):
            u = jk(i / nI); ph = 2 * u; f, fo = wing(ph, 0.75 if slow else 0.65)
            tilt = (0.25 * tw(i / nI, 0.3, 0.06) - 0.3 * tw(i / nI, 0.7, 0.06)) if jerky else 0.1 * math.sin(2 * math.pi * u)
            return pose(pitch=flat, lift=FLY + 0.05 * H * math.sin(2 * math.pi * ph + 1.2), flap=f, fold=fo, neck=flat * 0.8, head=0.0, head_r=tilt, tail=-0.15 * math.cos(2 * math.pi * ph - 1.5),
                        legs=0.3, roll=0.04 * math.sin(2 * math.pi * u))
        clips['idle'] = (nI, idle)

        def walk(i):
            u = jk(i / nW); ph = 2 * u; f, fo = wing(ph, 0.6 if slow else 0.55); p = e0 - math.radians(5)
            R, T, Sc = pose(pitch=p, lift=FLY + 0.04 * H * math.sin(2 * math.pi * ph + 1.2), flap=f, fold=fo, neck=p * 0.85, tail=-0.12 * math.cos(2 * math.pi * ph - 1.5), legs=0.5, roll=0.05 * math.sin(2 * math.pi * u))
            T.update(balls(i / nW, 1.6 * FLY)); return R, T, Sc
        clips['walk'] = (nW, walk)

        def atk(i):   # rise and wind up, dive at the target (lands on sampled frame 5 of 12), climb back to the hover
            u = i / 30; uj = jk(u); wu = smooth(0.0, 0.3, uj) * (1 - smooth(0.3, 0.45, uj)); dv = smooth(0.3, 0.45, uj) * (1 - smooth(0.55, 1.0, uj))
            ph = 2 * smooth(0.45, 1.0, uj); f, fo = wing(ph, 0.6)
            fl = tuple(a * (1 - wu - dv) + b for a, b in zip(f, (0.9 * wu + 0.75 * dv, 0.3 * wu + 0.4 * dv, 0.2 * wu + 0.5 * dv)))
            fo2 = (fo[0] * (1 - dv) + 0.5 * dv, fo[1] * (1 - dv) + 0.7 * dv)
            talon = slow   # eagle: feet thrown forward; gull/crow: beak first
            p = e0 - math.radians(25) + (-0.25 * wu + (0.15 if talon else 0.9) * dv)
            return pose(pitch=p, lift=FLY * (1 + 0.15 * wu - 0.6 * dv), fwd=0.12 * wu * -1 + 0.55 * FLY * dv, flap=fl, fold=fo2, neck=p * 0.8 - (0.3 * dv if not talon else 0), head=(0.4 * dv if not talon else 0),
                        legs=0.3 * (1 - dv) + (-1.0 * dv if talon else 0.6 * dv), tail=0.3 * dv)
        clips['atk'] = (30, atk); clips['skill'] = (30, atk)

        def hit(i):   # knocked back, tumbling wobble in the air
            u = i / 14; k = math.exp(-3 * u) * math.sin(math.pi * smooth(0, 0.15, u) + 0.0); wob = math.exp(-3 * u) * math.sin(2 * math.pi * 1.5 * u)
            f, fo = wing(2 * u, 0.5)
            return pose(pitch=e0 - math.radians(25) - 0.4 * k, roll=0.6 * wob, lift=FLY + 0.12 * H * k, fwd=-0.12 * H * k, flap=tuple(a + 0.5 * k for a in f), fold=fo, neck=(e0 - 0.7) * 0.8, head=-0.4 * k, legs=0.3)
        clips['hit'] = (14, hit)

        def death(i):   # struck: flails, drops to the ground, lies belly-down with the wings splayed (hold)
            u = i / 48; j = math.sin(math.pi * smooth(0.0, 0.15, u)); fall = smooth(0.12, 0.55, u) ** 1.6; land = smooth(0.5, 0.62, u)
            fl = 0.8 * j * math.sin(2 * math.pi * 3 * u) * (1 - land) - 0.05 * land
            lie = e0 - math.radians(5); lz = -float(Vh('pelvis').z) + 0.12 * H
            return pose(pitch=(e0 - math.radians(25)) * (1 - fall) + lie * fall, roll=0.25 * fall + (0.3 * j if jerky else 0), lift=FLY * (1 - fall) + lz * land + 0.04 * H * math.sin(math.pi * smooth(0.55, 0.7, u)),
                        flap=(fl, -0.1 * land, -0.15 * land), fold=(0.15 * land, 0.25 * land), neck=lie * 0.2 * land, head=-0.6 * land, head_r=0.9 * land, head_y=0.3 * land, legs=0.6, tail=-0.1 * land)
        clips['death'] = (48, death)
    else:   # ground bird (crow)
        HF = args.wing_open   # how far the folded wing may open (rad)

        def idle(i):
            u = i / 60; w_ = 2 * math.pi * u
            rf = 0.06 * math.sin(2 * math.pi * 12 * u) * (tw(u, 0.55, 0.05))   # feather ruffle: a quick shiver
            return pose(head_r=0.35 * tw(u, 0.25, 0.08) - 0.3 * tw(u, 0.8, 0.07), head_y=0.25 * math.sin(w_), head=0.08 * math.sin(2 * w_), roll=rf, neck=0.03 * math.sin(w_),
                        flap=(0.12 * HF * tw(u, 0.55, 0.05), 0, 0), tail=0.1 * math.sin(w_) + rf * 2)
        clips['idle'] = (60, idle)

        def walk(i):   # two hops per loop
            u = i / 24; p = (2 * u) % 1.0; air = math.sin(math.pi * smooth(0.2, 0.8, p)); crouch = tw(p, 0.1, 0.08) + tw(p, 0.92, 0.06)
            R, T, Sc = pose(lift=0.12 * H * air - 0.04 * H * crouch, pitch=0.1 * crouch - 0.05 * air, legs=-0.2 * air, flap=(0.25 * HF * air, 0, 0), head=0.1 * air, tail=0.2 * air)
            T.update(balls(i / 24, 0.35 * H)); return R, T, Sc
        clips['walk'] = (24, walk)

        def atk(i):   # rears back, half-opens the wings, lunges into a peck (lands on sampled frame 5 of 12)
            u = i / 27; bk = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.44, u)); ln = smooth(0.3, 0.44, u) * (1 - smooth(0.62, 1.0, u)); op = smooth(0.1, 0.38, u) * (1 - smooth(0.55, 0.9, u))
            return pose(pitch=-0.25 * bk + 0.55 * ln, fwd=-0.05 * H * bk + 0.2 * H * ln, flap=(HF * op, 0.3 * HF * op, 0.3 * HF * op), neck=-0.25 * bk + 0.3 * ln, head=0.2 * bk + 0.3 * ln, tail=-0.3 * bk + 0.3 * ln, lift=0.03 * H * ln)
        clips['atk'] = (27, atk); clips['skill'] = (27, atk)

        def hit(i):
            u = i / 10; k = math.sin(math.pi * smooth(0, 0.35, u)) if u < 0.35 else 1 - smooth(0.35, 1, u)
            return pose(pitch=-0.25 * k, fwd=-0.08 * H * k, flap=(0.8 * HF * k, 0.25 * HF * k, 0.25 * HF * k), head=-0.35 * k, head_r=0.3 * k, roll=0.08 * k)
        clips['hit'] = (10, hit)

        def death(i):   # topples onto its side, wings limp, legs curl (hold)
            u = i / 40; f = smooth(0.15, 0.65, u); j = math.sin(math.pi * smooth(0.0, 0.2, u))
            ww = float(np.percentile(np.abs(S[:, 0]), 98)); Rr = rot('Y', -math.radians(85) * f); pv = Vector((-ww, 0, 0))
            R, T, Sc = pose(flap=(0.5 * HF * j, 0, 0), head=-0.5 * f, head_r=0.4 * f, legs=0.7 * f, pitch=0.2 * f, tail=-0.2 * f)
            Rw = {n: Rr @ r for n, r in R.items()}; Tw = {n: pv + Rr @ (Vector(t) - pv) for n, t in T.items()}
            return Rw, Tw, Sc
        clips['death'] = (40, death)
    info = {'frames': {}, 'fly': FLY}
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        n_, f_ = clips[nm]; bake(arm, nm, n_, f_); info['frames'][nm] = n_
    return arm, info


# =====================================================================================================================
# 7b. insect (hornet / wasp / bee): a rigid flying body (head, thorax, abdomen), two wing pairs and the legs hanging below.
# The source is modelled level-ish, head at -Y. Wings buzz: the beat is locked to the sheet sampling so every sampled
# frame alternates wings up / wings down (a strobe that reads as a blur of wingbeats); the body bobs, the abdomen pumps
# and the attack curls the abdomen under and jabs the sting forward.
# =====================================================================================================================
def rig_insect(ob, H, args):
    V = verts(ob); S = surface_points(ob, 120000); x, y, z = S.T; ax = np.abs(x)
    core = S[ax < 0.06 * H]
    # wings: thin sheets high up, out to the sides (the widest, highest surface)
    zw0 = np.percentile(S[ax > 0.8 * ax.max(), 2], 5)   # lowest wing height far out
    wing = lambda P: (P[:, 2] > zw0 - 0.08 * H) & (np.abs(P[:, 0]) > 0.12 * H) & (P[:, 1] < np.percentile(core[:, 1], 45))
    Wm = S[wing(S)]
    body = S[~wing(S)]
    # body parts along the core: abdomen = the rear mass, head = the front mass, thorax between them (where the wings root)
    yr = core[:, 1]; y0, y1 = yr.min(), yr.max(); L = y1 - y0
    root_w = {}
    for sd, sg in (('l', 1), ('r', -1)):
        q = Wm[Wm[:, 0] * sg > 0]; inner = q[np.argsort(np.abs(q[:, 0]))[:200]].mean(0); tip = q[np.argsort(-np.hypot(q[:, 0], q[:, 1] - inner[1]))[:30]].mean(0)
        root_w[sd] = (inner, tip)
    tc = np.array([0.0, (root_w['l'][0][1] + root_w['r'][0][1]) / 2, (root_w['l'][0][2] + root_w['r'][0][2]) / 2 - 0.12 * H])   # thorax centre, under the wing roots
    ab = core[core[:, 1] > tc[1] + 0.1 * L]; ac = ab.mean(0); ac[0] = 0; sting = core[np.argsort(-core[:, 1])[:20]].mean(0); sting[0] = 0
    hd = core[core[:, 1] < tc[1] - 0.05 * L]; hc = hd.mean(0) if len(hd) else tc + [0, -0.2 * L, -0.1 * H]; hc[0] = 0
    face = hd[np.argsort(hd[:, 1])[:30]].mean(0) if len(hd) else hc + (hc - tc); face[0] = 0
    nk = (tc + hc) / 2; pt = tc + 0.55 * (ac - tc); mid = ac + 0.3 * (sting - ac)
    log('insect: thorax %s head %s abdomen %s sting %s (m)' % tuple(np.round(v, 2).tolist() for v in (tc, hc, ac, sting)))
    J = {'root': np.zeros(3), 'pelvis': tc, 'Head': nk, 'tail_01': pt, 'tail_02': mid}
    tails = {'root': [0, 0.1 * H, 0], 'pelvis': tc + [0, 0, 0.1 * H], 'Head': face, 'tail_01': mid, 'tail_02': sting}
    bones = [('root', None), ('pelvis', 'root'), ('Head', 'pelvis'), ('tail_01', 'pelvis'), ('tail_02', 'tail_01')]
    for sd in 'lr':
        r_, t_ = root_w[sd]; J['wing_%s_1' % sd] = r_; tails['wing_%s_1' % sd] = t_; bones.append(('wing_%s_1' % sd, 'pelvis'))
        sg = 1 if sd == 'l' else -1; lg = np.array([0.18 * H * sg, tc[1], tc[2] - 0.1 * H]); J['legs_' + sd] = lg; tails['legs_' + sd] = lg + [0.1 * H * sg, 0.3 * L, -0.25 * H]; bones.append(('legs_' + sd, 'pelvis'))
    for sd, sg in (('l', 1), ('r', -1)): bones.append(('ball_' + sd, 'root')); J['ball_' + sd] = np.array([0.05 * H * sg, 0, 0]); tails['ball_' + sd] = [0.05 * H * sg, -0.05 * H, 0]
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b not in ('root', 'ball_l', 'ball_r')]

    def post(P, names, W0):   # rigid parts with soft seams (no envelope smearing between the parts)
        ix = {n: i for i, n in enumerate(names)}; W = np.zeros((len(P), len(names)))
        wm = wing(P); legm = (~wm) & (np.abs(P[:, 0]) > 0.15 * H) & (P[:, 2] < tc[2] + 0.05 * H)
        cen = np.array([tc, hc, ac, sting]); d = np.linalg.norm(P[:, None, :] - cen[None], axis=2); e = np.exp(-(d - d.min(1, keepdims=True)) / (0.035 * H)); e /= e.sum(1, keepdims=True)
        W[:, ix['pelvis']] = e[:, 0]; W[:, ix['Head']] = e[:, 1]
        u = np.clip(((P - ac) @ (sting - ac)) / max(np.dot(sting - ac, sting - ac), 1e-9), 0, 1); s2 = smooth_arr(0.15, 0.6, u)
        W[:, ix['tail_01']] = (e[:, 2] + e[:, 3]) * (1 - s2); W[:, ix['tail_02']] = (e[:, 2] + e[:, 3]) * s2
        for sd, sg in (('l', 1), ('r', -1)):
            k = wm & (P[:, 0] * sg > 0); W[k] = 0; W[k, ix['wing_%s_1' % sd]] = 1
            k = legm & (P[:, 0] * sg > 0); f = np.clip((np.abs(P[k, 0]) - 0.15 * H) / (0.06 * H), 0, 1)
            W[k] *= (1 - f)[:, None]; W[k, ix['legs_' + sd]] += f
        return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    skin(ob, arm, deform, H, 'envelope', None, post)
    fk = FK(arm); FLY = args.fly or 0.9
    bx = Vector((0, 1, 0))
    wax = {sd: Vector(np.cross(root_w[sd][1] - root_w[sd][0], [0, 0, 1])).normalized() for sd in 'lr'}   # flap hinge: across the wing, level

    def pose(pitch=0.0, roll=0.0, yaw=0.0, lift=0.0, fwd=0.0, wing_=(0.0, 0.0), head=0.0, head_y=0.0, ab1=0.0, ab2=0.0, legs=0.0):
        """pitch + = nose down about the thorax; wing_ = (left, right) flap (+ = up); ab + = abdomen curls under"""
        pitch = pitch + math.radians(args.nose_up); head = head - math.radians(args.head_up)   # (on this rig + pitch turned out to lift the nose)   # --nose-up / --head-up: a constant lift on top of every motion
        loc = {'pelvis': rot('Y', roll) @ rot('Z', yaw) @ rot('X', -pitch), 'Head': rot('Z', head_y) @ rot('X', -head),
               'tail_01': rot('X', ab1), 'tail_02': rot('X', ab2)}
        for sd, sg, f in (('l', 1, wing_[0]), ('r', -1, wing_[1])):
            loc['wing_%s_1' % sd] = Matrix.Rotation(-f, 3, wax[sd]) if sg > 0 else Matrix.Rotation(-f, 3, wax[sd])
            loc['legs_' + sd] = rot('X', legs) @ rot('Y', 0.1 * legs * sg)
        W, P = fk.run(loc, root_t=Vector((0, -fwd, lift)))
        return fk.out(W, P)
    # which sign of rotation about wax lifts the wing tip: test on the rest
    for sd in 'lr':
        t = Vector(root_w[sd][1] - root_w[sd][0])
        if (Matrix.Rotation(-0.3, 3, wax[sd]) @ t).z < t.z: wax[sd] = -wax[sd]
    UP, DN = 0.55, -0.45
    buzz = lambda k: UP if k % 2 == 0 else DN   # sampled frame k of the sheet: alternate
    def wb(i, n, cols):   # wing angle at baked frame i of n, locked to 'cols' samples per loop (sample k = frame k*n/cols)
        k = i * cols / n; f = k - math.floor(k); a = buzz(int(math.floor(k))); b = buzz(int(math.floor(k)) + 1); return a + (b - a) * f
    clips = {}; balls = lambda u, d: {('ball_' + sd): Vector((0.05 * H * sg, -d / 2 + d * ((u + ph) % 1.0) / 0.5, 0)) if (u + ph) % 1.0 < 0.5 else Vector((0.05 * H * sg, d / 2 - d * smooth(0, 1, ((u + ph) % 1.0 - 0.5) / 0.5), 0.3)) for sd, sg, ph in (('l', 1, 0), ('r', -1, 0.5))}
    nI, nW = 36, 32

    def idle(i):
        u = i / nI; w = wb(i, nI, 12); s = math.sin(2 * math.pi * u)
        return pose(pitch=-0.05 + 0.04 * math.sin(2 * math.pi * 2 * u), lift=FLY + 0.05 * H * math.sin(2 * math.pi * 2 * u), wing_=(w, w), roll=0.05 * s, yaw=0.05 * math.sin(2 * math.pi * u + 1),
                    head=0.06 * math.sin(2 * math.pi * u + 0.5), head_y=0.08 * math.sin(2 * math.pi * u), ab1=0.08 * math.sin(2 * math.pi * 2 * u - 1), ab2=0.06 * math.sin(2 * math.pi * 2 * u - 1.6), legs=0.15 + 0.05 * s)
    clips['idle'] = (nI, idle)

    def walk(i):   # flying forward: nose down a little, legs trailing back, a sway
        u = i / nW; w = wb(i, nW, 16); s = math.sin(2 * math.pi * u)
        R, T, Sc = pose(pitch=0.12, lift=FLY + 0.04 * H * math.sin(2 * math.pi * 2 * u), wing_=(w, w), roll=0.08 * s, yaw=0.04 * s, head=-0.05, ab1=0.06 * math.sin(2 * math.pi * 2 * u), ab2=0.08 * math.sin(2 * math.pi * 2 * u - 0.7), legs=0.35)
        T.update(balls(u, 1.2 * FLY)); return R, T, Sc
    clips['walk'] = (nW, walk)

    def atk(i):   # rear back, curl the abdomen under, dart forward and jab the sting (lands on sampled frame 5 of 12), back to the hover
        u = i / 30; wu = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.42, u)); jb = smooth(0.3, 0.42, u) * (1 - smooth(0.55, 0.95, u)); w = wb(i, 30, 16)
        return pose(pitch=-0.25 * wu + 0.2 * jb, lift=FLY + 0.08 * H * wu - 0.15 * FLY * jb, fwd=-0.08 * H * wu + 0.3 * H * jb, wing_=(w, w), ab1=0.5 * wu + 0.9 * jb, ab2=0.4 * wu + 0.7 * jb, head=-0.15 * wu + 0.1 * jb, legs=0.1 - 0.3 * jb)
    clips['atk'] = (30, atk); clips['skill'] = (30, atk)

    def hit(i):
        u = i / 14; k = math.sin(math.pi * smooth(0, 0.25, u)) if u < 0.25 else 1 - smooth(0.25, 1, u); wob = math.exp(-3 * u) * math.sin(2 * math.pi * 1.5 * u); w = wb(i, 14, 8)
        return pose(pitch=-0.35 * k, roll=0.5 * wob, lift=FLY + 0.1 * H * k, fwd=-0.12 * H * k, wing_=(w + 0.3 * k, w + 0.3 * k), head=-0.3 * k, ab1=-0.3 * k, legs=0.2)
    clips['hit'] = (14, hit)

    def death(i):   # stops buzzing, drops, lands on its side, legs curl (hold)
        u = i / 48; j = math.sin(math.pi * smooth(0.0, 0.15, u)); fall = smooth(0.1, 0.5, u) ** 1.6; land = smooth(0.45, 0.6, u)
        w = wb(i, 48, 12) * (1 - smooth(0.1, 0.4, u)) - 0.2 * land
        lz = -float(fk.rest['pelvis'].translation.z) + 0.2 * H
        return pose(pitch=-0.3 * j + 0.15 * fall, roll=1.35 * land + 0.3 * j * math.sin(2 * math.pi * 3 * u), lift=FLY * (1 - fall) + (lz + float(fk.rest['pelvis'].translation.z) - 0.0) * 0 + lz * land + 0.03 * H * math.sin(math.pi * smooth(0.5, 0.65, u)),
                    wing_=(w, w * (1 - land) + 0.3 * land), head=0.3 * land, ab1=0.5 * land, ab2=0.4 * land, legs=-0.6 * land)
    clips['death'] = (48, death)
    info = {'frames': {}, 'fly': FLY}
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        n_, f_ = clips[nm]; bake(arm, nm, n_, f_); info['frames'][nm] = n_
    return arm, info


# =====================================================================================================================
# 8. blob (slime / elemental / ghost): a short vertical chain, squash & stretch with bone scale
# =====================================================================================================================
def rig_blob(ob, H, args):
    V = verts(ob); w = float(np.ptp(V[:, 0])); d = float(np.ptp(V[:, 1]))
    J = {'root': [0, 0, 0], 'pelvis': [0, 0, 0.02 * H], 'spine_01': [0, 0, 0.42 * H], 'Head': [0, 0, 0.72 * H], 'ball_l': [0.2 * w, 0, 0], 'ball_r': [-0.2 * w, 0, 0]}
    bones = [('root', None), ('pelvis', 'root'), ('spine_01', 'pelvis'), ('Head', 'spine_01'), ('ball_l', 'root'), ('ball_r', 'root')]
    tails = {'root': [0, 0, 0.1 * H], 'pelvis': J['spine_01'], 'spine_01': J['Head'], 'Head': [0, 0, H], 'ball_l': [0.2 * w, 0, 0.05 * H], 'ball_r': [-0.2 * w, 0, 0.05 * H]}
    arm = build_armature('Armature', bones, J, tails)
    # weights by height: soft bands, so the top can sway and the whole body squashes from the base
    names = ['pelvis', 'spine_01', 'Head']; P = verts(ob); zz = P[:, 2] / H
    Wt = np.stack([np.clip(1 - zz / 0.45, 0, 1) ** 1.2, np.clip(1 - np.abs(zz - 0.5) / 0.35, 0, 1), np.clip((zz - 0.55) / 0.35, 0, 1) ** 1.2], 1) + 1e-4
    Wt /= Wt.sum(1, keepdims=True); ob.vertex_groups.clear()
    for j, n in enumerate(names):
        g = ob.vertex_groups.new(name=n)
        for v in np.nonzero(Wt[:, j] > 0.01)[0]: g.add([int(v)], float(Wt[v, j]), 'REPLACE')
    for b in arm.data.bones: b.use_deform = b.name in names
    ob.parent = arm; md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    log('blob: height-band weights on 3 bones')
    E = lambda x=0, y=0, z=0: (rot('X', x) @ rot('Y', y) @ rot('Z', z)).to_quaternion()

    def key(nm, n, fn):
        arm.animation_data_create(); act = bpy.data.actions.new(nm); arm.animation_data.action = act
        for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        for i in range(n + 1):
            u = i / n; K = fn(u)
            for pb in arm.pose.bones:
                loc, q, sc = K.get(pb.name, ((0, 0, 0), Quaternion(), (1, 1, 1)))
                pb.location = loc; pb.rotation_quaternion = q; pb.scale = sc
                for p in ('location', 'rotation_quaternion', 'scale'): pb.keyframe_insert(p, frame=i)
        tr = arm.animation_data.nla_tracks.new(); tr.name = nm; tr.strips.new(nm, 0, act); arm.animation_data.action = None
    # every bone points up: local Y = up, X = side, Z = forward (world -Y, the front); +x rotation leans forward
    sq = lambda a: (1 + 0.5 * a, 1 - a, 1 + 0.5 * a)   # squash (a>0) / stretch (a<0), volume-ish

    def ball(u, stride, contact):
        # virtual feet for hero2's stride measurement: slide back on the ground while touching it
        s = (u % 1.0)   # slides back on the ground for 80% of the cycle, then hops forward in the air (not counted as stride)
        yb, up = (stride / 2 - stride * s / 0.8, 0.0) if s < 0.8 else (-stride / 2 + stride * (s - 0.8) / 0.2, 0.15 * H)
        return {'ball_l': ((0, up, yb), Quaternion(), (1, 1, 1)), 'ball_r': ((0, up, yb), Quaternion(), (1, 1, 1))}

    def idle(u):
        s = math.sin(2 * math.pi * u)
        return {'pelvis': ((0, 0, 0), Quaternion(), sq(0.05 * s)), 'spine_01': ((0, 0, 0), E(z=0.06 * math.sin(2 * math.pi * u + 1)), (1, 1, 1)), 'Head': ((0, 0, 0), E(x=0.05 * s), (1, 1, 1))}

    def walk(u):   # two hops per loop
        p = (2 * u) % 1.0; air = math.sin(math.pi * min(p / 0.6, 1)) if p < 0.6 else 0; land = math.sin(math.pi * (p - 0.6) / 0.4) if p >= 0.6 else 0
        K = {'root': ((0, 0.18 * H * air, 0), Quaternion(), (1, 1, 1)), 'pelvis': ((0, 0, 0), E(x=0.12 * air), sq(0.18 * land - 0.1 * air)),
             'Head': ((0, 0, 0), E(x=-0.1 * land), (1, 1, 1))}
        K.update({k: ((0, -0.18 * H * air + v[0][1], v[0][2]), v[1], v[2]) for k, v in ball(2 * u, 0.25 * w, True).items()}); return K

    def atk(u):
        back = smooth(0, 0.35, u) * (1 - smooth(0.35, 0.5, u)); hit = smooth(0.35, 0.5, u) * (1 - smooth(0.6, 1, u))
        return {'root': ((0, 0.05 * H * hit, 0.18 * d * hit - 0.1 * d * back), Quaternion(), (1, 1, 1)),
                'pelvis': ((0, 0, 0), E(x=-0.25 * back + 0.35 * hit), sq(0.25 * back - 0.25 * hit)), 'Head': ((0, 0, 0), E(x=0.25 * hit), (1, 1, 1))}

    def skill(u):
        up = math.sin(math.pi * smooth(0.15, 0.7, u)); slam = math.sin(math.pi * smooth(0.65, 0.95, u)); pre = math.sin(math.pi * smooth(0, 0.2, u))
        return {'root': ((0, 0.45 * H * up, 0), E(y=2 * math.pi * smooth(0.15, 0.7, u)), (1, 1, 1)),
                'pelvis': ((0, 0, 0), Quaternion(), sq(0.3 * pre + 0.35 * slam - 0.2 * up))}

    def hit(u):
        k = math.sin(math.pi * smooth(0, 0.4, u)) * (1 - smooth(0.4, 1, u) * 0.6) if u < 1 else 0; wob = math.sin(5 * math.pi * u) * (1 - u)
        return {'root': ((0, 0, -0.12 * d * k), Quaternion(), (1, 1, 1)), 'pelvis': ((0, 0, 0), E(x=-0.2 * k), sq(0.25 * k + 0.08 * wob))}

    def death(u):
        f = smooth(0.1, 0.8, u); pop = math.sin(math.pi * smooth(0, 0.2, u))
        return {'pelvis': ((0, 0, 0), Quaternion(), (1 + 0.7 * f, 1 - 0.85 * f + 0.2 * pop, 1 + 0.7 * f)), 'Head': ((0, 0, 0), E(x=-0.3 * f), (1, 1, 1))}
    for nm, n, fn in (('idle', 60, idle), ('walk', 32, walk), ('atk', 27, atk), ('skill', 45, skill), ('hit', 10, hit), ('death', 45, death)):
        key(nm, n, fn)
    return arm, {}


# =====================================================================================================================
# 9. export + registry
# =====================================================================================================================
def destretch(arm, ob, thr, keep=None, iters=240, seam=False):
    """--destretch: a text-to-3D body is one fused skin (pelt, belt, loincloth, straps all welded to the flesh), so wherever two
    neighbouring vertices follow different bones the face between them is pulled into a plank as soon as the bones part. Every clip is
    sampled; where an edge grows past thr x its bind length in any sample, the weights round it are relaxed towards their neighbours
    (a fold of cloth between the thighs ends up shared by both, a strap from chest to arm bends along its length), until nothing
    stretches. keep: vertices that never change (the weapon rigid in the fist). Weights stay at 4 bones a vertex, as the game loads them."""
    me = ob.data; nv = len(me.vertices); bones = [b.name for b in arm.data.bones if b.name in ob.vertex_groups]; bi = {n: i for i, n in enumerate(bones)}; nb = len(bones)
    gi = {g.index: bi[g.name] for g in ob.vertex_groups if g.name in bi}; W = np.zeros((nv, nb), np.float32)
    for v in me.vertices:
        for g in v.groups:
            if g.group in gi: W[v.index, gi[g.group]] = g.weight
    def top4(W):
        idx = np.argpartition(-W, 3, axis=1)[:, :4]; out = np.zeros_like(W); r = np.arange(len(W))[:, None]; out[r, idx] = W[r, idx]; sm = out.sum(1, keepdims=True); sm[sm < 1e-8] = 1; return out / sm
    W = top4(W); W0 = W.copy()
    P = np.ones((nv, 4), np.float32); P[:, :3] = np.array([ob.matrix_world @ v.co for v in me.vertices], np.float32) @ np.array(arm.matrix_world.inverted().to_3x3()).T + np.array(arm.matrix_world.inverted().translation)
    # the skin comes in thousands of UV islands (vertices doubled along every seam): everything below works on the welded surface, or each island relaxes on
    # its own and they drift apart as flakes
    _, first, inv = np.unique(np.round(P[:, :3] / 1e-5).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); nvf = nv; nv = len(first); W0f = W0
    cnt = np.bincount(inv, minlength=nv).astype(np.float32); Ww = np.zeros((nv, nb), np.float32); np.add.at(Ww, inv, W); W = top4(Ww / cnt[:, None]); W0 = W.copy(); P = P[first]
    if keep is not None and len(keep) == nvf: kw = np.zeros(nv, bool); kw[inv[np.asarray(keep, bool)]] = True; keep = kw
    E = np.unique(np.sort(inv[np.array([e.vertices[:] for e in me.edges], np.int64)], axis=1), axis=0); E = E[E[:, 0] != E[:, 1]]
    L0 = np.linalg.norm(P[E[:, 0], :3] - P[E[:, 1], :3], axis=1); ok = L0 > 1e-6; E = E[ok]; L0 = L0[ok]
    # skinning matrices of every sample (armature space)
    ad = arm.animation_data; mute = [(t, t.mute) for t in ad.nla_tracks] if ad else []; M = []
    for t, _ in mute: t.mute = True
    for act in [a for a in bpy.data.actions]:
        ad.action = act; f0, f1 = act.frame_range; n = 10 if f1 - f0 > 20 else 7
        for k in range(n):
            bpy.context.scene.frame_set(int(round(f0 + (f1 - f0) * k / (n - 1)))); bpy.context.view_layer.update()
            M.append(np.array([np.array(arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted())[:3] for b in bones], np.float32))
    ad.action = None
    for t, m in mute: t.mute = m
    for pb in arm.pose.bones: pb.matrix_basis = Matrix()
    bpy.context.scene.frame_set(0); M = np.array(M); ns = len(M)   # ns x nb x 3 x 4
    Mf = M.reshape(ns, nb, 12)
    fixed = np.zeros(nv, bool) if keep is None or len(keep) != nv else np.asarray(keep, bool).copy()
    # limb cores never change: relaxing a cloak fused over an arm dissolved the arm itself (the bracer stayed at the hip while the fist rose). Forearms, hands,
    # shins and feet are fixed whole; of the upper arm / thigh only the flesh inside the limb's own radius (measured on the forearm / shin), past the first third
    def segd(a_, b_):
        d = b_ - a_; t = np.clip(((P[:, :3] - a_) @ d) / max(float(d @ d), 1e-9), 0, 1); return np.linalg.norm(P[:, :3] - (a_ + t[:, None] * d), axis=1), t
    hd = lambda n: np.array(arm.data.bones[n].head_local, np.float32); core = 0; lim = np.full(nv, -1, np.int32); chains = []
    for sd in ('r', 'l'):
        for up, lo, end, far, t0 in (('upperarm_', 'lowerarm_', 'hand_', ('lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'finger'), 0.3), ('thigh_', 'calf_', 'foot_', ('calf', 'foot', 'ball', 'toe'), 0.35)):
            if not all(n + sd in bi for n in (up, lo, end)): continue
            fb = [bi[n] for n in bones if n.endswith('_' + sd) and any(k in n for k in far)]; m = W[:, fb].sum(1) >= 0.7
            dl, _ = segd(hd(lo + sd), hd(end + sd)); dom = m & (W[:, bi[lo + sd]] >= 0.7)
            if dom.sum() < 20: continue
            rad = float(np.median(dl[dom])) * 1.45; du, tu = segd(hd(up + sd), hd(lo + sd)); mu = (du < rad) & (tu > t0) & (W[:, bi[up + sd]] + W[:, fb].sum(1) >= 0.5)
            core += int((m | mu).sum()); al = np.zeros(nb, bool); al[fb] = True; al[bi[up + sd]] = True; lim[(m | mu) & ~fixed] = len(chains); chains.append(al)   # a core may still relax, within its own limb (knee, wrist)
    if core: log('destretch: %d limb-core vertices keep to their own limb' % core)
    # ... and those islands are not even doubled along the seams: a text-to-3D skin is thousands of loose patches lying a millimetre or two apart. Vertices of
    # different patches closer than 0.4 of an edge are tied by seam links: weights relax across them, and a gap opening by a whole edge counts as stretched x1.5
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    med = float(np.median(L0)); _, lab = connected_components(sparse.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(nv, nv)), directed=False)
    S_ = cKDTree(P[:, :3]).query_pairs(0.4 * med if seam else 1e-9, output_type='ndarray'); S_ = S_[(lab[S_[:, 0]] != lab[S_[:, 1]]) & (lim[S_[:, 0]] == lim[S_[:, 1]]) & (fixed[S_[:, 0]] == fixed[S_[:, 1]])] if len(S_) else np.zeros((0, 2), np.int64)   # never a limb to what it rests against, nor the weapon to the body
    pad = np.r_[np.zeros(len(E), np.float32), np.full(len(S_), 2 * med, np.float32)]; L0 = np.r_[L0, np.linalg.norm(P[S_[:, 0], :3] - P[S_[:, 1], :3], axis=1)].astype(np.float32); E = np.r_[E, S_]
    log('destretch: %d loose patches, %d seam links' % (int(lab.max()) + 1, len(S_)))
    A = sparse.coo_matrix((np.ones(len(E) * 2, np.float32), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(nv, nv)).tocsr(); deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
    def worst(W):
        r = np.zeros(len(E), np.float32)
        for s in range(ns):
            T = (W @ Mf[s]).reshape(nv, 3, 4); Q = np.einsum('vij,vj->vi', T, P); r = np.maximum(r, (np.linalg.norm(Q[E[:, 0]] - Q[E[:, 1]], axis=1) + pad) / (L0 + pad))
        return r
    r = worst(W); bad0 = int((r > thr).sum()); act = np.zeros(nv, bool); it = 0
    while it < iters:
        bad = r > thr
        if not bad.any(): break
        act[E[bad].ravel()] = True; act &= ~fixed
        for _ in range(3):
            Wn = np.asarray(A @ W) / deg[:, None]; W[act] = 0.5 * W[act] + 0.5 * Wn[act]
        for c, al in enumerate(chains):
            sel = np.where(act & (lim == c))[0]
            if len(sel): Wc = W[sel] * al[None, :]; sm = Wc.sum(1, keepdims=True); good = sm[:, 0] > 1e-6; Wc[good] /= sm[good]; Wc[~good] = W0[sel][~good]; W[sel] = Wc
        W = top4(W); W[fixed] = W0[fixed]; r = worst(W); it += 1
    # what relaxing cannot cure: fur or cloth lying across two bones that part by a metre (forearm fur on the hip, a flap between the thighs) would need a hundred
    # edges to spread that over. Each loose patch that still stretches moves as one piece instead (one weight for the whole patch: no stretch inside it, it slides
    # against its neighbours like a tuft); shared by two bones that are not parent and child, it goes to the trunk bone they both hang from
    par = {n: (arm.data.bones[n].parent.name if arm.data.bones[n].parent else None) for n in bones}
    def chain(n):
        o = []
        while n is not None: o.append(n); n = par.get(n)
        return o
    bad = (r > thr) & (pad == 0) & seam; isl = np.unique(lab[E[bad].ravel()]); nrig = nlca = 0; order = np.argsort(lab, kind='stable'); st = np.searchsorted(lab[order], np.arange(lab.max() + 2))
    for c in isl.tolist():
        vs = order[st[c]:st[c + 1]]
        if fixed[vs].any() or (lim[vs] >= 0).any(): continue
        m = W[vs].mean(0); o2 = np.argsort(-m)[:2]; a_, b_ = bones[o2[0]], bones[o2[1]]; ca, cb = chain(a_), chain(b_)
        if m[o2[1]] > 0.2 and a_ not in cb[:3] and b_ not in ca[:3]:
            l = next((x for x in ca if x in cb and x in bi), None)
            if l is not None: m = np.zeros(nb, np.float32); m[bi[l]] = 1; nlca += 1
        W[vs] = m; nrig += 1
    if nrig: W = top4(W); r = worst(W); log('destretch: %d patches made to move as one piece (%d of them given to the trunk)' % (nrig, nlca))
    if os.environ.get('DESTRETCH_DBG'):
        bd = r > thr; a_, b_ = lim[E[bd, 0]], lim[E[bd, 1]]; sm_ = pad[bd] > 0; fx = fixed[E[bd, 0]] | fixed[E[bd, 1]]
        log('destretch dbg: bad %d: seam %d real %d | both free %d, core-free %d, same core %d, two cores %d, fixed %d' % (int(bd.sum()), int(sm_.sum()), int((~sm_).sum()), int(((a_ < 0) & (b_ < 0) & ~fx).sum()), int((((a_ < 0) != (b_ < 0)) & ~fx).sum()), int(((a_ >= 0) & (a_ == b_)).sum()), int(((a_ >= 0) & (b_ >= 0) & (a_ != b_)).sum()), int(fx.sum())))
        dom = W.argmax(1); from collections import Counter; c = Counter((bones[min(x, y)], bones[max(x, y)]) for x, y in zip(dom[E[bd, 0]].tolist(), dom[E[bd, 1]].tolist())); log('destretch dbg: ' + str(c.most_common(12)))
    W = W[inv]; ch = np.where(np.abs(W - W0f).max(1) > 1e-3)[0]; nv = nvf
    for g in ob.vertex_groups:
        if g.name in bi: g.remove([int(i) for i in ch])
    vg = [ob.vertex_groups[n] for n in bones]
    for i in ch:
        for b in np.nonzero(W[i] > 1e-4)[0]: vg[b].add([int(i)], float(W[i, b]), 'REPLACE')
    # what still stretches hard joins two limb cores (a forearm modelled against the thigh, a fist against the belt): web faces between separate things - cut
    tear = max(thr * 1.7, 2.6); bad = (r > tear) | ((r > thr) & (lim[E[:, 0]] >= 0) & (lim[E[:, 1]] >= 0) & (lim[E[:, 0]] != lim[E[:, 1]])); bad &= pad == 0; ncut = 0   # and anything joining two different limbs
    if bad.any():
        import bmesh
        bk = set(map(tuple, np.sort(E[bad], axis=1).tolist())); bm = bmesh.new(); bm.from_mesh(me)
        kill = [f for f in bm.faces if any(tuple(sorted((int(inv[e.verts[0].index]), int(inv[e.verts[1].index])))) in bk for e in f.edges)]; ncut = len(kill)
        bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); me.update()
        log('destretch: %d web faces (edges still past x%.1f) cut' % (ncut, tear))
    log('destretch: %d edges past x%.2f -> %d after %d rounds; %d of %d vertices re-weighted (worst edge now x%.2f)' % (bad0, thr, int((r > thr).sum()), it, len(ch), nv, float(r.max())))


def shrink_textures(size):
    for im in bpy.data.images:
        if im.size[0] > size or im.size[1] > size:
            f = size / max(im.size); im.scale(max(1, int(im.size[0] * f)), max(1, int(im.size[1] * f)))


def mitten_fingers(ob, arm, log):
    """--fingers: open hands that hold something (a bare-handed Meshy hero with a bow) — the skin past the knuckles moves from the hand bone onto the
    middle finger's three bones (all four fingers together, like a mitten; the thumb stays on the hand), so hero2's grip curl closes the hand."""
    mw = arm.matrix_world; P = (np.c_[verts(ob), np.ones(len(ob.data.vertices))] @ np.array(ob.matrix_world).T)[:, :3]; sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for sd in 'lr':
        nm = ['hand_' + sd] + ['middle_0%d_%s' % (k, sd) for k in (1, 2, 3)]; bn = arm.data.bones
        if any(n not in bn for n in nm + ['middle_04_leaf_' + sd, 'index_01_' + sd, 'pinky_01_' + sd]) or nm[0] not in ob.vertex_groups: continue
        hp = lambda n: np.array(mw @ bn[n].head_local); h = hp(nm[0]); d = hp('middle_04_leaf_' + sd) - h; L = np.linalg.norm(d); d /= L
        a = hp('index_01_' + sd) - hp('pinky_01_' + sd); a -= d * (a @ d); wd = np.linalg.norm(a); a /= wd
        gi = ob.vertex_groups[nm[0]].index; w = np.zeros(len(P))
        for v in ob.data.vertices:
            for g in v.groups:
                if g.group == gi: w[v.index] = g.weight
        t = (P - h) @ d; lat = (P - hp('index_01_' + sd)) @ a; k = 1 - sm((lat - 0.3 * wd) / (0.25 * wd)); band = 0.07 * L   # k 0: beyond the index finger = the thumb
        f = [sm((t - (hp(n) - h) @ d) / band + 0.5) * k for n in nm[1:]]; parts = [1 - f[0], f[0] - f[1], f[1] - f[2], f[2]]; n_mv = 0
        G = [ob.vertex_groups[nm[0]]] + [ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n) for n in nm[1:]]
        for v in np.nonzero(w > 0)[0]:
            if f[0][v] < 1e-3: continue
            n_mv += 1
            for g, q in zip(G, parts):
                if q[v] * w[v] > 1e-3: g.add([int(v)], float(q[v] * w[v]), 'REPLACE')
                elif g is G[0]: g.remove([int(v)])
        for n in nm[1:]: bn[n].use_deform = True
        log('fingers %s: %d vertices past the knuckles on the finger bones' % (sd, n_mv))


def export(path, arm, ob):
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = arm
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_skins=True, export_def_bones=False, export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False,
                              export_frame_range=False, export_morph=False, export_apply=False)


def drop_poles(ob, H):
    """delete separate long thin pieces (a stray pole/stick modelled jutting out of the body): an island at least 0.35 x the
    model height long and under 0.06 x as thick"""
    import bmesh
    V = verts(ob); hh = np.ptp(V[:, 2]); lab = mesh_islands(ob); kill = np.zeros(len(V), bool)
    for i in np.unique(lab):
        k = lab == i; e = np.sort(np.ptp(V[k], 0))
        if e[2] > 0.35 * hh and e[1] < 0.06 * hh: kill |= k; log('dropped a pole: %d vertices, %.2f x height long' % (k.sum(), e[2] / hh))
    if kill.any():
        bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[j] for j in np.nonzero(kill)[0]], context='VERTS'); bm.to_mesh(ob.data); bm.free(); ob.data.update()


def register(name, out, kind, style, mounts=None, frames=None, fly=None, sheets=None):
    reg = json.load(open(REG)) if os.path.exists(REG) else {}
    reg.setdefault('_readme', 'auto-rigged models for hero2.html (added by tools/autorig/render.js). Written by autorig.py --name.')
    e = {'model': '/repo/' + os.path.relpath(os.path.abspath(out), REPO).replace(os.sep, '/'), 'kind': kind}
    if kind == 'humanoid' and style == 'npc':
        e['clips'] = {k: k for k in ('idle', 'walk', 'talk')}; e['npc'] = 1
    elif kind == 'humanoid' and style in ('bow', 'staff'):
        e.update({'weapon': style, 'hand': 'hand_r'})   # the archer/mage clips of hero2 itself (the rig takes the shared clips 1:1)
    else:
        e['clips'] = {k: k for k in ('idle', 'walk', 'atk', 'skill', 'hit', 'death')}
        if frames and 'run' in frames: e['clips']['run'] = 'run'   # quad gallop (monster sheet 5)
        for k in ('claw', 'tail', 'breath'):
            if frames and k in frames: e['clips'][k] = k   # more attacks (dragon)
        if sheets: e['sheets'] = sheets; e['frames'] = frames   # its own sheet list for mobsheets.py: [clip, frames, loop|hit|hold|null, hit frame]
        if kind == 'humanoid': e['hits'] = {'atk': 5, 'skill': [5, 7]} if style == 'caster' else {'atk': 4, 'skill': [4, 6]}   # frame of 12 where the blow lands
    if frames and style == 'npc': e['frames'] = frames   # baked clip lengths (30 fps): npcsheets.py derives the frame timing from them
    if fly: e['fly'] = fly   # flying monster: hover height (m)
    if mounts: e['mounts'] = mounts   # weapon items mounted on bones by the renderer (weapons.js), e.g. sword on hand_r, shield on lowerarm_l
    old = reg.get(name) or {}   # hand-tuned render options survive a re-rig: draw (archer bow draw, bow in hand_l), narrow (gait width)
    for k in ('draw', 'narrow', 'gripL', 'fist', 'relax'):
        if k in old: e[k] = old[k]
    if e.get('draw'): e['hand'] = 'hand_l'
    reg[name] = e; json.dump(reg, open(REG, 'w'), indent=1, ensure_ascii=False); log('registered "%s" in %s' % (name, os.path.relpath(REG, REPO)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--kind', default='auto', choices=['auto', 'humanoid', 'quad', 'blob', 'crab', 'snake', 'bird', 'spider', 'insect'])
    ap.add_argument('--height', type=float, help='target height in m (humanoid 1.8, quad 1.0, blob 0.9)')
    ap.add_argument('--run', action='store_true', help='quads: also bake the gallop clip (sheet 5); off by default, the monsters walk even when chasing')
    ap.add_argument('--name', help='id to register in tools/autorig/models.json (for render.js / sheets.sh)')
    ap.add_argument('--flip', action='store_true', help='turn the model 180 deg (after the automatic facing test)')
    ap.add_argument('--npc', help='--style npc preset: guard (sentry, spear upright: --hold spear_crimson), instructor (sword planted: --hold sword_basic), merchant (rubs hands, waddles, welcoming talk), elder (stooped, slow: --hold staff_walk), hunter (--hold bow, left hand), smith (--hold hammer_forge on the shoulder), tele (--hold glow_cyan between the hands), peddler (big pack: bouncy walk, open-arm talk), keeper (plain, welcoming talk), carto (points out a direction in talk), jeweler (holds up a gem in talk), leather (presents his work in talk), tailor (measuring gesture in talk), priest (palm-up blessing in talk), chief (upright, sweeping welcome in talk), seria or arcane (regal, gliding walk, arcane palm circle in talk), plain')
    ap.add_argument('--arm-cut', action='store_true', help='humanoid, arms modelled against the body: the faces joining a forearm or hand to the hips, thighs or cloak are removed and the two sides stop sharing weights')
    ap.add_argument('--held-cut', action='store_true', help='with --held: remove the faces that join the weapon to the body (a club fused to the hip or cloak stretched into planks)')
    ap.add_argument('--held', help='humanoid boss: a weapon modelled in the right fist: capsules "x0,y0,z0;x1,y1,z1;r" (x height, butt -> head; \'|\' between capsules), rigid on hand_r; procedural club attack')
    ap.add_argument('--arm-r', type=float, help='humanoid: only vertices within this distance (x height) of the arm bones follow the arms (a heavy pelt cloak over the shoulders stays on the torso), e.g. 0.085')
    ap.add_argument('--spine-line', action='store_true', help='humanoid: spine joints on a straight line from hips to neck in side view (fur collar / pack / pouches pull the surface centre into a zigzag)')
    ap.add_argument('--fingers', action='store_true', help='humanoid with open hands: the fingers (as one mitten) get their own bones so the grip pose closes the hand round the weapon')
    ap.add_argument('--hand-r', type=float, help='humanoid: radius (x height, default 0.04) round the forearm/hand line inside which only the arm holds the skin (huge fists hanging below the hips took leg weights)')
    ap.add_argument('--arm-joints-r', help='humanoid: right arm joints by hand, 3D in x height: "sx,sy,sz;ex,ey,ez;wx,wy,wz;tx,ty,tz" (shoulder; elbow; wrist; fingertip)')
    ap.add_argument('--sleeve-z', type=float, help='with --sleeve-x: the sleeves hang down to this height (x height, default 0.3)')
    ap.add_argument('--hold', help='--style npc: a prop (props.json) or item (weapons.json) id held in the right fist: spear upright butt down, sword planted point down')
    ap.add_argument('--style', default='melee', choices=['melee', 'caster', 'bow', 'staff', 'npc', 'puppet', 'brute', 'brawler', 'sneak'],
                    help='humanoid attacks: melee (sword swing + spin slash, embedded), caster (spell cast, embedded), bow/staff (hero2 shared archer/mage clips + weapon), npc (town NPC: idle, walk, talk only; --npc preset)')
    ap.add_argument('--item', help='with --props sword: draw this props.json / weapons.json item in the sword mount instead of the knight sword (monster weapons: dagger_crimson, axe_rusted)')
    ap.add_argument('--props', default='', help='humanoid extras, comma list: sword (right fist), shield (left forearm)')
    ap.add_argument('--arm-z', type=float, help='humanoid: height of the arms (x height) where they leave the body; give it when big ears or horns sticking out sideways get taken for the arms')
    ap.add_argument('--arm-joints', help='humanoid: "x,z;x,z;x,z;x,z" (m, after --height scaling) shoulder, elbow, wrist, fingertip of the LEFT arm (+x), mirrored to the right; for arms the trace cannot follow (long A-pose arms pressed to the torso: orc_archer)')
    ap.add_argument('--weights', default='heat', choices=['heat', 'envelope'])
    ap.add_argument('--hip', type=float, help='humanoid: hip joint height (x height) instead of the detected crotch + 0.06; for coats/robes/tassets that hide the legs (default fallback 0.53)')
    ap.add_argument('--sleeve-x', type=float, help='humanoid: bell sleeves hanging beside a long robe: farther out than this (x height) above 0.3 x height is sleeve, arm-held only (dark_mage 0.135)')
    ap.add_argument('--cloth-split', action='store_true', help='with --robe-phys: split legs from the cloth over them by mesh connectivity (leg_mask) instead of distance from the leg: baggy trousers stay whole on their leg, coat tails / tabards are cloth only')
    ap.add_argument('--mocap', help='bow/staff heroes: GLB of extra clips on the mannequin skeleton (mixamo2ual.py) to ship retargeted with the model')
    ap.add_argument('--hip-x', type=float, help='humanoid: hip joint distance from the centre line (x height) instead of the thigh slice centre; for a wide stance / hip armour that put the joint at the outside of the thigh (thigh tears when the leg swings); about 0.06')
    ap.add_argument('--knee', type=float, help='humanoid: knee joint height (x height) instead of half way between hip and ankle; about 0.285')
    ap.add_argument('--legs-straight', action='store_true', help='humanoid in a long robe: hip, knee and ankle on one line taken from the shin below the hem (the cloth slices put the knees out: bowed shins)')
    ap.add_argument('--robe-phys', action='store_true', help='humanoid in a long robe: the robe hangs from the pelvis on the skirt chains only (no leg weights, so nothing stretches); the legs push it aside as capsules (thigh and calf) in the cloth simulation')
    ap.add_argument('--walk', default='', choices=['', 'elegant', 'sturdy'], help='staff/bow heroes: the shipped Walk_Loop is the formal walk, styled: elegant (narrow line, hip sway, shoulders level and soft arms) or sturdy (upright chest, firm planted steps, square shoulders)')
    ap.add_argument('--walk-sway', type=float, default=1.0, help='--walk elegant: scale of the side-to-side hip sway (1 = full; mage_f 0.35)')
    ap.add_argument('--walk-src', default='formal', choices=['formal', 'knight'], help='--walk base clip: formal = the library formal walk; knight = Walk_Loop, the clip the male knight (rpg/kn) walks with, restyled')
    ap.add_argument('--back-wings', help='humanoid: "y0,x0[,xt]" (x height): wings and a tail modelled behind the back, deeper than y0: hidden from the joint search and rigid on the chest (tail: pelvis); x0 = half width of the hair strip down the back that is left alone; xt (0.23) = below the hips only what is nearer the middle than this is tail; 4th value 1 = a cape, not wings (hangs from the chest, lower half on the pelvis); 5th = top of the cape / robe train (x height), nothing above it is touched')
    ap.add_argument('--subdiv', type=float, help='split every edge longer than this (x height) before rigging: a very low-poly mesh with no vertices at the knees/elbows bends as a rubber hose')
    ap.add_argument('--no-robe', action='store_true', help='humanoid: no robe blend (pelvis -> legs) for a coat split over the legs; its panels follow the nearest leg')
    ap.add_argument('--sleeve-low', type=float, default=0.18, help='humanoid: wide hanging sleeves reach down to this height above the crotch (x height); lower it (e.g. 0.06) when the bottom of very wide sleeves stays put as flat fins')
    ap.add_argument('--sway', default='auto', help='humanoid secondary motion chains: auto (= skirt,hair,sleeve where found), none, or a comma list of skirt,hair,sleeve')
    ap.add_argument('--motion', default='normal', choices=['normal', 'light', 'fierce', 'small', 'heavy', 'graze', 'rear', 'bison', 'turtle', 'snake', 'leech', 'gull', 'eagle', 'undead', 'crow', 'toad', 'lizard', 'spider', 'twitchy', 'pounce', 'heavy'], help='spider kind: spider (default), twitchy (faster walk, nervous twitches: spiderlings) pounce (hunter: leaps onto the prey) or heavy (queen guard: slow walk, front legs raised then a double stab down). quad lizard: spine wiggle walk, tail counter-sway, head-bob idle. quad toad: breathing pulse, lunge snap (use with --gait hop). bird kind: gull (default flyer), eagle (slower, stronger wingbeats, talon strike), undead (jerky wingbeats, skull tilts), crow (ground bird). quad turtle: rigid shell, neck snap bite, head retracts when hit. snake kind: snake (lateral undulation, strike with the jaw) or leech (inchworm hump wave, round mouth pulses, lunge latch). quad motion style: rear (goat: alert, hoof stamp, rears up and slams a horn butt), bison (head low, heavy, hoof paw, head-down charge), light (young: smaller bobs, head/tail higher), fierce (head low, deeper crouch, harder lunge), small (rodent/hare/otter: sniff bursts, head twitches), heavy (ram: head bob, chewing, horn butt), graze (sheep: head down to the grass, small headbutt)')
    ap.add_argument('--gait', default='trot', choices=['trot', 'bound', 'hop'], help='quad walk: trot (diagonal pairs), bound (otter: pairs together, spine flexing), hop (hare)')
    ap.add_argument('--bones', type=int, default=20, help='snake: spine bones from the tail tip to the head')
    ap.add_argument('--head-frac', type=float, default=0.12, help='snake: the front part of the body (by length) that rides rigidly on the Head bone')
    ap.add_argument('--front-sway', type=float, default=0.0, help='snake walk: how much the raised front sways, bobs and rolls with the slither (0 = the steady glide; 1 = a lively rearing worm: leech_bog)')
    ap.add_argument('--no-jaw', action='store_true', help='snake: no jaw bone even if an open mouth is found')
    ap.add_argument('--body-w', type=float, help='bird: half width of the body (x height) where the spread wings start, when the wing/body test fails (deep drooping primaries: pet_eagle_a 0.2)')
    ap.add_argument('--nose-up', type=float, default=0.0, help='insect: lift the whole body nose-up by this many degrees in every pose (a model whose face looks at the ground)')
    ap.add_argument('--head-up', type=float, default=0.0, help='insect: raise the head alone by this many degrees in every pose')
    ap.add_argument('--fly', type=float, default=0.0, help='bird: hover height in m (flying monster; recorded as "fly" in models.json / mobs.json); 0 = ground bird')
    ap.add_argument('--wing-open', type=float, default=0.6, help='bird with folded wings: how far (rad) the wing opens in the attack flap / hit (keep it below the tearing limit)')
    ap.add_argument('--cap', action='store_true', help='humanoid: everything above the head joint (hat, mushroom cap) rides rigidly on the Head bone; with --style caster also a cap sway idle and a stiff waddle walk')
    ap.add_argument('--drop-poles', action='store_true', help='delete separate long thin pieces (a stray pole jutting out of the body)')
    ap.add_argument('--paw-fold', type=float, default=1.0, help='quad walk/run: scale of the front paw fold under the wrist in the swing (1 = as before; 0.45 for a cat whose paw curls in too far)')
    ap.add_argument('--joints', help='quad: JSON of hand-placed joints, tail curve, wings (see rig_quad): for bodies the landmark search cannot read (dragon)')
    ap.add_argument('--no-turn', action='store_true', help='quad: keep the facing even if the model is wider than long (a squat toad)')
    ap.add_argument('--ghost', action='store_true', help='humanoid: legless floating spirit (robe to the ground, no legs): legs rigid on the pelvis, hovering idle and glide walk')
    ap.add_argument('--cape-red', action='store_true', help='with --back-wings ...,1: only vertices whose texture colour is red count as cape (armour and hair behind the back plane keep their own weights)')
    ap.add_argument('--cape-sway', action='store_true', help='with --back-wings ...,1: the cape hangs on 5 cloth chains off the chest (plumb under the shoulders, pushed off the back and legs, lagging and rippling) instead of riding rigidly')
    ap.add_argument('--upright', help='humanoid: "clip:k,..." per clip the spine, neck and head keep only the fraction k of their turn away from the rest pose (idle:0.14,walk:0.14 straightens a library hunch on a top-heavy body)')
    ap.add_argument('--stiff-upper', action='store_true', help='humanoid with big back wings fused to the arms (harpy): legs walk, the upper body (arms, spine, head) moves as one block; attack = rear back and lunge')
    ap.add_argument('--upper-damp', help='with --stiff-upper: "arms,torso" fractions (e.g. 0.55,0.5) of the clip motion kept instead of a rigid block (harpy: the hands move again)')
    ap.add_argument('--ghost-drift', action='store_true', help='with --ghost: travel in the idle pose (no stride, no arm swing) on one slow rise and fall a cycle')
    ap.add_argument('--ghost-reach', type=float, default=1.1, help='with --ghost-drift: how far the arms are raised ahead (radians)')
    ap.add_argument('--rooted', action='store_true', help='with --ghost: a walking tree (roots, no legs): no hover, idle/walk rock on the roots')
    ap.add_argument('--ghost-arms', action='store_true', help='with --ghost: arms ride rigidly on the chest (long wisps hang from them) and the attack is a whole-body surge')
    ap.add_argument('--no-mane', action='store_true', help='quad: no mane spring chain (a rider sits on the back: the chain would sway the rider)')
    ap.add_argument('--ears', action='store_true', help='quad: spring chains on tall ears (hare)')
    ap.add_argument('--rigid-head', type=float, default=0, help='quad: everything within this distance (x height) of the head pivot rides rigidly on the head (curled horns), e.g. 0.22')
    ap.add_argument('--tail-straighten', action='store_true', help='quad, experimental: trace a tail curled off to one side and unroll it straight back (check the result: it can grab the wrong surface)')
    ap.add_argument('--no-straighten', action='store_true', help='quad: skip the standard straightening (a head/neck modelled turned to one side is yawed back onto the centre line and applied as the rest pose)')
    ap.add_argument('--destretch', type=float, help='after rigging: relax the weights wherever an edge stretches past this x its bind length in any clip (fused pelts, belts, loincloths and straps of a text-to-3D body): about 1.5')
    ap.add_argument('--destretch-seam', action='store_true', help='with --destretch: tie the loose patches of the skin together across their seams and move a patch that still stretches as one piece (experimental)')
    ap.add_argument('--tex', type=int, default=1024, help='shrink textures larger than this (0 = keep)')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    reset(); ob = load_mesh(a.inp); kind = a.kind
    if kind == 'auto':
        kind, why = guess_kind(surface_points(ob, 60000)); log('kind auto ->', kind, '(' + why + ')')
    H = a.height or {'humanoid': 1.8, 'quad': 1.0, 'blob': 0.9, 'crab': 0.45, 'snake': 0.5, 'bird': 0.7, 'spider': 0.45, 'insect': 0.6}[kind]
    if a.drop_poles: drop_poles(ob, H)
    normalise(ob, kind, H, a.flip, not a.no_turn); log('normalised: %s, height %.2f m, feet at y=0, centred' % (kind, H))
    if a.subdiv:
        import bmesh
        bm = bmesh.new(); bm.from_mesh(ob.data); n0 = len(bm.verts)
        for _ in range(5):
            E = [e for e in bm.edges if e.calc_length() > a.subdiv * H]
            if not E: break
            bmesh.ops.subdivide_edges(bm, edges=E, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(ob.data); log('subdivided: %d -> %d verts' % (n0, len(bm.verts))); bm.free(); ob.data.update()
    arm, info = {'humanoid': rig_humanoid, 'quad': rig_quad, 'blob': rig_blob, 'crab': rig_crab, 'snake': rig_snake, 'bird': rig_bird, 'spider': rig_spider, 'insect': rig_insect}[kind](ob, H, a)
    if a.tex: shrink_textures(a.tex)
    if getattr(a, 'fingers', False): mitten_fingers(ob, arm, log)
    if getattr(a, 'destretch', None): destretch(arm, ob, a.destretch, info.get('held_mask') if isinstance(info, dict) else None, seam=bool(getattr(a, 'destretch_seam', False)))
    export(a.out, arm, ob); log('wrote %s (%d bones)' % (a.out, len(arm.data.bones)))
    if a.name: register(a.name, a.out, kind, a.style, info.get('mounts') if isinstance(info, dict) else None, info.get('frames') if isinstance(info, dict) else None, info.get('fly') if isinstance(info, dict) else None, info.get('sheets') if isinstance(info, dict) else None)
    log('done in %.1fs' % (time.time() - T0))


if __name__ == '__main__':
    main()
