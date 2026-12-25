"""Secondary motion for humanoids: extra bone chains for loose cloth and hair, weighted on top of the body weights, and a
damped-spring follow-through baked into every clip (keyframes only, nothing runs in the game).

  skirt  : 6 vertical chains (2-3 bones) around the hips from the pelvis down to the hem (robes, dresses, tassets)
  hair   : one 4-bone chain from the head down a ponytail / braid / hood tail hanging behind the head and back
  sleeve : a 2-bone chain off each forearm down the hanging part of a wide sleeve

Each chain joint follows a TARGET: where the body weights alone would carry that point in this frame (so the cloth still goes
with the legs/arms/head and nothing tears). The simulation adds lag, overshoot and settle on top: per joint a damped spring
towards the target, joint distances kept, skirt joints pushed out of a capsule around each thigh, hair out of the back.
Loops (idle, walk) are simulated for 3 cycles and the last one is baked, so they wrap seamlessly.
Vertices of the loose part are blended from the body weights to the chain (body/leg weights stay as they were elsewhere).
All positions are Blender world space (front = -Y, up = +Z), H = figure height."""
import numpy as np
from mathutils import Matrix, Vector
from scipy.spatial import cKDTree

# spring per chain kind: frequency (Hz), damping ratio, tip softening, amplification of the lag (2-D readability)
PARAM = {'skirt': (4.0, 0.35, 0.3, 1.75), 'hair': (3.0, 0.25, 0.35, 1.9), 'sleeve': (3.5, 0.3, 0.3, 1.7),
         'cape': (2.6, 0.5, 0.4, 1.0),
         'mane': (3.5, 0.35, 0.3, 1.5), 'tail': (3.5, 0.45, 0.3, 1.1), 'ear': (4.0, 0.3, 0.3, 1.6)}   # quadrupeds (autorig.quad_sway)   # (freq Hz, damping, softness, lag amplification: exaggerated so it reads in 192 px sprites)
# most a chain bone may swing away from where the body would carry it (deg): big spins flare, but stay cloth-like
MAXANG = {'cape': 38, 'robe': 60, 'skirt': 38, 'hair': 60, 'sleeve': 45, 'mane': 25, 'tail': 28, 'ear': 35}


def _smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def _seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def _resample(pts, k):
    """polyline -> k+1 evenly spaced points"""
    pts = np.asarray(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, d[-1], k + 1); return np.stack([np.interp(s, d, pts[:, i]) for i in range(3)], 1)


def _intervals(v, gap):
    v = np.sort(v); cut = np.where(np.diff(v) > gap)[0]; out = []; s = 0
    for c in list(cut) + [len(v) - 1]: out.append((v[s], v[c])); s = c + 1
    return out


