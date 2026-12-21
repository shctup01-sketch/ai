# 드라엔 시장 (the market): 2 x 2 blocks (512 m square) far to the east of the continent (blocks 48_48 .. 49_49), written straight into
# rpg/world: g_*.webp ground colour, d_*.png cells (R bit0 blocked / bit1 no monsters, G zone, B material), o_*.bin props, and
# world.json: the blocks, the zone, the exit portal and "mkt" (the vending lots and the NPCs the game places there).
#   python3 tools/world/mkmarket.py          (after mkpack.py: the zz_mk_* props must be in props.json)
# The plaza: about 370 m square of dressed slabs. A fountain square in the middle (compass-star inlay, lamp rings, benches); two
# main avenues (30 m north-south from the gate, 24 m east-west) cross there and stay clear of stalls; the four quarters between them
# are vending districts: pitches in rows facing south, 9 m apart with a cross aisle after every six, rows 11 m apart with a wide
# aisle after every four, lamps at the aisle crossings. The big trade stalls, tents and wagons line the rim facing in; houses stand
# behind them; a wall with the market gate closes the south side, the exit just outside the arch.
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = 'rpg/world'; BI = BJ = 48; NB = 2; WB = 256; SZ = NB * WB; OX, OZ = BI * WB, BJ * WB     # 2 x 2 blocks: 512 m square
J = json.load(open(D + '/props.json')); PN = list(J['props']); PR = J['props']; W = json.load(open(D + '/world.json'))
MATN = ['soil', 'grass', 'sand', 'rock', 'cobble', 'flag', 'dark', 'water', 'lava', 'snow', 'farm', 'swamp', 'ice', 'litter', 'salt', 'cave', 'dcrypt', 'dtower', 'dprison', 'plaza']
MI = {n: i for i, n in enumerate(MATN)}
rng = np.random.default_rng(48)
CX, CZ = 256.0, 252.0                      # fountain
PX0, PX1, PZ0, PZ1, PR_ = 70.0, 442.0, 66.0, 440.0, 22.0   # plaza (rounded rect), about 370 m square
GATE_Z = 446.0
AVW, AVE = 15.0, 12.0                      # half widths of the main avenues (north-south, east-west); the fountain square keeps r 36 free
SQR = 36.0
# ---------------------------------------------------------------- props
props = []   # (name, x, z)
def put(n, x, z):
    if n not in PR: raise SystemExit('no prop ' + n)
    props.append((n, float(x), float(z)))
# the fountain, the lamp ring, benches facing it, planters between
put('zz_mk_fountain', CX, CZ)
for k in range(8):
    a = (k + 0.5) * math.pi / 4; put('zz_mk_lamp', CX + math.cos(a) * 17, CZ + math.sin(a) * 17)
for n, dx, dz in (('zz_mk_bench_0', 0, -11.5), ('zz_mk_bench_1', 0, 11.5), ('zz_mk_bench_2', -12.5, 0), ('zz_mk_bench_3', 12.5, 0)):
    put(n, CX + dx, CZ + dz)
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4; put('zz_mk_planter', CX + math.cos(a) * 12.2, CZ + math.sin(a) * 12.2)
# the outer ring of the fountain square: lamps and planters on a 32 m circle, gaps where the avenues come in
for k in range(16):
    a = k * math.pi / 8 + math.pi / 16; x, z = CX + math.cos(a) * 32, CZ + math.sin(a) * 32
    if abs(x - CX) < AVW + 1 or abs(z - CZ) < AVE + 1: continue
    put('zz_mk_lamp' if k % 2 else 'zz_mk_planter', x, z)
# the vending lots, in four districts round the square. In each district the pitches stand in rows facing south (the shoppers' side),
# 9 m apart along a row with a 15 m cross aisle after every six, the rows 11 m apart with a 20 m aisle after every four; nothing on
# the two main avenues or in the fountain square, so the market stays walkable with every pitch taken
def cols(x0, x1):
    out, x, k = [], x0, 0
    while x + 2.1 <= x1:
        out.append(x); k += 1; x += 9 + (6 if k % 6 == 0 else 0)
    return out
