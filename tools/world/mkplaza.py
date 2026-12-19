# The market plaza's paving (rpg/world/m_plaza.webp): big dressed stone flags laid in a random-ashlar pattern (square and oblong slabs of
# 1-3 cells, so no joint runs straight across the tile and it never reads as a brick wall), as the overlay detail the game blends over the
# ground colour (grey 128 = no change). One tile is 512 x 256 px = 19.08 m across, 19.9 m deep, and repeats seamlessly.
import numpy as np
from PIL import Image
rng = np.random.default_rng(11); SS = 4; W, H = 512 * SS, 256 * SS
GX, GY = 16, 16                                 # one cell = 32 x 16 px = about 1.2 m x 1.24 m on the ground
cw, ch = W / GX, H / GY
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def vnoise(sc, seed):                           # tileable value noise
    r = np.random.default_rng(seed); gx, gy = int(512 / sc), int(256 / sc); g = r.random((gy, gx)).astype(np.float32)
    u = xx / W * gx; v = yy / H * gy; x0 = np.floor(u).astype(int); y0 = np.floor(v).astype(int); fx = u - x0; fy = v - y0; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    a = g[y0 % gy, x0 % gx]; b = g[y0 % gy, (x0 + 1) % gx]; c = g[(y0 + 1) % gy, x0 % gx]; d = g[(y0 + 1) % gy, (x0 + 1) % gx]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
grain = vnoise(2, 1) * 0.45 + vnoise(0.9, 2) * 0.35 + vnoise(0.4, 3) * 0.2
blot = vnoise(48, 4); wear = vnoise(20, 5); wob = vnoise(6, 6) * 0.65 + vnoise(2.5, 7) * 0.35
# lay the slabs as random coursed ashlar: courses two cells deep, slabs 1-3 cells wide, some split into two shallow pieces, some
# running three or four cells down through the next course; joints kept from lining up with the course above, and a few slabs laid
# across the tile's top/bottom wrap. The seed is the layout (of 3000 tried) whose longest straight joint is shortest, so no joint
# runs unbroken across the tile (it would read in the game as a ruled line repeating every 19 m)
def runs(lab, ax):
    bd = lab != np.roll(lab, 1, ax)
    if ax == 1: bd = bd.T
    best = 0
    for line in bd:
        if line.all(): return 99
        l2 = np.concatenate([line, line]); r = 0
        for v in l2:
            r = r + 1 if v else 0; best = max(best, r)
    return best
