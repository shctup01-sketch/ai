#!/usr/bin/env python3
"""Free-arm pose for a one-handed weapon swing (keeps skeleton and skin). The generated attack clips swing the weapon arm and leave the
other arm stuck straight out like a plank with a flat open hand. Here, through the middle of the clip, the free upper arm comes down
toward the body, the elbow bends (forearm across the front, as a counterweight to the swing) and the fingers curl. The ends of the clip
are left alone so it still joins the idle pose.
  python3 tools/autorig/armpose.py in.glb out.glb [--clips atk,skill] [--side l] [--k 1.0]"""
import sys, os, math, argparse
import bpy
from mathutils import Vector, Matrix, Quaternion
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--clips', default='atk,skill'); ap.add_argument('--side', default='l'); ap.add_argument('--k', type=float, default=1.0)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]); sd = a.side
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
PB = arm.pose.bones; UP, LO, HA = PB['upperarm_' + sd], PB['lowerarm_' + sd], PB['hand_' + sd]; CH = PB['spine_03']
FING = [b for b in PB if b.name.endswith('_' + sd) and b.name.split('_')[0] in ('index', 'middle', 'ring', 'pinky') and 'leaf' not in b.name]
upd = lambda: bpy.context.view_layer.update()
def fcs(act):
    try: return act.layers[0].strips[0].channelbag(act.slots[0]).fcurves
    except Exception: return act.fcurves
def use(act):
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
# rest frame of the chest: which way the body faces and where the free side is
RC = arm.data.bones['spine_03'].matrix_local.to_3x3(); SIDE0 = (arm.data.bones['hand_' + sd].head_local - arm.data.bones['spine_03'].head_local); SIDE0.z = 0; SIDE0.normalize()
FWD0 = Vector((0, -1, 0)); UP0 = Vector((0, 0, 1))
# finger curl axis: the local X turn that takes a fingertip toward the palm (down, in the rest pose)
def curl_sign(b):
    rb = arm.data.bones[b.name]; ax = rb.matrix_local.to_3x3() @ Vector((1, 0, 0)); tip = Quaternion(ax, 0.3) @ (rb.tail_local - rb.head_local); return 1.0 if tip.z < (rb.tail_local - rb.head_local).z else -1.0
CS = {b.name: curl_sign(b) for b in FING}
def aim(pb, d_new):
    """turn a pose bone about its head so it points along d_new (world)"""
    M = pb.matrix.copy(); d = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); q = d.rotation_difference(d_new.normalized()); h = M.to_translation()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M; upd()
def slerp_dir(x, y, t): q = x.rotation_difference(y); return Quaternion(q.axis, q.angle * t) @ x if q.angle > 1e-5 else x.copy()
def turn_toward(x, y, ang): q = x.rotation_difference(y); return Quaternion(q.axis, min(ang, q.angle)) @ x if q.angle > 1e-5 else x.copy()
for nm in a.clips.split(','):
    act = bpy.data.actions.get(nm)
    if act is None: continue
    use(act); F = fcs(act); ref = next(f for f in F if '"pelvis"' in f.data_path and 'rotation' in f.data_path); ts = sorted({round(k.co[0], 4) for k in ref.keyframe_points}); t0, t1 = ts[0], ts[-1]
    bones = [UP, LO] + FING; new = {}
    for t in ts:
        bpy.context.scene.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); upd(); ph = (t - t0) / max(t1 - t0, 1e-6)
        sm = lambda e0, e1, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - e0) / (e1 - e0)))); w = a.k * sm(0.0, 0.18, ph) * sm(1.0, 0.82, ph)
        R = (arm.matrix_world @ CH.matrix).to_3x3() @ RC.inverted(); fwd, up, side = (R @ FWD0).normalized(), UP0, (R @ SIDE0).normalized()
        du = (UP.matrix.to_3x3() @ Vector((0, 1, 0))).normalized(); df = (LO.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
        elev = du.z; straight = du.dot(df)                         # how raised the arm is, how straight the elbow
        need = w * min(1.0, max(0.0, (elev + 0.55) / 0.6))          # an arm already hanging is left as it is
        tu = (-up * 0.80 + fwd * 0.30 + side * 0.42).normalized(); du2 = slerp_dir(du, tu, 0.74 * need); aim(UP, du2)
        df = (LO.matrix.to_3x3() @ Vector((0, 1, 0))).normalized(); tf = (fwd * 0.60 + up * 0.45 - side * 0.60).normalized()
        want = math.radians(80) * need * min(1.0, max(0.0, (straight - 0.35) / 0.5)); aim(LO, turn_toward(df, tf, want))
        new[t] = {b.name: b.matrix_basis.to_quaternion() for b in (UP, LO)}
        for b in FING: new[t][b.name] = b.matrix_basis.to_quaternion() @ Quaternion((1, 0, 0), CS[b.name] * math.radians(34) * w)
    for f in [f for f in F if 'rotation' in f.data_path and any('"%s"' % b.name in f.data_path for b in bones)]: F.remove(f)
    for t in ts:
        for b in bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = new[t][b.name]; b.keyframe_insert('rotation_quaternion', frame=t)
    print('armpose: %s reworked, %d keys, %d finger bones' % (nm, len(ts), len(FING)), flush=True)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                          export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
print('wrote', a.out, round(os.path.getsize(a.out) / 1e6, 1), 'MB')
