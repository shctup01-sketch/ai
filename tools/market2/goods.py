# 시장에 더 채우는 짐: 같은 것이 둘 없게 하나하나 다른 씨앗으로 짓는다. 모두 (0, 0) 둘레에 놓이고 크기는 rad 안이다.
from props import *
VEG = ['apple', 'greenapple', 'orange', 'cabbage', 'potato', 'onion', 'turnip', 'plum']; SK = [(158, 138, 108), (140, 120, 92), (172, 154, 124), (128, 112, 90)]
CL = [(118, 50, 44), (64, 82, 100), (150, 124, 78), (86, 94, 62), (104, 70, 92), (168, 156, 132)]
P_ = lambda b, a: a[int(b.r.integers(len(a)))]
def wood_c(b): return P_(b, [(140, 104, 68), (120, 90, 60), (138, 114, 84), (100, 78, 56), (152, 118, 78)])
def g_barrels(b):
    n = int(b.r.integers(3, 6)); H0 = b.r.uniform(.86, .96); at = [(-0.42, 0.34), (0.28, 0.42), (-0.05, -0.28), (0.72, -0.12), (-0.78, -0.30)][:n]
    for i, (x, y) in enumerate(at): barrel(b, (x + b.r.normal(0, .03), y + b.r.normal(0, .03), 0), H0 if i == 0 else b.r.uniform(.80, .98), b.r.uniform(.28, .33), wood_c(b), P_(b, VEG) if i and b.r.random() < 0.3 else None)
    if b.r.random() < 0.6: barrel(b, (at[0][0], at[0][1], H0 - .03), 0.5, 0.2, wood_c(b))
    if b.r.random() < 0.7: sack(b, (0.42, -0.52, 0), .22, .46, P_(b, SK))
def g_crates(b):
    R = b.r; crate(b, (-0.42, 0.25, 0), (.82, .62, .52), wood_c(b), R.normal(0, .08)); crate(b, (0.44, 0.30, 0), (.74, .58, .48), wood_c(b), R.normal(0, .10)); crate(b, (-0.30, 0.26, .54), (.70, .52, .40), wood_c(b), R.normal(.1, .14), fill=P_(b, VEG) if R.random() < .5 else None)
    crate(b, (0.40, -0.42, 0), (.66, .48, .34), wood_c(b), R.normal(0, .15), fill=P_(b, VEG)); basket(b, (-0.32, -0.46, 0), R.uniform(.22, .27), .22, P_(b, VEG)) if R.random() < .7 else sack(b, (-0.32, -0.42, 0), .23, .48, P_(b, SK))
    if R.random() < .5: crate(b, (0.46, 0.30, .50), (.56, .44, .30), wood_c(b), R.normal(0, .2)); 
def g_sacks(b):
    for x, y in ((-.62, .32), (-.10, .42), (.44, .34), (-.34, -.12), (.22, -.16), (.72, -.10)):
        if b.r.random() < .9: sack(b, (x, y, 0), b.r.uniform(.22, .27), b.r.uniform(.46, .56), P_(b, SK))
    sack(b, (-.24, .28, .40), .24, .5, P_(b, SK), lie=True); sack(b, (.30, .24, .40), .24, .5, P_(b, SK), lie=True)
    for x, k in ((-.5, P_(b, ['grain', 'flour', 'spice'])), (.02, P_(b, ['grain', 'potato', 'onion']))): sack(b, (x, -.56, 0), .23, .40, P_(b, SK), open_=k)
def g_veg(b):                                            # 비스듬한 채소 진열
    c = wood_c(b); [b.beam((s * .92, -.42, 0), (s * .92, .46, .72), .06, c) for s in (-1, 1)]; [b.beam((s * .92, .46, 0), (s * .92, .46, .74), .06, c) for s in (-1, 1)]
    for j, (y, z) in enumerate(((-.32, .12), (.06, .36), (.40, .60))):
        for x in (-.60, .02, .62): crate(b, (x, y, z), (.58, .36, .17), wood_c(b), b.r.normal(0, .02), fill=P_(b, VEG))
def g_hay(b):
    R = b.r; H = (176, 144, 98)
    for x, y, z, a in ((-.55, .2, 0, .05), (.55, .25, 0, -.08), (0, .22, .46, 1.5 + R.normal(0, .1))): 
        b.box((x, y, z + .23), (1.02, .56, .45), H, rotz(a), ('sack', .98), .05, .07); Rz = rotz(a)
        for s in (-.28, .28): b.tube([np.array((x, y, z)) + Rz @ np.array(p) for p in ((s, -.285, .02), (s, -.29, .25), (s, -.28, .455), (s, .28, .455))], .010, ROPE, 4)
        for _ in range(90):
            p = np.array([R.uniform(-.5, .5), R.uniform(-.28, .28), .45]) if R.random() < .5 else np.array([R.uniform(-.5, .5), -.28, R.uniform(.03, .45)]); d = R.normal(0, 1, 3) * [.10, .05, .035]; p0 = np.array((x, y, z)) + Rz @ p; b.tube([p0, p0 + Rz @ d], .0045, (196, 166, 116), 3)
