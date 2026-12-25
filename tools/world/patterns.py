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
GRIT = None
def out(name, a, k=1.0, lv=11):
    """centred, scaled, then drawn in a few flat tones with ordered dither — pixel art, like the props standing on it"""
    a = a - a.mean(); a = a / (np.abs(a).max() + 1e-6); a = a + GRIT * (0.0 if name in ('water', 'lava') else 0.16); a = np.clip(a * k * 1.75, -1, 1); yy, xx = np.mgrid[0:H, 0:W]; q = np.round((a * 0.5 + 0.5) * (lv - 1) + BAY[yy % 4, xx % 4] * 0.9) / (lv - 1) * 2 - 1
    Image.fromarray(np.clip(128 + q * 127, 0, 255).astype(np.uint8)).save('%s/m_%s.webp' % (sys.argv[1], name), lossless=True, method=6)
def dots(n, r0, r1, seed, lit=0.5):
    """small stones / clods: a lit top-left and a shaded bottom-right, so they stand up from the ground"""
    r = np.random.default_rng(seed); a = np.zeros((H, W), np.float32); yy, xx = np.mgrid[0:H, 0:W]
    for k in range(n):
        x, y, rad = r.random() * W, r.random() * H, r0 + r.random() * (r1 - r0); dx = (xx - x + W / 2) % W - W / 2; dy = ((yy - y + H / 2) % H - H / 2) * 1.7; m = dx * dx + dy * dy < rad * rad
        a[m] = lit + (-(dx[m] + dy[m]) / rad) * 0.5; sh = ((dx - rad * 0.5) ** 2 + (dy - rad * 0.6) ** 2 < rad * rad) & ~m; a[sh] = np.minimum(a[sh], -0.55)
    return a
def paving(n, seed, joint, bevel, crackp=0.12, relax=2):
    """Laid stone, seen from above with the light from the upper left: joints sunk between the stones with a shadowed and a lit lip,
    edges chipped and rounded by use, every stone its own tone and a slight tilt, some cracked across, pits, grit packed in the joints
    and paler paths where feet have polished the faces."""
    r = np.random.default_rng(seed); p = r.random((n, 2)) * [PX, PZ]; q = np.stack([u.ravel() * PX, v.ravel() * PZ], 1)
    for it in range(relax + 1):                                       # a couple of Lloyd steps: stones of more even size, as a mason would cut them
        P = np.concatenate([p + [dx * PX, dz * PZ] for dx in (-1, 0, 1) for dz in (-1, 0, 1)]); d, i = cKDTree(P).query(q, k=3); i0 = i[:, 0] % n
        if it < relax:
            off = P[i[:, 0]] - p[i0]; qq = q - off; cnt = np.bincount(i0, minlength=n)[:, None] + 1e-6; p = (np.stack([np.bincount(i0, qq[:, 0], n), np.bincount(i0, qq[:, 1], n)], 1) / cnt) % [PX, PZ]
    sh = lambda a: a.reshape(H, W); d1, d2, d3 = sh(d[:, 0]), sh(d[:, 1]), sh(d[:, 2]); vid = sh(i0); rel = (q - P[i[:, 0]]).reshape(H, W, 2)
    e = (d2 - d1) * 0.5; e = e + (pf(70, seed + 1, 2) - 0.5) * joint * 1.6 + (pf(26, seed + 2, 2) - 0.5) * joint * 1.2        # ragged, chipped edges
    e = e - np.clip(1 - (d3 - d1) / (joint * 5), 0, 1) * joint * 1.3                                                           # corners worn round
    gx = (np.roll(e, -1, 1) - np.roll(e, 1, 1)) / (2 * PX / W); gz = (np.roll(e, -1, 0) - np.roll(e, 1, 0)) / (2 * PZ / H); gl = np.hypot(gx, gz) + 1e-6
    lit = -(gx * -0.62 + gz * -0.78) / np.maximum(gl, 0.6); lip = np.clip(1 - (e - joint) / bevel, 0, 1) * (e > joint * 0.6)
    groove = np.clip(1 - e / joint, 0, 1); gdeep = np.clip(1 - e / (joint * 0.45), 0, 1)
    st = np.random.default_rng(seed + 3); tone = st.random(n)[vid] - 0.5; ta = st.random(n)[vid] * 6.283; tilt = (rel[..., 0] * np.cos(ta) + rel[..., 1] * np.sin(ta)) / np.sqrt(PX * PZ / n)
    sunk = (st.random(n)[vid] > 0.9) * 1.0                                                                                      # a few stones have settled lower
    ca = st.random(n)[vid] * 3.1416; co = (st.random(n)[vid] - 0.5) * 0.3 * np.sqrt(PX * PZ / n); cd = rel[..., 0] * np.cos(ca) + rel[..., 1] * np.sin(ca) - co + (pf(40, seed + 4, 2) - 0.5) * 0.08
    has = st.random(n)[vid] < crackp; crack = np.clip(1 - np.abs(cd) / 0.016, 0, 1) * has * (e > joint); crlit = np.clip(1 - np.abs(cd - 0.03) / 0.02, 0, 1) * has * (e > joint * 2)
    pit = (pf(150, seed + 5, 1) > 0.9) * (pf(30, seed + 6, 2) > 0.5) * (e > joint * 1.5); worn = np.clip((pf(4, seed + 7, 3) - 0.42) / 0.2, 0, 1); grit = np.clip((pf(9, seed + 8, 3) - 0.5) / 0.15, 0, 1)
    face = tone * 0.42 * (1 - worn * 0.45) + tilt * 0.22 + (pf(56, seed + 9, 3) - 0.5) * 0.32 * (1 - worn * 0.5) + worn * 0.14 - sunk * 0.16
    a = face + lit * lip * 0.62 - crack * 0.6 + crlit * 0.16 - pit * 0.3
    a = a * (1 - groove) + groove * (-0.72 - gdeep * 0.3 + grit * 0.28 + (pf(120, seed + 10, 1) - 0.5) * 0.25)                 # the joint: dark, with grit and sand lying in it
    a = a - np.clip(1 - (e - joint) / (joint * 1.6), 0, 1) * (e > joint) * np.clip(-lit, 0, 1) * 0.0 - grit * np.clip(1 - e / (joint * 3.2), 0, 1) * 0.16   # dirt creeping onto the stones' edges
    return a
