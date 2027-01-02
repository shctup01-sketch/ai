# 길잡이 불빛이 따라갈 길 그물: 16 m 칸마다 설 자리 하나와, 이웃 여덟 칸으로 걸어갈 수 있는지
# 쓰기: python -X utf8 ways.py <rules 폴더> <나갈 파일>      (d_*.png 를 읽는다: 빨강 1 = 막힘, 초록 = 지역)
import sys, json, glob, os, re, heapq, struct
import numpy as np
from PIL import Image
R, OUT = sys.argv[1], sys.argv[2]
w = json.load(open(R + '/rpg/world/world.json', encoding='utf-8')); Z = w['zones']; B = 256; T = 16
bl = {}
for f in glob.glob(R + '/rpg/world/d_*.png'):
    m = re.match(r'd_(c5_)?(-?\d+)_(-?\d+)\.png', os.path.basename(f))
    if not m: continue
    i, j = int(m[2]), int(m[3])
    if abs(i) > 20 or abs(j) > 20: continue
    if (i, j) in bl and not m[1]: continue          # 묘지(c5) 것이 먼저다
    bl[i, j] = np.array(Image.open(f).convert('RGB'))
i0 = min(i for i, _ in bl); i1 = max(i for i, _ in bl) + 1; j0 = min(j for _, j in bl); j1 = max(j for _, j in bl) + 1
W, H = (i1 - i0) * 512, (j1 - j0) * 512
BAD = np.ones((H, W), bool); ZN = np.zeros((H, W), np.uint8)
for (i, j), a in bl.items():
    y, x = (j - j0) * 512, (i - i0) * 512; BAD[y:y + 512, x:x + 512] = (a[..., 0] & 1) == 1; ZN[y:y + 512, x:x + 512] = a[..., 1]
lock = np.array([1] + [1 if z['k'] == 3 or not z.get('t') else 0 for z in Z] + [1] * 300, np.uint8)[:256]
BAD |= lock[ZN] == 1
# 1 m 칸: 네 칸이 모두 비고, 둘레 0.5 m 도 비어야 지나간다
def grow(m, n):
    for _ in range(n):
        o = m.copy(); o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o
    return m
b1 = grow(BAD, 1); M = b1[0::2, 0::2] | b1[1::2, 0::2] | b1[0::2, 1::2] | b1[1::2, 1::2]; z1 = ZN[0::2, 0::2]; h, wd = M.shape
# 벽에서 먼 정도 (넓은 자리를 고른다)
clr = np.zeros((h, wd), np.uint8); m = M.copy()
for k in range(1, 7): clr[~m] = k; m = grow(m, 1)
clr[~m] = 7
ox, oz = i0 * B, j0 * B; nx, nz = wd // T, h // T
# 이어진 땅만: 시작 자리에서 채운다
sx, sz = w['towns'][0]['s']; seen = np.zeros((h, wd), bool); st = [(int(sz - oz), int(sx - ox))]; seen[st[0]] = True
while st:
    nxt = []
    for y, x in st:
        for a, c in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= a < h and 0 <= c < wd and not M[a, c] and not seen[a, c]: seen[a, c] = True; nxt.append((a, c))
    st = nxt
print('칸', wd, h, '걸을 수 있는 땅', int(seen.sum()), 'm2')
yy, xx = np.mgrid[0:T, 0:T]; mid = -((yy - 7.5) ** 2 + (xx - 7.5) ** 2) ** .5
node = {}
for tz in range(nz):
    for tx in range(nx):
        s = seen[tz * T:tz * T + T, tx * T:tx * T + T]
        if not s.any(): continue
        sc = np.where(s, clr[tz * T:tz * T + T, tx * T:tx * T + T] * 1.6 + mid * .35, -99); k = int(sc.argmax()); node[tx, tz] = (k % T, k // T)
print('설 자리', len(node))
D8 = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1)]
def walk(a, b):        # 1 m 칸 위의 길이. 곧은 길이의 1.5배를 넘으면 이웃이 아니다
    (ax, ay), (bx, by) = a, b; dd = ((ax - bx) ** 2 + (ay - by) ** 2) ** .5; lim = dd * 1.5 + 3; g = {a: 0}; q = [(dd, a)]
    while q:
        f, (x, y) = heapq.heappop(q)
        if (x, y) == b: return g[b]
        if f > lim: return None
        for dx, dy in D8:
            c = (x + dx, y + dy)
            if not (0 <= c[0] < wd and 0 <= c[1] < h) or M[c[1], c[0]] or dx and dy and (M[y, x + dx] or M[y + dy, x]): continue
            n = g[x, y] + (1.4142 if dx and dy else 1)
            if n < g.get(c, 1e9): g[c] = n; heapq.heappush(q, (n + ((c[0] - bx) ** 2 + (c[1] - by) ** 2) ** .5, c))
    return None
at = lambda t: (t[0] * T + node[t][0], t[1] * T + node[t][1]); E = {t: 0 for t in node}
for t in node:
    for k in range(4):
        u = (t[0] + D8[k][0], t[1] + D8[k][1])
        if u in node and walk(at(t), at(u)) is not None: E[t] |= 1 << k; E[u] |= 1 << (k + 4)
# 머리 12바이트: ox oz nx nz T 0 (int16), 그 다음 칸마다 세 바이트: 자리(x | z<<4), 이웃, 지역
buf = bytearray(struct.pack('<6h', ox, oz, nx, nz, T, 0))
for tz in range(nz):
    for tx in range(nx):
        t = (tx, tz)
        if t in node: x, y = at(t); buf += bytes((node[t][0] | node[t][1] << 4, E[t], int(z1[y, x])))
        else: buf += b'\0\0\0'
open(OUT, 'wb').write(buf); import zlib; print('크기', len(buf), '눌러서', len(zlib.compress(bytes(buf), 9)))
# 살펴보기: 시작 자리에서 일곱 사냥터까지
def dij(a):
    d = {a: 0}; p = {}; q = [(0, a)]
    while q:
        c, t = heapq.heappop(q)
        if c > d[t]: continue
        for k in range(8):
            if E[t] >> k & 1:
                u = (t[0] + D8[k][0], t[1] + D8[k][1]); n = c + ((at(t)[0] - at(u)[0]) ** 2 + (at(t)[1] - at(u)[1]) ** 2) ** .5
                if n < d.get(u, 1e9): d[u] = n; p[u] = t; heapq.heappush(q, (n, u))
    return d, p
tl = lambda x, z: (int((x - ox) // T), int((z - oz) // T)); a = tl(sx, sz); d, p = dij(a); print('닿는 자리', len(d), '/', len(node))
for z in Z:
    if z.get('tp'): u = tl(*z['tp']); print(z['n'], z['tp'], '길' if u in d else '못 감', round(d.get(u, -1)), 'm')
json.dump({'p': [[at(t)[0] + ox, at(t)[1] + oz, *((at(p[t])[0] + ox, at(p[t])[1] + oz) if t in p else (at(t)[0] + ox, at(t)[1] + oz))] for t in d]}, open(os.path.dirname(os.path.abspath(OUT)) + '/tree.json', 'w'))