# ------------------------------------------------------------------------------------------------ detection
def detect(V, J, info, H, want, log):
    """V: dense surface samples. Returns chain specs {name, kind, parent, pts (joints), select(P)->(m, Wchain builder data)}"""
    J = {k: np.array(v, float) for k, v in J.items()}; x, y, z = V.T; chains = []
    cz = info['crotch'] * H; ap = info['armpit'] * H
    # --- skirt: cloth hanging around the hips, away from the legs
    if 'skirt' in want:
        ztop = cz + 0.05 * H; zhem = info['hem'] * H if info.get('skirt') else None
        legs = [(J['thigh_' + s], J['calf_' + s], J['foot_' + s]) for s in 'lr']
        dl = np.min([np.minimum(_seg_dist(V, a, b), _seg_dist(V, b, c)) for a, b, c in legs], 0)
        loose = (z < ztop) & (z > 0.05 * H) & (dl > 0.07 * H) & (np.abs(x) < 0.25 * H)
        if zhem is None and loose.sum() > 0.01 * len(V): zhem = np.percentile(z[loose], 2)
        if zhem is not None and loose.sum() > 0.004 * len(V) and ztop - zhem > 0.08 * H:
            zhem = max(zhem, 0.04 * H); nb = 3 if ztop - zhem > 0.25 * H else 2
            yc = J['pelvis'][1]; ang = np.arctan2(x, -(y - yc))   # 0 = front, +pi/2 = the character's left (+X)
            band = (z < ztop + 0.03 * H) & (z > zhem - 0.02 * H) & (np.abs(x) < 0.3 * H)
            NC = 8 if info.get('robe_phys') else 6   # robe cloth: 8 chains incl. straight front/back, where the striding thighs push (between 6 they poked through)
            for c in range(NC):
                th = np.deg2rad(45 * c if NC == 8 else 30 + 60 * c); sec = band & (np.abs(np.angle(np.exp(1j * (ang - th)))) < np.deg2rad(22 if NC == 6 else 18)); pts = []
                for zz in np.linspace(ztop, zhem, nb + 1):
                    k = sec & (np.abs(z - zz) < 0.025 * H); r = np.percentile(np.hypot(x[k], y[k] - yc), 90) if k.sum() > 5 else 0.12 * H
                    pts.append([r * np.sin(th), yc - r * np.cos(th), zz])
                chains.append({'name': 'sway_skirt_%d' % c, 'kind': 'skirt', 'parent': 'pelvis', 'pts': np.array(pts), 'th': th})
            log('secondary: skirt, %d chains x %d bones, hips %.2f -> hem %.2f (x height)' % (NC, nb, ztop / H, zhem / H))
            info['sway_skirt'] = (ztop, zhem, yc)
    # --- hair: a piece hanging behind the head, separated from the head/back by a gap, followed down while it stays separate
    if 'hair' in want:
        runs = []; pts = []; lo = []; miss = 0
        for zz in np.arange(J['headtop'][2] - 0.02 * H, 0.35 * H, -0.01 * H):
            k = (np.abs(z - zz) < 0.006 * H) & (np.abs(x) < 0.1 * H)
            iv = _intervals(y[k], 0.012 * H) if k.sum() > 5 else []
            hit = None
            if len(iv) > 1 and iv[-1][1] - iv[-1][0] < 0.12 * H and (not pts or abs((iv[-1][0] + iv[-1][1]) / 2 - pts[-1][1]) < 0.05 * H): hit = iv[-1]
            if hit is None:
                miss += 1
                if pts and miss > 2: runs.append((pts, lo)); pts = []; lo = []
                continue
            miss = 0; kk = k & (y >= hit[0]); pts.append([x[kk].mean(), (hit[0] + hit[1]) / 2, zz]); lo.append((zz, hit[0]))
        if pts: runs.append((pts, lo))
        runs = [r for r in runs if r[0][0][2] > info['shoulder_z'] * H]   # must start at head/neck height
        pts, lo = max(runs, key=lambda r: r[0][0][2] - r[0][-1][2]) if runs else ([], [])
        if len(pts) >= 6 and pts[0][2] - pts[-1][2] > 0.08 * H:
            P = np.array(pts); root = P[0] + np.array([0, -0.01 * H, 0.02 * H])
            chains.append({'name': 'sway_hair', 'kind': 'hair', 'parent': 'Head', 'pts': _resample(np.vstack([root, P]), 4), 'lo': np.array(lo)})
            log('secondary: hair, 4-bone chain %.2f -> %.2f (x height)' % (root[2] / H, P[-1][2] / H))
        else: log('secondary: no hair hanging behind the head found')
    # --- sleeves: cloth hanging well below the forearm
    if 'sleeve' in want:
        for s, sg in (('l', 1), ('r', -1)):
            e, w = J['lowerarm_' + s], J['hand_' + s]; ax = (w - e) / np.linalg.norm(w - e)
            k = (x * sg > ap + 0.04 * H) & (x * sg < w[0] * sg + 0.02 * H) & (z > max(e[2] - 0.3 * H, cz + 0.1 * H))   # not the cloth at the hips
            t = (V[k] - e) @ ax; on = V[k] - (e + t[:, None] * ax); drop = -on[:, 2]
            hang = (drop > 0.06 * H) & (drop < 0.3 * H)
            if hang.sum() < 50: log('secondary: no wide %s sleeve' % s); continue
            Pk = V[k][hang]; xs = np.percentile(Pk[:, 0] * sg, 50) * sg; tip = Pk[np.argmax(drop[hang])]
            near = Pk[np.abs(Pk[:, 0] - xs) < 0.04 * H]; low = near[near[:, 2] < np.percentile(near[:, 2], 15)].mean(0) if len(near) > 20 else tip
            ts = (np.array([xs, 0, 0]) - e)[0] / max(ax[0], 1e-6) if abs(ax[0]) > 0.3 else 0.5 * np.linalg.norm(w - e)
            root = e + np.clip(ts, 0, np.linalg.norm(w - e)) * ax
            mid = (root + low) / 2 + np.array([0, 0, 0])
            chains.append({'name': 'sway_sleeve_' + s, 'kind': 'sleeve', 'parent': 'lowerarm_' + s, 'pts': np.array([root, mid, low]), 'side': sg, 'e': e, 'ax': ax})
            log('secondary: %s sleeve, 2-bone chain hanging %.2f (x height) below the forearm' % (s, (root[2] - low[2]) / H))
    return chains


