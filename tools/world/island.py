# The whole new island out of its data (tools/world/island/: island.json = places, hunting grounds, monsters, roads; plan.npz = height, water, regions, a point every 4 m).
#   python tools/world/island.py <a folder for the work> --world <a COPY of rpg/world>      builds it: the fields of today go, the dungeons and the market stay
#   python tools/world/island.py --몬스터만 --world <rpg/world>                              only who lives where: no picture is made again
# What it makes for the ground tool (ground.py) lies in the folder; 벼랑 줄.json there is the list of the cliffs, for those who make their pictures.
import glob, itertools, json, math, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import dress, grade, groundblock, groundplan, roads as ways, strips, town as homes

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'island'); PLAN = os.path.join(DATA, 'harben.json'); RISE = groundblock.RISE; WET = 1.28      # how much lighter the still water lies than it was painted: by day one sees into it


UNDERFOOT = (('road_', 'dirt'), ('pave_', 'stone'), ('bridge_deck', 'wood'), ('field_', 'dirt'), ('hill_', 'sand'))      # what lies on the floors and is walked on: the sound of a step (the floors have their own word for it, "재질")
OLD_TREES = []


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def save(f, j):
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(j, h, ensure_ascii=False, separators=(',', ':'))


def ground(g, L, c=None):                       # a hunting ground as the game's zone: a monster named n times is met n times as often
    m = [k for k, n in g['몬스터'].items() for _ in range(n)]; return {'n': g['이름'], 'k': 0, 'lv': g['lv'], 't': g['영지'], 'm': m, 'th': g['분위기'], **({'light': L} if L else {}), **({'c': c} if c else {}), **{k: g[k] for k in ('hi', 'mo', 'cr', 'fl') if k in g}}


def monsters(J, W):
    WJ = load(f'{W}/world.json'); at = {z['n']: i for i, z in enumerate(WJ['zones']) if z['n']}; n = 0
    for g in J['사냥터']:
        if g['이름'] not in at: sys.exit(f"{g['이름']}: 이 세상에 없는 사냥터입니다. 먼저 섬을 지으세요")
        i = at[g['이름']]; z = ground(g, WJ['zones'][i].get('light'), WJ['zones'][i].get('c')); n += z != WJ['zones'][i]; WJ['zones'][i] = z
    check(J, WJ); save(f'{W}/world.json', WJ); print(f'사냥터 {n}곳의 몬스터를 바꿨습니다. 땅 그림은 그대로입니다')


def check(J, WJ):
    bad = [f"{g['이름']}: 없는 몬스터 {k}" for g in J['사냥터'] for k in g['몬스터'] if k not in WJ['mt'] and k not in OLD] + [f"{g['이름']}: 네 종이 넘습니다" for g in J['사냥터'] if len(g['몬스터']) > 4]
    if bad: sys.exit('\n'.join(bad))


OLD = set('rat hare young snake stray boar golem crow gob sheep fox ram crab gull turtle wpig gspider h_thief h_straw h_kelp h_spider h_wreck h_barnacle h_lizard h_bandit h_grunt h_toad h_golem h_poacher'.split())      # those of old Harben: the page's own table has them, world.json does not


def coast_line(J, D):
    """the bays and capes set down by hand are worked into the plan: at each place (island.json, 바닷가 선: x, z, how far the shore moves there, over what width) the shore is pushed out to sea or drawn in, and passes over to where it was"""
    O = J.get('바닷가 선'); D = {k: D[k].copy() for k in D.files}
    if not O: return D
    land = D['뭍']; n, m = land.shape; z, x = np.mgrid[0:n, 0:m] * 4.0 + 2; x += J['자리'][0]; z += J['자리'][1]; far = 45; d = 4 * (groundplan.away(~land, far) - groundplan.away(land, far)); push = sum(a * np.exp(-((x - u) ** 2 + (z - v) ** 2) / (2 * b * b)) for u, v, a, b in O)
    d = d + push + 7 * (groundplan.noise(n, m, 22, 947, 2) - 0.5) * (np.abs(push) > 6); new = np.where(np.abs(push) > 4, d > 0, land); cape, bay = new & ~land, land & ~new
    land[cape] = True; D['걷는땅'][cape] = True; D['물'][cape] = 0; D['높이'][cape] = 40; land[bay] = False; D['걷는땅'][bay] = False; D['물'][bay] = 1; D['높이'][bay] = -60; return D


def part_of(J, D):
    """only a part of the island is open (island.json, 여는 땅: regions, and what else of them is there already). The rest is not in the world at all: its roads stop short of the border, what stands there is left out,
    and the border itself is rock and wood. Gives J as that part has it, and which regions are open"""
    O = J['여는 땅']; RN = [r['이름'] for r in J['지역']]; yes = [RN.index(n) for n in O['지역']]; at = J['자리']; R = D['지역']; inn = np.isin(R, yes)
    here = lambda p: bool(inn[min(R.shape[0] - 1, max(0, int((p[1] - at[1]) / 4))), min(R.shape[1] - 1, max(0, int((p[0] - at[0]) / 4)))])
    land = D['뭍'] > 0; shut = ~inn & land; n = int(O.get('길을 끊는 거리', 24)) // 4; near = shut.copy()
    for dz in range(-n, n + 1):
        for dx in range(-n, n + 1):
            if dx * dx + dz * dz <= n * n: near |= np.roll(np.roll(shut, dz, 0), dx, 1)
    off = [(c['자리'], 18) for c in J['성'] if c['이름'] not in O.get('성', [])]; ok = lambda p: here(p) and not near[int((p[1] - at[1]) / 4), int((p[0] - at[0]) / 4)] and all(math.dist(p, c) > r for c, r in off); roads = []
    for o in J['길']:
        run = []
        for q in o['점'] + [None]:
            if q is not None and ok(q): run.append(q); continue
            if sum(math.dist(a, b) for a, b in zip(run, run[1:])) > 24: roads.append({**o, '점': run, **({} if len(run) == len(o['점']) else {'끊김': 1})})
            run = []
    J = {**J, '길': roads, '사냥터': [g for g in J['사냥터'] if g['지역'] in O['지역']], '다리': [q for q in J.get('다리', []) if here(q['가운데'])], '웅덩이': [q for q in J.get('웅덩이', []) if here(q['자리'])],
         '막는 경계': [b for b in J['막는 경계'] if b[0] in O['지역'] and b[1] in O['지역']], '들판 보스 자리': [b for b in J['들판 보스 자리'] if here(b['자리'])]}
    for k, f in (('마을', '이름'), ('성', '이름'), ('던전 입구', '이름')): J[k] = [q for q in J[k] if q[f] in O.get(k, [])]
    if '왕도 세리아' not in O.get('마을', []): J.pop('배', None)
    print(f"여는 땅: {', '.join(O['지역'])}, 사냥터 {len(J['사냥터'])}곳, 길 {len(roads)}줄 (끊긴 것 {sum('끊김' in o for o in roads)})"); return J, yes


def split(X, Z, n):                          # n grounds of the same size: every place goes to the nearest middle, and a middle with too much gives way
    P = np.c_[X, Z].astype(float); r = np.random.default_rng(3); C = [P[len(P) // 2]]
    while len(C) < n: d = np.min([((P - c) ** 2).sum(1) for c in C], 0); C.append(P[d.argmax()])
    C = np.array(C); w = np.zeros(n); goal = len(P) / n; s = 4.0
    for k in range(400):
        o = (((P[:, None] - C[None]) ** 2).sum(2) - w).argmin(1); a = np.bincount(o, minlength=n); w += s * (goal - a) * 64 / math.sqrt(goal * 64) * 4 * 0.995 ** k
        if k < 250: C = np.array([P[o == i].mean(0) if a[i] else P[r.integers(len(P))] for i in range(n)])
    return o, C


def rings(F):                                # the edge of all that is on (over 0.5), linked into lines: what is on lies to the left of the way they run
    on = F > 0.5; h, w = on.shape; seg = {}
    X = lambda j, i, j2, i2: (lambda t: (i + t * (i2 - i), j + t * (j2 - j)))((0.5 - F[j, i]) / (F[j2, i2] - F[j, i]))
    c = on[:-1, :-1] * 1 + on[:-1, 1:] * 2 + on[1:, 1:] * 4 + on[1:, :-1] * 8; J, I = np.nonzero((c > 0) & (c < 15))
    T = {1: 'lt', 2: 'tr', 3: 'lr', 4: 'rb', 5: 'ltrb', 6: 'tb', 7: 'lb', 8: 'bl', 9: 'bt', 10: 'trbl', 11: 'br', 12: 'rl', 13: 'rt', 14: 'tl'}
    for j, i in zip(J.tolist(), I.tolist()):
        E = {'t': ((j, i, 0), lambda: X(j, i, j, i + 1)), 'b': ((j + 1, i, 0), lambda: X(j + 1, i, j + 1, i + 1)), 'l': ((j, i, 1), lambda: X(j, i, j + 1, i)), 'r': ((j, i + 1, 1), lambda: X(j, i + 1, j + 1, i + 1))}; t = T[c[j, i]]
        for a, b in zip(t[::2], t[1::2]): seg[E[a][0]] = (E[b][0], E[a][1]())
    out = []
    while seg:                               # link them: the shut ground always on the same hand
        starts = set(seg) - {v[0] for v in seg.values()}; k = min(starts) if starts else next(iter(seg)); L = []
        while k in seg: k, p = seg.pop(k); L.append(p)
        if len(L) > 7: out.append(np.array(L))
    return out


def lines(F, H, wat, at):                    # the cliffs as lines. F: how much shut, a point every 2 m; H: height there. Along the edge of all that is shut: which way it looks, and how far the ground rises behind it
    h, w = F.shape; out = rings(F)
    G = lambda A, x, z: A[np.clip(z.round().astype(int), 0, h - 1), np.clip(x.round().astype(int), 0, w - 1)]; R = []
    for L in out:
        q = np.vstack([L[-3:], L, L[:3]]) if np.hypot(*(L[0] - L[-1])) < 3 else np.vstack([L[:1]] * 3 + [L] + [L[-1:]] * 3); q = np.stack([q[i:len(q) - 6 + i] for i in range(7)]).mean(0)[::3]
        if len(q) < 4: continue
        d = np.gradient(q, axis=0); n = np.c_[d[:, 1], -d[:, 0]]; n /= np.hypot(*n.T)[:, None] + 1e-9
        s = 1 if G(F, *(q + 2 * n).T).mean() > G(F, *(q - 2 * n).T).mean() else -1; n *= s                        # n: into what is shut
        lo = G(H, *(q - 2 * n).T); top = lo.copy(); deep = np.zeros(len(q)); go = np.ones(len(q), bool)
        for k in range(1, 45): u = q + k * n; go &= G(F, *u.T) > 0.45; v = G(H, *u.T); go &= v > top - 1.5; deep = np.where(go, k * 2, deep); top = np.where(go, np.maximum(top, v), top)
        up = G(H, *(q + (deep / 2 + 1.5)[:, None] * n).T); top = np.maximum(top, up); rise = top - lo; foot = rise > 1.5; a = -n
        for i, j in runs(foot):
            if j - i < 3: continue
            nz = a[i:j, 1].mean(); wd = np.hypot(*np.diff(q[i:j], axis=0).T).sum() * 2; out_ = np.abs(a[i:j, 0]).mean()
            R.append(dict(점=[[round(float(x * 2 + at[0]), 1), round(float(y * 2 + at[1]), 1)] for x, y in q[i:j]], 솟음=[round(float(v), 1) for v in rise[i:j]], 깊이=[round(float(v)) for v in deep[i:j]], 보임='앞' if nz > 0.5 else '뒤' if nz < -0.5 else '옆', 길이=round(float(wd)), 물가=int(bool(G(wat, *(q[i:j] - 2 * n[i:j]).T).mean() > 0.5))))
    return R


def runs(b): d = np.diff(np.r_[0, b.astype(int), 0]); return zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0])


BAY = (0.0, 0.5, 0.5)      # how far the sea's edge wanders: wide bays, bends, small bends


