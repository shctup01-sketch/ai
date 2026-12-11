#!/usr/bin/env python3
"""Arms that stretch like taffy: the landmark trace stopped at the shoulder on a hunched body whose arms hang down (lizardmen), so
upperarm / lowerarm / hand were stacked within a few cm of the shoulder and the whole forearm and hand mesh was weighted to the hand
bone sitting up there - every wrist turn swung the long forearm around the shoulder and pulled it into a spike.
   python3 tools/autorig/armfix.py --check [ids...]     list humanoid models whose hand-weighted mesh lies far from the hand joint
   python3 tools/autorig/armfix.py <id> [...]           fix them in place
The fix edits tools/autorig/models/<id>.glb directly (like hemfix.py): the arm's centre line is traced through the arm mesh from the
shoulder joint to the lowest point of the hand; elbow and wrist go to 38% / 72% of that line (the same split autorig uses). Bones keep
their rest orientation, so the baked rotations still mean the same bend; only the rest translations (node TRS, every translation key of
the clips, inverse bind matrices; fingers move with the hand) change. Arm vertices then get upperarm / lowerarm / hand weights by where they
project on the new bones, blended over a band at the elbow and wrist; their clavicle / spine share is kept."""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class GLB:
    def __init__(s, path):
        s.path = path; raw = open(path, 'rb').read(); assert raw[:4] == b'glTF'; jl = struct.unpack('<I', raw[12:16])[0]
        s.G = json.loads(raw[20:20 + jl]); b0 = 20 + jl + 8; s.BIN = bytearray(raw[b0:])
        s.par = {}
        for i, n in enumerate(s.G['nodes']):
            for c in n.get('children', []): s.par[c] = i

    def acc(s, i):
        a = s.G['accessors'][i]; bv = s.G['bufferViews'][a['bufferView']]; dt = np.dtype('<' + CT[a['componentType']]); n = NC[a['type']]; off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        assert not bv.get('byteStride') or bv['byteStride'] == dt.itemsize * n
        return np.frombuffer(s.BIN, dtype=dt, count=a['count'] * n, offset=off).reshape(a['count'], n).copy(), off, dt

    def put(s, i, arr):
        _, off, dt = s.acc(i); b = np.ascontiguousarray(arr, dtype=dt).tobytes(); s.BIN[off:off + len(b)] = b

    def trs(s, i):
        n = s.G['nodes'][i]
        if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
        M = np.eye(4); M[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1])); M[:3, 3] = n.get('translation', [0, 0, 0]); return M

    def world(s, i): M = s.trs(i); return s.world(s.par[i]) @ M if i in s.par else M

    def save(s):
        js = json.dumps(s.G, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); bn = bytes(s.BIN); bn += b'\0' * (-len(bn) % 4)
        out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(bn)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bn), 0x004E4942) + bn
        open(s.path, 'wb').write(out)


def load(cid):
    g = GLB(os.path.join(HERE, 'models', cid + '.glb')); G = g.G
    for ni, node in enumerate(G['nodes']):
        if 'mesh' in node and 'skin' in node: break
    else: return None
    skin = G['skins'][node['skin']]; J = skin['joints']; names = [G['nodes'][j].get('name', '') for j in J]
    if 'hand_l' not in names or 'upperarm_l' not in names: return None
    Mw = g.world(ni); prims = []
    for p in G['meshes'][node['mesh']]['primitives']:
        a = p['attributes']; P, _, _ = g.acc(a['POSITION']); P = (Mw[:3, :3] @ P.T).T + Mw[:3, 3]
        prims.append((p, P, g.acc(a['JOINTS_0'])[0].astype(int), g.acc(a['WEIGHTS_0'])[0].astype(float)))
    return g, ni, skin, J, names, prims


def chain(names, s):
    arm = ['upperarm_' + s, 'lowerarm_' + s, 'hand_' + s]; fing = [n for n in names if n.endswith('_' + s) and any(n.startswith(f) for f in ('thumb', 'index', 'middle', 'ring', 'pinky'))]
    return arm, fing


def analyse(cid):
    L = load(cid)
    if not L: return None
    g, ni, skin, J, names, prims = L; ix = {n: i for i, n in enumerate(names)}; Wp = {n: g.world(J[i])[:3, 3] for i, n in enumerate(names)}
    Pall = np.concatenate([p[1] for p in prims]); H = Pall[:, 1].max() - Pall[:, 1].min(); res = {}
    for s in 'lr':
        arm, fing = chain(names, s); ids = [ix[n] for n in arm + fing if n in ix]
        pts = []
        for p, P, Jn, Wt in prims:
            dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]; pts.append(P[np.isin(dom, ids)])
        pts = np.concatenate(pts); hand = Wp['hand_' + s]; sh = Wp['upperarm_' + s]
        far = np.linalg.norm(pts - hand, axis=1).max() / H if len(pts) else 0
        res[s] = dict(arm_len=float(np.linalg.norm(hand - sh) / H), mesh_reach=float(far), low=float((hand[1] - pts[:, 1].min()) / H) if len(pts) else 0)
    return res


