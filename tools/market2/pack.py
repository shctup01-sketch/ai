# 찍은 그림을 게임 파일로 만든다.   python3 pack.py <ground dir> <props dir> <fill.json> <rpg/world 원본> <rpg/world 결과>
#   world/k_<i>_<j>.webp   바닥 타일 (25 m x 25 m, 1021 x 490 점).  world.json 의 mkt.gt 가 자리와 크기를 알려 준다
#   world/p185~p187.webp   새 물건 그림 모음 (서쪽, 북쪽, 동쪽),  props.json 과 o_48_48..o_49_49.bin 에 새 물건을 더하고, 광장 안의 되풀이되던 풀과 자갈 그림만 뺀다
#   world/g_48_48..webp    멀리서 보는 바닥(낮은 화질, 작은 지도)도 새 바닥으로
# 걸을 수 있는 칸(d_*.png)과 자판대 자리(lots), 상인, 문은 안 건드린다.
import sys, os, json, math
import numpy as np
from PIL import Image
from region import *
from field import rrect
GD, PD, FL, SRC, OUT = [os.path.abspath(a) for a in sys.argv[1:6]]; Q = int(os.environ.get('Q', '68')); SP = math.sin(0.5); SW, SH = 2042, 979; os.makedirs(OUT, exist_ok=True); BL = [(48 + i, 48 + j) for i in (0, 1) for j in (0, 1)]
from concurrent.futures import ThreadPoolExecutor
im = {}
def sec(a): p = f'{GD}/s_{a[0]}_{a[1]}.png'; im[a] = Image.open(p).convert('RGBA') if os.path.exists(p) else None
with ThreadPoolExecutor(4) as ex: list(ex.map(sec, [(i, j) for i in range(8) for j in range(8)]))
have = []
def tile(t):
    i, j = t; s = im[(i // 2, j // 2)]
    if s is None: return 0
    y0, y1 = (j % 2 * SH + 1) // 2, ((j % 2 + 1) * SH + 1) // 2; q = s.crop((i % 2 * SW // 2, y0, (i % 2 + 1) * SW // 2, y1)); a = q.getchannel('A'); lo, hi = a.getextrema()
    if hi == 0: return 0
    if lo == 255: q = q.convert('RGB')
    f = f'{OUT}/k_{i}_{j}.webp'; q.save(f, quality=Q, method=5); have.append([i, j]); return os.path.getsize(f)
with ThreadPoolExecutor(4) as ex: n = sum(ex.map(tile, [(i, j) for i in range(16) for j in range(16)]))
print('바닥 타일', len(have), '장', round(n / 1e6, 2), 'MB')
# 멀리서 보는 바닥
small = Image.new('RGBA', (1600, 767)); [small.paste(s.resize((200, 97), Image.BOX), (200 * i, round(95.885 * j))) for (i, j), s in im.items() if s is not None]
small = small.resize((1600, 800), Image.BICUBIC)                                    # 4 x 2 점/m: g_ 그림과 같은 눈금
for a, b in BL:
    g = Image.open(f'{SRC}/g_{a}_{b}.webp').convert('RGB'); assert g.size == (1024, 512); g.paste(small, (round((X0 - (a - 48) * 256) * 4), round((Z0 - (b - 48) * 256) * 2)), small); g.save(f'{OUT}/g_{a}_{b}.webp', quality=82, method=6)
# 물건
J = json.load(open(SRC + '/props.json')); P = J['props']; PN = list(P); PL = json.load(open(FL))['solid']; M = json.load(open(PD + '/meta.json'))['at']; ims = {p['n']: Image.open(f"{PD}/{p['n']}.png").convert('RGBA') for p in PL}; W = 1024; at = {}; new = []; pgs = []
# 한 자리에서는 한 장만 받게 서쪽, 북쪽, 동쪽으로 나눠 모은다
side = lambda p: 1 if p['z'] < 70 else 0 if p['x'] < 256 else 2
for g in (0, 1, 2):
    x = y = rh = 0; pg = J['pages']; J['pages'] = pg + 1
    for n in sorted((p['n'] for p in PL if side(p) == g), key=lambda n: (-ims[n].height, n)):
        q = ims[n]
        if x + q.width + 2 > W: x = 0; y += rh + 2; rh = 0
        at[n] = (pg, x, y); x += q.width + 2; rh = max(rh, q.height)
    A = Image.new('RGBA', (W, y + rh)); [A.paste(ims[n], at[n][1:]) for n in at if at[n][0] == pg]; J['ph'].append(A.height); A.save(f'{OUT}/p{pg}.webp', quality=86, method=6); pgs.append((pg, A.size, os.path.getsize(f'{OUT}/p{pg}.webp') // 1000))
for p in PL:
    n = p['n']; m = M[n]; z = p['z']; P['zz_mg_' + n] = {'b': 'zz_mg_' + p['k'], 'c': 'stone', 's': [*at[n], ims[n].width, ims[n].height, round((m[0] - p['x']) * 39.6, 1), round((m[1] - z * SP) * 39.6, 1)], 't': 1.5}; new.append((len(P) - 1, p['x'], z))
json.dump(J, open(OUT + '/props.json', 'w'), ensure_ascii=False, separators=(',', ':')); gone = 0
for a, b in BL:
    v = np.frombuffer(open(f'{SRC}/o_{a}_{b}.bin', 'rb').read(), '<i2').reshape(-1, 3); ox, oz = (a - 48) * 256, (b - 48) * 256; d = rrect((v[:, 1] / 16 + ox).astype(np.float32), (v[:, 2] / 16 + oz).astype(np.float32)); k = np.array([PN[q].startswith(('tuft_', 'pebbles_salt_')) for q in v[:, 0]]) & (d < 9.5); gone += int(k.sum()); v = v[~k]
    add = np.array([(i, round((x - ox) * 16), round((z - oz) * 16)) for i, x, z in new if x // 256 == a - 48 and z // 256 == b - 48], '<i2').reshape(-1, 3); np.concatenate([v, add]).astype('<i2').tofile(f'{OUT}/o_{a}_{b}.bin')
# 지도 정보: 타일 자리, 이제 안 쓰는 되풀이 바닥(광장 돌, 자갈, 판돌)
WJ = json.load(open(SRC + '/world.json')); WJ['mkt']['gt'] = {'x': 12288 + X0, 'z': 12288 + Z0, 'w': SEC / 2, 'h': SEC / 2, 't': sorted(have)}
for a, b in BL: q = WJ['blocks'][f'{a}_{b}']; q[1] = [m for m in q[1] if m not in (4, 5, 19)]
json.dump(WJ, open(OUT + '/world.json', 'w'), ensure_ascii=False, separators=(',', ':')); print('새 물건', len(new), '뺀 풀·자갈', gone, '그림 모음 (번호, 크기, KB)', pgs)
