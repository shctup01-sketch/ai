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


def normalise(ob, kind, height, flip):
    V = verts(ob); S = surface_points(ob, 120000)
    if kind == 'quad':   # long axis must run front-back (Y); a model standing sideways is turned 90 degrees
        d = V.max(0) - V.min(0)
        if d[0] > d[1] * 1.15:
            R = np.array(rot('Z', math.pi / 2)).T; V = V @ R; S = S @ R; log('quad stood along X: turned 90 deg')
    lo, hi = V.min(0), V.max(0); f = height / (hi[2] - lo[2]); V = (V - [0, 0, lo[2]]) * f; S = (S - [0, 0, lo[2]]) * f
    lo, hi = V.min(0), V.max(0); c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0]); V -= c; S -= c
    back = facing_backwards(S, kind)
    if flip: back = not back
    if back:
        V[:, :2] *= -1; S[:, :2] *= -1; log('model faced backwards: turned 180 deg' + (' (forced by --flip)' if flip else ''))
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
        yf = ys[0]; yb = ys[-1]; nf = (V[:, 1] < yf).sum(); nb = (V[:, 1] > yb).sum()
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
def human_joints(V):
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
        line = []; prev = None
        for b in np.arange(armpit, tip, 0.01 * H):
            k = m & (sx >= b) & (sx < b + 0.012 * H) & (z > base + 0.01 * H)
            if not k.any(): continue
            iv = intervals(z[k], 0.02 * H)
            pick = max(iv, key=lambda t: t[2]) if prev is None else min(iv, key=lambda t: abs((t[0] + t[1]) / 2 - prev))
            zc = (pick[0] + pick[1]) / 2; kk = k & (z >= pick[0]) & (z <= pick[1]); prev = zc
            line.append((side * (b + 0.006 * H), y[kk].mean(), zc))
        line = np.array(line); arms[s] = (armpit, tip, line)
    info['armpit'] = round(float(np.mean([arms[s][0] for s in 'lr'])) / H, 3)
    for s, side in (('l', 1), ('r', -1)):
        armpit, tip, line = arms[s]
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        at = lambda d: np.array([np.interp(d, seg, line[:, i]) for i in range(3)])
        sh = at(0.0) + [side * 0.006 * H, 0, 0]; Lr = seg[-1] + 0.006 * H
        J['upperarm_' + s] = sh; J['lowerarm_' + s] = at(0.35 * Lr); J['hand_' + s] = at(0.69 * Lr); J['middle_01_' + s] = at(0.86 * Lr); J['tip_' + s] = at(Lr)
    zsh = (J['upperarm_l'][2] + J['upperarm_r'][2]) / 2; info['shoulder_z'] = round(zsh / H, 3)
    chest = band(zsh - 0.08 * H, 0.02) & (np.abs(x) < info['armpit'] * H); ych = y[chest].mean() if chest.any() else 0
    for s, side in (('l', 1), ('r', -1)):
        J['clavicle_' + s] = np.array([side * 0.017 * H, ych - 0.02 * H, zsh + 0.021 * H])
    # legs
    hipz = crotch + 0.06 * H; ank = 0.047 * H
    for s, side in (('l', 1), ('r', -1)):
        def cen(zz, h=0.012):
            k = band(zz, h) & (x * side > 0.004 * H) & (x * side < 0.2 * H); return np.array([x[k].mean(), y[k].mean(), zz]) if k.any() else np.array([side * 0.06 * H, 0, zz])
        th = cen(crotch - 0.08 * H) if not skirt else cen(0.15 * H)
        kz = ank + 0.5 * (hipz - ank); kn = cen(kz) if not skirt else cen(min(kz, 0.2 * H)) * [1, 1, 0] + [0, 0, kz]
        an = cen(ank, 0.01)
        f = (x * side > 0.004 * H) & (x * side < 0.2 * H) & (z < 0.03 * H); toe = y[f].min() if f.any() else an[1] - 0.07 * H; heel = y[f].max() if f.any() else an[1] + 0.03 * H
        J['thigh_' + s] = np.array([th[0], 0, hipz]); J['calf_' + s] = kn; J['foot_' + s] = np.array([an[0], max(an[1], heel - 0.035 * H), ank])
        J['ball_' + s] = np.array([an[0], toe + 0.3 * (heel - toe), 0.008 * H]); J['ball_leaf_' + s] = np.array([an[0], toe, 0.008 * H])
    def ctr(zz, h=0.012):
        k = band(zz, h) & (np.abs(x) < 0.1 * H); return y[k].mean() if k.any() else 0.0
    pz = hipz - 0.013 * H; nz = zsh + 0.176 * (H - zsh); hz = zsh + 0.40 * (H - zsh)
    for n, zz in (('pelvis', pz), ('spine_01', pz + 0.235 * (nz - pz)), ('spine_02', pz + 0.45 * (nz - pz)), ('spine_03', pz + 0.70 * (nz - pz)), ('neck_01', nz), ('Head', hz)):
        J[n] = np.array([0.0, ctr(zz), zz])
    for s in 'lr': J['thigh_' + s][1] = J['pelvis'][1] - 0.005 * H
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
def proxy_of(ob, H, res=110):
    p = bpy.data.objects.new('Proxy', ob.data.copy()); bpy.context.scene.collection.objects.link(p)
    m = p.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = H / res
    bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get())); p.modifiers.clear(); p.data = me
    # keep the outer shell only (voxel remesh of layered clothes leaves inner cavity shells, which break heat weighting)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(p.data); bm.verts.ensure_lookup_table(); seen = set(); best = []
    for v0 in bm.verts:
        if v0.index in seen: continue
        comp = []; st = [v0]; seen.add(v0.index)
        while st:
            v = st.pop(); comp.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in seen: seen.add(o.index); st.append(o)
        if len(comp) > len(best): best = comp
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


