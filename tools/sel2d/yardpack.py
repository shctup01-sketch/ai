#!/usr/bin/env python3
"""The photographs of the yard (tools/sel2d/yard.js) made into the few pictures the phones load: python3 tools/sel2d/yardpack.py <folder of yard.js>  ->  rpg/sel3d/flat/{ground,sky,wall,bits}.webp + *_c.webp + yard.json
ground, sky: by direction from the eye (degrees to the side, degrees up), full sharpness in the middle and less and less toward the edges, which are only seen in passing (bend()). wall: a flat picture. bits: the cards, gate leaves and banners.
*_c: a quarter as large, how much of the light is left with the fires out (cold / lit), so one yard serves for dark and lit."""
import sys, os, json, numpy as np
from PIL import Image
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../rpg/sel3d/flat'); os.makedirs(OUT, exist_ok=True); J = json.load(open(D + '/yard.json')); M = {m['name']: m for m in J['M']}; R = np.pi / 180


def load(n):   # premultiplied, halved, rows from the top
    m = M[n]; a = np.fromfile(f'{D}/{n}.raw', np.uint8).reshape(m['h'] * 2, m['w'] * 2, 4)[::-1].astype(np.float32); return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def straight(a): al = a[..., 3:]; return np.concatenate([np.where(al > 0.5, a[..., :3] * 255 / np.maximum(al, 0.5), 0).clip(0, 255), al], 2)
def bend(v, A, k): return np.where(np.abs(v) <= A, v, np.sign(v) * (A + k * (1 - np.exp(-(np.abs(v) - A) / k))))
def unbend(w, A, k): return np.where(np.abs(w) <= A, w, np.sign(w) * (A - k * np.log(np.maximum(1e-6, 1 - (np.abs(w) - A) / k))))
def bleed(a, n=6):   # colour carried a little way out past the edge, so that nothing dark shines through when it is drawn smaller
    from scipy.ndimage import uniform_filter
    c, al = a[..., :3].copy(), a[..., 3]; w = (al > 40).astype(np.float32); f = c * w[..., None]
    for _ in range(n): s = uniform_filter(w, 3); g = np.stack([uniform_filter(f[..., i], 3) for i in range(3)], 2); m = (w == 0) & (s > 1e-4); f[m] = g[m] / s[m][:, None]; w[m] = 1
    return np.concatenate([np.where(al[..., None] > 40, c, f), al[..., None]], 2)
def ratio(lit, cold, a=None):
    h, w = lit.shape[0] // 4 * 4, lit.shape[1] // 4 * 4; f = lambda q: q[:h, :w, :3].reshape(h // 4, 4, w // 4, 4, 3).mean((1, 3)); r = (f(cold) + 1.5) / (f(lit) + 1.5); return (r.clip(0, 1) * 255).astype(np.uint8)
