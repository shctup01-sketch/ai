# Pixel treatment for the baked props: the smooth 3D shading is redrawn as 2D pixel art — a small palette per sprite,
# ordered-dither bands instead of gradients, a hard silhouette with a darker rim, on a grid of 2x2 atlas pixels.
import numpy as np
from PIL import Image
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47
def pixelize(im, cell=2, colours=16, dither=17.0, rim=0.55, soft=False, detail=0.0):
    w, h = im.size; W, H = -(-w // cell), -(-h // cell); big = Image.new('RGBA', (W * cell, H * cell), (0, 0, 0, 0)); big.paste(im, (0, 0))
    a = np.asarray(big, np.float32).reshape(H, cell, W, cell, 4); al = a[..., 3:4]; wsum = al.sum((1, 3)); rgb = (a[..., :3] * al).sum((1, 3)) / np.maximum(wsum, 1); alpha = wsum[..., 0] / (cell * cell)
    solid = alpha >= 110
    if solid.sum() < 4: return im
    # a touch more local contrast before the bands, so flat renders get readable planes
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32); m = lum[solid].mean(); rgb = np.clip(rgb + ((lum - m) * 0.14)[..., None], 0, 255)
    # roughen: sharpen the small relief the render does have, then grain every surface a little
    from scipy import ndimage as ndi
    lf = np.where(solid, lum, m); hp = lf - ndi.gaussian_filter(lf, 1.6); rgb = np.clip(rgb + (hp * 0.9)[..., None], 0, 255)
    rr_ = np.random.default_rng((W * 7919 + H * 104729) % (2 ** 31)); rgb = np.clip(rgb * (1 + (rr_.random((H, W)).astype(np.float32) - 0.5) * 0.13)[..., None], 0, 255); lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    # surface detail where the render is flat: mottling, hairline cracks and pits, speckled highlights — scaled by how bare each patch is
    if detail > 0:
        from scipy import ndimage as ndi
        sm = ndi.uniform_filter(np.where(solid, lum, m), 7); var = np.sqrt(np.maximum(ndi.uniform_filter((np.where(solid, lum, m) - sm) ** 2, 7), 0)); bare = np.clip(1 - var / 9.0, 0, 1) * detail
        r = np.random.default_rng(abs(hash((W, H, int(m)))) % (2 ** 31))
        def vn(c):
            g = r.random((H // c + 3, W // c + 3)).astype(np.float32); return ndi.zoom(g, c, order=1)[:H, :W]
        mot = (vn(9) - 0.5) * 0.9 + (vn(4) - 0.5) * 0.7 + (r.random((H, W)).astype(np.float32) - 0.5) * 0.5
        rid = vn(11) + (vn(5) - 0.5) * 0.35; crack = np.clip(1 - np.abs(rid - 0.5) / 0.018, 0, 1); pit = (r.random((H, W)) > 0.985).astype(np.float32); spark = (r.random((H, W)) > 0.988).astype(np.float32)
        k = 1 + bare * (mot * 0.20 - crack * 0.26 - pit * 0.30 + spark * 0.16 * (lum > m)); rgb = np.clip(rgb * k[..., None], 0, 255)
    yy, xx = np.mgrid[0:H, 0:W]; d = BAY[yy % 4, xx % 4][..., None] * dither; src = np.clip(rgb + d, 0, 255).astype(np.uint8)
    # palette from the sprite's own solid pixels, then every pixel snaps to it
    px = src[solid]; pal = Image.fromarray(px.reshape(1, -1, 3), 'RGB').quantize(colours, method=Image.MEDIANCUT, dither=Image.NONE)
    q = Image.fromarray(src, 'RGB').quantize(palette=pal, dither=Image.NONE).convert('RGB'); out = np.asarray(q, np.float32)
    # rim: silhouette pixels one step darker (not along the bottom, where the prop meets the ground)
    s = np.pad(solid, 1); edge = solid & ~(s[:-2, 1:-1] & s[1:-1, :-2] & s[1:-1, 2:]); out[edge] *= rim
    A = np.where(solid, 255, 0).astype(np.float32) if not soft else np.clip(alpha, 0, 255)
    res = np.dstack([out, A]).astype(np.uint8); res = np.repeat(np.repeat(res, cell, 0), cell, 1)[:h, :w]
    return Image.fromarray(res, 'RGBA')
