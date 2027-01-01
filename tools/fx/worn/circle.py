# 마법진 그림을 땅에 탄 자국처럼: 선이 흔들리고, 군데군데 끊기고, 옆으로 번진다. python circle.py in/fx.webp in/fx.json
import sys,json,numpy as np
from PIL import Image
P,Jn=sys.argv[1:3]; J=json.load(open(Jn)); A=Image.open(P).convert('RGBA'); a=np.asarray(A).astype(np.float32)/255; src=np.asarray(Image.open('orig/fx.webp').convert('RGBA')).astype(np.float32)/255; J0=json.load(open('orig/fx.json'))
def gf(x,s):
    r=int(3*s+.5); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum()
    for ax in (0,1): x=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'wrap'),k,'valid'),ax,x)
    return x
def nz(q,h,w,*L): o=sum((lambda b:b/b.std()*k)(gf(q.normal(size=(h,w)),s)) for s,k in L); return o/o.std()
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
for n,seed in (('circle',5),('holy',8)):
    x,y,w,h=J0[n][:4]; m=src[y:y+h,x:x+w,3]*src[y:y+h,x:x+w,:3].max(-1); q=np.random.RandomState(seed); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); k=w/256
    dx,dy=nz(q,h,w,(9*k,1),(3*k,.5))*.62*k,nz(q,h,w,(9*k,1),(3*k,.5))*.62*k; X=np.clip(xx+dx,0,w-1.001); Y=np.clip(yy+dy,0,h-1.001); x0,y0=X.astype(int),Y.astype(int); fx,fy=X-x0,Y-y0; W=m[y0,x0]*(1-fx)*(1-fy)+m[y0,x0+1]*fx*(1-fy)+m[y0+1,x0]*(1-fx)*fy+m[y0+1,x0+1]*fx*fy
    fat=gf(W,1.1*k); wear=nz(q,h,w,(16*k,1),(5*k,.8),(1.6*k,.7)); gr=nz(q,h,w,(1.0*k,1),(.6*k,.6)); v=np.clip(W*.75+fat*1.15,0,1)*(.16+.84*sm(-.95,.5,wear))*(.72+.28*np.clip(gr*.5+.5,0,1)); v=np.clip(v+gf(W,4.5*k)*.55*(.5+.5*sm(-.4,1,wear)),0,1)   # burnt line, worn through in places, its heat crept into what lies beside it
    x1,y1=J[n][:2]; a[y1:y1+h,x1:x1+w,:3]=1; a[y1:y1+h,x1:x1+w,3]=v
B=Image.fromarray((a*255+.5).astype(np.uint8),'RGBA'); B.save(P,quality=90,alpha_quality=94,method=4)
o=Image.new('RGB',(1040,520),(46,56,34)); [o.paste(c,(i*520+4,4),c) for i,n in enumerate(('circle','holy')) for c in [B.crop((J[n][0],J[n][1],J[n][0]+J[n][2],J[n][1]+J[n][3])).resize((512,512))]]; o.save('../sel/cir.jpg',quality=88)
