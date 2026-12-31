# Brings the effect sheets into the same world as the ground and the bodies: python tools/fx/worn.py <folder with the clean sheets> <out folder> [name …]
# Next to a dark, rough land the clean sheets looked pasted on: fire was one smooth yellow mass, a rune circle a drawing in even lines (Diablo II Resurrected: flames torn into
# tongues with the ground between them, dark red at the rim, a small bright heart). Fire: its inner folds are brought out, thin places open, the colours run from soot through
# deep red to a pale heart that stays small. Marks on the ground (fx.webp): the lines wear, break and swell as if burnt in. Every frame is treated alike, so the loops still close
import sys, os
import numpy as np
from PIL import Image, ImageFilter
SRC, OUT = sys.argv[1], sys.argv[2]
def load(n): return np.asarray(Image.open(os.path.join(SRC, n + '.webp')).convert('RGBA')).astype(np.float32) / 255
def save(n, a, q=88): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, n + '.webp'), quality=q, alpha_quality=92, method=5)
def blur(a, r):
    k = max(1, int(r * 3 + 0.5)); g = np.exp(-np.arange(-k, k + 1) ** 2 / (2 * r * r)); g /= g.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, k, 'edge'), g, 'valid'), ax, a)
    return a.astype(np.float32)
def noise(h, w, cells, seed):   # value noise, 0..1, several sizes laid over one another
    R = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); s = 0
    for c, k in cells:
        g = R.random((int(h / c) + 3, int(w / c) + 3)).astype(np.float32); o += k * np.asarray(Image.fromarray(g, 'F').resize((w, h), Image.BICUBIC)); s += k
    return o / s
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
RAMP = np.array([[0.00, 14, 7, 6], [0.14, 58, 12, 5], [0.30, 134, 27, 6], [0.48, 208, 66, 10], [0.66, 244, 122, 24], [0.82, 254, 184, 74], [1.00, 255, 236, 178]], np.float32)
def ramp(h): return np.stack([np.interp(h, RAMP[:, 0], RAMP[:, i]) for i in (1, 2, 3)], -1) / 255
def tile(h, w, cy, cx, seed):   # smooth noise that closes on itself both ways; three lattices of unlike pitch over one another, or the folds would run in straight courses like bricks
    return np.clip((lattice(h, w, cy, cx, seed) + lattice(h, w, cy * 0.77, cx * 1.31, seed + 50) + lattice(h, w, cy * 1.29, cx * 0.79, seed + 90) - 1.5) * 0.62 + 0.5, 0, 1)
def lattice(h, w, cy, cx, seed):
    R = np.random.default_rng(seed); ny, nx = max(2, round(h / cy)), max(2, round(w / cx)); g = R.random((ny, nx)).astype(np.float32); y = np.arange(h) / h * ny; x = np.arange(w) / w * nx
    y0 = y.astype(int); x0 = x.astype(int); fy = (y - y0); fx = (x - x0); fy = (fy * fy * (3 - 2 * fy))[:, None]; fx = (fx * fx * (3 - 2 * fx))[None]; q = lambda j, i: g[np.ix_((y0 + j) % ny, (x0 + i) % nx)]
    return (q(0, 0) * (1 - fx) + q(0, 1) * fx) * (1 - fy) + (q(1, 0) * (1 - fx) + q(1, 1) * fx) * fy
