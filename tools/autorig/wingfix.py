#!/usr/bin/env python3
"""Rigged demon/succubus wings: the rig took the wing membranes for sleeves (sway_sleeve chains on the arms) and gave their
lower edges thigh/hand weight, so in motion the wings swung with the arms and were dragged down to the legs (stretched, crumpled).
This rewrites the skin of a rigged glb in place: every wing vertex (sleeve-chain weighted, or behind the back, away from the
arms, legs, head and the skirt/tail chains) rides rigidly on the chest (spine_03). Animations are kept.
  python3 tools/autorig/wingfix.py tools/autorig/models/<id>.glb [--back 0.05] [--zmin 0.3]"""
import sys, argparse, numpy as np
import bpy
from mathutils import Vector
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('--back', type=float, default=0.05); ap.add_argument('--zmin', type=float, default=0.3)
ap.add_argument('--out'); a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.glb)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; meshes = [o for o in bpy.data.objects if o.type == 'MESH']
ob = max(meshes, key=lambda o: len(o.data.vertices)); me = ob.data
P = np.array([(ob.matrix_world @ v.co)[:] for v in me.vertices]); H = P[:, 2].max()
J = {b.name: ((arm.matrix_world @ b.head_local), (arm.matrix_world @ b.tail_local)) for b in arm.data.bones}
def seg(n):
    h, t = J[n]; h = np.array(h[:]); t = np.array(t[:]); d = t - h; u = np.clip(((P - h) @ d) / max(d @ d, 1e-9), 0, 1); return np.linalg.norm(P - (h + u[:, None] * d), axis=1)
dA = np.min([seg(b + s) for s in 'lr' for b in ('upperarm_', 'lowerarm_', 'hand_')], 0)
dL = np.min([seg(b + s) for s in 'lr' for b in ('thigh_', 'calf_', 'foot_')], 0)
gn = {g.index: g.name for g in ob.vertex_groups}; idx = {g.name: g.index for g in ob.vertex_groups}
W = {}
for v in me.vertices: W[v.index] = {gn[g.group]: g.weight for g in v.groups}
spy = np.array(J['spine_03'][0][:])[1]
wing = []
for i in range(len(P)):
    w = W[i]; sl = sum(x for n, x in w.items() if n.startswith('sway_sleeve')); hd = w.get('Head', 0) + w.get('neck_01', 0); sk = sum(x for n, x in w.items() if n.startswith(('sway_skirt', 'sway_hair')))
    behind = P[i, 1] > spy + a.back * H and P[i, 2] > a.zmin * H and dA[i] > 0.06 * H and dL[i] > 0.07 * H and hd < 0.5 and sk < 0.3
    if sl > 0.1 or behind: wing.append(i)
g3 = ob.vertex_groups['spine_03']
for g in ob.vertex_groups:
    g.remove(wing)
g3.add(wing, 1.0, 'REPLACE')
print('wingfix: %d of %d vertices onto spine_03' % (len(wing), len(P)))
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=a.out or a.glb, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIONS',
                          export_skins=True, export_def_bones=False, export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False,
                          export_frame_range=False, export_morph=False, export_apply=False)
