# The road between the graveyard and the land, made to be seen (after crypt.py, once):   python tools/world/crypt/way.py [--check]
# crypt.py cuts a lane from the mouth to the slope (join.py) but leaves the land's trees that stand before it, ends the old stones at the mouth, and the big map shows neither. This
#   - takes away what of the land hides the lane (way.json "연 자리"; their places stay shut, as the wood they stood in is),
#   - lays the old stones on to the end of the lane and, fewer and fewer, 20 m into the slope (q_c5_lane_*.webp: the stones of the chapel's own floor), and wears the grass thin from there to the slope's old path,
#   - sets a broken gate post on either side of the lane where it opens, on cells that are shut already,
#   - paints lane and path for the big map (c5_way.webp), from the same pictures the game draws.
# One lone shut cell in the lane, left from a tree that was cut, is opened; nothing else that bars the way changes.
# Only the blocks c5_-1_-4 and c5_-1_-3, crypt5.json (and the server's copy of it) and the numbers of crypt5_check.json are written. What was put there after crypt.py (bonfire, braziers) stays. Done already: it says so and writes nothing.
import json, math, os, shutil, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.normpath(os.path.join(HERE, '../../../rpg/world')); w = lambda f: os.path.join(W, f); K, SP, B = 40.84, math.sin(0.5), 256
jl = lambda f: json.load(open(f, encoding='utf8'))
def jd(o, f): open(f, 'w', encoding='utf8', newline='\n').write(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
C, PJ, M, Y = jl(w('crypt5.json')), jl(w('props.json'))['props'], jl(w('world.json')), jl(os.path.join(HERE, 'way.json')); P = {**PJ, **C['props']}; N = C['names']; LN = np.array(Y['줄'], float)
if any(n.startswith('c5_lane_') for n in C['props']): print('the road is there already: run crypt.py first to make it anew'); sys.exit(0)
step = np.hypot(*np.diff(LN, axis=0).T); D = np.r_[0, np.cumsum(step)] - Y['어귀까지']; far = D[-1]
fine = np.arange(D[0], far, 0.25); F = np.stack([np.interp(fine, D, LN[:, i]) for i in (0, 1)], 1); dF = np.gradient(F, axis=0)
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def along(x, z):                                # metres from the mouth along the road, metres from its middle (+: the right hand, going out)
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); s, t = np.empty(x.size), np.empty(x.size); X, Z = x.ravel(), z.ravel()
    for a in range(0, x.size, 20000):
        q = np.hypot(X[a:a + 20000, None] - F[None, :, 0], Z[a:a + 20000, None] - F[None, :, 1]); i = q.argmin(1); s[a:a + 20000] = fine[i]; t[a:a + 20000] = q[np.arange(len(i)), i] * np.sign(dF[i, 0] * (Z[a:a + 20000] - F[i, 1]) - dF[i, 1] * (X[a:a + 20000] - F[i, 0]))
    return s.reshape(x.shape), t.reshape(x.shape)


