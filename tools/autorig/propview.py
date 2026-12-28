#!/usr/bin/env python3
"""Check normalised weapon items / monster props: side (Y up) and top (X down) vertex projections, +Z to the right,
   grip origin red, hand2 blue.   python3 tools/autorig/propview.py out.png [id ...]"""
import bpy, json, numpy as np, sys
from PIL import Image, ImageDraw
D = '/home/user/ai/tools/autorig/'; reg = json.load(open(D + 'props.json')); reg.update({k: v for k, v in json.load(open(D + 'weapons.json')).items() if isinstance(v, dict) and v.get('model')})
ids = sys.argv[2:]
tiles = []
for pid, it in reg.items():
    if pid.startswith("_") or (ids and pid not in ids): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D + it['model'][len('/repo/tools/autorig/'):])
    P = []; C = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        for v in o.data.vertices: w = o.matrix_world @ v.co; P.append((w.x, w.z, -w.y))   # -> glTF axes
    P = np.array(P); S = 160; im = Image.new('RGB', (2 * 330, 330), (40, 44, 50)); d = ImageDraw.Draw(im)
    sc = 280 / max(np.ptp(P[:, 2]), np.ptp(P[:, 0]), np.ptp(P[:, 1]), 0.3); cz = P[:, 2].mean()
    for k, (a, b) in enumerate(((2, 1), (2, 0))):   # side: Z right, Y up ; top: Z right, X down
        ox = 165 + k * 330
        for p in P: d.point((ox + (p[a] - cz) * sc, 165 - p[b] * sc if b == 1 else 165 + p[b] * sc), fill=(200, 200, 200))
        for q, col in (((0, 0, 0), (255, 60, 60)), (tuple(it.get('hand2', (9, 9, 9))), (60, 160, 255))):
            if q[0] == 9: continue
            x = ox + (q[2] - cz) * sc; y = 165 - q[1] * sc if b == 1 else 165 + q[0] * sc; d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=col, width=2)
        d.text((ox - 160, 4), f"{pid} {'side Y up' if k == 0 else 'top X down'}  +Z ->", fill='white')
    tiles.append(im)
o = Image.new('RGB', (660, 330 * len(tiles))); [o.paste(t, (0, i * 330)) for i, t in enumerate(tiles)]; o.save(sys.argv[1])
