#!/usr/bin/env python3
"""Rubbery thighs and knees: heat weighting left a third of every thigh vertex on the pelvis and the knee mostly on the thigh (with
pelvis and skirt-chain shares), so when a leg swung forward the front of the thigh stayed behind and the knee plate bent like soft cloth
instead of riding the shin (knight_f: thigh 60% thigh / 36% pelvis, knee 53% thigh / 24% pelvis / 13% calf / 9% skirt).
   python3 tools/autorig/legfix.py <id> [--dry]
Edits the skin weights inside tools/autorig/models/<id>.glb in place (only the JOINTS_0 / WEIGHTS_0 buffers change, like hemfix.py).
The leg itself (every vertex within armour thickness of a leg's centre line, from the hip joint down to just above the ankle) is
re-skinned to its own leg: thigh above the knee, calf below, a short smooth hand-over across the knee joint, pelvis only at the very top
of the thigh (the hip joint). Cloth over the leg (vertices already mostly on skirt sway bones) and the boots below the ankle keep theirs."""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); cid = sys.argv[1]; dry = '--dry' in sys.argv; path = os.path.join(HERE, 'models', cid + '.glb')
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
def segd(P, a, b): ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
sstep = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))
tot = 0
for ni, node in enumerate(G['nodes']):
    if 'mesh' not in node or 'skin' not in node: continue
    skin = G['skins'][node['skin']]; jn = [G['nodes'][j].get('name', '') for j in skin['joints']]; jp = {G['nodes'][j].get('name', ''): world(j)[:3, 3] for j in skin['joints']}; ix = {n: i for i, n in enumerate(jn)}
    if not all(k in ix for k in ('pelvis', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r')): continue
    H = max(p[1] for p in jp.values()) * 1.08; cloth = np.array([n.startswith('sway_') for n in jn])
    for prim in G['meshes'][node['mesh']]['primitives']:
        at = prim['attributes']; P, _, _ = acc(at['POSITION']); J, joff, jdt = acc(at['JOINTS_0']); W, woff, wdt = acc(at['WEIGHTS_0'])
        Wf = W.astype(float) / (1 if W.dtype.kind == 'f' else np.iinfo(W.dtype).max); P = P.astype(float); y = P[:, 1]
        D = [np.minimum(segd(P, jp['thigh_' + s], jp['calf_' + s]), segd(P, jp['calf_' + s], jp['foot_' + s])) for s in 'lr']; left = D[0] <= D[1]; dl = np.minimum(D[0], D[1])
        csh = np.array([Wf[v, cloth[J[v]]].sum() for v in range(len(P))])
        Jn = J.astype(int).copy(); Wn = Wf.copy(); n_ = 0
        for sd, sel in (('l', left), ('r', ~left)):
            hy, ky, ay = jp['thigh_' + sd][1], jp['calf_' + sd][1], jp['foot_' + sd][1]
            ml = np.clip((0.06 * H - dl) / (0.012 * H), 0, 1)                           # within armour thickness of the leg line
            ml *= np.clip((hy + 0.01 * H - y) / (0.02 * H), 0, 1)                     # not above the hip joint
            ml *= np.clip((y - (ay + 0.03 * H)) / (0.03 * H), 0, 1)                   # the ankle and boot keep their own
            ml *= np.clip((0.3 - csh) / 0.15, 0, 1)                                  # cloth hanging over the leg keeps its chains
            ml *= sel
            u = sstep((y - (ky - 0.03 * H)) / (0.06 * H)); pel = sstep((y - (hy - 0.07 * H)) / (0.09 * H)) * 0.5
            WL = {ix['thigh_' + sd]: u * (1 - pel), ix['calf_' + sd]: 1 - u, ix['pelvis']: u * pel}
            for v in np.nonzero(ml > 0)[0]:
                w = {}
                for s_ in range(4):
                    if Wf[v, s_] > 0: w[int(J[v, s_])] = w.get(int(J[v, s_]), 0) + Wf[v, s_] * (1 - ml[v])
                for j, a in WL.items(): w[j] = w.get(j, 0) + a[v] * ml[v]
                top = sorted(w.items(), key=lambda t: -t[1])[:4]; ts = sum(x for _, x in top) or 1
                for s_ in range(4): Jn[v, s_], Wn[v, s_] = (top[s_][0], top[s_][1] / ts) if s_ < len(top) else (top[0][0], 0.0)
                n_ += 1
        print('%s: %d leg vertices re-skinned to their own leg (height %.2f)' % (node.get('name'), n_, H)); tot += n_
        if not dry and n_:
            BIN[joff:joff + J.nbytes] = Jn.astype(jdt).tobytes(); Wo = Wn if W.dtype.kind == 'f' else np.round(Wn * np.iinfo(W.dtype).max); BIN[woff:woff + W.nbytes] = Wo.astype(wdt).tobytes()
if not dry and tot:
    open(path, 'wb').write(raw[:b0] + bytes(BIN)); print('wrote', path)
