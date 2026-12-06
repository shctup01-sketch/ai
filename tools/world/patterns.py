# Tileable detail patterns the game lays over the ground colour ('overlay' blend, so mid grey changes nothing): one 512x256 tile per
# material, in world pixels (the ground seen at the game's pitch: 19.08 m across, 19.92 m deep).   python3 patterns.py <rpg/world>
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image
W, H = 512, 256; PX, PZ = 19.08, 19.92; rng = np.random.default_rng(7)
u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
def pn(fx, fz, seed):
    """periodic value noise with fx x fz cells over the tile"""
    r = np.random.default_rng(seed); g = r.random((fz, fx)); x = u * fx; z = v * fz; xi = np.floor(x).astype(int); zi = np.floor(z).astype(int); a = x - xi; b = z - zi; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b)
    return g[zi % fz, xi % fx] * (1 - a) * (1 - b) + g[zi % fz, (xi + 1) % fx] * a * (1 - b) + g[(zi + 1) % fz, xi % fx] * (1 - a) * b + g[(zi + 1) % fz, (xi + 1) % fx] * a * b
def pf(f, seed, o=4): return sum(pn(f * 2 ** k, f * 2 ** k, seed + k) * 0.5 ** k for k in range(o)) / sum(0.5 ** k for k in range(o))
def vor(n, seed, jit=1.0):
    """periodic Voronoi in ground metres: distance to nearest and second nearest site, id of the nearest"""
    r = np.random.default_rng(seed); p = r.random((n, 2)) * [PX, PZ]; P = np.concatenate([p + [dx * PX, dz * PZ] for dx in (-1, 0, 1) for dz in (-1, 0, 1)]); d, i = cKDTree(P).query(np.stack([u.ravel() * PX, v.ravel() * PZ], 1), k=2)
    return d[:, 0].reshape(H, W), d[:, 1].reshape(H, W), (i[:, 0] % n).reshape(H, W)
def strokes(n, ln, th, seed, spread=0.5, amp=1.0):
    """short blades of grass: thin strokes leaning mostly upward, light and dark"""
    r = np.random.default_rng(seed); a = np.zeros((H * 2, W * 2), np.float32)
    for k in range(n):
        x, y = r.random() * W * 2, r.random() * H * 2; ang = -1.5708 + (r.random() - 0.5) * spread * 2; L = ln * (0.5 + r.random()) * 2; c = (r.random() - 0.45) * amp
        for t in np.linspace(0, 1, int(L) + 1):
            xi = int(x + np.cos(ang) * L * t) % (W * 2); yi = int(y + np.sin(ang) * L * t * 0.6) % (H * 2); a[yi, xi] += c * (1 - t * 0.5)
            if th > 1: a[yi, (xi + 1) % (W * 2)] += c * 0.6
    return ndi.zoom(ndi.gaussian_filter(a, 0.6, mode='wrap'), 0.5, order=1)
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47
def out(name, a, k=1.0, lv=11):
    """centred, scaled, then drawn in a few flat tones with ordered dither — pixel art, like the props standing on it"""
    a = a - a.mean(); a = a / (np.abs(a).max() + 1e-6) * k * 1.3; yy, xx = np.mgrid[0:H, 0:W]; q = np.round((a * 0.5 + 0.5) * (lv - 1) + BAY[yy % 4, xx % 4] * 0.9) / (lv - 1) * 2 - 1
    Image.fromarray(np.clip(128 + q * 127, 0, 255).astype(np.uint8)).save('%s/m_%s.webp' % (sys.argv[1], name), lossless=True, method=6)
def dots(n, r0, r1, seed, lit=0.5):
    """small stones / clods: a lit top-left and a shaded bottom-right, so they stand up from the ground"""
    r = np.random.default_rng(seed); a = np.zeros((H, W), np.float32); yy, xx = np.mgrid[0:H, 0:W]
    for k in range(n):
        x, y, rad = r.random() * W, r.random() * H, r0 + r.random() * (r1 - r0); dx = (xx - x + W / 2) % W - W / 2; dy = ((yy - y + H / 2) % H - H / 2) * 1.7; m = dx * dx + dy * dy < rad * rad
        a[m] = lit + (-(dx[m] + dy[m]) / rad) * 0.5; sh = ((dx - rad * 0.5) ** 2 + (dy - rad * 0.6) ** 2 < rad * rad) & ~m; a[sh] = np.minimum(a[sh], -0.55)
    return a