def g_wood(b):
    R = b.r; n = 7; rows = int(R.integers(3, 5)); L = .62
    for j in range(rows):
        for i in range(n - j % 2):
            x, z, r = -.62 + .205 * i + .10 * (j % 2), .105 + .178 * j, R.uniform(.082, .108); q = rotz(math.pi / 2 + R.normal(0, .04)) @ roty(math.pi / 2); b.lathe((x, 0, z), [(r, -L / 2), (r * R.uniform(.9, 1.05), 0), (r, L / 2)], (88, 72, 56), 9, ('wood', .95), q, close=False, jit=.06, smooth=False)
            for e in (-1, 1): b.lathe((x, 0, z), [(r * .98, e * L / 2), (r * .80, e * (L / 2 + .004), (146, 118, 80)), (r * .5, e * (L / 2 + .005), (166, 138, 98)), (.003, e * (L / 2 + .006), (138, 108, 72))][:: e], (96, 76, 56), 9, ('plain', .9), q, close=False)
    for s in (-.76, .76): b.beam((s, .12, 0), (s, .12, .2 + rows * .19), .06, DARK); b.beam((s, -.12, 0), (s, -.12, .2 + rows * .19), .06, DARK)
def g_jars(b):
    R = b.r
    for x, y, h, r in ((-.55, .28, .74, .22), (.0, .36, .82, .25), (.56, .30, .66, .22), (-.30, -.16, .48, .17), (.26, -.18, .52, .18), (.68, -.22, .34, .14), (-.68, -.28, .36, .14)):
        if R.random() < .92: pot(b, (x + R.normal(0, .03), y + R.normal(0, .03), 0), h * R.uniform(.9, 1.1), r * R.uniform(.9, 1.1), P_(b, [(142, 88, 62), (124, 98, 74), (110, 78, 60), (156, 116, 84), (96, 100, 92)]))
    if R.random() < .5: b.lathe((.05, -.52, .13), [(.07, -.24), (.13, -.12), (.14, .05), (.07, .18), (.08, .25)], (142, 88, 62), 12, ('plain', .6), rotz(R.uniform(-.6, .6)) @ roty(math.pi / 2))
def g_tarp(b):                                           # 천을 덮어 묶은 짐
    R = b.r; bx = [(R.uniform(-.5, .5), R.uniform(-.3, .3), R.uniform(.22, .42), R.uniform(.18, .3), R.uniform(.45, .95)) for _ in range(4)] + [(0, 0, .55, .34, .55)]; ph = R.random(6) * 6.28; col = P_(b, [(150, 138, 112), (112, 104, 88), (96, 98, 84), (128, 108, 84)])
    def H(x, y): return max(z * (1 / (1 + math.exp((abs(x - cx) - w) * 16))) * (1 / (1 + math.exp((abs(y - cy) - d) * 16))) for cx, cy, w, d, z in bx)
    def P(u, v): x, y = (u - .5) * 2.0, (v - .5) * 1.4; h = H(x, y); e = max(0, 1 - h * 2.2); return np.array([x * (1 - .04 * h) + .02 * math.sin(9 * y + ph[0]), y + .02 * math.sin(8 * x + ph[1]), .075 + h + .030 * math.sin(14 * x + 5 * y + ph[2]) * e + .022 * math.sin(11 * y - 7 * x + ph[3]) * e + .012 * math.sin(23 * x + ph[4])])
    b.sheet(P, 60, 44, lambda u, v: np.array(col) * (1 - .12 * (math.sin(5 * u + ph[5]) * math.sin(6 * v) + 1) * .6), uv=1.0)
    for s in (-.35, .32): b.tube([P(.5 + s / 2, v) + [0, 0, .02] for v in np.linspace(.03, .97, 24)], .013, ROPE, 5)
