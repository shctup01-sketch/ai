# Floors of the built dungeons, as overlay tiles like patterns.py makes (mid grey changes nothing), but laid in slabs that run with the
# walls (the map axes, i.e. diagonally on screen) and drawn at twice the detail (1024x512 for 19.08 x 19.92 m of ground):
#   dcrypt  long worn ledger stones in bond, some carved with a border and a cross, moss in the joints
#   dtower  a polished marble chequer with inlaid border lines, corner studs and a rune ring cut into a slab here and there
#   dprison small rough setts in bond, drain gutters with iron grates, missing and cracked stones, rust and old stains
# python3 dunfloor.py <rpg/world> [preview dir]
import sys, numpy as np
from PIL import Image
W, H = 1024, 512; PX, PZ = 19.08, 19.92
u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
def pn(fx, fz, seed):
    r = np.random.default_rng(seed); g = r.random((fz, fx)); x = u * fx; z = v * fz; xi = np.floor(x).astype(int); zi = np.floor(z).astype(int); a = x - xi; b = z - zi; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b)
    return g[zi % fz, xi % fx] * (1 - a) * (1 - b) + g[zi % fz, (xi + 1) % fx] * a * (1 - b) + g[(zi + 1) % fz, xi % fx] * (1 - a) * b + g[(zi + 1) % fz, (xi + 1) % fx] * a * b
def pf(f, seed, o=4): return sum(pn(f * 2 ** k, f * 2 ** k, seed + k) * 0.5 ** k for k in range(o)) / sum(0.5 ** k for k in range(o))
def emb(h, k=1.0):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * PX / W); gz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * PZ / H); return (gx * 0.62 + gz * 0.78) * -k
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def lattice(N, row, seed):
    """slabs along the map axes. row(j) -> (length in units, offset in units) of the slabs in row j. Returns the unit length in m,
    la/lb = metres from the slab's centre along and across the row, ha/hb = its half sizes, R(k) = a random number per slab, i, j"""
    L = np.hypot(PX, PZ) / N; al = (u + v) * N / 2; be = (u - v) * N / 2; j = np.floor(be).astype(int); ra = np.ones_like(al); off = np.zeros_like(al)
    for jj in np.unique(j): m = j == jj; ra[m], off[m] = row(int(jj))
    i = np.floor((al + off) / ra).astype(int); ca = (i + 0.5) * ra - off; cb = j + 0.5; la = (al - ca) * L; lb = (be - cb) * L
    kx = np.round(((ca + cb) / N % 1) * 8 * N).astype(int) % (8 * N); kz = np.round(((ca - cb) / N % 1) * 8 * N).astype(int) % (8 * N); key = kx + 8 * N * kz
    def R(k): return np.random.default_rng(seed * 1000 + k).random((8 * N) ** 2)[key]
    return L, la, lb, ra * L / 2, np.full_like(al, L / 2), R, i, j
def slabs(la, lb, ha, hb, R, seed, joint, bevel, rag, tone, crackp, tiltk=0.2):
    e = np.minimum(ha - np.abs(la), hb - np.abs(lb)); e = e + (pf(90, seed + 1, 2) - 0.5) * joint * rag + (pf(34, seed + 2, 2) - 0.5) * joint * rag * 0.8
    cor = np.minimum(ha - np.abs(la), 1e9) + np.minimum(hb - np.abs(lb), 1e9) - e * 2; e = e - np.clip(1 - cor / (joint * 5), 0, 1) * joint * 0.9      # corners knocked off
    gx = (np.roll(e, -1, 1) - np.roll(e, 1, 1)) / (2 * PX / W); gz = (np.roll(e, -1, 0) - np.roll(e, 1, 0)) / (2 * PZ / H); gl = np.hypot(gx, gz) + 1e-6
    lit = -(gx * -0.62 + gz * -0.78) / np.maximum(gl, 0.6); lip = np.clip(1 - (e - joint) / bevel, 0, 1) * (e > joint * 0.6); groove = np.clip(1 - e / joint, 0, 1); gdeep = np.clip(1 - e / (joint * 0.45), 0, 1)
    ta = R(1) * 6.283; tilt = (la * np.cos(ta) + lb * np.sin(ta)) / np.maximum(ha, hb)
    ca = R(2) * 3.1416; cd = la * np.cos(ca) + lb * np.sin(ca) - (R(3) - 0.5) * 0.5 * hb + (pf(46, seed + 4, 2) - 0.5) * 0.1; has = R(4) < crackp
    crack = np.clip(1 - np.abs(cd) / 0.012, 0, 1) * has * (e > joint); crlit = np.clip(1 - np.abs(cd - 0.022) / 0.014, 0, 1) * has * (e > joint * 2)
    pit = (pf(190, seed + 5, 1) > 0.9) * (pf(36, seed + 6, 2) > 0.5) * (e > joint * 1.5)
    face = (R(5) - 0.5) * tone + tilt * tiltk + (pf(64, seed + 9, 3) - 0.5) * 0.26 + (pf(240, seed + 11, 1) - 0.5) * 0.1
    a = face + lit * lip * 0.6 - crack * 0.62 + crlit * 0.18 - pit * 0.3
    return a, e, groove, gdeep, lit
