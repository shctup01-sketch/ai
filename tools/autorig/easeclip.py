#!/usr/bin/env python3
"""Soften what chosen bones do in one clip of an already rigged model (skeleton, mesh and the other clips stay).
   python3 tools/autorig/easeclip.py in.glb out.glb --bones upperarm,thigh [--clip death] [--k 0.4]
Every key of a bone whose name contains one of --bones keeps only the fraction --k of its turn away from the rest pose. For a limb whose
swing drags skin that should have stayed with the body (a turtle's flippers carry part of the shell rim: splayed wide in death, the rim
bent out as a wedge)."""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--clip', default='death'); ap.add_argument('--bones', required=True); ap.add_argument('--k', type=float, default=0.4); ap.add_argument('--ref', help='with --kloc: the clip whose first frame gives the place the bones come back to (a floating body whose hit clip was made standing on the ground: --ref idle)'); ap.add_argument('--kloc', type=float, help='also keep only this fraction of the bones\' shift away from where the clip ends (a pelvis that drops into the ground)'); a = ap.parse_args()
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
    from mathutils import Quaternion
    fa, fb = act.frame_range; n = 0; K = {}; sel = [b for b in arm.pose.bones if any(x in b.name for x in a.bones.split(','))]
    for f in range(int(round(fa)), int(round(fb)) + 1):
        sc.frame_set(f); vl.update(); K[f] = {b.name: (Quaternion().slerp(b.rotation_quaternion, a.k), b.location.copy()) for b in sel}
    if a.kloc is not None:   # the shift is counted from where the clip ends (the stance it returns to), so the clip still meets the others
        E = K[int(round(fb))]
        R = E
        if a.ref:
            ra = bpy.data.actions[a.ref]; arm.animation_data.action = ra
            if hasattr(arm.animation_data, 'action_slot') and ra.slots: arm.animation_data.action_slot = ra.slots[0]
            sc.frame_set(int(ra.frame_range[0])); vl.update(); R = {b.name: (None, b.location.copy()) for b in sel}; arm.animation_data.action = act
            if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
        for f in K: K[f] = {n_: (q, R[n_][1] + (l - E[n_][1]) * a.kloc) for n_, (q, l) in K[f].items()}
    for f, P in K.items():
        for b in sel:
            b.rotation_quaternion, b.location = P[b.name]; b.keyframe_insert('rotation_quaternion', frame=f); n += 1
            if a.kloc is not None: b.keyframe_insert('location', frame=f)
    A.log('%s: %d keys of %d bones kept at %g of their turn' % (a.clip, n, len(sel), a.k))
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