def trace(pts, sh, H):
    """centre line of the arm mesh: slices across the main axis from the shoulder outwards"""
    d = pts - sh; dist = np.linalg.norm(d, axis=1); tipi = dist.argmax(); ax = d[tipi] / dist[tipi]
    t = d @ ax; line = [sh.copy()]; step = 0.015 * H
    for a in np.arange(step, t.max() + 1e-6, step):
        k = (t > a - step) & (t <= a)
        if k.sum() >= 3: line.append(pts[k].mean(0))
    line.append(pts[tipi]); line = np.array(line)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return line, seg


def fix(cid, dry=False, keep=False):
    """keep: the joints are right (autorig --arm-joints): only re-split the arm weights at the existing elbow / wrist"""
    g, ni, skin, J, names, prims = load(cid); G = g.G; ix = {n: i for i, n in enumerate(names)}
    Pall = np.concatenate([p[1] for p in prims]); H = Pall[:, 1].max() - Pall[:, 1].min()
    W0 = {n: g.world(J[i]) for i, n in enumerate(names)}; newpos = {}
    plan = {}
    for s in 'lr':
        arm, fing = chain(names, s); ids = [ix[n] for n in arm + fing if n in ix]
        pts = []
        for p, P, Jn, Wt in prims:
            dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]; pts.append(P[np.isin(dom, ids)])
        pts = np.concatenate(pts); sh = W0['upperarm_' + s][:3, 3]
        line, seg = trace(pts, sh, H); Lr = seg[-1]
        at = lambda u: np.array([np.interp(u * Lr, seg, line[:, k]) for k in range(3)])
        E, Wr = at(0.38), at(0.72)
        if keep: E, Wr = W0['lowerarm_' + s][:3, 3].copy(), W0['hand_' + s][:3, 3].copy()
        print(f'{cid} {s}: arm {Lr / H:.2f} x height, elbow {np.round(E, 3)} wrist {np.round(Wr, 3)} (was {np.round(W0["lowerarm_" + s][:3, 3], 3)} {np.round(W0["hand_" + s][:3, 3], 3)})')
        if not keep:
            newpos['lowerarm_' + s] = E; newpos['hand_' + s] = Wr; dh = Wr - W0['hand_' + s][:3, 3]
            for f in fing: newpos[f] = W0[f][:3, 3] + dh
        plan[s] = (sh, E, Wr, [ix[n] for n in arm], [ix[n] for n in fing])
    if dry: return
    # new local translations (rest + every translation key), parents first: the node's world rotation stays, its origin moves
    W1 = {}
    def neww(n):
        if n in W1: return W1[n]
        i = J[ix[n]]; pn = G['nodes'][g.par[i]].get('name', '') if i in g.par else None
        M = W0[n].copy()
        if n in newpos: M[:3, 3] = newpos[n]
        elif pn in names and pn in newpos or (pn in W1 and not np.allclose(W1[pn], W0[pn])):
            pw = neww(pn); M = pw @ np.linalg.inv(W0[pn]) @ W0[n]
        W1[n] = M; return M
    for n in names: neww(n)
    moved = [n for n in names if not np.allclose(W1[n], W0[n], atol=1e-6)]
    for n in moved:
        i = J[ix[n]]; pw = g.world(g.par[i]) if i in g.par else np.eye(4)
        pn = G['nodes'][g.par[i]].get('name', '') if i in g.par else None
        if pn in W1: pw = W1[pn]
        loc = np.linalg.inv(pw) @ W1[n]; old = G['nodes'][i].get('translation', [0, 0, 0]); new = loc[:3, 3]
        G['nodes'][i]['translation'] = [float(v) for v in new]
        for an in G.get('animations', []):
            for ch in an['channels']:
                if ch['target'].get('node') == i and ch['target']['path'] == 'translation':
                    smp = an['samplers'][ch['sampler']]; T, _, _ = g.acc(smp['output'])
                    dev = np.abs(T - np.array(old)).max()
                    if dev > 0.02 * H: print('  warning: %s translation keys move %.3f in %s' % (n, dev, an.get('name')))
                    g.put(smp['output'], T + (new - np.array(old)))
    IB, _, _ = g.acc(skin['inverseBindMatrices']); IB = IB.reshape(-1, 4, 4).transpose(0, 2, 1).copy()
    for n in moved:
        k = ix[n]; inv0 = np.linalg.inv(W0[n]); assert np.allclose(inv0, IB[k], atol=1e-3), 'bind pose != rest pose for ' + n
        IB[k] = np.linalg.inv(W1[n])
    g.put(skin['inverseBindMatrices'], IB.transpose(0, 2, 1).reshape(-1, 16))
    # weights: arm vertices by projection on the new bones
    def segt(P, a, b): ab = b - a; return np.clip(((P - a) @ ab) / (ab @ ab), -1, 2)
    tot = 0
    for p, P, Jn, Wt in prims:
        Jn = Jn.copy(); Wt = Wt.copy()
        for s in 'lr':
            sh, E, Wr, armi, fingi = plan[s]; chain_i = armi + fingi
            inarm = np.isin(Jn, chain_i); share = (Wt * inarm).sum(1); dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]
            sel = np.where(np.isin(dom, chain_i) & (share > 0))[0]
            if not len(sel): continue
            Q = P[sel]; u1 = segt(Q, sh, E); u2 = segt(Q, E, Wr)
            # 0 = upperarm .. 1 = lowerarm .. 2 = hand along the arm, blended over +-0.12 of a bone around each joint
            d1 = np.linalg.norm(Q - (sh + np.outer(np.clip(u1, 0, 1), E - sh)), axis=1); d2 = np.linalg.norm(Q - (E + np.outer(np.clip(u2, 0, 1), Wr - E)), axis=1)
            pos = np.where(d1 < d2, np.clip(u1, 0, 1), 1 + np.clip(u2, 0, 1.6))
            sm = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
            wh = sm(pos, 1.88, 2.06); wl = sm(pos, 0.88, 1.1) - wh; wu = 1 - wl - wh
            for r, v in enumerate(sel):
                keep = {int(j): float(w) for j, w in zip(Jn[v], Wt[v]) if w > 0 and j not in chain_i}
                a = share[v]
                for j, w in ((armi[0], wu[r]), (armi[1], wl[r]), (armi[2], wh[r])):
                    if w > 1e-4: keep[j] = keep.get(j, 0) + a * w
                top = sorted(keep.items(), key=lambda kv: -kv[1])[:4]; sw = sum(w for _, w in top)
                Jn[v] = [j for j, _ in top] + [0] * (4 - len(top)); Wt[v] = [w / sw for _, w in top] + [0] * (4 - len(top))
            tot += len(sel)
        a = p['attributes']; jt = G['accessors'][a['JOINTS_0']]['componentType']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']
        g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    g.save(); print(f'  {cid}: moved {len(moved)} joints, reweighted {tot} arm vertices')


