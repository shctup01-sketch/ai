# The wide ground of a region (GROUND.md): baked floors that repeat, a small map of how much of each lies where, and pieces of ground laid on it -> blocks of the game's world.
#   python tools/world/ground.py <땅 자료.json> [--world rpg/world]      a rerun replaces what this region wrote before
# The map is cut into the game's 256 m blocks here, each with the points of its edge shared with the next: the floors meet without a seam.
import json, math, os, sys
import numpy as np
from PIL import Image
import groundplan

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(sys.argv[sys.argv.index('--world') + 1] if '--world' in sys.argv else os.path.join(HERE, '../../rpg/world'))
B, SP = 256, math.sin(0.5)                   # a block; the slant every picture is made at (the page: PITCH)


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def save(f, j):
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(j, h, ensure_ascii=False, separators=(',', ':'))


def main():
    cf = sys.argv[1]; C = load(cf); src = os.path.dirname(os.path.abspath(cf)); ID = C['이름표']; WJ = load(os.path.join(W, 'world.json')); PJ = load(os.path.join(W, 'props.json')); bad = []
    # ---- floors: a file once, shared by every region that names it
    FL = WJ.setdefault('floors', []); num = {}
    for n, f in C['바닥'].items():
        im = Image.open(os.path.join(src, f['그림'])).convert('RGB'); m = f.get('m', [25, 25]); a = np.asarray(im, float)
        if abs(im.width / m[0] - im.height / m[1] / SP) > 0.2: bad.append(f'{n}: 그림의 가로세로가 {m[0]} x {m[1]} m와 맞지 않습니다')
        for ax, w in ((1, '좌우'), (0, '위아래')):        # does it repeat? the step over the edge beside the steps inside it
            q = a if ax else a.transpose(1, 0, 2); e, i = np.abs(q[:, 0] - q[:, -1]).mean(), np.abs(q[:, 1:] - q[:, :-1]).mean()
            if e > i * 1.6 + 1: bad.append(f'{n}: {w}가 이어지지 않습니다 (이음새 {e:.1f}, 안쪽 {i:.1f})')
        to = f'f_{f["파일"]}.webp'; k = next((k for k, o in enumerate(FL) if o['im'] == to), None); e = dict(im=to, m=m, c=[int(v) for v in a.mean((0, 1)).round()])
        if k is None: k = len(FL); FL.append(e)
        else: FL[k] = e
        num[n] = k; s = os.path.join(src, f['그림'])
        if s.endswith('.webp'): open(os.path.join(W, to), 'wb').write(open(s, 'rb').read())
        else: im.save(os.path.join(W, to), quality=86, method=6)
    # ---- the map: a point a metre; its first point lies at "자리". Drawn by hand ("섞는 자료") or told from what lies there ("밑그림")
    x0, z0 = C['자리']; ord_ = C['차례']; tint = None
    if '밑그림' in C:
        G = C['밑그림']; v, tint = groundplan.plan(G, G['크기'][0] + 1, G['크기'][1] + 1, (x0, z0)); a = (groundplan.chain(v, len(ord_)) * 255).round().astype(np.uint8)
    else: a = np.asarray(Image.open(os.path.join(src, C['섞는 자료'])).convert('RGB'))
    if not 1 <= len(ord_) <= 4: bad.append('바닥은 한 자리에 네 벌까지입니다')
    if any(v != int(v) for v in (x0, z0)): bad.append('자리는 1 m에 맞아야 합니다')
    if bad: sys.exit('\n'.join(bad))
    a = ((a.astype(int) + 8) // 17 * 17).astype(np.uint8)        # sixteen steps are more than the eye tells apart once the heights have broken the edge, and pack to a third
    bi0, bj0, bi1, bj1 = x0 // B, z0 // B, (x0 + a.shape[1] - 2) // B, (z0 + a.shape[0] - 2) // B; old = {k for k, v in WJ['blocks'].items() if len(v) > 2 and isinstance(v[2], dict) and v[2].get('gr') == ID}   # (dungeon.py writes its own name there)
    for k in (f'{i}_{j}' for j in range(bj0, bj1 + 1) for i in range(bi0, bi1 + 1)):
        if k in WJ['blocks'] and k not in old: sys.exit(f'{k}: 다른 땅이 있는 칸입니다')
    zone = 0
    if C.get('구역'):
        Z = C['구역']; zone = next((i for i, z in enumerate(WJ['zones']) if z['n'] == Z['n']), None)
        if zone is None: zone = len(WJ['zones']); WJ['zones'].append(Z)
        else: WJ['zones'][zone] = Z
        zone += 1
    # ---- pieces: a picture of its own for a large one; a place is kept to a sixteenth of a metre, and what that loses goes into the picture's own offset
    PR = PJ['props']
    for k in [k for k, v in PR.items() if v.get('gr') == ID]: PR[k]['off'] = 1
    put = {}
    for p in C.get('조각', []):
        K = p.get('점_한미터', 40.84); n = f'{ID}_{p["이름"]}'
        if n not in PR or PR[n].get('off'):
            im = Image.open(os.path.join(src, p['그림'])).convert('RGBA'); f = f'q_{ID}_{p["이름"]}.webp'; im.save(os.path.join(W, f), quality=p.get('화질', 86), method=6)
            PR[n] = dict(b=n, c='floor', s=[0, 0, 0, im.width, im.height, 0, 0], t=0, ppm=K, jit=0, gr=ID, im=f, **({'flat': 1} if p.get('겹') == 4 else {'gl': 1}))
        put.setdefault((math.floor(p['x'] / B), math.floor(p['z'] / B)), []).append((n, p['x'], p['z']))
    for k in [k for k, v in PR.items() if v.get('off')]: sys.exit(f'{k}: 앞서 넣은 조각이 빠졌습니다. 번호가 밀리지 않게 자료에 남겨 두세요')
    idx = {n: i for i, n in enumerate(PR)}; size = 0; made = []
    for bj in range(bj0, bj1 + 1):
        for bi in range(bi0, bi1 + 1):
            k = f'{bi}_{bj}'
            x, z = bi * B - x0, bj * B - z0; m = np.zeros((257, 257, 3), np.uint8); u0, v0 = max(0, -x), max(0, -z); s = a[max(0, z):z + 257, max(0, x):x + 257]; m[v0:v0 + s.shape[0], u0:u0 + s.shape[1]] = s
            use = [i for i in range(1, len(ord_)) if m[..., i - 1].any()]; q = np.zeros_like(m)
            for c, i in enumerate(use): q[..., c] = m[..., i - 1]
            f = os.path.join(W, f'x_{k}.webp'); L = [num[ord_[0]]] + [num[ord_[i]] for i in use]
            if use: Image.fromarray(q).save(f, lossless=True, quality=100, method=6); size += os.path.getsize(f)
            elif os.path.exists(f): os.remove(f)
            tf = os.path.join(W, f't_{k}.webp'); has = tint is not None
            if has:                          # the wide light and dark: a point every 2 x 4 m, 128 = as it is; the edge points shared as well
                r, c = np.clip(np.arange(65) * 4 + z, 0, a.shape[0] - 1), np.clip(np.arange(129) * 2 + x, 0, a.shape[1] - 1); Image.fromarray(np.clip(tint[r][:, c] * 128, 0, 255).round().astype(np.uint8)).save(tf, lossless=True, quality=100, method=6); size += os.path.getsize(tf)
            elif os.path.exists(tf): os.remove(tf)
            o = b''.join(np.array([idx[n], round((px - bi * B) * 16), round((pz - bj * B) * 16)], '<i2').tobytes() for n, px, pz in put.get((bi, bj), []))
            open(os.path.join(W, f'o_{k}.bin'), 'wb').write(o)
            d = np.zeros((512, 512, 3), np.uint8); d[..., 1] = zone; Image.fromarray(d).save(os.path.join(W, f'd_{k}.png'), optimize=True)
            WJ['blocks'][k] = [len(o) // 6, [], dict(fl=L, gr=ID, **({'t': 1} if has else {}))]; made.append(k); old.discard(k)
    for k in old: del WJ['blocks'][k]
    save(os.path.join(W, 'world.json'), WJ); save(os.path.join(W, 'props.json'), PJ)
    print(f'{ID}: 칸 {len(made)}개, 섞는 자료 {size / 1024:.0f} KB (한 칸 {size / 1024 / max(1, len(made)):.0f}), 조각 {sum(map(len, put.values()))}곳, 바닥 {len(num)}벌')


main()
