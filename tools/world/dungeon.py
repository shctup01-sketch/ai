# A dungeon handed over as one floor picture, cut pieces and a table (던전 자료.json) becomes blocks of the game's world.
#   python tools/world/dungeon.py <config.json> <bundle folder>    writes into rpg/world (a rerun replaces what this dungeon wrote before)
#     --look a.png    also paints the whole of it flat, and once more with the shut cells over it (a_칸.png)
#     --art folder    where the game's own pictures are, if rpg/ of this checkout has not got them (the flame)
# The config is described in DUNGEON.md. Nothing here makes a way in: portals are written by hand, when the place is to be open.
import functools, hashlib, json, math, os, re, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from groundblock import Cells, ROCK, check

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(os.path.join(HERE, '../../rpg/world'))
B, N, SP = 256, 512, math.sin(0.5)          # a block, its cells, the slant every picture is made at (the page: PITCH)
SHUT, OUT = 1, 3                            # red channel: shut; shut and outside the floor


def load(f):
    with open(f, encoding='utf8') as h: return json.load(h)


def save(f, j):
    with open(f, 'w', encoding='utf8', newline='') as h: json.dump(j, h, ensure_ascii=False, separators=(',', ':'))


def inside(poly, x, z):
    c = np.zeros(x.shape, bool); n = len(poly)
    for i in range(n):
        (x0, z0), (x1, z1) = poly[i], poly[i - 1]
        if z0 == z1: continue
        c ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0)
    return c


def grow(a, r):                              # a mask spread by r cells (a round brush)
    o = a.copy(); n = int(math.ceil(r))
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            if (i or j) and i * i + j * j <= r * r:
                s = np.zeros_like(a); s[max(0, j):a.shape[0] + min(0, j), max(0, i):a.shape[1] + min(0, i)] = a[max(0, -j):a.shape[0] + min(0, -j), max(0, -i):a.shape[1] + min(0, -i)]; o |= s
    return o


def crumbs(a):                               # a few points left over from another piece, far from the thing itself, make its picture as wide as the scene: gone
    c = np.flatnonzero(np.diff(np.r_[0, (a[..., 3] > 0).any(0), 0])); g = [[c[0], c[1]]] if len(c) else []
    for s, e in zip(c[2::2], c[3::2]):
        if s - g[-1][1] > 40: g.append([s, e])
        else: g[-1][1] = e
    for s, e in g:
        if e - s < 9 and len(g) > 1: a[:, s:e] = 0
    return a


def flood(open_, seeds):
    seen = np.zeros_like(open_); st = [s for s in seeds if open_[s]]
    for s in st: seen[s] = 1
    while st:
        j, i = st.pop()
        for q in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
            if 0 <= q[0] < open_.shape[0] and 0 <= q[1] < open_.shape[1] and open_[q] and not seen[q]: seen[q] = 1; st.append(q)
    return seen


