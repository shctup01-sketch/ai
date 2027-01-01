# 파이어볼이 터지는 첫 장면들: 납작한 주황 덩어리 → 안에서 밖으로 터져 나가는 불길(날아가는 불덩이의 불결을 밖으로 펼침). python ball2.py <옛 ball.webp> <나올 것>
import sys,numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(np.float32)/255; N=a.copy(); S=128
def gf(x,s):
    r=int(3*s+.5); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum()
    for ax in (0,1): x=np.apply_along_axis(lambda v:np.convolve(np.pad(v,r,'wrap'),k,'valid'),ax,x)
    return x
def nz(q,*L): o=sum((lambda b:b/b.std()*k)(gf(q.normal(size=(S,S)),s)) for s,k in L); return o/o.std()
sm=lambda p,q,x:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
F=[N[(i//4)*96:(i//4)*96+96,(i%4)*256:(i%4)*256+256] for i in range(16)]
def samp(fr,x,y): x=np.clip(x,0,254);y=np.clip(y,0,94);i,j=x.astype(int),y.astype(int);u,v=(x-i)[...,None],(y-j)[...,None];P=fr.copy();P[...,:3]*=P[...,3:];return (P[j,i]*(1-u)+P[j,i+1]*u)*(1-v)+(P[j+1,i]*(1-u)+P[j+1,i+1]*u)*v
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
for f in range(8):
    r0,c0=384+(f//8)*128,f*128; old=N[r0:r0+128,c0:c0+128].copy(); q=np.random.RandomState(11); w1,w2=nz(q,(9,1),(4,.5)),nz(q,(9,1),(4,.5)); cx,cy=64,80-f*1.1; R=(24,37,46,52,56,58,58,58)[f]; X,Y=(xx-cx)+w1*2.2,(yy-cy)/.86+w2*2.2; r=np.hypot(X,Y)/R; an=np.arctan2(Y,X)/(2*np.pi)%1
    out=np.zeros((S,S,4),np.float32)
    for lay in range(2):
        n=(6,8)[lay]; ed=np.cumsum(q.uniform(.6,1.5,n)); ed=ed/ed[-1]; off=q.rand(); t=(an+off)%1; k=np.searchsorted(ed,t).clip(0,n-1); lo=np.concatenate([[0],ed[:-1]]); u=(t-lo[k])/(ed[k]-lo[k])*2-1; ln=q.uniform(.62,1.12,n)[k]; fi=(q.randint(0,16,n)[k]+f)%16
        px=224-np.clip(r/ln,0,1.3)*(118+f*9); py=47+u*33*np.clip(.5+r*.7,0,1); lay_=np.zeros_like(out)
        for z in np.unique(fi): m=fi==z; lay_[m]=samp(F[z],px,py)[m]
        fade=sm(1.12,.72,r/ln)*sm(-.04,.16,1-np.abs(u)); lay_*=fade[...,None]; out=lay_+out*(1-lay_[...,3:])
    core=np.exp(-(r/(.62-.06*f))**2)*max(0,1-f/4.5); hot=np.clip(core,0,1)[...,None]; rgb=out[...,:3]; al=out[...,3:]; rgb=rgb*(1-hot*.85)+np.array([1,.93,.74])*hot*.85; al=np.clip(al+hot*.9*(1-al),0,1)
    w=(0,0,0,0,.18,.42,.72,.93)[f]; w=sm(.62,.38,np.clip(.5+w1*.16+w2*.10,0,1)+(.5-w)*.9)[...,None] if w else 0; old[...,3]*=1-.75*sm(.80,1.0,np.clip(old[...,1]*1.5,0,1))*(f<6)*np.clip(1-al[...,0],0,1); o=old[...,3:]; pr=rgb*(1-w)+old[...,:3]*o*w; pa=al*(1-w)+o*w; a[r0:r0+128,c0:c0+128]=np.dstack([np.where(pa>.004,pr/np.maximum(pa,.004),0),pa])
Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),'RGBA').save(sys.argv[2],quality=90,alpha_quality=94,method=5)
b=Image.open(sys.argv[2]).convert('RGBA').crop((0,384,1024,640)); o=Image.new('RGB',b.size,(40,50,30)); o.paste(b,(0,0),b); o.resize((1536,384)).save('../sel/ball.jpg',quality=90)
