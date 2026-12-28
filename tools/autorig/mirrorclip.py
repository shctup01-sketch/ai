#!/usr/bin/env python3
"""Mirror one clip left-to-right in an already rigged model (skeleton, mesh and the other clips stay).
   python3 tools/autorig/mirrorclip.py in.glb out.glb [--clip death]
For an animal whose tail curls off to one side: falling onto the other flank left the tail standing in the air, stiff. Mirrored, the body
comes down on the tail's side and the tail lies on the ground."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--clip', default='death'); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
    act = bpy.data.actions.get(a.clip)
    if act is None: A.log('no clip ' + a.clip); sys.exit(1)
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    sc = bpy.context.scene; vl = bpy.context.view_layer; bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); vl.objects.active = arm; bpy.ops.object.mode_set(mode='POSE')
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'
    bpy.ops.pose.select_all(action='SELECT'); fa, fb = act.frame_range; n = 0; K = {}
    for f in range(int(round(fa)), int(round(fb)) + 1):   # read every frame mirrored first (writing keys as we go would change the frames still to be read)
        sc.frame_set(f); vl.update(); bpy.ops.pose.copy(); bpy.ops.pose.paste(flipped=True); vl.update()
        K[f] = {b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy()) for b in arm.pose.bones}
    for f, P in K.items():
        for b in arm.pose.bones:
            b.location, b.rotation_quaternion, b.scale = P[b.name]
            b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('scale', frame=f); n += 1
    A.log('%s: %d bone keys mirrored over frames %g..%g' % (a.clip, n, fa, fb))
    bpy.ops.object.mode_set(mode='OBJECT'); arm.animation_data.action = None
    for t in arm.animation_data.nla_tracks: t.mute = False
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    vl.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
    A.log('wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
