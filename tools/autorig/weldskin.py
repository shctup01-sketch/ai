#!/usr/bin/env python3
"""Sew a text-to-3D skin back into one surface before any weight work.
   python3 tools/autorig/weldskin.py in.glb out.glb [--eps 0.0025]
These bodies arrive as thousands of loose patches whose borders sit a hair apart (not on the same point), so a weight pass sees each patch
on its own and the patches part as flakes and holes once the bones move. Border vertices closer than eps x height are merged (UVs live on
the face corners and survive), the merged vertex takes the mean weight of its parts. Skeleton and clips are untouched."""
import argparse, os, sys
import numpy as np
import bpy, bmesh


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('--eps', type=float, default=0.0025); a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a.src)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    ob = max(obs, key=lambda o: len(o.data.vertices))
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in obs: bpy.data.objects.remove(o, do_unlink=True)
    me = ob.data; co = np.array([v.co for v in me.vertices]); H = float((co.max(0) - co.min(0)).max()); ng = len(ob.vertex_groups)
    W = np.zeros((len(me.vertices), ng), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); idl = bm.verts.layers.int.new('wid')
    for v in bm.verts: v[idl] = v.index
    bv = [v for v in bm.verts if any(len(e.link_faces) == 1 for e in v.link_edges)]
    # only borders that face the same way are sewn: fur on the arm lying against fur on the chest faces the other way, and sewing those two
    # makes a web that tears as soon as the arm lifts
    from mathutils import kdtree
    bm.normal_update(); kd = kdtree.KDTree(len(bv))
    for i, v in enumerate(bv): kd.insert(v.co, i)
    kd.balance(); par = list(range(len(bv)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, v in enumerate(bv):
        for _, j, _ in kd.find_range(v.co, a.eps * H):
            if j > i and v.normal.dot(bv[j].normal) > 0.25:
                ri, rj = find(i), find(j)
                if ri != rj: par[rj] = ri
    tm = {v: bv[find(i)] for i, v in enumerate(bv) if find(i) != i}
    # mean weight of every merged cluster goes to the vertex that stays
    grp = {}
    for s, t in tm.items(): grp.setdefault(t[idl], [t[idl]]).append(s[idl])
    for t, ids in grp.items(): W[t] = W[ids].mean(0)
    n0 = len(bm.verts); b0 = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    bmesh.ops.weld_verts(bm, targetmap=tm)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-7)
    bm.verts.ensure_lookup_table(); ids = [v[idl] for v in bm.verts]; b1 = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.update()
    W = W[ids]; idx = np.argpartition(-W, 3, axis=1)[:, :4]
    for g in ob.vertex_groups: g.remove(range(len(me.vertices)))
    for i in range(len(me.vertices)):
        w = W[i, idx[i]]; s = float(w.sum())
        for j, x in zip(idx[i], w):
            if x > 1e-4: ob.vertex_groups[int(j)].add([i], float(x / s), 'REPLACE')
    print('weld: %d -> %d vertices, open border edges %d -> %d (eps %.4f m)' % (n0, len(me.vertices), b0, b1, a.eps * H))
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = arm; os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=False,
                              export_reset_pose_bones=True, export_force_sampling=True, export_optimize_animation_size=False, export_frame_range=False, export_morph=False, export_apply=False)


if __name__ == '__main__':
    main()
