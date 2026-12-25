#!/usr/bin/env python3
"""Loose bits of an already rigged model: list them, and with --fix make each small one ride rigidly with the body next to it.
   python3 tools/autorig/islands.py in.glb [out.glb --fix] [--max 0.02] [--drop 0.004]
A generated model carries small separate pieces (a boot cuff, a hand lump, a floating speck). Skinned vertex by vertex they drift apart
from the body in motion. --fix: every piece smaller than --max of the model's vertices takes the bone weights of the nearest vertex of a
big piece (one weight set for the whole piece, so it neither stretches nor slides); a piece smaller than --drop that floats clear of
every big piece (farther than 2 % of the height) is removed."""
import argparse, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autorig as A
import bpy, bmesh
from mathutils import kdtree


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out', nargs='?'); ap.add_argument('--fix', action='store_true'); ap.add_argument('--max', type=float, default=0.02)
    ap.add_argument('--drop', type=float, default=0.004); ap.add_argument('--keep', default='hand_r', help='pieces wholly on this bone (a weapon in the fist) are left alone'); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
    for o in obs:
        me = o.data; N = len(me.vertices); P = np.array([v.co[:] for v in me.vertices]); H = np.ptp(P[:, 2]) if np.ptp(P[:, 2]) > np.ptp(P[:, 1]) else np.ptp(P[:, 1])
        Q = P.round(5); _, inv = np.unique(Q, axis=0, return_inverse=True)   # glTF splits vertices at seams: weld by position to find the real pieces
        par = np.arange(inv.max() + 1)
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for e in me.edges:
            x, y = find(inv[e.vertices[0]]), find(inv[e.vertices[1]])
            if x != y: par[x] = y
        lab = np.array([find(inv[i]) for i in range(N)]); ids, cnt = np.unique(lab, return_counts=True); big = ids[cnt >= a.max * N]; isbig = np.isin(lab, big)
        kd = kdtree.KDTree(int(isbig.sum())); bi = np.where(isbig)[0]
        for i in bi: kd.insert(P[i], int(i))
        kd.balance(); kg = o.vertex_groups.get(a.keep); nfix = ndrop = 0; dead = []
        A.log('%s: %d vertices, %d pieces, %d big (%s)' % (o.name, N, len(ids), len(big), ','.join(str(c) for c in sorted(cnt[cnt >= a.max * N], reverse=True)[:6])))
        for c, n in sorted(zip(ids, cnt), key=lambda t: -t[1]):
            if n >= a.max * N: continue
            ix = np.where(lab == c)[0]; ctr = P[ix].mean(0); gap = min(kd.find(P[i])[2] for i in ix[:: max(1, len(ix) // 40)]); co, near, _ = kd.find(ctr)
            if kg is not None and all(any(g.group == kg.index and g.weight > 0.99 for g in me.vertices[i].groups) for i in ix[:: max(1, len(ix) // 10)]): continue
            if n >= 30 or gap > 0.02 * H: A.log('  piece of %d at (%.2f %.2f %.2f), %.3f x height from the body%s' % (n, *ctr, gap / H, ' -> removed' if a.fix and n < a.drop * N and gap > 0.02 * H else ''))
            if not a.fix: continue
            if n < a.drop * N and gap > 0.02 * H: dead += list(ix); ndrop += 1; continue
            W = [(g.group, g.weight) for g in me.vertices[near].groups]
            for i in ix:
                for g in list(me.vertices[i].groups): o.vertex_groups[g.group].remove([int(i)])
                for g, w in W: o.vertex_groups[g].add([int(i)], w, 'REPLACE')
            nfix += 1
        if a.fix and dead:
            bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in dead], context='VERTS'); bm.to_mesh(me); bm.free()
        if a.fix: A.log('%s: %d small pieces made rigid, %d floating specks removed' % (o.name, nfix, ndrop))
    if not a.fix or not a.out: return
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)
    A.log('wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
