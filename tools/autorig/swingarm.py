#!/usr/bin/env python3
"""Weapon-arm swing rebuilt inside what a shoulder, elbow and wrist can do (keeps skeleton, skin and the rest of the body's motion).
The generated attack clips steer the weapon with the wrist alone: the hand folds 90-150 degrees back on the forearm while the arm stays
locked or folded on the shoulder. Here the weapon arm of atk and skill is keyed afresh in the chest's frame: guard -> wind up behind the
head -> over the top -> impact in front (at --hit of the clip, where the game deals the blow) -> follow through -> back to guard. The hand
is placed last, as it was sculpted round the grip: the forearm rolls until the shaft lies nearest the wanted line, and the wrist gives\nat most --wrist more. In every other clip a grip further than --wrist from the sculpted one is brought back inside it.
  python3 tools/autorig/swingarm.py in.glb out.glb [--side r] [--hit 0.33] [--wrist 35] [--clips atk,skill]"""
import sys, os, math, argparse
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--side', default='r'); ap.add_argument('--hit', type=float, default=0.33); ap.add_argument('--wrist', type=float, default=35)
ap.add_argument('--clips', default='atk,skill')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]); sd = a.side
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
for o in list(bpy.data.objects):
    if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
PB = arm.pose.bones; B = arm.data.bones; UP, LO, HA, CH = PB['upperarm_' + sd], PB['lowerarm_' + sd], PB['hand_' + sd], PB['spine_03']; MIDN = 'middle_01_' + sd if 'middle_01_' + sd in B else B[HA.name].children[0].name
upd = lambda: bpy.context.view_layer.update()
def fcs(act):
    try: return act.layers[0].strips[0].channelbag(act.slots[0]).fcurves
    except Exception: return act.fcurves
def use(act):
    arm.animation_data.action = act
    try: arm.animation_data.action_slot = act.slots[0]
    except Exception: pass
def aim(pb, child, d_new):
    """turn a pose bone about its head so the line to its child joint points along d_new"""
    M = pb.matrix.copy(); h = M.to_translation(); q = (child.matrix.to_translation() - h).rotation_difference(d_new)
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ M; upd()
# the grip as sculpted is the neutral wrist (the rig's finger joints lie along the weapon, so they say nothing about the hand): REST is the
# hand in the forearm's frame at bind. AL = the shaft in the hand's frame, pointing at the weapon's head; BN = the blade's flat normal.
REST = (B[LO.name].matrix_local.inverted() @ B[HA.name].matrix_local).to_3x3(); RH = B[HA.name].matrix_local.to_3x3()
ob = max(obs, key=lambda o: len(o.data.vertices)); g = ob.vertex_groups[HA.name]; T = arm.matrix_world.inverted() @ ob.matrix_world
P = np.array([T @ v.co for v in ob.data.vertices if any(q.group == g.index and q.weight > 0.999 for q in v.groups)])
if len(P) < 200: sys.exit('swingarm: nothing rigid in the fist')
w_, V_ = np.linalg.eigh(np.cov((P - P.mean(0)).T)); ax = Vector(V_[:, 2]).normalized(); pr = (P - np.array(B[HA.name].head_local)) @ np.array(ax)
# which end is the head: the thicker one (a long hammer is gripped nearer its head than its pommel, so "the far end" is wrong)
rad = np.linalg.norm((P - np.array(B[HA.name].head_local)) - np.outer(pr, np.array(ax)), axis=1); lo_, hi_ = np.percentile(pr, 15), np.percentile(pr, 85)
if rad[pr <= lo_].mean() > rad[pr >= hi_].mean(): ax = -ax; pr = -pr
AL = (RH.inverted() @ ax).normalized(); BN = (RH.inverted() @ Vector(V_[:, 0])).normalized(); FLAT = max(0.0, 1.0 - math.sqrt(max(w_[0], 0) / max(w_[1], 1e-12)))
f0 = (B[HA.name].head_local - B[LO.name].head_local).normalized(); GRIP = f0.angle(ax)
print('swingarm: shaft %.2f m, held %d deg off the forearm line, blade flatness %.2f' % (float(np.abs(pr).max()), math.degrees(f0.angle(ax)), FLAT), flush=True)
RC = B['spine_03'].matrix_local.to_3x3(); OUT0 = B[HA.name].head_local - B['spine_03'].head_local; OUT0.z = 0; OUT0.normalize(); FWD0 = Vector((0, -1, 0))
# keys: phase, upper arm, forearm, shaft - each as (forward, up, out) in the chest's frame. Impact sits at --hit.
h = a.hit
KEYS = [(0.00,      (0.10, -0.85, 0.30), (0.75, -0.10, -0.20), (0.60, 0.75, 0.00)),
        (h * 0.52,  (-0.35, 0.40, 0.60), (-0.45, 0.80, -0.05), (-0.80, 0.45, 0.05)),
        (h * 0.80,  (0.35, 0.55, 0.45),  (0.45, 0.80, -0.10),  (0.20, 0.95, 0.00)),
        (h,         (0.75, -0.25, 0.20), (0.85, -0.45, -0.10), (0.85, -0.45, 0.00)),
        (h + 0.13,  (0.50, -0.75, 0.15), (0.55, -0.75, -0.30), (0.35, -0.85, -0.35)),
        (h + 0.30,  (0.30, -0.85, 0.25), (0.70, -0.50, -0.25), (0.70, -0.30, -0.10)),
        (0.88,      (0.10, -0.85, 0.30), (0.75, -0.10, -0.20), (0.60, 0.75, 0.00)),
        (1.00,      (0.10, -0.85, 0.30), (0.75, -0.10, -0.20), (0.60, 0.75, 0.00))]