def one_floor(D, C, pic, K):                 # the floor told as a list of pictures lying side by side, black where there is none: one picture, open where it is black, fading out in the ways beyond its doors ('문 밖')
    L = D['바닥']; x0, y0 = min(e['왼쪽 위(점)'][0] for e in L), min(e['왼쪽 위(점)'][1] for e in L); w, h = max(e['왼쪽 위(점)'][0] + e['크기'][0] for e in L) - x0, max(e['왼쪽 위(점)'][1] + e['크기'][1] for e in L) - y0; im = Image.new('RGBA', (w, h))
    for e in L: im.paste(pic(e['그림']), (e['왼쪽 위(점)'][0] - x0, e['왼쪽 위(점)'][1] - y0))
    a = np.array(im).astype(np.float32); z, x = np.mgrid[:h, :w].astype(np.float32); x = (x + 0.5 + x0) / K; z = (z + 0.5 + y0) / K / SP; c = a[..., :3]; lum = c @ np.float32([0.3, 0.59, 0.11]); k = np.ones((h, w), np.float32); up = k.copy(); way = np.zeros((h, w), bool); sill = way.copy()      # sill: between a door and where its way begins, floor whatever '바닥 둘레' says
    for q in C.get('문 밖', []):                # d: how far out of the door. The picture grows dark there by itself: that much of it is made open instead, so it goes over into the ground beneath without a dark band. '벽 쪽' (1, -1): the side where a wall is painted along the way; it is left out, one would walk upon it
        (cx, cz), (ox, oz), half, (d0, d1) = q['자리'], q['밖'], q['폭'] / 2 + 5, q['흐림']; d = (x - cx) * ox + (z - cz) * oz; t = (z - cz) * ox - (x - cx) * oz; e = np.clip((q['폭'] / 2 + 0.8 - t * q.get('벽 쪽', 0)) / 0.8, 0, 1) if '벽 쪽' in q else 1; t = np.abs(t); u = np.clip((d - d0) / (d1 - d0), 0, 1); m = (d > q.get('부터', 0.9)) & (t < half) & ~way; k[m] = ((1 - u * u * (3 - 2 * u)) * e)[m]; way |= m; sill |= (d > 0) & (d <= q.get('부터', 0.9)) & (t < q['폭'] / 2)
        lane = m & (t < q['폭'] * 0.35); at = np.arange(0.5, d1 + 1, 0.5); tone = np.array([lum[lane & (np.abs(d - v) < 0.5)].mean() if (lane & (np.abs(d - v) < 0.5)).any() else 0 for v in at + 0.5])      # how dark it is there, step by step: lifted to the tone of the floor it goes over into, the page darkens both alike
        v = np.clip((d[m] - 0.9) / 0.6, 0, 1); up[m] = 1 + (np.clip(q.get('밝기', 48) / np.maximum(np.interp(d[m], at + 0.5, tone), 1), 1, 3) - 1) * v * v * (3 - 2 * v)
    blur = lambda m, r: np.asarray(Image.fromarray(m.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)
    rim = np.asarray(Image.fromarray(((lum * up > 8) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.MinFilter(25)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255      # its own dark rim left out
    seen = blur(lum * 8, 14) / 8; full = np.clip(seen / (3 + 9 * (1 - k)), 0, 1); k = np.where(way, k * full * full * (3 - 2 * full) * rim, inside(C['바닥 둘레'], x, z) | sill if C.get('바닥 둘레') else 1)      # nothing of it where it is all black
    a[..., :3] = np.where(way[..., None], np.minimum(c * up[..., None], 255), c); a[..., 3] = k * 255; return Image.fromarray((a + 0.5).clip(0, 255).astype(np.uint8)), [x0, y0]


def squares(D, src, over=4):                 # the floor told as pictures of any size ('바닥': where each lies, '왼쪽 위(점)', and how large it is, '크기'; nothing else is asked of them, no common grid). Each is a file of its own. It is carried on
    L = D['바닥']; R = [(*e['왼쪽 위(점)'], *e['크기']) for e in L]; kept = {}      # under what lies to its right and below by a few points, whoever's they are, so that no line shows between two of them at any size. Where there is no picture it is black
    if len({os.path.basename(e['그림']) for e in L}) < len(L): sys.exit('바닥: 같은 이름의 그림이 두 번 적혀 있습니다')

    def load_(i):
        if L[i]['그림'] in D.get('고친 바닥', {}): return D['고친 바닥'][L[i]['그림']]
        if i not in kept:
            kept[i] = np.array(Image.open(os.path.join(src, L[i]['그림'])).convert('RGB')); h, w = kept[i].shape[:2]
            if (w, h) != R[i][2:]: sys.exit(f"바닥 {L[i]['그림']}: 적힌 크기 {R[i][2:]}와 그림 크기 {(w, h)}가 다릅니다")
            if len(kept) > 12: del kept[next(iter(kept))]
        return kept[i]
    for i, (x, y, w, h) in enumerate(R):
        b = np.zeros((h + over, w + over, 3), np.uint8); right = below = 0
        for k, (u, v, p, q) in enumerate(R):
            x0, y0, x1, y1 = max(x, u), max(y, v), min(x + w + over, u + p), min(y + h + over, v + q)
            if k == i or x0 >= x1 or y0 >= y1: continue
            b[y0 - y:y1 - y, x0 - x:x1 - x] = load_(k)[y0 - v:y1 - v, x0 - u:x1 - u]; right |= x1 > x + w and y0 < y + h; below |= y1 > y + h and x0 < x + w
        b[:h, :w] = load_(i); yield L[i], b[:h + (over if below else 0), :w + (over if right else 0)]      # (nothing is carried on where the floor ends)


def light_at(D, C, K, X, Y):                 # how bright the page makes a point of the floor (X, Y: points of the bundle), fires at rest: the ground tone and every pool of light, as drawLight in rpg/index.html adds them up, never beyond one and a half
    f = np.zeros((*X.shape, 3)) + np.array(C.get('바탕빛') or D['바탕빛 amb']); st = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1))
    for e in D['화로'] + D.get('불꽃 없는 빛', []):
        r, _, *col, much = e['lt'][:6]; q = np.hypot(X / K - e['자리'][0], Y / K / SP - e['자리'][1]) / (r * 1.2); v = np.where(q < 2.3, st((2.3 - q) / 2) / (1 + 2.25 * q * q), 0); f += v[..., None] * np.array(col) / 255 * much
    m = f.max(2, keepdims=True); return np.where(m > 1, f * (1.5 - 0.5 * np.exp((1 - m) * 2)) / np.maximum(m, 1e-6), f)




def heal(fa, fX, fY, Q, K):                  # the floor is black under every thing that was cut out of it. Where one of them is left out, that place gets the floor of a place near by in the same picture: the one whose stones go on best at the edge
    h, w = fa.shape[:2]; big = Image.new('L', (w, h)); ImageDraw.Draw(big).polygon([(x * K - fX, z * K * SP - fY) for x, z in Q], fill=255); big = np.asarray(big.filter(ImageFilter.MaxFilter(25))) > 0; y, x = np.nonzero(big); y0, y1, x0, x1 = y.min() - 14, y.max() + 15, x.min() - 14, x.max() + 15
    lum = np.asarray(Image.fromarray(fa[..., :3]).convert('L').filter(ImageFilter.BoxBlur(2)), np.float32); hole = grow(big & (lum < 13), 3)[y0:y1, x0:x1]; all_ = grow(hole, 9); ring = all_ & ~hole & (lum[y0:y1, x0:x1] > 16); a = fa[..., :3].astype(np.float32); here = a[y0:y1, x0:x1]; best = None
    for dy in range(-160, 241, 3):
        for dx in range(-320, 321, 3):
            u, v = y0 + dy, x0 + dx
            if abs(dx) + abs(dy) < 60 or u < 0 or v < 0 or u + y1 - y0 > h or v + x1 - x0 > w: continue
            if (lum[u:u + y1 - y0, v:v + x1 - x0][all_] < 16).any(): continue
            t = a[u:u + y1 - y0, v:v + x1 - x0]; g = here[ring].mean() / t[ring].mean(); e = np.abs(t[ring] * g - here[ring]).mean()
            if best is None or e < best[0]: best = (e, t * g)
    if best is None: sys.exit('바닥 메움: 가져올 바닥이 가까이에 없습니다')
    m = np.asarray(Image.fromarray((grow(hole, 2) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255; fa[y0:y1, x0:x1, :3] = (here * (1 - m) + best[1] * m).clip(0, 255).round(); fa[y0:y1, x0:x1, 3] = np.maximum(fa[y0:y1, x0:x1, 3], m[..., 0] * np.percentile(fa[y0:y1, x0:x1, 3][ring], 90)); return int(hole.sum())


def under(D, src, K, names):                 # the floor goes on under the pieces of wall whose name begins so ("발밑 바닥": those with a doorway, which grow so thin in the game that the black under them would show): each shape they shut (heal, above). The floor in squares; those that change are in D['고친 바닥']
    T = D['바닥']; F = D['고친 바닥'] = {}; n = 0
    for q in D.get('그림 없이 막는 자리', []):
        if not q['이름'].startswith(tuple(names)): continue
        X = [round(p[0] * K) for p in q['막는자리']]; Y = [round(p[1] * K * SP) for p in q['막는자리']]; x0, y0, x1, y1 = min(X) - 380, min(Y) - 280, max(X) + 380, max(Y) + 320; a = np.zeros((y1 - y0, x1 - x0, 4), np.uint8); a[..., 3] = 255; on = []
        for e in T:
            (u, v), (w, h) = e['왼쪽 위(점)'], e['크기']; b = max(u, x0), max(v, y0), min(u + w, x1), min(v + h, y1)
            if b[0] >= b[2] or b[1] >= b[3]: continue
            f = e['그림']; t = F.get(f); t = np.array(Image.open(os.path.join(src, f)).convert('RGB')) if t is None else t; a[b[1] - y0:b[3] - y0, b[0] - x0:b[2] - x0, :3] = t[b[1] - v:b[3] - v, b[0] - u:b[2] - u]; on.append((f, t, b, u, v))
        was = a.copy(); G = lambda m, *f: functools.reduce(lambda i, k: i.filter(k), f, Image.fromarray((m * 255).astype(np.uint8)))
        P = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(P).polygon([(p[0] * K - x0, p[1] * K * SP - y0) for p in q['막는자리']], fill=255); P = np.asarray(P) > 0; dark = np.asarray(Image.fromarray(was[..., :3]).convert('L')) < 13
        if (P & dark).sum() < 60 or (grow(P, 12) & ~dark).sum() < 200: continue      # nothing black there, or no floor about it
        n += heal(a, x0, y0, q['막는자리'], K); out = np.asarray(G(dark & ~grow(P, 2), ImageFilter.MinFilter(31), ImageFilter.MaxFilter(31), ImageFilter.MaxFilter(15))) > 0      # the black beyond the walls stays what it is: what is laid there ends with the wall
        m = np.asarray(G(out & dark & ~grow(P, 2), ImageFilter.GaussianBlur(2)), np.float32)[..., None] / 255; a[..., :3] = (a[..., :3] * (1 - m) + was[..., :3] * m).round()
        for f, t, b, u, v in on:
            i = np.s_[b[1] - y0:b[3] - y0, b[0] - x0:b[2] - x0]
            if (a[i] != was[i]).any(): t[b[1] - v:b[3] - v, b[0] - u:b[2] - u] = a[i][..., :3]; F[f] = t
    print(f'발밑 바닥: {n}점, 그림 {len(F)}장'); return F


def tidy(p, L):                           # and the pictures behind it end there in small black spots under their foot (what the cut left of it): gone, wherever they are dark and thinner than nine points, all of them taken together
    X, Y = p['왼쪽 위(점)']; w, h = p['im'].size; m = 24; W_, H_ = w + 2 * m, h + 2 * m; near = [q for q in L if q['X'] < X + w + m and q['X'] + q['im'].width > X - m and q['Y'] < Y + h + m and q['Y'] + q['im'].height > Y - m]; al = Image.new('L', (W_, H_)); n = 0
    for q in near: t = Image.new('L', (W_, H_)); t.paste(q['im'].getchannel('A'), (q['X'] - X + m, q['Y'] - Y + m)); al = Image.fromarray(np.maximum(np.asarray(al), np.asarray(t)))
    a = np.asarray(al) > 8; thin = a & ~(np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))) > 0); at = np.zeros((H_, W_), bool); at[m:-m, m:-m] = np.asarray(p['im'].getchannel('A').filter(ImageFilter.MaxFilter(9))) > 0
    for q in near:
        b = np.array(q['im']); i, j = q['X'] - X + m, q['Y'] - Y + m; x0, y0, x1, y1 = max(0, -i), max(0, -j), min(b.shape[1], W_ - i), min(b.shape[0], H_ - j); c = b[y0:y1, x0:x1]; go = (thin & at)[y0 + j:y1 + j, x0 + i:x1 + i] & (c[..., :3].max(2) < 18) & (c[..., 3] > 0)
        if go.any(): c[..., 3][go] = 0; n += int(go.sum()); q['im'] = Image.fromarray(b)
    return n


def cast(p, fires, K, dark=0.85, soft=4.5):   # the shadow a thing throws on the floor: its own outline (its picture), laid down away from the fire nearest to it (x, z, height), and the dark close about its feet (the lowest fifth of the picture). Half the size it is shown at.
    k = K / 2; x, z = [sum(v[i] for v in p['q']) / len(p['q']) for i in (0, 1)]; f = min(fires, key=lambda q: math.hypot(q[0] - x, q[1] - z)); d = math.hypot(f[0] - x, f[1] - z); u = ((x - f[0]) / d, (z - f[1]) / d)
    a = np.asarray(p['im'].getchannel('A'), np.float32) / 255; by = z * K * SP; bx = x * K; R = 5.0; w, h = int(2 * R * k), int(2 * R * k * SP); X0, Y0 = round(x * K - R * K), round(z * K * SP - R * K * SP)
    gy, gx = np.mgrid[:h, :w]; rx, rz = (X0 + (gx + 0.5) * 2) / K - x, (Y0 + (gy + 0.5) * 2) / K / SP - z; s = rx * u[0] + rz * u[1]; v = (-rx * u[1] + rz * u[0]) * d / np.maximum(d + s, 0.1); up = f[2] * s / np.maximum(d + s, 0.1)
    i, j = np.round(bx + v * K - p['X']).astype(int), np.round(by - up * K * math.cos(0.5) - p['Y']).astype(int); m = np.where((s > 0) & (i >= 0) & (i < a.shape[1]) & (j >= 0) & (j < a.shape[0]), a[np.clip(j, 0, a.shape[0] - 1), np.clip(i, 0, a.shape[1] - 1)], 0)
    blur = lambda q, r: np.asarray(Image.fromarray((q * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255; near, wide = blur(m, 0.04 * k), blur(m, 0.16 * k); t = np.clip(s / soft, 0, 1); m = (near * (1 - t) + wide * t) * np.exp(-np.maximum(s, 0) / soft)
    e = a.copy(); e[:int(a.shape[0] * 0.8)] = 0; feet = Image.new('L', (w * 2, h * 2)); feet.paste(Image.fromarray((e * 255).astype(np.uint8)), (p['X'] - X0, p['Y'] - Y0 + 2)); feet = np.asarray(feet.resize((w, h), Image.BOX), np.float32) / 255
    foot = Image.new('L', (w, h)); ImageDraw.Draw(foot).polygon([((q[0] * K - X0) / 2, (q[1] * K * SP - Y0) / 2) for q in p['q']], fill=255); m = np.maximum(m * dark, np.maximum(np.minimum(blur(feet, 0.09 * k) * 1.8, 0.85), blur(np.asarray(foot) / 255.0, 0.2 * k) * 0.62)); m[m < 0.012] = 0
    o = np.zeros((h, w, 4), np.uint8); o[..., 3] = (m * 255).round(); return o, X0, Y0, None


def main():
    cf = sys.argv[1]; C = load(cf); src = sys.argv[2]; D = load(os.path.join(src, C.get('자료', '던전 자료.json'))); K = D['점_한미터']; ID = C['이름표']
    look = sys.argv[sys.argv.index('--look') + 1] if '--look' in sys.argv else None
    for q in C.get('더할 비친 빛', []):         # the wet places of a bundle that lies inside this one: its 0, 0 is at this point of it
        wet = '젖은 자리의 비친 빛(더하기)'; D[wet] = D.get(wet, []) + [{**{k: v for k, v in e.items() if k != '화로'}, '그림': os.path.join('..', q['묶음'], e['그림']), '왼쪽 위(점)': [e['왼쪽 위(점)'][0] + q['점'][0], e['왼쪽 위(점)'][1] + q['점'][1]]} for e in load(os.path.join(src, '..', q['묶음'], '던전 자료.json')).get(wet, [])]
    if C.get('불 자리로 짝'):                 # many bowls and torches of the same name: each fire is that of the nearest piece of its kind, and the two are told by its number in the list ("돌화로_12"). '꺼 둘 불': those numbers stay cold, the piece stands
        kind = lambda n: re.sub(r'[ _]\d+$', '', n); free = [p for p in D['조각'] if kind(p['이름']) in {kind(e['이름']) for e in D['화로']}]
        for i, e in enumerate(D['화로']):
            p = min((p for p in free if kind(p['이름']) == kind(e['이름'])), key=lambda p: math.hypot(p['x'] - e['자리'][0], p['z'] - e['자리'][1]), default=None)
            if p is None or math.hypot(p['x'] - e['자리'][0], p['z'] - e['자리'][1]) > 0.9: sys.exit(f"불 {e['이름']} {e['자리']}: 그 자리에 조각이 없습니다")
            free.remove(p); p['이름'] = e['이름'] = f"{kind(e['이름'])}_{i}"
        for p in free: p['이름'] = kind(p['이름'])
        wet, cold = '젖은 자리의 비친 빛(더하기)', set(C.get('꺼 둘 불', []))

        def whose(e):                       # the fire a light on the floor comes from: the one nearest to its middle (the numbers in the lists are counted in more than one way)
            a = np.array(Image.open(os.path.join(src, e['그림'])).convert('RGB')).max(2).astype(float); X, Y = e['왼쪽 위(점)']; v, u = np.mgrid[:a.shape[0], :a.shape[1]]; s = a.sum() or 1; x, z = (X + (u * a).sum() / s) / D['점_한미터'], (Y + (v * a).sum() / s) / D['점_한미터'] / D['깊이_배율']
            return min(range(len(D['화로'])), key=lambda i: math.hypot(D['화로'][i]['자리'][0] - x, D['화로'][i]['자리'][1] - z))
        D[wet] = [e for e in D.get(wet, []) if whose(e) not in cold]      # none under a bowl that is cold
        D['화로'] = [e for i, e in enumerate(D['화로']) if i not in cold]
    bi0, bj0 = C['블록']; ox, oz = bi0 * B + C.get('가운데', [128, 128])[0], bj0 * B + C.get('가운데', [128, 128])[1]
    pic = lambda n: Image.open(os.path.join(src, n)).convert('RGBA')
    # ---- where every picture lies, on whole points of the bundle (0, 0: the middle of the scene)
    L = []; off = set(C.get('빼기', [])); miss = off - {p['그림'] for p in D['조각']}
    if miss: sys.exit(f'빼기에 적은 그림이 자료에 없습니다: {sorted(miss)}')
    for p in D['조각']:
        if p['그림'] in off: continue      # left out: what stands where a building was set down
        im = pic(os.path.join('조각', p['그림'])); X, Y = p.get('왼쪽 위(점)') or (round(p['x'] * K + p['밀기'][0]), round(p['z'] * K * SP + p['밀기'][1] + C.get('세로 맞춤', 0.34)))
        if not p.get('맨밑'): im = Image.fromarray(crumbs(np.array(im)))
        L.append(dict(im=im, X=X, Y=Y, x=p['x'], z=p['z'], n=p['이름'], q=p.get('막는자리') or None, low=p.get('맨밑'), f=p['그림'], at=(X, Y), thin=p.get('비쳐 보임')))
    for p in L:
        if p['q'] and isinstance(p['q'][0][0], list): p['qs'] = p['q']; p['q'] = [v for q in p['qs'] for v in q]      # told as a list of shapes
    if C.get('번호 차례') == 1: L.sort(key=lambda p: p['f'])          # the pieces are numbered in the order they were cut, a wall's strips from left to right: told by depth, the strips of two walls lie between each other
    if C.get('바닥 메움'): [tidy({**p, 'im': pic(os.path.join('조각', p['그림']))}, L) for p in D['조각'] if p['그림'] in off]
    # ---- buildings handed over as bundles of their own (GROUND.md, 건물 묶음), each set down on whole points of this one
    shades, glows = [], {}
    for bn, H in enumerate(C.get('건물 묶음', [])):
        hs = os.path.join(src, H['곳']); E = load(os.path.join(hs, H.get('자료', '집 자료.json'))); PX, PY = round(H['자리'][0] * K), round(H['자리'][1] * K * SP); hx, hz = PX / K, PY / K / SP
        if E['점_한미터'] != K: sys.exit('건물의 점 크기가 다릅니다: ' + H['곳'])
        for p in E['조각']:
            X, Y = p['왼쪽 위(점)']; qs = [[[u + hx, v + hz] for u, v in q] for q in p.get('막는자리들') or [p.get('막는자리')] if q]; g = p.get('묶음') and f'{bn}|{p["묶음"]}'
            L.append(dict(im=Image.open(os.path.join(hs, '조각', p['그림'])).convert('RGBA'), X=X + PX, Y=Y + PY, x=p['x'] + hx, z=p['z'] + hz, n=p['이름'], q=qs[0] if qs else None, qs=qs, low=p.get('맨밑'), f=p['그림'], at=(X + PX, Y + PY), g=g, fd=p.get('옅어짐')))
            if '그늘' in p: e = p['그늘']; shades.append((np.array(Image.open(os.path.join(hs, '그늘', e['그림'])).convert('RGBA')), e['왼쪽 위(점)'][0] + PX, e['왼쪽 위(점)'][1] + PY, e['크기']))
            if '빛' in p: e = p['빛']; glows[g] = (np.array(Image.open(os.path.join(hs, '빛', e['그림'])).convert('RGBA')), e['왼쪽 위(점)'][0] + PX, e['왼쪽 위(점)'][1] + PY, H)
    tiled = isinstance(D['바닥'], list) and len({e['왼쪽 위(점)'][1] for e in D['바닥']}) > 1       # a whole floor of a dungeon, cut into squares
    if tiled:
        x0, y0, x1, y1 = (f(e['왼쪽 위(점)'][i % 2] + (e['크기'][i % 2] if i > 1 else 0) for e in D['바닥']) for i, f in enumerate((min, min, max, max))); TILES = D['바닥']; D['바닥'] = {'왼쪽 위(점)': [x0, y0], 'im': Image.new('RGBA', (1, 1) if C.get('조각만') else (x1 - x0, y1 - y0))}
        if not C.get('조각만'): [D['바닥']['im'].paste(pic(e['그림']), (e['왼쪽 위(점)'][0] - x0, e['왼쪽 위(점)'][1] - y0)) for e in TILES]
    elif isinstance(D['바닥'], list): floor1, at1 = one_floor(D, C, pic, K); D['바닥'] = {'그림': D['바닥'][0]['그림'], '왼쪽 위(점)': at1, 'im': floor1}
    fl = D['바닥']; gore = D.get('핏자국(뺄 수 있음)'); fw0, fh0 = fl['im'].size if 'im' in fl else Image.open(os.path.join(src, fl['그림'])).size; walk = [*fl['왼쪽 위(점)'], fw0, fh0]; fl = D.get(C.get('바닥 자료'), fl)   # walk: the ground one may tread. '바닥 자료': a wider picture of the same floor, so that no black shows at its edge
    floor = fl['im'] if 'im' in fl else pic(gore['바닥'] if gore else fl['그림']); fX, fY = fl['왼쪽 위(점)']
    if C.get('그늘 지울 곳'):                 # the shade of what was left out is baked into the floor: there the floor without any shade is taken (as large as D['바닥'])
        q = np.array(pic(C['그늘 없는 바닥'])).astype(float); a = np.array(floor); i, j = walk[0] - fX, walk[1] - fY; b = a[j:j + fh0, i:i + fw0].astype(float); soft = 0.7
        if q.shape != b.shape: sys.exit('그늘 없는 바닥의 크기가 바닥과 다릅니다')
        gx = (np.arange(fw0) + walk[0]) / K; gz = (np.arange(fh0) + walk[1]) / K / SP; w = np.zeros(b.shape[:2]); ramp = lambda v, m0, m1: np.clip(np.minimum(v - m0, m1 - v) / soft + 1, 0, 1)
        for x0, z0, x1, z1 in C['그늘 지울 곳']: w = np.maximum(w, ramp(gz, z0, z1)[:, None] * ramp(gx, x0, x1)[None])
        a[j:j + fh0, i:i + fw0, :3] = (b + (q - b) * w[..., None])[..., :3].round(); floor = Image.fromarray(a)
    if C.get('바닥 메움') and off:
        a = np.array(floor); [heal(a, fX, fY, q, K) for p in D['조각'] if p['그림'] in off for q in p.get('막는자리') or []]; floor = Image.fromarray(a)
    # ---- a wall cut into strips is one picture again, each strip with its own depth: a fifth of the props. Round a corner another one begins: its feet are told as one straight shape
    runs, used = [], set(); JOIN = set(C.get('벽', [])) | set(C.get('이을 것', []))      # '이을 것': things cut into strips that are no walls
    if C.get('번호 차례') == 2:                # told by depth, and one picture may stand in many places: the strips of a wall are looked for by its name, each the next one to the right
        num = lambda p: int(re.findall(r'\d+', p['f'])[-1 if re.search(r'_\d+\.\w+$', p['f']) else 0]) if re.search(r'\d', p['f']) else 0; by = {}; M = []
        for p in L: by.setdefault(p['n'], []).append(p)
        for n, G in by.items():
            G.sort(key=lambda p: (p['x'], num(p)))
            while G:
                p = G.pop(0); M.append(p)
                while (T := [q for q in G if 0 < q['x'] - p['x'] < 1.3 and abs(q['z'] - p['z']) < 1.3]): q = min(T, key=lambda q: (num(q) != num(p) + 1, q['x'] - p['x'] + abs(q['z'] - p['z']))); G.remove(q); M.append(q); p = q
        L = M; JOIN |= set(by)
    for i, p in enumerate(L):
        if i in used or p['low'] or not np.array(p['im'])[..., 3].any(): continue
        r = [p]; used.add(i); q = i + 1
        while p.get('g') and q < len(L) and L[q].get('g') == p['g'] and not L[q]['low']: r.append(L[q]); used.add(q); q += 1      # one building is one picture, whatever way its foot turns
        while not p.get('g') and q < len(L) and not L[q].get('g') and L[q]['n'] == p['n'] and p['n'] in JOIN and not L[q]['low'] and len(r) < 24 and L[q]['x'] > r[-1]['x'] and L[q]['x'] - r[-1]['x'] < 1.3 and abs(L[q]['z'] - r[-1]['z']) < 1.3 \
                and (len(r) < 2 or abs(L[q]['z'] - r[-1]['z']) < 0.05 or (L[q]['z'] > r[-1]['z']) == (r[-1]['z'] > r[0]['z'])):
            r.append(L[q]); used.add(q); q += 1
        for m, p in enumerate(r): p['run'] = len(runs); a = np.pad(np.array(p['im']), ((3, 3), (3, 3), (0, 0))); p['a'] = a; p['X'] -= 3; p['Y'] -= 3; p['cut'] = p['X'] + 3
        runs.append(r)
    # ---- a wall whose foot is told apart from its picture ('그림 없이 막는 자리', by the same name): each foot goes to the nearest of the walls of that name
    for q in D.get('그림 없이 막는 자리', []) if C.get('벽 발치') else []:
        m = lambda P: sum(v[0] for v in P) / len(P); near = min((r for r in runs if r[0]['n'] == q['이름']), key=lambda r: abs(sum(p['x'] for p in r) / len(r) - m(q['막는자리'])), default=None)
        if near: near[0].setdefault('qs', []).append(q['막는자리']); near[0]['q'] = [v for s2 in near[0]['qs'] for v in s2]
    # ---- the pieces were cut out of one picture, so along the edge between two of them each has only a part of a point: the black below showed there as a dark hairline.
    # The one behind is carried on three points under what stands in front of it (never where nothing does). Strips of one wall need none of it: put together, their parts of a point make a whole one
    stand = [p for r in runs for p in r]; box = np.array([[p['X'], p['Y'], p['X'] + p['a'].shape[1], p['Y'] + p['a'].shape[0], p['z'], p['run']] for p in stand]).reshape(-1, 6)
    for p, (x0_, y0_, x1_, y1_, z_, run_) in zip(stand, box):
        a = p['a'].copy(); H, V = a.shape[:2]; f = np.zeros((H, V), np.uint8)
        for o in (stand[j] for j in np.nonzero((box[:, 0] < x1_) & (box[:, 1] < y1_) & (box[:, 2] > x0_) & (box[:, 3] > y0_) & (box[:, 4] > z_) & (box[:, 5] != run_))[0]):
            t, l = o['Y'] - p['Y'], o['X'] - p['X']
            oh, ow = o['a'].shape[:2]; t0, t1, l0, l1 = max(0, t), min(H, t + oh), max(0, l), min(V, l + ow)
            if t1 > t0 and l1 > l0: np.maximum(f[t0:t1, l0:l1], o['a'][t0 - t:t1 - t, l0 - l:l1 - l, 3], out=f[t0:t1, l0:l1])
        c = a[..., :3].astype(float); al = a[..., 3] > 250; more = np.zeros((H, V), bool)
        for _ in range(3):
            s = np.zeros((H, V, 3)); k = np.zeros((H, V))
            for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                m = np.roll(al, (dj, di), (0, 1)); s += np.roll(c, (dj, di), (0, 1)) * m[..., None]; k += m
            new = ~al & (k > 0) & (f > 0); c[new] = s[new] / k[new][:, None]; al |= new; more |= new
        p['more'], p['c'] = more, c[more]          # of the carried points alone

    def join(r):                             # one picture of the strips: every point keeps its own colour, and what was carried on only fills what is still open
        X, Y = min(p['X'] for p in r), min(p['Y'] for p in r); w, h = max(p['X'] + p['a'].shape[1] for p in r) - X, max(p['Y'] + p['a'].shape[0] for p in r) - Y; C3, A, M, E = np.zeros((h, w, 3)), np.zeros((h, w)), np.zeros((h, w, 3)), np.zeros((h, w), bool)
        for p in sorted(r, key=lambda p: p['z']):
            v = (slice(p['Y'] - Y, p['Y'] - Y + p['a'].shape[0]), slice(p['X'] - X, p['X'] - X + p['a'].shape[1])); k = p['a'][..., 3] / 255; was = np.minimum(A[v], 1 - k); C3[v] = C3[v] * was[..., None] + p['a'][..., :3] * k[..., None]; A[v] = was + k
            C3[v] /= np.maximum(A[v], 1e-6)[..., None]; M[v][p['more']] = p['c']; E[v][p['more']] = True
        C3 = np.where(E[..., None], C3 * A[..., None] + M * (1 - A[..., None]), C3); A = np.where(E, 1, A); a = np.dstack([C3, A * 255]); a = (a + 0.5).clip(0, 255).astype(np.uint8); ys, xs = np.nonzero(a[..., 3]); t, l = ys.min(), xs.min()
        return a[t:ys.max() + 1, l:xs.max() + 1], X + int(l), Y + int(t)
    J = load(os.path.join(W, 'props.json')); old = [k for k, v in J['props'].items() if v.get('dg') == ID]; p0 = min((J['props'][k]['s'][0] for k in old), default=J['pages'])
    if old and max(v['s'][0] for v in J['props'].values() if v.get('dg') != ID) >= p0: sys.exit('다른 던전의 그림이 뒤에 있습니다. 뒤에 넣은 것부터 다시 넣으세요')
    if old and list(J['props'])[-len(old):] != old: sys.exit('이 던전의 물건이 맨 뒤에 있지 않습니다')
    for k in old: del J['props'][k]
    J['ph'] = J['ph'][:p0]; PR, PICS, PLACE = J['props'], [], []; ONE = {}                    # ONE: a picture that is there already is not kept a second time
    lt = C.get('불빛') or D.get('화로 lt 고침') or D.get('화로 lt')

    def add(name, a, X, Y, x, z, **o):       # X, Y: the picture's corner, points; x, z: where it stands, m. A place is kept to a sixteenth of a metre: what that loses goes into the picture's own offset
        x16, z16 = round((ox + x) * 16) / 16 - ox, round((oz + z) * 16) / 16 - oz; n = f'{ID}_{name}'
        PR[n] = dict(b=n if o.pop('own', 0) else f'{ID}_{name.split("_")[0]}', c=o.pop('c', 'stone'), s=[0, 0, 0, a.shape[1], a.shape[0], round(X - x16 * K, 2), round(Y - z16 * K * SP, 2)], t=round(o.pop('t', 0), 2), ppm=K, jit=0, dg=ID, **o)
        k = (a.shape, hashlib.sha1(a.tobytes()).digest()); q = ONE.setdefault(k, n)
        if q == n: PICS.append((n, a))
        else: PR[n]['of'] = q
        return n, x16, z16

    def place(q): PLACE.append(q)

    # ---- the light of its windows, lanterns and hearth: a picture laid over the building by adding, in upright pieces with the depth of what they lie on ("gw"), and a pool of light for each flame in it ("lts")
    def glow(n, r, G, x16, z16):
        a, X, Y, H = G; z0 = round((oz + z16) * 16) / 16 - oz; P2 = []
        for m, p in enumerate(r):
            e0 = -1e9 if not m else p['X'] + 3; e1 = 1e9 if m + 1 == len(r) else r[m + 1]['X'] + 3; u0, u1 = int(max(0, e0 - X)), int(min(a.shape[1], e1 - X))
            if u1 <= u0 or a[:, u0:u1, 3].max() < 6: continue
            if P2 and P2[-1][1] == u0 and abs(P2[-1][2] - p['z']) < 0.3: P2[-1][1] = u1; P2[-1][2] = max(P2[-1][2], p['z'])
            else: P2.append([u0, u1, p['z']])
        PR[f'{n}_glow'] = dict(b=f'{ID}_glow', c='stone', s=[0, 0, 0, a.shape[1], a.shape[0], 0, 0], t=0, ppm=K, jit=0, dg=ID); PICS.append((f'{n}_glow', a))
        PR[n]['gw'] = dict(of=f'{n}_glow', at=[round(X - x16 * K, 2), round(Y - z16 * K * SP, 2)], st=[[u, v, round(z - z0, 3)] for u, v, z in P2], d=H.get('낮 빛', 0.12), nt=H.get('밤 세기', 1.35)); fl = H.get('일렁임')
        if fl: PR[n]['gw']['fl'] = fl
        v = a[..., :3].max(2) / 255 * (a[..., 3] / 255); hot = np.argwhere(v > 0.72); spots = []; dim = Image.fromarray((v * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(K * 0.3)); dim = np.asarray(dim) / 255.0
        for j, i in hot:                     # the flames themselves: bright points within a metre of each other are one
            for q in spots:
                if abs(q[0] / q[2] - i) < K and abs(q[1] / q[2] - j) < K: q[0] += i; q[1] += j; q[2] += 1; break
            else: spots.append([float(i), float(j), 1])
        LT, WD = H.get('불빛', [3.4, 255, 190, 112, 1.6, 0]), H.get('넓은 불빛', [3, 255, 176, 92, 1.3, 0]); PR[n]['lts'] = []; spots = [(*q, LT) for q in spots if q[2] >= 12 and np.count_nonzero(v[int(q[1] / q[2]) - 5:int(q[1] / q[2]) + 6, int(q[0] / q[2]) - 4:int(q[0] / q[2]) + 5] > 0.72) > 40]      # a lantern's glass is all bright; a coal here and there is not one
        yy, xx = np.mgrid[:v.shape[0], :v.shape[1]]; left = dim.copy()
        for q in spots: left[np.hypot(xx - q[0] / q[2], yy - q[1] / q[2]) < K * 0.9] = 0
        while left.max() > 0.2: j, i = np.unravel_index(left.argmax(), left.shape); spots.append((float(i), float(j), 1, WD)); left[np.hypot(xx - i, yy - j) < K * 1.6] = 0      # a lit window, a hearth: wide and dimmer
        for sx_, sy_, c, LT in spots:
            u, w = X + sx_ / c, Y + sy_ / c; p = min(r, key=lambda p: abs(p['X'] + p['a'].shape[1] / 2 - u)); up = max(0.2, (p['z'] * K * SP - w) / (K * math.cos(0.5))); PR[n]['lts'].append([round(u / K - x16, 2), round(p['z'] + 0.3 - z16, 2), [LT[0], round(up, 2), *LT[1:]]])
    far = min(p['z'] for p in L) - 4
    if tiled:                                # pieces of the ground, each a file of its own ("im"): only those near are held, and they are let go again (GROUND.md)
        for e, a in squares({'바닥': TILES, '고친 바닥': under({**D, '바닥': TILES}, src, K, C['발밑 바닥']) if C.get('발밑 바닥') else {}}, src):
            X, Y = e['왼쪽 위(점)']; n = f"{ID}_{os.path.splitext(os.path.basename(e['그림']))[0].replace('바닥', 'floor')}"; x16, z16 = round((ox + (X + e['크기'][0] / 2) / K) * 16) / 16 - ox, round((oz + (Y + e['크기'][1] / 2) / K / SP) * 16) / 16 - oz; f = f'q_{n}.webp'
            PR[n] = dict(b=f'{ID}_floor', c='floor', s=[0, 0, 0, a.shape[1], a.shape[0], round(X - x16 * K, 2), round(Y - z16 * K * SP, 2)], t=0, ppm=K, jit=0, dg=ID, im=f, gl=1); Image.fromarray(a).save(os.path.join(W, f), 'WEBP', quality=C.get('화질', 92), method=6); place((n, x16, z16))
    fa = np.array(floor); cut = 0 if tiled else max(C.get('바닥 나눔', 1), math.ceil(fa.shape[1] / 4096))      # a phone takes no picture wider than 4096 points: cut there, two points laid over each other so that no line shows
    for i in range(cut): u = fa.shape[1] * i // cut; place(add('floor' + (f'_{i}' if i else ''), fa[:, u:fa.shape[1] * (i + 1) // cut + (2 if i + 1 < cut else 0)], fX + u, fY, 0, max(far, -100), flat=1, c='floor'))
    for i, p in enumerate(p for p in L if p['low']): place(add(f'low_{i}', np.array(p['im']), p['X'], p['Y'], *((p['X'] / K, p['Y'] / K / SP) if tiled else (0, max(far, -100) + 0.25 + i / 8)), flat=1, c='floor'))
    for i, e in enumerate(D.get('젖은 자리의 비친 빛(더하기)', []) if C.get('젖은 빛') else []):      # what shines back from a wet place, added to the floor ("add"). The page lays its light over everything afterwards, so what it will make of it is taken out here; the flicker of the fire stays in
        a = np.array(pic(e['그림']))[..., :3].astype(float); X, Y = e['왼쪽 위(점)']; v, u = np.mgrid[:a.shape[0], :a.shape[1]]; a = (a * C['젖은 빛'] / light_at(D, C, K, X + u + 0.5, Y + v + 0.5)).clip(0, 255); m = a.max(2); m = np.where(m < 2, 0, m); a = np.dstack([a / np.maximum(m, 1)[..., None] * 255, m]).clip(0, 255).round().astype(np.uint8)
        if not tiled: place(add(f'wet_{i}', a, X, Y, 0, max(far, -100) + 0.5 + i / 8, flat=1, c='floor', add=1)); continue
        n = f'{ID}_wet_{i}'; f = f'q_{n}.webp'; h, w = a.shape[:2]; x16, z16 = round((ox + (X + w / 2) / K) * 16) / 16 - ox, round((oz + (Y + h / 2) / K / SP) * 16) / 16 - oz      # as the squares of the ground: each a file of its own, held only while it is near
        PR[n] = dict(b=f'{ID}_wet', c='floor', s=[0, 0, 0, w, h, round(X - x16 * K, 2), round(Y - z16 * K * SP, 2)], t=0, ppm=K, jit=0, dg=ID, im=f, flat=1, add=1); Image.fromarray(a).save(os.path.join(W, f), 'WEBP', quality=90, method=6); place((n, x16, z16))
    SH = C.get('그림자', []); miss = set(SH) - {p['n'] for p in L}
    if miss: sys.exit(f'그림자에 적은 이름이 자료에 없습니다: {sorted(miss)}')
    if SH: shades += [cast(p, [(*e['자리'], e['높이']) for e in D['화로']], K) for p in L if p['n'] in SH and p['q']]
    for i, (a, X, Y, wh) in enumerate(shades):       # half the size it is shown at
        n, x16, z16 = add(f'shade_{i}', a, X, Y, 0, max(far, -100) + 0.125, flat=1, c='floor'); e = PR[n]; e['ppm'] = K / 2; e['s'][5] = round(e['s'][5] / 2, 2); e['s'][6] = round(e['s'][6] / 2, 2); place((n, x16, z16))
    for i, g in enumerate(gore['조각'] if gore else []): place(add(f'gore_{i}', np.array(pic(g['그림'])), *g['왼쪽 위(점)'], (g['왼쪽 위(점)'][0] + g['크기'][0] / 2) / K, max(far, -100) + 1 + i / 8, flat=1, c='floor', gore=1))
    lit = {e['이름']: e for e in D.get('화로', [])}; fires = [tuple(q) for q in D.get('화로 자리', [])] or [tuple(e['자리']) for e in lit.values()];      # lit: bowls told one by one, each with a light of its own; one that is not in the list is out
    FL = C.get('불꽃'); done = 0; bowls, RP = [], []
    for i, r in enumerate(runs):
        a, X, Y = join(r); z = max(p['z'] for p in r); x = r[0]['x']; st = []; RP.append((r, a, X, Y))
        for m, p in enumerate(r):            # a strip reaches to where the next begins
            e = min(a.shape[1], r[m + 1]['cut'] - X) if m + 1 < len(r) else a.shape[1]; b = st[-1][1] if st else 0
            if e > b: st.append([b, e, round(p['z'] - (round((oz + z) * 16) / 16 - oz), 3)])   # (the place itself is kept to a sixteenth of a metre: two things nearly level with each other would change order)
        o = dict(t=max(0.3, (z * K * SP - Y) / (K * math.cos(0.5))), c='gate' if r[0]['n'] == C.get('문', '문') else 'wall' if len(r) > 1 or r[0]['n'] in C.get('벽', []) else C.get('종류', {}).get(r[0]['n'], 'stone'))
        o['st'] = st
        if r[0].get('fd'): o['fd'] = 2                             # a whole building thins out as one
        elif r[0]['n'] in C.get('벽에 걸린 것', []): o['fd'] = 3    # hangs on a wall that thins out, and does so with it
        elif r[0]['n'] in C.get('옅어짐', []) or r[0].get('thin'): o['fd'] = 1         # thins out while one's own character stands behind it
        q = [v for p in r if p['q'] for v in p['q']]; kind = C.get('이름', {}).get(r[0]['n']) or C.get('이름', {}).get(r[0]['n'].split('_')[0], 'thing')
        near = [f for f in fires if math.hypot(f[0] - x, f[1] - z) < 0.9] if (r[0]['n'] in lit if lit else r[0]['n'] == C.get('화로', '화로')) else []
        n, x16, z16 = add(f'{kind}_{i}', a, X, Y, x, z, **o); place((n, x16, z16)); r[0]['prop'] = n
        if q: PR[n]['poly'] = [[round(u - x16, 2), round(v - z16, 2)] for u, v in hull(q)]
        PR[n]['foot'] = [[[round(u - x16, 2), round(v - z16, 2)] for u, v in s2] for p in r for s2 in p.get('qs') or [p['q']] if s2]   # where it meets the ground, piece by piece: a doorway is its two feet (tools/mapcheck)
        if r[0].get('g') in glows: glow(n, r, glows[r[0]['g']], x16, z16)
        if near and lit and (lit[r[0]['n']].get('불꽃', 1) == 0 or r[0]['n'].split('_')[0] in C.get('빛만', [])): PR[n]['lt'] = lit[r[0]['n']]['lt']; done += 1      # "불꽃": 0: its flame is in the picture (a candle) or it has none (a tank that glows): light alone, no flame and no smoke. "빛만": the same for a kind of fire whose small flames stand under "촛불"
        elif near: PR[n]['lt'] = lit[r[0]['n']]['lt'] if lit else lt; PR[n].update({'smk': C['연기']} if C.get('연기') and r[0]['n'].split('_')[0] not in FL.get('갈래', {}) else {}); done += 1; bowls.append((n, x, z, X, Y, a, r[0]['n'].split('_')[0]))
    if FL:                                   # the flames: frames of a sheet the game already has, with a soft shine round them made of the flame itself, blurred
        sh = Image.open(os.path.join(sys.argv[sys.argv.index('--art') + 1] if '--art' in sys.argv else os.path.join(W, '..'), FL['그림'])).convert('RGBA'); fx, fy, fw, fh, col, cnt = FL['칸']

        def frames(tw, th, soft, shine):     # premultiplied pictures of one flame, `soft` points of shine all round
            o = []; pad = math.ceil(soft * 2.2)
            for m in range(cnt):
                f = np.array(sh.crop((fx + m % col * fw, fy + m // col * fh, fx + m % col * fw + fw, fy + m // col * fh + fh)).convert('RGBa').resize((tw, th), Image.LANCZOS)).astype(float) / 255; c, a = f[..., :3], f[..., 3:]
                g = c.sum(2, keepdims=True) / 3; c = (g + (c - g) * FL.get('진하기', 1)) * np.array(FL.get('물들임', [1, 1, 1])); a = np.clip(np.maximum(a * FL.get('짙기', 1), c.max(2, keepdims=True)), 0, 1)
                fade = np.clip((th - np.arange(th) - 0.5) / max(1, th * FL.get('밑 흐림', 0.12)), 0, 1)[:, None, None]; f = np.pad(np.dstack([c * fade, a * fade]).clip(0, 1), ((pad, pad), (pad, pad), (0, 0)))
                lum = Image.fromarray((f[..., :3].max(2) * 255).astype(np.uint8)); glow = np.array(lum.filter(ImageFilter.GaussianBlur(soft))).astype(float)[..., None] / 255 * shine; tone = np.array(FL.get('빛 번짐 색', [255, 176, 96])) / 255
                o.append(np.dstack([f[..., :3] + glow * tone * (1 - f[..., 3:]), f[..., 3:] + glow * (1 - f[..., 3:])]).clip(0, 1))
            return o, pad
        def plain(f): a = f[..., 3:]; return (np.dstack([f[..., :3] / np.maximum(a, 1e-4), a]).clip(0, 1) * 255 + 0.5).astype(np.uint8)
        def burn(n, L2, X, Y, x, z, ms, first):   # one prop, its frames beginning somewhere else and going at another pace each time: no two fires alike
            x16, z16 = round((ox + x) * 16) / 16 - ox, round((oz + z) * 16) / 16 - oz; names = []
            for m in range(len(L2)): q = L2[(m + first) % len(L2)]; e = json.loads(json.dumps(PR[q])); e['s'][5], e['s'][6] = round(X - x16 * K, 2), round(Y - z16 * K * SP, 2); e['of'] = q; PR[f'{n}_f{m}'] = e; names.append(f'{n}_f{m}')
            PR[names[0]]['an'] = names; PR[names[0]]['ant'] = ms; place((names[0], x16, z16))
        def keep(n, fs):
            o = []
            for m, f in enumerate(fs): q = f'{ID}_flame_{n}_{m}'; o.append(q); PR[q] = dict(b=f'{ID}_flame', c='stone', s=[0, 0, 0, f.shape[1], f.shape[0], 0, 0], t=0, ppm=K, jit=0, dg=ID); PICS.append((q, plain(f)))
            return o
        ms = FL.get('한 장', 80); size_ = {}      # '갈래': a kind of fire with a flame of its own size (a torch on a wall)
        for i, k in enumerate(dict.fromkeys(b[6] if b[6] in FL.get('갈래', {}) else '' for b in bowls)):
            F2 = {**FL, **FL.get('갈래', {}).get(k, {})}; tw = round(F2['넓이'] * K); th = round(tw * fh / fw * F2.get('높이', 1)); fs, pad = frames(tw, th, F2.get('빛 번짐', 0.3) * K, F2.get('빛 번짐 세기', 0.3)); m = 'abcdefgh'[i * 2:i * 2 + 2]; size_[k] = F2, tw, th, pad, [keep(m[0], fs), keep(m[1], [f[:, ::-1] for f in fs])]
        for i, (n, x, z, X, Y, a, k) in enumerate(bowls):
            F2, tw, th, pad, both = size_[k if k in size_ else '']; cols = np.nonzero((a[..., 3] > 128)[:max(1, a.shape[0] // F2.get('윗동', 3))].any(0))[0]; cx = X + (cols.min() + cols.max() + 1) / 2 if len(cols) else X + a.shape[1] / 2; top = Y + np.nonzero((a[..., 3] > 128).any(1))[0].min()
            burn(n, both[i % 2], round(cx - tw / 2) - pad, round(top + F2.get('깊이', 0.16) * K - th * F2.get('밑', 0.98)) - pad, cx / K, z + 0.1, ms + (i * 5) % 13 - 6, (i * 5) % cnt)
        CA = C.get('촛불'); tw, th = [max(2, round(v * K)) for v in CA['크기']] if CA else (2, 2); cn = 0; made_ = {}
        if CA: tiny, pad = frames(tw, th, CA.get('빛 번짐', 0.08) * K, CA.get('빛 번짐 세기', 0.5))
        for r, a, X, Y in RP:                 # the candles that are to burn, by the piece's picture and the point their wick is at
            tips = CA and CA['자리'].get(r[0]['f'])
            if not tips: continue
            w, h = math.ceil(max(t[0] for t in tips) - min(t[0] for t in tips)) + tw + pad * 2 + 2, math.ceil(max(t[1] for t in tips) - min(t[1] for t in tips)) + th + pad * 2 + 2; x0, y0 = min(t[0] for t in tips), min(t[1] for t in tips); fs = []
            for m in range(cnt):
                f = np.zeros((h, w, 4))
                for i, t in enumerate(tips): q = tiny[(m * (1 + i % 2) + i * 5) % cnt]; u, v = int(round(t[0] - x0)), int(round(t[1] - y0)); s = f[v:v + q.shape[0], u:u + q.shape[1]]; s[:] = q + s * (1 - q[..., 3:])
                fs.append(f)
            bx, by = r[0]['at']; n = r[0]['prop']; cn += 1; made_[r[0]['f']] = made_.get(r[0]['f']) or keep(f'c{cn}', fs)      # the same piece twice: the same pictures
            burn(n, made_[r[0]['f']], round(bx + x0 - tw / 2) - pad, round(by + y0 - th) - pad + 1, r[0]['x'], r[0]['z'] + 0.05, ms + 7 * cn, cn * 3)
            if CA.get('불빛'): PR[n]['lt'] = CA['불빛']
    SAME = {n: e['of'] for n, e in PR.items() if e.get('dg') == ID and 'of' in e and not n.startswith(f'{ID}_flame_')}
    # ---- pages: the floor and the low sheet each on their own, the rest on shelves
    pages = []; big = [q for q in PICS if q[1].shape[1] > 1400]; rest = sorted((q for q in PICS if q[1].shape[1] <= 1400), key=lambda q: -q[1].shape[0]); PW = 2048
    for n, a in big: PR[n]['s'][0] = p0 + len(pages); PR[n]['s'][1:3] = [0, 0]; pages.append((a, 1))
    cur = None
    for n, a in rest:
        hh, ww = a.shape[:2]
        if cur is None or (cur['x'] + ww > PW and cur['y'] + cur['h'] + 2 + hh > 2048): cur = dict(a=np.zeros((2048, PW, 4), np.uint8), x=0, y=0, h=0); pages.append((cur, 0))
        if cur['x'] + ww > PW: cur['y'] += cur['h'] + 2; cur['x'] = cur['h'] = 0
        cur['a'][cur['y']:cur['y'] + hh, cur['x']:cur['x'] + ww] = a; PR[n]['s'][0:3] = [p0 + len(pages) - 1, cur['x'], cur['y']]; cur['x'] += ww + 2; cur['h'] = max(cur['h'], hh); cur['e'] = cur['y'] + cur['h']
    for n in list(PR):
        e = PR[n]
        if e.get('dg') == ID and 'of' in e: e['s'][0:3] = PR[e.pop('of')]['s'][0:3]
    for n in [n for n in PR if n.startswith(f'{ID}_flame_')]: del PR[n]
    size = 0
    for i, (a, one) in enumerate(pages):
        im = Image.fromarray(a if one else a['a'][:a['e']]); f = os.path.join(W, f'p{p0 + i}.webp'); im.save(f, 'WEBP', **(dict(lossless=True, quality=0, method=0) if C.get('조각만') else dict(quality=C.get('화질', 92), method=6, alpha_quality=100))); pages[i] = a = None; J['ph'].append(im.height); size += os.path.getsize(f)
    J['pages'] = p0 + len(pages); idx = {n: i for i, n in enumerate(PR)}
    if C.get('조각만'):                       # only the pictures and where they stand: whoever asked knows the cells (crypt/crypt.py)
        save(os.path.join(W, 'props.json'), J); save(os.path.join(W, 'place.json'), dict(at=[ox, oz], place=PLACE, shut=[q for p in L if p['q'] for q in p.get('qs') or [p['q']]] + [q['막는자리'] for q in D.get('그림 없이 막는 자리', [])], lit=[e for e in lit.values() if e['이름'] not in {r[0]['n'] for r in runs}], still=D.get('불꽃 없는 빛', []), fires=[done, len(fires)])); return
    # ---- the cells. Fine squares first (an eighth of a metre), then the half-metre cells of the game
    cliffs = [{**q, '점': q.get('밑줄') or q['점']} for q in D.get('벼랑', [])] if C.get('들') else []      # told as a foot, an edge and a height: groundblock.py shuts all of the face as it shows (GROUND.md), and the bundle's own cells for it are not needed
    noart = [q for q in D.get('그림 없이 막는 자리', []) if not (cliffs and q['이름'] == '벼랑')]
    F = 8; bare = [q['막는자리'] for q in noart]; every = [v for p in L if p['q'] for q in p.get('qs') or [p['q']] for v in q] + [v for q in bare for v in q]; x_, z_ = [v[0] for v in every], [v[1] for v in every]; m = 6
    field = C.get('들'); edge = C.get('가장자리', 1); rim = [walk[0] / K + edge, walk[1] / K / SP + edge, (walk[0] + walk[2]) / K - edge, (walk[1] + walk[3]) / K / SP - edge]   # outdoors: all of the picture is ground, but for what is shut in it
    if field: x_, z_ = [rim[0], rim[2]], [rim[1], rim[3]]
    gx0, gz0 = math.floor(ox + min(x_)) - m, math.floor(oz + min(z_)) - m; gw, gh = math.ceil(ox + max(x_)) + m - gx0, math.ceil(oz + max(z_)) + m - gz0
    gx, gz = np.meshgrid((np.arange(gw * F) + 0.5) / F + gx0 - ox, (np.arange(gh * F) + 0.5) / F + gz0 - oz); wall = np.zeros(gx.shape, bool); things = np.zeros(gx.shape, bool); doors = []
    small = []
    for r in runs:
        door = r[0]['n'] == C.get('문', '문')
        if door: q = [v for p in r if p['q'] for v in p['q']]; doors.append([round(ox + sum(v[0] for v in q) / len(q), 1), round(oz + sum(v[1] for v in q) / len(q), 1)])
        for p in r:
            if not p['q']: continue
            c = sum((inside(q, gx, gz) for q in p.get('qs') or [p['q']]), np.zeros(gx.shape, bool))
            if door or p['n'] in C.get('벽', []): wall |= c
            elif p.get('g') and p.get('fd'): wall |= c
            else: things |= c; small += [inside(q, gx, gz) for q in p.get('qs') or [p['q']]]      # each foot by itself: a washing line stands on two
    for p in bare: wall |= inside(p, gx, gz)
    kinds = [(m2, sum((inside(q['막는자리'], gx, gz) for q in noart if q['이름'] == n), np.zeros(gx.shape, bool))) for n, m2 in C.get('지형', {}).items()]   # what the ground itself is there: rock, water (d_*.png, blue)
    # outside: whatever a body more than `새는 틈` wide can reach from the far edge. A narrower gap between two walls is a crack, and it is shut
    k = C.get('새는 틈', 1.5) / 2 * F
    for q in C.get('더 막을 자리', []): wall |= inside(q, gx, gz)                       # a corner too narrow to turn in
    plug = sum((inside(q, gx, gz) for q in C.get('문 막이', [])), np.zeros(gx.shape, bool)); wall_ = wall.copy(); wall |= plug        # an open door leads out of the bundle: shut here, so that the inside can be told from the outside, and left out of what is written
    out = (gx < rim[0]) | (gx > rim[2]) | (gz < rim[1]) | (gz > rim[3]) if field else flood(~grow(wall, k), [(0, 0)]); out = out if field else grow(out, k) & ~wall
    c2 = lambda a: a.reshape(gh * 2, F // 2, gw * 2, F // 2).mean((1, 3)); full = c2(wall | things); outc = c2(out)
    shut = (full >= C.get('막는 몫', 0.4)) | (outc > 0.5)
    for c in small:                           # a thing too slight to fill any cell shuts the one it fills most
        f = c2(c)
        if f.any() and not (shut & (f > 0)).any(): shut[np.unravel_index(f.argmax(), f.shape)] = True
    face = Cells(gw, gh, (gx0, gz0))
    for q in cliffs: face.cliff({'점': [[ox + a, oz + b] for a, b in q['점']], '윗줄': [[ox + a, oz + b] for a, b in q['윗줄']], '높이': q['높이']})
    shut |= face.shut; outside = (outc > 0.5) & (full < 0.4); shut |= c2(plug) > 0.5; plug = c2(plug) > 0.5
    s = C['서는 자리']; at = lambda x, z: (int((oz + z - gz0) * 2), int((ox + x - gx0) * 2)); op = np.pad(~shut, 1)
    # a cell the game's own way-finding can use has its four neighbours open too (cellBD). What lies further than one step from those is a niche one walks into and is not led out of: shut
    nav = op & np.roll(op, 1, 0) & np.roll(op, -1, 0) & np.roll(op, 1, 1) & np.roll(op, -1, 1); j, i = at(*s); nav = flood(nav, [(j + 1, i + 1)])
    seen = nav | np.roll(nav, 1, 0) | np.roll(nav, -1, 0) | np.roll(nav, 1, 1) | np.roll(nav, -1, 1); seen = (seen & op)[1:-1, 1:-1]; lost = ~shut & ~seen; shut |= lost
    mat = np.full(shut.shape, C.get('바닥 종류', 16)); mat[lost & (max(C.get('지형', {'': 0}).values()) > 0)] = 3
    for m2, a in kinds: mat[(c2(a) > 0) & shut] = m2
    mat[face.shut] = ROCK
    if cliffs:                               # what only the plan can tell: a way up a cliff, a clearing with something in it
        w_ = lambda q: {k: ([[ox + a, oz + b] for a, b in v] if k in ('점', '윗줄') else v) for k, v in q.items()}; told = []
        for k, G in ((shut, {'벼랑': [w_(q) for q in cliffs]}), (shut & ~outside, {'빈터': [{**q, 'x': ox + q['x'], 'z': oz + q['z']} for q in D.get('빈터', [])]})): face.shut = k; told += check(face, G)   # (the edge of the picture is nothing standing in a clearing)
        for n, x, z, t in told: print(f'주의: {n} ({x - ox:.1f}, {z - oz:.1f}) {t}')
    outside |= (plug | (lost & grow(plug, 3))) & ~(c2(wall_) >= C.get('막는 몫', 0.4)); lost &= ~grow(plug, 3)
    print(f'걷는 땅 {seen.sum() / 4:.0f} m2, 닿지 않아 막은 자리 {lost.sum() / 4:.1f} m2, 그림 {len(PICS)}장 {len(pages)}쪽 {size / 1e6:.1f} MB, 놓은 것 {len(PLACE)}개, 화로 {done}/{len(fires)}')
    if seen[0].any() or seen[-1].any() or seen[:, 0].any() or seen[:, -1].any(): sys.exit('바닥이 바깥으로 샙니다')
    # ---- the region, the blocks
    w = load(os.path.join(W, 'world.json')); zn = dict(C['구역']); clash = [z for z in w['zones'] if z['n'] == zn['n'] and z.get('dg') != ID]
    if clash: sys.exit('이미 있는 이름입니다: ' + zn['n'])
    zn['dg'] = ID; zn.setdefault('k', 4); zn.setdefault('t', 0); zn.setdefault('light', D.get('구역 light')); zi = next((i for i, z in enumerate(w['zones']) if z.get('dg') == ID), None)
    if zi is None: w['zones'].append(zn); zi = len(w['zones']) - 1
    else: w['zones'][zi] = zn
    if zi + 1 > 255: sys.exit('구역이 255개를 넘습니다')
    if any(PLACE) and len(PR) > 32767: sys.exit('물건 종류가 너무 많습니다')
    bs = {(bi, bj) for bi in range(gx0 // B, (gx0 + gw - 1) // B + 1) for bj in range(gz0 // B, (gz0 + gh - 1) // B + 1)}
    # the block's own ground picture: only the small map is made from it here (4 points a metre), so it is black but where the floor is whole
    fw, fh = floor.size; gp = Image.new('RGB', (fw, fh)); fa = np.array(floor); gp = Image.fromarray(np.where(fa[..., 3:] > 250, fa[..., :3], 0).astype(np.uint8)); sm = gp.resize((round(fw / K * 4), round(fh / K / SP * 2)), Image.BOX)
    for bi, bj in sorted(bs):
        k2 = f'{bi}_{bj}'; own = w['blocks'].get(k2)
        if own and (len(own) < 3 or own[2] != ID): sys.exit('이미 쓰는 블록입니다: ' + k2)
        d = np.zeros((N, N, 3), np.uint8); d[..., 0] = OUT; d[..., 2] = 15; X0, Z0 = (gx0 - bi * B) * 2, (gz0 - bj * B) * 2
        a0, a1, b0, b1 = max(0, Z0), min(N, Z0 + gh * 2), max(0, X0), min(N, X0 + gw * 2); s_ = (slice(a0 - Z0, a1 - Z0), slice(b0 - X0, b1 - X0)); v = d[a0:a1, b0:b1]
        v[..., 0] = np.where(seen[s_], 0, np.where(outside[s_], OUT, SHUT)); inn = seen[s_] | (shut[s_] & ~outside[s_]); v[..., 1] = np.where(inn, zi + 1, 0); v[..., 2] = np.where(inn, mat[s_], 15)
        Image.fromarray(d).save(os.path.join(W, f'd_{k2}.png'), optimize=True)
        g = Image.new('RGB', (1024, 512)); g.paste(sm, (round((ox - bi * B) * 4 + fX / K * 4), round((oz - bj * B) * 2 + fY / K / SP * 2))); g.save(os.path.join(W, f'g_{k2}.webp'), 'WEBP', quality=80, method=6)
        o = [(idx[n], round((ox + x - bi * B) * 16), round((oz + z - bj * B) * 16)) for n, x, z in PLACE if math.floor((ox + x) / B) == bi and math.floor((oz + z) / B) == bj]
        np.array(o, '<i2').reshape(-1).tofile(os.path.join(W, f'o_{k2}.bin')); w['blocks'][k2] = [len(o), [], ID]
    # ---- how far below every point of a standing thing its feet lie, in points of the page's own scale (26.83 a metre): there the light is asked for it (h_*.webp, LIGHT.md)
    lift = np.zeros((fh, fw), np.float32)
    for z, r, m in sorted(((p['z'], r, m) for r, *_ in RP for m, p in enumerate(r)), key=lambda q: q[0]):
        p = r[m]; a = p['a'][..., 3] > 128; X, Y = p['X'] - fX, p['Y'] - fY; t0, t1, l0, l1 = max(0, -Y), min(a.shape[0], fh - Y), max(0, -X), min(a.shape[1], fw - X)
        if t1 <= t0 or l1 <= l0: continue
        foot = np.interp((np.arange(l0, l1) + p['X']) / K, [q['x'] for q in r], [q['z'] for q in r]) if len(r) > 1 else np.full(l1 - l0, p['z']); v = (foot[None] * K * SP - (np.arange(t0, t1) + p['Y'])[:, None]).clip(0); s_ = lift[Y + t0:Y + t1, X + l0:X + l1]; q = a[t0:t1, l0:l1]; s_[q] = v[q]
    lift = np.minimum(lift * w['view']['PPM'] / K, 255)
    for bi, bj in sorted(bs):                 # 1024 x 512 to a block, as g_*
        xx = (((np.arange(1024) + 0.5) / 4 + bi * B - ox) * K - fX).astype(int); yy = (((np.arange(512) + 0.5) / 2 + bj * B - oz) * K * SP - fY).astype(int); ok = (yy[:, None] >= 0) & (yy[:, None] < fh) & (xx >= 0) & (xx < fw)
        h = np.where(ok, lift[yy.clip(0, fh - 1)[:, None], xx.clip(0, fw - 1)[None]], 0); Image.fromarray(np.repeat((h + 0.5).astype(np.uint8)[..., None], 3, 2)).save(os.path.join(W, f'h_{bi}_{bj}.webp'), 'WEBP', lossless=True, method=6); w['blocks'][f'{bi}_{bj}'].append(1)
    if gore and 'gore' not in w: w['gore'] = 1
    for n, f in C.get('베낄 그림', {}).items(): shutil.copyfile(os.path.join(src, f), os.path.join(W, n))
    save(os.path.join(W, 'world.json'), w); save(os.path.join(W, 'props.json'), J)
    print('블록', sorted(bs), '구역 번호', zi + 1, '서는 자리', [ox + s[0], oz + s[1]], '문', doors)
    if look:
        S = 2; cv = Image.new('RGBA', (fw // 1, fh // 1), (0, 0, 0, 255)); tiled and cv.alpha_composite(floor); order = [q for q in PLACE if PR[q[0]].get('flat')] + sorted((q for q in PLACE if not PR[q[0]].get('flat')), key=lambda q: q[2]); P2 = dict(PICS); P2.update({n: P2[q] for n, q in SAME.items()}); al = []
        for n, x, z in order:
            if '_f' in n and 'an' in PR[n] or 'im' in PR[n]: continue
            e = PR[n]; X, Y = round(x * K + e['s'][5]) - fX, round(z * K * SP + e['s'][6]) - fY
            pa = P2[n]
            if e['ppm'] != K: X, Y = round(x * K + e['s'][5] * K / e['ppm']) - fX, round(z * K * SP + e['s'][6] * K / e['ppm']) - fY; pa = np.array(Image.fromarray(pa).resize((round(pa.shape[1] * K / e['ppm']), round(pa.shape[0] * K / e['ppm']))))
            for q in (e.get('st') or [[0, pa.shape[1], 0]]): al.append((-1e9 + z if e.get('flat') else z + q[2], X + q[0], Y, pa[:, q[0]:q[1]]))
        for z, X, Y, a in sorted(al, key=lambda q: q[0]): t = Image.new('RGBA', cv.size); t.paste(Image.fromarray(a), (X, Y)); cv.alpha_composite(t)
        cv.convert('RGB').save(look); r = np.array(cv.convert('RGB')).astype(float); yy, xx = np.mgrid[0:fh, 0:fw]; cx = ((ox + (xx + fX) / K - gx0) * 2).astype(int).clip(0, gw * 2 - 1); cz = ((oz + (yy + fY) / K / SP - gz0) * 2).astype(int).clip(0, gh * 2 - 1)
        r[..., 0] += np.where(shut[cz, cx] & ~outside[cz, cx], 70, 0); r[..., 1] += np.where(seen[cz, cx], 35, 0); Image.fromarray(r.clip(0, 255).astype(np.uint8)).save(look[:-4] + '_칸.png')


def hull(P):
    P = sorted(set(map(tuple, P))); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); r = []
    for S in (P, P[::-1]):
        h = []
        for p in S:
            while len(h) > 1 and cr(h[-2], h[-1], p) <= 0: h.pop()
            h.append(p)
        r += h[:-1]
    return r


if __name__ == '__main__': main()