def cape_chains(P, info, H, log, NC=5, nb=4):
    """--cape-sway: the cape vertices (info['cape_f'], from --back-wings ...,1) on NC chains of nb bones hanging off the chest,
    spread across the cape's width at every height (the cape flares towards the hem)"""
    f = info['cape_f']; C = P[f > 0.5]
    if len(C) < 40: log('secondary: no cape vertices'); return []
    ztop, zhem = np.percentile(C[:, 2], 99), np.percentile(C[:, 2], 1); zs = np.linspace(ztop, zhem, nb + 1); lo = []; hi = []; ys = []
    for zz in zs:
        k = np.abs(C[:, 2] - zz) < 0.04 * H
        if k.sum() < 8: k = np.argsort(np.abs(C[:, 2] - zz))[:30]
        B = C[k]; a, b = np.percentile(B[:, 0], 3), np.percentile(B[:, 0], 97); lo.append(a); hi.append(b); row = []
        for c in range(NC):
            xc = a + (b - a) * c / (NC - 1); kk = np.abs(B[:, 0] - xc) < 0.05 * H; row.append(np.median(B[kk, 1]) if kk.sum() > 3 else np.median(B[:, 1]))
        ys.append(row)
    lo, hi, ys = np.array(lo), np.array(hi), np.array(ys); info['sway_cape'] = (zs, lo, hi); out = []
    for c in range(NC):
        pts = np.stack([lo + (hi - lo) * c / (NC - 1), ys[:, c], zs], 1)
        out.append({'name': 'sway_cape_%d' % c, 'kind': 'cape', 'parent': 'spine_03', 'pts': pts, 'col': c, 'hang': 0.8, 'hangbone': 'spine_03'})
    log('secondary: cape, %d chains x %d bones, %.2f -> %.2f (x height), %d vertices' % (NC, nb, ztop / H, zhem / H, len(C)))
    return out


# ------------------------------------------------------------------------------------------------ armature + weights
def add_bones(arm, chains, bpy):
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
    for c in chains:
        c['bones'] = []; par = eb[c['parent']]
        for i in range(len(c['pts']) - 1):
            n = '%s_%02d' % (c['name'], i + 1); b = eb.new(n); b.head = Vector(c['pts'][i]); b.tail = Vector(c['pts'][i + 1]); b.roll = 0
            b.parent = par; b.use_connect = False; par = b; c['bones'].append(n)
    bpy.ops.object.mode_set(mode='OBJECT')
    for c in chains:
        for n in c['bones']: arm.data.bones[n].use_deform = True


def _along(P, pts):
    """continuous position along a polyline (0 = root joint, k = last joint) and distance to it"""
    best_s = np.zeros(len(P)); best_d = np.full(len(P), 1e9)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]; ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
        m = d < best_d; best_d[m] = d[m]; best_s[m] = i + t[m]
    return best_s, best_d