def sample(ph, col):
    """Catmull-Rom through the keys, so the arm does not stop at each one"""
    i = max(k for k in range(len(KEYS) - 1) if KEYS[k][0] <= ph + 1e-9); p = [Vector(KEYS[min(max(j, 0), len(KEYS) - 1)][col]).normalized() for j in (i - 1, i, i + 1, i + 2)]
    t = (ph - KEYS[i][0]) / max(KEYS[i + 1][0] - KEYS[i][0], 1e-6); t = min(1, max(0, t)); t2, t3 = t * t, t * t * t
    return (0.5 * ((2 * p[1]) + (-p[0] + p[2]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t2 + (-p[0] + 3 * p[1] - 3 * p[2] + p[3]) * t3)).normalized()
lim = math.radians(a.wrist)
for nm in a.clips.split(','):
    act = bpy.data.actions.get(nm)
    if act is None: continue
    use(act); F = fcs(act); ref = next(f for f in F if '"pelvis"' in f.data_path and 'rotation' in f.data_path); ts = sorted({round(k.co[0], 4) for k in ref.keyframe_points}); t0, t1 = ts[0], ts[-1]
    bones = [UP, LO, HA]; new = {}; prev = None; wmax = 0.0; emax = 0.0; rho = None
    for t in ts:
        bpy.context.scene.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); upd(); ph = (t - t0) / max(t1 - t0, 1e-6)
        R = CH.matrix.to_3x3() @ RC.inverted(); fwd = (R @ FWD0); fwd.z *= 0.35; fwd.normalize(); out = (R @ OUT0); out.z = 0; out = (out - fwd * out.dot(fwd)).normalized(); up = Vector((0, 0, 1))
        W = lambda c: (fwd * c[0] + up * c[1] + out * c[2]).normalized()
        u, f, w = W(sample(ph, 1)), W(sample(ph, 2)), W(sample(ph, 3))
        # the grip is sculpted at GRIP degrees between forearm and shaft: the forearm goes to the nearest line that lets the shaft reach w
        ang = f.angle(w); tgt = min(max(ang, GRIP - lim), GRIP + lim)
        if abs(tgt - ang) > 1e-4:
            k = min(1.0, ang / 0.7); n = w.cross(f * k + (up * 0.85 + fwd * 0.5) * (1 - k)); f = (Quaternion(n.normalized(), tgt) @ w).normalized()   # a forearm lying along the shaft opens up and forward, not into the chest
            e = u.angle(f)
            if e > math.radians(125): u = (Quaternion(u.cross(f).normalized(), e - math.radians(125)) @ u).normalized()   # the elbow does not fold flat
        aim(UP, LO, u); aim(LO, HA, f)
        # forearm roll: the sculpted grip turned round the forearm until the shaft lies nearest the wanted line (and a blade cuts along the swing)
        best = None; M0 = LO.matrix.to_3x3().normalized()
        for i in range(72):
            q = Quaternion(f, math.radians(i * 5)).to_matrix(); Rh = q @ M0 @ REST; e = (Rh @ AL).angle(w); bn = Rh @ BN; e2 = math.asin(min(1.0, abs(bn.dot(fwd)) * 0.7 + abs(bn.dot(up)) * 0.7))
            c = e * e + 0.6 * FLAT * e2 * e2
            if rho is not None: d = (math.radians(i * 5) - rho + math.pi) % (2 * math.pi) - math.pi; c += 0.5 * d * d
            if best is None or c < best[0]: best = (c, math.radians(i * 5))
        rho = best[1]; hd = LO.matrix.to_translation(); LO.matrix = Matrix.Translation(hd) @ Quaternion(f, rho).to_matrix().to_4x4() @ Matrix.Translation(-hd) @ LO.matrix; upd()
        Rh = LO.matrix.to_3x3().normalized() @ REST; w0 = (Rh @ AL).normalized(); dq = w0.rotation_difference(w); dev = min(dq.angle, lim) if dq.angle > 1e-5 else 0.0
        Rw = (Quaternion(dq.axis, dev).to_matrix() @ Rh) if dev else Rh
        HA.matrix = Matrix.Translation(HA.matrix.to_translation()) @ Rw.to_4x4(); upd()
        wmax = max(wmax, dev); emax = max(emax, u.angle(f))
        cur = {b.name: b.matrix_basis.to_quaternion() for b in bones}
        if prev:
            for k in cur:
                if cur[k].dot(prev[k]) < 0: cur[k].negate()
        new[t] = cur; prev = cur
    for fc in [fc for fc in F if 'rotation' in fc.data_path and any('"%s"' % b.name in fc.data_path for b in bones)]: F.remove(fc)
    for t in ts:
        for b in bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = new[t][b.name]; b.keyframe_insert('rotation_quaternion', frame=t)
    print('swingarm: %s rebuilt, %d keys, wrist at most %d deg, elbow at most %d deg' % (nm, len(ts), math.degrees(wmax), math.degrees(emax)), flush=True)
