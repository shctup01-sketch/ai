# Gives the painted effect sheets a material: python tools/fx/grade.py <folder with the clean sheets> <out folder> [name …]
# Ice was one flat cyan, the hole a glossy violet toy, the sword of judgement white plastic. Ice: dark and smoky inside, pale only where an edge takes the light, rime and cracks in it, dark where it stands in the ground.
# The hole: ash and dull violet fire drawn out in torn strands. The sword: old steel, dented and scoured, the gilt rubbed off. Places and outlines stay, so the page needs no new numbers
import sys, os
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1:3]; W = sys.argv[3:]; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def load(n): return np.asarray(Image.open(os.path.join(SRC, n + '.webp')).convert('RGBA')).astype(np.float32) / 255
def save(n, a, q=90): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, n + '.webp'), quality=q, alpha_quality=93, method=6); print(n, os.path.getsize(os.path.join(OUT, n + '.webp')) // 1024, 'KB')
def blur(a, r):
    k = max(1, int(r * 3 + .5)); g = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r)); g /= g.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, k, 'edge'), g, 'valid'), ax, a)
    return a
def noise(h, w, cells, seed):
    R = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); s = 0
    for cy, cx, k in cells: g = R.random((int(h / cy) + 3, int(w / cx) + 3)).astype(np.float32); o += k * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)); s += k
    return o / s
def ramp(L, R): R = np.array(R, np.float32); return np.stack([np.interp(L, R[:, 0], R[:, i]) for i in (1, 2, 3)], -1) / 255
def lum(c): return (c * [.30, .52, .18]).sum(-1)
def stretch(L, a, lo=3, hi=98): v = L[a > .5]; p, q = np.percentile(v, [lo, hi]); return np.clip((L - p) / max(.02, q - p), 0, 1)
ICE = [[0, 15, 23, 30], [.25, 40, 60, 73], [.5, 82, 114, 131], [.75, 142, 175, 190], [1, 226, 238, 242]]
def ice(A, x, y, w, h, fw, fh, seed, foot=.35, crisp=.5, top=1., deep=1.35):
    f = A[y:y + h, x:x + w]; c, a = f[..., :3], f[..., 3]
    if a.max() < .1: return
    L = stretch(lum(c), a); L = np.clip(L + crisp * (L - blur(L, 2.2)) * 2.2, 0, 1) ** deep * top; n = noise(h, w, ((26, 9, 1), (12, 5, .7), (4, 3, .5)), seed); v = noise(h, w, ((18, 18, 1), (7, 7, .8)), seed + 5)
    L = np.clip(L * (.70 + .55 * n) + .05 * (v - .5), 0, 1); cr = 1 - np.abs(v * 2 - 1); L = L + .42 * sm(.955, .995, cr) * (1 - L); yy = (np.arange(h) % fh / fh)[:, None]; L = L * (1 - foot * sm(.55, .95, yy)); f[..., :3] = .9 * ramp(L, ICE) + .1 * c * .7; f[..., 3] = a * (.90 + .10 * sm(.1, .5, L))
def ranger():
    A = load('ranger'); ice(A, 1344, 128, 224, 136, 224, 136, 3, .15, .3, .80); ice(A, 0, 368, 1152, 224, 288, 224, 7, .5); ice(A, 640, 0, 320, 56, 320, 56, 9, 0)
    f = A[736:912, 0:1056]; n = noise(176, 1056, ((9, 9, 1), (4, 4, .8)), 21); n = np.tile(n[:, :176], (1, 6)); L = np.clip(lum(f[..., :3]) * 1.5, 0, 1); f[..., :3] = ramp(L * (.62 + .6 * n), [[0, 22, 6, 4], [.35, 104, 20, 10], [.7, 196, 60, 22], [1, 246, 168, 92]]); f[..., 3] *= .35 + .65 * sm(.22, .50, n); save('ranger', A)
def prison(): A = load('prison'); f = A[:540]; ice(A, 0, 0, 1728, 540, 432, 270, 11, 0, .32, 1., 1.15); ice(A, 0, 540, 480, 224, 160, 224, 13, .35, .5, 1., .75); s = A[540:, 480:]; s[..., :3] = s[..., :3] * [.80, .85, .88]; save('prison', A)
def hole():
    A = load('hole'); h, w = A.shape[:2]; c, a = A[..., :3].copy(), A[..., 3].copy(); dark = lum(c) < .06; soft = blur(dark.astype(np.float32), 1.1)[..., None]; L = np.clip(lum(c) * 1.25, 0, 1); n = np.zeros((h, w), np.float32)
    for i in range(16):   # strands torn along the turn of the disk; one set of folds, slid on from frame to frame, closing after sixteen
        y, x = i // 4 * 176, i % 4 * 400; yy, xx = np.mgrid[0:176, 0:400].astype(np.float32); u = (xx - 200) / 200; v = (yy - 88) / 88 * 2.1; r = np.hypot(u, v); an = np.arctan2(v, u) / (2 * np.pi); G = TILE; gh, gw = G.shape; n[y:y + 176, x:x + 400] = G[(np.round(r * 95) % gh).astype(int), (np.round((an + .30 * r + i / 16) * gw) % gw).astype(int)]
    for i in range(12): y, x = 704 + i // 4 * 192, i % 4 * 400; n[y:y + 192, x:x + 400] = .62
    L = np.clip(L * (.38 + 1.05 * n), 0, 1); col = ramp(L ** 1.15, [[0, 7, 6, 9], [.2, 34, 26, 44], [.45, 74, 50, 96], [.72, 122, 84, 138], [.92, 186, 142, 168], [1, 236, 204, 200]]); A[..., :3] = col * (1 - soft) + c * .6 * soft; thin = a < .96; A[..., 3] = np.where(thin & ~dark, a * sm(.22, .55, n + .35 * L), a); save('hole', A)
