import sys; from PIL import Image, ImageFilter, ImageChops
import numpy as np
def sil(src, out=None):
    a = Image.open(src).convert('RGBA'); b = a.getbbox(); a = a.crop(b); w, h = a.size; H = int(h * 1.03); W = max(int(H / 2), w + 10); o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o.paste(a, ((W - w) // 2, (H - h) // 2)); o = o.resize((int(W * 640 / H), 640), Image.LANCZOS)
    al = o.split()[3]; A = np.asarray(al, float) / 255; er = np.asarray(al.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    rim = np.clip(A - er, 0, 1); lum = np.asarray(o.convert('L'), float) / 255                       # a thin lit contour, a breath of the form inside
    y = np.linspace(0, 1, A.shape[0])[:, None]; base = np.array([13, 14, 17.0]) + 9 * (1 - y)[..., None] * np.ones(3)
    c = base[:, None, :] * np.ones((1, A.shape[1], 1)) if base.ndim == 2 else base; c = c + lum[..., None] * 7 + rim[..., None] * np.array([120, 130, 148.0]) * 0.85
    glow = np.asarray(al.filter(ImageFilter.GaussianBlur(5)), float) / 255; aa = np.maximum(A * 0.93, 0)                                     
    im = Image.fromarray(np.dstack([np.clip(c, 0, 255), aa[..., None] * 255]).astype(np.uint8), 'RGBA')
    if out: im.save(out, quality=90, method=6)
    return im
if __name__ == '__main__': sil(sys.argv[1], sys.argv[2])
