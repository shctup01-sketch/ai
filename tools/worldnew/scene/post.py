# puts the game's own knight in at game size, a soft vignette, and a plain caption bar.  post.py in.png out.jpg "title" "line"
import sys,json,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
src,out,t1,t2=sys.argv[1:5]; J=json.load(open(src[:-4]+'.json')); im=Image.open(src).convert('RGB'); k=im.width/J['w']; SP,CP=np.sin(.5),np.cos(.5)
sh=Image.open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../../rpg/kn/0.webp')).convert('RGBA'); D=80*1.625*(J['ppm']/1.625/26.83)*k
def scr(x,y,z): return ((x-J['cx'])*J['ppm']+J['w']/2)*k,(J['h']/2-((y-J['cy'])*SP+(z-J['cz'])*CP)*J['ppm'])*k
for x,y,z,row,f in J.get('hero',[]):
    c=sh.crop((f*192,row*192,f*192+192,row*192+192)).resize((int(D),int(D)),Image.LANCZOS); X,Y=scr(x,y,z); im.paste(c,(int(X-D/2),int(Y-D*.75)),c)
a=np.asarray(im,np.float32); h,w=a.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; v=1-.34*np.clip(np.hypot((xx-w/2)/(w*.62),(yy-h/2)/(h*.68))-.35,0,1)**1.4; im=Image.fromarray(np.clip(a*v[...,None],0,255).astype(np.uint8))
b=int(w*.072); o=Image.new('RGB',(w,h+b),(24,24,30)); o.paste(im,(0,b)); g=ImageDraw.Draw(o); F=lambda q,s:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'%q,int(s),index=1); f=F('Bold',w*.026); g.text((w*.018,b*.5),t1,font=f,fill=(255,255,255),anchor='lm'); g.text((w*.018+g.textlength(t1,font=f)+w*.018,b*.53),t2,font=F('Regular',w*.0195),fill=(206,206,216),anchor='lm')
o.save(out,quality=91); print(o.size,out)
