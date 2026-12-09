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


def fix(cid, dry=False):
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
        print(f'{cid} {s}: arm {Lr / H:.2f} x height, elbow {np.round(E, 3)} wrist {np.round(Wr, 3)} (was {np.round(W0["lowerarm_" + s][:3, 3], 3)} {np.round(W0["hand_" + s][:3, 3], 3)})')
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


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--handmix':
        M = json.load(open(os.path.join(HERE, 'models.json'))); dry = '--dry' in a; ids = [x for x in a[1:] if not x.startswith('--')] or [k for k, v in M.items() if isinstance(v, dict) and v.get('kind') == 'humanoid' and not k.startswith('t_')]
        for cid in ids:
            try: n = handmix(cid, dry)
            except Exception as e: print(cid, 'error', e); continue
            if n: print(cid, 'fixed' if not dry else 'would fix', n)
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
        for cid in [x for x in a if not x.startswith('--')]: fix(cid, dry)
