#!/usr/bin/env python3
"""Thin and lengthen the shaft of a pole weapon already normalised by add_weapon.py (grip at the origin, head toward +Z), in place.
Generated models come with a chunky shaft and a head that takes half the length; scaled to a real spear length the haft reads as a log.

  python3 tools/autorig/slimshaft.py sp_garg --head 0.45 --radial 0.6 --head-scale 0.85

  --head        z (m) where the head starts; everything below is shaft (and butt)
  --radial      cross-section scale of the shaft about its own axis
  --head-scale  uniform scale of the head; the shaft is stretched from the butt so the overall length stays the same
"""
import argparse, json, os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('id'); ap.add_argument('--head', type=float, required=True); ap.add_argument('--radial', type=float, default=0.6); ap.add_argument('--head-scale', type=float, default=0.85)
a = ap.parse_args(); p = os.path.join(HERE, 'weapons', a.id + '.glb'); b = bytearray(open(p, 'rb').read())
jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bo = 20 + jl + 8; accs = []
for m in j['meshes']:
    for pr in m['primitives']:
        ac = j['accessors'][pr['attributes']['POSITION']]; bv = j['bufferViews'][ac['bufferView']]; assert bv.get('byteStride', 12) == 12
        accs.append((ac, bo + bv.get('byteOffset', 0) + ac.get('byteOffset', 0)))
V = [np.frombuffer(bytes(b[o:o + ac['count'] * 12]), dtype='<f4').reshape(-1, 3).astype(np.float64) for ac, o in accs]; A = np.concatenate(V)
z0, z1, zh = A[:, 2].min(), A[:, 2].max(), a.head
thin = A[(A[:, 2] > zh - 0.75 * (zh - z0)) & (A[:, 2] < zh - 0.1)]; cx, cy = np.median(thin[:, 0]), np.median(thin[:, 1])   # the shaft's axis
hs = a.head_scale; st = ((z1 - z0) - (z1 - zh) * hs) / (zh - z0); zn = z0 + (zh - z0) * st; bl = 0.12   # the shaft takes up what the head gives; the butt (and so the grip's place on the shaft) stays
for (ac, o), v in zip(accs, V):
    z = v[:, 2].copy(); k = np.clip((z - (zh - bl)) / bl, 0, 1); k = k * k * (3 - 2 * k); rs = np.where(z >= zh, hs, a.radial + (hs - a.radial) * k)
    v[:, 0] = (v[:, 0] - cx) * rs; v[:, 1] = (v[:, 1] - cy) * rs; v[:, 2] = np.where(z >= zh, zn + (z - zh) * hs, z0 + (z - z0) * st)   # the axis through the grip
    f = v.astype('<f4'); b[o:o + f.nbytes] = f.tobytes(); ac['min'] = [float(x) for x in f.min(0)]; ac['max'] = [float(x) for x in f.max(0)]
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); rest = bytes(b[20 + jl:])
out = bytearray(b[:12]) + struct.pack('<I', len(js)) + b'JSON' + js + rest; out[8:12] = struct.pack('<I', len(out)); open(p, 'wb').write(out)
print(a.id, 'shaft axis', round(cx, 3), round(cy, 3), 'shaft stretch', round(st, 3), 'head from', round(zn, 3), 'length', round(z1 - z0, 3))
