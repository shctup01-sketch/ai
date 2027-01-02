#!/usr/bin/env python3
"""rpg/fx/quake*.webp from the pictures of tools/fx/quake.py, with the cracks made here.  python tools/fx/quake_pack.py <folder of renders> <out, without its ending> [-cracks]   prints the tables for the page (QKS)
_st: six pieces of paving tipping up, a row each, 7 pictures a row · _so: the same of bare earth · _gr: the turf that lies on these; cells as in _so
_dr: turf of a dry meadow on the same pieces · _sa: loose sand heaped up
_sc (with -sand): the cracks as they are in sand, and six lumps of it, laid out as in the sheet without an ending
(no ending, with -cracks) six cracks seen from above, each running from the left end to the right, 7 m long; their lit edge is the lower one; and six stones"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
IN, OUT = sys.argv[1:3]
def I(n): a = np.asarray(Image.open(os.path.join(IN, n + '.png')).convert('RGBA')).copy(); a[[0, -1]] = 0; a[:, [0, -1]] = 0; return Image.fromarray(a, 'RGBA')   # the outermost line comes out of the renderer soiled
def blur(a, s):   # a soft blur, numpy alone
    r = max(1, int(3 * s + .5)); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); a = np.asarray(a, np.float64)
    for ax in (0, 1): x = np.moveaxis(a, ax, -1); n = x.shape[-1]; p = np.pad(x, [(0, 0), (r, r)], 'edge'); N = n + 4 * r; a = np.moveaxis(np.fft.irfft(np.fft.rfft(p, N) * np.fft.rfft(k, N), N)[..., 2 * r:2 * r + n], -1, ax)
    return a
def noise(q, w, h, s): a = blur(q.normal(size=(h + 40, w + 40)), s)[20:-20, 20:-20]; return a / a.std()
CW, CH = 384, 160   # 7 m by 2.9 m
def crack(v, w=CW, h=CH, S=3):
    """the ground torn open: a trunk a foot wide that runs from the left end, breaks its line, forks and thins out at the right. Dark inside; the wall the sun falls on brown, its edge fresh and pale, the other edge in shade; crumbs along it"""
    q = np.random.RandomState(700 + v); W, H = w * S, h * S; D = Image.new('L', (W, H), 0); d = ImageDraw.Draw(D)
    def run(x, y, a, L, w0, dep):   # short straight breaks with hard corners; each side of the split has a line of its own
        x0, y0, l, sg = x, y, 0., q.choice([-1, 1]); A, B = [], []; r0 = w0 * (.9 if dep == 0 else .6); nxt = S * q.uniform(45, 80)
        while l < L:
            t = l / L; st = S * (q.uniform(10, 30) if dep == 0 else q.uniform(6, 17)) * (1 - .4 * t); sg = -sg if q.rand() < .74 else sg; k = a + sg * q.uniform(.10, .62) + .22 * math.sin(l / S * .024 + v * 2)
            if not 16 * S < y0 + math.sin(k) * st < H - 16 * S: k = -k * .7
            r = w0 * (1 - t ** 1.7) * (q.uniform(.55, .85) if q.rand() < .35 else q.uniform(.9, 1.3)) + .5 * S; nx, ny = -math.sin(k), math.cos(k); u = q.uniform(.3, .7)
            A.append((x0 + nx * r0, y0 + ny * r0)); B.append((x0 - nx * r0, y0 - ny * r0)); A.append((x0 + math.cos(k) * st * u + nx * r * q.uniform(.75, 1.3), y0 + math.sin(k) * st * u + ny * r * q.uniform(.7, 1.25))); u = q.uniform(.3, .7); B.append((x0 + math.cos(k) * st * u - nx * r * q.uniform(.75, 1.3), y0 + math.sin(k) * st * u - ny * r * q.uniform(.7, 1.25)))
            x0 += math.cos(k) * st; y0 += math.sin(k) * st; l += st; r0 = r * .9
            if x0 > W - 6 * S: break
            if dep < 2 and l > nxt: nxt = l + S * q.uniform(34, 80) * (1 + dep); run(x0, y0, k - sg * q.uniform(.6, 1.2), min(L - l, S * 150) * q.uniform(.30, .62) + 10 * S, max(.8 * S, r * q.uniform(.34, .52)), dep + 1)
        d.polygon(A + [(x0, y0)] + B[::-1], fill=255)
    run(2 * S, H / 2, q.uniform(-.08, .08), W * .98, q.uniform(8.2, 9.8) * S, 0)
    M = np.asarray(D, np.float64) / 255; M = blur(M, .6 * S) + (noise(q, W, H, 1.6 * S) * .13 + noise(q, W, H, .5 * S) * .08) * np.clip(blur(M, 1.4 * S) * 4, 0, 1); hole = np.clip((M - .42) / .2, 0, 1); dn = lambda a, k: np.roll(a, int(k * S), 0)
    wide = blur(hole, 5 * S); g = noise(q, W, H, 1.2 * S); g2 = noise(q, W, H, .5 * S); g3 = noise(q, W, H, 4 * S)
    lit = np.clip(blur(np.clip(dn(hole, 3.4) - hole, 0, 1), .5 * S) * (.50 + .42 * g + .60 * g3), 0, 1); wall = np.clip(hole - dn(hole, -4.6), 0, 1) * np.clip(.75 + .3 * g2, 0, 1)   # the edge the light falls on, and the earth below it
    sh = np.clip(dn(hole, -2.2) - hole, 0, 1); loose = np.clip(wide * 2.1 - .10 + .13 * g + .07 * g3, 0, 1) * (1 - hole); crumb = ((g2 > 1.75) * np.clip(wide * 4, 0, 1)) * (1 - hole)
    dark = np.array([.040, .028, .021]); soil = np.array([.30, .255, .21]); light = np.array([.64, .575, .49]); deep = np.clip(blur(hole, 2.2 * S) * 1.25 - .2, 0, 1)
    a = np.clip(loose * .55 + sh * .55 + crumb * .85, 0, .92); c = soil[None, None] * (1 + .25 * g2[..., None]) * (1 - .6 * sh[..., None]); c = np.where((crumb > 0)[..., None], light * .72, c); c = c * (1 - lit[..., None]) + light * (.9 + .16 * g2[..., None]) * lit[..., None]; a = np.maximum(a, lit * .95)
    inn = dark * (2.2 - 1.2 * deep[..., None]) * (1 - wall[..., None]) + soil * .62 * (1 + .3 * g2[..., None]) * wall[..., None]; c = c * (1 - hole[..., None]) + hole[..., None] * inn; a = np.maximum(a, hole)
    e = np.clip(np.minimum(np.arange(H), np.arange(H)[::-1]) / (9. * S), 0, 1)[:, None]; a = a * e; O = np.dstack([np.clip(c, 0, 1) * a[..., None], a]); O = O.reshape(h, S, w, S, 4).mean((1, 3)); al = O[..., 3:]; O[..., :3] = O[..., :3] / np.maximum(al, 1e-4); return Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
def furrow(v, w=CW, h=CH, S=3):
    """the same break in sand: no hole with an edge but a furrow whose sides have run in, steep and damp in the middle, fading out into the dry; the light comes from above left"""
    a = np.asarray(crack(v, w, h, 2).resize((w * S, h * S), Image.BICUBIC), np.float64) / 255; c = a[..., :3].mean(2); hole = np.clip((a[..., 3] - .80) / .15, 0, 1) * np.clip((.24 - c) / .10, 0, 1); q = np.random.RandomState(900 + v); W, H = w * S, h * S
    u, n1, n2, n3 = noise(q, W, H, 5 * S), noise(q, W, H, 2.2 * S), noise(q, W, H, .45 * S), noise(q, W, H, 1.1 * S); d = np.clip(blur(hole, 2.4 * S) * 1.2, 0, 1) * .34 + np.clip(blur(hole, 6.2 * S) * 1.7, 0, 1) * .66; d = np.clip(d * (1 + .22 * u + .14 * n1), 0, 1)
    ys, xs = np.mgrid[0:H, 0:W]; d = d[np.clip(ys + (.7 * S * n1).astype(int), 0, H - 1), np.clip(xs + (1.3 * S * u).astype(int), 0, W - 1)]; d = blur(d, .5 * S)   # slips, in tongues
    z = -d * 6.5 * S + .10 * S * n2; gy_, gx = np.gradient(blur(z, 1.2 * S)); L = np.array([-.42, -.50, .76]); nn = np.sqrt(gx ** 2 + gy_ ** 2 + 1); sh = (-gx * L[0] - gy_ * L[1] + L[2]) / nn / L[2]; lip = np.clip(blur(hole, 7 * S) * 1.9 - d * 1.5, 0, 1)
    wet = np.clip((d - .24 + .08 * n1) / .42, 0, 1)[..., None]; dry, damp, deep = np.array([130, 113, 76]) / 255., np.array([93, 75, 46]) / 255., np.array([62, 48, 29]) / 255.; k = np.clip((d - .62) / .34, 0, 1)[..., None]; col = dry * (1 - wet) + (damp * (1 - k) + deep * k) * wet
    col = col * np.clip(sh, .58, 1.30)[..., None] * (1 + .055 * n2 + .05 * n3)[..., None] * (1 + .05 * lip[..., None]); crumb = (n3 > 1.9) * np.clip(blur(hole, 6 * S) * 2.6, 0, 1) * (d < .5); col = np.where((crumb > .2)[..., None], damp * (.9 + .25 * n2[..., None]), col)
    al = np.clip((d - .035) / .24 + .10 * n3 * (d > .03), 0, 1); al = np.maximum(al, np.clip(lip * .30, 0, .3)); al = np.maximum(al, (crumb > .2) * .85); e = np.clip(np.minimum(np.arange(H), np.arange(H)[::-1]) / (9. * S), 0, 1)[:, None]; al = al * e
    # dry sand is not painted: only light and shade lie on it, so that the ripples of the ground itself go on into the furrow
    w_ = blur(np.clip((d - .50 + .04 * n1) / .34, 0, 1), .8 * S); w_ = np.maximum(w_, (crumb > .2) * .9); s_ = 1 + (sh - 1) * 1.25 + .05 * n2 * np.clip(d * 5, 0, 1); env = np.clip(d / .10, 0, 1); dk = np.clip(1 - s_, 0, .62) * env; lt = np.clip(s_ - 1, 0, .5) * env + lip * .10; sa_ = dk + lt; sc_ = np.array([.10, .07, .03]) * dk[..., None] + np.array([1., .88, .62]) * lt[..., None]
    w_ = w_ * e; sa_ = np.clip(sa_, 0, 1) * e; sc_ = sc_ * e[..., None]; al = w_ + (1 - w_) * sa_; O = np.dstack([np.clip(col, 0, 1) * w_[..., None] + (1 - w_[..., None]) * sc_, al]).reshape(h, S, w, S, 4).mean((1, 3)); O[..., :3] /= np.maximum(O[..., 3:], 1e-4); return Image.fromarray((np.clip(O, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
HQ = None
def hay(p):   # the meadow's own tone: dark between the tufts, the straw pale and not orange, as far apart as they lie in the ground beside it
    global HQ
    def lum(p): al = p[..., 3]; A = np.maximum(blur(al, .7), .05); return blur(p[..., :3].mean(2) * al, .7) / A
    if HQ is None: HQ = np.quantile(np.concatenate([(lambda q: lum(q)[q[..., 3] > .9])(np.asarray(I(f'dr_{v}_6'), np.float64) / 255) for v in range(6)]), [0, .1, .5, .9, 1])
    l = lum(p); l = np.interp(l * (HQ[2] / np.median(l[p[..., 3] > .9])) ** .6, HQ, np.array([13, 25, 47, 86, 132]) / 255); own = p[..., :3] / np.maximum(p[..., :3].mean(2, keepdims=True), .02)
    hue = np.stack([np.interp(l, [.07, .2, .48], x) for x in ((1.34, 1.31, 1.275), (1.16, 1.12, 1.095), (.50, .57, .63))], 2); return np.clip(l[..., None] * (hue * .9 + own * .1), 0, 1)
def slab(k, v, f, gain):   # as bright as the ground it was broken out of; its grain and its planes, which the small size takes from it, are brought out again
    p = np.asarray(I(f'{k}_{v}_{f}'), np.float64) / 255; c = p[..., :3]; al = p[..., 3:]; L = (c * al).mean(2) / np.maximum(al[..., 0], .05); u = (al[..., 0] > .9); o = 0
    for s, a in ((1.6, .7), (8, .5)) if k == 'so' else ((1.6, .12), (8, .45)): A = np.maximum(blur(al[..., 0], s), .05); o = o + a * (L - blur(L * al[..., 0], s) / A)
    hi = c.max(2, keepdims=True); sat = (hi - c.min(2, keepdims=True)) / np.maximum(hi, .02); brown = np.clip((sat - .24) / .14, 0, 1) * (c[..., :1] > c[..., 2:]); gain = gain * np.ones(3) if k != 'st' else gain + (.95 - gain) * brown   # the earth under the paving keeps its own brightness
    if k == 'so': cold = np.clip((c[..., 2:] - c[..., :1]) * 30 + .6, 0, 1); c = c * (1 - cold) + c.mean(2, keepdims=True) * np.array([.80, .60, .44]) * cold   # the hole: earth, not slate
    if k == 'sa': o = o * .25; u = u & False
    c = np.clip(c * np.clip(1 + o / np.maximum(L, .08), .5, 1.7)[..., None] * gain, 0, .82) if k not in ('gr', 'dr') else np.clip(c * gain, 0, 1); c = np.where(u[..., None], np.maximum(c, np.array([.034, .025, .018])), c)
    if k == 'dr': c = hay(p)
    if k == 'sa':   # its dry back is the ground itself, lifted: light and shade alone. What is damp, and the crumbs, keep a colour of their own
        r = c.mean(2) / (np.array([130, 113, 76]).mean() / 255); w = 1 - np.clip((r - .42) / .22, 0, 1); dk, lt = np.clip(1 - r, 0, 1) * .9, np.clip(r - 1, 0, .4); a = p[..., 3]; sa_ = (dk + lt); al_ = w + (1 - w) * sa_
        c = (c * w[..., None] + (1 - w[..., None]) * (np.array([.10, .07, .03]) * dk[..., None] + np.array([1., .88, .62]) * lt[..., None])) / np.maximum(al_, 1e-3)[..., None]; p = np.dstack([p[..., :3], a * al_])
    return Image.fromarray((np.dstack([c, np.clip((p[..., 3] - .05) / .95, 0, 1)]) * 255 + .5).astype(np.uint8), 'RGBA')
def mean(k, lo=0):   # of what is solid at rest; lo: of its brighter part only
    a = np.concatenate([np.asarray(I(f'{k}_{v}_6'), np.float64).reshape(-1, 4) for v in range(6)]); a = a[a[:, 3] > 230][:, :3]; l = a.mean(1); return a[l >= np.quantile(l, lo)].mean(0)
def box(L): b = [p.getchannel('A').point(lambda v: 255 * (v > 6)).getbbox() for p in L]; return min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)
pm = 288 / 4.2; gy = 116 + .35 * math.cos(.5) * pm; GR = lambda c: np.asarray(c) / 255.
def sheet(name, ks, gains, rim, col):   # six rows of seven; to the right of them, half as large, the edge that catches the light by night
    B = [[[slab(k, v, f, g) for f in range(7)] for v in range(6)] for k, g in zip(ks, gains)]; b = [box([p for S in B for p in S[v]]) for v in range(6)]; x0 = min(q[0] for q in b); w = max(q[2] for q in b) - x0; x0 -= x0 % 2; w += w % 2 + 2; T = [0]
    for q in b: T.append(T[-1] + (q[3] - q[1] + 3) // 2 * 2)
    for k, S in zip(ks, B):
        r = k not in ('gr', 'dr'); O = Image.new('RGBA', (w * 7 + (w // 2 * 7 if r else 0), T[-1]))
        for v in range(6):
            for f in range(7):
                O.paste(S[v][f].crop((x0, b[v][1], x0 + w, b[v][1] + T[v + 1] - T[v])), (f * w, T[v]))
                if r: a = np.asarray(I(f'{rim}_{v}_{f}'), np.float64) / 255; a = a[..., 0] * a[..., 3]; t = np.asarray(S[v][f], np.float64)[..., :3].mean(2); a = a * np.clip(t / max(1., t[a > .3].mean() if (a > .3).any() else 1) * .8 + .28 * noise(np.random.RandomState(v), *a.shape[::-1], 1.6) - .05, .06, 1.25); h = T[v + 1] - T[v]; m = Image.fromarray((np.clip(a * 1.15, 0, 1) * 255).astype(np.uint8)).crop((x0, b[v][1], x0 + w, b[v][1] + h)).resize((w // 2, h // 2), Image.BOX); e = Image.new('RGBA', m.size, col + (0,)); e.putalpha(m); O.paste(e, (w * 7 + f * (w // 2), T[v]))
        o = f'{OUT}_{k}.webp'; O.save(o, quality=86, alpha_quality=90, method=6); O.save(os.path.join(IN, f'sheet_{k}.png')); print(o, O.size, os.path.getsize(o) // 1024, 'KB')
    # w: how wide a picture is, where its ground point lies across; rows: [top of the row in the sheet, height, where the ground point lies down in it]
    print(f"{name}: {{ w: {w}, x: {144 - x0}, rows: [{', '.join(f'[{T[v]}, {T[v + 1] - T[v]}, {gy - b[v][1]:.0f}]' for v in range(6))}] }}")
g = lambda k, want, lo=0: want / mean(k, lo).mean()
ONE = sys.argv[3:]; ONE = [a for a in ONE if a[0] != '-']; go = lambda k: not ONE or k in ONE
if go('st'): sheet('st', ['st'], [np.array([84, 75, 60]) / mean('st', .45)], 'rs', (150, 134, 110));
if go('so'): sheet('so', ['so', 'gr', 'dr'], [np.array([78, 60, 43]) / mean('so'), np.array([40, 48, 22]) / mean('gr'), np.array([66, 59, 29]) / mean('dr').mean() * np.array([.78, .84, .95]) * .9], 'ro', (150, 122, 86))
if go('sa'): a = np.asarray(I('sa_flat'), np.float64)[150:210, 40:248, :3].mean((0, 1)); sheet('sa', ['sa'], [np.array([130, 113, 76]) / a], 'ra', (176, 156, 112))
if '-sand' in sys.argv:
    O = Image.new('RGBA', (CW * 4, CH * 2)); [O.paste(furrow(v), (v % 4 * CW, v // 4 * CH)) for v in range(6)]
    for i in range(6): a = np.asarray(I(f'qs_{i}').resize((48, 48), Image.LANCZOS).rotate(i * 47, Image.BICUBIC), np.float64) / 255; l = a[..., :3].mean(2); l = l / max(.01, l[a[..., 3] > .9].mean()); a[..., :3] = np.clip((np.array([96, 77, 48]) if i % 3 else np.array([124, 106, 70])) / 255 * l[..., None], 0, 1); O.paste(Image.fromarray((a * 255 + .5).astype(np.uint8), 'RGBA'), (CW * 2 + i * 48, CH))
    O.save(OUT + '_sc.webp', quality=86, alpha_quality=90, method=6); O.save(os.path.join(IN, 'sheet_sc.png')); print(O.size, os.path.getsize(OUT + '_sc.webp') // 1024, 'KB')
if '-cracks' in sys.argv:
    O = Image.new('RGBA', (CW * 4, CH * 2)); [O.paste(crack(v), (v % 4 * CW, v // 4 * CH)) for v in range(6)]; [O.paste(Image.fromarray((np.asarray(I(f'qs_{i}').resize((48, 48), Image.LANCZOS)) * np.array([.94, .87, .78, 1])).astype(np.uint8), 'RGBA'), (CW * 2 + i * 48, CH)) for i in range(6)]
    O.save(OUT + '.webp', quality=88, alpha_quality=92, method=6); print(O.size, os.path.getsize(OUT + '.webp') // 1024, 'KB')
print(f'a metre: {pm:.1f}')
