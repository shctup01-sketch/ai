#!/usr/bin/env python3
"""Let a dead animal's tail fall to the ground in an already rigged model (the death clip only; skeleton, mesh and other clips stay).
   python3 tools/autorig/limptail.py in.glb out.glb [--clip death] [--from 0.2] [--to 0.7] [--r 0.05] [--match tail]
From --from to --to of the clip each tail bone turns, root first, until it lies along the ground (its far end --r x body height above it),
keeping the way it points on the ground. A tail that stayed in its standing curl on a body lying on its side read as a stiff rod."""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy
from mathutils import Matrix, Vector


def seg_d(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t


def retail(arm, obs):
    """--retail: a bushy tail the rig left riding on the rump (its tail bones carry next to nothing) is handed to the tail bones:
    whatever of the rump's skin lies nearer the tail chain than the hip and spine bones, shared along the chain."""
    B = arm.data.bones; MW = np.array(arm.matrix_world); wp = lambda v: (MW @ np.array([*v, 1.0]))[:3]
    tb = [b for b in ('tail_01', 'tail_02', 'tail_03') if b in B]; body = [b for b in ('pelvis', 'spine_01', 'spine_02') if b in B]
    for o in obs:
        me = o.data; N = len(me.vertices); co = np.empty(N * 3); me.vertices.foreach_get('co', co); OW = np.array(o.matrix_world); P = (np.c_[co.reshape(-1, 3), np.ones(N)] @ OW.T)[:, :3]
        gi = {g.name: g.index for g in o.vertex_groups}; W = np.zeros((N, len(o.vertex_groups)))
        for v in me.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        dom = W.argmax(1); isbody = np.isin(dom, [gi[b] for b in body + tb if b in gi])
        dl = np.min([seg_d(P, wp(B[b].head_local), wp(B[b].tail_local))[0] for b in body], axis=0)
        D = [seg_d(P, wp(B[b].head_local), wp(B[b].tail_local)) for b in tb]; dt = np.min([d for d, t in D], axis=0); near = np.argmin([d for d, t in D], axis=0)
        s = dl / (dt + 1e-6); x = np.clip((s - 0.9) / 0.5, 0, 1); tn = x * x * (3 - 2 * x) * isbody
        k = np.where(tn > 0)[0]; T = np.zeros((N, len(tb)))
        for i in range(len(tb)):
            m = near == i; t = D[i][1]; T[m, i] = 1
            if i + 1 < len(tb): e = np.clip((t - 0.75) / 0.5, 0, 0.5) * m; T[:, i] -= e; T[:, i + 1] += e
            if i > 0: e = np.clip((0.25 - t) / 0.5, 0, 0.5) * m; T[:, i] -= e; T[:, i - 1] += e
        for b in tb:
            if b not in gi: gi[b] = o.vertex_groups.new(name=b).index
        for v in k:
            for g in list(me.vertices[v].groups): o.vertex_groups[g.group].add([int(v)], g.weight * (1 - tn[v]), 'REPLACE')
            for i, b in enumerate(tb):
                if T[v, i] > 0: o.vertex_groups[b].add([int(v)], float(tn[v] * T[v, i]), 'ADD')
        A.log('retail: %d of %d vertices handed to the tail bones (%d wholly)' % (len(k), N, int((tn > 0.99).sum())))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--clip', default='death'); ap.add_argument('--from', dest='f0', type=float, default=0.2)
    ap.add_argument('--to', dest='f1', type=float, default=0.7); ap.add_argument('--r', type=float, default=0.05); ap.add_argument('--match', default='tail'); ap.add_argument('--retail', action='store_true'); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
    if a.retail: retail(arm, obs)
    act = bpy.data.actions.get(a.clip)
    if act is None: A.log('no clip ' + a.clip); sys.exit(1)
    if arm.animation_data is None: arm.animation_data_create()
    for t in list(arm.animation_data.nla_tracks):
        for s in t.strips: s.mute = True
        t.mute = True
    arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
    sc = bpy.context.scene; vl = bpy.context.view_layer; sc.frame_set(0); vl.update()
    zs = [(o.matrix_world @ v.co).z for o in obs for v in list(o.data.vertices)[::7]]; H = max(zs) - min(zs); z0 = min(zs)
    def depth(b):
        n = 0
        while b.parent: b = b.parent; n += 1
        return n
    tb = sorted([b for b in arm.pose.bones if a.match in b.name.lower()], key=depth)
    if not tb: A.log('no bone matching ' + a.match); sys.exit(1)
    for b in tb: b.rotation_mode = 'QUATERNION'
    fa, fb = act.frame_range; MW = arm.matrix_world; MI = MW.inverted(); n = 0
    def kids(b): return [b] + [c for k in b.children for c in kids(k)]
    own = {}   # per tail bone: the vertices (object, indices) that ride on it or on a bone further down the tail
    for b in tb:
        names = {k.name for k in kids(b)}; L = []
        for o in obs:
            gi = {g.index for g in o.vertex_groups if g.name in names}
            L.append((o, np.array([v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.5], dtype=int)))
        own[b.name] = L
    TH = np.radians(np.arange(-150, 151, 6)); PH = np.radians(np.arange(-180, 180, 20)); cap = a.r * H
    END = {}; F = [int(round(fb))] + list(range(int(round(fa)), int(round(fb)) + 1))   # the lying pose is worked out once, on the last frame; the frames before turn towards it
    for fi, f in enumerate(F):
        u = (f - fa) / max(fb - fa, 1e-9); w = float(np.clip((u - a.f0) / max(a.f1 - a.f0, 1e-9), 0, 1)); w = w * w * (3 - 2 * w)
        if w <= 0: continue
        if fi:
            sc.frame_set(f); vl.update()
            for b in tb:
                if b.name in END: b.rotation_quaternion = b.rotation_quaternion.slerp(END[b.name], w); b.keyframe_insert('rotation_quaternion', frame=f); n += 1
            continue
        sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get(); P = {}
        for o in obs:
            e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); e.to_mesh_clear()
            P[o.name] = (np.c_[co.reshape(-1, 3), np.ones(len(co) // 3)] @ np.array(o.matrix_world).T)[:, :3]
        top = lambda: max([np.percentile(P[o.name][ix][:, 2], 97) - z0 for b in tb for o, ix in own[b.name] if len(ix)] or [0]); t0 = top()
        for b in tb:
            M = MW @ b.matrix; h = M.translation.copy(); d = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); hn = np.array(h)
            pts = np.concatenate([P[o.name][ix] for o, ix in own[b.name]]) if own[b.name] else np.empty((0, 3))
            if len(pts) < 8: continue
            c = Vector(pts.mean(0)) - h; dh = Vector((c.x, c.y, 0))   # where this stretch of tail lies, seen from above
            if dh.length < 1e-4: dh = Vector((d.x, d.y, 0.0001))
            dh.normalize(); ax = Vector((0, 0, 1)).cross(dh).normalized(); best = None; rel = pts - hn
            for ph in PH:
                R2 = np.array(Matrix.Rotation(ph, 3, d))
                for th in TH:
                    R = np.array(Matrix.Rotation(th, 3, ax)) @ R2; z = (rel @ R.T)[:, 2] + hn[2] - z0
                    cost = max(np.percentile(z, 97) - cap, 0) ** 2 + 0.3 * np.mean(np.clip(z - cap, 0, None) ** 2) + 25 * np.mean(np.clip(-z, 0, None) ** 2) + 5e-5 * H * H * (th * th + ph * ph)
                    if best is None or cost < best[0]: best = (cost, R)
            q = Matrix(best[1].tolist()).to_quaternion(); from mathutils import Quaternion
            Rq = q.to_matrix(); R = Matrix.Translation(h) @ Rq.to_4x4() @ Matrix.Translation(-h)
            b.matrix = MI @ (R @ M); vl.update(); END[b.name] = b.rotation_quaternion.copy(); Rn = np.array(Rq)
            for o, ix in own[b.name]: P[o.name][ix] = (P[o.name][ix] - hn) @ Rn.T + hn
        A.log('last frame: the tail reached %.3f above the ground, now %.3f (body height %.3f)' % (t0, top(), H))
    A.log('%s: %d tail keys over %d bones (%s), body height %.3f' % (a.clip, n, len(tb), ','.join(b.name for b in tb), H))
    arm.animation_data.action = None
    for t in arm.animation_data.nla_tracks:
        t.mute = False
        for s in t.strips: s.mute = False
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    vl.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
    A.log('wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
