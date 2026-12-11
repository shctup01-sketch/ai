#!/usr/bin/env python3
"""Turn a shield whose front ended up facing the body (add_weapon.py's automatic front test guessed wrong) half a turn about its
vertical axis, keeping its back face where the old one was (just in front of the forearm), in place:
  python3 tools/autorig/flipshield.py sd_garg
then re-render its layers: python3 tools/autorig/wsheets.py --items sd_garg --no-body  and  python3 tools/autorig/mosheets.py knight_m knight_f --sets st"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from add_weapon import load


def main():
    import bpy
    from mathutils import Matrix
    sid = sys.argv[1]; path = os.path.join(HERE, 'weapons', sid + '.glb'); ob = load(path)
    V = np.array([v.co[:] for v in ob.data.vertices]); z = -V[:, 1]   # glTF z (out of the face) = -Blender y
    r = np.hypot(V[:, 0], V[:, 2]); rim = r > 0.6 * np.percentile(r, 99); back0 = np.percentile(z[rim], 3)
    ob.data.transform(Matrix.Rotation(np.pi, 4, 'Z')); ob.data.update()   # half a turn about glTF Y (= Blender Z)
    V = np.array([v.co[:] for v in ob.data.vertices]); z = -V[:, 1]; back1 = np.percentile(z[rim], 3)
    ob.data.transform(Matrix.Translation((0, -(back0 - back1), 0))); ob.data.update()
    print('[flipshield] %s: front turned round, back of the board kept at z %.3f (was %.3f after the turn)' % (sid, back0, back1))
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_animations=False, export_skins=False, export_image_format='JPEG')


if __name__ == '__main__':
    main()
