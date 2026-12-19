# World generator, stage C: cut a finished region into the game's 256 m blocks (screen-aligned game frame) and write, per block,
#   g_i_j.webp  ground colour, 1024x512 (the game lays tileable detail patterns over it, per material)
#   d_i_j.png   512x512 cells of 0.5 m: R bit0 blocked, bit1 no monsters here; G zone id + 1; B ground material
#   o_i_j.bin   Int16 triples: prop id, x*16, z*16 inside the block
import os, json, math, numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
import layout as L
from themes import THEMES
from wcore import fbm, ridged, vn, sstep, C45
from wreg import PJ, NAMES, RAD

B = 256; GW, GH = 1024, 512
MAT = dict(soil=0, grass=1, sand=2, rock=3, cobble=4, flag=5, dark=6, water=7, lava=8, snow=9, farm=10, swamp=11, ice=12, litter=13, salt=14, cave=15)
NOFOOT = ('deco', 'gate', 'floor')
FOOT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'foot.json')))
CLS = [PJ[n]['c'] for n in NAMES]
def tomap(x, z): return L.XT + (x + z) * C45, L.ZT + (z - x) * C45
def togame(X, Z): return (X - L.XT) * C45 - (Z - L.ZT) * C45, (X - L.XT) * C45 + (Z - L.ZT) * C45

