# python3 sheet.py <forge dir> <regex> <out.png> [bg r,g,b] — contact sheet of rendered props (with their shadows) for review
import sys,re,json,glob,os
from PIL import Image
d,rx,out=sys.argv[1:4]; bg=tuple(int(v) for v in (sys.argv[4] if len(sys.argv)>4 else '112,124,72').split(','))
M=json.load(open(d+'/meta.json')); names=[n for n in sorted(M) if re.search(rx,n)]
cells=[]
for n in names:
    m=M[n]; b=Image.open(f'{d}/{n}.png').convert('RGBA'); b=b.resize((b.width//2,b.height//2),Image.LANCZOS)
    x0,y0=m['x0'],m['y0']; X0,Y0,X1,Y1=x0,y0,x0+b.width,y0+b.height
    s=None
    if 's' in m and os.path.exists(f'{d}/{n}_s.png'):
        s=Image.open(f'{d}/{n}_s.png').convert('RGBA'); sx,sy=m['s'][0],m['s'][1]; X0=min(X0,sx);Y0=min(Y0,sy);X1=max(X1,sx+s.width);Y1=max(Y1,sy+s.height)
    c=Image.new('RGBA',(int(X1-X0)+2,int(Y1-Y0)+2),bg+(255,))
    if s is not None:
        a=s.split()[3].point(lambda v:int(v*0.45)); c.paste(Image.new('RGBA',s.size,(10,14,8,255)),(int(sx-X0),int(sy-Y0)),a)
    c.alpha_composite(b,(int(x0-X0),int(y0-Y0))); cells.append(c)
W=int(sys.argv[5]) if len(sys.argv)>5 else 2600; x=y=rowh=0; pos=[]
for c in cells:
    if x+c.width>W: x=0; y+=rowh+6; rowh=0
    pos.append((x,y)); x+=c.width+6; rowh=max(rowh,c.height)
o=Image.new('RGB',(W,y+rowh),bg)
for c,p in zip(cells,pos): o.paste(c,p)
if o.height>2000 or o.width>2000: o.thumbnail((2000,2000))
o.save(out); print(len(names),o.size)