LEG = ('thigh_', 'calf_', 'foot_', 'ball_')


def strays(cid, dry=False):
    """fingers resting on the thigh: heat weights bridged the touching surfaces, so the finger tips went with the leg and the hand was
    pulled into a long blade whenever arm and leg moved apart. Walking the mesh's own edges from the arm, every vertex reached that is
    held by a leg bone belongs to the hand (the hand's surface is not joined to the thigh's) -> its leg share goes to the hand."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; ix = {n: i for i, n in enumerate(names)}; tot = 0
    legi = np.array([i for i, n in enumerate(names) if n.startswith(LEG)])
    for p, P, Jn, Wt in prims:
        if 'indices' not in p: continue
        I = g.acc(p['indices'])[0].reshape(-1, 3).astype(int); Jn = Jn.copy(); Wt = Wt.copy()
        key = np.round(P / 1e-4).astype(np.int64); _, weld = np.unique(key, axis=0, return_inverse=True); weld = weld.ravel()   # UV seams split vertices
        nb = {}
        for a_, b_ in ((0, 1), (1, 2), (2, 0)):
            for u, v in zip(weld[I[:, a_]], weld[I[:, b_]]): nb.setdefault(u, set()).add(v); nb.setdefault(v, set()).add(u)
        dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]; legw = (Wt * np.isin(Jn, legi)).sum(1)
        wl = {}; isleg = {}
        for v in range(len(P)): isleg[weld[v]] = isleg.get(weld[v], False) or legw[v] > 0.5
        for s in 'lr':
            arm, fing = chain(names, s); ai = [ix[n] for n in arm + fing if n in ix]
            seeds = set(weld[np.isin(dom, ai)]); seen = set(seeds); front = list(seeds); found = set()
            AP = P[np.isin(dom, ai)]; Hh = P[:, 1].max() - P[:, 1].min(); wp = {}
            for v in range(len(P)): wp[weld[v]] = P[v]
            near = lambda v: np.min(np.linalg.norm(AP - wp[v], axis=1)) < float(os.environ.get("NEAR", 0.12)) * Hh   # finger length: never walk on down a leg
            while front:
                u = front.pop()
                for v in nb.get(u, ()):
                    if v in seen: continue
                    seen.add(v)
                    if isleg.get(v) and near(v): found.add(v); front.append(v)
            if not found: continue
            hv = np.where(np.isin(weld, list(found)))[0]; hp = P[hv]
            print(f'  {cid} {s}: {len(found)} leg-held vertices joined to the arm (height {hp[:, 1].min():.2f}..{hp[:, 1].max():.2f})')
            for v in hv:
                keep = {}
                for j, w in zip(Jn[v], Wt[v]):
                    if w <= 0: continue
                    j = ix['hand_' + s] if j in legi else int(j); keep[j] = keep.get(j, 0) + float(w)
                top = sorted(keep.items(), key=lambda kv: -kv[1])[:4]; sw = sum(w for _, w in top)
                Jn[v] = [j for j, _ in top] + [0] * (4 - len(top)); Wt[v] = [w / sw for _, w in top] + [0] * (4 - len(top))
            tot += len(hv)
        if dry: continue
        a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    if tot and not dry: g.save()
    return tot


def islands(cid, dry=False, R=0.07):
    """arm weight left on body parts that only lie next to the arm in the bind pose (belt pouches and tassels beside the hanging hand):
    when the arm lifts, those vertices go with it and hang as long strands from the hand down to the hip. Arm-weighted vertices are
    flooded along the mesh's edges from seeds on the arm itself (within R*H of the shoulder-elbow-wrist-fingertip line); armour shells
    on the arm hold seeds of their own. Arm weight on vertices the flood never reaches goes back to their body bones (or, with none,
    to the body bone of the nearest unaffected vertex)."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; ix = {n: i for i, n in enumerate(names)}; tot = 0
    jp = {n: g.world(J[i])[:3, 3] for i, n in enumerate(names)}
    for p, P, Jn, Wt in prims:
        if 'indices' not in p: continue
        I = g.acc(p['indices'])[0].reshape(-1, 3).astype(int); Jn = Jn.copy(); Wt = Wt.copy(); ch = 0
        H = P[:, 1].max() - P[:, 1].min()
        key = np.round(P / 1e-4).astype(np.int64); _, weld = np.unique(key, axis=0, return_inverse=True); weld = weld.ravel()
        nw = weld.max() + 1; nb = [[] for _ in range(nw)]
        for a_, b_ in ((0, 1), (1, 2), (2, 0)):
            for u, v in zip(weld[I[:, a_]], weld[I[:, b_]]):
                if u != v: nb[u].append(v); nb[v].append(u)
        for s in 'lr':
            arm, fing = chain(names, s); ai = np.array([ix[n] for n in arm + fing if n in ix])
            if not len(ai): continue
            pts = [jp[n] for n in arm if n in jp]
            tipn = [n for n in names if n.startswith('middle') and n.endswith('_' + s)]
            if tipn: pts.append(jp[sorted(tipn)[-1]])
            def dseg(X):
                d = np.full(len(X), 1e9)
                for a, b in zip(pts[:-1], pts[1:]):
                    ab = b - a; t = np.clip(((X - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(X - (a + t[:, None] * ab), axis=1))
                return d
            aw = (Wt * np.isin(Jn, ai)).sum(1)
            cw = np.zeros(nw); np.maximum.at(cw, weld, aw); wp = np.zeros((nw, 3)); wp[weld] = P
            cand = cw > 0.02; seed = cand & (cw > 0.3) & (dseg(wp) < R * H)
            seen = seed.copy(); front = list(np.where(seed)[0])
            while front:
                u = front.pop()
                for v in nb[u]:
                    if cand[v] and not seen[v]: seen[v] = True; front.append(v)
            lost = cand & ~seen
            if not lost.any(): continue
            hv = np.where(lost[weld])[0]
            ok = np.where(~np.isin(Jn, ai).any(1) & (Wt.max(1) > 0))[0]
            print(f'  {cid} {s}: {lost.sum()} arm-weighted vertices cut off from the arm (y {P[hv,1].min():.2f}..{P[hv,1].max():.2f}, max arm share {aw[hv].max():.2f})')
            for v in hv:
                keep = {}
                for j, w in zip(Jn[v], Wt[v]):
                    if w > 0 and j not in ai: keep[int(j)] = keep.get(int(j), 0) + float(w)
                if not keep and len(ok):
                    o = ok[np.argmin(np.linalg.norm(P[ok] - P[v], axis=1))]; keep = {int(Jn[o][Wt[o].argmax()]): 1.0}
                if not keep: continue
                top = sorted(keep.items(), key=lambda kv: -kv[1])[:4]; sw = sum(w for _, w in top)
                Jn[v] = [j for j, _ in top] + [0] * (4 - len(top)); Wt[v] = [w / sw for _, w in top] + [0] * (4 - len(top))
            ch += len(hv)
        tot += ch
        if dry or not ch: continue
        a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    if tot and not dry: g.save()
    return tot


def _grp(n):
    import re
    m = re.match(r'(upperarm|lowerarm|hand|thumb|index|middle|ring|pinky)\w*_([lr])$', n)
    if m: return ('AU' if m.group(1) == 'upperarm' else 'AL') + m.group(2)
    m = re.match(r'(thigh|calf|foot|ball|toe)\w*_([lr])$', n)
    if m: return 'L' + m.group(2)
    if n.startswith('sway_'): return 'K'
    if n.lower().startswith(('head', 'neck', 'jaw', 'eye')): return 'N'
    return 'T'


def _okpair(a, b):
    if a == b: return True
    p = {a, b}; s = lambda g: g[-1] if g[0] in 'AL' and len(g) > 1 else ''
    if p == {'T', 'N'} or p == {'K', 'T'} or p == {'K', 'N'}: return True
    if 'T' in p and (p - {'T'}).pop() in ('AUl', 'AUr', 'Ll', 'Lr'): return True
    if 'K' in p and (p - {'K'}).pop() in ('Ll', 'Lr'): return True
    if p in ({'AUl', 'ALl'}, {'AUr', 'ALr'}): return True
    return False


def sanitize(cid, dry=False):
    """weights that tie together body parts which never touch in a real body: a quiver's arrows held by head + forearm + pelvis, a
    tassel held by both thighs, a pouch held by the hand and the pelvis. Every such vertex turns into a strand as soon as those parts move
    apart. Bones are grouped (torso, head, each upper arm, each forearm+hand, each leg, sway cloth); per vertex the heaviest group is
    kept together with the groups that may share a vertex with it (torso-head, torso-upper arm, upper arm-forearm, torso-leg, cloth with
    torso/head/legs), the rest of its weight is dropped and the remainder renormalised."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; gr = [_grp(n) for n in names]; tot = 0; from collections import Counter; why = Counter()
    for p, P, Jn, Wt in prims:
        Jn = Jn.copy(); Wt = Wt.copy(); ch = 0
        for v in range(len(Jn)):
            gw = {}
            for j, w in zip(Jn[v], Wt[v]):
                if w > 0.01: gw[gr[j]] = gw.get(gr[j], 0) + float(w)
            if len(gw) < 2: continue
            order = sorted(gw, key=lambda k: -gw[k]); keep = [order[0]]
            for k in order[1:]:
                if all(_okpair(k, q) for q in keep): keep.append(k)
            drop = [k for k in order if k not in keep]
            if not drop or sum(gw[k] for k in drop) < 0.02: continue
            why[order[0] + '|' + '+'.join(sorted(drop))] += 1
            ws = [(int(j), float(w)) for j, w in zip(Jn[v], Wt[v]) if w > 0 and gr[j] in keep]; sw = sum(w for _, w in ws)
            Jn[v] = [j for j, _ in ws] + [0] * (4 - len(ws)); Wt[v] = [w / sw for _, w in ws] + [0] * (4 - len(ws)); ch += 1
        tot += ch
        if dry or not ch: continue
        a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    print('  ' + cid, ', '.join(f'{k} {n}' for k, n in why.most_common(10)))
    if tot and not dry: g.save()
    return tot


def conflicts(cid, dry=False, rounds=12):
    """faces whose corners belong to body parts that never share skin (a belt buckle held by the head bone next to belt held by the
    thighs, finger tips held by the pelvis next to the hand): the face is torn into a spike as soon as those parts move apart. For each
    such edge the corner that lies much nearer to the other corner's bone (segment joint -> child joint) than to its own takes over the
    other corner's weights; repeated until nothing changes, so a wrongly held patch is eaten from its border inwards."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; gr = [_grp(n) for n in names]; tot = 0
    jp = np.array([g.world(j)[:3, 3] for j in J]); jset = {j: i for i, j in enumerate(J)}
    seg = []
    for i, j in enumerate(J):
        kids = [jset[c] for c in G['nodes'][j].get('children', []) if c in jset]
        seg.append((jp[i], jp[kids].mean(0) if kids else jp[i]))
    def dseg(x, b):
        a, c = seg[b]; ac = c - a; t = np.clip(((x - a) @ ac) / max(ac @ ac, 1e-9), 0, 1); return np.linalg.norm(x - (a + t * ac))
    for p, P, Jn, Wt in prims:
        if 'indices' not in p: continue
        I = g.acc(p['indices'])[0].reshape(-1, 3).astype(int); Jn = Jn.copy(); Wt = Wt.copy(); ch = set()
        key = np.round(P / 1e-4).astype(np.int64); _, weld = np.unique(key, axis=0, return_inverse=True); weld = weld.ravel()
        E = np.unique(np.sort(np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1), axis=0)
        for _ in range(rounds):
            dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]; take = {}
            for u, v in E:
                if _okpair(gr[dom[u]], gr[dom[v]]): continue
                for x, y in ((u, v), (v, u)):
                    own = dseg(P[x], dom[x]); alt = dseg(P[x], dom[y])
                    if alt < 0.6 * own and (x not in take or alt < take[x][1]): take[x] = (y, alt)
            if not take: break
            for x, (y, _) in take.items(): Jn[x] = Jn[y]; Wt[x] = Wt[y]; ch.add(x)
            # UV seam twins follow
            for x in list(take):
                tw = np.where(weld == weld[x])[0]; Jn[tw] = Jn[x]; Wt[tw] = Wt[x]; ch.update(tw.tolist())
        if ch: print(f'  {cid}: {len(ch)} vertices moved to the bone their torn neighbour lies on')
        tot += len(ch)
        if dry or not ch: continue
        a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    if tot and not dry: g.save()
    return tot


def _hard(a, b):
    """two body parts that are never one piece of skin: a face spanning them can only tear"""
    p = {a[:2], b[:2]}; sides = {a[-1], b[-1]}
    if a == b: return False
    if 'AL' in p and (p & {'T', 'K', 'Ll', 'Lr', 'N'} or {a, b} <= {'ALl', 'ALr', 'AUl', 'AUr'} and len(sides) == 2): return True
    if {a, b} == {'Ll', 'Lr'}: return True
    if 'AU' in p and (p & {'Ll', 'Lr'}): return True
    return False


def cut(cid, dry=False):
    """after the weight clean-up a few faces can still join a hand to the belt or one leg to the other: the meshes of an AI model are
    often fused where parts touch (finger tips welded to a pouch, a tassel to both knees). Such a face only ever shows as a long blade
    once the parts move apart, so it is removed; at rest it lies inside the contact and is not seen."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; gr = [_grp(n) for n in names]; tot = 0
    for p, P, Jn, Wt in prims:
        if 'indices' not in p: continue
        I = g.acc(p['indices'])[0].reshape(-1, 3); dom = Jn[np.arange(len(Jn)), Wt.argmax(1)]; dg = [gr[d] for d in dom]
        bad = np.array([_hard(dg[t[0]], dg[t[1]]) or _hard(dg[t[1]], dg[t[2]]) or _hard(dg[t[0]], dg[t[2]]) for t in I])
        if not bad.any(): continue
        tot += int(bad.sum()); print(f'  {cid}: {int(bad.sum())} faces joining parts that never share skin removed')
        if dry: continue
        K = I[~bad].reshape(-1); g.put(p['indices'], K); G['accessors'][p['indices']]['count'] = int(len(K))
    if tot and not dry: g.save()
    return tot


def handmix(cid, dry=False):
    """claws and fingers skinned half to the hand and half to the body (hips, spine, thighs): such a vertex is pulled into a long
    strand between the two whenever the arm swings. A hand share of 15% or more marks it as hand; its weight on bones outside the
    arm (anything but upperarm/lowerarm/hand/fingers) goes to the hand."""
    L = load(cid)
    if not L: return 0
    g, ni, skin, J, names, prims = L; G = g.G; ix = {n: i for i, n in enumerate(names)}; tot = 0
    for p, P, Jn, Wt in prims:
        Jn = Jn.copy(); Wt = Wt.copy(); ch = 0
        for s in 'lr':
            arm, fing = chain(names, s)
            if 'hand_' + s not in ix: continue
            hi = np.array([ix[n] for n in ['hand_' + s] + fing if n in ix]); ai = np.array([ix[n] for n in arm + fing if n in ix])
            hw = (Wt * np.isin(Jn, hi)).sum(1); fw = (Wt * ~np.isin(Jn, ai)).sum(1)
            # the other arm's bones count as foreign too, but clavicles/shoulders next to the upper arm never carry hand weight anyway
            bad = np.where((hw >= 0.15) & (fw >= 0.04))[0]
            for v in bad:
                keep = {}
                for j, w in zip(Jn[v], Wt[v]):
                    if w <= 0: continue
                    j = int(j) if j in ai else ix['hand_' + s]; keep[j] = keep.get(j, 0) + float(w)
                top = sorted(keep.items(), key=lambda kv: -kv[1])[:4]; sw = sum(w for _, w in top)
                Jn[v] = [j for j, _ in top] + [0] * (4 - len(top)); Wt[v] = [w / sw for _, w in top] + [0] * (4 - len(top))
            if len(bad): print(f'  {cid} {s}: {len(bad)} hand vertices also held by the body'); ch += len(bad)
        tot += ch
        if dry or not ch: continue
        a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
        if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
        else:
            mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    if tot and not dry: g.save()
    return tot


def knee(cid, dry=False):
    """Knees set behind the leg (a long robe hid the legs from the landmark trace: mage_f's knee joint sat 16 cm behind the shin): every
    knee bend then swung the shin round a point outside it and bent it into an S. The knee joint goes onto the shin's own centre line
    (the median of the calf-weighted vertices between ankle and knee, front-to-back only); the shin below the knee also drops the pelvis /
    thigh share the robe blend gave it (fully calf a little below the knee, faded in over the knee), so it bends only at the knee.
       python3 tools/autorig/armfix.py --knee <id> [--dry]"""
    g, ni, skin, J, names, prims = load(cid); G = g.G; ix = {n: i for i, n in enumerate(names)}
    Pall = np.concatenate([p[1] for p in prims]); H = Pall[:, 1].max() - Pall[:, 1].min()
    W0 = {n: g.world(J[i]) for i, n in enumerate(names)}; newpos = {}
    for s in 'lr':
        K, A = W0['calf_' + s][:3, 3], W0['foot_' + s][:3, 3]; ic = ix['calf_' + s]; zs = []
        for p, P, Jn, Wt in prims:
            wc = (Wt * (Jn == ic)).sum(1); m = (wc > 0.4) & (P[:, 1] > A[1] + 0.04 * H) & (P[:, 1] < K[1] - 0.04 * H) & (np.abs(P[:, 0] - K[0]) < 0.06 * H); zs += list(P[m, 2])
        if len(zs) < 10: print(cid, s, 'too few shin vertices'); return 0
        z = float(np.median(zs)); print(f'{cid} {s}: knee z {K[2]:.3f} -> {z:.3f} (shin {len(zs)} vertices)')
        if abs(z - K[2]) > 0.02 * H: newpos['calf_' + s] = np.array([K[0], K[1], z])
    if dry or not newpos: return len(newpos)
    # only the knee's origin moves (same rotation); every other joint keeps its world place, so the foot is re-expressed under it
    W1 = {n: W0[n].copy() for n in names}
    for n, v in newpos.items(): W1[n][:3, 3] = v
    par = lambda n: (G['nodes'][g.par[J[ix[n]]]].get('name', '') if J[ix[n]] in g.par else None)
    moved = [n for n in names if n in newpos or par(n) in newpos]
    for n in moved:
        i = J[ix[n]]; pn = G['nodes'][g.par[i]].get('name', '') if i in g.par else None; pw = W1[pn] if pn in W1 else (g.world(g.par[i]) if i in g.par else np.eye(4))
        loc = np.linalg.inv(pw) @ W1[n]; old = G['nodes'][i].get('translation', [0, 0, 0]); new = loc[:3, 3]
        G['nodes'][i]['translation'] = [float(v) for v in new]
        for an in G.get('animations', []):
            for ch in an['channels']:
                if ch['target'].get('node') == i and ch['target']['path'] == 'translation':
                    smp = an['samplers'][ch['sampler']]; T, _, _ = g.acc(smp['output']); g.put(smp['output'], T + (new - np.array(old)))
    IB, _, _ = g.acc(skin['inverseBindMatrices']); IB = IB.reshape(-1, 4, 4).transpose(0, 2, 1).copy()
    for n in moved: IB[ix[n]] = np.linalg.inv(W1[n])
    g.put(skin['inverseBindMatrices'], IB.transpose(0, 2, 1).reshape(-1, 16))
    tot = 0; ipv = ix['pelvis']
    for p, P, Jn, Wt in prims:
        Jn = Jn.copy(); Wt = Wt.copy(); ch = False
        for s in 'lr':
            K, A = W1['calf_' + s][:3, 3], W1['foot_' + s][:3, 3]; ic, it, ifo = ix['calf_' + s], ix['thigh_' + s], ix['foot_' + s]
            ab = A - K; u = np.clip(((P - K) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(P - (K + np.outer(u, ab)), axis=1)
            legw = ((Wt * np.isin(Jn, [ic, it, ifo])).sum(1))
            sel = np.where((d < 0.045 * H) & (P[:, 1] < K[1]) & (P[:, 1] > A[1]) & (legw > 0.2))[0]
            f = np.clip((K[1] - P[sel, 1]) / (0.06 * H), 0, 1)   # 0 at the knee .. 1 a little below it
            for r, v in enumerate(sel):
                w = {int(j): float(x) for j, x in zip(Jn[v], Wt[v]) if x > 0}; mv = (w.pop(ipv, 0) + w.pop(it, 0)) * f[r]
                if mv < 1e-3: continue
                rest = {int(j): float(x) for j, x in zip(Jn[v], Wt[v]) if x > 0}; rest[ipv] = rest.get(ipv, 0) * (1 - f[r]); rest[it] = rest.get(it, 0) * (1 - f[r]); rest[ic] = rest.get(ic, 0) + mv
                top = sorted(((j, x) for j, x in rest.items() if x > 1e-4), key=lambda kv: -kv[1])[:4]; sw = sum(x for _, x in top)
                Jn[v] = [j for j, _ in top] + [0] * (4 - len(top)); Wt[v] = [x / sw for _, x in top] + [0] * (4 - len(top)); tot += 1; ch = True
        if ch:
            a = p['attributes']; wt = G['accessors'][a['WEIGHTS_0']]['componentType']; g.put(a['JOINTS_0'], Jn)
            if wt == 5126: g.put(a['WEIGHTS_0'], Wt)
            else: mx = 255 if wt == 5121 else 65535; q = np.round(Wt * mx); q[np.arange(len(q)), q.argmax(1)] += mx - q.sum(1); g.put(a['WEIGHTS_0'], q)
    g.save(); print(f'  {cid}: moved {len(newpos)} knees, re-weighted {tot} shin vertices'); return len(newpos)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--knee':
        for cid in [x for x in a[1:] if not x.startswith('--')]: knee(cid, '--dry' in a)
        sys.exit()
    if a and a[0] == '--handmix':
        M = json.load(open(os.path.join(HERE, 'models.json'))); dry = '--dry' in a; ids = [x for x in a[1:] if not x.startswith('--')] or [k for k, v in M.items() if isinstance(v, dict) and v.get('kind') == 'humanoid' and not k.startswith('t_')]
        for cid in ids:
            try: n = handmix(cid, dry)
            except Exception as e: print(cid, 'error', e); continue
            if n: print(cid, 'fixed' if not dry else 'would fix', n)
        sys.exit()
    if a and a[0] == '--clean':   # the whole post-rig weight clean-up, in order
        for cid in [x for x in a[1:] if not x.startswith('--')]:
            print(cid, 'handmix', handmix(cid), 'strays', strays(cid), 'islands', islands(cid), 'sanitize', sanitize(cid), 'cut', cut(cid))
        sys.exit()
    if a and a[0] == '--cut':
        for cid in [x for x in a[1:] if not x.startswith('--')]: print(cid, cut(cid, '--dry' in a))
        sys.exit()
    if a and a[0] == '--conflicts':
        dry = '--dry' in a
        for cid in [x for x in a[1:] if not x.startswith('--')]:
            n = conflicts(cid, dry); print(cid, ('would fix' if dry else 'fixed') if n else 'clean', n)
        sys.exit()
    if a and a[0] == '--sanitize':
        dry = '--dry' in a
        for cid in [x for x in a[1:] if not x.startswith('--')]:
            n = sanitize(cid, dry); print(cid, ('would fix' if dry else 'fixed') if n else 'clean', n)
        sys.exit()
    if a and a[0] == '--islands':
        dry = '--dry' in a
        for cid in [x for x in a[1:] if not x.startswith('--')]:
            n = islands(cid, dry); print(cid, ('would fix' if dry else 'fixed') if n else 'clean', n)
        sys.exit()
    if a and a[0] == '--strays':
        M = json.load(open(os.path.join(HERE, 'models.json'))); dry = '--dry' in a; ids = [x for x in a[1:] if not x.startswith('--')] or [k for k, v in M.items() if isinstance(v, dict) and v.get('kind') == 'humanoid' and not k.startswith('t_')]
        for cid in ids:
            try: n = strays(cid, dry)
            except Exception as e: print(cid, 'error', e); continue
            if n: print(cid, 'fixed' if not dry else 'would fix', n)
        sys.exit()
    if a and a[0] == '--check':
        M = json.load(open(os.path.join(HERE, 'models.json'))); ids = a[1:] or [k for k, v in M.items() if isinstance(v, dict) and v.get('kind') == 'humanoid']
        for cid in ids:
            try: r = analyse(cid)
            except Exception as e: print(cid, 'error', e); continue
            if not r: continue
            bad = any(v['mesh_reach'] > 0.12 or v['arm_len'] < 0.1 for v in r.values())
            print(('BAD ' if bad else 'ok  ') + cid, ' '.join(f"{s}: arm {v['arm_len']:.2f} reach {v['mesh_reach']:.2f} low {v['low']:.2f}" for s, v in r.items()))
    else:
        dry = '--dry' in a
        for cid in [x for x in a if not x.startswith('--')]: fix(cid, dry, '--keep-joints' in a)