def main():
    W = os.path.normpath(sys.argv[sys.argv.index('--world') + 1]); J = load(f'{DATA}/island.json')
    if '--몬스터만' in sys.argv: return monsters(J, W)
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); w, h = J['크기']; at = tuple(J['자리']); D = coast_line(J, np.load(f'{DATA}/plan.npz')); WJ = load(f'{W}/world.json'); check(J, WJ); note = []; J, OPEN = part_of(J, D) if '여는 땅' in J else (J, None)
    lay = lambda a, by: np.pad(a, ((0, h // by - a.shape[0]), (0, w // by - a.shape[1])), mode='edge')
    rid, wat, H = lay(D['지역'], 4), lay(D['물'], 4), lay(D['높이'], 4) / 10; walk = lay(D['걷는땅'], 4); sea = ~lay(D['뭍'], 4); wat = np.where(sea, 1, wat); walk &= ~sea
    N1 = lambda m, k, o=3: groundplan.noise(h + 1, w + 1, m, k, o, at).astype(np.float32) - 0.5; big = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BICUBIC).crop((0, 0, w + 1, h + 1)))
    grow = lambda a: (lambda b: (b.__setitem__((-1,), b[-2]), b.__setitem__((slice(None), -1), b[:, -2]), b)[2])(big(a).copy()); nz = N1(7, 901)
    water = grow(np.isin(wat, (1, 3))) + 0.5 * nz > 0.5; pool = (grow(wat == 2) + 0.4 * nz > 0.5) & ~water; rock = (grow(~walk & (wat != 1) & (wat != 3)) + 0.5 * nz > 0.5) & ~water
    ART = sys.argv[sys.argv.index('--띠') + 1] if '--띠' in sys.argv else None; laid = []
    if ART:                                   # the shores lie as the strips do
        s = sea.copy()
        for _ in range(8): s = s | np.roll(s, 1, 0) | np.roll(s, -1, 0) | np.roll(s, 1, 1) | np.roll(s, -1, 1)
        # the shore wanders: no lake is a rounded square. Where a bridge comes it stays, and no stream is cut
        y, x = np.mgrid[0:h + 1, 0:w + 1].astype(np.float32); hold = np.ones(water.shape, np.float32)
        for b in J.get('다리', []): hold = np.minimum(hold, groundplan.S(60, 110, np.hypot(x + at[0] - b['가운데'][0], y + at[1] - b['가운데'][1])))
        last = (1e9, 0)
        for o in J['길']:                     # nor does a ford grow wider
            for p in strips.even(o['점'], 5.0):
                c = (int(np.clip(p[1] - at[1], 0, h)), int(np.clip(p[0] - at[0], 0, w)))
                if water[c] and math.dist(p, last) > 14: last = tuple(p); q = np.s_[max(0, c[0] - 60):c[0] + 61, max(0, c[1] - 60):c[1] + 61]; hold[q] = np.minimum(hold[q], groundplan.S(20, 58, np.hypot(x[q] + at[0] - p[0], y[q] + at[1] - p[1])))
        # a lake winds in small bends; the open sea has a few wide bays and capes, straight stretches between them, and small bends only here and there: bends all of one size look like the teeth of a saw
        nn = lambda m, k, o=2: groundplan.noise(h + 1, w + 1, m, k, o, at) - 0.5; salt_ = groundplan_blur((grow(s) > 0.5).astype(np.float32), 200); salt_ = np.clip(salt_ * 4, 0, 1); few = groundplan.S(0.02, 0.16, nn(150, 935))
        wide = water.astype(np.float32); f = groundplan_blur(wide, 110) * (1 - salt_ * hold) + groundplan_blur(wide, 220) * salt_ * hold + hold * ((1 - salt_) * 0.62 * nn(34, 931) + salt_ * (BAY[0] * nn(290, 937, 1) + BAY[1] * nn(120, 938, 1) + BAY[2] * few * nn(46, 939, 1)).clip(-0.4, 0.42)); core = groundplan_blur(water.astype(np.float32), 30) > 0.93; f = np.where(hold < 0.02, water, f > 0.5); one_ = groundblock.label(f | core); most = np.bincount(one_.ravel()); one_ = (one_ > 0) & (most[one_] > 1500); water = (f | core) & one_
        for b in J.get('다리', []):           # under a bridge the water is as wide as the bridge was built for
            t = math.radians(b['방향']); u = (x + at[0] - b['가운데'][0]) * math.cos(t) - (y + at[1] - b['가운데'][1]) * math.sin(t); v = (x + at[0] - b['가운데'][0]) * math.sin(t) + (y + at[1] - b['가운데'][1]) * math.cos(t); m = np.abs(v) < 15; water |= m & (np.abs(u) < b['물'] / 2); water &= ~(m & (np.abs(u) >= b['물'] / 2) & (np.abs(u) < b['물'] / 2 + 14))
        for o in J.get('웅덩이', []): q = np.hypot((x + at[0] - o['자리'][0]) / o['반지름'][0], (y + at[1] - o['자리'][1]) / o['반지름'][1]); water |= q + 0.9 * (groundplan.noise(h + 1, w + 1, 13, 933, 2, at) - 0.5) < 1
        del x, y, f, core
        salty = (grow(s) > 0.5) | (groundplan_blur((grow(s) > 0.5).astype(np.float32), 200) > 0.03) & (groundplan_blur(water.astype(np.float32), 110) > 0.30)      # a wide bay is the sea too
        if os.environ.get('물가만'): np.savez_compressed(os.environ['물가만'], water=water, sea=salty, at=at); return
        sh = dress.shore(water, salty, at, f'{ART}/물가 띠 2/호수', sea_strips(ART), out); water = sh['water'] > 0.5; mere = groundplan_blur(grow(wat == 2), 40) + 0.5 * (groundplan.noise(h + 1, w + 1, 21, 71, 2, at) - 0.5) > 0.5; mere &= ~dress.spread(water, 10) & ~dress.spread(rock, 8); s2 = dress.shore(mere, np.zeros_like(mere), at, f'{ART}/물가 띠 2/호수', f'{ART}/물가 띠 2/호수', out, tag='pool'); pool = (s2['water'] > 0.5) & ~water; sh = {**sh, 'pieces': sh['pieces'] + s2['pieces']}; print(f"얕은 물 {s2['n']}곳"); rock &= ~water; print(f"물가 띠 {len(sh['pieces'])}토막, 둘레 {sh['n']}곳, 줄에서 가장 먼 곳 {sh['far']} m, 한 화면에 같은 것 {sh['twice']}번(바로 옆 {sh['beside']}번), 못 이은 둘레 {sh['bad']}, 작아서 뺀 물 {sh['small']}곳")
    # ---- which region a metre belongs to, the borders wandering a little; and the borders that are walls
    y, x = np.mgrid[0:h + 1, 0:w + 1]; wx, wz = 9 * N1(26, 905, 2), 9 * N1(26, 906, 2); near = lambda a, by: a[np.clip(((y + wz) / by).astype(int), 0, a.shape[0] - 1), np.clip(((x + wx) / by).astype(int), 0, a.shape[1] - 1)]
    reg = near(rid, 4); RN = [r['이름'] for r in J['지역']]; LV = [[int(v) for v in (r['lv'].split('~') * 2)[:2]] for r in J['지역']]
    # ---- places
    disc = lambda p, r: np.hypot(x + at[0] - p[0], y + at[1] - p[1]) < r
    zone = np.zeros((h + 1, w + 1), np.uint8); Z = []; clear = []
    def box(p, r): return np.s_[max(0, int(p[1] - at[1] - r)):int(p[1] - at[1] + r) + 2, max(0, int(p[0] - at[0] - r)):int(p[0] - at[0] + r) + 2]
    town = np.zeros_like(zone, bool); poly = []
    for t in J['마을']: s = box(t['자리'], t['반지름'] + 8); town[s] |= np.hypot(x[s] + wx[s] + at[0] - t['자리'][0], y[s] + wz[s] + at[1] - t['자리'][1]) < t['반지름']
    for c in J['성']: s = box(c['자리'], 190); m = np.zeros_like(town); m[s] = groundblock.inside(c['공성 구역'], (x[s][0] + at[0])[None] + 1e-3, (y[s][:, 0] + at[1])[:, None] + 1e-3); poly.append(m)
    taken = town | np.logical_or.reduce(poly)
    for t, m in [(t, None) for t in J['마을']] + list(zip(J['성'], poly)):      # a town or a castle is of one region, the one its middle stands in
        m = m if m is not None else np.hypot(x + at[0] - t['자리'][0], y + at[1] - t['자리'][1]) < t['반지름'] + 12; reg[m] = reg[int(t['자리'][1] - at[1]), int(t['자리'][0] - at[0])]
    rock &= ~taken; free = ~rock & ~water; wall = np.zeros_like(rock); deep = int(math.ceil(J['막는 높이'] * RISE)); seals = []
    for a, b in J['막는 경계']:
        lo, hi = sorted((RN.index(a), RN.index(b)), key=lambda i: LV[i][0]); A, B = free & (reg == hi), free & (reg == lo); k = np.zeros_like(A)
        for d in range(1, deep + 1): k[:-d] |= B[d:]                # the low side in front of it: the whole face shows, and it covers that much of the ground behind
        r = 5
        for dz in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dz * dz <= r * r: k[max(0, -dz):h + 1 - max(0, dz), max(0, -dx):w + 1 - max(0, dx)] |= B[max(0, dz):h + 1 + min(0, dz), max(0, dx):w + 1 + min(0, dx)]
        k &= A; wall |= k; seals.append((a, b, k.sum() / 1e4))
    if OPEN is not None:                      # the land that is not open: rock and wood from its border on, a face of rock where one looks at it from below
        out_ = free & ~np.isin(reg, OPEN); B = free & np.isin(reg, OPEN); k = dress.spread(B, 26); k[:-deep] |= B[deep:]; wall |= k & out_; rock |= out_; free &= ~out_; FAR = out_ & ~dress.spread(B, 64); print(f'닫힌 땅의 가장자리 {(k & out_).sum() / 1e4:.1f} ha')
    else: FAR = None
    lost = [float((wall & (reg == i)).sum() / 1e4) for i in range(len(RN))]; rock |= wall; free &= ~wall; print('막은 경계 (ha):', ', '.join(f'{a}|{b} {v:.2f}' for a, b, v in seals))
    FORT = max(glob.glob(f'{ART}/하르벤 담과 문 *')) if ART else None; VI = dress.village(f'{ART}/하르벤 배치 1/하르벤 배치.json', J['마을'][0]['자리'], J['길'], f'{FORT}/담 자료.json', PLAN) if ART else None
    if VI:
        GO = [(*o['자리'], o.get('반지름', 90)) for k in ('마을', '성', '들판 보스 자리') for o in J.get(k, [])] + [(*d['자리'], 14) for d in J['던전 입구']]; off, BE = dress.span(VI['roads'], J.get('다리', [])); GO += [(*p, 0) for p in BE]; print('길이 지나지 않는 다리:', off); quiet = [(*o['자리'], o.get('반지름', 60) + 25) for k in ('마을', '성') for o in J.get(k, [])]; lay_ = lambda c: ways.lay(VI['roads'], f'{ART}/길 띠 한 벌', c, fix=BE, still=lambda px, pz: 0.0 if any(math.hypot(px - a, pz - b) < 34 for a, b in VI['gates'] + BE) else min((0.9 if i < len(J['마을']) else 0.0 for i, (a, b, c) in enumerate(quiet) if math.hypot(px - a, pz - b) < c), default=1.0)); ok_ = lambda p: not (water | rock)[int(np.clip(p[1] - at[1], 0, h)), int(np.clip(p[0] - at[0], 0, w))]; os.makedirs(f'{out}/first', exist_ok=True); RD = lay_(f'{out}/first'); more_, free_, forks = dress.tie(RD['roads'], ok_, GO)
        if more_: VI['roads'] = VI['roads'] + more_; RD = lay_(out); _, free_, forks = dress.tie(RD['roads'], lambda p: False, GO)
        print(f'이어 준 길 {len(more_)}곳, 들에서 끝나는 길 {len(free_)}곳', [(round(a), round(b)) for a, b in free_]); RD = {**RD, 'free': free_, 'part': forks}; J['길'] = RD['roads']; print(f"길 띠 {len(RD['pieces'])}토막, 이은 길 {RD['strokes']}줄, 갈림 {RD['forks']}곳, 끝 {RD['ends']}곳, 한 화면에 같은 것 {RD['twice']}번(바로 옆 {RD['beside']}번), 줄에서 가장 먼 곳 {max(r.get('far', 0) for r in RD['roads']):.1f} m, 못 놓은 길 {RD['bad']}")
    # ---- roads run over water on bridges
    B = []; roads = [dict(점=o['점'], 폭=o['폭'], **({'끝': o['끝']} if '끝' in o else {})) for o in J['길']]; cell = lambda p: (int(np.clip(p[1] - at[1], 0, h)), int(np.clip(p[0] - at[0], 0, w)))
    for o in J['길']:
        P = np.array(o['점']); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; t = np.arange(0, s[-1], 2.0); q = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]; b = np.array([water[cell(p)] for p in q])
        for i, j in runs(b): e = q[max(0, i - 4):j + 4]; B.append(dict(점=np.round(e[[0] + list(range(2, len(e) - 2, 3)) + [-1]], 1).tolist(), 폭=8, 길=f"{o.get('에서', '')}-{o.get('까지', '')}", 물=int(j - i) * 2))
        for p in q:                          # a road is open ground, whatever the hills did there
            c = cell(p); r = 6; v = np.s_[max(0, c[0] - r):c[0] + r + 1, max(0, c[1] - r):c[1] + r + 1]; rock[v] &= wall[v]
    if VI:                                    # the roads end at its two ends; one walks between them
        B = [b for b in B if not any(math.dist(b['점'][len(b['점']) // 2], q['가운데']) < q['길이'] / 2 + 8 for q in J.get('다리', []))]
        for q in J.get('다리', []): t = math.radians(q['방향']); B.append(dict(점=[[round(q['가운데'][0] + s_ * math.cos(t) * q['길이'] / 2, 1), round(q['가운데'][1] - s_ * math.sin(t) * q['길이'] / 2, 1)] for s_ in (-1, -0.5, 0, 0.5, 1)], 폭=8, 길=f"다리 {q['이름']}", 물=round(q['물'])))
    if ART:                                   # where no bridge lies (island.json, 다리): a ford, the bed showing through. No road is drawn on water
        for b in B:
            m_ = b['점'][len(b['점']) // 2]; b['여울'] = int(not any(math.dist(m_, q['가운데']) < q['길이'] / 2 for q in J.get('다리', [])))
            if b['여울']: f = groundplan.S(9, 4, groundplan.dist(h + 1, w + 1, at, b['점'], far=12)); sh['deep'] = np.minimum(sh['deep'], 1 - f)
        RD['pieces'] = [p for p in RD['pieces'] if not water[cell(p[6])]]; print(f"여울 {sum(b['여울'] for b in B)}곳, 다리 {sum(not b['여울'] for b in B)}곳:", [(b['점'][0], b['물']) for b in B if not b['여울']])
    rock &= ~taken | wall      # towns and castles stand on level ground: what rises there comes with their own plans
    free = ~rock & ~water
    # ---- the hunting grounds: every region cut into equal ones, each name to the place meant for it
    g8 = free[4::8, 4::8] & ~taken[4::8, 4::8]; r8 = reg[4::8, 4::8]; own = np.full(r8.shape, 255, np.uint8); ha = {}
    for i, n in enumerate(RN):
        G = [g for g in J['사냥터'] if g['지역'] == n]
        if not G: continue
        j, k = np.nonzero(g8 & (r8 == i)); o, C = split(k, j, len(G)); C = C * 8 + 4 + np.array(at); d = np.array([[np.hypot(*(c - g['어림 자리'])) for c in C] for g in G]); pick = min(itertools.permutations(range(len(G))), key=lambda p: sum(d[a, b] ** 2 for a, b in enumerate(p)))
        for a, b in enumerate(pick):
            q = len(Z) + 1; s = o == b; own[j[s], k[s]] = q; pj, pk = j[s], k[s]; e = ((pj - pj.mean()) ** 2 + (pk - pk.mean()) ** 2).argmin(); Z.append(ground(G[a], G[a].get('빛', J.get('들의 빛')), [int(pk[e] * 8 + 4 + at[0]), int(pj[e] * 8 + 4 + at[1])])); ha[G[a]['이름']] = [n, d[a, b]]
    zone = np.zeros((h + 1, w + 1), np.uint8)
    for i in range(len(RN)):                 # what nobody walks on belongs to the ground beside it, but never over the border of a region: a wall there has the strong ones on its own side only
        o = np.where(r8 == i, own, 255); m = reg == i
        if OPEN is not None and i not in OPEN: continue
        for _ in range(200):
            q = o.copy()
            for a, s in ((0, 1), (0, -1), (1, 1), (1, -1)): r = np.roll(o, s, a); f = (q == 255) & (r != 255); q[f] = r[f]
            if (q == o).all(): break
            o = q
        zone[m] = near(o, 8)[m]
    zone[near(sea.astype(np.uint8), 4) > 0] = 0
    for t in J['마을']: Z.append({'n': t['이름'], 'k': 1, 'lv': 0, 't': t['영지'], 'th': t['분위기'], **({'light': J.get('마을 빛', J['들의 빛'])} if '들의 빛' in J else {}), 'c': [round(v) for v in t['자리']]}); s = box(t['자리'], t['반지름'] + 8); m = town[s] & (np.hypot(x[s] + at[0] - t['자리'][0], y[s] + at[1] - t['자리'][1]) < t['반지름'] + 12); zone[s] = np.where(m, len(Z), zone[s]); clear.append({'x': t['자리'][0], 'z': t['자리'][1], '반지름': round(t['반지름'] * 0.45)})
    for c, m in zip(J['성'], poly): Z.append({'n': c['이름'] if '이름' in c else c['n'], 'k': 2, 'lv': 0, 't': c['영지'], 'th': c['분위기'], **({'light': J['들의 빛']} if '들의 빛' in J else {}), 'c': [round(v) for v in c['자리']]}); zone[m] = len(Z); clear.append({'x': c['자리'][0], 'z': c['자리'][1], '반지름': 45})
    for b in J['들판 보스 자리']: clear.append({'x': b['자리'][0], 'z': b['자리'][1], '반지름': b['반지름']})
    for d in J['던전 입구']: clear.append({'x': d['자리'][0], 'z': d['자리'][1], '반지름': 12})
    if VI: clear[0:1] = VI['squares']
    for c in clear: s = box((c['x'], c['z']), c['반지름']); m = np.hypot(x[s] + at[0] - c['x'], y[s] + at[1] - c['z']) < c['반지름']; rock[s] &= ~m | wall[s]; water[s] &= ~m | (near(wat, 4)[s] == 3)
    Image.fromarray(zone).save(f'{out}/자리_구역.png')
    # ---- the cliffs as lines, for their pictures
    s2 = lambda a: np.asarray(Image.fromarray((a[:h, :w] * 255).astype(np.uint8)).resize((w // 2, h // 2), Image.BOX), np.float32) / 255; F = s2(rock); F = groundplan_blur(F); h2 = np.asarray(Image.fromarray(H.astype(np.float32)).resize((w // 2, h // 2), Image.BICUBIC)); h2 = h2 + J['막는 높이'] * groundplan_blur(s2(wall), 2)
    L = lines(F, h2, s2(water), at); show = [l for l in L if l['보임'] == '앞']
    for l in L: l['높이'] = [round(min(max(3.0, d / RISE), r, 14.0), 1) for r, d in zip(l['솟음'], l['깊이'])] if l['보임'] == '앞' else [round(min(r, 14.0), 1) for r in l['솟음']]
    save(f'{out}/벼랑 줄.json', {'설명': '점: 밑줄(땅의 x, z), 솟음: 실제로 오르는 높이 m, 깊이: 못 걷는 띠의 폭 m, 높이: 그려도 사냥터를 덮지 않는 높이 m(앞을 보는 것), 보임: 앞=화면을 봄', '줄': L}); save(f'{out}/다리 자리.json', B)
    print(f"벼랑 줄 {len(L)}개 {sum(l['길이'] for l in L) / 1000:.1f} km (앞 {sum(l['길이'] for l in show) / 1000:.1f}, 옆 {sum(l['길이'] for l in L if l['보임'] == '옆') / 1000:.1f}, 뒤 {sum(l['길이'] for l in L if l['보임'] == '뒤') / 1000:.1f}), 그 가운데 물가 {sum(l['길이'] for l in L if l['물가']) / 1000:.1f}; 다리 {len(B)}곳")
    CL = []
    if ART:
        q = Image.new('L', (rock.shape[1], rock.shape[0])); d = ImageDraw.Draw(q)      # where neither a face nor its foot may lie: the roads, the clearings
        for r in roads: d.line([(a - at[0], b - at[1]) for a, b in r['점']], fill=1, width=int(r['폭'] + 5), joint='curve')
        for c in clear: a, b, r = c['x'] - at[0], c['z'] - at[1], c['반지름']; d.ellipse([a - r, b - r, a + r, b + r], fill=1)
        way = np.asarray(q) > 0; CL, CD, left = dress.cliffs(L, f'{ART}/벼랑 한 벌 3', at, water | taken | town | pool | way)
        for o in (o for r in CL for o in r):  # the ground before a cliff is open up to its foot
            b = np.array(o['base']); s = np.s_[max(0, int(b[:, 1].min() - at[1]) - 1):int(b[:, 1].max() - at[1]) + 14, max(0, int(b[0, 0] - at[0])):int(b[-1, 0] - at[0]) + 1]; zz = np.interp(x[s][0] + at[0], b[:, 0], b[:, 1]); v = y[s] + at[1] - zz[None]; rock[s] &= ~((v > 0) & (v < 12)) | wall[s]
            t = np.array(o['top']); hh = np.array(o['h']); s = np.s_[max(0, int((t[:, 1] - hh * RISE).min() - at[1]) - 12):max(0, int(b[:, 1].max() - at[1]) + 1), max(0, int(b[0, 0] - at[0]) - 1):int(b[-1, 0] - at[0]) + 2]; zz = np.interp(x[s][0] + at[0], b[:, 0], b[:, 1]); v = zz[None] - y[s] - at[1]
            rock[s] |= (v > 0) & (v < (np.interp(x[s][0] + at[0], t[:, 0], hh) * RISE + 9)[None]) & ~taken[s] & ~water[s] & ~way[s]      # nobody walks round its end and stands on top
        print(f"벼랑 토막 {sum(map(len, CL))}개를 {len(CL)}줄에 놓음, 그림을 못 놓은 앞 벼랑 {left / 1000:.1f} km")
    if ART: rock, sh['fill'] = shores(rock, water, pool, wall, CL, way, taken, at); free = ~rock & ~water
    for n, a in (('물', water), ('얕은 물', pool), ('벼랑', rock)): Image.fromarray((a * 255).astype(np.uint8)).save(f'{out}/자리_{n}.png')
    if ART: Image.fromarray((sh['deep'] * 255).astype(np.uint8)).save(f'{out}/자리_물.png'); Image.fromarray(((water | pool) * 255).astype(np.uint8)).save(f'{out}/자리_얕은 물.png')
    # ---- the world: the fields of today make room; the dungeons and the market stay, and so do their numbers
    far = lambda k: int(k.split('_')[0]) >= (24 if OPEN is None else 48) and (OPEN is None or int(k.split('_')[1]) >= 48); WJ['blocks'] = {k: v for k, v in WJ['blocks'].items() if far(k)}; keep = {z['n'] for z in Z}
    for i, z in enumerate(WJ['zones']):
        if (z['k'] < 4 or OPEN is not None) and z['n'] != WJ['mkt']['n'] and z['n'] not in keep: WJ['zones'][i] = {'n': '', 'k': 3, 'lv': 0, 't': 0, 'th': 'mount'}
    WJ.pop('old', None); T0 = {t['n']: t for t in WJ['towns']}; NP = T0['그라드 야영지']; TW = []
    for t in J['마을'] + J['성']:
        n = t.get('이름') or t['n']; o = T0[n]; p = t['자리']; q = o if o['npcs'] else NP; c = int('공성 구역' in t); TW.append({'n': n, 'p': p, **({'s': [round(p[0] - 6, 1), round(p[1] + 6, 1)]} if n == J['마을'][0]['이름'] else {}), 't': t['영지'], 'c': c, 'old': 0, 'npcs': [] if c else [[k, round(a - q['p'][0] + p[0], 1), round(b - q['p'][1] + p[1], 1)] for k, a, b in q['npcs']], 'a': [round(p[0] + 0.2, 1), round(p[1] - 3, 1)]})
    if VI: TW[0].update(s=VI['s'], a=VI['a'], npcs=VI['npcs'])
    order = [t['n'] for t in WJ['towns']]; WJ['towns'] = sorted(TW, key=lambda t: order.index(t['n'])); PT = [p for p in WJ['portals'] if min(p['p'][0], p['to'][0]) > 6000 and OPEN is None]; home = WJ['towns'][0]
    for d in J['던전 입구']:
        x0, z0 = d['자리']; a = next(p for p in WJ['portals'] if p['p'][0] < 6000 and p['n'] == d['이름'] + ' 1층'); b = next(p for p in WJ['portals'] if p['p'][0] > 6000 and p['to'][0] < 6000 and math.hypot(p['p'][0] - a['to'][0], p['p'][1] - a['to'][1]) < 20); PT += [{**a, 'p': [x0, z0]}, {**b, 'to': [round(x0 - 3.9, 1), round(z0 + 3.9, 1)]}]
    m = next(p for p in WJ['portals'] if p['p'][0] > 12200 and p['to'][0] < 6000 and p['n'] == home['n']); PT.append({**m, 'to': home['a']})
    # the boat: from the shore nearest to the isle, and back
    if '배' in J:
      isle, main_ = J['배'][1], next(t for t in J['마을'] if t['이름'] == J['배'][0]); im = ~rock & ~water; im = im & np.roll(im, 6, 0) & np.roll(im, -6, 0) & np.roll(im, 6, 1) & np.roll(im, -6, 1); ii = RN.index(isle); mi = reg[cell(main_['자리'])]
      p1, p2 = [np.c_[np.nonzero((im & (reg == i))[::4, ::4])] * 4 for i in (ii, mi)]; c = p1.mean(0); s = p2[((p2 - c) ** 2).sum(1).argmin()]; e = p1[((p1 - s) ** 2).sum(1).argmin()]; g = lambda p, d=(0, 0): [round(float(p[1] + at[0] + d[0]), 1), round(float(p[0] + at[1] + d[1]), 1)]; ps, pe = g(s), g(e); un = np.array(pe) - ps; un = un / np.hypot(*un) * 5
      PT += [{'p': ps, 'r': 2.6, 'to': np.round(np.array(pe) + un, 1).tolist(), 'n': isle}, {'p': pe, 'r': 2.6, 'to': np.round(np.array(ps) - un, 1).tolist(), 'n': '붉은 사막 나루'}]; clear += [{'x': p[0], 'z': p[1], '반지름': 9} for p in (ps, pe)]
    WJ['portals'] = PT; WJ['spots'] = [{'n': b['곳'], 'p': b['자리'], 'r': b['반지름'], **({'m': b['보스']} if b['보스'] else {})} for b in J['들판 보스 자리']]; WJ['map'] = {**WJ['map'], 'x': at[0], 'z': at[1], 'w': w, 'h': h}; WJ['mapv'] = J.get('맵 번호', 1); save(f'{W}/world.json', WJ)
    K = {'이름표': 'island', **load(f'{DATA}/floors.json'), '자리': list(at), '밑그림': {'크기': [w, h], '씨': 3, '풀 몫': 0.55, '길': roads, '빈터': clear, '건널 곳': B, '지형 그림': {n: f'자리_{n}.png' for n in ('물', '얕은 물', '벼랑')}}, '서는 자리': [home['s'], PT[-2]['to'] if len(PT) > 1 else home['a']], '빈 바다': 48, '구역 그림': '자리_구역.png', '구역': Z}
    if ART: window(K, ART, out, W, sh, RD, CL, CD, VI, rock, water, pool, reg, RN, roads, clear, taken, town, sea, J['들판 보스 자리'], FAR)
    src = sys.argv[sys.argv.index('--바닥') + 1] if '--바닥' in sys.argv else DATA
    for f in K['바닥'].values():
        if os.path.normpath(src) != os.path.normpath(out): shutil.copy(os.path.join(src, f['그림']), out)
    save(f'{out}/땅 자료.json', K); r = subprocess.run([sys.executable, '-B', os.path.join(HERE, 'ground.py'), f'{out}/땅 자료.json', '--world', W]).returncode
    save(f'{out}/사냥터.json', {'빈 경계로 준 땅 ha': dict(zip(RN, np.round(lost, 2).tolist())), '사냥터': ha}); sys.exit(r)


def shores(rock, water, pool, wall, CL, way, taken, at):
    """along water nothing is shut that nobody sees why: eight metres of bank are open, unless a border lies there or no one could come to them; and slips of land too narrow to walk (under five metres, between a wood and a cliff) belong to what is shut beside them. Returns what is shut now, and where it reaches the water and so must show it"""
    d = groundplan.away(water, 10); held = dress.spread(wall, 12)
    for r in CL:
        for o in r: b = np.array(o['base'] + o['top']); held[max(0, int(b[:, 1].min() - at[1]) - 16):max(0, int(b[:, 1].max() - at[1]) + 8), max(0, int(b[:, 0].min() - at[0]) - 6):max(0, int(b[:, 0].max() - at[0]) + 6)] = True
    strip = rock & (d < 9) & ~held; free = ~rock & ~water; n = strip.sum(); wide = lambda a, r: groundplan.away(groundplan.away(~a, 5) > r, 5) < r + 0.7      # what a disc of r metres can lie in
    def main_(a): L = groundblock.label(a); c = np.bincount(L.ravel()); c[0] = 0; big = c > 4000; return big[L]
    on = main_(wide(free | strip, 2.5)); opened = strip & on; rock = rock & ~opened; free = ~rock & ~water; thin = free & ~wide(free, 2.4) & ~way & ~taken & ~pool; L = groundblock.label(thin); c = np.bincount(L.ravel()); c[0] = 0; thin = (c >= 14)[L] & ~held; rock |= thin
    left = rock & (d < 9) & ~held; print(f'물가: 막혔던 {n / 1e4:.1f} ha 가운데 {opened.sum() / 1e4:.1f} ha를 열었고, 좁은 자투리 {thin.sum() / 1e4:.1f} ha는 숲에 붙임'); return rock, left


CAMP = (500, -284)


def beach_kit(ART):
    """the sand: the bright one of the 3D team when it is there, else the stand-in of the same shape made from their first"""
    return next(p for p in (f'{ART}/해안 바닥 2', f'{HERE}/../../_시험/map/모래 2', f'{ART}/해안 바닥 1') if os.path.exists(f'{p}/마른 모래.webp'))


def beach(which, brine, zones, at, N):
    """the hunting ground on the shore is the shore: from the water 130 m inland along the south coast, all of it sand; what it held behind that, up to the wall of the village, is the ground before the village"""
    k = {q.get('n'): i + 1 for i, q in enumerate(zones)}; b, a = k.get('해안 모래밭'), k.get('하르벤 앞들')
    if not b or not a: return which
    h, w = which.shape; x, z = np.arange(w)[None, :] + at[0], np.arange(h)[:, None] + at[1]; deep = 130 * groundplan.S(-452, -392, x) * groundplan.S(232, 172, x); mine = np.isin(which, [k[n] for n in ('해안 모래밭', '하르벤 앞들', '풍차 들판', '바람결 초원') if n in k])
    near = mine & (z > 60) & (brine < deep + (30 * (N(60, 171) - 0.5) + 8 * (N(9, 172) - 0.5)) * (deep > 20)); out = np.where((which == b) & ~near, a, which); out[near] = b; print(f'모래밭 {near.sum() / 1e4:.1f} ha, 앞들로 넘긴 풀밭 {((which == b) & ~near).sum() / 1e4:.1f} ha'); return out.astype(which.dtype)


def carpets(which, zones, N, off, have, sand, spots=(), at=(0, 0)):
    """the floor each hunting ground is known by: {name: how much (0..1), a point a metre}. Where two grounds meet both lie in patches through each other over some twenty metres. off: where none may lie (0..1)"""
    k = {q.get('n'): i + 1 for i, q in enumerate(zones)}; S = groundplan.S; out = {}; h, w = which.shape
    def of(n): d = soft((which == k[n]).astype(np.float32), 13) if n in k else np.zeros(which.shape, np.float32); return S(0.32, 0.62, d + 0.6 * (N(29, 301) - 0.5) + 0.7 * (N(11, 302) - 0.5) + 0.5 * (N(4, 303) - 0.5)) * S(0.08, 0.20, d)
    def under(n, a):                         # what is made for one floor stands on that floor (spots: name, x, z, r)
        for m, x, z, r in spots:
            if m != n: continue
            s = np.s_[max(0, int(z - at[1] - r - 6)):max(0, int(z - at[1] + r + 7)), max(0, int(x - at[0] - r - 6)):max(0, int(x - at[0] + r + 7))]; v, u = np.mgrid[s]
            if u.size: a[s] = np.maximum(a[s], S(3.5, -2.5, np.hypot(u + at[0] - x, (v + at[1] - z) * 1.25) - r + 7 * (n4[s] - 0.5) + 5 * (n9[s] - 0.5)))
        return a
    n4, n9 = N(4, 371), N(9, 372)
    def lie(n, ground, a): out[n] = (under(n, a * of(ground)) * off).clip(0, 1).astype(np.float32) if n in have and ground in k else None
    def share(ground, f, part, soft=0.06): q = np.quantile(f[which == k[ground]], 1 - part) if ground in k and (which == k[ground]).any() else 9; return S(q - soft, q + soft, f)      # this part of the ground, in flocks great and small; the grass goes on between
    lie('히스 바닥', '언덕 목초지', share('언덕 목초지', 0.58 * N(18, 311) + 0.28 * N(7, 312) + 0.14 * N(3, 313), 0.52))
    lie('꽃 핀 풀밭', '하르벤 앞들', share('하르벤 앞들', 0.58 * N(18, 321) + 0.28 * N(7, 322) + 0.14 * N(3, 323), 0.55, 0.085))
    lie('금빛 긴 풀', '바람결 초원', share('바람결 초원', 0.60 * N(22, 331) + 0.26 * N(9, 332) + 0.14 * N(3, 333), 0.56) * S(10, 22, groundplan.away(sand > 0.4, 30)))
    lie('고사리 바닥', '풀숲 비탈', share('풀숲 비탈', 0.58 * N(18, 341) + 0.28 * N(7, 342) + 0.14 * N(3, 343), 0.74, 0.085))
    # the land round the mills lies in fields of every size, no two rows alike, crooked at the edges and green balks between them: reaped, ploughed, or left to the grass
    if '풍차 들판' in k:
        Y, X = np.nonzero(which == k['풍차 들판']); r = np.random.default_rng(355); mid = (X.mean(), Y.mean()); R = max(np.ptp(X), np.ptp(Y)) / 2 + 40; y, x = np.mgrid[0:h, 0:w].astype(np.float32); x += 9 * (N(38, 351) - 0.5) + 3 * (N(9, 354) - 0.5); y += 9 * (N(38, 352) - 0.5) + 3 * (N(9, 356) - 0.5); F = {'벤 밀밭': np.zeros((h, w), np.float32), '갈아 놓은 밭': np.zeros((h, w), np.float32)}; todo = [(-R, -R, R, R)]; L = []; n3 = N(3, 353)
        while todo:                          # cut across, again and again, never in the middle
            a, b, c, d = todo.pop(); W_, H_ = c - a, d - b
            if W_ < 78 and H_ < 56 and (max(W_, H_) < 44 or r.random() < 0.45): L.append((a, b, c, d)); continue
            q = r.uniform(0.33, 0.67)
            if W_ > 1.25 * H_: todo += [(a, b, a + q * W_, d), (a + q * W_, b, c, d)]
            else: todo += [(a, b, c, b + q * H_), (a, b + q * H_, c, d)]
        for a, b, c, d in L:
            if c - a < 15 or d - b < 13: continue
            v = r.random(); n = '벤 밀밭' if v < 0.58 else '갈아 놓은 밭' if v < 0.88 else None
            if not n: continue
            t = math.radians(-11 + r.uniform(-5, 5)); g_ = r.uniform(2.0, 5.5); cx, cy = (a + c) / 2, (b + d) / 2; t0 = math.radians(-11); U, V = mid[0] + cx * math.cos(t0) - cy * math.sin(t0), mid[1] + cx * math.sin(t0) + cy * math.cos(t0); q = (c - a + d - b) / 2 + 12; s = np.s_[max(0, int(V - q)):max(0, int(V + q)), max(0, int(U - q)):max(0, int(U + q))]
            if not F[n][s].size: continue
            u, v = (x[s] - U) * math.cos(t) + (y[s] - V) * math.sin(t), -(x[s] - U) * math.sin(t) + (y[s] - V) * math.cos(t); F[n][s] = np.maximum(F[n][s], S(-0.6, 1.6, np.minimum((c - a) / 2 - g_ - np.abs(u), (d - b) / 2 - g_ - np.abs(v)) + 1.6 * (n3[s] - 0.5)))
        for n, a in F.items(): lie(n, '풍차 들판', a * (1 - 0.35 * S(0.60, 0.72, N(13, 357))))
    out = {n: a for n, a in out.items() if a is not None and a.max() > 0.2}
    for n in [n for n in out if '밭' not in n or '풀' in n]: out[n + ' 둘'] = out[n] * S(0.47, 0.53, N(21, 361))      # the same picture again, shifted: here one, there the other, so that nowhere a whole one repeats
    return out


def hills(ART, add, on, at):
    """low hills of blown sand on the dry sand of the beach: three to five on a screen at uneven distances, the same one not again within fifty metres"""
    f = f'{ART}/모래 언덕 1'
    if not os.path.exists(f'{f}/자료.json'): return
    D = load(f'{f}/자료.json'); K = D['점_한미터']; r = np.random.default_rng(91); ys, xs = np.nonzero(on); done = []
    for i in r.permutation(len(ys))[:60000]:
        x, z = xs[i] + at[0] + r.random(), ys[i] + at[1] + r.random(); d = [math.hypot(x - a, (z - b) * 1.3) for a, b, _ in done]
        if d and min(d) < 11 + 9 * (math.sin(x * 0.11) * math.cos(z * 0.13) * 0.5 + 0.5): continue
        L = [j for j in range(len(D['물건'])) if all(e > 50 or j != q[2] for e, q in zip(d, done)) and (j < 6 or r.random() < 0.35)]
        if not L: continue
        j = int(r.choice(L)); o = D['물건'][j]; u, v = o['크기'][0] / K / 2 + 0.5, o['크기'][1] / K / strips.SP / 2 + 0.5; a, b = int(x - at[0]), int(z - at[1]); q = on[max(0, int(b - v)):int(b + v) + 1, max(0, int(a - u)):int(a + u) + 1]
        if q.size == 0 or q.mean() < 0.97: continue
        done.append((x, z, j)); add(f'hill_{j + 1}', f"{f}/조각/{o['그림']}", -o['밀기'][0], -o['밀기'][1], K, x, z, 2)
    print(f'모래 언덕 {len(done)}개')


def sea_strips(ART): return next((p for p in (f'{ART}/물가 띠 5/바다', f'{ART}/물가 띠 4/바다', f'{HERE}/../../_시험/map/모래 2/물가 띠/바다') if os.path.exists(p)), None) or f'{ART}/물가 띠 3/바다' if glob.glob(f'{ART}/해안 바닥 *') else f'{ART}/물가 띠 2/바다'      # sand runs into the sea by strips of its own


def camp(ART, no, G, at, w, h):
    """the camp of the bandits: its middle is set where, within forty metres of the place meant for it, the least is shut and no road runs through; its four ways are trodden ground, eight metres wide"""
    D = load(f'{ART}/산적 야영지 1/배치 자료.json'); best = None; road = np.full((h + 1, w + 1), 99, np.float32)
    for r in G['길']: road = np.minimum(road, groundplan.dist(h + 1, w + 1, at, r['점'], far=60) - r['폭'] / 2)
    y, x = np.mgrid[-46:47, -46:47]; disc = np.hypot(x, y) < 44
    for dz in range(-36, 37, 4):
        for dx in range(-36, 37, 4):
            if math.hypot(dx, dz) > 40: continue
            j, i = CAMP[1] + dz - at[1], CAMP[0] + dx - at[0]; q = np.s_[j - 46:j + 47, i - 46:i + 47]; c = (no[q] & disc).sum() + 3 * ((road[q] < 2) & disc).sum() + 2 * math.hypot(dx, dz)
            if best is None or c < best[0]: best = (c, CAMP[0] + dx, CAMP[1] + dz)
    c = best[1:]; G['빈터'] += [{'x': c[0] + a, 'z': c[1] + b, '반지름': 9} for a, b in D['빈터'][::3]] + [{'x': c[0], 'z': c[1] + 1, '반지름': 14}]; G['길'] += [{'점': [[c[0] + a, c[1] + b] for a, b in o['줄']], '폭': 8, '빈길': 1} for o in D['길']]; print(f'산적 야영지: 가운데 {c}, 막힌 땅과 길에 걸친 정도 {best[0]:.0f}')
    fire = next(o for o in load(f'{ART}/산적 야영지 1/자료.json')['물건'] if '불꽃' in o)['불꽃']; return dict(c=c, things=D['물건'], laid=D['바닥 장식'], fire=[fire['자리'][0]])


def window(K, ART, out, W, sh, RD, CL, CD, VI, rock, water, pool, reg, RN, roads, clear, taken, town, sea, spots, FAR=None):
    """a part of the island (--칸 i0,j0,i1,j1: blocks, both ends in) with all its pieces: strips, cliffs, woods, the six floors"""
    i0, j0, i1, j1 = map(int, sys.argv[sys.argv.index('--칸') + 1].split(',')); at = K['자리']; X0, Z0 = i0 * 256, j0 * 256; w, h = (i1 - i0 + 1) * 256, (j1 - j0 + 1) * 256; s = np.s_[Z0 - at[1]:Z0 - at[1] + h + 1, X0 - at[0]:X0 - at[0] + w + 1]; near = lambda px, pz, m=40: X0 - m < px < X0 + w + m and Z0 - m < pz < Z0 + h + m
    for f in list(K['밑그림']['지형 그림'].values()) + [K['구역 그림']]: Image.open(f'{out}/{f}').crop((s[1].start, s[0].start, s[1].stop, s[0].stop)).save(f'{out}/칸_{f}')
    G = K['밑그림']; G['지형 그림'] = {n: '칸_' + f for n, f in G['지형 그림'].items()}; K['구역 그림'] = '칸_' + K['구역 그림']; K['자리'] = [X0, Z0]; G['크기'] = [w, h]; K['서는 자리'] = K['서는 자리'][0]
    G['길'] = [r for r in G['길'] if any(near(*p) for p in r['점'])]; G['빈터'] = [c for c in clear if near(c['x'], c['z']) and not (VI and math.hypot(c['x'] - VI['c'][0], c['z'] - VI['c'][1]) < VI['R'])]; G['건널 곳'] = [b for b in G['건널 곳'] if any(near(*p) for p in b['점'])]; P = []; art = {}
    def add(name, src, ax, ay, KK, px, pz, lay):
        if not (X0 - 45 < px < X0 + w + 5 and Z0 - 45 < pz < Z0 + h + 45): return
        if name not in art: shutil.copy(src, f'{out}/{name}.webp'); art[name] = 1
        q = (px - ax / KK, pz - ay / KK / strips.SP)
        if X0 <= q[0] < X0 + w and Z0 <= q[1] < Z0 + h: P.append({'그림': f'{name}.webp', '이름': name, 'x': round(q[0], 3), 'z': round(q[1], 3), '점_한미터': KK, '겹': lay, **({'재질': m} if (m := next((v for k, v in UNDERFOOT if name.startswith(k)), None)) else {})})
    N = lambda m, k: groundplan.noise(h + 1, w + 1, m, k, 2, (X0, Z0)); ford = np.zeros((h + 1, w + 1), np.float32)
    over = [(q, math.radians(q['방향'])) for q in load(f'{DATA}/island.json').get('다리', []) if near(*q['가운데'], 70)]
    for q, t in over:                        # over a bridge one walks from end to end, eight metres wide, whatever the water shuts
        u = np.array([math.cos(t), -math.sin(t)]) * q['길이'] / 2; G['건널 곳'] = [b for b in G['건널 곳'] if math.dist(b['점'][len(b['점']) // 2], q['가운데']) > q['길이'] / 2 + 8] + [{'점': [[q['가운데'][0] + s_ * u[0], q['가운데'][1] + s_ * u[1]] for s_ in (-1, -0.5, 0, 0.5, 1)], '폭': 8, '여울': 0}]
    for b in G['건널 곳']:
        if b.get('여울'): ford = np.maximum(ford, groundplan.S(10, 4.5, groundplan.dist(h + 1, w + 1, (X0, Z0), b['점'], far=12) + 3 * (N(6, 77) - 0.5)))
    on = lambda px, pz: 0 <= px - X0 < w and 0 <= pz - Z0 < h and ford[int(pz - Z0), int(px - X0)] > 0.75
    def veil(n, f, a):                       # the water of the strips lets its bed through, as the water beside it does
        g = f'{out}/veil_{n}.webp'
        if n not in art: im = np.asarray(Image.open(f).convert('RGBA'), np.float32).copy(); m = np.asarray(Image.fromarray(((im[..., 2] > im[..., 0] * 1.12) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.3)), np.float32)[..., None] / 255; im[..., 3:] *= 1 - a * m; im[..., :3] *= 1 + (WET - 1) * m; Image.fromarray(im.clip(0, 255).round().astype(np.uint8)).save(g, quality=88, method=6, alpha_quality=92)
        return g
    Q = [strips.pieces(k, '물가 자료.json')[0] for k in (f'{ART}/물가 띠 2/호수', sea_strips(ART))]; Q = [{p['n']: p for p in q} for q in Q]; code = {'곧음': 's', '곧음2': 't', '곧음3': 'u', '물쪽': 'i', '뭍쪽': 'o'}; lush = np.zeros((h + 1, w + 1), np.float32)
    for k, n, px, pz in sh['pieces']:
        p = Q[k][n]; nm = f"{'lake' if k == 0 else 'coast'}_{n[:3]}{code[n[4:]]}"
        if on(px + p['d'][0] / 2, pz + p['d'][1] / 2) or not near(px, pz, 45): continue      # at a ford the bank lies open: shingle and stones, no edge
        add(nm, veil(nm, p['im'], 0.5 if k == 0 else 0.0 if '띠 5' in sea_strips(ART) else 0.3), *p['a'], p['K'], px, pz, 2); c, d = int(px - X0 + 3 * math.cos(math.radians(int(n[:3])))), int(pz - Z0 + 3 * math.sin(math.radians(int(n[:3])))); n[4:] == '곧음2' and lush.__setitem__(np.s_[max(0, d - 7):max(0, d + 8), max(0, c - 6):max(0, c + 7)], 1)      # here the grass comes down to the water
    names = {}; HP = load(PLAN) if VI else {}; C_ = VI['c'] if VI else (0, 0); HV, PATH, HBOX = [], [], []
    stones = [(C_[0] + a, C_[1] + b, 20 if n == '큰 광장' else 10) for n, q in HP.get('돌', {}).items() for a, b in q]; fade = homes.Fade(stones + homes.FADE)
    dry = groundplan.away((water | pool)[s], 14); shoal = dress.spread(dry < 1, 24)[::8, ::8]
    for n, px, pz, a, im, KK, _ in RD['pieces']:
        if fade.near(px, pz): fade.piece(add, out, im, a, px, pz, KK); continue      # wheels leave no ruts on stone, nor where the road goes into the water
        if any(math.hypot(px - q['가운데'][0], pz - q['가운데'][1]) < q['길이'] / 2 + 16 for q, _ in over): pass      # onto a bridge they run as they are
        elif shoal[int(np.clip(pz - Z0, 0, h)) // 8, int(np.clip(px - X0, 0, w)) // 8]: fade.wash(add, out, im, a, px, pz, KK, dry, (X0, Z0)); continue
        add(f"road_{names.setdefault(n, len(names)):02d}", im, *a, KK, px, pz, 2)
    if not near(*K['서는 자리'], -4): K['서는 자리'] = next(p for r in sorted(G['길'], key=lambda r: -r['폭']) for p in r['점'] if near(*p, -30) and not (water | rock)[int(p[1] - at[1]), int(p[0] - at[0])])      # a part without the first village: from its great road
    G['벼랑'] = []; K['그림 없이 막는 자리'] = []; no = dict(zip(CD, 'abcdefghijklmnop')) if CL else {}
    for o in (o for r in CL for o in r):
        if not near(o['x'] + 15, o['z']): continue
        d = CD[o['n']]; add(f"cliff_{no[o['n']]}", f"{ART}/벼랑 한 벌 3/띠/{d['그림']}", *d['시작점'], 40.84, o['x'], o['z'], 4); G['벼랑'].append({'점': o['base'], '윗줄': o['top'], '높이': o['h']}); K['그림 없이 막는 자리'] += [{'이름': '벼랑', '막는자리': q} for q in o['rocks']]
    # ---- woods, trees and rocks
    dress.fresh(W); PR = load(f'{W}/props.json')['props']; T = {**dress.things(f'{ART}/들 시험 장면 2', PR, out), }; KT = [dress.kit(f'{ART}/{f}', W, n, q, skip=('맨흙 바위 1', '맨흙 바위 2', '맨흙 바위 3', '맨흙 바위 4') if n == 'elder' else ()) for n, f, q in dress.KITS]
    for q in KT:
        for k, v in q.items(): T.setdefault(k, []).extend(v)
    shut = rock[s].copy(); wet = (water | pool)[s]; keep = town[s].copy(); y, x = np.mgrid[0:h + 1, 0:w + 1]; keep |= taken[s]; keep |= FAR[s] if FAR is not None else False; CA = camp(ART, shut | wet, G, (X0, Z0), w, h) if near(*CAMP, -110) else None
    if CA: rough = np.hypot(x + X0 - CA['c'][0], (y + Z0 - CA['c'][1]) * 1.05) < 37; keep |= rough; shut &= ~rough
    for o in CA['things'] if CA else (): keep |= np.hypot(x + X0 - CA['c'][0] - o['x'], y + Z0 - CA['c'][1] - o['z']) < 5
    for r in G['길']: keep |= groundplan.dist(h + 1, w + 1, (X0, Z0), r['점'], far=r['폭'] / 2 + 5) < r['폭'] / 2 + 2.5
    for c in G['빈터']: keep |= np.hypot(x + X0 - c['x'], y + Z0 - c['z']) < c['반지름']
    face = groundblock.Cells(w, h, (X0, Z0))
    for o in G['벼랑']: face.cliff(o)
    for q in K['그림 없이 막는 자리']: face.poly(q['막는자리'])
    f = np.pad(face.shut.reshape(h, 2, w, 2).any((1, 3)), ((0, 1), (0, 1)), mode='edge'); keep |= dress.spread(f, 4); shut &= ~f; wild = np.array([{'산적 숲': 2.0, '거미 숲': 2.4, '검은 숲 선반': 2.2, '바람막이 해안': 0.8}.get(n, 1.0) for n in RN])
    q = Image.new('L', (w + 1, h + 1)); d = ImageDraw.Draw(q); dot = lambda px, pz, r: d.ellipse([px - X0 - r, pz - Z0 - r, px - X0 + r, pz - Z0 + r], fill=1)      # before these no tree may stand: great roads, bosses, traders
    for r in G['길']: r['폭'] >= 7 and d.line([(a - X0, b - Z0) for a, b in r['점']], fill=1, width=int(r['폭']))
    for b in spots: dot(*b['자리'], b['반지름'])
    for _, a, b in VI['npcs'] if VI else []: dot(a, b, 3)
    if VI:                                   # the wall of the village stands free: nothing within five metres of it, and no tree before it
        for o in load(max(glob.glob(f'{ART}/하르벤 담과 문 *')) + '/담 자료.json')['하르벤 담']: px, pz = C_[0] + o['x'], C_[1] + o['z']; dot(px, pz, 2); keep |= np.hypot(x + X0 - px, y + Z0 - pz) < 7
    walls = groundplan.away(wet, 3) < 1.2 if wet.any() else wet; walls |= f; hold = Image.new('L', (w + 1, h + 1)); hd = ImageDraw.Draw(hold)
    if VI: [hd.ellipse([a - X0 - 2, b - Z0 - 2, a - X0 + 2, b - Z0 + 2], fill=1) for a, b in [(C_[0] + o['x'], C_[1] + o['z']) for o in load(max(glob.glob(f'{ART}/하르벤 담과 문 *')) + '/담 자료.json')['하르벤 담']]]; walls |= np.asarray(hold) > 0
    way = np.full((h + 1, w + 1), 99, np.float32); coast = np.pad(dress.spread(np.repeat(np.repeat(sea, 4, 0), 4, 1), 90), ((0, 1), (0, 1)), mode='edge')[s]
    for r in G['길']: way = np.minimum(way, groundplan.dist(h + 1, w + 1, (X0, Z0), r['점'], far=r['폭'] / 2 + 14) - r['폭'] / 2)
    for b, t in over: u = np.array([math.cos(t), -math.sin(t)]) * b['길이'] / 2; way = np.minimum(way, groundplan.dist(h + 1, w + 1, (X0, Z0), [np.array(b['가운데']) - u, np.array(b['가운데']) + u], far=18) - 4); keep |= way < 3
    # ---- the sights of the hunting grounds: what they are made of has its place before the wood grows round it
    import sites
    SAND = bool(glob.glob(f'{ART}/해안 바닥 *')); HG = homes.groups(ART) if VI else {}; brine = wet & np.pad(dress.spread(np.repeat(np.repeat(sea, 4, 0), 4, 1), 12), ((0, 1), (0, 1)), mode='edge')[s]; brine = groundplan.away(brine, 190) if brine.any() else np.full(wet.shape, 99, np.float32)
    which = beach(np.asarray(Image.open(f"{out}/{K['구역 그림']}")), brine, K['구역'], (X0, Z0), N); Image.fromarray(which).save(f"{out}/{K['구역 그림']}"); LIKE = load(sites.FILE)['결']; OF = [LIKE.get(q.get('n'), {}) if isinstance(LIKE.get(q.get('n')), dict) else {} for q in [{}] + K['구역']]; OF += [{}] * (int(which.max()) + 1 - len(OF)); trait = lambda k: soft(np.array([float(o.get(k, 0)) for o in OF], np.float32)[which], 9)      # what each hunting ground is like; where two meet it passes over by degrees
    DEEP = soft((which == next((i + 1 for i, q in enumerate(K['구역']) if q.get('n') == '해안 모래밭'), 255)).astype(np.float32), 14)      # sand: a narrow shore everywhere, and the whole of the ground on the beach, running out into the green in tongues, with a little grass on it here and there
    sand = np.maximum(groundplan.S(5, -5, brine - (8 + 7 * N(37, 161)) + 10 * (N(10, 162) - 0.5) + 4 * (N(3, 163) - 0.5)), groundplan.S(0.28, 0.64, DEEP + 0.6 * (N(31, 165) - 0.5) + 0.65 * (N(12, 170) - 0.5) + 0.6 * (N(5, 167) - 0.5) + 0.4 * (N(2, 168) - 0.5)) * groundplan.S(0.05, 0.16, DEEP) * (1 - groundplan.S(0.63, 0.75, 0.62 * N(21, 166) + 0.25 * N(5, 169) + 0.13 * N(2, 173)) * groundplan.S(38, 60, brine))) * ~wet * ~town[s] if SAND else np.zeros(wet.shape, np.float32); no = shut | wet | f | town[s] | (FAR[s] if FAR is not None else False)
    SI = sites.plan(T, HG, no, way, brine, (X0, Z0), near, homes.FIELD, SAND, which, K['구역']) if VI else dict(kit=[], town=[], bare=[], open=[], paths=[], fields=[])
    if SAND: hills(ART, add, (sand > 0.93) & (brine > 14) & (brine < 185) & ~shut & ~wet, (X0, Z0))
    for a, b, r in SI['open']: q_ = np.s_[max(0, int(b - Z0 - r)):max(0, int(b - Z0 + r) + 2), max(0, int(a - X0 - r)):max(0, int(a - X0 + r) + 2)]; keep[q_] |= np.hypot(x[q_] + X0 - a, y[q_] + Z0 - b) < r
    if VI: HP['밭'] = HP['밭'] + [[n, round(a - C_[0], 2), round(b - C_[1], 2), *k] for n, a, b, *k in SI['fields']]
    L, thick = dress.woods(T, 5, w + 1, h + 1, (X0, Z0), shut, walls & ~f, keep | (sand > 0.75) & (brine < 45) & (N(19, 168) < 0.62), wild[np.clip(reg[s][::8, ::8], 0, len(RN) - 1)], np.asarray(q) > 0, walls=walls, grove=np.isin(reg[s][::8, ::8], [i for i, n in enumerate(RN) if n in ('산적 숲', '거미 숲', '검은 숲 선반')]), field=(which[::8, ::8], OF), olds=[p for p in [b['자리'] for b in spots] + OLD_TREES if near(*p, 0)], coast=coast[::8, ::8], ends=[p for p in RD['free'] if near(*p, 0)], forks=[p for p in RD['part'] if near(*p, 0)], road=way)
    if CA:                                   # the camp of the bandits stands as it was planned, never turned
        by = {t['name']: t for q in T.values() for t in q if 'name' in t}; like = {}; [like.setdefault(t['like'], t) for t in by.values()]
        for o in CA['things']:
            for e, dz in ((o['이름'] + ' 0', -0.3), (o['이름'] + ' 1', 0.3)) if o['이름'] == '모닥불' else ((o['이름'], 0),): t = by.get(e) or like[e]; L.append((t['n'], t, round(CA['c'][0] + o['x'], 2), round(CA['c'][1] + o['z'] + dz, 2)))
    r_ = np.random.default_rng(17); same = dress.Same(); nf = 0
    for r in CL:                             # at half of a cliff's ends a great rock that fell there, leaning on it: another one, or another side of it, every time
        for o, i, d in ((r[0], 0, -1), (r[-1], -1, 1)):
            px, pz = o['base'][i]; c = (int(pz + 2 - Z0), int(px + d - X0))
            if r_.random() < 0.5 and near(px, pz, -8) and not wet[c] and way[c] > 5: t = max(T['face'], key=lambda t: (min(200, same.near(t['of'], px, pz)), r_.random())); same.add(t['of'], px, pz); nf += 1; L.append((t['n'], t, round(px + d * 0.6, 2), round(pz + 0.4, 2)))
    print(f'벼랑 끝의 바위 {nf}개')
    if VI:                                   # the great trees of the village; none hides a trader or a road. Its houses and yards are set out first: they say where more trees and bushes stand
        c = VI['c']; wl, gates, dark, FD = homes.fort(max(glob.glob(f'{ART}/하르벤 담과 문 *')), c); HO, lost, doors, PATH, HBOX = homes.arrange(HP, load(f'{ART}/하르벤 배치 1/하르벤 배치.json'), HG, [r for r in VI['roads']], c, [(o[4] - c[0], o[5] - c[1]) for o in wl], [('석상', 0, 0)] + [('망루', a, b + 3.0) for a, b in FD['망루']['자리']])
        for i, p in enumerate(VI['trees'] + [[c[0] + a, c[1] + b] for a, b in HP['나무 더'][::3] + HP['나무 더'][1::3]]):
            if X0 < p[0] < X0 + w and Z0 < p[1] < Z0 + h: t = max((t for t in T['big'] if not t['rare']), key=lambda t: (min([99] + [max(abs(p[0] - a), abs(p[1] - b) * 0.86) for _, q, a, b in L if q['of'] == t['of']]) > 48, (i * 7 + int(t['of'][-2:])) % 11)); L.append((t['n'], t, *p))
        near_by = dress.Same(); put_ = lambda K_, q: (lambda t: (near_by.add(t['of'], *q), L.append((t['n'], t, round(q[0], 2), round(q[1], 2)))))(max(T[K_], key=lambda t: (min(200, near_by.near(t['of'], *q)), r_.random())))
        for a, b in HP['나무 더'][2::3]: put_('small', (c[0] + a, c[1] + b))
        HO = homes.bushes(HP, HG, HO, wl, gates, L, T['bush'] + T.get('brush', []) + T.get('dry', []), doors, VI, PATH, c, near_by, r_)
        for a, b in HP['묘지']['마른나무']: put_('dead', (c[0] + a, c[1] + b))
    grove = np.isin(reg[s][::8, ::8], [i for i, n in enumerate(RN) if n in ('산적 숲', '거미 숲', '검은 숲 선반')]); lush_ = np.isin(reg[s][::8, ::8], [i for i, n in enumerate(RN) if n in ('산적 숲', '거미 숲')]); bank = groundplan.away(np.pad(np.repeat(np.repeat(sea, 4, 0), 4, 1), ((0, 1), (0, 1)), mode='edge')[s], 24) < 22
    RE = dress.reeds(T['reed'], 21, w + 1, h + 1, (X0, Z0), wet, bank | (ford > 0.05) | (way < 4) | town[s] | f, np.where(lush_, 1.0, 0.45)); L += RE; print(f'갈대 {len(RE)}무리')
    if VI:
        L += SI['kit']; L += sites.tide(T, brine, no | keep, (X0, Z0), SI['kit']) + sites.dunes(T, sand, no | keep | (way < 1), (X0, Z0)) if SAND else []; HO += [(n, a - C_[0], b - C_[1]) for n, a, b in SI['town']]; PATH = PATH + [[(a - C_[0], b - C_[1]) for a, b in q] for q in SI['paths']]
        BU = sites.brush(T, L, no, way, wet, (X0, Z0), town[s] | f, fences=[(a, b) for n, a, b in SI['town'] if '울타리' in n or '돌담' in n], many=trait('낮은 덤불')); L += BU; print(f'낮은 덤불 {len(BU)}개')
        gate_ = [max(P_, key=lambda p: math.hypot(*p)) for P_ in HP['큰길'].values()]; at_gate = np.zeros((h + 1, w + 1), np.float32)
        for a, b in gate_: at_gate = np.maximum(at_gate, groundplan.S(135, 105, np.hypot(x + X0 - C_[0] - a, y + Z0 - C_[1] - b)).astype(np.float32))
        LA = sites.lamps(T, G['길'], no, way, wet, (X0, Z0), town[s] | f, [(c[0] + a, c[1] + b) for a, b in HP['화톳불'] + gate_ * 2], np.maximum(at_gate, trait('등불'))); L += LA; print(f"길가 등불 기둥 {len(LA)}개, 켜진 것 {sum(n.endswith('l') for n, *_ in LA)}개")
        N2 = lambda m, k: groundplan.noise(h + 1, w + 1, m, k, 2, (X0, Z0)); dry_ = groundplan.S(0.42, 0.58, 0.72 * N2(110, G.get('씨', 1) * 100 + 1) + 0.28 * N2(55, G.get('씨', 1) * 100 + 2) + trait('마름'))
        HY = sites.straw(T, L, no, way, wet, (X0, Z0), town[s] | f | (sand > 0.35), dry_, trait('들풀'), trait('떼'), N2(52, 171), fences=[(a, b) for n, a, b in SI['town'] if '울타리' in n or '돌담' in n], plants=dict(heath=trait('히스'), flower=trait('들꽃'), fern=trait('고사리'))); L += HY; print(f'마른 들풀 {len(HY)}개'); HT = HO + [tuple(o) for o in HP['물건']]
        stand = homes.standing(h + 1, w + 1, (X0, Z0), c, HT, HG, VI['roads'], PATH, [d[-2:] for d in doors], [(q[1] - c[0], q[2] - c[1]) for q in VI['npcs']], HP, HP['밭'])
        HY = sites.straw(T, L, shut | wet | f, np.full(way.shape, 9, np.float32), wet, (X0, Z0), ~town[s] | stand, dry_, np.full(way.shape, 0.42, np.float32), np.zeros(way.shape, np.float32), N2(33, 172), seed=97, fences=[(c[0] + a, c[1] + b) for n, a, b in HT if '울타리' in n or '돌담' in n or '장작' in n]); L += HY; print(f'마을 안의 들풀 {len(HY)}개')
    print(f'쓰지 않는 나무와 바위 그림 {dress.bare(W, {n for n, *_ in L})}가지를 뺌'); LT = dress.litter(ART, W); BR, BB = dress.bridges(ART, W, near); print(f'다리 {len(BB)}개, 난간과 기둥 {len(BR)}조각')
    if VI:                                   # the village: its wall and gates, its houses and their yards
        few = []; turn = itertools.cycle(('통 셋_가', '상자 무리_나', '물통과 두레박_가', '통 하나_나', '상자 무리_가', '통 셋_나', None))      # a chopping block with its wood beside every second house: two on a screen, the others become barrels, crates and tubs or go
        def wood(n, a, b):
            if not n.startswith('장작터'): return n
            e = homes.box(HG[n]); q = ((e[0] + e[2]) / 2 + a, (e[1] + e[3]) / 2 + b) if '|' in n and e else (a, b)
            if sum(abs(q[0] - u) < 30 and abs(q[1] - v) < 34 for u, v in few) < 2 and all(math.hypot(q[0] - u, q[1] - v) > 14 for u, v in few): few.append(q); return n
            return None if '|' in n else next(turn)
        SWAP = [(wood(n, a, b), a, b) for n, a, b in HO]; print(f"장작터 {sum(n.startswith('장작터') for n, *_ in HO)} -> {len(few)}"); HO = [q for q in SWAP if q[0]]
        HO += [(n, a, b) for n, a, b in HP['물건']] + [(homes.FIRE, a, b) for a, b in HP['화톳불']]; HV, np_ = homes.pack(HG, W, HO, wl, gates, c, [(CA['c'][0] + 0.6 + a, CA['c'][1] - 15.4 + b, u, 1.2) for a, b, u in CA['fire']] if CA else ())
        for i, (a, px, pz) in enumerate(dark): Image.fromarray(np.dstack([np.zeros((*a.shape, 3), np.uint8), a])).save(f'{out}/wallsh.webp', quality=80, alpha_quality=80); add(f'wall_shade_{i:02d}', f'{out}/wallsh.webp', 0, 0, 20.42, px, pz, 2)
        homes.paving(add, ART, out, HP, c, VI['roads'], PATH, doors)
        save(f'{out}/마을 자리.json', {k: [q for q in HP[k] if k != '밭' or math.hypot(*q[1:3]) < 170] for k in ('허수아비', '대련장', '밭', '나무 더')})      # for the village's own data
        for r in G['길']:
            if all(math.hypot(a - c[0], b - c[1]) < VI['R'] + 14 for a, b in r['점']): r['번짐'] = 3.5
        print(f'마을: 집과 마당 물건 {len(HO)}개, 담 {len(wl)}토막, 문 조각 {len(gates)}개, 그림 {np_}쪽, 자리를 못 찾은 집 {lost}')
    # ---- how the water is seen: its bed shows through for the first metres, at a ford all the way over
    g = lambda a, n: groundplan_blur(a, n); lake_ = water[s]; mere = pool[s]; di = groundplan.away(~lake_, 8); dp = groundplan.away(~mere, 6); see = np.where(lake_, 0.08 + 0.92 * groundplan.S(0.2, 5.2, di), 0) * (1 - ford) + ford * np.where(lake_, 0.10 + 0.44 * groundplan.S(0.2, 4, di) + 0.14 * (N(5, 78) - 0.5), 0); see = np.maximum(see, np.where(mere, 0.10 + 0.46 * groundplan.S(0.2, 4.5, dp), 0))
    Image.fromarray((g(see.astype(np.float32), 2).clip(0, 1) * 255).astype(np.uint8)).save(f'{out}/칸_보이는 물.png'); G['지형 그림']['보이는 물'] = '칸_보이는 물.png'; Image.fromarray(((0.5 + trait('마름')) * 255).round().clip(0, 255).astype(np.uint8)).save(f'{out}/칸_들 결.png'); G['지형 그림']['들 결'] = '칸_들 결.png'
    WJ = load(f'{W}/world.json'); T_ = WJ.get('water')      # and it moves: how strong the ripples are, a point a metre (WATER.md)
    if T_:
        rip = g((np.where(lake_, 0.35 + 0.65 * groundplan.S(0.5, 5, di), 0) * (1 - 0.35 * ford) + np.where(mere, 0.30, 0)).astype(np.float32), 1)
        for k in list(T_['blk']): T_['blk'][k] = [e for e in T_['blk'][k] if not e[5].endswith('_isle.webp')]; T_['blk'][k] or T_['blk'].pop(k)
        for bj in range(j0, j1 + 1):
            for bi in range(i0, i1 + 1):
                q = rip[(bj - j0) * 256:(bj - j0) * 256 + 256, (bi - i0) * 256:(bi - i0) * 256 + 256]; jj, ii = np.nonzero(q > 0.02)
                if len(jj) < 60: continue
                a, b, c_, d_ = int(ii.min()), int(ii.max()) + 1, int(jj.min()), int(jj.max()) + 1; f_ = f'wt_{bi}_{bj}_isle.webp'; z = Image.new('RGBA', (b - a, d_ - c_), (255, 255, 255, 0)); z.putalpha(Image.fromarray(((q[c_:d_, a:b] * 255).astype(int) // 6 * 6).clip(0, 255).astype(np.uint8))); z.save(f'{W}/{f_}', 'WEBP', lossless=True, method=6); T_['blk'].setdefault(f'{bi}_{bj}', []).append(['lake', bi * 256 + a, bj * 256 + c_, b - a, d_ - c_, f_])
        save(f'{W}/world.json', WJ)
    dw = groundplan.away(wet, 16); mud = groundplan.S(4.8, 1.8, dw + 2.6 * (N(7, 63) - 0.5)); yard = np.zeros_like(wet)
    for c_ in G['빈터']: yard |= np.hypot(x + X0 - c_['x'], y + Z0 - c_['z']) < c_['반지름'] * (0.85 if town[int(np.clip(c_['z'] - at[1], 0, town.shape[0] - 1)), int(np.clip(c_['x'] - at[0], 0, town.shape[1] - 1))] else 0.4)
    for r in PATH: yard |= groundplan.dist(h + 1, w + 1, (X0, Z0), [(C_[0] + a, C_[1] + b) for a, b in r], far=3) < 1.2
    for a, b, r in stones: yard |= np.hypot(x + X0 - a, y + Z0 - b) < r + 1
    tight = f'{DATA}/tight.json'      # where the check of the map (tools/mapcheck) found a gap too narrow: the least of the wild things beside it goes
    if os.path.exists(tight):   # the things of the wild and those of the village's bundles together
        PW = load(f'{W}/props.json')['props']; mix = L + [(n, PW[n], px, pz) for n, px, pz in HV if n in PW and PW[n].get('foot')]; k_ = len(L); set_ = {(n, px, pz) for n, _, px, pz in SI['kit'] + (LA if VI else [])} | {(q[0], q[2], q[3]) for q in mix[k_:]}
        rest_ = [q for q in HV if not (q[0] in PW and PW[q[0]].get('foot'))]; tag = {id(q[1]) for q in L}; sites.snug(mix, load(tight), set_); L[:] = [q for q in mix if id(q[1]) in tag]; HV = [(q[0], q[2], q[3]) for q in mix if id(q[1]) not in tag] + rest_
    THIN = trait('솎음')              # a ground too close-grown even so ("솎음"): that share of what stands loose on its open land goes, chosen by where it stands, so nothing else moves
    if THIN.max() > 0:
        n0 = len(L); fixed_ = {(n, px, pz) for n, _, px, pz in SI['kit'] + (LA if VI else [])}; out_ = lambda q: (lambda i, j: 0 <= j < h and 0 <= i < w and not shut[j, i] and (math.sin(q[2] * 12.9898 + q[3] * 78.233) * 43758.5453) % 1 < THIN[j, i])(int(q[2] - X0), int(q[3] - Z0))
        L[:] = [q for q in L if not q[1].get('foot') or (q[0], q[2], q[3]) in fixed_ or not out_(q)]; print(f'솎아 낸 것 {n0 - len(L)}개')
    LY = dress.scatter(LT, [t['n'] for t in T.get('weed', [])], L, 9, w + 1, h + 1, (X0, Z0), np.where(ford > 0.6, 9, way), shut, wet, np.where(ford > 0.5, 2, np.where(lake_, di, dp)), yard | f, thick, np.maximum(mud, ford), town[s], ford, trait('풀')); on_ = lambda q: (lambda i, j: float(sand[j, i]) if 0 <= j <= h and 0 <= i <= w else 0)(int(q[1] - X0), int(q[2] - Z0)); LY = [q for q in LY if on_(q) < 0.35 or (math.sin(q[1] * 12.9898 + q[2] * 78.233) * 43758.5453) % 1 < (0.4 if 'stones' in q[0] else 0.04)]; wd = {t['n']: t for t in T.get('weed', [])}; L += [(n, wd[n], px, pz) for n, px, pz in LY if n in wd]; HV = HV + [q for q in LY if q[0] not in wd]; FL = dress.floors(LT, L, 23, w + 1, h + 1, (X0, Z0), way, shut, wet, keep | f, grove); HV += FL; print(f'흩은 것 {len(LY)}개, 숲 바닥 장식 {len(FL)}개')
    HV += BR; HV += sites.wrack(LT, brine, no, (X0, Z0)) if SAND else []
    if CA: HV += [(LT['laid'][o['이름']], round(CA['c'][0] + o['x'], 2), round(CA['c'][1] + o['z'], 2)) for o in CA['laid']]
    K['놓는 것'] = [[n, px, pz] for n, px, pz in sorted([(n, px, pz) for n, _, px, pz in L] + HV, key=lambda q: q[2])]; Image.fromarray((np.where(shut, thick, thick * 0.35) * 255).astype(np.uint8)).save(f'{out}/칸_숲 그늘.png'); G['숲 그늘'] = '칸_숲 그늘.png'
    for _, t, px, pz in L:
        if 'sh' in t: add(t['n'].replace('fd_test', 'shd'), f"{out}/{t['sh']}.webp", 0, 0, t['K'], px + t['d'][0], pz + t['d'][1], 2)
    for m_, b in enumerate(BB):              # a bridge's planks with the shade under them, one picture cut in a few: over the banks and over the shadows that fall there
        q = [(p, k) for k in ('그늘', '널판') for p in b[k]]; u0, v0 = min(p['밀기'][0] for p, _ in q), min(p['밀기'][1] for p, _ in q); C = Image.new('RGBA', (max(p['밀기'][0] + p['크기'][0] for p, _ in q) - u0, max(p['밀기'][1] + p['크기'][1] for p, _ in q) - v0))
        for p, k in q: C.alpha_composite(Image.open(f"{ART}/하르벤 다리 셋 2/{'그늘' if k == '그늘' else '조각'}/{p['그림']}").convert('RGBA').resize(p['크기']), (p['밀기'][0] - u0, p['밀기'][1] - v0))
        for i in range(0, C.width, 1000):
            t = C.crop((i, 0, min(C.width, i + 1000), C.height)); e = t.getchannel('A').getbbox(); t.crop(e).save(f'{out}/deck.webp', quality=88, method=6, alpha_quality=92); add(f'bridge_deck_{m_}{i // 1000}', f'{out}/deck.webp', -(u0 + i + e[0]), -(v0 + e[1]), 40.84, *b['가운데'], 4)
    K['조각'] = P
    # ---- where the other floors lie: leaves under trees, wet earth by still water and in the marsh, pebbles by the sea
    salt = np.pad(dress.spread(np.repeat(np.repeat(sea, 4, 0), 4, 1), 40), ((0, 1), (0, 1)), mode='edge')[s]; leaf = 1.25 * thick + 1.5 * (N(6, 61) - 0.5); gr = np.repeat(np.repeat(grove, 8, 0), 8, 1)[:h + 1, :w + 1]; gr = groundplan_blur(np.pad(gr, ((0, h + 1 - gr.shape[0]), (0, w + 1 - gr.shape[1])), mode='edge').astype(np.float32), 6); leaf += gr * (1.35 - 2.2 * groundplan.S(0.56, 0.70, N(11, 66))); mud = np.maximum(mud, gr * 0.6 * groundplan.S(0.58, 0.72, 0.6 * N(9, 67) + 0.4 * N(3, 68)))      # a wood's floor is leaves, with patches of wet earth and of grass
    leaf += trait('낙엽') * 1.5 * groundplan.S(0.5, 0.66, N(14, 69)); BARE_ = trait('맨흙') * ~town[s]      # what lies under a thicket
    road = np.zeros((h + 1, w + 1), bool)
    for r in G['길']: road |= groundplan.dist(h + 1, w + 1, (X0, Z0), r['점'], far=r['폭'] / 2 + 5) < r['폭'] / 2 + 1
    for n, a in (('낙엽', groundplan.S(0.2, 1.5, leaf) * 0.8 * ~keep), ('젖은 흙', mud * ~salt * (1 - groundplan_blur(lush, 5)) * (1 - ford)), ('마른 모래', sand), ('젖은 모래', groundplan.S(10.5, 3.2, brine + 5 * (N(9, 164) - 0.5) + 3 * (N(3, 172) - 0.5)) * (sand > 0)), ('바닷가 자갈', np.maximum((0 if SAND else 1) * groundplan.S(9, 3, dw + 8 * (N(8, 64) - 0.5)) * salt * (1 - groundplan_blur(lush, 5)), ford * groundplan.S(8, 3, dw + 4 * (N(5, 65) - 0.5))))): a = g(np.where(road & ~wet & (ford < 0.3), 0, a).astype(np.float32), 2); Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{out}/덧_{n}.png')
    GR = f'{ART}/사냥터 바닥 1'; CARP = carpets(which, K['구역'], N, (1 - sand.clip(0, 1)) * ~wet * ~town[s] * ~road * (1 - groundplan.S(0.10, 0.55, soft(road.astype(np.float32), 5) + 0.6 * (N(6, 381) - 0.5) + 0.4 * (N(2, 382) - 0.5))) * (1 - groundplan.S(0.04, 0.5, soft(town[s].astype(np.float32), 10) + 0.7 * (N(13, 383) - 0.5) + 0.4 * (N(4, 384) - 0.5))), {n for n in ('히스 바닥', '꽃 핀 풀밭', '금빛 긴 풀', '벤 밀밭', '갈아 놓은 밭', '고사리 바닥') if os.path.exists(f'{GR}/{n}.webp')}, sand, SI.get('floor', ()), (X0, Z0)); [Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{out}/덧_{n}.png') for n, a in CARP.items()]; print('사냥터 바닥', {n: round(float(a.sum()) / 1e4, 1) for n, a in CARP.items()}, 'ha')
    six = f'{ART}/바닥 여섯 벌 1'; im = np.asarray(Image.open(f'{ART}/움직이는 물/되풀이 물 (물결 없음).png').convert('RGB'), np.float32); m_ = im.mean((0, 1)); Image.fromarray(((m_ + (im - m_) * 0.4) * WET).clip(0, 255).round().astype(np.uint8)).save(f'{out}/still.png'); K['바닥'] = {n: {'그림': f, '파일': e, '재질': m} for n, f, e, m in (('닳은 땅', '닳은 땅.webp', 'bare', 'dirt'), ('성긴 풀', '성긴 풀.webp', 'thin', 'dry'), ('풀', '풀.webp', 'green', 'grass'), ('낙엽', '낙엽.webp', 'leaves', 'leaves'), ('젖은 흙', '젖은 흙.webp', 'mud', 'mud'), ('바닷가 자갈', '바닷가 자갈.webp', 'shingle', 'gravel'))}
    for f in K['바닥'].values(): grade.grade(Image.open(f"{six}/{f['그림']}"), f['파일']).save(f"{out}/{f['그림']}", quality=92, method=6)
    for n, e in (('마른 모래', 'sand'), ('젖은 모래', 'wetsand')) if SAND else (): shutil.copy(f'{beach_kit(ART)}/{n}.webp', out); K['바닥'][n] = {'그림': f'{n}.webp', '파일': e, '재질': 'sand'}
    for n, e, m in (('히스 바닥', 'heather', 'grass'), ('꽃 핀 풀밭', 'bloom', 'grass'), ('금빛 긴 풀', 'gold', 'dry'), ('벤 밀밭', 'stubble', 'dry'), ('갈아 놓은 밭', 'furrow', 'dirt'), ('고사리 바닥', 'fern', 'leaves')):
        if n in CARP: grade.grade(Image.open(max(glob.glob(f'{ART}/사냥터 바닥 */{n}.webp'))), e).save(f'{out}/{n}.webp', quality=92, method=6); K['바닥'][n] = {'그림': f'{n}.webp', '파일': e, '재질': m}
        if n + ' 둘' in CARP: K['바닥'][n + ' 둘'] = {**K['바닥'][n], '밀기': [9.7, 6.4]}
    if VI:                                   # trodden earth in the village: round every house, from every door to the road, under the stones, on the training ground
        a = np.maximum(homes.trodden(HP, C_, stones, VI['roads'], PATH, HBOX, w + 1, h + 1, (X0, Z0), N), sites.bare_ground(SI, w + 1, h + 1, (X0, Z0), N)); a = np.maximum(a, 0.85 * groundplan.S(0.60, 0.74, 0.55 * N(23, 151) + 0.3 * N(8, 152) + 0.15 * N(3, 153) + 0.16 * (BARE_ - 0.35)) * np.clip(2.2 * BARE_, 0, 1) * ~wet); Image.fromarray((a * 255).astype(np.uint8)).save(f'{out}/덧_밟은 흙.png'); K['바닥']['밟은 흙'] = {**K['바닥']['닳은 땅'], '밀기': [7.3, 13.1]}; more_ = {'밟은 흙': '덧_밟은 흙.png'}
    else: more_ = {}
    K['바닥']['물'] = {'그림': 'still.png', '파일': 'still', '비침': 1, '재질': 'water'}; K['바닥']['풀 둘'] = {**K['바닥']['풀'], '밀기': [11.3, 7.9]}; K['무늬 둘'] = '풀 둘'; G.update({'들 상한': 1.5, '풀 몫': 0.72, '빛깔': 1.7, '잔 얼룩': 0.42, '큰 얼룩': {'세기': 0.9, '크기': [34, 17]}}); far_ = groundplan.S(105, 150, np.hypot(np.arange(w + 1)[None, :] + X0 - C_[0], np.arange(h + 1)[:, None] + Z0 - C_[1])) if VI else 1.0; Image.fromarray((np.broadcast_to((0.35 + 0.65 * far_) * (1 - 0.8 * np.clip(sand, 0, 1)) * (1 - g(wet.astype(np.float32), 3).clip(0, 1)), (h + 1, w + 1)) * 255).astype(np.uint8)).save(f'{out}/칸_얼룩 자리.png'); G['지형 그림']['얼룩 자리'] = '칸_얼룩 자리.png'; K['차례'] = ['닳은 땅', '성긴 풀', '풀']; K['덧바닥'] = {**{n: f'덧_{n}.png' for n in CARP}, **more_, **{n: f'덧_{n}.png' for n in ('낙엽', '젖은 흙', *(('마른 모래', '젖은 모래') if SAND else ()), '바닷가 자갈')}}; K['물 바닥'] = '물'; sys.argv += ['--바닥', out]
    print(f"칸 {i0},{j0}~{i1},{j1}: 조각 {len(P)}곳({len(art)}가지), 나무와 바위 {len(L)}개, 벼랑 {len(G['벼랑'])}토막")


def soft(a, r):
    """a wide blur at the cost of a narrow one: three running means of 2 r + 1 points one after another, all but a bell"""
    for _ in range(3):
        for ax in (0, 1): p = [(0, 0), (0, 0)]; p[ax] = (r + 1, r); c = np.cumsum(np.pad(a, p, mode='edge'), ax, dtype=np.float64); n = c.shape[ax]; a = ((np.take(c, range(2 * r + 1, n), ax) - np.take(c, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)).astype(np.float32)
    return a


def groundplan_blur(a, n=1):
    for _ in range(n):
        for ax in (0, 1): a = (np.roll(a, 1, ax) + 2 * a + np.roll(a, -1, ax)) / 4
    return a


if __name__ == '__main__': main()
