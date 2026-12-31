# The sand of the coast on a finished world (after finish.sh), once:  python sand.py <rpg/world> <folder of the shell pictures>
# Its colour, light and unevenness follow the sand measured in Diablo II Resurrected (three screens: hue 35, 36 and 41; ours was 35 and is 38 to 39 now). It is not made brighter as a whole, or the monsters would sink into it: only the bleached spots are, by a tenth; towards the sea it gets damp and darker, so that it reads as a beach and not as a desert.
# 1. The two sand floors, the strips of the shore and the dunes are turned by the same angle: nothing shows a seam where they meet.
# 2. Damp stains, bleached spots and the wet belt above the water go into the tint of the blocks (t_*.webp). One field of noise over the whole coast: no edge between blocks, no stain twice.
# 3. A few shells and some weed the tide left lie near the water: seldom, the same picture never twice on one screen.
import json, os, sys
import numpy as np
from PIL import Image
from fray import blur
HUE, SAT, LIGHT = float(os.environ.get('HUE', 4.8)), 1.0, float(os.environ.get('LIGHT', 1.0)); LW = np.array([.3, .59, .11])


def soft(a, sd):
    """a gaussian, by rows and columns"""
    n = max(1, int(sd * 3)); k = np.exp(-.5 * (np.arange(-n, n + 1) / sd) ** 2); k /= k.sum()
    for ax in (0, 1): p = np.pad(a, [(n, n) if q == ax else (0, 0) for q in (0, 1)], mode='edge'); a = sum(v * np.take(p, range(i, i + a.shape[ax]), ax) for i, v in enumerate(k))
    return a.astype(np.float32)


def far(m):
    """how far each metre is from the nearest one where m is true (jump flooding)"""
    h, w = m.shape; zz, xx = np.mgrid[0:h, 0:w].astype(np.int32); bz, bx = np.where(m, zz, -99999), np.where(m, xx, -99999); best = (zz - bz).astype(np.int64) ** 2 + (xx - bx).astype(np.int64) ** 2; k = 1 << int(np.ceil(np.log2(max(h, w)))) - 1
    for k in [k >> i for i in range(20) if k >> i] + [2, 1]:
        for dz in (-k, 0, k):
            for dx in (-k, 0, k):
                if not (dz or dx) or k >= min(h, w): continue
                a, b = (slice(max(0, dz), h + min(0, dz)), slice(max(0, dx), w + min(0, dx))), (slice(max(0, -dz), h + min(0, -dz)), slice(max(0, -dx), w + min(0, -dx)))
                cz, cx = bz[b].copy(), bx[b].copy(); d = (zz[a] - cz).astype(np.int64) ** 2 + (xx[a] - cx).astype(np.int64) ** 2; q = d < best[a]; best[a] = np.where(q, d, best[a]); bz[a] = np.where(q, cz, bz[a]); bx[a] = np.where(q, cx, bx[a])
    return np.sqrt(np.minimum(best, 10 ** 8)).astype(np.float32)


def turn(a, dh, light=1., near=False):
    """the hue turned, the brightness kept (times light). near: only where it is the brown of sand, not weed, foam or water"""
    f = a.astype(float); mx, mn = f.max(-1), f.min(-1); c = np.maximum(mx - mn, 1e-6)
    H = np.where(mx == f[..., 0], ((f[..., 1] - f[..., 2]) / c) % 6, np.where(mx == f[..., 1], (f[..., 2] - f[..., 0]) / c + 2, (f[..., 0] - f[..., 1]) / c + 4)) * 60; s = c / np.maximum(mx, 1)
    w = np.clip((s - .10) / .12, 0, 1) * np.clip((H - 12) / 8, 0, 1) * np.clip((56 - H) / 8, 0, 1) if near else np.ones_like(H)
    w2 = w * (.5 + .5 * np.clip((f @ LW - 55) / 50, 0, 1))   # wet sand and the shade of the ripples stay browner: turned as far as the dry sand they looked green
    h = ((H + dh * w2) % 360) / 60; k = lambda n: (n + h) % 6; g = np.stack([mx - mx * np.clip(s * SAT, 0, 1) * np.clip(np.minimum(k(n), 4 - k(n)), 0, 1) for n in (5, 3, 1)], -1); y = f @ LW
    g *= (y / np.maximum(g @ LW, 1e-3))[..., None] * (1 + (light - 1) * w[..., None]); return np.clip(g + .5, 0, 255).astype(np.uint8)