def g_cart(b):
    R = b.r; c = wood_c(b); [wheel(b, (s * .50, 0, .44), .44, roty(math.pi / 2), sp=9, col=wood_c(b)) for s in (-1, 1)]; [b.box((x, .02, .54), (.142, 1.5, .03), c, v=.15) for x in np.linspace(-.32, .32, 5)]
    for s in (-1, 1): [b.box((s * .41, .02, .63 + .12 * k), (.028, 1.5, .11), c, v=.15) for k in range(2)]; b.beam((s * .36, .7, .50), (s * .30, -1.25, .30), .05, DARK); b.beam((s * .33, .62, 0), (s * .33, .62, .5), .05, DARK)
    b.box((0, .77, .66), (.8, .028, .22), c); b.beam((-.30, -1.2, .31), (.30, -1.2, .31), .04, DARK)
    k = R.integers(3)
    if k == 0: [heap(b, (0, y, .60), .33, P_(b, VEG)) for y in (.42, -.05, -.45)]
    elif k == 1: [sack(b, (x, y, .56), .2, .44, P_(b, SK)) for x, y in ((-.17, .45), (.18, .42), (-.15, .0), (.18, -.02), (0, -.42))]
    else: [barrel(b, (x, y, .56), .55, .2, wood_c(b)) for x, y in ((-.19, .42), (.2, .40), (0, -.02))]; crate(b, (0, -.45, .56), (.5, .4, .28), wood_c(b), fill=P_(b, VEG))