def save(n, a, q, **k): im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); im.save(f'{OUT}/{n}.webp', quality=q, method=6, **k); print(n, im.size, os.path.getsize(f'{OUT}/{n}.webp') // 1024, 'KB')


def pano(c, tiles, sfx, az, el, ppd):   # az: (reach, A, k), el: (from, to, A, k) in degrees, counted from `from`
    U = bend(np.array(az[0] * 1.0), az[1], az[2]) * 1.0; W = int(2 * U * ppd); V = float(bend(np.array(abs(el[1] - el[0]) * 1.0), el[2], el[3])); H = int(V * ppd); sg = 1 if el[1] > el[0] else -1
    x = unbend((np.arange(W) + .5) / W * 2 * U - U, az[1], az[2]) * R; v = (np.arange(H) + .5) / H * V; e = (el[0] + sg * unbend(v, el[2], el[3])) * R; X, Ev = np.meshgrid(x, e); d = np.stack([np.sin(X) * np.cos(Ev), np.sin(Ev), -np.cos(X) * np.cos(Ev)], 2).astype(np.float32); out = np.zeros((H, W, 4), np.float32); best = np.full((H, W), 9.0)
    for n in tiles:
        m = M[n + sfx]; a = load(n + sfx); cy, sy, cp, sp = np.cos(m['yaw']), np.sin(m['yaw']), np.cos(m['pitch']), np.sin(m['pitch']); rx = d[..., 0] * cy - d[..., 2] * sy; z1 = d[..., 0] * sy + d[..., 2] * cy; ry = d[..., 1] * cp + z1 * sp; rz = -d[..., 1] * sp + z1 * cp   # into the camera's own space
        with np.errstate(all='ignore'): tx, ty = rx / -rz, ry / -rz
        l, r, b, t = m['win']; px = (tx - l) / (r - l) * m['w'] - .5; py = (t - ty) / (t - b) * m['h'] - .5; ok = (rz < 0) & (px >= 0) & (py >= 0) & (px < m['w'] - 1) & (py < m['h'] - 1); far = np.maximum(np.abs(tx), np.abs(ty)); ok &= far < best
        i, j = px[ok].astype(int), py[ok].astype(int); fx, fy = (px[ok] - i)[:, None], (py[ok] - j)[:, None]; out[ok] = (a[j, i] * (1 - fx) + a[j, i + 1] * fx) * (1 - fy) + (a[j + 1, i] * (1 - fx) + a[j + 1, i + 1] * fx) * fy; best[ok] = far[ok]
    return out, dict(U=float(U), V=V, w=W, h=H, az=az, el=el)


Y = dict(E=J['E'], torch=J['torch'], br=J['br']); G = [f'ground_{y}_{p}' for y in range(-75, 76, 30) for p in (-14, -40)]; Sk = [f'sky_{y}_14' for y in range(-75, 76, 30)]
def sharp(a, k=.35):
    from scipy.ndimage import gaussian_filter
    c = a[..., :3]; b = np.stack([gaussian_filter(c[..., i], 1.0) for i in range(3)], 2); return np.concatenate([(c + (c - b) * k).clip(0, 255), a[..., 3:]], 2)
a, Y['ground'] = pano('ground', G, '', (76, 36, 20), (-1.2, -44, 17, 16), 28); c, _ = pano('ground', G, '_c', (76, 36, 20), (-1.2, -44, 17, 16), 28); save('ground', sharp(a)[..., :3], 82); save('ground_c', ratio(a, c), 80)
a, Y['sky'] = pano('sky', Sk, '', (76, 36, 20), (0, 33, 40, 1), 15); save('sky', a[..., :3], 82)
m = M['wall']; X = 26; k = m['w'] / (m['x1'] - m['x0']); w = int(2 * X * k) // 4 * 4; o = int((-X - m['x0']) * k + .5); SW = 528
def wall(s):   # the middle in full, the sides (seen in passing, and taller) in a quarter of that, all in one picture
    mid = load('wall' + s)[:, o:o + w]; H = mid.shape[0]; print('wall: opaque on the upper rim', float((mid[0, :, 3] > 40).mean())); side = [np.stack([np.asarray(Image.fromarray(load('wall' + q + s)[..., i]).resize((SW, H), Image.LANCZOS)) for i in range(4)], 2).clip(0, 255) for q in 'LR']; return np.concatenate([side[0], mid, side[1]], 1)
a, c = wall(''), wall('_c'); save('wall', bleed(straight(sharp(a))), 80, alpha_quality=85); save('wall_c', ratio(a, c), 80); T = w + 2 * SW; h = .5 / T; b = {q: M['wall' + q] for q in 'LR'}; mw = w / k
Y['wall'] = [dict(x0=b['L']['x0'], x1=b['L']['x1'], y0=b['L']['y0'], y1=b['L']['y1'], z=m['z'], u0=0, u1=SW / T - h), dict(x0=-X, x1=-X + mw, y0=m['y0'], y1=m['y1'], z=m['z'], u0=SW / T + h, u1=(SW + w) / T - h), dict(x0=b['R']['x0'], x1=b['R']['x1'], y0=b['R']['y0'], y1=b['R']['y1'], z=m['z'], u0=(SW + w) / T + h, u1=1)]
m = M['dais']; a = load('dais'); c = load('dais_c'); save('dais', bleed(straight(sharp(a))), 84, alpha_quality=88); save('dais_c', ratio(a, c), 82); Y['dais'] = dict(l=m['l'], r=m['rr'], b=m['b'], t=m['t'])
# the way to the gate from above, its rim soft
m = M['way']; a = load('way'); h_, w_ = a.shape[:2]; print('way', a.shape, float(a[..., :3].mean())); save('way', straight(a)[..., :3] if a.shape[2] > 3 else a, 80); Y['way'] = m['win']
# the small ones on one sheet, the tallest first
B = [(n, load(n), load(n + '_c')) for n in M if n[:4] in ('card', 'door', 'ban0', 'ban1', 'ban2', 'ban3') and not n.endswith('_c')]; T = []
for n, a, c in B:
    ys, xs = np.nonzero(a[..., 3] > 8)
    if not len(ys): continue
    y0, y1, x0, x1 = ys.min() // 4 * 4, -(-(ys.max() + 1) // 4) * 4, xs.min() // 4 * 4, -(-(xs.max() + 1) // 4) * 4; T.append((n, a[y0:y1, x0:x1], c[y0:y1, x0:x1], [int(x0), int(y0), a.shape[1], a.shape[0]]))
T.sort(key=lambda t: -t[1].shape[0]); W = 2048; x = y = rh = 0; P = []
for t in T:
    h, w = t[1].shape[:2]; h = -(-h // 4) * 4; w = -(-w // 4) * 4
    if x + w > W: x = 0; y += rh + 8; rh = 0
    P.append((x, y)); x += w + 8; rh = max(rh, h)
H = -(-(y + rh) // 4) * 4; A = np.zeros((H, W, 4), np.float32); C = np.zeros((H, W, 4), np.float32); Y['bits'] = dict(w=W, h=H, L=[])
for t, (x, y) in zip(T, P):
    n, a, c, o = t; h, w = a.shape[:2]; A[y:y + h, x:x + w] = a; C[y:y + h, x:x + w] = c; m = M[n]; e = dict(n=n, r=[x, y, w, h], o=o)
    for k in ('x0', 'x1', 'y0', 'y1', 'z', 'hx', 'hz', 's', 'd', 'c', 'l', 'b', 't', 'yaw'): 
        if k in m: e[k] = m[k]
    if 'r' in m: e['rr'] = m['r']
    Y['bits']['L'].append(e)
save('bits', bleed(straight(sharp(A))), 82, alpha_quality=88); save('bits_c', ratio(A, C), 82); json.dump(Y, open(OUT + '/yard.json', 'w'), separators=(',', ':'))
