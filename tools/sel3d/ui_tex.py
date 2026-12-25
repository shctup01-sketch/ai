"""Self-made UI materials for the character creation screen (no outside images): worn bronze frames with rivets,
a dark slate plate, leather and enamel button plates, a four-point star boss.   python3 tools/sel3d/ui_tex.py rpg/sel3d/ui"""
import sys, numpy as np
from PIL import Image
out = sys.argv[1]; R = np.random.default_rng(7)
# the metal of the frames: base, the polished one for a chosen card, the boss, the colour of the glint, how much patina
METALS = { 'bronze': ((0.62, 0.45, 0.23), (0.95, 0.74, 0.40), (0.84, 0.63, 0.31), (1.0, 0.9, 0.7), 1.0),
           'iron':   ((0.21, 0.22, 0.235), (0.60, 0.63, 0.68), (0.46, 0.48, 0.52), (0.86, 0.92, 1.0), 0.0),
           'pewter': ((0.47, 0.47, 0.46), (0.80, 0.80, 0.78), (0.64, 0.64, 0.62), (1.0, 1.0, 0.96), 0.25),
           'rust':   ((0.34, 0.255, 0.15), (0.64, 0.49, 0.27), (0.50, 0.38, 0.21), (0.9, 0.78, 0.58), 1.7) }
BRONZE, M_ON, M_BOSS, GLINT, PATINA = METALS[sys.argv[2] if len(sys.argv) > 2 else 'iron']        # iron is the one in the game