def pick(n, y, x): h, w = n.shape; return n[np.round(y).astype(int) % h, np.round(x).astype(int) % w]
def fire(a, frames, seed, loop, way='up', hot=1.0, tall=0.4, calm=0):   # loop: frames after which the drift of the folds closes; calm: the first frames, a burst still one mass, keep whole
    x, y, w, h = frames[0]; s = min(w, h) / 144; H, W = h * 2, w * 2; up = way == 'up'; k = 3.0   # folds are long the way the flame runs
    sheet = lambda c, q: tile(H, W, c * s * (k if up else 1), c * s * (1 if up else k), seed + q); big, mid, fine = sheet(30, 0), sheet(15, 1), sheet(6.5, 2)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for i, (x, y, w, h) in enumerate(frames):
        f = a[y:y + h, x:x + w]; al = f[..., 3].copy()
        if al.max() < 0.02: continue
        rgb = f[..., :3]; L = (rgb * [0.55, 0.40, 0.05]).sum(-1); fl = smooth(L * al, 0.06, 0.30); m = L * al; b1 = blur(m, 5 * s); b2 = blur(m, 12 * s); gy, gx = np.gradient(blur(m, 3 * s)); p = i / loop
        sy, sx = ((p * H, 0) if up else (0, p * W)); wy, wx = yy + gy * 160 * s, xx + gx * 160 * s   # the folds bend round the billows the simulation made
        n1 = pick(big, wy + sy, wx + sx); w1 = (n1 - 0.5) * 26 * s; n2 = pick(mid, wy + 2 * sy + w1, wx + 2 * sx + w1); n3 = pick(fine, wy + 3 * sy + w1, wx + 3 * sx - w1)
        ridge = (1 - np.abs(n2 * 2 - 1)) ** 1.35; r3 = (1 - np.abs(n3 * 2 - 1)) ** 1.5; fold = 0.52 * ridge + 0.24 * n1 + 0.24 * r3   # bright strands with dark between them
        ht = 1 - yy / h if up else xx / w * 0; deep = 0.55 * b1 + 0.45 * b2
        t = (deep * 1.18 - 0.10) * (1 - tall * ht) * hot + (fold - 0.52) * 1.45 * min(1, (i + 1) / calm if calm else 1) * (1 - 0.35 * deep) + (m - b1) * 1.2; t = np.clip(t, 0, 1)
        # where the flame opens one sees the smoke that hangs round it, not a hole in the smoke with a pale rim
        w0 = 1 - fl; ws = blur(w0, 9 * s) + 0.02; sa = np.where(w0 > 0.98, al, blur(al * w0, 9 * s) / ws); sc = np.clip(np.stack([blur(rgb[..., c] * al * w0, 9 * s) for c in range(3)], -1) / np.maximum(blur(al * w0, 9 * s), 0.004)[..., None], 0, 0.22)
        fa = al * fl * smooth(t, 0.05, 0.34); out = fa + sa * (1 - fa)
        f[..., :3] = (ramp(t) * fa[..., None] + np.where((w0 > 0.98)[..., None], np.minimum(rgb, 0.25), sc) * 0.75 * (sa * (1 - fa))[..., None]) / np.maximum(out, 0.004)[..., None]; f[..., 3] = out
    return a
def grid(x0, y0, w, h, nx, ny): return [(x0 + i * w, y0 + j * h, w, h) for j in range(ny) for i in range(nx)]
def lines(f, seed, wear):   # a drawn mark: worn, broken, swollen here and there, the thin lines nearly gone in places
    h, w = f.shape[:2]; al = f[..., 3]; big = noise(h, w, ((46, 1), (22, 0.8)), seed); fine = noise(h, w, ((7, 1), (3, 0.8)), seed + 1)
    fat = np.maximum(al, blur(al, 1.1) * 1.5 * smooth(big, 0.5, 0.75)); rough = 0.42 + 0.58 * smooth(fine + (big - 0.5) * 0.9, 0.30, 0.62)
    f[..., 3] = np.clip(fat, 0, 1) * (1 - wear + wear * rough * (0.35 + 0.65 * smooth(big, 0.30, 0.55))) * 0.94
def main(n):
    a = load(n)
    if n == 'pillar': fire(a, grid(0, 0, 144, 288, 12, 4), 11, 24, 'up', 1.0, 0.5)
    elif n == 'ball': fire(a, grid(0, 0, 256, 96, 4, 4), 23, 16, "left", 0.80, 0); fire(a, grid(0, 384, 128, 128, 8, 2), 31, 40, "up", 0.84, 0, 9)
    elif n == 'fx':
        import json; P = json.load(open(os.path.join(os.path.dirname(__file__), '../../rpg/fx/fx.json')))
        for k, w in dict(circle=0.85, holy=0.85, frost=0.8, flare=0.5, spike=0.5, ring=0.75, ripple=0.75, swirl=0.5, vortex=0.45, scorch=0.3, hit=0.4, flash1=0.35, flash3=0.35).items():
            x, y, ww, hh = P[k]; lines(a[y:y + hh, x:x + ww], sum(map(ord, k)), w)
    save(n, a)
for n in sys.argv[3:] or ('pillar', 'ball', 'fx'): main(n); print(n, os.path.getsize(os.path.join(OUT, n + '.webp')))
