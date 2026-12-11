#!/usr/bin/env python3
"""Coat tails that stretch into spikes when the character walks: hem cloth below the knees was left on the foot / calf bones by the
heat weights, so a tail tip followed a foot while the cloth above it hung from the hips.
   python3 tools/autorig/hemfix.py <id> [--dry]
Edits the skin weights inside tools/autorig/models/<id>.glb in place (the file's JSON and animations are untouched, only the JOINTS_0
and WEIGHTS_0 buffers change): every low vertex that is cloth (farther from both leg centre lines than a leg is thick) hands its foot/ball/calf
influences to the two nearest skirt sway bones (rigs made with --sway skirt), else to the thigh. Legs and boots keep their weights."""
import sys, os, json, struct, collections, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); cid = sys.argv[1]; dry = '--dry' in sys.argv; path = os.path.join(HERE, 'models', cid + '.glb')
raw = open(path, 'rb').read(); assert raw[:4] == b'glTF'; jl = struct.unpack('<I', raw[12:16])[0]; G = json.loads(raw[20:20 + jl]); b0 = 20 + jl + 8; BIN = bytearray(raw[b0:])
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = G['accessors'][i]; bv = G['bufferViews'][a['bufferView']]; dt = np.dtype('<' + CT[a['componentType']]); n = NC[a['type']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    assert not bv.get('byteStride') or bv['byteStride'] == dt.itemsize * n; return np.frombuffer(BIN, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n), off, dt
def trs(n):
    if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
    M = np.eye(4); q = n.get('rotation', [0, 0, 0, 1]); x, y, z, w = q
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(n.get('scale', [1, 1, 1])); M[:3, 3] = n.get('translation', [0, 0, 0]); return M
par = {}
for i, n in enumerate(G['nodes']):
    for c in n.get('children', []): par[c] = i
def world(i): M = trs(G['nodes'][i]); return world(par[i]) @ M if i in par else M
tot = 0
for ni, node in enumerate(G['nodes']):
    if 'mesh' not in node or 'skin' not in node: continue
    skin = G['skins'][node['skin']]; jn = [G['nodes'][j].get('name', '') for j in skin['joints']]; jp = {G['nodes'][j].get('name', ''): world(j)[:3, 3] for j in skin['joints']}; ix = {n: i for i, n in enumerate(jn)}
    if 'thigh_l' not in jp: continue
    IB, _, _ = acc(skin['inverseBindMatrices']); Mw = world(ni)
    sway = [n for n in jn if n.startswith('sway_skirt')]; H = max(p[1] for p in jp.values()) * 1.08; kz = jp['calf_l'][1]
    def axis(sd, y):
        pts = [jp['thigh_' + sd], jp['calf_' + sd], jp['foot_' + sd]]
        for a, b in zip(pts, pts[1:]):
            if b[1] <= y <= a[1]: t = (a[1] - y) / max(a[1] - b[1], 1e-6); return a + (b - a) * t
        return pts[0] if y > pts[0][1] else pts[2]
    def seg(p, a, b): ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-9), 0, 1); return np.linalg.norm(p - a - ab * t)
    SEGS = []
    for sd in 'lr':
        th, ca, ft = jp['thigh_' + sd], jp['calf_' + sd], jp['foot_' + sd]; toe = jp.get('ball_' + sd, ft + np.array([0, -ft[1], 0.1 * H])); fw = toe - ft; fw[1] = 0; fw /= max(np.linalg.norm(fw), 1e-6)
        g = np.array([ft[0], 0.01 * H, ft[2]]); SEGS += [(th, ca), (ca, ft), (ft, toe), (toe, toe + fw * 0.07 * H - [0, toe[1], 0]), (ft, g - fw * 0.05 * H), (g - fw * 0.05 * H, g + fw * 0.16 * H)]
    leg = np.array([n.startswith(('foot_', 'ball_', 'calf_')) for n in jn])
    for prim in G['meshes'][node['mesh']]['primitives']:
        at = prim['attributes']; P, _, _ = acc(at['POSITION']); J, joff, jdt = acc(at['JOINTS_0']); W, woff, wdt = acc(at['WEIGHTS_0']); Wf = W.astype(float) / (1 if W.dtype.kind == 'f' else np.iinfo(W.dtype).max)
        # bind-pose world position = sum of w * (joint world * inverse bind) * p ; in a rest-pose export that is the mesh position itself
        Pw = (np.c_[P, np.ones(len(P))] @ Mw.T)[:, :3] if 'skin' not in node else P.astype(float)
        Jn = J.copy(); Wn = Wf.copy(); ch = 0; fix = set()
        for v in np.nonzero(Pw[:, 1] < kz + 0.02 * H)[0]:
            p = Pw[v]; d = min(seg(p, a, b) for a, b in SEGS)   # distance to the leg and the boot (ankle -> toe, ankle -> heel)
            if d < (0.075 if p[1] < 0.07 * H else 0.06) * H: continue
            sl = [s for s in range(4) if Wf[v, s] > 0.01 and leg[J[v, s]]]
            if not sl: continue
            tgt = ix[min(sway, key=lambda n: np.linalg.norm(jp[n] - p))] if sway else ix['thigh_l' if p[0] > 0 else 'thigh_r']
            fix.add(v); ch += 1
        # second pass: needles. A lone vertex (or a thin sliver) still on a leg bone in the middle of cloth that is not: over the mesh's edges (vertices welded by position),
        # a leg-weighted vertex whose neighbours are mostly cloth is cloth too
        key = {}; wid = np.array([key.setdefault(tuple(np.round(q / (H * 1e-4)).astype(int)), len(key)) for q in Pw]); I, _, _ = acc(prim['indices']); T = wid[I.reshape(-1, 3).astype(int)]
        nb = [set() for _ in range(len(key))]
        for t in T:
            for a_, b_ in ((0, 1), (1, 2), (2, 0)): nb[t[a_]].add(t[b_]); nb[t[b_]].add(t[a_])
        grp = [[] for _ in range(len(key))]
        for v, g in enumerate(wid): grp[g].append(v)
        # third rule: islands. A piece of the mesh that never reaches the ground (the coat, as opposed to the island the boots belong to) is cloth whatever its distance to a leg
        par = list(range(len(key)))
        def find(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for t in T: r_ = find(t[0]); par[find(t[1])] = r_; par[find(t[2])] = r_
        root = np.array([find(g) for g in wid]); ground = set(root[Pw[:, 1] < 0.02 * H]); isl = 0
        for v in np.nonzero((Pw[:, 1] < kz + 0.1 * H) & ~np.isin(root, list(ground)))[0]:
            sl = [s_ for s_ in range(4) if Wf[v, s_] > 0 and leg[Jn[v, s_]]]
            if not sl: continue
            tgt = ix[min(sway, key=lambda n: np.linalg.norm(jp[n] - Pw[v]))] if sway else ix['thigh_l' if Pw[v, 0] > 0 else 'thigh_r']
            fix.add(v); isl += 1
        print('islands off the ground: %d vertices' % isl); ch += isl
        nd = 0
        for it in range(4):
            lw = np.zeros(len(key))
            for v in range(len(Pw)): lw[wid[v]] = max(lw[wid[v]], 0 if v in fix else sum(Wf[v, s] for s in range(4) if leg[J[v, s]]))
            flip = [g for g in range(len(key)) if lw[g] > 0.01 and nb[g] and Pw[grp[g][0], 1] < kz + 0.1 * H and sum(lw[n] < 0.01 for n in nb[g]) >= 0.5 * len(nb[g])]
            if not flip: break
            for g in flip: fix.update(grp[g])
            nd += len(flip)
        print('needles: %d welded vertices' % nd); ch += nd
        # the fixed vertices: what they had on the leg bones is shared between the two nearest skirt bones by distance (a hard hand-over to one chain tore the cloth
        # where two chains part), the rest of their weights stay; four strongest kept
        sp = np.array([jp[n] for n in sway]) if sway else None
        for v in fix:
            w = collections.defaultdict(float); m = 0.0
            for s_ in range(4):
                if leg[J[v, s_]]: m += Wf[v, s_]
                else: w[int(J[v, s_])] += Wf[v, s_]
            if sway:
                d = np.linalg.norm(sp - Pw[v], axis=1); o = np.argsort(d)[:2]; k = 1 / np.maximum(d[o], 1e-4) ** 2; k /= k.sum()
                for q, kk in zip(o, k): w[ix[sway[q]]] += m * kk
            else: w[ix['thigh_l' if Pw[v, 0] > 0 else 'thigh_r']] += m
            top = sorted(w.items(), key=lambda t: -t[1])[:4]; tot_ = sum(x for _, x in top) or 1
            for s_ in range(4): Jn[v, s_], Wn[v, s_] = (top[s_][0], top[s_][1] / tot_) if s_ < len(top) else (top[0][0], 0.0)
        print('%s: %d vertices below the knee, %d cloth vertices taken off the leg bones (%s), height %.2f' % (node.get('name'), int((Pw[:, 1] < kz + 0.02 * H).sum()), ch, 'skirt sway bones' if sway else 'thighs', H)); tot += ch
        if not dry and ch:
            BIN[joff:joff + Jn.nbytes] = Jn.astype(jdt).tobytes(); Wo = Wn if W.dtype.kind == 'f' else np.round(Wn * np.iinfo(W.dtype).max); BIN[woff:woff + W.nbytes] = Wo.astype(wdt).tobytes()
if not dry and tot:
    open(path, 'wb').write(raw[:b0] + bytes(BIN)); print('wrote', path)