def skin(ob, arm, deform, H, method='heat', allow=None, post=None):
    """allow: optional (P, names) -> mask of allowed bones per vertex, to stop weights jumping between body parts"""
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
            log('heat weights on %d-vert proxy (grid %d): %.1f%% unreached (%.1fs)' % (len(Pp), res, bad * 100, time.time() - t))
            if bad < 0.08:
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
    V = surface_points(ob); J, info = human_joints(V); lib = Library(); BF, BP = lib.bind_frames()
    heads = {b: J[b] for b in BONES_H}; tails = {b: J[AIM[b]] if b in AIM else J[b] + [0, 0, 0.1 * H] for b in BONES_H}
    tails['Head'] = J['headtop']; tails['hand_l'] = J['tip_l']; tails['hand_r'] = J['tip_r']; tails['root'] = [0, 0.1 * H, 0]
    arm = build_armature('Armature', HUM, heads, tails)
    deform = [b for b in BONES_H if b != 'root']

    def allow(P, names):   # keep legs off the arms/torso top and arms off the legs (heat sometimes bridges touching parts)
        A = np.ones((len(P), len(names))); z = P[:, 2]; ax = np.abs(P[:, 0]); cz = info['crotch'] * H; ap = info['armpit'] * H
        for j, n in enumerate(names):
            if n.startswith(('thigh', 'calf', 'foot', 'ball')): A[(z > cz + 0.12 * H) | ((ax > ap + 0.03 * H) & (z > cz + 0.05 * H)), j] = 0
            if n.startswith(('upperarm', 'lowerarm', 'hand')): A[z < cz - 0.02 * H, j] = 0
            if n.startswith(('lowerarm', 'hand')): A[ax < ap, j] = 0
            if n.startswith(('upperarm', 'lowerarm', 'hand')): A[z > J['Head'][2], j] = 0   # antlers, horns, tall hats are never on the arms
            if n.startswith(('spine', 'pelvis', 'neck', 'Head', 'clavicle')): A[(ax > ap + 0.03 * H) & (z > cz + args.sleeve_low * H), j] = 0   # wide sleeves stay on the arm
            if n.startswith('upperarm'): A[ax < 0.85 * ap, j] = 0   # a braid or hood down the back is not on the arms
            if n in ('pelvis', 'spine_01', 'spine_02'): A[z > J['neck_01'][2] + 0.02 * H, j] = 0   # hair on the head is never on the lower spine
            if n == 'spine_03': A[z > J['Head'][2] + 0.02 * H, j] = 0
            if n.endswith('_l'): A[P[:, 0] < -0.01 * H, j] = 0
            if n.endswith('_r'): A[P[:, 0] > 0.01 * H, j] = 0
        return A
    def robe(P, names, W):
        """long dress/robe: between hem and hips the cloth follows the pelvis near the waist and the legs near the hem, blended
        smoothly from the left leg to the right one across the middle (no tearing or a hard seam between the legs)"""
        if not info['skirt'] or info['hem'] > 0.33: return W
        z = P[:, 2]; x = P[:, 0]; zlo = info['hem'] * H; ztop = info['crotch'] * H + 0.03 * H; kz = Vector(J['calf_l']).z
        t = np.clip((z - zlo) / (ztop - zlo), 0, 1); p = 0.8 - 0.55 * t; c = np.clip((kz + 0.04 * H - z) / (0.14 * H), 0, 1) * 0.7
        sL = np.clip((x + 0.07 * H) / (0.14 * H), 0, 1); sL = sL * sL * (3 - 2 * sL); Wr = np.zeros_like(W); ix = {n: i for i, n in enumerate(names)}
        Wr[:, ix['pelvis']] = 1 - p
        for sd, w in (('l', sL), ('r', 1 - sL)):
            Wr[:, ix['thigh_' + sd]] = p * w * (1 - c); Wr[:, ix['calf_' + sd]] = p * w * c
        up = np.clip((ztop + 0.04 * H - z) / (0.06 * H), 0, 1); lo = np.clip((z - (zlo - 0.03 * H)) / (0.04 * H), 0, 1)
        m = (up * lo * (np.abs(x) < 0.3 * H))[:, None]
        log('robe weights: hem %.2f, hips %.2f (x height), %d vertices blended' % (info['hem'], ztop / H, int((m[:, 0] > 0).sum())))
        return W * (1 - m) + Wr * m
    skin(ob, arm, deform, H, args.weights, allow, robe)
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
    mounts = add_props(J, H, props, guard) if props else {}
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
    chains = sway_setup(ob, arm, V, J, info, H, deform, args.sway)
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
    if style == 'npc':
        plan, names = npc_plan(args.npc or 'plain', clip, lib, set_arm, armdirs, HOLD, H), ['idle', 'walk', 'talk']
    if style in ('bow', 'staff'):
        # hero2 plays its shared archer/mage clips on this rig; it lets a model's own clips replace library clips of the same
        # name, so ship those clips retargeted (pelvis height scaled to this body: no floating or sinking feet)
        for c in ('Idle_Loop', 'Walk_Loop', 'Hit_Chest', 'Death01', 'Pistol_Aim_Neutral', 'Pistol_Shoot', 'Spell_Simple_Shoot'):
            plan[c] = clip(c, max(2, round(lib.clips[c][1] * FPS)), keep_left=False); names.append(c)
    bones = order(arm)
    for nm in names:
        n, pf = plan[nm]
        if chains: pf = secondary.simulate(arm, chains, deform, n, pf, nm in ('idle', 'walk', 'Idle_Loop', 'Walk_Loop'), FPS, H, J, bones)
        bake(arm, nm, n, pf); info.setdefault('frames', {})[nm] = n
    return arm, info


