#!/usr/bin/env python3
"""Take the stretched faces out of an already rigged model, keeping its skeleton and clips exactly as they are (autorig.destretch as a post-pass).
   python3 tools/autorig/destretch.py in.glb out.glb [--thr 1.5] [--seam]
A weapon rigid in the right fist (every vertex 100 % on hand_r) is left alone. See autorig.destretch for what is done and why."""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--thr', type=float, default=1.5); ap.add_argument('--seam', action='store_true'); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    ob = max(obs, key=lambda o: len(o.data.vertices))
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)   # the importer's bone shapes
    A.log('%s: %d vertices, %d bones, clips %s' % (os.path.basename(a.src), len(ob.data.vertices), len(arm.data.bones), sorted(x.name for x in bpy.data.actions)))
    keep = None; g = ob.vertex_groups.get('hand_r')
    if g is not None:
        keep = np.zeros(len(ob.data.vertices), bool)
        for v in ob.data.vertices:
            for q in v.groups:
                if q.group == g.index and q.weight > 0.999: keep[v.index] = True
        A.log('held weapon: %d vertices rigid on hand_r kept' % int(keep.sum()))
        if keep.sum() < 200: keep = None
    A.destretch(arm, ob, a.thr, keep, seam=a.seam)
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
    A.log('wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
