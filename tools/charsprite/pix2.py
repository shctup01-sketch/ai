from PIL import Image, ImageFilter
# Sheet downscale for every sprite pipeline (mobsheets, wsheets, c2pack, the knight): 256 px renders -> 192 px cells.
# It used to be a pixel-art pass (colour quantize, 3-level alpha, dark rim); the game now shows smooth sprites, so this is a clean
# premultiplied LANCZOS resize with a light unsharp mask. The old arguments (colors, edge) are kept for the callers and ignored.
def pixelate(sheet, cell=192, colors=160, edge=0.1, src=256, sharp=30):
    W, H = sheet.size; n = W // src; m = H // src
    im = sheet.convert('RGBa').resize((n * cell, m * cell), Image.LANCZOS).convert('RGBA')
    r, g, b, a = im.split(); a = a.point(lambda v: 0 if v < 8 else v)
    rgb = Image.merge('RGB', (r, g, b))
    if sharp: rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1, percent=min(sharp, 40), threshold=2))
    rgb = Image.composite(rgb, Image.new('RGB', rgb.size), a.point(lambda v: 255 if v else 0))
    return Image.merge('RGBA', (*rgb.split(), a))
