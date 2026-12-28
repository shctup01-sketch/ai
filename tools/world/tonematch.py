# python3 tools/world/tonematch.py <dir with real/ a3/ fix/> name,name,... [k]  (forgereal renders lift dark albedo and dim snow: pull lightness and chroma back to the forge render)
# match a path-traced render's colour statistics (Lab mean/std inside the mask) to the forge render of the same box
import sys, os, numpy as np
from PIL import Image, ImageCms
srgb = ImageCms.createProfile('sRGB'); lab = ImageCms.createProfile('LAB')
to = ImageCms.buildTransform(srgb, lab, 'RGB', 'LAB'); back = ImageCms.buildTransform(lab, srgb, 'LAB', 'RGB')
def fix(real, ref, out, k=1.0):
    a = Image.open(real).convert('RGBA'); b = Image.open(ref).convert('RGBA')
    la = np.array(ImageCms.applyTransform(a.convert('RGB'), to)).astype(float); lb = np.array(ImageCms.applyTransform(b.convert('RGB'), to)).astype(float)
    ma = np.array(a)[..., 3] > 128; mb = np.array(b)[..., 3] > 128
    o = la.copy()
    sa, sb = la[..., 0][ma], lb[..., 0][mb]; sd = min(max(sb.std() / max(sa.std(), 1e-3), 0.75), 1.3)
    o[..., 0] = la[..., 0] + (((la[..., 0] - sa.mean()) * sd + sb.mean()) - la[..., 0]) * k
    ca = np.hypot(la[..., 1][ma] - 128, la[..., 2][ma] - 128).mean(); cb = np.hypot(lb[..., 1][mb] - 128, lb[..., 2][mb] - 128).mean()
    g = 1 + (min(max(cb / max(ca, 0.5), 0.85), 1.7) - 1) * k
    for c in (1, 2): o[..., c] = 128 + (la[..., c] - 128) * g
    o = np.clip(o, 0, 255).astype(np.uint8); im = ImageCms.applyTransform(Image.fromarray(o, 'LAB'), back).convert('RGBA'); im.putalpha(a.split()[3]); im.save(out)
if __name__ == '__main__':
    d = sys.argv[1]; k = float(sys.argv[3]) if len(sys.argv) > 3 else 0.85
    for n in sys.argv[2].split(','): fix(f'{d}/real/{n}.png', f'{d}/a3/{n}.png', f'{d}/fix/{n}.png', k)
