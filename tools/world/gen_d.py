# World generator, stage D: the dungeon floors. Each floor is a small region of its own, far off the continent (game x >= 8192), 150 m across:
# caves are chambers joined by winding tunnels; crypt / tower / prison are rooms and corridors on the 5.6 m wall lattice.
import math, re, numpy as np
from skimage.graph import route_through_array
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import layout as L
from wreg import Reg, SEG, hsh, RAD, NAMES
from wcore import fbm, sstep, C45
from gen_c import tomap

KIND = dict(cave=('d_cave', 'c', ''), mine=('d_mine', 'c', ''), ice=('d_ice', 'c', '_white'), lava=('d_lava', 'c', '_dark'), darkcave=('d_dark', 'c', '_dark'),
            crypt=('d_crypt', 'b', ''), tower=('d_tower', 'b', '_white'), prison=('d_prison', 'b', '_dark'))
WALL = dict(crypt='wall_crypt', tower='wall_tower', prison='wall_dungeon'); PAVE = dict(crypt=5, tower=7, prison=3)
RW = 200
def centre(k): return 8192 + 1024 * k, 8192

def graph(rng, n, lo, hi, sep):
    pts = []
    for q in range(4000):
        if len(pts) >= n: break
        p = (lo + rng.random() * (hi - lo), lo + rng.random() * (hi - lo))
        if all(math.hypot(p[0] - a[0], p[1] - a[1]) > sep for a in pts): pts.append(p)
    n = len(pts); D = np.array([[math.hypot(a[0] - b[0], a[1] - b[1]) for b in pts] for a in pts]); inT = [0]; E = []
    while len(inT) < n:
        best = min(((D[a, b], a, b) for a in inT for b in range(n) if b not in inT)); E.append((best[1], best[2])); inT.append(best[2])
    for q in range(max(1, n // 4)):
        a = int(rng.random() * n); o = np.argsort(D[a]); b = int(o[2 + int(rng.random() * 2)] if n > 3 else o[-1])
        if (a, b) not in E and (b, a) not in E and a != b: E.append((a, b))
    # ends: the two rooms farthest apart along the graph
    adj = {i: [] for i in range(n)}
    for a, b in E: adj[a].append(b); adj[b].append(a)
    def far(s):
        d = {s: 0}; qu = [s]
        for u in qu:
            for v in adj[u]:
                if v not in d: d[v] = d[u] + D[u, v]; qu.append(v)
        e = max(d, key=d.get); return e, d
    a, _ = far(0); b, d = far(a)
    return pts, E, a, b, adj

def floor(zones, k, key, name, kind, fl, nfl, lv):
    theme, mode, sv = KIND[kind]; gx, gz = centre(k); Xc, Zc = tomap(gx, gz); ox, oz = Xc - RW / 2, Zc - RW / 2; rng = np.random.default_rng(1000 + k * 17)
    zid = len(zones); zones.append(dict(name='%s %d층' % (name, fl + 1), kind='dungeon', theme=theme, lv=lv, feat=[], terr=0, X=Xc, Z=Zc, dkey=key, floor=fl))
    Zg, Xg = np.mgrid[0:RW, 0:RW].astype(np.float32); GX, GZ = Xg + ox, Zg + oz; wat = np.zeros((RW, RW), np.uint8); pool = np.zeros((RW, RW), np.uint8)
    if mode == 'c':
        pts, E, a, b, adj = graph(rng, 11, 34, RW - 34, 27); rad = [11 + rng.random() * 9 for p in pts]; rad[a] = 13; rad[b] = 17
        im = Image.new('L', (RW, RW), 0); d = ImageDraw.Draw(im)
        for i, j in E:
            p, q = np.array(pts[i]), np.array(pts[j]); dv = q - p; ln = np.hypot(*dv); nr = np.array([-dv[1], dv[0]]) / ln; t = np.linspace(0, 1, max(3, int(ln / 9)))
            off = (fbm(t * ln / 30 + i * 3.3, t * 0 + j * 1.7, 2, 40 + k) - 0.5) * 2 * min(14, ln * 0.25) * np.sin(np.pi * t)
            d.line([tuple(p + dv * tt + nr * oo) for tt, oo in zip(t, off)], fill=255, width=int(8 + rng.random() * 4), joint='curve')
        m = np.asarray(im) > 0
        for p, r in zip(pts, rad): m |= np.hypot(Xg - p[0], Zg - p[1]) < r * (0.75 + 0.5 * fbm(GX / (r * 0.6), GZ / (r * 0.6), 3, 60 + k))
        op = (ndi.gaussian_filter(m.astype(np.float32), 1.6) + (fbm(GX / 9, GZ / 9, 3, 61 + k) - 0.5) * 0.45) > 0.5
        lab, n = ndi.label(op); op = lab == lab[int(pts[a][1]), int(pts[a][0])]
        for i, (p, r) in enumerate(zip(pts, rad)):      # pools in the chambers, away from the ways through
            if i in (a, b) or rng.random() < 0.45 or kind in ('cave', 'mine', 'darkcave') and rng.random() < 0.6: continue
            an = rng.random() * 6.283; c = (p[0] + math.cos(an) * r * 0.45, p[1] + math.sin(an) * r * 0.45); bm = np.hypot(Xg - c[0], Zg - c[1]) < (3.5 + rng.random() * 3.5) * (0.7 + 0.6 * fbm(GX / 5, GZ / 5, 2, 70 + i))
            if kind == 'lava': wat[bm & op] = 4
            elif kind == 'ice': pool[bm & op] = 255
            else: wat[bm & op] = 2
        # the ways through must stay open
        lab, n = ndi.label(op & (wat == 0)); main = lab[int(pts[a][1]), int(pts[a][0])]; bad = (lab != main) & op & (wat == 0)
        if lab[int(pts[b][1]), int(pts[b][0])] != main: wat[:] = 0; bad[:] = False
        op &= ~bad; start, end = pts[a], pts[b]; rooms = [(p[0], p[1], r) for p, r in zip(pts, rad)]
    else:
        n = 26; og = np.zeros((n, n), bool); rooms = []; x0 = (RW - n * SEG) / 2
        for q in range(400):
            if len(rooms) >= 11: break
            w, h = 3 + int(rng.random() * 4), 3 + int(rng.random() * 4); i, j = 1 + int(rng.random() * (n - w - 2)), 1 + int(rng.random() * (n - h - 2))
            if og[max(0, j - 2):j + h + 2, max(0, i - 2):i + w + 2].any(): continue
            og[j:j + h, i:i + w] = True; rooms.append((i, j, w, h))
        cen = [(r[0] + r[2] // 2, r[1] + r[3] // 2) for r in rooms]; nn = len(rooms); D = np.array([[abs(a[0] - b[0]) + abs(a[1] - b[1]) for b in cen] for a in cen]); inT = [0]; E = []
        while len(inT) < nn:
            best = min(((D[a_, b_], a_, b_) for a_ in inT for b_ in range(nn) if b_ not in inT)); E.append((best[1], best[2])); inT.append(best[2])
        for q in range(3): a_ = int(rng.random() * nn); b_ = int(np.argsort(D[a_])[min(nn - 1, 2)]); E.append((a_, b_))
        for a_, b_ in E:
            (i0, j0), (i1, j1) = cen[a_], cen[b_]
            og[j0:j0 + 2, min(i0, i1):max(i0, i1) + 2] = True; og[min(j0, j1):max(j0, j1) + 2, i1:i1 + 2] = True
        og[0] = og[-1] = False; og[:, 0] = og[:, -1] = False
        ci = np.clip(((Xg - x0) / SEG).astype(int), -1, n); cj = np.clip(((Zg - x0) / SEG).astype(int), -1, n); ins = (ci >= 0) & (cj >= 0) & (ci < n) & (cj < n); op = np.zeros((RW, RW), bool); op[ins] = og[cj[ins], ci[ins]]
        a = int(np.argmin([c[0] + c[1] for c in cen])); b = int(np.argmax([abs(c[0] - cen[a][0]) + abs(c[1] - cen[a][1]) for c in cen]))
        cc = lambda r: (x0 + (r[0] + r[2] / 2) * SEG, x0 + (r[1] + r[3] / 2) * SEG); start, end = cc(rooms[a]), cc(rooms[b])
    ridge = ~op; blk = ridge | (wat > 0); rd = ndi.distance_transform_edt(ridge).astype(np.float32)
    h = (fbm(GX / 14, GZ / 14, 3, 80 + k) - 0.5) * (1.6 if mode == 'c' else 0.0) + np.minimum(rd, 10) * 0.8; gz_, gx_ = np.gradient(ndi.gaussian_filter(h, 1.0)); Lv = np.array([-14, 22, 12.0]); Lv /= np.linalg.norm(Lv)
    shade = ((-gx_ * Lv[0] + Lv[1] - gz_ * Lv[2]) / np.sqrt(gx_ ** 2 + gz_ ** 2 + 1) / Lv[1]).astype(np.float32)
    wsd = (ndi.distance_transform_edt(wat == 0) - ndi.distance_transform_edt(wat > 0)).astype(np.float32) if (wat > 0).any() else np.full((RW, RW), 99, np.float32)
    R = Reg(ox, oz, RW, RW, zones, sid=np.full((RW, RW), zid, np.int16), wat=wat, ridge=ridge, wood=np.zeros((RW, RW), bool), pool=pool, road_d=np.full((RW, RW), 99, np.float32), wsd=wsd, h=h, shade=shade, rect=np.zeros((RW, RW), bool), rd=rd)
    R.rng = rng; G = lambda p: (p[0] + ox, p[1] + oz)
    up, dn = ('stairs_down', 'stairs_up') if kind == 'tower' else ('stairs_up', 'stairs_down')
    sx, sz = G(start); ex, ez = G(end)
    if mode == 'b':
        w = WALL[kind]; R.pave[op] = PAVE[kind]; tq = 0
        for j in range(n):
            for i in range(n):
                if not og[j, i]: continue
                cx, cz = ox + x0 + (i + 0.5) * SEG, oz + x0 + (j + 0.5) * SEG
                if not og[j - 1, i]: tq += 1; R.put(w + ('_torch_x' if tq % 5 == 0 else '_x'), cx, cz - SEG / 2, force=True)
                if not og[j, i - 1]: tq += 1; R.put(w + ('_torch_z' if tq % 5 == 2 else '_z'), cx - SEG / 2, cz, force=True)
                if not og[j + 1, i]: R.put(w + 'low_x', cx, cz + SEG / 2, force=True)
                if not og[j, i + 1]: R.put(w + 'low_z', cx + SEG / 2, cz, force=True)
        for q, r in enumerate(rooms):
            cx, cz = ox + x0 + (r[0] + r[2] / 2) * SEG, oz + x0 + (r[1] + r[3] / 2) * SEG; hw, hh = r[2] * SEG / 2 - 3.2, r[3] * SEG / 2 - 3.2
            if q in (a, b): continue
            for ex_ in (-1, 1):
                for ez_ in (-1, 1): R.put('pillar', cx + ex_ * hw * 0.62, cz + ez_ * hh * 0.62, pad=0.3, v=dict(crypt=1, tower=2, prison=0)[kind])
            stuff = dict(crypt=['sarcophagus', 'coffin', 'tomb', 'bones', 'brazier', 'rubble'], tower=['brazier', 'column', 'crystal_cyan', 'crystal_blue', 'rubble', 'shrine'], prison=['cage', 'bones', 'ribcage', 'brazier', 'rubble_dark', 'weaponrack', 'barricade_x'])[kind]
            R.scatter(stuff, cx, cz, min(hw, hh) + 2, 5 + int(rng.random() * 5), pad=0.5)
            if kind == 'prison' and r[2] >= 4: R.wall('bars', cx - hw, cz - hh + 2.8, cx + hw, cz - hh + 2.8, skip=0.25)
            if rng.random() < 0.3: R.put('chest', cx, cz, pad=0.3)
    else:
        for q, (px, pz, r) in enumerate(rooms):
            if q in (a, b): continue
            cx, cz = px + ox, pz + oz
            stuff = dict(cave=['tent_hide', 'campfire', 'totem', 'supplies', 'cage', 'bones', 'stalagmite'], mine=['cart', 'supplies', 'crystal_green', 'pillar', 'stalagmite', 'lamp', 'barricade_x'], ice=['crystal_white', 'spire_ice', 'giantbones', 'stalagmite', 'bones'],
                         lava=['vent', 'stalagmite', 'eggs', 'ribcage', 'crystal_red', 'bones'], darkcave=['eggs', 'ribcage', 'giantbones', 'crystal_violet', 'stalagmite', 'bones', 'treasure'])[kind]
            R.scatter(stuff, cx, cz, r * 0.75, 4 + int(rng.random() * 5), pad=0.6)
            if rng.random() < 0.25: R.put('chest', cx, cz, pad=0.3)
    # stairs: back the way you came at the start, onward at the far end; the last floor ends in a hoard
    R.clearing(sx, sz - 1, 7) if mode == 'c' else None; R.put(up + sv, sx, sz - 2, force=True, r=5)
    P = [dict(kind='up', X=sx, Z=sz + 3.6, r=2.4, arr=(sx, sz + 8.5))]
    if fl < nfl - 1: R.put(dn + sv, ex, ez - 2, force=True, r=5); P.append(dict(kind='down', X=ex, Z=ez + 4.4, r=2.4, arr=(ex, ez + 9)))
    else:
        R.put('treasure', ex, ez - 3, force=True); R.scatter(['chest', 'brazier', 'treasure'], ex, ez, 8, 4, pad=0.5)
        if kind == 'darkcave': R.put('dragonbones', ex, ez - 12, pad=-3, r=3)
    R.blk = R.ridge | R.wood | (R.wat > 0); R.nature(dense=1.0, rocks=(mode == 'c'))
    # whatever was scattered, a lane stays open from one stair to the other: nothing solid may stand on the middle of the way
    free = ~(R.ridge | (R.wat > 0)); dist = ndi.distance_transform_edt(free); cost = np.where(free, 1 + 6 / np.maximum(dist, 0.5), 1e6)
    cl = lambda v: int(min(RW - 2, max(1, v))); path, _ = route_through_array(cost, (cl(sz + 8.5 - oz), cl(sx - ox)), (cl(ez + 7 - oz), cl(ex - ox)), fully_connected=True)
    lane = np.ones((RW, RW), bool); pa = np.array(path); lane[pa[:, 0], pa[:, 1]] = False; ld = ndi.distance_transform_edt(lane)
    inlane = lambda pid, X, Z: (RAD[pid] > 0) & (ld[np.clip((np.asarray(Z) - oz).astype(int), 0, RW - 1), np.clip((np.asarray(X) - ox).astype(int), 0, RW - 1)] < RAD[pid] + 1.3)
    R.O = [o for o in R.O if re.match(r'(wall|stairs|treasure)', NAMES[o[0]]) or re.search(r'wall', NAMES[o[0]]) or not inlane(o[0], o[1], o[2])]
    R.OA = [tuple(v[~inlane(o[0], o[1], o[2])] for v in o) for o in R.OA]
    return R, P, zid

def build(zones):
    out = []; k = 0
    for key, name, kind, lvs in L.DUNGEONS:
        for fl, lv in enumerate(lvs): R, P, zid = floor(zones, k, key, name, kind, fl, len(lvs), lv); out.append(dict(R=R, P=P, zid=zid, key=key, fl=fl, n=len(lvs), name=name)); k += 1
    return out
