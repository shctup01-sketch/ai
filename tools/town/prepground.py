# Realistic re-render: ground masks from the painted ground canvas (expreal.js wrote <dir>/ground.png).
#   python3 prepground.py <dir> [gx0 gx1 gz0 gz1 wall_x wall_z]
# -> ground_base.png (4096, the painted picture), mask_gcd.png (R grass, G cobble, B earth), mask_scw.png (R sand, G crop, B sea),
#    mask_grass.png, shade.png (blurred luminance: contact shade, ruts, damp kept as a multiplier). Cobbles only inside the town walls.
import sys, os, numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
D = sys.argv[1]; a = [float(x) for x in sys.argv[2:]] or [-130, 128, -118, 124, 50, 44]
GX0, GX1, GZ0, GZ1, WX, WZ = a
src = Image.open(os.path.join(D, 'ground.png')).convert('RGB'); N = 4096
base = src.resize((N, N), Image.LANCZOS); base.save(os.path.join(D, 'ground_base.png'))
im = np.asarray(base).astype(np.float32); r, g, b = im[..., 0], im[..., 1], im[..., 2]; L = (r + g + b) / 3
sea = np.clip((b - r - 5) / 15, 0, 1)
# sand: pale warm ground within a beach's reach of the sea, plus the wet band at the water's edge (darker, nearly grey)
from scipy.ndimage import distance_transform_edt
from scipy.ndimage import label
lab, nl = label(sea > 0.5); ocean = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1) if nl else np.zeros_like(sea, bool)   # the open sea only: not the stream or puddles
mpp = (a[1] - a[0]) / N; dsea = distance_transform_edt(~ocean) * mpp
sandy = np.clip((L - 92) / 12, 0, 1) * np.clip((b / np.maximum(r, 1) - 0.5) / 0.08, 0, 1) * np.clip((r - g - 4) / 6, 0, 1)
sand = np.clip(sandy * np.clip((75 - dsea) / 15, 0, 1) + np.clip((7 - dsea) / 3, 0, 1), 0, 1) * (1 - sea)
sand = np.asarray(Image.fromarray((sand * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255 * (1 - sea)
crop = np.clip((r - g - 22) / 12, 0, 1) * np.clip((L - 95) / 15, 0, 1) * (1 - sand)
earth = np.clip((r - g - 5) / 10, 0, 1) * (1 - sand) * (1 - crop) * (1 - sea)
yy, xx = np.mgrid[0:N, 0:N]; X = GX0 + (xx + 0.5) / N * (GX1 - GX0); Z = GZ0 + (yy + 0.5) / N * (GZ1 - GZ0)
inwall = ((np.abs(X) < WX + 1.5) & (np.abs(Z) < WZ + 1.5)).astype(np.float32)
cob = earth * inwall; dirt = earth * (1 - inwall); grass = np.clip(1 - sea - sand - crop - earth, 0, 1)
def save(arrs, n):
    Image.fromarray((np.clip(np.stack(arrs, -1), 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(D, n))
save([grass, cob, dirt], 'mask_gcd.png'); save([sand, crop, sea], 'mask_scw.png')
Image.open(os.path.join(D, 'mask_gcd.png')).split()[0].save(os.path.join(D, 'mask_grass.png'))
base.convert('L').filter(ImageFilter.GaussianBlur(4)).save(os.path.join(D, 'shade.png'))
print('masks', round(float(grass.mean()), 3), round(float(cob.mean()), 3), round(float(dirt.mean()), 3))
