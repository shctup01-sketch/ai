"""Mixamo clips -> clips on the mannequin (UAL) skeleton the hero renderer plays.
  python3 -I mixamo2ual.py out.glb Name=a.fbx[+b.fbx...][:inplace] ...
Each bone takes the Mixamo bone's world-space turn away from its T-pose (both rigs rest in a T-pose), so the limbs point where the
mocap's do whatever the bone axes; the hip travel is scaled by hip height, and each ankle is then put by leg IK where the mocap has it
(same scale, measured from the ground), so the feet stand on the ground and do not slide although the leg proportions differ. a.fbx+b.fbx plays the files one after another as one clip."""
import bpy, sys, os, json
from mathutils import Quaternion, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
MAP = {'pelvis': 'Hips', 'spine_01': 'Spine', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'neck_01': 'Neck', 'Head': 'Head'}
for s, S_ in (('l', 'Left'), ('r', 'Right')):
    MAP.update({'clavicle_' + s: S_ + 'Shoulder', 'upperarm_' + s: S_ + 'Arm', 'lowerarm_' + s: S_ + 'ForeArm', 'hand_' + s: S_ + 'Hand',
                'thigh_' + s: S_ + 'UpLeg', 'calf_' + s: S_ + 'Leg', 'foot_' + s: S_ + 'Foot', 'ball_' + s: S_ + 'ToeBase'})
    for f, F in (('thumb', 'Thumb'), ('index', 'Index'), ('middle', 'Middle'), ('ring', 'Ring'), ('pinky', 'Pinky')):
        for i in (1, 2, 3): MAP['%s_0%d_%s' % (f, i, s)] = '%sHand%s%d' % (S_, F, i)
out = sys.argv[1]; jobs = sys.argv[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', 'charsprite', 'c2', 'ual.glb'))
T = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for o in list(bpy.data.objects):
    if o is not T: bpy.data.objects.remove(o)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
sc = bpy.context.scene; sc.render.fps = 30
HT = {b.name: (T.matrix_world @ b.matrix_local).translation.copy() for b in T.data.bones}
RT = {b.name: (T.matrix_world @ b.matrix_local).to_quaternion() for b in T.data.bones}
order = [b for b in T.data.bones]            # parents first
info = {}
for job in jobs:
    name, rest = job.split('='); inplace = rest.endswith(':inplace'); files = rest.replace(':inplace', '').split('+')
    frames = []                               # per frame: {ualbone: D quat}, hip offset
    for f in files:
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f); new = [o for o in bpy.data.objects if o not in before]
        M = [o for o in new if o.type == 'ARMATURE'][0]; act = M.animation_data.action; f0, f1 = [int(round(x)) for x in act.frame_range]
        pre = M.data.bones[0].name.split('Hips')[0]
        RM = {u: (M.matrix_world @ M.data.bones[pre + m].matrix_local).to_quaternion() for u, m in MAP.items()}
        h0 = (M.matrix_world @ M.data.bones[pre + 'Hips'].matrix_local).translation.copy()
        k = (T.matrix_world @ T.data.bones['pelvis'].matrix_local).translation.z / h0.z
        for fr in range(f0, f1 + 1):
            sc.frame_set(fr); D = {}
            for u, m in MAP.items(): D[u] = (M.matrix_world @ M.pose.bones[pre + m].matrix).to_quaternion() @ RM[u].inverted()
            hp = ((M.matrix_world @ M.pose.bones[pre + 'Hips'].matrix).translation - h0) * k; an = {}
            for sd, S_ in (('l', 'Left'), ('r', 'Right')):
                a = (M.matrix_world @ M.pose.bones[pre + S_ + 'Foot'].matrix).translation * k
                a.z += HT['foot_' + sd].z - (M.matrix_world @ M.data.bones[pre + S_ + 'Foot'].matrix_local).translation.z * k; an[sd] = a
            frames.append((D, hp, an))
        for o in new: bpy.data.objects.remove(o)
    if inplace:
        n = len(frames); a = frames[0][1].copy(); b = frames[-1][1].copy()
        for i, (D, hp, an) in enumerate(frames):  # take out the forward travel (and any drift), keep the bob and sway
            t = i / max(1, n - 1)
            for v in (hp, an['l'], an['r']): v.x -= a.x + (b.x - a.x) * t; v.y -= a.y + (b.y - a.y) * t
    act = bpy.data.actions.new(name); T.animation_data_create(); T.animation_data.action = act
    for pb in T.pose.bones: pb.rotation_mode = 'QUATERNION'
    prevq = {}
    for i, (D, hp, an) in enumerate(frames):
        for sd in 'lr':                       # leg IK: ankle onto the mocap's, the knee kept in its bend plane, the foot's own turn kept
            th, ca, ft = 'thigh_' + sd, 'calf_' + sd, 'foot_' + sd
            Sp = HT['pelvis'] + hp + D['pelvis'] @ (HT[th] - HT['pelvis']); E = Sp + D[th] @ (HT[ca] - HT[th]); W = E + D[ca] @ (HT[ft] - HT[ca])
            la, lb = (E - Sp).length, (W - E).length; d = an[sd] - Sp; dl = max(0.05, min(d.length, (la + lb) * 0.999)); dr = d.normalized()
            cs = (la * la + dl * dl - lb * lb) / (2 * la * dl); sn = max(0.0, 1 - cs * cs) ** 0.5
            pv = (E - Sp) - dr * (E - Sp).dot(dr)
            if pv.length < 1e-5: pv = Vector((0, -1, 0)) - dr * Vector((0, -1, 0)).dot(dr)
            E2 = Sp + dr * (la * cs) + pv.normalized() * (la * sn); q1 = (E - Sp).rotation_difference(E2 - Sp)
            W1 = E2 + q1 @ (W - E); q2 = (W1 - E2).rotation_difference(Sp + dr * dl - E2)
            D = dict(D); D[ca] = q2 @ q1 @ D[ca]; D[th] = q1 @ D[th]
        Dw = {}
        for b in order:
            Dp = Dw[b.parent.name] if b.parent else Quaternion()
            Dt = D.get(b.name, Dp); Dw[b.name] = Dt
            q = RT[b.name].inverted() @ Dp.inverted() @ Dt @ RT[b.name]
            if b.name in prevq and prevq[b.name].dot(q) < 0: q.negate()
            prevq[b.name] = q.copy(); pb = T.pose.bones[b.name]; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=i)
        pb = T.pose.bones['pelvis']; pb.location = (T.matrix_world @ T.data.bones['pelvis'].matrix_local).to_3x3().inverted() @ hp; pb.keyframe_insert('location', frame=i)
    info[name] = len(frames)
    T.animation_data.action = None
    for pb in T.pose.bones: pb.rotation_quaternion = Quaternion(); pb.location = Vector()
for a in list(bpy.data.actions):
    if a.name not in info: bpy.data.actions.remove(a)
for a in bpy.data.actions: a.use_fake_user = True
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=False, export_skins=True, export_yup=True)
print('CLIPS', json.dumps(info))
