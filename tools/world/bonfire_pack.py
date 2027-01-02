# 꺼진 그림, 그늘, 켜진 그림 14장을 한 장(rpg/fx/bonfire.webp)으로. 켜진 그림 = 낮 몸 + 불빛 + 불꽃(앞 장작은 불꽃 앞)
import sys,json,numpy as np; from PIL import Image,ImageFilter
import os; HERE=os.path.dirname(os.path.abspath(__file__)); import flame   # cwd: bonfire_bake.py 가 나간 out 폴더가 있는 곳
K=40.84; UI=os.path.join(HERE,'..','..','rpg'); Z=json.load(open('out/칸.json',encoding='utf-8')); x0,x1,y0,y1=Z['몸']; W,H=x1-x0,y1-y0
rd=lambda n:np.asarray(Image.open('out/%s.png'%n).convert('RGBa').resize((W,H),Image.LANCZOS)).astype(float)/255
top=150; C=rd('색'); L=rd('빛'); A=rd('앞')[...,3:]; pad=lambda a:np.pad(a,((top,0),(0,0),(0,0))); C,L,A=map(pad,(C,L,A)); H2=H+top
F=[]; 
for w,cx,by,ph,hi in((1.15,-.46,.2,5,1.25),(1.15,.48,.22,9,1.3),(2.4,.02,.3,0,1.72),(1.8,-.2,.55,7,1.66),(1.5,.2,1.25,11,1.6),(1.2,-.1,-.12,3,1.1),(1.0,.2,-.2,8,1.05)):
    fr,pd=flame.frames(UI,w,K,high=hi,shine=0); F.append((fr,pd,cx,by,ph))
out=[]
rng=np.random.default_rng(4); HAZE=sum(np.asarray(Image.fromarray((rng.random((int(H2/c)+2,int(W/c)+2))*255).astype('u1')).resize((W,H2),Image.BICUBIC)).astype(float)/255*q for c,q in((46,.5),(23,.3),(11,.2)))
xx,yy=np.meshgrid(np.arange(W)+.5,np.arange(H2)+.5); EDGE=(np.minimum(np.minimum(xx,W-xx)/46,np.minimum(yy/60,1))).clip(0,1); EDGE=EDGE*EDGE*(3-2*EDGE)
for i in range(14):
    f=np.zeros((H2,W,4))
    for fr,pd,cx,by,ph in F:
        a=fr[(i+ph)%14].astype(float)/255; a[...,:3]*=a[...,3:]; h,w=a.shape[:2]; X=round(-x0+cx*K-w/2); Y=round(-y0+top-by*K-h+pd); c=np.zeros_like(f); sy=max(0,-Y); sx=max(0,-X); ey=min(h,H2-Y); ex=min(w,W-X); c[Y+sy:Y+ey,X+sx:X+ex]=a[sy:ey,sx:ex]; f=f+c-f*c     # screen: no edge where two meet
    v=.92+.08*np.sin(i/14*6.283*2); b=C.copy(); b[...,:3]=1-(1-b[...,:3])*(1-np.minimum(1,L[...,:3]*1.7*v)); k=f*(1-A*.64); k[...,:3]*=1-A*np.array([0,.42,.72]);     # 앞 장작은 허옇지 않게, 숯불 빛으로
    lu=Image.fromarray((f[...,:3].max(2).clip(0,1)*255).astype('u1')); gl=sum(q*np.asarray(lu.filter(ImageFilter.GaussianBlur(s))).astype(float)/255 for s,q in((6,.16),(17,.2),(34,.16))); gl=gl*EDGE*(.8+.4*HAZE)        # 불길을 따라 번지는 옅은 빛: 불길 모양대로 번지고 둘레는 안개 결로 흩어진다
    o=k+b*(1-k[...,3:]); gl=gl[...,None]; o=o+np.dstack([gl,gl*.55,gl*.2,gl*.8])*(1-o[...,3:]); out.append(o)
def un(a): q=a[...,3:]; return Image.fromarray((np.dstack([a[...,:3]/np.maximum(q,1e-4),q]).clip(0,1)*255+.5).astype(np.uint8))
cold=un(C); sh=np.load('out/그늘.npy'); bx=Z['그늘']; s=Image.fromarray(((1-sh).clip(0,1)*255).astype(np.uint8)); sb=s.point(lambda v:0 if v<10 else v).getbbox(); print('그늘',sb); s=s.crop(sb); sa=Image.new('RGBA',s.size,(0,0,0,0)); sa.putalpha(s)
n=5; P=Image.new('RGBA',(W*n,H2*3),(0,0,0,0)); P.paste(cold,(0,0))
for i,o in enumerate(out): P.paste(un(o),((i+1)%n*W,(i+1)//n*H2))
P.save(UI+'/fx/bonfire.webp',quality=90,alpha_quality=95,method=6,exact=False); sa.save(UI+'/fx/bonfire_sh.webp',quality=85,method=6); print('판',P.size,'몸',W,H2,'발',(x0,y0-top),'그늘',sa.size,(bx[0]+sb[0],bx[2]+sb[1]))
V=Image.new('RGB',(W*3*3+20,H2*3),(62,64,50))
for j,i in enumerate((0,1,8)): a=P.crop((i%n*W,i//n*H2,i%n*W+W,i//n*H2+H2)).resize((W*3,H2*3),Image.LANCZOS); V.paste(a,(j*(W*3+10),0),a)
V.save('see2.png')