def _hats(s, k):
    """weights over [base, bone1..bonek] for position s in [0,k]: base at the root, bone i centred on its segment (tip bone to the end)"""
    c = np.r_[0.0, np.arange(k) + 0.6]; c[-1] = min(c[-1], k - 0.25)
    W = np.maximum(0, 1 - np.abs(s[:, None] - c[None, :]) / 0.75); W[:, -1] = np.where(s > c[-1], 1.0, W[:, -1])
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def weights(P, J, info, H, chains, names, W):
    """blend the loose vertices from the body weights W (columns = names) to the chains. Returns new W and names."""
    J = {k: np.array(v, float) for k, v in J.items()}; x, y, z = P.T; new = [b for c in chains for b in c['bones']]
    names2 = names + new; W2 = np.hstack([W, np.zeros((len(P), len(new)))]); col = {n: i for i, n in enumerate(names2)}
    out = W2.copy()
    sk = [c for c in chains if c['kind'] == 'skirt']
    if sk:
        ztop, zhem, yc = info['sway_skirt']; legs = [(J['thigh_' + s], J['calf_' + s], J['foot_' + s]) for s in 'lr']
        dl = np.min([np.minimum(_seg_dist(P, a, b), _seg_dist(P, b, c)) for a, b, c in legs], 0)
        lp = (0.028 * H, 0.04 * H) if info.get('robe_phys') else (0.05 * H, 0.035 * H)   # --robe-phys: all the robe is cloth, only what wraps the leg itself stays on it
        mh = _smooth((z - (zhem - 0.04 * H)) / (0.02 * H))
        if info.get('robe_phys'):   # coat tails hanging below the hem, well clear of the boots: cloth too (on the calves they were drawn into spikes between the legs)
            df = np.min([_seg_dist(P, J['foot_' + s_], J.get('ball_leaf_' + s_, J['ball_' + s_])) for s_ in 'lr'], 0)
            mh = np.maximum(mh, _smooth((np.minimum(dl, df) - 0.065 * H) / (0.02 * H)) * _smooth((z - 0.035 * H) / (0.015 * H)))
        m = _smooth((dl - lp[0]) / lp[1]) * _smooth((ztop - z) / (0.06 * H)) * mh * (np.abs(x) < 0.3 * H)
        if info.get('cloth_leg') is not None:   # --cloth-split: cloth is what hangs from the belt, by connectivity (autorig.leg_mask), not by distance from the leg
            m = (~np.asarray(info['cloth_leg'], bool)) * _smooth((ztop - z) / (0.06 * H)) * (np.abs(x) < 0.3 * H) * (z > 0.035 * H)
        if all(k in J for k in ('lowerarm_l', 'hand_l', 'tip_l', 'lowerarm_r', 'hand_r', 'tip_r')):   # hands hanging at hip height (long A-pose arms) are not skirt
            da = np.min([np.minimum(_seg_dist(P, J['lowerarm_' + s], J['hand_' + s]), _seg_dist(P, J['hand_' + s], J['tip_' + s])) for s in 'lr'], 0)
            m = m * _smooth((da - 0.03 * H) / (0.02 * H))
        ang = np.arctan2(x, -(y - yc)); ths = np.array([c['th'] for c in sk])
        k = len(sk[0]['bones']); s = np.clip((ztop - z) / (ztop - zhem) * k, 0, k + 0.5); hat = _hats(s, k)
        dth = np.angle(np.exp(1j * (ang[:, None] - ths[None, :]))); wa = np.maximum(0, 1 - np.abs(dth) / np.deg2rad(360 / len(sk))); wa /= np.maximum(wa.sum(1, keepdims=True), 1e-9)
        Wc = W2 * hat[:, :1]
        for ci, c in enumerate(sk):
            for bi, b in enumerate(c['bones']): Wc[:, col[b]] += wa[:, ci] * hat[:, bi + 1]
        out = out * (1 - m[:, None]) + Wc * m[:, None]
    cp = [c for c in chains if c['kind'] == 'cape']
    if cp:   # cape: along the height by bone, across the width by chain; the top edge stays on the body weights
        zs, lo, hi = info['sway_cape']; k = len(cp[0]['bones']); m = np.asarray(info['cape_f'], float)
        s = np.clip((zs[0] - z) / (zs[0] - zs[-1]) * k, 0, k + 0.5); hat = _hats(s, k)
        a = np.interp(z, zs[::-1], lo[::-1]); b = np.interp(z, zs[::-1], hi[::-1]); uu = np.clip((x - a) / np.maximum(b - a, 1e-6), 0, 1) * (len(cp) - 1)
        Wc = W2 * hat[:, :1]
        for ci, c in enumerate(cp):
            wa = np.maximum(0, 1 - np.abs(uu - ci))
            for bi, bn in enumerate(c['bones']): Wc[:, col[bn]] += wa * hat[:, bi + 1]
        out = out * (1 - m[:, None]) + Wc * m[:, None]
    for c in chains:
        if c['kind'] == 'hair':
            s, d = _along(P, c['pts']); lo = c['lo']; ylo = np.interp(z, lo[::-1, 0], lo[::-1, 1], left=np.inf, right=lo[0, 1])
            m = (y > ylo - 0.004 * H) & (np.abs(x) < 0.12 * H) & (d < 0.08 * H) & (z < c['pts'][0][2] + 0.04 * H)
            m = m * _smooth(s / 0.4); hat = _hats(s, len(c['bones']))
        elif c['kind'] == 'sleeve':
            e, ax, sg = c['e'], c['ax'], c['side']; t = (P - e) @ ax; on = P - (e + t[:, None] * ax); drop = -on[:, 2]
            hang = c['pts'][0][2] - c['pts'][-1][2]
            m = _smooth((drop - 0.035 * H) / (0.04 * H)) * (x * sg > info['armpit'] * H + 0.04 * H) * (z > c['pts'][-1][2] - 0.04 * H) * (drop < hang + 0.05 * H) * (z > e[2] - 0.3 * H)
            sd = 'l' if sg > 0 else 'r'   # a sleeve hangs close under its own forearm: coat panels beside a hanging hand are not sleeve (shadow_assassin's coat fanned out)
            if all(k in J for k in ('lowerarm_' + sd, 'hand_' + sd)): m = m * _smooth((0.12 * H - _seg_dist(P, J['lowerarm_' + sd], J['hand_' + sd])) / (0.02 * H))
            s = np.clip((c['pts'][0][2] - z) / (c['pts'][0][2] - c['pts'][-1][2]) * len(c['bones']), 0, len(c['bones']) + 0.5); hat = _hats(s, len(c['bones']))
        elif 'mask' in c:   # quadruped chains: the caller picked the vertices
            m = c['mask']; s, d = _along(P, c['pts']); hat = _hats(s, len(c['bones']))
        else: continue
        if c['kind'] == 'sleeve': Wc = np.zeros_like(W2); Wc[:, col[c['parent']]] = hat[:, 0]
        else: Wc = W2 * hat[:, :1]
        for bi, b in enumerate(c['bones']): Wc[:, col[b]] += hat[:, bi + 1]
        mm = np.asarray(m, float)[:, None]; out = out * (1 - mm) + Wc * mm
    return out, names2