def knit(W, w, reach=24):
    """neighbouring blocks have the same tint along the edge they share: half the difference goes to each side and dies away within reach metres"""
    B = {tuple(map(int, k.split('_'))): k for k in w['blocks'] if os.path.exists(f'{W}/t_{k}.webp')}; T = {k: np.asarray(Image.open(f'{W}/t_{b}.webp').convert('RGB')).astype(float) for k, b in B.items()}; old = {k: v.copy() for k, v in T.items()}
    for ax in (1, 0):
        for (i, j), a in T.items():
            q = T.get((i + ax, j + 1 - ax))
            if q is None or q.shape != a.shape: continue
            d = np.take(q, 0, ax) - np.take(a, -1, ax); n = a.shape[ax]; f = np.clip(1 - np.arange(n) * 256 / (n - 1) / reach, 0, 1); f = f * f * (3 - 2 * f) / 2; f = f.reshape((-1, 1, 1) if ax == 0 else (1, -1, 1)); d = np.expand_dims(d, ax)
            q -= d * f; a += d * np.flip(f, ax)
    n = 0
    for k, v in T.items():
        if np.abs(v - old[k]).max() >= .5: Image.fromarray(np.clip(v, 0, 255).round().astype(np.uint8)).save(f'{W}/t_{B[k]}.webp', 'WEBP', lossless=True, method=6); n += 1
    print('tints knit together', n)


