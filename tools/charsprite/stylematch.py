# match a character sheet's look to the knight (rpg/kn): brightness, contrast, saturation and fine detail
# so every model that goes through the pipeline reads at the same "pixel strength" as the knight.
import numpy as np, json, os, sys
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, 'knight_style.json')

def _stats(im):
    a = np.asarray(im.convert('RGBA')).astype(np.float32); m = a[..., 3] == 255; rgb = a[..., :3]
    L = rgb @ np.array([0.299, 0.587, 0.114], np.float32); mx = rgb.max(-1); mn = rgb.min(-1)
    S = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    bl = np.asarray(Image.fromarray(L.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
    inner = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 0   # skip the outline
    return dict(Lm=float(L[m].mean()), Ls=float(L[m].std()), Sm=float(S[m].mean()), D=float(np.abs(L - bl)[inner].mean()))

def stats_of(paths):
    st = [_stats(Image.open(p)) for p in paths]; return {k: float(np.mean([s[k] for s in st])) for k in st[0]}

def knight_ref():
    if os.path.exists(REF): return json.load(open(REF))
    kn = os.path.join(HERE, '../../rpg/kn'); r = stats_of([f'{kn}/{i}.webp' for i in range(6)]); json.dump(r, open(REF, 'w'), indent=1); return r

def match(im, cur, ref=None, colors=160, pct=None):
    """Keep the model's own colours and brightness; match the knight's contrast and fine pixel detail.
    im: RGBA sheet (already pixelated); cur: stats of this character over all its sheets."""
    colors, pct = 0, 0   # smooth sprites: contrast only (quantize + detail sharpening made the pixel look)
    ref = ref or knight_ref(); a = np.asarray(im.convert('RGBA')).astype(np.float32); rgb = a[..., :3]
    L = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    L2 = (L - cur['Lm']) * (ref['Ls'] / max(cur['Ls'], 1)) + cur['Lm']                     # contrast around its own mean
    rgb = rgb * (np.maximum(L2, 0) / np.maximum(L, 1))[..., None]
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    if pct: out = out.filter(ImageFilter.UnsharpMask(radius=1, percent=pct, threshold=1))   # fine detail
    if colors: out = out.quantize(colors=colors, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert('RGB')
    al = Image.fromarray(a[..., 3].astype(np.uint8)); res = Image.merge('RGBA', (*out.split(), al))
    return Image.composite(res, Image.new('RGBA', res.size), al.point(lambda v: 255 if v else 0))

def fit(sample, cur, ref):
    """pick the sharpening amount that brings fine detail to the knight's level (searched on one sheet)."""
    lo, hi = 0, 400
    for _ in range(7):
        mid = (lo + hi) // 2
        if _stats(match(sample, cur, ref, colors=0, pct=mid))['D'] < ref['D']: lo = mid
        else: hi = mid
    return lo

def restyle(paths, ref=None):
    # smooth sprites: only the contrast is matched to the knight (no colour quantize, no detail sharpening: those made the pixel look)
    ref = ref or knight_ref(); cur = stats_of(paths)
    for p in paths: match(Image.open(p), cur, ref, colors=0, pct=0).save(p, quality=90, alpha_quality=90, method=6)
    return cur, 0

if __name__ == '__main__':   # python3 stylematch.py rpg/chars/archer_f [...]  (restyles 0..5.webp in place)
    ref = knight_ref(); print('knight', ref)
    for d in sys.argv[1:]:
        ps = [f'{d}/{i}.webp' for i in range(6)]; cur, pct = restyle(ps, ref); print(d, 'before', {k: round(v, 2) for k, v in cur.items()}, 'sharpen', pct)
        print(d, 'after ', {k: round(v, 2) for k, v in stats_of(ps).items()})