def rows(z0, z1):
    out, z, k = [], z0, 0
    while z + 0.9 <= z1:
        out.append(z); k += 1; z += 11 + (9 if k % 4 == 0 else 0)
    return out
CW = cols(PX0 + 22, CX - AVW - 4); CE = [2 * CX - x - 0.6 for x in CW][::-1]
RN = rows(PZ0 + 22, CZ - AVE - 3); RS = rows(CZ + AVE + 6.5, PZ1 - 22)
LOTS = []
for z in RN + RS:
    for x in CW + CE:
        if math.hypot(x - CX, z - CZ) < SQR + 4: continue
        LOTS.append((x, z))
# street furniture on the district aisles: a lamp at every cross-aisle crossing, planters at the ends of the rows
def gaps(v, step):
    return [(v[i] + v[i + 1]) / 2 + (0.3 if step == 'x' else 0.6) for i in range(len(v) - 1) if v[i + 1] - v[i] > 12]
GX_ = gaps(CW, 'x') + gaps(CE, 'x'); GZ_ = gaps(RN, 'z') + gaps(RS, 'z')
for x in GX_:
    for z in GZ_: put('zz_mk_lamp', x, z)
for z in RN + RS:
    for x in (CW[0] - 7, CE[-1] + 7.6): put('zz_mk_planter', x, z - 0.2)
# the main avenues: lamps both sides every 26 m, benches and planters between
for z in np.arange(PZ0 + 20, PZ1 - 12, 26):
    if abs(z - CZ) < SQR + 4: continue
    for x in (CX - AVW + 1.2, CX + AVW - 1.2): put('zz_mk_lamp', x, z)
    if int(z) % 52 < 26:
        for x in (CX - AVW + 3.2, CX + AVW - 3.2): put('zz_mk_bench_2' if x < CX else 'zz_mk_bench_3', x, z + 13)
for x in np.arange(PX0 + 20, PX1 - 12, 26):
    if abs(x - CX) < SQR + 4: continue
    for z in (CZ - AVE + 1.2, CZ + AVE - 1.2): put('zz_mk_lamp', x, z)
    put('zz_mk_planter', x + 13, CZ - AVE + 1.6); put('zz_mk_planter', x + 13, CZ + AVE - 1.6)
BAN = 'zz_mk_banner_0' if 'zz_mk_banner_0' in PR else 'zz_mk_banner'
for x in (CX - 6.5, CX + 6.5): put(BAN, x, PZ1 - 4.5)
for k in range(1, 6):
    for x in (CX - AVW + 0.6, CX + AVW - 0.6): put(BAN, x, PZ1 - 4.5 - k * 44)
put('zz_mk_board', CX - 19, PZ1 - 6.5); put('zz_mk_board', CX + 19.6, PZ1 - 6.5)
# the rim: the big stalls, tents and wagons facing in, goods stacked between; then houses behind
RIM = ['zz_mk_stall_a_0', 'zz_mk_stall_b_0', 'zz_mk_stall_c_0', 'zz_mk_crates_0', 'zz_mk_stall_b_0', 'zz_mk_stall_a_0', 'zz_mk_tent_0', 'zz_mk_stall_c_0', 'zz_mk_crates_1', 'zz_mk_stall_a_0', 'zz_mk_stall_b_0', 'zz_mk_cart_1']
k = 0
for x in np.arange(PX0 + 26, PX1 - 22, 8.6):
    if abs(x - CX) < AVW: continue
    n = RIM[k % len(RIM)]; k += 1; put(n, x, PZ0 + (4.8 if 'tent' in n else 6.3))