def sway_setup(ob, arm, V, J, info, H, deform, sway):
    """secondary motion chains (secondary.py): bones, weights blended onto them, anchors for the follow-through"""
    want = [] if sway in ('none', '') else ['skirt', 'hair', 'sleeve'] if sway == 'auto' else sway.split(',')
    if not want: return []
    chains = secondary.detect(V, J, info, H, want, log)
    if not chains: return []
    secondary.add_bones(arm, chains, bpy); P = verts(ob); W = group_matrix(ob, deform); W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    W2, names2 = secondary.weights(P, J, info, H, chains, list(deform), W)
    idx = np.argsort(-W2, 1)[:, :4]; keep = np.zeros_like(W2, bool); np.put_along_axis(keep, idx, True, 1); W2 = np.where(keep, W2, 0); W2[W2 < 0.01] = 0
    W2 /= np.maximum(W2.sum(1, keepdims=True), 1e-9)
    ob.vertex_groups.clear(); G = [ob.vertex_groups.new(name=n) for n in names2]
    for j, g in enumerate(G):
        for v in np.nonzero(W2[:, j])[0]: g.add([int(v)], float(W2[v, j]), 'REPLACE')
    nb = len(names2) - len(deform); moved = (W2[:, len(deform):].sum(1) > 0.05).sum()
    log('secondary: %d chain bones, %d vertices (%.0f%%) partly on them' % (nb, moved, 100 * moved / len(P)))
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


