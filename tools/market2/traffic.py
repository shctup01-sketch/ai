# 시장 바닥의 "다닌 자국"을 진짜 길 찾기로 만든다: 손님·짐꾼·수레가 정문, 자판대 자리, 가장자리 가게, 분수 사이를 오가게 하고
# 지나간 만큼 바닥이 닳는다. 많이 다닌 길일수록 다음 사람도 그리로 가므로(발길이 모임) 진짜 시장처럼 지름길이 생긴다.
#   python3 traffic.py <out.npz>      (rpg/world 의 지금 시장 칸·자리만 읽는다. 아무것도 바꾸지 않는다)
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import sparse, ndimage
from scipy.sparse.csgraph import dijkstra
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..', '..', 'rpg', 'world', '')
OUT = sys.argv[1]; rng = np.random.default_rng(48)
W = json.load(open(D + 'world.json')); M = W['mkt']; LOTS = np.array(M['lots']) - [M['x0'], M['z0']]
# 막힌 칸 (0.5 m), 두 칸씩 묶어 1 m
R = np.zeros((1024, 1024), np.uint8)
for j in range(2):
    for i in range(2): R[j * 512:(j + 1) * 512, i * 512:(i + 1) * 512] = np.asarray(Image.open(f'{D}d_{48 + i}_{48 + j}.png').convert('RGB'))[..., 0]
open05 = (R & 1) == 0
stand = np.zeros_like(open05)          # 자판대가 선 자리는 막힌 것으로 (10자리 중 7자리꼴로 차 있음)
taken = rng.random(len(LOTS)) < 0.7
for (x, z), t in zip(LOTS, taken):
    if t: stand[int((z - 1.2) * 2):int((z + 0.7) * 2), int((x - 1.5) * 2):int((x + 2.1) * 2)] = True
ok = open05 & ~stand; S = 512
g = ok.reshape(S, 2, S, 2).mean((1, 3)) > 0.6
lab, _ = ndimage.label(g); g = lab == lab[424, 256]
near = ndimage.distance_transform_edt(g)
base = 1.0 + 1.6 * np.exp(-(near - 1) / 0.9)          # 벽·물건에 바싹 붙어 걷지 않는다
idx = -np.ones((S, S), int); idx[g] = np.arange(g.sum()); N = g.sum(); jj, ii = np.nonzero(g)
def graph(cost):
    rows, cols, vals = [], [], []
    for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)):
        a = (jj + dj, ii + di); v = (a[0] >= 0) & (a[0] < S) & (a[1] >= 0) & (a[1] < S); aj, ai = a[0][v], a[1][v]; t = idx[aj, ai]; w = t >= 0
        s = np.nonzero(v)[0][w]; t = t[w]; c = (cost[jj[s], ii[s]] + cost[jj[t], ii[t]]) / 2 * math.hypot(dj, di); rows += [s, t]; cols += [t, s]; vals += [c, c]
    return sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (N, N))
def node(x, z):
    j, i = int(z), int(x); r = 6; a = idx[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1]; q = np.argwhere(a >= 0)
    if not len(q): return None
    q = q + [max(0, j - r), max(0, i - r)]; k = np.argmin(((q + 0.5 - [z, x]) ** 2).sum(1)); return idx[tuple(q[k])]
front = [node(x + 0.3 + rng.uniform(-1, 1), z + 2.2) for (x, z), t in zip(LOTS, taken) if t]
gate = node(256, 437); fount = [node(256 + math.cos(a) * 9, 252 + math.sin(a) * 9) for a in np.arange(0, 6.28, 0.8)]
rimW = [node(78.6, z) for z in np.arange(92, 416, 10.5)]; rimE = [node(433.4, z) for z in np.arange(92, 416, 10.5)]; rimN = [node(x, 75.5) for x in np.arange(96, 420, 8.6)]
rim = [n for n in rimW + rimE + rimN if n is not None]; west = node(73, 252); east = node(439, 252)
front = [n for n in front if n is not None]
wear = np.zeros((S, S)); walks, carts = [], []
for it in range(3):
    f = np.clip(wear / (np.percentile(wear[wear > 0], 97) if (wear > 0).any() else 1), 0, 1)
    src = [gate, west, east] + list(rng.choice(front, 60, replace=False)) + list(rng.choice(rim, 26, replace=False)) + fount[:3]
    walks, carts = [], []; wear[:] = 0
    for k, s in enumerate(src):
        noise = ndimage.gaussian_filter(rng.random((S, S)), 2.2); noise = (noise - noise.min()) / np.ptp(noise)      # 사람마다 조금씩 다른 길
        d, pr = dijkstra(graph(base * (0.75 + noise * 1.1) * (1 - 0.45 * f)), indices=s, return_predecessors=True)
        n = 420 if k < 3 else 70; w = np.where(np.isfinite(d[front]), np.exp(-np.minimum(d[front], 1e4) / (260 if k < 3 else 55)), 0)
        T = list(rng.choice(front, n, p=w / w.sum())) + list(rng.choice(rim, n // 3)) + list(rng.choice(fount, n // 8))
        for t in T:
            if not np.isfinite(d[t]): continue
            p = [t]
            while p[-1] != s and pr[p[-1]] >= 0: p.append(pr[p[-1]])
            P = np.stack([ii[p] + 0.5, jj[p] + 0.5], 1); walks.append(P.astype(np.float32)); wear[jj[p], ii[p]] += 1
print('walks', len(walks))
# 수레: 정문이나 동쪽 끝에서 큰길로 들어와 가장자리 가게와 짐 더미에 짐을 부린다 (넓은 길만, 급하게 꺾지 않는다)
cc = np.where(near < 2.0, 14.0, 1.0) * (1 - 0.3 * f)
stops = [(78.8, z) for z in np.arange(96, 414, 21)] + [(433.2, z) for z in np.arange(106, 414, 21)] + [(x, 76.5) for x in np.arange(100, 420, 19)] + [(73, 252), (439, 252), (256, 240), (268, 262)]
for s in (gate, east, west):
    for _ in range(3):
        noise = ndimage.gaussian_filter(rng.random((S, S)), 6); noise = (noise - noise.min()) / np.ptp(noise)
        d, pr = dijkstra(graph(cc * (0.8 + 0.8 * noise)), indices=s, return_predecessors=True)
        for x, z in stops:
            t = node(x, z)
            if t is None or not np.isfinite(d[t]): continue
            p = [t]
            while p[-1] != s and pr[p[-1]] >= 0: p.append(pr[p[-1]])
            carts.append(np.stack([ii[p] + 0.5, jj[p] + 0.5], 1).astype(np.float32))
print('carts', len(carts))
np.savez_compressed(OUT, wear=wear.astype(np.float32), walks=np.concatenate(walks), wl=[len(p) for p in walks], carts=np.concatenate(carts), cl=[len(p) for p in carts], open05=open05, taken=taken, lots=LOTS)