RW = ['zz_mk_stall_a_2', 'zz_mk_crates_0', 'zz_mk_stall_b_2', 'zz_mk_tent_2', 'zz_mk_stall_c_2', 'zz_mk_crates_1', 'zz_mk_cart_0']
RE = ['zz_mk_stall_b_1', 'zz_mk_crates_1', 'zz_mk_stall_c_1', 'zz_mk_tent_1', 'zz_mk_stall_a_1', 'zz_mk_crates_0', 'zz_mk_cart_1']
k = 0
for z in np.arange(PZ0 + 26, PZ1 - 24, 10.5):
    if abs(z - CZ) < AVE + 2: continue
    put(RW[k % len(RW)], PX0 + 4.6, z); put(RE[k % len(RE)], PX1 - 4.6, z); k += 1
HN = ['house_royal_2', 'house_wind_3', 'house_royal_6', 'house_wind_6', 'house_royal_3', 'house_wind_2', 'house_royal_7', 'house_wind_7', 'house_royal_5']
for k, x in enumerate(np.arange(PX0 - 6, PX1 + 8, 17.5)): put(HN[k % len(HN)], x, PZ0 - 22 + (k % 2) * 3)
HS = ['house_wind_1', 'house_royal_1', 'house_wind_5', 'house_royal_0', 'house_wind_0', 'house_royal_4', 'house_wind_4']
for k, z in enumerate(np.arange(PZ0 + 6, PZ1 - 4, 18.5)):
    put(HS[k % len(HS)], PX0 - 18 - (k % 2) * 2, z); put(HS[(k + 3) % len(HS)], PX1 + 18 + (k % 2) * 2, z)
# the south wall with the gate in the middle
wl = PR['zz_mk_wall']['poly']; WL = max(p[0] for p in wl) - min(p[0] for p in wl) - 0.15
gp = PR['zz_mk_gate']['poly']; GH = max(p[0] for p in gp)
x = CX - GH - WL / 2
while x > PX0 - 26: put('zz_mk_wall', x, GATE_Z); x -= WL
x = CX + GH + WL / 2
while x < PX1 + 26: put('zz_mk_wall', x, GATE_Z); x += WL
put('zz_mk_gate', CX, GATE_Z)
# trees and bushes round the outside (behind the houses, south of the wall)
TREES = ['oak_0', 'oak_1', 'oak_2', 'oak_small_0', 'oak_small_1', 'pine_0', 'pine_1', 'oak_autumn_0']
def scatter(x0, x1, z0, z1, n, pool):
    for _ in range(n): put(pool[rng.integers(len(pool))], rng.uniform(x0, x1), rng.uniform(z0, z1))
scatter(10, SZ - 10, 6, PZ0 - 36, 70, TREES); scatter(6, PX0 - 34, 40, GATE_Z, 46, TREES); scatter(PX1 + 34, SZ - 6, 40, GATE_Z, 46, TREES)
scatter(14, SZ - 14, GATE_Z + 14, SZ - 6, 80, TREES); scatter(30, SZ - 30, GATE_Z + 6, GATE_Z + 18, 60, ['bush_0', 'bush_1', 'bush_2', 'flowers_0', 'flowers_1', 'flowers_2'])
scatter(30, SZ - 30, PZ0 - 34, PZ0 - 28, 30, ['bush_0', 'bush_1', 'flowers_0', 'flowers_3'])
# small life on the paving: weeds in the joints along the kerb, the wall foot and round the fountain basin; grit and pebbles kicked
# against the rim, the lamp bases and the goods; never on a vending lot or in the middle of an avenue
def okspot(x, z, m=2.6):
    if any(abs(x - lx) < m + 1.2 and abs(z - lz) < m for lx, lz in LOTS): return False
    if abs(x - CX) < AVW - 3 or abs(z - CZ) < AVE - 3: return False
    return True