def add_props(J, H, props, guard=None):
    """where the knight's weapon items sit at rest, as Blender-space matrices of their canonical frames (tools/autorig/weapons.js):
    sword: grip centre, blade along +Z, flat facing +-Y;  shield: centre, face out along +Z, point down (-Y).
    The meshes are not merged into the body any more: the renderer mounts the equipped item on the bone (layer sheets)."""
    k = H / 1.8; M = {}
    if 'sword' in props:   # grip through the fist; blade between forward and the fingers, so it hangs forward-down at rest like the knight's
        w, t = Vector(J['hand_r']), Vector(J['tip_r']); f = w + (t - w) * 0.42 - Vector((0, 0, 0.012 * k))
        fing = (t - w).normalized(); d = (Vector((0, -1, 0)) + 1.1 * fing).normalized()
        x = (fing - d * fing.dot(d)).normalized(); y = d.cross(x)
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
    if ytail is not None:
        pts = []
        for yy in np.linspace(ytail, y1 - 0.01 * L, 5):
            k = np.abs(y - yy) < 0.02 * L; pts.append([x[k].mean(), yy, z[k].mean()])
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

    def run(s, local, world=None, root_t=None, root_r=None):
        world = world or {}; W = {}; P = {}
        for b in s.bones:
            n = b.name; h = s.rest[n].translation
            if b.parent is None:
                W[n] = root_r if root_r is not None else Matrix.Identity(3); P[n] = h + (root_t if root_t is not None else Vector())
            else:
                p = b.parent.name; P[n] = P[p] + W[p] @ (h - s.rest[p].translation)
                W[n] = world[n] if n in world else W[p] @ local.get(n, Matrix.Identity(3))
        return W, P

    def out(s, W, P, extraT=None):
        R = {n: W[n] @ s.rest[n].to_3x3().normalized() for n in W}; return R, dict(P), {}


def ik2(Hp, A, B, C, T, bend):
    """two-bone IK: hip Hp, rest knee B, rest ankle C (only lengths used); target T for the ankle. returns new knee, ankle"""
    l1 = (B - A).length; l2 = (C - B).length; d = T - Hp; dl = min(d.length, (l1 + l2) * 0.999); d = d.normalized() * dl if d.length > 1e-6 else Vector((0, 0, -dl))
    a = (l1 * l1 - l2 * l2 + dl * dl) / (2 * dl); h = math.sqrt(max(l1 * l1 - a * a, 0)); dn = d.normalized()
    perp = (bend - bend.dot(dn) * dn); perp = perp.normalized() if perp.length > 1e-6 else Vector((0, -1, 0))
    K = Hp + dn * a + perp * h; return K, Hp + d