def lumps(x, z, c, seed):                       # smooth chance by place, the same over the seams of the blocks
    r = np.random.default_rng(seed).random((97, 97)); u, v = np.asarray(x) / c, np.asarray(z) / c; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); g = lambda p, q: r[q % 97, p % 97]
    return (g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b


PAGE = {}
def pic(n, fld='s'):
    e = P[n]; s = e[fld]; f = e.get('im') if fld == 's' and e.get('im') else f'p{s[0]}.webp'
    if f not in PAGE: PAGE[f] = Image.open(w(f)).convert('RGBA')
    return PAGE[f].crop((s[1], s[2], s[1] + s[3], s[2] + s[4])), s[5], s[6]


KEYS = {'-1_-4': (-1, -4), '-1_-3': (-1, -3)}; O = {k: np.fromfile(w(f'o_c5_{k}.bin'), '<i2').reshape(-1, 3).tolist() for k in KEYS}
at = lambda k, r: (KEYS[k][0] * B + r[1] / 16, KEYS[k][1] * B + r[2] / 16); own = {k: np.asarray(Image.open(w(f'd_c5_{k}.png')).convert('RGB')) for k in KEYS}


def hides():                                    # what of the land stands with its picture over the part of the road that has to be seen: [(block, row, share of it that lies over the road)]
    out = []; lim, half = Y['연 자리']['까지_m'], Y['연 자리']['반폭_m']
    for k in KEYS:
        for i, r in enumerate(O[k]):
            n = N[r[0]]; e = P[n]; x, z = at(k, r)
            if e['c'] == 'floor' or e.get('gl') or e.get('flat') or e['t'] < 0.9 or n.startswith(('c5_', 'fd_test_signpost')) or not (-215 < x < -120 and -840 < z < -750): continue
            if e.get('foot') and own[k][min(511, r[2] >> 3), min(511, r[1] >> 3), 2] != 3: continue      # it stands on ground that is open round it: taken away it would leave cells that are shut for no reason one sees
            a, u, v = pic(n); q = e.get('ppm', K); m = np.asarray(a.getchannel('A'))[::4, ::4] > 90; j, c = np.nonzero(m)
            if not len(j): continue
            s, t = along(x + (c * 4 + u) / q, z + (j * 4 + v) / q / SP); hit = ((s > -15) & (s < lim) & (np.abs(t) < half)).mean()
            if hit * len(j) * 16 > Y['연 자리']['점'] and z > -838: out.append((k, i, round(float(hit), 2), int(hit * len(j) * 16)))
    return out


H = hides(); gone = {(k, i) for k, i, *_ in H}
for k, i, *_ in H:                              # a shadow that is a piece of its own goes with its thing
    n = N[O[k][i][0]]; x, z = at(k, O[k][i])
    if n.startswith('fd_test_'):
        L = [(abs(at(k, r)[0] - x) + abs(at(k, r)[1] - z), j) for j, r in enumerate(O[k]) if N[r[0]] == 'island_shd_' + n[8:]]
        if L and min(L)[0] < 6: gone.add((k, min(L)[1]))
print('taken away', len(gone), [(N[O[k][i][0]], *[round(q, 1) for q in at(k, O[k][i])], h) for k, i, h, _ in H])
if '--check' in sys.argv: sys.exit(0)
num = lambda n: N.index(n) if n in N else (N.append(n), len(N) - 1)[1]; new = {k: [] for k in KEYS}; seen = {k: 0 for k in KEYS}
for k, i in gone:
    x, z = at(k, O[k][i]); r = O[k][i]; seen[k] += own[k][min(511, r[2] >> 3), min(511, r[1] >> 3), 1] <= 200
def put(n, x, z): k = f'{math.floor(x / B)}_{math.floor(z / B)}'; new[k].append([num(n), round((x - KEYS[k][0] * B) * 16), round((z - KEYS[k][1] * B) * 16)])
for q in Y['돌']: n = q['이름']; C['props'][n] = P[n] = {'b': n, 'c': 'floor', 's': [0, 0, 0, *q['크기'], *q['왼쪽 위(점)']], 't': 0, 'ppm': K, 'jit': 0, 'im': f'q_{n}.webp', 'gl': 1}; put(n, *q['자리'])
for n, x, z in Y['세울 것']:
    assert n in P, n; i, j = int((x + 256) * 2), int((z + 1024) * 2); assert own['-1_-4'][j, i, 0] & 1, ('stands on open ground', n, x, z); put(n, x, z)
before = {k: list(v) for k, v in O.items()}
for k in KEYS: O[k] = [r for i, r in enumerate(O[k]) if (k, i) not in gone] + new[k]; C['blocks'][k][0] += len(new[k]) - sum(q[0] == k for q in gone); np.array(O[k], '<i2').reshape(-1).tofile(w(f'o_c5_{k}.bin'))
for i, j in Y['빈 막힘']:                         # single cells of the lane left shut from a tree that was cut: nothing stands there
    f = w('d_c5_-1_-4.png'); d = np.asarray(Image.open(f).convert('RGB')).copy(); near = d[j - 2:j + 3, i - 2:i + 3, 0] & 1; assert near.sum() <= 1, (i, j); d[j, i, 0] &= 254; Image.fromarray(d).save(f, optimize=True)
# the floors: the graveyard's own bare earth, worn into the grass along the road; thinner, narrower and patchier the farther out
X5 = {}; fl = lambda k: C['blocks'][k][2]['fl']; BARE = len(C['floors']) - 1
for k, (bi, bj) in KEYS.items():
    a = np.asarray(Image.open(w(f'x_c5_{k}.webp')).convert('RGB')); n = a.shape[0] // 257; A = np.concatenate([a[i * 257:i * 257 + 257] for i in range(n)], 2).astype(np.float32); z, x = np.mgrid[0:257, 0:257]; x, z = x + bi * B, z + bj * B; s, t = along(x, z)
    half = np.interp(s, [-4, 20, 30, 48, 70, far], [4.6, 5.0, 4.2, 2.7, 2.1, 1.9]); force = np.interp(s, [-4, 22, 48, 70, far - 6, far], [1, 1, .85, .68, .62, .3]); rag = lumps(x, z, 6.1, 1) * .6 + lumps(x, z, 2.7, 2) * .4
    r = smooth(0, 1, (half * (.72 + .56 * rag) - np.abs(t)) / 1.5) * force * np.where(s > 26, smooth(.10, .30, rag), 1); r[(s <= -5.5) | (s >= far - .3)] = 0; i = fl(k).index(BARE) - 1; was = A.copy(); A[..., i] = np.maximum(A[..., i], 255 * r); ch = r > .02; A = np.where(ch[..., None], np.where(A > 250, 255, A // 6 * 6), was).astype(np.uint8); X5[k] = A
    Image.fromarray(np.concatenate([A[..., q * 3:q * 3 + 3] for q in range(n)], 0)).save(w(f'x_c5_{k}.webp'), 'WEBP', lossless=True, method=6)
# the wide tint: the meadow's yellow would dye the worn earth, so along the road it keeps its light and gives up its colour
for k, (bi, bj) in KEYS.items():
    T = np.asarray(Image.open(w(f't_c5_{k}.webp')).convert('RGB')).astype(np.float32); z, x = np.mgrid[0:T.shape[0], 0:T.shape[1]]; s, t = along(x * B / (T.shape[1] - 1) + bi * B, z * B / (T.shape[0] - 1) + bj * B); e = (smooth(6, 2, np.abs(t)) * smooth(-2, 6, s) * smooth(far, far - 8, s))[..., None] * .85
    T = T * (1 - e) + T.mean(2, keepdims=True) * np.array([1.0, .99, .93], np.float32) * .94 * e; Image.fromarray((T + .5).clip(0, 255).astype(np.uint8)).save(w(f't_c5_{k}.webp'), 'WEBP', lossless=True, method=6)


def chart():                                    # the road for the big map: its floors and things as the game has them, seen as the map shows the land, in the map's colours
    m = M['map']; base = Image.open(w('map.webp')).convert('RGBA'); k = base.width / m['w']; q = 3 * k; big = base.copy()
    for g in C['maps']:
        a = Image.open(w(g['f'])).convert('RGBA').resize((round(g['w'] * k), round(g['h'] * k * SP)), 1); big.alpha_composite(a, (round((g['x'] - m['x']) * k), max(0, round((g['z'] - m['z']) * k * SP))), (0, max(0, -round((g['z'] - m['z']) * k * SP))))
    x0, z0, x1, z1 = Y['지도']['칸']; u0, v0 = round((x0 - m['x']) * k), round((z0 - m['z']) * k * SP); ww, hh = round((x1 - x0) * k), round((z1 - z0) * k * SP); x0, z0 = u0 / k + m['x'], v0 / k / SP + m['z']; fw, fh = ww * 3, hh * 3
    gx, gz = x0 + (np.arange(fw) + .5) / q, z0 + (np.arange(fh) + .5) / q / SP; im = np.zeros((fh, fw, 3), np.float32); FL = [*M['floors'], *C['floors']]; nf = len(M['floors'])
    for key, (bi, bj) in KEYS.items():
        cx, cz = np.nonzero((gx >= bi * B) & (gx < bi * B + B))[0], np.nonzero((gz >= bj * B) & (gz < bj * B + B))[0]
        if not len(cx) or not len(cz): continue
        px, pz = np.clip(np.round(gx[cx] - bi * B).astype(int), 0, 256), np.clip(np.round(gz[cz] - bj * B).astype(int), 0, 256); out = None
        for i, f in enumerate(fl(key)):
            e = FL[-1 - f] if f < 0 else FL[nf + f]; p = Image.open(w(e['im'])).convert('RGB'); p = np.asarray(p.resize((max(1, round(e['m'][0] * q)), max(1, round(e['m'][1] * q * SP))), Image.LANCZOS), np.float32); tl = p[np.round(gz[cz] * q * SP).astype(int) % p.shape[0]][:, np.round(gx[cx] * q).astype(int) % p.shape[1]]
            if out is None: out = tl; continue
            a = smooth(.25, .6, X5[key][..., i - 1][pz][:, px] / 255)[..., None]; out = out * (1 - a) + tl * a
        im[np.ix_(cz, cx)] = out
    im = Image.fromarray(im.clip(0, 255).astype(np.uint8)); L = [(N[r[0]], *at(key, r)) for key in KEYS for r in O[key]]
    for n, x, z in sorted(L, key=lambda e: (not (P[e[0]].get('gl') or P[e[0]].get('flat')), e[2])):
        e = P[n]
        if e.get('add') or e.get('smk') or 'an' in e or not (x0 - 12 < x < x1 + 12 and z0 - 12 < z < z1 + 26): continue
        a, u, v = pic(n); c = q / e.get('ppm', K); a = a.resize((max(1, round(a.width * c)), max(1, round(a.height * c))), Image.BOX); im.paste(a, (round((x - x0) * q + u * c), round((z - z0) * q * SP + v * c)), a)
    a = np.asarray(im.resize((ww, hh), Image.LANCZOS), np.float32); y, x = np.mgrid[0:hh, 0:ww]; s, t = along(x0 + (x + .5) / k, z0 + (y + .5) / k / SP); under = np.asarray(big.convert('RGB'), np.float32)[v0:v0 + hh, u0:u0 + ww]
    ring = (np.abs(t) > 9) & (np.abs(t) < 26) & (s > 40) & (s < far - 12); g, b = a[ring], under[ring]; a = (a - g.mean(0)) * min(1.1, b.std() / max(1, g.std())) + b.mean(0)
    rag = lumps(x0 + x / k, z0 + y / k / SP, 7.3, 5) * 2 - 1; wide, soft = np.interp(s, [-6, 0, 24, 34, 60, far], [7, 15, 15, 9, 4.2, 3.4]), np.interp(s, [-6, 24, 60, far], [9, 9, 5, 3]); wide = wide + np.where(t < 0, smooth(30, 12, s) * Y['지도']['숲 쪽 더_m'], 0); al = np.clip((wide + rag * 2.2 + soft / 2 - np.abs(t)) / soft, 0, 1); al *= np.clip((s + 6) / 6, 0, 1) * np.clip((far - s) / 8, 0, 1) * np.clip(np.minimum.reduce([x, ww - 1 - x, y, hh - 1 - y]) / 4, 0, 1)
    wood = smooth(34, 22, s)[..., None]; a = a * (1 - wood + wood * np.array([.80, .90, .96], np.float32))      # by the lane stands wood, not the yellow meadow the colours were taken from
    # the way itself takes the grey of the graveyard's road at one end and of the slope's old path at the other
    on = (smooth(3.6, 1.4, np.abs(t)) * smooth(far + 1, far - 8, s))[..., None]; c0, c1 = (np.array(c, np.float32) for c in Y['지도']['길 빛깔']); g = smooth(8, 60, s)[..., None]; want = c0 * (1 - g) + c1 * g; l = a.mean(2, keepdims=True); m = l[on[..., 0] > .6].mean(); a = a * (1 - on) + want * np.clip(l / m, .8, 1.2) * on
    Image.fromarray(np.dstack([a, al * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(w('c5_way.webp'), 'WEBP', quality=90, method=6)
    return dict(f='c5_way.webp', x=round(x0, 2), z=round(z0, 2), w=round(ww / k, 2), h=round(hh / k / SP, 2))


C['maps'].append(chart()); jd(C, w('crypt5.json')); shutil.copyfile(w('crypt5.json'), os.path.join(W, '../../server/shared/crypt5.json'))   # the server's own copy
f = os.path.join(HERE, 'crypt5_check.json'); R = jl(f); R['yard']['on']['near'] += int(sum(seen.values())); R['yard']['on']['way'] = [len(gone), sum(map(len, new.values()))]; jd(R, f); print({k: (len(before[k]), len(O[k])) for k in KEYS}, 'outside its own ground', seen, C['maps'][-1])
sys.exit(subprocess.run([sys.executable, '-X', 'utf8', os.path.join(HERE, 'mixcheck.py')]).returncode)
