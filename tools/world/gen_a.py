# World generator, stage A: the shape of the continent on a 1 m raster in the map frame — which field every metre belongs to, coast,
# borders between fields (ridge / thick forest / stream), gate roads, lakes, rivers, lava, canyons, heights. Later stages read the cache.
#   python3 gen_a.py <cache dir>        (writes a.npz + preview.png)
import sys, os, json, math, numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import layout as L
from themes import THEMES
from wcore import fbm, ridged, vn, sstep, lerp

W, H = L.W, L.H
S = L.sites(); N = len(S); BYNAME = {s['name']: s for s in S if s['name']}
TOWN_HS = dict(old=0, camp=92, lake=100, royal=148, witch=96, outpost=78, wind=86, black=92)   # half size of the walled rectangle (castle styles: wind, royal→'croyal', black)
def half(s): return 0 if s.get('style') == 'old' else (96 if s['kind'] == 'castle' and s['style'] == 'royal' else TOWN_HS.get(s.get('style'), 0))
def hsh(*a):
    n = 2166136261
    for v in a: n = ((n ^ (int(v) & 0xffffffff)) * 16777619) & 0xffffffff
    n ^= n >> 15; n = (n * 2246822519) & 0xffffffff; n ^= n >> 13
    return (n & 0xffffff) / 16777216.0

def links():
    out = []; G = {s['grid']: s for s in S if s['grid']}
    for s in S:
        if not s['grid'] or s['kind'] == 'mount': continue
        t, r, c = s['grid']
        for dr, dc in ((0, 1), (1, 0)):
            o = G.get((t, r + dr, c + dc))
            if o and o['kind'] != 'mount': out.append((s['id'], o['id'], 0))
    for a, b in L.LINKS: out.append((BYNAME[a]['id'], BYNAME[b]['id'], 1))
    return out
LINKS = links()

def port(s, o):
    """where a road from site o meets site s: the gate of a walled place on the side facing o, or a point near the middle of a field"""
    dx, dz = o['X'] - s['X'], o['Z'] - s['Z']
    if s.get('style') == 'old':
        if abs(dx) > abs(dz): return [(L.XT + 120, L.ZT + 1), (L.XT + 150, L.ZT + 0), (L.XT + 186, L.ZT + 2)] if dx > 0 else [(L.XT - 100, L.ZT)]
        return [(L.XT + 1, L.ZT + 168), (L.XT + 0.7, L.ZT + 180)] if dz > 0 else [(L.XT + 2, L.ZT - 108), (L.XT + 8, L.ZT - 140), (L.XT + 14, L.ZT - 172)]
    hs = half(s)
    if hs:
        if abs(dx) > abs(dz): e = 1 if dx > 0 else -1; return [(s['X'], s['Z']), (s['X'] + e * hs, s['Z']), (s['X'] + e * (hs + 26), s['Z'])]
        e = 1 if dz > 0 else -1; return [(s['X'], s['Z']), (s['X'], s['Z'] + e * hs), (s['X'], s['Z'] + e * (hs + 26))]
    return [(s['X'] + (hsh(s['id'], 1) - 0.5) * 50, s['Z'] + (hsh(s['id'], 2) - 0.5) * 50)]
def gate_side(s, o):
    dx, dz = o['X'] - s['X'], o['Z'] - s['Z']
    return ('E' if dx > 0 else 'W') if abs(dx) > abs(dz) else ('S' if dz > 0 else 'N')

def road_poly(a, b, k):
    A, B = S[a], S[b]; pa = port(A, B); pb = port(B, A); p0 = np.array(pa[-1], float); p1 = np.array(pb[-1], float)
    d = p1 - p0; ln = float(np.hypot(*d)); n = max(2, int(ln / 22)); nrm = np.array([-d[1], d[0]]) / max(ln, 1e-6); amp = min(48.0, ln * 0.16)
    t = np.linspace(0, 1, n + 1); off = (fbm(t * ln / 110 + k * 7.7, t * 0 + k * 3.1, 3, 900 + k) - 0.5) * 2.4 * amp * np.sin(np.pi * t) ** 0.8
    mid = p0[None] + d[None] * t[:, None] + nrm[None] * off[:, None]
    pts = [tuple(p) for p in pa[:-1]] + [tuple(p) for p in mid] + [tuple(p) for p in pb[:-1][::-1]]
    return pts

