# The moving water of a new map: from one picture of where the water shows and how deep it is, the masks the game lays ripples through.
#   python tools/world/water.py <config.json> <bundle folder> [--world rpg/world] [--waves folder]
# Writes wt_<block>_<name>.webp (how strong the ripples are) and ws_<block>_<name>.webp (the edge) and the "water" of world.json; a rerun replaces what this name wrote. The config: WATER.md
import json, math, os, shutil, sys
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); B, SP = 256, math.sin(0.5)


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def islands(a, step=4):                      # the separate waters: a number for each square of `step` points, joined over the corner
    h, w = (a.shape[0] + step - 1) // step, (a.shape[1] + step - 1) // step; p = np.zeros((h * step, w * step), bool); p[:a.shape[0], :a.shape[1]] = a
    s = p.reshape(h, step, w, step).any((1, 3)); n = np.zeros((h, w), int); k = 0
    for j, i in zip(*np.nonzero(s)):
        if n[j, i]: continue
        k += 1; n[j, i] = k; q = [(j, i)]
        while q:
            y, x = q.pop()
            for v in range(max(0, y - 1), min(h, y + 2)):
                for u in range(max(0, x - 1), min(w, x + 2)):
                    if s[v, u] and not n[v, u]: n[v, u] = k; q.append((v, u))
    return np.repeat(np.repeat(n, step, 0), step, 1)[:a.shape[0], :a.shape[1]], k


def main():
    A = sys.argv[1:]; opt = {}
    for o in ('--world', '--waves'):
        if o in A: i = A.index(o); opt[o] = A[i + 1]; del A[i:i + 2]
    C, src = load(A[0]), A[1]; W = opt.get('--world') or os.path.normpath(os.path.join(HERE, '../../rpg/world')); name, kind = C['이름표'], C['종류']
    im = np.asarray(Image.open(os.path.join(src, C['물 깊이'])).convert('RGBA')).astype(np.float32); K = C['점_한미터']; X0, Y0 = C['왼쪽 위(점)']; ox, oz = C['가운데']
    deep, vis = im[..., 0] / 255 * C.get('흰빛 깊이', 1), im[..., 3] / 255; ppa = K * K * SP
    # what is too shallow or too small is not a water that moves: wheel ruts, puddles
    lo, hi = C.get('옅은 깊이', [0.05, 0.5]); n, k = islands((vis > 0.3) & (deep > lo)); size = np.bincount(n.ravel(), ((vis > 0.3) & (deep > lo)).ravel(), k + 1) / ppa; ok = size >= C.get('가장 작은 물', 4); ok[0] = False
    near = np.asarray(Image.fromarray((ok[n] * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * round(C.get('물가 넓이', 0.5) * K / 2) + 1))) > 0   # its own shallows with it
    t = ((deep - lo) / (hi - lo)).clip(0, 1); f0 = C.get('옅은 세기', 0.25); rip = near * vis * np.where(deep > lo, f0 + (1 - f0) * t * t * (3 - 2 * t), f0 * (deep / lo).clip(0, 1))
    s = C.get('물가 띠', 0.15); u = (deep / s).clip(0, 1); edge = near * vis * (1 - u * u)
    print('물', [f'{v:.0f} m2' for v in size[ok]], '뺀 작은 것', int((~ok[1:]).sum()))
    if not ok.any(): sys.exit('움직일 물이 없습니다')
    w = load(os.path.join(W, 'world.json')); T = w.setdefault('water', {'kinds': {}, 'blk': {}}); T['kinds'][kind] = C['물']
    for q in list(T['blk']):
        for e in T['blk'][q]:
            if e[5] == f'wt_{q}_{name}.webp':
                for m in e[5:]:
                    if m and os.path.exists(os.path.join(W, m)): os.remove(os.path.join(W, m))
        T['blk'][q] = [e for e in T['blk'][q] if e[5] != f'wt_{q}_{name}.webp']
        if not T['blk'][q]: del T['blk'][q]
    H, V = near.shape; gx, gy = lambda x: (x - ox) * K - X0, lambda z: (z - oz) * K * SP - Y0; mx, mz = lambda px: (px + X0) / K + ox, lambda py: (py + Y0) / K / SP + oz; total = 0
    for bj in range(math.floor(mz(0) / B), math.floor(mz(H) / B) + 1):
        for bi in range(math.floor(mx(0) / B), math.floor(mx(V) / B) + 1):
            # one point more than the block on every side, so that two blocks meet without a line
            a, b, c, d = max(0, round(gx(bi * B))), min(V, round(gx(bi * B + B))), max(0, round(gy(bj * B))), min(H, round(gy(bj * B + B))); r = (rip[c:d, a:b] > 0.004) | (edge[c:d, a:b] > 0.004)
            if b <= a or d <= c or not r.any(): continue
            ys, xs = np.nonzero(r.any(1))[0], np.nonzero(r.any(0))[0]; a, b, c, d = a + int(xs[0]), a + int(xs[-1]) + 1, c + int(ys[0]), c + int(ys[-1]) + 1; k2 = f'{bi}_{bj}'
            if k2 not in w['blocks']: sys.exit('맵에 없는 칸입니다: ' + k2)
            div = C.get('줄이기', 1 if (b - a) * (d - c) <= 2.5e6 else 2); row = [kind, round(mx(a), 3), round(mz(c), 3), round((b - a) / K, 3), round((d - c) / K / SP, 3)]
            for pre, m in (('wt', rip), ('ws', edge)):
                f = f'{pre}_{k2}_{name}.webp'; q = Image.fromarray((m[c:d, a:b] * 255 + 0.5).clip(0, 255).astype(np.uint8))
                if div > 1: q = q.resize((max(1, round(q.width / div)), max(1, round(q.height / div))), Image.BOX)
                z = Image.new('RGBA', q.size, (255, 255, 255, 0)); z.putalpha(q); z.save(os.path.join(W, f), 'WEBP', lossless=True, method=6); total += os.path.getsize(os.path.join(W, f)); row.append(f)
            if 'shore' not in C['물']: os.remove(os.path.join(W, row.pop()))
            T['blk'].setdefault(k2, []).append(row); print(k2, row, f'{b - a}x{d - c}')
    for f in {C['물']['im'], C['물'].get('shore', {}).get('im')} - {None}:
        a = os.path.join(opt.get('--waves', src), f)
        if os.path.exists(a) and os.path.abspath(a) != os.path.abspath(os.path.join(W, f)): shutil.copyfile(a, os.path.join(W, f))
        if not os.path.exists(os.path.join(W, f)): print('아직 없는 그림:', f, '(없으면 물은 멈춰 있습니다)')
        else:
            g = np.asarray(Image.open(os.path.join(W, f)).convert('L')).astype(float); side = [np.abs(g[:, 0] - g[:, -1]).mean() / max(1e-6, np.abs(np.diff(g, axis=1)).mean()), np.abs(g[0] - g[-1]).mean() / max(1e-6, np.abs(np.diff(g, axis=0)).mean())]
            print(f, '가운데 밝기 %.0f' % g.mean(), '퍼짐 %.0f' % g.std(), '이음새(1이면 안 보임) %.1f %.1f' % tuple(side))
            if f == C['물']['im'] and abs(g.mean() - 128) > 6: print('  주의: 물결 그림의 가운데 밝기는 128이어야 물의 밝기가 그대로입니다')
    with open(os.path.join(W, 'world.json'), 'w', encoding='utf8', newline='') as h: json.dump(w, h, ensure_ascii=False, separators=(',', ':'))
    print(f'그림 {total / 1e3:.0f} KB')


main()