# ------------------------------------------------------------------------------------------------ simulation + bake
def anchors(P, W, names, chains):
    """body weights at each chain joint (mean over the nearest vertices) -> where the body alone would carry the joint"""
    tree = cKDTree(P)
    for c in chains:
        A = []
        if c['kind'] in ('hair', 'sleeve', 'cape'):   # carried rigidly by the head / forearm (sleeves never pulled towards the torso); a cape by the chest, then hung plumb
            w = np.zeros(len(names)); w[names.index(c['parent'])] = 1; c['anchor'] = np.array([w] * len(c['pts'])); continue
        for p in c['pts']:
            d, i = tree.query(p, k=16); w = W[i].mean(0); w[w < 0.02] = 0; A.append(w / max(w.sum(), 1e-9))
        c['anchor'] = np.array(A)
        if c.get('phys'):   # robe cloth (--robe-phys): hangs from the pelvis, half led by the legs it is worn over; the legs push the rest
            c['hang'] = 0.25   # half of the target: hanging straight down under the waist (gravity), see simulate()
    return [n for n in names]


def _limit(X, tg, j, amax):
    """turn bone j-1 -> j back towards its target direction if it swings further than amax (radians), keeping its length"""
    d = X[j] - X[j - 1]; t = tg[j] - tg[j - 1]; ln = np.linalg.norm(d); lt = np.linalg.norm(t)
    if ln < 1e-9 or lt < 1e-9: return
    du = d / ln; tu = t / lt; c = np.clip(du @ tu, -1, 1); a = np.arccos(c)
    if a <= amax: return
    w = du - c * tu; w /= max(np.linalg.norm(w), 1e-9); X[j] = X[j - 1] + (np.cos(amax) * tu + np.sin(amax) * w) * ln


def _push(X, j, caps, r):
    """push joint j out of every leg capsule (radius r)"""
    for a_, b_ in caps:
        ab = b_ - a_; t = np.clip((X[j] - a_) @ ab / (ab @ ab), 0, 1); q = a_ + t * ab; d = X[j] - q; dn = np.linalg.norm(d)
        if dn < r: X[j] = q + d / max(dn, 1e-9) * r