def raster_lines(polys, width=1):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for p in polys: d.line([(float(x), float(z)) for x, z in p], fill=255, width=width)
    return np.asarray(im) > 0

def main(out):
    Zg, Xg = np.mgrid[0:H, 0:W].astype(np.float32); Xg += 0.5; Zg += 0.5
    P = np.array([[s['X'], s['Z']] for s in S], np.float32)
    isM = np.array([s['kind'] == 'mount' for s in S]); themes = sorted(THEMES); TH = np.array([themes.index(s['theme']) for s in S])
    # --- which site owns a metre: Voronoi of the sites on warped coordinates, so the borders wander
    wx = Xg + (fbm(Xg / 260, Zg / 260, 3, 11) - 0.5) * 230 + (fbm(Xg / 64, Zg / 64, 3, 12) - 0.5) * 44
    wz = Zg + (fbm(Xg / 260, Zg / 260, 3, 13) - 0.5) * 230 + (fbm(Xg / 64, Zg / 64, 3, 14) - 0.5) * 44
    tree = cKDTree(P); dd, ii = tree.query(np.stack([wx.ravel(), wz.ravel()], 1), k=2, workers=-1)
    sid = ii[:, 0].reshape(H, W).astype(np.int16); s2 = ii[:, 1].reshape(H, W).astype(np.int16); d1 = dd[:, 0].reshape(H, W).astype(np.float32); d2 = dd[:, 1].reshape(H, W).astype(np.float32)
    sep = np.hypot(P[sid, 0] - P[s2, 0], P[sid, 1] - P[s2, 1]); ed = (d2 * d2 - d1 * d1) / (2 * sep)          # metres to the border with the next site
    del dd, ii
    # walled places keep their whole rectangle, whatever the warp did to their cell
    rect = np.zeros((H, W), bool)
    for s in S:
        hs = half(s)
        if s.get('style') == 'old': x0, x1, z0, z1 = L.OLD; m = (Xg > x0 - 6) & (Xg < x1 + 6) & (Zg > z0 - 6) & (Zg < z1 + 6)
        elif hs: m = (np.abs(Xg - s['X']) < hs + 22) & (np.abs(Zg - s['Z']) < hs + 22)
        else: continue
        sid[m] = s['id']; rect |= m
    # --- land and sea: land reaches ~250 m out from the outermost sites, on its own warp; the old town keeps its own shoreline
    cx = Xg + (fbm(Xg / 170, Zg / 170, 4, 21) - 0.5) * 150 + (fbm(Xg / 38, Zg / 38, 3, 22) - 0.5) * 30
    cz = Zg + (fbm(Xg / 170, Zg / 170, 4, 23) - 0.5) * 150 + (fbm(Xg / 38, Zg / 38, 3, 24) - 0.5) * 30
    lim = np.array([s.get('rad', 250) for s in S], np.float32); dU, iU = tree.query(np.stack([cx.ravel(), cz.ravel()], 1), k=1, workers=-1)
    dU = dU.reshape(H, W).astype(np.float32); iU = iU.reshape(H, W)
    edge = np.minimum(np.minimum(Xg, W - Xg), np.minimum(Zg, H - Zg)); coast = lim[iU] - dU - np.maximum(0, 130 - edge) * 1.6      # > 0 on land
    del cx, cz, dU, iU
    town = json.load(open(os.path.join(os.path.dirname(__file__), '../../rpg/town/town.json'))); sh = np.array(town['shore'])[:, :2]
    sX = L.XT + (sh[:, 0] + sh[:, 1]) * 0.70710678; sZ = L.ZT + (sh[:, 1] - sh[:, 0]) * 0.70710678; o = np.argsort(sZ); sX, sZ = sX[o], sZ[o]
    zz = np.arange(H) + 0.5; cX = np.interp(zz, sZ, sX); beyond = np.maximum(sZ[0] - zz, zz - sZ[-1]).clip(0)
    cX = cX + (fbm(zz / 60, zz * 0, 3, 31) - 0.5) * 2 * np.minimum(beyond * 0.5, 34) - sstep(120, 420, beyond) * 75
    oldsea = (Xg < cX[:, None].astype(np.float32)) & (beyond[:, None] < 460)
    coast = np.where(beyond[:, None] < 460, np.minimum(coast, Xg - cX[:, None].astype(np.float32)), coast).astype(np.float32)
    sea = coast <= 0
    # --- roads: every pair of neighbouring fields in a territory, and the passes between territories
    polys = [road_poly(a, b, k) for k, (a, b, x) in enumerate(LINKS)]
    road_d = ndi.distance_transform_edt(~raster_lines(polys)).astype(np.float32)
    pass_d = ndi.distance_transform_edt(~raster_lines([p for p, l in zip(polys, LINKS) if l[2]])).astype(np.float32)
    # --- water inside the land: lakes, rivers, lava, pools; wat: 1 sea 2 fresh 4 lava, pool: walkable shallows (swamp / ice / salt)
    wat = np.zeros((H, W), np.uint8); wat[sea] = 1; rockb = np.zeros((H, W), bool)
    n1 = fbm(Xg / 36, Zg / 36, 4, 41); n2 = fbm(Xg / 90, Zg / 90, 3, 42)
    def blob(s, r, ox=0, oz=0, seed=0, rough=0.35): return np.hypot(Xg - s['X'] - ox, Zg - s['Z'] - oz) - r * (1 - rough + 2 * rough * fbm(Xg / (r * 0.6 + 8), Zg / (r * 0.6 + 8), 3, 50 + seed + s['id']))
    def river(pts, wd, seed, amp=40):
        pts = np.array(pts, float); out = []
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a; ln = np.hypot(*d); n = max(2, int(ln / 14)); t = np.linspace(0, 1, n, endpoint=False); nr = np.array([-d[1], d[0]]) / ln
            offs = (fbm(t * ln / 70 + seed, t * 0 + len(out) * 0.01, 3, seed) - 0.5) * 2.2 * amp
            out += [tuple(a + d * tt + nr * oo) for tt, oo in zip(t, offs)]
        out.append(tuple(pts[-1])); dr = ndi.distance_transform_edt(~raster_lines([out]))
        return dr - wd * (0.7 + 0.6 * fbm(Xg / 23, Zg / 23, 2, seed + 5))
    feats = {}
    for s in S:
        own = sid == s['id']; th = THEMES[s['theme']]; f = s['feat']; sx, sz = s['X'], s['Z']
        if s['theme'] == 'mistisle': wat[own & (blob(s, 128, seed=1, rough=0.22) > 0) & (road_d > 7)] = 2
        if 'lake' in f:
            b = blob(s, 104, seed=2, rough=0.2); isl = blob(s, 30, seed=3, rough=0.2); cw = np.abs(Xg - sx + (Zg - sz) * 0.15) < 5.5
            wat[own & (b < 0) & (isl > 0) & ~(cw & (Zg > sz))] = 2
        if 'oasis' in f: wat[own & (blob(s, 26, 40, -30, 4, 0.25) < 0)] = 2
        if 'saltlake' in f: feats['salt'] = own & (blob(s, 95, seed=5, rough=0.25) < 0)
        if 'crater' in f:
            r = np.hypot(Xg - sx + 70, Zg - sz + 55) * (0.85 + 0.3 * fbm(Xg / 50, Zg / 50, 3, 61)); ang = np.arctan2(Zg - sz + 55, Xg - sx + 70)
            rockb |= own & (np.abs(r - 96) < 15 + 8 * n1) & (np.abs(((ang - 0.9 + np.pi) % (2 * np.pi)) - np.pi) > 0.2) & (np.abs(((ang + 2.3 + np.pi) % (2 * np.pi)) - np.pi) > 0.2)
            wat[own & (r < 44) & (road_d > 12)] = 4
        if 'lavapools' in f:
            for k in range(7):
                a = hsh(s['id'], k, 7) * 6.283; rr_ = 45 + hsh(s['id'], k, 8) * 85
                wat[own & (blob(s, 7 + hsh(s['id'], k, 9) * 13, math.cos(a) * rr_, math.sin(a) * rr_, 70 + k, 0.3) < 0) & (road_d > 9)] = 4
        if 'lavariver' in f: wat[own & (river([(sx - 160, sz - 120), (sx - 30, sz - 20), (sx + 60, sz + 40), (sx + 170, sz + 150)], 9, 81, 36) < 0) & (road_d > 9) & (n1 < 0.62)] = 4
        if 'river' in f: feats['riv'] = river([(sx + 520, sz - 40), (sx + 330, sz + 30), (sx + 150, sz - 30), (sx + 20, sz + 46), (sx - 150, sz + 10), (sx - 330, sz + 50), (sx - 520, sz + 30)], 7.5, 83, 44)
        if th.get('swamp'): pass
        if 'canyon' in f or th.get('mesa'):
            m = ridged(Xg / 74 + s['id'], Zg / 74, 3, 91) * 0.75 + n2 * 0.5
            rockb |= own & (m < 0.62) & (road_d > 15 + 8 * n1) & (np.hypot(Xg - sx, Zg - sz) > 26)
        if 'cliffs' in f:
            m = ridged(Xg / 60 + s['id'] * 3, Zg / 60, 3, 93)
            rockb |= own & (m > 0.8) & (n2 > 0.42) & (road_d > 15 + 8 * n1) & (np.hypot(Xg - sx, Zg - sz) > 26)
    if 'riv' in feats:
        rv = feats['riv']; m = (rv < 0) & ~sea & ~rect; wat[m & (road_d > 5.5)] = 2; feats['ford'] = m & (road_d <= 5.5)
    # --- borders between fields: a ridge, a belt of forest, or a stream — chosen per pair of fields from what grows there
    lo = np.minimum(sid, s2).astype(np.int32); hi = np.maximum(sid, s2).astype(np.int32); key = lo * 512 + hi; uk, inv = np.unique(key, return_inverse=True); inv = inv.reshape(H, W)
    bt = np.zeros(len(uk), np.uint8); bw = np.zeros(len(uk), np.float32)
    for q, k in enumerate(uk):
        a, b = S[k // 512], S[k % 512]
        if a['kind'] == 'mount' and b['kind'] == 'mount': bt[q] = 1; bw[q] = 0; continue
        if a['kind'] == 'mount' or b['kind'] == 'mount': bt[q] = 1; bw[q] = 12; continue
        pa, pb = THEMES[a['theme']]['bar'], THEMES[b['theme']]['bar']; p = [(x + y) / 2 for x, y in zip(pa, pb)]; r = hsh(k, 5) * sum(p)
        bt[q] = 1 if r < p[0] else 2 if r < p[0] + p[1] else 3; bw[q] = {1: 13, 2: 15, 3: 6.5}[bt[q]]
        if a['terr'] != b['terr']: bt[q] = 1; bw[q] = 34            # between territories: a proper range, crossed only by a pass
    btype = bt[inv]; bwid = bw[inv] * (0.7 + 0.6 * n1); land = ~sea
    mount = isM[sid] & land
    bar = (ed < bwid) & land & ~rect & ~mount
    corr = road_d < 15 * (0.85 + 0.3 * n1)                                # the 30 m gate corridor
    ridge = (bar & (btype == 1) | mount | rockb) & ~corr & ~sea
    wood = bar & (btype == 2) & ~corr
    stream = bar & (btype == 3) & (wat == 0)
    wat[stream & (road_d > 5.5)] = 2; ford = stream & (road_d <= 5.5)
    if 'ford' in feats: ford |= feats['ford']
    wat[ridge & (wat > 1)] = 0
    # passes through the mountains keep clear of the peaks; everything a road crosses is land
    wat[(road_d < 6) & (wat == 1) & (coast > -60)] = 0
    # --- shallows you can wade through: swamp pools, frozen ponds, the salt pan
    pool = np.zeros((H, W), np.float32)
    for q, name in enumerate(themes):
        sw = THEMES[name].get('swamp')
        if sw: m = (TH[sid] == q); pool[m] = sstep(1 - sw - 0.06, 1 - sw + 0.06, 1.25 * n1 - 0.12 + 0.2 * (n2 - 0.5))[m]
    for s in S:
        if s['theme'] in ('snow', 'snowwood', 'snowrock', 'snowcanyon'): m = sid == s['id']; pool[m] = sstep(0.66, 0.72, n1 * 0.6 + n2 * 0.5)[m]
    if 'salt' in feats: pool[feats['salt']] = 1
    pool[ford] = 1; pool *= (wat == 0) & ~ridge & ~rect; pool *= sstep(3, 7, road_d) * (1 - ford) + ford
    blocked = ridge | wood | (wat > 0)
    # --- everything walkable must be one piece: fill pockets nobody can reach
    lab, n = ndi.label(~blocked); main = lab[int(L.ZT + 180), int(L.XT)]; isl = BYNAME['망각의 섬']; pocket = (~blocked) & (lab != main) & (lab != lab[int(isl['Z']), int(isl['X'])])
    print('walkable km2 %.2f, pockets %.3f km2' % ((lab == main).sum() / 1e6, pocket.sum() / 1e6))
    miss = [s['name'] for s in S if s['kind'] != 'mount' and lab[int(s['Z']), int(s['X'])] != main and s.get('style') != 'old']
    print('unreachable sites:', miss)
    for s in S:      # pockets become more of whatever closed them in: rock, or woods in wooded themes
        pass
    ridge |= pocket & ~(wat > 0); blocked |= pocket
    # --- heights (for shading only): rolling ground, ridges, real mountains inland of the walkable edge
    walk_d = ndi.distance_transform_edt(blocked).astype(np.float32)        # into the blocked side
    relief = np.array([THEMES[s['theme']].get('relief', 1) for s in S], np.float32)[sid]; relief = ndi.gaussian_filter(relief, 14)
    h = (fbm(Xg / 85, Zg / 85, 4, 101) - 0.5) * 7 * relief + (fbm(Xg / 19, Zg / 19, 3, 102) - 0.5) * 1.3 * relief
    rd = ndi.distance_transform_edt(ridge).astype(np.float32)
    h += np.minimum(rd, 26) * 0.55 * (0.5 + ridged(Xg / 30, Zg / 30, 3, 103)) + sstep(10, 150, rd) * 70 * (0.25 + ridged(Xg / 120, Zg / 120, 4, 104) ** 1.5)
    h = np.where(sea, -1.0, h).astype(np.float32); h = ndi.gaussian_filter(h, 1.2)
    gz, gx = np.gradient(h); Lv = np.array([-14, 22, 12.0]); Lv /= np.linalg.norm(Lv); nl = 1 / np.sqrt(gx * gx + gz * gz + 1)
    shade = ((-gx * Lv[0] + Lv[1] - gz * Lv[2]) * nl / Lv[1]).astype(np.float32)        # 1 on flat ground
    wsd = (ndi.distance_transform_edt(wat == 0) - ndi.distance_transform_edt(wat > 0)).astype(np.float32)      # + on land: metres to water
    np.savez(os.path.join(out, 'a.npz'), sid=sid, ed=ed.astype(np.float16), wat=wat, ridge=ridge, wood=wood, pool=(pool * 255).astype(np.uint8), road_d=np.minimum(road_d, 250).astype(np.float16),
             pass_d=np.minimum(pass_d, 250).astype(np.float16), wsd=np.clip(wsd, -250, 250).astype(np.float16), walk_d=np.minimum(walk_d, 250).astype(np.float16), rd=np.minimum(rd, 250).astype(np.float16),
             h=h.astype(np.float16), shade=shade.astype(np.float16), rect=rect, coast=np.clip(coast, -250, 250).astype(np.float16))
    json.dump(dict(polys=[[[round(x, 1), round(z, 1)] for x, z in p] for p in polys], links=LINKS, gates=[[a, gate_side(S[a], S[b]), b, gate_side(S[b], S[a])] for a, b, x in LINKS]), open(os.path.join(out, 'a.json'), 'w'))
    # --- preview, 1 px = 2 m
    col = np.array([THEMES[s['theme']]['g'][0] for s in S], np.float32)[sid] * np.clip(0.55 + 0.45 * shade, 0.3, 1.5)[..., None]
    col[ridge] = col[ridge] * 0.45 + np.array([70, 66, 60]) * 0.55 * np.clip(shade[ridge], 0.3, 1.6)[:, None]; col[wood] = (36, 52, 28)
    col[pool > 0.5] = col[pool > 0.5] * 0.5 + np.array([40, 70, 70]) * 0.5
    col[wat == 1] = (40, 84, 104); col[wat == 2] = (60, 120, 140); col[wat == 4] = (240, 110, 20); col[(road_d < 2.5) & ~sea] = (170, 150, 104)
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)[::2, ::2]); d = ImageDraw.Draw(im)
    for s in S:
        hs = half(s)
        if hs: d.rectangle([(s['X'] - hs) / 2, (s['Z'] - hs) / 2, (s['X'] + hs) / 2, (s['Z'] + hs) / 2], outline=(255, 240, 200))
    x0, x1, z0, z1 = L.OLD; d.rectangle([x0 / 2, z0 / 2, x1 / 2, z1 / 2], outline=(255, 255, 255)); im.save(os.path.join(out, 'preview.png'))

if __name__ == '__main__': os.makedirs(sys.argv[1], exist_ok=True); main(sys.argv[1])