def save(name, a, tint, std, dst):
    a = a - a.mean(); l = a / (a.std() + 1e-6) * std; o = 128 + l[..., None] + tint; im = Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)); im.save('%s/m_%s.webp' % (dst, name), quality=88, method=6)
    if len(sys.argv) > 2: im.save('%s/%s.png' % (sys.argv[2], name))
    print(name, 'std %.1f' % np.asarray(im.convert('L')).std())
dst = sys.argv[1]; Z3 = lambda: np.zeros((H, W, 3), np.float32)
# ---------------- crypt ----------------
def crypt():
    S = 11; row = lambda j: (1, 0) if j % 3 == 2 else (2, (j % 6) // 1 % 2 * 1.0 if j % 3 == 0 else 0.5)
    L, la, lb, ha, hb, R, i, j = lattice(24, row, S); a, e, groove, gdeep, lit = slabs(la, lb, ha, hb, R, S, 0.03, 0.075, 1.5, 0.5, 0.2)
    long = ha > hb * 1.5; led = long & (R(7) < 0.16)                                    # a ledger stone: a cut border and a cross
    bd = np.minimum(ha - np.abs(la), hb - np.abs(lb)); cut = np.clip(1 - np.abs(bd - 0.17) / 0.018, 0, 1)
    cx = la + ha * 0.35; cross = np.maximum(np.clip(1 - np.abs(lb) / 0.028, 0, 1) * (np.abs(cx) < 0.34), np.clip(1 - np.abs(cx + 0.1) / 0.028, 0, 1) * (np.abs(lb) < 0.2))
    lines = np.clip(1 - np.abs((la - ha * 0.2) % 0.16 - 0.08) / 0.014, 0, 1) * (np.abs(lb) < 0.24) * (la > -ha * 0.1) * (la < ha * 0.62) * (pf(60, S + 20, 2) > 0.42)
    carve = np.maximum(np.maximum(cut, cross), lines * 0.7) * led * (e > 0.05); a = a - carve * 0.42 + np.roll(carve, (2, 2), (0, 1)) * 0.2
    worn = sst(0.5, 0.72, pf(3, S + 7, 3)); a = a * (1 - worn * 0.3) + worn * 0.1; sunk = (R(8) > 0.92); a = a - sunk * 0.16
    grit = np.clip((pf(10, S + 8, 3) - 0.48) / 0.15, 0, 1); a = a * (1 - groove) + groove * (-0.78 - gdeep * 0.3 + grit * 0.25 + (pf(160, S + 10, 1) - 0.5) * 0.25); a = a - grit * np.clip(1 - e / 0.1, 0, 1) * 0.16
    damp = sst(0.56, 0.7, pf(5, S + 30, 4)); a = a - damp * 0.16
    moss = np.clip(1 - e / 0.09, 0, 1) * sst(0.45, 0.62, pf(7, S + 31, 3)) + damp * 0.25 * (pf(90, S + 32, 2) > 0.5); t = Z3(); t[..., 0] -= moss * 9; t[..., 1] += moss * 7; t[..., 2] -= moss * 12
    return a, t
# ---------------- tower ----------------
def tower():
    S = 23; L, la, lb, ha, hb, R, i, j = lattice(20, lambda j: (1, 0), S); a, e, groove, gdeep, lit = slabs(la, lb, ha, hb, R, S, 0.016, 0.035, 0.5, 0.12, 0.05, 0.08)
    chk = ((i + j) % 2) * 2 - 1.0; bd = np.minimum(ha - np.abs(la), hb - np.abs(lb)); a = a + chk * 0.3
    vn = np.abs(pf(9, S + 40, 4) - 0.5); vein = np.clip(1 - vn / 0.012, 0, 1) * sst(0.4, 0.6, pf(4, S + 41, 2)); vn2 = np.abs(pf(14, S + 42, 3) - 0.5); vein2 = np.clip(1 - vn2 / 0.008, 0, 1)
    a = a + vein * 0.2 * -chk + vein2 * 0.1 + (pf(6, S + 43, 3) - 0.5) * 0.22                                           # veins: light in the dark slabs, grey in the pale
    inlay = np.clip(1 - np.abs(bd - 0.13) / 0.014, 0, 1) * (bd > 0.05); a = a - inlay * 0.3 * chk
    stud = np.clip(1 - (np.abs(np.abs(la) - ha) + np.abs(np.abs(lb) - hb)) / 0.15, 0, 1); studm = stud > 0.02; a = np.where(studm, 0.34 - (stud < 0.2) * 0.55 + lit * 0.0, a)     # a pale diamond set in every corner, ringed dark
    rune = (R(7) < 0.09) & (chk < 0); r = np.hypot(la, lb); ring = np.maximum(np.clip(1 - np.abs(r - 0.42) / 0.016, 0, 1), np.clip(1 - np.abs(r - 0.34) / 0.01, 0, 1))
    ang = np.arctan2(lb, la) + R(9) * 6.283; tick = np.clip(1 - np.abs((ang % (6.283 / 12)) - 6.283 / 24) / 0.05, 0, 1) * (r > 0.34) * (r < 0.42)
    star = np.clip(1 - np.abs((np.abs(la) + np.abs(lb)) - 0.26) / 0.012, 0, 1) + np.clip(1 - np.abs(np.maximum(np.abs(la), np.abs(lb)) - 0.19) / 0.012, 0, 1)
    g = np.clip(ring + tick * 0.8 + star * (r < 0.3), 0, 1) * rune; halo = np.clip(1 - r / 0.6, 0, 1) ** 2 * rune; a = a + g * 0.75 + halo * 0.1
    a = a * (1 - groove) + groove * (-0.6 - gdeep * 0.3); t = Z3(); t[..., 0] -= g * 34 + halo * 8; t[..., 1] += g * 6 + halo * 2; t[..., 2] += g * 34 + halo * 10
    t[..., 0] += studm * 5; t[..., 1] += studm * 3; t[..., 2] -= studm * 9                                              # the studs a touch of brass
    return a, t
# ---------------- prison ----------------
def prison():
    S = 37; gut = lambda j: j % 10 == 4; row = lambda j: (2, 0.0) if gut(j) else (2, 1.0 if j % 2 else 0.0)
    L, la, lb, ha, hb, R, i, j = lattice(40, row, S); a, e, groove, gdeep, lit = slabs(la, lb, ha, hb, R, S, 0.034, 0.08, 2.2, 0.62, 0.3, 0.3)
    gone = (R(7) < 0.035); a = np.where(gone & (e > 0.02), -0.62 + (pf(120, S + 50, 2) - 0.5) * 0.4 + lit * np.clip(1 - e / 0.1, 0, 1) * -0.3, a)                      # a sett gone, the hole full of dirt
    worn = sst(0.5, 0.7, pf(4, S + 7, 3)); a = a * (1 - worn * 0.25) + worn * 0.08; grit = np.clip((pf(12, S + 8, 3) - 0.46) / 0.15, 0, 1)
    a = a * (1 - groove) + groove * (-0.8 - gdeep * 0.3 + grit * 0.22 + (pf(200, S + 10, 1) - 0.5) * 0.25); a = a - grit * np.clip(1 - e / 0.09, 0, 1) * 0.18
    G = np.zeros_like(a, bool)
    for jj in np.unique(j):
        if gut(int(jj)): G |= j == jj
    ch = np.clip(1 - np.abs(lb) / 0.2, 0, 1); chan = sst(0.0, 0.5, ch) * G; a = np.where(G, a * 0.45 - chan * 0.55 + emb(chan * 0.12, 1.0) * 0.9, a)                     # the gutter: a dished channel down the row
    grate = G & (i % 5 == 2) & (np.abs(la) < 0.5) & (np.abs(lb) < 0.25); bars = np.clip(1 - np.abs((la + 0.5) % 0.125 - 0.0625) / 0.022, 0, 1); frame = (np.abs(la) > 0.45) | (np.abs(lb) > 0.2)
    a = np.where(grate, np.where(frame, -0.1 + lit * 0.0, -0.95 + bars * 0.85), a)
    stain = sst(0.6, 0.72, pf(6, S + 60, 4)); a = a - stain * 0.3; wet = sst(0.3, 0.9, chan) * G
    rust = np.zeros_like(a)
    near = np.clip(1 - np.hypot(la, lb * 2.2) / 1.1, 0, 1) * (G & (i % 5 == 2)); rust = near * (pf(40, S + 61, 3) > 0.45) + grate * (bars > 0.3) * 0.8 + stain * 0.5 * (pf(5, S + 62, 2) > 0.5)
    t = Z3(); t[..., 0] += rust * 13; t[..., 1] -= rust * 1; t[..., 2] -= rust * 12; t[..., 0] -= wet * 3; t[..., 2] += wet * 4
    return a, t
a, t = crypt(); save('dcrypt', a, t, 27, dst); a, t = tower(); save('dtower', a, t, 25, dst); a, t = prison(); save('dprison', a, t, 27, dst)