def courses(lr):
    # courses two cells deep; slabs 1-3 wide; some split into two stacked half-height pieces, some run three or four cells down
    occ=np.zeros((GY,GX),bool); slabs=[]
    def free(i,j,w,h): return all(not occ[(j+b)%GY,(i+a)%GX] for a in range(w) for b in range(h))
    def put(i,j,w,h):
        for a in range(w):
            for b in range(h): occ[(j+b)%GY,(i+a)%GX]=True
        slabs.append((i,j,w,h))
    prevj=set()
    for i in lr.choice(np.arange(0,GX,3),3,replace=False): put(int(i),GY-2,2,int(lr.choice([3,4])))   # slabs across the tile's top/bottom wrap
    for c in range(GY//2):
        j=2*c; x0=int(lr.integers(GX)); x=0; tall=set(int(v) for v in lr.choice(GX,3,replace=False)); curj=set()
        while x<GX:
            i=(x0+x)%GX
            if occ[j,i] and occ[j+1,i]: x+=1; continue
            w=int(lr.choice([1,2,2,2,3,3])); w=max(1,min(w,GX-x))
            if (i+w)%GX in prevj and w<3 and lr.random()<0.85: w+=1
            elif (i+w)%GX in prevj and w>1 and lr.random()<0.85: w-=1
            w=max(1,min(w,GX-x))
            while w>1 and not free(i,j,w,1) : w-=1
            curj.add((i+w)%GX)
            if occ[j,i]:   # top cell taken by a tall slab from above: fill the lower half only
                ww=w
                while ww>1 and not free(i,j+1,ww,1): ww-=1
                put(i,j+1,ww,1); x+=ww; continue
            r=lr.random()
            if (r<0.12 or any((i+a)%GX in tall for a in range(w))) and free(i,j,w,4): put(i,j,w,int(lr.choice([3,4])) if free(i,j,w,4) else 2)
            elif r<0.55 and w>1:
                w2=max(1,w-int(lr.integers(0,2)))
                put(i,j,w,1)
                if free(i,j+1,w2,1): put(i,j+1,w2,1)
                if w2<w and free((i+w2)%GX,j+1,w-w2,1): put((i+w2)%GX,j+1,w-w2,1)
            elif free(i,j,w,2): put(i,j,w,2)
            else:
                put(i,j,w,1)
            x+=w
        prevj=curj
    # holes
    for j in range(GY):
        for i in range(GX):
            if not occ[j,i]: put(i,j,1,1)
    lab=np.zeros((GY,GX),int)
    for n,(i,j,w,h) in enumerate(slabs):
        for a in range(w):
            for b in range(h): lab[(j+b)%GY,(i+a)%GX]=n
    return slabs,lab
slabs, _lab = courses(np.random.default_rng(2348)); print('layout runs', runs(_lab, 1), runs(_lab, 0))
img = np.full((H, W), 128, np.float32); joint = np.zeros((H, W), np.float32); hm = np.zeros((H, W), np.float32)
J = 0.75 * SS                                    # joint half-width
for (i, j, w, h) in slabs:
    base = 128 + rng.normal(0, 11); tilt = rng.normal(0, 3.5, 2)
    for ox in (0, -W):
        for oy in (0, -H):
            lo, hi = i * cw + ox, (i + w) * cw + ox; to, bo = j * ch + oy, (j + h) * ch + oy
            X0, X1, Y0, Y1 = max(0, int(lo)), min(W, int(hi)), max(0, int(to)), min(H, int(bo))
            if X1 <= X0 or Y1 <= Y0: continue
            px = xx[Y0:Y1, X0:X1] - lo; py = yy[Y0:Y1, X0:X1] - to; sw, sh = hi - lo, bo - to
            dl, dr, dt, db = px, sw - px, py, sh - py
            d = np.minimum(np.minimum(dl, dr), np.minimum(dt, db)) + (wob[Y0:Y1, X0:X1] - 0.5) * 2.2 * SS
            # soft bevel: a lit upper-left lip, a shaded lower-right lip; worn edges
            bev = 3.2 * SS
            s = base + tilt[0] * (px / sw - 0.5) + tilt[1] * (py / sh - 0.5)
            # height: rounded, worn arrises (the edge falls away over ~5 cm), each slab a touch tilted and domed
            e = np.clip(d / (7.5 * SS), 0, 1); dome = 1 - ((px / sw - 0.5) ** 2 + (py / sh - 0.5) ** 2) * 0.5
            hm[Y0:Y1, X0:X1] = np.sin(e * 1.5708) ** 0.7 * (0.85 + 0.1 * dome) + tilt[0] * 0.012 * (px / sw - 0.5) + tilt[1] * 0.012 * (py / sh - 0.5)
            img[Y0:Y1, X0:X1] = s
            joint[Y0:Y1, X0:X1] = np.clip(1 - (d - J * (0.7 + wear[Y0:Y1, X0:X1] * 0.8)) / (0.9 * SS), 0, 1)
# fine stone surface: speckle and chisel tooling (short strokes, each slab its own direction), pits, worn-smooth patches
fine = vnoise(0.18, 8); fine2 = vnoise(0.09, 9)
mott = vnoise(5, 12); img += (grain - 0.5) * 30 + (blot - 0.5) * 26 + (fine - 0.5) * 26 + (fine2 - 0.5) * 14 + (mott - 0.5) * 22
tool = np.zeros((H, W), np.float32)
for (i, j, w, h) in slabs:
    ang = rng.choice([0.0, 1.5708]) + rng.normal(0, 0.15); ca, sa = np.cos(ang), np.sin(ang)
    for ox in (0, -W):
        for oy in (0, -H):
            X0, X1 = max(0, int(i * cw + ox)), min(W, int((i + w) * cw + ox)); Y0, Y1 = max(0, int(j * ch + oy)), min(H, int((j + h) * ch + oy))
            if X1 <= X0 or Y1 <= Y0: continue
            u = xx[Y0:Y1, X0:X1] * ca + yy[Y0:Y1, X0:X1] * 2 * sa
            tool[Y0:Y1, X0:X1] = np.sin(u * 0.55 + fine[Y0:Y1, X0:X1] * 9) * (0.4 + wear[Y0:Y1, X0:X1] * 0.6)
img += tool * 5
for _ in range(2600):                            # pits and tiny chips
    cx, cy = rng.integers(0, W), rng.integers(0, H); r = rng.integers(2, 6)
    Y0, Y1, X0, X1 = max(0, cy - r), min(H, cy + r), max(0, cx - r), min(W, cx + r)
    d = np.hypot(xx[Y0:Y1, X0:X1] - cx, (yy[Y0:Y1, X0:X1] - cy) * 1.6)
    img[Y0:Y1, X0:X1] -= np.clip(1 - d / r, 0, 1) * rng.uniform(10, 26)
    img[Y0:Y1, X0:X1] += np.clip(1 - np.hypot(xx[Y0:Y1, X0:X1] - cx + 1.5, (yy[Y0:Y1, X0:X1] - cy + 1.5) * 1.6) / r, 0, 1) * 0  # (kept simple)
poli = np.clip((vnoise(10, 10) - 0.55) * 3, 0, 1); img += poli * 12   # foot-polished paths
# grime creeping in from the joints, gravel and dirt in the joints themselves
near = np.clip(1 - (np.maximum(joint, 0) * 0 + 1) , 0, 1)
from PIL import ImageFilter as IF
jb = np.array(Image.fromarray((joint * 255).astype(np.uint8)).filter(IF.GaussianBlur(3.5 * SS)), np.float32) / 255
img -= jb * (12 + (grain - 0.5) * 16)
grav = (vnoise(0.06, 11) > 0.62).astype(np.float32) * 22 - 8
img = img * (1 - joint) + (92 + (grain - 0.5) * 24 + grav * 0.7) * joint
# chipped corners: dark notches where three or four slabs meet
for (i, j, w, h) in slabs:
    for (cxg, cyg) in ((i, j), (i + w, j), (i, j + h), (i + w, j + h)):
        if rng.random() > 0.2: continue
        cx, cy = (cxg * cw) % W, (cyg * ch) % H; r = rng.uniform(2, 4.5) * SS
        Y0, Y1, X0, X1 = int(max(0, cy - r)), int(min(H, cy + r)), int(max(0, cx - r)), int(min(W, cx + r))
        if X1 <= X0 or Y1 <= Y0: continue
        d = np.hypot(xx[Y0:Y1, X0:X1] - cx, (yy[Y0:Y1, X0:X1] - cy) * 2) + (fine[Y0:Y1, X0:X1] - 0.5) * 3 * SS
        m = np.clip((r - d) / (1.2 * SS), 0, 1); img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - m) + (70 + grav[Y0:Y1, X0:X1] * 0.5) * m