def inplz(x, z, pad): return PX0 + pad < x < PX1 - pad and PZ0 + pad < z < PZ1 - pad
TUF = ['tuft_green_%d' % k for k in range(8) if 'tuft_green_%d' % k in PR] + ['tuft_dry_%d' % k for k in range(4) if 'tuft_dry_%d' % k in PR]
PEB = ['pebbles_salt_%d' % k for k in range(7) if 'pebbles_salt_%d' % k in PR]
k = 0
while k < 240:                                 # along the rim, inside the kerb
    t = rng.random(); side = rng.integers(4); d = rng.uniform(0.8, 4.5)
    x, z = [(PX0 + 6 + t * (PX1 - PX0 - 12), PZ0 + d), (PX0 + 6 + t * (PX1 - PX0 - 12), PZ1 - d), (PX0 + d, PZ0 + 6 + t * (PZ1 - PZ0 - 12)), (PX1 - d, PZ0 + 6 + t * (PZ1 - PZ0 - 12))][side]
    if not okspot(x, z): continue
    pool = TUF if rng.random() < 0.55 else PEB; put(pool[rng.integers(len(pool))], x, z); k += 1
for n0, x0, z0 in list(props):                 # at lamp and planter feet, by the goods
    if n0.startswith(('zz_mk_lamp', 'zz_mk_planter', 'zz_mk_crates', 'zz_mk_cart')) and inplz(x0, z0, 0):
        for _ in range(rng.integers(1, 3)):
            a2 = rng.random() * 6.28; r2 = rng.uniform(0.9, 2.2); x, z = x0 + math.cos(a2) * r2, z0 + math.sin(a2) * r2 * 0.8
            if okspot(x, z, 2.2): put(PEB[rng.integers(len(PEB))] if rng.random() < 0.6 else TUF[rng.integers(len(TUF))], x, z)
for k in range(12):                            # weeds where the basin meets the paving
    a2 = rng.random() * 6.28; put(TUF[rng.integers(len(TUF))], CX + math.cos(a2) * 5.3, CZ + math.sin(a2) * 5.0)
k = 0
while k < 60:                                  # loose grit anywhere in the open
    x, z = rng.uniform(PX0 + 4, PX1 - 4), rng.uniform(PZ0 + 4, PZ1 - 4)
    if okspot(x, z) and np.hypot(x - CX, z - CZ) > 7: put(PEB[rng.integers(len(PEB))], x, z); k += 1
for n, *_ in props:
    if n not in PR: raise SystemExit(n)
# ---------------------------------------------------------------- cells (0.5 m) and ground colour (4 px/m across, 2 px/m down)
N = SZ * 2; yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / 2.0      # cell centres, metres
def rrect(x, z, x0, x1, z0, z1, r):
    qx = np.maximum(np.maximum(x0 + r - x, x - (x1 - r)), 0); qz = np.maximum(np.maximum(z0 + r - z, z - (z1 - r)), 0)
    return np.hypot(qx, qz) - r + np.minimum(np.maximum(np.maximum(x0 - x, x - x1), np.maximum(z0 - z, z - z1)), 0) * (np.hypot(qx, qz) == 0)
dplaza = rrect(xx, yy, PX0, PX1, PZ0, PZ1, PR_)          # < 0 inside the plaza
dfo = np.hypot(xx - CX, yy - CZ)
mat = np.full((N, N), MI['grass'], np.uint8)
street = rrect(xx, yy, PX0 - 8, PX1 + 8, PZ0 - 8, PZ1 + 6, PR_ + 8) < 0
mat[street] = MI['cobble']; mat[dplaza < 0] = MI['plaza']; mat[dfo < 13.4] = MI['flag']
# soil worn in front of the houses and under the trees; a dirt path out of the gate
def vn(sc, seed, x=xx, z=yy):
    r = np.random.default_rng(seed); g = r.random((int(SZ / sc) + 2, int(SZ / sc) + 2))
    u, v = x / sc, z / sc; i, j = np.floor(u).astype(int), np.floor(v).astype(int); fx, fz = u - i, v - j; fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz)
    return (g[j, i] * (1 - fx) + g[j, i + 1] * fx) * (1 - fz) + (g[j + 1, i] * (1 - fx) + g[j + 1, i + 1] * fx) * fz