class Exp:
    def __init__(s, R, out, void=False):
        s.R = R; s.out = out; s.void = void; Z = R.Z; ids = np.arange(len(Z))
        tab = lambda f: np.array([f(THEMES[z['theme']]) for z in Z], np.float32)
        sid4 = R.sid[::4, ::4]; s.P = {}
        for k, f in dict(g0=lambda T: T['g'][0], g1=lambda T: T['g'][1], g2=lambda T: T['g'][2], dirt=lambda T: T['dirt'], rock=lambda T: T['rockc'], shore=lambda T: T['shore'], floor=lambda T: T['floor'],
                         wg=lambda T: [T['wg'], T['wsand'], T.get('beach', 5)], misc=lambda T: [1.0 if T['rk'] in ('snow', 'ice') and T['wsand'] > 0.5 else 0.0, T.get('wtype', 2), 1.0 if T.get('dune') else 0.0]).items():
            a = tab(f)[sid4]; s.P[k] = np.stack([ndi.gaussian_filter(a[..., c], 3.2, mode='nearest') for c in range(3)], -1) if k != 'misc' else a
        s.F = dict(scree=getattr(R, 'scree', np.zeros(R.sid.shape, np.float32)), wsd=R.wsd, road=R.road_d, shade=R.shade, ridge=ndi.gaussian_filter(R.ridge.astype(np.float32), 0.8), wood=ndi.gaussian_filter(R.wood.astype(np.float32), 1.6), pool=R.pool.astype(np.float32) / 255, rd=R.rd)
        s.blk = R.ridge | R.wood | (R.wat > 0)
        s.watd = np.where(R.wat > 0, R.wat, ndi.maximum_filter(R.wat, 5))
        s.pvf = ndi.gaussian_filter((R.pave > 0).astype(np.float32), 0.7); s.pvc = ndi.grey_dilation(R.pave, size=5)
        pid, X, Z_ = R.objects(); gx, gz = togame(X, Z_); s.obj = (pid, gx.astype(np.float32), gz.astype(np.float32)); s.okey = (np.floor(gx / B).astype(np.int32), np.floor(gz / B).astype(np.int32))
        s.BX = [[togame(p[0], p[1]) for p in poly] for poly in R.BX]
    def blocks(s):
        R = s.R; c = [togame(R.ox + a, R.oz + b) for a in (0, R.W) for b in (0, R.H)]; xs = [p[0] for p in c]; zs = [p[1] for p in c]; out = []
        land = ndi.binary_dilation(R.wat[::8, ::8] != 1, iterations=5) if not s.void else ndi.binary_dilation(~s.blk[::4, ::4], iterations=8)
        st = 8 if not s.void else 4
        for bi in range(int(math.floor(min(xs) / B)), int(math.floor(max(xs) / B)) + 1):
            for bj in range(int(math.floor(min(zs) / B)), int(math.floor(max(zs) / B)) + 1):
                x, z = np.meshgrid(bi * B + np.arange(4, B, 8.0), bj * B + np.arange(4, B, 8.0)); X, Z = tomap(x, z); i = ((X - R.ox) / st).astype(int); j = ((Z - R.oz) / st).astype(int)
                m = (i >= 0) & (j >= 0) & (i < land.shape[1]) & (j < land.shape[0])
                if m.any() and land[j[m], i[m]].any(): out.append((bi, bj))
        return out
    def smp(s, a, X, Z, order=1, cval=0.0, sc=1.0):
        R = s.R; return ndi.map_coordinates(a, [(Z - R.oz) / sc - 0.5, (X - R.ox) / sc - 0.5], order=order, mode='nearest' if cval is None else 'constant', cval=0.0 if cval is None else cval)
    def near(s, a, X, Z, fill=0):
        R = s.R; i = np.floor(X - R.ox).astype(np.int32); j = np.floor(Z - R.oz).astype(np.int32); m = (i >= 0) & (j >= 0) & (i < R.W) & (j < R.H); out = np.full(X.shape, fill, a.dtype); out[m] = a[j[m], i[m]]; return out, m
    def block(s, bi, bj):
        R = s.R; x, z = np.meshgrid(bi * B + (np.arange(GW) + 0.5) * B / GW, bj * B + (np.arange(GH) + 0.5) * B / GH); x = x.astype(np.float32); z = z.astype(np.float32); X, Z = tomap(x, z)
        col, mat, inreg = s.ground(X, Z); Image.fromarray(col).save(os.path.join(s.out, 'g_%d_%d.webp' % (bi, bj)), quality=84, method=4)
        # cells
        x, z = np.meshgrid(bi * B + (np.arange(512) + 0.5) * 0.5, bj * B + (np.arange(512) + 0.5) * 0.5); X, Z = tomap(x.astype(np.float32), z.astype(np.float32))
        blk, m = s.near(s.blk, X, Z, True); zone, _ = s.near(R.sid, X, Z, -1); pave, _ = s.near(R.pave, X, Z, 0); road = s.smp(R.road_d, X, Z, cval=99); rect, _ = s.near(R.rect, X, Z, False); pool = s.smp(s.F['pool'], X, Z)
        im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); pid, gx, gz = s.obj; kx, kz = s.okey
        sel = np.nonzero((gx > bi * B - 30) & (gx < bi * B + B + 30) & (gz > bj * B - 30) & (gz < bj * B + B + 30))[0]
        for q in sel:
            p = int(pid[q]); c = CLS[p]
            if c in NOFOOT: continue
            pj = PJ[NAMES[p]]; ox, oz = (gx[q] - bi * B) * 2, (gz[q] - bj * B) * 2
            if c == 'bush' or pj['t'] < 1.0: continue          # low things and bushes are walked through
            if c != 'bld' and FOOT.get(NAMES[p]):              # each part's own outline (foot.json, from the forge)
                for poly in FOOT[NAMES[p]]: d.polygon([(ox + a * 2, oz + b * 2) for a, b in poly], fill=255)
            elif pj.get('poly'): d.polygon([(ox + a * 2, oz + b * 2) for a, b in pj['poly']], fill=255)
            elif pj.get('rad'): r = pj['rad'] * 2 * (0.75 if c == 'tree' else 1); d.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
        for poly in s.BX: d.polygon([((a - bi * B) * 2, (b - bj * B) * 2) for a, b in poly], fill=255)
        foot = np.asarray(im) > 0; blocked = blk | foot
        nospawn = (pave > 0) | (road < 7) | rect | ~m
        Rch = blocked.astype(np.uint8) | (nospawn.astype(np.uint8) << 1) | ((pool > 0.5).astype(np.uint8) << 2); Gch = np.where(m, zone + 1, 0).astype(np.uint8)
        Image.fromarray(np.stack([Rch, Gch, mat[:, ::2] if mat.shape[1] == GW else mat], -1)).save(os.path.join(s.out, 'd_%d_%d.png' % (bi, bj)), optimize=True)
        own = np.nonzero((kx == bi) & (kz == bj))[0]; o = np.stack([pid[own], np.round((gx[own] - bi * B) * 16), np.round((gz[own] - bj * B) * 16)], 1).astype('<i2'); o = o[np.argsort(o[:, 2], kind='stable')]
        o.tofile(os.path.join(s.out, 'o_%d_%d.bin' % (bi, bj)))
        sm = np.asarray(Image.fromarray(col).resize((64, 32), Image.BOX))
        return (bi, bj, int(len(own)), sorted(int(v) for v in np.unique(mat)), blocked[::2, ::2] & blocked[1::2, ::2] & blocked[::2, 1::2] & blocked[1::2, 1::2], sm)
    def ground(s, X, Z):
        """colour (GH x GW x 3) and material (GH x GW) at map points"""
        R = s.R; F = s.F; P = lambda k: np.stack([s.smp(s.P[k][..., c], X, Z, cval=None, sc=4.0) for c in range(3)], -1)
        wsd = s.smp(F['wsd'], X, Z, cval=None); wat, inreg = s.near(s.watd, X, Z, 1 if not s.void else 0); road = s.smp(F['road'], X, Z, cval=99); shade = s.smp(F['shade'], X, Z, cval=None); ridge = s.smp(F['ridge'], X, Z, cval=None)
        wood = s.smp(F['wood'], X, Z); pool = s.smp(F['pool'], X, Z); rd = s.smp(F['rd'], X, Z, cval=None)
        n1 = fbm(X / 31, Z / 31, 3, 301); n2 = fbm(X / 9.5, Z / 9.5, 3, 302); n3 = fbm(X / 2.4, Z / 2.4, 2, 303); n4 = fbm(X / 5.3, Z / 5.3, 2, 304)
        # grit: a value per ground pixel, and a way to break soft blends into ragged, hand-laid edges instead of airbrushed ones
        hn = np.modf(np.abs(np.sin(X * 12.9898 + Z * 78.233) * 43758.5453))[0].astype(np.float32); rough = lambda a, k=0.7: np.clip((a - 0.5) * 2.4 + 0.5 + (hn - 0.5) * k + (n3 - 0.5) * 0.5, 0, 1)
        g0, g1, g2 = P('g0'), P('g1'), P('g2'); wg3 = P('wg'); wg, wsand, beach = wg3[..., 0], wg3[..., 1], wg3[..., 2]
        i4 = ((Z - R.oz) / 4).astype(np.int32).clip(0, s.P['misc'].shape[0] - 1); j4 = ((X - R.ox) / 4).astype(np.int32).clip(0, s.P['misc'].shape[1] - 1); misc = s.P['misc'][i4, j4]; snow = misc[..., 0] > 0.5; wtype = misc[..., 1]; dune = misc[..., 2] > 0.5
        col = g0 + (g1 - g0) * sstep(0.38, 0.66, n1)[..., None]; col = col + (g2 - col) * (sstep(0.46, 0.72, n2) * 0.7)[..., None]; col *= (0.93 + 0.14 * n3)[..., None]
        dn = np.where(dune, (np.sin((X * 0.8 + Z * 0.6) / 5.5 + n1 * 9) * 0.5 + 0.5) * 0.16 - 0.08, 0); col *= (1 + dn)[..., None]
        mat = np.where(snow, MAT['snow'], np.where(wg + (n2 - 0.5) * 0.5 + (n3 - 0.5) * 0.3 > 0.5, MAT['grass'], np.where(wsand > 0.5, MAT['sand'], np.where(wg > 0.15, MAT['soil'], MAT['rock'])))).astype(np.uint8)
        if s.void: mat[:] = MAT['cave']
        # leaf litter under the forest belts
        fl = sstep(0.25, 0.7, wood + (n4 - 0.5) * 0.4) * 0.8; col = col + (P('floor') - col) * (rough(fl / 0.8, 0.9) * 0.8)[..., None]; mat[(fl > 0.45) & ~snow] = MAT['litter']
        # where rock breaks the surface the turf is worn through: bare stony earth around the stones, darkest right at their feet
        sc = s.smp(F['scree'], X, Z); sa = rough(sc * 1.3, 0.9) * np.where(snow, 0.3, 0.85); bare = (P('dirt') * 0.62 + P('rock') * 0.38) * (0.86 + 0.2 * n3 - 0.16 * sstep(0.6, 1.0, sc))[..., None]
        col = col + (bare - col) * sa[..., None]; mat[(sa > 0.42) & ~snow & (mat != MAT['cave'])] = MAT['soil']; mat[(rough(sc * 1.0, 1.0) > 0.62) & ~snow & (mat != MAT['cave'])] = MAT['rock']
        # paving, yards, fields (their edges are frayed by noise)
        ex = (n3 - 0.5) * 1.6; ez = (n4 - 0.5) * 1.6; pv, _ = s.near(s.pvc, X, Z, 0); pa = sstep(0.43, 0.57, s.smp(s.pvf, X, Z) + (n3 - 0.5) * 0.22) * np.where(pv >= 16, sstep(0.69, 0.75, n4 + n2 * 0.5), 1); pv = np.where(pa > 0.02, pv & 15, 0); dirt = P('dirt'); col0 = col.copy(); mat0 = mat.copy()
        stone = {1: ((124, 116, 102), 'cobble'), 2: ((178, 152, 114), 'flag'), 3: ((78, 76, 84), 'dark'), 5: ((96, 92, 88), 'flag'), 7: ((132, 142, 158), 'flag')}
        for c, (rgb, mk) in stone.items():
            m = pv == c
            if m.any(): col[m] = np.array(rgb, np.float32) * (0.86 + 0.26 * n2[m] + 0.1 * (n3[m] - 0.5))[:, None]; mat[m] = MAT[mk]
        m = pv == 4; col[m] = dirt[m] * (0.8 + 0.3 * n2[m])[:, None] * 0.96; mat[m] = MAT['soil']
        m = pv == 6; fur = np.sin(Z * 4.6 + n4 * 2.5) * 0.5 + 0.5; col[m] = dirt[m] * (0.6 + 0.22 * fur[m] + 0.12 * n3[m])[:, None]; mat[m] = MAT['farm']
        col = col0 + (col - col0) * pa[..., None]; mat = np.where(pa > 0.5, mat, mat0); pv = np.where(pa > 0.5, pv, 0)   # soft, anti-aliased edges
        # roads: trodden earth with soft, wandering edges
        w = 2.5 + 1.5 * n2; rdm = (1 - sstep(w - 1.0, w + 0.7, road + (n3 - 0.5) * 1.6)) * (pv == 0); rut = 1 - 0.1 * np.exp(-((road - 0.85) / 0.3) ** 2)
        col = col + (dirt * (0.88 + 0.22 * n4)[..., None] * rut[..., None] - col) * (rough(rdm) * 0.94)[..., None]; mat[(rdm > 0.55) & (mat != MAT['snow'])] = MAT['soil']
        # rock of ridges and mountains
        rk = sstep(0.3, 0.62, ridge + (n4 - 0.5) * 0.5); rc = P('rock') * (0.78 + 0.4 * n2 + 0.16 * (n3 - 0.5))[..., None]
        deep = sstep(26, 60, rd); strat = 0.9 + 0.2 * ridged(X / 23, Z / 23, 3, 305); rc = rc * (1 + (strat - 1) * deep)[..., None]
        if not s.void:
            fo = deep * sstep(0.5, 0.62, fbm(X / 44, Z / 44, 3, 306)) * (~snow) * (wg > 0.4) * 0.6; rc = rc + (np.array([52, 66, 38], np.float32) - rc) * fo[..., None]
            sn = deep * snow * sstep(0.35, 0.6, fbm(X / 37, Z / 37, 3, 307)); rc = rc + (np.array([232, 236, 242], np.float32) - rc) * sn[..., None]
        else: rc = rc * (1 - sstep(4, 16, rd) * 0.86)[..., None]
        rc = rc + (col * 0.72 - rc) * ((1 - sstep(2, 14, rd)) * 0.6)[..., None]; col = col + (rc - col) * rough(rk, 0.5)[..., None]; mat[rk > 0.5] = MAT['rock'] if not s.void else MAT['cave']
        # light: slopes, and a little shadow at the foot of rock
        sh = np.clip(0.6 + 0.4 * shade, 0.42, 1.4); sh = np.where(rk > 0.3, np.clip(0.42 + 0.58 * shade, 0.3, 1.55), sh); col *= sh[..., None]
        col *= (1 - 0.16 * np.exp(-((ridge - 0.25) / 0.16) ** 2))[..., None]
        # shallows you can wade: swamp water, ice, salt
        pm = sstep(0.42, 0.58, pool + (n3 - 0.5) * 0.25)
        if pm.max() > 0.01:
            pc = np.where((wtype == 6)[..., None], np.array([172, 200, 218], np.float32) * (0.9 + 0.2 * n2)[..., None], np.where((wsand > 0.9)[..., None], np.array([228, 226, 216], np.float32) * (0.92 + 0.14 * n2)[..., None], np.array([52, 66, 44], np.float32) * (0.8 + 0.5 * n2)[..., None]))
            col = col * (1 - 0.25 * np.exp(-((pm - 0.3) / 0.25) ** 2))[..., None]; col = col + (pc - col) * (rough(pm, 0.4) * 0.88)[..., None]; mat[pm > 0.5] = np.where(wtype == 6, MAT['ice'], np.where(wsand > 0.9, MAT['salt'], MAT['swamp']))[pm > 0.5]
        # shores and water
        lava = wat == 4
        bm = (1 - sstep(beach * 0.45, beach * (0.9 + 0.5 * n1), wsd + (n4 - 0.5) * 3)) * (wsd > -1) * (rk < 0.5) * (pv == 0)
        col = col + (P('shore') * (0.9 + 0.2 * n2)[..., None] - col) * (bm * 0.92)[..., None]; mat[(bm > 0.5) & (mat != MAT['snow']) & (mat != MAT['rock'])] = MAT['sand']
        col *= (1 - 0.22 * (1 - sstep(0.0, 1.6, wsd)))[..., None]
        dpt = np.maximum(-wsd, 0); wm = sstep(-0.35, 0.15, -wsd)
        sea = np.array([92, 152, 148], np.float32) + (np.array([52, 106, 122], np.float32) - np.array([92, 152, 148], np.float32)) * sstep(0, 9, dpt)[..., None]; sea = sea + (np.array([34, 78, 104], np.float32) - sea) * sstep(8, 46, dpt)[..., None]
        fresh = np.array([78, 122, 118], np.float32) + (np.array([40, 80, 92], np.float32) - np.array([78, 122, 118], np.float32)) * sstep(0, 7, dpt)[..., None]
        if lava.any() or (wtype == 4).any():
            cr = ridged(X / 6.5, Z / 6.5, 3, 311); lv = np.array([255, 196, 60], np.float32) + (np.array([226, 84, 16], np.float32) - np.array([255, 196, 60], np.float32)) * sstep(0.04, 0.4, cr)[..., None]; lv = lv + (np.array([52, 24, 20], np.float32) - lv) * (np.clip(sstep(0.36, 0.6, cr + (n3 - 0.5) * 0.3 + (hn - 0.5) * 0.12), 0, 1) * 0.93)[..., None]
            glow = np.exp(-np.maximum(wsd, 0) / 3.2) * (s.near(ndi.maximum_filter(R.wat == 4, 9), X, Z, False)[0]) * (wsd > 0); col = col + np.array([150, 50, 6], np.float32) * (glow * 0.55)[..., None]
        else: lv = sea
        wc = np.where(lava[..., None], lv, np.where((wat == 2)[..., None], fresh, sea)) * (0.95 + 0.1 * n2)[..., None]
        col = col + (wc - col) * wm[..., None]; mat[wm > 0.5] = np.where(lava, MAT['lava'], MAT['water'])[wm > 0.5]
        # lava lies in a channel sunk below the ground: the far bank shows its rock face dropping to the flow, the banks are scorched crust
        if lava.any():
            c45 = 0.7071; Dw = 2.3; tt = np.ones(X.shape, np.float32)
            for q in range(8, 0, -1):
                up = s.smp(F['wsd'], X - Dw * q / 8 * c45, Z - Dw * q / 8 * c45, cval=None); tt = np.where(up > 0.05, q / 8, tt)
            wall = lava & (wsd < 0.1) & (tt < 1); gxs = (X - Z) * c45; face = (0.62 + 0.38 * fbm(gxs / 0.55, tt * 2.2 + Z * 0.02, 3, 320)) * (0.8 + 0.2 * np.sin(tt * 21 + n3 * 5)) * (0.9 + 0.2 * hn)
            wcol = np.array([46, 38, 38], np.float32) * face[..., None] + np.array([255, 120, 20], np.float32) * (np.clip(tt, 0, 1) ** 3 * 0.55)[..., None]; wcol = wcol + (np.array([112, 98, 92], np.float32) * (0.8 + 0.4 * n2)[..., None] - wcol) * (tt < 0.14)[..., None] * 0.75
            col = np.where(wall[..., None], wcol, col); mat[wall] = MAT['rock'] if not s.void else MAT['cave']
            under = lava & ~wall & (s.smp(F['wsd'], X - (Dw + 0.7) * c45, Z - (Dw + 0.7) * c45, cval=None) > 0.05); col = np.where(under[..., None], col * 0.62, col)       # the wall's shadow on the flow
            lip = (wsd > 0) & (wsd < 0.9) & (s.near(ndi.maximum_filter(R.wat == 4, 5), X, Z, False)[0] > 0); crust = np.array([34, 28, 28], np.float32) * (0.75 + 0.5 * n2 + 0.3 * (hn - 0.5))[..., None]; kk = (1 - sstep(0.25, 0.9, wsd + (n3 - 0.5) * 0.5)) * lip
            col = col + (crust - col) * (kk * 0.85)[..., None]
        if s.void: col[~inreg] = 0
        col = col * (1 + (hn - 0.5) * 0.11 + (n3 - 0.5) * 0.10)[..., None]   # coarse grain over everything: no surface is left smooth
        return np.clip(col, 0, 255).astype(np.uint8), mat[::1, ::1], inreg

def export(R, out, void=False, procs=4):
    import multiprocessing as mp
    global _E; _E = Exp(R, out, void); bl = _E.blocks()
    with mp.get_context('fork').Pool(procs) as pool: res = pool.starmap(_blk, bl, chunksize=2)
    return res
def _blk(bi, bj): return _E.block(bi, bj)
