# 구도 그림 위에 걸을 수 있는 칸(초록)과 막힌 칸(빨강)을 얹는다.  python overlay.py 그림.png 장면.json 검사.npz 나갈.jpg
import sys,json,numpy as np
from scipy import ndimage as ndi
from PIL import Image,ImageDraw,ImageFont
im=Image.open(sys.argv[1]).convert('RGB'); J=json.load(open(sys.argv[2])); Z=np.load(sys.argv[3]); k=im.width/J['w']; SP,CP=np.sin(.5),np.cos(.5); X,Y,B=Z['X'],Z['Y'],Z['base']; c=float(Z['cell'])/2
def layer(free,obj,bad=None):
    o=Image.new('RGBA',im.size,(0,0,0,0)); g=ImageDraw.Draw(o)
    def draw(m,col):
        for j,i in zip(*np.where(m)):
            x=((X[j,i]-J['cx'])*J['ppm']+J['w']/2)*k; y=(J['h']/2-((Y[j,i]-J['cy'])*SP+(B[j,i]-J['cz'])*CP)*J['ppm'])*k; a=c*J['ppm']*k+.6; b=a*SP+a*.55
            if -9<x<im.width+9 and -9<y<im.height+9: g.rectangle([x-a,y-b,x+a,y+b],fill=col)
    draw(free,(70,220,110,92)); draw(obj,(235,60,50,120)); 
    if bad is not None: draw(bad,(255,60,255,235))
    return Image.alpha_composite(im.convert('RGBA'),o).convert('RGB')
F=lambda q,s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'%q,int(s),index=1)
h=Z['hand'].astype(bool); a=Z['auto'].astype(bool); cl=Z['closed'].astype(bool); st=Z['steep']|Z['wet']; V=Z['sight']|ndi.binary_dilation(Z['sight'])&Z['seen']
L=[(layer(h[1]&V,h[0]&~st&V,(h[2]|h[3])&V),'손으로 적는 방식','막힌 자리를 사람이 적음. 보라색 = 보이는 것과 막히는 것이 어긋난 곳 %s칸'%format(int((h[2]|h[3]).sum()),',')),(layer(cl[1]&V,Z['seen']&~st&V,(a[2]|a[3])&V),'새 맵의 방식','막힌 자리를 3D 모양에서 자동으로 뽑음. 어긋난 곳 %d칸'%int((a[2]|a[3]).sum()))]
w=im.width; b=int(w*.075); o=Image.new('RGB',(w,(im.height+b)*2+b),(24,24,30)); g=ImageDraw.Draw(o)
for n,(q,t,s) in enumerate(L):
    y=n*(im.height+b); o.paste(q,(0,y+b)); f=F('Bold',w*.026); g.text((w*.018,y+b/2),t,font=f,fill=(255,255,255),anchor='lm'); g.text((w*.036+g.textlength(t,font=f),y+b*.53),s,font=F('Regular',w*.0195),fill=(206,206,216),anchor='lm')
y0=2*(im.height+b)+b*.5; x=w*.018; f=F('Regular',w*.0195)
for col,t in(((70,190,100),'걸을 수 있는 땅'),((215,70,60),'물건이 막은 자리'),((255,60,255),'어긋난 자리'),((120,108,100),'색 없는 언덕은 가팔라서 못 가는 곳')): g.rectangle([x,y0-w*.009,x+w*.018,y0+w*.009],fill=col); g.text((x+w*.026,y0),t,font=f,fill=(236,236,240),anchor='lm'); x+=w*.026+g.textlength(t,font=f)+w*.03
o.save(sys.argv[4],quality=88); print(o.size)
