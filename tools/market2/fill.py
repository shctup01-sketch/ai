# 새로 채우는 물건의 자리를 정한다. 막힌 물건은 지금도 걸을 수 없는 칸(광장 테두리 바깥 띠, 등대 발치)에만 놓고, 밟고 지나가는 납작한 것
# (널빤지, 깔개)만 걷는 자리에 깐다. 지금 있는 물건과 자판대 자리는 하나도 안 건드린다.   python3 fill.py <traffic.npz> <fill.json>
import sys, json, math, os
import numpy as np
from region import *
KINDS = ['barrels', 'crates', 'sacks', 'veg', 'hay', 'wood', 'jars', 'tarp', 'cart', 'line', 'coop', 'table', 'trough', 'wheels']; WT = [5, 6, 5, 3, 3, 2.5, 3.5, 3, 3, 2, 2, 3, 1, 1.5]
SC = {'line': 1.2, 'cart': 1.25, 'foot': 1.2, 'bunting': 1.0, 'rug': 1.15, 'planks': 1.15}        # 지금 물건의 통과 상자 크기에 맞춘 배율 (나머지는 1.35)
R_ = {'line': 1.6, 'cart': 1.45, 'tarp': 1.45}
def old():
    W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'rpg', 'world', ''); PN = list(json.load(open(W + 'props.json'))['props']); return [(PN[a], b / 16 + i * 256, c / 16 + j * 256) for i in range(2) for j in range(2) for a, b, c in np.frombuffer(open(f'{W}o_{48 + i}_{48 + j}.bin', 'rb').read(), '<i2').reshape(-1, 3).tolist()]