# a few slabs worn darker / stained, and a few cracked right across
for (i, j, w, h) in slabs:
    if rng.random() < 0.12:
        X0, X1, Y0, Y1 = int(i * cw), min(W, int((i + w) * cw)), int(j * ch), min(H, int((j + h) * ch))
        img[Y0:Y1, X0:X1] -= (1 - joint[Y0:Y1, X0:X1]) * rng.uniform(8, 16)
for _ in range(14):
    cx, cy = rng.random() * W, rng.random() * H; ang = rng.random() * 6.28; L = rng.integers(20, 70) * SS
    for t in np.linspace(0, 1, 260):
        ang += rng.normal(0, 0.1); px = int(cx + np.cos(ang) * L * t) % W; py = int(cy + np.sin(ang) * L * t * 0.5) % H
        img[py, px] -= 34; img[(py + 1) % H, px] -= 18; img[py, (px + 1) % W] += 8
# light the height field: sun from the upper left and a little above, the slab faces turned toward it lit, the falling front and
# right edges in shade, the joints in their own shadow (ambient occlusion), the risers' cast shadow thrown down and right into the joint
h2 = hm + (fine - 0.5) * 0.06 + (fine2 - 0.5) * 0.04 + tool * 0.01 - joint * 0.15
A = 3.4 * SS                                       # relief height in pixels
gx = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) * 0.5 * A; gy = (np.roll(h2, -1, 0) - np.roll(h2, 1, 0)) * 0.5 * A * 0.5
nz = 1 / np.sqrt(gx * gx + gy * gy + 1); L = np.array([-0.5, -0.62, 0.6]); L /= np.linalg.norm(L)
lam = (-gx * L[0] - gy * L[1] + L[2]) * nz
img += (lam / L[2] - 1) * 58
sh = np.roll(np.roll(hm, int(1.6 * SS), 0), int(1.1 * SS), 1)        # the height one step toward the light
cast = np.clip((sh - hm) * 1.4, 0, 1); img -= cast * 16
PD = int(12 * SS)                                  # blur and resize on a wrapped copy so the tile's edges join without a seam
ao = np.array(Image.fromarray(np.pad(np.clip(hm * 255, 0, 255).astype(np.uint8), PD, mode='wrap')).filter(IF.GaussianBlur(2.2 * SS)), np.float32)[PD:-PD, PD:-PD] / 255
img -= np.clip(ao - hm, 0, 1) * 0 + np.clip(1 - ao, 0, 1) * 10
img = 128 + (img - 128) * 1.15                 # in the game the overlay blend halves the contrast; keep the stone reading at that strength
img = np.clip(img, 0, 255).astype(np.uint8)
big = Image.fromarray(np.tile(img, (3, 3))).resize((1536, 768), Image.LANCZOS); out = big.crop((512, 256, 1024, 512))
out.convert('RGB').save('rpg/world/m_plaza.webp', quality=90)
a = np.array(out, np.float32); print('slabs', len(slabs), 'mean', a.mean().round(1), 'sd', a.std().round(1))