RQ = REST.to_quaternion()
for act in [x for x in bpy.data.actions if x.name not in a.clips.split(',')]:
    use(act); F = fcs(act); ref = next((f for f in F if '"pelvis"' in f.data_path and 'rotation' in f.data_path), None)
    if ref is None: continue
    ts = sorted({round(k.co[0], 4) for k in ref.keyframe_points}); new = {}; prev = None; worst = 0.0
    for t in ts:
        bpy.context.scene.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); upd()
        d = RQ.inverted() @ (LO.matrix.inverted() @ HA.matrix).to_quaternion(); worst = max(worst, d.angle if d.angle <= math.pi else 2 * math.pi - d.angle)
        ang = d.angle if d.angle <= math.pi else d.angle - 2 * math.pi
        if abs(ang) > lim:
            Rw = LO.matrix.to_3x3().normalized() @ (RQ @ Quaternion(d.axis, math.copysign(lim, ang))).to_matrix(); HA.matrix = Matrix.Translation(HA.matrix.to_translation()) @ Rw.to_4x4(); upd()
        cur = HA.matrix_basis.to_quaternion()
        if prev is not None and cur.dot(prev) < 0: cur.negate()
        new[t] = cur; prev = cur
    if worst <= lim: continue
    for fc in [fc for fc in F if 'rotation' in fc.data_path and '"%s"' % HA.name in fc.data_path]: F.remove(fc)
    for t in ts: HA.rotation_mode = 'QUATERNION'; HA.rotation_quaternion = new[t]; HA.keyframe_insert('rotation_quaternion', frame=t)
    print('swingarm: %s grip was %d deg off the sculpted one, brought inside %d' % (act.name, math.degrees(worst), a.wrist), flush=True)
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                          export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
print('wrote', a.out, round(os.path.getsize(a.out) / 1e6, 1), 'MB')