def emb(h, k=1.0):
    """a height field lit from the upper left: real relief instead of drawn outlines"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * PX / W); gz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * PZ / H); return (gx * 0.62 + gz * 0.78) * -k
def fissures(f, seed, w=0.012, keep=0.5):
    """cracks that wander, fork, thin out and stop — with one lip catching the light and the other in shade"""
    n = pf(f, seed, 3) + (pf(f * 4, seed + 1, 2) - 0.5) * 0.12; d = np.abs(n - 0.5); live = np.clip((pf(max(3, f // 3), seed + 2, 2) - (1 - keep)) / 0.12, 0, 1); wv = w * (0.4 + 1.2 * pf(f * 2, seed + 3, 2))
    return np.clip(1 - d / wv, 0, 1) * live, np.clip(1 - np.abs(d - wv * 2.2) / (wv * 1.6), 0, 1) * live * np.sign(emb(n))
_r = np.random.default_rng(99); GRIT = (_r.random((H, W)) > 0.93) * -1.0 + (_r.random((H, W)) > 0.95) * 0.8 + (pf(100, 98, 2) - 0.5) * 1.2 + np.clip(1 - np.abs(pf(22, 97, 3) - 0.5) / 0.012, 0, 1) * -0.7
out('cobble', paving(900, 1, 0.030, 0.07, 0.07), 0.66, 14)
flag = paving(210, 4, 0.034, 0.09, 0.2); out('flag', flag, 0.62, 14); out('dark', paving(260, 9, 0.036, 0.09, 0.26) - (pf(5, 10, 3) > 0.62) * 0.12, 0.6, 14)
clov = np.clip((pf(14, 14, 3) - 0.56) / 0.05, 0, 1)
out('grass', strokes(30000, 5, 1, 11) + strokes(5000, 10, 2, 15, 0.7, 1.7) * 0.9 + (pf(10, 12, 4) - 0.5) * 0.5 + (pf(64, 13, 2) - 0.5) * 0.3 - clov * 0.22 + dots(70, 1.5, 3.2, 16) * 0.8, 0.55)
out('litter', dots(260, 1.0, 2.2, 24, 0.3) * 0.7 + strokes(9000, 3, 2, 21, 3.0, 1.3) + (pf(24, 22, 4) - 0.5) * 0.7 + (pf(90, 23, 2) - 0.5) * 0.5, 0.5)
d1, d2, vid = vor(2600, 31); peb = np.clip(1 - d1 / 0.09, 0, 1) * (np.random.default_rng(32).random(2600)[vid] > 0.8)
out('soil', emb(pf(22, 37, 4), 0.14) + (pf(48, 33, 4) - 0.5) + (pf(128, 34, 2) - 0.5) * 0.7 + peb * 0.3 + dots(520, 1.2, 3.6, 36) * 0.9 - np.clip(1 - np.abs(pf(14, 35, 3) - 0.5) / 0.02, 0, 1) * 0.3, 0.42)
out('sand', emb(pf(12, 46, 3), 0.2) + dots(120, 1.0, 2.4, 45) * 0.5 + (pf(128, 41, 2) - 0.5) * 0.6 + np.sin((u * 26 + pf(6, 42, 3) * 3.0 + v * 3) * 6.283) * 0.22 * pf(5, 43, 2) + (pf(20, 44, 3) - 0.5) * 0.4, 0.3)
bed = pf(7, 53, 5); cr1, lp1 = fissures(9, 56, 0.011, 0.55); cr2, lp2 = fissures(26, 57, 0.016, 0.4); steps = np.round(bed * 9) / 9
rock = emb(bed, 0.55) + emb(pf(34, 54, 3), 0.11) + emb(steps, 0.18) + (pf(96, 58, 2) - 0.5) * 0.35 - cr1 * 0.95 - cr2 * 0.6 + lp1 * 0.3 + lp2 * 0.2 + dots(150, 1.0, 3.0, 59) * 0.7
out('rock', rock, 0.6, 14); out('cave', rock * 0.85 + dots(320, 0.9, 2.6, 60, 0.35) * 0.6 + (pf(40, 55, 3) - 0.5) * 0.3, 0.55, 14)
out('snow', dots(60, 1.2, 2.6, 64, 0.2) * 0.35 + (pf(8, 61, 4) - 0.5) * 0.7 + (pf(160, 62, 1) > 0.93) * 0.5 + (pf(40, 63, 3) - 0.5) * 0.25, 0.22)
out('farm', np.sin((v * 40 - u * 40 * 0.0 + pf(8, 71, 2) * 0.6) * 6.283) * 0.5 + (pf(60, 72, 3) - 0.5) * 0.6, 0.4)
ci1, li1 = fissures(8, 81, 0.008, 0.6); ci2, li2 = fissures(22, 84, 0.01, 0.35)
out('ice', ci1 * 0.9 + ci2 * 0.5 - li1 * 0.25 + emb(pf(9, 82, 4), 0.35) + (pf(90, 83, 2) - 0.5) * 0.2 + (pf(140, 85, 1) > 0.94) * 0.3, 0.4, 14)
out('salt', -paving(240, 91, 0.03, 0.08, 0.0, 1) * 0.8 + emb(pf(30, 92, 3), 0.12), 0.38, 14)
# water: two ripple layers the game scrolls against each other (drawn 'soft-light'); lava: slow glow cells
out('water', np.sin((v * 22 + pf(5, 101, 3) * 2.2) * 6.283) * 0.6 * pf(7, 102, 2) + (pf(30, 103, 3) - 0.5) * 0.5 + (pf(90, 104, 2) > 0.86) * 0.35, 0.72)
out('swamp', (pf(12, 111, 4) - 0.5) + (pf(70, 112, 2) > 0.8) * 0.4, 0.35)
# lava: dark crust plates with bright seams; the game drifts two layers of it over the molten ground
lv1, _ = fissures(6, 121, 0.05, 0.8); lv2, _ = fissures(15, 124, 0.03, 0.5); out('lava', lv1 * 1.3 + lv2 * 0.7 + (pf(5, 122, 4) - 0.5) * 1.1 - 0.35 + (pf(60, 123, 2) - 0.5) * 0.3, 0.42, 14)