def noise(n, beta, seed):            # tileable noise in 0..1 (spectrum 1/f^beta)
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n); fx, fy = np.meshgrid(f, f); k = np.hypot(fx, fy); k[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) / k ** beta).real; a -= a.min(); return a / a.max()
def up(a, w, h): return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
def shade(H, k=1.0, L=(-0.5, -0.7, 0.55)):      # light from the upper left on a height field -> diffuse, specular
    gy, gx = np.gradient(H * k); n = np.dstack([-gx, -gy, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    l = np.array(L) / np.linalg.norm(L); d = np.clip((n * l).sum(2), 0, 1); hv = l + np.array([0, 0, 1]); hv /= np.linalg.norm(hv); s = np.clip((n * hv).sum(2), 0, 1) ** 26
    return d, s
def scratches(w, h, n, seed, ln=(6, 26)):
    r = np.random.default_rng(seed); im = Image.new('L', (w, h), 0); from PIL import ImageDraw; d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, a, l = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 3.14), r.uniform(*ln); d.line([x, y, x + np.cos(a) * l, y + np.sin(a) * l], fill=int(r.uniform(90, 255)), width=1)
    return np.asarray(im, float) / 255
def save(name, rgb, a=None, q=90):
    rgb = np.clip(rgb, 0, 1); arr = np.dstack([rgb, a[..., None] if a is not None else np.ones(rgb.shape[:2] + (1,))]) if a is not None else rgb
    Image.fromarray((arr * 255).astype(np.uint8)).save(f'{out}/{name}.webp', quality=q, method=6, exact=True); print(name, arr.shape)

def metal(H, base, seed, grime=0.5, k=1.6):     # aged cast metal: hammered grain, dark in the hollows, bright worn edges
    h, w = H.shape; g = up(noise(128, 1.6, seed), w, h); f = up(noise(128, 0.7, seed + 1), w, h); H2 = H + (g - 0.5) * 0.9 + (f - 0.5) * 0.35 - scratches(w, h, int(w * h / 260), seed + 2) * 0.5
    d, s = shade(H2, k); edge = np.clip(np.hypot(*np.gradient(H)) * 0.5, 0, 1)                       # where the form turns: worn bright
    hollow = np.clip((H.max() - H) / (np.ptp(H) + 1e-6), 0, 1)
    c = np.array(base)[None, None] * (0.34 + 0.86 * d[..., None]); c *= (1 - grime * 0.55 * hollow[..., None] * (0.5 + g[..., None]))
    c = c * (1 - 0.3 * (g[..., None] > 0.66) * grime) + s[..., None] * np.array(GLINT) * (0.55 + 0.6 * edge[..., None])
    pat = np.clip((up(noise(64, 2.2, seed + 5), w, h) - 0.62) * 5, 0, 1) * hollow * grime * PATINA                      # a breath of verdigris in the hollows
    pat = np.clip(pat, 0, 1); return c * (1 - 0.5 * pat[..., None]) + np.array([0.16, 0.3, 0.26]) * 0.5 * pat[..., None]

def frame(S, B, prof, rivets=(), rr=5.0):        # height field of a moulded frame: profile over the distance from the outer edge
    y, x = np.mgrid[0:S, 0:S] + 0.5; d = np.minimum.reduce([x, y, S - x, S - y]); H = np.interp(d, [p[0] for p in prof], [p[1] for p in prof])
    for cx, cy in rivets: q = np.hypot(x - cx, y - cy); H = np.maximum(H, np.where(q < rr, prof[2][1] + np.sqrt(np.clip(rr * rr - q * q, 0, None)) * 0.9, 0)); H -= np.exp(-((q - rr - 1.2) / 1.1) ** 2) * 1.2
    return H, d

# 1. the panel frame: a heavy bronze moulding, rivets in the corners (9-slice, border 40 of 160)
S, B = 160, 40; prof = [(0, 0), (3, 5), (7, 6), (10, 3.2), (13, 3.0), (16, 6.5), (25, 7.0), (29, 4.0), (33, 4.4), (36, 1.2), (40, 0)]
H, d = frame(S, B, prof, [(20.5, 20.5), (S - 20.5, 20.5), (20.5, S - 20.5), (S - 20.5, S - 20.5)], 4.6)
c = metal(H, BRONZE, 11); a = np.clip((B - 0.5 - d) / 1.5, 0, 1) * np.clip(d / 1.2, 0, 1)
sh = np.clip(1 - (d - B) / 14, 0, 1) * (d >= B - 1); a2 = np.maximum(a, sh * 0.62 * (1 - a)); c = c * a[..., None]                   # the frame throws a shadow onto the plate inside
save('frame', c / np.maximum(a2, 1e-3)[..., None] * (a[..., None] > 0) , a2)
# 2. the thin frame for cards, inputs and small buttons (border 14 of 64)
S, B = 64, 14; prof = [(0, 0), (2, 3.2), (5, 3.6), (7, 1.6), (9, 3.4), (11, 2.2), (14, 0)]
H, d = frame(S, B, prof); c = metal(H, BRONZE, 21, 0.6, 1.9); a = np.clip((B - 0.5 - d) / 1.2, 0, 1) * np.clip(d / 1.0, 0, 1); sh = np.clip(1 - (d - B) / 7, 0, 1) * (d >= B - 1); a2 = np.maximum(a, sh * 0.6 * (1 - a))
save('edge', c * (a[..., None] > 0), a2)
H, d = frame(S, B, prof); c = metal(H, M_ON, 22, 0.3, 2.1) * 1.08; save('edge_on', c * (a[..., None] > 0), a2)      # the chosen one: polished
# 2b. the middle frame for the play screen's plates and the windows: one bead, a flat and a bevel, so it still reads at 9 to 13 px (border 22 of 96)
S, B = 96, 22; prof = [(0, 0), (2, 4.4), (6, 5.2), (8, 2.3), (11, 2.5), (13, 5.0), (18, 5.3), (20, 1.4), (22, 0)]
H, d = frame(S, B, prof, [(11.5, 11.5), (S - 11.5, 11.5), (11.5, S - 11.5), (S - 11.5, S - 11.5)], 3.3)
c = metal(H, BRONZE, 15, 0.55, 1.8); a = np.clip((B - 0.5 - d) / 1.3, 0, 1) * np.clip(d / 1.0, 0, 1); sh = np.clip(1 - (d - B) / 9, 0, 1) * (d >= B - 1); a2 = np.maximum(a, sh * 0.6 * (1 - a)); c = c * a[..., None]
save('band', c / np.maximum(a2, 1e-3)[..., None] * (a[..., None] > 0), a2)
# 3. plates (tileable): dark slate for the panels, tooled leather for buttons, crimson enamel for the main button, parchment-dark for text wells
def plate(n, base, seed, rough=1.0, crack=0.5):
    g = noise(n, 1.9, seed); f = noise(n, 0.9, seed + 1); m = noise(n, 2.6, seed + 2); H = g * 9 * rough + f * 2.2 * rough
    ck = np.clip(1 - np.abs(noise(n, 2.1, seed + 3) - 0.5) * 34, 0, 1) * (noise(n, 2.4, seed + 4) > 0.55) * crack; H -= ck * 3
    d, s = shade(H, 0.9); c = np.array(base)[None, None] * (0.5 + 0.75 * d[..., None]) * (0.78 + 0.44 * m[..., None]); return c * (1 - 0.6 * ck[..., None]) + s[..., None] * 0.05
save('slate', plate(256, (0.27, 0.277, 0.29), 31), q=86)
lt = plate(128, (0.19, 0.17, 0.155), 41, 0.55, 0.9); save('leather', lt, q=86)
en = plate(128, (0.50, 0.085, 0.05), 51, 0.35, 0.35); save('enamel', en * 1.05, q=88)
save('well', plate(128, (0.07, 0.072, 0.078), 61, 0.7, 0.2), q=84)
# 4. the boss that sits on a frame: the four-point star over a ring of rune cuts, cast in bronze, the ground between sunk and dark
S = 192; y, x = np.mgrid[0:S, 0:S] + 0.5 - S / 2; r = np.hypot(x, y); th = np.arctan2(y, x)
def star(rot, tip, p):          # 1 on the ridge lines, 0 at the outline: a concave four-point star
    u, v = np.abs(x * np.cos(rot) + y * np.sin(rot)) / tip, np.abs(-x * np.sin(rot) + y * np.cos(rot)) / tip; return 1 - (u ** p + v ** p) ** (1 / p)
s4 = star(0, 78, 0.5); s4b = star(np.pi / 4, 50, 0.5)
H = np.where(r < 90, 3.0, 0) + np.exp(-((r - 84) / 4.5) ** 2) * 12 + np.exp(-((r - 70) / 2.2) ** 2) * 4 + np.exp(-((r - 58) / 1.8) ** 2) * 3
ticks = (np.abs(((th / (2 * np.pi) * 24 + 0.5) % 1) - 0.5) < 0.1) * (np.abs(r - 64) < 4.2); H -= ticks * 3.2
ground = (s4 <= 0) & (s4b <= 0) & (r < 56); H -= ground * 2.5
H += np.clip(s4b, 0, 1) * 30 * (s4 <= 0) + np.clip(s4, 0, 1) * 62 + (r < 9) * np.sqrt(np.clip(81 - r * r, 0, None)) * 1.6
c = metal(H, M_BOSS, 71, 0.9, 0.75); c *= np.where(ground, 0.42, 1.0)[..., None]; c += (np.clip(s4, 0, 1) ** 0.5 * 0.10)[..., None] * np.array([1, 0.85, 0.55])
a = np.clip((90.5 - r) / 1.6, 0, 1); save('boss', c * (a[..., None] > 0), a, 92)