def main(W, SH):
    w = json.load(open(W + '/world.json', encoding='utf8')); raw = open(W + '/props.json', encoding='utf8').read(); PJ = json.loads(raw); P = PJ['props']; F = w['floors']; assert 'shell_0' not in P, 'the sand of this world is done already'
    fid = {f['im']: i for i, f in reversed(list(enumerate(F)))}; S, WS = fid['f_sand.webp'], fid['f_wetsand.webp']; r = np.random.default_rng(31)
    for i in (S, WS):
        a = turn(np.asarray(Image.open(f"{W}/{F[i]['im']}").convert('RGB')), HUE, LIGHT); Image.fromarray(a).save(f"{W}/{F[i]['im']}", 'WEBP', quality=90, method=6); F[i]['c'] = [int(v) for v in a.reshape(-1, 3).mean(0).round()]; print(F[i]['im'], F[i]['c'])
    own = sorted({p['im'] for k, p in P.items() if k.startswith(('island_hill', 'island_coast', 'island_wet')) and p.get('im')})
    for f in own: a = np.asarray(Image.open(f'{W}/{f}').convert('RGBA')).copy(); a[..., :3] = turn(a[..., :3], HUE, LIGHT, True); Image.fromarray(a).save(f'{W}/{f}', 'WEBP', quality=92, method=6, exact=True)
    print('strips of the shore and dunes', len(own))
    # the shells go into free places of the page of the litter
    q = P['litter_laid2_10']['s'][0]; I = np.asarray(Image.open(f'{W}/p{q}.webp').convert('RGBA')).copy(); busy = I[..., 3] > 0
    for p in P.values():
        if 's' in p and p['s'][0] == q: _, x, y, a, b = p['s'][:5]; busy[max(0, y - 2):y + b + 2, max(0, x - 2):x + a + 2] = True
    T = np.pad(np.cumsum(np.cumsum(busy.astype(np.int64), 0), 1), ((1, 0), (1, 0))); J = json.load(open(SH + '/shells.json', encoding='utf8'))
    for n, e in enumerate(J):
        s = np.asarray(Image.open(f"{SH}/{e['file']}").convert('RGBA')); b, a = s.shape[:2]; free = (T[b + 4:, a + 4:] - T[:-b - 4, a + 4:] - T[b + 4:, :-a - 4] + T[:-b - 4, :-a - 4]) == 0; y, x = [int(v[0]) + 2 for v in np.nonzero(free)]
        I[y:y + b, x:x + a] = s; busy[y - 2:y + b + 2, x - 2:x + a + 2] = True; T = np.pad(np.cumsum(np.cumsum(busy.astype(np.int64), 0), 1), ((1, 0), (1, 0))); P[f'shell_{n}'] = {**P['litter_laid2_10'], 'b': f'shell_{n}', 's': [q, x, y, a, b, *e['push']]}
    if J: Image.fromarray(I).save(f'{W}/p{q}.webp', 'WEBP', quality=95, method=6, exact=True)
    N = list(P); B = [k for k, v in w['blocks'].items() if len(v) > 2 and isinstance(v[2], dict) and S in v[2].get('fl', [])]; ij = np.array([list(map(int, b.split('_'))) for b in B]); i0, j0 = ij.min(0); nx, nz = (ij.max(0) - [i0, j0] + 1) * 256 + 1
    sand, wet, sea = (np.zeros((nz, nx), np.float32) for _ in range(3)); solid = np.zeros((nz, nx), bool); hill = solid.copy(); at = {}
    amb = np.array([(z.get('light') or {}).get('amb') or [1, 1, 1] for z in w['zones']], float); home = np.array(next(z['light']['amb'] for z in w['zones'] if z['n'] == '해안 모래밭')); cast = home / amb; cast /= (cast @ LW)[:, None]; cast = np.r_[[[1, 1, 1]], 1 + (cast - 1) * .9]; warm = np.ones((nz, nx, 3), np.float32)   # the green light of the grass lands made the sand of their shores olive: most of the difference is taken out
    for b, (i, j) in zip(B, ij):
        fl = w['blocks'][b][2]['fl']; X = np.asarray(Image.open(f'{W}/x_{b}.webp').convert('RGB')); at[b] = u = (slice((j - j0) * 256, (j - j0) * 256 + 257), slice((i - i0) * 256, (i - i0) * 256 + 257))
        L = lambda n: X[257 * ((fl.index(n) - 1) // 3):][:257, :, (fl.index(n) - 1) % 3] / 255. if n in fl and fl.index(n) else np.zeros((257, 257))
        for A, n in ((sand, S), (wet, WS), (sea, 19)): A[u] = np.maximum(A[u], L(n))
        o = np.fromfile(f'{W}/o_{b}.bin', '<i2').reshape(-1, 3); o = o[[N[k].startswith('island_hill') for k in o[:, 0]]]; hill[u[0].start + np.clip(o[:, 2] // 16, 0, 256), u[1].start + np.clip(o[:, 1] // 16, 0, 256)] = True   # the dunes are pictures and take no tint: on a stain they would look laid on
        dd = np.asarray(Image.open(f'{W}/d_{b}.png').convert('RGB')); warm[u[0].start:u[0].start + 256, u[1].start:u[1].start + 256] = cast[np.minimum(dd[::2, ::2, 1], len(amb))]; d = dd[..., 0] & 1; v = d[:512, :512].reshape(256, 2, 256, 2).max((1, 3)) > 0; solid[u[0].start:u[0].start + 256, u[1].start:u[1].start + 256] |= v
    D = far(sea >= .5); s = np.clip(blur(sand, 2) * 1.25 - .25, 0, 1) * (1 - np.clip(blur(wet, 2) * 2, 0, 1)); g = lambda m: (lambda a: a / a.std())(np.asarray(Image.fromarray(r.standard_normal((int(nz / m) + 4, int(nx / m) + 4)).astype(np.float32)).resize((nx, nz), Image.BICUBIC)))
    a = .55 * g(26) + .45 * g(11) + .3 * g(5); damp = np.clip((a - .45) / .8, 0, 1) * np.clip((far(hill) - 5) / 7, 0, 1); pale = np.clip((-a - .35) / 1.1, 0, 1); belt = np.clip(1 - (D - 5 - 3.5 * g(17) - 1.2 * g(6)) / 11, 0, 1) ** 1.4   # the belt ends in tongues, not along a line
    m = 1 - np.maximum(.17 * damp, .34 * belt)[..., None] * np.array([1, 1., .94]) + (.10 * pale * (1 - belt))[..., None] * np.array([1., .97, .86]); m *= np.stack([soft(warm[..., c], 6.) for c in range(3)], -1); m = 1 + (m - 1) * s[..., None]
    for b in B:
        if s[at[b]].max() < .05: continue
        t = np.asarray(Image.open(f'{W}/t_{b}.webp').convert('RGB')).astype(float); h, l = t.shape[:2]; fit = lambda A: A[at[b]][np.linspace(0, 256, h).round().astype(int)][:, np.linspace(0, 256, l).round().astype(int)]
        e = fit(soft(s, 1.))[..., None]; y = (t @ LW)[..., None]; t += (y * np.array([1.01, 1, .98]) - t) * e * .85; t *= fit(np.stack([soft(m[..., c], 1.) for c in range(3)], -1)); Image.fromarray(np.clip(t, 0, 255).round().astype(np.uint8)).save(f'{W}/t_{b}.webp', 'WEBP', lossless=True, method=6)
    knit(W, w)
    # what lies there. Old crumbs that read as gravel stay; anything new keeps clear of walls
    clear = far(solid) > 1.5; put = {}; done = []
    def lay(kinds, lo, hi, every, apart):
        z, x = np.nonzero((D > lo) & (D < hi) & (sand + wet > .75) & (sea < .1) & clear); n = 0
        for c in r.permutation(len(z)):
            px, pz = x[c] + r.random(), z[c] + r.random()
            if any((px - a) ** 2 + (pz - b) ** 2 < every ** 2 for a, b in done): continue
            ok = [k for k in r.permutation(kinds) if all((px - a) ** 2 + (pz - b) ** 2 >= apart ** 2 for a, b in put.get(k, ()))]
            if ok: put.setdefault(ok[0], []).append((px, pz)); done.append((px, pz)); n += 1
        return n
    print('shells', lay([f'shell_{n}' for n in range(len(J))], 2.5, 15, 15, 75), 'weed', lay([f'litter_laid2_{n}' for n in range(2, 7)], 2, 10, 13, 75))
    for b, (i, j) in zip(B, ij):
        o = [(N.index(k), (x - (i - i0) * 256) * 16, (z - (j - j0) * 256) * 16) for k, L in put.items() for x, z in L if (i - i0) * 256 <= x < (i - i0 + 1) * 256 and (j - j0) * 256 <= z < (j - j0 + 1) * 256]
        if o: O = np.r_[np.fromfile(f'{W}/o_{b}.bin', '<i2').reshape(-1, 3), np.array(o).astype('<i2')]; O = O[np.argsort(O[:, 2], kind='stable')]; O.tofile(f'{W}/o_{b}.bin'); w['blocks'][b][0] = len(O)
    for name, d, like in (('props.json', PJ, raw), ('world.json', w, open(W + '/world.json', encoding='utf8').read())): open(f'{W}/{name}', 'w', encoding='utf8', newline='').write(json.dumps(d, ensure_ascii=False, separators=(',', ':')) + ('\n' if like.endswith('\n') else ''))


if __name__ == '__main__': main(*sys.argv[1:3])