def rig_quad(ob, H, args):
    V = surface_points(ob); J, info = quad_joints(V); L = np.ptp(V[:, 1])
    bones = [('root', None), ('pelvis', 'root'), ('spine_01', 'pelvis'), ('spine_02', 'spine_01'), ('spine_03', 'spine_02'), ('neck_01', 'spine_03'), ('Head', 'neck_01')]
    tails = {'root': [0, 0.1 * H, 0], 'pelvis': J['spine_01'], 'spine_01': J['spine_02'], 'spine_02': J['spine_03'], 'spine_03': J['neck_01'], 'neck_01': J['Head'], 'Head': J['snout']}
    for leg, (a, b, c, d) in QUAD_LEGS.items():
        bones += [(a, 'spine_03' if leg[0] == 'f' else 'pelvis'), (b, a), (c, b), (d, c)]; tails.update({a: J[b], b: J[c], c: J[d], d: J[d + '_end']})
    if info['tail']:
        bones += [('tail_01', 'pelvis'), ('tail_02', 'tail_01'), ('tail_03', 'tail_02')]; tails.update({'tail_01': J['tail_02'], 'tail_02': J['tail_03'], 'tail_03': J['tail_end']})
    arm = build_armature('Armature', bones, {b: J[b] for b, _ in bones}, tails)
    deform = [b for b, _ in bones if b != 'root']

    def allow(P, names):   # legs only below the body; left legs not on the right side; tail only behind the hips
        A = np.ones((len(P), len(names))); z = P[:, 2]; bz = info['belly'] * H
        for j, n in enumerate(names):
            if n in ('upperarm_l', 'upperarm_r', 'thigh_l', 'thigh_r'): A[z > bz + 0.5 * (J['spine_02'][2] - bz) + 0.05 * H, j] = 0
            elif any(n in v for v in QUAD_LEGS.values()): A[z > bz + 0.04 * H, j] = 0
            if n.endswith('_l'): A[P[:, 0] < -0.005 * H, j] = 0
            if n.endswith('_r'): A[P[:, 0] > 0.005 * H, j] = 0
            if n.startswith('tail'): A[P[:, 1] < J['pelvis'][1], j] = 0
        return A
    skin(ob, arm, deform, H, args.weights, allow)
    fk = FK(arm); rest = fk.rest; Vh = lambda n: rest[n].translation.copy()
    paws0 = {leg: Vh(QUAD_LEGS[leg][2]) for leg in QUAD_LEGS}   # ankle/wrist rest positions = IK targets
    X = 'X'; leglen = np.mean([(Vh(QUAD_LEGS[l][0]) - paws0[l]).length for l in QUAD_LEGS])
    has_tail = info['tail']

    def pose(spine=0.0, spine_yaw=0.0, roll=0.0, head_p=0.0, head_y=0.0, neck_p=0.0, tail_y=0.0, tail_p=0.0, body_t=Vector(), body_pitch=0.0, pivot='hips',
             feet=None, fk_legs=None, root_r=None, root_t=None):
        """body_pitch rotates the whole torso about the hips (+ = nose up). feet: {leg: world ankle target} for IK legs."""
        loc = {}; PX = lambda v: rot(X, -v)   # + = nose/tail up (the model faces -Y)
        pv = Vh('pelvis') if pivot == 'hips' else Vh('spine_03')
        Rb = PX(body_pitch) @ rot('Y', roll); loc['pelvis'] = Rb
        loc['spine_01'] = PX(spine * 0.3) @ rot('Z', spine_yaw * 0.3); loc['spine_02'] = PX(spine * 0.3) @ rot('Z', spine_yaw * 0.3); loc['spine_03'] = PX(spine * 0.4) @ rot('Z', spine_yaw * 0.4)
        loc['neck_01'] = PX(neck_p) @ rot('Z', head_y * 0.4); loc['Head'] = PX(head_p) @ rot('Z', head_y * 0.6)
        if has_tail:
            for i, t in enumerate(('tail_01', 'tail_02', 'tail_03')): loc[t] = rot('Z', tail_y * (0.6 + 0.3 * i)) @ PX(tail_p * (0.6 + 0.2 * i))
        # translate so that a pitch about the pelvis head turns around the chosen pivot
        shift = (pv - Vh('pelvis')) - Rb @ (pv - Vh('pelvis'))
        rt = (root_t or Vector()) ; ptrans = body_t + shift
        world = {}
        for leg, (a, b, c, d) in QUAD_LEGS.items():
            if fk_legs and leg in fk_legs:
                for bn, r in zip((a, b, c, d), fk_legs[leg]): loc[bn] = r
        Wd, Pd = run_with_pelvis(loc, rt, root_r, ptrans)
        if feet:
            for leg, tgt in feet.items():
                a, b, c, d = QUAD_LEGS[leg]; hip = Pd[a]; bend = (Vh(b) - (Vh(a) + Vh(c)) / 2); bend.x = 0
                if bend.length < 0.01 * H: bend = Vector((0, -1 if leg[0] == 'h' else 1, 0))
                K, A = ik2(hip, Vh(a), Vh(b), Vh(c), tgt, bend.normalized())
                world[a] = swing(Vh(b) - Vh(a), K - hip) @ Matrix.Identity(3); world[b] = swing(Vh(c) - Vh(b), A - K)
                world[c] = (root_r or Matrix.Identity(3)) @ loc.get(c, Matrix.Identity(3))
            Wd, Pd = run_with_pelvis(loc, rt, root_r, ptrans, world)
        return fk.out(Wd, Pd)

    def run_with_pelvis(loc, rt, root_r, ptrans, world=None):
        # FK where the pelvis head is offset by ptrans (in world) — implemented by temporarily shifting its rest head
        saved = rest['pelvis'].translation.copy(); rest['pelvis'].translation = saved + (root_r.inverted() @ ptrans if root_r is not None else ptrans)
        try: return fk.run(loc, world, root_t=rt, root_r=root_r)
        finally: rest['pelvis'].translation = saved

    clips = {}
    stride = 0.55 * leglen; lift = 0.2 * leglen

    def feet_at(off):
        return {leg: paws0[leg] + off.get(leg, Vector()) for leg in QUAD_LEGS}

    # idle: breathing, a slow look around, tail sway (2 s loop)
    def idle(i):
        u = i / 60; w = 2 * math.pi * u
        return pose(spine=0.02 * math.sin(w * 2), head_y=0.25 * math.sin(w), head_p=0.06 * math.sin(w * 2 + 1), neck_p=0.04 * math.sin(w),
                    tail_y=0.25 * math.sin(w * 1 + 0.5), body_t=Vector((0, 0, 0.006 * H * math.sin(w * 2))), feet=feet_at({}))
    clips['idle'] = (60, idle)
    # walk: diagonal (trot-like) gait, one loop; stance feet slide back at constant speed on the ground, swing feet arc forward
    PH = {'fl': 0.0, 'hr': 0.0, 'fr': 0.5, 'hl': 0.5}; duty = 0.6

    def walk(i):
        u = i / 32; off = {}
        for leg, ph in PH.items():
            p = (u + ph) % 1.0
            if p < duty: q = p / duty; off[leg] = Vector((0, -stride / 2 + stride * q, 0))
            else: q = (p - duty) / (1 - duty); off[leg] = Vector((0, stride / 2 - stride * smooth(0, 1, q), lift * math.sin(math.pi * q)))
        w = 2 * math.pi * u
        return pose(spine_yaw=0.05 * math.sin(w), roll=0.03 * math.sin(w), head_p=0.05 * math.sin(2 * w), tail_y=0.3 * math.sin(w),
                    body_t=Vector((0, 0, 0.012 * H * math.cos(4 * math.pi * u))), feet=feet_at(off))
    clips['walk'] = (32, walk)

    # atk: crouch back, lunge forward with the head snapping into a bite, recover (0.9 s)
    def atk(i):
        u = i / 27; back = smooth(0.0, 0.3, u) * (1 - smooth(0.3, 0.45, u)); lunge = smooth(0.3, 0.45, u) * (1 - smooth(0.62, 1.0, u))
        bt = Vector((0, 0.1 * L * back - 0.22 * L * lunge, -0.06 * H * back + 0.02 * H * lunge))
        bite = math.sin(math.pi * smooth(0.38, 0.6, u))
        fl = {'fl': Vector((0, -0.18 * L * lunge, 0.12 * H * math.sin(math.pi * smooth(0.3, 0.6, u)))), 'fr': Vector((0, -0.18 * L * lunge, 0.12 * H * math.sin(math.pi * smooth(0.3, 0.6, u))))}
        return pose(body_t=bt, body_pitch=0.06 * back - 0.08 * lunge, neck_p=-0.25 * lunge + 0.1 * back, head_p=0.35 * back - 0.25 * bite, tail_p=0.3 * back, feet=feet_at(fl))
    clips['atk'] = (27, atk)

    # skill: rear up on the hind legs and howl (1.5 s)
    def skill(i):
        u = i / 45; up = smooth(0.0, 0.3, u) * (1 - smooth(0.75, 1.0, u)); howl = smooth(0.25, 0.4, u) * (1 - smooth(0.7, 0.85, u))
        fl = {}
        Rb = rot(X, -0.55 * up); hip = Vh('pelvis')
        for leg in ('fl', 'fr'):
            t = hip + Rb @ (paws0[leg] - hip); t.z = max(t.z, paws0[leg].z); fl[leg] = t - paws0[leg] + Vector((0, 0.05 * L * up * math.sin(6 * math.pi * u), 0))
        return pose(body_pitch=0.55 * up, neck_p=0.3 * howl, head_p=0.55 * howl, tail_p=-0.3 * up, body_t=Vector((0, 0.05 * L * up, 0)), feet=feet_at(fl))
    clips['skill'] = (45, skill)

    # hit: recoil back, head jerks up, a sideways flinch (0.35 s)
    def hit(i):
        u = i / 10; k = math.sin(math.pi * smooth(0, 0.35, u)) if u < 0.35 else 1 - smooth(0.35, 1, u)
        return pose(body_t=Vector((0, 0.07 * L * k, 0.01 * H * k)), body_pitch=0.08 * k, head_p=0.35 * k, head_y=0.15 * k, roll=0.06 * k, spine=-0.06 * k, feet=feet_at({}))
    clips['hit'] = (10, hit)

    # death: legs buckle, the body rolls onto its side and settles; head and tail go limp (1.6 s)
    half = float(np.percentile(np.abs(V[:, 0]), 98))

    def death(i):
        u = i / 48; f = smooth(0.15, 0.7, u); sag = smooth(0.0, 0.3, u)
        ang = -math.radians(88) * f; Rr = rot('Y', ang)
        pivot = Vector((-half, 0, 0)); rt = pivot - Rr @ pivot - Vector((0, 0, 0.1 * H * sag * (1 - f) - 0.04 * H * f))   # roll onto the -X flank
        limp = {leg: (rot(X, (0.3 if leg[0] == 'f' else -0.3) * f), rot(X, (-0.5 if leg[0] == 'f' else 0.5) * f), rot(X, 0.3 * f), Matrix.Identity(3)) for leg in QUAD_LEGS}
        return pose(root_r=Rr, root_t=rt, head_p=-0.4 * f, neck_p=-0.3 * f, tail_p=-0.3 * f, spine=-0.05 * f, fk_legs=limp)
    belly_h = info['belly'] * H
    clips['death'] = (48, death)
    for nm in ('idle', 'walk', 'atk', 'skill', 'hit', 'death'):
        n, pf = clips[nm]; bake(arm, nm, n, pf)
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
def shrink_textures(size):
    for im in bpy.data.images:
        if im.size[0] > size or im.size[1] > size:
            f = size / max(im.size); im.scale(max(1, int(im.size[0] * f)), max(1, int(im.size[1] * f)))