def pose_mats(arm, bones, R, T):
    """armature-space matrices of every bone for one frame (same rules as autorig.bake)"""
    Pm = {}
    for b in bones:
        rest = b.matrix_local; base = Pm[b.parent.name] @ (b.parent.matrix_local.inverted() @ rest) if b.parent else rest.copy()
        head = Vector(T[b.name]) if b.name in T else base.translation; r = R.get(b.name, base.to_3x3().normalized())
        Pm[b.name] = Matrix.Translation(head) @ r.to_4x4()
    return Pm


def simulate(arm, chains, names, n, pf, loop, fps, H, J, bones):
    """returns pf2(i) = pf(i) + the chain bones' rotations/heads"""
    J = {k: np.array(v, float) for k, v in J.items()}
    rest = {b.name: b.matrix_local.copy() for b in bones}; restI = {k: v.inverted() for k, v in rest.items()}
    frames = [pf(i) for i in range(n + 1)]; TG = []; RB = []; CAP = []
    for R, T, S in frames:
        Pm = pose_mats(arm, bones, R, T); D = {k: np.array(Pm[k] @ restI[k]) for k in names}
        Ds = np.stack([D[k] for k in names]); tg = []; rb = []
        for c in chains:
            M = np.einsum('jb,bxy->jxy', c['anchor'], Ds); p = np.c_[c['pts'], np.ones(len(c['pts']))]
            t_ = np.einsum('jxy,jy->jx', M, p)[:, :3]
            if c.get('hang'):   # robe: cloth hangs plumb from the waist; a pelvis tipped forward does not swing the hem back (only its turn and travel carry it)
                hb = c.get('hangbone', 'pelvis'); Dp = D[hb]; f = Dp[:3, :3] @ np.array([0, -1.0, 0]); yaw = np.arctan2(f[0], -f[1]); cy, sy = np.cos(yaw), np.sin(yaw)
                Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]); o = Dp[:3, :3] @ J[hb] + Dp[:3, 3]
                hg = (c['pts'] - J[hb]) @ Rz.T + o; hg += t_[0] - hg[0]; hw = c['hang'] * float(np.clip(((Dp[:3, :3] @ np.array([0, 0, 1.0]))[2] - 0.55) / 0.35, 0, 1))
                if c['kind'] == 'cape':   # bowing forward (a chop): the cape lies on the back; a plumb line from the shoulders would drop it through the hips and legs
                    upv = Dp[:3, :3] @ np.array([0, 0, 1.0]); fh = np.array([f[0], f[1], 0.0]); fh /= max(np.linalg.norm(fh), 1e-9); hw *= float(np.clip(1 - (upv @ fh) / 0.3, 0, 1))
                t_ = (1 - hw) * t_ + hw * hg   # lying down (death): no plumb line, the robe lies on the legs
            if c['kind'] == 'cape':   # the ground: a cape behind the back of someone lying down (death) lies flat on the floor under them, not through it
                FL = 0.025 * H
                for j in range(1, len(t_)):
                    if t_[j, 2] < FL:
                        ln = np.linalg.norm(c['pts'][j] - c['pts'][j - 1]); dz = min(FL - t_[j - 1, 2], 0.0) if t_[j - 1, 2] >= FL else 0.0; d = t_[j] - t_[j - 1]; d[2] = 0
                        hl = np.sqrt(max(ln * ln - dz * dz, 1e-9)); dn = np.linalg.norm(d); d = d / dn if dn > 1e-6 else np.array([0, 1.0, 0])
                        sh = t_[j - 1] + d * hl + np.array([0, 0, dz]) - t_[j]; sh[2] = max(t_[j - 1, 2], FL) + dz - t_[j, 2]; t_[j:] += sh
            tg.append(t_); u, _, vt = np.linalg.svd(M[0, :3, :3]); rb.append(u @ vt)
        TG.append(tg); RB.append(rb)
        cap = [(np.array(Pm['thigh_' + s].translation), np.array(Pm['calf_' + s].translation)) for s in 'lr']
        cap.append((np.array(Pm['pelvis'].translation), np.array(Pm['spine_03'].translation)))
        cap += [(np.array(Pm['calf_' + s].translation), np.array(Pm['foot_' + s].translation)) for s in 'lr']
        CAP.append(cap)
    sub = 4; dt = 1.0 / fps / sub; nfr = n if loop else n + 1; cycles = 3 if loop else 1
    X = [tg.copy() for tg in TG[0]]; Vv = [np.zeros_like(t) for t in TG[0]]; out = [None] * (n + 1)
    L = [np.linalg.norm(np.diff(c['pts'], axis=0), axis=1) for c in chains]
    restd = [None] * len(chains)
    for ci, c in enumerate(chains):   # rest distance of hair joints from the spine line (the back): keep at least 80 % of it
        if c['kind'] == 'hair': a, b = J['pelvis'], J['spine_03'] + (J['neck_01'] - J['spine_03']) * 0.5; restd[ci] = 0.8 * _seg_dist(c['pts'], a, b)
    CRD = {}
    for ci, c in enumerate(chains):   # cape joints keep 90 % of their rest distance from the trunk and each leg
        if c['kind'] == 'cape':
            segs = [('pelvis', 'spine_03'), ('thigh_l', 'calf_l'), ('thigh_r', 'calf_r'), ('calf_l', 'foot_l'), ('calf_r', 'foot_r')]
            CRD[ci] = [0.9 * _seg_dist(c['pts'], J[a_], J[b_]) for a_, b_ in segs]
    rth = 0.055 * H; RTH = []
    for c in chains:   # thigh capsule radius per skirt joint: never more than the joint's own rest distance (no push at rest)
        if c['kind'] != 'skirt': RTH.append(None); continue
        if c.get('phys'):   # legs (thigh + shin) as capsules of the leg's own girth, never more than the joint's rest distance
            rd = np.min([np.minimum(_seg_dist(c['pts'], J['thigh_' + s], J['calf_' + s]), _seg_dist(c['pts'], J['calf_' + s], J['foot_' + s])) for s in 'lr'], 0)
            RTH.append(np.minimum(0.04 * H, 0.95 * rd)); continue
        rd = np.min([_seg_dist(c['pts'], J['thigh_' + s], J['calf_' + s]) for s in 'lr'], 0); RTH.append(np.minimum(rth, 0.95 * rd))
    for cyc in range(cycles):
        for f in range(nfr):
            g = (f + 1) % n if loop else min(f + 1, n)
            for s_ in range(sub):
                u = (s_ + 1) / sub
                for ci, c in enumerate(chains):
                    fq, zeta, soft, _ = PARAM[c['kind']]; tg = TG[f][ci] * (1 - u) + TG[g][ci] * u; k = len(tg)
                    w0 = 2 * np.pi * fq * (1 - soft * np.arange(k) / max(k - 1, 1))[:, None]
                    a = w0 * w0 * (tg - X[ci]) - 2 * zeta * w0 * Vv[ci]; Vv[ci] = Vv[ci] + a * dt; Xn = X[ci] + Vv[ci] * dt
                    Xn[0] = tg[0]
                    cap = CAP[f] if u < 0.5 else CAP[g]
                    for j in range(1, k):
                        if c.get('phys'): legs_ = cap[:2] + cap[3:5]; _push(Xn, j, legs_, RTH[ci][j])
                        elif c['kind'] == 'skirt':
                            for a_, b_ in cap[:2]:   # outside each thigh
                                ab = b_ - a_; t = np.clip((Xn[j] - a_) @ ab / (ab @ ab), 0, 1); q = a_ + t * ab; d = Xn[j] - q; dn = np.linalg.norm(d)
                                if dn < RTH[ci][j]: Xn[j] = q + d / max(dn, 1e-9) * RTH[ci][j]
                        if c['kind'] == 'cape':
                            for si, (a_, b_) in enumerate([cap[2], cap[0], cap[1], cap[3], cap[4]]):
                                ab = b_ - a_; t = np.clip((Xn[j] - a_) @ ab / (ab @ ab), 0, 1); q = a_ + t * ab; d = Xn[j] - q; dn = np.linalg.norm(d); r_ = min(CRD[ci][si][j], 0.2 * H)
                                if dn < r_: Xn[j] = q + d / max(dn, 1e-9) * r_
                        if c['kind'] == 'hair':
                            a_, b_ = cap[2]; ab = b_ - a_; t = np.clip((Xn[j] - a_) @ ab / (ab @ ab), 0, 1); q = a_ + t * ab; d = Xn[j] - q; dn = np.linalg.norm(d)
                            if dn < restd[ci][j]: Xn[j] = q + d / max(dn, 1e-9) * restd[ci][j]
                        if c['kind'] == 'cape' and Xn[j][2] < 0.025 * H: Xn[j][2] = 0.025 * H
                        dv = Xn[j] - Xn[j - 1]; Xn[j] = Xn[j - 1] + dv / max(np.linalg.norm(dv), 1e-9) * L[ci][j - 1]   # keep the rest lengths
                        _limit(Xn, tg, j, np.deg2rad(MAXANG['robe' if c.get('phys') else c['kind']]))
                        if c.get('phys'):   # the leg wins over the swing limit: cloth goes round the knee, never through it
                            _push(Xn, j, legs_, RTH[ci][j]); dv = Xn[j] - Xn[j - 1]; Xn[j] = Xn[j - 1] + dv / max(np.linalg.norm(dv), 1e-9) * L[ci][j - 1]
                    Vv[ci] = (Xn - X[ci]) / dt * 0.999 + 0 * Vv[ci]; X[ci] = Xn
            if cyc == cycles - 1: out[g if loop else min(f + 1, n)] = [x.copy() for x in X]
        if not loop: out[0] = [t.copy() for t in TG[0]]
    if loop: out[0] = out[n] if out[n] is not None else out[0]; out[n] = out[0]
    import os
    if os.environ.get('SWAYDBG'):
        for ci, c in enumerate(chains):
            dev = max(np.linalg.norm(out[i][ci] - TG[i][ci], axis=1).max() for i in range(n + 1)); mv = max(np.linalg.norm(TG[i][ci] - TG[0][ci], axis=1).max() for i in range(n + 1))
            print('  sway dbg', c['name'], 'n', n, 'loop', loop, 'max lag %.3f  max target move %.3f' % (dev / H, mv / H))
    # amplify the lag a little for the 2-D frames (keeps the target's lengths roughly), then to bone rotations
    res = []
    for i in range(n + 1):
        Rc = {}; Tc = {}
        for ci, c in enumerate(chains):
            amp = 0 if os.environ.get('SWAYZERO') else 1.0 if c.get('phys') else PARAM[c['kind']][3]; tg = TG[i][ci]; X = tg + (out[i][ci] - tg) * amp
            if c['kind'] == 'cape':   # cloth ripple running down to the hem (whole waves per loop, so loops wrap); out along the chest's back direction
                wv = max(1, round(n / 28)) if loop else n / 28.0; kk = len(X) - 1; bk = RB[i][ci] @ np.array([0, 1.0, 0]); bk[2] = 0; sd = np.array([bk[1], -bk[0], 0])
                for j in range(1, kk + 1):
                    ph = 2 * np.pi * wv * i / n - 1.3 * j + 0.9 * c['col']; e = (j / kk) ** 1.4
                    X[j] = X[j] + bk * (0.022 * H * e * np.sin(ph)) + sd * (0.012 * H * e * np.sin(ph * 1.0 + 1.7))
            for j in range(1, len(X)):
                dv = X[j] - X[j - 1]; X[j] = X[j - 1] + dv / max(np.linalg.norm(dv), 1e-9) * L[ci][j - 1]; _limit(X, tg, j, np.deg2rad(MAXANG['robe' if c.get('phys') else c['kind']]))
                if c.get('phys'): _push(X, j, CAP[i][:2] + CAP[i][3:5], RTH[ci][j]); dv = X[j] - X[j - 1]; X[j] = X[j - 1] + dv / max(np.linalg.norm(dv), 1e-9) * L[ci][j - 1]
            Rb = Matrix(RB[i][ci].tolist())
            for bi, bn in enumerate(c['bones']):
                r0 = Vector(c['pts'][bi + 1] - c['pts'][bi]); d = Vector(X[bi + 1] - X[bi]); fr = rest[bn].to_3x3().normalized()
                Rc[bn] = (Rb @ r0).rotation_difference(d).to_matrix() @ Rb @ fr; Tc[bn] = Vector(X[bi])
        res.append((Rc, Tc))

    def pf2(i):
        R, T, S = frames[i]; R = dict(R); T = dict(T); R.update(res[i][0]); T.update(res[i][1]); return R, T, S
    return pf2