n1 = vn(9, 1); n2 = vn(3, 2); n3 = vn(22, 3)
mat[(~street) & (n1 * 0.7 + n2 * 0.3 > 0.62)] = MI['soil']
mat[(yy > GATE_Z) & (np.abs(xx - CX) < 3.2 + n2 * 1.5) & (yy < GATE_Z + 30)] = MI['soil']
mat[(~street) & (yy < PZ0 - 30) & (n2 > 0.6)] = MI['litter']
# walkable: the plaza and the gate's arch out to the exit; everything else (houses, gardens, the wall's outside) is closed
walk = (dplaza < -0.4) | ((np.abs(xx - CX) < 3.0) & (yy > PZ1 - 2) & (yy < GATE_Z + 5.5))
R = np.where(walk, 2, 3).astype(np.uint8)
foot = Image.new('L', (N, N), 0); fd = ImageDraw.Draw(foot)
for n, x, z in props:
    p = PR[n]; ox, oz = x * 2, z * 2
    if n.startswith('zz_mk_gate'):     # the arch is open: only the two piers stop you
        xs = [q[0] for q in p['poly']]; x0, x1 = min(xs), max(xs); zs = [q[1] for q in p['poly']]; z0, z1 = min(zs), max(zs); pw = (x1 - x0) * 0.31
        for a, b in ((x0, x0 + pw), (x1 - pw, x1)): fd.rectangle([ox + a * 2, oz + z0 * 2, ox + b * 2, oz + z1 * 2], fill=255)
    elif n.startswith('zz_mk_fountain'): r = 4.9 * 2; fd.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    elif n.startswith('zz_mk_tent'):     # the round pavilion: an octagon a little inside its hull
        xs = [q[0] for q in p['poly']]; zs = [q[1] for q in p['poly']]; r = min(max(xs) - min(xs), max(zs) - min(zs)) / 2 * 0.86 * 2; fd.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
    elif p.get('poly'): fd.polygon([(ox + a * 2, oz + b * 2) for a, b in p['poly']], fill=255)
    elif p.get('rad'): r = p['rad'] * 2 * (0.75 if p['c'] == 'tree' else 1); fd.ellipse([ox - r, oz - r, ox + r, oz + r], fill=255)
R[np.array(foot) > 0] = 3
# no slivers: walkable pockets narrower than about 2 m (behind the rim stalls, between crates and the kerb) are closed, so nobody walks
# into a dead end; then only the part joined to the gate stays open
from scipy import ndimage
wk = R == 2; disk = np.hypot(*np.mgrid[-2:3, -2:3]) <= 2.01
wk2 = ndimage.binary_opening(wk, structure=disk)
lb, _ = ndimage.label(wk2); main = lb == lb[int((PZ1 - 10) * 2), int(CX * 2)]
R[wk & ~main] = 3
# the lots stay open here: the game closes a lot while a stand is on it
zi = next(i for i, z in enumerate(W['zones']) if z['n'] == '드라엔 시장') if any(z['n'] == '드라엔 시장' for z in W['zones']) else len(W['zones'])
G = np.full((N, N), zi + 1, np.uint8)
DD = np.stack([R, G, mat], 2)
for j in range(NB):
    for i in range(NB): Image.fromarray(DD[j * 512:(j + 1) * 512, i * 512:(i + 1) * 512], 'RGB').save(f'{D}/d_{BI + i}_{BJ + j}.png', optimize=True)
