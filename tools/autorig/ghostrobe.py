#!/usr/bin/env python3
"""Robe physics for a floating robed boss whose rig carries the legs rigidly on the pelvis (autorig --ghost): keeps the skeleton and skin.
The glide leaned the whole figure over like a board (root + pelvis tilt), so the robe pointed backwards as stiff as the body.
Here the lean moves up into the spine (the figure hunches into its glide), the lower robe hangs from an almost upright pelvis, and the
leg bones - which carry the skirt of the robe - become its cloth chain: thigh then shin trail behind the motion and sway with a lag
(follow-through), left and right out of step so the hem ripples. Idle gets a slow, small version of the same sway.
  python3 tools/autorig/ghostrobe.py in.glb out.glb [--sign 1]"""
import sys, os, math, argparse
import bpy
from mathutils import Quaternion
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--sign', type=float, default=1.0, help='+1/-1: which way the leg bones swing to trail behind')
ap.add_argument('--trail', type=float, default=1.0); a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
# the staff: its lower shaft was skinned to the robe (thigh, pelvis), which did not matter while the legs never moved. Every loose piece
# lying along the line of what the hand already holds rigidly becomes the hand's alone.
import numpy as np
def rigid_staff(hand='hand_r'):
    ob = max(obs, key=lambda o: len(o.data.vertices)); g = ob.vertex_groups.get(hand)
    if g is None: return
    V = np.array([v.co[:] for v in ob.data.vertices]); H = V[:, 2].max() - V[:, 2].min(); held = np.zeros(len(V), bool)
    for v in ob.data.vertices:
        for q in v.groups:
            if q.group == g.index and q.weight > 0.99: held[v.index] = True
    if held.sum() < 200: print('ghostrobe: nothing rigid in', hand); return
    c = V[held].mean(0); u = np.linalg.svd(V[held] - c, full_matrices=False)[2][0]; d = V - c; al = d @ u; dist = np.linalg.norm(d - np.outer(al, u), axis=1)
    par = np.arange(len(V))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in ob.data.edges:
        x, y = find(e.vertices[0]), find(e.vertices[1])
        if x != y: par[x] = y
    root = np.array([find(i) for i in range(len(V))]); far = np.zeros(len(V)); np.maximum.at(far, root, dist); lo, hi = al[held].min() - 1.0 * H, al[held].max() + 0.2 * H
    out = np.zeros(len(V)); np.maximum.at(out, root, ((al < lo) | (al > hi)).astype(float)); staff = (far[root] < 0.055 * H) & (out[root] == 0) & ~held
    for i in np.where(staff)[0]:
        for q in list(ob.data.vertices[i].groups): ob.vertex_groups[q.group].remove([int(i)])
        g.add([int(i)], 1.0, 'REPLACE')
    print('ghostrobe: staff - %d vertices held, %d more along its line made rigid on %s' % (int(held.sum()), int(staff.sum()), hand), flush=True)
rigid_staff()
PB = arm.pose.bones; RX = lambda deg: Quaternion((1, 0, 0), math.radians(deg))
def fcs(act):
    try: return act.layers[0].strips[0].channelbag(act.slots[0]).fcurves
    except Exception: return act.fcurves
def use(act):
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
def rework(act, plan):
    """plan(bone, phase 0..1, q) -> new basis quaternion, for the bones it names"""
    use(act); F = fcs(act); bones = [b for b in ('root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r') if b in PB]
    ref = next(f for f in F if 'pelvis' in f.data_path and 'rotation' in f.data_path); ts = sorted({round(k.co[0], 4) for k in ref.keyframe_points}); t0, t1 = ts[0], ts[-1]
    old = {}
    for t in ts:
        bpy.context.scene.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); bpy.context.view_layer.update(); old[t] = {b: PB[b].rotation_quaternion.copy() for b in bones}
    for f in [f for f in F if 'rotation' in f.data_path and any('"%s"' % b in f.data_path for b in bones)]: F.remove(f)
    for t in ts:
        ph = (t - t0) / max(t1 - t0, 1e-6)
        for b in bones: PB[b].rotation_mode = 'QUATERNION'; PB[b].rotation_quaternion = plan(b, ph, old[t][b]); PB[b].keyframe_insert('rotation_quaternion', frame=t)
    print('ghostrobe: %s reworked, %d keys' % (act.name, len(ts)), flush=True)
S = a.sign; K = a.trail; W = lambda ph, off: math.sin(2 * math.pi * ph + off)
def walk(b, ph, q):
    if b == 'root': return Quaternion()                                    # the board-like tilt of everything goes
    if b == 'pelvis': e = q.to_euler(); e.x = math.radians(4.0); return e.to_quaternion()
    if b.startswith('spine'): return q @ RX({'spine_01': 5.0, 'spine_02': 6.0, 'spine_03': 6.0}[b])
    side = 0.0 if b.endswith('_l') else 1.3
    if b.startswith('thigh'): return q @ RX(S * K * (7.0 + 3.0 * W(ph, side)))
    return q @ RX(S * K * (8.0 + 5.0 * W(ph, side - 1.0)))                   # the shin lags the thigh: the wave runs down to the hem
def idle(b, ph, q):
    side = 0.0 if b.endswith('_l') else 1.6
    if b.startswith('thigh'): return q @ RX(S * 1.5 * W(ph, side))
    if b.startswith('calf'): return q @ RX(S * (1.0 + 2.5 * W(ph, side - 1.0)))
    return q
for act in bpy.data.actions:
    if act.name == 'walk': rework(act, walk)
    elif act.name == 'idle': rework(act, idle)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                          export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
print('wrote', a.out, round(os.path.getsize(a.out) / 1e6, 1), 'MB')
