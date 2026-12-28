#!/usr/bin/env python3
"""Cloth-like sway for a one-shoulder cape on a rigged hero glb (mage_m: the half cape over the right shoulder).
The rig had the cape skinned to the arm, pelvis and right thigh, so it swung with the arm and stretched with the stride.
This adds a bone chain (cape_01..) hanging from the clavicle, moves the cape's vertices onto it (blended into the old
weights at the shoulder, where the cape sits on the pauldron), and bakes a verlet simulation into every clip: gravity,
a forward-walk drag (the cape trails back and flutters), inertia from the body's motion, and the body (torso, arm, leg
capsules) pushing the cloth out of the way. Loops are simulated three times and the last pass is kept, so they repeat cleanly.
  python3 tools/autorig/capephys.py <glb> --side r --verts asym.npy(optional)"""
import sys, math, argparse, numpy as np
import bpy
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('--out'); ap.add_argument('--side', default='r')
ap.add_argument('--chain', default='-0.18,0.03,1.44;-0.20,0.07,1.25;-0.19,0.0,1.06;-0.15,-0.02,0.84', help='joints (m, rest, armature space), top first')
ap.add_argument('--top', default='1.36,1.22', help='cape weights blend in from the old weights between these heights')
ap.add_argument('--wind', type=float, default=3.2, help='walk: backward drag acceleration m/s^2')
ap.add_argument('--stiff', type=float, default=0.08, help='pull toward the rigid (rest-shaped) pose per step')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.glb)
scn = bpy.context.scene; FPS = scn.render.fps / scn.render.fps_base
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; ob = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() == arm]
ob = max(ob, key=lambda o: len(o.data.vertices)); AW = arm.matrix_world.copy(); AWi = AW.inverted()
S = a.side; PAR = 'clavicle_' + S
J = [Vector([float(v) for v in p.split(',')]) for p in a.chain.split(';')]; NB = len(J) - 1
# ---- cape vertices: parts on the cape side with no mirror twin (the cape is the asymmetric piece), off the forearm/hand
me = ob.data; P = np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices]); gn = {g.index: g.name for g in ob.vertex_groups}
W = [{gn[g.group]: g.weight for g in v.groups} for v in me.vertices]
kd = KDTree(len(P))
for i, p in enumerate(P): kd.insert(p, i)
kd.balance()
sg = -1 if S == 'r' else 1
zt0, zt1 = [float(v) for v in a.top.split(',')]; zlo = J[-1].z - 0.08
cape = []
for i, p in enumerate(P):
    if p[0] * sg < 0.06 or not (zlo < p[2] < J[0].z + 0.03): continue
    if kd.find((-p[0], p[1], p[2]))[2] < 0.03: continue
    if W[i].get('lowerarm_' + S, 0) + W[i].get('hand_' + S, 0) > 0.3: continue
    cape.append(i)
print('capephys: %d cape vertices' % len(cape))
# ---- bones
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
names = ['cape_%02d' % (k + 1) for k in range(NB)]; prev = eb[PAR]
for k, n in enumerate(names):
    b = eb.new(n); b.head = AWi @ J[k]; b.tail = AWi @ J[k + 1]; b.roll = 0; b.parent = prev; b.use_connect = k > 0; b.use_deform = True; prev = b
bpy.ops.object.mode_set(mode='OBJECT')
# ---- weights: along the chain by height, blended into the old weights at the top
zs = [j.z for j in J]; mids = [(zs[k] + zs[k + 1]) / 2 for k in range(NB)]
for n in names: ob.vertex_groups.new(name=n)
for i in cape:
    z = P[i][2]; s = min(1.0, max(0.0, (zt0 - z) / (zt0 - zt1)))
    cw = {}
    if z >= mids[0]: cw[names[0]] = 1.0
    elif z <= mids[-1]: cw[names[-1]] = 1.0
    else:
        for k in range(NB - 1):
            if mids[k + 1] <= z <= mids[k]:
                t = (mids[k] - z) / (mids[k] - mids[k + 1]); cw[names[k]] = 1 - t; cw[names[k + 1]] = t
    new = {n: w * (1 - s) for n, w in W[i].items()}
    for n, w in cw.items(): new[n] = new.get(n, 0) + w * s
    for g in ob.vertex_groups: g.remove([i])
    for n, w in new.items():
        if w > 1e-3: ob.vertex_groups[n].add([i], w, 'REPLACE')
# ---- simulation
pb = arm.pose.bones; rest = {b.name: AW @ b.matrix_local for b in arm.data.bones}
JL = [rest[PAR].inverted() @ j for j in J]   # chain joints in the clavicle's frame
L = [(J[k + 1] - J[k]).length for k in range(NB)]
CAPS = [('pelvis', 'spine_03', 0.15), ('spine_03', 'neck_01', 0.15), ('thigh_' + S, 'calf_' + S, 0.085), ('calf_' + S, 'foot_' + S, 0.07),
        ('upperarm_' + S, 'lowerarm_' + S, 0.06), ('lowerarm_' + S, 'hand_' + S, 0.05)]