def main():
    TR = np.load(sys.argv[1]); op, lots = TR['open05'], TR['lots']; rg = np.random.default_rng(77); O = old(); solid = np.array([(x, z) for n, x, z in O if not n.startswith(('tuft', 'pebbles', 'flowers'))]); PL = []; last = []
    def clear(x, z, r): return not op[int((z - r) * 2):int((z + r) * 2) + 1, int((x - r) * 2):int((x + r) * 2) + 1].any()
    def pick():
        while True:
            k = KINDS[rg.choice(len(KINDS), p=np.array(WT) / sum(WT))]
            if k not in last[-3:]: last.append(k); return k
    def put(x, z, rot, edge):
        k = pick(); r = R_.get(k, 1.32)
        if edge == 'n': rot = rg.normal(0, .12)
        d = np.hypot(solid[:, 0] - x, solid[:, 1] - z).min()
        if d < r + 0.9 or any(math.hypot(p['x'] - x, p['z'] - z) < r + R_.get(p['k'], 1.32) + .15 for p in PL) or not clear(x, z, r * 0.95): return 0
        PL.append({'n': f'{k}_{len(PL)}', 'k': k, 'seed': 1000 + len(PL), 'x': round(x, 3), 'z': round(z, 3), 'rot': round(rot, 3)}); return 1
    for edge, ax in (('w', 1), ('e', -1)):
        s = 84.0
        while s < 428:
            m = 1 if rg.random() < .62 else 2                                      # 한 무더기, 또는 두 무더기가 붙어서
            for q in range(m):
                for t in range(8):
                    if put((68.7 if edge == 'w' else 443.3) - ax * abs(rg.normal(0, .5)) - ax * (.1 * t), s + 2.95 * q + rg.normal(0, .15), rg.normal(0, .35), edge): break
            if rg.random() < .30: put((64.6 if edge == 'w' else 447.4) + rg.normal(0, .5), s + rg.uniform(-1, 3), rg.normal(0, .6), edge)
            s += rg.choice([4.2, 5.6, 7.4, 10.0], p=[.3, .35, .25, .1]) + 2.8 * (m - 1) + .8
    s = 92.0
    while s < 420:
        m = 1 if rg.random() < .6 else 2
        for q in range(m):
            for t in range(8):
                if put(s + 2.95 * q + rg.normal(0, .15), 64.4 - abs(rg.normal(0, .4)) - .1 * t, 0, 'n'): break
        s += rg.choice([4.5, 6.0, 8.0, 11.0], p=[.3, .35, .25, .1]) + 2.8 * (m - 1) + .8
    nb = len(PL)
    for i, (n, x, z) in enumerate([o for o in O if o[0] == 'zz_mk_lamp']):         # 등대 발치
        if rg.random() < .55: PL.append({'n': f'foot_{i}', 'k': 'foot', 'seed': 3000 + i, 'x': round(x + rg.choice([-1, 1]) * rg.uniform(.42, .5), 3), 'z': round(z + rg.uniform(.05, .22), 3), 'rot': round(rg.uniform(-1, 1), 3)})
    for p in PL[nb:]:                                                              # 걷는 칸으로 나오는 것은 등대 쪽으로 당긴다
        lx, lz = min(((x, z) for n, x, z in O if n == 'zz_mk_lamp'), key=lambda q: math.hypot(q[0] - p['x'], q[1] - p['z'])); g = np.arange(-.2, .21, .05); ov = lambda x, z: op[np.ix_(((z + g) * 2).astype(int), ((x + g) * 2).astype(int))].mean()
        if ov(p['x'], p['z']) > .2: sd = 1 if p['x'] > lx else -1; _, p['x'], p['z'] = min((round(float(ov(lx + s * dx, lz + dz)), 2) + (s != sd) * .02 + (.45 - dx) * .3, round(lx + s * dx, 3), round(lz + dz, 3)) for s in (-1, 1) for dx in (.34, .38, .42, .46) for dz in (.04, .08, .12))
    nf = len(PL) - nb; B = []                                                      # 깃발 줄: 바깥 길 위에만 (걷는 자리, 이름표를 안 가린다)
    for e, xs in (('w', 66.0), ('e', 446.0)):
        s = 98.0 + rg.uniform(0, 6)
        while s < 425:
            if abs(s - 252) > 8: B.append((xs, s, 6.3))
            s += rg.uniform(15, 22)
    s = 100.0
    while s < 415: B.append((s + 4, 62.4, 7.6)); s += rg.uniform(8.6, 15)
    for i, (x, z, L) in enumerate(B): PL.append({'n': f'bunting_{i}', 'k': 'bunting', 'seed': 4000 + i, 'x': round(x, 2), 'z': round(z, 2), 'rot': 0.0, 'L': L, 'h': [round(float(v), 2) for v in rg.uniform(2.8, 3.25, 2)]})
    # 납작한 것 (바닥 그림에 함께 찍는다)
    F = np.load(sys.argv[3]); T = F['T']; lot = lambda x, z: np.hypot(lots[:, 0] - x, lots[:, 1] - z).min(); fl = []
    st = [(n, x, z) for n, x, z in O if n.startswith('zz_mk_stall')]
    for i, (n, x, z) in enumerate(st):
        if rg.random() < .42:
            dx, dz = (3.5, .4) if x < 90 else (-3.5, .4) if x > 420 else (rg.normal(0, .3), 2.7); q = x + dx, z + dz
            if lot(*q) > 2.2: fl.append({'n': f'rug_{i}', 'k': 'rug', 'seed': 5000 + i, 'x': round(q[0], 2), 'z': round(q[1], 2), 'rot': round((math.pi / 2 if dx > 2 or dx < -2 else 0) + rg.normal(0, .15), 3)})
    for t in range(4000):
        x, z = rg.uniform(74, 438), rg.uniform(74, 434)
        if T[int((z - Z0) * 5), int((x - X0) * 5)] < .80 or not op[int(z * 2), int(x * 2)] or lot(x, z) < 2.4 or math.hypot(x - CX, z - CZ) < 15 or np.hypot(solid[:, 0] - x, solid[:, 1] - z).min() < 2.2 or any(math.hypot(p['x'] - x, p['z'] - z) < 24 for p in fl if p['k'] == 'planks'): continue
        fl.append({'n': f'planks_{t}', 'k': 'planks', 'seed': 6000 + t, 'x': round(x, 2), 'z': round(z, 2), 'rot': round(rg.uniform(-.7, .7), 3)})
    json.dump({'solid': PL, 'flat': fl}, open(sys.argv[2], 'w'), indent=0); print('짐 무더기', nb, '등대 발치', nf, '깃발 줄', len(B), '납작한 것', len(fl))
if __name__ == '__main__': main()
