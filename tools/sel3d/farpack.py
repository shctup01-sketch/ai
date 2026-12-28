# python tools/sel3d/farpack.py <dir of far.py's exr files> <dir of light.py's npz files> <rpg/sel3d/t>     (pip install bpy==5.1.2 numpy pillow scipy)
# Lays the night air between the eye and the far world, and packs the light of the yard: red = how much open sky a place sees, green = how much of the fires' light gets there, blue = firelight that comes by bouncing.
import bpy, sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
FAR, LI, OUT = sys.argv[1:4]
def exr(f): im = bpy.data.images.load(f); a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)[::-1].copy(); a[..., :3] /= np.maximum(a[..., 3:], 1e-4) if im.alpha_mode == 'PREMUL' else 1; return a
enc = lambda c: np.clip(c, 0, 1)**(1 / 2.2)
def save(n, rgb, a, q): Image.fromarray((np.concatenate([rgb, a[..., None]], 2) * 255 + .5).astype('uint8')).save(f'{OUT}/{n}.webp', quality=q, method=6, alpha_quality=90)
H = np.array([.030, .044, .082], np.float32); M = np.array([.10, .135, .205], np.float32)          # the haze, away from the moon and under it
def air(w, h, az0, az1): az = np.linspace(az0, az1, w)[None, :, None]; return H + (M - H) * np.exp(-((az + 16) / 24)**2)
a = exr(FAR + '/hills.exr'); h, w = a.shape[:2]; el = np.linspace(26, 0, h)[:, None, None]; c = a[..., :3] * 1.15 * np.array([.92, .97, 1.06], np.float32); k = .15 + .75 * np.exp(-np.maximum(el - 1, 0) / 6); save('far_hills', enc(c * (1 - k) + air(w, h, -77, 77) * k), a[..., 3], 80)
a = exr(FAR + '/keep.exr'); h, w = a.shape[:2]; el = np.linspace(23, 4, h)[:, None, None]; lit = np.clip((a[..., 0] - .5) * 2, 0, 1); glow = ndi.gaussian_filter(lit, 5)[..., None] * np.array([1, .5, .17], np.float32) * 1.6; c = a[..., :3] * 3.0; k = .07 + .93 / (1 + np.exp((el - 9.6) / 1.1)); save('far_keep', enc(np.clip(c, 0, 1) * (1 - k) + air(w, h, -11, 8) * k + glow), a[..., 3], 86)
a = exr(FAR + '/clouds.exr'); h, w = a.shape[:2]; a = np.stack([ndi.gaussian_filter(a[..., i] * (a[..., 3] if i < 3 else 1), 1.5) for i in range(4)], 2); a[..., :3] /= np.maximum(a[..., 3:], 1e-3); c = a[..., :3]; lum = c.mean(2, keepdims=True); c = np.array([.030, .042, .078], np.float32) + np.array([.36, .43, .60], np.float32) * (1 - np.exp(-lum * .75)); v = np.linspace(0, 1, h)[:, None]; u = np.linspace(0, 1, w)[None]; save('far_clouds', enc(c), a[..., 3]**.8 * np.clip(v * 4, 0, 1) * np.clip(np.minimum(u, 1 - u) * 14, 0, 1), 80)
for n in ('ground', 'wall'):
    z = np.load(f'{LI}/{n}.npz'); alb = {'ground': .17, 'wall': .23}[n]; g = lambda q, s: ndi.gaussian_filter(q[..., 0], s); k = z['sky'].shape[1] / 1024
    ao = np.clip(g(z['sky'], .8 * k) / alb / (1 if n == 'ground' else .62), 0, 1); d, u = g(z['dir'], .8 * k), g(z['un'], .8 * k); m = np.where(u > 4e-4, np.clip(d / np.maximum(u, 4e-4), 0, 1), 1); b = ndi.median_filter((z['all'] - z['dir'])[..., 0], 5); b = ndi.gaussian_filter(b, 5 * k)
    if n == 'ground': y, x = np.mgrid[0:ao.shape[0], 0:ao.shape[1]]; q = 32 / ao.shape[1]; r = np.hypot(x * q - 16, y * q - 20 - 4.4); ins = r < 2.3; ao[ins] = np.clip(1 - (2.3 - r[ins]) * .4, .5, 1); m[ins] = 1       # under the oath stone nothing is seen
    Image.fromarray((np.stack([ao, m, np.clip(b / .06, 0, 1)**.5], 2) * 255 + .5).astype('uint8')).save(f'{OUT}/lit_{n}.webp', quality=88, method=6)
    # for phones: the light of all steady fires summed up here, so the ground and the wall need not ask every lamp again (lamps as set in scene.js: place, strength; the first torch and the rune stay live)
    L = [((4.9, 3.85, -18.5), 7), ((-4.4, 1.55, -2.6), 15), ((2.7, 1.55, -3.6), 15), ((-6.6, 1.55, -9.0), 11), ((5.8, 1.55, -9.5), 11), ((-2.25, .8, -18.3), 5), ((2.25, .8, -18.3), 5)]; hh, ww = ao.shape; gx = (np.arange(ww) + .5) / ww * 32 - 16; gy = (np.arange(hh) + .5) / hh; E = 0
    for (lx, ly, lz), pw in L: X, V_ = np.meshgrid(gx, gy); dx, dy, dz = (lx - X, ly, lz - (V_ * 32 - 20)) if n == 'ground' else (lx - X, ly - (8 - V_ * 8), lz + 19.17); d_ = np.sqrt(dx**2 + dy**2 + dz**2); E = E + pw * .82 * np.maximum((dy if n == 'ground' else dz) / d_, 0) / d_**1.7 * np.clip(1 - (d_ / 20)**4, 0, 1)**2
    im = Image.fromarray((np.stack([ao, np.clip(E * m / 8, 0, 1)**.5, np.clip(b / .06, 0, 1)**.5], 2) * 255 + .5).astype('uint8')); im.save(f'{OUT}/litp_{n}.webp', quality=88, method=6); print(n, 'sky', ao.mean(), 'fire', m.mean(), 'bounce', np.percentile(b, 95))