def wpos(bn, tail=False):
    m = AW @ pb[bn].matrix
    return m @ Vector((0, pb[bn].bone.length, 0)) if tail else m.translation.copy()
def caps():
    out = []
    for b0, b1, r in CAPS:
        if b0 in pb and b1 in pb: out.append((wpos(b0), wpos(b1), r))
    return out
def push(p, cs):
    for h, t, r in cs:
        d = t - h; u = max(0.0, min(1.0, (p - h).dot(d) / max(d.length_squared, 1e-9))); c = h + d * u; v = p - c
        if v.length < r:
            n = v.normalized() if v.length > 1e-6 else Vector((sg, 0, 0)); p = c + n * r
    return p
for c in [c for c in arm.data.collections] if hasattr(arm.data, 'collections') else []: pass
acts = [x for x in bpy.data.actions]
LOOP = ('idle', 'walk', 'Idle_Loop', 'Walk_Loop')
SUB = 4
for act in acts:
    arm.animation_data.action = act
    f0, f1 = [int(round(v)) for v in act.frame_range]; nf = f1 - f0 + 1
    for n in names: pb[n].rotation_mode = 'QUATERNION'; pb[n].rotation_quaternion = (1, 0, 0, 0)
    # anchors per frame (pose of the parent) and body capsules
    A = []; CS = []; FW = []
    for f in range(f0, f1 + 1):
        scn.frame_set(f); M = AW @ pb[PAR].matrix
        A.append([M @ j for j in JL]); CS.append(caps())
        pm = AW @ pb['pelvis'].matrix; FW.append(pm.to_3x3() @ Vector((0, 0, 0)) if False else None)
    walk = act.name in ('walk', 'Walk_Loop'); loop = act.name in LOOP
    X = [p.copy() for p in A[0]]; Xo = [p.copy() for p in X]
    dt = 1.0 / FPS / SUB; g = Vector((0, 0, -9.8))
    def step(fi, tsec):
        global X, Xo
        for s_ in range(SUB):
            al = (s_ + 1) / SUB; fj = (fi + 1) % nf if loop else min(fi + 1, nf - 1)
            anc = [A[fi][k].lerp(A[fj][k], al) for k in range(len(J))]
            wind = Vector((0, 0, 0))
            if walk:
                ph = 2 * math.pi * (fi + al) / nf
                wind = Vector((0, a.wind * (1 + 0.35 * math.sin(2 * ph) + 0.2 * math.sin(6 * ph + 1)), 0))
            else:
                ph = 2 * math.pi * (fi + al) / nf
                wind = Vector((0.0, 0.45 * (1 + math.sin(ph)), 0))
            X[0] = anc[0].copy(); Xo[0] = anc[0].copy()
            for k in range(1, len(J)):
                v = (X[k] - Xo[k]) * 0.94; Xo[k] = X[k].copy(); X[k] = X[k] + v + (g + wind) * dt * dt
                X[k] = X[k].lerp(anc[k], a.stiff / SUB)   # shape memory: the cape keeps its draped form
            for it in range(3):
                for k in range(1, len(J)):
                    d = X[k] - X[k - 1]; X[k] = X[k - 1] + d.normalized() * L[k - 1]
                    X[k] = push(X[k], CS[fj])
    REC = []
    passes = 3 if loop else 1
    if not loop:   # settle on the first pose first
        for _ in range(int(FPS)): step(0, 0)
        X = [p.copy() for p in X]
    for ps in range(passes):
        for fi in range(nf):
            step(fi, 0)
            if ps == passes - 1: REC.append([p.copy() for p in X])
    if loop:   # seam: ease the last frames toward the first so the loop closes
        nb_ = max(2, nf // 6)
        for q in range(nb_):
            t = (q + 1) / (nb_ + 1); fi = nf - nb_ + q
            REC[fi] = [REC[fi][k].lerp(REC[0][k], t * t) for k in range(len(J))]
    # write rotations
    for fi, f in enumerate(range(f0, f1 + 1)):
        scn.frame_set(f)
        for k, n in enumerate(names):
            pb[n].rotation_quaternion = (1, 0, 0, 0); bpy.context.view_layer.update()
            M = AW @ pb[n].matrix; cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); want = (REC[fi][k + 1] - REC[fi][k]).normalized()
            qw = cur.rotation_difference(want)
            loc_q = M.to_quaternion().inverted() @ qw @ M.to_quaternion()
            pb[n].rotation_quaternion = loc_q; bpy.context.view_layer.update()
            pb[n].keyframe_insert('rotation_quaternion', frame=f)
    print('capephys: %s %d frames%s' % (act.name, nf, ' (loop)' if loop else ''))
arm.animation_data.action = bpy.data.actions.get('idle') or acts[0]
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for o in bpy.data.objects:
    if o.type == 'MESH': o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=a.out or a.glb, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIONS',
                          export_skins=True, export_def_bones=False, export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False,
                          export_frame_range=False, export_morph=False, export_apply=False)