def g_line(b):                                           # 빨랫줄처럼 널어 파는 천
    R = b.r; t = [np.array([s * 1.25, 0, 1.95 + R.normal(0, .05)]) for s in (-1, 1)]; [b.beam((s * 1.25 + R.normal(0, .05), R.normal(0, .05), 0), t[i], .075, DARK) for i, s in enumerate((-1, 1))]; [b.beam((s * 1.25, -.34, 0), t[i] * [1, 1, .72], .05, DARK) for i, s in enumerate((-1, 1))]; b.beam(t[0] * [1.05, 1, .985], t[1] * [1.05, 1, .985], .055, DARK); x = -1.12
    while x < .95:
        w = min(R.uniform(.42, .72), 1.15 - x); L = R.uniform(.9, 1.3); c = np.array(P_(b, CL), float); ph = R.random(3) * 6.28; bd = np.array(P_(b, CL), float); st = R.random() < .5
        b.sheet(lambda u, v, x=x, w=w, L=L, ph=ph: np.array([x + w * u + .02 * math.sin(5 * v + ph[0]), .035 * math.sin(11 * u + ph[1]) * (.35 + v) + .02 * math.sin(4 * v + ph[2]), 1.93 - L * v]), 16, 14, lambda u, v, c=c, bd=bd, st=st: (bd if (st and (.80 < v < .86 or .90 < v < .93)) else c) * (1 - .10 * v - .10 * (math.sin(11 * u + ph[1]) > .3))); x += w + R.uniform(.04, .1)
    basket(b, (-.4, -.5, 0), .26, .22, 'flour') if R.random() < .3 else None; [roll(b, (.35 + R.normal(0, .02), -.46 + .14 * (i % 3) , .07 + .12 * (i // 3)), .7, .065, P_(b, CL), R.normal(0, .05)) for i in range(5)]
def g_coop(b):
    c = wood_c(b); [b.box((0, 0, z), (1.15, .75, .05), c) for z in (.08, .66)]; [b.beam((-.54 + .09 * k, s * .35, .08), (-.54 + .09 * k, s * .35, .66), .02, PINE) for k in range(13) for s in (-1, 1)]; [b.beam((s * .55, -.32 + .091 * k, .08), (s * .55, -.32 + .091 * k, .66), .02, PINE) for k in range(8) for s in (-1, 1)]
    for x, q in ((-.28, (196, 184, 162)), (.05, (128, 80, 50)), (.32, (90, 74, 62))): b.ball((x, .02, .27), .13, q, .85); b.ball((x + .10, -.08, .40), .055, q); b.ball((x + .11, -.10, .46), .022, (160, 40, 34), 1, 6)
    if b.r.random() < .6: crate(b, (-.15, .02, .69), (.6, .45, .26), wood_c(b), .15, fill='egg')
    else: basket(b, (.2, .02, .69), .22, .2, 'egg', True); sack(b, (-.25, .02, .69), .19, .36, P_(b, SK))
def g_table(b):
    R = b.r; c = wood_c(b); [b.box((0, -.28 + .19 * k, .74), (1.75, .18, .04), c, v=.14) for k in range(4)]; [b.beam((sx * .74, sy * .24, 0), (sx * .70, sy * .22, .73), .07, c) for sx in (-1, 1) for sy in (-1, 1)]; b.beam((-.7, 0, .22), (.7, 0, .22), .05, c)
    for x in (-.60, -.02, .56):
        k = int(R.integers(5)); z = .76
        if k == 0: basket(b, (x, 0, z), .22, .15, P_(b, VEG))
        elif k == 1: [pot(b, (x + dx, dy, z), R.uniform(.2, .34), R.uniform(.08, .12), P_(b, [(142, 88, 62), (124, 98, 74), (96, 100, 92)])) for dx, dy in ((-.13, .1), (.13, .08), (0, -.14))]
        elif k == 2: [b.ball((x - .16 + .16 * (i % 3), -.12 + .2 * (i // 3), z + .05), .092, (158, 112, 66), .6, 9, ('plain', .85)) for i in range(6)]
        elif k == 3: crate(b, (x, 0, z), (.5, .4, .15), wood_c(b), fill=P_(b, VEG))
        else: [roll(b, (x, -.14 + .13 * i, z + .06), .46, .055, P_(b, CL), R.normal(0, .05)) for i in range(3)]
    crate(b, (-.35, .02, 0), (.6, .4, .3), wood_c(b), .1); basket(b, (.42, -.05, 0), .22, .2, P_(b, VEG))
def g_trough(b):
    c = wood_c(b); [b.box((0, s * .33, .36), (1.5, .06, .42), c, rotx(s * .12)) for s in (-1, 1)]; b.box((0, 0, .18), (1.44, .56, .05), c); [b.box((s * .72, 0, .36), (.06, .66, .42), c) for s in (-1, 1)]; [b.box((s * .5, 0, .08), (.12, .7, .16), DARK) for s in (-1, 1)]; b.box((0, 0, .47), (1.38, .6, .01), (40, 50, 50), mat=('plain', .05), b=.002, v=0); bucket(b, (.5, -.62, 0))
def bucket(b, c, r=.15, h=.26): staves(b, c, [(r * .78, 0), (r * .9, h * .5), (r, h)], wood_c(b), np.eye(3), 11); [b.lathe(c, [(r * (.78 + .22 * q) + .004, h * q - .012), (r * (.78 + .22 * q) + .008, h * q), (r * (.78 + .22 * q) + .004, h * q + .012)], FE, 14, IRON, close=False) for q in (.2, .8)]; b.lathe(c, [(r * .88, h * .8), (.003, h * .8)], (44, 52, 52), 12, ('plain', .1), close=False); b.tube([np.array(c) + [r * math.cos(t), .04 * math.sin(t), h + r * .9 * math.sin(t)] for t in np.linspace(0, math.pi, 9)], .008, FE, 4, IRON)
def g_wheels(b):
    [wheel(b, (-.25 + .28 * i, .1 - .1 * i, .50), .56 - .04 * i, rotz(.25 + .1 * i) @ rotx(1.28), sp=10 + i, col=wood_c(b)) for i in range(2)]; barrel(b, (.72, .2, 0), .82, .28, wood_c(b)); crate(b, (.25, -.45, 0), (.6, .42, .28), wood_c(b), .2); b.tube([(.55 + .16 * math.cos(t) * (1 + .02 * t), -.05 + .16 * math.sin(t), .30 + .012 * t) for t in np.linspace(0, 19, 60)], .018, ROPE, 5)
def g_foot(b):                                           # 등대나 화분 발치의 작은 것 (반지름 0.3 안팎)
    k = int(b.r.integers(5))
    if k == 0: basket(b, (0, 0, 0), .19, .18, P_(b, VEG))
    elif k == 1: bucket(b, (0, 0, 0))
    elif k == 2: sack(b, (0, 0, 0), .19, .40, P_(b, SK))
    elif k == 3: pot(b, (-.08, .04, 0), .36, .13, (142, 88, 62)); pot(b, (.13, -.06, 0), .24, .10, (124, 98, 74))
    else: crate(b, (0, 0, 0), (.40, .32, .22), wood_c(b), .2, fill=P_(b, VEG))
def g_bunting(b, L, h0, h1, seed):                       # 바깥 길 위로 걸친 깃발 줄 (기둥 두 개와 줄)
    [b.beam((s * L / 2, 0, 0), (s * L / 2 + b.r.normal(0, .06), 0, h), .10, DARK) for s, h in ((-1, h0), (1, h1))]; [b.lathe((s * L / 2, 0, h - .02), [(.07, 0), (.075, .06), (.02, .12), (.003, .14)], (120, 96, 60), 8, ('plain', .5)) for s, h in ((-1, h0), (1, h1))]; pennants(b, (-L / 2, 0, h0 - .05), (L / 2, 0, h1 - .05), L * .045, seed)
KIND = {k[2:]: v for k, v in list(globals().items()) if k.startswith('g_') and k not in ('g_foot', 'g_bunting')}
