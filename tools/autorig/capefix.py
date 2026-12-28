#!/usr/bin/env python3
"""Long capes / tabards that flare and stretch with the stride: below the hips the cloth was skinned to the thighs and calves, so it
spread sideways whenever a leg swung out and tore open between the leg-weighted and body-weighted parts.
   python3 tools/autorig/capefix.py <id> [--keep 0.25] [--purple | --back z0,z1] [--arms z0,z1] [--dry]
--arms z0,z1: also the cloth behind the back between the hips and the neck (the middle strip, and wider out only what is purple cloth, not the shoulder plates): what it had on the arm bones (clavicle, upper/lower arm,
hand, sleeve chain) goes to spine_03 (fading in from z0 to z1, same sign rule as --back), so swinging the sword arm no longer drags a flap of
the cape out sideways.
--back z0,z1: cloth is what hangs behind the legs: a vertex below the pelvis whose z (bind pose, m) is past z0 starts handing over, past z1 fully
(sign of z0/z1 = the model's back side; the death knight's cape trails toward +z).
--purple: cloth is told by colour instead (the base-colour texture under the vertex's UV is purple), for a cape over spiked leg armour
that reaches farther from the leg than the cloth does.
Edits the skin weights inside tools/autorig/models/<id>.glb in place (JOINTS_0 / WEIGHTS_0 only): a vertex below the pelvis that is farther
from both leg centre lines than a leg is thick is cloth; (1 - keep) of what it had on thigh/calf/foot/ball goes to the pelvis (so the cloth
hangs from the hips and only sways a little with the legs). The hand-over fades in over a band of distance, so cloth next to a leg keeps
following it and nothing tears where the two meet."""
import sys, os, io, json, struct, collections, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); cid = sys.argv[1]; dry = '--dry' in sys.argv
keep = float(sys.argv[sys.argv.index('--keep') + 1]) if '--keep' in sys.argv else 0.25
path = os.path.join(HERE, 'models', cid + '.glb')
raw = open(path, 'rb').read(); assert raw[:4] == b'glTF'; jl = struct.unpack('<I', raw[12:16])[0]; G = json.loads(raw[20:20 + jl]); b0 = 20 + jl + 8; BIN = bytearray(raw[b0:])
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = G['accessors'][i]; bv = G['bufferViews'][a['bufferView']]; dt = np.dtype('<' + CT[a['componentType']]); n = NC[a['type']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    assert not bv.get('byteStride') or bv['byteStride'] == dt.itemsize * n; return np.frombuffer(BIN, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n), off, dt
def trs(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    M = np.eye(4); x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(n.get('scale', [1, 1, 1])); M[:3, 3] = n.get('translation', [0, 0, 0]); return M
par = {}
for i, n in enumerate(G['nodes']):
    for c in n.get('children', []): par[c] = i
def world(i): M = trs(G['nodes'][i]); return world(par[i]) @ M if i in par else M
def seg(p, a, b): ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1); return np.linalg.norm(p - a - ab * t)
tot = 0
for ni, node in enumerate(G['nodes']):
    if 'mesh' not in node or 'skin' not in node: continue
    skin = G['skins'][node['skin']]; jn = [G['nodes'][j].get('name', '') for j in skin['joints']]; jp = {G['nodes'][j].get('name', ''): world(j)[:3, 3] for j in skin['joints']}; ix = {n: i for i, n in enumerate(jn)}
    if 'thigh_l' not in jp or 'pelvis' not in jp: continue
    H = max(p[1] for p in jp.values()) * 1.08; py = jp['pelvis'][1]
    SEGS = [(jp['thigh_' + s], jp['calf_' + s]) for s in 'lr'] + [(jp['calf_' + s], jp['foot_' + s]) for s in 'lr']
    leg = np.array([n.startswith(('thigh_', 'calf_', 'foot_', 'ball_')) for n in jn]); PV = ix['pelvis']
    for prim in G['meshes'][node['mesh']]['primitives']:
        at = prim['attributes']; P, _, _ = acc(at['POSITION']); J, joff, jdt = acc(at['JOINTS_0']); W, woff, wdt = acc(at['WEIGHTS_0'])
        Wf = W.astype(float) / (1 if W.dtype.kind == 'f' else np.iinfo(W.dtype).max); Pw = P.astype(float); Jn = J.copy(); Wn = Wf.copy(); ch = 0
        purple = None
        if '--purple' in sys.argv or '--arms' in sys.argv:
            mt = G['materials'][prim.get('material', 0)]; img = G['images'][G['textures'][mt['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]; bv = G['bufferViews'][img['bufferView']]
            tex = np.asarray(Image.open(io.BytesIO(bytes(BIN[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB').resize((256, 256), Image.BOX)).astype(int)
            UV, _, _ = acc(at['TEXCOORD_0']); u = np.clip((UV[:, 0] % 1) * 256, 0, 255).astype(int); vv = np.clip((UV[:, 1] % 1) * 256, 0, 255).astype(int); c = tex[vv, u]
            purple = (c[:, 2] - c[:, 1] > 18) & (c[:, 0] - c[:, 1] > 6)
            print('purple vertices: %d of %d' % (purple.sum(), len(purple)))
        r0, r1 = 0.055 * H, 0.1 * H   # leg thickness: inside r0 the vertex is leg, beyond r1 it is all cloth
        for v in np.nonzero(Pw[:, 1] < py)[0]:
            p = Pw[v]
            if '--back' in sys.argv:
                z0, z1 = [float(t) for t in sys.argv[sys.argv.index('--back') + 1].split(',')]; f = float(np.clip((p[2] - z0) / (z1 - z0), 0, 1))
            elif purple is not None and '--purple' in sys.argv:
                if not purple[v]: continue
                f = 1.0
            else: d = min(seg(p, a, b) for a, b in SEGS); f = np.clip((d - r0) / (r1 - r0), 0, 1)
            # a little less hand-over near the waist, where the cloth sits on the hips anyway
            f *= np.clip((py - p[1]) / (0.08 * H), 0, 1)
            if f <= 0: continue
            w = collections.defaultdict(float); mv = 0.0
            for s in range(4):
                if Wf[v, s] <= 0: continue
                if leg[J[v, s]]: give = Wf[v, s] * f * (1 - keep); mv += give; w[int(J[v, s])] += Wf[v, s] - give
                else: w[int(J[v, s])] += Wf[v, s]
            if mv < 1e-3: continue
            w[PV] += mv; top = sorted(w.items(), key=lambda t: -t[1])[:4]; tt = sum(x for _, x in top) or 1
            for s in range(4): Jn[v, s], Wn[v, s] = (top[s][0], top[s][1] / tt) if s < len(top) else (top[0][0], 0.0)
            ch += 1
        if '--arms' in sys.argv and 'spine_03' in ix:
            a0, a1 = [float(t) for t in sys.argv[sys.argv.index('--arms') + 1].split(',')]; S3 = ix['spine_03']
            arm = np.array([n.startswith(('clavicle_', 'upperarm_', 'lowerarm_', 'hand_', 'sway_sleeve', 'index_', 'middle_', 'thumb_', 'ring_', 'pinky_')) for n in jn])
            sy = max(jp['upperarm_l'][1], jp['upperarm_r'][1]); na = 0
            hy = jp['Head'][1] if 'Head' in jp else sy * 1.1   # above the arm pits only the strip between the shoulder plates (where the cape hangs from)
            for v in np.nonzero((Pw[:, 1] >= py) & (Pw[:, 1] < hy) & ((np.abs(Pw[:, 0]) < 0.12 * H) | purple))[0]:
                f = float(np.clip((Pw[v, 2] - a0) / (a1 - a0), 0, 1))
                if purple[v]: f = max(f, float(np.clip((Pw[v, 2] - a0 + 2 * (a1 - a0) * 0.4) / ((a1 - a0) * 0.8), 0, 1)))   # cape cloth wraps round the sides: hand it over from 0.8 band ahead of z0
                if f <= 0: continue
                w = collections.defaultdict(float); mv = 0.0
                for s in range(4):
                    if Wf[v, s] <= 0: continue
                    if arm[J[v, s]]: give = Wf[v, s] * f; mv += give; w[int(J[v, s])] += Wf[v, s] - give
                    else: w[int(J[v, s])] += Wf[v, s]
                if mv < 1e-3: continue
                w[S3] += mv; top = sorted(w.items(), key=lambda t: -t[1])[:4]; tt = sum(x for _, x in top) or 1
                for s in range(4): Jn[v, s], Wn[v, s] = (top[s][0], top[s][1] / tt) if s < len(top) else (top[0][0], 0.0)
                na += 1
            print('%s: %d back-cloth vertices taken off the arms' % (node.get('name'), na)); ch += na
        print('%s: %d of %d vertices below the pelvis moved toward the pelvis (keep %.2f), height %.2f' % (node.get('name'), ch, int((Pw[:, 1] < py).sum()), keep, H)); tot += ch
        if not dry and ch:
            BIN[joff:joff + Jn.nbytes] = Jn.astype(jdt).tobytes(); Wo = Wn if W.dtype.kind == 'f' else np.round(Wn * np.iinfo(W.dtype).max); BIN[woff:woff + W.nbytes] = Wo.astype(wdt).tobytes()
if not dry and tot:
    open(path, 'wb').write(raw[:b0] + bytes(BIN)); print('wrote', path)