d1, d2, vid = vor(900, 1); cob = np.clip((d2 - d1) / 0.11, 0, 1); tone = np.random.default_rng(2).random(900)[vid]
out('cobble', cob * 0.75 + (tone - 0.5) * 0.5 + (pf(40, 3, 3) - 0.5) * 0.35 - 0.35, 0.62)
d1, d2, vid = vor(170, 4); fl = np.clip((d2 - d1) / 0.09, 0, 1); tone = np.random.default_rng(5).random(170)[vid]
flag = fl * 0.8 + (tone - 0.5) * 0.45 + (pf(48, 6, 3) - 0.5) * 0.3 - 0.4; out('flag', flag, 0.55); out('dark', flag * 0.9 + (pf(20, 9, 3) - 0.5) * 0.2, 0.5)
clov = np.clip((pf(14, 14, 3) - 0.56) / 0.05, 0, 1)
out('grass', strokes(30000, 5, 1, 11) + strokes(5000, 10, 2, 15, 0.7, 1.7) * 0.9 + (pf(10, 12, 4) - 0.5) * 0.5 + (pf(64, 13, 2) - 0.5) * 0.3 - clov * 0.22 + dots(70, 1.5, 3.2, 16) * 0.8, 0.55)
out('litter', dots(260, 1.0, 2.2, 24, 0.3) * 0.7 + strokes(9000, 3, 2, 21, 3.0, 1.3) + (pf(24, 22, 4) - 0.5) * 0.7 + (pf(90, 23, 2) - 0.5) * 0.5, 0.5)
d1, d2, vid = vor(2600, 31); peb = np.clip(1 - d1 / 0.09, 0, 1) * (np.random.default_rng(32).random(2600)[vid] > 0.8)
out('soil', (pf(48, 33, 4) - 0.5) + (pf(128, 34, 2) - 0.5) * 0.7 + peb * 0.3 + dots(520, 1.2, 3.6, 36) * 0.9 - np.clip(1 - np.abs(pf(14, 35, 3) - 0.5) / 0.02, 0, 1) * 0.3, 0.42)
out('sand', dots(120, 1.0, 2.4, 45) * 0.5 + (pf(128, 41, 2) - 0.5) * 0.6 + np.sin((u * 26 + pf(6, 42, 3) * 3.0 + v * 3) * 6.283) * 0.22 * pf(5, 43, 2) + (pf(20, 44, 3) - 0.5) * 0.4, 0.3)
d1, d2, vid = vor(60, 51); crack = np.clip(1 - (d2 - d1) / 0.07, 0, 1); d1b, d2b, _ = vor(420, 52); crack2 = np.clip(1 - (d2b - d1b) / 0.035, 0, 1)
rock = (pf(18, 53, 5) - 0.5) * 1.1 + (pf(96, 54, 2) - 0.5) * 0.5 - crack * 0.6 - crack2 * 0.3; out('rock', rock, 0.55); out('cave', rock * 0.8 + (pf(40, 55, 3) - 0.5) * 0.4, 0.5)
out('snow', dots(60, 1.2, 2.6, 64, 0.2) * 0.35 + (pf(8, 61, 4) - 0.5) * 0.7 + (pf(160, 62, 1) > 0.93) * 0.5 + (pf(40, 63, 3) - 0.5) * 0.25, 0.22)
out('farm', np.sin((v * 40 - u * 40 * 0.0 + pf(8, 71, 2) * 0.6) * 6.283) * 0.5 + (pf(60, 72, 3) - 0.5) * 0.6, 0.4)
d1, d2, vid = vor(110, 81); out('ice', -np.clip(1 - (d2 - d1) / 0.05, 0, 1) * 0.8 + (pf(10, 82, 4) - 0.5) * 0.6 + (pf(90, 83, 2) - 0.5) * 0.2, 0.35)
d1, d2, vid = vor(240, 91); out('salt', np.clip(1 - (d2 - d1) / 0.07, 0, 1) * 0.7 + (pf(40, 92, 3) - 0.5) * 0.4, 0.3)
# water: two ripple layers the game scrolls against each other (drawn 'soft-light'); lava: slow glow cells
out('water', np.sin((v * 22 + pf(5, 101, 3) * 2.2) * 6.283) * 0.6 * pf(7, 102, 2) + (pf(30, 103, 3) - 0.5) * 0.5 + (pf(90, 104, 2) > 0.86) * 0.35, 0.72)
out('swamp', (pf(12, 111, 4) - 0.5) + (pf(70, 112, 2) > 0.8) * 0.4, 0.35)
# lava: dark crust plates with bright seams; the game drifts two layers of it over the molten ground
d1, d2, vid = vor(150, 121); seam = np.clip(1 - (d2 - d1) / 0.16, 0, 1); out('lava', seam * 1.1 + (pf(9, 122, 4) - 0.5) * 0.9 - 0.45 + (pf(60, 123, 2) - 0.5) * 0.25, 0.5)
