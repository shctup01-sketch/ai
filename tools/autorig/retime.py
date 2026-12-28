#!/usr/bin/env python3
"""Stretch a too-sudden move over more frames in an already rigged model, keeping skeleton, mesh and every other clip as they are.
   python3 tools/autorig/retime.py in.glb out.glb --clips atk,skill --map "0:0,0.22:0.30,0.47:0.45,1:1"
--map: new_time:old_time pairs (fractions of the clip, piecewise linear). The example gives a dive that took the clip's 0.30-0.45
(one sampled sheet frame) the span 0.22-0.47 (three), with the landing still on the same frame. Clip length is unchanged."""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy


def fcurves(act):
    if hasattr(act, 'layers') and len(act.layers):
        out = []
        for ly in act.layers:
            for st in ly.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out
    return list(act.fcurves)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--clips', default='atk,skill'); ap.add_argument('--map', required=True); a = ap.parse_args()
    M = np.array([[float(v) for v in p.split(':')] for p in a.map.split(',')])
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
    for nm in a.clips.split(','):
        act = bpy.data.actions.get(nm)
        if act is None: A.log('no clip ' + nm); continue
        f0, f1 = act.frame_range; n = 0
        for fc in fcurves(act):
            ks = fc.keyframe_points; xs = np.array([k.co[0] for k in ks]); ys = np.array([k.co[1] for k in ks])
            if len(xs) < 2: continue
            u = (xs - f0) / max(f1 - f0, 1e-9); src = np.interp(u, M[:, 0], M[:, 1]) * (f1 - f0) + f0; yn = np.interp(src, xs, ys)
            for k, y in zip(ks, yn): k.co[1] = y; k.handle_left[1] = y; k.handle_right[1] = y; k.interpolation = 'LINEAR'
            fc.update(); n += 1
        A.log('%s: %d curves retimed over frames %g..%g' % (nm, n, f0, f1))
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
    A.log('wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
