# 그림에서 숫자만 뽑아 둔다 (Node 는 webp 를 못 읽는다).   python3 bake.py <rpg/world> <cache dir> <blocks.json>
#   sprites.json / sprites.bin  물건마다: 그림이 덮는 자리 (가로 1/8 m, 땅 깊이 1/4 m 눈금의 0/1), 열마다 가장 아래 점이 닿는 땅의 깊이
#   g_<i>_<j>.rgb               바닥 그림의 빛깔을 막힌 칸과 같은 눈금(512 x 512)으로 줄인 것
# 같은 파일이면 다시 만들지 않는다 (크기와 고친 때로 안다).
import json, math, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
D, C, BL = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])); os.makedirs(C, exist_ok=True)
SX = 39.6 / 8; SZ = 39.6 * math.sin(0.5) / 4; VER = 5
st = lambda f: [os.path.getsize(f), os.stat(f).st_mtime_ns] if os.path.exists(f) else None
MF = C + '/manifest.json'
try: M = json.load(open(MF))
except Exception: M = {}
J = json.load(open(D + '/props.json')); P = J['props']; pages = {}
for n, p in P.items(): pages.setdefault(p.get('im') or p['s'][0], []).append(n)       # im: 제 그림을 따로 가진 땅 조각
src = lambda g: '%s/%s' % (D, g if isinstance(g, str) else 'p%d.webp' % g); order = sorted(pages, key=str)
key = [VER, st(D + '/props.json'), {str(g): st(src(g)) for g in order}]
def page(g):
    f = src(g); out = {}
    im = np.asarray(Image.open(f).convert('RGBA').getchannel('A')) if os.path.exists(f) else None
    for n in pages[g]:
        _, x, y, w, h = p = P[n]['s'][:5]; a = None if im is None else im[y:y + h, x:x + w] >= 128
        if a is None or a.shape != (h, w) or not a.any(): out[n] = (0, 0, b'', []); continue
        k = P[n].get('ppm', 39.6) / 39.6; nx, nz = math.ceil(w / (SX * k)), math.ceil(h / (SZ * k));   # ppm: 이 그림만의 1 m 점 수
        S = np.zeros((h + 1, w + 1), np.int32); S[1:, 1:] = a.cumsum(0).cumsum(1)
        xs = np.minimum(np.round(np.arange(nx + 1) * SX * k).astype(int), w); zs = np.minimum(np.round(np.arange(nz + 1) * SZ * k).astype(int), h)
        q = S[np.ix_(zs, xs)]; ar = np.maximum(np.outer(np.diff(zs), np.diff(xs)), 1); m = (q[1:, 1:] - q[:-1, 1:] - q[1:, :-1] + q[:-1, :-1]) * 2 >= ar
        fr = []
        for i in range(nx):
            r = np.nonzero(a[:, xs[i]:xs[i + 1]].any(1))[0]; fr.append(None if not len(r) else round((P[n]['s'][6] + int(r[-1]) + 1) / (39.6 * k * math.sin(0.5)), 3))
        out[n] = (nx, nz, m.astype(np.uint8).tobytes(), fr)
    return out
if M.get('sprites') != key or not os.path.exists(C + '/sprites.bin'):
    R = {}; o = 0; idx = {}
    with ThreadPoolExecutor(4) as ex: [R.update(q) for q in ex.map(page, order)]
    with open(C + '/sprites.bin', 'wb') as f:
        for n in P: nx, nz, b, fr = R[n]; f.write(b); idx[n] = [o, nx, nz, fr]; o += len(b)
    json.dump(idx, open(C + '/sprites.json', 'w'), separators=(',', ':')); M['sprites'] = key
def ground(k):
    f = '%s/g_%s.webp' % (D, k); o = '%s/g_%s.rgb' % (C, k); s = st(f)
    if s is None or (M.get('g_' + k) == s and os.path.exists(o)): return k, s
    open(o, 'wb').write(Image.open(f).convert('RGB').resize((512, 512), Image.BOX).tobytes()); return k, s
with ThreadPoolExecutor(4) as ex:
    for k, s in ex.map(ground, BL): M['g_' + k] = s
json.dump(M, open(MF, 'w'))