# ground colour at 1024 x 512
gx = (np.arange(SZ * 4) + 0.5) / 4.0; gz = (np.arange(SZ * 2) + 0.5) / 2.0; GX, GZ = np.meshgrid(gx, gz)
M2 = np.array(Image.fromarray(mat).resize((SZ * 4, SZ * 2), Image.NEAREST))
m1 = vn(9, 1, GX, GZ); m2 = vn(3, 2, GX, GZ); m3 = vn(22, 3, GX, GZ); m4 = vn(1.2, 5, GX, GZ)
col = np.zeros((SZ * 2, SZ * 4, 3), np.float32)
PAL = {'grass': (92, 102, 56), 'soil': (118, 102, 74), 'litter': (78, 76, 44), 'cobble': (122, 114, 100), 'plaza': (156, 146, 128), 'flag': (128, 122, 112)}
for n, c in PAL.items(): col[M2 == MI[n]] = c
k = (m1 - 0.5) * 14 + (m3 - 0.5) * 18 + (m4 - 0.5) * 6
col += k[..., None] * np.array([1, 1, 0.85])
gr = M2 == MI['grass']; col[gr] += ((m2[gr] - 0.5) * 22)[:, None] * np.array([0.6, 1, 0.4])
dpl = rrect(GX, GZ, PX0, PX1, PZ0, PZ1, PR_); dfg = np.hypot(GX - CX, GZ - CZ); ang = np.arctan2(GZ - CZ, GX - CX)
pl = M2 == MI['plaza']
# the plaza: a darker kerb along its rim, foot-polished avenues (lighter), grime near the rim stalls
kerb = (dpl > -1.3) & (dpl < 0) ; col[kerb & pl] *= 0.74
ave = np.exp(-((GX - CX) / (AVW * 0.6)) ** 2) + np.exp(-((GZ - CZ) / (AVE * 0.6)) ** 2) * 0.8
col[pl] += (ave[pl] * 9)[:, None]
rimg = np.clip(1 - (-dpl) / 9, 0, 1) * pl; col -= (rimg * 10)[..., None]
# the compass star round the fountain: sixteen rays of darker stone, every second one long, inside a ring of pale kerb
ray = np.abs(((ang / (2 * np.pi) * 16) % 1) - 0.5) * 2                 # 1 on a ray's axis
lng = (np.floor(ang / (2 * np.pi) * 16 + 0.5) % 2) == 0
rlen = np.where(lng, 25.0, 19.0); inside = (dfg > 13.6) & (dfg < rlen) & (ray > (dfg - 13.6) / (rlen - 13.6) * 0.92 + 0.04)
col[inside & pl] = col[inside & pl] * 0.78 + np.array([70, 58, 44]) * 0.18
for r0, r1, f in ((12.6, 13.6, 1.16), (25.6, 26.4, 0.8), (13.6, 14.1, 0.82)):
    band = (dfg > r0) & (dfg < r1); col[band] *= f
fl = M2 == MI['flag']; col[fl] += ((np.sin(dfg[fl] * 2.2) > 0.7) * -8)[:, None]
# the plaza's colour life: warm and cool stone patches, damp dark stains (round the fountain and in the low corners), spilt oil and
# wine spots by the stalls, dust and straw by the goods, and a dark wet ring at the basin's foot
m5 = vn(6, 7, GX, GZ); m6 = vn(2.2, 8, GX, GZ); m7 = vn(0.9, 9, GX, GZ)
pp = pl | fl
col[pp] += ((m5[pp] - 0.5) * 22)[:, None] * np.array([1.0, 0.85, 0.6])
damp = np.clip((m3 * 0.55 + m5 * 0.45 - 0.6) * 3.2, 0, 1) * pp + np.clip(1 - np.abs(dfg - 5.6) / 1.6, 0, 1) * 0.8 * pp
col *= (1 - damp * 0.2)[..., None]; col -= (damp * 6)[..., None] * np.array([1, 0.6, 0.2])
spot = np.zeros_like(GX)
def win(x0, z0, r):                              # the colour-grid window round a point
    return slice(max(0, int((z0 - r) * 2)), min(SZ * 2, int((z0 + r) * 2) + 1)), slice(max(0, int((x0 - r) * 4)), min(SZ * 4, int((x0 + r) * 4) + 1))
for n0, x0, z0 in props:
    if n0.startswith(('zz_mk_stall', 'zz_mk_crates', 'zz_mk_cart', 'zz_mk_tent', 'zz_mk_bench')):
        w_ = win(x0, z0 + 1.2, 8); d0 = np.hypot((GX[w_] - x0) / 1.0, (GZ[w_] - z0 - 1.2) / 0.8); spot[w_] = np.maximum(spot[w_], np.clip(1 - d0 / (4.5 + m6[w_] * 2.5), 0, 1))