def tile(h, w, cy, cx, seed):   # closes on itself both ways
    R = np.random.default_rng(seed); o = 0; s = 0
    for k, q in ((1, 1), (.5, .7), (.25, .5)):
        ny, nx = max(2, round(h / cy / k)), max(2, round(w / cx / k)); g = R.random((ny, nx)); y = np.arange(h) / h * ny; x = np.arange(w) / w * nx; y0 = y.astype(int); x0 = x.astype(int); fy = (y - y0)[:, None]; fx = (x - x0)[None]; fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx); p = lambda j, i: g[np.ix_((y0 + j) % ny, (x0 + i) % nx)]; o = o + q * ((p(0, 0) * (1 - fx) + p(0, 1) * fx) * (1 - fy) + (p(1, 0) * (1 - fx) + p(1, 1) * fx) * fy); s += q
    return o / s
TILE = np.clip((tile(128, 720, 9, 90, 4) - .5) * 1.7 + .5, 0, 1)
def judge():
    S = load('judge_sword'); c, a = S[..., :3], S[..., 3]; h, w = a.shape; L = stretch(lum(c), a, 1, 99); L = np.clip(L + .8 * (L - blur(L, max(1, w / 60))), 0, 1); sat = c.max(-1) - c.min(-1); n = noise(h, w, ((w / 5, w / 9, 1), (w / 14, w / 24, .8), (w / 40, w / 50, .6)), 3); sc = noise(h, w, ((w * 1.1, w / 60, 1), (w * .5, w / 90, .8)), 8)
    st = ramp(np.clip(L * (.52 + .50 * n) * (.84 + .32 * sc), 0, 1) ** 1.25, [[0, 12, 12, 14], [.3, 52, 53, 56], [.6, 112, 112, 112], [.85, 182, 180, 172], [1, 244, 238, 222]]); gd = ramp(np.clip(L * (.6 + .5 * n), 0, 1) ** 1.2, [[0, 18, 12, 6], [.4, 92, 64, 28], [.75, 176, 134, 66], [1, 244, 214, 150]]); k = np.clip(sm(.16, .34, sat) * sm(.30, .55, n + .15), 0, 1)[..., None]; S[..., :3] = st * (1 - k) + gd * k; save('judge_sword', S)
    A = load('judge'); f = A[:320]; L = lum(f[..., :3]); f[..., :3] = .72 * ramp(np.clip(L, 0, 1), [[0, 12, 12, 16], [.4, 62, 62, 72], [.7, 146, 128, 104], [1, 250, 226, 176]]) + .28 * f[..., :3] * .8
    f = A[992:1146, 0:320]; n = noise(154, 320, ((7, 14, 1), (3, 6, .8)), 31); f[..., 3] *= sm(.24, .52, n); f[..., :3] *= [.86, .76, .62]; save('judge', A)
def grace():
    A = load('grace'); f = A[0:120, 480:1056]; L = stretch(lum(f[..., :3]), f[..., 3]); n = noise(120, 576, ((14, 6, 1), (5, 4, .8)), 5); f[..., :3] = ramp(np.clip(L * (.6 + .6 * n), 0, 1), [[0, 18, 12, 26], [.4, 66, 48, 88], [.75, 132, 108, 158], [1, 228, 214, 238]])
    f = A[352:608]; L = lum(f[..., :3]); f[..., :3] = .75 * ramp(np.clip(L * 1.15, 0, 1), [[0, 8, 6, 11], [.3, 48, 36, 62], [.65, 124, 98, 142], [1, 236, 218, 226]]) + .25 * f[..., :3]
    f = A[0:352, 0:480]; n = noise(352, 480, ((9, 9, 1), (4, 4, .8)), 6); f[..., :3] *= (.55 + .55 * n)[..., None] * [.95, .86, .74]; save('grace', A)
def nature():   # leaves, flowers and young trees of a real wood at dusk; the claws and the wind keep their white
    A = load('nature')
    for y0, y1, x1 in ((0, 80, 1280), (80, 304, 560), (304, 1568, 1776)):
        f = A[y0:y1, :x1]; c = f[..., :3]; L = lum(c)[..., None]; c = L + (c - L) * .56; n = noise(y1 - y0, x1, ((9, 9, 1), (4, 4, .7)), y0 + 1)[..., None]; f[..., :3] = c * np.array([.80, .70, .62]) * (.50 + .42 * L + .16 * n)
    save('nature', A)
for n in W or ('ranger', 'prison', 'hole', 'judge', 'grace'): globals()[n]()
