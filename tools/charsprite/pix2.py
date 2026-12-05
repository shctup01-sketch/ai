from PIL import Image, ImageFilter, ImageChops
def pixelate(sheet, cell=192, colors=160, edge=0.1, src=256, sharp=30):
    W,H=sheet.size; n=W//src; m=H//src
    im=sheet.convert('RGBa').resize((n*cell,m*cell),Image.LANCZOS).convert('RGBA')
    r,g,b,a=im.split()
    a=a.point(lambda v: 0 if v<56 else (255 if v>=190 else 150))
    rgb=Image.merge('RGB',(r,g,b))
    if sharp: rgb=rgb.filter(ImageFilter.UnsharpMask(radius=1,percent=sharp,threshold=2))
    if colors: rgb=rgb.quantize(colors=colors,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE).convert('RGB')
    if edge>0:
        solid=a.point(lambda v:255 if v==255 else 0); rim=ImageChops.subtract(solid,solid.filter(ImageFilter.MinFilter(3)))
        rgb=Image.composite(rgb.point(lambda v:int(v*(1-edge))),rgb,rim)
    rgb=Image.composite(rgb,Image.new('RGB',rgb.size),a.point(lambda v:255 if v else 0))
    return Image.merge('RGBA',(*rgb.split(),a))