dust = spot * pp * np.clip(m5 * 1.4 - 0.2, 0, 1)
col += (dust * 16)[..., None] * np.array([1.0, 0.82, 0.45])
for _ in range(480):                           # small stains
    x0, z0 = rng.uniform(PX0 + 4, PX1 - 4), rng.uniform(PZ0 + 4, PZ1 - 4); r0 = rng.uniform(0.5, 1.5); w_ = win(x0, z0, 2.5)
    d0 = np.hypot(GX[w_] - x0, (GZ[w_] - z0) * 1.3) + (m6[w_] - 0.5) * 0.6; st = np.clip((r0 - d0) / 0.5, 0, 1) * pp[w_]
    tone = rng.choice([0, 1, 2]); c0 = [np.array([-22, -20, -16]), np.array([-14, -22, -20]), np.array([10, 8, 4])][tone]
    col[w_] += st[..., None] * c0 * rng.uniform(0.5, 1)
# the vending lots: each a pad of darker, finer-laid stone with a pale kerb line, so the rows of pitches and the aisles between read
for lx, lz in LOTS:
    w_ = win(lx + 0.3, lz - 0.1, 3); C_ = col[w_]
    px_ = np.abs(GX[w_] - (lx + 0.3)); pz_ = np.abs(GZ[w_] - (lz - 0.1)); inpad = (px_ < 2.6) & (pz_ < 1.75)
    rim_ = inpad & ((px_ > 2.25) | (pz_ > 1.4))
    C_[inpad & ~rim_] = C_[inpad & ~rim_] * 0.86 + np.array([14, 10, 6]); C_[rim_] = C_[rim_] * 1.12 + 6
# a soft darkening under the houses' and trees' feet, and the street a little darker where it meets the grass
col = np.clip(col, 0, 255).astype(np.uint8)
GI = Image.fromarray(col, 'RGB').filter(ImageFilter.GaussianBlur(0.6)); size = 0
props.sort(key=lambda p: p[2])                 # props, sorted top to bottom as the other blocks are, each in the block it stands in
for j in range(NB):
    for i in range(NB):
        key = f'{BI + i}_{BJ + j}'; GI.crop((i * 1024, j * 512, (i + 1) * 1024, (j + 1) * 512)).save(f'{D}/g_{key}.webp', quality=86); size += os.path.getsize(f'{D}/g_{key}.webp')
        mine = [(n, x - i * WB, z - j * WB) for n, x, z in props if int(x // WB) == i and int(z // WB) == j]
        np.array([[PN.index(n), round(x * 16), round(z * 16)] for n, x, z in mine], '<i2').ravel().tofile(f'{D}/o_{key}.bin')
        mats = sorted(set(np.unique(mat[j * 512:(j + 1) * 512, i * 512:(i + 1) * 512]).tolist()))
        W['blocks'][key] = [len(mine), mats]
Z = {'n': '드라엔 시장', 'k': 1, 'lv': 0, 't': 1, 'th': 'meadow', 'c': [OX + CX, OZ + CZ]}
if zi < len(W['zones']): W['zones'][zi] = Z
else: W['zones'].append(Z)
W['portals'] = [p for p in W['portals'] if not (p.get('n') == '하르벤 마을' and OX <= p['p'][0] < OX + SZ and OZ <= p['p'][1] < OZ + SZ)]
W['portals'].append({'p': [OX + CX, OZ + GATE_Z + 4.2], 'r': 2.0, 'to': [-3.2, -1.8], 'n': '하르벤 마을'})
W['mkt'] = {'n': '드라엔 시장', 'x0': OX, 'z0': OZ, 'w': SZ, 'c': [OX + CX, OZ + CZ], 'in': [OX + CX, OZ + PZ1 - 16],
            'lots': [[OX + x, OZ + z] for x, z in LOTS], 'npcs': [['mkguide', OX + CX + 4.5, OZ + PZ1 - 14.5], ['mkguide', OX + CX + 5.5, OZ + CZ + 24]]}
json.dump(W, open(D + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('props', len(props), 'lots', len(LOTS), 'mats', [MATN[m] for m in mats], 'zone', zi, 'walk %.0f m2' % (walk.sum() / 4), 'g bytes', size)