def export(path, arm, ob):
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = arm
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_skins=True, export_def_bones=False, export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False,
                              export_frame_range=False, export_morph=False, export_apply=False)


def register(name, out, kind, style, mounts=None, frames=None):
    reg = json.load(open(REG)) if os.path.exists(REG) else {}
    reg.setdefault('_readme', 'auto-rigged models for hero2.html (added by tools/autorig/render.js). Written by autorig.py --name.')
    e = {'model': '/repo/' + os.path.relpath(os.path.abspath(out), REPO).replace(os.sep, '/'), 'kind': kind}
    if kind == 'humanoid' and style == 'npc':
        e['clips'] = {k: k for k in ('idle', 'walk', 'talk')}; e['npc'] = 1
    elif kind == 'humanoid' and style in ('bow', 'staff'):
        e.update({'weapon': style, 'hand': 'hand_r'})   # the archer/mage clips of hero2 itself (the rig takes the shared clips 1:1)
    else:
        e['clips'] = {k: k for k in ('idle', 'walk', 'atk', 'skill', 'hit', 'death')}
        if kind == 'humanoid': e['hits'] = {'atk': 5, 'skill': [5, 7]} if style == 'caster' else {'atk': 4, 'skill': [4, 6]}   # frame of 12 where the blow lands
    if frames and style == 'npc': e['frames'] = frames   # baked clip lengths (30 fps): npcsheets.py derives the frame timing from them
    if mounts: e['mounts'] = mounts   # weapon items mounted on bones by the renderer (weapons.js), e.g. sword on hand_r, shield on lowerarm_l
    reg[name] = e; json.dump(reg, open(REG, 'w'), indent=1, ensure_ascii=False); log('registered "%s" in %s' % (name, os.path.relpath(REG, REPO)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inp'); ap.add_argument('out')
    ap.add_argument('--kind', default='auto', choices=['auto', 'humanoid', 'quad', 'blob'])
    ap.add_argument('--height', type=float, help='target height in m (humanoid 1.8, quad 1.0, blob 0.9)')
    ap.add_argument('--name', help='id to register in tools/autorig/models.json (for render.js / sheets.sh)')
    ap.add_argument('--flip', action='store_true', help='turn the model 180 deg (after the automatic facing test)')
    ap.add_argument('--npc', help='--style npc preset: guard (sentry, spear upright: --hold spear_crimson), instructor (sword planted: --hold sword_basic), merchant (rubs hands, waddles, welcoming talk), elder (stooped, slow: --hold staff_walk), hunter (--hold bow, left hand), smith (--hold hammer_forge on the shoulder), tele (--hold glow_cyan between the hands), peddler (big pack: bouncy walk, open-arm talk), keeper (plain, welcoming talk), carto (points out a direction in talk), jeweler (holds up a gem in talk), leather (presents his work in talk), tailor (measuring gesture in talk), priest (palm-up blessing in talk), chief (upright, sweeping welcome in talk), seria or arcane (regal, gliding walk, arcane palm circle in talk), plain')
    ap.add_argument('--hold', help='--style npc: a prop (props.json) or item (weapons.json) id held in the right fist: spear upright butt down, sword planted point down')
    ap.add_argument('--style', default='melee', choices=['melee', 'caster', 'bow', 'staff', 'npc'],
                    help='humanoid attacks: melee (sword swing + spin slash, embedded), caster (spell cast, embedded), bow/staff (hero2 shared archer/mage clips + weapon), npc (town NPC: idle, walk, talk only; --npc preset)')
    ap.add_argument('--props', default='', help='humanoid extras, comma list: sword (right fist), shield (left forearm)')
    ap.add_argument('--weights', default='heat', choices=['heat', 'envelope'])
    ap.add_argument('--sleeve-low', type=float, default=0.18, help='humanoid: wide hanging sleeves reach down to this height above the crotch (x height); lower it (e.g. 0.06) when the bottom of very wide sleeves stays put as flat fins')
    ap.add_argument('--sway', default='auto', help='humanoid secondary motion chains: auto (= skirt,hair,sleeve where found), none, or a comma list of skirt,hair,sleeve')
    ap.add_argument('--tex', type=int, default=1024, help='shrink textures larger than this (0 = keep)')
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    reset(); ob = load_mesh(a.inp); kind = a.kind
    if kind == 'auto':
        kind, why = guess_kind(surface_points(ob, 60000)); log('kind auto ->', kind, '(' + why + ')')
    H = a.height or {'humanoid': 1.8, 'quad': 1.0, 'blob': 0.9}[kind]
    normalise(ob, kind, H, a.flip); log('normalised: %s, height %.2f m, feet at y=0, centred' % (kind, H))
    arm, info = {'humanoid': rig_humanoid, 'quad': rig_quad, 'blob': rig_blob}[kind](ob, H, a)
    if a.tex: shrink_textures(a.tex)
    export(a.out, arm, ob); log('wrote %s (%d bones)' % (a.out, len(arm.data.bones)))
    if a.name: register(a.name, a.out, kind, a.style, info.get('mounts') if isinstance(info, dict) else None, info.get('frames') if isinstance(info, dict) else None)
    log('done in %.1fs' % (time.time() - T0))


if __name__ == '__main__':
    main()
